---
name: dart-code-quality
description: "Configures strict Dart static analysis and linting, fixes analyzer findings, and refactors branching to Dart 3 patterns, sealed classes and switch expressions. Use when setting up analysis_options.yaml, clearing dart analyze warnings, applying dart fix, tightening types, or simplifying nested if/else, type checks and JSON parsing in Dart or Flutter code."
---

# Dart Code Quality

## Overview

Let the analyzer catch what it can, and write code whose types make mistakes visible. Fix the cause of a finding before considering an exception.

## When to Use

- Creating or tightening `analysis_options.yaml`
- Clearing `dart analyze` errors, warnings or lints
- Replacing nested conditions or type checks with patterns
- Modelling a fixed set of variants, or validating JSON structure

**When NOT to use:**

- The app throws while running: use `flutter-debugging` or `diagnosing-bugs`
- General simplification that is not specific to Dart: use `code-simplification`

## The Process

### Step 1: Configure the analyzer

Put `analysis_options.yaml` at the package root:

```yaml
include: package:lints/recommended.yaml   # Flutter: package:flutter_lints/flutter.yaml

analyzer:
  exclude:
    - "**/*.g.dart"
    - "lib/generated/**"
  language:
    strict-casts: true
    strict-inference: true
    strict-raw-types: true

linter:
  rules:
    use_super_parameters: true

formatter:
  page_width: 80
```

- The included package must be a dev dependency.
- Inside one `rules:` block, use either a map (`rule: true`) or a list (`- rule`), never both. Use a map to override included rules.
- In an existing project, turn on the strict options one at a time so that each change stays reviewable.

### Step 2: Record the starting point

```bash
dart analyze
```

Note the number of issues and run the tests. You need both to show that a clean-up changed nothing else.

### Step 3: Apply automatic fixes

```bash
dart fix --dry-run
dart fix --apply
dart format .
```

Read the dry run before applying it. Keep these mechanical edits in their own commit.

### Step 4: Fix the rest by hand

| Finding | Preferred fix |
|---|---|
| Implicit cast from `dynamic` | Validate with a pattern and give the value a type |
| Missing type argument | Write it: `List<String>`, `Map<String, int>` |
| Invalid override | Return the same type or a narrower one, and accept the same parameters or wider ones. Use `covariant` only when callers guarantee the type |
| Unawaited future | `await` it, or call `unawaited()` when ignoring it is intended |

### Step 5: Refactor branching to patterns where it helps

| Situation | Use |
|---|---|
| Choosing a value | `switch` expression |
| Running statements | `switch` statement |
| A closed set of variants | `sealed` class with object patterns |
| Validating and unpacking JSON | `if (data case {'id': final int id})` |
| Returning several values | Record, unpacked with `final (a, b) = f();` |
| Checking the type of one variable | Plain `is`. A pattern adds nothing here |

```dart
sealed class LoadState {}
class Loading extends LoadState {}
class Loaded extends LoadState {
  Loaded(this.items);
  final List<String> items;
}
class Failed extends LoadState {
  Failed(this.message);
  final String message;
}

String describe(LoadState state) => switch (state) {
      Loading() => 'Loading',
      Loaded(:final items) => '${items.length} items',
      Failed(:final message) => 'Failed: $message',
    };
```

Do not add a `_` case to a switch over a sealed class. Without it, the compiler reports every place that needs updating when a variant is added. See the [pattern reference](references/patterns.md) for syntax and more examples.

### Step 6: Suppress only as a last resort

```dart
// The generated API requires this name.
// ignore: non_constant_identifier_names
final user_id = 1;
```

Use `// ignore_for_file:` only for generated or vendored files. Always state the reason.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "I'll ignore this lint for now" | An unexplained ignore stays for years. Fix it or write the reason. |
| "A `_` case keeps it compiling" | It also hides the new variant the compiler would have reported. |
| "`as` is fine, the server always sends that" | The first unexpected response becomes a crash. Validate it. |
| "It is only a refactor, the tests can wait" | Changed evaluation order and null handling are common refactoring bugs. |

## Red Flags

- New `// ignore:` comments without a reason
- Rules removed or severities lowered to get a clean result
- Behaviour changes mixed into a formatting or lint commit
- `dynamic` passed between functions
- Nested patterns that are harder to read than the code they replaced

## Verification

- [ ] `dart analyze` output is shown and reports no issues
- [ ] `dart format --output=none --set-exit-if-changed .` passes
- [ ] The existing tests pass without being changed
- [ ] No rule was disabled without the user's agreement
- [ ] Every new suppression has a reason beside it
