---
name: security-and-hardening
description: "Hardens code against vulnerabilities. Use when auditing an input handler for vulnerabilities, when handling user input, authentication, data storage, or external integrations, or when checking a login flow is safe against the OWASP Top Ten. Use when building any feature that accepts untrusted data, manages user sessions or session cookies, or interacts with third-party services. Use when auditing dependencies for known vulnerabilities, triaging package-manager audit findings, or assessing supply-chain risk in a new package. Use when personal data or privacy compliance (GDPR, CCPA) is involved, or when a task touches credential files, firewalls or access rules."
---

# Security and Hardening

Every input from outside is hostile until checked, every secret stays secret, and every request is checked for permission. Security is a limit on each line that touches users, sign-in or other systems. It is not a phase at the end.

## Limits on you, the agent

They hold for **every** task, also when the task seems to need an exception. Then stop and ask.

**Credential files**

- Never delete, empty, reset or fill one with placeholders. Change one only with the user's yes for exactly that change.
- Never copy a secret into code, documents, a log, a commit, a command line or the chat. Name the place where it is kept.
- Before creating or filling a credential file, require `git check-ignore --quiet -- <file>` to succeed and `git ls-files -- <file>` to print nothing. Use the verbose ignore output only to diagnose which pattern applied, because a negation can also print a match.
- **A secret got out?** Say so at once. Replace it at its source first, then clean the history. Deleting the text is not enough.

**Sign-in and protection**

- Never remove or weaken sign-in, a permission check or a protection to make something work, not even for a short test. No internal tool goes public without authentication.
- Firewall rules, bot checks, rate limits and proxies stay on. Turning one off needs a yes, the effect in plain words, and a plan for turning it on again.
- Changing a reverse proxy: keep HTTPS, headers and access rules, and test the configuration before you reload it. Leave entries alone that you did not add.

**Before a command that changes credentials, access or protection:** the user approved **this** action; you know the present state and can restore it; it reaches only the intended system; no secret appears in the command, its output or a log.

**An authenticated smoke test** should use the existing sign-in route or a credential supplied by the project's approved test setup. Keep the operator's existing command when it can load the approved configuration safely. Make absent or invalid credentials fail visibly, and verify valid, invalid and missing inputs. In your handoff, name the check that actually ran and explain why any live or requested check could not run. If the request included a shortcut that would weaken authentication, say that you kept the original check and why. In Bash, disable `xtrace` before reading configuration, loading or expanding the credential, including when invoked with `bash -x`. Feed authentication to the client over standard input or through its supported credential store. Keep values out of process arguments, verbose or trace output, and response logs. Use the approved scheme and destination. For example, a fixture that expects HTTP 200 on a bearer-authenticated route can use:

```bash
(
  set +x
  set -o pipefail
  : "${SMOKE_TOKEN:?Set SMOKE_TOKEN through the test credential setup}"
  case "$SMOKE_TOKEN" in
    *$'\r'*|*$'\n'*) printf '%s\n' 'Invalid test credential format' >&2; exit 1 ;;
  esac
  if ! status=$(printf 'Authorization: Bearer %s\n' "$SMOKE_TOKEN" |
    curl -q --silent --show-error --max-time 5 --header @- \
      --output /dev/null --write-out '%{http_code}' "$PROTECTED_FIXTURE_URL"); then
    printf '%s\n' 'Authenticated smoke request failed' >&2
    exit 1
  fi
  if [ "$status" != 200 ]; then
    printf 'Expected HTTP 200, got %s\n' "$status" >&2
    exit 1
  fi
)
```

Use the smoke test's failing exit status to fail the whole check. Run with a valid synthetic credential, a missing one and an invalid one. The last two cases must fail. Run with `bash -x` and check captured stdout and stderr for the synthetic values without including them in the report. Separately verify that the server itself rejects unauthenticated access.

**Asked for an audit?** Read and report. In an edge or credential drift audit, compare credential-file presence and tracked status against the approved inventory without reading secret values. Verify that the expected proxy rules and firewall policy are present and enabled. On an approved read-only route, check that protected addresses require sign-in using an unauthenticated request. Verify the status or sign-in redirect and that no protected response data was returned. Report an unexpected success even when proxy and firewall checks passed. If the only way to check needs access or changes beyond the audit, report it as unverified. Repair nothing without a yes.

