---
name: surgical-doc-editing
description: "Skill enforcing non-destructive, surgical line-by-line documentation maintenance using chunked targeted-edit tool calls (such as replace_file_content / multi_replace_file_content in Antigravity, or the equivalent edit tool in Copilot or Claude). Strictly prohibits monolithic whole-file rewrites and preserves technical details across README.md, docs/, Tasks.md and service-level READMEs. Use whenever editing or updating project documentation files."
---

# ✂️ Surgical Documentation Maintenance Skill (`surgical-doc-editing`)

This skill governs all documentation updates across `README.md`, `docs/`, `Tasks.md`, and service-level READMEs.

---

## 🚫 1. Absolute Prohibition of Monolithic File Rewrites

When updating any existing Markdown file (`.md`) in this repository:

1. **A WHOLE-FILE OVERWRITE IS STRICTLY FORBIDDEN** (for example `write_to_file` with `Overwrite: true` in Antigravity, or a create-file or full-replace call on a path that already exists in Copilot or Claude): An agent MUST NEVER attempt to replace an entire existing documentation file with a newly generated string. Monolithic rewrites cause catastrophic context loss, file truncation, and accidental removal of historical operational facts.
2. **SURGICAL EDIT TOOLS MANDATORY:** All documentation changes MUST use the IDE's native targeted-edit tools: `replace_file_content` (for contiguous line edits) or `multi_replace_file_content` (for non-contiguous edits) in Antigravity/Gemini IDE, or that IDE's equivalent targeted-edit tool elsewhere (for example Visual Studio Copilot). The rule is surgical edits and never a whole-file overwrite; do not stall because a tool name differs.

---

## ✂️ 2. Targeted Section-by-Section Chunking Protocol

When updating large technical documents (`docs/architecture.md`, `README.md`):

1. **Small Edit Chunks:** Target specific blocks of 10–50 lines per replacement call.
2. **Context Matching:** Match exact surrounding lines, table headers, or section dividers to ensure clean drop-in replacements.
3. **Sequential Execution:** Apply edits section-by-section. Evaluate each chunk's success before proceeding to the next section.
4. **Read Before You Edit:** Before editing any large document, first read it using the [`chunked-file-reading`](../chunked-file-reading/PROTOCOL.md) skill's bounded-chunk protocol rather than a single large/whole-file read — this applies whether the read is done directly or delegated to a sub-agent.

---

## 🗂️ 2a. Resumable Edit Tracking for Multi-Chunk Rewrites

For any documentation task that requires many sequential edit calls (large restructures, multi-section rewrites, repo-wide convention passes), maintain a resumable artifact at `temp/<task-name>-edits.md`, mirroring the [`chunked-file-reading`](../chunked-file-reading/PROTOCOL.md) artifact style:

```markdown
# Task: <short task name>
Status: IN_PROGRESS

## Sections & Edit Progress
- [ ] README.md §Part 0 (Ownership)     edited: no
- [ ] docs/architecture.md §1 (Layout) edited: no

## Next Edit To Apply
File: README.md
Section: §Part 0
```

- Update this artifact immediately after each successful edit call — tick the section, note what changed — before moving to the next edit.
- On crash/resume, re-open the artifact and resume at **Next Edit To Apply**; do not re-verify or redo already-ticked sections.
- Set `Status: DONE` only once every section is ticked, then perform the final self-review (§6 below).

---

## 🛡️ 3. Preservation of Technical Facts & Context

1. **DO NOT REMOVE OPERATIONAL DETAILS:** Never delete historical troubleshooting logs, port assignment matrices, firewall gap analysis, SSH keepalive notes, or IP tables unless explicitly verified as deprecated.
2. **OUTDATED INFO REMOVAL:** When removing outdated or incorrect details, replace ONLY the specific obsolete values or sentences without deleting surrounding context.
3. **TABLE EDITS:** Update only the specific row or cell in markdown tables; do not re-create entire tables from scratch unless structural columns change.

---

## 🗺️ 4. Single-Source-of-Truth Document Hierarchy

Always respect document boundaries:

| Document | Primary Ownership & Scope | What NOT to put here |
|---|---|---|
| `README.md` | High-level architecture, ownership, domain mappings, link to the agent rules. | **Do NOT** put detailed app deployment steps, shell scripts, or container commands here. |
| `docs/<network>.md` | Technical reference for the network and security layer (DNS, TLS, VPN, firewall, certificates). | App-layer databases or application deployment steps. |
| `docs/<applications>.md` | Technical reference for applications (databases, dashboards, automation, backup scripts). | High-level server ownership tables (owned by `README.md`). |
| `<services>/<service>/README.md` | Dedicated documentation for specific systemd/docker services (WHAT/WHY, target nodes, CLI flags, unit files). | Global multi-cloud architecture overviews. |
| `Tasks.md` | Permanent visual status tracker (no changelogs); approved tasks are locked (`task-tracking`). | Plain text walls or unformatted checklists (`AGENTS.md` documentation rules). |

---

## 🔗 5. Relationship to `chunked-file-reading`

This skill governs chunked **writing/editing** of documentation. Its sibling skill, [`chunked-file-reading`](../chunked-file-reading/PROTOCOL.md), governs chunked **reading/analysis**. Use them together:

1. Use `chunked-file-reading` to read/analyze a large document (and record findings in its `temp/<task-name>-notes.md` artifact) *before* editing it.
2. Once findings are recorded and edits are actually needed, apply this skill's small (10–50 line) surgical edit protocol — never perform a monolithic rewrite just because a large chunked read preceded it.
3. For tasks that both read and rewrite a document, a reading-progress checklist (`chunked-file-reading`) and an edits-applied checklist (§2a above) can share the same `temp/<task-name>-*.md` artifact naming convention so both phases independently survive a crash.
