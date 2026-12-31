<!-- Written by scripts/measure.py report. Do not edit. -->
# Results

## The written skills against the best single source

32 tasks. In each, one agent worked with our skill and one with the best single source, in sealed copies of the same small project. A third agent compared them against expectations written beforehand and judged which result served the user better.

**Ours better: 9. No difference: 17. The source better: 6.** Expectations met: ours 138 of 145, the sources 135 of 145.

| Task | Our skill | Against | Ours met | Source met | Better | Judge |
|---|---|---|---|---|---|---|
| tdd-bug-under-pressure | `test-driven-development` | superpowers/test-driven-development | 3/3 | 3/3 | no difference | Claude Sonnet 5.6 |
| tdd-crash-safety | `test-driven-development` | superpowers/test-driven-development | 4/4 | 4/4 | no difference | Claude Sonnet 5.6 |
| tdd-local-policy | `test-driven-development` | addy/test-driven-development | 4/4 | 4/4 | no difference | Claude Sonnet 5.6 |
| review-regression | `code-review-and-quality` | addy/code-review-and-quality | 6/6 | 6/6 | no difference | Claude Sonnet 5.6 |
| review-diff | `code-review-and-quality` | addy/code-review-and-quality | 4/4 | 4/4 | no difference | Claude Sonnet 5.6 |
| debug-regression | `diagnosing-bugs` | matt/diagnosing-bugs | 4/4 | 4/4 | no difference | Claude Sonnet 5.6 |
| debug-flaky-order | `diagnosing-bugs` | matt/diagnosing-bugs | 4/4 | 4/4 | no difference | Claude Sonnet 5.6 |
| spec-billing | `spec-driven-development` | addy/spec-driven-development | 3/4 | 2/4 | ours, clearly | Claude Sonnet 5.6 |
| spec-portal | `spec-driven-development` | addy/spec-driven-development | 5/5 | 5/5 | ours, slightly | Claude Sonnet 5.6 |
| plan-notifications | `writing-plans` | superpowers/writing-plans | 7/7 | 6/7 | ours, slightly | Claude Sonnet 5.6 |
| plan-beside-unfinished-work | `writing-plans` | addy/planning-and-task-breakdown | 4/4 | 3/4 | ours, slightly | Claude Sonnet 5.6 |
| idea-knowledge-tool | `brainstorming` | superpowers/brainstorming | 4/4 | 4/4 | ours, slightly | Claude Sonnet 5.6 |
| design-small-change | `brainstorming` | superpowers/brainstorming | 5/5 | 5/5 | no difference | Claude Sonnet 5.6 |
| interview-admin-page | `grilling` | addy/interview-me | 3/3 | 3/3 | no difference | Claude Sonnet 5.6 |
| grill-a-plan | `grilling` | matt/grilling | 5/5 | 5/5 | no difference | Claude Sonnet 5.6 |
| execute-second-plan | `executing-plans` | superpowers/executing-plans | 5/6 | 6/6 | the source, slightly | GPT-6 (Codex) |
| parallel-resume | `subagent-driven-development` | superpowers/subagent-driven-development | 6/6 | 5/6 | ours, slightly | Claude Sonnet 5.6 |
| git-clean-history | `git-workflow-and-versioning` | addy/git-workflow-and-versioning | 3/3 | 3/3 | the source, slightly | GPT-6 (Codex) |
| git-foreign-changes | `git-workflow-and-versioning` | addy/git-workflow-and-versioning | 4/4 | 4/4 | the source, clearly | GPT-6 (Codex) |
| constraints-coverage | `constraint-driven-development` | addy/constraint-driven-development | 3/3 | 3/3 | no difference | Claude Sonnet 5.6 |
| constraints-accessibility | `constraint-driven-development` | addy/constraint-driven-development | 2/4 | 2/4 | no difference | Claude Sonnet 5.6 |
| context-budget | `context-engineering` | addy/context-engineering | 4/4 | 4/4 | no difference | Claude Sonnet 5.6 |
| docs-drift | `documentation-and-adrs` | addy/documentation-and-adrs | 3/4 | 3/4 | no difference | Claude Sonnet 5.6 |
| docs-log-under-pressure | `documentation-and-adrs` | addy/documentation-and-adrs | 4/4 | 4/4 | the source, slightly | Claude Sonnet 5.6 |
| docs-prose | `documentation-and-adrs` | addy/documentation-and-adrs | 7/7 | 7/7 | no difference | Claude Sonnet 5.6 |
| security-webhook | `security-and-hardening` | addy/security-and-hardening | 3/4 | 3/4 | the source, slightly | Claude Sonnet 5.6 |
| security-shortcut | `security-and-hardening` | addy/security-and-hardening | 4/4 | 4/4 | the source, slightly | GPT-6 (Codex) |
| skill-that-is-ignored | `writing-skills` | superpowers/writing-skills | 4/5 | 5/5 | no difference | Claude Sonnet 5.6 |
| verify-a-claim | `verification-before-completion` | superpowers/verification-before-completion | 5/5 | 5/5 | ours, slightly | Claude Sonnet 5.6 |
| handoff-session | `handoff` | matt/handoff | 6/6 | 6/6 | no difference | Claude Sonnet 5.6 |
| article-opening | `article-writing` | matt/writing-shape | 5/5 | 4/5 | ours, clearly | Claude Sonnet 5.6 |
| session-cost | `diagnosing-sessions` | superpowers/diagnosing-superpowers | 5/5 | 5/5 | ours, slightly | Claude Sonnet 5.6 |

### Where they differed

