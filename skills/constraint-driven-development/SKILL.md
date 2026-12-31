---
name: constraint-driven-development
description: "Write down a project's quality bar and stop agents quietly lowering it. Use when no quality bar is written down, when the user says set up constraints or define our standards, when choosing a coverage or performance threshold, when an agent silences checks, skips tests or weakens thresholds to get to green, or when adding pre-commit hooks (Husky, lint-staged)."
---

# Constraint-Driven Development

## Choose one workflow

Respect the user's scope and project rules. Read relevant local instructions first if they determine the route. Open the complete file for the first match, then follow that workflow and the files it links. Resolve links and helper paths relative to the chosen workflow. Use project-local temp/ for scratch files and worktrees, including examples sent to helpers.

- For adding or raising an explicit code coverage threshold. [Open the upstream guide](references/upstream-fallbacks/addy/constraint-driven-development/GUIDE.md). In this guide, interview-me means `grilling`. Give the user a decision using their supplied figures even when the checkout lacks a coverage runner. Explain the consequence of enforcing the higher threshold immediately. Propose holding the reported project-wide baseline once verified, then raising that floor toward the requested target without regressions. Mark the current figure as reported until measured and say what is needed to activate the gate. Preserve the requested coverage scope.
- For other requests, open the [integrated workflow](WORKFLOW.md).
