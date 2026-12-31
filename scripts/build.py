#!/usr/bin/env python3
"""Generate skills/, commands and the reference documents from sources/ + recipes/.

Nothing in skills/ is edited by hand: change a source, a recipe, then rebuild.
    python scripts/build.py            # rebuild in place
    python scripts/build.py --out DIR  # build elsewhere (used by check.py)
"""
import argparse, hashlib, json, re, shutil, sys, tempfile, time, tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "sources"
LABEL = {"matt": "Matt Pocock", "addy": "Addy Osmani", "own": "Varun Agarwal", "superpowers": "SuperPowers"}
COLS = ["matt", "addy", "own", "superpowers"]
REPO = {"matt": "mattpocock/skills", "addy": "addyosmani/agent-skills", "superpowers": "obra/superpowers"}
LICENCE = {"matt": ["matt"], "addy": ["addy"], "superpowers": ["superpowers"], "own": ["../LICENSE"]}   # files in licenses/
SKIP = shutil.ignore_patterns("openai.yaml", "__pycache__", "*.pyc")
TEXT = {".md", ".sh", ".py", ".js", ".cjs", ".mjs", ".toml", ".yaml", ".yml", ".json", ".txt", ".ts", ".html", ".dot"}
OUTPUT = ["skills", "commands", "agents", "hooks", ".github/prompts", "README.md", "SKILLS_GUIDE.md", "docs/PROVENANCE.md", "docs/UPSTREAM_MAP.md",
          ".antigravity-plugin", ".devin-plugin", ".kimi-plugin", ".muse-plugin", ".hermes-plugin/plugin.yaml", "package.json"]
STARTS = {"spec": "spec-driven-development", "plan": "writing-plans", "build": "incremental-implementation", "test": "test-driven-development",   # command: skill it starts
          "review": "code-review-and-quality", "ship": "shipping-and-launch", "a11y": "accessibility-engineering", "webperf": "performance-optimization",
          "constraints": "constraint-driven-development", "code-simplify": "code-simplification"}
GEMINI = {"plan": "planning"}   # Gemini CLI has its own /plan
MERGED = SRC / "merged"          # skills with several sources, written by hand as one text; other files there are laid over a skill with one source
CHECKLISTS = {"accessibility-checklist.md": "accessibility-engineering", "performance-checklist.md": "performance-optimization",
              "orchestration-patterns.md": "doubt-driven-development"}   # shared file: the skill that carries it


class BuildError(Exception):
    pass


def read(p):
    try:
        return Path(p).read_bytes().decode("utf-8").replace("\r\n", "\n")
    except UnicodeDecodeError as e:
        raise BuildError(f"{p} is not valid UTF-8 (byte {e.start})") from e


def write(p, text):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(text, encoding="utf-8", newline="\n")
    if text.startswith("#!"):
        Path(p).chmod(0o755)        # Windows has no such mark: check.py tells which files need it in Git


def without_front(text):
    return re.sub(r"\A---\n.*?\n---\n+", "", text, count=1, flags=re.S)


def split_front(text):
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
    if not m:
        raise BuildError("missing frontmatter")
    keys, cur = {}, None
    for line in m[1].split("\n"):
        k = re.match(r"^([A-Za-z_][\w-]*):(.*)$", line)
        if k:
            cur = k[1]
            keys[cur] = [k[2].strip()]
        elif cur:
            keys[cur].append(line)
    return keys, m[2]


def scalar(lines):
    """Read a YAML scalar: plain, quoted, folded (>) or literal (|)."""
    head, rest = lines[0], [x.strip() for x in lines[1:]]
    if head[:1] in (">", "|"):
        return " ".join(x for x in rest if x)
    value = " ".join([head] + [x for x in rest if x]).strip()
    if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
        try:
            return json.loads(value) if value[0] == '"' else value[1:-1].replace("''", "'")
        except json.JSONDecodeError:
            return value[1:-1]
    return value


def rename(text, cfg):
    text = re.sub(r"(?:superpowers|agent-skills):([a-z-]+)", r"\1", text)
    for old, new in cfg["paths"].items():
        text = text.replace(old, new)
    text = re.sub(r"\[([^\]]*)\]\(\.\./docs/[^)]*\)", r"\1", text)   # upstream docs/ is not vendored
    for old, new in cfg["rename"].items():
        text = re.sub(rf"(?<![\w-]){re.escape(old)}(?![\w-]|\.sh\b)", new, text)   # not a script's file name
    for old, new in cfg["rename_quoted"].items():   # short names are ordinary words: only rename `x`, "x" and /x
        text = re.sub(rf'([`"])(/?){re.escape(old)}\1', rf"\g<1>\g<2>{new}\g<1>", text)
        text = re.sub(rf"(?<![\w./<}}-])/{re.escape(old)}(?![\w/-]|\.\w)", f"/{new}", text)
    text = re.sub(r"\b([Aa])n (`?/?subagent-driven-development)", r"\1 \2", text)      # was "an implement-spec"
    return re.sub(r" See \[?docs/agents\.md\]?(?:\([^)]*\))?\.", "", text)               # upstream docs/ is not vendored


def drop_empty(folder):
    """Folders that held only skipped files. Git does not keep them either."""
    for d in sorted((p for p in folder.rglob("*") if p.is_dir()), reverse=True):
        if not any(d.iterdir()):
            d.rmdir()


def copy_tree(src, dst, cfg):
    shutil.copytree(src, dst, ignore=SKIP, dirs_exist_ok=True)
    drop_empty(dst)
    for p in dst.rglob("*"):
        if p.is_file() and (p.suffix in TEXT or not p.suffix):      # scripts may have no suffix
            write(p, rename(read(p), cfg))


def sections(text, wanted, where):
    """Return the named markdown sections verbatim, ignoring '#' inside code fences."""
    lines, fence, heads = text.split("\n"), None, []
    for i, line in enumerate(lines):
        m = re.match(r"^\s*(`{3,}|~{3,})", line)
        if m:
            if fence is None:
                fence = m[1]
            elif line.strip().startswith(fence):
                fence = None
            continue
        h = None if fence else re.match(r"^(#{1,4}) +(.*?)\s*$", line)
        if h:
            heads.append((i, len(h[1]), h[2]))
    out = []
    for want in wanted:
        hit = [(n, h) for n, h in enumerate(heads) if h[2] == want]
        if not hit:
            raise BuildError(f"DRIFT: heading '{want}' no longer exists in {where}")
        n, (start, level, _) = hit[0]
        end = next((h[0] for h in heads[n + 1:] if h[1] <= level), len(lines))
        block = lines[start:end]
        inside = {h[0] - start: h[1] for h in heads if start <= h[0] < end}
        for off, lv in inside.items():
            block[off] = "#" * min(6, 3 + lv - level) + block[off][lv:]
        block = "\n".join(block).rstrip()
        for tag in set(re.findall(r"(?m)^<([a-z]+(?:-[a-z]+)+)>", block)):
            if block.count(f"<{tag}>") != block.count(f"</{tag}>"):
                raise BuildError(f"section '{want}' of {where} cuts <{tag}> in half: attach the guide instead of copying the section")
        out.append(block)
    return "\n\n".join(out)


