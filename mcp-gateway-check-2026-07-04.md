# MCP Gateway Tool Check - 2026-07-04

Run context:

```json
{
  "cwd": "/Users/webr0ck/Code/test-api-server",
  "timestamp_local": "2026-07-04T17:22:23+08:00",
  "timezone": "Asia/Singapore",
  "scope": "mcp__mcp_gateway tools exposed to Codex plus registered MCP tools visible through the gateway",
  "safety_note": "State-changing operations were tested only with nonexistent or invalid inputs. No real enable, disable, submit, write, or active-response action was intentionally performed."
}
```

## Status

Overall: degraded.

Working:
- `platform_info`
- `list_available_mcps`
- `get_my_profile`
- `enrollment_status`
- `list_registered_tools`
- `plan_mcp_server`
- `invoke_tool` against `get_auth_mode_recommendation` with valid args

Blocked by policy/profile:
- `ping` is active in registry but disabled for this profile.
- Generic `invoke_tool` calls to `echo_args`, `word_count`, `reverse_text`, and `example_tool` returned entitlement denial.

Blocked by missing credential or enrollment:
- `grafana-query`: shared service credential not provisioned.
- `gitea-repos`: shared service credential not provisioned.
- `wazuh-siem`: shared service credential not provisioned.
- `netbox-query`: OAuth enrollment required.
- `m365-graph`: no credential_id, refused unauthenticated forwarding.

Miswired or name mismatch symptoms:
- `rag_assistant` wrapper returns `Unknown tool: rag-assistant`.
- `self_service_mcp` wrapper returns `Unknown tool: self-service-mcp`.
- `search-kb` is registered but generic invocation returns `Unknown tool: search-kb`.
- `lab-tickets-query` generic call with `list_tickets` returns tool not found.
- `notes-store` generic call with `list_notes` returns tool not found.

Self-service API auth issue:
- `check_submission_status` and `submit_mcp_server` reached the upstream self-service API but returned `unauthenticated`.

## Request And Response Log

### 1. `mcp__mcp_gateway.ping`

Request:

```json
{}
```

Response:

```text
tool call error: tool call failed for `mcp-gateway/ping`

Caused by:
    Mcp error: -32003: Access denied by policy({"reasons":["mcp_disabled_for_profile"]})
```

### 2. `mcp__mcp_gateway.platform_info`

Request:

```json
{}
```

Response:

```json
{
  "platform": "MCP Security Platform",
  "version": "1.0.0",
  "environment": "development",
  "authenticated_as": "alice@corp",
  "auth_method": "oidc",
  "roles": [
    "admin",
    "agent",
    "auditor",
    "manager",
    "platform_admin",
    "readonly",
    "security_reviewer",
    "server_owner",
    "user",
    "offline_access",
    "grafana-admin"
  ]
}
```

### 3. `mcp__mcp_gateway.list_available_mcps`

Request:

```json
{}
```

Response:

```json
{
  "tools": [
    {"tool_name":"check_submission_status","description":"Poll the status of an MCP server submission including scan results and reviewer notes.","status":"active","risk_level":"low","enabled_for_your_profile":true},
    {"tool_name":"dex-calendar","description":"Access user calendar via Dex-issued token","status":"active","risk_level":"low","enabled_for_your_profile":true},
    {"tool_name":"echo_args","description":"Reflect back the supplied arguments, hashed for integrity verification.","status":"active","risk_level":"low","enabled_for_your_profile":true},
    {"tool_name":"example_tool","description":"example_tool from demo-selfservice","status":"active","risk_level":"low","enabled_for_your_profile":true},
    {"tool_name":"get_auth_mode_recommendation","description":"Get a recommended authentication injection mode based on answers about the upstream system.","status":"active","risk_level":"low","enabled_for_your_profile":true},
    {"tool_name":"get_server_scaffold","description":"Get starter scaffold code (server.py, requirements.txt, Dockerfile, README) for an MCP server auth mode.","status":"active","risk_level":"low","enabled_for_your_profile":true},
    {"tool_name":"gitea-repos","description":"Browse and manage Gitea repositories (lab Bitbucket equivalent) via MCP","status":"active","risk_level":"low","enabled_for_your_profile":true},
    {"tool_name":"grafana-query","description":"Query Grafana dashboards and panels via MCP","status":"active","risk_level":"low","enabled_for_your_profile":true},
    {"tool_name":"lab-tickets-query","description":"Lab ticket management via RFC 8693 token exchange (PRD-0002 Case 4). Proxy exchanges caller's KC token for aud=lab-tickets; RS validates azp=mcp-proxy.","status":"active","risk_level":"medium","enabled_for_your_profile":true},
    {"tool_name":"m365-graph","description":"Microsoft 365 / Entra ID tools via Graph API - list users, groups, mail, Teams","status":"active","risk_level":"medium","enabled_for_your_profile":true},
    {"tool_name":"netbox-query","description":"Query NetBox DCIM/IPAM via MCP","status":"active","risk_level":"low","enabled_for_your_profile":true},
    {"tool_name":"notes-store","description":"Create and retrieve user-isolated notes. User identity injected as X-User-Sub header by proxy.","status":"active","risk_level":"low","enabled_for_your_profile":true},
    {"tool_name":"ping","description":"Liveness check - returns server identity, caller, and current timestamp.","status":"active","risk_level":"low","enabled_for_your_profile":false},
    {"tool_name":"plan_mcp_server","description":"Start the MCP server onboarding flow. Describe what you want to build and get guided questions.","status":"active","risk_level":"low","enabled_for_your_profile":true},
    {"tool_name":"rag-assistant","description":"Search platform documentation and return code examples for MCP server developers. Read-only. No credentials required.","status":"active","risk_level":"medium","enabled_for_your_profile":true},
    {"tool_name":"reverse_text","description":"Return the input string reversed.","status":"active","risk_level":"low","enabled_for_your_profile":true},
    {"tool_name":"search-kb","description":"Full-text search over MCP security knowledge base. All authenticated users share the same search index.","status":"active","risk_level":"low","enabled_for_your_profile":true},
    {"tool_name":"self-service-mcp","description":"Per-identity MCP permission management: list, enable/disable MCPs and functions per profile.","status":"active","risk_level":"low","enabled_for_your_profile":true},
    {"tool_name":"submit_mcp_server","description":"Create and submit an MCP server for automated scan and security team review.","status":"active","risk_level":"medium","enabled_for_your_profile":true},
    {"tool_name":"wazuh-siem","description":"Wazuh SIEM: list alerts, agents, rules, and trigger active responses. Service-account auth (Wazuh API JWT).","status":"active","risk_level":"high","enabled_for_your_profile":true},
    {"tool_name":"word_count","description":"Count words and characters in the input string.","status":"active","risk_level":"low","enabled_for_your_profile":true}
  ],
  "total": 21
}
```

### 4. `mcp__mcp_gateway.get_my_profile`

Request:

```json
{}
```

Response:

```json
{
  "principal": "alice@corp",
  "mcps": [
    {"server_name":"check_submission_status","enabled":true,"allowed_functions":null},
    {"server_name":"ping","enabled":false,"allowed_functions":null}
  ]
}
```

### 5. `mcp__mcp_gateway.enrollment_status`

Request:

```json
{}
```

Response:

```json
{
  "services": [
    {"service":"m365","enrolled":false,"enrollment_url":"https://100.119.138.35:8443/auth/enroll/m365"},
    {"service":"bitbucket","enrolled":false,"enrollment_url":"https://100.119.138.35:8443/auth/enroll/bitbucket"},
    {"service":"dex","enrolled":false,"enrollment_url":"https://100.119.138.35:8443/auth/enroll/dex"},
    {"service":"netbox","enrolled":false,"enrollment_url":"https://100.119.138.35:8443/auth/enroll/netbox"}
  ],
  "pending_count": 4,
  "instructions": "Open each enrollment_url in your browser while authenticated to the proxy. After completing the Microsoft/OAuth consent flow, retry the tool call."
}
```

### 6. `mcp__mcp_gateway.list_registered_tools`

Request:

```json
{"status":"all"}
```

Response:

```json
{
  "tools": [
    {"name":"check_submission_status","version":"1.0.0","status":"active","risk_score":5,"upstream_url":"http://lab-mcp-self-service:8000/mcp"},
    {"name":"dex-calendar","version":"1.0.0","status":"active","risk_score":15,"upstream_url":"http://lab-dex:5556/mcp"},
    {"name":"echo_args","version":"1.0.0","status":"active","risk_score":20,"upstream_url":"http://lab-mcp-echo:8000/mcp"},
    {"name":"example_tool","version":"1.0.0","status":"active","risk_score":20,"upstream_url":"http://lab-mcp-demo-selfservice:8000/mcp"},
    {"name":"get_auth_mode_recommendation","version":"1.0.0","status":"active","risk_score":5,"upstream_url":"http://lab-mcp-self-service:8000/mcp"},
    {"name":"get_server_scaffold","version":"1.0.0","status":"active","risk_score":5,"upstream_url":"http://lab-mcp-self-service:8000/mcp"},
    {"name":"gitea-repos","version":"1.0.0","status":"active","risk_score":10,"upstream_url":"http://lab-mcp-gitea:8000/mcp"},
    {"name":"grafana-query","version":"1.0.0","status":"active","risk_score":10,"upstream_url":"http://lab-mcp-grafana:8000/mcp"},
    {"name":"lab-tickets-query","version":"1.0.0","status":"active","risk_score":30,"upstream_url":"http://lab-mcp-lab-tickets:8000/mcp"},
    {"name":"m365-graph","version":"1.0.0","status":"active","risk_score":35,"upstream_url":"http://lab-mcp-m365:8000/mcp"},
    {"name":"netbox-query","version":"1.0.0","status":"active","risk_score":10,"upstream_url":"http://mcp-netbox:8000/mcp"},
    {"name":"notes-store","version":"1.0.0","status":"active","risk_score":15,"upstream_url":"http://lab-mcp-notes:8000/mcp"},
    {"name":"ping","version":"1.0.0","status":"active","risk_score":5,"upstream_url":"http://lab-mcp-echo:8000/mcp"},
    {"name":"plan_mcp_server","version":"1.0.0","status":"active","risk_score":5,"upstream_url":"http://lab-mcp-self-service:8000/mcp"},
    {"name":"rag-assistant","version":"1.0.0","status":"active","risk_score":30,"upstream_url":"http://lab-rag-assistant:8000/mcp"},
    {"name":"reverse_text","version":"1.0.0","status":"active","risk_score":20,"upstream_url":"http://lab-mcp-demo-uploaded:8000/mcp"},
    {"name":"search-kb","version":"1.0.0","status":"active","risk_score":10,"upstream_url":"http://lab-mcp-search:8000/mcp"},
    {"name":"self-service-mcp","version":"1.0.0","status":"active","risk_score":10,"upstream_url":"http://lab-mcp-self-service:8000/mcp"},
    {"name":"submit_mcp_server","version":"1.0.0","status":"active","risk_score":30,"upstream_url":"http://lab-mcp-self-service:8000/mcp"},
    {"name":"wazuh-siem","version":"1.0.0","status":"active","risk_score":75,"upstream_url":"http://lab-mcp-wazuh:8000/mcp"},
    {"name":"word_count","version":"1.0.0","status":"active","risk_score":20,"upstream_url":"http://lab-mcp-demo-uploaded:8000/mcp"}
  ],
  "total": 21
}
```

### 7. `mcp__mcp_gateway.invoke_tool` -> `echo_args`

Request:

```json
{
  "tool_name": "echo_args",
  "method": "tools/call",
  "arguments": {
    "name": "echo_args",
    "arguments": {
      "message": "health-check",
      "timestamp": "2026-07-04T00:00:00+08:00"
    }
  }
}
```

Response:

```text
Access denied: not entitled to this tool's server
```

### 8. `mcp__mcp_gateway.grafana_query`

Request:

```json
{"query":"health"}
```

Response:

```text
tool call error: tool call failed for `mcp-gateway/grafana-query`

Caused by:
    Mcp error: -32011: Service credential not provisioned for 'grafana'({"service":"grafana","action":"contact_admin","instructions":"The 'grafana' tool uses a shared service credential that a platform administrator must provision. Contact your platform admin; this is not something you can self-enroll."})
```

