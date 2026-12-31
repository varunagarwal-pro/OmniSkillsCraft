# Windsurf (Devin Local)

Windsurf's documentation now calls the local agent **Devin Local**.

## Install

```bash
python scripts/install.py --tool windsurf --project /path/to/project
```

The skills go to `.agents/skills`, or to `~/.agents/skills` with `--scope user`. Windsurf also reads `.devin/skills` and the older `.windsurf/skills`. Use only one of them.

## Use

Describe the job, or name the skill. This repository's short commands are not installed for Windsurf. Use the skill's name, for example "Use spec-driven-development".

## Project rules

Keep them in `AGENTS.md`, or in Windsurf's own rules. Do not paste whole skills into a rules file: rules are loaded in every session, and a skill is loaded only when it is needed.

## Check, update, remove

Use `--check --project /path/to/project`, [`--update`](README.md#6-update), or `--uninstall`.
