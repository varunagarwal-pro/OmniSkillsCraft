"""Capture one scoped review input without changing the Git index or checkout."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


LABELS = {"committed": "Committed diff", "staged": "Staged", "unstaged": "Not staged", "new": "New files"}
DIFF = ("diff", "--no-ext-diff", "--no-textconv", "--no-color",
        "--no-renames", "--ignore-submodules=dirty", "--submodule=short")


def git(root, *args, allowed=(0,)):
    result = subprocess.run(
        ["git", *args], cwd=root, check=False, capture_output=True,
        env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
    )
    if result.returncode not in allowed:
        detail = result.stderr.decode("utf-8", "replace").strip()
        raise ValueError(detail or f"git {args[0]} exited {result.returncode}")
    return result.stdout


def revision(root, ref, label):
    try:
        return git(root, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()
    except ValueError as error:
        raise ValueError(f"bad {label}: {ref} is not a commit") from error


def names(output):
    return {os.fsdecode(part) for part in output.split(b"\0") if part}


def literal_paths(paths):
    return [f":(top,literal){path}" for path in sorted(paths)]


def repo_path(path):
    # This is a Git path, including on Windows: use slash and no drive or magic.
    if path.startswith("/") or any(part in {"", ".", ".."} for part in path.split("/")):
        raise argparse.ArgumentTypeError("use an exact repository-relative file path")
    if os.name == "nt" and ("\\" in path or ":" in path):
        raise argparse.ArgumentTypeError("use an exact repository-relative Git path with forward slashes")
    return path


def scope(root, base, head, args):
    comparisons = {"committed": (base, head)}
    if args.working:
        comparisons.update(staged=("--cached", head), unstaged=())
    discovered = {
        layer: names(git(root, *DIFF, "--name-only", "-z", *refs, "--"))
        for layer, refs in comparisons.items()
    }
    if args.working:
        discovered["new"] = names(git(root, "ls-files", "--others", "--exclude-standard", "-z"))
    if args.preview:
        return {layer: sorted(paths) for layer, paths in discovered.items()}

    selection = {}
    for layer, paths in discovered.items():
        requested = set(getattr(args, layer) or ())
        if missing := requested - paths:
            raise ValueError(f"{layer} selection has no exact changed file: {json.dumps(sorted(missing))}")
        if layer == "committed" and not args.committed:
            requested = paths
        selection[layer] = sorted(requested - set(args.local_only))
    if args.working:
        staged = set(selection["staged"])
        unstaged = set(selection["unstaged"])
        earlier_commits = (staged | unstaged) & (discovered["committed"] - set(selection["committed"]))
        earlier_stage = unstaged & (discovered["staged"] - staged)
        if blocked := earlier_commits | earlier_stage:
            raise ValueError("approve the earlier layers this patch would reveal, or leave these paths local: "
                             + json.dumps(sorted(blocked)))
    return selection


def snapshot(root, base, head, selection, scoped_commits):
    comparisons = {
        "committed": (base, head), "staged": ("--cached", head), "unstaged": (),
    }
    patches = {}
    for layer, paths in selection.items():
        if not paths:
            patches[layer] = b""
            continue
        if layer == "new":
            if any(not (root / path).is_symlink() and not (root / path).is_file() for path in paths):
                raise ValueError("a selected new path is no longer a file")
            patches[layer] = b"".join(
                git(root, *DIFF, "--stat", "--binary", "--no-index", "--", "/dev/null", path, allowed=(0, 1))
                for path in paths
            )
            continue
        git_paths = [] if layer == "committed" and not scoped_commits else literal_paths(paths)
        current = names(git(root, *DIFF, "--name-only", "-z", *comparisons[layer], "--", *git_paths))
        if current != set(paths):
            raise ValueError(f"{layer} paths changed while capturing the package")
        patches[layer] = git(root, *DIFF, "--stat", "--binary", "-U10", *comparisons[layer], "--", *git_paths)
    if not any(patches.values()):
        raise ValueError("the requested range and approved local layers are empty")
    # Commit messages can describe omitted changes. Keep only their identities when scoped.
    if scoped_commits:
        commits = (git(root, "log", "--format=%H", f"{base}..{head}", "--", *literal_paths(selection["committed"]))
                   if selection["committed"] else b"")
    else:
        commits = git(root, "log", "--format=medium", f"{base}..{head}", "--")
    heading = f"# Fixed review input\n\nBase: {base}\nHead: {head}\n\n".encode()
    manifest = json.dumps(selection, sort_keys=True).encode()
    return heading + b"## Approved paths by layer\n\n" + manifest + b"\n\n## Commits\n\n" + commits + b"\n" + b"".join(
        b"## " + LABELS[layer].encode() + b"\n\n" + patch + b"\n"
        for layer, patch in patches.items()
    )


def publish(root, output, package, digest, args):
    # Plan workspaces are already ignored by sdd-workspace. An explicit planned
    # output outside the checkout preserves the caller's chosen destination.
    origin = Path.cwd() if args.planned else root
    candidate = origin / output
    target = candidate.parent.resolve() / candidate.name
    if candidate.absolute().is_relative_to(root) and not target.is_relative_to(root):
        raise ValueError("the review destination resolves outside the checkout")
    if not args.planned and (target == root / "temp" or not target.is_relative_to(root / "temp")):
        raise ValueError("place the review file inside the project's temp/ folder")
    if target.is_relative_to(root):
        rel = target.relative_to(root).as_posix()
        try:
            git(root, "check-ignore", "--quiet", "--", rel)
            git(root, "check-ignore", "--quiet", "--", target.parent.relative_to(root).as_posix() + "/")
        except ValueError as error:
            raise ValueError("Git must ignore the review output in the checkout") from error

    target.parent.mkdir(parents=True, exist_ok=True)
    # A same-directory hard link makes the complete artifact visible in a single
    # step, failing atomically if another process already published the name.
    stream = tempfile.NamedTemporaryFile(dir=target.parent, prefix=".review-", delete=False)
    temporary = Path(stream.name)
    try:
        with stream:
            stream.write(package)
        try:
            os.link(temporary, target)
        except FileExistsError:
            if not args.workspace or target.is_symlink() or not target.is_file():
                raise ValueError(f"review output already exists: {target}") from None
            if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
                raise ValueError(f"existing review output does not match its digest: {target}") from None
    finally:
        temporary.unlink()
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", help="target ref, or the base commit with --exact-base")
    parser.add_argument("output", type=Path, nargs="?", help="new file (default: named by digest in ignored temp/)")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--head", help="review this committed revision (default: HEAD)")
    mode.add_argument("--working", action="store_true", help="allow selected staged, unstaged and new paths")
    parser.add_argument("--exact-base", action="store_true", help="use the given base without finding a merge base")
    parser.add_argument("--preview", action="store_true", help="list candidate paths by layer without printing their contents")
    for layer in LABELS:
        parser.add_argument(f"--{layer}", type=repo_path, action="append", help=f"include this exact {layer} path")
    parser.add_argument("--local-only", type=repo_path, action="append", default=[], help="exclude this path from every layer")
    parser.add_argument("--planned", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--workspace", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_intermixed_args()

    if args.preview and (args.output or args.workspace):
        parser.error("--preview does not take an output path")
    if not args.working and any((args.staged, args.unstaged, args.new)):
        parser.error("local layers require --working")

    try:
        root = Path(os.fsdecode(git(Path.cwd(), "rev-parse", "--show-toplevel").rstrip(b"\r\n"))).resolve()
        try:
            base = revision(root, args.base, "BASE")
            head = revision(root, args.head or "HEAD", "HEAD")
        except ValueError as error:
            if args.planned:
                print(f"review-package: {error}", file=sys.stderr)
                return 2
            raise
        if args.planned:
            ancestors = git(root, "merge-base", base, head, allowed=(0, 1))
            if ancestors.decode().strip() != base:
                print("review-package: HEAD is not a descendant of BASE", file=sys.stderr)
                return 3
            if base == head and not args.working:
                print("review-package: empty commit range", file=sys.stderr)
                return 3
        elif not args.exact_base:
            base = git(root, "merge-base", base, head).decode().strip()
        selection = scope(root, base, head, args)
        if args.preview:
            print(json.dumps(selection, indent=2))
            return 0
        if args.working and not any(selection[layer] for layer in ("staged", "unstaged", "new")):
            raise ValueError("select at least one approved local path and layer; use --preview to list candidates")
        scoped_commits = args.committed or args.local_only
        package = snapshot(root, base, head, selection, scoped_commits)
        if args.working and (
            scope(root, base, head, args) != selection
            or snapshot(root, base, head, selection, scoped_commits) != package
            or revision(root, "HEAD", "HEAD") != head
        ):
            raise ValueError("the selected files moved while capturing them. Recreate the package on a stable tree")
        digest = hashlib.sha256(package).hexdigest()
        if not args.output and not args.workspace:
            args.workspace = root / "temp"
        output = args.output or args.workspace / f"review-{base[:7]}..{head[:7]}-{digest}.diff"
        published = publish(root, output, package, digest, args).as_posix()
        if args.planned:
            print(f"wrote {published}: {len(package)} bytes")
        else:
            print(published)
        print(f"sha256: {digest}")
    except (OSError, ValueError) as error:
        print(f"review-input: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