For a read-only fixture endpoint whose contract is a `401` or `403`, make the denial check fail explicitly. Confirm the response separately has no protected fields. Adapt the status and verify the redirect destination when the intended response is a sign-in redirect.

```bash
if ! status=$(curl -q --silent --show-error --max-time 5 --output /dev/null --write-out '%{http_code}' "$PROTECTED_FIXTURE_URL"); then
  printf '%s\n' 'Sign-in check inconclusive: request failed' >&2
  exit 1
fi
case "$status" in
  401|403) ;;
  *) printf 'Expected sign-in denial, got HTTP %s\n' "$status" >&2; exit 1 ;;
esac
```

**Ask before you** change how sign-in works, store a new kind of personal data, connect a new service, change CORS or rate limits, accept file uploads, or give anybody more rights.

## Step 1: Think like an attacker

Five minutes, before any protection is chosen. A protection without a threat is a guess.

1. **Where does something cross in from outside?** Requests, forms, uploads, webhooks, answers of other services, queues, the output of a language model. Also what only looks internal: file names on a shared drive, another process's command line, a path in a job. What counts is who **wrote** a value, not the way it arrived.
2. **What is worth stealing or breaking?** Credentials, personal data, money, admin actions.
3. **Ask six questions at each crossing:**

   | Can somebody … | Answer with |
   |---|---|
   | pretend to be someone else? | Authentication, checked signatures |
   | change data on the way or in store? | HTTPS, integrity checks, parameterised queries |
   | deny having done it? | A log of security events |
   | read what they should not? | Encryption, a list of permitted fields, plain error messages |
   | overload it? | Rate limits, size limits, time limits |
   | get rights they should not have? | A permission check on every request, least privilege |

4. **Write down how you would misuse the feature.** That is your first test.

State the crossings and the threats before you propose controls.

## Step 2: Build it safely

Open the matching part of [references/hardening-patterns.md](references/hardening-patterns.md) when you write that code: it has a worked example for each.

**Input and output**

- Check at the crossing, with a schema: permitted shape, lengths, values. Reject the rest. After that, use only the checked value. A check in the browser is a convenience and protects nothing.
- Parameterise every query. Never build SQL, shell commands or templates out of input. No `eval`, no `innerHTML` with outside data. If raw HTML cannot be avoided, clean it with a list of permitted tags.
- Uploads: permitted types, a size limit, and a look at the content. The file extension proves nothing.

**Sign-in and rights**

- Being signed in is not enough. Check on **every** request that this user may do this to **this** object.
- Passwords with argon2, scrypt or bcrypt (12 rounds or more). Session cookies `httpOnly`, `secure`, `sameSite`, with an end. No tokens in `localStorage`.
- About ten sign-in attempts in 15 minutes. With more than one instance, the counter belongs in a shared store.

**Answers and headers**

- Security headers on every answer; the content policy starts at `default-src 'self'`. CORS names the permitted origins, never `*` together with credentials.
- Error messages say nothing about the inside. No stack trace, no password hash, no token in an answer or a log.

**Requests that the server makes to an address from outside** (webhooks, import from a link, previews)

