---
name: server-connection-registry
description: "Look up SSH connection parameters (host, IPv4, IPv6, port, user, key file path) for your servers, as well as the location of application credentials. A template: fill it in and keep it private. Use whenever connecting to servers or querying application credentials."
---

# 🔑 Server Login & Credential Management Skill

This skill provides standard rules, lookup paths, and parameter mappings for establishing SSH connections and accessing credentials across your infrastructure.

---

## 📡 1. Authoritative Server Connection Matrix

> **Fill in this template, and keep the filled-in file private.** The table holds no passwords or keys, but it maps your servers (hosts, ports, users, key paths). Never paste it into a public issue, a public repository or a shared chat.

Whenever an agent needs to connect to or run commands against any of the infrastructure nodes, use these authoritative parameters:

| Server Alias | Domain / Hostname | Purpose & Owner | IPv4 Address | IPv6 Address | SSH Port | User | Private Key Path | Connection Script |
|---|---|---|---|---|---|---|---|---|
| **`web-1`** | `example.com` | `<purpose and owner>` | `203.0.113.10` | `2001:db8::10` | `<port>` | `<user>` | `<vault>/<key file>` | `<connection script>` |
| **`web-2`** | `example.org` | `<purpose and owner>` | `203.0.113.20` | `2001:db8::20` | `<port>` | `<user>` | `<vault>/<key file>` | `<connection script>` |

> ⚠️ **Zero Hallucination Rule:** Never ask the user for connection parameters, IP addresses, SSH ports, or key locations. They are fully documented here, once this template is filled in.

---

## 🔐 2. Credential Storage Directory Layout

All application and system credentials are archived under `<vault>/`:

| Service / Subsystem | Credential File Location | Contents |
|---|---|---|
| **Cloudflare** | `<vault>/<scoped token file>` | Scoped tokens, zone IDs |
| **`<database>`** | `<vault>/<file>` | Users and passwords |
| **`<chat bot>`** | `<vault>/<file>` | Bot token, chat ID |
| **`<application>`** | `<vault>/<file>` | Admin account |

---

## ⚡ 3. Connection Guidelines for Agents

1. **Mandatory SSH Options:** Every SSH or SCP invocation MUST include:
   ```bash
   -o ConnectTimeout=10 -o ServerAliveInterval=5 -o ServerAliveCountMax=3
   ```
2. **Key File Specification:** Use absolute path or relative path to `<vault>/<key file>`.
3. **No Interactive Prompting:** Never write scripts that rely on interactive password prompts. Passphrase-protected admin keys use pre-loaded ssh-agent or helper scripts.
