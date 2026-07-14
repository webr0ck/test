"""
Entra ID MCP Server — read-only directory lookup (users + groups).

Reuses the SAME Azure AD app registration as the m365 server (AZURE_TENANT_ID /
AZURE_CLIENT_ID, client secret broker-injected via X-Entra-Client-Secret header,
injection_mode=entra_client_credentials). Deliberately app-only, always —
list_users/list_groups are Graph endpoints that work fine with application
permissions (User.Read.All / Group.Read.All), unlike /me-style endpoints which
need a delegated per-user token (see the m365 server's REQUIRE_DELEGATED gate).

Tools:
  list_users   — list directory users (id, displayName, mail, userPrincipalName)
  list_groups  — list directory groups (id, displayName, mail, description)
"""
from __future__ import annotations

import contextvars
import logging
import os
import time
from typing import Any

import httpx
from mcp.server.fastmcp import FastMCP

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("entra-id-mcp")

GRAPH = (os.environ.get("M365_GRAPH_BASE") or "https://graph.microsoft.com/v1.0").rstrip("/")
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "8000"))

AZURE_TENANT_ID = os.environ.get("AZURE_TENANT_ID") or os.environ.get("ENTRA_TENANT_ID", "")
AZURE_CLIENT_ID = os.environ.get("AZURE_CLIENT_ID") or os.environ.get("ENTRA_CLIENT_ID", "")
_DEFAULT_TOKEN_URL = (
    f"https://login.microsoftonline.com/{AZURE_TENANT_ID}/oauth2/v2.0/token"
    if AZURE_TENANT_ID else "https://login.microsoftonline.com/common/oauth2/v2.0/token"
)
# Same env-var-fallback bug class fixed in m365/server.py (2026-07-14): must use
# `or`, not os.environ.get(key, default), since podman-compose sets the key to
# an actual empty string rather than leaving it unset.
M365_TOKEN_URL = os.environ.get("M365_TOKEN_URL") or _DEFAULT_TOKEN_URL

mcp = FastMCP("entra-id-mcp")

_injected_client_secret: contextvars.ContextVar[str] = contextvars.ContextVar(
    "_injected_client_secret", default=""
)
_token_cache: tuple[str, float] | None = None


def _http_request():
    try:
        from mcp.server.lowlevel.server import request_ctx
        req = getattr(request_ctx.get(), "request", None)
        if req is not None and hasattr(req, "headers"):
            return req
    except Exception:
        pass
    return None


def _get_client_secret() -> str:
    """Broker-injected via X-Entra-Client-Secret — same mechanism as m365/server.py."""
    req = _http_request()
    if req is not None:
        return req.headers.get("x-entra-client-secret", "")
    return _injected_client_secret.get()


async def _get_app_token() -> str:
    """Fetch (or return cached) app-only Microsoft Graph access token."""
    global _token_cache
    now = time.monotonic()
    if _token_cache and now < _token_cache[1]:
        return _token_cache[0]

    client_secret = _get_client_secret()
    if not all([AZURE_TENANT_ID, AZURE_CLIENT_ID, client_secret]):
        raise ValueError(
            "entra-id MCP server not configured: AZURE_TENANT_ID and AZURE_CLIENT_ID "
            "must be set, and the credential broker must inject the client secret via "
            "X-Entra-Client-Secret header (injection_mode=entra_client_credentials)."
        )

    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.post(
            M365_TOKEN_URL,
            data={
                "grant_type": "client_credentials",
                "client_id": AZURE_CLIENT_ID,
                "client_secret": client_secret,
                "scope": "https://graph.microsoft.com/.default",
            },
        )
        resp.raise_for_status()
        data = resp.json()

    token = data.get("access_token", "")
    expires_in = int(data.get("expires_in", 3600))
    _token_cache = (token, now + expires_in - 600)  # 10-min safety margin
    return token


async def _get(path: str, params: dict | None = None) -> Any:
    token = await _get_app_token()
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(
            f"{GRAPH}{path}",
            headers={"Authorization": f"Bearer {token}"},
            params=params or {},
        )
        resp.raise_for_status()
        return resp.json()


@mcp.tool()
async def list_users(top: int = 25, filter: str = "") -> dict:
    """
    List directory users (app-only — User.Read.All application permission).
    top: max results (Graph caps at 999 per page; capped here at 100).
    filter: optional OData filter, e.g. "startswith(displayName,'A')".
    """
    params: dict[str, Any] = {
        "$top": max(1, min(top, 100)),
        "$select": "id,displayName,mail,userPrincipalName,jobTitle,department",
    }
    if filter:
        params["$filter"] = filter
    data = await _get("/users", params)
    return {
        "users": data.get("value", []),
        "count": len(data.get("value", [])),
    }


@mcp.tool()
async def list_groups(top: int = 25, filter: str = "") -> dict:
    """
    List directory groups (app-only — Group.Read.All application permission).
    top: max results (capped at 100).
    filter: optional OData filter, e.g. "startswith(displayName,'Security')".
    """
    params: dict[str, Any] = {
        "$top": max(1, min(top, 100)),
        "$select": "id,displayName,mail,description,securityEnabled,groupTypes",
    }
    if filter:
        params["$filter"] = filter
    data = await _get("/groups", params)
    return {
        "groups": data.get("value", []),
        "count": len(data.get("value", [])),
    }


if __name__ == "__main__":
    import uvicorn
    from mcp.server.transport_security import TransportSecuritySettings

    # Same DNS-rebinding-protection disable as m365/server.py — FastMCP's default
    # host allowlist (127.0.0.1/localhost only) rejects requests arriving via a
    # container hostname (lab-mcp-entra-id:8000), which is how the proxy reaches
    # every internal-network lab server (see lab-oauth-mcp-lessons.md, Issue 10).
    mcp.settings.transport_security = TransportSecuritySettings(
        enable_dns_rebinding_protection=False
    )
    uvicorn.run(mcp.streamable_http_app(), host=HOST, port=PORT, log_level="info")
