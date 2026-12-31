---
name: spec-driven-development
description: "Write a spec before coding: requirements, acceptance criteria, scope and boundaries. Use when starting a new project, service, feature or significant change with no spec, when the requirements must be defined first or one large requirement must be decomposed into modules, drafting a PRD or requirements document, turning the current conversation into a spec, or when evolving a shipped spec."
---

# Spec-Driven Development

A spec says what is built, why, and how everybody will know that it is done, before any code exists. It is the source that the plan, the code and the review are measured against.

**Use it** for a new project, a feature, or any change that touches several files, holds an architectural decision or takes more than half an hour. A two-line spec is fine for a small thing. **Not** for a typo or a change whose request already says everything.

**The user wants help choosing a design** ("something like…", several ways to go)? Use `brainstorming`: its approved design **is** the spec, and you need no second document. When the user asks for a spec and gives a brief, write a proposed draft from what is known. Keep undecided behavior, options and questions visible for sign-off.

```
SPEC → approval → PLAN with tasks → approval → BUILD
```

One gate after another. Never write the spec and the plan or the code in the same turn.

## Step 1: Choose the kind

| Situation | Kind |
|---|---|
| One new capability | **A spec**, Step 2 onwards |
| Everything is already decided in this conversation | **Synthesis:** ask nothing again. Write down what was decided, mark your own additions as such, then go to Step 4 |
| A change to something that has a shipped spec | **A delta spec**, see below |
| Several capabilities that could ship separately | **A capability map first**, see below |

Read before you ask: the code it touches, `GLOSSARY.md` and the decision records. Use the project's words. Never ask what the project already answers.

## Step 2: Bring the assumptions out

Say what you are assuming **before** you write the spec. Silent assumptions are the expensive kind of misunderstanding.

```
ASSUMPTIONS
1. A web application, not a mobile app
2. PostgreSQL, because the project already uses it
3. Only signed-in users
→ Correct me now, or I go on with these.
```

Identify what would change the result and only the user can answer: for whom, why now, what success looks like, what is out. For each open decision, name the affected behavior and offer a recommendation where the evidence supports one. Put these questions in the draft when you can describe the objective, known constraints and testing strategy without the answers. Use `grilling` first when the request has no clear user or reason and those gaps prevent a useful draft.

**Turn vague wishes into conditions that can be checked:**

```
"Make the dashboard faster"
→ LCP under 2.5 s on 4G, first data within 500 ms, no layout shift while loading. Are these the right targets?
```

An ambiguity you cannot settle goes under Open Questions. Never settle it silently.

## Step 3: Write it

Leave out a section that has nothing to say. Keep the format of a spec tool the project already uses.

```markdown
# Spec: <name>, V1

Status: proposed

## Objective
<What and why, for whom, and what is better afterwards.>

## Behaviour
<What a user or caller can do, as numbered statements. Edge cases and errors included: empty, too large, not allowed, twice, offline.>

## Success Criteria
<Specific and testable. How we know that it is done.>

## Out of Scope
<What this version does not do, one line each with the reason. Ideas for later are kept here.>

## Boundaries
- Always: <for example, validate input, run the tests>
- Ask first: <schema changes, new dependencies, CI configuration>
- Never: <commit secrets, remove a failing test, edit vendored code>

## Decisions
<Architecture, modules, contracts, schema: what was decided and why. No file paths and no code, because both go stale. Exception: a small schema, type or state machine that says it more precisely than words.>

## Testing Strategy
<Framework, where tests live, which levels for what, and at which public interfaces the behaviour is observed. Prefer existing interfaces, and as few as possible.>

## Project facts
<Tech stack with versions; full commands for build, test, lint and run; where source and tests live; one real snippet that shows the style. For an existing project, a link to its documentation is enough.>

## Open Questions
<What still needs an answer, and who can give it.>
```

**Where:** the place the project or the user names. Otherwise `SPEC.md` in the project root. If that file describes other work, leave it alone and use `SPEC-<feature>.md`; if that name is taken too, choose another. If the project keeps specs in an issue tracker, publish it there **after** the approval, with the label the project uses for work that is ready.

## Step 4: Check it with fresh eyes

For a spec that others will build from, give [builder-check-prompt.md](builder-check-prompt.md) to a fresh subagent. Without one, read the draft as somebody who never saw this conversation. Whatever the builder would have to guess is either answered in the spec or asked.

- [ ] Every behaviour has a success criterion that can be tested
- [ ] Out of Scope and Boundaries are filled in
- [ ] Assumptions and open questions are visible, not buried
- [ ] Nothing in it was invented without being marked as your proposal

## Step 5: Stop for approval

Save it, summarise it in a few lines, list the open questions, and ask for approval or changes. Then **end your turn.** No plan and no code until the user says yes.

- For work that needs a written plan, use `writing-plans` and wait for separate plan approval. Carry out the approved plan with `executing-plans` in one session or with `subagent-driven-development` if the user chooses delegated execution and fresh helpers are available. Use the plan ledger and its per-task verification gates.
- For a bounded change without a written plan, use `incremental-implementation` with `test-driven-development` once implementation is authorised.

## Several capabilities: the map first

Split when the request names capabilities with their own users or data, when the criteria fall into groups that could ship separately, or when one part could be dropped without rewriting the others.

```markdown
# Capability Map: <initiative>

| Module | Responsibility | Depends on |
|---|---|---|
| identity | Accounts, sessions, sign-in | — |
| billing | Plans, invoices, payments | identity |
| reporting | Usage dashboards | billing |

Build order: identity → billing → reporting
```

- Short names that never change: specs and plans refer to them.
- Dependencies point one way. Two modules that need each other are one module.
- The contract between two modules belongs in the spec of the module that provides it (`api-and-interface-design`).

Get the map approved **before** any module spec is written. Save it as `spec/capability-map.md`, then do one module at a time in build order, each with its own `spec/SPEC-<module>.md`, plan and build.

## Changing something that has a spec

A shipped spec describes what exists. A change gets its own small **delta spec** beside it, `SPEC-<change>.md`:

```markdown
# Spec Delta: <change>

Status: proposed

## Objective
## Current Behaviour    <link to the section of the original>
## New Behaviour
## Success Criteria     <also what must NOT change>
## Boundaries           <only what differs>
```

It goes through the same gates. After it ships, write the result into the original spec, raise its version, and set the delta to `Status: implemented`. One change for each delta.

## While it is being built

- The data model or the scope must change? Change the spec first, then the code.
- A new idea arrives? It goes to Out of Scope. Versions grow between releases, not during one.
- The spec is versioned with the code, on a branch, where commits are allowed. Pull requests link to the part they implement.

## Excuses

| Excuse | Reality |
|---|---|
| "It is simple, no spec needed" | Then it is two lines. It still needs a way to know that it is done |
| "I'll write it after the code" | That is documentation. The value is in the clarity before |
| "The requirements will change anyway" | Then you change one document instead of guessing what was agreed |
| "The user knows what they want" | Their request still holds assumptions. Show them |
| "This idea is good, I'll fold it in" | That is how a first version slips. Park it |
| "I'll divide it while planning" | By then one large document already exists. Divide first |
