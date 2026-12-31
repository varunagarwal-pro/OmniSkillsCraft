---
name: handoff
description: "Save the state of the current session in a handoff document, so that another agent or a new session can continue the work. Use when stopping, switching sessions or running out of context, or when the work moves to another app, folder or person."
argument-hint: "What will the next session be used for?"
---

# Handoff

Write a document from which somebody who never saw this conversation can go on.

**Do you need one?** Only when the work travels: to another app, another folder, another person, or a later session. For the next phase in the same session, going on or compacting loses less: `../using-agent-skills/references/phase-boundaries.md`.

## Write it

If the user said what the next session is for, write it for that. Open with the date and time of writing. Warn the reader to recheck the state that affects the next step. Use the headings that help the reader resume and omit unused sections.

```markdown
Written <date, time and time zone>. Recheck the relevant checkout and test state before acting.

# Handoff: <what the work is>

## Goal
<what is to be reached, and for whom>

## Where it stands
<done, half done, not begun. Branch, last commit, uncommitted files>

## Decisions, and why
<also what was ruled out, so that nobody tries it again>

## Next
<the first concrete step, then the others>

## Checks
<the exact commands, and what they showed the last time>

## Open
<questions, risks, and approvals that are still needed. Approvals that were given, word for word>

## Suggested skills
<which ones to load, and for what>
```

- **Point, do not copy.** Link the relevant section of the spec, plan, ticket, commit or diff. Keep only the detail needed to take the next action. Do not recite an existing spec's acceptance criteria or test matrix under Goal, Next or Checks.
- **Separate observations from prior reports.** If the reported branch or working edits are absent, name the mismatch, make recovery the first step, and give the exact command to run once the work is recovered. Mark the prior state and any unrun checks as UNVERIFIED.
- **No secrets and no personal data.** Write where a credential is kept, never what it is.

**Where:** the place the project or the user names. Otherwise `temp/` in the project, which Git must ignore, so that it is not committed. Say the full path, and give the user the line with which to start the next session.

## Start the next agent at once (Claude Code)

Only when the user asks for it. The document is written first, as above, then:

```bash
handoff_file="<file>"
brief=$(cat -- "$handoff_file") && [[ "$brief" =~ [^[:space:]] ]] &&
  claude --bg --name "<short name>" -- "$brief"
```

If the file cannot be read or has no non-whitespace content, report the failed handoff and stop. The new agent starts in the current folder and returns control at once. `claude agents` shows it. Stop editing its files or give it a separate worktree.
