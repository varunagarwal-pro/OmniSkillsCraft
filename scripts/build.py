#!/usr/bin/env python3
"""Generate skills/, commands and the reference documents from sources/ + recipes/.

Nothing in skills/ is edited by hand: change a source, a recipe, then rebuild.
    python scripts/build.py            # rebuild in place
    python scripts/build.py --out DIR  # build elsewhere (used by check.py)
"""
import argparse, json, re, shutil, sys, tempfile, tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "sources"
LABEL = {"matt": "Matt Pocock", "addy": "Addy Osmani", "own": "Varun Agarwal", "superpowers": "SuperPowers",
         "flutter": "the Dart and Flutter teams"}
COLS = ["matt", "addy", "own", "superpowers"]
REPO = {"matt": "mattpocock/skills", "addy": "addyosmani/agent-skills", "superpowers": "obra/superpowers",
        "flutter": "flutter/agent-plugins"}
LICENCE = {"matt": ["matt"], "addy": ["addy"], "superpowers": ["superpowers"], "own": ["../LICENSE"], "flutter": ["flutter", "dart"]}   # files in licenses/
SKIP = shutil.ignore_patterns("openai.yaml", "__pycache__", "*.pyc")
TEXT = {".md", ".sh", ".py", ".js", ".cjs", ".mjs", ".toml", ".yaml", ".yml", ".json", ".txt", ".ts", ".html", ".dot"}
OUTPUT = ["skills", "commands", "agents", "hooks", ".github/prompts", "README.md", "SKILLS_GUIDE.md", "docs/PROVENANCE.md", "docs/UPSTREAM_MAP.md",
          ".antigravity-plugin", ".devin-plugin", ".kimi-plugin", ".muse-plugin", ".hermes-plugin/plugin.yaml", "package.json"]
STARTS = {"spec": "spec-driven-development", "plan": "writing-plans", "build": "incremental-implementation", "test": "test-driven-development",   # command: skill it starts
          "review": "code-review-and-quality", "ship": "shipping-and-launch", "a11y": "accessibility-engineering", "webperf": "performance-optimization",
          "constraints": "constraint-driven-development", "code-simplify": "code-simplification"}
GEMINI = {"plan": "planning"}   # Gemini CLI has its own /plan
MANUAL = "Manual-only: use only when the user names this skill or clearly asks for exactly this job. "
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
    for s in cfg["skill"]:
        missing = [k for k in ("name", "pack", "base", *(["why"] if s.get("donors") else [])) if not s.get(k)]
        if missing:
            raise BuildError(f"recipe {s.get('name', s)} needs \"{missing[0]}\"")
        if s["pack"] not in cfg["packs"]:
            raise BuildError(f"recipe {s['name']}: unknown pack {s['pack']}")
        strangers = [a["from"] for a in s.get("add", []) if a["from"] not in s.get("donors", [])]
        if strangers:
            raise BuildError(f"recipe {s['name']} copies sections from {strangers[0]}, which is not in its donors")
    for key, o in cfg["origin"].items():
        if not isinstance(o, dict) or o.get("source") not in LICENCE or not o.get("text"):
            raise BuildError(f"[origin] {key} needs a source ({', '.join(LICENCE)}) and a text")
    unknown = [c for c in cfg["commands"] if STARTS.get(c) not in {s["name"] for s in cfg["skill"]}]
    if unknown:
        raise BuildError(f"command {unknown[0]} needs an entry in STARTS in scripts/build.py that names an existing skill")
    names = {s["name"] for s in cfg["skill"]}
    if names != set(cfg["guide"]):
        raise BuildError(f"recipes/guide.toml does not match the skills: {sorted(names ^ set(cfg['guide']))}")
    order = list(cfg["packs"])
    cfg["skill"].sort(key=lambda s: (order.index(s["pack"]), s["name"]))
    return cfg


def check_coverage(cfg):
    used = set()
    for s in cfg["skill"]:
        used |= {s["base"], *s.get("donors", [])}
    have = {f"{p.parent.parent.name}/{p.parent.name}" for p in SRC.glob("*/*/SKILL.md")}
    return sorted(have - used - set(cfg["excluded"])), sorted((used | set(cfg["excluded"])) - have)


def credit(key, cfg):
    o = cfg["origin"].get(key)
    return f"{LABEL[o['source']]}, {o['text']}" if o else ""


def adapted_from(name, cfg):
    return sorted(k for k, v in cfg["watched"]["flutter"].items() if v == name)


