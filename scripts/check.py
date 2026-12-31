#!/usr/bin/env python3
"""Validate the repository. Exit code 1 on any error. Run before every commit."""
import filecmp, ipaddress, json, os, re, shutil, subprocess, sys, tempfile, tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build  # noqa: E402

errors, warnings = [], []
GENERATED = build.OUTPUT
PRIVATE = ["Archive", "private-skills", "temp", "Confidential", ".local-leak-patterns.txt"]     # must never be in Git
SKIP = {".git", "node_modules", "__pycache__"}


def repo_files(root=None):
    root = ROOT if root is None else root
    for folder, dirs, names in os.walk(root):
        top = Path(folder) == root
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
                errors.append(f"{md.relative_to(ROOT)}: broken link {link}")


def check_protocols():
    """Protocols are written by hand from private rules, so their check is stricter than that of the skills."""
    folder, skills = ROOT / "protocols", {d.parent.name for d in (ROOT / "skills").glob("*/SKILL.md")}
    names = {d.name for d in folder.iterdir() if d.is_dir()}
    allowed = {"example.com", "example.org", "img.shields.io", "shields.io", "system.io", "api.ipify.org", "ifconfig.me"}
    private = {"a path on somebody's computer": r"(?i)\b[A-Z]:[\\/]+\w|file:/|/(?:home|Users)/\w", "an identifier": r"\b(?:[0-9a-f]{32}|[0-9a-f]{40}|[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})\b",
               "a chat or account number": r"(?<![\d.,-])\d{8,}(?![\d.,-])", "an address of a person or account": r"(?<![<>\w])[\w.+-]+@(?!203\.0\.113\.)[\w-]+(?:\.[\w-]+)+", "a credential folder": r"(?i)\bconfidential[\\/]|\bcredentials[\\/]\w"}
    for d in sorted(names):
        if not (folder / d / "PROTOCOL.md").is_file():
            errors.append(f"protocols/{d} has no PROTOCOL.md")
        elif build.scalar(build.split_front(build.read(folder / d / "PROTOCOL.md"))[0].get("name", [""])) != d:
            errors.append(f"protocols/{d}: the name in PROTOCOL.md differs from the folder")
    for p in [*folder.rglob("*"), ROOT / "templates" / "protocol-rules.md"]:
        if not p.is_file():
            continue
        rel, text = p.relative_to(ROOT), p.read_text(encoding="utf-8")
        if p.name == "SKILL.md":
            errors.append(f"{rel}: call it PROTOCOL.md, or tools would find a second skill")
        for label, pat in private.items():
            for hit in sorted(set(re.findall(pat, text))):
                errors.append(f"{rel}: {label}: {hit}")
        for host in sorted(set(re.findall(r"(?i)(?<![\w.@-])(?:[a-z0-9-]+\.)+(?:com|org|net|in|io|dev|pro|me|app|cloud|kg|uk|us|de|eu|xyz|info|co|ai|tv)\b(?!\()", text))):
            if host.lower() not in allowed:
                errors.append(f"{rel}: a real domain: {host}. Use example.com")
        for link in links_outside_code(text) if p.suffix == ".md" else []:
            if not re.match(r"[a-z]+:|#", link) and not (p.parent / link.split("#")[0]).exists():
                errors.append(f"{rel}: broken link {link}")
    for skill, rules in tomllib.loads(build.read(folder / "protocols.toml"))["skills"].items():
        if skill not in skills or set(rules) - names:
            errors.append(f"protocols.toml: unknown name in {skill} = {rules}")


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


