# fixed-mcp-test-server

Minimal, clean MCP reference server used for the mcp-security-platform
onboarding acceptance-test walkthrough (`windows-at3-walkthrough-2026-07-12`,
2026-07-12). Two trivial tools (`echo`, `add`), streamable-HTTP transport,
no outbound network calls, no SSE transport, no embedded binary data —
built specifically to pass the platform's `mcp_checker` scan cleanly after
the official `modelcontextprotocol/servers` repo tripped real findings
(SSRF-shaped fetch, missing host-check on SSE transport) during the same
walkthrough.

## Run

```bash
pip install "mcp[cli]"
python server.py
```
