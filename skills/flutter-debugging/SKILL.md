---
name: flutter-debugging
description: "Finds and fixes Dart and Flutter runtime errors and layout failures. Use when a Flutter or Dart app crashes, shows a red error screen or yellow and black overflow stripes, or reports RenderFlex overflowed, unbounded height or width, incorrect use of ParentDataWidget, null type errors, LateInitializationError, Bad state, setState after dispose, or an isolate error."
---

# Flutter Debugging

## Overview

Read the first error, reproduce it, and fix it where the bad value or constraint starts. Later errors are usually consequences. For a bug whose cause is not clear from the error, use `diagnosing-bugs`.

## When to Use

- An exception, crash or red error screen in a Dart or Flutter app
- Overflow stripes or a widget that does not appear
- Errors after an `await`, or from an isolate

**When NOT to use:** compile errors and analyzer warnings (`dart-code-quality`), or package version conflicts (`dart-dependency-management`).

## The Process

### Step 1: Capture the first error

Run in debug mode and read the console from the top. Note the exception type, the message, and the first stack line that belongs to the app. Ignore "RenderBox was not laid out": it follows from an earlier error. If a Dart or Flutter MCP server is connected, use it to read runtime errors and the widget tree.

### Step 2: Reproduce it

Find the smallest action that triggers it every time. If possible, write a failing test now. It becomes the proof of the fix.

### Step 3: Match the cause

**Layout.** In Flutter, constraints go down, sizes go up, and the parent sets the position. Most layout errors mean that a child received no limit, or asked for more than its limit.

| Message | Cause | Usual fix |
|---|---|---|
| `RenderFlex overflowed` | A child of a `Row` or `Column` is too large | `Expanded` or `Flexible` around the child, or scrolling when the content is genuinely long |
| `Vertical viewport was given unbounded height` | A `ListView` inside a `Column` | `Expanded` around the list, or a `SizedBox` with a real height |
| `InputDecorator ... cannot have an unbounded width` | A `TextField` inside a `Row` | `Expanded` around the field |
| `Incorrect use of ParentDataWidget` | `Expanded` outside a `Row`, `Column` or `Flex`, or `Positioned` outside a `Stack` | Make it a direct child of the right parent |

**Runtime.**

| Error | Cause | Usual fix |
|---|---|---|
| `type 'Null' is not a subtype of ...` | An unchecked cast or `!` on missing data | Validate where the data enters the app |
| `LateInitializationError` | A `late` field read before it was set | Set it in the constructor or `initState`, or make it nullable |
| `Bad state: No element` | `.first` or `.single` on an empty list | `.firstOrNull`, and handle the empty case |
| `Stream has already been listened to` | A second listener on a single-listener stream | Share one subscription, or use `asBroadcastStream()` |
| `Concurrent modification during iteration` | A collection changed while being looped over | Loop over a copy, or collect the changes and apply them afterwards |
| `setState() called after dispose()` | Work finished after the widget was removed | Check `mounted` after `await`, and cancel timers and subscriptions in `dispose` |
| `Illegal argument in isolate message` | An object that cannot be sent, often captured by a closure | Send plain data to a top-level or static function |

### Step 4: Fix the source

- Correct the value or constraint where it goes wrong, not where the exception appears.
- After an `await`, guard before touching the widget:

  ```dart
  final profile = await repository.load();
  if (!mounted) return;
  setState(() => _profile = profile);
  ```

- Never hide an error with an empty `catch`. Catch a specific exception and show or report it.
- Do not silence an overflow with a fixed size. It returns on the next screen size or with larger text.

### Step 5: Confirm

Reload the app and repeat the steps from Step 2. Hot reload keeps old state, so use a hot restart after changing `initState`, `main` or static fields. For layout fixes, also check a smaller window and larger text.

## Example: a list inside a column

```dart
Column(
  children: [
    const Text('Header'),
    Expanded(
      child: ListView.builder(
        itemCount: items.length,
        itemBuilder: (context, index) => ListTile(title: Text(items[index])),
      ),
    ),
  ],
)
```

Without `Expanded`, the column offers the list unlimited height and the layout fails.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "I'll wrap it in try/catch" | The error is now silent and the data is still wrong. |
| "A scroll view will stop the overflow" | It can also create unbounded height. Find out which constraint is wrong first. |
| "The red screen is gone, so it is fixed" | Repeat the original steps after a restart. |

## Red Flags

- An empty `catch` block
- A `!` added to satisfy the compiler
- `shrinkWrap: true` on a long list to make an error go away
- A fix without a way to reproduce the problem

## Verification

- [ ] The original steps no longer cause the error
- [ ] The console shows no new exceptions
- [ ] A test covers the failure
- [ ] Layout fixes hold at a smaller size and with larger text
