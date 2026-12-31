---
name: documentation-and-adrs
description: "Write and maintain documentation (docs) and decision records. Use when recording why a choice was made (ADR, architecture decision), changing public APIs, shipping features, editing existing docs without rewriting whole files, making prose clearer, checking which docs are out of date, stale or no longer accurate, or stopping them from drifting away from the code."
---

# Documentation and ADRs

Code shows what was built. Documentation says **why**, what was not chosen, and what a reader could not guess. Do not write what the code or the directory already says.

| Job | Part |
|---|---|
| Record a decision | **Decision records** |
| Change an existing document | **Editing without losing anything** |
| Is this still true? | **Has it gone stale?** |
| Make the text clearer | **Improving the prose** |
| Comments, API, README, changelog | **What to write where** |
| Settle what a word means | `domain-modeling` |
| The documentation site of a library | `perfect-docs` |

**Whatever the job:** every fact is checked against the code or the system before you write it. What you cannot check is marked as unverified, not polished until it sounds certain.

## Decision records

**Write one when all three are true:**

1. It is hard to change later.
2. Somebody will wonder about it: "why on earth did they do it this way?"
3. There was a real choice, and reasons for it.

One is missing? No record. Typical candidates: the shape of the architecture, a database, sign-in, hosting, how two parts talk to each other, what does **not** belong here, a deliberate departure from the usual, a limit that the code does not show (law, contract), a rejected option that somebody will propose again.

**Follow the project first.** Look for existing records, instructions and tools (`.adr-dir`): same folder, same file type, same numbering, same headings. Signs that contradict each other: ask. Nothing there: `docs/adr/0001-short-title.md`, the next number after the highest.

**Usually a paragraph is enough.** Use the parts below that say something; for a decision with real alternatives, all of them.

```markdown
# 0007: Orders are stored as events

Status: Accepted          <Proposed | Accepted | Superseded by 0012 | Deprecated>
Date: 2026-03-14

## Context
<What made a decision necessary: requirements, limits, numbers.>

## Decision
<What we do, in one or two sentences.>

## Alternatives considered
- **Rows with a status column:** simpler, and everybody knows it. Rejected, because the audit needs every earlier state.

## Consequences
<What gets easier and what gets harder. Also what we have to live with.>
```

Status `Proposed` until the people who decide have agreed. **Never delete a record.** When the decision changes, write a new one that says why, and set the old one to "Superseded by".

## Editing without losing anything

Replacing a whole document to change a part silently drops things nobody asked to remove.

1. Read the section, then change **only** what must change, with targeted edits. In a table: the one row or cell.
2. One section after another, about 10 to 50 lines at a time. Check that each edit arrived.
3. Warnings, limits, port lists and troubleshooting notes stay, unless you confirmed that they are obsolete. Something is outdated: correct that sentence, and leave its neighbours.
4. Check the rest of the page for claims the edit would contradict, including limits, configuration, examples and warnings. Verify them against the code or the system. Within the approved scope, correct those passages in place and link to one authoritative statement of the fact. For a log-only edit, identify the superseded guidance in the new entry so readers know it is stale. For each conflict outside the approved scope, give the exact location and verified correction in the handoff and ask before changing it.
5. Many edits: keep a checklist in `temp/<task>-edits.md`, so that you can go on after an interruption.
6. At the end read `git diff`. You meant to remove every removed line. Links and headings still work, and no secret came in.

A complete rewrite needs the user's yes. Afterwards account for everything that is gone.

**A change log is only added to.** Append a dated entry in the established order that says what changed **and why**. If the reason for the implementation change is unknown, record why the documentation is being corrected. Never shorten, merge or tidy earlier entries, also when somebody calls them noise or is in a hurry. Git keeps the old text, but readers rely on the log for the reasons. Explain that tradeoff, and add the new entry instead. It is their file: if they still want the log cut after hearing what is lost, do it.

## Has it gone stale?

A document sounds just as certain when it is wrong. Compare, do not trust the tone.

