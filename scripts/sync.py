#!/usr/bin/env python3
"""Bring upstream changes into sources/. Reports by default; writes only with --apply.

    python scripts/sync.py --fetch matt        # addy, matt, superpowers or all
    python scripts/sync.py --matt ~/Downloads/skills-main.zip --apply
"""
import argparse, datetime, hashlib, io, json, os, re, shutil, sys, tempfile, urllib.request, zipfile
from pathlib import Path
from shlex import quote

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "sources"
sys.path.insert(0, str(ROOT / "scripts"))
import build  # noqa: E402

REPOS = {"addy": "addyosmani/agent-skills", "matt": "mattpocock/skills", "superpowers": "obra/superpowers"}
EXTRA = {"addy": {"_references": "references", "_agents": "agents", "_hooks": "hooks", "_commands": ".claude/commands",
                  "_evals": "evals/cases", "_eval_fixtures": "evals/fixtures"}}          # test cases, read by scripts/evals.py and the tests
IGNORE = shutil.ignore_patterns("openai.yaml", "__pycache__", "*.pyc")
# Their own tests for scripts that we carry on. tests/test_upstream.py runs them against our version.
TESTS = {"superpowers": ["tests/claude-code/test-executing-plans-scripts.sh", "tests/claude-code/test-sdd-workspace.sh", "tests/claude-code/test-worktree-finishing-mechanics.sh",
                         "tests/sdd-helper-paths/test-sdd-helper-paths.sh", "tests/systematic-debugging/test-find-polluter.sh", "tests/writing-skills/test-render-graphs.sh", "tests/skill-size/test-skill-size.sh"],
         "addy": [f"scripts/{n}-test.js" for n in ("audit-a11y", "quality-gate", "floor-guard-reference", "staged-secret-scan")]}


def test_candidate(name, repo, staged, prior, *, full_repo, retire):
    """Stage the local test tree with an explicit disposition for every donor case."""
    paths = TESTS.get(name, [])
    if not paths:
        return False, prior
    if not full_repo and not any((repo / rel).exists() for rel in paths) and not any(
            (repo / folder).is_dir() for folder in {rel.split("/")[0] for rel in paths}):
        print("  TESTS        no donor test tree supplied; retained existing provenance")
        return False, prior
    installed = ROOT / "tests" / "upstream" / name
    staged.mkdir()
    if installed.exists():
        shutil.copytree(installed, staged, dirs_exist_ok=True)
    changes = False
    cases = {}
    for rel in paths:
        new, old, candidate = repo / rel, installed / rel, staged / rel
        old_case = (prior or {}).get("cases", {}).get(rel, {})
        if new.is_symlink() or any(p.is_symlink() for p in new.parents if p.is_relative_to(repo) and p != repo):
            sys.exit(f"{name}: refusing the symbolic link {rel}. Nothing was changed.")
        if new.exists() and not new.is_file():
            sys.exit(f"{name}: expected a test file at {rel}. Nothing was changed.")
        before = old.read_bytes().replace(b"\r\n", b"\n") if old.is_file() else None
        status = "upstream"
        if new.is_file():
            data = new.read_bytes().replace(b"\r\n", b"\n")
            if before != data:
                print(f"  TEST {'ADDED' if before is None else 'CHANGED':8} {rel}")
                candidate.parent.mkdir(parents=True, exist_ok=True)
                candidate.write_bytes(data)
                changes = True
        elif before is not None:
            data = before
            status = "retired" if retire else "carried-local"
            if retire:
                candidate.unlink()
                changes = True
            if old_case.get("status") != status:
                print(f"  TEST GONE     {rel} ({status})")
        else:
            cases[rel] = old_case if old_case.get("status") == "retired" else {"status": "absent"}
            continue
        cases[rel] = {"status": status, "sha256": hashlib.sha256(data).hexdigest()}
    adapter = ROOT / "tests/test_upstream.py"
    provenance = {"cases": cases, "adapter": {"path": "tests/test_upstream.py",
                  "sha256": hashlib.sha256(adapter.read_bytes().replace(b"\r\n", b"\n")).hexdigest()}}
    return changes, provenance


def unpack(source, tmp):
    """Accept a repository folder, a zip path or zip bytes; return the folder holding skills/."""
    if not isinstance(source, bytes) and not Path(source).exists():
        sys.exit(f"not found: {source}")
    if isinstance(source, bytes) or str(source).lower().endswith(".zip"):
        data = io.BytesIO(source) if isinstance(source, bytes) else source
        with zipfile.ZipFile(data) as z:
            for member in z.infolist():
                dest = (tmp / member.filename).resolve()
                if not dest.is_relative_to(tmp.resolve()):
                    sys.exit(f"unsafe path in zip: {member.filename}")
            z.extractall(tmp)
        root = tmp
    else:
        root = Path(source)
    for candidate in [root, *sorted(p for p in root.iterdir() if p.is_dir())]:
        if (candidate / "skills").is_dir():
            return candidate
    sys.exit(f"no skills/ folder found in {source if not isinstance(source, bytes) else 'download'}")


