### Parallel mode: independent tickets at the same time

*From Matt Pocock, `implement-spec`, word for word.*

### Steps

1. Read the spec and tickets to understand the task graph.

2. (optional) Use an **exploration subagent** to conduct any exploration required by the tickets - relevant codebase files or external documentation. Ensure the exploration subagent can save files - it should save its markdown notes in a directory outside the repo, accessible by all future subagents. This lets **implementer subagents** focus on implementation rather than exploration.

3. Create the integration branch. If the issue tracker closes work through PRs, or the user asks for one, ask the user, then open a draft PR after the first merge in step 5 (a branch with no commits ahead of main can't open one), marked as closing the spec and tickets.

4. Use a fresh **implementer subagent** for each ticket, each in its own worktree on its own branch. Before one starts, write `Task <N>: started (base <sha7>)` in the ledger, with the integration tip it starts from. Each implementer subagent:
   - confirms its worktree is based on the integration branch before starting, and resets onto it if not;
   - calls the Skill tool with `test-driven-development` to build the ticket;
   - merges the integration branch tip into its own branch before reporting done

5. Once an **implementer subagent** completes, review its work first, as in step 3 of **The Task Loop**: spec and quality, in its own worktree: what its branch adds on top of the integration branch (`git diff <integration branch>...<ticket branch>`). Only a ticket that passes is merged to the integration branch, by a **merger subagent**; then write `Task <N>: complete (commits <base7>..<head7>, merged)` in the ledger, the line that resuming reads. A ticket that fails stays unmerged, and whatever depends on it waits.

6. A ticket joins the **frontier** only when everything it depends on is reviewed **and** merged. If that changes the frontier, kick off more **implementer subagents** to work on the new tickets. This allows for maximum concurrency.

7. Once all tickets are complete, call the Skill tool with `code-review-and-quality` on the integration branch. Fix all issues raised by the code review in a single fresh **implementer subagent**.

8. Commenting on a PR, marking it ready, closing a ticket and pushing are actions that others see: ask the user first. With their yes, rewrite the draft PR's body (keeping the closing references), comment the code review's reports on it and mark it ready for review, or resolve each ticket the way the issue tracker closes work. Report the integration branch.

9. Clean up all **implementer subagent** worktrees.
