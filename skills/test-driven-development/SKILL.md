---
name: test-driven-development
description: "Use when implementing any feature, logic or behaviour change, fixing any bug, adding or writing unit or integration tests, covering a function with tests, or proving that code works, even when tests are not mentioned, the code is pasted inline or the answer looks obvious. Test-driven development: the failing test first (red-green-refactor)."
---

# Test-Driven Development

## Choose one workflow

Respect the user's scope and project rules. Read relevant local instructions first if they determine the route. Open the complete file for the first match, then follow that workflow and the files it links. Resolve links and helper paths relative to the chosen workflow. Use project-local temp/ for scratch files and worktrees, including examples sent to helpers.

- For a test-first change to stateful behavior when an explicit directory-specific policy limits the test command, test scope, or verification evidence. If the project gives only its normal test command or asks only for a test-first bug fix, use the integrated workflow. [Open the upstream guide](references/upstream-fallbacks/addy/test-driven-development/GUIDE.md). Use the local command for both red and green. For a batch, test an accepted operation whose success depends on state created by an earlier operation in that same batch. Build the rejection setup from supported operations and pair the rejection with a nearby accepted case so the old unsupported-operation exception cannot satisfy the test. Assert the error details promised by the contract. For an invariant enforced after each operation, test an invalid intermediate state followed by an operation that would make the final state valid. Report the scoped command and whether the full suite ran.
- For other requests, open the [integrated workflow](WORKFLOW.md).
