---
name: git-workflow-and-versioning
description: "Git workflow and versioning: commits, commit messages, branches, merge conflicts, pull requests, release tags, version numbers and changelogs. Use when committing, splitting changes into clean commits, resolving conflicts, pushing, writing a changelog entry for a diff, cutting or versioning a release, or adding git safety hooks."
---

# Git Workflow and Versioning

Commits are save points, branches are places to try things, and the history is documentation. Used well, no work is ever lost and every change can be understood and undone.

## Before you change anything in Git

- **Commit only when the user or the project allows it. Push only when they ask for it.** Permission for one is not permission for the other, or for the next one.
- **Look first:** `git status --short --untracked-files=all` and `git branch --show-current`. Preserve changes you did not make. Commit only authorized changes. For a requested clean working tree, follow the parking procedure below.
- **Never commit to `main` or `master` directly,** unless the user says so.
- **What cannot be undone needs a yes each time:** `reset --hard`, `clean`, `checkout .`, `restore .`, `branch -D`, a force push, removing a worktree. Name what would be lost. To undo your own work, restore your own files: `git restore <file>`.
- **Never force-push a shared branch.** On your own, `--force-with-lease`.

### Prepare the original working tree for a branch switch

A request to leave this working tree clean so the user can switch branches authorizes reversible local parking of the changes that keep it dirty, within the stated scope. Keep unrelated work out of the commit. Respect any instruction to leave files or staged entries in place, and any project rule requiring separate approval. If an excluded change prevents a clean tree, report the path and the decision needed. A separate clean worktree is useful when isolation is the goal and the original tree may remain dirty.

After any authorized commit, record the branch and full HEAD SHA. Inspect `git diff --cached --name-status` and `git diff --name-status` separately and list untracked files individually from `git status --short --untracked-files=all`. Name the paths and layers you will park. Git's path-limited stash still captures the entire index in its second parent. If any staged entry is outside the authorized scope, skip that stash and report the blocker. Leave ignored files outside the stash. If Git's filters or line-ending conversion could change a file's bytes, keep a byte-for-byte local copy outside the working tree before parking it.

Use only the approved literal paths in the stash. For example, run this from the repository root if both layers of `report.py` and the untracked `notes.txt` were authorized:

```bash
if git diff --cached --quiet -- . ':(top,exclude,literal)report.py' ':(top,exclude,literal)notes.txt'; then
  git stash push --include-untracked -m "Park report and notes for branch switch" -- ':(top,literal)report.py' ':(top,literal)notes.txt' &&
    git rev-parse --verify refs/stash
else
  printf '%s\n' 'Cannot verify that all staged changes are in scope.' >&2
  exit 1
fi
```

Confirm the stash is new and verify its base and saved trees against the originals. The stash commit holds working versions, its second parent holds staged versions, and its optional third parent holds untracked files. Leave the named stash in place and record its full SHA so later changes to stash order do not affect recovery. On a disposable checkout of the base, run `git stash apply --index <saved-SHA>` and compare the recovered index and file bytes. Then check the original tree with `git status --porcelain=v1 --untracked-files=all` and confirm any unparked changes still exist. Report the status, branch, base, SHA and recovery command. If retention beyond the stash lifetime is required by the user or repository, pin it with `git update-ref refs/omniskillscraft/parking/<unique-name> <saved-SHA> ""`. The empty old value prevents overwriting a ref. Report the full recovery ref name and say that it keeps the stash reachable after an explicit drop. If the user also asked you to switch branches, use `git switch --no-overwrite-ignore <target>` so an ignored file cannot be silently replaced.

For the parking verification above, clean up only the disposable checkout and scratch paths you created. Preserve the project's existing ignored directories and the recorded recovery state.

Verify the committed behavior as well as the parking result. Run an existing focused check or a focused assertion on the committed code and put the exact command and observed outcome in the handoff. Keep the recovery check and behavior check separate so a passing tree-status or stash check cannot stand in for a test of the fix.

## Commits

**One logical change for each commit,** and the project works after every one. Refactoring, formatting, a bug fix and a feature are four commits. About 100 changed lines is comfortable, 300 is acceptable for one change, 1,000 should be divided.

**Commit when a slice works,** not when the feature is finished: change, check, commit, next. A step that fails goes back to the last good one.

**Dividing a messy working tree**

1. Read the whole diff and list the separate intentions in it.
2. Order them so that every commit works: preparation and refactoring first, then the fix, then the feature.
3. Stage by file, or by hunk: `git add -p`. In a script, where that cannot be used: write the wanted hunks to a patch file and use `git apply --cached <patch>`.
4. Check that **this** state works without the rest. Run `bash "<loaded git-workflow-and-versioning skill directory>/scripts/verify-staged" <command> [args]` from the project. It records the tree Git would commit from the index and checks out the full tree in a fresh directory inside the project's `temp/`. Sparse checkout limits and intent-to-add files stay out of the calculation. The script runs the command after export succeeds and cleans up its own directory. Prepare any dependencies there with the project's approved setup.
5. At the end the tree is as it was, and nothing is left over: `git status`, and `git diff <start>` compared with the diff you began with.