1. **Order in Git:** did the code change after the document?

   ```bash
   code=$(git log -1 --format=%H -- src/rate-limiter.js)
   doc=$(git log -1 --format=%H -- docs/rate-limiter.md)
   shallow=$(git rev-parse --git-path shallow)
   if [ -z "$code" ] || [ -z "$doc" ]; then echo "can't tell: no commit touches one of the paths"
   elif [ -f "$shallow" ] && grep -qx -e "$code" -e "$doc" "$shallow"; then echo "can't tell: older history was not fetched"
   elif [ "$code" = "$doc" ]; then echo "current: changed together"
   elif git merge-base --is-ancestor "$doc" "$code"; then echo "stale: code changed after the doc"
   elif git merge-base --is-ancestor "$code" "$doc"; then echo "current: doc changed after the code"
   else echo "can't tell"; fi
   ```

   "Can't tell" is an answer. Report it as that, never as current. CI often has only the newest commit: `git fetch --unshallow` first. A file that is not in Git yet has no order either.
2. **Then the content,** claim by claim: names, numbers, units, behaviour, examples. Say which sentence is false, what the code does, and how the difference changes what the reader can expect at the boundary. A limit may describe a sustained rate, a burst capacity, or a fixed period. Show which behavior applies and check any example against it. For stateful behavior, follow where the state is created, shared, keyed and reset. State the isolation and lifetime that callers can rely on, including behavior across instances when it changes the result.
3. **Correct the document, not the code,** unless the code is the mistake. Then ask. "Known problems" that the change has removed go too.
4. **Say why you corrected the docs.** Call the old text the prior description unless an earlier implementation or test establishes its behavior. If history establishes why the implementation changed, record that reason. Otherwise leave it unknown.

To stop it from happening again: put the document beside the code, name it in the review checklist, or run the check above in CI.

## Improving the prose

First the facts, then the words. Clearer wording must not change a decision or its limits.

1. **Mark what must survive:** names, numbers with units, commands, paths, links, conditions, trade-offs, doubts. Check them against the code and surface verified prerequisites and behavior that affect how the reader runs or retries the operation.
2. **A claim without proof** ("never loses a job", "needs no monitoring") is removed or marked as unproven. Never replace it with an invented example or a stronger promise. Put the verification caveat beside or before a command you cannot run, naming any missing tool or input.
3. **Replace** openings that say nothing, advertising words and repeated summaries with what the reader needs. Keep the terms the project uses.
4. **Compare** with the original. Every condition and every warning is still there.

## What to write where

**Comments** say why, not what: a limit, a trap, a reason. `// Must run before the first render, otherwise the page flashes unstyled. See ADR 0003.` Code that nobody uses is deleted, not commented out. A TODO for something you should do now: do it.

**A public interface** documents what it takes, what it returns, which errors occur, and one example, beside the code (TSDoc, docstrings) or in an OpenAPI file that is checked in CI. Units and limits belong there: "at most 200 characters".

**A README** gets somebody started: what it is, in one paragraph; quick start; the commands; the structure in a few lines, with links to the decision records; how to contribute.

**A changelog** is for users: see `git-workflow-and-versioning`.

**Rules files for agents** (`AGENTS.md`, `CLAUDE.md`): `writing-skills` says how. Decision records and noted traps help agents most, because they stop them from deciding again what was settled.

**House style:** a repository with badges, emoji headings and callouts, or a user who asks for it: [references/house-style.md](references/house-style.md). Never impose it.

## Check

- [ ] Every statement was checked against the code or the system, or is marked unverified
- [ ] Nothing was lost: conditions, limits, warnings, earlier log entries
- [ ] Decision records name context, choice, alternatives, consequences, status and date
- [ ] What could not be determined is reported as "can't tell"

## Excuses

| Excuse | Reality |
|---|---|
| "The code documents itself" | It does not say why, or what was rejected |
| "I'll just tidy the log a little" | You delete the only copy of the reasons |
| "It is faster to write the page anew" | And nobody notices what is missing |
| "It was written recently, so it is right" | Compare it |
| "We document when it is stable" | Writing it down shows where it is not |
