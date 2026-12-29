# Migrating to package:checks

## Process

1. Run the suite and note the number of passing tests.
2. Add the package: `dart pub add dev:checks`.
3. In each file, replace `import 'package:test/test.dart';` with:

   ```dart
   import 'package:checks/checks.dart';
   import 'package:test/scaffolding.dart';
   ```

   To convert a file gradually, also import `package:test/expect.dart` until the last `expect` is gone. Removing it then turns every missed `expect` into a compile error.
4. Convert the assertions using the table below.
5. Run `dart analyze`, then the tests. The number of tests must be the same as in step 1.
6. Remove `matcher` from `pubspec.yaml` if it is listed there.

## Conversions

| `expect` | `check` |
|---|---|
| `expect(a, b)` or `expect(a, equals(b))` | `check(a).equals(b)` |
| `expect(list, [1, 2])` | `check(list).deepEquals([1, 2])` |
| `expect(a, isA<Map>())` | `check(a).isA<Map>()` |
| `expect(list.length, 1)` | `check(list).length.equals(1)` |
| `expect(text, startsWith('a'))` | `check(text).startsWith('a')` |
| `expect(user.name, 'Ann')` | `check(user).has((u) => u.name, 'name').equals('Ann')` |

`equals` on a collection compares identity, not contents. Use `deepEquals`.

Several expectations on one value:

```dart
check('foo,bar,baz')
  ..contains('foo')
  ..not((it) => it.startsWith('bar'))
  ..endsWith('baz');
```

Futures and streams. Always `await` these:

```dart
await check(Future.value(10)).completes((it) => it.equals(10));
await check(Future<void>.error('oh no')).throws<String>((it) => it.equals('oh no'));

final output = StreamQueue(Stream.fromIterable(['Ready', 'Go']));
await check(output).emitsThrough((it) => it.equals('Ready'));
```

`StreamQueue` comes from `package:async`.

The package is still changing. If a name above does not compile, check the documentation of the installed version.
