---
name: dns-resolver-configuration
description: "Keeps the DNS, DNS-over-HTTPS and DNS-over-TLS resolver addresses in an app or router in step with the live servers, including bootstrap addresses and failover order. Use when changing the DNS or DoH server addresses built into an app, resolver IPs or hostnames, adding a backup resolver, or when a VPN or DNS app has no internet at start-up."
---

# DNS Resolver Configuration

## Overview

If a client's resolver list does not match the servers, that client has no working internet. Keep one table as the source of truth, test every endpoint with a real query, and prove that failover works.

## When to Use

- Changing the address, hostname or order of resolvers built into an app, router or device profile
- Adding or removing a resolver server
- Diagnosing lookups that fail at start-up or after a server change

**When NOT to use:** choosing which domains to block. Use `dns-filter-management`.

## The Process

### Step 1: Keep one source of truth

Keep a table in the project's documentation and make the code match it:

| Priority | Hostname | DoH address | Bootstrap IPv4 | Bootstrap IPv6 |
|---|---|---|---|---|
| 1 | `dns1.example.com` | `https://dns1.example.com/dns-query` | `203.0.113.10` | `2001:db8::10` |
| 2 | `dns2.example.net` | `https://dns2.example.net/dns-query` | `203.0.113.20` | `2001:db8::20` |

### Step 2: Always include bootstrap addresses

DNS-over-HTTPS and DNS-over-TLS servers have hostnames, and a client needs an address before it can ask for one. Without bootstrap addresses, a VPN or DNS app waits for itself at start-up and never connects.

### Step 3: Find every copy

Search the code for each old address and hostname: default settings, backup profiles, tests, router templates and documentation.

### Step 4: Test every server

Test all of them before changing the client. An open port does not prove that a server answers questions.

| Protocol | Port | Test |
|---|---|---|
| Plain DNS | 53 | `dig @203.0.113.10 example.com` |
| DNS-over-TLS | 853 | `kdig @203.0.113.10 +tls-ca +tls-hostname=dns1.example.com example.com` |
| DNS-over-HTTPS | 443 | `curl --silent --show-error --fail --write-out "%{http_code}\n" --resolve dns1.example.com:443:203.0.113.10 -H "accept: application/dns-message" "https://dns1.example.com/dns-query?dns=AAABAAABAAAAAAAAB2V4YW1wbGUDY29tAAABAAE" --output answer.bin` |

`kdig` comes with Knot DNS. For the first two tests, look for `status: NOERROR` and an address in the answer. The DoH test sends a query for `example.com` and prints the HTTP status. That status only proves that the web service works, because a failed lookup also returns 200. Decode `answer.bin`, or use a client that shows the DNS status, such as `kdig` with its `+https` option. Test IPv4 and IPv6 separately, and check the certificate's name and expiry date.

If a server fails, stop and report it. Do not quietly remove it or change the order.

### Step 5: Change code and table together

Put both in one commit, so that they cannot drift apart. When replacing a server, keep the old one running until the installed clients have been updated. Older versions of the app still use it.

### Step 6: Prove failover

On a real client:

1. Confirm that lookups work.
2. Block the first resolver and confirm that the second takes over within an acceptable time.
3. Unblock it and confirm that the client recovers.
4. Restart the client with the first resolver still blocked.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "The port is open, so the resolver works" | Send a query and check the answer. |
| "The hostname is enough" | The client cannot look it up before DNS works. Add the addresses. |
| "The backup has always been there" | An untested backup is a guess. Block the primary and watch. |

## Red Flags

- An empty bootstrap list
- The code and the table changed in different commits
- An old server switched off while clients still use it
- All resolvers with one provider or in one location

## Verification

- [ ] Every endpoint answered a real query over each protocol it offers
- [ ] The addresses in code and documentation are identical
- [ ] No old address remains in the code
- [ ] Failover and recovery were tested on a real client, or this is reported as not tested
