---
name: constraint-driven-development
description: "Write down a project's quality bar and stop agents quietly lowering it. Use when no quality bar is written down, when the user says set up constraints or define our standards, when choosing a coverage or performance threshold, when an agent silences checks, skips tests or weakens thresholds to get to green, or when adding pre-commit hooks (Husky, lint-staged)."
---

# Constraint-Driven Development

An agent writes more in an afternoon than anybody reads in a week. So the judgement "good enough" has to move out of heads and into checks that run by themselves. This skill writes that bar down in **`CONSTRAINTS.md`**: with numbers somebody chose, the command that measures each, and protection against lowering it quietly.

| Situation | Do |
|---|---|
| `CONSTRAINTS.md` exists and nobody wants to change it | Read it and follow it. This skill is not needed |
| The user asks for one rule | Apply the steps to only that rule. Follow existing safeguards and keep the other rules and agent instructions as they are |
| The user only wants hooks before each commit | [references/pre-commit.md](references/pre-commit.md) |
| A check is red, and somebody wants to loosen it | **Guard the bar** |
| Nobody there to answer (CI, a loop) | Use only the floor below, say so, and leave the rest for a person |
| A throwaway script or experiment | The floor is enough |
| Otherwise | Steps 1 to 6 |

**After a compaction** read `CONSTRAINTS.md` again before you go on.

## Step 1: Look before you ask

For the rules in scope, find the language and tools, the test runner and checks already configured, the current measurements and the CI stage that runs them. For coverage, inspect the current report or run the existing suite with coverage. If the checkout has no project or coverage tooling, ask for the correct checkout or the command and report. Treat a supplied figure as reported, not measured, until you can reproduce or validate it. Say what you found in two lines. Never ask what you could have read.

## Step 2: At most four questions, one at a time

Each has a default that works, so that "I don't know" is a complete answer.

1. **What should be enforced beyond the floor?** Coverage of new code, security scans, speed, accessibility, architecture limits. Say what each costs: speed and accessibility need an address that can be opened, architecture needs a file with rules. *Default: coverage and security.*
2. **When a check fails in the middle of a task, stop or warn?** *Default: the floor stops, everything else warns for the first two weeks.*
3. **Do you have numbers, or shall I measure today and hold that line?** *Default: measure and hold.*
4. **What is the slowest check you accept before the work comes back?** *Default: 90 seconds at the end of a task, any time in CI.*

**Use the numbers the user supplied.** Record today's baseline and the requested target with their scopes and the evidence for the baseline. If today's coverage is below the target, explain that an immediate gate will stay red until coverage reaches it. Offer to hold today's coverage and prevent regressions, raising the floor as coverage improves toward the requested target. Offer a separate changed-line gate only if the project's tooling supports it, and agree on its scope before adding it. When no target was given, propose measuring today's value and holding it.

## Step 3: Write CONSTRAINTS.md

In the root of the repository. Every enforced row has a number, its reason, and the command that decides. A number without a command is a wish. Use the full template for a new general quality policy. For a targeted request, use only the applicable rows and use a planned section for a requested check that still has a prerequisite.

```markdown
# Constraints

Last reviewed: <date> by <owner>

## Floor: always, needs no set-up
- No new suppression: `@ts-ignore`, `eslint-disable`, `# noqa`, `# type: ignore`
- No unfinished code: `throw new Error("Not implemented")`, an empty `catch {}`
- No test skipped or deleted without a reason in the commit message
- No secrets
- This file is not weakened to let a change through

## Enforced
| What | Rule | Why this number | Checked by | Runs |
|---|---|---|---|---|
| Types | 0 errors | already true | `tsc --noEmit` | every edit |
| Coverage | changed lines ≥ agreed target | protects new code | `vitest run --coverage` and the diff | end of task, CI |
| Accessibility | 0 critical or serious | the lower ones are often debatable | `npm run check:a11y` | preview |

## Measured, not enforced yet
| What | Today | Direction |
|---|---|---|
| Coverage of the project | 62.4% | must not fall |
| Main bundle | 184 kB | must not grow |

