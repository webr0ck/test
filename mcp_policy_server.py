#!/usr/bin/env python3
"""Minimal stdio MCP server for the local policy API."""

from __future__ import annotations

import json
import os
import sys
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


API_BASE_URL = os.environ.get("POLICY_API_READ_URL", "http://127.0.0.1:9191").rstrip("/")
SERVER_NAME = "local-policy-api-readonly"
SERVER_VERSION = "0.1.0"
JSONRPC_VERSION = "2.0"


TOOLS: list[dict[str, Any]] = [
    {
        "name": "list_policies",
        "description": "List all mock company security policies from the local read-only policy API.",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    {
        "name": "search_policies",
        "description": "Search mock company security policies by type, department, or free-text query.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "type": {"type": "string", "description": "Exact policy type filter, for example network."},
                "department": {"type": "string", "description": "Exact department filter, for example Security."},
                "q": {"type": "string", "description": "Free-text search across title, type, department, and lines."},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "get_policy",
        "description": "Return one mock company security policy by policy id.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "policy_id": {
                    "type": "string",
                    "description": "Policy id, for example incident-response or network-segmentation.",
                }
            },
            "required": ["policy_id"],
            "additionalProperties": False,
        },
    },
]


class McpError(Exception):
    def __init__(self, code: int, message: str, data: Any | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.data = data


def api_get(path: str, params: dict[str, str] | None = None) -> Any:
    query = f"?{urlencode(params)}" if params else ""
    request = Request(f"{API_BASE_URL}{path}{query}", headers={"accept": "application/json"})
    try:
        with urlopen(request, timeout=5) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise McpError(-32000, f"Policy API returned HTTP {exc.code}", body) from exc
    except URLError as exc:
        raise McpError(-32001, f"Policy API is unavailable at {API_BASE_URL}: {exc.reason}") from exc
    except json.JSONDecodeError as exc:
        raise McpError(-32002, "Policy API returned invalid JSON") from exc


def text_content(payload: Any) -> dict[str, Any]:
    return {"content": [{"type": "text", "text": json.dumps(payload, indent=2, sort_keys=True)}]}


def handle_initialize(params: dict[str, Any] | None) -> dict[str, Any]:
    protocol_version = (params or {}).get("protocolVersion", "2024-11-05")
    return {
        "protocolVersion": protocol_version,
        "capabilities": {"tools": {}},
        "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
    }


def handle_tools_call(params: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(params, dict):
        raise McpError(-32602, "tools/call params must be an object")

    name = params.get("name")
    arguments = params.get("arguments") or {}
    if not isinstance(arguments, dict):
        raise McpError(-32602, "Tool arguments must be an object")

    if name == "list_policies":
        return text_content(api_get("/policies"))

    if name == "search_policies":
        allowed = {"type", "department", "q"}
        query = {key: value for key, value in arguments.items() if key in allowed and isinstance(value, str) and value}
        return text_content(api_get("/policies", query))

    if name == "get_policy":
        policy_id = arguments.get("policy_id")
        if not isinstance(policy_id, str) or not policy_id.strip():
            raise McpError(-32602, "get_policy requires a non-empty policy_id string")
        return text_content(api_get(f"/policies/{policy_id.strip()}"))

    raise McpError(-32601, f"Unknown tool: {name}")


def handle_request(request: dict[str, Any]) -> dict[str, Any] | None:
    method = request.get("method")
    request_id = request.get("id")
    params = request.get("params")

    if method == "notifications/initialized":
        return None
    if method == "initialize":
        result = handle_initialize(params if isinstance(params, dict) else None)
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        result = handle_tools_call(params if isinstance(params, dict) else None)
    else:
        raise McpError(-32601, f"Method not found: {method}")

    return {"jsonrpc": JSONRPC_VERSION, "id": request_id, "result": result}


def error_response(request_id: Any, exc: McpError) -> dict[str, Any]:
    error: dict[str, Any] = {"code": exc.code, "message": exc.message}
    if exc.data is not None:
        error["data"] = exc.data
    return {"jsonrpc": JSONRPC_VERSION, "id": request_id, "error": error}


def main() -> None:
    for line in sys.stdin:
        if not line.strip():
            continue

        request_id = None
        try:
            request = json.loads(line)
            request_id = request.get("id")
            response = handle_request(request)
        except json.JSONDecodeError as exc:
            response = error_response(None, McpError(-32700, "Parse error", str(exc)))
        except McpError as exc:
            response = error_response(request_id, exc)
        except Exception as exc:  # pragma: no cover - defensive protocol boundary
            response = error_response(request_id, McpError(-32603, "Internal error", str(exc)))

        if response is not None:
            sys.stdout.write(json.dumps(response, separators=(",", ":")) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
