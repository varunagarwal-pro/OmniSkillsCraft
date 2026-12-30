# Upstream Sync Ledger (<LOCAL PROJECT> <- <UPSTREAM PROJECT>)

Last synced upstream SHA: `UNSET`
Upstream repo path: `UNSET`
Test command: `UNSET`
Test count pattern: `UNSET`
Source extensions: `.py`
Structural files: `UNSET`
Docs to update: `ARCHITECTURE.md, UPSTREAM_DIVERGENCE_MAP.md`
Enforce LF: `yes`

Header notes (set by the human once):
- Upstream repo path: a local clone of the upstream project; needed only if `upstream` is not a git remote of this repo.
- Test command: the project's real test command (for example `pytest -q` or `./gradlew test`). The checker runs it; agents never report test results themselves.
- Test count pattern: only for runners that do not print "N passed". A regex whose group 1 is the number of tests run (Gradle example: `(\d+) tests completed`).
- Source extensions: file types of the project's code (Kotlin/Android example: `.kt, .java, .xml, .gradle`). Adding or removing such a file requires a docs update.
- Structural files: files whose edits always require a docs update (app entry point, manifest, dependency injection root, router registry). Comma-separated paths.
- Docs to update: documentation file names that satisfy the docs rule.
- Enforce LF: set `no` only if the repo legitimately uses CRLF.

Allowed Outcome: `PORT`, `REIMPLEMENT`, `LEARNING`, `ALREADY_PRESENT`, `NOT_APPLICABLE`, `NEEDS_DECISION` (use `-` while Status is PENDING)
Allowed Status: `PENDING`, `PLANNED`, `DONE`

Row rules:
- One row per upstream commit, oldest first. Never use the pipe character inside a cell. Separate files with commas.
- Local commit: the real commit SHA in this repo whose message contains the upstream short SHA (`-` for ALREADY_PRESENT and NOT_APPLICABLE).
- Evidence is machine-checked. Separate checks with semicolons. Needles are 6+ characters, copied from the upstream diff, with no pipes or semicolons.
  - `has:<local path>::<needle>` means the file contains the needle (required for ALREADY_PRESENT).
  - `absent:<needle>` means no local code contains the needle (required for NOT_APPLICABLE).
- Docs column: a doc path that was updated, or `none: <real reason>`.
- A committed DONE row is frozen. Only the human may change it.

| # | Upstream SHA | Purpose (problem solved) | Outcome | Status | Local commit | Local files | Evidence / Notes | Docs updated |
|---|---|---|---|---|---|---|---|---|
