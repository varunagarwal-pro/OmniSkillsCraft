# Server registry

Private. Never commit this file or paste it into an issue or chat. Record where secrets are kept, never the secrets themselves.

## Servers

| Alias | Hostname | Purpose and owner | IPv4 | IPv6 | SSH port | User | Private key path |
|---|---|---|---|---|---|---|---|
| web-1 | `web-1.example.com` | Example row, replace it | `203.0.113.10` | `2001:db8::10` | 22 | `deploy` | `Confidential/Keys/web-1_ed25519` |

## Credential files

| Service | File | What it contains (describe, do not copy) | Last rotated |
|---|---|---|---|
| DNS provider | `Confidential/Credentials/dns.txt` | API token, limited to DNS edits on one zone | |
