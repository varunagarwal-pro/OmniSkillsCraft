# Cursor

## Install

```bash
python scripts/install.py --tool cursor --project /path/to/project
```

Skills go to `.cursor/skills`, or to `~/.cursor/skills` with `--scope user`.

> [!NOTE]
> Cursor may also read `.claude/skills` and `.agents/skills`. If you installed for those too and see skills twice, keep only one of them.

## Use

Describe the job, or type `/` and the skill's name. This repository's short commands, such as `/spec`, are not installed for Cursor. Name the skill instead.

## Project rules

Cursor reads `AGENTS.md`. Use `.cursor/rules/*.mdc` for short rules that apply only to certain files. Do not copy skills into rules, and do not use the old `.cursorrules` file.

## Check, update, remove

Use `--check --project /path/to/project`, [`--update`](README.md#6-update), or `--uninstall`. The skills also appear in Cursor's settings.
