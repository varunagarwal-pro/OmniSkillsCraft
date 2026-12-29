---
name: dart-dependency-management
description: "Audits, upgrades and resolves package versions in pubspec.yaml and pubspec.lock for Dart and Flutter. Use when dart pub get or flutter pub get fails with a version conflict, when packages are outdated, retracted or discontinued, when planning a major upgrade, or when making builds reproducible in continuous integration."
---

# Dart Dependency Management

## Overview

A Dart project uses exactly one version of each package, shared by everything that depends on it. A conflict means that no single version satisfies every constraint. Find the constraint that blocks the solution and change only that one.

## When to Use

- `pub get` or `pub upgrade` cannot resolve versions
- Checking for outdated, retracted or discontinued packages
- Upgrading one package, or many
- Making builds use exactly the versions that were tested

**When NOT to use:** replacing a library throughout a codebase. Use `deprecation-and-migration`.

In a Flutter project, use `flutter pub` in place of `dart pub` below.

## The Process

### Step 1: See the current state

```bash
dart pub outdated
```

| Column | Meaning |
|---|---|
| Current | The version in `pubspec.lock` |
| Upgradable | The newest version your constraints allow |
| Resolvable | The newest version that works with your other packages |
| Latest | The newest stable release |

### Step 2: Choose the smallest change

| Goal | Command |
|---|---|
| Upgrade one package within its constraint | `dart pub upgrade <package>` |
| Upgrade everything within the constraints | `dart pub upgrade` |
| Also raise the lower bounds in `pubspec.yaml` | `dart pub upgrade --tighten` |
| Move to a new major version | `dart pub upgrade --major-versions <package>` |

Take major versions one at a time and read the changelog of each before upgrading.

### Step 3: Resolve a conflict

1. Read the whole error. It names the packages and the constraints that disagree.
2. Run `dart pub deps` to see which dependency brings in the blocked package.
3. Try, in this order:
   - upgrade the package that holds the old constraint
   - widen your own constraint, if your code works with both versions
   - replace a package that is no longer maintained
4. Use `dependency_overrides` only as a temporary measure while waiting for a fix. Write the reason and a link beside it.

Do not delete `pubspec.lock` to make an error go away. That upgrades every package at once and hides which change mattered.

### Step 4: Replace a retracted version

Run `dart pub upgrade <package>`. If the retracted version stays, remove only that package's block from `pubspec.lock` and run `dart pub get`.

### Step 5: Check the result

```bash
dart analyze
dart test
```

Fix the breaking changes in the same commit as the upgrade that caused them.

## Constraint Rules

- Use caret constraints such as `^1.2.3`. They allow compatible updates and stop before the next breaking version. For versions below 1.0, `^0.3.1` stops before `0.4.0`.
- Never use `any`, except where the Flutter documentation tells you to (`intl` with `flutter_localizations`).
- Commit `pubspec.lock` for an application. For a published package, it is normally left out.
- In continuous integration, run `dart pub get --enforce-lockfile`. The build then fails if the lock file is out of date.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "An override fixes it" | It silences the check. The incompatibility appears when the app runs. |
| "I'll delete the lock file and start again" | Dozens of versions change, and you cannot tell which one broke the app. |
| "I'll upgrade everything together to save time" | One upgrade at a time is faster to debug. |

## Red Flags

- `dependency_overrides` without a reason
- `any` as a version
- A lock file with far more changes than the task needs
- A major upgrade without its changelog being read

## Verification

- [ ] `dart pub get` succeeds
- [ ] The `pubspec.lock` diff contains only the expected packages
- [ ] Analysis and tests pass
- [ ] No unexplained overrides remain
- [ ] The upgraded packages and any breaking changes are reported to the user
