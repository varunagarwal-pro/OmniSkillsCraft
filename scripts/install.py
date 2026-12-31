#!/usr/bin/env python3
"""Install OmniSkillsCraft skills into coding agents. See docs/setup/README.md for examples."""
import argparse, hashlib, json, os, re, shutil, stat, subprocess, sys, tempfile, time, tomllib
from contextlib import contextmanager, nullcontext
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parent.parent
MARKER = ".omniskillscraft.json"
UPDATE_DIR = ".omniskillscraft-updates"
NEW, OLD = ".omniskillscraft-new-", ".omniskillscraft-old-"      # beside the skills, only while one is being replaced
JUNK = {".DS_Store", "Thumbs.db", "desktop.ini"}
DEFAULT_PACKS = "core,quality,knowledge"
TOOLS = {  # tool: (project folder, user folder)
    "claude": (".claude/skills", ".claude/skills"), "codex": (".agents/skills", ".agents/skills"),
    "gemini": (".agents/skills", ".gemini/skills"), "copilot": (".github/skills", ".copilot/skills"),
    "cursor": (".cursor/skills", ".cursor/skills"), "antigravity": (".agents/skills", ".gemini/config/skills"),
    "opencode": (".opencode/skills", ".config/opencode/skills"), "commandcode": (".commandcode/skills", ".commandcode/skills"),
    "kiro": (".kiro/skills", ".kiro/skills"), "cline": (".cline/skills", ".cline/skills"),
    "agents": (".agents/skills", ".agents/skills"),
}
ALIASES = {"vscode": "copilot", "visualstudio": "copilot", "windsurf": "agents", "devin": "agents", "junie": "agents", "zed": "agents"}      # same folders
EXTRAS = {  # tool: [(kind, project folder, user folder, suffix in this repository, suffix when installed)]
    "claude": [("commands", ".claude/commands", ".claude/commands", ".md", ".md"), ("agents", ".claude/agents", ".claude/agents", ".md", ".md")],
    "gemini": [("commands", ".gemini/commands", ".gemini/commands", ".toml", ".toml"), ("agents", ".gemini/agents", ".gemini/agents", ".md", ".md")],
    "opencode": [("commands", ".opencode/commands", ".config/opencode/commands", ".md", ".md"), ("agents", ".opencode/agents", ".config/opencode/agents", ".md", ".md")],
    "copilot": [("commands", ".github/prompts", None, ".md", ".prompt.md"), ("agents", ".github/agents", None, ".md", ".agent.md")],
}
LOCKABLE = {"claude", "codex", "opencode", "agents"}
OPENCODE_MANUAL_LOCK_VERSION = "2.7.0"
LOCK = ["disable-model-invocation: true", "triggers: [user]"]      # Claude Code and supported OpenCode read the first, Devin reads the second
POLICY = "policy:\n  allow_implicit_invocation: false\n"             # the same for Codex, in agents/openai.yaml
failed = False


def problem(text):
    global failed
    failed = True
    print(f"  ERROR  {text}")


def index():
    return json.loads((ROOT / "skills" / "index.json").read_text(encoding="utf-8"))


def usable(name):
    """A plain folder name that works on every system."""
    device = re.fullmatch(r"(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?", name)
    return bool(re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_. -]{0,99}", name)) and name[-1] not in ". " and not device


def check_names(packs, skills, also=()):
    data = index()
    known = {s["name"] for s in data["skills"]} | set(also)
    bad = [p for p in packs if p != "all" and p not in data["packs"]] + [s for s in skills if s not in known]
    if bad:
        sys.exit(f"unknown pack or skill: {', '.join(bad)} (try --list)")


def select(packs, extra):
    data = index()
    return complete({s["name"] for s in data["skills"] if s["pack"] in packs or "all" in packs} | set(extra))


def complete(names, profiles=()):
    """The chosen skills, and everything they cannot work without: what they require or link to, and what their commands require."""
    data = index()
    requires = {s["name"]: s.get("requires", []) for s in data["skills"]}
    chosen = set(names)
    for profile in profiles:
        for name in list(chosen):
            chosen.update(profile.get("requires", {}).get(name, []))
    todo = list(chosen)

    def add(name):
        if name in requires and name not in chosen:
            chosen.add(name)
            todo.append(name)

    while todo:
        skill = todo.pop()
        for name in requires.get(skill, []):
            add(name)
        for command in data["commands"].values():
            if command["skill"] == skill:
                for name in command.get("requires", []):
                    add(name)
        for md in (ROOT / "skills" / skill).rglob("*"):     # sibling skills that it links to
            if md.suffix in (".md", ".sh") or (md.is_file() and not md.suffix):
                for name in re.findall(r"\.\./([a-z0-9-]+)/", md.read_text(encoding="utf-8", errors="ignore")):
                    add(name)
    return sorted(chosen)


def suggested(names, present):
    """Skills that the named ones point to and that are not installed here."""
    data = index()
    mine = {n for s in data["skills"] if s["name"] in names for n in s.get("suggests", [])}
    mine |= {n for c in data["commands"].values() if c["skill"] in names for n in c.get("suggests", [])}
    return sorted(mine - set(present))


def load_profile(name):
    path = ROOT / "profiles" / f"{name}.toml"
    if not re.fullmatch(r"[a-z0-9-]+", name) or not path.exists():
        sys.exit(f"unknown profile: {name}. If this folder still remembers an old one, add --no-profile")
    return tomllib.loads(path.read_text(encoding="utf-8")) | {"name": name}


def after_frontmatter(text, block):
    m = re.match(r"^(---\n.*?\n---\n)(.*)$", text, re.S)
    return f"{m[1]}\n{block}\n{m[2]}" if m else f"{block}\n\n{text}"


# --- files

def exists(path):
    return path.exists() or path.is_symlink()


def remove(path):
    def writable(func, p, _):        # Windows refuses to delete read-only files
        os.chmod(p, stat.S_IWRITE)
        func(p)
    if path.is_symlink() or path.is_file():
        if not path.is_symlink():
            os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path, **({"onexc": writable} if sys.version_info >= (3, 12) else {"onerror": writable}))


def digest(path):
    """Fingerprint of an installed item, to notice when the user has changed it."""
    if path.is_symlink():
        return "link:" + os.readlink(path)
    h = hashlib.sha256()        # the same on every system: fixed order, and Git may change line endings
    for p in sorted(path.rglob("*"), key=lambda p: p.relative_to(path).as_posix()) if path.is_dir() else [path]:
        if "__pycache__" in p.parts or p.name in JUNK:
            continue
        h.update(p.relative_to(path).as_posix().encode() + b"\0")
        if p.is_symlink():
            h.update(os.readlink(p).encode())
        elif p.is_file():
            h.update(hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).digest())
    return h.hexdigest()


def redirected(path):
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def fingerprint(path):
    """Match exact content and permissions, including local additions ignored by older receipts."""
    if path.is_symlink():
        return "link:" + os.readlink(path)
    h = hashlib.sha256()

    def visit(item):
        if redirected(item):
            raise ValueError(f"{item} is a link inside a copied item")
        mode = item.stat().st_mode
        h.update(os.fsencode(item.relative_to(path).as_posix()) + b"\0" + str(mode).encode() + b"\0")
        if stat.S_ISDIR(mode):
            for child in sorted(item.iterdir()):
                visit(child)
        elif stat.S_ISREG(mode):
            h.update(hashlib.sha256(item.read_bytes()).digest())
        else:
            raise ValueError(f"{item} is not a regular file or directory")

    visit(path)
    return "exact:" + h.hexdigest()


def receipt(path):
    normalized = digest(path)
    return normalized if path.is_symlink() else f"{fingerprint(path)}|{normalized}"


def matches(path, recorded, *, exact=False):
    if not isinstance(recorded, str) or not recorded:
        return False
    try:
        if recorded.startswith("exact:"):
            literal, _, normalized = recorded.partition("|")
            return fingerprint(path) == literal if exact else digest(path) == normalized
        return digest(path) == recorded
    except ValueError:
        return False


def copy_item(src, target, *, installing=False):
    if src.is_dir():
        ignore = shutil.ignore_patterns("__pycache__", "*.pyc", ".git", *JUNK) if installing else None
        shutil.copytree(src, target, ignore=ignore)
    else:
        shutil.copy2(src, target)


