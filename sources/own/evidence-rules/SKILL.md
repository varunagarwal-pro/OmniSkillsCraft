---
name: evidence-rules
description: Rules for reporting only what a tool call showed. Merged into verification-before-completion.
---

# Evidence rules

## Facts come from tool calls

Every number, result, count, file path, test outcome or "it works" statement in a report, task ledger or reply comes from a tool call made in this session, or is labelled `UNVERIFIED` or `UNKNOWN`. Never estimate, round, recall from memory or fill in a value. If a tool returned nothing or failed, say exactly that.

## What a completion report contains

The command that was run, its output unedited except that every secret is replaced by `<REDACTED>`, and a list of everything still `UNVERIFIED`. A task that cannot be verified is reported as `UNVERIFIED`, never as done.
