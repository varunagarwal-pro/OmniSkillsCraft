# 🧰 OmniSkillsCraft

![Skills](https://img.shields.io/badge/skills-{{COUNT}}-blue) ![Merged](https://img.shields.io/badge/merged-{{MERGED}}-brightgreen) ![Licence](https://img.shields.io/badge/licence-MIT-lightgrey)

One set of {{COUNT}} skills for AI coding agents, with one skill for each job.

A **skill** is a folder with a `SKILL.md` file that tells an agent how to do one kind of work well. Several good collections exist, and they overlap: three of them have their own skill for debugging, for example. OmniSkillsCraft has one skill for each job. Where several collections cover the same job, it is one text written from all of them. Where one collection covers it, that skill is kept.

It is built from [SuperPowers](https://github.com/obra/superpowers) by Jesse Vincent, [Agent Skills](https://github.com/addyosmani/agent-skills) by Addy Osmani, [Skills](https://github.com/mattpocock/skills) by Matt Pocock, and Varun Agarwal's own engineering skills.

| I want to | Go to |
|---|---|
| Install it in my agent | [Quick start](#-quick-start), or the [setup guides](docs/setup/README.md) |
| Find the right skill | [SKILLS_GUIDE.md](SKILLS_GUIDE.md) |
| See where each skill comes from | [The skills](#the-skills) |
| Bring in upstream changes | [UPSTREAM_MERGE_GUIDE.md](docs/UPSTREAM_MERGE_GUIDE.md) and [UPSTREAM_MAP.md](docs/UPSTREAM_MAP.md) |
| Contribute | [CONTRIBUTING.md](CONTRIBUTING.md) |

## 🚀 Quick start

You need Node.js 18+ (for zero-clone `npx`) and Python 3.11 or newer.

### One-command install & self-update (no manual clone)
```bash
npx github:varunagarwal-pro/OmniSkillsCraft install --tool claude --project /path/to/project
npx github:varunagarwal-pro/OmniSkillsCraft update --project /path/to/project
```

### Or from a local clone
```bash
git clone https://github.com/varunagarwal-pro/OmniSkillsCraft.git
cd OmniSkillsCraft
python scripts/install.py --tool claude --project /path/to/project
python scripts/install.py --update --project /path/to/project
```

Replace `claude` with your agent, then start a new session and ask: *"Which skill should I use to fix a slow page?"*

| Agent | Option | Guide |
|---|---|---|
| Claude Code | `claude` | [Setup](docs/setup/claude-code.md) |
| Codex | `codex` | [Setup](docs/setup/codex.md) |
| Visual Studio | `visualstudio` | [Setup](docs/setup/visual-studio.md) |
| VS Code and GitHub Copilot | `vscode` or `copilot` | [Setup](docs/setup/copilot.md) |
| Cursor | `cursor` | [Setup](docs/setup/cursor.md) |
| Gemini CLI | `gemini` | [Setup](docs/setup/gemini-cli.md) |
| Antigravity | `antigravity` | [Setup](docs/setup/antigravity.md) |
| OpenCode | `opencode` | [Setup](docs/setup/opencode.md) |
| Command Code | `commandcode` | [Setup](docs/setup/command-code.md) |
| Windsurf | `windsurf` | [Setup](docs/setup/windsurf.md) |
| Kiro, Cline, Junie, Zed | `kiro`, `cline`, `junie`, `zed` | [Setup](docs/setup/other-agents.md) |
| Devin, Droid, Kimi, Muse, Pi, Qwen, Hermes and others | `agents`, or a plugin | [Setup](docs/setup/other-agents.md) |

Using several of them? See [one install for all your tools](docs/setup/README.md#several-agents-in-one-project).

Your own `AGENTS.md` stays in charge: it outranks every skill, and the installer never changes it. See [how they work together](docs/setup/agents-md.md).

## 📦 Packs

Every installed skill takes a little room in each session, so install only the packs you use. The default is `core,quality,knowledge`. A skill or command that needs another skill brings it along, also from another pack, and the installer names the ones that are only useful beside it.

Every skill can start by itself when your request fits, and you can always name one. A skill that has several sources is one text, written from all of them: `recipes/abilities/` says where each part went.

Private and project-specific skills of the maintainer are not part of this repository.

| Pack | Skills | What it covers |
|---|---|---|
{{PACKS}}

```bash
python scripts/install.py --list
python scripts/install.py --tool claude --project /path/to/project --pack core,web --skill research
```

## ⚙️ Installer options

| Option | Effect |
|---|---|
| `--scope user` | Install for all your projects |
| `--dry-run` | Show what would happen |
| `--check` | Show missing and locally changed skills, commands and reviewers. Add `--strict` to fail on changes or missing install fingerprints |
| `--update` | Refresh the existing managed selection and preserve private skills and local edits. Add `--dry-run` to preview |
| `--rollback` | Restore the previous copies from the last update in this scope. Add `--dry-run` to preview |
| `--agents-md` | Create a starter `AGENTS.md` if it is missing. An existing file is never changed |
| `--profile phase-cadence` | Run tests and commit once for each phase, not after each task |
| `--protocols` | Also install [11 strict, binding rules](docs/setup/protocols.md) that win over the skills. An existing one is never replaced |
| `--no-protocols` | Remove them, and the notes in the skills that lead to them |
| `--no-profile` | Forget the profile and locks of that folder |
| `--guards` | Ask you before commits, pushes, deletes, server commands, reading credentials and changes to your rules. See [guards](docs/setup/guards.md) |
| `--start-note` | Add a short note to every session in Claude Code and Codex that reminds the agent to check its skills. Off unless you ask: see [the setup guide](docs/setup/README.md#the-start-up-note) |
| `--lock-manual` | Keeps author-marked skills such as `ea` and `wayfinder` for named invocation in Claude Code, Codex and OpenCode 2.7.0. Off by default. [OpenCode setup](docs/setup/opencode.md#manual-only-skills) |
| `--private DIR` | Also install your own skills from a folder. One with the same name as a skill here replaces it |
| `--prune` | Remove skills that are not in this selection |
| `--link` | Link instead of copy, so that `git pull` updates the skills |
| `--force` | Replace a skill of the same name that was not installed by this script, after a backup |
| `--uninstall` | Remove the skills, commands, reviewers and protocols that this installer added. Narrow it with `--pack` or `--skill`. Add `--purge` to also remove installed guards, start-up note, and their managed hook entries |

## The skills

| Mark | Meaning |
|---|---|
| ⭐ | The skill is this one, with small corrections at most |
| ✍️ | Our text was written from this skill and the others in its row |
| 📄 | One of its files is used by the skill |
| — | This collection contributed nothing to the skill |
| \* | Varun Agarwal's version of someone else's work, credited in [PROVENANCE.md](docs/PROVENANCE.md#varun-agarwals-skills-that-build-on-other-work) |

The names in the last four columns are the original names. The reasons are in [PROVENANCE.md](docs/PROVENANCE.md). The [historical results](evals/results/README.md) compare selected donors on small tasks. The [release campaign](evals/README.md) qualifies the eligible donors, records per-task losses, and checks release-critical outcomes separately.

{{TABLE}}

## 🔒 Network use

This repository adds no telemetry. Some skills use tools that go online when you run them, for example a browser or an issue tracker. The visual brainstorming screen from SuperPowers can load a logo from its author's website, which would reveal the version you use. That is **off** here; `SUPERPOWERS_ENABLE_LOGO=1` turns it on. The scripts in `hooks/` and `guards/` are not active by default.

## 🗂️ Repository layout

| Path | Contents | Edit it? |
|---|---|---|
| `sources/addy`, `sources/matt`, `sources/superpowers` | Upstream copies, not edited | No, `sync.py` does |
| `sources/own` | Our own skills | Yes |
| `sources/merged` | The skills written from several sources | Yes |
| `recipes/abilities` | Where each part of every source went, or why it was left out | Yes |
| `recipes/skills.toml` | What is merged from where, and why | Yes |
| `recipes/guide.toml` | One line and one example for each skill | Yes |
| `guards/` | A check that runs before each tool call | Yes |
| `evals/triggers.toml` | Requests that must lead to the right skill | Yes |
| `evals/tasks` | The tasks used to compare the skills | Yes |
| `evals/results` | What came out, written by `scripts/measure.py` | No |
| `profiles/`, `templates/`, `docs/setup/` | Options, starter files and setup guides | Yes |
| `skills/`, `commands/`, `agents/`, `hooks/`, this file | **Generated** by `scripts/build.py` | No |

## 📄 Licence and credit

The original work here is under the [MIT licence](LICENSE). The collections keep their own copyright and licences: all MIT. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Every skill folder has a `NOTICE.md` with the licences that apply to it.

This project is not affiliated with or endorsed by the authors of the collections.
