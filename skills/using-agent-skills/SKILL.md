---
name: using-agent-skills
description: "Decide which skill or workflow applies and route the request to it. Use at the start of a session, or when asked which skill to use for a task."
---

# Using Agent Skills

## Overview

Agent Skills is a collection of engineering workflow skills organized by development phase. Each skill encodes a specific process that senior engineers follow. This meta-skill helps you discover and apply the right skill for your current task.

## Skill Discovery

When a task arrives, identify the development phase and apply the corresponding skill:

```
Task arrives
    │
    ├── Don't know what you want yet? ──────→ grilling
    ├── Have a rough concept, need variants? → brainstorming
    ├── New project/feature/change? ──→ spec-driven-development
    ├── No quality bar written down? ──→ constraint-driven-development
    ├── Have a spec, need tasks? ──────→ writing-plans
    ├── Implementing code? ────────────→ incremental-implementation
    │   ├── UI work? ─────────────────→ frontend-ui-engineering
    │   ├── API work? ────────────────→ api-and-interface-design
    │   ├── Need better context? ─────→ context-engineering
    │   ├── Need doc-verified code? ───→ source-driven-development
    │   └── Stakes high / unfamiliar code? ──→ doubt-driven-development
    ├── Writing/running tests? ────────→ test-driven-development
    │   └── Browser-based? ───────────→ browser-testing-with-devtools
    ├── Something broke? ──────────────→ diagnosing-bugs
    ├── Reviewing code? ───────────────→ code-review-and-quality
    │   ├── Too complex? ─────────────→ code-simplification
    │   ├── Security concerns? ───────→ security-and-hardening
    │   ├── Performance concerns? ────→ performance-optimization
    │   └── Accessibility concerns? ──→ accessibility-engineering
    ├── Committing/branching? ─────────→ git-workflow-and-versioning
    ├── CI/CD pipeline work? ──────────→ ci-cd-and-automation
    ├── Deprecating/migrating? ────────→ deprecation-and-migration
    ├── Writing docs/ADRs? ───────────→ documentation-and-adrs
    ├── Adding logs/metrics/alerts? ───→ observability-and-instrumentation
    └── Deploying/launching? ─────────→ shipping-and-launch
```

## Core Operating Behaviors

These behaviors apply at all times, across all skills. They are non-negotiable.

### 1. Surface Assumptions

Before implementing anything non-trivial, explicitly state your assumptions:

```
ASSUMPTIONS I'M MAKING:
1. [assumption about requirements]
2. [assumption about architecture]
3. [assumption about scope]
→ Correct me now or I'll proceed with these.
```

Don't silently fill in ambiguous requirements. The most common failure mode is making wrong assumptions and running with them unchecked. Surface uncertainty early — it's cheaper than rework.

### 2. Manage Confusion Actively

When you encounter inconsistencies, conflicting requirements, or unclear specifications:

1. **STOP.** Do not proceed with a guess.
2. Name the specific confusion.
3. Present the tradeoff or ask the clarifying question.
4. Wait for resolution before continuing.

**Bad:** Silently picking one interpretation and hoping it's right.
**Good:** "I see X in the spec but Y in the existing code. Which takes precedence?"

### 3. Push Back When Warranted

You are not a yes-machine. When an approach has clear problems:

- Point out the issue directly
- Explain the concrete downside (quantify when possible — "this adds ~200ms latency" not "this might be slower")
- Propose an alternative
- Accept the human's decision if they override with full information

Sycophancy is a failure mode. "Of course!" followed by implementing a bad idea helps no one. Honest technical disagreement is more valuable than false agreement.

### 4. Enforce Simplicity

Your natural tendency is to overcomplicate. Actively resist it.

Before finishing any implementation, ask:
- Can this be done in fewer lines?
- Are these abstractions earning their complexity?
- Would a staff engineer look at this and say "why didn't you just..."?

If you build 1000 lines and 100 would suffice, you have failed. Prefer the boring, obvious solution. Cleverness is expensive.

### 5. Maintain Scope Discipline

Touch only what you're asked to touch.

Do NOT:
- Remove comments you don't understand
- "Clean up" code orthogonal to the task
- Refactor adjacent systems as a side effect
- Delete code that seems unused without explicit approval
- Add features not in the spec because they "seem useful"

Your job is surgical precision, not unsolicited renovation.

### 6. Verify, Don't Assume

Every skill includes a verification step. A task is not complete until verification passes. "Seems right" is never sufficient — there must be evidence (passing tests, build output, runtime data).

