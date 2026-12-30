---
name: task-tracking
description: "Maintains <project>/Tasks.md as the permanent, committed status ledger of every project. Enforces the unified glyph and badge format, 6-column task tables, requirement traceability, and the Approved Task Lock: agents may never alter an approved task or append changelogs to Tasks.md, and need the user's explicit written approval of a change request before any change. Use whenever starting a plan, updating task progress, or when a task cannot be done as written."
---

# 📊 Enterprise Task Ledger Manager (`task-tracking`)

This skill enforces `AGENTS.md`, "Task lock" and "Documents", for maintaining `<project>/Tasks.md` as the authoritative visual status dashboard of every project. Chat is ephemeral; `Tasks.md` is not. It is a real, committed file (never scratch, never under `temp/`) that shows at a glance what is done, pending or blocked, and it survives any single chat session.

> [!NOTE]
> `evidence_gate.py` is in the `scripts` folder beside this file. From the project root: `python .agents/protocols/task-tracking/scripts/evidence_gate.py`.

## 🔒 1. Approved Task Lock (read this first)

Agents drift: they quietly reword a task to fit what they did, then claim they followed the approved plan. This section makes that impossible.

1. **What is locked.** Everything already in `Tasks.md` is an approved task and is LOCKED, except tasks inside a section marked `📝 Proposed: awaiting user approval`. When the user answers `GO`, `Proceed` or `Approved` to a proposed plan, replace that marker with `📝 Approved by user on <YYYY-MM-DD> (GO). Tasks below are locked.` That marker change is the only edit allowed on that line.
2. **Allowed without asking** (each edit still gets its WHAT/WHY first):
   - Flip `⬜` to `🔄` in `Code Changes` or `Verified` for whichever activity and task is actively being worked on.
   - Flip `🔄` (or `⬜`) to `✅` in `Code Changes` once the code changes for that task are complete.
   - Flip `🔄` (or `⬜`) to `✅` in `Verified` **only** after `Code Changes` is `✅`, the task is verified AS WRITTEN, and you show the proof: a passing `evidence_gate.py` receipt plus the unedited `report` output for that task (`AGENTS.md`, "Evidence"). This proof is produced in the verification batch at the end of the task's phase (`AGENTS.md`, "Phases"), not after each task. Output typed or pasted from memory is never evidence.
   - Flip `ID / Status` directly from `⬜` to `✅` (never `🔄`) **only** after both `Code Changes` and `Verified` are `✅`.
   - Add a `📝` note that records a fact (a blocker, a dependency, evidence) without reinterpreting scope.
   - Update a status badge so it matches reality.
3. **Never allowed without the user's written approval:** reword, split, merge, reorder, descope, delete, retire, mark "not applicable" or "superseded", add a task to an approved section, change what counts as done, flip `✅` back to `⬜` or `🔄` in any column, or **append a changelog / dated completion log to `Tasks.md`**. Doing a different thing and ticking the box is a violation, not a completion. New work you discover is proposed as a NEW section marked `📝 Proposed`, never added to an approved section.
4. **Change Request Protocol.** When reality shifts (the task is blocked, rests on a wrong assumption, or is superseded):
   1. STOP work on that task. Do not work around it.
   2. Post a change request in chat with: the exact current task line, the exact proposed replacement (or removal), the evidence for why, and the effect on other tasks.
   3. WAIT for the user's explicit written approval of that specific change (for example: "Approved: change task 3 as proposed"). Silence, "ok", "looks fine" or an earlier approval do not count.
   4. Apply EXACTLY the approved text with a surgical edit, and record it as a `📝` note under the section with the old text, the new text, and the date. Superseded items are marked, never silently removed; removal happens only when the user directs it.
5. **Completion reports.** Never claim you followed the approved tasks unless every task has `ID / Status`, `Code Changes`, and `Verified` at `✅` with evidence or has a user-approved change on record. "Partial", "deferred" and "done differently" are reported as deviations. List every `Tasks.md` line you changed.

## 📌 2. Format, Glyphs & Badges

Edit with `surgical-doc-editing` (small targeted edits, never overwrite the whole file). A new `Tasks.md` follows this skeleton, which extends `markdown-house-style`:

