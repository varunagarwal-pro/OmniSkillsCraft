# Codex

## Install

**With the installer:**

```bash
python scripts/install.py --tool codex --project /path/to/project
```

Skills go to `.agents/skills`. With `--scope user` they go to `~/.agents/skills`.

**As a plugin** (all skills; needs Codex CLI 0.122 or newer):

```bash
codex plugin marketplace add varunagarwal-pro/OmniSkillsCraft
codex plugin add omniskillscraft@omniskillscraft
```

Start a new session afterwards.

## Use

Describe the job, or name a skill with a dollar sign: `$test-driven-development`. `/skills` shows the list. Codex loads a skill's text only when it is needed. The slash commands of this repository are not available in Codex: use the skill behind them, listed in the [guide](../../SKILLS_GUIDE.md).

## Project rules

Codex reads `AGENTS.md` by itself. Do not paste skills into it. That would load them in every session.

## Options

`--lock-manual` keeps the setting that stops Codex from starting 🔒 skills by itself. The plugin always has it.

## Check, update, remove

Installer: `--check --project /path/to/project`, install again, or `--uninstall`.

Plugin:

```bash
codex plugin marketplace upgrade omniskillscraft
codex plugin remove omniskillscraft@omniskillscraft
```
