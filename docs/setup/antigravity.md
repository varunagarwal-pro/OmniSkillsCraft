# Google Antigravity

## Install

**With the installer:**

```bash
python scripts/install.py --tool antigravity --project /path/to/project
```

Skills go to `.agents/skills`, or to `~/.gemini/config/skills` with `--scope user`.

**As a plugin** (all skills, short workflow commands, and reviewers), from your OmniSkillsCraft checkout:

```bash
python scripts/build.py --antigravity-plugin temp/antigravity
agy plugin install ./temp/antigravity
```

Choose an empty output directory when you build again. This stages the native plugin with one slash skill per workflow command. The repository root also carries command files for Claude Code and Gemini CLI, which Antigravity 1.6.6 reports as legacy conversions during installation.

## Use

Antigravity CLI 1.6.6 uses `/omniskillscraft:spec Add a status label` to start the plugin's specification workflow. The text after the alias is the request passed to the skill. The plugin also provides `/omniskillscraft:plan`, `/omniskillscraft:build`, and the other short workflows under `/omniskillscraft:`. Invoke a library skill the same way, for example `/omniskillscraft:teach fractions`.

With the direct installer, describe the job or use a library skill's name, for example `/teach fractions`.

## Project rules

Antigravity reads `AGENTS.md` in the project, and rules in `.agents/`. If you already keep your own rules there, nothing of yours changes. The installer writes to `.agents/skills`, and only if you ask for them also to `.agents/protocols`, `.agents/guards` and `.agents/hooks.json`.

## Check, update, remove

- Plugin: `agy plugin list`. Build to a fresh output directory and install again to update. Remove it with `agy plugin uninstall omniskillscraft`.
- Installer: use `--check --project /path/to/project`, [`--update`](README.md#6-update), or `--uninstall`.