```markdown
### 📋 `<Project>` — Status Tracker

![Project](https://img.shields.io/badge/project-name-blue) ![Status](https://img.shields.io/badge/status-in%20progress-yellow) ![Version](https://img.shields.io/badge/version-1.0.0-lightgrey)

> [!NOTE]
> One line of context for the current phase, if useful.

**Legend:** ✅ done | 🔄 in progress | ⬜ pending | 🚫 blocked | 📝 note

#### 🔧 1. `<Section Title>` ![In Progress](https://img.shields.io/badge/-in%20progress-yellow)

📝 Approved by user on 2026-11-03 (GO). Tasks below are locked.

| ID / Status | Task and Acceptance Criteria | Dependencies | Focused Verification | Code Changes | Verified |
|---|---|---|---|---|---|
| 1.1 ✅ | A task whose code changes and verification are complete | — | `pytest tests/test_a.py` | ✅ | ✅ |
| 1.2 ⬜ | A task whose code changes are done and verification is in progress | 1.1 | `pytest tests/test_b.py` | ✅ | 🔄 |
| 1.3 ⬜ | A task currently being coded | 1.1 | `pytest tests/test_c.py` | 🔄 | ⬜ |
| 1.4 ⬜ | A task that is still outstanding | — | `pytest tests/test_d.py` | ⬜ | ⬜ |

- 📝 Note: a caveat, dependency or clarification that is not itself a task
```

1. **Six-column task table:** Every `Tasks.md` task row uses these exact 6 columns:
   `ID / Status | Task and Acceptance Criteria | Dependencies | Focused Verification | Code Changes | Verified`
   - `ID / Status`, `Code Changes`, and `Verified` all start at `⬜` by default.
   - When working on code changes for a task, set `Code Changes` to `🔄`; when code changes are done, mark `Code Changes` as `✅`.
   - When verifying a task, set `Verified` to `🔄`; when verification passes (with `Code Changes` = `✅` and an `evidence_gate.py` receipt + `[OK]` report), mark `Verified` as `✅`.
   - `ID / Status` stays `⬜` while work or verification is in progress and changes **directly from `⬜` to `✅`** only after **both** `Code Changes` and `Verified` are `✅`.
2. **Glyphs:** `✅ done`, `🔄 in progress` (`Code Changes` / `Verified` only), `⬜ pending`, `🚫 blocked`, `📝 note`. No checkboxes.
3. **Section badge states:** `done` (`brightgreen`), `mostly done` (`yellowgreen`), `in progress` (`yellow`), `pending` (`red`), `hold` (`lightgrey`). URL form: `https://img.shields.io/badge/-in%20progress-yellow`.
4. **Existing files:** keep the badge and table style an existing `Tasks.md` already uses unless migrating with approval; every new `Tasks.md` and new section uses the 6-column table above.
5. **Optional context line** under a section header (for example "Consolidates plan-X and plan-Y") uses a `> [!NOTE]` callout.

## 📝 3. Plans, Traceability & No Changelogs

1. **Plans reach `Tasks.md` as proposals.** Drafts live in `<project>/temp/<task_name>_plan.md`. When a plan is presented for review, add its tasks to `Tasks.md` under a `📝 Proposed: awaiting user approval` marker. Proposed tasks may be edited freely until the user approves them.
2. **No changelogs in `Tasks.md`.** Never append a changelog, dated completion log, or narrative history section to `Tasks.md`. Task progress lives strictly in the 6-column table (`Code Changes`, `Verified`, `ID / Status`).
3. **Zero history destruction.** Prior approved sections are never deleted or truncated.
4. **100% requirement traceability (`AGENTS.md`, "Task lock").** Every requirement in `<project>/temp/<task_name>_plan.md` maps to a line item in `Tasks.md`, so nothing is silently omitted.

## 🔍 4. Verification Check

After updating `Tasks.md`, verify that:
- [ ] Every edited line is on the allowed list in section 1, or matches an approved change request.
- [ ] Every `Verified` `✅` item has `Code Changes` = `✅`, was verified against the task as written, and has an `[OK]` line from `evidence_gate.py report` (`AGENTS.md`, "Evidence").
- [ ] All modified lines use clean UTF-8 without mojibake (`text-encoding-repair`).
- [ ] No live credentials, tokens or internal keys appear in task descriptions.