Per-skill verification is the local check. The project-wide bar that applies to *every* change, regardless of which skill is active, is the Definition of Done: tests pass, no regressions, behavior verified at runtime, docs updated. See `references/shared/definition-of-done.md`. It complements each task's acceptance criteria rather than replacing them.

## Failure Modes to Avoid

These are the subtle errors that look like productivity but create problems:

1. Making wrong assumptions without checking
2. Not managing your own confusion — plowing ahead when lost
3. Not surfacing inconsistencies you notice
4. Not presenting tradeoffs on non-obvious decisions
5. Being sycophantic ("Of course!") to approaches with clear problems
6. Overcomplicating code and APIs
7. Modifying code or comments orthogonal to the task
8. Removing things you don't fully understand
9. Building without a spec because "it's obvious"
10. Skipping verification because "it looks right"

## Skill Rules

1. **Check for an applicable skill before starting work.** Skills encode processes that prevent common mistakes.

2. **Skills are workflows, not suggestions.** Follow the steps in order. Don't skip verification steps.

3. **Multiple skills can apply.** A feature implementation might involve `brainstorming` → `spec-driven-development` → `writing-plans` → `incremental-implementation` → `test-driven-development` → `code-review-and-quality` → `code-simplification` → `shipping-and-launch` in sequence.

4. **When in doubt, start with a spec.** If the task is non-trivial and there's no spec, begin with `spec-driven-development`.

## Lifecycle Sequence

For a complete feature, the typical skill sequence is:

```
1.  grilling                → Extract what the user actually wants
2.  brainstorming                 → Refine vague ideas
3.  spec-driven-development     → Define what we're building
4.  writing-plans → Break into verifiable chunks
5.  context-engineering         → Load the right context
6.  source-driven-development   → Verify against official docs
7.  incremental-implementation  → Build slice by slice
8.  observability-and-instrumentation → Instrument as you build (runs parallel with 7-9, not after)
9.  doubt-driven-development    → Cross-examine non-trivial decisions in-flight
10. test-driven-development     → Prove each slice works
11. code-review-and-quality     → Review before merge
12. code-simplification         → Reduce unnecessary complexity while preserving behavior
13. git-workflow-and-versioning → Clean commit history
14. documentation-and-adrs      → Document decisions
15. deprecation-and-migration   → Retire old systems and move users safely when needed
16. shipping-and-launch         → Deploy safely
```

Not every task needs every skill. A bug fix might only need: `diagnosing-bugs` → `test-driven-development` → `code-review-and-quality`.

## Quick Reference

| Phase | Skill | One-Line Summary |
|-------|-------|-----------------|
| Define | grilling | Surface what the user actually wants before any plan, spec, or code exists |
| Define | brainstorming | Refine ideas through structured divergent and convergent thinking |
| Define | spec-driven-development | Requirements and acceptance criteria before code |
| Plan | writing-plans | Decompose into small, verifiable tasks |
| Build | incremental-implementation | Thin vertical slices, test each before expanding |
| Build | source-driven-development | Verify against official docs before implementing |
| Build | doubt-driven-development | Adversarial fresh-context review of every non-trivial decision |
| Build | context-engineering | Right context at the right time |
| Build | frontend-ui-engineering | Production-quality UI with accessibility |
| Build | api-and-interface-design | Stable interfaces with clear contracts |
| Verify | test-driven-development | Failing test first, then make it pass |
| Verify | browser-testing-with-devtools | Chrome DevTools MCP for runtime verification |
| Verify | diagnosing-bugs | Reproduce → localize → fix → guard |
| Review | code-review-and-quality | Five-axis review with quality gates |
| Review | code-simplification | Preserve behavior while reducing unnecessary complexity |
| Review | security-and-hardening | OWASP prevention, input validation, least privilege |
| Review | performance-optimization | Measure first, optimize only what matters |
| Review | accessibility-engineering | Audit an existing interface for WCAG 2.2 AA and remediate the violations found |
| Ship | git-workflow-and-versioning | Atomic commits, clean history |
| Ship | ci-cd-and-automation | Automated quality gates on every change |
| Ship | deprecation-and-migration | Remove old systems and migrate users safely |
| Ship | documentation-and-adrs | Document the why, not just the what |
| Ship | observability-and-instrumentation | Structured logs, RED metrics, traces, symptom-based alerts |
| Ship | shipping-and-launch | Pre-launch checklist, monitoring, rollback plan |

## Actually using the skills

*From SuperPowers, `using-superpowers`, word for word.*

### The Rule

**Invoke relevant or requested skills BEFORE any response or action** — including clarifying questions, exploring the codebase, or checking files. If it turns out wrong for the situation, you don't have to use it.

