---
name: review-governance
description: Rules for independent review and what may not ship. Merged into code-review-and-quality.
---

# Review governance

## Independent review

The author of a change never grades it. For any non-trivial feature, architectural shift or critical fix, give the diff and the requirements to a reviewer with a fresh context, with the job of breaking it: find edge cases, exercise the real routes rather than mocked ones, and check that errors fail closed (refuse) rather than open (allow). If no fresh reviewer is available, say the change was not independently reviewed.

## No stand-ins in production code

Production modules contain real implementations: no dummy wrapper classes, no mocks patched in to get past an error, no unfinished stubs (`pass`, `...`, "TODO: implement"). Fix a build or runtime error by wiring up the existing code, not by wrapping it.

## Destructive actions default to a dry run

Any path that spends money, sends messages, deletes data or changes live systems starts in dry-run mode, and reaches the outside world through one checked point, never directly from model output.

## Long reports go to a file

Write a large review matrix or multi-file finding list to `temp/<task>_review.md` in the project and summarise it in the chat.