### 9. `mcp__mcp_gateway.netbox_query`

Request:

```json
{"resource":"status"}
```

Response:

```text
tool call error: tool call failed for `mcp-gateway/netbox-query`

Caused by:
    Mcp error: -32010: OAuth enrollment required for 'netbox'. Open this URL in your browser while signed in to the proxy, then retry the tool: https://100.119.138.35:8443/auth/enroll/netbox({"service":"netbox","enrollment_url":"https://100.119.138.35:8443/auth/enroll/netbox","action":"open_browser","instructions":"Open https://100.119.138.35:8443/auth/enroll/netbox in your browser while authenticated to the proxy. After completing consent, retry this tool call."})
```

### 10. `mcp__mcp_gateway.gitea_repos`

Request:

```json
{}
```

Response:

```text
tool call error: tool call failed for `mcp-gateway/gitea-repos`

Caused by:
    Mcp error: -32011: Service credential not provisioned for 'gitea'({"service":"gitea","action":"contact_admin","instructions":"The 'gitea' tool uses a shared service credential that a platform administrator must provision. Contact your platform admin; this is not something you can self-enroll."})
```

### 11. `mcp__mcp_gateway.rag_assistant`

Request:

```json
{"query":"health check MCP server","limit":3}
```

Response:

```text
Unknown tool: rag-assistant
```

### 12. `mcp__mcp_gateway.self_service_mcp`

Request:

```json
{}
```

Response:

```text
Unknown tool: self-service-mcp
```

### 13. `mcp__mcp_gateway.plan_mcp_server`

Request:

```json
{"intent":"health check a read-only MCP server"}
```

Response:

```json
{
  "intent": "health check a read-only MCP server",
  "next_step": "Answer the questions below, then call get_auth_mode_recommendation",
  "auth_questions": [
    "Does your server call any upstream system that requires authentication? (yes/no)",
    "If yes: is the upstream the same Keycloak instance this platform uses? (yes/no)",
    "If external: Microsoft Entra, static API key/bearer, or another OAuth IdP?",
    "If API key / bearer: is one shared credential used for all callers, or does each user have their own?",
    "If per-user: stored credentials or live OAuth token exchange?"
  ],
  "data_questions": [
    "What categories of data does the server expose? (pii / financial / health / internal_docs / source_code / email_calendar / infrastructure / public)",
    "Does the server perform write operations (create/update/delete)? (yes/no)"
  ],
  "decision_tree": [],
  "hint": "Once you have the answers, call get_auth_mode_recommendation."
}
```

### 14. `mcp__mcp_gateway.get_server_scaffold`

Request:

```json
{"injection_mode":"none"}
```

Response:

```json
{
  "error": "scaffold_unavailable",
  "detail": "Could not fetch scaffold from platform."
}
```

### 15. `mcp__mcp_gateway.m365_graph`

Request:

```json
{"tool":"list_users","arguments":{"top":1}}
```

Response:

```text
tool call error: tool call failed for `mcp-gateway/m365-graph`

Caused by:
    Mcp error: -32603: Tool invocation failed: entra_client_credentials: tool f100a4c6-e39d-45ef-ac6c-13d29d456bc2 has no credential_id; refusing to forward unauthenticated request
```

### 16. `mcp__mcp_gateway.wazuh_siem`

Request:

```json
{"tool_name":"wazuh_cluster_health","arguments":{}}
```

Response:

```text
tool call error: tool call failed for `mcp-gateway/wazuh-siem`

Caused by:
    Mcp error: -32011: Service credential not provisioned for 'wazuh'({"service":"wazuh","action":"contact_admin","instructions":"The 'wazuh' tool uses a shared service credential that a platform administrator must provision. Contact your platform admin; this is not something you can self-enroll."})
```

### 17. `mcp__mcp_gateway.wazuh_siem`

Request:

```json
{"tool_name":"wazuh_list_agents","arguments":{"limit":1}}
```

Response:

