# The fix loop

Read this before every round. The task's review found a missed requirement, a Critical or Important finding, or a gap you confirmed yourself.

**Two kinds never enter the loop**

- **Minor findings:** `Task N: minor (deferred): <one line>` in the ledger. The final review looks at that list.
- **A finding against something the plan demands:** you rule on it first, with the spec as the authority, and write the ruling down. Do not drop it because the plan wanted it, and send no fix that contradicts the plan without the ruling.

**One round** is one fix and one second look. At most **five** for each task.

| Round | Who fixes |
|---|---|
| 1 to 3 | The agent that built it, with the open findings word for word. It still knows its choices. Cannot be reached? A fresh one with the brief, the report and the findings |
| 4 and 5 | A fresh agent on a more capable model, with the brief, the report, the findings and: "An earlier agent tried this N times. Read in the report what was tried. It is yours now." |

1. The agent fixes, runs the tests that cover the change (name the files for it) and adds to the **same** report what it changed, the command and the output. All three must be there before you go on.
2. Build a package for the fix alone: `review-package PLAN_FILE <head of the last review> HEAD`. Verify its scope, dispatch it with its SHA-256, and record the verdict against that digest.
3. Send [re-review-prompt.md](../re-review-prompt.md) to a fresh agent with the findings, the brief, the report and the package. It says ADDRESSED or NOT ADDRESSED for each finding, and names what the fix itself broke. New Critical or Important damage joins the list. Everything outside the fix goes to the ledger as deferred.
4. Ledger: `Task N: fix round R/5 (X addressed, Y open: <short>; commits <a7>..<b7>)`

You never fix anything yourself.

**After round five** stop sending agents and decide each open finding yourself, always in writing:

| The finding is | Do |
|---|---|
| Wrong, or a matter of taste | `Task N: parked: <finding>. Ruling: <why the code stands>` |
| Real, but nothing later builds on it | Park it, and say in the ruling that it is real |
| Real, and something later builds on it | Rule on the smallest change that makes the later work safe, and tell the next builder. Only if every way on is a guess, stop and ask |

Deciding earlier, to get out of the loop, is judging before the review under another name.