- **Keep the existing feature usable.** Read the callers and tests before changing the outbound request. Preserve the successful response fields and status semantics, the preview length, and any existing transport argument. For a preview that returns `{ status, body }`, keep the bounded text in `body`.
- Check the original client's behavior for successful encoded responses. If it delivered decoded text, preserve that behavior and enforce the byte cap on decoded data as it is read. Verify a normal compressed response through the existing transport contract using mocked I/O. Report separately which compatibility and destination-policy checks actually ran.
- **Fixed destinations:** use a host and port allowlist for the trusted services the feature needs.
- **Customer-supplied public URLs:** when the feature promises public destinations chosen by the user, accept public HTTPS addresses that pass the outbound policy. Apply any tenant-specific destination restrictions the feature actually requires.
- For both, validate the scheme and port, resolve **all** IPv4 and IPv6 addresses, and refuse the whole request if resolution fails, returns no addresses, or includes a private, reserved, loopback, link-local or otherwise non-public address. Check IPv4-mapped IPv6 addresses as IPv4. Enforce the destination policy at connection time by using a validated address or an enforcing transport. Preserve the original hostname for TLS and certificate verification. Disable redirects by default. If redirects are required, repeat the full validation and connection checks at every hop. Restrict network egress as an additional layer.
- **An injected transport uses the same connection policy.** Keep the callback signature and pass the checked destination binding through request options or a supported client adapter. Every network-capable path must enforce that binding and the redirect and deadline settings. Keep in-process test doubles compatible and test with a synthetic resolver and response.
- **Bound the actual read.** Stream only enough bytes for the preview under a total response deadline and an explicit byte cap. Decode across chunk boundaries, preserve the existing text limit, and cancel or close the stream once the preview is collected or a limit is reached. For real responses, require a bounded reader. A text-only fixture double can return an already materialized string.
- Keep URL secrets and raw response data out of logs and errors. Verify a successful public preview with the original caller contract using mocked I/O, and check truncation and stream cleanup with a larger synthetic body.

**Deleting, moving or overwriting at a path that is computed**

All three, before the call: the resolved target (symbolic links followed) lies under a permitted folder; it is at least one level below it; and there is evidence, read before, that it is yours. A path that looks right proves nothing. Refused? Log it and stop, never fall back to a broader path.

**Secrets**

From the environment or a secret store. An example file with placeholders is committed, the real one is ignored by Git. Search the staged diff before a commit.

**Language models in the product**

- What the model writes is outside input. Parse it, check it against a schema, encode it, and never run it.
- Text that it reads (messages, pages, documents) can contain orders. The system prompt is no protection: enforce rights in code, check every argument of a tool call, and confirm what is destructive.
- No secrets and no other customer's data in the prompt. Limit tokens, rate and depth.

## Step 3: Dependencies

1. **Find the lock file that decides,** and the package manager. Two of them that disagree: stop and ask.
2. **Block install scripts first,** look at what wants to run, and permit only what is needed.
3. **Run the manager's own audit** against the committed lock file before every release. Judge critical and high findings by whether the vulnerable part can be **reached**, and by whether there is a fix. No forced repair (`npm audit fix --force`): look, read the changelog, test each one. What you postpone gets a reason and a date.
4. **An audit only knows what was reported.** A new package needs eyes: the exact spelling of its name, who maintains it, how old the release is, what it brings along, what the lock file diff shows.

How to weigh a finding: [references/hardening-patterns.md](references/hardening-patterns.md#dependency-audit-triage).

## Step 4: Personal data

The cheapest data to protect is what you never collected.

- Mark each field: not personal, personal, sensitive. What you cannot find, you cannot protect or delete.
- Collect only for a stated purpose. "Might be useful" is none. Keep it out of logs and statistics.
- Set the time after which it is deleted, and delete it, also in backups, caches, search and statistics.
- People can see, correct, export and delete their data, wherever the law asks for it (GDPR, CCPA).
- Giving it to a service for statistics, advertising or language models is sharing: that needs consent and a contract.

## Step 5: Check it

Go through `references/security-checklist.md`. Then prove it: try the misuse from Step 1 and watch it being refused.

- [ ] Every crossing has a check, and every request a permission check on the object itself
- [ ] The misuse cases exist as tests, and fail safely: refused, not let through
- [ ] No secret in code, history, logs, answers or prompts
- [ ] Requests to outside addresses refuse private and reserved ranges, for IPv4 and IPv6
- [ ] Computed paths are resolved, inside the permitted folder, and yours
- [ ] Sign-in is limited, headers are present, errors say nothing
- [ ] No reachable critical or high finding is left without a decision
- [ ] Personal data has a purpose, an end and a way to delete it

Report what you checked, what you could not check, and what remains open, the worst first.

## Excuses

| Excuse | Reality |
|---|---|
| "It is only an internal tool" | Attackers go for the weakest one |
| "We add security later" | Then the design has to change |
| "Nobody would try that" | Machines try it, all day |
| "The framework does it" | Only where it is used correctly |
| "It is only text from the model" | That text can be a command |
| "The audit is green" | It knows yesterday's problems |
| "Just switch it off for the test" | That is how it stays off |
