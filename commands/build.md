---
description: "Build the next task of the plan, or the whole plan with \"auto\""
disable-model-invocation: true
---

$ARGUMENTS

| Typed after the command | Do |
|---|---|
| nothing, or a task number | **One task:** that one, or the next open one. Then stop |
| `auto` or `all` | **The whole plan,** after one approval |

**The plan** is the one the user names, otherwise the only plan under `tasks/` that has open tasks. Several could be meant: ask. No plan: for one small change use `incremental-implementation` with `test-driven-development`; otherwise offer `/plan`.

## One task

Load `executing-plans`. Do its Step 1 (set up) and one turn of its Step 2 (the task loop), with its scripts and its rules for branches, commits and tests. Do not start the final review unless this was the last task. Then stop, and report the task, the evidence and what comes next.

## The whole plan

1. **A spec is required.** It is the one on the plan's `Source spec:` line (older plans: `**Spec:**`), wherever that points: a file, or an item in the tracker. Resolve it before resuming. For a tracker link compare its saved `Source spec revision:` with the item, or compare the approved copy in the plan with the current item. A README is not a spec. None: stop, and offer `/spec`. No plan yet: write one with `writing-plans`.
2. **Where does it stand?** Run `plan-status` as `executing-plans` describes.
   - **Tasks were started before and their bound plan and spec still match:** this is a continuation. Changes in the working tree that belong to the open task are expected. Say where you go on.
   - **Status returns exit 4, or the tracker spec changed or cannot be matched to its approved version:** stop before reusing progress. Show the change or missing evidence, review the earlier work against the current requirements, and obtain new approval before archiving or starting a new plan. A task's cosmetic wording change can be accepted separately as the executor describes.
   - **A fresh start:** the working tree must be clean, apart from the spec and the plan. Other changes belong to somebody: ask what to do with them.
3. **One approval,** for a fresh start: show the plan and wait for a clear yes. "Looks reasonable" is not one. It covers all tasks, and commits on the plan's own branch where the project allows them.
4. **Carry it out** with `executing-plans`, or with `subagent-driven-development` where helper agents exist and the user wants every task reviewed. That skill owns the loop, the commits, the ledger and the final review. Add nothing of your own.
5. **Stop and ask** when
   - a test cannot be made to pass or the build stays broken, after `diagnosing-bugs`;
   - the spec leaves a decision open that would change what users get;
   - a task cannot be undone with `git revert`, or touches sign-in, permissions, payments, secrets, deletion or migration of data, or a deployment. Use `doubt-driven-development`, and get a yes for that step.

   Everything smaller is a ruling in the ledger. After the answer, `/build auto` goes on where it stopped.
6. **Report:** the tasks done, tests added, commits, rulings, what was deferred, and what is left for the user.
