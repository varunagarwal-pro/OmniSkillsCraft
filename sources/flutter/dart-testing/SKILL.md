---
name: dart-testing
description: "Writes, structures and runs Dart unit tests with package:test, generates mocks with Mockito, measures coverage, and migrates assertions to package:checks. Use when adding tests to Dart or Flutter logic, mocking an HTTP client, database or other service, producing an lcov coverage report or a coverage gate, or modernising expect() assertions."
---

# Dart Testing

## Overview

Test behaviour through public interfaces, keep every test independent, and replace only what is slow or outside your control. For the method behind writing the test first, use `test-driven-development`.

## When to Use

- Adding or fixing unit tests in a Dart package or in the non-widget code of a Flutter app
- Isolating code from an HTTP client, database, message broker or platform service
- Producing a coverage report or a coverage gate for continuous integration
- Moving a test suite from `expect()` to `package:checks`

**When NOT to use:** testing widgets or complete app flows. Use `flutter-testing`.

## The Process

### Step 1: Find the project's conventions

Read `pubspec.yaml` and one existing test. Follow the assertion library, mocking library and folder layout already in use.

| Project | Test library | Command |
|---|---|---|
| Dart package | `package:test` | `dart test` |
| Flutter app or package | `package:flutter_test` | `flutter test` |

### Step 2: Place the test

Mirror `lib/` under `test/` and end the file name with `_test.dart`. `lib/src/utils.dart` is tested in `test/src/utils_test.dart`. The runner ignores files without that suffix.

### Step 3: Write the test

```dart
import 'package:my_package/calculator.dart';
import 'package:test/test.dart';

void main() {
  group('Calculator', () {
    late Calculator calculator;

    setUp(() => calculator = Calculator());

    test('adds two numbers', () {
      expect(calculator.add(2, 3), equals(5));
    });

    test('rejects division by zero', () {
      expect(() => calculator.divide(1, 0), throwsArgumentError);
    });

    test('loads the remote value', () async {
      expect(await calculator.fetchRemoteValue(), greaterThan(0));
    });
  });
}
```

- Create shared objects in `setUp()` so no test depends on another. Release them in `tearDown()`.
- Mark asynchronous tests `async` and `await` the result. For errors from a `Future`, use `await expectLater(future, throwsA(...))`.
- Wait for the event you need. Do not add a delay to make a test stable.

### Step 4: Replace external services

Pass services in through the constructor, then substitute them in the test. Prefer a small hand-written fake. Use a generated mock when you need to verify an interaction or script several responses. See [mocking with Mockito](references/mocking.md).

### Step 5: Run the tests

Run the new test file first, then the whole suite. Integration tests live in `integration_test/`, which the default command skips: run them with `dart test integration_test`, or `flutter test integration_test` in a Flutter project.

### Step 6: Measure coverage when asked

See [coverage](references/coverage.md) for collecting, formatting and excluding code. Coverage shows which lines ran, not whether the assertions are useful.

### Step 7: Migrate assertions when asked

See [migrating to package:checks](references/checks-migration.md).

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "A short delay makes the async test stable" | It fails on a slower machine. Wait for the event. |
| "I'll mock the class I'm testing" | Then the test proves only that the mock works. |
| "I'll add `coverage:ignore` to reach the target" | That changes the number and leaves the risk. |
| "The migrated test passes, so it is equivalent" | A weaker assertion passes too. Compare what each one checks. |

## Red Flags

- Tests that pass only in a certain order
- A unit test that uses the real network
- An asynchronous expectation without `await`
- A hand-edited `.mocks.dart` file
- `thenReturn` used for a `Future` or `Stream`

## Verification

- [ ] The new test fails when the behaviour is broken
- [ ] The whole suite passes, twice in a row
- [ ] `dart analyze` reports no issues
- [ ] Generated mocks come from a clean `build_runner` run
- [ ] After a migration, the number of test cases is unchanged
- [ ] Every coverage exclusion has a reason
