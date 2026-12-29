#!/usr/bin/env python3
"""Validate the repository. Exit code 1 on any error. Run before every commit."""
import filecmp, ipaddress, json, os, re, shutil, subprocess, sys, tempfile, tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build  # noqa: E402

errors, warnings = [], []
GENERATED = build.OUTPUT
PRIVATE = ["private-skills", "temp", "Confidential", ".local-leak-patterns.txt"]     # must never be in Git
SKIP = {".git", "node_modules", "__pycache__"}


def repo_files():
    for folder, dirs, names in os.walk(ROOT):
        top = Path(folder) == ROOT
        dirs[:] = [d for d in dirs if d not in SKIP and not (top and d in PRIVATE) and not d.endswith((".swap-new", ".swap-old"))]
        for name in names:
            if name != ".git":            # a file in a worktree
                yield Path(folder) / name


def check_skills():
    for d in sorted((ROOT / "skills").iterdir()):
        if not d.is_dir():
            continue
        if not (d / "SKILL.md").exists():
            errors.append(f"skills/{d.name} has no SKILL.md. If the skill was removed, delete the folder")
            continue
        keys, _ = build.split_front(build.read(d / "SKILL.md"))
        name, desc = build.scalar(keys.get("name", [""])), build.scalar(keys.get("description", [""]))
        if name != d.name or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or len(name) > 64:
            errors.append(f"{d.name}: bad or mismatched name '{name}'")
        if not desc:
            errors.append(f"{d.name}: empty description")
        elif len(desc) > 1024:
            warnings.append(f"{d.name}: description is {len(desc)} characters; some tools cap it at 1024")
        if [p for p in d.rglob("SKILL.md") if p.parent != d]:
            errors.append(f"{d.name}: nested SKILL.md would be discovered as a second skill")


def links_outside_code(text):
    text = re.sub(r"(?ms)^\s*(`{3,}|~{3,}).*?^\s*\1\s*$", "", text)
    text = re.sub(r"`[^`\n]*`", "", text)
    return re.findall(r"\]\(([^)\s]+)(?:\s+[\"'][^)]*)?\)", text)


def check_links():
    docs = [*ROOT.glob("*.md"), *(p for p in (ROOT / "docs").rglob("*.md") if ".template." not in p.name)]
    for md in [*(ROOT / "skills").rglob("*.md"), *docs]:
        for link in links_outside_code(build.read(md)):
            target = link.split("#")[0]
            if not target or re.match(r"[a-z]+:|/|<|\{|\$", target) or "..." in target:
                continue
            if target in ("link", "url", "path", "URL") or re.search(r"[<>{}\[\]*]", target):
                continue
            if not (md.parent / target).exists():
                entry = f"{md.relative_to(ROOT)}: broken link {link}"
                (errors if md.name == "SKILL.md" or md in docs else warnings).append(entry)


def check_mentions():
    """Our own text names files and skills in backticks, which are not links."""
    names = {d.parent.name for d in (ROOT / "skills").glob("*/SKILL.md")}
    for d in sorted(names):
        for ref in set(re.findall(r"`(references/merged/[^`\s]+)`", build.read(ROOT / "skills" / d / "SKILL.md"))):
            if not (ROOT / "skills" / d / ref).exists():
                errors.append(f"skills/{d}/SKILL.md names {ref}, which does not exist. Correct the recipe's rules")
    known = names | {"phase-cadence", "using-superpowers"}
    for rel in ("docs/SKILLS_GUIDE.template.md", "docs/README.template.md"):
        for word in sorted(set(re.findall(r"`([a-z0-9]+(?:-[a-z0-9]+)+)`", build.read(ROOT / rel))) - known):
            errors.append(f"{rel} names the skill {word}, which does not exist")


