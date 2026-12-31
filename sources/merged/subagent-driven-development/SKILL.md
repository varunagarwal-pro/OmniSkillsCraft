---
name: subagent-driven-development
description: "Use when a written implementation plan with mostly independent tasks should be carried out with subagents, or tickets should be built in parallel, and helper agents are available. A fresh agent builds each task and another reviews it."
---

# Subagent-Driven Development

You are the controller. A fresh agent builds each task, another reviews it against the spec and for quality, and one last reviewer reads the whole branch. You give each of them exactly what it needs, and never your history. You write no code yourself.

| Situation | Way |
|---|---|
| A plan with mostly independent tasks, helper agents available | This skill, one task after another |
| Tasks closely tied together, a short plan, or no helper agents | `executing-plans`. Never pretend to have sent an agent |
| Independent tickets, and the user wants speed | **Parallel mode:** read [references/parallel-mode.md](references/parallel-mode.md) before you start, and again after a compaction |
| No plan yet | `writing-plans`. Tickets without a plan: write them into a plan file, one `### Task N` for each ticket with its link and what blocks it |

**After a compaction, or whenever you are unsure where you are:** reconcile the ledger with Git before dispatching work. For an existing parallel run, follow [After an interruption](references/parallel-mode.md#after-an-interruption). A request to report next steps grants enough scope to inspect the repository and write the report.

**Your app's agent tool differs from this text?** Read its note in `../using-agent-skills/references/` first (Claude Code, Codex, Gemini, Pi and others).

## Rules for the whole run

- **Never on `main` or `master`.** Make a branch before the first task: the builders commit on the branch you are on. "Implement it" asks for the work, not for the work on main.
- **Commits:** a plan with commit steps that the user approved allows commits on its own branch. If the project's rules or the user want to approve commits, use `executing-plans` with `--uncommitted`: the reviews here need commits.
- **Tests:** the repository's test policy decides what runs when. Tell every builder. A suite left to CI or to a later step is **deferred**, never passed.
- **Do not stop between tasks** to ask or to summarise. One short line between tool calls is enough.
- **Decide, and write it down.** Conflicts, gaps and mistakes in the plan are yours to settle, with the spec as the authority. Add a line to the ledger: `Ruling: <what you decided>, <why>, <what it costs if wrong>`. A wrong ruling costs some rework; a session waiting for an answer costs the user's day.
- **Four things stop you:** something irreversible or destructive; something security-sensitive; an effect outside this working tree that people are asked about first, such as a merge into a shared branch, a push or a publication; and a plan so broken that every way on is a guess. Then stop and ask. In `/build auto`, its own list of stops applies as well.
- **Hand over files, not text.** Whatever you paste into a prompt or an agent prints stays in your context for good.

## Step 1: Set up

1. **A place to work:** the worktree or branch meant for this plan, or a new one with `using-git-worktrees`, or at least `git switch -c <plan name>`.
2. **Where does the plan stand?** The workflow helpers need Bash, Git and Python 3.9 or newer. Run them from that working tree by their absolute paths (`…` is the folder that holds the installed skills).

   ```bash
   bash …/subagent-driven-development/scripts/plan-status PLAN_FILE
   ```

   It prints the plan's folder, each task's state, and the next task. `complete` means the verified work is still present on this branch. For `started` or `fix round`, find the existing work and its report. `done, uncommitted` waits for a commit. `verification pending` calls for reconciling the earlier work with the current candidate and verifying it again before dispatching dependent tasks.

   **It stops with exit 4?** The binding covers the full plan, including tasks that have yet to start. Compare it with the saved approval. Resolve Markdown spec links from the plan's directory. With approval, use `--accept N` for a wording-only change to one task. For material changes or legacy progress, follow the authorization and evidence checks in [Executing Plans setup](../executing-plans/SKILL.md#step-1-set-up) before using `--archive` to keep the evidence and start a new ledger. For tracker specs check the saved revision or approved requirements before resuming.
3. **Read the plan and the spec** it names, once. No spec to be found: say so in the ledger; your rulings are then provisional.
4. **Look for conflicts before the first task,** and write what you compared into the ledger: for each pair of tasks that share a file or an interface, what one provides and the other expects; for each task, whether its tests, code and files fit together, and whether the plan demands something a reviewer must reject, such as a test that asserts nothing. Rule on each conflict.

The ledger is `progress.md` in the plan's folder, which Git ignores. `git clean -fdx` deletes it; tasks can then be recovered from `git log`, rulings cannot.

## Step 2: The task loop

One builder at a time. Two at once in one working tree overwrite each other.

### 2.1 Send the builder

```bash
bash …/executing-plans/scripts/task-start PLAN_FILE N      # this script and task-done are in executing-plans, not in the folder of this skill
```

It writes the task's brief and records the start. Keep the printed BASE and GENERATION with the review. BASE is the recorded task start and GENERATION identifies the approved plan.

Fill in [implementer-prompt.md](implementer-prompt.md) with

1. one line on where the task fits;
2. the path of the brief, as "read this first, it is your requirement";
3. what earlier tasks decided and the brief cannot know, including a parked finding in the same area;
4. your answer to anything unclear in the brief;
5. the path for its report, beside the brief (`task-N-report.md`), and the test policy.

Exact values stay in the brief. No summaries of earlier tasks, and never the whole plan. Remember the agent's identity: the first fix rounds go back to it.

**Several tiny edits of the same kind** (one constant in eight files) go to one agent in one brief that lists every file, and are reviewed as one.

### 2.2 Read its answer

| Status | Do |
|---|---|
| **DONE** | Go to the review |
| **DONE_WITH_CONCERNS** | Read them. Doubts about correctness or scope are settled before the review; remarks are noted |
| **NEEDS_CONTEXT**, or a question | Answer completely, and let it go on |
| **BLOCKED** | Change something before you try again: more context, a more capable model, a smaller task, or a ruling that corrects the plan. The same prompt to the same model gives the same result |

### 2.3 Review the task

```bash
bash …/subagent-driven-development/scripts/review-package PLAN_FILE BASE HEAD
```

Send [task-reviewer-prompt.md](task-reviewer-prompt.md) to a **fresh** agent with the verified package and its printed SHA-256, and the approved brief, report and task constraints. Follow the [scope check](../code-review-and-quality/SKILL.md#step-2-fix-what-you-are-reviewing) before dispatch. Require both verdicts to cite that SHA-256, and record it with the review result.

- Two verdicts are required: does it meet the spec, and is it well built. One is missing: ask for it. The builder's own check replaces neither.
- **Do not steer the reviewer.** If your prompt says "do not flag", "at most minor" or "the plan wanted it", you are judging before the review. Let the finding come, then rule on it.
- No open-ended orders ("check all uses") without a concrete reason, and no repetition of tests that the report already shows.
- **"Cannot verify from diff":** you know the other tasks and the plan, so check it yourself now. A real gap counts as a finding.

### 2.4 Fix what it found

A missed requirement, a Critical or an Important finding starts the fix loop. Read [references/fix-loop.md](references/fix-loop.md) before **every** round: it holds the limit of five rounds and the way out. Minor findings go into the ledger as `Task N: minor (deferred): …`.

### 2.5 Close the task

When the review is clean, or the remaining findings have approved rulings, bind the review and verify the task's exact candidate. Use the saved GENERATION and the reviewed HEAD.

```bash
bash …/subagent-driven-development/scripts/plan-status PLAN_FILE --reviewed N BASE HEAD GENERATION
bash …/executing-plans/scripts/task-done PLAN_FILE N BASE -- <task verification command>
```

The helper verifies a disposable checkout and records an individual receipt. Advance to the next task after the ledger shows `complete`. Keep the review digest and rulings with the review evidence.

## Step 3: The final review

When every task is complete, read [references/final-review.md](references/final-review.md) and follow it: one review of the whole branch, one round of fixes, your report. Then `finishing-a-development-branch`.

## Choosing models

Only where your app lets you choose. If settings or policy fix the model, skip this.

| Work | Model |
|---|---|
| One or two files, everything specified | A fast, cheap one |
| Several files, or working from a description | A middle one. Also the least for reviewers |
| Design, wide understanding, fix rounds 4 and 5, the final review | The most capable |

Name the model in every dispatch: left out, the agent gets yours, which is often the most expensive. The cheapest is not always cheap: it can need three times the turns.

## Waiting

Work on while agents run: ledger, next package, reading reports. Nothing to do? Wait in stretches of five to ten minutes, then look at which agents still live and ask those that finished silently. Neither poll every few seconds nor wait without end.

## Excuses

| Excuse | Reality |
|---|---|
| "Close enough to the spec" | The reviewer found a gap, so it is not done |
| "I'll fix it myself, that is faster" | It fills your context and skips the review. Send it back |
| "One more round will do it" | Not after five. The cause lies deeper. Decide |
| "This finding is obviously wrong, I'll drop it" | You rule on it after the loop, in writing |
| "The fix was small, no second look" | Small unreviewed fixes are how regressions arrive |
| "The builder started its own reviewer, a bonus" | The same review, paid twice. The prompt forbids it |
