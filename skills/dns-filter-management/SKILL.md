---
name: dns-filter-management
description: "Maintains DNS blocklists and allowlists for ads, tracking and malware without breaking apps. Use when adding or removing a blocked domain, reviewing new ad or telemetry hosts, or when an app or site shows endless loading, sign-in or playback errors that may be caused by DNS filtering."
---

# DNS Filter Management

## Overview

Blocking a name is easy. Blocking it without breaking something is the work. Decide from evidence of what a domain serves, change a little at a time, and test in the app itself.

## When to Use

- Adding domains to, or removing them from, a blocklist or allowlist
- Finding out whether filtering causes an error
- Checking a list for mistakes before publishing it

**When NOT to use:** changing which DNS servers clients use. Use `dns-resolver-configuration`.

## The Process

### Step 1: Observe

Read the DNS log while using the app, once with filtering on and once with it off. Note which names appear and when. A name that contains "ad" or "metrics" proves nothing.

### Step 2: Classify

| Class | Meaning | Action |
|---|---|---|
| Essential | Sign-in, licences, content, updates, keep-alive | Allow |
| Mixed | Content and tracking on the same name | Allow. DNS cannot separate them. Only a filter that sees the request can remove the unwanted part, or give the empty answer that a video player waits for |
| Unwanted only | Observed to serve nothing the app needs | Block |
| Unknown | Not observed yet | Leave alone and watch |

### Step 3: Edit the list

- One lowercase hostname per line, without `http://`, path, port or trailing dot.
- Prefer exact names. Use a wildcard only when every name below it belongs to the same class.
- Record the reason, evidence and date for each entry in a comment.
- Never put the same name on the blocklist and the allowlist.

### Step 4: Check the list

```bash
python scripts/check_lists.py --block blocklist.txt --allow allowlist.txt
```

The script reports invalid names, duplicates and names found on both lists. It reads plain lists, hosts files (`0.0.0.0 name`) and simple `||name^` rules, and changes nothing. It compares exact names only, so check wildcards by hand.

### Step 5: Test on a real device

1. Clear the DNS cache on the device and in the app, or restart them.
2. Sign in, use the main functions, play and seek a video, and leave the app running for a while. Endless loading or a player error usually means that a licence, manifest, segment or keep-alive name is blocked.
3. Read the DNS log. Every blocked name should be one you expected.
4. If something broke, undo the newest half of the changes, test again, and repeat until the entry is found. Then move it to the right class.

### Step 6: Publish in small steps

Give the list to a few devices first. Keep the previous version ready, and know how long clients take to fetch an update.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "The name has 'ads' in it, so block it" | Names mislead. Check what it serves. |
| "Everyone else blocks it" | Their users may not have your app. Test it. |
| "The app opened, so it is fine" | Licence and keep-alive failures appear minutes later. |

## Red Flags

- A wildcard on a content delivery network
- Many new entries at once with no record of why
- A domain allowed permanently to hide a problem nobody investigated

## Verification

- [ ] The list check reports no errors
- [ ] Every new entry has a reason and evidence
- [ ] Sign-in and the main functions were tested on a real device after clearing the cache
- [ ] The DNS log shows no unexpected blocked names
- [ ] The previous list can be restored
