"""Hermes plugin: registers every folder in skills/. It adds nothing to your messages."""
import json
import re
import sys
from pathlib import Path


def register(ctx):
    here = Path(__file__).resolve().parent
    skills = next((p for p in (here.parent / "skills", here / "skills") if any(p.glob("*/SKILL.md"))), None)
    if skills is None:
        raise RuntimeError("OmniSkillsCraft: the skills folder is missing. Install the plugin again.")
    if not (skills / "using-agent-skills" / "SKILL.md").is_file():
        print("[omniskillscraft] using-agent-skills, which leads to the other skills, is missing. Install the plugin again.", file=sys.stderr)
    for file in sorted(skills.glob("*/SKILL.md")):
        # One skill that cannot be read, or that Hermes refuses, must not take the others with it.
        try:
            front = re.match(r"---\n(.*?)\n---\n", file.read_text(encoding="utf-8-sig").replace("\r\n", "\n"), re.S)
            found = re.search(r"(?m)^description: *(.*)$", front[1]) if front else None
            text = found[1].strip() if found else ""
            ctx.register_skill(file.parent.name, file, description=json.loads(text) if text.startswith('"') else text)
        except Exception as error:
            print(f"[omniskillscraft] {file.parent.name} was skipped: {error}", file=sys.stderr)
