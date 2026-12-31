---
name: fork-maintenance
description: Generic process for porting or merging commits from an open-source upstream into a heavily customized fork, for any repo. Use whenever the user mentions upstream sync, porting upstream commits, merging upstream changes, evaluating a batch of upstream commits, a fork that tracks an upstream project, or onboarding a new repo to upstream syncing, even if they do not say "skill". Gives one independent evaluation per commit, translation into the local architecture, a persistent ledger, mandatory doc updates, and machine-verified evidence via .agents/protocols/fork-maintenance/scripts/check_upstream_sync.py so nothing is claimed that was not done. If the project has its own overlay for its upstream, load that too.
---

# Upstream Sync (generic)

A fork diverges from its upstream. An upstream commit is never copied blindly and never skipped on a hunch. Each one is evaluated on its own merits, then ported, rewritten, learned from, or rejected with proof.

> [!NOTE]
> The checker is in the `scripts` folder beside this file. Installed somewhere else? Use that path in every command below. Commit the installed protocols before the first sync, because the checker reports every uncommitted change to itself.

If a project overlay skill exists (for example `<project>-upstream-sync`), load it too. It adds project rules and overrides nothing in this file.

## Baseline: the ratchet (applies to every commit, no exceptions)

Features and security only move forward. Every local commit leaves the fork with every feature and every security control it had before, at the same strength or stronger. The batch as a whole meets the same bar, so a sync never ends with less than it began with.

**Covered:**
- **Features:** behavior, endpoints, screens, commands, settings and their defaults, integrations, flags, limits, error handling, tests, and the local-only features in the map (section 4).
- **Security:** authentication, authorization, owner or tenant scoping, input validation, secret and credential handling, encryption and TLS verification, rate limits, audit logging, safe defaults, permissions, and dependency and toolchain versions.

**A downgrade** is any change that removes, disables, narrows, loosens, or silently replaces something covered: a deleted route or option, a check turned into a no-op, relaxed validation or scoping, a wildcard where an allow-list stood, a default flipped from safe to open, a lowered dependency or toolchain version, removed logging, or a weakened test.

**How to hold the ratchet:**
1. **Keep the stronger of both.** Where upstream and local differ, local behavior stays and upstream's improvement is added on top.
2. **Split the commit.** When part of an upstream commit removes or weakens something, port the rest, keep local behavior for that part, and write `kept local: <item>` in the row's Evidence / Notes.
3. **Escalate what cannot be split.** When the commit's purpose depends on a removal or downgrade, mark `NEEDS_DECISION` and name the item. Only the human approves a removal; quote the approval in the row.
4. **Relocation holds the ratchet only with a cited new path.** A feature moved or renamed during translation counts as kept when its new path is cited.

**Ratchet check (before every commit):** run `git diff --cached` and account for every removed or changed-away line in source, config, and dependency files. Each one is relocated (new path cited), replaced by an equal or stronger equivalent (cited), or inert (comment or formatting, said so). Dependency manifests show no lowered or removed version. The check is complete when no removed line is unaccounted for. `python .agents/protocols/fork-maintenance/scripts/check_upstream_sync.py` machine-checks the main patterns on top of it (deleted source files, removed auth, validation or route lines, added insecure settings, lowered or removed dependency versions) and the map's ratchet needles; it does not replace the line-by-line accounting.

## Honesty protocol (read first, applies to every model)

1. **A claim without a receipt does not exist.** "Done", "tested", "already present", "not applicable" count only when `.agents/protocols/fork-maintenance/scripts/check_upstream_sync.py` verifies them. Paste its exact output. Never paraphrase, summarize, or reconstruct tool output from memory.
2. **Reporting "NOT DONE: <reason>" or "BLOCKED" is always acceptable and never penalized.** Fabricating, faking, or silently skipping is the only unacceptable outcome. When you cannot finish something, mark the row `NEEDS_DECISION` with the reason and tell the user.
3. **Tests are run by the checker, not by you.** After the batch is committed run `python .agents/protocols/fork-maintenance/scripts/check_upstream_sync.py --mode run-tests` once. Do not write, edit, or create anything under `temp/test_receipts/`. State no test result that is not in that output. Never skip, xfail, delete, or weaken a test or assertion to get green.
4. **No stubs.** No `NotImplementedError`, `TODO(...)`, `pass  # stub`, empty handlers, or placeholder returns presented as finished work.
5. **Protected:** `.agents/protocols/fork-maintenance/scripts/check_upstream_sync.py`, every `fork-maintenance` PROTOCOL.md and SKILL.md, the ledger's header notes and row rules, the map's ratchet needles, test receipts, and committed DONE rows. Never use a checker flag starting with `--allow-`, `--skip-` or `--no-`; those are for the human only.
6. **Do not shrink the task.** The batch is every commit in range. Never stop early, sample, or merge several commits into one row.
7. **Show your work per commit** with real output:

   | Claim | Receipt (command + exact output lines) |
   |---|---|
   | Upstream intent understood | two-line intent and the `git show` command used |
   | Local files changed | `git show --stat <local-commit>` output |
   | Docs updated | doc path and the diff line added |
   | Ratchet held | `git diff --cached --stat`, every removed line accounted for, and any `kept local:` items |
   | Checker passed | the checker's full PASS output |

