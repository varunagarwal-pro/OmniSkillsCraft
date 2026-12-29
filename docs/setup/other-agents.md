# Other agents

A skill is a folder with a `SKILL.md` file, so any agent that supports the Agent Skills format can use it. Try the options in this order.

## 1. The installer

| Agent | Option | Project folder |
|---|---|---|
| Kiro | `--tool kiro` | `.kiro/skills` |
| Cline | `--tool cline` | `.cline/skills` |
| Junie (JetBrains) | `--tool junie` | `.agents/skills` |
| Zed | `--tool zed` | `.agents/skills` |
| Any agent that reads the shared folder | `--tool agents` | `.agents/skills` |

```bash
python scripts/install.py --tool agents --project /path/to/project
```

## 2. The skills command

The open [`skills` tool](https://github.com/vercel-labs/skills) knows the folders of many agents, including Windsurf, Amp, Devin and Pi. It needs Node.js.

```bash
npx skills add varunagarwal-pro/OmniSkillsCraft --list
npx skills add varunagarwal-pro/OmniSkillsCraft --skill test-driven-development -a windsurf
npx skills update
```

## 3. The agent's own plugin command

This repository has the plugin files that these agents need. They follow the format that SuperPowers uses for its own plugin, but they **have not been tried** in the agents themselves. A plugin always brings all skills.

| Agent | Command |
|---|---|
| Devin CLI | `devin plugins install varunagarwal-pro/OmniSkillsCraft` |
| Factory Droid | `droid plugin marketplace add https://github.com/varunagarwal-pro/OmniSkillsCraft`, then `droid plugin install omniskillscraft@omniskillscraft` |
| Kimi Code | `/plugins install https://github.com/varunagarwal-pro/OmniSkillsCraft` |
| Qwen Code | `qwen extensions install varunagarwal-pro/OmniSkillsCraft` |
| Pi | `pi install git:github.com/varunagarwal-pro/OmniSkillsCraft` |
| Hermes | `hermes plugins install varunagarwal-pro/OmniSkillsCraft --enable` |
| Muse | `git clone https://github.com/varunagarwal-pro/OmniSkillsCraft.git`, then `muse plugins install ./OmniSkillsCraft` and `muse plugins approve omniskillscraft` |
| Oh My Pi | `omp plugin marketplace add varunagarwal-pro/OmniSkillsCraft`, then `omp plugin install omniskillscraft@omniskillscraft` |

If it fails, use option 1 or 4.

## 4. Copy the folder

Copy the folders you want from `skills/` into the folder your agent reads. Keep the whole folder, not only `SKILL.md`, and keep `NOTICE.md`, which holds the licences.

## An agent without skills, or a chat

Paste the text of one `SKILL.md` into the conversation, or attach the file. In an editor that only supports rules files, add one or two skills at most, because rules are loaded every time.