def relink(text, prefix, donor_dir):
    """Point relative links of a transplanted section at the copied donor folder."""
    def fix(m):
        target = m[2].split("#")[0]
        if target and (donor_dir / target).exists():
            return f"{m[1]}({prefix}/{m[2]})"
        return m[0]
    return re.sub(r"(\]|`)\((?!https?:|/|#|mailto:)([^)\s]+)\)", fix, text)


def name_skill(text):
    """Commands and reviewer agents are installed without a references/ folder: name the skill that has the file."""
    for file, skill in CHECKLISTS.items():
        text = text.replace(f"`references/{file}`", f"`{file}` in the `{skill}` skill")
    return text


def lift_shared(skill_dir, cfg):
    """Addy skills point at repo-level references/ and agents/: make each skill self-contained."""
    for md in list(skill_dir.rglob("*.md")):
        text = read(md)
        new = text
        for folder, sub in (("references", "_references"), ("agents", "_agents")):
            for f in sorted((SRC / "addy" / sub).glob("*.md")):
                ref = f"{folder}/{f.name}"
                if ref not in new or (md.parent / ref).exists():
                    continue
                if folder == "agents" and md.name == "orchestration-patterns.md":
                    continue                # it explains where a plugin keeps its agents, and does not point to a file
                local = f.name if folder == "references" else f"persona-{f.name}"
                text_of = rename(read(f), cfg)
                write(skill_dir / "references" / local, name_skill(text_of) if folder == "agents" else text_of)
                inner = "references" in md.relative_to(skill_dir).parts[:-1]
                new = re.sub(rf"(?:\.\./)*{re.escape(ref)}", local if inner else f"references/{local}", new)
        if new != text:
            write(md, new)


def load_config():
    cfg = tomllib.loads(read(ROOT / "recipes" / "skills.toml"))
    cfg["guide"] = tomllib.loads(read(ROOT / "recipes" / "guide.toml"))
    listed = {s["name"] for s in cfg["skill"]}
    for pack, keys in cfg["singles"].items():
        for key in keys:
            name = key.split("/")[1]
            if name in listed:
                raise BuildError(f"{name} is both a merged recipe and a single")
            cfg["skill"].append({"name": name, "pack": pack, "base": key})
    for name, text in cfg["descriptions"].items():
        mine = next((s for s in cfg["skill"] if s["name"] == name), None)
        if not mine or "description" in mine:
            raise BuildError(f"[descriptions] {name}: {'has a description in its recipe already' if mine else 'there is no such skill'}")
        mine["description"] = text
    for s in cfg["skill"]:
        missing = [k for k in ("name", "pack", "base", *(["why"] if s.get("donors") else [])) if not s.get(k)]
        if missing:
            raise BuildError(f"recipe {s.get('name', s)} needs \"{missing[0]}\"")
        if s["pack"] not in cfg["packs"]:
            raise BuildError(f"recipe {s['name']}: unknown pack {s['pack']}")
        if s.get("written") != (MERGED / s["name"] / "SKILL.md").is_file() and (s.get("written") or (MERGED / s["name"] / "SKILL.md").is_file()):
            raise BuildError(f"recipe {s['name']}: `written = true` belongs with sources/merged/{s['name']}/SKILL.md, one without the other makes no sense")
        if s.get("written"):
            wrong = {"add", "rules", "when", "lift", "description"} & set(s)
            if wrong:
                raise BuildError(f"recipe {s['name']} is written by hand, so `{sorted(wrong)[0]}` belongs into its text")
            continue
        strangers = [a["from"] for a in s.get("add", []) if a["from"] not in s.get("donors", [])]
        if strangers:
            raise BuildError(f"recipe {s['name']} copies sections from {strangers[0]}, which is not in its donors")
        silent = set(s.get("donors", [])) ^ {k for k, v in s.get("when", {}).items() if v.strip() and "|" not in v}
        if silent:
            raise BuildError(f"recipe {s['name']}: `when` must say for each donor, without a | sign, when to open its guide: {', '.join(sorted(silent))}")
    for key, o in cfg["origin"].items():
        if not isinstance(o, dict) or o.get("source") not in LICENCE or not o.get("text"):
            raise BuildError(f"[origin] {key} needs a source ({', '.join(LICENCE)}) and a text")
    unknown = [c for c in cfg["commands"] if STARTS.get(c) not in {s["name"] for s in cfg["skill"]}]
    if unknown:
        raise BuildError(f"command {unknown[0]} needs an entry in STARTS in scripts/build.py that names an existing skill")
    names = {s["name"] for s in cfg["skill"]}
    hooks = {f.name for f in (SRC / "addy" / "_hooks").glob("*.sh")}
    patch_targets = {"command": set(cfg["commands"]), "hook": hooks, "skill": names}
    for p in cfg.get("patch", []):
        kind = next((k for k in patch_targets if k in p), "skill")
        known = patch_targets[kind]
        missing = [k for k in (kind, *(["file"] if kind == "skill" else []), "old", "new") if not isinstance(p.get(k), str)]
        if missing or p[kind] not in known:
            raise BuildError(f"a [[patch]] {'has no ' + chr(34) + missing[0] + chr(34) if missing else 'names the ' + kind + ' ' + p[kind] + ', which does not exist'}")
        if "only" in p and (p["only"] != "gemini" or kind != "command"):
            raise BuildError(f"a [[patch]] of {p[kind]}: \"only\" can be \"gemini\", and only for a command")
    if names != set(cfg["guide"]):
        raise BuildError(f"recipes/guide.toml does not match the skills: {sorted(names ^ set(cfg['guide']))}")
    needs = tomllib.loads(read(ROOT / "recipes" / "needs.toml"))
    cfg["needs"], cfg["command_needs"] = needs.get("skills", {}), needs.get("commands", {})
    for label, table, owners in (("skills", cfg["needs"], names), ("commands", cfg["command_needs"], set(cfg["commands"]))):
        for owner, entry in table.items():
            strangers = [n for k in ("requires", "suggests") for n in entry.get(k, []) if n not in names]
            if owner not in owners or strangers or set(entry) - {"requires", "suggests"} or set(entry.get("requires", [])) & set(entry.get("suggests", [])):
                raise BuildError(f"recipes/needs.toml [{label}] {owner}: unknown name, unknown key, or a skill in both lists{': ' + ', '.join(strangers) if strangers else ''}")
    order = list(cfg["packs"])
    cfg["skill"].sort(key=lambda s: (order.index(s["pack"]), s["name"]))
    cfg["fallbacks"] = fallback_routes(cfg)
    return cfg


