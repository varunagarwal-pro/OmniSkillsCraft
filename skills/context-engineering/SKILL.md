---
name: context-engineering
description: "Set up what the agent reads and when. Use when starting a session or switching tasks, when output quality drops, when configuring rules files such as AGENTS.md or CLAUDE.md, or when a file or document set is too large to read at once."
---

# Context Engineering

## Choose one workflow

Respect the user's scope and project rules. Read relevant local instructions first if they determine the route. Open the complete file for the first match, then follow that workflow and the files it links. Resolve links and helper paths relative to the chosen workflow. Use project-local temp/ for scratch files and worktrees, including examples sent to helpers.

- For deciding how to checkpoint and restore a live session that is almost out of context. For recovering the active task after a session has lost the repository's conventions or user corrections. [Open the upstream guide](references/upstream-fallbacks/addy/context-engineering/GUIDE.md). For a written compaction plan, use the recorded occupancy and boundary to pick the next safe step, list the exact evidence to retain, and name what to reopen if compaction intervenes. Confirm enough headroom for each large read, and describe an unresolved code location by the question to verify until the files establish its path. Distinguish the reported checks from work performed in this session. When repairing startup context, name what dropped out of startup context and how the supplied evidence connects that loss to the observed behavior. In the handoff, distinguish the documented cause from a hypothesis. Put the active handoff's exact path and the order for loading relevant files and tests in the startup instructions. Keep that pointer conditional on resuming the task. Explain any loader or restart checks still pending.
- For other requests, open the [integrated workflow](WORKFLOW.md).