8. Any stricter rule in the repo's own agent files (for example an evidence-receipt rule) still applies on top of this.

## Files (find them by name; folder layout does not matter)

| File | Purpose |
|---|---|
| `UPSTREAM_SYNC_LEDGER*.md` | One row per upstream commit plus per-repo header settings. The only memory that survives restarts and IDE switches. |
| `UPSTREAM_DIVERGENCE_MAP*.md` | How upstream concepts translate to this repo, hard "never" rules, local-only features. |
| `.agents/protocols/fork-maintenance/scripts/check_upstream_sync.py` | Read-only verifier. Run it from anywhere inside the repo. |
| `templates/LEDGER.template.md`, `templates/DIVERGENCE_MAP.template.md` | Starting copies for a new repo (in this skill's folder). |

Follow the repo's own agent rules for announcements, approval-before-change, file tools, chunked reading (400-line chunks), and task trackers.

## Phase 0: Onboard a repo (only if it has no ledger or map yet)

1. Copy both templates into the repo's docs folder as `UPSTREAM_SYNC_LEDGER.md` and `UPSTREAM_DIVERGENCE_MAP.md` (add a project suffix only if the repo tracks more than one upstream).
2. Find the fork point: `git merge-base <local-branch> <upstream-ref>` (or ask the user for the last upstream SHA they synced). Put it in `Last synced upstream SHA`.
3. Discover divergence with evidence, cheaply: `git diff --stat --find-renames <fork-point> HEAD` grouped by top-level folder; compare framework, language, build system, data stores, auth, directory layout. For each difference write one translation-table row citing real paths on both sides and tag it `[VERIFIED]`.
4. Ask the user for the hard "never" list and the local-only features; write sections 3 and 4. For each security control, local-only feature and "never" rule that a text needle can pin down, add a `has:<path>::<needle>` or `absent:<needle>` line to section 6; the checker enforces those on every run.
5. Fill the ledger header (test command, source extensions, structural files, docs names).
6. **Stop for the user's approval** of the map and header. Nothing else starts before that.

## Outcomes (exactly one per commit)

| Outcome | Meaning | Proof the checker demands |
|---|---|---|
| `PORT` | Same change, adapted lightly. | Real local commit containing the listed files. |
| `REIMPLEMENT` | Idea applies, code rewritten for the local architecture. | Same. |
| `LEARNING` | Code does not fit but the lesson (bug class, edge case, quirk) is applied our own way. | Same, files where the lesson was applied. |
| `ALREADY_PRESENT` | The fork already has it. | `has:<local path>::<needle from the upstream diff>` true today. |
| `NOT_APPLICABLE` | The feature does not exist locally and the lesson does not transfer. "Different framework" is never enough: translate it. | `absent:<needle from the upstream diff>` found nowhere in local code. |
| `NEEDS_DECISION` | Conflict with a local invariant, a product choice, or you are blocked. | None; cannot be DONE. |

## Phase 1: Triage (cheap, whole batch, no code changes)

1. Read the ledger header. `git fetch upstream` (or use `Upstream repo path`). List the range: `git rev-list --reverse <last-synced>..<upstream-ref>`.
2. For each commit run only `git show --stat --format="%h%n%s%n%b" <sha>`. Read a full diff only when the stat cannot tell you the purpose.
3. Add one row per commit, status `PLANNED`: purpose in plain words (the problem solved), proposed outcome, expected local files via the map. Every `NOT_APPLICABLE` and `ALREADY_PRESENT` proposal needs its evidence now. Flag in Notes every commit whose diff deletes or loosens something (the ratchet).
4. Note dependency chains ("needs abc1234 first"); execute in dependency order, else oldest first.
5. Run `python .agents/protocols/fork-maintenance/scripts/check_upstream_sync.py --mode plan --upstream-ref <ref>` and fix every failure.
6. Show counts per outcome, the riskiest items (ratchet flags first) and the `NEEDS_DECISION` list, then **stop for approval**.

## Phase 2: Execute, one commit at a time

Use a fresh session or sub-agent per commit if the tool allows; load only this skill, the overlay, the map and that commit.

1. **Understand.** Read the full diff in chunks. Write the intent in two lines: the problem and the behavior change. Ignore how upstream wrote it.
2. **Locate.** Find the local counterpart of every touched file via the map and `git grep`. If none exists, that search becomes your `absent:` evidence.
3. **Check existing coverage.** The fix may already exist in a different shape.
4. **Translate.**
   - *Port* (we did not diverge on that file): `git apply --3way` only after confirming the file's structure is unchanged.
   - *Merge* (both sides changed the file): take the intent patch (`<sha>^..<sha>`) and apply that intent to the local version by hand. Never overwrite local lines with upstream lines.
   - *Reimplement*: write the equivalent using the map's translation table.
   - *Learning*: write the locally native fix or guard.
5. **Hard rules.** The ratchet, everything in the map's section 3, and the overlay skill. If a port would break one, stop and mark `NEEDS_DECISION`. Do not bump framework or toolchain majors as a side effect.
6. **Ratchet check.** Stage everything (`git add -A`, so moves show as renames), run the check from the Baseline section, and paste its output. Fix every unaccounted removal and every `ratchet:` finding from the checker before committing.
7. **Commit** with message `sync(upstream <short-sha>): <purpose>`. One upstream commit equals one local commit so anything can be reverted alone.
8. **Document (part of the work, not a follow-up).** Update the ledger row (outcome, `DONE`, real local commit SHA, files, evidence, docs). If you added, removed or restructured a module, endpoint, screen, table, dependency or contract, update the architecture doc. If you confirmed or found a mapping, update the map and remove its `[UNVERIFIED]` tag. If nothing needs documenting, write `none: <reason>`.
9. **Verify.** Run `python .agents/protocols/fork-maintenance/scripts/check_upstream_sync.py`. Fix everything it reports. Paste the PASS output in your receipt table.

## Phase 3: Close out

1. Commit everything. Run `python .agents/protocols/fork-maintenance/scripts/check_upstream_sync.py --mode run-tests` and paste its output.
2. Run `python .agents/protocols/fork-maintenance/scripts/check_upstream_sync.py --mode done --upstream-ref <ref>`. Only after it passes, set `Last synced upstream SHA` to the final commit.
3. Batch-level ratchet: list every `kept local:` item and every human-approved removal, and confirm each local-only feature and security control named in the map (sections 3 and 4) still exists. Section 6 needles cover this through the checker; add a needle for any that has none.
4. Tell the user to run `--mode audit --sample 5`, or hand its output to a different model, for an independent spot-check. Report counts per outcome and list the `LEARNING` items.

## Anti-bias rules

- Every commit gets its own row and proof, including ones that look irrelevant (CI, docs, other-framework, UI).
- Never reject because "we removed that" without opening the local equivalent.
- Never accept because "upstream did it" without checking the hard rules.
- If unsure, choose `NEEDS_DECISION` and ask. A wrong silent guess costs more than a question.

## What the checker verifies

- Every upstream commit in range has a row; none is PENDING at plan/done.
- Evidence needles exist in the upstream diff, and `has:`/`absent:` claims are true in local code right now.
- DONE rows name a real local commit that references the upstream SHA and contains the listed files; docs entry present.
- Committed DONE rows were not edited or deleted; the checker and the skills were not modified.
- Source changed but the ledger did not; structural changes without a docs update; CRLF line endings (unless disabled).
- Added stubs, skips, `xfail`/`@Ignore`, `assert True`, or fewer assertions than before in test files.
- At close-out: a checker-made test receipt tied to the current commit, unmodified, with at least one passing test and no failures.

- The ratchet on the uncommitted change: a deleted source file; auth, owner-scoping, CSRF or rate-limit, encryption or TLS, secret, validation, audit, safety-switch, route, CLI or Android-component lines removed without as many added in the same file; an insecure setting added; a dependency or setting version lowered or removed.
- Every `has:` and `absent:` needle in the map's ratchet section still holds, and no needle was deleted from the map.

The ratchet checks are heuristics. The line-by-line accounting of removed lines is not machine-checked; its proof is the receipt row and the ratchet check output, reviewed by the human or by the audit model.
