# Upstream sync ledger: <local project> from <upstream project>

- Last synced upstream commit: `<sha>`
- Upstream branch: `<remote/branch>`
- Test command: `<command>`
- Documents to update with a change: `<paths>`

**Outcomes:** `PORT`, `REIMPLEMENT`, `LEARNING`, `ALREADY_PRESENT`, `NOT_APPLICABLE`, `NEEDS_DECISION`

**Status:** `PLANNED`, `DONE`

## Rules

- One row for each upstream commit, oldest first.
- `PORT`, `REIMPLEMENT` and `LEARNING` need a local commit whose message contains the upstream SHA.
- `ALREADY_PRESENT` needs `has: <path>: <text found there>`.
- `NOT_APPLICABLE` needs `absent: <text that a search did not find>`.
- `NEEDS_DECISION` cannot be `DONE`.
- Do not use the pipe character inside a cell.
- Do not edit a finished row. Add a correction below the table.

| # | Upstream SHA | Problem it solves | Outcome | Status | Local commit | Local files | Proof and notes | Documents updated |
|---|---|---|---|---|---|---|---|---|

## Corrections