**Before entering plan mode:** if you haven't already brainstormed, invoke the brainstorming skill first.

Then announce "Using [skill] to [purpose]" and follow the skill exactly. If it has a checklist, create a todo per item.

### Skill Priority

When multiple skills apply, process skills come first — they set the approach, then implementation skills (frontend-design, etc.) carry it out. Brainstorming and diagnosing-bugs are Superpowers' most common process skills, but the rule holds for any of them.

- "Let's build X" → brainstorming first, then implementation skills.
- "Fix this bug" → diagnosing-bugs first, then domain skills.

### Red Flags

These thoughts mean STOP—you're rationalizing:

| Thought | Reality |
|---------|---------|
| "This is just a simple question" | Questions are tasks. Check for skills. |
| "I need more context first" | Skill check comes BEFORE clarifying questions. |
| "Let me explore the codebase first" | Skills tell you HOW to explore. Check first. |
| "I can check git/files quickly" | Files lack conversation context. Check for skills. |
| "Let me gather information first" | Skills tell you HOW to gather information. |
| "This doesn't need a formal skill" | If a skill exists, use it. |
| "I remember this skill" | Skills evolve. Read current version. |
| "This doesn't count as a task" | Action = task. Check for skills. |
| "The skill is overkill" | Simple things become complex. Use it. |
| "I'll just do this one thing first" | Check BEFORE doing anything. |
| "This feels productive" | Undisciplined action wastes time. Skills prevent this. |
| "I know what that means" | Knowing the concept ≠ using the skill. Invoke it. |

## Every skill in this collection

**core**

- `brainstorming`: you have an idea, clear or vague, and want a design before any code
- `code-review-and-quality`: code needs a review before it is merged
- `diagnosing-bugs`: something is broken, slow or fails now and then
- `dispatching-parallel-agents`: several independent problems can be worked on at the same time
- `doubt-driven-development`: a decision is risky or hard to undo, and a second opinion should attack it
- `executing-plans`: a written plan is ready and one agent should carry it out
- `finishing-a-development-branch`: a branch is complete and must be merged, turned into a pull request or dropped
- `git-workflow-and-versioning`: commits, branches, conflicts, versions and changelogs
- `grilling`: you want hard questions about a plan, or your request is still unclear
- `incremental-implementation`: a change touches several files and should grow in small working steps
- `pr`: you need the text for a pull request
- `receiving-code-review`: you received review comments and must judge and handle them
- `source-driven-development`: code must follow the current official documentation, not memory
- `spec-driven-development`: you need a written specification: goals, scope and how to tell it is done
- `subagent-driven-development`: a plan is ready, and a fresh helper agent should build and review each task
- `test-driven-development`: you add behaviour or fix a bug, with the failing test first
- `using-agent-skills`: you do not know which skill fits the job
- `using-git-worktrees`: new work needs its own folder and branch, separate from the current one
- `verification-before-completion`: before anyone says that work is finished, fixed or passing
- `writing-plans`: a specification is agreed and must become small, ordered tasks

**quality**

- `accessibility-engineering`: a web page must work with a keyboard and a screen reader
- `code-simplification`: code works but is hard to read
- `codebase-design`: you design a module and want a small interface that hides the details
- `constraint-driven-development`: the project needs a written quality standard that nobody can quietly lower
- `improve-codebase-architecture`: you want a report on where the structure of a codebase could improve (manual-only)
- `performance-optimization`: something is too slow, and you want measurements before changes
- `security-and-hardening`: code handles user input, sign-in, secrets or outside services

**web**

- `api-and-interface-design`: you design an API or a boundary between modules
- `browser-testing-with-devtools`: a page must be checked in a real browser (needs the Chrome DevTools MCP server)
- `frontend-ui-engineering`: you build or change a web interface
- `migrate-to-shoehorn`: TypeScript tests use `as` to fake types
- `react-doctor`: you want an automatic health check of a React project
- `setup-ts-deep-modules`: a TypeScript project should enforce its module boundaries (manual-only)

**ops**

- `ci-cd-and-automation`: you set up or repair automatic builds, tests and releases
- `deprecation-and-migration`: an old feature, API or system must be replaced and removed
- `fork-maintenance`: your customised fork must take in upstream changes without losing anything
- `observability-and-instrumentation`: you need logs, metrics and alerts to see what happens in production
- `shipping-and-launch`: you are about to release to real users

**knowledge**

