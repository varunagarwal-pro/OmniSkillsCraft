# 🧭 Skills guide

![Skills](https://img.shields.io/badge/skills-83-blue) ![Manual](https://img.shields.io/badge/manual_only-15-orange)

Find the right skill, see what to say, and learn how the skills work together. Read section 1, then jump to what you need.

| Section | Use it to |
|---|---|
| [1. Start here](#1-start-here) | Learn the basics in two minutes |
| [2. How the skills fit together](#2-how-the-skills-fit-together) | See the path from idea to release |
| [3. Find a skill by goal](#3-find-a-skill-by-goal) | Look up a job |
| [4. Workflows](#4-workflows) | Follow several skills in order |
| [5. Similar skills](#5-similar-skills) | Choose between two |
| [6. All skills](#6-all-skills) | Browse everything, by pack |
| [7. Shortcuts](#7-shortcuts) | Use commands such as `/spec` |
| [8. Safety](#8-safety) | Know what asks for approval |
| [9. Problems](#9-problems) | Fix a skill that does not start |
| [10. Words explained](#10-words-explained) | Look up a term |
| [11. A to Z](#11-a-to-z) | Find a skill by name |
| [Old names](#old-names) | Find a skill you know from another collection |

## 1. Start here

A skill is a set of written instructions for one kind of job. **Name it in plain words**, and any agent that can see it will use it:

```text
Use the test-driven-development skill to fix the rounding bug.
```

Some agents also accept `/test-driven-development`. Often you need not name it at all: describe the job, and the agent chooses.

| Mark | Meaning |
|:---:|---|
| 🤖 | The agent may start this skill by itself when the job matches |
| 🔒 | Manual: the agent is told to wait until you ask for it by name. For a real lock in Claude Code or Codex, install with `--lock-manual` |

### Learn these ten first

| Skill | Use it when | Say this |
|---|---|---|
| `using-agent-skills` | You do not know which skill fits | "Which skill fits this job?" |
| `brainstorming` | You have an idea | "Let's brainstorm a price alert feature." |
| `grilling` | You have a plan and want it tested | "Grill me on this plan." |
| `writing-plans` | The design is agreed | "Write a plan for this." |
| `executing-plans` | The plan is ready | "Execute the plan." |
| `test-driven-development` | You build or fix something | "Fix this bug test-first." |
| `diagnosing-bugs` | Something is broken | "Find out why this fails." |
| `code-review-and-quality` | Before merging | "Review my changes since main." |
| `verification-before-completion` | The agent says it is done | "Prove that it works." |
| `handoff` | You stop for today | "Use handoff." |

> [!TIP]
> If you remember only one, remember `using-agent-skills`. Describe what you want, and it names the skill.

## 2. How the skills fit together

```mermaid
flowchart LR
  I[Idea, design still open] --> B[brainstorming]
  Q[Requirements are known] --> S[spec-driven-development]
  B --> P[writing-plans]
  S --> P
  P --> E[executing-plans]
  P --> SA[subagent-driven-development]
  E --> R[code-review-and-quality]
  SA --> R
  R --> V[verification-before-completion]
  V --> F[finishing-a-development-branch]
  F --> L[shipping-and-launch]
  G[grilling] -.tests.-> B
  G -.tests.-> P
  T[test-driven-development] -.inside every task.-> E
  T -.-> SA
  X[Something broke] --> D[diagnosing-bugs]
  D --> T
```

`brainstorming` and `spec-driven-development` each end in an approved document. Use one of them, not both.

Small jobs skip most of this. A bug needs `diagnosing-bugs` and a test, not a specification.

## 3. Find a skill by goal

| I want to | Skill |
|---|---|
| **Think** | |
| Turn a vague idea into a design | `brainstorming` |
| Be questioned about my plan | `grilling` |
| Challenge a risky decision | `doubt-driven-development` |
| See or feel an idea first | `prototype` |
| Get answers from someone else | `to-questionnaire` |
| Plan something too big for one session | `wayfinder` |
| **Plan** | |
| Write a specification | `spec-driven-development` |
| Break it into tasks | `writing-plans` |
| Put the tasks in an issue tracker | `to-tickets` |
| Keep a progress list in the repository | `task-tracking` |
| Look something up properly | `research` |
| **Build** | |
| Carry out a plan | `executing-plans`, or `subagent-driven-development` with helper agents |
| Build without a formal plan | `incremental-implementation` |
| Write tests first | `test-driven-development` |
| Follow the official documentation | `source-driven-development` |
| Build a web page | `frontend-ui-engineering` |
| Design an API | `api-and-interface-design` |
| Build a Flutter app | `flutter-architecture`, then `flutter-ui-development` |
| Build a TV app | `android-tv-development` |
| **Fix and improve** | |
| Find the cause of a bug | `diagnosing-bugs` |
| Make something faster | `performance-optimization` |
| Make code easier to read | `code-simplification` |
| Improve the structure of a codebase | `improve-codebase-architecture` |
| Fix garbled characters | `text-encoding-repair` |
| **Check** | |
| Review code | `code-review-and-quality` |
| Respond to a review | `receiving-code-review` |
| Check security | `security-and-hardening` |
| Check accessibility | `accessibility-engineering` |
| Test a page in a browser | `browser-testing-with-devtools` |
| Set a quality standard | `constraint-driven-development` |
| **Ship and run** | |
| Commit, branch or version | `git-workflow-and-versioning` |
| Write a pull request | `pr` |
| Set up automatic builds | `ci-cd-and-automation` |
| Launch to users | `shipping-and-launch` |
| Release an Android app | `android-release-engineering` |
| Deploy to my servers | `service-deployment` |
| Run something on a server | `remote-server-administration` |
| Change Cloudflare settings | `cloudflare-administration` |
| Add logs and alerts | `observability-and-instrumentation` |
| Remove an old feature | `deprecation-and-migration` |
| Update a fork from upstream | `fork-maintenance` |
| **Write and learn** | |
| Update documentation | `documentation-and-adrs` |
| Write an article | `article-writing` |
| Write a skill | `writing-skills` |
| Continue in a new session | `handoff` |
| Learn from a session | `retro` |
| Learn a topic | `teach` |

## 4. Workflows

### A new feature

1. `brainstorming` if the design is still open, or `spec-driven-development` if you know what you want
2. `writing-plans`: small tasks with checks
3. `using-git-worktrees`: a separate folder and branch
4. `executing-plans` or `subagent-driven-development`, with `test-driven-development` inside each task
5. `code-review-and-quality`, then `receiving-code-review`
6. `verification-before-completion`
7. `finishing-a-development-branch` and `pr`

### A bug

1. `diagnosing-bugs`: reproduce it, then find the cause
2. `test-driven-development`: a test that fails because of the bug, then the fix
3. `verification-before-completion`

### Work with an issue tracker

1. `setup-matt-pocock-skills`: once for each repository
2. `triage`: sort incoming reports
3. `wayfinder` for something large and unclear, or `to-tickets` for a finished specification
4. `executing-plans`: one ticket at a time

### Improve old code

1. `improve-codebase-architecture`: find what is worth changing
2. `codebase-design`: design the better interface
3. `code-simplification`: small steps without a change in behaviour
4. `code-review-and-quality`

### Launch

1. `security-and-hardening`, `performance-optimization` and, for a web page, `accessibility-engineering`
2. `observability-and-instrumentation`: make problems visible
3. `shipping-and-launch`: checklist, gradual release and a way back

### A service on your servers

1. `reliable-scripting`: write the scripts safely
2. `service-deployment`: preview, approve, deploy and verify
3. `remote-server-administration`: look at logs and health
4. `cloudflare-administration`: DNS and protection

### A Flutter app

1. `flutter-architecture`: the layers
2. `flutter-navigation` and `flutter-ui-development`: the screens
3. `flutter-networking`: the data
4. `dart-testing` and `flutter-testing`: the tests
5. `flutter-debugging` when something breaks
6. `android-release-engineering`: the Android release

### An app for Android TV or Fire TV

1. `android-tv-development`: remote control and layout
2. `android-service-reliability`: background work
3. `fire-tv-diagnostics`: logs from the device
4. `android-release-engineering`: version, sign and publish

### An article

`article-writing` has three parts. Collect raw material first, then shape it paragraph by paragraph or as a journey of beats.

### End and resume a session

1. `retro`: what should go better
2. `handoff`: a summary for the next session
3. In the new session: "Read <path of the handoff file> and continue." The first session tells you the path

## 5. Similar skills

Skills that did the same job have been merged. These remain separate because they answer different requests.

| Choosing between | Take | Because |
|---|---|---|
| `brainstorming`, `grilling` | `brainstorming` for something new, `grilling` for an existing plan | One creates a design, the other tests one |
| `brainstorming`, `spec-driven-development` | `brainstorming` if the design is open, the other if the requirements are known | Both end in one approved document |
| `writing-plans`, `to-tickets`, `task-tracking` | A plan file, an issue tracker, or a progress list | They differ in where the tasks live |
| `executing-plans`, `subagent-driven-development` | The second if your agent can start helper agents | Fresh helpers make fewer mistakes, but cost more |
| `executing-plans`, `incremental-implementation` | The first if there is a plan | The second works without one |
| `research`, `source-driven-development` | `research` to learn, the other to write code | One produces a report, the other correct code |
| `code-review-and-quality`, `doubt-driven-development` | Review for finished code, doubt for a decision | Doubt comes before the work |
| `code-simplification`, `improve-codebase-architecture` | A file, or the whole structure | They differ in size |
| `codebase-design`, `api-and-interface-design` | Inside your code, or towards others | Public interfaces are harder to change |
| `domain-modeling`, `documentation-and-adrs` | Terms, or documents and decisions | |
| `shipping-and-launch`, `service-deployment` | Is it ready? Or: put it on the servers | One decides, the other acts |
| `git-workflow-and-versioning`, `android-release-engineering` | The second for Android | It adds signing and version codes |
| `flutter-debugging`, `dart-code-quality` | A running app, or warnings in the editor | |
| `handoff`, `retro` | Continue the work, or improve the way of working | |
| `loop-me`, `software-factory` | One repeated job, or a whole system of agents | |

## 6. All skills

### core (20)

Idea to merged code: design, spec, plan, build, test, debug, review.

| Skill | Start | Use it when | Say this |
|---|---|---|---|
| [`brainstorming`](skills/brainstorming/SKILL.md) | 🤖 | You have an idea, clear or vague, and want a design before any code | Let's brainstorm a price alert feature. |
| [`code-review-and-quality`](skills/code-review-and-quality/SKILL.md) | 🤖 | Code needs a review before it is merged | Review my changes since main. |
| [`diagnosing-bugs`](skills/diagnosing-bugs/SKILL.md) | 🤖 | Something is broken, slow or fails now and then | Checkout hangs once in 50 runs. Find out why. |
| [`dispatching-parallel-agents`](skills/dispatching-parallel-agents/SKILL.md) | 🤖 | Several independent problems can be worked on at the same time | These three test files fail for different reasons. Fix them in parallel. |
| [`doubt-driven-development`](skills/doubt-driven-development/SKILL.md) | 🤖 | A decision is risky or hard to undo, and a second opinion should attack it | Challenge this migration plan before we run it. |
| [`executing-plans`](skills/executing-plans/SKILL.md) | 🤖 | A written plan is ready and one agent should carry it out | Execute the plan in docs/plan.md. |
| [`finishing-a-development-branch`](skills/finishing-a-development-branch/SKILL.md) | 🤖 | A branch is complete and must be merged, turned into a pull request or dropped | This branch is done. What now? |
| [`git-workflow-and-versioning`](skills/git-workflow-and-versioning/SKILL.md) | 🤖 | Commits, branches, conflicts, versions and changelogs | Split these changes into clean commits. |
| [`grilling`](skills/grilling/SKILL.md) | 🤖 | You want hard questions about a plan, or your request is still unclear | Grill me on my plan to move the database. |
| [`incremental-implementation`](skills/incremental-implementation/SKILL.md) | 🤖 | A change touches several files and should grow in small working steps | Add the alert endpoint in small steps. |
| [`pr`](skills/pr/SKILL.md) | 🤖 | You need the text for a pull request | Write the pull request description. |
| [`receiving-code-review`](skills/receiving-code-review/SKILL.md) | 🤖 | You received review comments and must judge and handle them | Go through the review comments on this pull request. |
| [`source-driven-development`](skills/source-driven-development/SKILL.md) | 🤖 | Code must follow the current official documentation, not memory | Set up routing the way the official docs describe. |
| [`spec-driven-development`](skills/spec-driven-development/SKILL.md) | 🤖 | You need a written specification: goals, scope and how to tell it is done | Write a spec for the alert feature. |
| [`subagent-driven-development`](skills/subagent-driven-development/SKILL.md) | 🤖 | A plan is ready, and a fresh helper agent should build and review each task | Build this plan with subagents. |
| [`test-driven-development`](skills/test-driven-development/SKILL.md) | 🤖 | You add behaviour or fix a bug, with the failing test first | Fix this rounding bug test-first. |
| [`using-agent-skills`](skills/using-agent-skills/SKILL.md) | 🤖 | You do not know which skill fits the job | Which skill should I use to add a login page, and in what order? |
| [`using-git-worktrees`](skills/using-git-worktrees/SKILL.md) | 🤖 | New work needs its own folder and branch, separate from the current one | Start this feature in a separate worktree. |
| [`verification-before-completion`](skills/verification-before-completion/SKILL.md) | 🤖 | Before anyone says that work is finished, fixed or passing | Prove that this works. |
| [`writing-plans`](skills/writing-plans/SKILL.md) | 🤖 | A specification is agreed and must become small, ordered tasks | Write a plan for this spec. |

### quality (7)

Security, performance, accessibility, constraints, simplification.

| Skill | Start | Use it when | Say this |
|---|---|---|---|
| [`accessibility-engineering`](skills/accessibility-engineering/SKILL.md) | 🤖 | A web page must work with a keyboard and a screen reader | Audit the sign-up form for accessibility. |
| [`code-simplification`](skills/code-simplification/SKILL.md) | 🤖 | Code works but is hard to read | Simplify this file without changing what it does. |
| [`codebase-design`](skills/codebase-design/SKILL.md) | 🤖 | You design a module and want a small interface that hides the details | Design the interface for the data provider module. |
| [`constraint-driven-development`](skills/constraint-driven-development/SKILL.md) | 🤖 | The project needs a written quality standard that nobody can quietly lower | Set up quality limits for this repository. |
| [`improve-codebase-architecture`](skills/improve-codebase-architecture/SKILL.md) | 🔒 | You want a report on where the structure of a codebase could improve | Use improve-codebase-architecture on this repository. |
| [`performance-optimization`](skills/performance-optimization/SKILL.md) | 🤖 | Something is too slow, and you want measurements before changes | Find out why the dashboard loads slowly. |
| [`security-and-hardening`](skills/security-and-hardening/SKILL.md) | 🤖 | Code handles user input, sign-in, secrets or outside services | Check the login flow for security problems. |

### web (6)

Frontend, APIs, browser testing, TypeScript.

| Skill | Start | Use it when | Say this |
|---|---|---|---|
| [`api-and-interface-design`](skills/api-and-interface-design/SKILL.md) | 🤖 | You design an API or a boundary between modules | Design the REST API for scans. |
| [`browser-testing-with-devtools`](skills/browser-testing-with-devtools/SKILL.md) | 🤖 | A page must be checked in a real browser (needs the Chrome DevTools MCP server) | Check the login page in Chrome for errors. |
| [`frontend-ui-engineering`](skills/frontend-ui-engineering/SKILL.md) | 🤖 | You build or change a web interface | Build the results table. |
| [`migrate-to-shoehorn`](skills/migrate-to-shoehorn/SKILL.md) | 🤖 | TypeScript tests use `as` to fake types | Replace the `as` casts in these tests with shoehorn. |
| [`react-doctor`](skills/react-doctor/SKILL.md) | 🤖 | You want an automatic health check of a React project | Run react-doctor and explain the results. |
| [`setup-ts-deep-modules`](skills/setup-ts-deep-modules/SKILL.md) | 🔒 | A TypeScript project should enforce its module boundaries | Use setup-ts-deep-modules in this repository. |

### ops (5)

CI/CD, shipping, observability, migration.

| Skill | Start | Use it when | Say this |
|---|---|---|---|
| [`ci-cd-and-automation`](skills/ci-cd-and-automation/SKILL.md) | 🤖 | You set up or repair automatic builds, tests and releases | Create a CI pipeline for this project. |
| [`deprecation-and-migration`](skills/deprecation-and-migration/SKILL.md) | 🤖 | An old feature, API or system must be replaced and removed | Plan the removal of the v1 API. |
| [`fork-maintenance`](skills/fork-maintenance/SKILL.md) | 🤖 | Your customised fork must take in upstream changes without losing anything | Bring the new upstream commits into our fork. |
| [`observability-and-instrumentation`](skills/observability-and-instrumentation/SKILL.md) | 🤖 | You need logs, metrics and alerts to see what happens in production | Add logging and metrics to the payment service. |
| [`shipping-and-launch`](skills/shipping-and-launch/SKILL.md) | 🤖 | You are about to release to real users | Take me through the launch checklist. |

### knowledge (8)

Docs, context, research, handoff, skill writing.

| Skill | Start | Use it when | Say this |
|---|---|---|---|
| [`context-engineering`](skills/context-engineering/SKILL.md) | 🤖 | The agent needs the right files and rules, or must read something very large | Set up the context for this project. |
| [`documentation-and-adrs`](skills/documentation-and-adrs/SKILL.md) | 🤖 | You write or update documentation, or record why a decision was made | Record why we chose PostgreSQL. |
| [`domain-modeling`](skills/domain-modeling/SKILL.md) | 🤖 | The project needs agreed terms and a glossary | Define what 'signal' and 'alert' mean in this project. |
| [`handoff`](skills/handoff/SKILL.md) | 🔒 | You end a session and another one must continue | Use handoff. The next session will build the alert screen. |
| [`perfect-docs`](skills/perfect-docs/SKILL.md) | 🤖 | A library needs a complete documentation site | Audit our documentation site. |
| [`research`](skills/research/SKILL.md) | 🤖 | A question needs an answer from reliable sources, saved as a file | Research the rate limits of this API. |
| [`retro`](skills/retro/SKILL.md) | 🔒 | A session is over and you want the next one to go better | Use retro on this session. |
| [`writing-skills`](skills/writing-skills/SKILL.md) | 🤖 | You create or improve a skill | Write a skill for our release process. |

### extras (13)

Planning on issue trackers, prototypes, learning and writing helpers.

| Skill | Start | Use it when | Say this |
|---|---|---|---|
| [`article-writing`](skills/article-writing/SKILL.md) | 🔒 | You want to turn rough notes or ideas into an article | Use article-writing. I have some rough notes on DNS. |
| [`ea`](skills/ea/SKILL.md) | 🔒 | You want an assistant that manages work for you and remembers what it learns | Use ea. Keep an eye on the nightly builds. |
| [`loop-me`](skills/loop-me/SKILL.md) | 🔒 | You want to automate a repeated job and need its workflow written down | Use loop-me for my weekly release checklist. |
| [`prototype`](skills/prototype/SKILL.md) | 🤖 | You want to see or feel an idea before you decide | Prototype two versions of the alert screen. |
| [`setup-matt-pocock-skills`](skills/setup-matt-pocock-skills/SKILL.md) | 🔒 | Once per repository, before the ticket skills: choose the tracker and labels | Use setup-matt-pocock-skills to configure this repository. |
| [`software-factory`](skills/software-factory/SKILL.md) | 🔒 | You design a system in which agents do development work | Use software-factory to plan our agent setup. |
| [`teach`](skills/teach/SKILL.md) | 🔒 | You want to learn a topic over several sessions | Use teach. I want to learn Rust. |
| [`to-questionnaire`](skills/to-questionnaire/SKILL.md) | 🔒 | Someone else has the answers you need | Use to-questionnaire for the questions to our supplier. |
| [`to-tickets`](skills/to-tickets/SKILL.md) | 🔒 | A plan must become tickets that show what blocks what | Use to-tickets on this spec. |
| [`triage`](skills/triage/SKILL.md) | 🔒 | Bug reports and pull requests are waiting to be sorted | Use triage on the open issues. |
| [`wait-what`](skills/wait-what/SKILL.md) | 🔒 | The agent's last message made no sense to you | Use wait-what. |
| [`wayfinder`](skills/wayfinder/SKILL.md) | 🔒 | The project is too large and unclear for one session | Use wayfinder. I want to rebuild the whole platform. |
| [`wizard`](skills/wizard/SKILL.md) | 🤖 | A person must do steps that an agent cannot, such as creating accounts | Create a wizard that guides me through the cloud setup. |

### dart-flutter (11)

Dart and Flutter engineering.

| Skill | Start | Use it when | Say this |
|---|---|---|---|
| [`dart-cli-development`](skills/dart-cli-development/SKILL.md) | 🤖 | You build a command-line tool in Dart | Build a Dart command-line tool that renames files. |
| [`dart-code-quality`](skills/dart-code-quality/SKILL.md) | 🤖 | Dart code has analyzer warnings or old-style syntax | Fix the analyzer warnings. |
| [`dart-dependency-management`](skills/dart-dependency-management/SKILL.md) | 🤖 | `pub get` fails or packages need an update | Resolve this version conflict. |
| [`dart-testing`](skills/dart-testing/SKILL.md) | 🤖 | You write Dart unit tests, mocks or coverage reports | Write unit tests for the parser. |
| [`flutter-architecture`](skills/flutter-architecture/SKILL.md) | 🤖 | You structure a Flutter app into layers | Set up the structure for the orders feature. |
| [`flutter-debugging`](skills/flutter-debugging/SKILL.md) | 🤖 | A Flutter app shows layout errors or crashes | Fix this RenderFlex overflow. |
| [`flutter-localization`](skills/flutter-localization/SKILL.md) | 🤖 | A Flutter app needs more than one language | Add Hindi and German translations. |
| [`flutter-navigation`](skills/flutter-navigation/SKILL.md) | 🤖 | You set up routes, deep links or tabs in Flutter | Add deep links to the product page. |
| [`flutter-networking`](skills/flutter-networking/SKILL.md) | 🤖 | A Flutter app calls an API or parses JSON | Load the orders from the API. |
| [`flutter-testing`](skills/flutter-testing/SKILL.md) | 🤖 | You test Flutter widgets or whole user journeys | Write widget tests for the cart screen. |
| [`flutter-ui-development`](skills/flutter-ui-development/SKILL.md) | 🤖 | You build Flutter screens that fit every size | Make this screen work on tablets. |

### android (4)

Android, Android TV and Fire TV.

| Skill | Start | Use it when | Say this |
|---|---|---|---|
| [`android-release-engineering`](skills/android-release-engineering/SKILL.md) | 🤖 | You version, sign, check and publish an Android app | Prepare the next Android release. |
| [`android-service-reliability`](skills/android-service-reliability/SKILL.md) | 🤖 | An Android background or VPN service stops or hangs | The VPN service stops overnight. Make it reliable. |
| [`android-tv-development`](skills/android-tv-development/SKILL.md) | 🤖 | You build an app that is used with a TV remote | Check this screen for remote control navigation. |
| [`fire-tv-diagnostics`](skills/fire-tv-diagnostics/SKILL.md) | 🤖 | An app misbehaves on a Fire TV device | Collect logs from the Fire TV while the video stalls. |

### infra (9)

Servers, deployment, DNS, edge, repository governance.

| Skill | Start | Use it when | Say this |
|---|---|---|---|
| [`chatops-bot-operations`](skills/chatops-bot-operations/SKILL.md) | 🤖 | You change or release a chat bot that runs server commands | Add a restart command to the Telegram bot. |
| [`cloudflare-administration`](skills/cloudflare-administration/SKILL.md) | 🤖 | You change DNS, firewall or Workers at Cloudflare | Add a DNS record for the new subdomain. |
| [`dns-filter-management`](skills/dns-filter-management/SKILL.md) | 🤖 | You maintain a DNS blocklist or an app broke because of one | Find out which blocked domain breaks this app. |
| [`dns-resolver-configuration`](skills/dns-resolver-configuration/SKILL.md) | 🤖 | The DNS servers built into an app or router change | Add a second DNS-over-HTTPS server to the app. |
| [`reliable-scripting`](skills/reliable-scripting/SKILL.md) | 🤖 | You write or run a script that changes files or calls other programs | Write a script that renames these images. |
| [`remote-server-administration`](skills/remote-server-administration/SKILL.md) | 🤖 | You check or change servers over SSH | Check disk space on all servers. |
| [`service-deployment`](skills/service-deployment/SKILL.md) | 🤖 | You release a service to one or more servers | Deploy the new version of the API. |
| [`task-tracking`](skills/task-tracking/SKILL.md) | 🤖 | Approved work needs a progress list that stays in the repository | Create Tasks.md for this plan. |
| [`text-encoding-repair`](skills/text-encoding-repair/SKILL.md) | 🤖 | A file shows garbled characters | Fix the strange characters in this README. |

## 7. Shortcuts

Short commands for the most common jobs. Claude Code, Gemini CLI and Copilot in VS Code support them. In other agents, name the skill. The installer adds a command only if you installed the skill it starts, so `/ship` needs the `ops` pack.

| Command | Starts |
|---|---|
| `/spec` | `spec-driven-development` |
| `/plan` (Gemini CLI: `/planning`) | `writing-plans` |
| `/build` | `incremental-implementation` with `test-driven-development` |
| `/test` | `test-driven-development` |
| `/review` | `code-review-and-quality` |
| `/code-simplify` | `code-simplification` |
| `/constraints` | `constraint-driven-development` |
| `/a11y` | `accessibility-engineering`, with an accessibility reviewer agent |
| `/webperf` | A web performance reviewer agent, with `performance-optimization` |
| `/ship` | `shipping-and-launch` with three reviewers: code, security and tests |

## 8. Safety

**Which instruction wins:** what you say now, then your `AGENTS.md`, then skills. See [AGENTS.md and skills](docs/setup/agents-md.md).

| Area | What to expect |
|---|---|
| Servers, DNS and firewalls | The infrastructure skills show the change and wait for approval |
| Secrets | Skills refer to where a secret is stored, never to its value. Do not paste one into a chat |
| Git | Some skills commit as they work. To prevent that, say so in your `AGENTS.md`, or install the `phase-cadence` profile |
| Android releases | A lost signing key cannot be replaced for apps you distribute yourself. Back it up before the first release |
| Scripts | Those that change files show a preview first |
| Long-running helpers | Skills with helper agents use more tokens. Ask for `executing-plans` if cost matters |

A skill is advice to the agent, not a lock. For a real barrier, use your agent's permission settings, and limited accounts and tokens.

## 9. Problems

| Problem | Solution |
|---|---|
| `/name` does nothing | Say "Use the name skill" |
| The agent cannot find a skill | It may not be installed. Run `python scripts/install.py --check --project /path/to/project` |
| A 🔒 skill does not start | It waits for you. Ask for it by name |
| The wrong skill starts | Name the one you want, and add "do not use another skill" |
| A skill makes a small job slow | Say "This is a small change, skip the formal process" |
| A new skill is not seen | Start a new session |

More help is in the [setup guide](docs/setup/README.md#-troubleshooting).

## 10. Words explained

| Word | Meaning |
|---|---|
| **Agent** | An AI that can act, for example edit files and run commands |
| **Subagent** | A helper agent that does one part of the work with a fresh memory |
| **Context** | Everything the agent can keep in mind at once. When it fills up, quality drops |
| **Specification** | A description of what to build, why, and how to tell it is done |
| **Acceptance criteria** | The conditions that must be true before a task counts as done |
| **ADR** | Architecture decision record: a short note on what was decided and why |
| **Test-first, red-green-refactor** | Write a failing test, make it pass, then tidy the code |
| **Vertical slice, tracer bullet** | A thin piece of a feature that works from end to end |
| **Seam** | A place where one part can be tested or replaced without touching the others |
| **Deep module** | A part with a small, simple interface and much work hidden inside |
| **Worktree** | A second folder of the same Git repository, with its own branch |
| **Upstream, fork** | The original project, and your own changed copy of it |
| **Dry run** | Show what would happen without doing it |
| **Rollback** | Return to the previous version |
| **MCP server** | A connection that lets the agent use another program, such as Chrome |
| **Mojibake** | Garbled text caused by the wrong character encoding |
| **DNS over HTTPS, DNS over TLS** | Encrypted ways to look up internet addresses |
| **Baseline** | The version of a skill that was kept whole in a merge |

## 11. A to Z

| Skill | Pack | No. in the README table |
|---|---|---|
| [`accessibility-engineering`](skills/accessibility-engineering/SKILL.md) | quality | 21 |
| [`android-release-engineering`](skills/android-release-engineering/SKILL.md) | android | 71 |
| [`android-service-reliability`](skills/android-service-reliability/SKILL.md) | android | 72 |
| [`android-tv-development`](skills/android-tv-development/SKILL.md) | android | 73 |
| [`api-and-interface-design`](skills/api-and-interface-design/SKILL.md) | web | 28 |
| [`article-writing`](skills/article-writing/SKILL.md) | extras | 47 |
| [`brainstorming`](skills/brainstorming/SKILL.md) | core | 1 |
| [`browser-testing-with-devtools`](skills/browser-testing-with-devtools/SKILL.md) | web | 29 |
| [`chatops-bot-operations`](skills/chatops-bot-operations/SKILL.md) | infra | 75 |
| [`ci-cd-and-automation`](skills/ci-cd-and-automation/SKILL.md) | ops | 34 |
| [`cloudflare-administration`](skills/cloudflare-administration/SKILL.md) | infra | 76 |
| [`code-review-and-quality`](skills/code-review-and-quality/SKILL.md) | core | 2 |
| [`code-simplification`](skills/code-simplification/SKILL.md) | quality | 22 |
| [`codebase-design`](skills/codebase-design/SKILL.md) | quality | 23 |
| [`constraint-driven-development`](skills/constraint-driven-development/SKILL.md) | quality | 24 |
| [`context-engineering`](skills/context-engineering/SKILL.md) | knowledge | 39 |
| [`dart-cli-development`](skills/dart-cli-development/SKILL.md) | dart-flutter | 60 |
| [`dart-code-quality`](skills/dart-code-quality/SKILL.md) | dart-flutter | 61 |
| [`dart-dependency-management`](skills/dart-dependency-management/SKILL.md) | dart-flutter | 62 |
| [`dart-testing`](skills/dart-testing/SKILL.md) | dart-flutter | 63 |
| [`deprecation-and-migration`](skills/deprecation-and-migration/SKILL.md) | ops | 35 |
| [`diagnosing-bugs`](skills/diagnosing-bugs/SKILL.md) | core | 3 |
| [`dispatching-parallel-agents`](skills/dispatching-parallel-agents/SKILL.md) | core | 4 |
| [`dns-filter-management`](skills/dns-filter-management/SKILL.md) | infra | 77 |
| [`dns-resolver-configuration`](skills/dns-resolver-configuration/SKILL.md) | infra | 78 |
| [`documentation-and-adrs`](skills/documentation-and-adrs/SKILL.md) | knowledge | 40 |
| [`domain-modeling`](skills/domain-modeling/SKILL.md) | knowledge | 41 |
| [`doubt-driven-development`](skills/doubt-driven-development/SKILL.md) | core | 5 |
| [`ea`](skills/ea/SKILL.md) | extras | 48 |
| [`executing-plans`](skills/executing-plans/SKILL.md) | core | 6 |
| [`finishing-a-development-branch`](skills/finishing-a-development-branch/SKILL.md) | core | 7 |
| [`fire-tv-diagnostics`](skills/fire-tv-diagnostics/SKILL.md) | android | 74 |
| [`flutter-architecture`](skills/flutter-architecture/SKILL.md) | dart-flutter | 64 |
| [`flutter-debugging`](skills/flutter-debugging/SKILL.md) | dart-flutter | 65 |
| [`flutter-localization`](skills/flutter-localization/SKILL.md) | dart-flutter | 66 |
| [`flutter-navigation`](skills/flutter-navigation/SKILL.md) | dart-flutter | 67 |
| [`flutter-networking`](skills/flutter-networking/SKILL.md) | dart-flutter | 68 |
| [`flutter-testing`](skills/flutter-testing/SKILL.md) | dart-flutter | 69 |
| [`flutter-ui-development`](skills/flutter-ui-development/SKILL.md) | dart-flutter | 70 |
| [`fork-maintenance`](skills/fork-maintenance/SKILL.md) | ops | 36 |
| [`frontend-ui-engineering`](skills/frontend-ui-engineering/SKILL.md) | web | 30 |
| [`git-workflow-and-versioning`](skills/git-workflow-and-versioning/SKILL.md) | core | 8 |
| [`grilling`](skills/grilling/SKILL.md) | core | 9 |
| [`handoff`](skills/handoff/SKILL.md) | knowledge | 42 |
| [`improve-codebase-architecture`](skills/improve-codebase-architecture/SKILL.md) | quality | 25 |
| [`incremental-implementation`](skills/incremental-implementation/SKILL.md) | core | 10 |
| [`loop-me`](skills/loop-me/SKILL.md) | extras | 49 |
| [`migrate-to-shoehorn`](skills/migrate-to-shoehorn/SKILL.md) | web | 31 |
| [`observability-and-instrumentation`](skills/observability-and-instrumentation/SKILL.md) | ops | 37 |
| [`perfect-docs`](skills/perfect-docs/SKILL.md) | knowledge | 43 |
| [`performance-optimization`](skills/performance-optimization/SKILL.md) | quality | 26 |
| [`pr`](skills/pr/SKILL.md) | core | 11 |
| [`prototype`](skills/prototype/SKILL.md) | extras | 50 |
| [`react-doctor`](skills/react-doctor/SKILL.md) | web | 32 |
| [`receiving-code-review`](skills/receiving-code-review/SKILL.md) | core | 12 |
| [`reliable-scripting`](skills/reliable-scripting/SKILL.md) | infra | 79 |
| [`remote-server-administration`](skills/remote-server-administration/SKILL.md) | infra | 80 |
| [`research`](skills/research/SKILL.md) | knowledge | 44 |
| [`retro`](skills/retro/SKILL.md) | knowledge | 45 |
| [`security-and-hardening`](skills/security-and-hardening/SKILL.md) | quality | 27 |
| [`service-deployment`](skills/service-deployment/SKILL.md) | infra | 81 |
| [`setup-matt-pocock-skills`](skills/setup-matt-pocock-skills/SKILL.md) | extras | 51 |
| [`setup-ts-deep-modules`](skills/setup-ts-deep-modules/SKILL.md) | web | 33 |
| [`shipping-and-launch`](skills/shipping-and-launch/SKILL.md) | ops | 38 |
| [`software-factory`](skills/software-factory/SKILL.md) | extras | 52 |
| [`source-driven-development`](skills/source-driven-development/SKILL.md) | core | 13 |
| [`spec-driven-development`](skills/spec-driven-development/SKILL.md) | core | 14 |
| [`subagent-driven-development`](skills/subagent-driven-development/SKILL.md) | core | 15 |
| [`task-tracking`](skills/task-tracking/SKILL.md) | infra | 82 |
| [`teach`](skills/teach/SKILL.md) | extras | 53 |
| [`test-driven-development`](skills/test-driven-development/SKILL.md) | core | 16 |
| [`text-encoding-repair`](skills/text-encoding-repair/SKILL.md) | infra | 83 |
| [`to-questionnaire`](skills/to-questionnaire/SKILL.md) | extras | 54 |
| [`to-tickets`](skills/to-tickets/SKILL.md) | extras | 55 |
| [`triage`](skills/triage/SKILL.md) | extras | 56 |
| [`using-agent-skills`](skills/using-agent-skills/SKILL.md) | core | 17 |
| [`using-git-worktrees`](skills/using-git-worktrees/SKILL.md) | core | 18 |
| [`verification-before-completion`](skills/verification-before-completion/SKILL.md) | core | 19 |
| [`wait-what`](skills/wait-what/SKILL.md) | extras | 57 |
| [`wayfinder`](skills/wayfinder/SKILL.md) | extras | 58 |
| [`wizard`](skills/wizard/SKILL.md) | extras | 59 |
| [`writing-plans`](skills/writing-plans/SKILL.md) | core | 20 |
| [`writing-skills`](skills/writing-skills/SKILL.md) | knowledge | 46 |

## Old names

Skills from the source collections that are now part of another skill:

| If you know it as | From | It is now part of |
|---|---|---|
| `ask-matt` | Matt Pocock | `using-agent-skills` |
| `claude-handoff` | Matt Pocock | `handoff` |
| `code-review` | Matt Pocock | `code-review-and-quality` |
| `dart-add-unit-test` | the Dart and Flutter teams | `dart-testing` |
| `dart-build-cli-app` | the Dart and Flutter teams | `dart-cli-development` |
| `dart-collect-coverage` | the Dart and Flutter teams | `dart-testing` |
| `dart-fix-runtime-errors` | the Dart and Flutter teams | `flutter-debugging` |
| `dart-generate-test-mocks` | the Dart and Flutter teams | `dart-testing` |
| `dart-migrate-to-checks-package` | the Dart and Flutter teams | `dart-testing` |
| `dart-resolve-package-conflicts` | the Dart and Flutter teams | `dart-dependency-management` |
| `dart-run-static-analysis` | the Dart and Flutter teams | `dart-code-quality` |
| `dart-use-pattern-matching` | the Dart and Flutter teams | `dart-code-quality` |
| `debugging-and-error-recovery` | Addy Osmani | `diagnosing-bugs` |
| `diagnosing-superpowers` | SuperPowers | `retro` |
| `flutter-add-integration-test` | the Dart and Flutter teams | `flutter-testing` |
| `flutter-add-widget-preview` | the Dart and Flutter teams | `flutter-ui-development` |
| `flutter-add-widget-test` | the Dart and Flutter teams | `flutter-testing` |
| `flutter-apply-architecture-best-practices` | the Dart and Flutter teams | `flutter-architecture` |
| `flutter-build-responsive-layout` | the Dart and Flutter teams | `flutter-ui-development` |
| `flutter-fix-layout-issues` | the Dart and Flutter teams | `flutter-debugging` |
| `flutter-implement-json-serialization` | the Dart and Flutter teams | `flutter-networking` |
| `flutter-setup-declarative-routing` | the Dart and Flutter teams | `flutter-navigation` |
| `flutter-setup-localization` | the Dart and Flutter teams | `flutter-localization` |
| `flutter-use-http-package` | the Dart and Flutter teams | `flutter-networking` |
| `git-guardrails-claude-code` | Matt Pocock | `git-workflow-and-versioning` |
| `grill-me` | Matt Pocock | `grilling` |
| `grill-with-docs` | Matt Pocock | `grilling` |
| `idea-refine` | Addy Osmani | `brainstorming` |
| `implement` | Matt Pocock | `executing-plans` |
| `implement-spec` | Matt Pocock | `subagent-driven-development` |
| `interview-me` | Addy Osmani | `grilling` |
| `planning-and-task-breakdown` | Addy Osmani | `writing-plans` |
| `requesting-code-review` | SuperPowers | `code-review-and-quality` |
| `systematic-debugging` | SuperPowers | `diagnosing-bugs` |
| `tdd` | Matt Pocock | `test-driven-development` |
| `to-spec` | Matt Pocock | `spec-driven-development` |
| `using-superpowers` | SuperPowers | `using-agent-skills` |
| `writing-beats` | Matt Pocock | `article-writing` |
| `writing-for-agents` | Matt Pocock | `writing-skills` |
| `writing-fragments` | Matt Pocock | `article-writing` |
| `writing-shape` | Matt Pocock | `article-writing` |
