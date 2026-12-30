# Google Antigravity

## Install

**With the installer:**

```bash
python scripts/install.py --tool antigravity --project /path/to/project
```

Skills go to `.agents/skills`, or to `~/.gemini/config/skills` with `--scope user`.

**As a plugin** (all skills):

```bash
agy plugin install https://github.com/varunagarwal-pro/OmniSkillsCraft
```

## Use

Describe the job, or name the skill. From the plugin, type `/omniskillscraft:` to see the list. Short commands such as `/build` may not appear in Antigravity, even if it reports that it converted them. Use the skill's name.

## Project rules

Antigravity reads `AGENTS.md` in the project, and rules in `.agents/`. If you already keep your own rules there, nothing of yours changes. The installer writes to `.agents/skills`, and only if you ask for them also to `.agents/protocols`, `.agents/guards` and `.agents/hooks.json`.

## Check, update, remove

- Plugin: `agy plugin list`. Install again to update, and remove it with `agy plugin uninstall omniskillscraft`.
- Installer: `--check --project /path/to/project`, install again, or `--uninstall`.
