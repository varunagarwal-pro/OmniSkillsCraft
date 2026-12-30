---
name: credential-and-edge-guardrails
description: "Master governance skill for enforcing AGENTS.md rules, credential vault immutability, private credential file standards, Cloudflare WAF/proxy edge protection locks, and preventing unauthorized file edits, unauthenticated app exposure, or security drift across all AI agent sessions. Use at the start of any session that touches credentials, credential files, Cloudflare/WAF settings or authentication, and before any edit that could expose an app or weaken a security control."
---

# 🛡️ Enterprise Guardrails & Security Lock-Down Governance (`credential-and-edge-guardrails`)

This skill enforces strict security governance, credential protection, edge security locking, and protocol compliance across all AI agent operations within the project. Paths below are relative to the project root. `<vault>` is the folder that holds your credentials. Git ignores it.

## 🔒 1. Credential Vault Immutability & Credential File Policy

All credential files located in `<vault>/` are **PROTECTED IMMUTABLE VAULTS**:

1. **NEVER DELETE OR BLANK CREDENTIALS:** No agent is permitted to delete, overwrite with empty strings, replace with dummy placeholders, or reset credential files.
2. **NO UNAPPROVED CREDENTIAL EDITS:** Modifying any file inside `<vault>/` requires explicit, per-occurrence user approval explaining the exact reason for the change.
3. **NEVER EXPOSE LIVE KEYS IN DOCS:** Secrets must never be copied into `.md` files, chat messages, or public code files. Always reference the credential file path instead.
4. **MANDATORY PRIVATE FILE NAME (`AGENTS.md`, "Credential files"):** Never create new `.env` files in agentic setups. All local environment and credential files must use `<your private file name>` by default, prioritized before `.env` in loaders, and excluded in `.gitignore`.

## ☁️ 2. Cloudflare Edge Security & WAF Protection Lock

No agent is permitted to degrade or bypass Cloudflare edge protections across any of your domain zones (for example `example.com`):

1. **PROXIED STATUS MANDATORY (`proxied: true`):** All web endpoints (for example `<app>`, `<status>`, `<admin>`) MUST remain orange-clouded (`proxied: true`). Turning proxy status from `true` to `false` is **STRICTLY PROHIBITED**.
2. **WAF MANAGED CHALLENGES MANDATORY:** The Turnstile Managed Challenge WAF rule (`<admin challenge rule>`) MUST remain active and enforced across all administrative subdomains.
3. **NO IP ACCESS RULE DELETION:** Never delete or clear authorized IP allowlist entries in Cloudflare WAF or API tokens.
4. **MASTER TOKEN GATE:** Never read or invoke `<vault>/<master token file>` without explicit per-occurrence user approval (except for a narrow use that the user has pre-approved in writing). Prefer scoped tokens in `<vault>/<scoped token file>` (`cloudflare-administration`).

## 🚫 3. Application Authentication & Reverse Proxy Lock

1. **NO OPEN ACCESS EXPOSURE:** Agents MUST NEVER remove basic authentication, OAuth, Turnstile screens, or Caddy reverse-proxy access controls that expose internal applications publicly without authentication.
2. **CADDYFILE SECURITY INTEGRITY:** Any modification to `/etc/caddy/Caddyfile` or the Caddyfile of a container must preserve HTTPS termination, `tls_insecure_skip_verify` for internal loops, and `header_up Host {host}` headers.

## 🛑 4. Pre-Action 6-Gate Verification System (Mandatory Before Calling Tools)

Before invoking any file-edit tool (for example `write_to_file` or `replace_file_content` in Antigravity, or the edit tools of Copilot or Claude) or any command-execution tool (for example `run_command` or a terminal call), evaluate all 6 checkpoints:

| # | Checkpoint | Rule Reference | Required Action |
|---|---|---|---|
| **1** | **Explicit Task Approval** | `AGENTS.md`, "Approval" | Verify user gave explicit `GO`, `Proceed`, or `Approved` for this specific task. |
| **2** | **WHAT/WHY Announcement** | `AGENTS.md`, "Announce" | Render natural language `WHAT:` and `WHY:` text prior to invoking tools. |
| **3** | **Project Containment** | `AGENTS.md`, "Temporary files" | Confirm all edits and `temp/` staging remain strictly inside `<project>/`. |
| **4** | **Credential Immutability** | Guardrail Policy §1 | Confirm tool call does not delete/blank credentials in `<vault>/` or introduce raw `.env` secrets. |
| **5** | **Edge Protection Lock** | Guardrail Policy §2 | Confirm tool call does not disable Cloudflare WAF, un-proxy endpoints, or open unauthenticated access. |
| **6** | **Remote Execution Safety** | `remote-server-administration` | Confirm remote operations stage in `<project>/temp/`, use LF (`\n`) line endings, and pass SSH keepalives `-o ConnectTimeout=10 -o ServerAliveInterval=5 -o ServerAliveCountMax=3`. |

## 🧰 5. Security Drift Audit

Run your security drift audit when the project has one. It audits credential vault integrity and Cloudflare WAF/proxy status:

```text
<audit command>
```

If the project has no such script, do not invent it and do not skip the audit. Do these read-only checks by hand and report the result:

1. **Vault intact:** list the file names (never the contents) under `<vault>/`, and check with `git status` that none were deleted, emptied or replaced.
2. **No `.env` files:** confirm agentic projects hold no `.env` file and that `<your private file name>` is in `.gitignore`.
3. **Edge protection on:** with a scoped read-only Cloudflare token (see `cloudflare-administration`), read each web endpoint's DNS record and confirm `proxied: true`, and confirm the `<admin challenge rule>` WAF rule is enabled. Never use the master token for this.
4. **Report drift only:** list anything that differs and stop. Fix nothing without the per-occurrence approval that sections 1 to 3 require.