def notice(s, cfg):
    """Licences travel with each skill, because an installer may copy only one folder."""
    keys = [s["base"], *s.get("donors", []), *(x[0] for x in s.get("lift", []))]
    lines, files = [], []
    for key in dict.fromkeys(keys):
        src, name = key.split("/")
        origin = credit(key, cfg)
        if src == "flutter":
            lines.append(f"- {LABEL[src]}: adapted and combined from {', '.join(f'`{x}`' for x in adapted_from(name, cfg))}")
        else:
            lines.append(f"- {LABEL[src]}: `{name}`" + (f", based on work by {origin}" if origin else ""))
        files += LICENCE[src]
        if origin:
            files += LICENCE[cfg["origin"][key]["source"]]
    text = "# Notice\n\nThis skill is part of [OmniSkillsCraft](https://github.com/varunagarwal-pro/OmniSkillsCraft) and contains work from:\n\n"
    text += "\n".join(lines) + "\n\nThe files were combined and edited. The licences below apply to the respective parts.\n"
    for name in dict.fromkeys(files):
        path = ROOT / "licenses" / (name if name.startswith("..") else f"{name}.LICENSE")
        text += f"\n---\n\n```text\n{read(path).strip()}\n```\n"
    return text


def by_pack(cfg):
    for pack, about in cfg["packs"].items():
        yield pack, about, [s for s in cfg["skill"] if s["pack"] == pack]


def lower_first(text):
    return text if text.split()[0] in ("TypeScript", "Dart", "Flutter", "Android") else text[0].lower() + text[1:]


def catalogue(cfg):
    out = ["## Every skill in this collection"]
    for pack, _, skills in by_pack(cfg):
        out.append(f"**{pack}**\n\n" + "\n".join(f"- `{s['name']}`: {lower_first(cfg['guide'][s['name']]['use'])}{' (manual-only)' if is_manual(s) else ''}" for s in skills))
    return "\n\n".join(out)


def build_skill(s, cfg, out):
    name, base = s["name"], SRC / s["base"]
    dst = out / name
    copy_tree(base, dst, cfg)
    keys, body = split_front(read(dst / "SKILL.md"))
    desc = scalar(keys.get("description", [""]))
    manual = scalar(keys["disable-model-invocation"]) == "true" if "disable-model-invocation" in keys else False
    desc = s.get("description", desc)
    if manual and not desc.startswith("Manual-only"):
        desc = MANUAL + desc
    parts = [body.strip("\n")]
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
        block = relink(block, folder, SRC / donor)
        src, donor_name = donor.split("/")
        parts.append(f"## {add['title']}\n\n*From {LABEL[src]}, `{donor_name}`, word for word.*\n\n{block}")
    if s.get("catalog"):
        parts.append(catalogue(cfg))
    if s.get("rules"):
        parts.append(f"## {'How the merged parts fit together' if s.get('donors') else 'Rules in this collection'}\n\n" + s["rules"].strip())
    if s.get("donors"):
        rows = []
        for donor in s["donors"]:
            src, dn = donor.split("/")
            rows.append(f"- [{LABEL[src]}: {dn}](references/merged/{donor.replace('/', '-')}/GUIDE.md)")
        parts.append("## Full source guides\n\nRead one when the text above points you to it or you need its detail.\n\n" + "\n".join(rows))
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
    for p in cfg.get("patch", []):
        if p["skill"] == name:
            text = read(dst / p["file"])
            if p["old"] not in text:
                raise BuildError(f"DRIFT: patch text no longer exists in {p['file']}")
            write(dst / p["file"], text.replace(p["old"], p["new"], 1))
    if manual:   # recorded so the installer can apply a hard lock on request
        write(dst / ".manual-only", "")
    write(dst / "NOTICE.md", notice(s, cfg))
    return desc


def taken(s, donor):
    """Headings of a donor that are copied into the skill text."""
    return [x for a in s.get("add", []) if a["from"] == donor for x in a["sections"]]


def table_row(n, s, cfg):
    """Master table: one cell per collection, built only from what the recipe really merges."""
    cells = {c: [] for c in COLS}
    star = lambda key: "\\*" if key in cfg["origin"] else ""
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
        flutter = all(s["base"].startswith("flutter/") for s in skills)
        if flutter:
            out += [f"### {pack}: {about}", "", "| No. | Skill | Use it when | Adapted from the Dart and Flutter teams' skills |", "|---|---|---|---|"]
        else:
            out += [f"### {pack}: {about}", "", "| No. | Skill | Use it when | Matt Pocock | Addy Osmani | Varun Agarwal | SuperPowers |", "|---|---|---|---|---|---|---|"]
        for s in skills:
            n += 1
            if flutter:
                out.append(f"| {n} | [`{s['name']}`](skills/{s['name']}/SKILL.md) | {cfg['guide'][s['name']]['use']} | {', '.join(f'`{x}`' for x in adapted_from(s['name'], cfg))} |")
            else:
                out.append(table_row(n, s, cfg))
        out.append("")
    return "\n".join(out).rstrip()


