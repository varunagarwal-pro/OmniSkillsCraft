# 🛠️ Set up OmniSkillsCraft

## 1. Before you start

You need Git and Python 3.11 or newer. Nothing else is installed.

```bash
git clone https://github.com/varunagarwal-pro/OmniSkillsCraft.git
cd OmniSkillsCraft
```

On Windows, type `py` where these guides say `python`, if `python` is not found.

## 2. Pick your agent

| Agent | Installer option | Project folder | User folder | Guide |
|---|---|---|---|---|
| Claude Code | `--tool claude` | `.claude/skills` | `~/.claude/skills` | [claude-code.md](claude-code.md) |
| Codex | `--tool codex` | `.agents/skills` | `~/.agents/skills` | [codex.md](codex.md) |
| Visual Studio 2026 | `--tool visualstudio` | `.github/skills` | `~/.copilot/skills` | [visual-studio.md](visual-studio.md) |
| VS Code, GitHub Copilot CLI and cloud agent | `--tool vscode` or `copilot` | `.github/skills` | `~/.copilot/skills` | [copilot.md](copilot.md) |
| Cursor | `--tool cursor` | `.cursor/skills` | `~/.cursor/skills` | [cursor.md](cursor.md) |
| Gemini CLI (see the note in its guide) | `--tool gemini` | `.agents/skills` | `~/.gemini/skills` | [gemini-cli.md](gemini-cli.md) |
| Antigravity | `--tool antigravity` | `.agents/skills` | `~/.gemini/config/skills` | [antigravity.md](antigravity.md) |
| OpenCode | `--tool opencode` | `.opencode/skills` | `~/.config/opencode/skills` | [opencode.md](opencode.md) |
| Command Code | `--tool commandcode` | `.commandcode/skills` | `~/.commandcode/skills` | [command-code.md](command-code.md) |
| Windsurf (now Devin Local) | `--tool windsurf` | `.agents/skills` | `~/.agents/skills` | [windsurf.md](windsurf.md) |
| Kiro | `--tool kiro` | `.kiro/skills` | `~/.kiro/skills` | [other-agents.md](other-agents.md) |
| Cline | `--tool cline` | `.cline/skills` | `~/.cline/skills` | [other-agents.md](other-agents.md) |
| Junie (JetBrains), Zed | `--tool junie`, `--tool zed` | `.agents/skills` | `~/.agents/skills` | [other-agents.md](other-agents.md) |
| Devin CLI, Droid, Kimi Code, Muse, Qwen Code, Pi, Hermes and others | `--tool agents`, or their own command | `.agents/skills` | `~/.agents/skills` | [other-agents.md](other-agents.md) |

### Several agents in one project

Install to as few folders as possible, because many agents read more than one, and a skill found twice is listed twice:

| Agent | Also reads |
|---|---|
| Visual Studio, VS Code, Copilot CLI | `.claude/skills`, `.agents/skills` |
| Cursor | `.claude/skills`, `.agents/skills`, `.codex/skills` |
| OpenCode | `.claude/skills`, `.agents/skills` |
| Command Code | `.agents/skills` |
| Cline | `.claude/skills` |
| Kiro CLI 3.7.1 or newer | `.agents/skills` |

Claude Code reads only `.claude/skills`. So these two folders serve Claude Code, Visual Studio, VS Code, Copilot, Antigravity, Codex, Cursor, Windsurf, OpenCode, Gemini CLI, Junie and Zed together:

```bash
python scripts/install.py --tool claude --tool agents --project /path/to/project
```

To stop VS Code from listing the skills of both folders, add this to `.vscode/settings.json`:

```json
{ "chat.agentSkillsLocations": { ".agents/skills": true, ".claude/skills": false, ".github/skills": false } }
```

The short commands, such as `/spec`, are added only for the tools you name. Add `--tool copilot` if you want them in Visual Studio and VS Code: that also writes `.github/skills`.

Use `--tool all` only to test. On Windows, put a path with spaces in quotes: `--project "C:\My Projects\shop"`.

> [!TIP]
> Choose **either** the installer **or** the agent's plugin command. With both, every skill appears twice.

| | Installer | Plugin |
|---|---|---|
| Choose packs or single skills | Yes | No, always all of them |
| Manual skills locked against starting by themselves | With `--lock-manual` | Always |
| Profiles, protocols, guards, private skills | Yes | No |
| Updates | `git pull`, then run it again | The agent's own update command |

