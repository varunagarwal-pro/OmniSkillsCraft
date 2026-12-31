# Gemini CLI

> [!IMPORTANT]
> Google moved individual and free users from Gemini CLI to Antigravity CLI in June 2026. Enterprise customers keep access. If Gemini CLI no longer accepts your account, use the [Antigravity guide](antigravity.md). See [Google's announcement](https://developers.googleblog.com/an-important-update-transitioning-gemini-cli-to-antigravity-cli/).

## Install

**With the installer:**

```bash
python scripts/install.py --tool gemini --project /path/to/project
```

Skills go to `.agents/skills`, commands to `.gemini/commands`, and the reviewers that `/ship`, `/a11y` and `/webperf` use to `.gemini/agents`. With `--scope user` they go to `~/.gemini`.

**As an extension** (all skills and commands):

```bash
gemini extensions install https://github.com/varunagarwal-pro/OmniSkillsCraft
```

**Skills only, without cloning:**

```bash
gemini skills install https://github.com/varunagarwal-pro/OmniSkillsCraft.git --path skills
```

This installs for all your projects. Add `--scope workspace` for the current one only.

## Use

Describe the job. Gemini asks before it loads a skill. The commands are `/spec`, `/planning`, `/build`, `/test`, `/review`, `/ship`, `/a11y`, `/webperf`, `/constraints` and `/code-simplify`. Planning is `/planning` here, because Gemini CLI has its own `/plan`.

## Project rules

Gemini CLI reads `GEMINI.md`. To use your `AGENTS.md`, add this to `.gemini/settings.json`:

```json
{ "context": { "fileName": ["AGENTS.md", "GEMINI.md"] } }
```

## Check, update, remove

- `/skills list` shows what was found.
- Installer: use [`--update`](README.md#6-update) or `--uninstall`.
- Extension: `gemini extensions update omniskillscraft` and `gemini extensions uninstall omniskillscraft`.
