---
name: remote-server-administration
description: "Protocol for executing diagnostic or administrative commands on remote Linux servers, single-node or multi-node in parallel. Enforces script staging under temp/, mandatory LF line endings, standardized SSH keepalives, structured console logging, prevents PowerShell inline string corruption, and mandates safe stdout/stderr redirection in any .NET Process.Start-based remote execution helper. Use when running any command or script on a remote Linux server over SSH."
---

# 🚀 Remote Execution Protocol & Safety Skill

This skill enforces strict compliance with the rules below whenever an agent needs to inspect or execute operations on remote Linux servers (for example `web-1`, `web-2`).

---

## 🚫 Why Inline SSH Commands Fail

Executing multi-statement remote commands directly in terminal calls like `ssh host "cat /etc/caddy/Caddyfile | grep ..."` causes severe quoting corruption across PowerShell/SSH boundaries and frequently triggers **terminal hangs requiring IDE restarts**.

**Mandatory Enforcement Rules:**
1. **Remote Script-File Method Only:** Never run complex inline SSH string commands from PowerShell. Staging scripts locally under `temp/`, uploading via `scp`, and executing via `ssh host "bash /path/to/script.sh"` is mandatory.
2. **LF Line Endings Mandatory:** All `.sh` scripts created on Windows default to CRLF (`\r\n`), which causes Linux `bash` execution to fail (`$'\r': command not found`). You MUST convert scripts to LF (`\n`) before `scp` upload.
3. **Verbose Console Output:** Every script must print greppable status headers (`=== [1/N] Step ===`, `[OK]`, `[FAIL]`).
4. **Standardized SSH Options:** All `ssh` / `scp` calls MUST include `-o ConnectTimeout=10 -o ServerAliveInterval=5 -o ServerAliveCountMax=3`.
5. **No Chained PowerShell Commands:** Never chain PowerShell commands using `;` or `&&` in local terminal calls.

---

## 🛠️ Step-by-Step Staging Workflow

### Step 1: Create Local Script under `temp/`
Write your shell script to `temp/<task_name>.sh`. Include progress headers and `set -euo pipefail`.

Example `temp/audit-web-1.sh`:
```bash
#!/bin/bash
set -euo pipefail

echo "=== [1/3] Checking Disk Utilization ==="
df -h / /data

echo "=== [2/3] Inspecting Services ==="
systemctl status nginx ssh --no-pager || true

echo "=== [3/3] Audit Complete ==="
echo "[OK] web-1 diagnostic completed successfully."
```

### Step 2: Normalize Line Endings to LF (`\n`)
Create the `.sh` file with LF endings from the start using the IDE-native editor, then guarantee there is no `\r` with this staged Python script (never PowerShell: it must not rewrite files). Stage it once as `temp\to_lf.py`:
```python
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")


def normalize(name: str) -> str:
    path = Path(name)
    path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n"))
    return f"LF normalized: {path}"


with ThreadPoolExecutor() as pool:
    for line in pool.map(normalize, sys.argv[1:]):
        print(line)
```
Run it with one or more files: `python temp\to_lf.py temp\audit-web-1.sh`

### Step 3: Upload via `scp` with Standard Keepalives
```powershell
scp -o ConnectTimeout=10 -o ServerAliveInterval=5 -o ServerAliveCountMax=3 -i "<vault>\<key file>" -P <port> "temp\audit-web-1.sh" <user>@203.0.113.10:/tmp/audit-web-1.sh
```

### Step 4: Execute via `ssh`
```powershell
ssh -o ConnectTimeout=10 -o ServerAliveInterval=5 -o ServerAliveCountMax=3 -i "<vault>\<key file>" -p <port> <user>@203.0.113.10 "bash /tmp/audit-web-1.sh && rm -f /tmp/audit-web-1.sh"
```

---

## 🧰 Automated Helper Tool: `run_remote.py` of the `remote-server-administration` skill (Multi-Node Parallel)

Instead of manually performing steps 1–4, agents can invoke the automated helper. It copies the complete script to a temporary file on each server, runs it and removes it again. Several servers run in parallel.

```bash
# Single node
python <skills folder>/remote-server-administration/scripts/run_remote.py temp/audit-web-1.sh --host web-1

# Multiple nodes -- runs in parallel (multi-threaded), not sequential
python <skills folder>/remote-server-administration/scripts/run_remote.py temp/audit-web-1.sh --host web-1 --host web-2

# With an address, a port and a key file
python <skills folder>/remote-server-administration/scripts/run_remote.py temp/audit-web-1.sh --host <user>@203.0.113.10 --port <port> --identity "<vault>/<key file>"

# Force sequential (rarely needed -- e.g. for tightly rate-limited operations)
python <skills folder>/remote-server-administration/scripts/run_remote.py temp/audit-web-1.sh --host web-1 --host web-2 --sequential
```

A `--host` is an alias from `~/.ssh/config`, or `user@address`.

Each node's captured stdout/stderr is printed for that node, never interleaved, with its result.

---

## 🔍 Pre-Flight Connection Check (Multi-Node Parallel)

Before initiating long operations, test reachability across nodes with a script that only prints a line -- with the same helper:
```bash
python <skills folder>/remote-server-administration/scripts/run_remote.py temp/ping.sh --host web-1 --host web-2 --timeout 20
```
Report the status (`[OK]` / `[FAIL]`) for every requested node.

---

## ⚠️ Mandatory .NET Process.Start Safety Rule

> [!WARNING]
> **Confirmed failure mode:** a `[System.Diagnostics.Process]::Start(...)` call with `CreateNoWindow = $true` MUST redirect **both** `RedirectStandardOutput` and `RedirectStandardError` together (never just one), and both streams must actually be read -- read stderr concurrently via `[System.Threading.Tasks.Task]::Run(...)` **before** blocking on a synchronous `StandardOutput.ReadToEnd()`. Redirecting only one stream (or reading both streams fully sequentially) can cause the child `ssh.exe`/`scp.exe` process to hang **indefinitely, even after the remote command has already finished successfully on the server** -- this was reproduced live while building a fleet deployment tool.
>
> Always redirect `RedirectStandardInput = $true` too and immediately `.Close()` it, so the child never blocks waiting for input that will never arrive.

---

## 🚁 Full Application Fleet Deployment

For deploying an entire application (native systemd service OR Docker Compose stack) -- not just running a one-off script -- use the project's deployment tool instead of `run_remote.py`. See the `service-deployment` skill for full usage.
