---
name: writing-plans
description: "Write an implementation plan: break a spec or requirements into ordered, small, verifiable tasks or chunks with acceptance criteria before any code is written. Use when asked to plan the work, for a task list or a step by step breakdown, to split a feature or turn a PRD into an ordered task list, when a task feels too big to start, or to estimate scope and find parallel work."
---

# Writing Plans

Write the plan for a good engineer who knows neither this codebase nor the spec. They write clean code once they know the exact interface and the exact test. What they cannot know is what **you decided**: which files, which names and signatures, which values from the spec, which test proves each task. A plan is the set of those decisions, nothing less and nothing more.

**Not needed** for a change to one file with an obvious scope. **Tickets wanted?** `to-tickets` makes them straight from the spec or the conversation; do not write a plan first.

**While you plan, write no code.** Read only, except for the plan file.

## Step 1: Read

1. The spec, completely. Without one: agree the requirements first (`brainstorming` while the design is open, `spec-driven-development` when it is known). A small, clear request can be its own spec: quote it in the plan.
2. The code the work touches: patterns, helpers, neighbouring tests, the commands for tests and build, the project's rules (`AGENTS.md`, `CONTRIBUTING.md`).
3. **Several independent subsystems in one spec?** Suggest one plan for each. Every plan ends in working, tested software.

## Step 2: Lay out the files

List the files to create or change and what each is responsible for. This fixes the design, so do it before the tasks. One clear responsibility per file; what changes together lives together; split by responsibility, not by layer. Follow the patterns that are there. Restructure an existing file only when the work needs it.

## Step 3: Cut the tasks

**Slice vertically.** Each task delivers one narrow, complete path that can be shown and tested.

```
WRONG   1 whole database schema   2 all endpoints   3 all pages   4 connect everything
RIGHT   1 a user can register (schema + API + form)   2 a user can log in   3 a user can create a task
```

**Size.** A task is the smallest piece that has its own test cycle and that a reviewer could reject while accepting its neighbour. One or two files is small, three to five is normal. Split a task when it touches more than about five files or two independent subsystems, needs more than three acceptance criteria, or has "and" in its title. Set-up, configuration and documentation belong to the task that needs them.

**Order.** What others build on comes first, risky things early, and the system works after every task. Preparatory refactoring gets a task before the feature: make the change easy, then make the easy change.

**A wide mechanical change** (rename a column, retype a shared symbol) cannot be sliced this way. Expand, migrate, contract: add the new form beside the old, move the callers over in batches that each stay green, remove the old form last.

**Parallel work.** Mark tasks that share no files, state or interface. Migrations, shared state and chains stay in sequence. Two tasks that share a contract: a task that fixes the contract comes first.

## Step 4: Write the plan

**Where:** the place the project or the user names. Otherwise `tasks/plan.md`. If that file already holds a different plan, leave it alone, finished or not, and use `tasks/plan-<feature>.md`. Changing a plan that is being carried out: edit it in place, and touch no finished task without asking.

**One task list.** The plan is the task list, and the executors keep progress in their own ledger. Do not write a second list. If the project or the user names an issue tracker, that is the list: one item for each task, with its acceptance criteria and its blockers, and the plan keeps an ordered index of them. Never close or delete items of another plan.

````markdown
# <Feature> Implementation Plan

> **For agentic workers:** carry this plan out with `subagent-driven-development` or `executing-plans`, task by task.

**Goal:** <one sentence>

**Architecture:** <two or three sentences, with the decisions that matter and why>

**Tech stack:** <key libraries and versions>

Source spec: <path or link; or "the request, quoted below">
Source spec revision: <immutable tracker revision, or quote its approved requirements below if it has no revision>

## Global Constraints

<Requirements that bind every task, one line each, with the exact values from the spec: versions, limits, names, texts, platforms. Also the project's test policy and whether commits are allowed.>

## Review Focus

