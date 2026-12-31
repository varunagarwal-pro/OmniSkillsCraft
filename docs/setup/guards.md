# Guards: ask before something goes wrong

A rule in a text file asks the agent to behave. A **guard** is a small program that the agent's app runs before every tool call. It asks you first, or refuses, also when the agent has forgotten the rule.

```bash
python scripts/install.py --tool claude --project /path/to/project --guards
```

It needs Python 3.11 or newer and nothing else. Restart the agent afterwards.

## What it watches

| Guard | You are asked before | Refused at once |
|---|---|---|
| `git` | Commit, push, reset, rebase, merge, clean, deleting branches, discarding changes, staging everything, changes on GitHub | A plain force push |
| `rules` | A change to `AGENTS.md`, `CLAUDE.md`, protocols, agent settings or the guards | |
| `secrets` | Reading a credential file, also through a command | Writing a real key into another file |
| `delete` | Deleting folders, deleting with a wildcard, moving, and archive operations that remove their inputs. Routine scratch and build cleanup is exempt | |
| `remote` | SSH, copying to a server, cloud and firewall changes, publishing a package | |
| `location` | | New files in places you list |
| `tasks` (off) | Marking a task as verified when the checker is missing | Marking a task as verified without a valid receipt |

Change the lists in `.agents/guards/guards.toml`. The installer never overwrites that file.

A rules exception applies to the matching path. A scratch path that resolves to a protected file elsewhere still requires approval.

The guard reads the whole command: chains, `if` blocks, `sudo`, commands inside other shells, PowerShell variables, and shell and batch files that a command starts. Text that only mentions `git push`, for example in a search or a document, is not a command.

If a **program** changes a rule file, the guard cannot see that beforehand. In Claude Code it therefore compares the rule files of the project, and of the projects directly inside it, after every command. It reports a change and keeps the earlier version in `.agents/guards/state/files/` for 14 days.

## What each app can do

| App | The guard can | If the guard cannot start |
|---|---|---|
| Claude Code | Ask and refuse | The call is stopped (version 2.1.295 or newer) |
| GitHub Copilot: VS Code, CLI | Ask and refuse. The cloud agent refuses | The call is stopped. After a time-out it continues |
| Antigravity | Ask and refuse | **The call continues** |
| Codex | Refuse only. It must be trusted once, and again after each change | The call continues, or is stopped if only the guard's file is missing |
| Cursor, Gemini CLI, Visual Studio, others | Nothing confirmed, so nothing is installed | |

These answers come from the documentation of each app. **Test yours:** ask the agent to run `git commit --allow-empty -m test`. You must be asked.

Where an app can only refuse, allow the last refused command yourself, in your own terminal. It shows the command and asks for `yes`. That is valid once, for ten minutes:

```bash
python .agents/guards/guard.py allow
```

`python .agents/guards/guard.py log` shows the latest decisions. The log hides keys, tokens and passwords that it recognises.

## Git, too

This stops a commit that contains a key or a credential file, whoever makes it. Use it only if the project has no other Git hooks:

```bash
git config core.hooksPath .agents/guards
```

## Limits

A guard stops mistakes and forgotten rules, but not somebody who tries to get around it. A Python or Node program that pushes, a `make` or `npm run` target that deletes, or a command put together from variables can pass. If the guard needs more than 10 seconds, it asks. Keep branch protection on GitHub, and give agents no more rights than they need.

## Remove it

Delete `.agents/guards` and the entries that name `guard.py` in the settings file of your app. A copy from before the guards were added is beside it, ending in `.before-guards`.