def rename(old, new):
    """On Windows a virus scanner or indexer may hold a new file for a moment."""
    for wait in (0.1, 0.3, 0.6, 1, 0):
        try:
            return os.replace(old, new)
        except PermissionError:
            if not wait:
                raise
            time.sleep(wait)


def backup(target):
    place = target.parent.parent / "omniskillscraft-backup" / f"{target.name}-{time.time_ns()}"
    print(f"  backup {target} -> {place}")
    place.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(target), str(place))


def retire(target, known_digest):
    """Take an item of ours away. If its content is not what was installed, keep a backup."""
    if not exists(target):
        return
    if matches(target, known_digest):
        old = target.with_name(OLD + target.name)
        remove(old)
        rename(target, old)     # fails as a whole when a file is open in another program, so nothing is half deleted
        try:
            remove(old)
        except OSError as e:
            print(f"  could not delete {old}: {e}. The next run tries again")
    else:
        print(f"  CHANGED {target} was edited after it was installed")
        backup(target)


# --- what this installer put in a folder

def read_state(dest):
    """{"items": {name: [tools]}, "digests": {name: text}, "profiles": [], "lock": bool, "private": [names], "protocols": bool}

    The file lies in the user's project and may come from someone else, so no name in it may lead outside the folder.
    """
    empty = {"items": {}, "digests": {}, "profiles": [], "lock": False, "private": [], "protocols": False}
    marker = dest / MARKER
    if not marker.exists():
        return empty
    try:
        raw = json.loads(marker.read_text(encoding="utf-8"))
        items = {n: [t for t in tools if t in TOOLS] for n, tools in raw.get("items", {}).items()}
        state = empty | {"digests": dict(raw.get("digests", {})), "lock": raw.get("lock") is True, "protocols": raw.get("protocols") is True,
                         "profiles": [p for p in raw.get("profiles", []) if isinstance(p, str)],
                         "private": [p for p in raw.get("private", []) if isinstance(p, str) and p in items]}
    except (ValueError, AttributeError, TypeError):
        sys.exit(f"{marker} is damaged. Move it away and run the installer again.")
    for name, tools in items.items():
        if usable(name):
            state["items"][name] = tools
        else:
            print(f"  IGNORED unsafe name in {marker}: {name!r}")
    return state


def save_json(path, data):
    # Use a new file instead of truncating a potentially shared or linked path.
    stream = tempfile.NamedTemporaryFile(dir=path.parent, prefix=".omniskillscraft-", delete=False)
    fresh = Path(stream.name)
    try:
        with stream:
            stream.write((json.dumps(data, indent=2) + "\n").encode("utf-8"))
        rename(fresh, path)
    finally:
        fresh.unlink(missing_ok=True)


def write_state(dest, state):
    marker = dest / MARKER
    if state["items"]:
        dest.mkdir(parents=True, exist_ok=True)
        save_json(marker, state)
    else:
        marker.unlink(missing_ok=True)


def release(dest, state, tools, names, dry_run):
    """Drop these tools' claim on the names. An item goes only when no other tool still claims it."""
    for name in sorted(names):
        claims = [c for c in state["items"][name] if c not in tools]
        if claims:
            state["items"][name] = claims
            continue
        print(f"  {'would remove' if dry_run else 'remove'} {dest / name}")
        if not dry_run:
            try:
                retire(dest / name, state["digests"].get(name))
            except OSError as e:
                problem(f"{name}: {e}")
                continue
        del state["items"][name]
        state["digests"].pop(name, None)
        if name in state["private"]:
            state["private"].remove(name)
    if not dry_run and dest.exists():
        write_state(dest, state)


def put(name, src, dest, state, tools, args, edit=None, private=False):
    """Install or update one item. It is prepared beside its place and swapped in when complete."""
    target, owned = dest / name, name in state["items"]
    a, b = src.resolve(), target.resolve()
    if src.is_dir() and not target.is_symlink() and (a == b or a in b.parents or b in a.parents):
        return problem(f"{name}: the source and the installed skill are the same folder")
    if exists(target) and not owned and not args.force and (args.dry_run or edit or args.link or digest(target) != digest(src)):
        print(f"  SKIP   {target} exists and was not installed by this script (use --force)")
        return False
    if args.dry_run:
        print(f"  would install {target}")
        state["items"].setdefault(name, []).extend(t for t in tools if t not in state["items"].get(name, []))
        return True
    new = dest / (NEW + name)
    try:
        dest.mkdir(parents=True, exist_ok=True)
        remove(new)
        linked = False
        if args.link and not edit:
            try:
                new.symlink_to(a, target_is_directory=src.is_dir())
                linked = True
            except OSError:           # Windows without Developer Mode
                print(f"  cannot create a symlink, copying instead: {name}")
        if not linked:
            copy_item(src, new, installing=True)
            if edit:
                edit(new)
        fresh = receipt(new)
        if exists(target):
            if matches(target, fresh):       # up to date, or left over from an interrupted run
                remove(new)
                prior = state["digests"].get(name)
                fresh = prior if matches(target, prior) and prior.startswith("exact:") else receipt(target)
            elif owned and matches(target, state["digests"].get(name)):
                old = dest / (OLD + name)
                remove(old)
                rename(target, old)
                try:
                    rename(new, target)
                except OSError:
                    rename(old, target)       # the installed one comes back
                    raise
                try:
                    remove(old)
                except OSError as e:
                    print(f"  could not delete {old}: {e}. The next run tries again")
            else:
                retire(target, state["digests"].get(name)) if owned else backup(target)
        if exists(new):
            rename(new, target)
        state["items"][name] = sorted(set(state["items"].get(name, [])) | set(tools))
        state["digests"][name] = fresh
        state["private"] = sorted(set(state["private"]) - {name} | ({name} if private else set()))
        write_state(dest, state)          # after every item, so that an interruption loses nothing
    except (OSError, shutil.Error, ValueError) as e:
        try:
            remove(new)
        except OSError:
            pass
        return problem(f"{name}: {e}")
    return True


def tidy(dest, dry_run):
    """Remove what an interrupted run left behind."""
    for p in [*dest.glob(NEW + "*"), *dest.glob(OLD + "*")] if dest.is_dir() and not dry_run else []:
        try:
            if p.name.startswith(OLD) and not exists(dest / p.name.removeprefix(OLD)):
                rename(p, dest / p.name.removeprefix(OLD))         # stopped between the two renames
                continue
            remove(p)
        except OSError as e:
            print(f"  could not delete {p}: {e}")


# --- options that change a skill or command

def opencode_lock_error(chosen_version):
    """An OpenCode version must be known to enforce the manual-only metadata."""
    supported = OPENCODE_MANUAL_LOCK_VERSION
    executable = shutil.which("opencode") or shutil.which("opencode2")
    detected = None
    if executable:
        try:
            result = subprocess.run([executable, "--version"], check=True, capture_output=True,
                                    text=True, encoding="utf-8", errors="replace", timeout=5)
            version = re.fullmatch(r"(?:OpenCode\s+)?v?(\d+\.\d+\.\d+(?:[-+][\w.+-]+)?)", result.stdout.strip(), re.I)
            if version:
                detected = version[1]
        except (OSError, subprocess.SubprocessError):
            pass
        if not detected:
            return f"OpenCode --lock-manual requires version {supported}. Could not read the version of {executable}."
        if chosen_version and detected != chosen_version:
            return f"OpenCode on PATH is {detected}, which disagrees with --opencode-version {chosen_version}."
    version = detected or chosen_version
    if not version:
        return (f"OpenCode --lock-manual requires version {supported}. No OpenCode CLI was found on PATH. "
                f"For an offline install targeting that release, pass --opencode-version {supported}.")
    if version != supported:
        return f"OpenCode --lock-manual is supported on {supported}. Version {version} is unsupported."
    return None


def manual_lock(args, state):
    return args.lock_manual or (state["lock"] and not args.no_profile)


