---
name: verification-before-completion
description: "Prove it works before saying so. Use when about to claim work is done, fixed or passing, when asked to confirm or verify that something actually works, and before committing or opening a pull request: run the check and read its output first."
---

# Verification Before Completion

## Start here

- Paste the command and its exact output, with every secret replaced by `<REDACTED>`. Never rewrite it from memory. For long output, quote the lines that matter and the summary line exactly, save the full log to a file and name it.
- Say what was tested: the commit, or "uncommitted changes on `<commit>`". Evidence from an earlier state does not count.
- **The repository's test policy wins.** A suite that it leaves to CI, to a later step or to an explicit request is reported as **deferred**, with who runs it, never as passed.
- With helper agents, the controller runs the final check itself. Reviewers judge the evidence and the diff and do not repeat whole suites.
- What could not be checked is reported as **UNVERIFIED**, not as done.
- If the project has a `CONSTRAINTS.md`, run its gates too (`constraint-driven-development`).

**Full guides.** Open one when its line applies, and read it before you go on:

| When | Open |
|---|---|
| You write a completion report | [evidence-rules, from Varun Agarwal](references/merged/own-evidence-rules/GUIDE.md) |

## Overview

**Core principle:** Evidence before claims, always.

**Violating the letter of this rule is violating the spirit of this rule.**

## The Iron Law

```
NO COMPLETION CLAIMS WITHOUT FRESH VERIFICATION EVIDENCE
```

If you haven't run the verification command in this message, you cannot claim it passes.

## The Gate Function

```
BEFORE claiming any status or expressing satisfaction:

1. IDENTIFY: What command proves this claim?
2. RUN: Execute the FULL command (fresh, complete)
3. READ: Full output, check exit code, count failures
4. VERIFY: Does output confirm the claim?
   - If NO: State actual status with evidence
   - If YES: State claim WITH evidence
5. ONLY THEN: Make the claim

Skip any step = lying, not verifying
```

## Common Failures

| Claim | Requires | Not Sufficient |
|-------|----------|----------------|
| Tests pass | Test command output: 0 failures | Previous run, "should pass" |
| Linter clean | Linter output: 0 errors | Partial check, extrapolation |
| Build succeeds | Build command: exit 0 | Linter passing, logs look good |
| Bug fixed | Test original symptom: passes | Code changed, assumed fixed |
| Regression test works | Red-green cycle verified | Test passes once |
| Agent completed | VCS diff shows changes | Agent reports "success" |
| Requirements met | Line-by-line checklist | Tests passing |

## Red Flags - STOP

- Using "should", "probably", "seems to"
- Expressing satisfaction before verification ("Great!", "Perfect!", "Done!", etc.)
- About to commit/push/PR without verification
- Trusting agent success reports
- Relying on partial verification
- Thinking "just this once"
- Tired and wanting work over
- **ANY wording implying success without having run verification**

## Rationalization Prevention

| Excuse | Reality |
|--------|---------|
| "Should work now" | RUN the verification |
| "I'm confident" | Confidence ≠ evidence |
| "Just this once" | No exceptions |
| "Linter passed" | Linter ≠ compiler |
| "Agent said success" | Verify independently |
| "I'm tired" | Exhaustion ≠ excuse |
| "Partial check is enough" | Partial proves nothing |
| "Different words so rule doesn't apply" | Spirit over letter |

## Key Patterns

**Tests:**
```
✅ [Run test command] [See: 34/34 pass] "All tests pass"
❌ "Should pass now" / "Looks correct"
```

**Regression tests (TDD Red-Green):**
```
✅ Write → Run (pass) → Revert fix → Run (MUST FAIL) → Restore → Run (pass)
❌ "I've written a regression test" (without red-green verification)
```

**Build:**
```
✅ [Run build] [See: exit 0] "Build passes"
❌ "Linter passed" (linter doesn't check compilation)
```

**Requirements:**
```
✅ Re-read plan → Create checklist → Verify each → Report gaps or completion
❌ "Tests pass, phase complete"
```

**Agent delegation:**
```
✅ Agent reports success → Check VCS diff → Verify changes → Report actual state
❌ Trust agent report
```

## When To Apply

**ALWAYS before:**
- ANY variation of success/completion claims
- ANY expression of satisfaction
- ANY positive statement about work state
- Committing, PR creation, task completion
- Moving to next task
- Delegating to agents

**Rule applies to:**
- Exact phrases
- Paraphrases and synonyms
- Implications of success
- ANY communication suggesting completion/correctness

## Every reported fact needs a source

*From Varun Agarwal, `evidence-rules`.*

### Facts come from tool calls

Every number, result, count, file path, test outcome or "it works" statement in a report, task ledger or reply comes from a tool call made in this session, or is labelled `UNVERIFIED` or `UNKNOWN`. Never estimate, round, recall from memory or fill in a value. If a tool returned nothing or failed, say exactly that.

### What a completion report contains

The command that was run, its output unedited except that every secret is replaced by `<REDACTED>`, and a list of everything still `UNVERIFIED`. A task that cannot be verified is reported as `UNVERIFIED`, never as done.
