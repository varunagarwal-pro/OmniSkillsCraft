# Claude Code

## Install

**With the installer** (you choose the packs):

```bash
python scripts/install.py --tool claude --project /path/to/project
```

Skills go to `.claude/skills` and slash commands to `.claude/commands`. For all your projects, use `--scope user` in place of `--project`.

**As a plugin** (all skills, updated by Claude Code). In a session:

```text
/plugin marketplace add varunagarwal-pro/OmniSkillsCraft
/plugin install omniskillscraft@omniskillscraft
```

To load fewer skills, use the installer: a plugin cannot be divided into packs, because Claude Code would load all commands and reviewers with each of them (tested with version 2.1.358).

## Use

- Describe the job, and Claude picks a skill by its description.
- Or name it: `/test-driven-development`. From the plugin, the name is `/omniskillscraft:test-driven-development`.
- Shortcuts: `/spec`, `/plan`, `/build`, `/test`, `/review`, `/ship`, `/a11y`, `/webperf`, `/constraints`, `/code-simplify`. If one has the same name as a command that is built into Claude Code, use the skill's name instead.

## Project rules

Claude Code reads `CLAUDE.md`. To share one file with other agents, keep your rules in `AGENTS.md` and let `CLAUDE.md` contain a single line: `@AGENTS.md`. The option `--agents-md` creates whichever of the two is missing. If you already have a `CLAUDE.md`, add that line yourself.

## Options

- Every skill can start by itself. `--lock-manual` makes the skills whose authors want them started by name only, such as `ea`, `teach` or `wayfinder`, wait for their name.
- `--guards` asks you before commits, pushes, deletes, server commands and changes to your rules. See [guards](guards.md).
- The plugin includes five reviewer agents from `agents/`. The installer copies those that the installed commands need to `.claude/agents`.
- The scripts in `hooks/` are optional and switched off. Read `hooks/SDD-CACHE.md` and `hooks/SIMPLIFY-IGNORE.md` first.

## Check, update, remove

| | Installer | Plugin |
|---|---|---|
| Check | `--check --project /path/to/project` | `/plugin` |
| Update | `git pull`, then [`--update`](README.md#6-update) | `claude plugin update omniskillscraft@omniskillscraft`, then `/reload-plugins` |
| Remove | `--uninstall` | `/plugin uninstall omniskillscraft@omniskillscraft` |
