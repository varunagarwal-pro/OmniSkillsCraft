---
name: chatops-bot-operations
description: "Checks, secures and deploys chat bots that run server commands, such as Telegram, Slack or Discord operations bots. Use when changing or releasing a chat bot, adding a command that needs elevated rights, setting its file permissions or sudo rules, or fixing bot messages that fail to send, are cut off or break their formatting."
---

# ChatOps Bot Operations

## Overview

A bot that runs server commands is a remote administration tool with a chat window. Limit who can use it, limit what it can run, check every release before it goes out, and keep its token private.

## When to Use

- Changing the code, commands or permissions of an operations bot
- Releasing a bot to one or more servers
- Reviewing the security of an existing bot
- Fixing messages rejected by the chat service

**When NOT to use:** a bot that only chats and runs nothing on a server. Ordinary development skills are enough.

## The Process

### Step 1: Check the code

```bash
python -m compileall -q <bot folder>
ruff check --select F821,F401,F811 <bot folder>
```

Compiling finds only syntax errors. `F821` finds a name that does not exist inside a handler, which would otherwise fail the first time someone uses that command. Run the project's tests too.

### Step 2: Check who may use it

- Compare the sender's numeric user ID with an allow-list on every message **and every button press**. User names can change, and group membership is not permission.
- Ignore everyone else, and log the attempt.
- Ask for confirmation before a destructive command. Make the confirmation expire, and accept it only from the person who asked.

### Step 3: Check what it may run

| Layer | Rule |
|---|---|
| Bot code | Map each chat command to a fixed argument list. Never build a shell string from user text |
| Arguments | Accept only known values, such as a service name from a list |
| `sudo` | Allow exact commands. No wildcards, and no editors, shells or package managers |
| SSH to other servers | A separate key. Its line in `authorized_keys` starts with `restrict,command="/path/to/wrapper"`, and the wrapper checks `SSH_ORIGINAL_COMMAND`. Quotes change on the way through SSH, so it must not compare with a quoted string: it matches the whole command with an anchored pattern (`^...$`). Without `restrict`, the key can still open network tunnels |

When you add a command, update every layer in the same change. A command allowed in the code but missing from the wrapper fails only when someone needs it. 

Check a new `sudo` rule file with `visudo -cf <file>` **before** you copy it to `/etc/sudoers.d/`. Give it a name without a dot, owner `root` and mode `440`: `sudo` silently ignores a file whose name contains a dot. Afterwards run `visudo -c` to check all rules together. Keep a root session open until `sudo` has worked in a new one: a syntax error can disable `sudo` completely.

### Step 4: Check the messages

- Respect the service's length limit. For Telegram it is 4096 characters after formatting, so split at about 3800.
- Escape command output before putting it inside formatting. For Telegram HTML, use `html.escape(text)`. Unescaped `<` and `&` cause "can't parse entities".
- Remove tokens, keys and private addresses from the output.

### Step 5: Set the permissions

| Item | Owner | Mode |
|---|---|---|
| Program folder and scripts | `root` | `755` |
| Source files | `root` | `644` |
| Configuration folder | bot's account | `700` |
| Token and private keys | bot's account | `600` |
| State files the bot writes | bot's account | `600` |
| On each server the bot connects to: home and `.ssh` folder of the SSH account | that account | `700` |
| Its `authorized_keys` | that account | `600` |

Run the bot as its own unprivileged account, not as `root`. That account must not be able to change the bot's program files or its wrapper script. A wrapper without execute permission breaks all remote commands.

### Step 6: Deploy

Follow `service-deployment`: bump the version, preview, get approval, deploy and verify. For bots, also remember:

- The package must not contain the token, keys or state files.
- Unpacking replaces owners and modes, and an archive made on Windows has no execute permissions. The deploy script applies the table from Step 5 after unpacking and **before** the restart, on every server.
- Many chat services allow only one active connection per bot. With several servers, only one instance may poll for messages. Two cause errors such as Telegram's `409 Conflict`.

### Step 7: Test in the chat

1. Send a harmless command and check the answer.
2. Send one command to each connected server.
3. Send a command from an account that is not allowed, and confirm that nothing happens.
4. Read the service log for new errors, such as `Traceback`, `Permission denied` or a message from the wrapper that it rejected a command.

## If the Token Leaks

Replace it with the chat service first (in Telegram, with BotFather), then update the server. Removing it from the code or chat history is not enough.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "It compiles, so it is ready" | Python finds a missing name only when that line runs. Use the linter. |
| "`chmod 777` gets it working" | Then any account on the server can change what the bot runs. |
| "Only our team is in the group" | One compromised or wrongly added account gets control of the server. |
| "A wildcard in `sudo` is simpler" | It usually allows far more than intended, often a full root shell. |

## Red Flags

- `shell=True` or `os.system` with text from a message
- The token in source code, a log or a deployment package
- The bot running as `root`
- An allow-list checked for messages but not for buttons

## Verification

- [ ] The linter and tests pass
- [ ] Every command is allowed at each layer, and nothing more
- [ ] File owners and modes match the table
- [ ] A disallowed account was refused
- [ ] The bot answered a real command after the release
- [ ] Only one instance receives messages
