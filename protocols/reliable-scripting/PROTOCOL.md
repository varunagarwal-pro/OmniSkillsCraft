---
name: reliable-scripting
description: "Enforces 100% error-free, 64-bit multi-threaded Python and PowerShell script authoring. Mandates PROJECT/temp/ staging, pre-execution AST syntax validation (py_compile), UTF-8 stdout/stderr reconfiguration, deadlock-free subprocess I/O, and zero-mojibake file manipulation. Use whenever authoring or running Python or PowerShell scripts."
---

# 🐍 Enterprise Script Authoring & Concurrency Policy (`reliable-scripting`)

This skill governs the authoring, validation, concurrency architecture, and execution of all Python (`.py`) and PowerShell (`.ps1`) scripts in every project.

## 🧭 0. Tool Priority: Is a Script Even Needed?

IDEs (Visual Studio especially) corrupt scripts and can loop on them, PowerShell most of all, so a script is the exception and not the default (`AGENTS.md`, "Tools"):

1. **IDE-native file and folder tools first** for every local read, view, list, search, create, edit, move, rename, copy and delete.
2. **Python is the first-class scripting language** when a script is genuinely required: something the IDE tools cannot do, or cannot do reliably at scale (bulk transformations, parsing, analysis, test harnesses, orchestration). Everything below then applies.
3. **PowerShell is the last resort.** Never use it to read, write, edit, list, search, move, copy, rename or delete files or folders, and never as inline multi-line code. Do not author new `.ps1` files unless the user asks. It may only run an existing committed `.ps1` tool from `tools\` by path with plain arguments, or do a Windows-only task Python cannot do. If PowerShell code must be authored at the user's request, Rules 2 to 6 and the concurrency standards below still apply.
4. **Loop breaker.** If the same tool call or fix fails twice, or the output is garbled, STOP and report. Do not retry a third time and do not switch tools on your own.

## 🚫 1. Six Mandatory Authoring Rules

### Rule 1: Zero Complex Inline `python -c` or Chained PowerShell
- **NEVER** pass multi-line Python scripts or strings containing quotes, `{}` braces, f-strings, or shell operators (`&`, `|`, `;`, `&&`) inline via `python -c "..."`. PowerShell intercepts and corrupts quoting before Python receives it.
- **ALWAYS**, when a script is genuinely required (section 0), write it as a standalone file strictly inside `<project>/temp/<task_name>.py` (never in the repository root, per `AGENTS.md`, "Temporary files").

### Rule 2: Mandatory `sys.stdout` & `sys.stderr` UTF-8 Reconfiguration
Every Python script **MUST** reconfigure standard streams immediately after imports to prevent Windows `cp1252` `UnicodeEncodeError` crashes on emojis (`🛡️`, `✅`) and box-drawing characters:
```python
import sys
sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
```

### Rule 3: Explicit UTF-8 & Unix LF (`\n`) on All File I/O
Every file read/write **MUST** explicitly enforce UTF-8 without BOM and LF (`\n`) line endings:
```python
# Python Reading & Writing
with open(file_path, "r", encoding="utf-8", errors="replace") as f:
    data = f.read()

with open(file_path, "w", encoding="utf-8", newline="\n") as f:
    f.write(content)
```
```powershell
# PowerShell UTF-8 without BOM Writing
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText($Path, ($Content -replace "`r`n", "`n"), $utf8NoBom)
```

### Rule 4: Pre-Execution AST Syntax Validation Gate
Before running any generated Python script, validate its AST compilation:
```powershell
python -m py_compile <project>\temp\<task_name>.py
```

### Rule 5: 64-Bit Multi-Threaded Concurrency Standard (`AGENTS.md`, "Parallel work")
Never bottleneck multi-file, multi-endpoint, or CPU/IO-bound tasks in a single-threaded synchronous loop:
- **Python:** Use `concurrent.futures.ThreadPoolExecutor` (I/O) or `ProcessPoolExecutor` (CPU) or `asyncio`.
- **PowerShell:** Use 64-bit `[runspacefactory]::CreateRunspacePool(1, [Environment]::ProcessorCount)` with `[hashtable]::Synchronized(@{})`.

### Rule 6: Non-Shell `subprocess` List Execution & Deadlock-Free I/O
- **Python:** Never use `shell=True`. Pass explicit argument lists (`subprocess.run(["scp", "-o", "ConnectTimeout=10", ...], check=True)`).
- **PowerShell `.NET Process.Start`:** Always redirect `RedirectStandardOutput`, `RedirectStandardError`, and `RedirectStandardInput` (closing stdin immediately), and drain `StandardError` asynchronously via `[System.Threading.Tasks.Task]::Run(...)` before `StandardOutput.ReadToEnd()`.

## 🧪 2. Standard Enterprise Python Template

```python
#!/usr/bin/env python3
"""
<task_name>.py — Enterprise Automation Script
"""
from __future__ import annotations
import os
import sys
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

def main() -> None:
    raise NotImplementedError("Replace with the task logic; never ship a stub (AGENTS.md, No stubs)")

if __name__ == "__main__":
    main()
```

## 🛡️ 3. Post-Execution Mojibake Verification Gate
Whenever a script modifies source code or Markdown documentation, verify zero encoding corruption (`U+FFFD`; the garbled lead sequences `U+00E2 U+20AC` for dashes and quotes, `U+00F0 U+0178` for emoji, and `U+00C3` or `U+00C2` followed by another symbol for accented letters and spaces) using `text-encoding-repair`:
```powershell
python <skills folder>/text-encoding-repair/scripts/scan_text.py <target_path>
```