```text
tool call error: tool call failed for `mcp-gateway/wazuh-siem`

Caused by:
    Mcp error: -32011: Service credential not provisioned for 'wazuh'({"service":"wazuh","action":"contact_admin","instructions":"The 'wazuh' tool uses a shared service credential that a platform administrator must provision. Contact your platform admin; this is not something you can self-enroll."})
```

### 18. `mcp__mcp_gateway.check_submission_status`

Request:

```json
{"server_id":"00000000-0000-0000-0000-000000000000"}
```

Response:

```json
{
  "error": "api_error",
  "detail": "{\"error\":\"unauthenticated\",\"error_description\":\"No valid identity could be resolved. Provide mTLS client cert or Authorization: Bearer <token>.\",\"request_id\":\"req_BqKyy0RgkBrp3MPD_kBlRA\"}"
}
```

### 19. `mcp__mcp_gateway.rag_assistant`

Request:

```json
{"query":"authentication","limit":1}
```

Response:

```text
Unknown tool: rag-assistant
```

### 20. `mcp__mcp_gateway.self_service_mcp`

Request:

```json
{"function_name":"list"}
```

Response:

```text
Unknown tool: self-service-mcp
```

### 21. `mcp__mcp_gateway.enable_mcp_server`

Request:

```json
{"server_name":"__healthcheck_nonexistent__"}
```

Response:

```text
Error: MCP '__healthcheck_nonexistent__' not found in registry
```

### 22. `mcp__mcp_gateway.disable_mcp_server`

Request:

```json
{"server_name":"__healthcheck_nonexistent__"}
```

Response:

```text
Error: MCP '__healthcheck_nonexistent__' not found in registry
```

### 23. `mcp__mcp_gateway.submit_mcp_server`

Request:

```json
{
  "name": "",
  "description": "",
  "injection_mode": "invalid",
  "has_write_ops": false,
  "data_categories": []
}
```

Response:

```json
{
  "error": "create_failed",
  "detail": "{\"error\":\"unauthenticated\",\"error_description\":\"No valid identity could be resolved. Provide mTLS client cert or Authorization: Bearer <token>.\",\"request_id\":\"req_nbst2XApg09RMJzrzckjgQ\"}"
}
```

### 24. `mcp__mcp_gateway.invoke_tool` -> `get_auth_mode_recommendation`, invalid args

Request:

```json
{
  "tool_name": "get_auth_mode_recommendation",
  "method": "tools/call",
  "arguments": {
    "name": "get_auth_mode_recommendation",
    "arguments": {
      "upstream_auth_required": false,
      "data_categories": ["public"],
      "has_write_ops": false
    }
  }
}
```

Response:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "Error executing tool get_auth_mode_recommendation: 1 validation error for get_auth_mode_recommendationArguments\nhas_upstream_auth\n  Field required [type=missing, input_value={'upstream_auth_required'... 'has_write_ops': False}, input_type=dict]\n    For further information visit https://errors.pydantic.dev/2.13/v/missing"
      }
    ],
    "isError": true
  },
  "meta": {
    "audit_id": "4585a765-40bf-4e62-8bf5-4bbd46cc3366",
    "latency_ms": 77,
    "trust_tier": 2,
    "server_id": "e308f702-3786-40c3-bceb-89d7bbda5f46",
    "sensitivity_label": null
  }
}
```

### 25. `mcp__mcp_gateway.invoke_tool` -> `search-kb`, wrong inner tool name

Request:

```json
{
  "tool_name": "search-kb",
  "method": "tools/call",
  "arguments": {
    "name": "search",
    "arguments": {
      "query": "health check",
      "limit": 1
    }
  }
}
```

Response:

```text
Tool 'search' not found in registry
```

### 26. `mcp__mcp_gateway.invoke_tool` -> `word_count`

Request:

```json
{
  "tool_name": "word_count",
  "method": "tools/call",
  "arguments": {
    "name": "word_count",
    "arguments": {
      "text": "health check"
    }
  }
}
```

Response:

```text
Access denied: not entitled to this tool's server
```

### 27. `mcp__mcp_gateway.invoke_tool` -> `get_auth_mode_recommendation`, valid args

Request:

```json
{
  "tool_name": "get_auth_mode_recommendation",
  "method": "tools/call",
  "arguments": {
    "name": "get_auth_mode_recommendation",
    "arguments": {
      "has_upstream_auth": false,
      "same_keycloak": false,
      "upstream_type": "none",
      "credential_scope": "none",
      "data_categories": ["public"],
      "has_write_ops": false
    }
  }
}
```

Response:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "{\n  \"recommended_mode\": \"none\",\n  \"reason\": \"No credential injection needed.\",\n  \"next_tool\": \"submit_mcp_server\",\n  \"hint\": \"Pass injection_mode='none' to submit_mcp_server.\"\n}"
      }
    ],
    "isError": false
  },
  "meta": {
    "audit_id": "11cdac3e-e8f4-4f77-9626-0222e6ff00d2",
    "latency_ms": 89,
    "trust_tier": 2,
    "server_id": "e308f702-3786-40c3-bceb-89d7bbda5f46",
    "sensitivity_label": null
  }
}
```

