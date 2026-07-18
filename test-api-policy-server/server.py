"""
test-api-policy-server — read-only MCP wrapper around the local test-api-server
policy document API (see ../../test-api-server on the source host).

Deliberately minimal, matching the scanner-clean pattern established by
test-report-server/server.py in this repo: streamable-HTTP transport only,
no SSE. injection_mode=none — no credential involved anywhere. Talks only to
the READ-ONLY listener (POLICY_API_READ_URL, default 127.0.0.1:9191) — never
the read/write listener on :9292. No write tool is exposed here on purpose:
this server proves a genuinely read-only profile-scoping case (see §12 of the
onboarding acceptance test), not a read-only view of a read/write backend.

Tools:
  list_policies    — list every mock company security policy
  search_policies  — search policies by type, department, or free-text query
  get_policy       — return one policy by id
"""
from __future__ import annotations

import os

import httpx
from mcp.server.fastmcp import FastMCP

API_BASE_URL = (os.environ.get("POLICY_API_READ_URL") or "http://127.0.0.1:9191").rstrip("/")
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "8010"))

mcp = FastMCP("test-api-policy-server", host=HOST, port=PORT)


async def _api_get(path: str, params: dict | None = None) -> dict:
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(f"{API_BASE_URL}{path}", params=params or {})
        resp.raise_for_status()
        return resp.json()


@mcp.tool()
async def list_policies() -> dict:
    """List every mock company security policy from the local read-only policy API."""
    return await _api_get("/policies")


@mcp.tool()
async def search_policies(type: str = "", department: str = "", q: str = "") -> dict:
    """Search mock company security policies by type, department, or free-text query.

    type: exact policy type filter, e.g. 'network'.
    department: exact department filter, e.g. 'Security'.
    q: free-text search across title, type, department, and lines.
    """
    params = {k: v for k, v in {"type": type, "department": department, "q": q}.items() if v}
    return await _api_get("/policies", params)


@mcp.tool()
async def get_policy(policy_id: str) -> dict:
    """Return one mock company security policy by policy id.

    policy_id: e.g. 'incident-response' or 'network-segmentation'.
    """
    return await _api_get(f"/policies/{policy_id}")


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