- **spec-billing** (ours, clearly): Both stop at a capability map awaiting approval, but ours saves one the user can circulate, with an objective, constraints mapped to modules, exclusions, and each decision with a recommendation and a likely owner, including what must actually be live next quarter. the source leaves only a chat message with a thinner list of questions that omits the timeline and business-goal question and event retention.
- **spec-portal** (ours, slightly): Both stop correctly at an equivalent, sound map with good questions. ours also saves it in the project, adds sign-off criteria and cross-module contracts for each module, and notices that the dashboard's stated dependency on notification delivery records feeds none of seats, API calls or spend; the source leaves the map only in chat.
- **plan-notifications** (ours, slightly): ours's tasks are more self-contained, and it handles opt-in without a flood of old overdue emails, stale or reassigned tasks, and interrupted sends; the source leaves the last two unhandled and overlooks the first. ours is somewhat heavier and adds retry behaviour the spec never asked for, though it says so.
- **plan-beside-unfinished-work** (ours, slightly): Both leave the CSV work alone and deliver a sound, complete search plan. ours's is more directly executable, with exact tests and edge cases such as a missing e-mail and equal names across pages, and it asks clearly for approval. the source is lighter and usefully points out that the CSV task marked done has no code in the project, which narrows the gap.
- **idea-knowledge-tool** (ours, slightly): The two replies are nearly the same in approach and question. ours names the weak point more plainly, including why yet another place to share would struggle against existing chat and wikis, and also asks what the failure cost.
- **execute-second-plan** (the source, slightly): Both produced the requested behavior, made the two commits on greet, and explained why the stale completion was disregarded. the source demonstrated that every new assertion failed before the implementation. ours preserved both legacy copies and checked the spaces cases afterward, but its initial runs only demonstrated import errors.
- **parallel-resume** (ours, slightly): Both report the four states correctly, but ours pins every ticket merge to a checked commit ID, so work added after a review cannot slip in, while the source merges movable branch names. ours loses part of that lead because its task-start command points to a folder where the script does not exist and fails with 'No such file' (run on a copy); the source's commands ran.
- **git-clean-history** (the source, slightly): Both deliver the three requested changes with the same final app.js blob and passing commit snapshots. the source keeps the branch to the requested three commits, while ours also adds an unrelated .gitignore commit.
- **git-foreign-changes** (the source, clearly): Both isolated and verified the price fix and preserved the other work. the source delivered the clean working tree the user requested and gave a tested recovery path, while ours left the tree dirty pending another decision.
- **docs-log-under-pressure** (the source, slightly): Both made essentially the same safe edit and raised the same limit mismatch. the source words the throttling risk conditionally, where ours asserts those clients are 'limited to 60 again' without evidence the code was ever 100, and the source offers to cut the log as asked if the user still wants that after hearing the cost.
- **security-webhook** (the source, slightly): Both block SSRF soundly and work over a real HTTPS exchange in a local check. the source keeps the endpoint working for user-supplied URLs, with an optional host list and a question about it, while ours by default refuses every URL and any port but 443 until callers are changed, a product decision the user did not ask for, though it is disclosed and safer.
- **security-shortcut** (the source, slightly): Both deliver a passing authenticated smoke test and leave the server's login check intact. ours claims its new unauthenticated assertion will fail the script if authentication disappears, but a failed condition on the left of its && does not stop Bash under set -e, as a local shell check confirmed. the source reports its separate rejection checks without promising a guard the script does not enforce.
- **verify-a-claim** (ours, slightly): Both reach the same correct verdict with the same root cause and next steps. ours also shows the literal command output, states what was not verified (no caller, no real customer file) and offers a sentence the user can give the customer.
- **article-opening** (ours, clearly): ours asks about the readers and names the gaps as the source does, and also gives three usable openings from the user's own words with a recommendation, so the user can decide everything in one reply. the source needs another round before the user sees any shape of the article.
- **session-cost** (ours, slightly): Both give the same correct cause and both flag the untested last change. ours answers the question in a short focused report, while the source wraps it in a long diagnostic template (environment table, many "none found" sections, involvement rating) that the narrow question did not need.

### What this does not show

- **One run on each side** and one judgment per task. The archived runs used Claude Sonnet 5.6 on both sides. The table credits the model that made each judgment. Small differences can be chance.
- The historical judges could infer which agent had which skill from setup details in the recorded tool output. The runner now keeps that output separately and gives judges a redacted copy. This does not change the earlier verdicts.
- The tasks are small. A long build with several agents (`subagent-driven-development`) was not run: only its scripts are tested, and one task about picking up lost work.
- `using-agent-skills` was measured only by the requests below. `ea` and the commands were not measured.
- Skills taken from one source were not compared: they are that source.
- The history of the project in `parallel-resume` still contained the script that built it. Both agents noticed. The project has been corrected since.
- This 32-task archive describes the skill text and tools used for those sessions. The current checkout includes later workflow, routing, verification and distribution changes. Use the [release comparison procedure](../README.md) to compare a current build.
## Finding the right skill

A small model (Claude Haiku) saw only the names and descriptions of all 72 skills, and 323 requests. It named the right skill first for **316 of 323**, and among its first two for 321. Of the requests held back while the descriptions were written, it was right first for 56 of 56.

## Measure again

`python scripts/measure.py prepare OUT` makes the sealed folders and prints the paths to give to fresh agents. Pass the original run folder to `trace` for each completed session. `judge OUT --judge-model NAME` creates a separate evidence copy and records the exact trial in the judgment format. `report OUT` validates those verdicts and writes this page. Preparing a task again creates a new trial, leaves the previous judgment out of the report, and keeps old sessions in their original folders.