<Up to five inputs or failures that the spec implies, that no task tests yet, and that would hurt a real user. One line each: the condition and what a reasonable person expects. Then add a test for each to the task that owns the code. The lines stay here afterwards: the final reviewer checks every one.>

## Risks and open questions

<only real ones, each with what you would do>

---

### Task 1: <what works afterwards>

**Files:** create `src/a.py`, change `src/b.py`, test `tests/test_a.py`

**Depends on:** none

**Interfaces**
- Uses: <exact signatures from earlier tasks>
- Provides: <exact names, parameters and return types that later tasks use. An implementer sees only their own task, so this is how they learn them>

**Acceptance**
- <observable, testable condition>

- [ ] **Step 1: Write the failing test**

```python
def test_rejects_empty_title():
    assert create_task("").error == "Title is required"
```

- [ ] **Step 2: Run it and watch it fail**

Run: `pytest tests/test_a.py::test_rejects_empty_title -v`
Expected: FAIL because the behaviour is missing, not because of a typo or a broken test

- [ ] **Step 3: Implement `create_task(title: str) -> Result` in `src/a.py`**

- [ ] **Step 4: Run it and watch it pass**

Run: `pytest tests/test_a.py -v`
Expected: PASS

- [ ] **Step 5: Commit** (where commits are allowed)

```bash
git add tests/test_a.py src/a.py
git commit -m "Reject tasks without a title"
```
````

Keep the heading form `### Task N: …`, with the English word "Task", also in a plan written in another language: the executors' scripts look for it. After every two or three tasks, or at the end of a phase, add a **checkpoint**: the commands that show that the parts work together. It is a check and not a stop, unless the user asked to look at checkpoints.

### What a step contains

A step is ready when the implementer can write exactly one reasonable thing from it.

| Step | Contains | Does not contain |
|---|---|---|
| Test | Its name and its assertions as code, with the exact values | "Write tests for the above" |
| Code | The signature, the file, the fixed values. One line on the approach where there is a choice | The body, unless it is an algorithm that signature and tests leave open |
| Check | The command and the output that means success | "Verify that it works" |
| Reference to another task | The name from its Interfaces block | A copy of its code |

"TBD", "handle edge cases" and "add validation" decide nothing. A plan that is longer than the code it describes has written the code instead.

## Step 5: Check it against the spec

Read the spec once more, then the plan. Fix what you find; no second round is needed.

- [ ] Every requirement of the spec has a task. Name any that has none
- [ ] Every task has acceptance criteria, a check and its dependencies, and none is oversized
- [ ] Names and signatures are the same in every task that uses them
- [ ] Every line of Review Focus has a test in a task. An empty section means you looked and found nothing
- [ ] No step leaves a decision open, and none writes out what the signature and tests already determine
- [ ] No other plan was overwritten

## Step 6: Hand it over

Link the plan, say in two or three sentences what it does and in what order, and **stop until the user approves it.** If they have not chosen how it is carried out, ask that in the same message and recommend one, with a reason from this plan:

- **With subagents** (`subagent-driven-development`): a fresh agent builds each task, another reviews it, and one review of the whole follows. The most thorough; costs a fresh context for each task and review.
- **In this session** (`executing-plans`): I build every task myself, and one fresh reviewer checks the whole at the end. Cheaper and faster.

Choose the first when tasks are many or a mistake would be expensive, the second when they are few or closely tied together. The user's yes covers this plan. A changed plan needs a new one.

## Excuses

| Excuse | Reality |
|---|---|
| "I'll figure it out as I go" | That is how rework begins. Ten minutes here save hours |
| "The tasks are obvious" | Writing them down shows the hidden dependency and the forgotten case |
| "I can keep it in my head" | Your context ends. The file does not |
| "The old plan is stale, I'll replace it" | It may be half done in another session. Use another file name |
| "I'll add the details during implementation" | Then the implementer decides, without the spec in front of them |
