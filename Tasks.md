### 📋 `OmniSkillsCraft` — Status Tracker

![Project](https://img.shields.io/badge/project-OmniSkillsCraft-blue) ![Status](https://img.shields.io/badge/status-done-brightgreen) ![Version](https://img.shields.io/badge/version-0.2.0-lightgrey)

> [!NOTE]
> Fixes for the two adversarial audits. The full plan, with evidence per finding, is kept locally in the temp folder.

**Legend:** ✅ done | 🔄 in progress | ⬜ pending | 🚫 blocked | 📝 note

#### 🛡️ OA-P0. Safety: guards and adapters ![Done](https://img.shields.io/badge/-done-brightgreen)

📝 Approved by user on 2026-12-30 (GO). Tasks below are locked.

| ID / Status | Task and Acceptance Criteria | Dependencies | Focused Verification | Code Changes | Verified |
|---|---|---|---|---|---|
| T0.1 ✅ | Delete guard: a path in the temp folder is free only when it is also outside the project; a project under temp is protected | — | `python -m unittest tests.test_guards` | ✅ | ✅ |
| T0.2 ✅ | PowerShell calls: backslashes become forward slashes before all guard matching, also on Linux and macOS | — | `python -m unittest tests.test_guards` | ✅ | ✅ |
| T0.3 ✅ | OpenCode and Hermes adapters: read front matter only, one bad skill does not stop the others, manual-only is honoured where the app can | — | `python -m unittest tests.test_adapters` | ✅ | ✅ |
| T0.4 ✅ | phase-diff stops before touching anything when there is no repository | — | `python -m unittest tests.test_adapters` | ✅ | ✅ |
| T0.5 ✅ | The test suite gives the same result wherever TEMP points | T0.1 | `python -m unittest tests.test_guards` with TEMP inside the project | ✅ | ✅ |
| T0.6 ✅ | Public guard defaults: the example in the guards.toml comment is neutral | — | `python -m unittest tests.test_guards` | ✅ | ✅ |

#### ⚙️ OA-P1. Build engine and contracts ![Done](https://img.shields.io/badge/-done-brightgreen)

📝 Approved by user on 2026-12-30 (GO). Tasks below are locked.

| ID / Status | Task and Acceptance Criteria | Dependencies | Focused Verification | Code Changes | Verified |
|---|---|---|---|---|---|
| T1.1 ✅ | A recipe can place an added section before a named heading | — | `python -m unittest tests.test_build` | ✅ | ✅ |
| T1.2 ✅ | Patches also apply to commands; a patch whose text is not found exactly once fails the build | — | `python -m unittest tests.test_build` | ✅ | ✅ |
| T1.3 ✅ | Every built skill has an H1 title | — | `python -m unittest tests.test_build` | ✅ | ✅ |
| T1.4 ✅ | recipes/contracts.toml names what must appear near the top and what must never appear; check.py enforces it | — | `python -m unittest tests.test_build` | ✅ | ✅ |
| T1.5 ✅ | requires and suggests for skills and commands; check.py fails on a named skill that is in neither | — | `python -m unittest tests.test_build` | ✅ | ✅ |
| T1.6 ✅ | check.py scans skills, agents, commands and protocols for unknown names and paths, gates held-back evals at a recorded floor, and keeps duplicated files identical | — | `python -m unittest tests.test_build` | ✅ | ✅ |

#### 📦 OA-P2. Install and distribution ![Done](https://img.shields.io/badge/-done-brightgreen)

📝 Approved by user on 2026-12-30 (GO). Tasks below are locked.

| ID / Status | Task and Acceptance Criteria | Dependencies | Focused Verification | Code Changes | Verified |
|---|---|---|---|---|---|
| T2.1 ✅ | The installer follows requires for skills and commands across packs and prints suggests; each skill and command installed alone finds what it needs | T1.5 | `python -m unittest tests.test_install` | ✅ | ✅ |
| T2.2 ✅ | Gemini and OpenCode get the personas, or each command carries a fallback that says the review is not independent | T1.2 | `python -m unittest tests.test_install` | ✅ | ✅ |
| T2.3 ✅ | Commands keep "not measured", keys from the environment only, and AGENTS.md beside CLAUDE.md | T1.2 | `python scripts/check.py --contracts T2.3` | ✅ | ✅ |
| T2.4 ✅ | Manual skills get display_name and short_description generated from recipes | — | `python -m unittest tests.test_build` | ✅ | ✅ |
| T2.5 ✅ | Each platform manifest is checked against that platform's current documentation and declares what is supported | — | `python -m unittest tests.test_build` | ✅ | ✅ |
| T2.6 ✅ | A normal install reaches every bundled file a skill or protocol names | T2.1 | `python -m unittest tests.test_install` | ✅ | ✅ |

- 📝 Note: the approved plan's T2.2 also says Gemini keeps its own wording; that is part of T2.2.
- 📝 Note: T2.5 sources on 2026-12-30: Cursor's reference address redirects to docs.grok.com; the Muse Code docs site does not name its publisher; OpenCode documents no skill registration fields.

#### 🔗 OA-P3. One plan, one progress state, one review contract ![Done](https://img.shields.io/badge/-done-brightgreen)

📝 Approved by user on 2026-12-30 (GO). Tasks below are locked.

| ID / Status | Task and Acceptance Criteria | Dependencies | Focused Verification | Code Changes | Verified |
|---|---|---|---|---|---|
| T3.1 ✅ | One plan identity: the template carries Source spec, /plan fills it, one path rule, old plans still accepted | T1.2 | `python scripts/check.py --contracts T3.1` | ✅ | ✅ |
| T3.2 ✅ | A configured tracker is the only task store | T1.2 | `python scripts/check.py --contracts T3.2` | ✅ | ✅ |
| T3.3 ✅ | /spec writes a new file for unrelated work | T1.2 | `python scripts/check.py --contracts T3.3` | ✅ | ✅ |
| T3.4 ✅ | /build and /build auto select a mode and use the executors' ledger, with no second commit loop | T1.2 | `python scripts/check.py --contracts T3.4` | ✅ | ✅ |
| T3.5 ✅ | Switching executor keeps the task base and open findings; the done, uncommitted state is resumable | — | `python scripts/check.py --contracts T3.5` | ✅ | ✅ |
| T3.6 ✅ | Ticket entry without a plan in both executors, with branch safety and commit approval | — | `python scripts/check.py --contracts T3.6` | ✅ | ✅ |
| T3.7 ✅ | Parallel mode: review passes before merge, merge before dependants start, revisions recorded, no comment, ready mark or push without approval | — | `python scripts/check.py --contracts T3.7` | ✅ | ✅ |
| T3.8 ✅ | The spec reviewer owns spec fidelity; one severity scale with a merge decision; both executors' final reviews use the same prompt with Review Focus and Declined to judge | — | `python scripts/check.py --contracts T3.8` | ✅ | ✅ |
| T3.9 ✅ | Review of uncommitted work includes staged, unstaged and new files; tests and mutations run in an isolated copy; a no-helper fallback is stated | — | `python scripts/check.py --contracts T3.9` | ✅ | ✅ |
| T3.10 ✅ | The repository's test policy wins everywhere; deferred suites are labelled; long output is quoted briefly with a saved log; evidence is tied to a revision | T1.2 | `python scripts/check.py --contracts T3.10` | ✅ | ✅ |
| T3.11 ✅ | Plan checkpoints are verification points unless a stop was agreed; Review Focus keeps its items; model choice follows the host's tools | — | `python scripts/check.py --contracts T3.11` | ✅ | ✅ |

- 📝 Note: the approved plan's T3.10 also says the controller owns the final run and reviews do not repeat whole suites; that is part of T3.10.

#### 🧠 OA-P4. The five weakest merged skills ![Done](https://img.shields.io/badge/-done-brightgreen)

📝 Approved by user on 2026-12-30 (GO). Tasks below are locked.

| ID / Status | Task and Acceptance Criteria | Dependencies | Focused Verification | Code Changes | Verified |
|---|---|---|---|---|---|
| T4.1 ✅ | using-agent-skills: one routing tree, no self-contradiction, adapters for Claude Code, Codex and Pi, stable routing first, under 20,000 bytes | T1.4 | `python scripts/check.py --contracts T4.1` | ✅ | ✅ |
| T4.2 ✅ | diagnosing-bugs: no duplicate workflow, boundary evidence in Phase 1, one test rule, no stale pointer, find-polluter described as it is | T1.4 | `python scripts/check.py --contracts T4.2` | ✅ | ✅ |
| T4.3 ✅ | test-driven-development: stack discovery first, one full-suite rule, no extra seam stop, scoped delete rule, behavioural RED, helpers through behaviour, glossary read | T1.1, T1.2 | `python scripts/check.py --contracts T4.3` | ✅ | ✅ |
| T4.4 ✅ | grilling: explicit rounds and one-question modes, explicit stateful and stateless routes, first glossary entry possible, no unattended interview | T1.4 | `python scripts/check.py --contracts T4.4` | ✅ | ✅ |
| T4.5 ✅ | git-workflow-and-versioning: contradicted paragraphs edited in place; the repository guards are offered beside the upstream hook | T1.4 | `python scripts/check.py --contracts T4.5` | ✅ | ✅ |

- 📝 Note: the approved plan's T4.1 also says the app tool notes are reachable from dispatch and finishing; that is part of T4.1.

#### 🔎 OA-P5. Hidden or lost capabilities ![Done](https://img.shields.io/badge/-done-brightgreen)

📝 Approved by user on 2026-12-30 (GO). Tasks below are locked.

| ID / Status | Task and Acceptance Criteria | Dependencies | Focused Verification | Code Changes | Verified |
|---|---|---|---|---|---|
| T5.1 ✅ | New skill diagnosing-sessions: SuperPowers baseline, model-invocable, report-only, with guide entry, routing requests and contract; retro points to it | T1.4 | `python scripts/check.py --contracts T5.1` | ✅ | ✅ |
| T5.2 ✅ | react-doctor: changed-only, contextual, design, runtime-trace, explain, baseline and CI modes plus trace privacy, pinned version, flags checked | T1.4 | `python scripts/check.py --contracts T5.2` | ✅ | ✅ |
| T5.3 ✅ | Discovery: AGENTS.md writing reaches writing-skills, phase-boundary guide linked, chat feedback counts for receiving review, descriptions say when | T1.4 | `python scripts/check.py --contracts T5.3` | ✅ | ✅ |
| T5.4 ✅ | brainstorming: quick change and explicit brainstorm beat the spec route, idea-only output allowed, one spec path | T1.4 | `python scripts/check.py --contracts T5.4` | ✅ | ✅ |
| T5.5 ✅ | Guide and router show wayfinder, decisions, tickets, build; a direct request for tickets goes to to-tickets | T1.4 | `python scripts/check.py --contracts T5.5` | ✅ | ✅ |
| T5.6 ✅ | Routing misses: descriptions and boundaries for the audited pairs and the nine clusters, checked with new held-back requests | T1.6 | `python scripts/evals.py --held` | ✅ | ✅ |
| T5.7 ✅ | External actions ask first: wayfinder branch push, handoff launch with time-stamp and live-state recheck | T1.4 | `python scripts/check.py --contracts T5.7` | ✅ | ✅ |

- 📝 Note: the approved plan's T5.3 also says clearly independent review items proceed while an unclear one waits; that is part of T5.3.

#### 🧹 OA-P6. Corrections ![Done](https://img.shields.io/badge/-done-brightgreen)

📝 Approved by user on 2026-12-30 (GO). Tasks below are locked.

| ID / Status | Task and Acceptance Criteria | Dependencies | Focused Verification | Code Changes | Verified |
|---|---|---|---|---|---|
| T6.1 ✅ | ADR folder and format agree, spec paths resolve when installed, "Three phases" removed, idea script path fixed | T1.2 | `python scripts/check.py --contracts T6.1` | ✅ | ✅ |
| T6.2 ✅ | Examples: object shape kept, dialog and checkbox labelled, axe tags match the standard, shoehorn is a dev dependency, pr title rule | T1.2 | `python scripts/check.py --contracts T6.2` | ✅ | ✅ |
| T6.3 ✅ | setup-ts-deep-modules describes its five rules and the type-only exception | T1.2 | `python scripts/check.py --contracts T6.3` | ✅ | ✅ |
| T6.4 ✅ | prototype rebuild rule, research in-session fallback, browser limit stated, ticket claim advisory, render-graphs runs alone, test replacement respects repo rules | T1.2 | `python scripts/check.py --contracts T6.4` | ✅ | ✅ |
| T6.5 ✅ | Writing fragments only: a named stage beats file presence | — | `python scripts/check.py --contracts T6.5` | ✅ | ✅ |
| T6.6 ✅ | Worktrees branch before any commit and confirm a descendant base; finishing checks legacy folders and ignored files; dispatching has one threshold and isolated writers | T1.2 | `python scripts/check.py --contracts T6.6` | ✅ | ✅ |
| T6.7 ✅ | Chunked reading covers a set of shorter files; a decision on the old encoding engine's portable parts is applied | — | `python scripts/check.py --contracts T6.7` | ✅ | ✅ |
| T6.8 ✅ | Operations: all version targets verified together, release as one transaction with rollback, one SSH runner contract, fan-out with per-server status, debug builds skip release, upstream evidence entry point named | — | `python scripts/check.py --contracts T6.8` | ✅ | ✅ |
| T6.9 ✅ | Docs: dependency promise matches behaviour, private-overlay replacement documented, generic note on private skills, manual skills and guides explained | T2.1 | `python scripts/check.py --contracts T6.9` | ✅ | ✅ |

#### 📏 OA-P7. Size and recovery ![Done](https://img.shields.io/badge/-done-brightgreen)

📝 Approved by user on 2026-12-30 (GO). Tasks below are locked.

| ID / Status | Task and Acceptance Criteria | Dependencies | Focused Verification | Code Changes | Verified |
|---|---|---|---|---|---|
| T7.1 ✅ | The oversized skills put mode choice and recovery links first and load mode detail when used | T3.7, T4.1 | `python scripts/check.py --contracts T7.1` | ✅ | ✅ |
| T7.2 ✅ | Short start-up note with an install switch; on by default per app only if it passes 4 loading and 2 non-loading requests with and without it, otherwise off | T4.1 | `python -m unittest tests.test_install` | ✅ | ✅ |

#### 🧪 OA-P8. Behaviour tests ![Done](https://img.shields.io/badge/-done-brightgreen)

📝 Approved by user on 2026-12-30 (GO). Tasks below are locked.

| ID / Status | Task and Acceptance Criteria | Dependencies | Focused Verification | Code Changes | Verified |
|---|---|---|---|---|---|
| T8.1 ✅ | Held-back routing requests for every skill that has none | T5.1 | `python scripts/evals.py --held` | ✅ | ✅ |
| T8.2 ✅ | Upstream behaviour and collision cases that apply are ported as local fixtures after a licence check | T5.6 | `python -m unittest tests.test_behaviour` | ✅ | ✅ |
| T8.3 ✅ | Fixtures for the nine pressure cases and the listed operation cases | T3.7, T6.8 | `python -m unittest tests.test_behaviour` | ✅ | ✅ |

- 📝 Note: T8.4 (paid comparison runs) was rejected by the user on 2026-12-30 and is not a task.
- 📝 Note: an independent review on 2026-12-30, after the ticks, found cases that T0.1, T0.2, T2.1, T3.4, T3.7, T5.3, T5.5 and T7.2 did not cover (among them a project under temp deleted through Git Bash `/tmp`). They were fixed and re-verified with new receipts the same day.
- 📝 Note: WSL is not installed here, so the Linux side of T0.2 runs only where a Linux or macOS machine runs the tests.
- 📝 Note: two later audits showed that 19 tasks above were ticked while a part of them was still open: T0.3, T1.5, T1.6, T2.1, T2.2, T3.1, T3.4, T3.5, T3.7, T3.9, T3.10, T5.1, T6.5, T6.6, T6.8, T7.1, T7.2, T8.2 and T8.3. The restart below carries the open parts. The contracts that some verifications above name were replaced by ability lists, script tests and measured runs, and T5.2 (react-doctor) left this repository.

#### 🔁 RS. Restart of the merged skills ![In progress](https://img.shields.io/badge/-in%20progress-blue)

📝 Approved by user on 2026-12-30 ("dont stop at 2 skills … get over with every single skill"; the change of the two merge rules approved separately the same day). Tasks below are locked.

| ID / Status | Task and Acceptance Criteria | Dependencies | Focused Verification | Code Changes | Verified |
|---|---|---|---|---|---|
| RS-0.1 ⬜ | This section exists; the note names the 19 early ticks; no older task line changes | — | `git diff Tasks.md` | ✅ | ⬜ |
| RS-0.2 ⬜ | A merged skill is one hand-written text in sources/merged with an ability list; check.py stops when a source section has no place | — | `python scripts/check.py` | ✅ | ⬜ |
| RS-0.3 ⬜ | A comparison runner: same task, sealed folder, ours against the best source, judged blind | — | `python scripts/measure.py report OUT` | 🔄 | ⬜ |
| RS-0.4 ⬜ | The sources' own tests for the scripts we carry on run in our suite and are kept current by sync.py | — | `python tests/run_parallel.py test_upstream` | ✅ | ⬜ |
| RS-1.1 ⬜ | test-driven-development written new from its three sources | RS-0.2 | `python scripts/check.py` | ✅ | ⬜ |
| RS-1.2 ⬜ | code-review-and-quality written new from its four sources | RS-0.2 | `python scripts/check.py` | ✅ | ⬜ |
| RS-1.3 ⬜ | Both measured against the best source | RS-0.3 | `python scripts/measure.py report OUT` | 🔄 | ⬜ |
| RS-2.1 ⬜ | One true record of progress: no inherited progress, no completion without a commit, uncommitted work has a next state | — | `python tests/run_parallel.py test_workflow` | ✅ | ⬜ |
| RS-2.2 ⬜ | Cleanup names everything that would be lost, at the first and the last check and in parallel mode | — | `python tests/run_parallel.py test_workflow` | ✅ | ⬜ |
| RS-2.3 ⬜ | The installer reports and repairs damaged installs; Hermes and the Codex note survive a fault | — | `python tests/run_parallel.py test_install test_adapters` | ✅ | ⬜ |
| RS-2.4 ⬜ | Each app gets commands and reviewers in its own terms | — | `python tests/run_parallel.py test_install` | ✅ | ⬜ |
| RS-2.5 ⬜ | Release script, guard, fork protocol and private bot checker corrected | — | `python tests/run_parallel.py test_release` and `test_guards` | ✅ | ⬜ |
| RS-2.6 ⬜ | check.py finds unknown skills and missing files in side files too | — | `python tests/run_parallel.py test_build` | ✅ | ⬜ |
| RS-3.1 ⬜ | writing-plans, spec-driven-development, brainstorming, grilling written new and measured | RS-0.2, RS-0.3 | `python scripts/measure.py report OUT` | 🔄 | ⬜ |
| RS-3.2 ⬜ | executing-plans, subagent-driven-development with parallel mode, and the commands build, spec, plan, review, test, ship written new and measured | RS-2.1 | `python scripts/measure.py report OUT` | 🔄 | ⬜ |
| RS-3.3 ⬜ | diagnosing-bugs, verification-before-completion, git-workflow-and-versioning written new and measured | RS-0.2, RS-0.3 | `python scripts/measure.py report OUT` | 🔄 | ⬜ |
| RS-3.4 ⬜ | using-agent-skills, context-engineering, handoff, ea written new and measured | RS-0.2, RS-0.3 | `python scripts/measure.py report OUT` | 🔄 | ⬜ |
| RS-3.5 ⬜ | constraint-driven-development, security-and-hardening written new and measured | RS-0.2, RS-0.3 | `python scripts/measure.py report OUT` | 🔄 | ⬜ |
| RS-3.6 ⬜ | documentation-and-adrs, writing-skills, article-writing written new and measured | RS-0.2, RS-0.3 | `python scripts/measure.py report OUT` | 🔄 | ⬜ |
| RS-4.1 ⬜ | Every skill can start by itself in every app; the lock is an option | — | `python tests/run_parallel.py test_build test_install` | ✅ | ⬜ |
| RS-4.2 ⬜ | Finding the right skill is measured with a small model over all requests; the word score blocks nothing | — | `evals/results/README.md` | 🔄 | ⬜ |
| RS-4.3 ⬜ | Single faults corrected in kept skills: diagnosing-sessions, wayfinder, finishing, incremental, dispatching | — | `python scripts/check.py` | ✅ | ⬜ |
| RS-5.1 ⬜ | A fresh reviewer who did not write the texts tries to break them; findings count with a failing case | all above | review report | ⬜ | ⬜ |
| RS-5.2 ⬜ | A results table for all measured skills, losses included; the README claims only what it shows | RS-5.1 | `evals/results/README.md` | ⬜ | ⬜ |
| RS-5.3 ⬜ | Tasks ticked after the review; the commit is shown to the user | RS-5.2 | `python tests/run_parallel.py` | ⬜ | ⬜ |

- 📝 Note: `ea` is no merged skill any more: its second source was the same text under its earlier name. `diagnosing-sessions` was written new as well, although it has one source, because that text was made for another product.