def edit_text(path, change):
    path.write_text(change(path.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")


def skill_editor(name, profiles, locked, note=""):
    applies = [p for p in profiles if name in p["skills"]]
    if not applies and not note and not locked:
        return None

    def edit(folder):
        for p in applies:
            for r in p.get("replace", []):
                if r["skill"] == name:
                    edit_text(folder / r["file"], lambda t: t.replace(r["old"], r["new"], 1))
            for skill, rel in p.get("files", []):
                if skill == name:
                    (folder / rel).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(ROOT / "profiles" / "files" / skill / rel, folder / rel)
            block = "\n".join(x for x in (p["override"].strip(), p.get("extra", {}).get(name, "").strip()) if x)
            edit_text(folder / "SKILL.md", lambda t: after_frontmatter(t, block + "\n"))
        if note:
            edit_text(folder / "SKILL.md", lambda t: after_frontmatter(t, note + "\n"))
        if locked:              # only on request: it then starts when its name is called, and never by itself
            edit_text(folder / "SKILL.md", lambda t: re.sub(r"\A(---\n.*?\n)(---\n)", lambda m: m[1] + "".join(f"{line}\n" for line in LOCK) + m[2], t, count=1, flags=re.S))
            if (folder / "agents" / "openai.yaml").exists():
                edit_text(folder / "agents" / "openai.yaml", lambda t: t.rstrip("\n") + "\n" + POLICY)
    return edit


def agent_editor(tool):
    """OpenCode takes a file in its agents folder for a main agent, unless it says otherwise."""
    if tool != "opencode":
        return None
    return lambda path: edit_text(path, lambda t: t.replace("\n---\n", "\nmode: subagent\n---\n", 1))


def command_editor(name, profiles):
    applies = [p for p in profiles if name in p["commands"]]
    if not applies:
        return None

    def edit(path):
        for p in applies:
            block = p["override"].strip()
            if path.suffix == ".toml":
                edit_text(path, lambda t: re.sub(r'(?m)^prompt = "', lambda m: m[0] + json.dumps(block)[1:-1] + "\\n\\n", t))
            else:
                edit_text(path, lambda t: after_frontmatter(t, block + "\n"))
    return edit


# --- protocols: binding rules, installed only with --protocols

def protocol_folder(base):
    return base / ".agents" / "protocols"


def protocol_file(base, name):
    """The file of an installed protocol. One that the user wrote may be called SKILL.md."""
    return next((f for f in (protocol_folder(base) / name / n for n in ("PROTOCOL.md", "SKILL.md")) if f.is_file()), None)


def protocol_sources():
    return sorted(p.parent for p in (ROOT / "protocols").glob("*/PROTOCOL.md"))


def protocol_bindings():
    return tomllib.loads((ROOT / "protocols" / "protocols.toml").read_text(encoding="utf-8"))["skills"]


def protocol_entry_blocked(folder, managed):
    """Decide whether a missing entry needs the user to clear an occupied path."""
    try:
        info = folder.lstat()
    except FileNotFoundError:
        return False
    except NotADirectoryError:
        return True
    return (not managed or not stat.S_ISDIR(info.st_mode)
            or bool(getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
            or exists(folder / "PROTOCOL.md") or exists(folder / "SKILL.md"))


def protocol_registry_problem(registry):
    for folder in (registry.parent, registry):
        if exists(folder) and not folder.is_dir():
            return f"{folder} must be a directory. Please move the registry obstruction before reinstalling."
    return None


def protocol_in_use(base, column, updated=None):
    updated = updated or {}
    for dest in {base / folders[column] for folders in TOOLS.values()}:
        state = updated[dest] if dest in updated else read_state(dest)
        if state["protocols"] and any(state["items"].values()):
            return True
    return False


def protocol_note(base, dest, skill, dry_run):
    links = []
    for name in protocol_bindings().get(skill, []):
        file = protocol_file(base, name) or (protocol_folder(base) / name / "PROTOCOL.md" if dry_run else None)
        if file:
            links.append(f"[{name}]({Path(os.path.relpath(file, dest / skill)).as_posix()})")
    return f"> **Binding protocol:** read {' and '.join(links)} in full first and follow it. Where it differs from the text below, the protocol wins." if links else ""


def install_protocols(base, tools, args):
    """Install missing protocols and restore missing managed entry files in place."""
    dest = protocol_folder(base)
    print(f"protocols: {dest}")
    if obstruction := protocol_registry_problem(dest):
        problem(obstruction)
        return
    tidy(dest, args.dry_run)
    state, once = read_state(dest), argparse.Namespace(dry_run=args.dry_run, force=False, link=False)       # never a link: the user edits them
    for src in protocol_sources():
        name = src.name
        if exists(dest / name):
            if not protocol_file(base, name):
                folder = dest / name
                entry = folder / "PROTOCOL.md"
                if protocol_entry_blocked(folder, name in state["items"]):
                    problem(f"{folder} is occupied without PROTOCOL.md or SKILL.md. Supply the entry file or move the folder before reinstalling.")
                    continue
                print(f"  {'WOULD RESTORE' if args.dry_run else 'RESTORE'} {entry}")
                if not args.dry_run:
                    try:
                        with tempfile.TemporaryDirectory(prefix=".protocol-repair-", dir=dest) as scratch:
                            staged = Path(scratch) / entry.name
                            shutil.copyfile(src / entry.name, staged)
                            os.link(staged, entry)
                    except OSError as error:
                        problem(f"{entry}: could not restore the missing entry: {error}")
                        continue
            elif digest(dest / name) != digest(src):
                print(f"  KEEP   {dest / name} is yours and was not changed. Ours: {src}")
            if name in state["items"]:
                state["items"][name] = sorted(set(state["items"][name]) | set(tools))
        else:
            put(name, src, dest, state, tools, once)
    if not args.dry_run:
        write_state(dest, state) if state["items"] else None
        blank = [p.name for p in sorted(dest.iterdir()) if (f := protocol_file(base, p.name)) and "<vault>" in f.read_text(encoding="utf-8", errors="ignore")]
        if blank:
            print(f"  FILL IN the placeholders of: {', '.join(blank)}. Do not publish them afterwards")


def available_commands(tool, base, column, skills, present, commands, explain=False):
    """Commands whose primary skill we manage and whose dependencies are present."""
    have = set()                                    # a new requirement never takes an existing command away
    for kind, *folders, _, new_suffix in EXTRAS.get(tool, []):
        if kind == "commands" and folders[column]:
            have = {n.removesuffix(new_suffix) for n, claims in read_state(base / folders[column])["items"].items() if tool in claims}
    wanted = {}
    for c, v in commands.items():
        if v["skill"] not in skills:
            continue
        lacking = sorted(set(v.get("requires", [])) - present)
        file = v["gemini"] if tool == "gemini" else c
        if file in have or not lacking and v["skill"] in present:
            wanted[c] = v
        if lacking and explain and EXTRAS.get(tool):
            print(f"  NOTE   /{file} needs {', '.join(lacking)}, not installed here: {'it may not finish without them' if file in have else 'it was not installed'} (add with --skill)")
    return wanted


def accessory_names(kind, tool, commands):
    if kind == "commands":
        return {v["gemini"] if tool == "gemini" else c: c for c, v in commands.items()}
    return {a: a for v in commands.values() for a in v["agents"]}


def install_extras(tool, base, column, skills, profiles, args):
    """Commands whose skill is installed, and the reviewer agents that those commands start. An uninstall only removes."""
    folder = base / TOOLS[tool][column]
    on_disk = {d.name for d in folder.iterdir() if (d / "SKILL.md").is_file()} if folder.is_dir() else set()
    present = on_disk | (skills if args.dry_run else set())
    wanted = available_commands(tool, base, column, skills, present, index()["commands"], not args.uninstall)
    for kind, *folders, suffix, new_suffix in EXTRAS.get(tool, []):
        if not folders[column]:
            continue
        dest = base / folders[column]
        tidy(dest, args.dry_run)
        state = read_state(dest)
        names = accessory_names(kind, tool, wanted)
        release(dest, state, [tool], [n for n in state["items"] if n not in {k + new_suffix for k in names}], args.dry_run)
        if args.uninstall:
            continue
        done = sum(bool(put(n + new_suffix, ROOT / kind / (n + suffix), dest, state, [tool], args,
                            command_editor(c, profiles) if kind == "commands" else agent_editor(tool))) for n, c in sorted(names.items()))
        if done:
            print(f"  {done} {kind} in {dest}")


# --- guards: a check that runs before every tool call, installed only with --guards

PYTHON = "python" if os.name == "nt" else "python3"
GUARD = ".agents/guards/guard.py"
CODEX_WINDOWS = ("python -c \"import runpy,subprocess,sys;r=subprocess.run(['git','rev-parse','--show-toplevel'],capture_output=True,text=True).stdout.strip();"
                 f"sys.argv=['guard.py','codex'];import os;p=r+'/{GUARD}';os.path.exists(p) or sys.exit(2);runpy.run_path(p,run_name='__main__')\"")       # it may start in a subfolder. Exit code 2 blocks


def guard_settings(tool):
    """(settings file, what must be in it, why it is limited) for each app whose documentation describes such a hook."""
    if tool == "claude":
        run = {"type": "command", "command": PYTHON, "args": ["${CLAUDE_PROJECT_DIR}/" + GUARD, "claude"], "timeout": 30}
        return ".claude/settings.json", {"hooks": {
            "PreToolUse": [{"matcher": "Bash|PowerShell|Read|Grep|Edit|MultiEdit|Write|NotebookEdit", "hooks": [run | {"onFailure": "block"}]}],
            "PostToolUse": [{"matcher": "Bash|PowerShell", "hooks": [run]}], "PostToolUseFailure": [{"matcher": "Bash|PowerShell", "hooks": [run]}]}}, ""
    if tool == "copilot":
        run = {"type": "command", "command": f"{PYTHON} {GUARD} copilot", "cwd": ".", "timeoutSec": 30}
        return ".github/hooks/guards.json", {"version": 1, "hooks": {"preToolUse": [run]}}, "Copilot in Visual Studio does not document hooks, so nothing is guarded there"
    if tool == "antigravity":
        return ".agents/hooks.json", {"guards": {
            "PreToolUse": [{"matcher": "run_command|read_file|write_file|edit_file", "hooks": [{"type": "command", "command": f"{PYTHON} guards/guard.py antigravity", "timeout": 30}]}]}}, "Antigravity continues if the guard cannot start"
    if tool == "codex":
        return ".codex/hooks.json", {"hooks": {"PreToolUse": [{"matcher": "Bash|apply_patch|Edit|Write", "hooks": [
            {"type": "command", "command": f'{PYTHON} "$(git rev-parse --show-toplevel)/{GUARD}" codex', "commandWindows": CODEX_WINDOWS, "timeout": 30}]}]}}, "Codex cannot ask, so the guard refuses. Codex runs it only after you have trusted it"
    return None


def merge(have, add, script="guards/guard.py"):
    """Add what is missing. Nothing of the user's is changed or removed, and an entry that runs `script` already stays as it is."""
    for key, value in add.items():
        if isinstance(value, (dict, list)) and have.get(key) is None:
            have[key] = type(value)()
        if isinstance(value, (dict, list)) and not isinstance(have[key], type(value)):
            raise ValueError(f"{key} has an unexpected form")
        if isinstance(value, dict):
            merge(have[key], value, script)
        elif isinstance(value, list):
            for v in value:
                mine = next((h for h in have[key] if script in json.dumps(h)), None)
                if mine is None:
                    have[key].append(v)
                elif isinstance(mine, dict) and mine.get("matcher") != v.get("matcher"):
                    guard = script == "guards/guard.py"
                    print(f"  NOTE   {key} runs {'the guard' if guard else script} already, but for {mine.get('matcher')!r}. "
                          + (f"For full protection change it to {v['matcher']!r}" if guard else f"Ours would use {v.get('matcher')!r}"))
        else:
            have.setdefault(key, value)
    return have


def change_settings(project, rel, wanted, script, what, dry_run, copy=".before-guards"):
    """Merge `wanted` into a settings file of the project; a copy of the old file is kept the first time."""
    file = project / rel
    try:
        old = json.loads(file.read_text(encoding="utf-8-sig")) if file.exists() else {}
        if not isinstance(old, dict):
            raise ValueError("it is not a JSON object")
        new = merge(json.loads(json.dumps(old)), wanted, script)
    except ValueError as e:
        return problem(f"{rel} was not changed ({e}). Add this yourself:\n{json.dumps(wanted, indent=2)}")
    if old.get("disableAllHooks"):
        problem(f"{rel} contains disableAllHooks, so no hook can run. Remove it if you want {what}")
    if new == old:
        print(f"  OK     {rel} runs it already")
        return
    print(f"  {'WOULD CHANGE' if dry_run else 'CHANGE'} {rel}: {what}")
    if not dry_run:
        file.parent.mkdir(parents=True, exist_ok=True)
        if file.exists() and not file.with_name(file.name + copy).exists():
            shutil.copyfile(file, file.with_name(file.name + copy))
        file.write_text(json.dumps(new, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


NOTE_SCRIPT = ".agents/start_note.py"


def note_settings(tool):
    """(settings file, what must be in it) for the apps whose documentation says that a session-start hook can add text."""
    if tool == "claude":
        run = {"type": "command", "command": PYTHON, "args": ["${CLAUDE_PROJECT_DIR}/" + NOTE_SCRIPT], "timeout": 10}
        return ".claude/settings.json", {"hooks": {"SessionStart": [{"matcher": "startup|clear|compact", "hooks": [run]}]}}
    if tool == "codex":
        # Codex may start in a subfolder, and a project need not be a Git repository: look upwards for the script
        find = (f"import pathlib,runpy;d=pathlib.Path.cwd();p=next((q/'{NOTE_SCRIPT}' for q in (d,*d.parents) if (q/'{NOTE_SCRIPT}').is_file()),None);"
                "p and runpy.run_path(str(p),run_name='__main__')")
        run = {"type": "command", "command": f'python3 -c "{find}"', "commandWindows": f'python -c "{find}"', "timeout": 10}
        return ".codex/hooks.json", {"hooks": {"SessionStart": [{"hooks": [run]}]}}
    return None


def install_note(project, tools, dry_run):
    src, file = ROOT / "templates" / "start_note.py", project / NOTE_SCRIPT
    print(f"start-up note: {file}")
    supported = [t for t in tools if note_settings(t)]
    for tool in (t for t in tools if t not in supported):
        print(f"  NONE   {tool}: no documented session-start hook is set up for it, so it gets no note")
    if not supported:
        return
    if file.exists() and file.read_bytes().replace(b"\r\n", b"\n") != src.read_bytes().replace(b"\r\n", b"\n"):
        print(f"  KEEP   {file.name} is yours and was not changed, and it was not set to run. Ours: {src}")
        return
    if not file.exists():
        print(f"  {'WOULD ADD' if dry_run else 'ADD'}  {file.name}")
        if not dry_run:
            file.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, file)
    for tool in supported:
        rel, wanted = note_settings(tool)
        change_settings(project, rel, wanted, NOTE_SCRIPT, "add the note when a session starts", dry_run, ".before-start-note")
        if tool == "codex":
            print("         Codex runs it only after you have trusted it")


def install_guards(project, tools, dry_run):
    dest = project / ".agents" / "guards"
    print(f"guards: {dest}")
    for name in ("guard.py", "shell.py", "guards.toml", "pre-commit"):
        src, file = ROOT / "guards" / name, dest / name
        if file.exists() and file.read_bytes().replace(b"\r\n", b"\n") != src.read_bytes().replace(b"\r\n", b"\n"):
            print(f"  KEEP   {name} exists and differs. Compare it with {src}")
        elif not file.exists():
            print(f"  {'WOULD ADD' if dry_run else 'ADD'}  {name}")
            if not dry_run:
                dest.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, file)
                if name in ("guard.py", "pre-commit"):
                    file.chmod(0o755)
    for tool in tools:
        found = guard_settings(tool)
        if not found:
            print(f"  NONE   {tool}: no confirmed way to run a guard, so nothing is guarded there")
            continue
        rel, wanted, limit = found
        change_settings(project, rel, wanted, "guards/guard.py", "run the guard before a tool", dry_run)
        if limit:
            print(f"         {limit}")
    print(f"  For Git, too:  git config core.hooksPath .agents/guards     (only if this project has no other Git hooks)\n  Restart the agent, then try: ask it to run \"git commit --allow-empty -m test\". It must ask you first.")


def agents_md(project, tools, dry_run, protocols=False):
    """Create a starter AGENTS.md (or pointer to .agents/AGENTS.md). An existing file belongs to the user and is never changed."""
    nested = not (project / "AGENTS.md").is_file() and (project / ".agents" / "AGENTS.md").is_file()
    target = ".agents/AGENTS.md" if nested else "AGENTS.md"
    rules = ROOT / "templates" / "protocol-rules.md"
    if nested:
        files = {"AGENTS.md": f"Read and follow `{target}` in the root of this repository.\n"}
    else:
        files = {"AGENTS.md": (ROOT / "templates" / "AGENTS.md").read_text(encoding="utf-8")}
        if protocols:
            files["AGENTS.md"] += "\n" + rules.read_text(encoding="utf-8")
    if {"claude", "all"} & set(tools):
        files["CLAUDE.md"] = f"@{target}\n"
    if {"copilot", "all"} & set(tools):
        files[".github/copilot-instructions.md"] = f"Read and follow `{target}` in the root of this repository.\n"
    for name, text in files.items():
        path = project / name
        if exists(path):
            print(f"  KEEP   {path} is yours and was not changed")
            if name == "AGENTS.md" and protocols:
                print(f"         The protocols refer to rules in it. Copy what you need from {rules}")
            if name == "CLAUDE.md" and path.is_file() and "@AGENTS.md" not in path.read_text(encoding="utf-8", errors="ignore"):
                print("         It does not load AGENTS.md. Add the line @AGENTS.md to it if you want that.")
            if name == ".github/copilot-instructions.md" and path.is_file() and "AGENTS.md" not in path.read_text(encoding="utf-8", errors="ignore"):
                print("         It does not point to AGENTS.md. Add a line telling Copilot to read and follow it if you want that.")
        else:
            print(f"  {'would create' if dry_run else 'create'} {path}")
            if not dry_run:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8", newline="\n")


def check_digests(dest, items, recorded):
    """Report drift from installation and any paths that could not be checked."""
    drift = 0
    for name in sorted(items):
        expected = recorded.get(name)
        try:
            if not expected:
                print(f"  UNVERIFIED {name}: no installed fingerprint recorded")
            elif not matches(dest / name, expected):
                print(f"  CHANGED {name}: edited after it was installed")
            else:
                continue
        except (OSError, ValueError) as e:
            print(f"  UNVERIFIED {name}: could not read the installed content ({e})")
        drift += 1
    return drift


def check_installed(args):
    """Report missing and changed install items; strict checks also fail on drift."""
    problems = found = 0
    data = index()
    requires = {s["name"]: s.get("requires", []) for s in data["skills"]}
    checked_opencode_lock = False
    for scope, base, column in (("project", args.project, 0), ("user", Path.home(), 1)):
        folders = {}
        for tool in TOOLS:
            if not args.tool or "all" in args.tool or tool in args.tool:
                folders.setdefault(base / TOOLS[tool][column], []).append(tool)
        for dest, tools in folders.items():
            state = read_state(dest)
            if not state["items"]:
                continue
            found += 1
            missing = [n for n in state["items"] if not (dest / n / "SKILL.md").is_file()]
            extra = [d.name for d in dest.iterdir() if (d / "SKILL.md").exists() and d.name not in state["items"] and not d.name.startswith((NEW, OLD))]
            print(f"{scope}: {dest}\n  for {', '.join(tools)}\n  {len(state['items'])} from OmniSkillsCraft, {len(extra)} others" + (f", profile: {', '.join(state['profiles'])}" if state["profiles"] else ""))
            if "opencode" in tools and state["lock"] and not checked_opencode_lock:
                checked_opencode_lock = True
                if error := opencode_lock_error(args.opencode_version):
                    print(f"  UNSUPPORTED {error} Reinstall with --no-profile to clear the saved lock.")
                    problems += 1
            there = {d.name for d in dest.iterdir() if (d / "SKILL.md").is_file()}
            lacking = {n: [r for r in requires.get(n, []) if r not in there] for n in state["items"] if n not in missing}
            for n in missing:
                print(f"  MISSING {n}: run the installer again")
            for n, needs in lacking.items():
                if needs:
                    print(f"  INCOMPLETE {n} needs {', '.join(needs)}: add with --skill")
            problems += len(missing) + sum(map(bool, lacking.values()))
            if "opencode" in tools and state["lock"]:
                for name, claims in state["items"].items():
                    if "opencode" not in claims or name not in there or name in state["private"]:
                        continue
                    if not (ROOT / "skills" / name / ".manual-only").is_file():
                        continue
                    try:
                        text = (dest / name / "SKILL.md").read_text(encoding="utf-8")
                        header = text.split("\n---\n", 1)[0].splitlines() if text.startswith("---\n") else []
                    except (OSError, UnicodeError):
                        header = []
                    if LOCK[0] not in header:
                        print(f"  INCOMPLETE {name}: OpenCode manual-only metadata is missing or unreadable. Run the installer again.")
                        problems += 1
            if state["protocols"]:
                for name in set(state["items"]) - set(state["private"]) - set(missing):
                    note = protocol_note(base, dest, name, dry_run=False)
                    if note and note not in (dest / name / "SKILL.md").read_text(encoding="utf-8", errors="replace").splitlines():
                        print(f"  INCOMPLETE {name}: its installed protocol binding is absent or stale. Run the installer again.")
                        problems += 1
            drift = check_digests(dest, set(state["items"]) - set(missing), state["digests"])
            checked = set()
            for tool in tools:
                claims = {n for n, owners in state["items"].items() if tool in owners}
                wanted = available_commands(tool, base, column, claims, there, data["commands"])
                for kind, *places, _, suffix in EXTRAS.get(tool, []):
                    if places[column]:
                        extras = base / places[column]
                        accessory = read_state(extras)
                        items = {n for n, owners in accessory["items"].items() if tool in owners}
                        items.update(n + suffix for n in accessory_names(kind, tool, wanted))
                        if kind == "commands":
                            for name, command in data["commands"].items():
                                alias = command["gemini"] if tool == "gemini" else name
                                absent = sorted((set(command.get("requires", [])) | {command["skill"]}) - there)
                                if alias + suffix in items and absent:
                                    print(f"  INCOMPLETE /{alias} needs {', '.join(absent)}: add with --skill")
                                    problems += 1
                        items = {n for n in items if extras / n not in checked}
                        checked.update(extras / n for n in items)
                        lost = {n for n in items if not (extras / n).is_file()}
                        if items:
                            print(f"  {len(items) - len(lost)} {kind} in {extras}")
                        if lost:
                            print(f"  MISSING {', '.join(sorted(lost))}: run the installer again")
                        problems += len(lost)
                        drift += check_digests(extras, items - lost, accessory["digests"])
            if args.strict:
                problems += drift
        registry = protocol_folder(base)
        in_use = protocol_in_use(base, column)
        if obstruction := protocol_registry_problem(registry):
            if in_use:
                print(f"{scope}: {registry}\n  BLOCKED protocol registry: {obstruction}")
                problems += 1
            continue
        managed = read_state(registry)["items"]
        rules = set(managed)
        if in_use:
            rules.update(src.name for src in protocol_sources())
        lost = {n for n in rules if not protocol_file(base, n)}
        blocked = {n for n in lost if protocol_entry_blocked(registry / n, n in managed)}
        if rules:
            print(f"{scope}: {registry}\n  {len(rules)} protocols")
            if missing := sorted(lost - blocked):
                print(f"  MISSING {', '.join(missing)}: run the installer again")
            if blocked:
                print(f"  BLOCKED {', '.join(sorted(blocked))}: supply a valid entry file or move the obstruction before reinstalling")
        problems += len(lost)
    if not found:
        print(f"Nothing installed by this script was found in {args.project.resolve()} or your user folders. Name your project with --project.")
    return 1 if problems or not found else 0


def install_skills(dest, tools, names, private, args, base):
    """Install into one skills folder. Returns (skills now there for these tools, profiles)."""
    tidy(dest, args.dry_run)
    state = read_state(dest)
    wanted = sorted(set(([] if args.no_profile else state["profiles"]) + args.profile))
    lock = manual_lock(args, state)
    rules = not args.no_protocols and (args.protocols or state["protocols"])
    refresh = wanted != state["profiles"] or lock != state["lock"] or rules != state["protocols"]
    profiles = [load_profile(p) for p in wanted]
    if args.lock_manual and not LOCKABLE & set(tools):
        print("  NOTE   --lock-manual has no effect here. See docs/setup/README.md for supported targets.")
    if args.lock_manual and args.link:
        print("  NOTE   --lock-manual has no effect with --link: a link always shows the skill as it is in the repository")
    requested = {n: ROOT / "skills" / n for n in complete(names, profiles)} | private
    if args.prune:
        kept = [n for n in state["private"] if n not in requested]
        for name in kept:
            print(f"  KEEP   {name} is private. Remove it with --uninstall --skill {name}")
        release(dest, state, tools, [n for n in state["items"] if n not in requested and n not in kept], args.dry_run)
    todo = dict(requested)
    bindings = protocol_bindings() if rules else {}
    for name in state["items"]:
        if (ROOT / "skills" / name).is_dir() and name not in state["private"]:
            lost = name not in todo and not (dest / name / "SKILL.md").is_file()
            if lost:
                print(f"  REPAIR {name} was missing on disk")
            if refresh or lost or name in bindings:         # user-owned protocol entry points can also move
                todo.setdefault(name, ROOT / "skills" / name)
    state["profiles"], state["lock"], state["protocols"] = wanted, lock, rules
    count = 0
    for name, src in todo.items():
        claims = tools if name in requested else state["items"][name]
        if name in state["private"] and name not in private:
            print(f"  KEEP   {name} is your private version. Pass --private to update it")
            continue
        everyone = set(claims) | set(state["items"].get(name, []))
        locked = lock and not args.link and name not in private and (src / ".manual-only").exists() and bool(LOCKABLE & everyone)
        if put(name, src, dest, state, claims, args, None if name in private else skill_editor(name, profiles, locked, protocol_note(base, dest, name, args.dry_run) if rules else ""), name in private):
            count += 1
    for name in sorted(state["items"]):
        if name not in state["private"] and not (ROOT / "skills" / name).is_dir():
            print(f"  OLD    {name} is no longer in this collection. Remove it with --uninstall --skill {name}")
    if not args.dry_run and dest.exists():
        write_state(dest, state)
    print(f"  {count} {'would be ' if args.dry_run else ''}installed or updated, {len(state['items'])} managed in total" + (f", profile: {', '.join(wanted)}" if wanted else ""))
    if also := suggested(set(requested), set(state["items"]) | set(requested)):
        print(f"  Also useful and not installed: {', '.join(also)} (add with --skill)")
    return state, profiles


# --- update the recorded installation as one operation

def plain_path(path):
    if path.resolve() != path or exists(path) and redirected(path):
        raise ValueError(f"{path} is redirected. Use a regular filesystem path for managed updates.")
    return path


@contextmanager
def installer_lock(base):
    root = plain_path(base.resolve() / UPDATE_DIR)
    root.mkdir(exist_ok=True)
    try:
        with (root / ".gitignore").open("x", encoding="utf-8") as ignore:
            ignore.write("*\n")
    except FileExistsError:
        pass
    with plain_path(root / "lock").open("a+b") as lock:
        try:
            if os.name == "nt":
                import msvcrt
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise ValueError("Another OmniSkillsCraft installer is running for this location. Try again when it finishes.") from error
        yield


def update_folders(base, column, tools):
    """Existing skill and accessory folders, including the tools that share them."""
    for folder in dict.fromkeys(TOOLS[t][column] for t in tools):
        dest = base / folder
        yield dest, {t for t in tools if TOOLS[t][column] == folder}, "skills", "", "", None
    for tool in tools:
        for kind, project, user, suffix, installed_suffix in EXTRAS.get(tool, []):
            if folder := (project, user)[column]:
                yield base / folder, {tool}, kind, suffix, installed_suffix, tool


def stage_updates(base, column, tools, args, snapshot):
    changes = {}
    commands = index()["commands"]
    gemini_names = {v["gemini"]: name for name, v in commands.items()}
    for dest, selected, kind, suffix, installed_suffix, tool in update_folders(base, column, tools):
        plain_path(dest)
        marker = plain_path(dest / MARKER)
        marker_before = fingerprint(marker) if marker.is_file() else None
        state = read_state(dest)
        names = [n for n, claims in sorted(state["items"].items()) if selected.intersection(claims)]
        if not names:
            continue
        skills = state if kind == "skills" else read_state(plain_path(base / TOOLS[tool][column] / MARKER).parent)
        profiles = [load_profile(p) for p in skills["profiles"]]
        if kind == "skills" and state["lock"] and "opencode" in selected:
            if error := opencode_lock_error(args.opencode_version):
                raise ValueError(error)
        bindings = protocol_bindings() if skills["protocols"] else {}
        present = {p.name for p in dest.iterdir() if (p / "SKILL.md").is_file()} if kind == "skills" else set()

        def stage(target, prepared, original):
            rel = target.relative_to(base).as_posix()
            old = snapshot / "before" / rel
            old.parent.mkdir(parents=True, exist_ok=True)
            copy_item(target, old)
            if fingerprint(old) != original:
                raise ValueError(f"{rel} changed while preparing the update. Run the command again.")
            changes[rel] = [original, fingerprint(prepared)]

        updated = False
        for name in names:
            target = dest / name
            rel = target.relative_to(base).as_posix()
            if name in state["private"]:
                print(f"  KEEP   {rel}: private")
                continue
            if not exists(target):
                print(f"  KEEP   {rel}: missing on disk. Reinstall this item explicitly to restore it.")
                continue
            if redirected(target):
                print(f"  KEEP   {rel}: linked or redirected item")
                continue
            try:
                current = fingerprint(target)
            except ValueError:
                print(f"  KEEP   {rel}: locally changed")
                continue
            recorded = state["digests"].get(name)
            if not matches(target, recorded, exact=True):
                print(f"  KEEP   {rel}: locally changed or missing its installed fingerprint")
                continue
            if not recorded.startswith("exact:") and target.is_dir() and any(
                    p.name in JUNK or p.name == "__pycache__" for p in target.rglob("*")):
                print(f"  KEEP   {rel}: contains local files excluded from its older fingerprint")
                continue
            stem = name.removesuffix(installed_suffix) if installed_suffix else name
            src = ROOT / kind / (stem + suffix)
            if (kind == "skills" and not (src / "SKILL.md").is_file()
                    or kind != "skills" and (not name.endswith(installed_suffix) or not src.is_file())):
                print(f"  KEEP   {rel}: absent in this checkout")
                continue
            if kind == "skills":
                missing = sorted(set(complete([name], profiles)) - present)
                if missing:
                    print(f"  KEEP   {rel}: needs {', '.join(missing)}. Install those skills explicitly first.")
                    continue
                locked = skills["lock"] and (src / ".manual-only").exists() and bool(LOCKABLE.intersection(state["items"][name]))
                edit = skill_editor(name, profiles, locked, protocol_note(base, dest, name, False) if name in bindings else "")
            elif kind == "commands":
                canonical = gemini_names.get(stem, stem) if tool == "gemini" else stem
                edit = command_editor(canonical, profiles)
            else:
                edit = agent_editor(tool)
            prepared = snapshot / "after" / rel
            prepared.parent.mkdir(parents=True, exist_ok=True)
            copy_item(src, prepared, installing=True)
            if edit:
                edit(prepared)
            candidate = fingerprint(prepared)
            if current == candidate:
                remove(prepared)
                continue
            stage(target, prepared, current)
            state["digests"][name] = f"{candidate}|{digest(prepared)}"
            updated = True
            print(f"  {'WOULD UPDATE' if args.dry_run else 'UPDATE'} {rel}")
        if updated:
            prepared = snapshot / "after" / marker.relative_to(base)
            save_json(prepared, state)
            shutil.copymode(marker, prepared)
            stage(marker, prepared, marker_before)
    return changes


def transaction_paths(base, column, snapshot, changes, side, *, recover=False):
    """Check the complete plan before touching any installed file."""
    allowed = {dest for dest, *_ in update_folders(base, column, list(TOOLS))}
    plan = []
    index = 0 if side == "before" else 1
    for rel, hashes in changes.items():
        target = base / rel
        if (target.parent not in allowed or target.name != MARKER and not usable(target.name)
                or rel != target.relative_to(base).as_posix() or len(hashes) != 2):
            raise ValueError(f"Invalid rollback entry {rel!r}")
        plain_path(target)
        prepared = plain_path(snapshot / side / rel)
        want = hashes[index]
        if not exists(prepared) or fingerprint(prepared) != want:
            raise ValueError(f"The saved copy of {rel} is missing or changed")
        new = target.with_name(f"{NEW}{snapshot.name}-{target.name}")
        old = target.with_name(f"{OLD}{snapshot.name}-{target.name}")
        plain_path(new)
        plain_path(old)
        expected = hashes[1 - index]
        current = fingerprint(target) if exists(target) else None
        # An interruption between the two renames leaves the original at `old`.
        interrupted_swap = current is None and exists(old) and fingerprint(old) in hashes
        if current != expected and not (recover and (current == want or interrupted_swap)):
            raise ValueError(f"{rel} changed since the {'snapshot' if side == 'after' else 'update'}. Restore it before retrying.")
        plan.append((target, prepared, new, old, current, want))
    return plan


def apply_transaction(plan):
    for target, prepared, new, old, original, want in plan:
        if original == want:
            remove(new)
            remove(old)
            continue
        remove(new)
        copy_item(prepared, new)
        if fingerprint(new) != want or (fingerprint(target) if exists(target) else None) != original:
            raise ValueError(f"{target} changed while the installer was preparing it")
        if original is not None:
            remove(old)
            rename(target, old)
        rename(new, target)
        remove(old)


def read_journal(history):
    path = plain_path(history / "journal.json")
    if not path.exists():
        return {"last": None, "pending": None, "undo": None}
    data = json.loads(path.read_text(encoding="utf-8"))
    if (not isinstance(data, dict) or data.keys() != {"last", "pending", "undo"}
            or any(v is not None and (not isinstance(v, str) or not re.fullmatch(r"[0-9a-f]{32}", v))
                   for v in (data["last"], data["pending"]))
            or data["undo"] not in ("before", "after", None)
            or bool(data["pending"]) != bool(data["undo"])):
        raise ValueError(f"Invalid update journal {path}")
    return data


def read_snapshot(history, stamp):
    snapshot = plain_path(history / stamp)
    changes = json.loads(plain_path(snapshot / "changes.json").read_text(encoding="utf-8"))
    if not isinstance(changes, dict) or any(not isinstance(pair, list) or len(pair) != 2 for pair in changes.values()):
        raise ValueError(f"Invalid snapshot {snapshot}")
    return snapshot, changes


def discard_snapshots(history, keep):
    """Keep the last rollback point and clear staging left by an interrupted update."""
    if history.is_dir():
        for snapshot in history.iterdir():
            if snapshot.name != keep and re.fullmatch(r"[0-9a-f]{32}", snapshot.name) and not redirected(snapshot):
                try:
                    remove(snapshot)
                except OSError as error:
                    print(f"  Could not discard old snapshot {snapshot}: {error}")


def update_installed(base, column, tools, args, history):
    journal = read_journal(history)
    record = history / "journal.json"
    if journal["pending"]:
        if args.dry_run:
            raise ValueError("An update or rollback was interrupted. Run --update or --rollback without --dry-run to recover it.")
        snapshot, changes = read_snapshot(history, journal["pending"])
        apply_transaction(transaction_paths(base, column, snapshot, changes, journal["undo"], recover=True))
        save_json(record, {"last": journal["last"], "pending": None, "undo": None})
        discard_snapshots(history, journal["last"])
        print("Recovered the interrupted operation. Run the command again to proceed.")
        return

    if not args.dry_run:
        discard_snapshots(history, journal["last"])
    if args.rollback:
        if not journal["last"]:
            raise ValueError("There is no update to roll back in this scope.")
        snapshot, changes = read_snapshot(history, journal["last"])
        side = "before"
    else:
        side = "after"
        # A preview prepares the same content in scratch space and leaves the installation untouched.
        if args.dry_run:
            with tempfile.TemporaryDirectory(prefix="omniskillscraft-preview-") as scratch:
                changes = stage_updates(base, column, tools, args, Path(scratch))
            print(f"{sum(not p.endswith('/' + MARKER) for p in changes)} managed items would update.")
            return
        history.mkdir(exist_ok=True)
        snapshot = history / uuid4().hex
        snapshot.mkdir()
        try:
            changes = stage_updates(base, column, tools, args, snapshot)
            if changes:
                save_json(snapshot / "changes.json", changes)
        except BaseException:
            remove(snapshot)
            raise
        if not changes:
            remove(snapshot)
            print("No managed items to update.")
            return

    try:
        plan = transaction_paths(base, column, snapshot, changes, side)
    except BaseException:
        if not args.rollback:
            remove(snapshot)
        raise
    if args.dry_run:
        for rel in changes:
            if not rel.endswith("/" + MARKER):
                print(f"  WOULD RESTORE {rel}")
        return
    undo = "after" if args.rollback else "before"
    save_json(record, journal | {"pending": snapshot.name, "undo": undo})
    try:
        apply_transaction(plan)
    except (OSError, ValueError, KeyboardInterrupt):
        # Leave a recoverable journal if a file is still held open or recovery is interrupted.
        apply_transaction(transaction_paths(base, column, snapshot, changes, undo, recover=True))
        save_json(record, journal)
        if not args.rollback:
            remove(snapshot)
        raise
    save_json(record, {"last": None if args.rollback else snapshot.name, "pending": None, "undo": None})
    discard_snapshots(history, None if args.rollback else snapshot.name)
    print("Rolled back the last update." if args.rollback else "Update complete. Use --rollback to restore the previous copies.")


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="backslashreplace")     # a path may hold characters that the console cannot show
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tool", action="append", choices=[*TOOLS, *ALIASES, "all"])
    ap.add_argument("--scope", choices=["project", "user"], default="project")
    ap.add_argument("--project", type=Path, default=Path.cwd())
    ap.add_argument("--pack", default=None, help=f"comma list or 'all' (default {DEFAULT_PACKS})")
    ap.add_argument("--skill", action="append", default=[])
    ap.add_argument("--profile", action="append", default=[])
    ap.add_argument("--private", type=Path, help="folder of your own skill folders")
    ap.add_argument("--opencode-version", help="target OpenCode version for a manual-only lock when its CLI is absent")
    for flag in ("--lock-manual", "--link", "--force", "--dry-run", "--uninstall", "--purge", "--list", "--prune", "--no-profile", "--agents-md", "--check", "--protocols", "--no-protocols", "--guards", "--start-note"):
        ap.add_argument(flag, action="store_true")
    operation = ap.add_mutually_exclusive_group()
    operation.add_argument("--update", action="store_true", help="refresh the existing managed selection from this checkout")
    operation.add_argument("--rollback", action="store_true", help="restore the last update in this project or user scope")
    ap.add_argument("--strict", action="store_true", help="with --check, fail on changed items or missing install fingerprints")
    args = ap.parse_args()
    if args.strict and not args.check:
        ap.error("--strict requires --check")

    args.tool = [ALIASES.get(t, t) for t in args.tool or []]
    if args.update or args.rollback:
        incompatible = ("pack", "skill", "profile", "private", "lock_manual", "link", "force", "uninstall", "purge", "list",
                        "prune", "no_profile", "agents_md", "check", "protocols", "no_protocols", "guards", "start_note")
        if any(getattr(args, name) for name in incompatible):
            ap.error("--update and --rollback use the recorded selection. Omit install, uninstall and check options.")
        if args.rollback and (args.tool or args.opencode_version):
            ap.error("--rollback restores the last update in this scope. Omit --tool and --opencode-version.")

    if args.list:
        data = index()
        for pack, about in data["packs"].items():
            print(f"\n{pack}: {about}")
            print("  " + " ".join(s["name"] for s in data["skills"] if s["pack"] == pack))
        return
    if args.scope == "project" and not args.project.is_dir():
        ap.error(f"--project: there is no folder {args.project}")
    if args.purge and not args.uninstall:
        ap.error("--purge requires --uninstall")
    if args.check:
        sys.exit(check_installed(args))
    if not args.tool and not (args.update or args.rollback):
        ap.error("--tool is required")
    if args.scope == "project" and args.project.resolve() == ROOT and not args.uninstall:
        ap.error("--project must be your own project, not this repository")
    if args.agents_md and args.scope == "user":
        ap.error("--agents-md works with --project, not with --scope user")

    if args.guards and (args.scope == "user" or args.uninstall):
        ap.error("--guards works with --project. To remove the guards, delete .agents/guards and their entries in the settings files")
    if args.start_note and (args.scope == "user" or args.uninstall):
        ap.error("--start-note works with --project. To remove it, delete .agents/start_note.py and its entry in the settings file")
    if args.uninstall and (args.private or args.profile):
        ap.error("--uninstall takes --skill or --pack. To remove a private skill, name it with --skill")
    if args.protocols and (args.no_protocols or args.uninstall):
        ap.error("--protocols installs them. To remove them, use --no-protocols")

    base = (Path.home() if args.scope == "user" else args.project).resolve()
    column = 1 if args.scope == "user" else 0
    chosen_tools = list(TOOLS) if not args.tool or "all" in args.tool else list(dict.fromkeys(args.tool))
    history = base / UPDATE_DIR / args.scope
    try:
        if not (args.update or args.rollback):
            install_or_remove(args, ap, base, column, chosen_tools)
            return
        with nullcontext() if args.dry_run else installer_lock(base):
            ensure_no_pending(base, except_scope=args.scope)
            update_installed(base, column, chosen_tools, args, plain_path(history))
    except (OSError, ValueError) as error:
        sys.exit(str(error))


def ensure_no_pending(base, except_scope=None):
    for scope in ("project", "user"):
        if scope != except_scope and read_journal(base / UPDATE_DIR / scope)["pending"]:
            raise ValueError(f"An update or rollback was interrupted in {scope} scope. Run --update or --rollback in that scope to recover it.")


def install_or_remove(args, ap, base, column, chosen_tools):
    packs = [p for p in (args.pack or "").split(",") if p]
    private = {}
    if args.private:
        if not args.private.is_dir():
            ap.error(f"--private: there is no folder {args.private}")
        private = {d.name: d.resolve() for d in sorted(args.private.iterdir()) if (d / "SKILL.md").exists()}
        if not private:
            ap.error(f"--private: no skill folders in {args.private}")
        ours = {s["name"].lower(): s["name"] for s in index()["skills"]}
        for name in private:
            if not usable(name) or ours.get(name.lower(), name) != name:
                ap.error(f"--private: rename the folder {name!r}. Use letters, digits, dots, hyphens or underscores, and not another skill's name in different capitals")

    folders = {}
    for tool in chosen_tools:
        folders.setdefault(base / TOOLS[tool][column], []).append(tool)   # several tools share .agents/skills

    check_names(packs, args.skill, {n for dest in folders for n in read_state(dest)["items"]} if args.uninstall else ())
    names, only = [], None
    if args.uninstall:
        only = set(args.skill) | {s["name"] for s in index()["skills"] if s["pack"] in packs or "all" in packs} if packs or args.skill else None
    else:
        names = select(packs or ([] if args.skill else DEFAULT_PACKS.split(",")), args.skill)
        if any("opencode" in tools and manual_lock(args, read_state(dest)) for dest, tools in folders.items()):
            if args.link:
                ap.error("OpenCode --lock-manual requires copied skills. Omit --link or clear the saved lock with --no-profile.")
            if error := opencode_lock_error(args.opencode_version):
                ap.error(error + " For an existing install, --no-profile clears the saved lock.")
            print(f"  LOCK   OpenCode {OPENCODE_MANUAL_LOCK_VERSION}: manual-only skills require explicit invocation")

    with nullcontext() if args.dry_run else installer_lock(base):
        ensure_no_pending(base)
        apply_install(args, base, column, chosen_tools, folders, names, private, only)


def strip_hook_entries(data, script):
    """Remove only hook entries referencing `script`, preserving all user-authored hooks."""
    if isinstance(data, dict):
        out = {}
        for k, v in data.items():
            cleaned = strip_hook_entries(v, script)
            if isinstance(cleaned, (dict, list)) and not cleaned and k in ("hooks", "guards", "PreToolUse", "PostToolUse", "PostToolUseFailure", "SessionStart", "preToolUse"):
                continue
            out[k] = cleaned
        return out
    if isinstance(data, list):
        kept = []
        for item in data:
            if isinstance(item, dict) and script in json.dumps(item):
                if "hooks" in item and isinstance(item["hooks"], list):
                    rem = [h for h in item["hooks"] if script not in json.dumps(h)]
                    if rem:
                        kept.append(item | {"hooks": rem})
                continue
            kept.append(strip_hook_entries(item, script))
        return kept
    return data


def purge_project_addons(project, tools, dry_run):
    """Symmetrically remove OmniSkillsCraft guards, start-up note, and their managed hook entries."""
    guards_dir = project / ".agents" / "guards"
    if guards_dir.exists():
        print(f"  {'WOULD REMOVE' if dry_run else 'REMOVE'} {guards_dir}")
        if not dry_run:
            shutil.rmtree(guards_dir)
    note_file = project / NOTE_SCRIPT
    if note_file.exists():
        print(f"  {'WOULD REMOVE' if dry_run else 'REMOVE'} {note_file}")
        if not dry_run:
            note_file.unlink()
    settings_targets = set()
    for tool in tools:
        g = guard_settings(tool)
        if g:
            settings_targets.add((g[0], "guards/guard.py"))
        n = note_settings(tool)
        if n:
            settings_targets.add((n[0], NOTE_SCRIPT))
    for rel, script in sorted(settings_targets):
        file = project / rel
        if not file.is_file():
            continue
        try:
            old = json.loads(file.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            continue
        if not isinstance(old, dict):
            continue
        new = strip_hook_entries(old, script)
        if new != old:
            print(f"  {'WOULD CLEAN' if dry_run else 'CLEAN'}  {rel}: removed {script} hook")
            if not dry_run:
                file.write_text(json.dumps(new, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def apply_install(args, base, column, chosen_tools, folders, names, private, only):
    if not args.uninstall:
        if args.agents_md:
            agents_md(args.project, args.tool, args.dry_run, args.protocols)
        if args.protocols or not args.no_protocols and any(read_state(dest)["protocols"] for dest in folders):
            install_protocols(base, chosen_tools, args)
            if failed:
                sys.exit("Protocol installation is incomplete. Correct the reported entries before enabling bindings.")
            if not args.agents_md and not (args.project / "AGENTS.md").is_file():
                print("  NOTE   This project has no AGENTS.md. Use --agents-md to add the protocols' companion rules.")
        if args.guards:
            install_guards(args.project, chosen_tools, args.dry_run)
        if args.start_note:
            install_note(args.project, chosen_tools, args.dry_run)
    updated = {}
    for dest, tools in folders.items():
        print(f"{'+'.join(tools)}: {dest}")
        if args.uninstall:      # exactly what was named: never pull linked skills into a removal
            tidy(dest, args.dry_run)
            state, profiles = read_state(dest), []
            mine = [n for n, claims in state["items"].items() if set(claims) & set(tools) and (only is None or n in only)]
            release(dest, state, tools, mine, args.dry_run)
        else:
            state, profiles = install_skills(dest, tools, names, private, args, base)
        updated[dest] = state
        sharing = [t for t in TOOLS if t not in tools and any(t in claims for claims in state["items"].values())
                   and any(f[1 + column] and (base / f[1 + column] / MARKER).exists() for f in EXTRAS.get(t, []))]
        for tool in tools + sharing:         # an option changed here also changes the commands of the tools that share the folder
            install_extras(tool, base, column, {n for n, claims in state["items"].items() if tool in claims}, profiles, args)
    if args.no_protocols or args.uninstall and only is None:
        if args.uninstall and args.purge and args.scope == "project":
            purge_project_addons(args.project, chosen_tools, args.dry_run)
        elif args.uninstall and (base / ".agents" / "guards").exists():
            print("NOTE  The guards stay active. Pass --purge with --uninstall, or see docs/setup/guards.md")
        if not protocol_in_use(base, column, updated):
            rules = protocol_folder(base)
            state = read_state(rules)
            release(rules, state, TOOLS, list(state["items"]), args.dry_run)
    if failed:
        sys.exit("Some items could not be processed. See the ERROR lines above.")


if __name__ == "__main__":
    main()
