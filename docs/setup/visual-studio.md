# Visual Studio

For GitHub Copilot in Visual Studio 2026, version 18.5 or newer. VS Code has its [own guide](copilot.md).

## Install

```powershell
py scripts/install.py --tool visualstudio --project "C:\Source\MySolution"
```

Use the folder that holds the Git repository. The skills must be at its root, not beside a single project.

| What | Where |
|---|---|
| Skills | `.github/skills` |
| Short commands such as `/spec` | `.github/prompts` |
| Reviewer agents that the commands start | `.github/agents` |

With `--scope user`, the skills go to `%USERPROFILE%\.copilot\skills` and work in every solution. There is no user folder for the commands.

Visual Studio also reads `.agents/skills` and `.claude/skills`. If you installed there for another tool, do not install again.

## Use

1. Restart Visual Studio, or reopen the solution.
2. Open Copilot Chat and choose **Agent** mode.
3. Describe the job, or type `/` and choose a command.

In version 18.12 or newer, **AI Customization**, **Skills** lists everything Visual Studio found.

## Project rules

Copilot reads `.github/copilot-instructions.md`. If your rules are in `AGENTS.md`, one line there is enough:

```markdown
Read and follow `AGENTS.md` in the root of this repository.
```

If the file has no effect, open **Tools**, **Options**, **GitHub**, **Copilot**, **Copilot Chat** and allow custom instructions from `.github/copilot-instructions.md`.

## Check, update, remove

Use `--check --project <folder>`, [`--update`](README.md#6-update), or `--uninstall`.
