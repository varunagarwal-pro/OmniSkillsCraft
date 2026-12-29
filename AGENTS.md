# Working on this repository

This file is for agents and people **changing OmniSkillsCraft**. To use the skills, see `README.md` and `SKILLS_GUIDE.md`.

## Rules

- Generated, never edit by hand: `skills/`, `commands/`, `agents/`, `hooks/`, `.github/prompts/`, `README.md`, `SKILLS_GUIDE.md`, `docs/PROVENANCE.md`, `docs/UPSTREAM_MAP.md`, `package.json`, `.hermes-plugin/plugin.yaml`, and the folders `.antigravity-plugin`, `.devin-plugin`, `.kimi-plugin`, `.muse-plugin`.
- `sources/addy`, `sources/matt` and `sources/superpowers` are upstream copies that nobody edits (`openai.yaml` files are left out). Only `scripts/sync.py` writes them.
- `sources/flutter` holds adapted versions of the Dart and Flutter teams' skills, and `sources/own` our own. Edit both directly. Credit the teams, not us, for the first.
- To bring in upstream changes, follow `docs/UPSTREAM_MERGE_GUIDE.md`. `docs/UPSTREAM_MAP.md` shows which upstream skill goes into which of ours.
- Change behaviour in `recipes/`, `profiles/`, `sources/own/` or `sources/flutter/`. Change document text in `docs/*.template.md`.
- One job, one skill. Merge by choosing the best baseline and adding sections. Do not reword upstream text.
- Skills in `sources/own` and `sources/flutter` use plain headings and these sections: Overview, When to Use, The Process, Common Rationalizations, Red Flags, Verification.
- Every skill needs an entry in `recipes/guide.toml`.
- Never add real host names, IP addresses, account IDs, user names or secrets. This repository is public. Use `example.com`, `203.0.113.x` and `2001:db8::`.

## Before every commit

```bash
python scripts/build.py
python scripts/check.py
python -m unittest discover -s tests
```
