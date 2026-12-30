---
description: "Implement tasks incrementally \u2014 build, test, verify, commit. Add \"auto\" to run the whole plan in one approved pass."
disable-model-invocation: true
---

Invoke the incremental-implementation skill alongside test-driven-development.

## Modes

- **`/build`** — implement the *next* pending task, then stop (careful, one slice at a time).
- **`/build auto`** — generate the plan if needed, get a single approval, then implement *every* task without stopping between them.

`$ARGUMENTS` selects the mode. Treat `auto` (canonical) or `all` as autonomous mode; anything else (or empty) is the default single-task mode. Note: autonomous mode is not faster *per task* — it runs the same test-driven loop — it only removes the human stepping *between* tasks.

## Default: one task

Pick the next pending task from the plan: the first one that has no `complete` or `done, uncommitted` line in the plan's progress ledger (kept as `executing-plans` describes) and is not ticked in the task list. Then:

1. Read the task's acceptance criteria
2. Load relevant context (existing code, patterns, types)
3. Write a failing test for the expected behavior (RED)
4. Implement the minimum code to pass the test (GREEN)
5. Run the tests that the repository's policy asks for at this point: the full suite, unless it leaves that to CI or to a later step (then report it as deferred)
6. Run the build to verify compilation
7. Commit with a descriptive message, if the user or the project allows commits
8. Mark the task complete in the task list and in the progress ledger, and stop

## Autonomous: the whole plan (`/build auto`)

Use this once a spec exists and you want to collapse plan + build into one run. It removes the manual stepping between tasks — **not** the verification. Every task still earns a passing test and its own commit.

1. **Require a spec.** Look only for a spec at a known path: `SPEC.md` at the repo root, a root-level `SPEC-<change>.md` delta spec (per the spec-driven-development skill's Spec Evolution section — when one exists and the run is building that follow-up change, it takes precedence over `SPEC.md`; if there are several, use the one whose `Status:` line is not `implemented`, and if more than one remains, ask which change to build), `docs/SPEC.md`, or a file under `spec/`. A README or arbitrary doc does **not** count. If none exists, stop and tell the user to run `/spec` first — do not invent requirements.
2. **Establish a clean baseline.** Run `git status --porcelain`. If there are uncommitted changes outside the expected planning artifacts (`SPEC.md`, root-level `SPEC-*.md`, `docs/SPEC.md`, `spec/*`, `tasks/plan.md`, `tasks/todo.md`), stop and ask the user to commit, stash, or confirm how to handle them. Autonomous per-task commits must not absorb unrelated local work, or the clean-rollback guarantee breaks.
3. **Plan if needed.** If there is no `tasks/plan.md`, invoke writing-plans to generate one, and record the spec it was generated from as a `Source spec: <path>` line at the top of the plan (e.g. `Source spec: SPEC-ocr.md`). If `tasks/plan.md` already exists, reuse it only when its `Source spec:` line matches the spec selected in step 1. A plan that writing-plans made earlier names its spec on a `**Spec:**` line instead: that counts the same. On a mismatch — including a plan with neither line — stop and ask the user whether to archive or replace it; never silently execute a plan generated from a different spec.
4. **Single checkpoint.** Present the full plan and wait for an unambiguous affirmative (e.g. "approve", "go", "yes"). Treat hedged responses ("looks reasonable", "I guess") as **not** approved. This is the only human gate — after approval, run autonomously. If you generated `tasks/plan.md` and commits are allowed, branch off `main` or `master` first, then commit the plan as a single preparatory commit, so it doesn't bleed into the first task's commit.
5. **Execute every task in dependency order with `executing-plans`** (or `subagent-driven-development`, where helpers exist and the user wants a review of every task). That skill owns the task loop, the commits, the progress ledger and the final review, so nothing is done twice and a later run, or the other executor, resumes where this one stopped. Step 6 widens that skill's stop rules in this mode: where step 6 says to stop and ask, ask, and do not record a ruling instead. Use each task's declared dependencies; if they aren't explicit, execute in the order the plan lists them. Stage only the files that task touched plus its task-status update — never `git add -A` blindly.
6. **Stop and ask the user** (do not push through) when:
   - a test can't be made to pass or the build breaks without an obvious fix → follow diagnosing-bugs
   - the spec is ambiguous, or a task needs a decision the spec doesn't cover
   - a task is high-risk or irreversible — auth/permission changes, destructive data migrations, payments, deletions, deploys, anything touching secrets, **or anything you can't undo with `git revert`** → follow doubt-driven-development and get explicit sign-off before continuing

   After the user resolves a blocker, they re-invoke `/build auto` — it resumes from the next pending task.
7. **Summarize at the end:** tasks completed, tests added, commits made, and anything skipped, flagged, or left for the user.

If any step fails, follow the diagnosing-bugs skill.
