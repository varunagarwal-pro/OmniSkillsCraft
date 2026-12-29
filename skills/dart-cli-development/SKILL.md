---
name: dart-cli-development
description: "Builds, tests and compiles command-line tools in Dart with argument parsing, subcommands, correct exit codes and native executables. Use when creating a Dart command-line app or subcommand, adding flags or help text, testing a command-line process, or compiling Dart for Windows, macOS or Linux."
---

# Dart CLI Development

## Overview

A good command-line tool explains itself, fails clearly and can be used from a script. That means accurate help, errors on `stderr` and a non-zero exit code on every failure.

## When to Use

- Creating a command-line tool or automation utility in Dart
- Adding a subcommand, flag or option
- Testing a tool as a real process
- Compiling and distributing a native executable

**When NOT to use:** Flutter user interfaces, or a small throwaway script. For the latter use `reliable-scripting`.

## The Process

### Step 1: Create the structure

```bash
dart create -t cli <project_name>
```

| Path | Contents |
|---|---|
| `bin/` | The entry point only: parse arguments, call the library, set the exit code |
| `lib/src/` | The implementation, one file per command |
| `test/` | Unit and process tests |

### Step 2: Parse the arguments

Use `package:args`:

- one action: `ArgParser` with `addFlag` and `addOption`
- several actions, like `git`: `CommandRunner` with one `Command` class for each

Put options shared by all commands on the runner and the rest on their command. See the [complete example](references/example.md).

### Step 3: Handle errors and exit codes

| Situation | Exit code | Output |
|---|---|---|
| Success | 0 | Results on `stdout` |
| Wrong arguments (`UsageException`) | 64 | The message and usage on `stderr` |
| The operation failed | 1, or a documented code | A clear message on `stderr` |

- Set `exitCode` and return instead of calling `exit()`, so that output is flushed and cleanup runs. Never call `exit()` from library code.
- Let errors travel up to the entry point. Catch one lower down only if you can recover from it.
- Use `Chain.capture` from `package:stack_trace` when asynchronous stack traces are hard to follow.

### Step 4: Keep heavy work responsive

If the tool shows progress or handles several requests, move long processor-bound work into `Isolate.run()`. A tool that does one thing and exits usually does not need it.

### Step 5: Test it as a process

Test the logic with ordinary unit tests. For each command, also start the real process with `package:test_process` and check its output, exit code and the files it wrote. `package:test_descriptor` creates and checks temporary files. The [example](references/example.md) has a full test.

### Step 6: Compile

| Need | Command |
|---|---|
| Run during development | `dart run bin/cli.dart` |
| One self-contained executable | `dart compile exe bin/cli.dart -o build/cli` |
| Packages with native assets | `dart build cli` |
| Several tools sharing one runtime | `dart compile aot-snapshot`, run with `dartaotruntime` |

`dart compile` can build for Linux from another system, from Dart 3.8 for x64 and ARM64. It does not support packages with build hooks:

```bash
dart compile exe --target-os=linux --target-arch=x64 bin/cli.dart -o build/cli-linux-x64
```

Build the Windows and macOS executables on those systems.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "The error is printed, so exit code 0 is fine" | Scripts and build systems see success and carry on. |
| "The help text is obvious" | Run it. Help that names a command the user does not have is a bug. |
| "I tried it by hand" | That covers one path, once. Add a process test. |

## Red Flags

- `exit()` called inside library code
- Error messages on `stdout`
- An exception caught and ignored
- A command without a test

## Verification

- [ ] `--help` works for the tool and for each command, and matches what they do
- [ ] A wrong argument exits with 64 and shows the usage
- [ ] A failed operation exits with a non-zero code
- [ ] Formatting, analysis and tests pass
- [ ] The compiled executable was run, not only built