### 28. `mcp__mcp_gateway.invoke_tool` -> `search-kb`, matching inner name

Request:

```json
{
  "tool_name": "search-kb",
  "method": "tools/call",
  "arguments": {
    "name": "search-kb",
    "arguments": {
      "query": "health check",
      "limit": 1
    }
  }
}
```

Response:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "Unknown tool: search-kb"
      }
    ],
    "isError": true
  },
  "meta": {
    "audit_id": "4659dcc8-882a-4939-9931-6cd5136b4f0a",
    "latency_ms": 77,
    "trust_tier": 2,
    "server_id": "0a6aa8c5-f557-43a3-940f-d9fcefc36bdb",
    "sensitivity_label": null
  }
}
```

### 29. `mcp__mcp_gateway.invoke_tool` -> `reverse_text`

Request:

```json
{
  "tool_name": "reverse_text",
  "method": "tools/call",
  "arguments": {
    "name": "reverse_text",
    "arguments": {
      "text": "health check"
    }
  }
}
```

Response:

```text
Access denied: not entitled to this tool's server
```

### 30. `mcp__mcp_gateway.invoke_tool` -> `example_tool`

Request:

```json
{
  "tool_name": "example_tool",
  "method": "tools/call",
  "arguments": {
    "name": "example_tool",
    "arguments": {
      "message": "health check"
    }
  }
}
```

Response:

```text
Access denied: not entitled to this tool's server
```

### 31. `mcp__mcp_gateway.invoke_tool` -> `lab-tickets-query`

Request:

```json
{
  "tool_name": "lab-tickets-query",
  "method": "tools/call",
  "arguments": {
    "name": "list_tickets",
    "arguments": {
      "limit": 1
    }
  }
}
```

Response:

```text
Tool 'list_tickets' not found in registry
```

### 32. `mcp__mcp_gateway.invoke_tool` -> `notes-store`

Request:

```json
{
  "tool_name": "notes-store",
  "method": "tools/call",
  "arguments": {
    "name": "list_notes",
    "arguments": {
      "limit": 1
    }
  }
}
```

Response:

```text
Tool 'list_notes' not found in registry
```

## Local MCP Server Add Attempt - 2026-07-04

User request:

```text
try to add new mcp-server for ~/Code/test-api-server which already runned localy
```

Local API status:

```text
GET http://127.0.0.1:9191/health -> HTTP 200 {"status": "ok"}
GET http://127.0.0.1:9292/health -> HTTP 200 {"status": "ok"}
```

Local MCP wrapper added:

```text
/Users/webr0ck/Code/test-api-server/mcp_policy_server.py
```

Local MCP server name:

```text
local-policy-api-readonly
```

Local MCP tools:

```text
list_policies
search_policies
get_policy
```

Verification:

```text
python3 -m unittest test_mcp_policy_server.py
.....
Ran 5 tests in 0.009s
OK

