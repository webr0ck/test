# test-report-server

Read-only MCP server exposing this repo's own committed mcp-security-platform
test/acceptance reports (`reports/*.md`) as callable tools — built to be
onboarded via the real, normal mcp-security-platform self-service flow
(`plan_mcp_server` → `submit_mcp_server` → scan → admin review → provide URL
→ discover → activate → entitle → invoke), not a portal-only demo.

Deliberately scanner-clean, matching this repo's `fixed_mcp_test_server.py`:
streamable-HTTP transport only, no SSE, no outbound network calls (reports
are bundled files, read from local disk at startup — never a caller-supplied
URL), no embedded high-entropy data. `injection_mode=none`.

## Run

```sh
pip install -r requirements.txt
python server.py
```

Binds via FastMCP's streamable-HTTP transport, default `0.0.0.0:8000`,
override with `HOST`/`PORT` env vars. MCP endpoint: `http://<host>:<port>/mcp`.

## Tools

- `list_reports` — list every bundled report's id, title, and date.
- `get_report(report_id)` — return one full report's markdown content.
- `search_findings(query)` — free-text, case-insensitive search across every
  bundled report's lines.

## Reports bundled

- `platform-fixes-and-new-servers-2026-07-14` — the 2026-07-14/07-15 fix log
  (8 real platform bugs found + fixed live: `m365-graph` blank-env-var
  fallback, `echo whoami` WAF false-positive, `allow_http_dev` never wired,
  premature SSRF-validation of an empty `upstream_url`, an `audit_events`
  CHECK-constraint violation blocking every real approval, `discover-tools`
  missing `X-User-Sub`, the `service_name` credential-lookup gap, and the
  `trust_tier` promotion-path fix).

## Submission metadata (for `submit_mcp_server`)

```json
{
  "name": "test-report-server-<date>",
  "description": "Read-only MCP server serving this repo's own committed mcp-security-platform test/acceptance reports via list_reports/get_report/search_findings. No upstream auth, no write operations, no outbound network calls.",
  "injection_mode": "none",
  "has_write_ops": false,
  "data_categories": ["internal_docs"]
}
```
