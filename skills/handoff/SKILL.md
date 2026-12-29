---
name: handoff
description: "Manual-only: use only when the user names this skill or clearly asks for exactly this job. Compact the current conversation into a handoff document for another agent to pick up."
argument-hint: "What will the next session be used for?"
---

Write a handoff document summarising the current conversation so a fresh agent can continue the work. Save to the temporary directory of the user's OS (`$TMPDIR`, else `/tmp`; `%TEMP%` on Windows) - not the current workspace.

Start the document with the date and time you wrote it, and tell the next agent that every claim was true then but may have moved on: check any state (branches, PRs, issues) before acting on it.

Include a "suggested skills" section in the document, naming which skills the next agent should call the Skill tool for.

Do not duplicate content already captured in other artifacts (specs, plans, ADRs, issues, commits, diffs). Reference them by path or URL instead.

Redact any sensitive information, such as API keys, passwords, or personally identifiable information.

If the user passed arguments, treat them as a description of what the next session will focus on and tailor the doc accordingly.

## How the merged parts fit together

- In Claude Code you may instead launch the next agent in the background: `references/merged/matt-claude-handoff/GUIDE.md` (beta upstream).

## Full source guides

Read one when the text above points you to it or you need its detail.

- [Matt Pocock: claude-handoff](references/merged/matt-claude-handoff/GUIDE.md)
