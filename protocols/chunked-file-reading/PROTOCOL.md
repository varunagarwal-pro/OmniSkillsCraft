---
name: chunked-file-reading
description: "Mandatory protocol for reading and analyzing large files, multi-file documentation sets, or any multi-part investigation — including work delegated to parallel threads/sub-agents. Reads content in bounded chunks of up to 400 lines (never whole large files or many large files in one shot) and persists all discoveries incrementally to a resumable temp/ artifact instead of holding them only in conversation memory, preventing agent crashes and enabling exact-resume after a crash with zero impact on analysis quality. Use whenever reading or analyzing a file over 1,000 lines, a multi-file documentation set, or work delegated to parallel sub-agents, and when resuming an investigation after an agent crash."
---

# 📖 File Chunked Reader Skill (`chunked-file-reading`)

## 🚨 Why This Skill Exists

**Observed failure mode:** the agent repeatedly crashed when it tried to read large files (e.g. `README.md` or `docs/architecture.md` — each 40–130+ KB) in a single pass, or when it spawned multiple parallel sub-agents/threads that each independently attempted large/whole-file reads with no monitoring or checkpointing. When any one thread crashed, all in-flight discoveries were lost because nothing had been persisted outside conversation/context memory.

This skill fixes the *mechanics* of reading, not the *substance* of analysis. It must never cause content to be skipped, prematurely summarized, or truncated.

---

## 🎯 When This Skill Applies

Only for a file over 1,000 lines, a multi-file documentation set, or reading work given to parallel sub-agents. Any file of 1,000 lines or fewer is read with standard reads of up to 400 lines per call, with no chunk plan and no notes artifact (`AGENTS.md`, "Reading files").

---

## 🎯 Core Rules

1. **Never read a whole large file in one call.** Read in bounded ranges of up to 400 lines per call (the standard read size set in `AGENTS.md`, "Reading files"); a file that fits in one chunk is read in one call. If a returned range is truncated or does not end at the requested line, re-read it in smaller pieces. Never issue a single unbounded read.
2. **One chunk at a time, strictly sequential.** Read chunk *N* → extract/record findings → update the artifact (below) → only then request chunk *N+1*. Never issue a "read the whole file" or "read many large files in parallel" call.
3. **Applies identically inside every spawned thread/sub-agent.** Any sub-agent (via the `task` tool or otherwise) given a reading/investigation job must independently follow the same one-chunk-at-a-time + artifact-persistence rules — it is not exempt just because it runs in its own context. Do not spawn sub-agents to do unbounded/unmonitored parallel large reads.
4. **Persist before advancing.** After every chunk, write findings to the resumable artifact (below) before starting the next chunk. Never keep the only copy of a discovery in chat/context memory.
5. **Outcome-neutrality guarantee.** Chunking and note-taking are a mechanical safeguard only. Total content coverage, depth of analysis, and final conclusions must be identical to what a non-chunked, crash-free read would have produced — never trade completeness for chunk-size convenience.
6. **One announcement per read operation.** The `AGENTS.md` "Announce" WHAT/WHY for a chunked read is posted ONCE before the first chunk, naming the file(s) and the chunk plan. It covers every chunk and every notes-artifact update inside that read, so do not repeat it per chunk. Any other tool call still gets its own announcement.

---

## 🗂️ The Resumable Discovery Artifact

Before starting any multi-chunk reading task, create `temp/<task-name>-notes.md` with this structure:

```markdown
# Task: <short task name>
Status: IN_PROGRESS

## Files & Progress
- [ ] path/to/FileA.md        lines read: 0-0   / <total lines>
- [ ] path/to/FileB.md        lines read: 0-0   / <total lines>

## Discoveries (append-only, most recent last)
- <file>:<line-range> — <finding, one line, precise>

## Next Chunk To Read
File: path/to/FileA.md
Start-line: 1
```

**After every chunk is processed:**
- Append new findings to the **Discoveries** section (never overwrite prior entries).
- Update the file's `lines read` range and tick its `[x]` box once fully read.
- Update **Next Chunk To Read** to point at the next unread range (or the next file).
- Save the artifact to disk immediately — do not batch multiple chunks' updates into one save.

---

## 🔁 Resume-After-Crash Procedure

If a session crashes or is interrupted mid-task:
1. Re-open `temp/<task-name>-notes.md`.
2. Resume exactly at **Next Chunk To Read** — do not re-read already-completed ranges, do not re-derive already-recorded discoveries.
3. Continue the same chunk → note → advance loop until every file is checked off.

---

## 🧵 Rules for Parallel Sub-Agents / Threads

- Each sub-agent handling part of a reading task gets its **own** artifact file (`temp/<task-name>-<subagent-name>-notes.md`) to avoid write conflicts.
- The parent/coordinating agent must not proceed to final synthesis until it has confirmed (by reading each sub-artifact's `Status` field) that every spawned sub-agent reports `DONE`.
- Do not fire off more parallel reading sub-agents than can be individually tracked/monitored — prefer a small, bounded number of sub-agents over an unmonitored fan-out.

---

## ✅ Final Consolidation Step

Once every file/checkbox in the artifact (and every sub-agent artifact, if any) is marked done:
1. Set `Status: DONE` in the artifact.
2. Read the **artifact(s)** — not the original large files again — to synthesize the final conclusion/analysis/summary for the user.
3. Only re-open an original source file if the artifact notes are ambiguous or a specific detail needs re-verification.

This keeps final synthesis fast and token-efficient while guaranteeing no discovery was lost to a crash along the way.

---

## 🔗 Relationship to `surgical-doc-editing`

This skill governs chunked **reading/analysis**. Its sibling skill, [`surgical-doc-editing`](../surgical-doc-editing/PROTOCOL.md), governs chunked **writing/editing** of documentation. Use them together, not in isolation:

1. Use this skill to read/analyze large or multi-file documentation sets *before* making any changes to them.
2. Once findings are recorded in the `temp/<task-name>-notes.md` artifact and edits are actually needed, switch to `surgical-doc-editing`'s small (10–50 line) surgical edit protocol — never perform a monolithic rewrite just because a large chunked read preceded it.
3. For large restructuring tasks that both read and rewrite a document, the same `temp/<task-name>-notes.md` artifact can carry a reading-progress checklist (this skill) alongside an edits-applied checklist (`surgical-doc-editing`), so both phases of the task independently survive a crash.