def stage(name, repo, out):
    """Flatten the upstream layout into sources/<name> form."""
    parts = [repo / "skills", *(repo / remote for remote in EXTRA.get(name, {}).values())]
    for part in parts:
        if not part.is_dir():
            sys.exit(f"{name}: the upstream folder {part.relative_to(repo).as_posix()}/ is missing. Nothing was changed.")
        for p in part.rglob("*"):
            if p.is_symlink():
                sys.exit(f"{name}: refusing the symbolic link {p.relative_to(repo).as_posix()}. Nothing was changed.")
    for md in sorted((repo / "skills").rglob("SKILL.md")):
        target = out / md.parent.name
        if target.exists():
            sys.exit(f"{name}: two upstream skills are both called {md.parent.name}")
        shutil.copytree(md.parent, target, ignore=IGNORE)
    for local, remote in EXTRA.get(name, {}).items():
        shutil.copytree(repo / remote, out / local, ignore=IGNORE)
    build.drop_empty(out)
    for p in out.rglob("*"):                    # a zip carries no executable marks
        if p.is_file():
            with open(p, "rb") as f:
                if f.read(2) == b"#!":
                    p.chmod(0o755)
    if not any(out.glob("*/SKILL.md")):
        sys.exit(f"{name}: no skills found. Nothing was changed.")


def digest(folder):
    files = [(p.relative_to(folder).as_posix(), hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest())
             for p in sorted(folder.rglob("*"), key=lambda p: p.as_posix()) if p.is_file() and "__pycache__" not in p.parts]
    return hashlib.sha256(json.dumps(files).encode()).hexdigest()


def version(repo):
    for rel in (".claude-plugin/plugin.json", "package.json", "plugin.json"):
        f = repo / rel
        if f.exists():
            v = json.loads(f.read_text(encoding="utf-8")).get("version")
            if v:
                return v
    return "unknown"


def get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "sync-script"})
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):          # optional: a higher rate limit
        request.add_unredirected_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=60) as r:
        return r.read()