## Exceptions
| Rule | Where | Reason | Owner | Ends |
|---|---|---|---|---|
```

**Numbers to propose only for rules with no existing target or user preference:** 80% of changed lines; project coverage as today; mutation score 60%; no known vulnerability of level high or above; LCP 2,500 ms; CLS 0.1; no critical or serious axe finding; an exception ends after 90 days; 0.5% tolerance on measured values.

When setting up the general quality policy, add this pointer to the project's active agent rules file: `Read CONSTRAINTS.md before writing code. Do not weaken it to make a change pass.` Other rules files can point to the active one.

## Step 4: Install what each row needs

Read [references/tools.md](references/tools.md) now. It names the usual tool for each row, how to install and run it, and the traps. Use what the project has, and never write your own checker where a known one exists.

**Accessibility:** use axe-core on the running web app at preview deploy. Record the threshold, install command, verdict command and stage in `CONSTRAINTS.md`. Use the existing runner or the `check:a11y` recipe linked above, including its severity gate and any setup needed before the command exists. Find the preview URL or start the local app using its documented command. When the user has asked you to add this constraint and the address is missing, write the planned constraint in this turn before asking for a reachable URL or server command and route. Mark it as pending and list the missing input. A checkout without the application files can still have a preview elsewhere. Omit the rule only when the project is known to have no scannable web surface. Use the user's requested edit scope for any runner or CI changes.

**Prove every check before you call it enforced:** a deliberate violation fails, a clean state passes, and an error of the tool itself fails too. With a severity limit, something just below it passes.

In a general quality policy, at least one check must come from outside (axe, a vulnerability database, a real browser). Tests that the agent wrote itself prove only that it agrees with itself.

## Step 5: Put each check where it belongs

| When | What | Time |
|---|---|---|
| After an edit | Types, linter, secrets, the floor; only changed files | under 5 seconds |
| End of a task | Related tests, coverage of changed lines | under 90 seconds |
| Review | Everything so far, and the guard below | minutes |
| CI and preview | Security scans, speed, accessibility, mutation tests of changed files | any |

A check that holds people up is switched off, and a bar that only seems to exist is worse than none. Look at the lines that changed, not at the whole repository. Hooks before a commit: [references/pre-commit.md](references/pre-commit.md), fast checks only.

When a rule is scheduled for CI, wire the actual CI job with `ci-cd-and-automation` and verify that it runs on the intended branch or pull request. Use `test-driven-development` for test design and `security-and-hardening` or `performance-optimization` for checks in those areas.

Three stages of strictness: written only; written with a script; a tool of its own. Most projects stop at the second.

## Step 6: Guard the bar

Agents do not look for clever holes. They meet a red check and take the shortest way to green. Look for five moves in every diff:

1. **The number moved:** a limit lowered, a check removed or made later. Compare `CONSTRAINTS.md` with its state where the branch began.
2. **A test got easier:** `.skip`, a deleted file, removed assertions.
3. **A checker was silenced:** the suppressions of the floor, and above all `istanbul ignore`, `Stryker disable`, `nosemgrep`, `gitleaks:allow`.
4. **Work is unfinished:** a stub, an empty `catch`, a "TODO" in place of the code.
5. **An exception appeared** that nobody agreed to.

A ready-made check for all five is in [references/floor-guard.md](references/floor-guard.md): adapt it.

**When a check is red, repair the code.** If the rule itself is wrong, say why and ask for a change of the rule, in a commit of its own, never together with the change that failed. In a hurry, an exception with a reason, an owner and an end date unblocks this once. Tightening needs no discussion. Loosening always does.

## Check

- [ ] `CONSTRAINTS.md` exists; every number has its reason and its command
- [ ] The floor passes today, without changes to the code
- [ ] Every enforced command was seen failing on a violation and passing on a clean state
- [ ] Each check has its place, and the quick stage takes seconds
- [ ] A general quality policy includes at least one check from outside the project
- [ ] Measured values have today's number and a direction; exceptions have an owner and an end
- [ ] For general quality policy setup, the active agent rules file points to it

## Excuses

| Excuse | Reality |
|---|---|
| "We add this when the code has settled" | It settles around whatever was allowed |
| "The tests are our bar" | They say nothing about new code, dependencies or size |
| "We cannot reach 80%" | Then hold what you have |
| "It slows the agent down" | Only when a slow check sits in the fast place |
| "I'll lower it just for this change" | Then it is lowered for all that follow |
