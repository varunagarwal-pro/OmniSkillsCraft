---
name: task-tracking
description: "Keeps a committed Tasks.md that shows which approved tasks are pending, in progress, blocked or verified, and stops approved work from being quietly changed. Use when creating or updating the task list, marking a task as done, asking what is still open, starting work on an approved plan, resuming a project in a new session, or when a task cannot be done as it was written."
---

# Task Tracking

## Overview

Chat disappears; `Tasks.md` stays. It lets any person or agent see what was approved, what is finished and what is proven. Its most important rule: **once approved, the wording of a task changes only with the user's written agreement.**

## When to Use

- An approved plan has several tasks, or will take more than one session
- Updating or checking progress
- A task turns out to be blocked, wrong or unnecessary

**When NOT to use:**

- Writing the plan: use `writing-plans`
- Work tracked in an issue tracker: use `to-tickets`, and do not keep two lists
- Work that already has a list, such as `tasks/todo.md` from `/plan`, or the progress ledger of `executing-plans` or `subagent-driven-development`. Apply the rules below to that list, and do not start a second one
- A small job that will be finished in this session

## The Process

### Step 1: Propose the tasks

Add the tasks in a new section marked **Proposed: awaiting approval**. Every requirement in the plan needs a task, so nothing is lost. Use the [template](references/tasks-template.md), or the format the file already has.

Each task states its acceptance criteria, its dependencies and the exact check that will prove it.

### Step 2: Lock them on approval

When the user approves, replace the marker with **Approved by the user on YYYY-MM-DD**. From then on, the tasks in that section are locked.

### Step 3: Update only the status

| Without asking | Only with the user's written approval |
|---|---|
| Change a status to match reality | Reword, split, merge, reorder or remove a task |
| Add a factual note, such as a blocker or a result | Change the acceptance criteria |
| | Add a task to an approved section |
| | Mark a task "not applicable" or "replaced" |

Put newly discovered work in a new Proposed section.

### Step 4: Mark work as verified only with proof

"Code changed" and "Verified" are separate. Mark a task verified only when you ran the check named in the task, in this session, and saw it pass. The task is done when both are complete. Never write results from memory.

### Step 5: Ask when a task no longer fits

1. Stop work on that task.
2. Show the user the current text, the proposed text, the evidence for the change, and its effect on other tasks.
3. Wait for clear approval of that change. Silence or a general "ok" about something else is not approval.
4. Apply exactly what was approved, and add a note with the date and the old text.

### Step 6: Report honestly

List each task as done, partly done, blocked or not started. Work that was done differently from its description is a deviation. Say so, even if the result is better.

## Editing the File

- Change single lines. Do not rewrite the file.
- Keep finished sections.
- Do not add a changelog. Git records the history.
- Never write passwords, tokens or private addresses in it.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "I'll adjust the wording to match what I built" | That hides a deviation from the person who approved the plan. |
| "The code is written, so the task is done" | It is done when its check passes. |
| "This small extra task belongs here" | Propose it. The user decides the scope. |

## Red Flags

- The text of an approved task differs from the approved version
- A task marked verified without output from its check
- A task that disappeared
- A final report that claims everything is done while a row is not

## Verification

- [ ] `git diff` on the file shows only status changes, notes and approved edits
- [ ] Every verified task has check output from this session or a recorded result
- [ ] Every requirement in the plan has a task
- [ ] Deviations are listed in the report
