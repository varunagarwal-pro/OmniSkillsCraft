---
description: "Run a web performance audit via the web-performance-auditor persona"
disable-model-invocation: true
---

`/webperf` targets web applications specifically. Do not use it for utility libraries, CLIs, or server-only code with no browser-facing output.

## Determine the mode

**Deep mode** — activate when any of these is available:
- A Lighthouse JSON report file (e.g. `npx lighthouse <url> --output json --output-path ./report.json`)
- A PageSpeed Insights JSON response (includes Lighthouse + CrUX)
- A CrUX API response (requires `CRUX_API_KEY` or `GOOGLE_API_KEY`)
  Read that key from the environment only: never write it into a config file, a saved command or the report.
- A DevTools performance trace
- A live URL plus the `chrome-devtools` MCP server configured in the harness (the agent can capture Core Web Vitals directly via `performance_start_trace` and the other `performance_*` tools; `lighthouse_audit` excludes performance and scores only accessibility, SEO and best practices)
- The Chrome DevTools MCP CLI invoked locally (via `npx -p chrome-devtools-mcp chrome-devtools <tool>` or after `npm i -g chrome-devtools-mcp`) — the user runs commands like `chrome-devtools navigate_page 1 --url <url> && chrome-devtools performance_start_trace 1 --output-format=json` and passes the JSON output to the agent

**Quick mode** — default when none of the above are available. The agent scans source code for structural anti-patterns and labels every finding as `potential impact`.

## Run the audit

Spawn the `web-performance-auditor` subagent. Pass it explicitly:

- The files, components, or diff under review
- Any artifact paths (Lighthouse JSON, PSI JSON, CrUX response, trace) or pasted JSON content
- The target URL or page name when known
- A note on which mode you expect (Quick or Deep), so the agent surfaces missing inputs if Deep was intended

The subagent returns a scorecard (only populated with sourced values), a ranked list of findings, positive observations, and proactive recommendations.
Mark every field without a sourced value `not measured`. Never estimate or invent a metric.

## Output

Return the full audit report to the user. No synthesis or merge step is needed — this is a single-persona command.

**No reviewer of that name in this app?** Read `persona-web-performance-auditor.md` in the `references` folder of the `performance-optimization` skill, do each review yourself in that role, one after the other, and say in your report that these reviews were not independent.
