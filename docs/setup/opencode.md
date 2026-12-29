# OpenCode

## Install

```bash
python scripts/install.py --tool opencode --project /path/to/project
```

Skills go to `.opencode/skills`, or to `~/.config/opencode/skills` with `--scope user`.

OpenCode also reads `.claude/skills` and `.agents/skills`. If you have already installed for one of those, you do not need to install again.

**As a plugin** (all skills, without the short commands), in `opencode.json`. OpenCode 1:

```json
{ "plugin": ["omniskillscraft@git+https://github.com/varunagarwal-pro/OmniSkillsCraft.git"] }
```

OpenCode 2.0.4 or newer uses the name `plugins` for the same line. Use either the installer or the plugin, not both.

## Use

Describe the job, or ask: "Use the skill tool to load test-driven-development". The installer also adds the short commands, for example `/spec`, to `.opencode/commands` (or `~/.config/opencode/commands` with `--scope user`). A command is added only if its skill was installed.

## Project rules

OpenCode reads `AGENTS.md`.

## Check, update, remove

Use `--check --project /path/to/project`, install again, or `--uninstall`. Restart OpenCode after a change.