def is_manual(s):
    keys, _ = split_front(read(SRC / s["base"] / "SKILL.md"))
    return s.get("description", "").startswith("Manual-only") or scalar(keys.get("disable-model-invocation", ["false"])) == "true"


def write_guide(cfg, out_root):
    cat, numbers = [], {s["name"]: n for n, s in enumerate(cfg["skill"], 1)}
    for pack, about, skills in by_pack(cfg):
        cat += [f"### {pack} ({len(skills)})", "", about + ".", "", "| Skill | Start | Use it when | Say this |", "|---|---|---|---|"]
        for s in skills:
            g = cfg["guide"][s["name"]]
            cat.append(f"| [`{s['name']}`](skills/{s['name']}/SKILL.md) | {'🔒' if is_manual(s) else '🤖'} | {g['use']} | {g['say']} |")
        cat.append("")
    index = ["| Skill | Pack | No. in the README table |", "|---|---|---|"]
    index += [f"| [`{s['name']}`](skills/{s['name']}/SKILL.md) | {s['pack']} | {numbers[s['name']]} |" for s in sorted(cfg["skill"], key=lambda s: s["name"])]
    old = {}
    for s in cfg["skill"]:
        for key in [s["base"], *s.get("donors", [])]:
            src, name = key.split("/")
            if name not in numbers and src != "own":
                old.setdefault(name, []).append((LABEL[src], s["name"]))
    for name, ours in cfg["watched"]["flutter"].items():
        if ours:
            old.setdefault(name, []).append((LABEL["flutter"], ours))
    names = ["| If you know it as | From | It is now part of |", "|---|---|---|"]
    names += [f"| `{k}` | {a} | `{b}` |" for k in sorted(old) for a, b in old[k]]
    text = read(ROOT / "docs" / "SKILLS_GUIDE.template.md")
    for key, value in {"CATALOGUE": "\n".join(cat).rstrip(), "INDEX": "\n".join(index), "OLD_NAMES": "\n".join(names), "COUNT": str(len(cfg["skill"])),
                       "MANUAL": str(sum(map(is_manual, cfg["skill"])))}.items():
        text = text.replace("{{" + key + "}}", value)
    write(out_root / "SKILLS_GUIDE.md", text)


def write_map(cfg, out_root):
    """docs/UPSTREAM_MAP.md: every upstream skill, where it goes, and what to do when it changes."""
    record = json.loads(read(SRC / "UPSTREAM.json"))
    roles = {}
    for s in cfg["skill"]:
        n = f"`{s['name']}`"
        roles.setdefault(s["base"], []).append((n, "⭐ Baseline", "The whole skill", f"Taken over by the build. Read the diff and check the `rules` of {n}" if s.get("rules") else "Taken over by the build. Read the diff"))
        for donor in s.get("donors", []):
            heads = taken(s, donor)
            if heads:
                roles.setdefault(donor, []).append((n, "➕ Sections", "; ".join(h.replace("|", "/") for h in heads), f"Named sections are copied again. Check whether a new section deserves a place in {n}"))
            else:
                roles.setdefault(donor, []).append((n, "📎 Guide", "Full text kept beside the skill", f"Copied again. Move a part into {n} only if it beats the baseline"))
        for donor, file in s.get("lift", []):
            roles.setdefault(donor, []).append((n, "📄 File", f"`{file}`", "Copied again. Check that the skill still refers to it correctly"))
    for p in cfg.get("patch", []):
        base = next(s["base"] for s in cfg["skill"] if s["name"] == p["skill"])
        roles[base].append((f"`{p['skill']}`", "🩹 Edit", f"One small edit in `{p['file']}`", "If the build reports drift, see whether the edit is still needed"))
    out = ["# Upstream map", "", "<!-- generated by scripts/build.py from recipes/skills.toml: do not edit -->", "",
           "Which upstream skill goes into which OmniSkillsCraft skill, and what to do when it changes. The rules and techniques are in [UPSTREAM_MERGE_GUIDE.md](UPSTREAM_MERGE_GUIDE.md).", "",
           "| Mark | Meaning |", "|---|---|",
           "| ⭐ Baseline | The whole upstream skill is the main text of ours |",
           "| ➕ Sections | The named sections are copied into our text word for word, and the full skill is kept in `references/merged/` |",
           "| 📎 Guide | The full skill is kept in `references/merged/` and our text points to it |",
           "| 📄 File | A single file is copied next to our `SKILL.md` |",
           "| 🩹 Edit | We change a line of the upstream text |",
           "| ✋ By hand | Our skill was rewritten. Changes are read and ported by a person or agent |",
           "| ⛔ Not used | Left out on purpose |", ""]
    for src in ("addy", "matt", "superpowers"):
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
            f"| `.claude/commands/*.md` | `commands/` and `.github/prompts/`: {', '.join('`/' + c + '`' for c in cfg['commands'])} |",
            "| `hooks/*` | `hooks/`, except `session-start*.sh`: it would load the whole router skill into every session |", ""]
    for src, items in cfg["watched"].items():
        r = record["watched"][src]
        out += [f"## Ported by hand: {REPO[src]}", "", f"Last compared with commit `{r['commit']}` on {r['synced']}." + (f" {r['note']}" if r.get("note") else ""), "",
                "| Upstream skill | Goes into | Part it plays | When it changes |", "|---|---|---|---|"]
        for name, ours in sorted(items.items()):
            if ours:
                out.append(f"| `{name}` | `{ours}` | ✋ By hand | Compare the change with `sources/{src}/{ours}` and port what is better |")
            else:
                out.append(f"| `{name}` | — | ⛔ Not used | Consider it if a Dart skill here needs the topic |")
        out.append("")
    out += ["## The same map, by our skill", "", "| Our skill | Baseline | Also merged in |", "|---|---|---|"]
    for s in sorted(cfg["skill"], key=lambda s: s["name"]):
        out.append(f"| `{s['name']}` | `{s['base']}` | {', '.join([f'`{d}`' for d in s.get('donors', [])] + [f'`{d}` (`{f}`)' for d, f in s.get('lift', []) if d not in s.get('donors', [])]) or '—'} |")
    write(out_root / "docs" / "UPSTREAM_MAP.md", "\n".join(out) + "\n")


