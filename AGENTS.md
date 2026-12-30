# Working on this repository

This file is for agents and people **changing OmniSkillsCraft**. To use the skills, see `README.md` and `SKILLS_GUIDE.md`.

## Rules

- Generated, never edit by hand: `skills/`, `commands/`, `agents/`, `hooks/`, `.github/prompts/`, `README.md`, `SKILLS_GUIDE.md`, `docs/PROVENANCE.md`, `docs/UPSTREAM_MAP.md`, `package.json`, `.hermes-plugin/plugin.yaml`, and the folders `.antigravity-plugin`, `.devin-plugin`, `.kimi-plugin`, `.muse-plugin`.
- `sources/addy`, `sources/matt` and `sources/superpowers` are upstream copies that nobody edits (`openai.yaml` files are left out). Only `scripts/sync.py` writes them.
- `sources/own` holds our own skills. Edit them directly.
- To bring in upstream changes, follow `docs/UPSTREAM_MERGE_GUIDE.md`. `docs/UPSTREAM_MAP.md` shows which upstream skill goes into which of ours.
- Change behaviour in `recipes/`, `profiles/` or `sources/own/`. Change document text in `docs/*.template.md`.
- `protocols/` holds optional binding rules, written by hand. `protocols/protocols.toml` says which skill leads to which protocol. Placeholders only: `check.py` rejects real domains, paths, accounts and identifiers there.
- One job, one skill. Merge by choosing the best baseline and adding sections. Do not reword upstream text. Every donor needs a `when` line in its recipe: it tells the agent when to open the full guide.
- Skills in `sources/own` use plain headings and these sections: Overview, When to Use, The Process, Common Rationalizations, Red Flags, Verification.
- Every skill needs an entry in `recipes/guide.toml`, and at least three requests in `evals/triggers.toml` that must lead to it.
- **Nothing may get lost.** `check.py` compares every upstream line with the built skills (`recipes/changed.toml` lists the exceptions), and looks for the abilities in `recipes/keep.toml`. Adding an exception or dropping an ability needs the maintainer's agreement.
- `guards/` is security code. Every change needs a test in `tests/test_guards.py`, for what it must stop and for what it must leave alone.
- Never add real host names, IP addresses, account IDs, user names or secrets. This repository is public. Use `example.com`, `203.0.113.x` and `2001:db8::`.

- After `git add`, run `python scripts/check.py --mark-scripts`, so that new scripts are executable on Linux and macOS.

## Before every commit

```bash
python scripts/build.py
python scripts/check.py
python -m unittest discover -s tests
```
