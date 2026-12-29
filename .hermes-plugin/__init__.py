"""Hermes plugin: registers every folder in skills/. It adds nothing to your messages."""
import json
import re
from pathlib import Path


def register(ctx):
    here = Path(__file__).resolve().parent
    skills = next((p for p in (here.parent / "skills", here / "skills") if (p / "using-agent-skills" / "SKILL.md").is_file()), None)
    if skills is None:
        raise RuntimeError("OmniSkillsCraft: the skills folder is missing. Install the plugin again.")
    for file in sorted(skills.glob("*/SKILL.md")):
        found = re.search(r"(?m)^description: *(.*)$", file.read_text(encoding="utf-8"))
        text = found[1].strip() if found else ""
        ctx.register_skill(file.parent.name, file, description=json.loads(text) if text.startswith('"') else text)
