# 🧭 Skills guide

![Skills](https://img.shields.io/badge/skills-{{COUNT}}-blue) ![Manual](https://img.shields.io/badge/manual_only-{{MANUAL}}-orange)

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

{{CATALOGUE}}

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

{{INDEX}}

## Old names

Skills from the source collections that are now part of another skill:

{{OLD_NAMES}}
