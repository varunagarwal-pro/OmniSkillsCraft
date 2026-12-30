---
name: remote-server-administration
description: "Runs commands and scripts on remote Linux servers over SSH, one server or several at once, and keeps a private registry of server addresses, users and key locations. Use when inspecting, configuring or troubleshooting a remote server, checking disk space, services or certificates on a production machine, when an SSH command hangs or breaks on quoting, or when connection details need to be looked up or recorded."
---

# Remote Server Administration

## Overview

Put the work in a script file, look at what it will do, run it with time limits, and read the result from every server. Connection details come from a private registry, never from memory.

## When to Use

- Checking the health, logs or configuration of a server
- Running an administrative change on one or more servers
- Looking up how to connect to a server, or setting up that record

**When NOT to use:**

- Releasing a new version of a service: use `service-deployment`
- DNS, firewall or proxy settings at Cloudflare: use `cloudflare-administration`

## The Process

### Step 1: Look up the connection

Read the private registry. Its usual location is `Confidential/Connections/registry.md`, or the path in the `SERVER_REGISTRY` environment variable. If there is none, create it from the [registry template](references/registry-template.md) and confirm that Git ignores it:

```bash
git check-ignore -v Confidential/Connections/registry.md
```

Never guess an address, port, user or key path. Ask the user only for what the registry lacks, then offer to add it.

The registry records **where** each secret is kept, never the secret itself. It is still sensitive, because it maps your infrastructure.

Host aliases in `~/.ssh/config` keep the port, user and key in one place, so that commands need only the alias.

### Step 2: Write a script file

Anything longer than one simple command goes into a file in the project's temporary folder. Commands nested inside `ssh host "..."` pass through two or three shells, and each one changes the quoting.

```bash
#!/usr/bin/env bash
set -euo pipefail

echo "== Disk =="
df -h /

echo "== Failed services =="
systemctl --failed --no-pager
```

- Print a heading before each part, so that the output shows how far it got.
- With `set -e`, add `|| true` to a check whose failure should not stop the script.
- Save it with LF line endings. Windows line endings cause `$'\r': command not found`.
- Check the syntax with `bash -n script.sh`.

### Step 3: Separate looking from changing

Run read-only checks first. Before a change, show the user the script, the servers it will run on, its effect and how to undo it, then wait for approval. Back up a configuration file before editing it, and test the new version before reloading the service, for example with `nginx -t` or `sshd -t`.

When you change SSH or firewall settings, keep a second session open until a new connection has succeeded. Otherwise you can lock yourself out.

### Step 4: Run it

The bundled helper corrects line endings, sets time limits, runs on several servers in parallel and prints each result separately. It needs only Python and the `ssh` command:

```bash
python scripts/run_remote.py temp/check.sh --host web-1 --host web-2
```

It takes `--host` (repeatable), `--port`, `--identity`, `--sequential` and `--timeout`, and reports `OK` or `FAIL` for each host. The optional `remote-server-administration` protocol uses this same script and these options.

To do it by hand:

```bash
scp -o BatchMode=yes -o ConnectTimeout=10 -o ServerAliveInterval=5 -o ServerAliveCountMax=3 temp/check.sh web-1:/tmp/check.sh
ssh -o BatchMode=yes -o ConnectTimeout=10 -o ServerAliveInterval=5 -o ServerAliveCountMax=3 web-1 'bash /tmp/check.sh; code=$?; rm -f /tmp/check.sh; exit $code'
```

- `BatchMode=yes` makes SSH fail instead of waiting for a password that nobody will type. The user must therefore load a key that has a passphrase into `ssh-agent` first.
- Accept a new host key only after comparing its fingerprint with one from a trusted source. A **changed** key may mean an attack. Stop and tell the user; do not delete the old key to make the warning go away.
- Make changes on one server first. Continue with the others after it is confirmed healthy.

### Step 5: Read every result

Report success or failure for each server, with the exit code and the lines that matter. A server that did not answer has failed.

## Handling Credentials

- Never print, copy or log the contents of a key, token or password file.
- Never put a secret on a command line. Other users of the server can see it in the process list.
- Changing or deleting a credential file needs the user's approval each time.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "It is only one command, I'll quote it carefully" | One simple command is fine. The moment it has a pipe or nested quotes, use a file. |
| "I remember the address" | Memory is how the wrong server gets changed. Read the registry. |
| "Two of three servers worked" | The third is now different from the others. Report it and fix it. |
| "I'll turn off host key checking to get past this" | That check is what detects someone impersonating the server. |

## Red Flags

- `StrictHostKeyChecking=no`
- A password or token in a command, script or log
- A change made without a way to undo it
- One summary line for several servers
- The registry appearing in `git status`

## Verification

- [ ] The connection details came from the registry or the user
- [ ] The script passed `bash -n` and has LF line endings
- [ ] The user approved every change before it ran
- [ ] Each server has its own reported result
- [ ] Changes were confirmed by reading the state back from the server
- [ ] Temporary files were removed and no secret appears in the output
