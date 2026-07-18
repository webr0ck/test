# test-api-policy-editor

Write-capable streamable-HTTP MCP server for the repository's mock policy API.
It is intentionally separate from `test-api-policy-server`, preserving the
read-only server's least-privilege boundary.

## Tools

- `add_policy_line_editor(policy_id, text)` appends a requirement.
- `update_policy_line_editor(policy_id, line_number, text)` replaces a requirement.

Tool names are distinct from the existing policy tools because the MCP platform
requires global tool-name uniqueness.

## Authentication

Register with `injection_mode=basic_auth`. The server forwards the broker-injected
`Authorization: Basic ...` header to `POLICY_API_RW_URL` and fails closed when the
header is absent or uses another scheme. No credentials are stored in this repository.

## Run

```sh
pip install -r requirements.txt
POLICY_API_RW_URL=http://127.0.0.1:9292 python server.py
```

The default MCP endpoint is `http://0.0.0.0:8012/mcp`.

## Self-service submission

```json
{
  "name": "test-api-policy-editor",
  "description": "Write-capable MCP server for adding and updating lines in the mock company policy API. Uses gateway-injected Basic authentication and exposes globally unique editor tool names.",
  "injection_mode": "basic_auth",
  "has_write_ops": true,
  "data_categories": ["internal_docs"],
  "github_repo_url": "https://github.com/webr0ck/test"
}
```
