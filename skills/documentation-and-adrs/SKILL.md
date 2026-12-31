---
name: documentation-and-adrs
description: "Write and maintain documentation (docs) and decision records. Use when recording why a choice was made (ADR, architecture decision), changing public APIs, shipping features, editing existing docs without rewriting whole files, making prose clearer, checking which docs are out of date, stale or no longer accurate, or stopping them from drifting away from the code."
---

# Documentation and ADRs

## Choose one workflow

Respect the user's scope and project rules. Read relevant local instructions first if they determine the route. Open the complete file for the first match, then follow that workflow and the files it links. Resolve links and helper paths relative to the chosen workflow. Use project-local temp/ for scratch files and worktrees, including examples sent to helpers.

- For a release changelog correction about behavior that can be verified in the code, including when related guidance on the same page disagrees. [Open the upstream guide](references/upstream-fallbacks/addy/documentation-and-adrs/GUIDE.md).
- For other requests, open the [integrated workflow](WORKFLOW.md).
