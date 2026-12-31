---
description: "Check a change for release with three reviewers at once, then decide go or no-go"
disable-model-invocation: true
---

Load the `shipping-and-launch` skill.

$ARGUMENTS

`/ship` prepares the decision. It releases nothing: deploying, publishing, merging and pushing need the user's yes afterwards.

## 1. What is being shipped

Name the exact commit, and the range since the last release or the main branch. Uncommitted work is not shipped: say so and ask. Every report below is about this commit.

## 2. Three reviews at the same time

Start three helper agents **in one step**, so that they run in parallel, each with an empty context, the range, the requirements, and the order to change nothing:

1. **`code-reviewer`**: correctness, readability, architecture, security, performance.
2. **`security-auditor`**: attack paths, OWASP Top 10, secrets, permissions, known holes in dependencies.
3. **`test-engineer`**: which behaviour has no test: normal use, limits, errors, things that happen at the same time.

They do not call each other, and they do not start further agents. If the user or the project has reviewers of these names, use theirs.

Only a change of at most 2 files and under 50 lines, that touches no sign-in, payment, data access or configuration, may go without these three.

## 3. Check these yourself

Tests and build on that commit; accessibility of changed pages (keyboard, screen reader, contrast); settings, migrations and switches for features; monitoring; README, decision records and changelog.

## 4. Decide

Merge the reports: one entry for each cause. Look at the code yourself before you call something a blocker.

```markdown
## Ship decision: GO | NO-GO, for commit <sha>

### Blockers
- <who found it, what, file:line>

### Should be fixed
### Risks the user accepts, and how they are contained

### Way back
- Trigger: <which signal>
- Steps: <exactly>
- Time needed: <target>

### Reports
<all three, in full or linked>
### Not checked
```

- An open Critical finding means NO-GO, unless the user accepts that risk in clear words.
- No GO without a way back.
- After a fix the commit has changed: have the changed part reviewed again, and run the tests again, before you say GO.

**No reviewer of that name in this app?** Read `persona-code-reviewer.md`, `persona-security-auditor.md`, `persona-test-engineer.md` in the `references` folder of the `shipping-and-launch` skill, do each review yourself in that role, one after the other, and say in your report that these reviews were not independent.
