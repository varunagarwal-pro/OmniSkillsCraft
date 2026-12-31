## Protocols

The files in `.agents/protocols/` are binding rules, not suggestions. When a task matches a protocol, read its `PROTOCOL.md` in full first and follow it. It wins over every skill. If a protocol conflicts with this file, stop and ask.

| Task | Protocol |
|---|---|
| Edit `Tasks.md` | `task-tracking` |
| Write or run a script | `reliable-scripting` |
| Garbled text, or many files edited at once | `text-encoding-repair` |
| Read a file over 1,000 lines or a set of documents | `chunked-file-reading` |
| Edit or style documentation | `surgical-doc-editing`, `markdown-house-style` |
| Credentials, sign-in, firewall or proxy settings | `credential-and-edge-guardrails` |
| Work on a server | `server-connection-registry`, `remote-server-administration` |
| Cloudflare | `cloudflare-administration` |
| Bring upstream commits into a fork | `fork-maintenance` |

### Rules that the protocols refer to

- **Approval:** explain the plan and wait for `GO`, `Proceed` or `Approved`. Deletes, moves, Git commits and pushes, and changes to servers, cloud, DNS or credentials each need their own approval.
- **Announce:** before a tool call, write `WHAT:` and `WHY:` in plain words.
- **Tools:** the editor's own file tools first, then a Python script, and PowerShell last.
- **Temporary files:** scripts, notes and plans go in `<project>/temp/`, never in the repository root.
- **Reading files:** at most 400 lines for each read.
- **Parallel work:** run independent work in parallel, with a limit on the workers.
- **Documents:** they describe the present state, not history. Never put a secret in one.
- **Task lock:** an approved task in `Tasks.md` changes only with the user's written approval.
- **Phases:** verify and commit once, at the end of a phase.
- **Evidence:** a finished task needs a passing receipt from `evidence_gate.py` (in `.agents/protocols/task-tracking/scripts/`). Any other claim needs the unedited output of a check that ran in this session. Otherwise mark it `UNVERIFIED`.
- **No stubs:** never present a placeholder as finished work.
- **Credential files:** never use `.env`. Use a private file name of your own, and make Git ignore it.
- **Line endings:** use UNIX LF (`\n`) for all text, code, script and config files (never touch binary assets).
- **Loop breaker:** if the same tool call or fix fails twice (or returns garbled output), stop and report it; never retry a third time or silently switch tool tiers.
- **No speculation or scope creep:** no unrequested refactoring or dummy wrapper classes; finish the current approved task before proposing extras.
- **Adversarial review:** for non-trivial changes, have a fresh-context independent reviewer inspect the work for bugs, missed edge cases and stubs.
- **No chat dumps:** write long plans, analyses and reports to `<project>/temp/<task>_plan.md` and share only a short summary and link in chat.