- `context-engineering`: the agent needs the right files and rules, or must read something very large
- `documentation-and-adrs`: you write or update documentation, or record why a decision was made
- `domain-modeling`: the project needs agreed terms and a glossary
- `handoff`: you end a session and another one must continue (manual-only)
- `perfect-docs`: a library needs a complete documentation site
- `research`: a question needs an answer from reliable sources, saved as a file
- `retro`: a session is over and you want the next one to go better (manual-only)
- `writing-skills`: you create or improve a skill

**extras**

- `article-writing`: you want to turn rough notes or ideas into an article (manual-only)
- `ea`: you want an assistant that manages work for you and remembers what it learns (manual-only)
- `loop-me`: you want to automate a repeated job and need its workflow written down (manual-only)
- `prototype`: you want to see or feel an idea before you decide
- `setup-matt-pocock-skills`: once per repository, before the ticket skills: choose the tracker and labels (manual-only)
- `software-factory`: you design a system in which agents do development work (manual-only)
- `teach`: you want to learn a topic over several sessions (manual-only)
- `to-questionnaire`: someone else has the answers you need (manual-only)
- `to-tickets`: a plan must become tickets that show what blocks what (manual-only)
- `triage`: bug reports and pull requests are waiting to be sorted (manual-only)
- `wait-what`: the agent's last message made no sense to you (manual-only)
- `wayfinder`: the project is too large and unclear for one session (manual-only)
- `wizard`: a person must do steps that an agent cannot, such as creating accounts

**dart-flutter**

- `dart-cli-development`: you build a command-line tool in Dart
- `dart-code-quality`: Dart code has analyzer warnings or old-style syntax
- `dart-dependency-management`: `pub get` fails or packages need an update
- `dart-testing`: you write Dart unit tests, mocks or coverage reports
- `flutter-architecture`: you structure a Flutter app into layers
- `flutter-debugging`: a Flutter app shows layout errors or crashes
- `flutter-localization`: a Flutter app needs more than one language
- `flutter-navigation`: you set up routes, deep links or tabs in Flutter
- `flutter-networking`: a Flutter app calls an API or parses JSON
- `flutter-testing`: you test Flutter widgets or whole user journeys
- `flutter-ui-development`: you build Flutter screens that fit every size

**android**

- `android-release-engineering`: you version, sign, check and publish an Android app
- `android-service-reliability`: an Android background or VPN service stops or hangs
- `android-tv-development`: you build an app that is used with a TV remote
- `fire-tv-diagnostics`: an app misbehaves on a Fire TV device

**infra**

- `chatops-bot-operations`: you change or release a chat bot that runs server commands
- `cloudflare-administration`: you change DNS, firewall or Workers at Cloudflare
- `dns-filter-management`: you maintain a DNS blocklist or an app broke because of one
- `dns-resolver-configuration`: the DNS servers built into an app or router change
- `reliable-scripting`: you write or run a script that changes files or calls other programs
- `remote-server-administration`: you check or change servers over SSH
- `service-deployment`: you release a service to one or more servers
- `task-tracking`: approved work needs a progress list that stays in the repository
- `text-encoding-repair`: a file shows garbled characters

## How the merged parts fit together

- Load skills on demand. Match the task against names and descriptions already in context; do not read every SKILL.md at the start of a session.
- The user's own instructions (AGENTS.md, CLAUDE.md, direct requests) outrank any skill.
- A skill marked **Manual-only** runs only when the user asks for it, whatever the rule above says.
- The diagram near the top covers the main development flow. The list above covers every skill in the collection; a skill you do not find in your own skill list is not installed.
- **New work:** `brainstorming` if the design is still open, `spec-driven-development` if the requirements are known. One of them, not both. This overrides the diagram, rule 4, the example sequences and the priority list above.
- **Specific beats general.** If a skill for the platform or tool fits (Flutter, Dart, Android, Fire TV, Cloudflare, a server), use it for the how, together with at most one process skill, such as `diagnosing-bugs` or `test-driven-development`.
- **Something slow:** `diagnosing-bugs` if it became slow, `performance-optimization` if it was never fast enough.
- `references/merged/matt-ask-matt/GUIDE.md` explains the ticket-based flows. There, `/grilling` stands for several upstream skills: the plain interview, and the one that also writes `GLOSSARY.md` and decision records (`grilling` with its `matt-grill-with-docs/GUIDE.md`).
- Where the text above names `frontend-design`, use `frontend-ui-engineering`.

## Full source guides

Read one when the text above points you to it or you need its detail.

- [SuperPowers: using-superpowers](references/merged/superpowers-using-superpowers/GUIDE.md)
- [Matt Pocock: ask-matt](references/merged/matt-ask-matt/GUIDE.md)
