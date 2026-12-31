---
name: using-agent-skills
description: "Decide which skill or workflow applies and route the request to it. Use at the start of a session, or when asked which skill to use for a task."
---

# Using Agent Skills

**Were you sent as a helper agent for one task?** Then leave this skill and do the task.

## The habit

1. **Look before you act.** Match the request with the names and descriptions of the skills you have, before you answer, explore or ask. "I need more context first" and "this is only a quick one" come after that look, not before.
2. **One fits? Load it, say "Using <skill> to <purpose>", and follow it.** If the user asks only which skill applies, name it, quote or paraphrase the matching routing rule, and state any material assumption. Stop at the routing decision. Do not work from memory: skills change. It turns out to be the wrong one? Drop it.
3. **None fits? Work without one.** Do not read every skill at the start of a session.

The user's own words and their rules (`AGENTS.md`, `CLAUDE.md` and the like) stand above every skill. A skill never gives permission to commit, publish, delete or spend.

## Choose

**The first match wins.** Everything else is in the list at the end.

For a routing-only request, use the table and the stated symptom to choose. A reported breakage after a deploy starts with `diagnosing-bugs` even if the cause and a runnable checkout are still unknown. Say what you assume from the report. Leave implementation, tests, and planning for after diagnosis.

| The request | Skill |
|---|---|
| Something is broken, fails, or became slow | `diagnosing-bugs` |
| It was always too slow | `performance-optimization` |
| A quick, clear change: one value, one file | None needed. Behaviour changes? `test-driven-development` |
| It is unclear what they want, for whom or why; or "grill me" | `grilling` |
| Something new, and the design is still open; or they want ideas | `brainstorming` |
| Something new, and the requirements are known; "a spec", "a PRD" | `spec-driven-development` |
| Too large and too foggy for one session | `wayfinder` |
| There is a spec, and it needs tasks | `writing-plans`; as tickets on a tracker: `to-tickets` |
| There is a plan | `subagent-driven-development` with helper agents and many tasks, otherwise `executing-plans` |
| One ticket, small | `executing-plans` |
| A larger change without a plan | `incremental-implementation` with `test-driven-development` |
| Several unrelated problems at once | `dispatching-parallel-agents` |
| Review this | `code-review-and-quality` |
| Here are review comments | `receiving-code-review` |
| Is it really done? Does it work? | `verification-before-completion` |
| Commit, branch, conflict, version, changelog | `git-workflow-and-versioning` |
| This branch is finished | `finishing-a-development-branch` |
| Release it to users | `shipping-and-launch`; to your own servers: `service-deployment`; an Android app: `android-release-engineering` |
| A session went wrong, was slow or expensive | `diagnosing-sessions`; to do better next time: `retro` |

**When two fit:**

- **Special before general.** A skill for the platform or the tool (Android, Fire TV, Cloudflare, a server, React) says how. Take at most one process skill along, such as `diagnosing-bugs`.
- **Process before building.** "Build X" starts with the design, "fix X" with the cause.
- **`brainstorming` or `spec-driven-development`, not both.** The approved design is the spec.
- **Heavy ones are offered, not started.** `wayfinder`, `software-factory`, `ea`, `teach` and `improve-codebase-architecture` take over a whole session. Say in one line why it would fit, and begin when the user agrees or has asked for it.

## The usual ways through

```
A feature        brainstorming or spec-driven-development → writing-plans → executing-plans or subagent-driven-development
                 → finishing-a-development-branch → shipping-and-launch
Several sessions wayfinder → spec-driven-development → to-tickets → one ticket per session, or all in parallel mode
A bug            diagnosing-bugs → test-driven-development → code-review-and-quality
Raw reports      triage → the ones that are ready go the way of a ticket
A question only a running thing can answer    prototype, then back to where you were
```

A small thing needs two of these steps, not all. `setup-matt-pocock-skills` runs once in a repository, before the first use of tickets.

**Where the thinking belongs together, keep one context:** from the first question to the tickets. Each ticket then starts fresh, with its own text and the spec. Between two phases (go on, clear, hand over, delegate or compact?) decide with [references/phase-boundaries.md](references/phase-boundaries.md).

