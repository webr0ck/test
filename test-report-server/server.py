"""
test-report-server — read-only MCP server exposing this repo's own committed
mcp-security-platform test/acceptance reports.

Deliberately minimal, matching the scanner-clean pattern established by
fixed_mcp_test_server.py in this repo: streamable-HTTP transport only, no
SSE, no outbound network calls (reports are bundled markdown files read from
disk at startup — never a caller-supplied URL), no embedded high-entropy
binary data. injection_mode=none — no credential involved anywhere.

Tools:
  list_reports     — list bundled report ids, titles, and dates
  get_report       — return one full report by id
  search_findings  — free-text search across every bundled report
"""
from __future__ import annotations

import os
import re
from pathlib import Path

from mcp.server.fastmcp import FastMCP

HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "8000"))

mcp = FastMCP("test-report-server", host=HOST, port=PORT)

REPORTS_DIR = Path(__file__).parent / "reports"


def _load_reports() -> dict[str, dict[str, str]]:
    reports: dict[str, dict[str, str]] = {}
    for path in sorted(REPORTS_DIR.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        title_match = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
        date_match = re.search(r"^date:\s*(\S+)", text, re.MULTILINE)
        reports[path.stem] = {
            "title": title_match.group(1).strip() if title_match else path.stem,
            "date": date_match.group(1).strip() if date_match else "unknown",
            "content": text,
        }
    return reports


_REPORTS = _load_reports()


@mcp.tool()
def list_reports() -> dict:
    """List every bundled test/acceptance report (id, title, date)."""
    return {
        "reports": [
            {"id": report_id, "title": data["title"], "date": data["date"]}
            for report_id, data in _REPORTS.items()
        ]
    }


@mcp.tool()
def get_report(report_id: str) -> dict:
    """Return the full markdown content of one bundled report by id.

    report_id: the id shown by list_reports, e.g.
    'platform-fixes-and-new-servers-2026-07-14'.
    """
    report = _REPORTS.get(report_id)
    if report is None:
        return {"error": f"unknown report_id: {report_id}", "known_ids": list(_REPORTS.keys())}
    return {"id": report_id, "title": report["title"], "date": report["date"], "content": report["content"]}


@mcp.tool()
def search_findings(query: str) -> dict:
    """Free-text search across every bundled report's lines.

    query: substring to search for, case-insensitive (e.g. 'trust_tier',
    'audit_events', 'SSRF').
    """
    needle = query.strip().lower()
    if not needle:
        return {"error": "query must not be empty"}

    matches = []
    for report_id, data in _REPORTS.items():
        for line_number, line in enumerate(data["content"].splitlines(), start=1):
            if needle in line.lower():
                matches.append({"report_id": report_id, "line": line_number, "text": line.strip()})

    return {"query": query, "match_count": len(matches), "matches": matches[:50]}


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
