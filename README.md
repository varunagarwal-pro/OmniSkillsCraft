# 🧰 OmniSkillsCraft

![Skills](https://img.shields.io/badge/skills-83-blue) ![Merged](https://img.shields.io/badge/merged-21-brightgreen) ![Licence](https://img.shields.io/badge/licence-MIT_and_BSD--3--Clause-lightgrey)

One set of 83 skills for AI coding agents, with one skill for each job.

A **skill** is a folder with a `SKILL.md` file that tells an agent how to do one kind of work well. Several good collections exist, and they overlap: three of them have their own skill for debugging, for example. OmniSkillsCraft compares them, keeps the strongest version as the baseline and adds the best parts of the others.

It is built from [SuperPowers](https://github.com/obra/superpowers) by Jesse Vincent, [Agent Skills](https://github.com/addyosmani/agent-skills) by Addy Osmani, [Skills](https://github.com/mattpocock/skills) by Matt Pocock, and Varun Agarwal's own engineering skills. The Dart and Flutter skills are based on those of the [Dart and Flutter teams](https://github.com/flutter/agent-plugins).

| I want to | Go to |
|---|---|
| Install it in my agent | [Quick start](#-quick-start), or the [setup guides](docs/setup/README.md) |
| Find the right skill | [SKILLS_GUIDE.md](SKILLS_GUIDE.md) |
| See where each skill comes from | [The skills](#the-skills) |
| Bring in upstream changes | [UPSTREAM_MERGE_GUIDE.md](docs/UPSTREAM_MERGE_GUIDE.md) and [UPSTREAM_MAP.md](docs/UPSTREAM_MAP.md) |
| Contribute | [CONTRIBUTING.md](CONTRIBUTING.md) |

## 🚀 Quick start

You need Git and Python 3.11 or newer.

```bash
git clone https://github.com/varunagarwal-pro/OmniSkillsCraft.git
cd OmniSkillsCraft
python scripts/install.py --tool claude --project /path/to/project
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

Every installed skill takes a little room in each session, so install only the packs you use. The default is `core,quality,knowledge`. A skill that another one needs is added automatically.

| Pack | Skills | What it covers |
|---|---|---|
| `core` | 20 | Idea to merged code: design, spec, plan, build, test, debug, review |
| `quality` | 7 | Security, performance, accessibility, constraints, simplification |
| `web` | 6 | Frontend, APIs, browser testing, TypeScript |
| `ops` | 5 | CI/CD, shipping, observability, migration |
| `knowledge` | 8 | Docs, context, research, handoff, skill writing |
| `extras` | 13 | Planning on issue trackers, prototypes, learning and writing helpers |
| `dart-flutter` | 11 | Dart and Flutter engineering |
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
| `--check` | Show what is installed and whether it is complete |
| `--agents-md` | Create a starter `AGENTS.md` if it is missing. An existing file is never changed |
| `--profile phase-cadence` | Run tests and commit once for each phase, not after each task |
| `--no-profile` | Forget the profile and locks of that folder |
| `--lock-manual` | Stop manual skills from starting by themselves in Claude Code and Codex |
| `--private DIR` | Also install your own skills from a folder |
| `--prune` | Remove skills that are not in this selection |
| `--link` | Link instead of copy, so that `git pull` updates the skills |
| `--force` | Replace a skill of the same name that was not installed by this script, after a backup |
| `--uninstall` | Remove what this installer added. Narrow it with `--pack` or `--skill` |

## The skills

| Mark | Meaning |
|---|---|
| ⭐ | The baseline: this skill was kept whole and is the main text |
| ➕ | Its best sections were copied into the skill, and its full text is kept beside it |
| 📎 | Its full text is kept beside the skill, for special cases |
| 📄 | One of its files is used by the skill |
| — | This collection contributed nothing to the skill |
| \* | Varun Agarwal's version of someone else's work, credited in [PROVENANCE.md](docs/PROVENANCE.md#varun-agarwals-skills-that-build-on-other-work) |

The names in the last four columns are the original names. The choices come from reading the skills. They have not been measured against each other. The reasons are in [PROVENANCE.md](docs/PROVENANCE.md).

### core: Idea to merged code: design, spec, plan, build, test, debug, review

| No. | Skill | Use it when | Matt Pocock | Addy Osmani | Varun Agarwal | SuperPowers |
|---|---|---|---|---|---|---|
| 1 | [`brainstorming`](skills/brainstorming/SKILL.md) | You have an idea, clear or vague, and want a design before any code | — | ➕ `idea-refine` | — | ⭐ `brainstorming` |
| 2 | [`code-review-and-quality`](skills/code-review-and-quality/SKILL.md) | Code needs a review before it is merged | ➕ `code-review` | ⭐ `code-review-and-quality` | ➕ `review-governance` | ➕ `requesting-code-review` |
| 3 | [`diagnosing-bugs`](skills/diagnosing-bugs/SKILL.md) | Something is broken, slow or fails now and then | ⭐ `diagnosing-bugs` | ➕ `debugging-and-error-recovery` | — | ➕ `systematic-debugging` |
| 4 | [`dispatching-parallel-agents`](skills/dispatching-parallel-agents/SKILL.md) | Several independent problems can be worked on at the same time | — | — | — | ⭐ `dispatching-parallel-agents` |
| 5 | [`doubt-driven-development`](skills/doubt-driven-development/SKILL.md) | A decision is risky or hard to undo, and a second opinion should attack it | — | ⭐ `doubt-driven-development` | — | — |
| 6 | [`executing-plans`](skills/executing-plans/SKILL.md) | A written plan is ready and one agent should carry it out | 📎 `implement` | — | — | ⭐ `executing-plans` |
| 7 | [`finishing-a-development-branch`](skills/finishing-a-development-branch/SKILL.md) | A branch is complete and must be merged, turned into a pull request or dropped | — | — | — | ⭐ `finishing-a-development-branch` |
| 8 | [`git-workflow-and-versioning`](skills/git-workflow-and-versioning/SKILL.md) | Commits, branches, conflicts, versions and changelogs | 📎 `git-guardrails-claude-code` | ⭐ `git-workflow-and-versioning` | — | — |
| 9 | [`grilling`](skills/grilling/SKILL.md) | You want hard questions about a plan, or your request is still unclear | ⭐ `grilling`<br>📎 `grill-me`<br>📎 `grill-with-docs` | ➕ `interview-me` | — | — |
| 10 | [`incremental-implementation`](skills/incremental-implementation/SKILL.md) | A change touches several files and should grow in small working steps | — | ⭐ `incremental-implementation` | — | — |
| 11 | [`pr`](skills/pr/SKILL.md) | You need the text for a pull request | ⭐ `pr` | — | — | — |
| 12 | [`receiving-code-review`](skills/receiving-code-review/SKILL.md) | You received review comments and must judge and handle them | — | — | — | ⭐ `receiving-code-review` |
| 13 | [`source-driven-development`](skills/source-driven-development/SKILL.md) | Code must follow the current official documentation, not memory | — | ⭐ `source-driven-development` | — | — |
| 14 | [`spec-driven-development`](skills/spec-driven-development/SKILL.md) | You need a written specification: goals, scope and how to tell it is done | 📎 `to-spec` | ⭐ `spec-driven-development` | — | 📄 `brainstorming` (builder-check-prompt.md) |
| 15 | [`subagent-driven-development`](skills/subagent-driven-development/SKILL.md) | A plan is ready, and a fresh helper agent should build and review each task | ➕ `implement-spec` | — | — | ⭐ `subagent-driven-development` |
| 16 | [`test-driven-development`](skills/test-driven-development/SKILL.md) | You add behaviour or fix a bug, with the failing test first | ➕ `tdd` | ➕ `test-driven-development` | — | ⭐ `test-driven-development` |
| 17 | [`using-agent-skills`](skills/using-agent-skills/SKILL.md) | You do not know which skill fits the job | 📎 `ask-matt` | ⭐ `using-agent-skills` | — | ➕ `using-superpowers` |
| 18 | [`using-git-worktrees`](skills/using-git-worktrees/SKILL.md) | New work needs its own folder and branch, separate from the current one | — | — | — | ⭐ `using-git-worktrees` |
| 19 | [`verification-before-completion`](skills/verification-before-completion/SKILL.md) | Before anyone says that work is finished, fixed or passing | — | — | ➕ `evidence-rules` | ⭐ `verification-before-completion` |
| 20 | [`writing-plans`](skills/writing-plans/SKILL.md) | A specification is agreed and must become small, ordered tasks | ➕ `to-tickets` | ➕ `planning-and-task-breakdown` | — | ⭐ `writing-plans` |

### quality: Security, performance, accessibility, constraints, simplification

| No. | Skill | Use it when | Matt Pocock | Addy Osmani | Varun Agarwal | SuperPowers |
|---|---|---|---|---|---|---|
| 21 | [`accessibility-engineering`](skills/accessibility-engineering/SKILL.md) | A web page must work with a keyboard and a screen reader | — | ⭐ `accessibility-engineering` | — | — |
| 22 | [`code-simplification`](skills/code-simplification/SKILL.md) | Code works but is hard to read | — | ⭐ `code-simplification` | — | — |
| 23 | [`codebase-design`](skills/codebase-design/SKILL.md) | You design a module and want a small interface that hides the details | ⭐ `codebase-design` | — | — | — |
| 24 | [`constraint-driven-development`](skills/constraint-driven-development/SKILL.md) | The project needs a written quality standard that nobody can quietly lower | — | ⭐ `constraint-driven-development` | 📎 `setup-pre-commit`\* | — |
| 25 | [`improve-codebase-architecture`](skills/improve-codebase-architecture/SKILL.md) | You want a report on where the structure of a codebase could improve | ⭐ `improve-codebase-architecture` | — | — | — |
| 26 | [`performance-optimization`](skills/performance-optimization/SKILL.md) | Something is too slow, and you want measurements before changes | — | ⭐ `performance-optimization` | — | — |
| 27 | [`security-and-hardening`](skills/security-and-hardening/SKILL.md) | Code handles user input, sign-in, secrets or outside services | — | ⭐ `security-and-hardening` | ➕ `credential-and-edge-guardrails` | — |

### web: Frontend, APIs, browser testing, TypeScript

| No. | Skill | Use it when | Matt Pocock | Addy Osmani | Varun Agarwal | SuperPowers |
|---|---|---|---|---|---|---|
| 28 | [`api-and-interface-design`](skills/api-and-interface-design/SKILL.md) | You design an API or a boundary between modules | — | ⭐ `api-and-interface-design` | — | — |
| 29 | [`browser-testing-with-devtools`](skills/browser-testing-with-devtools/SKILL.md) | A page must be checked in a real browser (needs the Chrome DevTools MCP server) | — | ⭐ `browser-testing-with-devtools` | — | — |
| 30 | [`frontend-ui-engineering`](skills/frontend-ui-engineering/SKILL.md) | You build or change a web interface | — | ⭐ `frontend-ui-engineering` | — | — |
| 31 | [`migrate-to-shoehorn`](skills/migrate-to-shoehorn/SKILL.md) | TypeScript tests use `as` to fake types | ⭐ `migrate-to-shoehorn` | — | — | — |
| 32 | [`react-doctor`](skills/react-doctor/SKILL.md) | You want an automatic health check of a React project | — | — | ⭐ `react-doctor` | — |
| 33 | [`setup-ts-deep-modules`](skills/setup-ts-deep-modules/SKILL.md) | A TypeScript project should enforce its module boundaries | ⭐ `setup-ts-deep-modules` | — | — | — |

### ops: CI/CD, shipping, observability, migration

| No. | Skill | Use it when | Matt Pocock | Addy Osmani | Varun Agarwal | SuperPowers |
|---|---|---|---|---|---|---|
| 34 | [`ci-cd-and-automation`](skills/ci-cd-and-automation/SKILL.md) | You set up or repair automatic builds, tests and releases | — | ⭐ `ci-cd-and-automation` | — | — |
| 35 | [`deprecation-and-migration`](skills/deprecation-and-migration/SKILL.md) | An old feature, API or system must be replaced and removed | — | ⭐ `deprecation-and-migration` | — | — |
| 36 | [`fork-maintenance`](skills/fork-maintenance/SKILL.md) | Your customised fork must take in upstream changes without losing anything | — | — | ⭐ `fork-maintenance` | — |
| 37 | [`observability-and-instrumentation`](skills/observability-and-instrumentation/SKILL.md) | You need logs, metrics and alerts to see what happens in production | — | ⭐ `observability-and-instrumentation` | — | — |
| 38 | [`shipping-and-launch`](skills/shipping-and-launch/SKILL.md) | You are about to release to real users | — | ⭐ `shipping-and-launch` | — | — |

### knowledge: Docs, context, research, handoff, skill writing

| No. | Skill | Use it when | Matt Pocock | Addy Osmani | Varun Agarwal | SuperPowers |
|---|---|---|---|---|---|---|
| 39 | [`context-engineering`](skills/context-engineering/SKILL.md) | The agent needs the right files and rules, or must read something very large | — | ⭐ `context-engineering` | ➕ `chunked-file-reading` | — |
| 40 | [`documentation-and-adrs`](skills/documentation-and-adrs/SKILL.md) | You write or update documentation, or record why a decision was made | ➕ `domain-modeling` | ⭐ `documentation-and-adrs` | ➕ `surgical-doc-editing`<br>📎 `markdown-house-style` | — |
| 41 | [`domain-modeling`](skills/domain-modeling/SKILL.md) | The project needs agreed terms and a glossary | ⭐ `domain-modeling` | — | — | — |
| 42 | [`handoff`](skills/handoff/SKILL.md) | You end a session and another one must continue | ⭐ `handoff`<br>📎 `claude-handoff` | — | — | — |
| 43 | [`perfect-docs`](skills/perfect-docs/SKILL.md) | A library needs a complete documentation site | ⭐ `perfect-docs` | — | — | — |
| 44 | [`research`](skills/research/SKILL.md) | A question needs an answer from reliable sources, saved as a file | ⭐ `research` | — | — | — |
| 45 | [`retro`](skills/retro/SKILL.md) | A session is over and you want the next one to go better | ⭐ `retro` | — | — | 📎 `diagnosing-superpowers` |
| 46 | [`writing-skills`](skills/writing-skills/SKILL.md) | You create or improve a skill | ➕ `writing-for-agents` | — | — | ⭐ `writing-skills` |

### extras: Planning on issue trackers, prototypes, learning and writing helpers

| No. | Skill | Use it when | Matt Pocock | Addy Osmani | Varun Agarwal | SuperPowers |
|---|---|---|---|---|---|---|
| 47 | [`article-writing`](skills/article-writing/SKILL.md) | You want to turn rough notes or ideas into an article | ⭐ `writing-shape`<br>➕ `writing-fragments`<br>➕ `writing-beats` | — | — | — |
| 48 | [`ea`](skills/ea/SKILL.md) | You want an assistant that manages work for you and remembers what it learns | ⭐ `ea` | — | 📎 `chief-of-staff`\* | — |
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

### dart-flutter: Dart and Flutter engineering

| No. | Skill | Use it when | Adapted from the Dart and Flutter teams' skills |
|---|---|---|---|
| 60 | [`dart-cli-development`](skills/dart-cli-development/SKILL.md) | You build a command-line tool in Dart | `dart-build-cli-app` |
| 61 | [`dart-code-quality`](skills/dart-code-quality/SKILL.md) | Dart code has analyzer warnings or old-style syntax | `dart-run-static-analysis`, `dart-use-pattern-matching` |
| 62 | [`dart-dependency-management`](skills/dart-dependency-management/SKILL.md) | `pub get` fails or packages need an update | `dart-resolve-package-conflicts` |
| 63 | [`dart-testing`](skills/dart-testing/SKILL.md) | You write Dart unit tests, mocks or coverage reports | `dart-add-unit-test`, `dart-collect-coverage`, `dart-generate-test-mocks`, `dart-migrate-to-checks-package` |
| 64 | [`flutter-architecture`](skills/flutter-architecture/SKILL.md) | You structure a Flutter app into layers | `flutter-apply-architecture-best-practices` |
| 65 | [`flutter-debugging`](skills/flutter-debugging/SKILL.md) | A Flutter app shows layout errors or crashes | `dart-fix-runtime-errors`, `flutter-fix-layout-issues` |
| 66 | [`flutter-localization`](skills/flutter-localization/SKILL.md) | A Flutter app needs more than one language | `flutter-setup-localization` |
| 67 | [`flutter-navigation`](skills/flutter-navigation/SKILL.md) | You set up routes, deep links or tabs in Flutter | `flutter-setup-declarative-routing` |
| 68 | [`flutter-networking`](skills/flutter-networking/SKILL.md) | A Flutter app calls an API or parses JSON | `flutter-implement-json-serialization`, `flutter-use-http-package` |
| 69 | [`flutter-testing`](skills/flutter-testing/SKILL.md) | You test Flutter widgets or whole user journeys | `flutter-add-integration-test`, `flutter-add-widget-test` |
| 70 | [`flutter-ui-development`](skills/flutter-ui-development/SKILL.md) | You build Flutter screens that fit every size | `flutter-add-widget-preview`, `flutter-build-responsive-layout` |

### android: Android, Android TV and Fire TV

| No. | Skill | Use it when | Matt Pocock | Addy Osmani | Varun Agarwal | SuperPowers |
|---|---|---|---|---|---|---|
| 71 | [`android-release-engineering`](skills/android-release-engineering/SKILL.md) | You version, sign, check and publish an Android app | — | — | ⭐ `android-release-engineering` | — |
| 72 | [`android-service-reliability`](skills/android-service-reliability/SKILL.md) | An Android background or VPN service stops or hangs | — | — | ⭐ `android-service-reliability` | — |
| 73 | [`android-tv-development`](skills/android-tv-development/SKILL.md) | You build an app that is used with a TV remote | — | — | ⭐ `android-tv-development` | — |
| 74 | [`fire-tv-diagnostics`](skills/fire-tv-diagnostics/SKILL.md) | An app misbehaves on a Fire TV device | — | — | ⭐ `fire-tv-diagnostics` | — |

### infra: Servers, deployment, DNS, edge, repository governance

| No. | Skill | Use it when | Matt Pocock | Addy Osmani | Varun Agarwal | SuperPowers |
|---|---|---|---|---|---|---|
| 75 | [`chatops-bot-operations`](skills/chatops-bot-operations/SKILL.md) | You change or release a chat bot that runs server commands | — | — | ⭐ `chatops-bot-operations` | — |
| 76 | [`cloudflare-administration`](skills/cloudflare-administration/SKILL.md) | You change DNS, firewall or Workers at Cloudflare | — | — | ⭐ `cloudflare-administration` | — |
| 77 | [`dns-filter-management`](skills/dns-filter-management/SKILL.md) | You maintain a DNS blocklist or an app broke because of one | — | — | ⭐ `dns-filter-management` | — |
| 78 | [`dns-resolver-configuration`](skills/dns-resolver-configuration/SKILL.md) | The DNS servers built into an app or router change | — | — | ⭐ `dns-resolver-configuration` | — |
| 79 | [`reliable-scripting`](skills/reliable-scripting/SKILL.md) | You write or run a script that changes files or calls other programs | — | — | ⭐ `reliable-scripting` | — |
| 80 | [`remote-server-administration`](skills/remote-server-administration/SKILL.md) | You check or change servers over SSH | — | — | ⭐ `remote-server-administration` | — |
| 81 | [`service-deployment`](skills/service-deployment/SKILL.md) | You release a service to one or more servers | — | — | ⭐ `service-deployment` | — |
| 82 | [`task-tracking`](skills/task-tracking/SKILL.md) | Approved work needs a progress list that stays in the repository | — | — | ⭐ `task-tracking` | — |
| 83 | [`text-encoding-repair`](skills/text-encoding-repair/SKILL.md) | A file shows garbled characters | — | — | ⭐ `text-encoding-repair` | — |

## 🔒 Network use

This repository adds no telemetry. Some skills use tools that go online when you run them, for example a browser, an issue tracker or the `react-doctor` scanner, which has its own telemetry settings. The visual brainstorming screen from SuperPowers can load a logo from its author's website, which would reveal the version you use. That is **off** here; `SUPERPOWERS_ENABLE_LOGO=1` turns it on. The scripts in `hooks/` are not active by default.

## 🗂️ Repository layout

| Path | Contents | Edit it? |
|---|---|---|
| `sources/addy`, `sources/matt`, `sources/superpowers` | Upstream copies, not edited | No, `sync.py` does |
| `sources/flutter` | Dart and Flutter skills, adapted from the teams' originals | Yes |
| `sources/own` | Our own skills | Yes |
| `recipes/skills.toml` | What is merged from where, and why | Yes |
| `recipes/guide.toml` | One line and one example for each skill | Yes |
| `profiles/`, `templates/`, `docs/setup/` | Options, starter files and setup guides | Yes |
| `skills/`, `commands/`, `agents/`, `hooks/`, this file | **Generated** by `scripts/build.py` | No |

## 📄 Licence and credit

The original work here is under the [MIT licence](LICENSE). The collections keep their own copyright and licences: MIT, and BSD-3-Clause for the Dart and Flutter material. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Every skill folder has a `NOTICE.md` with the licences that apply to it.

This project is not affiliated with or endorsed by the authors of the collections.
