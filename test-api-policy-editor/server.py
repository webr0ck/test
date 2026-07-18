"""Write-capable MCP wrapper for the mock policy API.

The gateway must register this server with ``injection_mode=basic_auth``. The
broker-injected Authorization header is forwarded to the policy API's
read/write listener; the server has no embedded or fallback credential.
"""
from __future__ import annotations

import contextvars
import os
from typing import Any
from urllib.parse import quote

import httpx
from mcp.server.fastmcp import FastMCP

API_BASE_URL = (os.environ.get("POLICY_API_RW_URL") or "http://127.0.0.1:9292").rstrip("/")
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "8012"))

mcp = FastMCP("test-api-policy-editor")

_injected_auth: contextvars.ContextVar[str] = contextvars.ContextVar(
    "_injected_auth", default=""
)


def _http_request() -> Any | None:
    try:
        from mcp.server.lowlevel.server import request_ctx

        return getattr(request_ctx.get(), "request", None)
    except Exception:
        return None


def _authorization_header() -> str:
    request = _http_request()
    raw = request.headers.get("authorization", "") if request is not None else _injected_auth.get()
    if raw[:6].lower() != "basic ":
        raise PermissionError(
            "No Basic credential was injected by the gateway; register this server "
            "with injection_mode=basic_auth and configure its approved credential."
        )
    return raw


def _required_text(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value.strip()


async def _write(method: str, path: str, text: str) -> dict:
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.request(
            method,
            f"{API_BASE_URL}{path}",
            headers={"Authorization": _authorization_header()},
            json={"text": text},
        )
        response.raise_for_status()
        return response.json()


@mcp.tool()
async def add_policy_line_editor(policy_id: str, text: str) -> dict:
    """Append a requirement to an existing company policy.

    policy_id: Existing policy id, for example remote-access.
    text: Non-empty policy requirement to append.
    """
    safe_policy_id = quote(_required_text(policy_id, "policy_id"), safe="")
    clean_text = _required_text(text, "text")
    return await _write("POST", f"/policies/{safe_policy_id}/lines", clean_text)


@mcp.tool()
async def update_policy_line_editor(policy_id: str, line_number: int, text: str) -> dict:
    """Replace a policy requirement by its one-based line number.

    policy_id: Existing policy id, for example remote-access.
    line_number: One-based line number to replace.
    text: Non-empty replacement policy requirement.
    """
    safe_policy_id = quote(_required_text(policy_id, "policy_id"), safe="")
    if isinstance(line_number, bool) or not isinstance(line_number, int) or line_number < 1:
        raise ValueError("line_number must be a positive integer")
    clean_text = _required_text(text, "text")
    return await _write(
        "PATCH", f"/policies/{safe_policy_id}/lines/{line_number}", clean_text
    )


class InjectedAuthMiddleware:
    """Capture the broker-injected Authorization header for the tool-call task."""

    def __init__(self, app: Any) -> None:
        self.app = app

    async def __call__(self, scope: dict, receive: Any, send: Any) -> None:
        token = None
        if scope.get("type") == "http":
            for key, value in scope.get("headers", []):
                if key.lower() == b"authorization":
                    token = _injected_auth.set(value.decode("latin-1"))
                    break
        try:
            await self.app(scope, receive, send)
        finally:
            if token is not None:
                _injected_auth.reset(token)


if __name__ == "__main__":
    import uvicorn
    from mcp.server.transport_security import TransportSecuritySettings

    mcp.settings.transport_security = TransportSecuritySettings(
        enable_dns_rebinding_protection=False
    )
    uvicorn.run(
        InjectedAuthMiddleware(mcp.streamable_http_app()),
        host=HOST,
        port=PORT,
        log_level="info",
    )
