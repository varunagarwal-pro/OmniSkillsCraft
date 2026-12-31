# Simplification, Seamless Updates & Upstream Sync Guide

OmniSkillsCraft exists to combine the best skills from SuperPowers, Matt Pocock, Addy Osmani, and custom domain engineering skills into one fast, deployable collection for every major AI coding environment.

## 1. Zero-Clone Install & One-Command Self-Update
- **Install without cloning:** `npx github:varunagarwal-pro/OmniSkillsCraft install --tool <agent> --project <dir>`
- **Self-update in one command:** `npx github:varunagarwal-pro/OmniSkillsCraft update --project <dir>` (or `python scripts/install.py --update --project <dir>`).
  - Refreshes the existing managed selection using staged snapshots and fingerprints, preserves private skills and local edits, and supports `--dry-run` and `--rollback`.
- **Symmetrical uninstall:** `python scripts/install.py --uninstall --purge --tool <agent> --project <dir>` removes managed skills, commands, agents, protocols, `.agents/guards`, `.agents/start_note.py`, and only the OmniSkillsCraft-owned hook entries in settings files.

## 2. Upstream Sync Check
- **CI check:** `python scripts/sync.py --fetch all --check-only` exits `0` when up to date or `2` when upstream updates are available.
- **Scheduled workflow:** `.github/workflows/upstream-sync.yml` runs weekly (and on manual dispatch) in read-only check mode and records any available updates in the workflow summary so changes are always reviewed and applied with the preview's `--expect` SHA-256 hash.

## 3. Keeping Runtime Lean vs. Dev/Eval Machinery
- **Runtime package (`package.json` `files`):** Ships only `bin/omniskillscraft.js`, `scripts/install.py`, `skills/`, `commands/`, `agents/`, `profiles/`, `protocols/`, `guards/`, `templates/`, and license notices—never `sources/`, `evals/`, `tests/`, `temp/`, or `private-skills/`.
- **Selective context loading (`skills/packs.json`):** Use pack metadata (`core`, `quality`, `web`, `ops`, `knowledge`, `extras`, `android`, `infra`) instead of loading all 72 skills into a single session.
- **Long-term recipe simplification:** When an upstream skill changes frequently, prefer moving it to clean section-level composition rather than adding more literal substring anchors to `recipes/skills.toml`.
