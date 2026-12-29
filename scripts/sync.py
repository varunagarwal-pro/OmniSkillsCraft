#!/usr/bin/env python3
"""Bring upstream changes into sources/. Reports by default; writes only with --apply.

    python scripts/sync.py --fetch matt        # addy, matt, superpowers, flutter or all
    python scripts/sync.py --matt ~/Downloads/skills-main.zip --apply
"""
import argparse, datetime, hashlib, io, json, os, re, shutil, sys, tempfile, urllib.request, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "sources"
sys.path.insert(0, str(ROOT / "scripts"))
import build  # noqa: E402

REPOS = {"addy": "addyosmani/agent-skills", "matt": "mattpocock/skills", "superpowers": "obra/superpowers"}
EXTRA = {"addy": {"_references": "references", "_agents": "agents", "_hooks": "hooks", "_commands": ".claude/commands"}}
IGNORE = shutil.ignore_patterns("openai.yaml", "__pycache__", "*.pyc")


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
    if not any(out.glob("*/SKILL.md")):
        sys.exit(f"{name}: no skills found. Nothing was changed.")


def digest(folder):
    h = hashlib.sha256()
    for p in sorted(folder.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            h.update(p.relative_to(folder).as_posix().encode())
            h.update(p.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()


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


def report_watched(record, watched):
    """Projects whose changes are ported by hand: list what changed since the recorded commit."""
    for name, r in record.get("watched", {}).items():
        data = json.loads(get(f"https://api.github.com/repos/{r['repo']}/compare/{r['commit']}...HEAD"))
        files = [f["filename"] for f in data.get("files", [])]
        skills = sorted({m[1] for f in files if (m := re.search(r"(?:^|/)skills/([^/]+)/", f))})
        print(f"\n== {name} ({r['repo']}, ported by hand): {data['total_commits']} new commits, {len(skills)} skills touched")
        for s in skills:
            ours = watched[name].get(s)
            print(f"  {'NEW     ' if ours is None else 'CHANGED '} {s}  -> {ours or '(not used)'}")
        if data["total_commits"]:
            print(f"  read it: https://github.com/{r['repo']}/compare/{r['commit']}...HEAD")
        if len(files) >= 300:
            print("  GitHub lists at most 300 files, so more skills may have changed.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in REPOS:
        ap.add_argument(f"--{name}", metavar="DIR_OR_ZIP")
    ap.add_argument("--fetch", choices=[*REPOS, "flutter", "all"], help="download the current version from GitHub")
    ap.add_argument("--commit", metavar="SHA", help="take exactly this commit, as shown in the report (with one collection)")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    wanted = {n: getattr(args, n) for n in REPOS if getattr(args, n)}
    if args.commit and (args.fetch not in REPOS or not re.fullmatch(r"[0-9a-f]{40}", args.commit)):
        ap.error("--commit needs a full commit hash and --fetch with addy, matt or superpowers")
    commits = {}
    if args.fetch:
        for n in (REPOS if args.fetch == "all" else [args.fetch] if args.fetch in REPOS else []):
            commits[n] = args.commit or head(REPOS[n])
            url = f"https://codeload.github.com/{REPOS[n]}/zip/{commits[n]}"
            print(f"downloading {url}")
            wanted[n] = get(url)
    if not wanted and not args.fetch:
        ap.error("give --fetch or at least one of --addy/--matt/--superpowers")

    cfg = build.load_config()
    users = {}
    for s in cfg["skill"]:
        for key in dict.fromkeys([s["base"], *s.get("donors", []), *(x[0] for x in s.get("lift", []))]):
            users.setdefault(key, []).append(s["name"])
    record = json.loads((SRC / "UPSTREAM.json").read_text(encoding="utf-8")) if (SRC / "UPSTREAM.json").exists() else {}
    changed, new_any = [], []
    with tempfile.TemporaryDirectory() as t:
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
            print(f"\n== {name} (upstream version {version(repo)}): {len(added)} new, {len(modified)} changed, {len(removed)} removed")
            for d in added:
                print(f"  NEW      {d}")
                if not d.startswith("_"):
                    new_any.append(f"{name}/{d}")
            for word, items in (("CHANGED", modified), ("REMOVED", removed)):
                for d in items:
                    print(f"  {word}  {d}  -> {', '.join(users.get(f'{name}/{d}', ['(shared files)' if d.startswith('_') else '(not used)']))}")
            if len(removed) > len(old) / 2:
                sys.exit(f"{name}: more than half of the skills are gone upstream. This looks like a different layout. Nothing was changed.")
            if added or modified or removed:
                changed.append(name)
            if name in commits or name in changed:
                record[name] = {"repo": REPOS[name], "version": version(repo), "commit": commits.get(name, "unknown"), "synced": datetime.date.today().isoformat()}
        for name in changed if not args.apply else ():        # a copy to read, in a folder that Git ignores
            preview = ROOT / "temp" / "upstream" / name
            shutil.rmtree(preview, ignore_errors=True)
            shutil.copytree(tmp / name, preview)
        if args.apply:
            (tmp / "record.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8", newline="\n")
            try:
                build.swap_in([(tmp / name, SRC / name) for name in changed] + [(tmp / "record.json", SRC / "UPSTREAM.json")])
            except build.BuildError as e:
                sys.exit(f"\n{e}")
    if args.fetch in ("all", "flutter"):
        try:
            report_watched(record, cfg["watched"])
        except (OSError, ValueError, KeyError) as e:
            print(f"\nThe Dart and Flutter comparison failed: {e}. Run it again with --fetch flutter.")
    if not changed:
        if wanted:
            print("\nAlready up to date.")
        if args.apply and commits:
            build.build(ROOT)
        return
    if not args.apply:
        for name in changed:
            print(f"\nRead the changes to {name}:\n  git diff --no-index sources/{name} temp/upstream/{name}")
            exact = f"--fetch {name} --commit {commits[name]}" if name in commits else f"--{name} {wanted[name]}"
            print(f"Take exactly this version:\n  python scripts/sync.py {exact} --apply")
        print("\nNothing in the repository was changed.")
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
