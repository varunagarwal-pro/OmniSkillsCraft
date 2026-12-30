---
name: cloudflare-administration
description: "Skill for managing Cloudflare API operations across all your zones. Scoped/service tokens live in <vault>/<scoped token file> and may be used freely for their documented purpose. The Master Token lives in a separate, more-restricted file and requires explicit per-occurrence user approval before any use, with at most one narrow exception that the user pre-authorized in writing (dynamic IP auto-heal). Use when calling the Cloudflare API, changing DNS, WAF, proxy or worker settings, or fixing an origin IP change."
---

# ☁️ Cloudflare API Management & Dynamic IP Auto-Healing Skill

This skill governs all Cloudflare WAF, DNS, certificate, and API operations across your domain portfolio. It incorporates a self-healing protocol to handle dynamic IP changes on the local workstation automatically.

---

## ⛔ 0. Master Token Approval Gate (READ FIRST)

> [!CAUTION]
> The Cloudflare **Master Token** is stored in
> `<vault>/<master token file>`
> — **NOT** in the file of the scoped tokens, and **NOT** reproduced anywhere in
> this protocol.
>
> **Mandatory rule:** No AI agent, automated assistant, or LLM session may
> read, use, print, or act on the Master Token for ANY purpose without the
> user's **explicit, per-occurrence approval in the current conversation**.
> A prior approval, an implied "looks fine", or the mere existence of a
> task that could technically use it is never sufficient. If a task seems
> to require the Master Token and approval has not been explicitly given,
> **STOP immediately and ask the user** — do not proceed, even partially.
>
> **The ONLY exception that may be pre-authorized:** a script that verifies
> or heals the Master Token's own IP allowlist (see Section 3 below), and only
> if the user has approved that script in writing. This exception does not
> extend to any other script, deploy tool, or one-off API call.
>
> **For everything else** (deploying Workers, WAF rule changes, DNS edits,
> etc.), prefer minting or reusing a narrowly-scoped token recorded in
> `<vault>/<scoped token file>` instead of reaching for the Master Token. Look up each
> per-service token by its own Token ID through one loader function
> (Section 4) — no `.py` file should ever hardcode an actual token value.

---

## 🔑 1. Credential Files

- **Master Token (restricted, approval-gated):**
  `<vault>/<master token file>`
  — see Section 0 above before touching this file.
- **Scoped & permanent service tokens (freely usable for their documented purpose):**
  `<vault>/<scoped token file>`
- **IP Restriction Policy (Master Token):** Restricted strictly to:
  - The static IPv4/IPv6 addresses of your servers
  - Local workstation IPv4 (`/32`) and IPv6 (`/48` or `/128`)

---

## 🗺️ 2. Pre-Mapped Zone Registry

Instead of making extra API calls to fetch Zone IDs, use this pre-mapped registry:

List every zone below after verifying it live against the Cloudflare API
(`GET /zones`, `status: active`). If two domains are spelled alike, say so here.

| Domain Name | Zone ID | Primary Host Server | Role & Purpose |
|---|---|---|---|
| **`example.com`** | `<zone id>` | `web-1` (`203.0.113.10`) | `<role>` |
| **`example.org`** | `<zone id>` | `web-2` (`203.0.113.20`) | `<role>` |

---

## 🔄 3. Dynamic IP Auto-Healing Protocol

Because the local workstation's Internet connection uses a dynamic IP address, API calls from the local machine may periodically fail with `HTTP 403 Forbidden` / `Authentication Error` when the local ISP changes the workstation's IPv4 or IPv6 address.

### Auto-Healing Execution Workflow:

```
[Local Machine] Attempt Cloudflare API Call
       │
       ├─► [SUCCESS 200] ──► Continue operations normally
       │
       └─► [FAIL 403 / Token IP Restricted]
              │
              ▼
    1. Query local public IPv4/IPv6 (via api.ipify.org / ifconfig.me)
              │
              ▼
    2. SSH to a static server (one that is always allowed!)
       using remote-server-administration
              │
              ▼
    3. From remote server: Call Cloudflare API to update Master Token
       (GET /user/tokens/<token id> -> update IP array -> PUT)
       Preserve the servers' static IPs + set new local IPv4/32 & IPv6/48
              │
              ▼
    4. Update <vault>/<master token file>
              │
              ▼
    5. Retry local machine API call ──► [SUCCESS 200]
```

---

## 🧰 Automating the Protocol

Put these steps in one script of your own, with a check that changes nothing and a separate repair:

```bash
# Check local API connectivity
<ip heal command> --check

# Force dynamic IP auto-healing via remote server
<ip heal command> --heal
```

---

## 🔐 4. Programmatic Scoped Token Loader Pattern

When writing deployment or DNS/WAF automation scripts that use scoped tokens from `<vault>/<scoped token file>`, never hardcode tokens or write fragile regex parsers. Import one shared loader, for example:

```python
from <your token module> import load_token_by_id

# Load scoped token safely by its documented Token ID
token = load_token_by_id("<scoped_token_id>")
```
