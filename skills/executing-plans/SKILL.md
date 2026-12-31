---
name: executing-plans
description: "Carry out a written implementation plan yourself, task by task, in the current session. Use when asked to execute, continue or resume a plan without subagents, or when no subagent tool is available. Also implements one bounded ticket or spec that has no plan."
---

# Executing Plans

You build every task yourself, in this session, and one fresh reviewer checks the whole at the end. The plan did the thinking: carry it out exactly, prove each step with a test that you saw fail and then pass, and leave a record that survives your own forgetting.

**Another way:** `subagent-driven-development` uses a fresh builder and a reviewer for every task. Prefer it for a long plan, or when a mistake would be expensive. Both use the same scripts and the same record, so a plan can change from one to the other at any task.

**After a compaction, or whenever you are unsure where you are:** run `plan-status` (below) and `git log`. Trust them, not your memory.

## Rules for the whole run

- **Never on `main` or `master`.** Make a branch before the first edit. "Implement it" asks for the work, not for the work on main.
- **Commits:** a plan with commit steps that the user approved allows commits on its own branch. If the project's rules or the user want to approve commits, build without them and record tasks with `--uncommitted`.
- **Tests:** the repository's test policy decides what runs when. A suite that it leaves to CI, to a later step or to a request is reported as **deferred**, never as passed.
- **Do not stop between tasks** to ask whether you should go on.
- **Decide, and write it down.** Conflicts, gaps and mistakes in the plan are yours to settle, with the spec as the authority and the plan as its argument. Add a line to the ledger: `Ruling: <what you decided>, <why>, <what it costs if wrong>`. A silent deviation is a decision made in secret.
- **Four things stop you:** something irreversible or destructive; something security-sensitive; an effect outside this working tree that people are asked about first, such as a merge, a push or a publication; and a plan so broken that every way on is a guess. Then stop and ask. In `/build auto`, its own list of stops applies as well.

## Step 1: Set up

When the user names one plan, resolve that exact path and record the starting bytes of any plan files the user asks to preserve. Execute only the selected plan and compare those files again at the end.

**Short sequential execution:** Use this path only for an explicitly authorized whole-plan request on the authorized branch, when a fresh plan has bounded tasks you can finish and verify locally in this session. Inspect project rules and existing plan records read-only before choosing. `plan-status` can create its workspace. Follow the full workflow below for an existing ledger, resumption, a required approval or verification gate, or work spanning sessions. Follow command-specific steps and receipts for `/build step` and `/build auto`. If the direct path applies, read the source spec and carry out its steps, tests and authorized commits in order. Retain any required review and existing records. Record each red and green in sequence, verify the preserved plan files, and skip only optional ledger, task-brief and review-package helpers. Put transient output in scratch you create and clean up that scratch after verification.

1. **A place to work.** Use the worktree or branch you are in if it is meant for this plan. Otherwise create one with `using-git-worktrees`, or at least `git switch -c <plan name>`.
2. **Where does the plan stand?** The workflow helpers need Bash, Git and Python 3.9 or newer. Run them from that working tree by their absolute paths (`…` is the folder that holds the installed skills).

   ```bash
   bash …/subagent-driven-development/scripts/plan-status PLAN_FILE
   ```

   It prints the plan's folder, each task's state, and the next task. `complete` means the verified work is still present on this branch. Resume `started` tasks from their recorded base. `done, uncommitted` waits for its commit. For `verification pending`, find the earlier work, reconcile it with the current candidate, and verify again before starting dependent tasks.

   **It stops with exit 4?** Compare the current plan and source spec with the saved approval, ledger and Git history. A Markdown spec link resolves from the plan's directory. If a bare path matches two files, use an explicit link. For tracker specs confirm the saved revision or approved requirements. Use `--accept N` for an approved wording-only change to one task and keep compatible progress. Otherwise, check which claimed completions have evidence on this branch. An unrelated or unbound record cannot complete a current task. If the user already instructed you to execute this exact plan, run `plan-status PLAN_FILE --archive` using the same installed helper, record why the old progress was not carried forward, and proceed from the first unverified task. This keeps the old ledger and receipts. Ask for approval only when the current plan or requirements are outside existing authorization.
3. **Read the plan and the spec** it names, once. No spec to be found: note that in the ledger; your rulings are then provisional.
4. **Look for conflicts between tasks** before you start: for every task that uses what another provides, compare the two Interfaces blocks. Settle what does not fit with a ruling.
5. **Load `test-driven-development` now.** It governs every step below.

The ledger is `progress.md` in the plan's folder, which Git ignores. `git clean -fdx` deletes it; tasks can then be recovered from `git log`, rulings cannot.

## Step 2: The task loop

For each task:

1. **Take it.** `bash …/executing-plans/scripts/task-start PLAN_FILE N` prints the brief and BASE. Read the brief, also when you think you remember it: it holds the exact values.
2. **Work the steps in order,** in thin slices. Test first, and watch the new behavior fail. If a missing module or interface prevents the test from running, add the minimum scaffold and rerun before implementing the behavior. After each command compare the output with the plan's `Expected:` line:
   - It matches: next step.
   - The code is wrong: `diagnosing-bugs`. Never bend a symptom until the output fits.
   - The plan is wrong: ruling, the smallest change that satisfies the spec, and on.
