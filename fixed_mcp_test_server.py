"""Minimal, clean MCP reference server for the acceptance-test walkthrough.

Deliberately simple: one tool, streamable-HTTP transport, no outbound
network calls on user-controlled input, no SSE transport. Written to avoid
the scanner findings hit by the official modelcontextprotocol/servers repo
during the mcp-security-platform onboarding acceptance test (2026-07-12):
  - no fetch()/requests on caller-supplied URLs (avoids ssrf_js_fetch_user_input)
  - no SSEServerTransport usage at all (avoids http_transport_no_host_check)
  - no embedded high-entropy binary blobs (avoids high_entropy_string)
"""

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("fixed-mcp-test-server")


@mcp.tool()
def echo(message: str) -> str:
    """Echo back the given message, prefixed with a fixed marker.

    Proves round-trip tool invocation without touching the network,
    the filesystem, or any secret material.
    """
    return f"echo: {message}"


@mcp.tool()
def add(a: int, b: int) -> int:
    """Add two integers. Pure function, no side effects."""
    return a + b


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
