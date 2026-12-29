# Test coverage

## Flutter project

```bash
flutter test --coverage
```

This writes `coverage/lcov.info`.

## Dart package

```bash
dart pub add dev:coverage
dart run coverage:test_with_coverage
```

This runs the tests and writes `coverage/coverage.json` (raw) and `coverage/lcov.info` (report). In a workspace with several packages, name the test folders:

```bash
dart run coverage:test_with_coverage -- pkgs/foo/test pkgs/bar/test
```

## Manual collection

For branch or function coverage, `dart run coverage:test_with_coverage --branch-coverage --function-coverage` is enough. Collect by hand only when you need control over the VM service. Run the first command in the background or in a second terminal:

```bash
dart run --pause-isolates-on-exit --disable-service-auth-codes --enable-vm-service=8181 test
```

```bash
dart run coverage:collect_coverage --wait-paused --uri=http://127.0.0.1:8181/ -o coverage/coverage.json --resume-isolates --function-coverage
```

```bash
dart run coverage:format_coverage --packages=.dart_tool/package_config.json --lcov -i coverage/coverage.json -o coverage/lcov.info --check-ignore
```

`--disable-service-auth-codes` removes the protection from the VM service. Use it only on your own machine or in an isolated build job.

## Exclude code

| Scope | Comment |
|---|---|
| One line | `// coverage:ignore-line` |
| A block | `// coverage:ignore-start` and `// coverage:ignore-end` |
| A file | `// coverage:ignore-file` |

`format_coverage` honours these comments only with `--check-ignore`. Reserve them for generated or unreachable code and state the reason beside them.

## A file is missing from the report

Only files that a test loads are counted. Import the file in a test so that it appears, even if nothing in it is covered yet.