3. **Commit** as the plan says, only the files of this task, never `git add -A`.
4. **Check that it is really finished:** every test that the brief names exists and ran, every `Expected:` was compared, every acceptance criterion is met, every deviation has a ruling.
5. **Close it,** with the test command for the whole task:

   ```bash
   bash …/executing-plans/scripts/task-done PLAN_FILE N BASE -- <test command>
   ```

   Use a command that runs the task's required checks from the repository root. The helper runs it in a disposable checkout of the captured tree. Prepare any dependencies the command needs inside that checkout and keep the inputs reproducible. Each attempt keeps its own receipt and output under `receipts/`. Passing output can close a task only while the approval and candidate still match. Where commits must wait, use `task-done --uncommitted PLAN_FILE N BASE -- <test command>`. After the commit, `task-done --committed PLAN_FILE BASE` promotes only receipts for that exact tree. If several tasks or later fixes changed the candidate, verify those tasks together with `task-done --verify-phase PLAN_FILE BASE N [N ...] -- <batch command>`.
6. Tick the task in the project's tracker, if it uses one. Closing somebody's ticket needs their yes.

Keep long output out of your context: send it to a file in the plan's folder and read the end.

## Step 3: The final review

1. Read what stands in the plan **after** the last task, and run every check it names.
2. Build the package. Use the recorded plan start or resolve the merge base with the actual integration target (for example the project's `master` when that is where this branch will land). Pin both revisions before making the package:

   ```bash
   bash …/subagent-driven-development/scripts/review-package PLAN_FILE BASE HEAD
   ```

   For an uncommitted candidate, use `review-package PLAN_FILE BASE --uncommitted OUTFILE --staged PATH --unstaged PATH --new PATH`. Repeat the applicable flags for exact approved repository-relative paths. Use `--preview` to list candidate paths and layers locally, `--committed PATH` to limit the pinned range, and `--local-only PATH` to withhold a path from every layer.
3. **Send the captured package to one fresh reviewer** with the [code reviewer template](../code-review-and-quality/code-reviewer.md), its printed SHA-256 and the approved requirements, standards and Review Focus that apply. Ask the reviewer to cite the SHA-256 in the verdict. Review local-only material yourself. Use dry runs by default for sends, deletes, spending and live changes. Where the app lets you choose a model, name it. Without a helper agent, review as a separate pass and record `Final review: by the author, not independent` in the ledger and your report.
4. **Judge the findings by what a person using this software would get,** not by the label. What the reviewer listed under "Declined to judge" is yours to rule on.
5. **Critical and Important:** fix them in **one** pass. For each: a test that fails because of it, the fix, the test passes. Then the tests that the policy asks for. A finding you do not fix needs a ruling. **Minor:** note as `Final: minor (deferred): …` and leave it.

## Step 4: Finish

Your last message holds, complete: every `Ruling:` with what it costs if wrong, every deferred minor finding, the tests that ran and those that were deferred, and the name of the branch. It is the only place where the user learns what you decided for them.

When the user asks what was verified in the selected plan, report which command ran for each acceptance check and its result. List repeated commands in execution order with the phase or task they actually checked. A single command can cover several checks if you name them. Use the recorded run output to support every passing claim.

Keep the plan folder while any task is waiting for verification or a commit, while review findings remain open, or when policy requires preserving the evidence. Only after the final review is clean, its fixes are committed, and all tasks are verified against committed trees may you remove this plan's folder, with permission where required. Next: `finishing-a-development-branch`.

## A ticket or spec without a plan

Small enough for one sitting? Then no plan and no ledger are needed:

1. Fetch the ticket with its comments, and the spec it belongs to. Say its title before you start. Unclear which one is meant: ask.
2. Branch, unless you are already on the right one. Record the starting commit before editing and the target branch if the user asked for a whole-branch review.
3. Build it with `test-driven-development`, in thin slices. Run the type check and the nearest tests often.
4. Commit if allowed. Prepare a package under the project's temporary folder using the starting BASE. For uncommitted work use `bash …/subagent-driven-development/scripts/review-package --no-plan BASE --uncommitted OUTFILE --staged PATH --unstaged PATH --new PATH` with the path selection and review rules from Step 3. For committed work, pass the pinned head in place of `--uncommitted`. Give the reviewer the captured SHA-256 and approved ticket criteria.
5. Report. Commenting on the ticket or closing it needs the user's yes.

Larger than that? `writing-plans` first.

## Excuses

| Excuse | Reality |
|---|---|
| "I remember what Task 4 says" | You remember a summary. The brief has the values |
| "The plan's code is right, I can skip the failing test" | One you never saw fail proves nothing |
| "I'll write the ledger after a few tasks" | A compaction does not wait for that |
| "The plan is wrong here, I'll just do it right" | Do. And write the ruling |
| "I'll ask before the next task" | They chose this way so as not to be asked |
| "I read my own diff carefully" | Same author, same blind spots |
| "The fix is obvious, no test needed" | Then the test is quick. It proves that the finding was real and is gone |
| "I'll fix the minor ones too" | Nobody asked for them. List them |
