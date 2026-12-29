---
name: documentation-and-adrs
description: "Updates existing documents with small targeted edits that lose nothing. Merged into documentation-and-adrs."
---

# Editing Existing Documents

Replacing a whole document to change part of it quietly drops details that nobody asked to remove. Change only what needs to change.

## Edit, do not rewrite

- Use the agent's targeted edit tool. Do not overwrite an existing document with a newly generated version.
- A full rewrite needs the user's request or approval. Compare the old and new versions afterwards, and account for everything that was removed.

## Work section by section

1. Read the section before editing it.
2. Change about 10 to 50 lines at a time, using enough surrounding text to find the right place.
3. Confirm that each edit succeeded before starting the next.
4. In a table, change only the affected row or cell.
5. For a job with many edits, keep a checklist in `temp/<task>-edits.md`, so that it can continue after an interruption.

## Keep the facts

- Do not remove troubleshooting notes, port lists, limits or warnings unless you have confirmed that they are obsolete.
- When something is out of date, correct that sentence and leave the text around it.
- If two documents disagree, check the code or the system. Do not guess which one is right.
- Keep each fact in one place, and link to it from the others.

## Review the difference

Read `git diff` when you finish. Every removed line should be one you meant to remove. Check that links and headings still work, and that no secrets or private addresses were added.
