# The final review

Every task is complete.

1. **Finish the plan.** Whatever stands after the last task was in no brief. Read it, and run every check it names. A failure goes to an agent as a fix. Notes about how the plan was written are not steps.

2. **Package the whole branch:** `review-package PLAN_FILE <base> <head>`. Pin the actual head. Use the recorded plan start or the merge base with the project's actual integration target, including `master` or a release branch where that is the agreed target.

3. **One fresh reviewer,** on the most capable model you may choose, with the [code reviewer template](../../code-review-and-quality/code-reviewer.md) from the `code-review-and-quality` skill. Verify the package scope before dispatch. Share it with its SHA-256 and the approved plan, spec, **Review Focus** and relevant ledger entries. Require a verdict that cites that digest. Check that any route with live effects defaults to a dry run and executes live only through explicit opt-in. Rule in writing on every line of the reviewer's "Declined to judge" list.

4. **One round of fixes.** Judge the findings by what a person using this software would get. Give **all** Critical and Important ones to **one** agent. One agent for each finding costs more than all the tasks together did. Every fix has a test that failed before it.

5. **One second look** at the fixes: `review-package PLAN_FILE <head of the final review> HEAD` with [re-review-prompt.md](../re-review-prompt.md) and the new package SHA-256. What is still open is decided as after round five in [fix-loop.md](fix-loop.md). There is no second round of fixes: a serious finding that stays open goes to the user.

6. **Run what the test policy asks for** on the final commit, yourself. A suite left to CI is reported as deferred.

7. **Report,** complete: every `Ruling:` with what it costs if wrong, every parked and deferred finding, the tests that ran and those that did not, the name of the branch. It is the only place where the user learns what you decided for them.

8. Once the final review is clean, its fixes are committed, and the plan has no pending verification or commit, remove only this plan's folder if the project and the user allow it. Otherwise retain its evidence. Then use `finishing-a-development-branch`.
