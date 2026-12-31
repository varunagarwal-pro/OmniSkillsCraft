# 🧰 OmniSkillsCraft

![Skills](https://img.shields.io/badge/skills-72-blue) ![Merged](https://img.shields.io/badge/merged-19-brightgreen) ![Licence](https://img.shields.io/badge/licence-MIT-lightgrey)

One set of 72 skills for AI coding agents, with one skill for each job.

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
| `core` | 20 | Idea to merged code: design, spec, plan, build, test, debug, review |
| `quality` | 7 | Security, performance, accessibility, constraints, simplification |
| `web` | 5 | Frontend, APIs, browser testing, TypeScript |
| `ops` | 5 | CI/CD, shipping, observability, migration |
| `knowledge` | 9 | Docs, context, research, handoff, skill writing |
| `extras` | 13 | Planning on issue trackers, prototypes, learning and writing helpers |
| `android` | 4 | Android, Android TV and Fire TV |
| `infra` | 9 | Servers, deployment, DNS, edge, repository governance |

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

### core: Idea to merged code: design, spec, plan, build, test, debug, review

| No. | Skill | Use it when | Matt Pocock | Addy Osmani | Varun Agarwal | SuperPowers |
|---|---|---|---|---|---|---|
| 1 | [`brainstorming`](skills/brainstorming/SKILL.md) | You have an idea, clear or vague, and want a design before any code | — | ✍️ `idea-refine` | — | ✍️ `brainstorming` |
| 2 | [`code-review-and-quality`](skills/code-review-and-quality/SKILL.md) | Code needs a review before it is merged | ✍️ `code-review` | ✍️ `code-review-and-quality` | ✍️ `review-governance` | ✍️ `requesting-code-review` |
| 3 | [`diagnosing-bugs`](skills/diagnosing-bugs/SKILL.md) | Something is broken, slow or fails now and then | ✍️ `diagnosing-bugs` | ✍️ `debugging-and-error-recovery` | — | ✍️ `systematic-debugging` |
| 4 | [`dispatching-parallel-agents`](skills/dispatching-parallel-agents/SKILL.md) | Several independent problems can be worked on at the same time | — | — | — | ⭐ `dispatching-parallel-agents` |
| 5 | [`doubt-driven-development`](skills/doubt-driven-development/SKILL.md) | A decision is risky or hard to undo, and a second opinion should attack it | — | ⭐ `doubt-driven-development` | — | — |
| 6 | [`executing-plans`](skills/executing-plans/SKILL.md) | A written plan is ready and one agent should carry it out | ✍️ `implement` | — | — | ✍️ `executing-plans` |
| 7 | [`finishing-a-development-branch`](skills/finishing-a-development-branch/SKILL.md) | A branch is complete and must be merged, turned into a pull request or dropped | — | — | — | ⭐ `finishing-a-development-branch` |
| 8 | [`git-workflow-and-versioning`](skills/git-workflow-and-versioning/SKILL.md) | Commits, branches, conflicts, versions and changelogs | ✍️ `git-guardrails-claude-code` | ✍️ `git-workflow-and-versioning` | — | — |
| 9 | [`grilling`](skills/grilling/SKILL.md) | You want hard questions about a plan, or your request is still unclear | ✍️ `grilling` | ✍️ `interview-me` | — | — |
| 10 | [`incremental-implementation`](skills/incremental-implementation/SKILL.md) | A change touches several files and should grow in small working steps | — | ⭐ `incremental-implementation` | — | — |
| 11 | [`pr`](skills/pr/SKILL.md) | You need the text for a pull request | ⭐ `pr` | — | — | — |
| 12 | [`receiving-code-review`](skills/receiving-code-review/SKILL.md) | You received review comments and must judge and handle them | — | — | — | ⭐ `receiving-code-review` |
| 13 | [`source-driven-development`](skills/source-driven-development/SKILL.md) | Code must follow the current official documentation, not memory | — | ⭐ `source-driven-development` | — | — |
| 14 | [`spec-driven-development`](skills/spec-driven-development/SKILL.md) | You need a written specification: goals, scope and how to tell it is done | ✍️ `to-spec` | ✍️ `spec-driven-development` | — | — |
| 15 | [`subagent-driven-development`](skills/subagent-driven-development/SKILL.md) | A plan is ready, and a fresh helper agent should build and review each task | ✍️ `implement-spec` | — | — | ✍️ `subagent-driven-development` |
| 16 | [`test-driven-development`](skills/test-driven-development/SKILL.md) | You add behaviour or fix a bug, with the failing test first | ✍️ `tdd` | ✍️ `test-driven-development` | — | ✍️ `test-driven-development` |
| 17 | [`using-agent-skills`](skills/using-agent-skills/SKILL.md) | You do not know which skill fits the job | ✍️ `ask-matt` | ✍️ `using-agent-skills` | — | ✍️ `using-superpowers` |
| 18 | [`using-git-worktrees`](skills/using-git-worktrees/SKILL.md) | New work needs its own folder and branch, separate from the current one | — | — | — | ⭐ `using-git-worktrees` |
| 19 | [`verification-before-completion`](skills/verification-before-completion/SKILL.md) | Before anyone says that work is finished, fixed or passing | — | — | ✍️ `evidence-rules` | ✍️ `verification-before-completion` |
| 20 | [`writing-plans`](skills/writing-plans/SKILL.md) | A specification is agreed and must become small, ordered tasks | ✍️ `to-tickets` | ✍️ `planning-and-task-breakdown` | — | ✍️ `writing-plans` |

### quality: Security, performance, accessibility, constraints, simplification

| No. | Skill | Use it when | Matt Pocock | Addy Osmani | Varun Agarwal | SuperPowers |
|---|---|---|---|---|---|---|
| 21 | [`accessibility-engineering`](skills/accessibility-engineering/SKILL.md) | A web page must work with a keyboard and a screen reader | — | ⭐ `accessibility-engineering` | — | — |
| 22 | [`code-simplification`](skills/code-simplification/SKILL.md) | Code works but is hard to read | — | ⭐ `code-simplification` | — | — |
| 23 | [`codebase-design`](skills/codebase-design/SKILL.md) | You design a module and want a small interface that hides the details | ⭐ `codebase-design` | — | — | — |
| 24 | [`constraint-driven-development`](skills/constraint-driven-development/SKILL.md) | The project needs a written quality standard that nobody can quietly lower | — | ✍️ `constraint-driven-development` | ✍️ `setup-pre-commit`\* | — |
| 25 | [`improve-codebase-architecture`](skills/improve-codebase-architecture/SKILL.md) | You want a report on where the structure of a codebase could improve | ⭐ `improve-codebase-architecture` | — | — | — |
| 26 | [`performance-optimization`](skills/performance-optimization/SKILL.md) | Something is too slow, and you want measurements before changes | — | ⭐ `performance-optimization` | — | — |
| 27 | [`security-and-hardening`](skills/security-and-hardening/SKILL.md) | Code handles user input, sign-in, secrets or outside services | — | ✍️ `security-and-hardening` | ✍️ `credential-and-edge-guardrails` | — |

### web: Frontend, APIs, browser testing, TypeScript

| No. | Skill | Use it when | Matt Pocock | Addy Osmani | Varun Agarwal | SuperPowers |
|---|---|---|---|---|---|---|
| 28 | [`api-and-interface-design`](skills/api-and-interface-design/SKILL.md) | You design an API or a boundary between modules | — | ⭐ `api-and-interface-design` | — | — |
| 29 | [`browser-testing-with-devtools`](skills/browser-testing-with-devtools/SKILL.md) | A page must be checked in a real browser (needs the Chrome DevTools MCP server) | — | ⭐ `browser-testing-with-devtools` | — | — |
| 30 | [`frontend-ui-engineering`](skills/frontend-ui-engineering/SKILL.md) | You build or change a web interface | — | ⭐ `frontend-ui-engineering` | — | — |
| 31 | [`migrate-to-shoehorn`](skills/migrate-to-shoehorn/SKILL.md) | TypeScript tests use `as` to fake types | ⭐ `migrate-to-shoehorn` | — | — | — |
| 32 | [`setup-ts-deep-modules`](skills/setup-ts-deep-modules/SKILL.md) | A TypeScript project should enforce its module boundaries | ⭐ `setup-ts-deep-modules` | — | — | — |

### ops: CI/CD, shipping, observability, migration

| No. | Skill | Use it when | Matt Pocock | Addy Osmani | Varun Agarwal | SuperPowers |
|---|---|---|---|---|---|---|
| 33 | [`ci-cd-and-automation`](skills/ci-cd-and-automation/SKILL.md) | You set up or repair automatic builds, tests and releases | — | ⭐ `ci-cd-and-automation` | — | — |
| 34 | [`deprecation-and-migration`](skills/deprecation-and-migration/SKILL.md) | An old feature, API or system must be replaced and removed | — | ⭐ `deprecation-and-migration` | — | — |
| 35 | [`fork-maintenance`](skills/fork-maintenance/SKILL.md) | Your customised fork must take in upstream changes without losing anything | — | — | ⭐ `fork-maintenance` | — |
| 36 | [`observability-and-instrumentation`](skills/observability-and-instrumentation/SKILL.md) | You need logs, metrics and alerts to see what happens in production | — | ⭐ `observability-and-instrumentation` | — | — |
| 37 | [`shipping-and-launch`](skills/shipping-and-launch/SKILL.md) | You are about to release to real users | — | ⭐ `shipping-and-launch` | — | — |

### knowledge: Docs, context, research, handoff, skill writing

| No. | Skill | Use it when | Matt Pocock | Addy Osmani | Varun Agarwal | SuperPowers |
|---|---|---|---|---|---|---|
| 38 | [`context-engineering`](skills/context-engineering/SKILL.md) | The agent needs the right files and rules, or must read something very large | — | ✍️ `context-engineering` | ✍️ `chunked-file-reading` | — |
| 39 | [`diagnosing-sessions`](skills/diagnosing-sessions/SKILL.md) | A session went wrong, was slow or cost too much, and you want to know why, from its record | — | — | — | ✍️ `diagnosing-superpowers` |
| 40 | [`documentation-and-adrs`](skills/documentation-and-adrs/SKILL.md) | You write or update documentation, or record why a decision was made | ✍️ `domain-modeling` | ✍️ `documentation-and-adrs` | ✍️ `surgical-doc-editing`<br>✍️ `markdown-house-style` | — |
| 41 | [`domain-modeling`](skills/domain-modeling/SKILL.md) | The project needs agreed terms and a glossary | ⭐ `domain-modeling` | — | — | — |
| 42 | [`handoff`](skills/handoff/SKILL.md) | You end a session and another one must continue | ✍️ `handoff`<br>✍️ `claude-handoff` | — | — | — |
| 43 | [`perfect-docs`](skills/perfect-docs/SKILL.md) | A library needs a complete documentation site | ⭐ `perfect-docs` | — | — | — |
| 44 | [`research`](skills/research/SKILL.md) | A question needs an answer from reliable sources, saved as a file | ⭐ `research` | — | — | — |
| 45 | [`retro`](skills/retro/SKILL.md) | A session is over and you want the next one to go better | ⭐ `retro` | — | — | — |
| 46 | [`writing-skills`](skills/writing-skills/SKILL.md) | You create or improve a skill | ✍️ `writing-for-agents` | — | — | ✍️ `writing-skills` |

### extras: Planning on issue trackers, prototypes, learning and writing helpers

| No. | Skill | Use it when | Matt Pocock | Addy Osmani | Varun Agarwal | SuperPowers |
|---|---|---|---|---|---|---|
| 47 | [`article-writing`](skills/article-writing/SKILL.md) | You want to turn rough notes or ideas into an article | ✍️ `writing-shape`<br>✍️ `writing-fragments`<br>✍️ `writing-beats` | — | — | — |
| 48 | [`ea`](skills/ea/SKILL.md) | You want an assistant that manages work for you and remembers what it learns | ⭐ `ea` | — | — | — |
| 49 | [`loop-me`](skills/loop-me/SKILL.md) | You want to automate a repeated job and need its workflow written down | ⭐ `loop-me` | — | — | — |
| 50 | [`prototype`](skills/prototype/SKILL.md) | You want to see or feel an idea before you decide | ⭐ `prototype` | — | — | — |
| 51 | [`setup-matt-pocock-skills`](skills/setup-matt-pocock-skills/SKILL.md) | Once per repository, before the ticket skills: choose the tracker and labels | ⭐ `setup-matt-pocock-skills` | — | — | — |
| 52 | [`software-factory`](skills/software-factory/SKILL.md) | You design a system in which agents do development work | ⭐ `software-factory` | — | — | — |
| 53 | [`teach`](skills/teach/SKILL.md) | You want to learn a topic over several sessions | ⭐ `teach` | — | — | — |
| 54 | [`to-questionnaire`](skills/to-questionnaire/SKILL.md) | Someone else has the answers you need | ⭐ `to-questionnaire` | — | — | — |
| 55 | [`to-tickets`](skills/to-tickets/SKILL.md) | A plan must become tickets that show what blocks what | ⭐ `to-tickets` | — | — | — |
| 56 | [`triage`](skills/triage/SKILL.md) | Bug reports and pull requests are waiting to be sorted | ⭐ `triage` | — | — | — |
| 57 | [`wait-what`](skills/wait-what/SKILL.md) | The agent's last message made no sense to you | ⭐ `wait-what` | — | — | — |
| 58 | [`wayfinder`](skills/wayfinder/SKILL.md) | The project is too large and unclear for one session | ⭐ `wayfinder` | — | — | — |
| 59 | [`wizard`](skills/wizard/SKILL.md) | A person must do steps that an agent cannot, such as creating accounts | ⭐ `wizard` | — | — | — |

### android: Android, Android TV and Fire TV

| No. | Skill | Use it when | Matt Pocock | Addy Osmani | Varun Agarwal | SuperPowers |
|---|---|---|---|---|---|---|
| 60 | [`android-release-engineering`](skills/android-release-engineering/SKILL.md) | You version, sign, check and publish an Android app | — | — | ⭐ `android-release-engineering` | — |
| 61 | [`android-service-reliability`](skills/android-service-reliability/SKILL.md) | An Android background or VPN service stops or hangs | — | — | ⭐ `android-service-reliability` | — |
| 62 | [`android-tv-development`](skills/android-tv-development/SKILL.md) | You build an app that is used with a TV remote | — | — | ⭐ `android-tv-development` | — |
| 63 | [`fire-tv-diagnostics`](skills/fire-tv-diagnostics/SKILL.md) | An app misbehaves on a Fire TV device | — | — | ⭐ `fire-tv-diagnostics` | — |

### infra: Servers, deployment, DNS, edge, repository governance

| No. | Skill | Use it when | Matt Pocock | Addy Osmani | Varun Agarwal | SuperPowers |
|---|---|---|---|---|---|---|
| 64 | [`chatops-bot-operations`](skills/chatops-bot-operations/SKILL.md) | You change or release a chat bot that runs server commands | — | — | ⭐ `chatops-bot-operations` | — |
| 65 | [`cloudflare-administration`](skills/cloudflare-administration/SKILL.md) | You change DNS, firewall or Workers at Cloudflare | — | — | ⭐ `cloudflare-administration` | — |
| 66 | [`dns-filter-management`](skills/dns-filter-management/SKILL.md) | You maintain a DNS blocklist or an app broke because of one | — | — | ⭐ `dns-filter-management` | — |
| 67 | [`dns-resolver-configuration`](skills/dns-resolver-configuration/SKILL.md) | The DNS servers built into an app or router change | — | — | ⭐ `dns-resolver-configuration` | — |
| 68 | [`reliable-scripting`](skills/reliable-scripting/SKILL.md) | You write or run a script that changes files or calls other programs | — | — | ⭐ `reliable-scripting` | — |
| 69 | [`remote-server-administration`](skills/remote-server-administration/SKILL.md) | You check or change servers over SSH | — | — | ⭐ `remote-server-administration` | — |
| 70 | [`service-deployment`](skills/service-deployment/SKILL.md) | You release a service to one or more servers | — | — | ⭐ `service-deployment` | — |
| 71 | [`task-tracking`](skills/task-tracking/SKILL.md) | Approved work needs a progress list that stays in the repository | — | — | ⭐ `task-tracking` | — |
| 72 | [`text-encoding-repair`](skills/text-encoding-repair/SKILL.md) | A file shows garbled characters | — | — | ⭐ `text-encoding-repair` | — |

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
