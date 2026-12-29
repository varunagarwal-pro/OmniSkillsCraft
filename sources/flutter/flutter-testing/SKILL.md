---
name: flutter-testing
description: "Writes Flutter widget tests and integration tests: finding widgets, simulating taps, typing and scrolling, and running complete user flows on a device, emulator or browser. Use when testing a Flutter screen or widget, automating an end-to-end flow, measuring scrolling performance, or fixing flaky or timed-out Flutter tests."
---

# Flutter Testing

## Overview

Test what the user sees and does. Use the smallest test that can prove the behaviour, and keep integration tests for the few flows that matter most.

## When to Use

| Behaviour | Test type | Location |
|---|---|---|
| Logic without widgets | Unit test: use `dart-testing` | `test/` |
| One widget or screen | Widget test | `test/` |
| A flow across screens, plug-ins or the platform | Integration test | `integration_test/` |

For the method behind writing the test first, use `test-driven-development`.

## The Process

### Step 1: Write the widget test

```dart
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:my_app/todo_list.dart';

void main() {
  testWidgets('adds a task', (tester) async {
    await tester.pumpWidget(const MaterialApp(home: TodoList()));
    expect(find.text('Buy milk'), findsNothing);

    await tester.enterText(find.byType(TextField), 'Buy milk');
    await tester.tap(find.byTooltip('Add task'));
    await tester.pump();

    expect(find.text('Buy milk'), findsOneWidget);
  });
}
```

Wrap the widget in what it needs: usually `MaterialApp`, plus providers with fake services. Do not use the real network.

### Step 2: Find widgets the way a user would

Prefer, in this order: visible text, semantic label or tooltip, `Key`, widget type. Finding by type breaks as soon as a second widget of that type appears.

### Step 3: Rebuild after each action

| Situation | Call |
|---|---|
| A state change | `await tester.pump()` |
| An animation or route transition | `await tester.pumpAndSettle()` |
| An animation that never ends, such as a spinner | `await tester.pump(const Duration(milliseconds: 300))` |
| An item further down a list | `await tester.scrollUntilVisible(finder, 300)` |

`pumpAndSettle` waits until nothing is moving. With an endless animation on screen it fails with a timeout.

### Step 4: Cover the states

Test loading, data, empty and error, not only success. Use a golden test (`matchesGoldenFile`) only when appearance is the requirement, and generate the images on one operating system.

### Step 5: Add an integration test for a critical flow

See [integration tests](references/integration-tests.md) for set-up, commands, device farms and performance profiling. Before writing one, walk through the flow in the running app. If a Dart or Flutter MCP server is connected, use it to inspect the widget tree.

### Step 6: Prove the test

Break the behaviour on purpose, see the test fail, then restore it.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "`pumpAndSettle` everywhere is simpler" | It hides missing loading states and hangs on endless animations. |
| "A short delay fixes the flaky test" | It will flake again on a slower machine. Pump until the condition holds. |
| "The integration test covers it all" | It is slow and cannot say which part broke. Add the widget test too. |

## Red Flags

- An assertion straight after an action, with no pump
- `Future.delayed` or a fixed sleep in a test
- Finding by position, such as `find.byType(Text).at(3)`
- A failing golden image updated without looking at it

## Verification

- [ ] The test fails when the behaviour is broken
- [ ] `flutter test` passes for the whole project
- [ ] The integration flow passes on a real device or emulator
- [ ] No test depends on another, on real time or on the real network
