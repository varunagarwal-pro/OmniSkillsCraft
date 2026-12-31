# Working on this repository

This file is for agents and people **changing OmniSkillsCraft**. To use the skills, see `README.md` and `SKILLS_GUIDE.md`.

## Rules

- Generated, never edit by hand: `skills/`, `commands/`, `agents/`, `hooks/`, `.github/prompts/`, `README.md`, `SKILLS_GUIDE.md`, `docs/PROVENANCE.md`, `docs/UPSTREAM_MAP.md`, `package.json`, `.hermes-plugin/plugin.yaml`, and the folders `.antigravity-plugin`, `.devin-plugin`, `.kimi-plugin`, `.muse-plugin`.
- `sources/addy`, `sources/matt` and `sources/superpowers` are upstream copies that nobody edits (`openai.yaml` files are left out). Only `scripts/sync.py` writes them.
- `sources/own` holds our own skills. Edit them directly.
- To bring in upstream changes, follow `docs/UPSTREAM_MERGE_GUIDE.md`. `docs/UPSTREAM_MAP.md` shows which upstream skill goes into which of ours.
- Change behaviour in `recipes/`, `profiles/` or `sources/own/`. Change document text in `docs/*.template.md`.
- `protocols/` holds optional binding rules, written by hand. `protocols/protocols.toml` says which skill leads to which protocol. Placeholders only: `check.py` rejects real domains, paths, accounts and identifiers there.
- One job, one skill. A skill with **one** source stays that source's text, with small recorded edits. A skill with **several** sources is written new, by hand, as one text in `sources/merged/<name>/`: each rule stands once, at the step that needs it. Never stack a second source or a correcting list on top of a text.
- Skills in `sources/own` use plain headings and these sections: Overview, When to Use, The Process, Common Rationalizations, Red Flags, Verification.
- Every skill needs an entry in `recipes/guide.toml`, and at least three requests in `evals/triggers.toml` that must lead to it.
- **Nothing may get lost.** For a merged skill, `recipes/abilities/<name>.toml` says for every section and file of every source where its ability went, or why it was left out. For all others, `check.py` compares every upstream line with the built skill (`recipes/changed.toml` lists the exceptions), and looks for the abilities in `recipes/keep.toml`. Leaving an ability out needs the maintainer's agreement.
- `guards/` is security code. Every change needs a test in `tests/test_guards.py`, for what it must stop and for what it must leave alone.
- Never add real host names, IP addresses, account IDs, user names or secrets. This repository is public. Use `example.com`, `203.0.113.x` and `2001:db8::`.

- After `git add`, run `python scripts/check.py --mark-scripts`, so that new scripts are executable on Linux and macOS.

## Before every commit

```bash
python scripts/build.py
python scripts/check.py
python -m unittest discover -s tests
```
