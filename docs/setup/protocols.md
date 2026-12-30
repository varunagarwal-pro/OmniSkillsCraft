# Protocols: optional strict rules

A skill explains how to do a job well. A **protocol** is a binding rule for the same job, and it wins over the skill. There are 11. They are strict, so they are installed only when you ask for them.

```bash
python scripts/install.py --tool claude --project /path/to/project --protocols --agents-md
```

| What happens | Details |
|---|---|
| The protocols are copied to `.agents/protocols/` | One folder each, for every tool |
| The matching skills change | They tell the agent to read the protocol first |
| `--agents-md` creates a starter `AGENTS.md` with the rules that the protocols refer to | An `AGENTS.md` of your own is never changed. Copy what you need from [`templates/protocol-rules.md`](../../templates/protocol-rules.md) |

## Make them yours

- Fill in the placeholders. `<vault>` is the folder with your credentials, and `server-connection-registry` is an empty template. **Never publish a filled-in protocol.** Add `.agents/protocols/` to `.gitignore` if your repository is public.
- Change any rule you like. The installer never overwrites a protocol that exists, not even with `--force`. To get the newer version of one, move yours away and run the installer again.

## The two tools

Both need only Python and Git. Commit the installed protocols before you use them.

| Tool, in `.agents/protocols/` | What it does |
|---|---|
| `task-tracking/scripts/evidence_gate.py` | Runs a check and saves a receipt: the command, its output and its exit code. `report` compares finished tasks in `Tasks.md` with the receipts. `scan` looks for stubs and invented results in code |
| `fork-maintenance/scripts/check_upstream_sync.py` | Checks the list of upstream commits against the real code and commits, and reports removed features or weakened security |

They make a false claim visible, but they cannot stop somebody who forges files on purpose. Both run the commands that you give them, so use them only in projects that you trust.

## Remove them

```bash
python scripts/install.py --tool claude --project /path/to/project --no-protocols
```

This also removes the note from the skills. A protocol that you changed is moved to `.agents/omniskillscraft-backup/`, not deleted.
