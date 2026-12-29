# Dart pattern reference

Patterns need Dart 3.0 or newer. Check `environment: sdk:` in `pubspec.yaml`.

## Syntax

| Pattern | Example | Behaviour |
|---|---|---|
| Variable | `final name`, `String name` | Binds the value |
| Wildcard | `_` | Matches anything and binds nothing |
| Relational | `>= 18` | Compares with a constant |
| Logical-or | `1 \|\| 2` | Both sides must bind the same variables |
| Logical-and | `>= 0 && < 10` | The sides must not bind the same name |
| Null-check | `final x?` | Does not match when null |
| Null-assert | `final x!` | Throws when null |
| Cast | `final x as int` | Throws when the type is wrong |
| List | `[final a, ...final rest]` | Exact length unless it has a rest element |
| Map | `{'id': final int id}` | Needs these keys, ignores others |
| Record | `(final a, name: final b)` | Exact shape |
| Object | `Square(:final length)` | Checks the type and reads getters |

## Validate JSON

```dart
User parseUser(Object? json) => switch (json) {
      {'id': final int id, 'name': final String name} => User(id, name),
      _ => throw const FormatException('Unexpected user format'),
    };
```

## Match path segments

```dart
switch (uri.pathSegments) {
  case ['articles', final id]:
    showArticle(id);
  case ['articles', final id, 'comments', ...]:
    showComments(id);
  default:
    showNotFound();
}
```

## Guard with `when`

```dart
final price = switch (order) {
  Order(:final total, :final isMember) when isMember => total * 0.9,
  Order(:final total) => total,
};
```

## Swap and unpack

```dart
var (a, b) = ('left', 'right');
(b, a) = (a, b);

for (final MapEntry(:key, :value) in settings.entries) {
  print('$key = $value');
}
```

## Switch rules

- A `switch` expression must be exhaustive, and each case is a single expression.
- In a `switch` statement, a non-empty case ends by itself. An empty case shares the body of the next one.
- "Not exhaustively matched" means a variant is missing. Add a case for it.
