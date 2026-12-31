# VS Code and GitHub Copilot

For Visual Studio, see [visual-studio.md](visual-studio.md).

## VS Code and the cloud agent

```bash
python scripts/install.py --tool vscode --project /path/to/project
```

- Skills go to `.github/skills`. Commit that folder, so that your team and Copilot's cloud agent can use them.
- Slash commands go to `.github/prompts`. VS Code reads them in its local chat. Some other Copilot surfaces do not.
- With `--scope user`, skills go to `~/.copilot/skills`. There is no user folder for the commands.

Type `/skills` in the chat to see what was found, or `/` followed by a skill's name to start it.

## Copilot CLI

Copilot CLI reads the same `.github/skills` folder. The short commands in `.github/prompts` are for VS Code. To install all skills as a plugin instead:

```bash
copilot plugin marketplace add varunagarwal-pro/OmniSkillsCraft
copilot plugin install omniskillscraft@omniskillscraft
```

Check with `copilot plugin list` and `copilot skill list`. The plugin brings the skills but not the short commands such as `/spec`.

## Project rules

Copilot reads `AGENTS.md` and `.github/copilot-instructions.md`. Keep your rules in one of them.

## Reviewer agents

The installer copies the reviewers that the installed commands need to `.github/agents`, with the ending `.agent.md` that Copilot requires. To add another, copy it from `agents/` and rename it in the same way.

## Check, update, remove

Installer: use `--check --project /path/to/project`, [`--update`](README.md#6-update), or `--uninstall`.

Plugin: `copilot plugin update omniskillscraft` and `copilot plugin uninstall omniskillscraft`.

Copilot also reads `.claude/skills` and `.agents/skills`. If you installed there for another agent, do not install again for Copilot.
