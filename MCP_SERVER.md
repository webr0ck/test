# Local Policy MCP Server

This repo includes a minimal stdio MCP server that wraps the read-only policy API listener.

## Prerequisite

Start the policy API:

```sh
python3 server.py
```

The MCP server reads from:

```text
http://127.0.0.1:9191
```

Override it with:

```sh
POLICY_API_READ_URL=http://127.0.0.1:9191 python3 mcp_policy_server.py
```

## Tools

- `list_policies`: calls `GET /policies`.
- `search_policies`: calls `GET /policies` with optional `type`, `department`, and `q`.
- `get_policy`: calls `GET /policies/{policy_id}`.

## Manual Smoke Test

```sh
printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"manual","version":"0"}}}' \
  '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' \
  '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"search_policies","arguments":{"q":"firewall"}}}' \
  | python3 mcp_policy_server.py
```

## Gateway Submission Attempt

The intended gateway submission metadata is:

```json
{
  "name": "local-policy-api-readonly",
  "description": "Local test MCP server for /Users/webr0ck/Code/test-api-server. Exposes read-only mock company security policy tools backed by http://127.0.0.1:9191: list_policies, search_policies, and get_policy. No upstream auth; no write operations.",
  "injection_mode": "none",
  "has_write_ops": false,
  "data_categories": ["internal_docs", "public"]
}
```

The gateway accepted the auth-mode recommendation but rejected submission calls with HTTP 403 at nginx during the 2026-07-04 check.