def head(repo):
    return json.loads(get(f"https://api.github.com/repos/{repo}/commits/HEAD"))["sha"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in REPOS:
        ap.add_argument(f"--{name}", metavar="DIR_OR_ZIP")
    ap.add_argument("--fetch", choices=[*REPOS, "all"], help="download the current version from GitHub")
    ap.add_argument("--commit", metavar="SHA", help="take exactly this commit, as shown in the report (with one collection)")
    ap.add_argument("--expect", metavar="SHA256", help="apply the exact source and test candidate shown by a preview")
    ap.add_argument("--retire-removed-tests", action="store_true", help="remove missing donor cases from our test suite")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--check-only", action="store_true", help="exit 0 if up to date, exit 2 if upstream changes exist (for CI)")
    args = ap.parse_args()
    if args.check_only and args.apply:
        ap.error("--check-only cannot be combined with --apply")
    wanted = {n: v for n in REPOS if (v := getattr(args, n))}
    if args.commit and (args.fetch not in REPOS or not re.fullmatch(r"[0-9a-f]{40}", args.commit)):
        ap.error("--commit needs a full commit hash and --fetch with one collection")
    commits = {}
    if args.fetch:
        for n in (REPOS if args.fetch == "all" else [args.fetch] if args.fetch in REPOS else []):
            commits[n] = args.commit or head(REPOS[n])
            url = f"https://codeload.github.com/{REPOS[n]}/zip/{commits[n]}"
            print(f"downloading {url}")
            wanted[n] = get(url)
    if not wanted and not args.fetch:
        ap.error("give --fetch or at least one of --addy/--matt/--superpowers")
    if args.expect and (len(wanted) != 1 or not args.apply or not re.fullmatch(r"[0-9a-f]{64}", args.expect)):
        ap.error("--expect needs a full candidate SHA-256, one collection and --apply")

    cfg = build.load_config()
    users, written = {}, {s["name"] for s in cfg["skill"] if s.get("written")}
    for s in cfg["skill"]:
        for key in dict.fromkeys([s["base"], *s.get("donors", []), *(x[0] for x in s.get("lift", [])), *("/".join(x[0].split("/")[:2]) for x in s.get("files", []))]):
            users.setdefault(key, []).append(s["name"])
    record = json.loads((SRC / "UPSTREAM.json").read_text(encoding="utf-8")) if (SRC / "UPSTREAM.json").exists() else {}
    changed, test_changes, review, new_any = [], [], {}, []
    with tempfile.TemporaryDirectory(dir=build.own_temp()) as t:
        tmp = Path(t)
        for name, source in wanted.items():          # look at everything before changing anything
            repo = unpack(source, tmp / f"{name}-raw")
            staged = tmp / name
            staged.mkdir()
            stage(name, repo, staged)
            old = {p.name for p in (SRC / name).iterdir() if p.is_dir()}
            new = {p.name for p in staged.iterdir()}
            added, removed = sorted(new - old), sorted(old - new)
            modified = sorted(d for d in new & old if digest(staged / d) != digest(SRC / name / d))
            release = version(repo)
            print(f"\n== {name} (upstream version {release}): {len(added)} new, {len(modified)} changed, {len(removed)} removed")
            for d in added:
                print(f"  NEW      {d}")
                if not d.startswith("_"):
                    new_any.append(f"{name}/{d}")
            for word, items in (("CHANGED", modified), ("REMOVED", removed)):
                for d in items:
                    print(f"  {word}  {d}  -> {', '.join(users.get(f'{name}/{d}', ['(shared files)' if d.startswith('_') else '(not used)']))}")
            by_hand = sorted({u for d in modified for u in users.get(f"{name}/{d}", []) if u in written})
            if by_hand:
                print(f"  BY HAND  our own text needs a look: {', '.join(by_hand)}. See recipes/abilities/")
            if len(removed) > len(old) / 2:
                sys.exit(f"{name}: more than half of the skills are gone upstream. This looks like a different layout. Nothing was changed.")
            if added or modified or removed:
                changed.append(name)
            previous = record.get(name, {})
            tests = tmp / f"{name}-tests"
            changed_tests, donor_tests = test_candidate(name, repo, tests, previous.get("tests"),
                                                       full_repo=name in commits or (repo / ".git").exists(),
                                                       retire=args.retire_removed_tests)
            if changed_tests:
                test_changes.append(name)
            candidate = {"repo": REPOS[name], "version": release, "commit": commits.get(name, "unknown"),
                         "sources_sha256": digest(staged), "tests": donor_tests}
            token = hashlib.sha256(json.dumps(candidate, sort_keys=True).encode()).hexdigest()
            if args.expect and token != args.expect:
                sys.exit(f"{name}: candidate changed since preview. Nothing was changed.")
            if args.apply and (changed_tests or donor_tests != previous.get("tests")) and not args.expect:
                sys.exit(f"{name}: review donor test changes and apply using the preview's --expect hash. Nothing was changed.")
            if name in changed or changed_tests or donor_tests != previous.get("tests"):
                review[name] = token
            if name in review or name in commits:
                source_identity = previous if previous and name not in changed and name not in commits else {
                    "repo": REPOS[name], "version": release, "commit": commits.get(name, "unknown"),
                    "synced": datetime.date.today().isoformat()}
                record[name] = source_identity | {"candidate_sha256": token}
                if donor_tests is not None:
                    record[name]["tests"] = donor_tests
        if not args.apply:
            for name in review:        # copies to review in a folder that Git ignores
                preview = ROOT / "temp" / "upstream"
                for source, destination in ((tmp / name, preview / name),
                                            (tmp / f"{name}-tests", preview / "tests" / name)):
                    if source.is_dir():
                        shutil.rmtree(destination, ignore_errors=True)
                        shutil.copytree(source, destination)
                (preview / f"{name}.json").write_text(json.dumps(record[name], indent=2) + "\n", encoding="utf-8")
        if args.apply:
            (tmp / "record.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8", newline="\n")
            try:
                swaps = [(tmp / name, SRC / name) for name in changed]
                swaps += [(tmp / f"{name}-tests", ROOT / "tests" / "upstream" / name) for name in test_changes]
                build.swap_in(swaps + [(tmp / "record.json", SRC / "UPSTREAM.json")])
            except build.BuildError as e:
                sys.exit(f"\n{e}")
    if not review:
        if wanted:
            print("\nAlready up to date.")
        if args.apply and commits:
            build.build(ROOT)
        return
    if args.check_only:
        if review:
            print("\nUPDATES AVAILABLE: " + ", ".join(sorted(review)))
            sys.exit(2)
        print("\nAll checked upstreams are up to date.")
        return
    if not args.apply:
        for name, token in review.items():
            print(f"\nRead the changes to {name}:\n  git diff --no-index sources/{name} temp/upstream/{name}")
            if (preview / "tests" / name).is_dir():
                print(f"  git diff --no-index tests/upstream/{name} temp/upstream/tests/{name}")
                print(f"  Test provenance: temp/upstream/{name}.json")
            exact = f"--fetch {name} --commit {commits[name]}" if name in commits else f"--{name} {quote(wanted[name])}"
            retire = " --retire-removed-tests" if args.retire_removed_tests else ""
            print(f"Take exactly this version:\n  python scripts/sync.py {exact}{retire} --expect {token} --apply")
        print("\nNothing in the repository was changed.")
        return
    if not changed:
        print("\nUpdated upstream test and source provenance. Review with git diff and run tests/test_upstream.py.")
        return
    if new_any:
        print("\nAdd each new skill to recipes/skills.toml (a single, a donor, or [excluded]):\n  " + "\n  ".join(new_any))
    try:
        total, merged = build.build(ROOT)
        print(f"\nRebuilt {total} skills. Now: python scripts/check.py, then review with git diff.")
    except build.BuildError as e:
        sys.exit(f"\nSources updated, but the build needs you:\n  {e}\nFix recipes/skills.toml, or undo as docs/UPSTREAM_MERGE_GUIDE.md describes")


if __name__ == "__main__":
    main()
