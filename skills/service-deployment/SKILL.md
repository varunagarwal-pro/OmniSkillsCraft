---
name: service-deployment
description: "Deploys and updates services on one or more servers from version-controlled source, with a dry run first and a check on every server. Use when releasing, updating or rolling back a systemd service or Docker Compose stack, when adding a new service to a server, or when servers are running different versions of the same service."
---

# Service Deployment

## Overview

Every running service should match a version in the repository, on every server it belongs to. Release from source, preview the change, deploy to all servers in scope, then prove each one is healthy.

## When to Use

- Releasing a new or changed service to one or more servers
- Updating a Docker Compose stack
- Rolling back a bad release
- Bringing servers back to the same version

**When NOT to use:**

- Running a one-off command or diagnostic: use `remote-server-administration`
- Planning a product launch, feature flags or a staged rollout to users: use `shipping-and-launch`
- Deploying a chat bot: use `chatops-bot-operations`, which adds permission and message checks

## The Process

### Step 1: Confirm the source is complete

Never create or edit a service directly on a server. The next deployment would erase the change, and nobody could review it.

Each service has its own folder containing:

| File | Purpose |
|---|---|
| Scripts, unit files or Compose files | What gets deployed |
| `install.sh` (systemd services) | Installs or updates the service |
| `VERSION` | One line, `MAJOR.MINOR.PATCH` |
| `README.md` | Purpose, target servers, dependencies and how to test it |

`install.sh` must be safe to run repeatedly and must never overwrite a live configuration file or database.

### Step 2: Bump the version

| Change | Bump |
|---|---|
| Breaking change to commands or configuration | MAJOR |
| New capability or option | MINOR |
| Fix or small improvement | PATCH |

If the service has a `--version` option, check that it reports the new number.

### Step 3: Identify every target server

Read the target servers from the service's `README.md`. Do not guess them, and do not deploy to a subset without the user's agreement.

### Step 4: Preview

Run the deployment in dry-run mode. For each server, show:

- the files that will change
- the services that will restart
- the version running now and the version to be installed
- how to roll back

Wait for the user's approval before the live run.

### Step 5: Deploy

1. Build one package and use it for every server.
2. Keep a copy of the current version for rollback. For Docker Compose, also note the image digest that each container runs now, because a tag such as `latest` points to the new image after `pull`. If the release changes a database, back it up first.
3. Upload, install and restart on **one** server, and verify it (Step 6). Then do the others. Do them in parallel only when a brief restart on all of them at once is acceptable.
4. Remove the uploaded package from the server's temporary folder.
5. Record the result for each server. A failure on one must not hide the results of the others.

For several servers, run the upload and checks with the `run_remote.py` script of `remote-server-administration`: it runs the hosts at the same time and reports `OK` or `FAIL` for each, or one after another with `--sequential`.

**Docker Compose:** sync only the Compose files. Leave the server's `.env` files and data directories alone. Then run:

```bash
docker compose config --quiet
docker compose pull
docker compose up -d
```

- **An env file outside the Compose folder** must be named in **every** command, also for `ps` and for a rollback: `docker compose --env-file <path> up -d`. Without it, Compose fills in blanks and recreates the containers with them. The message "variable is not set" means stop.
- `up -d` recreates a container only if its image or its Compose definition changed. If only a mounted configuration file changed, use `docker compose up -d --force-recreate <service>`, or the old settings keep running and everything looks healthy.

### Step 6: Verify each server

| Type | Check |
|---|---|
| systemd | `systemctl daemon-reload` was run after a unit file changed. `systemctl is-active <service>` returns `active`, and recent logs show no new errors |
| Docker Compose | `docker compose ps --all` shows every expected container running, and none exited, restarting or unhealthy. A one-time job may have exited with code 0 |
| Both | The service answers a real request and reports the new version |

If a server fails, stop and report it. Either fix it or roll back, so that servers do not stay on different versions.

### Step 7: Update the records

If the service is new or its target servers changed, update the infrastructure documentation in the same change.

## Automating Deployments

When a script starts `ssh` or `scp` as a child process, read its output and error streams at the same time and close its input. Reading only one stream can hang the script after the remote command has already finished.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "I'll fix it on the server and update the repository later" | The next deployment erases the fix. |
| "The change is too small for a version bump" | Without one, nobody can tell which servers are current. |
| "The dry run was fine last time" | Servers drift. Preview this change. |
| "One server failed, but the others are fine" | Mixed versions cause faults that are hard to trace. |

## Red Flags

- A file edited directly on a server
- A live run without a reviewed preview
- Success reported after checking only one server
- A live `.env` file, configuration or data directory overwritten
- No known way to roll back

## Verification

- [ ] The deployed change exists in the repository
- [ ] The version was bumped
- [ ] The user approved the dry-run output
- [ ] Every target server is healthy and reports the new version
- [ ] The rollback steps are written down
- [ ] Infrastructure documentation is current
