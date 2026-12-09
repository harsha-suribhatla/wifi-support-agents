"""MCP server exposing a `create_ticket` tool.

Backends (TICKET_BACKEND):
  mock   - writes JSON files into ./tickets_mock (default, no secrets needed)
  github - creates a GitHub Issue in GITHUB_REPO using GITHUB_TOKEN (read from the environment only)

Run standalone:  python -m src.mcp_server.ticket_server   (stdio transport)
"""
import json
import os
import time

from mcp.server.fastmcp import FastMCP

from .. import config

mcp = FastMCP("it-ticketing")


def _create_mock(title, body, labels, priority):
    if os.getenv("TICKET_FORCE_FAIL") == "1":  # used by tests to exercise the failure path
        return {"ok": False, "error": "simulated ticketing outage"}
    config.MOCK_TICKET_DIR.mkdir(parents=True, exist_ok=True)
    n = len(list(config.MOCK_TICKET_DIR.glob("TICKET-*.json"))) + 1
    ref = f"TICKET-{n:04d}"
    path = config.MOCK_TICKET_DIR / f"{ref}.json"
    path.write_text(json.dumps(
        {"ref": ref, "title": title, "body": body, "labels": labels, "priority": priority,
         "created": time.strftime("%Y-%m-%d %H:%M:%S")}, indent=2))
    return {"ok": True, "ref": ref, "url": str(path)}


def _create_github(title, body, labels, priority):
    import httpx

    token = os.getenv("GITHUB_TOKEN", "")
    repo = os.getenv("GITHUB_REPO", "")
    if not token or not repo:
        return {"ok": False, "error": "GitHub backend selected but GITHUB_TOKEN / GITHUB_REPO are not set"}
    try:
        r = httpx.post(
            f"https://api.github.com/repos/{repo}/issues",
            headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                     "X-GitHub-Api-Version": "2022-11-28"},
            json={"title": title, "body": body, "labels": labels},
            timeout=15,
        )
    except Exception as e:
        return {"ok": False, "error": config.scrub(f"GitHub request failed: {type(e).__name__}")}
    if r.status_code == 201:
        d = r.json()
        return {"ok": True, "ref": f"#{d['number']}", "url": d["html_url"]}
    return {"ok": False, "error": f"GitHub returned HTTP {r.status_code}"}  # body not echoed: may contain request details


@mcp.tool()
def create_ticket(title: str, body: str, labels: list[str] | None = None, priority: str = "low") -> str:
    """Create an IT support ticket. Returns JSON: {ok, ref, url} or {ok: false, error}."""
    labels = labels or []
    backend = os.getenv("TICKET_BACKEND", "mock")
    result = (_create_github if backend == "github" else _create_mock)(title, body, labels, priority)
    return json.dumps(result)


if __name__ == "__main__":
    mcp.run()  # stdio
