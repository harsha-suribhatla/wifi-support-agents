"""MCP client used by the Workflow Agent to call the ticketing server."""
import asyncio
import concurrent.futures
import json
import os
import sys

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

from .. import config

# Only these variables are forwarded to the server process. Secrets travel via environment,
# never via command-line arguments, so they do not appear in process listings or logs.
_FORWARD = ("TICKET_BACKEND", "GITHUB_TOKEN", "GITHUB_REPO", "TICKET_FORCE_FAIL", "MOCK_TICKET_DIR", "PATH", "HOME", "PYTHONPATH")


async def _call(title, body, labels, priority):
    devnull = open(os.devnull, "w")  # keep MCP server logs out of the chat
    env = {k: os.environ[k] for k in _FORWARD if k in os.environ}
    env.setdefault("TICKET_BACKEND", config.TICKET_BACKEND)
    params = StdioServerParameters(command=sys.executable, args=["-m", "src.mcp_server.ticket_server"],
                                   env=env, cwd=str(config.ROOT))
    async with stdio_client(params, errlog=devnull) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            res = await session.call_tool("create_ticket", {"title": title, "body": body,
                                                            "labels": labels, "priority": priority})
            text = "".join(getattr(c, "text", "") for c in res.content)
            return json.loads(text)


def create_ticket(title: str, body: str, labels=None, priority: str = "low", timeout: int = 30) -> dict:
    """Synchronous wrapper (also safe inside notebooks / running event loops). Never raises."""
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as ex:
            return ex.submit(lambda: asyncio.run(asyncio.wait_for(_call(title, body, labels or [], priority), timeout))).result()
    except Exception as e:
        return {"ok": False, "error": config.scrub(f"ticketing tool unavailable ({type(e).__name__})")}