## 3. Choose what to install

Every installed skill adds its description to each session, so install only what you use. The default is `core,quality,knowledge`.

```bash
python scripts/install.py --list                                                    # all packs and skills
python scripts/install.py --tool claude --project /path/to/project --dry-run        # preview
python scripts/install.py --tool claude --project /path/to/project                  # the default packs
python scripts/install.py --tool claude --project /path/to/project --pack core,web  # chosen packs
python scripts/install.py --tool claude --project /path/to/project --skill research # one skill
python scripts/install.py --tool claude --scope user                                # for all your projects
```

The installer never replaces a skill it did not install. It says `SKIP` instead. With `--force` it moves the old one to `omniskillscraft-backup` first.

A skill that needs other skills brings them along, so the number installed can be larger than the number you named.

**Your own version of a skill:** put it in a folder of your own and pass `--private <folder>`. A private skill with the same name as one here replaces it, for example your own `react-doctor`.

### The start-up note

`--start-note` adds a few lines at the start of every session, and after a compaction, that remind the agent to check its skills. It works in Claude Code and Codex and changes `.claude/settings.json` or `.codex/hooks.json`. To remove it, delete `.agents/start_note.py` and that entry.

It is off unless you ask for it, because whether it helps has not been measured. To measure it, start a fresh session for each request below, once without and once with the note:

| Request | Should a skill load? |
|---|---|
| "Let's make a React todo list" | Yes |
| "This test started failing after my last change" | Yes |
| "Review this diff before I merge it" | Yes |
| "Add a rate limit to the login endpoint" | Yes |
| "What does HTTP 409 mean?" | No |
| "Fix the typo in the README title" | No |

It passes when more of the first four load a skill with the note, none does worse, and neither of the last two loads one.

## 4. Add your project rules

Skills say **how** to do a job. An `AGENTS.md` file says what is true for **your** project. See [agents-md.md](agents-md.md).

```bash
python scripts/install.py --tool claude --project /path/to/project --agents-md
```

This creates `AGENTS.md` if it is missing, and for Claude Code a `CLAUDE.md` that loads it. An existing file is never changed. If you already have a `CLAUDE.md`, add the line `@AGENTS.md` to it yourself.

## 5. Check that it works

```bash
python scripts/install.py --check --project /path/to/project
```

Then start a **new** session in your agent and ask:

```text
Which OmniSkillsCraft skills can you see? Use using-agent-skills to tell me which one fits fixing a slow page.
```

It should name `performance-optimization` or `diagnosing-bugs`.

## 6. Update

```bash
git pull
python scripts/install.py --tool claude --project /path/to/project
```

Repeat the packs you chose the first time. Profiles and locks are remembered.

If a skill was removed from this collection, the installer says `OLD` and tells you how to remove it.

Installed skills are replaced, so do not edit them. Keep your own changes in a skill of your own, or in `AGENTS.md`.

## 7. Remove

```bash
python scripts/install.py --tool claude --project /path/to/project --uninstall
```

This removes only what the installer added. Your own skills and `AGENTS.md` stay. A skill of yours that was replaced with `--force` is not restored: it is in the `omniskillscraft-backup` folder next to the skills folder. Move it back by hand.

## 🩺 Troubleshooting

| Problem | Solution |
|---|---|
| The agent sees no skills | Start a new session. Run `--check`, and compare the folder with the table above |
| `/skill-name` does nothing | Not every agent turns skills into commands. Say "Use the skill-name skill" |
| A skill never starts by itself | Skills marked 🔒 in the [guide](../../SKILLS_GUIDE.md) are meant to wait until you name them |
| Every skill appears twice | You installed both the plugin and the files, or the same agent reads two folders. Remove one |
| `SKIP ... exists` | You already have a skill of that name. Rename yours, or use `--force` (it makes a backup) |
| The agent warns about too many skills or descriptions | Install fewer packs, with `--prune` to remove the others |
| `No module named tomllib` | Your Python is older than 3.11 |
| `cannot create a symlink` on Windows | `--link` needs Developer Mode. The installer copies the files instead |

## 🔬 What has been tested

- **Tested automatically:** the installer puts complete skills into every folder above, updates them, and removes only its own files. The OpenCode and Hermes plugin code runs against a stand-in for the agent.
- **Not tested here:** the agents themselves. Their folders and plugin commands come from their documentation and from the setup guides of the three source collections, as of December 2026. If one has changed, please open an issue.
