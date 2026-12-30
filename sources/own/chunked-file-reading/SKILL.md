---
name: chunked-file-reading
description: "Reads large files and long document sets in parts, with notes on disk that survive a crash. Merged into context-engineering."
---

# Reading Large Files in Parts

Reading a very large file at once can fill the context window, cut the text off or end the session. Reading in parts, with notes saved to disk, gives the same coverage without that risk.

## When to read in parts

Use this for a file of more than about 1,000 lines, a set of long documents, a set of shorter files whose findings must survive an interruption, or reading shared between helper agents. Read anything smaller in the normal way, without notes.

## How to read in parts

1. Read about 400 lines at a time, in order.
2. Check that the text returned ends where you asked. If it was cut off, read that range again in smaller pieces.
3. Write down what you found before reading the next part.
4. Cover the whole file. Reading in parts is never a reason to skip or guess at a section.

To find one fact, search for it instead of reading everything.

## The notes file

Create `temp/<task>-notes.md` before the first part, and save it after each one:

```markdown
# Task: <name>
Status: IN_PROGRESS

## Progress
- [ ] docs/architecture.md: lines read 1-400 of 2150

## Findings
- docs/architecture.md:120-135: the queue has no retry limit

## Next
docs/architecture.md from line 401
```

Give the file and line for each finding, so that it can be checked later. Write the final answer from the notes, and reopen the source only where a note is unclear.

## After an interruption

Open the notes and continue from **Next**. Do not read finished parts again.

## Sharing the reading between helpers

- Give each helper its own files and its own notes file.
- Give every helper these same rules. A new context does not make a large file smaller.
- Start only as many helpers as you can follow, and wait until every notes file says `Status: DONE` before writing the conclusion.
