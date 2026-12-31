# Parallel mode: independent tickets at the same time

Use it only when the user wants speed and the tickets share no files and no state. The tickets are not a list but a graph: some wait for others. The **frontier** is every ticket whose predecessors are all `complete`: reviewed, merged and verified on integration. You build the whole frontier at once.

The rules, the setup, the prompts and the fix loop of the skill apply here too. What differs is below.

## Prepare

1. Read the spec and all tickets, with their comments. Write them into one plan file, `### Task N: <title>`, each with its link, its acceptance criteria and what it waits for. The ledger, briefs and packages then work as always.
2. Create the **integration branch** and a worktree for it. You work there and nowhere else. Commits must be allowed; if they are not, do not use this mode.
3. Questions that several tickets share: let one agent explore first and leave its notes in the plan's folder.
4. A draft pull request, if the project works that way, needs the user's yes. It can be opened after the first merge.

## For each ticket on the frontier

1. **Start.** In the integration worktree, run `bash …/executing-plans/scripts/task-start PLAN_FILE N` and save the approval GENERATION it prints. Give the ticket its own worktree and branch from the printed BASE. Then record:

   ```
   Task N: branch <ticket branch>, worktree <path>
   ```

2. **Build.** The builder confirms that its worktree stands on that base, works test-first, and commits. Before it reports, it resolves the current integration tip to a full SHA, merges that commit into its branch and runs its tests again. It reports its last commit.

3. **Pin.** Write down two full SHAs: HEAD of the ticket branch, and BASE, which is `git merge-base <integration branch> <ticket HEAD>`. From here on you name commits, never branches: a branch can move while somebody reads.

4. **Review that commit,** in its own worktree, with the package for BASE..HEAD, as in 2.3 of the skill. Findings go through the fix loop; each round ends in a new HEAD, which is pinned again. When it passes:

   ```bash
   bash …/subagent-driven-development/scripts/plan-status PLAN_FILE --reviewed N BASE HEAD GENERATION
   ```

   A ticket that does not pass stays unmerged, and so does everything that waits for it.

5. **Merge exactly the reviewed commit,** one ticket at a time, in the integration worktree:

   ```bash
   git merge --no-ff <reviewed HEAD, full SHA>
   ```

   - The ticket branch has newer commits than the reviewed one? They are not reviewed. Back to step 4 with the new HEAD.
   - A conflict or a commit that changed reviewed paths? Reconcile the result against the ticket requirements. Independently review the actual integration candidate, including the task's final effect, and bind that review in step 4. Use a review base that covers the task's full change. Treat an interrupted merge whose resolution history you cannot establish the same way.

6. **Verify the integration result before anyone else merges.** Run the applicable checks for this ticket and the work it integrates, even if the integration tip stayed still during review:

   ```bash
   bash …/executing-plans/scripts/task-done --integrated PLAN_FILE N <reviewed full SHA> -- <verification command>
   ```

   The helper checks that the clean integration commit contains the expected bytes and modes on the task's reviewed paths. It runs the task and integration checks together in a disposable checkout and records `complete` only when the approval, review and candidate still match. Each attempt keeps its own receipt and output. A failed result leaves dependents waiting.

## After an interruption

Start with the supplied ledger, the plan's dependencies, and the live Git evidence. Use `plan-status` by its installed path when this run uses the bound ledger and you are authorized to update its workspace. An existing project may have only a handwritten or historical ledger. Reconstruct its state with Git either way. A request for next steps only calls for read-only inspection and the requested report. Keep existing branches, worktrees, ledgers and review artifacts intact.

Read the fixed commit from the review record and resolve it to a full SHA. Resolve the integration and ticket branch tips independently. These commands use the names from the existing ledger. Replace the example ref names and reviewed object with the ones you found.

```bash
git --no-optional-locks status --porcelain=v1 --untracked-files=all
git worktree list --porcelain
integration=$(git rev-parse --verify 'refs/heads/integration^{commit}')
ticket=$(git rev-parse --verify 'refs/heads/ticket-2^{commit}')
reviewed=$(git rev-parse --verify 'REVIEWED_OBJECT^{commit}')
git merge-base --is-ancestor "$reviewed" "$integration"
git log --oneline "$reviewed..$ticket"
```

