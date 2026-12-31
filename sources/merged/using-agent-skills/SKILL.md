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
