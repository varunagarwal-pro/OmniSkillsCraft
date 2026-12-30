---
name: cloudflare-administration
description: "Manages Cloudflare DNS records, proxy, WAF, certificates and Workers through the API with limited tokens and approval before changes. Use when calling the Cloudflare API, changing DNS, firewall, proxy or Worker settings, creating or rotating an API token, when a site behind Cloudflare shows a 52x error, or when a token returns 403 after the workstation's IP address changed."
---

# Cloudflare Administration

## Overview

A single API call can take a site offline or expose its origin server. Use a token that can do only the job at hand, read the current state first, and read it again after the change.

## When to Use

- Reading or changing DNS records, firewall rules, proxy or TLS settings
- Deploying or configuring a Worker
- Creating, limiting or rotating API tokens
- Recovering a token locked to an old IP address

**When NOT to use:** changes on the server behind Cloudflare. Use `remote-server-administration`.

## The Process

### Step 1: Choose the token

| Token | Use |
|---|---|
| Scoped token | Everyday work. One for each job, limited to the zone and permission it needs |
| Token that can manage other tokens, or the global API key | Only with the user's approval **each time**, in the current conversation |

An earlier approval, or a task that could technically use the powerful token, does not count. Stop and ask.

Load tokens from a file outside version control or from a secret store, and pass them through an environment variable. Never print one, and never write one into source code.

```bash
printf 'Authorization: Bearer %s' "$CLOUDFLARE_API_TOKEN" | curl -s -H @- https://api.cloudflare.com/client/v4/user/tokens/verify
```

Sending the header through standard input keeps the token out of the process list. This address checks user tokens only. For a token that belongs to the account, use `https://api.cloudflare.com/client/v4/accounts/<account-id>/tokens/verify`.

### Step 2: Confirm the zone

List the zones and check the name, ID and status. Domains with similar names are easy to confuse. Keep zone IDs in a private file, so that you do not have to look them up each time.

### Step 3: Save the current state

Read the record or rule you are about to change and keep the full response. It is your way back.

### Step 4: Show the change and get approval

If the current value already equals the new one, change nothing and say so. A routine DNS task never changes a security setting (proxy status, TLS mode, firewall or challenge rules): if it seems to need that, stop and ask.

Show the current value, the new value and the effect on visitors. Always point out a change that:

- turns off the proxy, because it publishes the origin server's address
- weakens or removes a firewall, challenge or rate-limit rule
- lowers the TLS mode. "Full (strict)" is the safe setting
- changes mail records (MX, SPF, DKIM, DMARC)
- deletes something you did not create

### Step 5: Make the change

- For DNS records and most settings, use `PATCH` to change single fields. `PUT` replaces the whole object, so any field you leave out is lost.
- **Firewall rules are different.** Use the single-rule endpoints of the Rulesets API (add, update, delete). There, `PATCH` replaces the rule's whole definition, so send every field of the rule you saved in Step 3, with your change in it.
- To add items to a list, use `POST`. List changes run in the background: check the returned `operation_id` until it is completed.
- `PUT` on a rule set or on list items replaces **everything**. Use it only when you mean to, and send the complete current content with your change.
- The address restriction of a token is part of the token. Read it, change it and send all of it back.
- Check both the HTTP status and `"success": true` in the response.

### Step 6: Verify

Read the object back through the API, then test from outside:

```bash
curl -sI https://example.com
nslookup example.com 1.1.1.1
```

DNS changes can take as long as the record's previous TTL to appear everywhere.

## When a Token Is Locked to an Old IP Address

A home or office connection may change its address, and a restricted token then returns 403.

1. Confirm the cause. A 403 can also mean that a permission is missing, so read the error message.
2. Find the current public IPv4 **and** IPv6 address. Allow the IPv4 address as `/32`, and the IPv6 address as the prefix of your network, often `/64` to `/48`, because its last part changes regularly. With only one of the two, requests over the other still get a 403.
3. The simplest fix is for the user to update the token in the Cloudflare dashboard.
4. If this happens often, run the update from a server with a fixed address that is on the token's allow-list. It needs a token that can edit tokens, so the approval rule in Step 1 applies.
5. Keep the fixed server addresses on the list. Without them you can lock yourself out completely.
6. Try the original call once more.

## If a Token Was Exposed

Roll the token in Cloudflare first, then update where it is used. Deleting it from a file does not help, because Git history still holds it. Review the account's audit log for changes nobody made.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "The powerful token is quicker" | It can also do every kind of damage. Create a scoped one. |
| "I'll turn off the proxy briefly to debug" | The origin address is recorded by scanners within minutes, and stays known. |
| "The API returned success" | It confirms the request, not the result. Test from outside. |

## Red Flags

- A token in source code, a log or a command shown to others
- `PUT`, or a firewall rule `PATCH`, with only the changed field
- An allow-list rebuilt without the servers' addresses
- A security rule disabled "for now"

## Verification

- [ ] The token used was limited to this job, or its use was approved
- [ ] The previous state is saved
- [ ] The user approved the exact change
- [ ] The new value was read back through the API
- [ ] The site was tested from outside
- [ ] Proxy and security settings are unchanged unless approved
