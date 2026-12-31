---
name: verification-before-completion
description: "Prove it works before saying so. Use when about to claim work is done, fixed or passing, when asked to confirm or verify that something actually works, and before committing or opening a pull request: run the check and read its output first."
---

# Verification Before Completion

```
NO CLAIM OF SUCCESS WITHOUT FRESH EVIDENCE
```

If you have not run the check on the current state, you do not know. "Should work" is a guess, and saying it as a fact is a false report. This holds for every wording: done, fixed, passing, ready, "great!", and for anything that only implies it.

## The gate

Before you say that something works:

1. **Name** the command that would prove it.
2. **Run** it in full, now, on the state you are talking about.
3. **Read** the whole output: exit code, number of failures, warnings, and how many tests really ran.
4. **Compare** it with your claim. It does not fit? Report what is true.
5. **Then** say it, together with the evidence.

A result counts until something it covers changes. After the next edit, run it again; without one, a second run proves nothing new.

| Claim | Proof | Not proof |
|---|---|---|
| The tests pass | The test command: 0 failures, and the number of tests you expected | An earlier run, "0 tests ran", one file of many |
| It builds | The build command, exit 0 | A clean linter |
| The bug is fixed | The original symptom, tried again | The code was changed |
| The new test protects | It failed without the fix and passes with it | It passes |
| The requirements are met | Each one, checked in turn against the result | The tests pass |
| It works for the user | The real thing, used the way they use it: the page, the command, the endpoint | Unit tests |
| A helper agent did it | Its diff, read by you, and the check, run by you | Its report |

**With helper agents,** whoever leads runs the final check. Reviewers judge the evidence and the diff; they do not repeat whole suites.

**The repository's test policy decides** which suites run here. One that it leaves to CI, to a later step or to a request is reported as **deferred**, with who runs it, never as passed. A project with a `CONSTRAINTS.md` has its own gates: run those that apply (`constraint-driven-development`).

## What a report contains

- The **command** and its **output**, unedited. A long output: the lines that matter and the summary line exactly, with the full log in a file that you name. Every secret is replaced by `<REDACTED>`.
- **What was tested:** the commit, or "uncommitted changes on `<commit>`".
- **What was not:** every suite that is deferred, and everything you could not check, marked **UNVERIFIED**. It is never listed as done.
- **What failed,** also if it was not your doing. A failure that you saw and did not mention is a false report.

When a failure blocks release, put the shortest exact reproduction command and its decisive output in the delivered sign-off, with its exit code if captured. The reader should be able to reproduce the blocker without access to your execution transcript. Use safe placeholders for any confidential inputs.

Every number, file name and result in it comes from a tool call of this session. Do not round, estimate, remember or complete anything. A tool that failed or returned nothing is reported as exactly that.

## Excuses

| Excuse | Reality |
|---|---|
| "It should work now" | Run it |
| "I'm confident" | Confidence is not a result |
| "The linter passed" | It does not compile and does not run anything |
| "The agent said it is done" | Look at the diff |
| "A partial check is enough" | Then claim only that part |
| "Just this once", "I'm tired" | That is when it goes wrong |
| "I did not literally say that it passes" | You let them believe it |