**The message says why.** The diff already says what.

```
fix: reject e-mail addresses without a domain

Registration accepted "anna@", and the welcome mail then failed for good.
The check sits in the route, like the one for phone numbers.
```

First line: imperative, about 70 characters, understandable on its own. Follow the style of the project's history (`git log --oneline -20`); without one, use `feat`, `fix`, `refactor`, `test`, `docs` or `chore`. Never "update", "misc" or "phase 1".

**Before every commit**

```bash
git diff --staged                  # is this really what should go in?
git diff --staged -i -G'password|secret|api_key|token' --name-only     # any name listed: look inside
```

Then run the checks the project asks for. Stage approved paths by name and inspect the index before committing. Include authorized lockfile and migration changes. Keep secrets, local editor settings and generated build output out of commits. When organizing supplied edits into commits, preserve the total change set and verify the final tree against the supplied content. Keep ignore rules as part of the existing repository policy. If a check creates scratch files, use project-local temporary storage and remove your own scratch after verification. To run checks automatically, see `constraint-driven-development`.

## Branches

Keep `main` ready to release. Work on short-lived branches, one purpose each, merged within a few days; half-finished features go behind a switch rather than onto a branch that lives for weeks. A project with another model keeps its own. Names: `feature/…`, `fix/…`, `chore/…`, `refactor/…`, or the project's pattern. Delete a branch after it is merged.

Two things at once: `using-git-worktrees`. A branch is finished: `finishing-a-development-branch`. The text of a pull request: `pr`.

## Merge conflicts

1. See both sides and **why** each was made: `git log --merge -p`, and the request behind them.
2. Keep both intentions. Never take one side of a whole file unread.
3. If the two contradict each other, ask. It is a decision and not a text problem.
4. Look for leftovers: `git diff --check` and a search for `<<<<<<<`. Then run the tests, and only then commit.
5. Lost? `git merge --abort`, or `git rebase --abort`, returns to the start.

## Finding things in the history

```bash
git bisect run <command that fails on the bug>       # which commit broke it
git log -S'functionName' --oneline                   # when was this added or removed
git blame -L 40,60 src/task.ts                       # who last changed these lines, and in which commit
git log --oneline <last release>..HEAD               # what is new since then
```

For output that a script reads, use the stable formats in `references/agent-first-clis.md`.

## Versions

As soon as somebody else uses your code, the version is a promise. `MAJOR.MINOR.PATCH`:

| Part | When |
|---|---|
| **MAJOR** | Users have to change something |
| **MINOR** | Something new, and everything old still works |
| **PATCH** | A repair, and everything else stays the same |

Judge by what users can notice, not by the size of the diff. A "patch" that changes a behaviour they rely on is a major version. In doubt it is a breaking change.

**One source for the number.** Where the project keeps it in a file, that file decides, and the tag gets the same number. Where it does not, derive the version from the tag. File, tag, changelog and built artefact always agree.

```bash
git tag -a v1.4.0 -m "Release 1.4.0"
```

A tag is never moved after it was published. Pushing it can start a release, so it needs a yes.

## Changelog

Written for the people who use it, not a list of commits. Newest first, grouped as Added, Changed, Fixed, Deprecated, Removed, Security. Each entry says what is different **for them**. Write it together with the change.

```markdown
## [1.4.0] - 2026-06-12
### Added
- Import tasks from a CSV file
### Fixed
- Due dates of repeating tasks no longer move by a day when the clocks change
### Deprecated
- `GET /v1/tasks/all`. Use `GET /v1/tasks` with paging. It will be removed in 2.0
```

A breaking change also needs a note on how to move over (`deprecation-and-migration`). Releasing to users: `shipping-and-launch`.

## After a change, say what you did

What changed, by file; what you noticed and **left alone**, and why; what worries you. This shows wrong assumptions early.

## Blocking dangerous commands

Rules can be forgotten, hooks cannot.

- **OmniSkillsCraft's guards** (`install.py --guards`) ask before a commit, a push, a delete and other risky steps, in the apps that can run such a hook.
- **A harder block, for Claude Code only,** refuses every push and every destructive command: [references/git-guardrails.md](references/git-guardrails.md). Adjust its list first.

## Excuses

| Excuse | Reality |
|---|---|
| "I'll commit when it is finished" | Then it cannot be reviewed, found or undone in parts |
| "I'll split it later" | It gets harder with every line |
| "The message does not matter" | It is what you read in a year when it breaks |
| "Only a small fix, so a patch" | Ask what users notice |
| "We write the changelog at release time" | By then nobody remembers the effect |
| "These changes are in the way" | Identify their owner and scope before committing or parking them |
