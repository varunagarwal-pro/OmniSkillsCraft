---
name: fork-maintenance
description: "Brings upstream commits into a customised fork one at a time without losing local features or weakening security, with a ledger that records the decision and proof for every commit. Use when syncing a fork with its upstream, porting or reviewing a batch of upstream commits, deciding whether an upstream change applies, or setting up a repository to follow an upstream project."
---

# Fork Maintenance

## Overview

An upstream commit is a lesson plus a patch. In a customised fork the patch often does not fit, but the lesson may. Evaluate every commit by itself, never lose a local feature or protection, and record a decision with proof for each one.

## When to Use

- Bringing new upstream commits into a fork that has its own changes
- Deciding whether an upstream fix applies to your version
- Setting up a fork to follow its upstream for the long term

**When NOT to use:**

- A fork without local changes. Pull or fast-forward it
- Updating a package dependency. Use the package manager

If the repository has its own upstream guide or project rules, read them too. The stricter rule wins.

## The Main Rule: Nothing Goes Backwards

After every commit, the fork has every feature and every security control it had before, at least as strong. Features include settings, defaults, limits, error handling and tests. Security controls include sign-in, permissions, validation, secrets, encryption, rate limits, logging and dependency versions.

1. Where upstream and local differ, keep local behaviour and add upstream's improvement to it.
2. If part of an upstream commit removes or weakens something, take the rest and note `kept local: <item>`.
3. If the commit makes no sense without the removal, mark it `NEEDS_DECISION`. Only the user can approve a removal.
4. A feature that moved still counts as kept, if you name its new location.

## The Two Files

| File | Purpose |
|---|---|
| `UPSTREAM_SYNC_LEDGER.md` | One row for each upstream commit: decision, proof, local commit |
| `UPSTREAM_DIVERGENCE_MAP.md` | How upstream's structure translates to yours, what must never change, and your local-only features |

They are the memory of the work between sessions. Create them from the [ledger](templates/LEDGER.template.md) and [map](templates/DIVERGENCE_MAP.template.md) templates.

## Outcomes

Give every commit exactly one:

| Outcome | Meaning | Proof |
|---|---|---|
| `PORT` | The same change, lightly adapted | The local commit |
| `REIMPLEMENT` | The idea applies, with new code for the local design | The local commit |
| `LEARNING` | Only the lesson applies, such as a missed edge case | The local commit |
| `ALREADY_PRESENT` | The fork already does this | The local file and line |
| `NOT_APPLICABLE` | The affected feature does not exist here | A search that finds nothing |
| `NEEDS_DECISION` | It conflicts with a local rule, or you are blocked | The question for the user |

"We use a different framework" is not a reason for `NOT_APPLICABLE`. Translate the change first.

## The Process

### Step 1: Set up the fork (once)

1. Find where the fork began: `git merge-base <local-branch> <upstream-branch>`. If the histories are unrelated, ask the user which upstream commit was synced last.
2. Compare the structure with `git diff --stat --find-renames <fork-point> HEAD`, and fill in the map. Name real paths on both sides.
3. Ask the user for the rules that must never be broken and for the local-only features.
4. Stop until the user has approved the map.

### Step 2: Plan the batch

1. List the commits: `git fetch upstream`, then `git rev-list --reverse <last-synced>..<upstream-branch>`.
2. Read each one with `git show --stat <sha>`, and the full diff where the purpose is unclear.
3. Add one row per commit with its purpose, proposed outcome and expected files. Do not combine or skip commits, including those for documentation and automation. A merge commit gets a row too. Its content usually arrives with its parents. If it contains conflict fixes of its own, read them with `git show --remerge-diff <sha>` and port them by hand.
4. Mark commits that remove or loosen something, and note which commits depend on others.
5. Show the user the totals, the risky commits and the open decisions. Stop for approval.

### Step 3: Work through one commit at a time

1. **Understand.** Read the full diff. Write down the problem and the change in behaviour in two lines.
2. **Locate.** Find the local counterpart of each file, using the map and `git grep`.
3. **Check** whether the fork already handles it in another way.
4. **Apply** it with the matching technique:

   | Situation | Technique |
   |---|---|
   | The local file is unchanged since the fork | `git cherry-pick -n <sha>` or `git apply --3way` |
   | Both sides changed the file | Apply the intent by hand to the local version. Never overwrite local lines with upstream's file |
   | The design is different | Write the equivalent, using the map |
   | Only the lesson fits | Write a local fix or test |

5. **Account for removals.** Stage the change and read every removed line in `git diff --cached`. Each one must be moved (name the place), replaced by something at least as strong, or irrelevant, such as a comment.
6. **Test.** Run the tests that cover the change. Do not skip or weaken a test to make it pass.
7. **Commit** with the message `sync(upstream <short-sha>): <purpose>`. One upstream commit becomes one local commit, so that each can be undone alone. Follow the user's rules on who may commit.
8. **Record.** Complete the ledger row. It needs the hash of the commit you just made, so commit the ledger separately, for example once for each batch. Update the map and any documentation the change affects.

### Step 4: Close the batch

1. Run the full test suite and keep the output.
2. Compare the number of commits in the range with the number of completed rows.
3. Check that every local-only feature and protection in the map still exists.
4. Set the last synced commit in the ledger.
5. Report the total for each outcome, every `kept local` item, the lessons applied, and what is still open.

A second review by another person or a fresh agent, using a sample of the rows, is worth the time on a large batch.

**Where the repository has installed the `fork-maintenance` protocol,** a row is done only when its checker (in that protocol's `scripts` folder) says so. A ledger that is only written by hand is weaker evidence.

## Honest Records

- Copy proof from real command output. Never write it from memory.
- "Not done" and "blocked" are acceptable results. A false "done" is not.
- Do not change finished rows. Add a correction instead.
- Do not leave stubs or placeholders and call the commit ported.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "Upstream did it, so it must be right for us" | Upstream does not know your changes. Check the map. |
| "We removed that feature long ago" | Open the local equivalent before you say so. |
| "These ten commits are all small, one row will do" | A mistake in one of them can then no longer be found or undone alone. |
| "The merge had no conflicts" | A clean merge can still remove a protection. Read the removed lines. |

## Red Flags

- A whole upstream file copied over a customised one
- A validation, permission or logging line removed without explanation
- `NOT_APPLICABLE` without a search
- Fewer tests or weaker checks than before
- A framework or toolchain upgrade that arrived as a side effect

## Verification

- [ ] Every commit in the range has its own row with an outcome and proof
- [ ] Every removed line was accounted for
- [ ] The full test suite passes, with no fewer tests than before
- [ ] Every local-only feature and "never" rule in the map still holds
- [ ] Open decisions are listed for the user
- [ ] The last synced commit is recorded