def fallback_routes(cfg):
    recipes = {s["name"]: s for s in cfg["skill"]}
    routes = {}
    for route in cfg.get("fallback", []):
        required = {"skill", "source", "when", "sha256"}
        if (not isinstance(route, dict) or set(route) - required - {"aliases", "companions", "verify"}
                or any(not isinstance(route.get(key), str) for key in required)):
            raise BuildError("each fallback needs skill, source, when and sha256 text")
        skill, source, when, digest = (route[key] for key in ("skill", "source", "when", "sha256"))
        recipe = recipes.get(skill, {})
        if (not recipe.get("written") or source not in [recipe["base"], *recipe.get("donors", [])]
                or not re.fullmatch(r"(addy|matt|own|superpowers)/[a-z0-9]+(?:-[a-z0-9]+)*", source)):
            raise BuildError(f"{skill}: fallback {source} must be a recipe source of the authored skill")
        if not when.strip() or "\n" in when or "\r" in when or not re.fullmatch(r"[a-f0-9]{64}", digest):
            raise BuildError(f"{skill}: fallback conditions must be one line and the source needs a SHA-256 pin")
        if "verify" in route:
            verification = route["verify"]
            if not isinstance(verification, str) or not verification.strip() or "\n" in verification or "\r" in verification:
                raise BuildError(f"{skill}: fallback verification must be one line of text")
        aliases = route.get("aliases", [])
        if (not isinstance(aliases, list) or any(not isinstance(name, str) or cfg.get("rename", {}).get(name) not in recipes
                                                for name in aliases)):
            raise BuildError(f"{skill}: fallback aliases must map to existing installed skills")
        companions = route.get("companions", {})
        collection = source.split("/")[0]
        if (not isinstance(companions, dict) or any(
                not re.fullmatch(rf"{collection}/[a-z0-9]+(?:-[a-z0-9]+)*", name) or name == source
                or not isinstance(pin, str) or not re.fullmatch(r"[a-f0-9]{64}", pin)
                for name, pin in companions.items())):
            raise BuildError(f"{skill}: companion sources from the donor collection need SHA-256 pins")
        choices = routes.setdefault(skill, [])
        if any(source == choice["source"] or when == choice["when"] for choice in choices):
            raise BuildError(f"{skill}: duplicate fallback source or condition")
        choices.append(route)
    return routes