def write_commands(cfg, root):
    for name in cfg["commands"]:
        source = SRC / "addy" / "_commands" / f"{name}.md"
        if not source.exists():
            raise BuildError(f"command source is missing: {source}")
        keys, body = split_front(read(source))
        desc = scalar(keys.get("description", [name]))
        body = name_skill(rename(body, cfg)).strip()
        md = f"---\ndescription: {json.dumps(desc)}\n---\n\n{body}\n"
        write(root / "commands" / f"{name}.md", md.replace("\n---\n", "\ndisable-model-invocation: true\n---\n", 1))   # Claude Code: only the user starts it
        write(root / "commands" / f"{GEMINI.get(name, name)}.toml", f"description = {json.dumps(desc)}\nprompt = {json.dumps(body)}\n")  # Gemini CLI
        write(root / ".github" / "prompts" / f"{name}.prompt.md", md)     # GitHub Copilot
    copy_tree(SRC / "addy" / "_hooks", root / "hooks", cfg)
    for name in ("session-start.sh", "session-start-test.sh"):      # puts the whole router into every session; agents route by themselves
        (root / "hooks" / name).unlink(missing_ok=True)
    for f in sorted((SRC / "addy" / "_agents").glob("*.md")):
        if f.name != "README.md":
            write(root / "agents" / f.name, name_skill(rename(read(f), cfg)))


def swap_in(pairs):
    """Replace several files or folders: all of them, or none. pairs = [(new content, place)]"""
    beside = lambda p, end: p.with_name(p.name + end)

    def drop(p):
        shutil.rmtree(p) if p.is_dir() else p.unlink(missing_ok=True)
    done = []
    try:
        for new, place in pairs:                   # copy first: this may take a while or fail
            place.parent.mkdir(parents=True, exist_ok=True)
            drop(beside(place, ".swap-new"))
            drop(beside(place, ".swap-old"))
            shutil.copytree(new, beside(place, ".swap-new")) if new.is_dir() else shutil.copyfile(new, beside(place, ".swap-new"))
        for _, place in pairs:
            if place.exists():
                place.rename(beside(place, ".swap-old"))   # fails when a file inside is open on Windows
            done.append(place)
            beside(place, ".swap-new").rename(place)
    except OSError as e:
        for place in reversed(done):
            if beside(place, ".swap-old").exists():
                if place.exists():
                    drop(place)
                beside(place, ".swap-old").rename(place)
        for _, place in pairs:
            if beside(place, ".swap-new").exists():
                drop(beside(place, ".swap-new"))
        raise BuildError(f"nothing was changed, because a file could not be replaced: {e}. Close programs that use it and try again") from e
    for _, place in pairs:
        try:
            if beside(place, ".swap-old").exists():
                drop(beside(place, ".swap-old"))
        except OSError as e:
            print(f"note: delete {beside(place, '.swap-old')} by hand: {e}")