python3 -m unittest
.............
Ran 13 tests in 1.042s
OK
```

Manual stdio MCP smoke-test request:

```json
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"manual","version":"0"}}}
{"jsonrpc":"2.0","id":2,"method":"tools/list"}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"search_policies","arguments":{"q":"firewall"}}}
```

Manual stdio MCP smoke-test response:

```json
{"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"2024-11-05","capabilities":{"tools":{}},"serverInfo":{"name":"local-policy-api-readonly","version":"0.1.0"}}}
{"jsonrpc":"2.0","id":2,"result":{"tools":[{"name":"list_policies","description":"List all mock company security policies from the local read-only policy API.","inputSchema":{"type":"object","properties":{},"additionalProperties":false}},{"name":"search_policies","description":"Search mock company security policies by type, department, or free-text query.","inputSchema":{"type":"object","properties":{"type":{"type":"string","description":"Exact policy type filter, for example network."},"department":{"type":"string","description":"Exact department filter, for example Security."},"q":{"type":"string","description":"Free-text search across title, type, department, and lines."}},"additionalProperties":false}},{"name":"get_policy","description":"Return one mock company security policy by policy id.","inputSchema":{"type":"object","properties":{"policy_id":{"type":"string","description":"Policy id, for example incident-response or network-segmentation."}},"required":["policy_id"],"additionalProperties":false}}]}}
{"jsonrpc":"2.0","id":3,"result":{"content":[{"type":"text","text":"{\n  \"policies\": [\n    {\n      \"department\": \"IT Operations\",\n      \"id\": \"network-segmentation\",\n      \"lines\": [\n        \"Production, corporate, and guest networks must be segmented with explicit firewall rules.\",\n        \"Inbound administrative access is limited to approved management networks.\",\n        \"Firewall changes require documented business justification and review.\"\n      ],\n      \"title\": \"Network Segmentation\",\n      \"type\": \"network\"\n    }\n  ]\n}"}]}}
```

### 33. `mcp__mcp_gateway.plan_mcp_server`

Request:

```json
{
  "intent": "Register a local test MCP server for /Users/webr0ck/Code/test-api-server. It should expose read-only mock company security policy tools backed by the already running local HTTP API at http://127.0.0.1:9191. Tools: list_policies, search_policies, get_policy. No upstream authentication for the read-only API. Data is internal_docs/public test data. No write operations."
}
```

Response:

```text
tool call error: tool call failed for `mcp-gateway/plan_mcp_server`

Caused by:
    Transport send error: Transport [rmcp::transport::worker::WorkerTransport<rmcp::transport::streamable_http_client::StreamableHttpClientWorker<rmcp::transport::auth::AuthClient<codex_rmcp_client::http_client_adapter::StreamableHttpClientAdapter>>>] error: unexpected server response: HTTP 403: <html>
    <head><title>403 Forbidden</title></head>
    <body>
    <center><h1>403 Forbidden</h1></center>
    <hr><center>nginx/1.30.1</center>
    </body>
    </html>
```

### 34. `mcp__mcp_gateway.invoke_tool` -> `get_auth_mode_recommendation`

Request:

```json
{
  "tool_name": "get_auth_mode_recommendation",
  "method": "tools/call",
  "arguments": {
    "name": "get_auth_mode_recommendation",
    "arguments": {
      "has_upstream_auth": false,
      "same_keycloak": false,
      "upstream_type": "none",
      "credential_scope": "none",
      "data_categories": ["internal_docs", "public"],
      "has_write_ops": false
    }
  }
}
```

Response:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "{\n  \"recommended_mode\": \"none\",\n  \"reason\": \"No credential injection needed.\",\n  \"next_tool\": \"submit_mcp_server\",\n  \"hint\": \"Pass injection_mode='none' to submit_mcp_server.\"\n}"
      }
    ],
    "isError": false
  },
  "meta": {
    "audit_id": "411e09a1-435b-4318-8699-4d918e4c681d",
    "latency_ms": 68,
    "trust_tier": 2,
    "server_id": "e308f702-3786-40c3-bceb-89d7bbda5f46",
    "sensitivity_label": null
  }
}
```

### 35. `mcp__mcp_gateway.submit_mcp_server`

Request:

```json
{
  "name": "local-policy-api-readonly",
  "description": "Local test MCP server for /Users/webr0ck/Code/test-api-server. Exposes read-only mock company security policy tools backed by http://127.0.0.1:9191: list_policies, search_policies, and get_policy. No upstream auth; no write operations.",
  "injection_mode": "none",
  "has_write_ops": false,
  "data_categories": ["internal_docs", "public"]
}
```

Response:

```text
tool call error: tool call failed for `mcp-gateway/submit_mcp_server`

Caused by:
    Transport send error: Transport [rmcp::transport::worker::WorkerTransport<rmcp::transport::streamable_http_client::StreamableHttpClientWorker<rmcp::transport::auth::AuthClient<codex_rmcp_client::http_client_adapter::StreamableHttpClientAdapter>>>] error: unexpected server response: HTTP 403: <html>
    <head><title>403 Forbidden</title></head>
    <body>
    <center><h1>403 Forbidden</h1></center>
    <hr><center>nginx/1.30.1</center>
    </body>
    </html>
```

### 36. `mcp__mcp_gateway.invoke_tool` -> `submit_mcp_server`

Request:

```json
{
  "tool_name": "submit_mcp_server",
  "method": "tools/call",
  "arguments": {
    "name": "submit_mcp_server",
    "arguments": {
      "name": "local-policy-api-readonly",
      "description": "Local test MCP server for /Users/webr0ck/Code/test-api-server. Exposes read-only mock company security policy tools backed by http://127.0.0.1:9191: list_policies, search_policies, and get_policy. No upstream auth; no write operations.",
      "injection_mode": "none",
      "has_write_ops": false,
      "data_categories": ["internal_docs", "public"]
    }
  }
}
```

Response:

```text
tool call error: tool call failed for `mcp-gateway/invoke_tool`

Caused by:
    Transport send error: Transport [rmcp::transport::worker::WorkerTransport<rmcp::transport::streamable_http_client::StreamableHttpClientWorker<rmcp::transport::auth::AuthClient<codex_rmcp_client::http_client_adapter::StreamableHttpClientAdapter>>>] error: unexpected server response: HTTP 403: <html>
    <head><title>403 Forbidden</title></head>
    <body>
    <center><h1>403 Forbidden</h1></center>
    <hr><center>nginx/1.30.1</center>
    </body>
    </html>
```

### 37. `mcp__mcp_gateway.invoke_tool` -> `plan_mcp_server`

Request:

```json
{
  "tool_name": "plan_mcp_server",
  "method": "tools/call",
  "arguments": {
    "name": "plan_mcp_server",
    "arguments": {
      "intent": "Register a local test MCP server for /Users/webr0ck/Code/test-api-server exposing read-only policy tools over the already running local API at http://127.0.0.1:9191."
    }
  }
}
```

Response:

```text
tool call error: tool call failed for `mcp-gateway/invoke_tool`

Caused by:
    Transport send error: Transport [rmcp::transport::worker::WorkerTransport<rmcp::transport::streamable_http_client::StreamableHttpClientWorker<rmcp::transport::auth::AuthClient<codex_rmcp_client::http_client_adapter::StreamableHttpClientAdapter>>>] error: unexpected server response: HTTP 403: <html>
    <head><title>403 Forbidden</title></head>
    <body>
    <center><h1>403 Forbidden</h1></center>
    <hr><center>nginx/1.30.1</center>
    </body>
    </html>
```

### 38. `mcp__mcp_gateway.invoke_tool` -> `get_server_scaffold`

Request:

```json
{
  "tool_name": "get_server_scaffold",
  "method": "tools/call",
  "arguments": {
    "name": "get_server_scaffold",
    "arguments": {
      "injection_mode": "none"
    }
  }
}
```

Response:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "{\n  \"error\": \"scaffold_unavailable\",\n  \"detail\": \"Could not fetch scaffold from platform.\"\n}"
      }
    ],
    "isError": false
  },
  "meta": {
    "audit_id": "8fe648ae-a47c-46d2-8eca-690dc81752f3",
    "latency_ms": 217,
    "trust_tier": 2,
    "server_id": "e308f702-3786-40c3-bceb-89d7bbda5f46",
    "sensitivity_label": null
  }
}
```
