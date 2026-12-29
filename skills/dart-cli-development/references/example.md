# Command-line example

## Entry point with a subcommand

```dart
// bin/cli.dart
import 'dart:io';

import 'package:args/command_runner.dart';

class CountCommand extends Command<int> {
  CountCommand() {
    argParser.addOption('path', abbr: 'p', help: 'File to read (required).');
    argParser.addFlag('verbose', abbr: 'v', help: 'Show details.', negatable: false);
  }

  @override
  String get name => 'count';

  @override
  String get description => 'Count the lines in a file.';

  @override
  Future<int> run() async {
    final path = argResults!.option('path') ?? usageException('Missing --path.');
    if (argResults!.flag('verbose')) stderr.writeln('Reading $path');
    final lines = await File(path).readAsLines();
    stdout.writeln(lines.length);
    return 0;
  }
}

Future<void> main(List<String> args) async {
  final runner = CommandRunner<int>('mytool', 'Small file utilities.')
    ..addCommand(CountCommand());
  try {
    exitCode = await runner.run(args) ?? 0;
  } on UsageException catch (error) {
    stderr.writeln(error);
    exitCode = 64;
  } on FileSystemException catch (error) {
    stderr.writeln('Cannot read ${error.path}: ${error.osError?.message ?? error.message}');
    exitCode = 1;
  }
}
```

`option()` and `flag()` need `args` 2.5 or newer. In older versions, use `argResults!['path'] as String`.

Do not use `mandatory: true` here: a missing option would then throw `ArgumentError` when it is read, and not end with exit code 64.

## Process test

```dart
// test/cli_test.dart
import 'package:test/test.dart';
import 'package:test_descriptor/test_descriptor.dart' as d;
import 'package:test_process/test_process.dart';

void main() {
  test('count prints the number of lines', () async {
    await d.file('notes.txt', 'one\ntwo\n').create();

    final process = await TestProcess.start(
      'dart',
      ['run', 'bin/cli.dart', 'count', '--path', d.path('notes.txt')],
    );

    await expectLater(process.stdout, emits('2'));
    await process.shouldExit(0);
  });

  test('an unknown command is a usage error', () async {
    final process = await TestProcess.start('dart', ['run', 'bin/cli.dart', 'nope']);
    await process.shouldExit(64);
  });
}
```

Add the packages with `dart pub add args dev:test dev:test_process dev:test_descriptor`.