## How to behave, whichever skill is active

1. **Say what you assume** before anything that is not trivial, so that it can be corrected: "I assume X and Y. Tell me if not; I go on with these."
2. **Do not guess when things contradict each other.** Name it: "The spec says X, the code does Y. Which one counts?" Inside an approved plan, a choice that can be undone is made, written down as a ruling, and reported at the end.
3. **Disagree when you see a problem.** Say what it costs, in numbers where you can, and what you would do. Then accept their decision.
4. **Keep it simple.** Could it be much shorter? Would an experienced engineer ask "why didn't you just…"?
5. **Touch only what the task needs.** No clean-up on the side, no features nobody asked for, and nothing deleted that you do not understand. Mention it instead.
6. **Everything temporary goes in the project's own `temp/` folder,** never in the temp folder of the system (`/tmp`, `$TMPDIR`, `%TEMP%`). If Git does not ignore `temp/`, put a `.gitignore` with the line `*` in it. If the project names another place, use that.
7. **Prove it.** Nothing is done because it looks right. What "done" means for every change: `references/definition-of-done.md`.

## Your app

Skills speak of "helper agents" or "subagents", "loading a skill" and "a task list". Your app has its own tools for that. Read the note for yours once, before you first send an agent: `references/claude-code-tools.md`, `codex-tools.md`, `gemini-tools.md`, `antigravity-tools.md`, `hermes-tools.md`, `muse-tools.md` or `pi-tools.md`, all in `references/`. They were written for SuperPowers: where they name its folders or its skills, use yours. No helper agents at all? Every skill here says what to do then.

A skill in the list below that your app does not offer is not installed.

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
- `improve-codebase-architecture`: you want a report on where the structure of a codebase could improve
- `performance-optimization`: something is too slow, and you want measurements before changes
- `security-and-hardening`: code handles user input, sign-in, secrets or outside services

**web**

- `api-and-interface-design`: you design an API or a boundary between modules
- `browser-testing-with-devtools`: a page must be checked in a real browser (needs the Chrome DevTools MCP server)
- `frontend-ui-engineering`: you build or change a web interface
- `migrate-to-shoehorn`: TypeScript tests use `as` to fake types
- `setup-ts-deep-modules`: a TypeScript project should enforce its module boundaries

**ops**

- `ci-cd-and-automation`: you set up or repair automatic builds, tests and releases
- `deprecation-and-migration`: an old feature, API or system must be replaced and removed
- `fork-maintenance`: your customised fork must take in upstream changes without losing anything
- `observability-and-instrumentation`: you need logs, metrics and alerts to see what happens in production
- `shipping-and-launch`: you are about to release to real users

**knowledge**

- `context-engineering`: the agent needs the right files and rules, or must read something very large
- `diagnosing-sessions`: a session went wrong, was slow or cost too much, and you want to know why, from its record
- `documentation-and-adrs`: you write or update documentation, or record why a decision was made
- `domain-modeling`: the project needs agreed terms and a glossary
- `handoff`: you end a session and another one must continue
- `perfect-docs`: a library needs a complete documentation site
- `research`: a question needs an answer from reliable sources, saved as a file
- `retro`: a session is over and you want the next one to go better
- `writing-skills`: you create or improve a skill

**extras**

- `article-writing`: you want to turn rough notes or ideas into an article
- `ea`: you want an assistant that manages work for you and remembers what it learns
- `loop-me`: you want to automate a repeated job and need its workflow written down
- `prototype`: you want to see or feel an idea before you decide
- `setup-matt-pocock-skills`: once per repository, before the ticket skills: choose the tracker and labels
- `software-factory`: you design a system in which agents do development work
- `teach`: you want to learn a topic over several sessions
- `to-questionnaire`: someone else has the answers you need
- `to-tickets`: a plan must become tickets that show what blocks what
- `triage`: bug reports and pull requests are waiting to be sorted
- `wait-what`: the agent's last message made no sense to you
- `wayfinder`: the project is too large and unclear for one session
- `wizard`: a person must do steps that an agent cannot, such as creating accounts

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