def check_leaks(root=None, issues=None, local=None):
    root = ROOT if root is None else root
    issues = errors if issues is None else issues
    local = root / ".local-leak-patterns.txt" if local is None else local
    extra = [p for p in local.read_text(encoding="utf-8-sig").splitlines() if p and not p.startswith("#")] if local.exists() else []
    patterns = {"private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----\s+(?:Proc-Type:|[A-Za-z0-9+/]{40})",
                "access token": r"\b(AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{40,}|sk-[A-Za-z0-9_-]{32,}|AIza[A-Za-z0-9_-]{35}|xox[abprs]-[A-Za-z0-9-]{20,}|npm_[A-Za-z0-9]{36}|\d{9,10}:AA[A-Za-z0-9_-]{33})\b"}
    patterns |= {f"local pattern {i + 1}": p for i, p in enumerate(extra)}
    if not local.exists() and issues is errors:
        print(f"NOTE  no {local.name}: private names are not checked, only addresses and tokens")
    for label, pat in list(patterns.items()):
        try:
            re.compile(pat)
        except re.error as e:
            issues.append(f"{local.name}: {label} is not a valid regular expression: {e}")
            del patterns[label]
    private = [ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "100.64.0.0/10")]
    for p in repo_files(root):
        rel = p.relative_to(root)
        if p.name == local.name:
            continue
        data = p.read_bytes()
        if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
            issues.append(f"{rel}: UTF-16 text cannot be checked. Save it as UTF-8")
        text = data.decode("utf-8", "ignore")
        for label, pat in patterns.items():
            if re.search(pat, text):
                issues.append(f"{rel}: possible {label}")
        ours = rel.parts[0] not in ("skills", "sources", "commands", "agents", "hooks") or rel.parts[:2] in (("sources", "own"), ("sources", "merged"))
        for ip in set(re.findall(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?!\d|\.\d)", text)) if not ours else ():     # upstream text: only private addresses count
            try:
                a = ipaddress.ip_address(ip)
            except ValueError:
                continue
            if any(a in n and a != n.network_address for n in private) and ip != "10.0.2.2" and p.name != "sdd-cache-test.sh":     # an upstream test with an example address
                issues.append(f"{rel}: private IP address {ip}")
        if ours:   # our own text: no real addresses
            for ip in set(re.findall(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?!\d|\.\d)", text)):
                try:
                    a = ipaddress.ip_address(ip)
                except ValueError:
                    continue
                if any(a in n and a != n.network_address for n in private) and ip != "10.0.2.2":     # the Android emulator's address for its host
                    issues.append(f"{rel}: private IP address {ip}")
                if a.is_global and not ip.endswith(".0.0.0") and ip not in ("1.1.1.1", "8.8.8.8", "9.9.9.9"):
                    issues.append(f"{rel}: public IP address {ip}")
            for ip in set(re.findall(r"(?<![\w:.])(?:[23][0-9a-fA-F]{3}|[fF][cCdD][0-9a-fA-F]{2})(?::[0-9a-fA-F]{0,4}){2,7}(?![\w:])", text)):
                try:
                    a = ipaddress.ip_address(ip)
                    if a.is_global or a.is_private and a not in ipaddress.ip_network("2001:db8::/32") and a != ipaddress.ip_network("fc00::/7").network_address:
                        issues.append(f"{rel}: {'public' if a.is_global else 'private'} IP address {ip}")
                except ValueError:
                    continue


def same(a, b):
    if a.is_symlink() or b.is_symlink():
        return False
    if a.is_file() or b.is_file():
        return a.is_file() and b.is_file() and a.read_bytes() == b.read_bytes()
    if not a.is_dir() or not b.is_dir():
        return False
    c = filecmp.dircmp(a, b, ignore=["__pycache__"])
    if c.left_only or c.right_only or c.common_funny or c.funny_files:
        return False
    return all(same(a / name, b / name) for name in [*c.common_files, *c.common_dirs])


# On a remote server there is no project folder; the others only show, name or explain such a path.
SYSTEM_TEMP_ALLOWED = ("scripts/sdd-workspace", "remote-server-administration/", "service-deployment/", "references/shared/security-checklist.md", "references/security-checklist.md", "references/testing-skills-with-subagents.md", "using-agent-skills/SKILL.md")
SYSTEM_TEMP = re.compile(r"/tmp\b|\$\{?TMPDIR|%TEMP%|\$env:TEMP|os\.tmpdir|gettempdir|mkdtemp\(\)|TemporaryDirectory\(\)|\$\(mktemp( -d)?\)|\b(OS|system'?s?) temp|temp\w* folder of the system")


def check_temp():
    """Everything temporary belongs in the temp/ folder of the project, never in that of the system."""
    for f in [*sorted((ROOT / "skills").rglob("*")), *sorted((ROOT / "commands").rglob("*")), *sorted((ROOT / "profiles/files").rglob("*"))]:
        rel = f.relative_to(ROOT).as_posix()
        if not f.is_file() or any(a in rel for a in SYSTEM_TEMP_ALLOWED):
            continue
        for n, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            # The immutable upstream review prompt keeps this example. Its entry routes helpers to project-local temp/.
            if (rel.endswith("/references/upstream-fallbacks/superpowers/requesting-code-review/code-reviewer.md")
                    and "`git worktree add /tmp/review-[SHA] [SHA]`" in line):
                continue
            if SYSTEM_TEMP.search(line):
                errors.append(f"{rel}:{n}: uses the temp folder of the system. Use temp/ in the project")


def check_fresh():
    with tempfile.TemporaryDirectory(dir=build.own_temp()) as tmp:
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


def check_executable():
    """A script must be marked as executable in Git, or Linux and macOS refuse to start it directly."""
    if not shutil.which("git"):
        return
    r = subprocess.run(["git", "-C", str(ROOT), "ls-files", "--stage", "-z"], capture_output=True)
    if r.returncode:
        return                  # not a Git checkout, for example a downloaded archive
    script = lambda f: f.is_file() and open(f, "rb").read(2) == b"#!"
    new = subprocess.run(["git", "-C", str(ROOT), "ls-files", "--others", "--exclude-standard", "-z"], capture_output=True).stdout.decode("utf-8").split("\0")
    new = [n for n in new if n and script(ROOT / n) and (os.name == "nt" or not os.access(ROOT / n, os.X_OK))]
    if new:
        print(f"NOTE  {len(new)} new scripts are not in Git yet, for example {new[0]}. After 'git add', run: python scripts/check.py --mark-scripts")
    wrong = []
    for entry in filter(None, r.stdout.decode("utf-8").split("\0")):
        mode, name = entry.split(" ", 1)[0], entry.split("\t", 1)[1]
        file = ROOT / name
        if mode == "100644" and script(file):
            wrong.append(name)
    if wrong:
        errors.append(f"{len(wrong)} scripts are not marked as executable, for example {wrong[0]}. Run: python scripts/check.py --mark-scripts")
    return wrong


def headings(text):
    """[(heading, parent)] of the second and third level, outside code blocks. A heading inside an example is no section."""
    out, parent = [], None
    for _, line in build.outside_fences(text.split("\n")):
        m = re.match(r"(#{1,3}) +(.*?)\s*$", line)
        if m and len(m[1]) == 2:
            parent = m[2]
            out.append((m[2], None))
        elif m and len(m[1]) == 3:
            out.append((m[2], parent))
    return out


LEFT_OUT = "left out: "


def check_abilities():
    """recipes/abilities/<name>.toml: for every section and file of every source of a merged skill, where its ability went.

    [sources."addy/x"]
    "Heading" = "Heading of ours, or a file of ours, or 'left out: why'"      # also stands for its subheadings, unless they are listed
    "@file references/y.md" = "references/y.md"
    "@text" = "..."                                                            # text that stands under no heading
    """
    cfg = build.load_config()
    folder, written = ROOT / "recipes" / "abilities", {s["name"]: s for s in cfg["skill"] if s.get("written")}
    for f in sorted(folder.glob("*.toml")):
        if f.stem not in written:
            errors.append(f"recipes/abilities/{f.name}: there is no merged skill {f.stem}")
    for name, s in sorted(written.items()):
        f = folder / f"{name}.toml"
        if not f.is_file():
            errors.append(f"recipes/abilities/{name}.toml is missing: it says where each part of its sources went")
            continue
        table, skill = tomllib.loads(build.read(f)).get("sources", {}), ROOT / "skills" / name
        declared_pages = [skill / "SKILL.md"]
        if name in cfg["fallbacks"]:
            workflow = skill / "WORKFLOW.md"
            if not workflow.is_file() or "(WORKFLOW.md)" not in build.read(declared_pages[0]):
                errors.append(f"skills/{name}: the router must link to its integrated WORKFLOW.md")
            else:
                declared_pages.append(workflow)
        places = set()
        for page in declared_pages:
            content = build.read(page)
            places.update(h for h, _ in headings(content))
            places.update(re.findall(r"(?m)^# (.+)$", content))
            size = len(content.encode("utf-8"))
            if size > MAX_BYTES:
                errors.append(f"skills/{name}/{page.name} has {size} bytes, more than {MAX_BYTES}: split out detail for on-demand reading")
        keys = [s["base"], *s["donors"]]
        for key in sorted(set(table) ^ set(keys)):
            errors.append(f"recipes/abilities/{name}.toml: {key} is {'not a source of this skill' if key in table else 'not listed'}")
        for key in (k for k in keys if k in table):
            listed, source, used = table[key], ROOT / "sources" / key, set()
            sections = headings(build.read(source / "SKILL.md"))
            wanted = [(h, h if h in listed else p) for h, p in sections] or [("@text", "@text")]
            files = [p.relative_to(source).as_posix() for p in source.rglob("*") if p.is_file() and p.name != "SKILL.md"]
            files = [p for p in files if "references/shared/" not in p or f"@file {p}" in listed]
            for label, entry in [*wanted, *((f"@file {x}", f"@file {x}") for x in sorted(files))]:
                if entry not in listed:
                    errors.append(f"recipes/abilities/{name}.toml: {key}: '{label}' has no place. Where did it go, or why was it left out?")
                used.add(entry)
            for entry, place in listed.items():
                if entry not in used and entry != "@text":
                    errors.append(f"recipes/abilities/{name}.toml: {key} has no '{entry}' any more")
                for part in place.split(" + ") if not place.startswith(LEFT_OUT) else ():
                    if part not in places and not (skill / part).is_file() and not (part.startswith("skill ") and (ROOT / "skills" / part[6:] / "SKILL.md").is_file()):
                        errors.append(f"recipes/abilities/{name}.toml: {key} '{entry}': {part!r} is no heading and no file of the skill")
                if place.startswith(LEFT_OUT) and len(place) < len(LEFT_OUT) + 10:
                    errors.append(f"recipes/abilities/{name}.toml: {key} '{entry}': say why it was left out")


MAX_BYTES = 20_000


def check_nothing_lost():
    """Every line of an upstream skill with one user must be in the skill that is built from it, or be listed in recipes/changed.toml with a reason."""
    cfg = build.load_config()
    bare = lambda line: re.sub(r"[^\w]+", " ", re.sub(r"\]\([^)]*\)", "]", line)).strip().lower()
    texts = lambda folder: [p for p in folder.rglob("*") if p.is_file() and (p.suffix in build.TEXT or not p.suffix)]
    lines = lambda folder: {bare(line) for p in texts(folder) for line in build.read(p).split("\n")}
    built = {s["name"]: lines(ROOT / "skills" / s["name"]) for s in cfg["skill"]}
    shared = set().union(*built.values(), *(lines(ROOT / d) for d in ("commands", "agents", "hooks")))
    users = {}
    rewritten = set()
    for s in cfg["skill"]:
        for key in [s["base"], *s.get("donors", [])]:
            rewritten.add(key) if s.get("written") else users.setdefault(key, []).append(built[s["name"]])
    own_commands = {p.name for p in (build.MERGED / "_commands").glob("*.md")}
    allowed = {x["start"]: x["reason"] for x in tomllib.loads(build.read(ROOT / "recipes" / "changed.toml"))["line"]}
    explained = {}                  # a patch that says why it changes a line needs no second entry
    for patch in (x for x in cfg.get("patch", []) if x.get("why") and x.get("skill")):
        explained.setdefault(next(s["base"] for s in cfg["skill"] if s["name"] == patch["skill"]), set()).update(filter(None, map(bare, patch["old"].split("\n"))))
    used = set()
    for source in build.REPO:
        for p in texts(ROOT / "sources" / source):
            key = f"{source}/{p.relative_to(ROOT / 'sources' / source).parts[0]}"
            if key in cfg["excluded"] or p.name.startswith("session-start") or key.split("/")[1].startswith("_eval"):      # test cases are no skill text
                continue
            if key in rewritten and key not in users or p.parent.name == "_commands" and p.name in own_commands:          # see check_abilities
                continue
            have = set().union(*users[key]) if key in users else shared         # shared: _references, _agents, _commands, _hooks
            for line in build.rename(build.read(p), cfg).split("\n"):
                if bare(line) in have or not bare(line) or any(piece in bare(line) for piece in explained.get(key, ()) if len(piece) > 11 or piece == bare(line)) or p.name == "SKILL.md" and line.startswith(("description:", "disable-model-invocation:")) or p.parent.name == "_commands" and line.startswith("description:"):
                    continue
                start = next((s for s in allowed if line.strip().startswith(s)), None)
                used.add(start)
                if not start:
                    errors.append(f"{p.relative_to(ROOT).as_posix()}: this line is in no built skill: {line.strip()[:120]}")
    for start in allowed.keys() - used:
        warnings.append(f"recipes/changed.toml: no longer needed: {start[:80]}")
    keep = tomllib.loads(build.read(ROOT / "recipes" / "keep.toml"))
    for name, words in keep.items():
        text = " ".join(build.read(p) for p in texts(ROOT / "skills" / name)).lower()
        for word in words["must"]:
            if word.lower() not in text:
                errors.append(f"{name} no longer mentions {word!r}. recipes/keep.toml says that it must")


def our_skills():
    return {d.parent.name for d in (ROOT / "skills").glob("*/SKILL.md")}


def agent_texts():
    """(path, root) of every text an agent reads as an instruction: skills with their side files, commands, personas, protocols."""
    for d in sorted((ROOT / "skills").iterdir()):
        if d.is_dir():
            for p in sorted(d.rglob("*.md")):
                if p.name != "NOTICE.md":
                    yield p, d
    for folder in ("commands", "agents"):
        yield from ((p, ROOT / folder) for p in sorted((ROOT / folder).glob("*.md")))
    yield from ((p, ROOT / "protocols") for p in sorted((ROOT / "protocols").rglob("*.md")))


def check_dependencies():
    """A skill that sends the reader to another one must say so in recipes/needs.toml, or the installer cannot know."""
    cfg = build.load_config()
    names = our_skills()
    for s in cfg["skill"]:
        if s.get("catalog"):
            continue
        declared = {n for k in ("requires", "suggests") for n in cfg["needs"].get(s["name"], {}).get(k, [])}
        for other in sorted(build.mentioned(build.skill_text(ROOT / "skills" / s["name"]), names - {s["name"]}) - declared):
            errors.append(f"{s['name']} names the skill {other}: add it to requires or suggests in recipes/needs.toml")
    for command in cfg["commands"]:
        entry = cfg["command_needs"].get(command, {})
        declared = {build.STARTS[command], *entry.get("requires", []), *entry.get("suggests", [])}
        for other in sorted(build.mentioned(build.read(ROOT / "commands" / f"{command}.md"), names) - declared):
            errors.append(f"command {command} names the skill {other}: add it to requires or suggests in recipes/needs.toml")


EXAMPLE_PATHS = {"scripts/helper.py", "scripts/tool.sh"}      # made-up files that upstream shows while teaching how to write a skill
EXAMPLE_SKILLS = set()                                          # made-up skills in texts that teach how to write one
GONE = {"frontend-design"}                                     # skills that upstream text names and nobody ships


def check_stale():
    """No instruction may send an agent to a skill or a file that is not there."""
    cfg = build.load_config()
    names = our_skills()
    upstream = {p.parent.name for p in (ROOT / "sources").glob("*/*/SKILL.md")}
    protocols = {d.name for d in (ROOT / "protocols").iterdir() if d.is_dir()}      # a protocol may keep a name that the skill lost
    stale = (upstream | set(cfg["rename"]) | GONE) - names - set(cfg["rename_quoted"]) - protocols
    for p, root in agent_texts():
        rel, text = p.relative_to(ROOT).as_posix(), build.read(p)
        parts = p.relative_to(root).parts
        fallback_aliases = {alias for route in cfg["fallbacks"].get(root.name, [])
                            if parts[:4] == ("references", "upstream-fallbacks", *route["source"].split("/"))
                            for alias in route.get("aliases", [])}
        body = "\n".join(line for line in text.split("\n") if not line.startswith("*From "))      # credit lines name the source
        for old in sorted(o for o in stale - fallback_aliases if re.search(rf"`/?{re.escape(o)}`|(?<![\w./}}<-])/{re.escape(o)}(?![\w/-]|\.\w)", body)):
            errors.append(f"{rel}: names `{old}`, which is not a skill here")
        for word in sorted(set(re.findall(r"`([a-z0-9]+(?:-[a-z0-9]+)*)` skill\b|\bskill `([a-z0-9]+(?:-[a-z0-9]+)*)`", body))):
            named = word[0] or word[1]
            if named not in names | protocols | EXAMPLE_SKILLS | fallback_aliases:
                errors.append(f"{rel}: names the skill `{named}`, which does not exist")
        path_refs = re.findall(r"`((?:\.{1,2}/)*(?:references|scripts|prompts|templates)/[\w./-]+(?:#[\w-]+)?)`", text)
        for ref in sorted(set(path_refs) - EXAMPLE_PATHS):
            folders = [p.parent] if ref.startswith(".") else [p.parent, *(f for f in p.parent.parents if f == root or root in f.parents)]
            if not any((f / ref.split("#", 1)[0]).exists() for f in folders):
                errors.append(f"{rel}: names the file `{ref}`, which does not exist")


def check_copies():
    """A file that two skills carry must be the same in both, or they drift apart."""
    cfg = build.load_config()
    home = {s["base"]: s["name"] for s in cfg["skill"]}
    for s in cfg["skill"]:
        for donor in s.get("donors", []):
            if donor not in home or home[donor] == s["name"]:
                continue
            guide = ROOT / "skills" / s["name"] / "references" / "merged" / donor.replace("/", "-")
            for p in sorted(guide.rglob("*")):
                twin = ROOT / "skills" / home[donor] / p.relative_to(guide)
                if p.is_file() and p.name not in ("GUIDE.md", "NOTICE.md") and twin.is_file() and p.read_bytes() != twin.read_bytes():
                    errors.append(f"{p.relative_to(ROOT).as_posix()} differs from {twin.relative_to(ROOT).as_posix()}: patch both or neither")


TOP_CHARS = 8000            # what an agent has certainly read, also after a compaction


def check_contracts(only=None):
    """recipes/contracts.toml: what a merged skill or command must say, where it must say it, and what it must never say."""
    rules = tomllib.loads(build.read(ROOT / "recipes" / "contracts.toml")).get("contract", [])
    picked = [c for c in rules if only is None or c["task"] == only]
    if only and not picked:
        errors.append(f"recipes/contracts.toml has no contract for task {only}")
    for c in picked:
        if "skill" in c:
            f = ROOT / "skills" / c["skill"] / c.get("file", "SKILL.md")
        elif "command" in c:
            f = ROOT / "commands" / f"{c['command']}.md"
        else:
            f = ROOT / c["file"]
        where = f"contract {c['task']}, {f.relative_to(ROOT).as_posix()}"
        if not f.is_file():
            errors.append(f"{where}: the file does not exist")
            continue
        text = build.read(f)
        errors.extend(f"{where}: must say {p!r}" for p in c.get("must", []) if p not in text)
        errors.extend(f"{where}: must say near the top {p!r}" for p in c.get("top", []) if p not in text[:TOP_CHARS])
        errors.extend(f"{where}: must not say {p!r}" for p in c.get("never", []) if p in text)
        places = [text.find(p) for p in c.get("order", [])]
        if -1 in places or places != sorted(places):
            errors.append(f"{where}: these must appear in this order: {c['order']}")
        if "max_bytes" in c and len(text.encode("utf-8")) > c["max_bytes"]:
            errors.append(f"{where}: {len(text.encode('utf-8'))} bytes, more than {c['max_bytes']}")


def check_triggers():
    import evals
    errors.extend(evals.problems())


if __name__ == "__main__":
    if sys.argv[1:] == ["--mark-scripts"]:
        files = check_executable() or []
        for i in range(0, len(files), 50):
            subprocess.run(["git", "-C", str(ROOT), "update-index", "--chmod=+x", "--", *files[i:i + 50]], check=True)
        print(f"marked {len(files)} scripts")
        sys.exit(0)
    steps = (check_executable, check_abilities, check_nothing_lost, check_triggers, check_skills, check_links, check_protocols, check_mentions, check_dependencies, check_stale,
             check_copies, check_contracts, check_leaks, check_fresh, check_credits, check_temp, check_profiles, check_private, check_versions, check_syntax)
    if sys.argv[1:2] == ["--contracts"] and len(sys.argv) == 3:           # only the contracts of one task
        steps = (lambda: check_contracts(sys.argv[2]),)
    for step in steps:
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
