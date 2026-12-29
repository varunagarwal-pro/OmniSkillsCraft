---
name: credential-and-edge-guardrails
description: "Limits on what an agent may do with credentials, sign-in and edge protection. Merged into security-and-hardening."
---

# Credential and Edge Guardrails

These limits apply to the agent itself, whatever the task. If a task seems to need an exception, stop and ask the user first.

## Credential files

1. Never delete, empty, reset or replace a credential file with placeholder values.
2. Change one only with the user's approval for that change, after explaining the reason.
3. Never copy a secret into code, documentation, a log, a commit or the chat. Refer to the file's location instead.
4. Before creating a file that will hold a secret, confirm that Git ignores it with `git check-ignore -v <file>`.
5. If a secret was exposed, tell the user at once. It must be replaced at its source; deleting the text is not enough.

## Sign-in and edge protection

1. Never remove or weaken sign-in, access control or a permission check to make something work.
2. Never make an internal tool public without authentication, even for a short test.
3. Keep firewall rules, bot challenges, rate limits and proxying switched on. Turning one off needs the user's approval, a stated effect and a plan to turn it back on.
4. When editing a reverse proxy, keep HTTPS, security headers and access rules. Test the configuration before reloading it.
5. Do not remove allow-list entries that you did not add.

## Check before acting

Before a command that changes credentials, access or edge settings, confirm that:

- the user approved this action, not only the general task
- you know the current state and can restore it
- the action affects only the intended system
- no secret will appear in the command, its output or a log

## Audit for drift

When asked for an audit, only read and report. Check that credential files exist and are not tracked by Git, that protected addresses still require sign-in, and that proxying and firewall rules are still on. Fix nothing without approval.
