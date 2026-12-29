---
name: reliable-scripting
description: "Writes Python, PowerShell and shell scripts that do not corrupt files, hang or act twice. Use when writing or running an automation script, a bulk edit or a one-off data fix, when an inline python -c or PowerShell command breaks on quoting, or when a script freezes while calling another program."
---

# Reliable Scripting

## Overview

Decide whether a script is needed. If it is, put it in a file, preview what it will change, set limits on anything that can hang, and check the result. Throwaway scripts delete the wrong files too.

## When to Use

- Automating a task, or editing many files at once
- Processing data that is too large to handle by hand
- Calling other programs from a script
- Fixing a script that hangs, fails on Windows or damages text

**When NOT to use:**

- Editing a few files. Use the agent's own editing tools
- Building a tool that others will install. Treat it as a project, with tests

## The Process

### Step 1: Choose the tool

1. The agent's own file tools, for reading, searching and editing.
2. A script the project already has.
3. A new script, in the language the project uses. Python is a good default because it behaves the same on every system.

### Step 2: Write it in a file

Put it in the project's temporary folder, not the repository root. Avoid long inline commands such as `python -c "..."`: each shell changes quotes, braces and `$` differently, and nobody can review or repeat the command.

### Step 3: Handle text explicitly

```python
import sys

for stream in (sys.stdout, sys.stderr):
    stream.reconfigure(encoding="utf-8")          # Windows consoles may use another encoding

with open("notes.md", encoding="utf-8", newline="") as f:      # newline="" keeps the line endings
    text = f.read()
with open("notes.md", "w", encoding="utf-8", newline="") as f:
    f.write(text)
```

- Let a decoding error stop the script. `errors="replace"` followed by a write permanently destroys the characters it could not read.
- Windows PowerShell 5 adds a byte-order mark and changes encodings by default. Write UTF-8 without one:

  ```powershell
  [System.IO.File]::WriteAllText($path, $text, [System.Text.UTF8Encoding]::new($false))
  ```

  `$path` must be absolute. .NET ignores `Set-Location`, so a relative path can write to another folder. For an existing file, use `(Resolve-Path -LiteralPath $path).ProviderPath`.

- Keep each file's existing line endings, unless changing them is the task.

### Step 4: Make changes safe

- Preview by default. Require an explicit flag, such as `--apply`, before writing or deleting.
- Print every file that will change, and the total.
- Resolve paths and confirm that each one is inside the intended folder before deleting or moving anything.
- Make a second run harmless.
- Write to a temporary file in the same folder, then rename it over the original. An interrupted run then leaves the original whole.

### Step 5: Call other programs without hanging

```python
import subprocess

result = subprocess.run(
    ["git", "status", "--short"],
    capture_output=True, text=True, encoding="utf-8",
    stdin=subprocess.DEVNULL, timeout=60, check=True,
)
```

- Pass a list of arguments. `shell=True` with a value from outside lets that value run commands.
- Read output and errors at the same time. `subprocess.run` does this. With .NET's `Process.Start`, redirecting both and then reading one to the end first can freeze both programs.
- Set a timeout, and close the input so that the program cannot wait for an answer.

### Step 6: Run in parallel only where it helps

| Work | Python tool |
|---|---|
| Waiting for a network or disk | `ThreadPoolExecutor` |
| Heavy calculation | `ProcessPoolExecutor` |
| A few quick items | A simple loop |

Set a limit on the number of workers, respect the limits of remote services, and collect every error.

### Step 7: Check, preview, run

1. Check the syntax: `python -m py_compile script.py`, `bash -n script.sh`, or for PowerShell, PSScriptAnalyzer.
2. Try it on a copy or on one file.
3. Read the preview, then apply it.
4. Read the diff of what changed.

If the same step fails twice, stop and look for the cause. Do not keep trying small variations.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "It is a throwaway script" | It has the same access to your files as any other. |
| "Inline is quicker" | Until a quote breaks. A file is quicker to correct. |
| "I'll catch every exception so it does not stop" | It then reports success after skipping half of the files. |

## Red Flags

- File access without an explicit encoding
- `except: pass`, or `2>$null` around something that matters
- Deleting by pattern without listing the matches first
- No timeout on a network call or another program
- Secrets written into the script

## Verification

- [ ] The syntax check passes
- [ ] The preview was read before the real run
- [ ] The number of changed files matches what was expected
- [ ] The diff contains only intended changes
- [ ] Text files are still valid UTF-8 (`text-encoding-repair`)
- [ ] Temporary scripts and output are not committed