The ancestry check returns `0` when that commit is already included, `1` when it is absent, and an error if Git cannot determine it. Inspect the integration result where a merge could have changed reviewed paths. A missing ledger entry needs reconciliation even if the merge is already present. Keep verification marked pending until the supplied record or a fresh check supports it. Apply blockers to tickets that depend on that work and to any explicit project integration gate. An unrelated ticket's missing record or unspecified verification creates no dependency.

| Ledger says | Look at | Do |
|---|---|---|
| started | `git worktree list` and the noted branch | Work is there: let an agent finish it in **that** worktree. Nothing there: start it again |
| reviewed, not merged | The reviewed SHA and current integration HEAD | Settle any interrupted merge. If the reviewed commit alone meets the ticket and its review still applies, merge that exact SHA and retain later unreviewed commits on the ticket branch. If intended work includes newer commits, review and pin the whole new candidate first |
| merged, record missing | The reviewed SHA and the integration result | Record the prior merge in the project's ledger when authorized. Run any checks still pending. Do not merge a second time |
| merged, verification pending | The reviewed and actual integration trees | Reconcile any changed reviewed paths, obtain the review where required, then run step 6 |
| verification pending (historical pass) | The earlier receipt and current integration branch | Find the existing work, reconcile it, and review and verify the current candidate before dispatching dependents |
| fix round | The recorded finding, previous reviewed SHA, and ticket branch or worktree | Resume there. Use the record and Git when the earlier builder or report is unavailable |

For a recovery handoff, report each ticket's state, evidence, and next commands in dependency order. If Git confirms a merge the ledger does not record, state both facts next to the ticket. Cite the Git evidence and the last ledger entry, and say that the record still needs reconciliation. In a requested **Immediate commands** block, list only commands that can run from the stated existing checkout and refs without another review, approval or pending result. Resolve every commit literal in the immediate block with `git rev-parse --verify '<ref>^{commit}'` and copy the exact output. Replay the block in order on a disposable copy with the starting refs and local changes. Correct a failing command or move its missing prerequisite outside the immediate block. A report-only request permits inspecting and writing the handoff. Leave branch changes or merges in the original checkout for the reader to run.

For future actions, state the precise precondition and the commands to run when it holds. For a failed review, give the command to enter its existing worktree or switch to its branch, name the open finding, and show the Git diff from the candidate SHA in the failed review to the fixed candidate for re-review. If the ticket needs an integration update, pin the then-current integration SHA before merging it into the ticket. After review passes, give the command to return to integration and merge the exact newly reviewed SHA. For a dependent ticket, show how to create its branch and worktree, for example `git worktree add -b <ticket-branch> <repo-relative-path> <verified-integration-SHA>` after all declared dependencies are complete. When a commit does not exist yet, show how to capture its full ID from the checkout at the appropriate step and carry that pinned ID through review, merge, or branch creation.

If the run uses the bound ledger, retain its approval, review binding, and verification receipts. For a historical record, use the project's established checks and permissions. Where it supplies no check, name the behavior that remains to be verified. Use Git commands that work with the existing repository when no helper is available.

## When every ticket is merged

1. The final review of the skill, over the whole integration branch: one review, one round of fixes by one fresh agent, **one second look at those fixes**, and the tests that the policy asks for on the final commit. Only then may anything be called ready.
2. **Anything others can see needs the user's yes:** pushing, writing or commenting on the pull request, marking it ready, closing tickets. Show what you want to do, in one message. With the yes: rewrite the description and keep the lines that close the tickets, then mark it ready; or close each ticket the way the tracker does it.
3. **Clean up the worktrees you created,** and only these. For each, first run

   ```bash
   bash …/finishing-a-development-branch/scripts/worktree-losses <worktree>
   ```

   A nonzero result blocks removal. Show the individual paths to the user and preserve them, including ignored files under build directories. Once the user-approved preservation or cleanup is complete, rerun the gate immediately before `git worktree remove <worktree>`, without `--force`.
