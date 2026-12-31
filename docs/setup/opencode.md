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

### Manual-only skills

The installer supports `--lock-manual` on OpenCode **2.7.0**. This keeps author-marked manual-only skills out of automatic discovery and leaves named invocation available. OpenCode **1.19.6** exposes these skills to the model even with the manual-only metadata. The installer rejects the lock on V1, unverified releases and symlink installs.

The installer and `--check` read `opencode --version` from `PATH` (or `opencode2 --version` if `opencode` is absent). For an offline install or check targeting OpenCode 2.7.0, pass `--opencode-version 2.7.0` when neither executable is available.

```bash
python scripts/install.py --tool opencode --project /path/to/project --skill handoff --lock-manual
```

The installer remembers the lock for future updates. To use an unsupported OpenCode version, remove the affected skills first. To allow automatic discovery, reinstall with `--no-profile`, which also clears installed profiles. Locks on copies installed through other tools depend on the runtime loading those copies.

## Plugin release archive

Git is the source distribution channel for the installer and the native plugin commands. The supported packaged artifact is the Linux-built npm `.tgz` for the OpenCode and Pi skill library. It contains the generated skills and plugin entry points, per-skill notices, and the repository and upstream licenses.

From a checked release checkout on Linux with Bash, Node.js, npm and Graphviz, build the tarball and save its verification receipt.

~~~bash
mkdir -p temp/release
python scripts/package_release.py temp/release > temp/release/receipt.json
~~~

The receipt records the archive digest and the paths, modes and digests of all members. The script checks the clean extraction for leaks, loads the OpenCode entry points, checks Pi's skill location, and executes the shipped Bash polluter finder and Node graph renderer.

## Use

Describe the job, or ask: "Use the skill tool to load test-driven-development". The installer also adds the short commands, for example `/spec`, to `.opencode/commands`, and the reviewers that some of them use, as subagents, to `.opencode/agents` (or to `~/.config/opencode/` with `--scope user`). A command is added only if its skill was installed.

## Project rules

OpenCode reads `AGENTS.md`.

## Check, update, remove

Use `--check --project /path/to/project`, [`--update`](README.md#6-update), or `--uninstall`. Restart OpenCode after a change.