def write_plugins(root, names):
    """Plugin files for more agents, all from plugin.json, so that name, text and version always agree."""
    p = json.loads(read(ROOT / "plugin.json"))
    save = lambda rel, data: write(root / rel, json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    base = {k: p[k] for k in ("name", "version", "description", "author", "homepage", "repository", "license", "keywords")}
    save(".antigravity-plugin/plugin.json", base | {"displayName": "OmniSkillsCraft", "category": "Developer Tools"})
    save(".devin-plugin/plugin.json", base)
    save(".kimi-plugin/plugin.json", {k: v for k, v in base.items() if k != "repository"} | {"skills": "./skills/", "interface": {
        "displayName": "OmniSkillsCraft", "shortDescription": "One skill for each engineering job", "developerName": p["author"]["name"], "websiteURL": p["homepage"]}})
    save(".muse-plugin/plugin.json", {"schemaVersion": 1, "name": p["name"], "displayName": "OmniSkillsCraft", "version": p["version"], "description": p["description"],
         "compat": {"source": "native", "manifestDir": ".muse-plugin"},
         "capabilities": {"skills": [{"id": n, "path": f"skills/{n}/SKILL.md"} for n in sorted(names)], "commands": [], "hooks": [], "mcpServers": [], "reminders": []}})
    save(".muse-plugin/marketplace.json", {"name": p["name"], "description": p["description"], "owner": p["author"], "plugins": [
        {"name": p["name"], "description": p["description"], "version": p["version"], "source": "./", "author": p["author"]}]})
    write(root / ".hermes-plugin/plugin.yaml", f"# generated by scripts/build.py from plugin.json\nname: {p['name']}\nversion: {p['version']}\ndescription: {json.dumps(p['description'])}\nauthor: {p['author']['name']}\n")
    save("package.json", {"name": p["name"], "version": p["version"], "private": True, "description": p["description"], "license": p["license"], "type": "module",
         "main": ".opencode/plugins/omniskillscraft.js", "keywords": ["pi-package", *p["keywords"]], "pi": {"skills": ["./skills"]}})


def build(out_root):
    """Build into a temporary folder first, so that a failed build changes nothing."""
    out_root = Path(out_root)
    with tempfile.TemporaryDirectory() as tmp:
        result = generate(Path(tmp))
        swap_in([(Path(tmp) / rel, out_root / rel) for rel in OUTPUT])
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
        index.append({"name": s["name"], "pack": s["pack"], "base": s["base"], "donors": s.get("donors", [])})
    write_commands(cfg, out_root)
    write_plugins(out_root, [s["name"] for s in cfg["skill"]])
    personas = sorted(p.stem for p in (out_root / "agents").glob("*.md"))
    commands = {}
    for c in cfg["commands"]:
        text = read(out_root / "commands" / f"{c}.md")
        commands[c] = {"skill": STARTS[c], "gemini": GEMINI.get(c, c), "agents": [p for p in personas if f"`{p}`" in text]}
    write(out_root / "skills" / "index.json", json.dumps({"packs": cfg["packs"], "commands": commands, "skills": index}, indent=2) + "\n")

    merged = [(n, s) for n, s in enumerate(cfg["skill"], 1) if s.get("donors")]
    why = []
    for n, s in merged:
        src, base = s["base"].split("/")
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
          "## Why each merged skill has its baseline\n\nThese choices come from reading the skills. They were not benchmarked against each other.\n\n"
          + "\n".join(why) + "\n## Varun Agarwal's skills that build on other work\n\n"
          "The other skills in `sources/own` are original. These credit someone else as well:\n\n" + origins
          + "\n\n## Dart and Flutter skills\n\nThe skills in `sources/flutter` were adapted from those of the Dart and Flutter teams, which are credited for them. [UPSTREAM_MAP.md](UPSTREAM_MAP.md) lists the originals.\n"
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
    ap.add_argument("--out", type=Path, default=ROOT)
    args = ap.parse_args()
    if args.out.resolve() != ROOT and args.out.exists() and any(args.out.iterdir()):
        ap.error(f"{args.out} is not empty. The build replaces skills/, commands/ and more, so it needs an empty folder")
    try:
        total, merged = build(args.out.resolve())
    except BuildError as e:
        sys.exit(f"BUILD FAILED: {e}")
    print(f"built {total} skills ({merged} merged) into {args.out.resolve()}")