def check_leaks():
    local = ROOT / ".local-leak-patterns.txt"
    extra = [p for p in local.read_text(encoding="utf-8-sig").splitlines() if p and not p.startswith("#")] if local.exists() else []
    patterns = {"private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----\s+(?:Proc-Type:|[A-Za-z0-9+/]{40})",
                "access token": r"\b(AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{40,}|sk-[A-Za-z0-9_-]{32,}|AIza[A-Za-z0-9_-]{35}|xox[abprs]-[A-Za-z0-9-]{20,}|npm_[A-Za-z0-9]{36}|\d{9,10}:AA[A-Za-z0-9_-]{33})\b"}
    patterns |= {f"local pattern {i + 1}": p for i, p in enumerate(extra)}
    if not local.exists():
        print(f"NOTE  no {local.name}: private names are not checked, only addresses and tokens")
    for label, pat in list(patterns.items()):
        try:
            re.compile(pat)
        except re.error as e:
            errors.append(f"{local.name}: {label} is not a valid regular expression: {e}")
            del patterns[label]
    private = [ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "100.64.0.0/10")]
    for p in repo_files():
        rel = p.relative_to(ROOT)
        if p.name == local.name:
            continue
        data = p.read_bytes()
        if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
            errors.append(f"{rel}: UTF-16 text cannot be checked. Save it as UTF-8")
        text = data.decode("utf-8", "ignore")
        for label, pat in patterns.items():
            if re.search(pat, text):
                errors.append(f"{rel}: possible {label}")
        ours = rel.parts[0] not in ("skills", "sources", "commands", "agents", "hooks") or rel.parts[:2] in (("sources", "own"), ("sources", "flutter"))
        for ip in set(re.findall(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?!\d|\.\d)", text)) if not ours else ():     # upstream text: only private addresses count
            try:
                a = ipaddress.ip_address(ip)
            except ValueError:
                continue
            if any(a in n and a != n.network_address for n in private) and ip != "10.0.2.2" and p.name != "sdd-cache-test.sh":     # an upstream test with an example address
                errors.append(f"{rel}: private IP address {ip}")
        if ours:   # our own text: no real addresses
            for ip in set(re.findall(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?!\d|\.\d)", text)):
                try:
                    a = ipaddress.ip_address(ip)
                except ValueError:
                    continue
                if any(a in n and a != n.network_address for n in private) and ip != "10.0.2.2":     # the Android emulator's address for its host
                    errors.append(f"{rel}: private IP address {ip}")
                if a.is_global and not ip.endswith(".0.0.0") and ip not in ("1.1.1.1", "8.8.8.8", "9.9.9.9"):
                    errors.append(f"{rel}: public IP address {ip}")
            for ip in set(re.findall(r"(?<![\w:.])(?:[23][0-9a-fA-F]{3}|[fF][cCdD][0-9a-fA-F]{2})(?::[0-9a-fA-F]{0,4}){2,7}(?![\w:])", text)):
                try:
                    a = ipaddress.ip_address(ip)
                    if a.is_global or a.is_private and a not in ipaddress.ip_network("2001:db8::/32") and a != ipaddress.ip_network("fc00::/7").network_address:
                        errors.append(f"{rel}: {'public' if a.is_global else 'private'} IP address {ip}")
                except ValueError:
                    continue


def same(a, b):
    if a.is_file() or b.is_file():
        return a.is_file() and b.is_file() and a.read_bytes() == b.read_bytes()
    c = filecmp.dircmp(a, b, ignore=["__pycache__"])
    if c.left_only or c.right_only:
        return False
    return all((a / f).read_bytes() == (b / f).read_bytes() for f in c.common_files) and all(same(a / d, b / d) for d in c.common_dirs)


def check_fresh():
    with tempfile.TemporaryDirectory() as tmp:
        try:
            build.build(Path(tmp))
        except build.BuildError as e:
            errors.append(f"build: {e}")
            return
        for rel in GENERATED:
            if not (ROOT / rel).exists() or not same(ROOT / rel, Path(tmp) / rel):
                errors.append(f"{rel} is out of date or hand-edited: run python scripts/build.py")


def check_credits():
    """A recipe must not carry free-text credit: cells are generated from the merge itself."""
    for s in build.load_config()["skill"]:
        extra = [c for c in build.COLS if c in s]
        if extra:
            errors.append(f"recipes: {s['name']} has hand-written credit for {extra}")


def check_profiles():
    for path in (ROOT / "profiles").glob("*.toml"):
        p = tomllib.loads(path.read_text(encoding="utf-8"))
        requires = p.get("requires", {})
        named = p["skills"] + [r["skill"] for r in p.get("replace", [])] + list(p.get("extra", {})) + list(requires) + [n for v in requires.values() for n in v]
        for command in p.get("commands", []):
            if not (ROOT / "commands" / f"{command}.md").exists():
                errors.append(f"{path.name}: unknown command {command}")
        for skill, rel in p.get("files", []):
            if not (ROOT / "profiles" / "files" / skill / rel).exists():
                errors.append(f"{path.name}: missing file {skill}/{rel}")
        for name in sorted(set(named)):
            if not (ROOT / "skills" / name).is_dir():
                errors.append(f"{path.name}: unknown skill {name}")
        for r in p.get("replace", []):
            f = ROOT / "skills" / r["skill"] / r["file"]
            if r["skill"] not in p["skills"] or not f.exists() or f.read_text(encoding="utf-8").count(r["old"]) != 1:
                errors.append(f"{path.name}: replacement no longer matches {r['skill']}/{r['file']}: {r['old'][:50]!r}")


def check_private():
    """.gitignore does not stop `git add -f`, and does nothing for a file that is already tracked."""
    if not (ROOT / ".git").exists() or not shutil.which("git"):
        return
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True)
    for f in git("ls-files", "--", *PRIVATE).stdout.splitlines():
        errors.append(f"{f}: private file is tracked by Git. Run: git rm --cached \"{f}\"")
    for f in PRIVATE:
        if git("check-ignore", "-q", "--no-index", f + ("" if "." in f else "/")).returncode:
            errors.append(f"{f} is missing from .gitignore")


def check_versions():
    found = {}
    for rel in ("plugin.json", "gemini-extension.json", ".codex-plugin/plugin.json", ".cursor-plugin/plugin.json"):
        found[rel] = json.loads(build.read(ROOT / rel)).get("version")
    found[".agents/plugins/marketplace.json"] = json.loads(build.read(ROOT / ".agents/plugins/marketplace.json"))["plugins"][0].get("version")
    # the other plugin files are generated from plugin.json, so check_fresh covers them
    if len(set(found.values())) != 1 or None in found.values():
        errors.append(f"the manifests have different versions: {found}")
    for rel in (".claude-plugin/plugin.json", ".claude-plugin/marketplace.json"):
        if '"version"' in build.read(ROOT / rel):
            errors.append(f"{rel}: a version here stops Claude Code users from getting updates")


def check_syntax():
    for p in repo_files():
        rel = p.relative_to(ROOT)
        try:
            if p.suffix == ".json":
                json.loads(p.read_text(encoding="utf-8"))
            elif p.suffix == ".toml":
                tomllib.loads(p.read_text(encoding="utf-8"))
            elif p.suffix == ".py":
                compile(p.read_text(encoding="utf-8-sig"), str(rel), "exec")
            elif p.suffix == ".sh" and shutil.which("bash") and sys.platform != "win32":
                r = subprocess.run(["bash", "-n", str(p)], capture_output=True, text=True)
                if r.returncode:
                    errors.append(f"{rel}: {r.stderr.strip().splitlines()[0]}")
            elif p.suffix in (".js", ".cjs", ".mjs") and shutil.which("node"):
                r = subprocess.run(["node", "--check", str(p)], capture_output=True, text=True)
                if r.returncode and "import statement" in r.stderr:         # older Node versions: the file is a module
                    r = subprocess.run(["node", "--input-type=module", "--check"], input=p.read_bytes(), capture_output=True)
                if r.returncode:
                    warnings.append(f"{rel}: node --check failed")
        except (ValueError, SyntaxError) as e:
            errors.append(f"{rel}: {e}")


if __name__ == "__main__":
    for step in (check_skills, check_links, check_mentions, check_leaks, check_fresh, check_credits, check_profiles, check_private, check_versions, check_syntax):
        try:
            step()
        except (build.BuildError, OSError) as e:
            errors.append(f"{step.__name__}: {e}")
    for w in warnings:
        print("WARN ", w)
    for e in errors:
        print("ERROR", e)
    print(f"{len(errors)} errors, {len(warnings)} warnings")
    sys.exit(1 if errors else 0)