def fallback_digest(source):
    if source.is_symlink() or not (source / "SKILL.md").is_file():
        raise BuildError(f"missing or invalid fallback source at {source}")
    files = {}
    for path in source.rglob("*"):
        relative = path.relative_to(source).as_posix()
        if path.is_symlink() or path.name == "SKILL.md" and path.parent != source:
            raise BuildError(f"unsupported fallback asset {relative}")
        if path.is_file():
            files[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashlib.sha256(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def install_fallbacks(dst, routes, aliases=None):
    if not routes:
        return
    choices = []
    installed = {}
    for route in routes:
        for name, pin in {route["source"]: route["sha256"], **route.get("companions", {})}.items():
            if name in installed:
                if installed[name] != pin:
                    raise BuildError(f"{route['skill']}: conflicting fallback pins for {name}")
                continue
            source = SRC / name
            if fallback_digest(source) != pin:
                raise BuildError(f"{route['skill']}: fallback source changed: {name}")
            folder = dst / "references/upstream-fallbacks" / name
            shutil.copytree(source, folder)
            if fallback_digest(folder) != pin:
                raise BuildError(f"{route['skill']}: fallback source changed while copying: {name}")
            (folder / "SKILL.md").rename(folder / "GUIDE.md")  # Only the public entry should be discoverable.
            installed[name] = pin
        relative = f"references/upstream-fallbacks/{route['source']}"
        names = ", ".join(f"{old} means `{aliases[old]}`" for old in route.get("aliases", []))
        cross_walk = f" In this guide, {names}." if names else ""
        verification = f" {route['verify']}" if "verify" in route else ""
        choices.append(f"- {route['when']} [Open the upstream guide]({relative}/GUIDE.md).{cross_walk}{verification}")
    path = dst / "SKILL.md"
    header, closing, rest = read(path).partition("\n---\n")
    body = rest.lstrip("\n")
    title = body.split("\n", 1)[0]
    workflow = dst / "WORKFLOW.md"
    if workflow.exists():
        raise BuildError(f"{dst.name}: WORKFLOW.md is reserved for the integrated route")
    write(workflow, body)
    dispatch = "\n".join([
        title if title.startswith("# ") else f"# {dst.name}", "",
        "## Choose one workflow", "",
        "Respect the user's scope and project rules. Read relevant local instructions first if they determine the route. "
        "Open the complete file for the first match, then follow that workflow and the files it links. "
        "Resolve links and helper paths relative to the chosen workflow. Use project-local temp/ for scratch "
        "files and worktrees, including examples sent to helpers.", "", *choices,
        "- For other requests, open the [integrated workflow](WORKFLOW.md).",
    ])
    write(path, header + closing + "\n" + dispatch + "\n")


def check_coverage(cfg):
    used = set()
    for s in cfg["skill"]:
        used |= {s["base"], *s.get("donors", [])}
    have = {f"{p.parent.parent.name}/{p.parent.name}" for p in SRC.glob("*/*/SKILL.md") if p.parent.parent != MERGED}
    return sorted(have - used - set(cfg["excluded"])), sorted((used | set(cfg["excluded"])) - have)


def credit(key, cfg):
    o = cfg["origin"].get(key)
    return f"{LABEL[o['source']]}, {o['text']}" if o else ""


def notice(s, cfg):
    """Licences travel with each skill, because an installer may copy only one folder."""
    keys = [s["base"], *s.get("donors", []), *(x[0] for x in s.get("lift", []))]
    lines, files = [], []
    for key in dict.fromkeys(keys):
        src, name = key.split("/")
        origin = credit(key, cfg)
        lines.append(f"- {LABEL[src]}: `{name}`" + (f", based on work by {origin}" if origin else ""))
        files += LICENCE[src]
        if origin:
            files += LICENCE[cfg["origin"][key]["source"]]
    text = "# Notice\n\nThis skill is part of [OmniSkillsCraft](https://github.com/varunagarwal-pro/OmniSkillsCraft) and contains work from:\n\n"
    text += "\n".join(lines) + ("\n\nIts text was written new from these sources, by Varun Agarwal. Other files were copied and edited." if s.get("written") else "\n\nThe files were combined and edited.")
    text += " The licences below apply to the respective parts.\n"
    for name in dict.fromkeys(files):
        path = ROOT / "licenses" / (name if name.startswith("..") else f"{name}.LICENSE")
        text += f"\n---\n\n```text\n{read(path).strip()}\n```\n"
    return text


def by_pack(cfg):
    for pack, about in cfg["packs"].items():
        yield pack, about, [s for s in cfg["skill"] if s["pack"] == pack]


def lower_first(text):
    return text if text.split()[0] in ("TypeScript", "Android") else text[0].lower() + text[1:]


def catalogue(cfg):
    out = ["## Every skill in this collection"]
    for pack, _, skills in by_pack(cfg):
        out.append(f"**{pack}**\n\n" + "\n".join(f"- `{s['name']}`: {lower_first(cfg['guide'][s['name']]['use'])}" for s in skills))
    return "\n\n".join(out)


def start_with(body, s):
    """Which part applies, and when to open which guide, comes first: an agent decides from the top of the file."""
    if not s.get("rules") and not s.get("donors"):
        return body
    top = ["## Start here"]
    if s.get("rules"):
        top.append(s["rules"].strip())
    if s.get("donors"):
        rows = ["**Full guides.** Open one when its line applies, and read it before you go on:", "", "| When | Open |", "|---|---|"]
        for donor in s["donors"]:
            src, name = donor.split("/")
            rows.append(f"| {s['when'][donor]} | [{name}, from {LABEL[src]}](references/merged/{donor.replace('/', '-')}/GUIDE.md) |")
        top.append("\n".join(rows))
    title = re.match(r"# .+\n+", body)
    head, rest = (title[0].rstrip() + "\n\n", body[title.end():]) if title else ("", body)
    return head + "\n\n".join(top) + ("\n\n" if rest.startswith("#") else "\n\n## The method\n\n") + rest


def outside_fences(lines):
    """(number, line) of every line that is not inside a code block."""
    fence = None
    for i, line in enumerate(lines):
        m = re.match(r"^\s*(`{3,}|~{3,})", line)
        if m:
            if fence is None:
                fence = m[1]
            elif line.strip().startswith(fence):
                fence = None
        elif fence is None:
            yield i, line


def insert_before(text, heading, section, where):
    lines = text.split("\n")
    hits = [i for i, line in outside_fences(lines) if line.rstrip() == heading]
    if len(hits) != 1:
        raise BuildError(f"DRIFT: {where}: expected the heading '{heading}' once, found it {len(hits)} times")
    lines[hits[0]:hits[0]] = [section, ""]
    return "\n".join(lines)


def titled(text, name):
    """Every skill starts with a title; several upstream ones have none."""
    if any(line.startswith("# ") for _, line in outside_fences(text.split("\n"))):
        return text
    return f"# {name.replace('-', ' ').capitalize()}\n\n{text}"


def patched(text, p, where):
    """A small edit of built text. It must match exactly once: otherwise it would change the wrong place, or only one of several."""
    found = text.count(p["old"])
    if found != 1:
        raise BuildError(f"DRIFT: patch text in {where} was found {found} times, not once: {p['old'][:60]!r}")
    return text.replace(p["old"], p["new"])


def mentioned(text, names):
    """The skills that a text sends the reader to. A hyphenated name counts wherever it stands; an ordinary word such as
    `research` only in quotes or as a /command. Credit lines ("*From ...") name the source, not a skill to run."""
    text = "\n".join(line for line in text.split("\n") if not line.startswith("*From "))
    found = set()
    for name in names:
        word = re.escape(name)
        quoted = rf"[`\"]/?{word}[`\"]|(?<![\w./}}<-])/{word}(?![\w/-]|\.\w)|\.\./{word}/"
        plain = rf"|(?<![\w./-]){word}(?![\w-]|\.\w)" if "-" in name else ""
        if re.search(quoted + plain, text):
            found.add(name)
    return found


def skill_text(folder):
    """What an agent reads as the skill itself: SKILL.md and the files beside it, not the guides it opens on demand."""
    return "\n".join(read(p) for p in sorted(folder.rglob("*.md")) if "references" not in p.relative_to(folder).parts and p.name != "NOTICE.md")


def copy_named(s, cfg, dst):
    """The files that a hand-written skill takes from its sources, one by one. Links between them follow their new names."""
    new_names, hits = {}, {}
    for origin, place in s.get("files", []):
        new_names.setdefault("/".join(origin.split("/")[:2]), {})[origin.split("/", 2)[2]] = place
    for origin, place in s.get("files", []):
        source = SRC / origin
        if not source.is_file():
            raise BuildError(f"DRIFT: {origin} no longer exists")
        text = rename(read(source), cfg)
        if source.name == "SKILL.md":
            text = without_front(text)
        for old, new in s.get("words", []):
            hits[old] = hits.get(old, 0) + text.count(old)
            text = text.replace(old, new)
        here = Path(place).parent
        for old, new in new_names["/".join(origin.split("/")[:2])].items():
            target = Path(new).relative_to(here).as_posix() if Path(new).is_relative_to(here) else "../" * len(here.parts) + new
            text = re.sub(rf"\]\((?:\./)?{re.escape(old)}([)#])", rf"]({target}\1", text)
            text = re.sub(rf"\[`{re.escape(old)}`\]", f"[`{Path(new).name}`]", text)
        write(dst / place, text)
    if gone := [old for old, n in hits.items() if not n]:
        raise BuildError(f"DRIFT: no file contains {gone[0]!r} any more")


def apply_patches(name, cfg, dst):
    for p in cfg.get("patch", []):
        if p.get("skill") == name:
            write(dst / p["file"], patched(read(dst / p["file"]), p, p["file"]))


def finish(s, dst, cfg):
    """What every skill gets at the end, however it was made."""
    if suggests_name(s):         # its author meant it for use by name only. `install.py --lock-manual` can enforce that
        title = s["name"].replace("-", " ").capitalize()
        write(dst / "agents" / "openai.yaml", f"interface:\n  display_name: {json.dumps(title)}\n  short_description: {json.dumps(cfg['guide'][s['name']]['use'])}\n")
        write(dst / ".manual-only", "")
    # A script written as an ES module needs to say so, or an older Node refuses it once the skill is installed on its own.
    if any(re.search(r"(?m)^import .+ from ", read(p)) for p in dst.glob("*.js")) and not (dst / "package.json").exists():
        write(dst / "package.json", '{\n  "type": "module"\n}\n')
    apply_patches(s["name"], cfg, dst)
    write(dst / "NOTICE.md", notice(s, cfg))


def build_written(s, cfg, out):
    """A skill with several sources: one text from sources/merged/, and the files that it takes over from them."""
    dst = out / s["name"]
    copy_tree(MERGED / s["name"], dst, cfg)
    copy_named(s, cfg, dst)
    if s.get("catalog"):
        write(dst / "SKILL.md", read(dst / "SKILL.md").rstrip("\n") + "\n\n" + catalogue(cfg) + "\n")
    lift_shared(dst, cfg)
    finish(s, dst, cfg)
    install_fallbacks(dst, cfg.get("fallbacks", {}).get(s["name"], []), cfg.get("rename", {}))
    return scalar(split_front(read(dst / "SKILL.md"))[0].get("description", [""]))


def build_skill(s, cfg, out):
    if s.get("written"):
        return build_written(s, cfg, out)
    name, base = s["name"], SRC / s["base"]
    dst = out / name
    copy_tree(base, dst, cfg)
    if (MERGED / name).is_dir():
        copy_tree(MERGED / name, dst, cfg)
    keys, body = split_front(read(dst / "SKILL.md"))
    desc = s.get("description", scalar(keys.get("description", [""])))
    parts = [titled(start_with(body.strip("\n"), s), name)]
    for donor in s.get("donors", []):
        folder = f"references/merged/{donor.replace('/', '-')}"
        copy_tree(SRC / donor, dst / folder, cfg)
        (dst / folder / "SKILL.md").rename(dst / folder / "GUIDE.md")   # never a second discoverable skill
        for md in (dst / folder).rglob("*.md"):
            text = read(md)
            new = text.replace("(SKILL.md)", "(GUIDE.md)")
            new = re.sub(r"\]\(\.\./([a-z0-9-]+)/SKILL\.md\)", r"](../../../../\1/SKILL.md)", new)
            if new != text:
                write(md, new)
    for add in s.get("add", []):
        donor, heads = add["from"], add["sections"]
        file = add.get("file", "SKILL.md")
        folder = f"references/merged/{donor.replace('/', '-')}"
        src_text = rename(read(SRC / donor / file), cfg)
        block = sections(src_text, heads, f"{donor}/{file}")
        near = folder.removeprefix("references/") if "to" in add else folder       # a file under references/ is one level closer
        block = re.sub(r"(?m)^(### )(?:Step \d+: |\d+\. )", r"\1", relink(block, near, SRC / donor))     # numbers of another guide's steps mislead here
        src, donor_name = donor.split("/")
        section = f"## {add['title']}\n\n*From {LABEL[src]}, `{donor_name}`{'' if src == 'own' else ', word for word'}.*\n\n{block}"
        if "to" in add:               # the detail of one mode: read when that mode is used, not loaded with the skill
            if not re.fullmatch(r"references/[a-z0-9-]+\.md", add["to"]):
                raise BuildError(f"{name}: `to` must be a file under references/, not {add['to']}")
            write(dst / add["to"], f"#{section}\n")
        elif "before" in add:           # an order of reading matters: some things come before the first step, not after the last
            parts[0] = insert_before(parts[0], add["before"], section, f"{name} (recipe `before`)")
        else:
            parts.append(section)
    if s.get("catalog"):
        parts.append(catalogue(cfg))
    for donor, file in s.get("lift", []):
        write(dst / Path(file).name, rename(read(SRC / donor / file), cfg))
        copy = dst / "references" / "merged" / donor.replace("/", "-") / file
        if copy.exists():            # one copy is enough: point the guide and the copied sections at the lifted file
            copy.unlink()
            up = "../" * (3 + file.count("/"))
            for md in (dst / "references" / "merged" / donor.replace("/", "-")).rglob("*.md"):
                write(md, read(md).replace(f"]({file})", f"]({up}{Path(file).name})"))
            parts = [p.replace(f"references/merged/{donor.replace('/', '-')}/{file}", Path(file).name) for p in parts]
    head = [f"name: {name}", f"description: {json.dumps(desc, ensure_ascii=False)}"]
    for k, v in keys.items():
        if k not in ("name", "description", "disable-model-invocation"):
            head.append(f"{k}: {v[0]}".rstrip())
            head += v[1:]
    write(dst / "SKILL.md", "---\n" + "\n".join(head) + "\n---\n\n" + "\n\n".join(parts) + "\n")
    lift_shared(dst, cfg)
    finish(s, dst, cfg)
    return desc


def taken(s, donor):
    """Headings of a donor that are copied into the skill text."""
    return [x for a in s.get("add", []) if a["from"] == donor for x in a["sections"]]


def table_row(n, s, cfg):
    """Master table: one cell per collection, built only from what the recipe really merges."""
    cells = {c: [] for c in COLS}
    star = lambda key: "\\*" if key in cfg["origin"] else ""
    if s.get("written"):
        for key in [s["base"], *s["donors"]]:
            src, name = key.split("/")
            cells[src].append(f"✍️ `{name}`{star(key)}")
        row = [str(n), f"[`{s['name']}`](skills/{s['name']}/SKILL.md)", cfg["guide"][s["name"]]["use"]]
        return "| " + " | ".join(row + ["<br>".join(cells[c]) or "—" for c in COLS]) + " |"
    src, name = s["base"].split("/")
    cells[src].append(f"⭐ `{name}`{star(s['base'])}")
    for donor in s.get("donors", []):
        src, name = donor.split("/")
        cells[src].append(f"{'➕' if taken(s, donor) else '📎'} `{name}`{star(donor)}")
    for donor, file in s.get("lift", []):
        if donor not in s.get("donors", []) and donor != s["base"]:
            src, name = donor.split("/")
            cells[src].append(f"📄 `{name}` ({file})")
    row = [str(n), f"[`{s['name']}`](skills/{s['name']}/SKILL.md)", cfg["guide"][s["name"]]["use"]]
    return "| " + " | ".join(row + ["<br>".join(cells[c]) or "—" for c in COLS]) + " |"


def master_table(cfg):
    out, n = [], 0
    for pack, about, skills in by_pack(cfg):
        out += [f"### {pack}: {about}", "", "| No. | Skill | Use it when | Matt Pocock | Addy Osmani | Varun Agarwal | SuperPowers |", "|---|---|---|---|---|---|---|"]
        for s in skills:
            n += 1
            out.append(table_row(n, s, cfg))
        out.append("")
    return "\n".join(out).rstrip()


def suggests_name(s):
    """Its author lets it start only by name. Here every skill can start by itself, unless the user asks for the lock."""
    keys, _ = split_front(read(SRC / s["base"] / "SKILL.md"))
    return scalar(keys.get("disable-model-invocation", ["false"])) == "true"


def write_guide(cfg, out_root):
    cat, numbers = [], {s["name"]: n for n, s in enumerate(cfg["skill"], 1)}
    for pack, about, skills in by_pack(cfg):
        cat += [f"### {pack} ({len(skills)})", "", about + ".", "", "| Skill | Use it when | Say this |", "|---|---|---|"]
        for s in skills:
            g = cfg["guide"][s["name"]]
            cat.append(f"| [`{s['name']}`](skills/{s['name']}/SKILL.md) | {g['use']} | {g['say']} |")
        cat.append("")
    index = ["| Skill | Pack | No. in the README table |", "|---|---|---|"]
    index += [f"| [`{s['name']}`](skills/{s['name']}/SKILL.md) | {s['pack']} | {numbers[s['name']]} |" for s in sorted(cfg["skill"], key=lambda s: s["name"])]
    old = {}
    for s in cfg["skill"]:
        for key in [s["base"], *s.get("donors", [])]:
            src, name = key.split("/")
            if name not in numbers and src != "own":
                old.setdefault(name, []).append((LABEL[src], s["name"]))
    for key in cfg["excluded"]:
        src, name = key.split("/")
        if name in cfg["rename"]:
            old.setdefault(name, []).append((LABEL[src], cfg["rename"][name]))
    names = ["| If you know it as | From | It is now part of |", "|---|---|---|"]
    names += [f"| `{k}` | {a} | `{b}` |" for k in sorted(old) for a, b in old[k]]
    text = read(ROOT / "docs" / "SKILLS_GUIDE.template.md")
    for key, value in {"CATALOGUE": "\n".join(cat).rstrip(), "INDEX": "\n".join(index), "OLD_NAMES": "\n".join(names), "COUNT": str(len(cfg["skill"]))}.items():
        text = text.replace("{{" + key + "}}", value)
    write(out_root / "SKILLS_GUIDE.md", text)


def write_map(cfg, out_root):
    """docs/UPSTREAM_MAP.md: every upstream skill, where it goes, and what to do when it changes."""
    record = json.loads(read(SRC / "UPSTREAM.json"))
    roles = {}
    for s in cfg["skill"]:
        n = f"`{s['name']}`"
        if s.get("written"):
            for key in [s["base"], *s["donors"]]:
                taken_over = [f"`{f.split('/', 2)[2]}`" for f, _ in s.get("files", []) if f.startswith(key + "/")]
                roles.setdefault(key, []).append((n, "✍️ Written from it", "Its abilities, see `recipes/abilities/" + s["name"] + ".toml`" + (". Copied: " + ", ".join(taken_over) if taken_over else ""),
                                                 "Read the diff. A new ability gets a place in `sources/merged/" + s["name"] + "/`, or a reason why not. Copied files are taken over by the build"))
            continue
        roles.setdefault(s["base"], []).append((n, "⭐ Baseline", "The whole skill", f"Taken over by the build. Read the diff and check the `rules` of {n}" if s.get("rules") else "Taken over by the build. Read the diff"))
        for donor in s.get("donors", []):
            heads = taken(s, donor)
            if heads:
                roles.setdefault(donor, []).append((n, "➕ Sections", "; ".join(h.replace("|", "/") for h in heads), f"Named sections are copied again. Check whether a new section deserves a place in {n}"))
            else:
                roles.setdefault(donor, []).append((n, "📎 Guide", "Full text kept beside the skill", f"Copied again. Move a part into {n} only if it beats the baseline"))
        for donor, file in s.get("lift", []):
            roles.setdefault(donor, []).append((n, "📄 File", f"`{file}`", "Copied again. Check that the skill still refers to it correctly"))
    for p in (p for p in cfg.get("patch", []) if "skill" in p):
        base = next(s["base"] for s in cfg["skill"] if s["name"] == p["skill"])
        roles[base].append((f"`{p['skill']}`", "🩹 Edit", f"One small edit in `{p['file']}`", "If the build reports drift, see whether the edit is still needed"))
    out = ["# Upstream map", "", "<!-- generated by scripts/build.py from recipes/skills.toml: do not edit -->", "",
           "Which upstream skill goes into which OmniSkillsCraft skill, and what to do when it changes. The rules and techniques are in [UPSTREAM_MERGE_GUIDE.md](UPSTREAM_MERGE_GUIDE.md).", "",
           "| Mark | Meaning |", "|---|---|",
           "| ✍️ Written from it | Ours is one new text, written from this and other sources. A list says where each part went |",
           "| ⭐ Baseline | The whole upstream skill is the main text of ours |",
           "| ➕ Sections | The named sections are copied into our text word for word, and the full skill is kept in `references/merged/` |",
           "| 📎 Guide | The full skill is kept in `references/merged/` and our text points to it |",
           "| 📄 File | A single file is copied next to our `SKILL.md` |",
           "| 🩹 Edit | We change a line of the upstream text |",
           "| ⛔ Not used | Left out on purpose |", ""]
    for src in REPO:
        r = record[src]
        names = sorted(p.parent.name for p in (SRC / src).glob("*/SKILL.md"))
        out += [f"## {LABEL[src]}: {REPO[src]}", "",
                f"Version {r['version']}, commit `{r.get('commit', 'not recorded')}`, taken on {r['synced']}. {len(names)} skills.", "",
                "| Upstream skill | Goes into | Part it plays | What is taken | When it changes |", "|---|---|---|---|---|"]
        for name in names:
            key = f"{src}/{name}"
            if key in cfg["excluded"]:
                out.append(f"| `{name}` | — | ⛔ Not used | {cfg['excluded'][key]} | Ignore, unless the reason no longer holds |")
            for row in roles.get(key, []):
                out.append(f"| `{name}` | " + " | ".join(row) + " |")
        out.append("")
    out += ["### Shared files from Addy Osmani", "", "| Upstream folder | Goes into |", "|---|---|",
            "| `references/*.md` | The `references/` folder of every skill that mentions the file |",
            "| `agents/*.md` | `agents/`, and `references/persona-*.md` in every skill that mentions the file |",
            f"| `.claude/commands/*.md` | `commands/` and `.github/prompts/`: {', '.join('`/' + c + '`' for c in cfg['commands'])}. Edited by a `[[patch]]`: "
            + (", ".join("`/" + c + "`" for c in sorted({p["command"] for p in cfg.get("patch", []) if "command" in p})) or "none") + " |",
            "| `hooks/*` | `hooks/`, except `session-start*.sh`: it would load the whole router skill into every session |",
            "| `evals/cases/*` and `evals/fixtures/*` | Not installed. `scripts/evals.py` runs the negative routing requests; the behaviour cases are kept for runs with a model |", ""]
    out += ["## The same map, by our skill", "", "| Our skill | Baseline | Also merged in |", "|---|---|---|"]
    for s in sorted(cfg["skill"], key=lambda s: s["name"]):
        out.append(f"| `{s['name']}` | `{s['base']}` | {', '.join([f'`{d}`' for d in s.get('donors', [])] + [f'`{d}` (`{f}`)' for d, f in s.get('lift', []) if d not in s.get('donors', [])]) or '—'} |")
    write(out_root / "docs" / "UPSTREAM_MAP.md", "\n".join(out) + "\n")


def persona_fallback(command, body, root, cfg):
    """Not every app installs reviewer personas. The command's own skill carries them, so that the command still works."""
    source = SRC / "addy" / "_agents"
    used = [f.stem for f in sorted(source.glob("*.md")) if f.name != "README.md" and f"`{f.stem}`" in body]
    if not used:
        return ""
    skill = STARTS[command]
    for p in used:
        write(root / "skills" / skill / "references" / f"persona-{p}.md", name_skill(rename(read(source / f"{p}.md"), cfg)))
    return (f"\n\n**No reviewer of that name in this app?** Read {', '.join(f'`persona-{p}.md`' for p in used)} in the `references` folder of the "
            f"`{skill}` skill, do each review yourself in that role, one after the other, and say in your report that these reviews were not independent.")


def write_commands(cfg, root):
    for name in cfg["commands"]:
        source = MERGED / "_commands" / f"{name}.md"          # our own text wins over the upstream one
        if not source.exists():
            source = SRC / "addy" / "_commands" / f"{name}.md"
        if not source.exists():
            raise BuildError(f"command source is missing: {source}")
        keys, body = split_front(read(source))
        desc = scalar(keys.get("description", [name]))
        body = name_skill(rename(body, cfg)).strip()
        mine = [p for p in cfg.get("patch", []) if p.get("command") == name]
        for p in (p for p in mine if "only" not in p):
            body = patched(body, p, f"command {name}")
        body += persona_fallback(name, body, root, cfg)
        gemini = body
        for p in (p for p in mine if p.get("only") == "gemini"):
            gemini = patched(gemini, p, f"command {name} for Gemini")
        md = f"---\ndescription: {json.dumps(desc)}\n---\n\n{body}\n"
        write(root / "commands" / f"{name}.md", md.replace("\n---\n", "\ndisable-model-invocation: true\n---\n", 1))   # Claude Code: only the user starts it
        gemini = gemini.replace("$ARGUMENTS", "{{args}}")            # each app has its own word for what was typed after the command
        write(root / "commands" / f"{GEMINI.get(name, name)}.toml", f"description = {json.dumps(desc)}\nprompt = {json.dumps(gemini)}\n")  # Gemini CLI
        write(root / ".github" / "prompts" / f"{name}.prompt.md", md.replace("$ARGUMENTS", "(what the user typed after the command)"))     # GitHub Copilot
    copy_tree(SRC / "addy" / "_hooks", root / "hooks", cfg)
    for p in (p for p in cfg.get("patch", []) if "hook" in p):
        hook = root / "hooks" / p["hook"]
        write(hook, patched(read(hook), p, f"hook {hook.name}"))
    for name in ("session-start.sh", "session-start-test.sh"):      # puts the whole router into every session; agents route by themselves
        (root / "hooks" / name).unlink(missing_ok=True)
    for f in sorted((SRC / "addy" / "_agents").glob("*.md")):
        if f.name != "README.md":
            write(root / "agents" / f.name, name_skill(rename(read(f), cfg)))


def move(old, new, *, replace=False):
    """Rename. On Windows a virus scanner or an editor can hold a new folder for a moment: try again for about three seconds."""
    for wait in (0.1, 0.2, 0.4, 0.8, 1.5, None):
        try:
            return old.replace(new) if replace else old.rename(new)
        except PermissionError:
            if wait is None:
                raise
            time.sleep(wait)


def swap_in(pairs):
    """Replace several files or folders: all of them, or none. pairs = [(new content, place)]"""
    pairs = list(pairs)
    beside = lambda p, end: p.with_name(p.name + end)

    def drop(p):
        shutil.rmtree(p) if p.is_dir() and not p.is_symlink() else p.unlink(missing_ok=True)

    def exists(p):
        return p.exists() or p.is_symlink()

    locks, stages, moved, published = [], [], [], []
    try:
        for place in sorted({place for _, place in pairs}):
            place.parent.mkdir(parents=True, exist_ok=True)
            lock = beside(place, ".swap-lock")
            try:
                lock.mkdir()
            except FileExistsError as error:
                raise OSError(f"another publication owns {lock}; if it was interrupted, review its .swap-old and .swap-new files before clearing the lock") from error
            locks.append(lock)
            for path in (beside(place, ".swap-new"), beside(place, ".swap-old")):
                if exists(path):
                    raise OSError(f"unfinished publication at {path}; inspect it before retrying")
        for new, place in pairs:                   # copy first: this may take a while or fail
            stage = beside(place, ".swap-new")
            stages.append(stage)
            shutil.copytree(new, stage) if new.is_dir() else shutil.copy2(new, stage)
        for _, place in pairs:
            if exists(place):
                move(place, beside(place, ".swap-old"))   # fails when a file inside is open on Windows
                moved.append(place)
            move(beside(place, ".swap-new"), place)
            published.append(place)
    except (OSError, KeyboardInterrupt) as e:
        recovery = []
        for path in [*reversed(published), *stages]:
            try:
                drop(path)
            except OSError as failure:
                recovery.append(f"remove {path}: {failure}")
        for place in reversed(moved):
            backup = beside(place, ".swap-old")
            try:
                move(backup, place)
            except OSError as failure:
                recovery.append(f"restore {backup} to {place}: {failure}")
        if recovery:
            raise BuildError(f"publication failed: {e}; recovery required: {'; '.join(recovery)}") from e
        raise BuildError(f"nothing was changed, because a file could not be replaced: {e}. Close programs that use it and try again") from e
    else:
        for place in moved:
            try:
                drop(beside(place, ".swap-old"))
            except OSError as e:
                print(f"note: delete {beside(place, '.swap-old')} by hand: {e}")
    finally:
        for lock in reversed(locks):
            try:
                lock.rmdir()
            except OSError as e:
                print(f"note: remove {lock} after checking the publication: {e}")


def write_plugins(root, names, commands=()):
    """Plugin files for more agents, all from plugin.json, so that name, text and version always agree."""
    from package_release import NPM_FILES

    p = json.loads(read(ROOT / "plugin.json"))
    save = lambda rel, data: write(root / rel, json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    base = {k: p[k] for k in ("name", "version", "description", "author", "homepage", "repository", "license", "keywords")}
    save(".antigravity-plugin/plugin.json", base | {"displayName": "OmniSkillsCraft", "category": "Developer Tools"})
    save(".devin-plugin/plugin.json", base)
    save(".kimi-plugin/plugin.json", {k: v for k, v in base.items() if k != "repository"} | {"skills": "./skills/", "commands": "./commands/", "interface": {
        "displayName": "OmniSkillsCraft", "shortDescription": "One skill for each engineering job", "developerName": p["author"]["name"], "websiteURL": p["homepage"]}})
    save(".muse-plugin/plugin.json", {"schemaVersion": 1, "name": p["name"], "displayName": "OmniSkillsCraft", "version": p["version"], "description": p["description"],
         "compat": {"source": "native", "manifestDir": ".muse-plugin"},
         "capabilities": {"skills": [{"id": n, "path": f"skills/{n}/SKILL.md"} for n in sorted(names)],
                          "commands": [{"id": GEMINI.get(c, c), "path": f"commands/{c}.md"} for c in commands],      # Muse Code, like Gemini CLI, has a /plan of its own
                          "hooks": [], "mcpServers": [], "reminders": []}})
    save(".muse-plugin/marketplace.json", {"name": p["name"], "description": p["description"], "owner": p["author"], "plugins": [
        {"name": p["name"], "description": p["description"], "version": p["version"], "source": "./", "author": p["author"]}]})
    write(root / ".hermes-plugin/plugin.yaml", f"# generated by scripts/build.py from plugin.json\nname: {p['name']}\nversion: {p['version']}\ndescription: {json.dumps(p['description'])}\nauthor: {p['author']['name']}\n")
    save("package.json", {"name": p["name"], "version": p["version"], "private": True, "description": p["description"], "license": p["license"], "type": "module",
         "main": ".opencode/plugins/omniskillscraft.js", "bin": {"omniskillscraft": "bin/omniskillscraft.js"}, "files": NPM_FILES,
         "keywords": ["pi-package", *p["keywords"]], "pi": {"skills": ["./skills"]}})


def own_temp():
    """The temp folder of this repository. That of the system is never used."""
    folder = ROOT / "temp"
    folder.mkdir(exist_ok=True)
    return folder


def stage_antigravity_plugin(generated, plugin):
    """Ship native slash skills and keep foreign command files out of the plugin."""
    for folder in (".antigravity-plugin", "agents", "skills"):
        shutil.copytree(generated / folder, plugin / folder)
    shutil.copytree(ROOT / "licenses", plugin / "licenses")
    for name in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
        shutil.copy2(ROOT / name, plugin / name)

    commands = sorted((generated / "commands").glob("*.md"))
    names = {p.stem for p in commands}
    aliases = re.compile(r"(?<![\w:/-])/([\w-]+)(?![\w/-])")
    for command in commands:
        name = command.stem
        destination = plugin / "skills" / name
        if destination.exists():
            raise BuildError(f"Antigravity command /{name} collides with a skill of the same name")
        keys, body = split_front(read(command))
        description = scalar(keys["description"])
        request = "Use the text following the slash command as the user's request."
        body = body.replace("$ARGUMENTS", request)
        if request not in body:
            body = f"{request}\n\n{body.strip()}"
        body = aliases.sub(lambda m: f"/omniskillscraft:{m[1]}" if m[1] in names else m[0], body)
        write(destination / "SKILL.md", f"---\nname: {name}\ndescription: {json.dumps(description)}\n"
              f"disable-model-invocation: true\n---\n\n{body.strip()}\n")


def build(out_root, *, antigravity_plugin=False):
    """Build into a temporary folder first, so that a failed build changes nothing."""
    out_root = Path(out_root)
    with tempfile.TemporaryDirectory(dir=own_temp()) as tmp:
        generated = Path(tmp)
        result = generate(generated)
        if antigravity_plugin:
            plugin = generated / "antigravity"
            stage_antigravity_plugin(generated, plugin)
            swap_in([(plugin, out_root)])
        else:
            swap_in([(generated / rel, out_root / rel) for rel in OUTPUT])
    return result


def generate(out_root):
    cfg = load_config()
    unmapped, missing = check_coverage(cfg)
    if unmapped or missing:
        raise BuildError(f"unmapped source skills: {unmapped}\nrecipes name missing sources: {missing}")
    index = []
    for s in cfg["skill"]:
        try:
            build_skill(s, cfg, out_root / "skills")
        except (BuildError, FileNotFoundError) as e:
            raise BuildError(f"{s['name']}: {e}") from e
        needs = cfg["needs"].get(s["name"], {})
        index.append({"name": s["name"], "pack": s["pack"], "base": s["base"], "donors": s.get("donors", []),
                      "requires": needs.get("requires", []), "suggests": needs.get("suggests", [])})
    write_commands(cfg, out_root)
    personas = sorted(p.stem for p in (out_root / "agents").glob("*.md"))
    commands = {}
    for c in cfg["commands"]:
        text = read(out_root / "commands" / f"{c}.md")
        needs = cfg["command_needs"].get(c, {})
        commands[c] = {"skill": STARTS[c], "gemini": GEMINI.get(c, c), "agents": [p for p in personas if f"`{p}`" in text],
                       "requires": sorted({STARTS[c], *needs.get("requires", [])}), "suggests": needs.get("suggests", [])}
    write_plugins(out_root, [s["name"] for s in cfg["skill"]], cfg["commands"])
    write(out_root / "skills" / "index.json", json.dumps({"packs": cfg["packs"], "commands": commands, "skills": index}, indent=2) + "\n")
    packs_meta = {}
    for pack_id, about in cfg["packs"].items():
        members = [s["name"] for s in index if s["pack"] == pack_id]
        total_bytes = sum((out_root / "skills" / n / "SKILL.md").stat().st_size for n in members if (out_root / "skills" / n / "SKILL.md").is_file())
        packs_meta[pack_id] = {"description": about, "count": len(members), "skill_md_bytes": total_bytes, "skills": members}
    write(out_root / "skills" / "packs.json", json.dumps({"default_packs": ["core", "quality", "knowledge"], "packs": packs_meta}, indent=2, ensure_ascii=False) + "\n")

    merged = [(n, s) for n, s in enumerate(cfg["skill"], 1) if s.get("donors")]
    why = []
    for n, s in merged:
        src, base = s["base"].split("/")
        if s.get("written"):
            details = (f"### {n}. `{s['name']}`\n\n{s['why']}\n\n**Written from:** "
                       + ", ".join(f"{LABEL[k.split('/')[0]]} `{k.split('/')[1]}`" + (f" ({credit(k, cfg)})" if k in cfg["origin"] else "")
                                   for k in [s["base"], *s["donors"]])
                       + f". [Where each part went](../recipes/abilities/{s['name']}.toml)\n")
            for choice in cfg.get("fallbacks", {}).get(s["name"], []):
                src, upstream = choice["source"].split("/")
                details += f"\n**Upstream fallback:** {LABEL[src]} `{upstream}`. {choice['when']}\n"
            why.append(details)
            continue
        why.append(f"### {n}. `{s['name']}`\n\n**Baseline:** {LABEL[src]}, `{base}`. {s['why']}\n\n**Brought in:**\n")
        for donor in s["donors"]:
            src, dn = donor.split("/")
            heads = taken(s, donor)
            how = f"sections copied into the skill: {', '.join(heads)}" if heads else "full guide kept beside the skill"
            also = f" ({credit(donor, cfg)})" if donor in cfg["origin"] else ""
            why.append(f"- {LABEL[src]} `{dn}`{also}: {how}.")
        for donor, file in s.get("lift", []):
            src, dn = donor.split("/")
            why.append(f"- {LABEL[src]} `{dn}`: the file `{file}`.")
        why.append("")
    origins = "\n".join(f"- `{k.split('/')[1]}`: {credit(k, cfg)}" for k in cfg["origin"])
    dropped = "\n".join(f"- `{k}`: {v}" for k, v in cfg["excluded"].items())
    write(out_root / "docs" / "PROVENANCE.md",
          "# Provenance\n\n<!-- generated by scripts/build.py: edit recipes/skills.toml -->\n\n"
          f"{len(index)} skills, {len(merged)} of them merged from two or more sources. The full table is in the [README](../README.md#the-skills); "
          "every upstream skill is listed in [UPSTREAM_MAP.md](UPSTREAM_MAP.md).\n\n"
          "## The merged skills\n\nEach is one text, written by hand after reading all of its sources. "
          "The [historical results](../evals/results/README.md) compare selected donors. "
          "The [release campaign](../evals/README.md) describes donor qualification and current release checks.\n\n"
          + "\n".join(why) + "\n## Varun Agarwal's skills that build on other work\n\n"
          "The other skills in `sources/own` are original. These credit someone else as well:\n\n" + origins + "\n"
          + f"\n## Source skills left out\n\n{dropped}\n")
    write_guide(cfg, out_root)
    write_map(cfg, out_root)
    readme = read(ROOT / "docs" / "README.template.md")
    counts = "\n".join(f"| `{p}` | {len(skills)} | {d} |" for p, d, skills in by_pack(cfg))
    readme = readme.replace("{{COUNT}}", str(len(index))).replace("{{MERGED}}", str(len(merged))).replace("{{PACKS}}", counts).replace("{{TABLE}}", master_table(cfg))
    write(out_root / "README.md", readme)
    return len(index), len(merged)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    output = ap.add_mutually_exclusive_group()
    output.add_argument("--out", type=Path, default=ROOT)
    output.add_argument("--antigravity-plugin", type=Path, metavar="OUT", help="build the native Antigravity plugin into an empty directory")
    args = ap.parse_args()
    destination = (args.antigravity_plugin or args.out).resolve()
    if (args.antigravity_plugin or destination != ROOT) and destination.exists():
        if not destination.is_dir():
            ap.error(f"{destination} must be an empty output directory")
        if any(destination.iterdir()):
            ap.error(f"{destination} is not empty. Choose an empty output directory.")
    try:
        total, merged = build(destination, antigravity_plugin=args.antigravity_plugin is not None)
    except BuildError as e:
        sys.exit(f"BUILD FAILED: {e}")
    print(f"built {total} library skills ({merged} merged) into {destination}" if args.antigravity_plugin
          else f"built {total} skills ({merged} merged) into {destination}")
