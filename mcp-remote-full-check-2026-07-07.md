# MCP Remote Full Check - 2026-07-07

## Run Context

```json
{
  "timestamp_local": "2026-07-07T21:28:36.437458+08:00",
  "runner": "Codex from C:/brain via SSH and direct Tailscale",
  "target": "100.119.138.35",
  "prompt": "~/Code/test-api-server/remote-full-check-prompt-2026-07-07.md",
  "auth": "OAuth 2.1 authorization-code PKCE as alice; tokens redacted",
  "gateway_used": "https://100.119.138.35:8443/mcp",
  "prompt_gateway_url_result": "http://100.119.138.35:8000/health/ready returned 403 INGRESS_DENIED"
}
```

## Status

Overall: blocked/degraded. Basic remote reachability and PKCE MCP access work, and the planning/recommendation tools respond, but the self-service onboarding flow does not complete end-to-end: scaffold generation returns scaffold_unavailable and submission creation fails via unauthenticated internal platform calls.

### Working
- test-api-server started on target and both listeners are reachable over Tailscale: :9191 /health 200, :9292 /health 200.
- Public gateway ingress is healthy at https://100.119.138.35:8443/health/ready (200).
- OAuth 2.1 authorization-code PKCE login succeeded for alice; MCP initialize, tools/list, platform_info, profile and registry listing worked.
- Prior 2026-07-04 profile issue changed: alice now sees all listed MCPs enabled_for_your_profile=true, and get_my_profile returns an empty override list rather than ping disabled.
- plan_mcp_server readonly: HTTP 200; {"jsonrpc":"2.0","id":11,"result":{"content":[{"type":"text","text":"{\n  \"intent\": \"Register test-api-readonly, a read-only policy lookup API at http://100.119.138.35:9191 with no upstream auth and GET-only policy endpoints.\",\n  \"next_step\": \"Answer t
- recommend readonly auth mode: HTTP 200; {"jsonrpc":"2.0","id":12,"result":{"content":[{"type":"text","text":"{\n  \"recommended_mode\": \"none\",\n  \"reason\": \"No credential injection needed.\",\n  \"next_tool\": \"submit_mcp_server\",\n  \"hint\": \"Pass injection_mode='none' to submit_mcp_serve
- recommend rw auth mode: HTTP 200; {"jsonrpc":"2.0","id":15,"result":{"content":[{"type":"text","text":"{\n  \"recommended_mode\": \"service\",\n  \"reason\": \"Shared service account credential.\",\n  \"next_tool\": \"submit_mcp_server\",\n  \"hint\": \"Pass injection_mode='service' to submit_
- invoke nonexistent tool: HTTP 200; {"jsonrpc":"2.0","id":18,"result":{"content":[{"type":"text","text":"Tool 'definitely-not-a-real-test-api-tool' not found in registry"}]}}

### Blocked
- The prompt's stated proxy URL http://100.119.138.35:8000/health/ready is blocked with 403 INGRESS_DENIED; the usable route is the hardened public ingress on :8443.

### Broken / Not Working
- Schema-only submit probe: submit_mcp_server reaches the self-service backend but returns create_failed with inner unauthenticated from the platform create API. This means the wizard is not propagating/using caller auth for its create step.
- scaffold none: HTTP 200; {"jsonrpc":"2.0","id":13,"result":{"content":[{"type":"text","text":"{\n  \"error\": \"scaffold_unavailable\",\n  \"detail\": \"Could not fetch scaffold from platform.\"\n}"}]}}
- submit readonly: HTTP 403; <html>
 <head><title>403 Forbidden</title></head>
 <body>
 <center><h1>403 Forbidden</h1></center>
 <hr><center>nginx/1.30.1</center>
 </body>
 </html>
 
- scaffold shared_secret: HTTP 200; {"jsonrpc":"2.0","id":16,"result":{"content":[{"type":"text","text":"{\n  \"error\": \"scaffold_unavailable\",\n  \"detail\": \"Could not fetch scaffold from platform.\"\n}"}]}}
- submit rw: HTTP 403; <html>
 <head><title>403 Forbidden</title></head>
 <body>
 <center><h1>403 Forbidden</h1></center>
 <hr><center>nginx/1.30.1</center>
 </body>
 </html>
 

## Exposed Self-Service Tool Schemas

```json
{
  "plan_mcp_server": {
    "type": "object",
    "required": [
      "intent"
    ],
    "properties": {
      "intent": {
        "type": "string",
        "description": "What should the MCP server do?"
      }
    }
  },
  "get_auth_mode_recommendation": {
    "type": "object",
    "required": [
      "has_upstream_auth"
    ],
    "properties": {
      "per_user": {
        "type": "boolean"
      },
      "same_keycloak": {
        "type": "boolean"
      },
      "has_upstream_auth": {
        "type": "boolean"
      },
      "upstream_idp_type": {
        "enum": [
          "entra",
          "api_key",
          "oauth"
        ],
        "type": "string"
      }
    }
  },
  "get_server_scaffold": {
    "type": "object",
    "required": [
      "injection_mode"
    ],
    "properties": {
      "injection_mode": {
        "type": "string",
        "description": "Auth mode for the scaffold"
      }
    }
  },
  "submit_mcp_server": {
    "type": "object",
    "required": [
      "name",
      "description",
      "injection_mode",
      "data_categories",
      "has_write_ops"
    ],
    "properties": {
      "name": {
        "type": "string"
      },
      "description": {
        "type": "string"
      },
      "has_write_ops": {
        "type": "boolean"
      },
      "injection_mode": {
        "type": "string"
      },
      "data_categories": {
        "type": "array",
        "items": {
          "type": "string"
        }
      },
      "github_repo_url": {
        "type": "string"
      }
    }
  },
  "check_submission_status": {
    "type": "object",
    "required": [
      "server_id"
    ],
    "properties": {
      "server_id": {
        "type": "string",
        "description": "UUID returned by submit_mcp_server"
      }
    }
  },
  "invoke_tool": {
    "type": "object",
    "properties": {
      "tool_name": {
        "type": "string",
        "description": "Registered tool name (e.g. 'm365-graph', 'grafana-query', 'netbox-query')."
      },
      "method": {
        "type": "string",
        "description": "MCP method to call on the tool server (e.g. 'tools/list', 'tools/call')."
      },
      "arguments": {
        "type": "object",
        "description": "Arguments to pass to the tool."
      }
    },
    "required": [
      "tool_name"
    ]
  }
}
```

## Request And Response Log

### 1. Direct RO health

Request:
```json
{
  "method": "GET",
  "url": "http://100.119.138.35:9191/health"
}
```

Response status: `200`


Response body:
```text
{
  "status": "ok"
}
```

### 2. Direct RW health

Request:
```json
{
  "method": "GET",
  "url": "http://100.119.138.35:9292/health"
}
```

Response status: `200`


Response body:
```text
{
  "status": "ok"
}
```

### 3. Prompt proxy health URL (:8000)

Request:
```json
{
  "method": "GET",
  "url": "http://100.119.138.35:8000/health/ready"
}
```

Response status: `403`


Response body:
```text
HTTP Error 403: Forbidden
```

### 4. Public ingress health (:8443)

Request:
```json
{
  "method": "GET",
  "url": "https://100.119.138.35:8443/health/ready"
}
```

Response status: `200`


Response body:
```text
{
  "status": "ok",
  "service": "gateway",
  "mode": "lab"
}
```

### 5. MCP initialize

Request:
```json
{
  "method": "POST",
  "url": "https://100.119.138.35:8443/mcp",
  "json": {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
      "protocolVersion": "2024-11-05",
      "capabilities": {},
      "clientInfo": {
        "name": "remote-full-check",
        "version": "2026-07-07"
      }
    }
  }
}
```

Response status: `200`


Response body:
```text
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "protocolVersion": "2024-11-05",
    "serverInfo": {
      "name": "mcp-security-platform",
      "version": "1.0.0"
    },
    "capabilities": {
      "tools": {
        "listChanged": false
      }
    },
    "_meta": {
      "pending_enrollments": [
        {
          "service": "bitbucket",
          "enrollment_url": "https://100.119.138.35:8443/auth/enroll/bitbucket"
        },
        {
          "service": "dex",
          "enrollment_url": "https://100.119.138.35:8443/auth/enroll/dex"
        }
      ],
      "enrollment_hint": "2 service(s) need browser authentication before their tools will work. Call the 'enrollment_status' tool for details and URLs, or open each enrollment_url directly in your browser while authenticated."
    }
  }
}
```

### 6. MCP tools/list

Request:
```json
{
  "method": "POST",
  "url": "https://100.119.138.35:8443/mcp",
  "json": {
    "jsonrpc": "2.0",
    "id": 2,
    "method": "tools/list",
    "params": {}
  }
}
```

Response status: `200`


Response body:
```text
{
  "jsonrpc": "2.0",
  "id": 2,
  "result": {
    "tools": [
      {
        "name": "platform_info",
        "description": "Return MCP Security Platform version, environment, and authenticated identity.",
        "inputSchema": {
          "type": "object",
          "properties": {},
          "required": []
        }
      },
      {
        "name": "security_pulse_summary",
        "description": "Return the latest security pulse digest (CVEs, advisories, anomaly count).",
        "inputSchema": {
          "type": "object",
          "properties": {
            "severity": {
              "type": "string",
              "enum": [
                "critical",
                "high",
                "all"
              ],
              "description": "Filter by severity. Default: all."
            }
          },
          "required": []
        }
      },
      {
        "name": "list_registered_tools",
        "description": "List MCP tools registered in the platform tool registry.",
        "inputSchema": {
          "type": "object",
          "properties": {
            "status": {
              "type": "string",
              "enum": [
                "approved",
                "quarantined",
                "pending",
                "all"
              ],
              "description": "Filter by audit status. Default: all."
            }
          },
          "required": []
        }
      },
      {
        "name": "enrollment_status",
        "description": "List OAuth enrollment state for all delegated-auth services (m365, bitbucket, dex). Returns enrolled=true/false and an enrollment_url for any service that still needs browser authentication.",
        "inputSchema": {
          "type": "object",
          "properties": {},
          "required": []
        }
      },
      {
        "name": "invoke_tool",
        "description": "Invoke a registered MCP tool from the platform tool registry. Goes through OPA policy check, anomaly detection, credential injection, and audit logging.",
        "inputSchema": {
          "type": "object",
          "properties": {
            "tool_name": {
              "type": "string",
              "description": "Registered tool name (e.g. 'm365-graph', 'grafana-query', 'netbox-query')."
            },
            "method": {
              "type": "string",
              "description": "MCP method to call on the tool server (e.g. 'tools/list', 'tools/call')."
            },
            "arguments": {
              "type": "object",
              "description": "Arguments to pass to the tool."
            }
          },
          "required": [
            "tool_name"
          ]
        }
      },
      {
        "name": "list_available_mcps",
        "description": "List all MCP servers available on this platform and whether each is enabled for your profile. Use this to see what AI tools you have access to.",
        "inputSchema": {
          "type": "object",
          "properties": {},
          "required": []
        }
      },
      {
        "name": "get_my_profile",
        "description": "Return your current access profile: which MCP servers are enabled, and (if configured) which individual functions within each server you can use.",
        "inputSchema": {
          "type": "object",
          "properties": {},
          "required": []
        }
      },
      {
        "name": "enable_mcp_server",
        "description": "Enable an MCP server for your profile so you can call its tools.",
        "inputSchema": {
          "type": "object",
          "properties": {
            "server_name": {
              "type": "string",
              "description": "The server_name from list_available_mcps (e.g. 'poc-echo-server')."
            }
          },
          "required": [
            "server_name"
          ]
        }
      },
      {
        "name": "disable_mcp_server",
        "description": "Disable an MCP server for your profile so its tools are no longer callable.",
        "inputSchema": {
          "type": "object",
          "properties": {
            "server_name": {
              "type": "string",
              "description": "The server_name from list_available_mcps (e.g. 'poc-echo-server')."
            }
          },
          "required": [
            "server_name"
          ]
        }
      },
      {
        "name": "check_submission_status",
        "description": "Poll the status of an MCP server submission including scan results and reviewer notes.",
        "inputSchema": {
          "type": "object",
          "required": [
            "server_id"
          ],
          "properties": {
            "server_id": {
              "type": "string",
              "description": "UUID returned by submit_mcp_server"
            }
          }
        }
      },
      {
        "name": "dex-calendar",
        "description": "Access user calendar via Dex-issued token",
        "inputSchema": {
          "type": "object",
          "properties": {
            "user": {
              "type": "string"
            }
          }
        }
      },
      {
        "name": "echo",
        "description": "Echo the given message back to the caller.",
        "inputSchema": {
          "type": "object",
          "title": "echoArguments",
          "properties": {
            "message": {
              "type": "string",
              "title": "Message",
              "default": "hello"
            }
          }
        }
      },
      {
        "name": "echo-basic",
        "description": "Echo server invoked with a broker-injected RFC 7617 Basic credential (basic_auth mode).",
        "inputSchema": {
          "type": "object",
          "properties": {},
          "additionalProperties": false
        }
      },
      {
        "name": "echo-dex-external",
        "description": "Echo server invoked with a broker-injected generic external-OAuth delegated token (external_oauth_user_token mode, Dex as a second/non-Entra IdP \u2014 WP-A3 dynamic adapter path).",
        "inputSchema": {
          "type": "object",
          "properties": {},
          "additionalProperties": false
        }
      },
      {
        "name": "echo-sa",
        "description": "Echo server invoked with a broker-injected Keycloak service-account token (service_account mode).",
        "inputSchema": {
          "type": "object",
          "properties": {},
          "additionalProperties": false
        }
      },
      {
        "name": "get_auth_mode_recommendation",
        "description": "Get a recommended authentication injection mode based on answers about the upstream system.",
        "inputSchema": {
          "type": "object",
          "required": [
            "has_upstream_auth"
          ],
          "properties": {
            "per_user": {
              "type": "boolean"
            },
            "same_keycloak": {
              "type": "boolean"
            },
            "has_upstream_auth": {
              "type": "boolean"
            },
            "upstream_idp_type": {
              "enum": [
                "entra",
                "api_key",
                "oauth"
              ],
              "type": "string"
            }
          }
        }
      },
      {
        "name": "get_server_scaffold",
        "description": "Get starter scaffold code (server.py, requirements.txt, Dockerfile, README) for an MCP server auth mode.",
        "inputSchema": {
          "type": "object",
          "required": [
            "injection_mode"
          ],
          "properties": {
            "injection_mode": {
              "type": "string",
              "description": "Auth mode for the scaffold"
            }
          }
        }
      },
      {
        "name": "gitea-repos",
        "description": "Browse and manage Gitea repositories (lab Bitbucket equivalent) via MCP",
        "inputSchema": {
          "type": "object",
          "properties": {
            "repo": {
              "type": "string"
            },
            "owner": {
              "type": "string"
            }
          }
        }
      },
      {
        "name": "grafana-query",
        "description": "Query Grafana dashboards and panels via MCP",
        "inputSchema": {
          "type": "object",
          "properties": {
            "query": {
              "type": "string"
            }
          }
        }
      },
      {
        "name": "lab-tickets-query",
        "description": "Lab ticket management via RFC 8693 token exchange (PRD-0002 Case 4). Proxy exchanges caller's KC token for aud=lab-tickets; RS validates azp=mcp-proxy.",
        "inputSchema": {
          "type": "object",
          "properties": {
            "title": {
              "type": "string"
            },
            "description": {
              "type": "string"
            }
          },
          "additionalProperties": false
        }
      },
      {
        "name": "m365-graph",
        "description": "Microsoft 365 / Entra ID tools via Graph API \u2014 list users, groups, mail, Teams",
        "inputSchema": {
          "type": "object",
          "properties": {
            "tool": {
              "type": "string"
            },
            "arguments": {
              "type": "object"
            }
          }
        }
      },
      {
        "name": "m365-graph-delegated",
        "description": "Microsoft 365 Graph API \u2014 delegated per-user access (acts AS the signed-in user via broker-refreshed Entra token).",
        "inputSchema": {
          "type": "object",
          "properties": {
            "tool": {
              "type": "string"
            },
            "arguments": {
              "type": "object"
            }
          }
        }
      },
      {
        "name": "netbox-query",
        "description": "Query NetBox DCIM/IPAM via MCP",
        "inputSchema": {
          "type": "object",
          "properties": {
            "resource": {
              "type": "string"
            }
          }
        }
      },
      {
        "name": "notes-store",
        "description": "Create and retrieve user-isolated notes. User identity injected as X-User-Sub header by proxy.",
        "inputSchema": {
          "type": "object",
          "properties": {
            "body": {
              "type": "string"
            },
            "title": {
              "type": "string"
            },
            "note_id": {
              "type": "string"
            }
          },
          "additionalProperties": false
        }
      },
      {
        "name": "ping",
        "description": "Liveness check \u2014 returns server identity, caller, and current timestamp.",
        "inputSchema": {
          "type": "object",
          "properties": {},
          "additionalProperties": false
        }
      },
      {
        "name": "plan_mcp_server",
        "description": "Start the MCP server onboarding flow. Describe what you want to build and get guided questions.",
        "inputSchema": {
          "type": "object",
          "required": [
            "intent"
          ],
          "properties": {
            "intent": {
              "type": "string",
              "description": "What should the MCP server do?"
            }
          }
        }
      },
      {
        "name": "rag-assistant",
        "description": "Search platform documentation and return code examples for MCP server developers. Read-only. No credentials required.",
        "inputSchema": {
          "type": "object",
          "required": [
            "query"
          ],
          "properties": {
            "limit": {
              "type": "integer",
              "maximum": 10,
              "minimum": 1,
              "description": "Maximum results (1-10)"
            },
            "query": {
              "type": "string",
              "maxLength": 200,
              "description": "Keywords to search for in platform docs"
            }
          },
          "additionalProperties": false
        }
      },
      {
        "name": "search-kb",
        "description": "Full-text search over MCP security knowledge base. All authenticated users share the same search index.",
        "inputSchema": {
          "type": "object",
          "required": [
            "query"
          ],
          "properties": {
            "limit": {
              "type": "integer"
            },
            "query": {
              "type": "string"
            },
            "category": {
              "type": "string"
            }
          },
          "additionalProperties": false
        }
      },
      {
        "name": "self-service-mcp",
        "description": "Per-identity MCP permission management: list, enable/disable MCPs and functions per profile.",
        "inputSchema": {
          "type": "object",
          "properties": {
            "mcp_name": {
              "type": "string"
            },
            "function_name": {
              "type": "string"
            },
            "target_profile": {
              "type": "string"
            }
          },
          "additionalProperties": false
        }
      },
      {
        "name": "slow_tool",
        "description": "Sleeps for a configurable duration \u2014 tests proxy timeout handling.",
        "inputSchema": {
          "type": "object",
          "properties": {
            "delay_ms": {
              "type": "integer"
            }
          },
          "additionalProperties": false
        }
      },
      {
        "name": "submit_mcp_server",
        "description": "Create and submit an MCP server for automated scan and security team review.",
        "inputSchema": {
          "type": "object",
          "required": [
            "name",
            "description",
            "injection_mode",
            "data_categories",
            "has_write_ops"
          ],
          "properties": {
            "name": {
              "type": "string"
            },
            "description": {
              "type": "string"
            },
            "has_write_ops": {
              "type": "boolean"
            },
            "injection_mode": {
              "type": "string"
            },
            "data_categories": {
              "type": "array",
              "items": {
                "type": "string"
              }
            },
            "github_repo_url": {
              "type": "string"
            }
          }
        }
      }
    ]
  }
}
```

### 7. platform_info

Request:
```json
{
  "method": "POST",
  "url": "https://100.119.138.35:8443/mcp",
  "json": {
    "jsonrpc": "2.0",
    "id": 7,
    "method": "tools/call",
    "params": {
      "name": "platform_info",
      "arguments": {}
    }
  }
}
```

Response status: `200`


Response body:
```text
{
  "jsonrpc": "2.0",
  "id": 7,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "{\n  \"platform\": \"MCP Security Platform\",\n  \"version\": \"1.0.0\",\n  \"environment\": \"development\",\n  \"authenticated_as\": \"alice@corp\",\n  \"auth_method\": \"oidc\",\n  \"roles\": [\n    \"agent\",\n    \"offline_access\",\n    \"admin\",\n    \"grafana-admin\"\n  ]\n}"
      }
    ]
  }
}
```

### 8. get_my_profile

Request:
```json
{
  "method": "POST",
  "url": "https://100.119.138.35:8443/mcp",
  "json": {
    "jsonrpc": "2.0",
    "id": 8,
    "method": "tools/call",
    "params": {
      "name": "get_my_profile",
      "arguments": {}
    }
  }
}
```

Response status: `200`


Response body:
```text
{
  "jsonrpc": "2.0",
  "id": 8,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "{\n  \"principal\": \"alice@corp\",\n  \"mcps\": []\n}"
      }
    ]
  }
}
```

### 9. list_available_mcps

Request:
```json
{
  "method": "POST",
  "url": "https://100.119.138.35:8443/mcp",
  "json": {
    "jsonrpc": "2.0",
    "id": 9,
    "method": "tools/call",
    "params": {
      "name": "list_available_mcps",
      "arguments": {}
    }
  }
}
```

Response status: `200`


Response body:
```text
{
  "jsonrpc": "2.0",
  "id": 9,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "{\n  \"tools\": [\n    {\n      \"tool_name\": \"check_submission_status\",\n      \"description\": \"Poll the status of an MCP server submission including scan results and reviewer notes.\",\n      \"status\": \"active\",\n      \"risk_level\": \"low\",\n      \"enabled_for_your_profile\": true\n    },\n    {\n      \"tool_name\": \"dex-calendar\",\n      \"description\": \"Access user calendar via Dex-issued token\",\n      \"status\": \"active\",\n      \"risk_level\": \"low\",\n      \"enabled_for_your_profile\": true\n    },\n    {\n      \"tool_name\": \"echo\",\n      \"description\": \"Echo the given message back to the caller.\",\n      \"status\": \"active\",\n      \"risk_level\": \"low\",\n      \"enabled_for_your_profile\": true\n    },\n    {\n      \"tool_name\": \"echo-basic\",\n      \"description\": \"Echo server invoked with a broker-injected RFC 7617 Basic credential (basic_auth mode).\",\n      \"status\": \"active\",\n      \"risk_level\": \"low\",\n      \"enabled_for_your_profile\": true\n    },\n    {\n      \"tool_name\": \"echo-dex-external\",\n      \"description\": \"Echo server invoked with a broker-injected generic external-OAuth delegated token (external_oauth_user_token mode, Dex as a second/non-Entra IdP \\u2014 WP-A3 dynamic adapter path).\",\n      \"status\": \"active\",\n      \"risk_level\": \"low\",\n      \"enabled_for_your_profile\": true\n    },\n    {\n      \"tool_name\": \"echo-sa\",\n      \"description\": \"Echo server invoked with a broker-injected Keycloak service-account token (service_account mode).\",\n      \"status\": \"active\",\n      \"risk_level\": \"low\",\n      \"enabled_for_your_profile\": true\n    },\n    {\n      \"tool_name\": \"echo-superseded-63a1f89c-d381-4990-a86d-bdc62bd2bbad\",\n      \"description\": \"Echo the given message back to the caller.\",\n      \"status\": \"active\",\n      \"risk_level\": \"low\",\n      \"enabled_for_your_profile\": true\n    },\n    {\n      \"tool_name\": \"get_auth_mode_recommendation\",\n      \"description\": \"Get a recommended authentication injection mode based on answers about the upstream system.\",\n      \"status\": \"active\",\n      \"risk_level\": \"low\",\n      \"enabled_for_your_profile\": true\n    },\n    {\n      \"tool_name\": \"get_server_scaffold\",\n      \"description\": \"Get starter scaffold code (server.py, requirements.txt, Dockerfile, README) for an MCP server auth mode.\",\n      \"status\": \"active\",\n      \"risk_level\": \"low\",\n      \"enabled_for_your_profile\": true\n    },\n    {\n      \"tool_name\": \"gitea-repos\",\n      \"description\": \"Browse and manage Gitea repositories (lab Bitbucket equivalent) via MCP\",\n      \"status\": \"active\",\n      \"risk_level\": \"low\",\n      \"enabled_for_your_profile\": true\n    },\n    {\n      \"tool_name\": \"grafana-query\",\n      \"description\": \"Query Grafana dashboards and panels via MCP\",\n      \"status\": \"active\",\n      \"risk_level\": \"low\",\n      \"enabled_for_your_profile\": true\n    },\n    {\n      \"tool_name\": \"lab-tickets-query\",\n      \"description\": \"Lab ticket management via RFC 8693 token exchange (PRD-0002 Case 4). Proxy exchanges caller's KC token for aud=lab-tickets; RS validates azp=mcp-proxy.\",\n      \"status\": \"active\",\n      \"risk_level\": \"medium\",\n      \"enabled_for_your_profile\": true\n    },\n    {\n      \"tool_name\": \"m365-graph\",\n      \"description\": \"Microsoft 365 / Entra ID tools via Graph API \\u2014 list users, groups, mail, Teams\",\n      \"status\": \"active\",\n      \"risk_level\": \"medium\",\n      \"enabled_for_your_profile\": true\n    },\n    {\n      \"tool_name\": \"m365-graph-delegated\",\n      \"description\": \"Microsoft 365 Graph API \\u2014 delegated per-user access (acts AS the signed-in user via broker-refreshed Entra token).\",\n      \"status\": \"active\",\n      \"risk_level\": \"medium\",\n      \"enabled_for_your_profile\": true\n    },\n    {\n      \"tool_name\": \"netbox-query\",\n      \"description\": \"Query NetBox DCIM/IPAM via MCP\",\n      \"status\": \"active\",\n      \"risk_level\": \"low\",\n      \"enabled_for_your_profile\": true\n    },\n    {\n      \"tool_name\": \"notes-store\",\n      \"description\": \"Create and retrieve user-isolated notes. User identity injected as X-User-Sub header by proxy.\",\n      \"status\": \"active\",\n      \"risk_level\": \"low\",\n      \"enabled_for_your_profile\": true\n    },\n    {\n      \"tool_name\": \"ping\",\n      \"description\": \"Liveness check \\u2014 returns server identity, caller, and current timestamp.\",\n      \"status\": \"active\",\n      \"risk_level\": \"low\",\n      \"enabled_for_your_profile\": true\n    },\n    {\n      \"tool_name\": \"plan_mcp_server\",\n      \"description\": \"Start the MCP server onboarding flow. Describe what you want to build and get guided questions.\",\n      \"status\": \"active\",\n      \"risk_level\": \"low\",\n      \"enabled_for_your_profile\": true\n    },\n    {\n      \"tool_name\": \"rag-assistant\",\n      \"description\": \"Search platform documentation and return code examples for MCP server developers. Read-only. No credentials required.\",\n      \"status\": \"active\",\n      \"risk_level\": \"medium\",\n      \"enabled_for_your_profile\": true\n    },\n    {\n      \"tool_name\": \"search-kb\",\n      \"description\": \"Full-text search over MCP security knowledge base. All authenticated users share the same search index.\",\n      \"status\": \"active\",\n      \"risk_level\": \"low\",\n      \"enabled_for_your_profile\": true\n    },\n    {\n      \"tool_name\": \"self-service-mcp\",\n      \"description\": \"Per-identity MCP permission management: list, enable/disable MCPs and functions per profile.\",\n      \"status\": \"active\",\n      \"risk_level\": \"low\",\n      \"enabled_for_your_profile\": true\n    },\n    {\n      \"tool_name\": \"slow_tool\",\n      \"description\": \"Sleeps for a configurable duration \\u2014 tests proxy timeout handling.\",\n      \"status\": \"active\",\n      \"risk_level\": \"low\",\n      \"enabled_for_your_profile\": true\n    },\n    {\n      \"tool_name\": \"submit_mcp_server\",\n      \"description\": \"Create and submit an MCP server for automated scan and security team review.\",\n      \"status\": \"active\",\n      \"risk_level\": \"medium\",\n      \"enabled_for_your_profile\": true\n    },\n    {\n      \"tool_name\": \"wazuh-siem\",\n      \"description\": \"Wazuh SIEM: list alerts, agents, rules, and trigger active responses. Service-account auth (Wazuh API JWT).\",\n      \"status\": \"disabled\",\n      \"risk_level\": \"high\",\n      \"enabled_for_your_profile\": true\n    }\n  ],\n  \"total\": 24\n}"
      }
    ]
  }
}
```

### 10. list_registered_tools

Request:
```json
{
  "method": "POST",
  "url": "https://100.119.138.35:8443/mcp",
  "json": {
    "jsonrpc": "2.0",
    "id": 10,
    "method": "tools/call",
    "params": {
      "name": "list_registered_tools",
      "arguments": {
        "status": "all"
      }
    }
  }
}
```

Response status: `200`


Response body:
```text
{
  "jsonrpc": "2.0",
  "id": 10,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "{\n  \"tools\": [\n    {\n      \"name\": \"check_submission_status\",\n      \"version\": \"1.0.0\",\n      \"status\": \"active\",\n      \"risk_score\": 5,\n      \"upstream_url\": \"http://lab-mcp-self-service:8000/mcp\"\n    },\n    {\n      \"name\": \"dex-calendar\",\n      \"version\": \"1.0.0\",\n      \"status\": \"active\",\n      \"risk_score\": 15,\n      \"upstream_url\": \"http://lab-dex:5556/mcp\"\n    },\n    {\n      \"name\": \"echo\",\n      \"version\": \"1.0.0\",\n      \"status\": \"active\",\n      \"risk_score\": 0,\n      \"upstream_url\": \"http://at4-clean-mcp-fixture:8000/mcp\"\n    },\n    {\n      \"name\": \"echo-basic\",\n      \"version\": \"1.0.0\",\n      \"status\": \"active\",\n      \"risk_score\": 5,\n      \"upstream_url\": \"http://lab-mcp-echo:8000/mcp\"\n    },\n    {\n      \"name\": \"echo-dex-external\",\n      \"version\": \"1.0.0\",\n      \"status\": \"active\",\n      \"risk_score\": 5,\n      \"upstream_url\": \"http://lab-mcp-echo:8000/mcp\"\n    },\n    {\n      \"name\": \"echo-sa\",\n      \"version\": \"1.0.0\",\n      \"status\": \"active\",\n      \"risk_score\": 5,\n      \"upstream_url\": \"http://lab-mcp-echo:8000/mcp\"\n    },\n    {\n      \"name\": \"echo-superseded-63a1f89c-d381-4990-a86d-bdc62bd2bbad\",\n      \"version\": \"1.0.0\",\n      \"status\": \"active\",\n      \"risk_score\": 0,\n      \"upstream_url\": \"http://at3-clean-mcp-fixture:8000/mcp\"\n    },\n    {\n      \"name\": \"get_auth_mode_recommendation\",\n      \"version\": \"1.0.0\",\n      \"status\": \"active\",\n      \"risk_score\": 5,\n      \"upstream_url\": \"http://lab-mcp-self-service:8000/mcp\"\n    },\n    {\n      \"name\": \"get_server_scaffold\",\n      \"version\": \"1.0.0\",\n      \"status\": \"active\",\n      \"risk_score\": 5,\n      \"upstream_url\": \"http://lab-mcp-self-service:8000/mcp\"\n    },\n    {\n      \"name\": \"gitea-repos\",\n      \"version\": \"1.0.0\",\n      \"status\": \"active\",\n      \"risk_score\": 10,\n      \"upstream_url\": \"http://lab-mcp-gitea:8000/mcp\"\n    },\n    {\n      \"name\": \"grafana-query\",\n      \"version\": \"1.0.0\",\n      \"status\": \"active\",\n      \"risk_score\": 10,\n      \"upstream_url\": \"http://lab-mcp-grafana:8000/mcp\"\n    },\n    {\n      \"name\": \"lab-tickets-query\",\n      \"version\": \"1.0.0\",\n      \"status\": \"active\",\n      \"risk_score\": 30,\n      \"upstream_url\": \"http://lab-mcp-lab-tickets:8000/mcp\"\n    },\n    {\n      \"name\": \"m365-graph\",\n      \"version\": \"1.0.0\",\n      \"status\": \"active\",\n      \"risk_score\": 35,\n      \"upstream_url\": \"http://lab-mcp-m365:8000/mcp\"\n    },\n    {\n      \"name\": \"m365-graph-delegated\",\n      \"version\": \"1.0.0\",\n      \"status\": \"active\",\n      \"risk_score\": 35,\n      \"upstream_url\": \"http://lab-mcp-m365:8000/mcp\"\n    },\n    {\n      \"name\": \"netbox-query\",\n      \"version\": \"1.0.0\",\n      \"status\": \"active\",\n      \"risk_score\": 10,\n      \"upstream_url\": \"http://mcp-netbox:8000/mcp\"\n    },\n    {\n      \"name\": \"notes-store\",\n      \"version\": \"1.0.0\",\n      \"status\": \"active\",\n      \"risk_score\": 15,\n      \"upstream_url\": \"http://lab-mcp-notes:8000/mcp\"\n    },\n    {\n      \"name\": \"ping\",\n      \"version\": \"1.0.0\",\n      \"status\": \"active\",\n      \"risk_score\": 5,\n      \"upstream_url\": \"http://lab-mcp-echo:8000/mcp\"\n    },\n    {\n      \"name\": \"plan_mcp_server\",\n      \"version\": \"1.0.0\",\n      \"status\": \"active\",\n      \"risk_score\": 5,\n      \"upstream_url\": \"http://lab-mcp-self-service:8000/mcp\"\n    },\n    {\n      \"name\": \"rag-assistant\",\n      \"version\": \"1.0.0\",\n      \"status\": \"active\",\n      \"risk_score\": 30,\n      \"upstream_url\": \"http://lab-rag-assistant:8000/mcp\"\n    },\n    {\n      \"name\": \"search-kb\",\n      \"version\": \"1.0.0\",\n      \"status\": \"active\",\n      \"risk_score\": 10,\n      \"upstream_url\": \"http://lab-mcp-search:8000/mcp\"\n    },\n    {\n      \"name\": \"self-service-mcp\",\n      \"version\": \"1.0.0\",\n      \"status\": \"active\",\n      \"risk_score\": 10,\n      \"upstream_url\": \"http://lab-mcp-self-service:8000/mcp\"\n    },\n    {\n      \"name\": \"slow_tool\",\n      \"version\": \"1.0.0\",\n      \"status\": \"active\",\n      \"risk_score\": 5,\n      \"upstream_url\": \"http://lab-mcp-echo:8000/mcp\"\n    },\n    {\n      \"name\": \"submit_mcp_server\",\n      \"version\": \"1.0.0\",\n      \"status\": \"active\",\n      \"risk_score\": 30,\n      \"upstream_url\": \"http://lab-mcp-self-service:8000/mcp\"\n    },\n    {\n      \"name\": \"wazuh-siem\",\n      \"version\": \"1.0.0\",\n      \"status\": \"disabled\",\n      \"risk_score\": 75,\n      \"upstream_url\": \"http://lab-mcp-wazuh:8000/mcp\"\n    }\n  ],\n  \"total\": 24\n}"
      }
    ]
  }
}
```

### 11. plan_mcp_server readonly

Request:
```json
{
  "method": "POST",
  "url": "https://100.119.138.35:8443/mcp",
  "json": {
    "jsonrpc": "2.0",
    "id": 11,
    "method": "tools/call",
    "params": {
      "name": "plan_mcp_server",
      "arguments": {
        "intent": "Register test-api-readonly, a read-only policy lookup API at http://100.119.138.35:9191 with no upstream auth and GET-only policy endpoints."
      }
    }
  }
}
```

Response status: `200`


Response body:
```text
{
  "jsonrpc": "2.0",
  "id": 11,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "{\n  \"intent\": \"Register test-api-readonly, a read-only policy lookup API at http://100.119.138.35:9191 with no upstream auth and GET-only policy endpoints.\",\n  \"next_step\": \"Answer the questions below, then call get_auth_mode_recommendation\",\n  \"auth_questions\": [\n    \"Does your server call any upstream system that requires authentication? (yes/no)\",\n    \"If yes: is the upstream the same Keycloak instance this platform uses? (yes/no)\",\n    \"If external: Microsoft Entra, static API key/bearer, or another OAuth IdP?\",\n    \"If API key / bearer: is one shared credential used for all callers, or does each user have their own?\",\n    \"If per-user: stored credentials or live OAuth token exchange?\"\n  ],\n  \"data_questions\": [\n    \"What categories of data does the server expose? (pii / financial / health / internal_docs / source_code / email_calendar / infrastructure / public)\",\n    \"Does the server perform write operations (create/update/delete)? (yes/no)\"\n  ],\n  \"decision_tree\": [],\n  \"hint\": \"Once you have the answers, call get_auth_mode_recommendation.\"\n}"
      }
    ]
  }
}
```

### 12. recommend readonly auth mode

Request:
```json
{
  "method": "POST",
  "url": "https://100.119.138.35:8443/mcp",
  "json": {
    "jsonrpc": "2.0",
    "id": 12,
    "method": "tools/call",
    "params": {
      "name": "get_auth_mode_recommendation",
      "arguments": {
        "has_upstream_auth": false,
        "per_user": false,
        "same_keycloak": false
      }
    }
  }
}
```

Response status: `200`


Response body:
```text
{
  "jsonrpc": "2.0",
  "id": 12,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "{\n  \"recommended_mode\": \"none\",\n  \"reason\": \"No credential injection needed.\",\n  \"next_tool\": \"submit_mcp_server\",\n  \"hint\": \"Pass injection_mode='none' to submit_mcp_server.\"\n}"
      }
    ]
  }
}
```

### 13. scaffold none

Request:
```json
{
  "method": "POST",
  "url": "https://100.119.138.35:8443/mcp",
  "json": {
    "jsonrpc": "2.0",
    "id": 13,
    "method": "tools/call",
    "params": {
      "name": "get_server_scaffold",
      "arguments": {
        "injection_mode": "none"
      }
    }
  }
}
```

Response status: `200`


Response body:
```text
{
  "jsonrpc": "2.0",
  "id": 13,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "{\n  \"error\": \"scaffold_unavailable\",\n  \"detail\": \"Could not fetch scaffold from platform.\"\n}"
      }
    ]
  }
}
```

### 14. submit readonly

Request:
```json
{
  "method": "POST",
  "url": "https://100.119.138.35:8443/mcp",
  "json": {
    "jsonrpc": "2.0",
    "id": 14,
    "method": "tools/call",
    "params": {
      "name": "submit_mcp_server",
      "arguments": {
        "name": "test-api-readonly",
        "description": "Read-only policy API on test-api-server, no upstream auth.",
        "upstream_url": "http://100.119.138.35:9191",
        "injection_mode": "none",
        "has_write_ops": false,
        "data_categories": [
          "internal_docs",
          "public"
        ]
      }
    }
  }
}
```

Response status: `403`


Response body:
```text
<html>

<head><title>403 Forbidden</title></head>

<body>

<center><h1>403 Forbidden</h1></center>

<hr><center>nginx/1.30.1</center>

</body>

</html>


```

### 15. recommend rw auth mode

Request:
```json
{
  "method": "POST",
  "url": "https://100.119.138.35:8443/mcp",
  "json": {
    "jsonrpc": "2.0",
    "id": 15,
    "method": "tools/call",
    "params": {
      "name": "get_auth_mode_recommendation",
      "arguments": {
        "has_upstream_auth": true,
        "per_user": false,
        "same_keycloak": false,
        "upstream_idp_type": "api_key"
      }
    }
  }
}
```

Response status: `200`


Response body:
```text
{
  "jsonrpc": "2.0",
  "id": 15,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "{\n  \"recommended_mode\": \"service\",\n  \"reason\": \"Shared service account credential.\",\n  \"next_tool\": \"submit_mcp_server\",\n  \"hint\": \"Pass injection_mode='service' to submit_mcp_server.\"\n}"
      }
    ]
  }
}
```

### 16. scaffold shared_secret

Request:
```json
{
  "method": "POST",
  "url": "https://100.119.138.35:8443/mcp",
  "json": {
    "jsonrpc": "2.0",
    "id": 16,
    "method": "tools/call",
    "params": {
      "name": "get_server_scaffold",
      "arguments": {
        "injection_mode": "shared_secret"
      }
    }
  }
}
```

Response status: `200`


Response body:
```text
{
  "jsonrpc": "2.0",
  "id": 16,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "{\n  \"error\": \"scaffold_unavailable\",\n  \"detail\": \"Could not fetch scaffold from platform.\"\n}"
      }
    ]
  }
}
```

### 17. submit rw

Request:
```json
{
  "method": "POST",
  "url": "https://100.119.138.35:8443/mcp",
  "json": {
    "jsonrpc": "2.0",
    "id": 17,
    "method": "tools/call",
    "params": {
      "name": "submit_mcp_server",
      "arguments": {
        "name": "test-api-rw",
        "description": "Read/write policy API on test-api-server, bearer-token upstream auth.",
        "upstream_url": "http://100.119.138.35:9292",
        "injection_mode": "shared_secret",
        "has_write_ops": true,
        "data_categories": [
          "internal_docs"
        ],
        "credential_name": "security-token"
      }
    }
  }
}
```

Response status: `403`


Response body:
```text
<html>

<head><title>403 Forbidden</title></head>

<body>

<center><h1>403 Forbidden</h1></center>

<hr><center>nginx/1.30.1</center>

</body>

</html>


```

### 18. invoke nonexistent tool

Request:
```json
{
  "method": "POST",
  "url": "https://100.119.138.35:8443/mcp",
  "json": {
    "jsonrpc": "2.0",
    "id": 18,
    "method": "tools/call",
    "params": {
      "name": "invoke_tool",
      "arguments": {
        "tool_name": "definitely-not-a-real-test-api-tool",
        "method": "tools/list",
        "arguments": {}
      }
    }
  }
}
```

Response status: `200`


Response body:
```text
{
  "jsonrpc": "2.0",
  "id": 18,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "Tool 'definitely-not-a-real-test-api-tool' not found in registry"
      }
    ]
  }
}
```

### 19. Direct RW write without bearer

Request:
```json
{
  "method": "POST",
  "url": "http://100.119.138.35:9292/policies/network-segmentation/lines",
  "json": {
    "text": "remote-full-check unauth write should fail"
  }
}
```

Response status: `401`


Response body:
```text
{
  "error": "Bearer token required",
  "status": 401
}
```

## Additional Schema-Only Submission Probe

The first submission attempts followed the prompt payload and included `upstream_url`; the exposed live schema does not advertise `upstream_url`. This extra probe used only fields advertised by `tools/list`.

### S1. submit readonly advertised schema only

Request:
```json
{
  "jsonrpc": "2.0",
  "id": 101,
  "method": "tools/call",
  "params": {
    "name": "submit_mcp_server",
    "arguments": {
      "name": "test-api-readonly-schema-132928",
      "description": "Read-only policy API on test-api-server, no upstream auth. Target upstream intended: http://100.119.138.35:9191.",
      "injection_mode": "none",
      "has_write_ops": false,
      "data_categories": [
        "internal_docs",
        "public"
      ]
    }
  }
}
```

Response status: `200`


Response body:
```text
{
  "jsonrpc": "2.0",
  "id": 101,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "{\n  \"error\": \"create_failed\",\n  \"detail\": \"{\\\"error\\\":\\\"unauthenticated\\\",\\\"error_description\\\":\\\"No valid identity could be resolved. Provide mTLS client cert or Authorization: Bearer <token>.\\\",\\\"request_id\\\":\\\"req_tN-kYrwTvXygeWjYiH6HKw\\\"}\"\n}"
      }
    ]
  }
}
```

### S2. submit rw advertised schema only

Request:
```json
{
  "jsonrpc": "2.0",
  "id": 102,
  "method": "tools/call",
  "params": {
    "name": "submit_mcp_server",
    "arguments": {
      "name": "test-api-rw-schema-132928",
      "description": "Read/write policy API on test-api-server, bearer-token upstream auth. Target upstream intended: http://100.119.138.35:9292.",
      "injection_mode": "service",
      "has_write_ops": true,
      "data_categories": [
        "internal_docs"
      ]
    }
  }
}
```

Response status: `200`


Response body:
```text
{
  "jsonrpc": "2.0",
  "id": 102,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "{\n  \"error\": \"create_failed\",\n  \"detail\": \"{\\\"error\\\":\\\"unauthenticated\\\",\\\"error_description\\\":\\\"No valid identity could be resolved. Provide mTLS client cert or Authorization: Bearer <token>.\\\",\\\"request_id\\\":\\\"req_KZF8G2mMTNtcB9R4E3gO8g\\\"}\"\n}"
      }
    ]
  }
}
```
