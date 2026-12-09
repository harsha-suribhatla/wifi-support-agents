"""Workflow Agent: creates the support ticket through the MCP ticketing tool."""
from .. import config
from ..mcp_server.client import create_ticket
from ..state import CATEGORY_LABELS


def build_ticket(state):
    esc, c = state["escalation"], state["contact"]
    title = f"[WiFi] {CATEGORY_LABELS.get(state.get('category') or 'other')} - {c['name']}"
    body = (f"**Employee:** {c['name']} <{c['email']}>\n\n```\n{esc['summary']}\n```\n\n"
            "_Created by the WiFi support assistant._")
    labels = ["wifi-support", f"priority:{esc['priority']}", f"category:{state.get('category') or 'other'}"]
    return title, body, labels


def run(state: dict) -> dict:
    title, body, labels = build_ticket(state)
    result = create_ticket(title, config.scrub(body), labels, state["escalation"]["priority"])
    if result.get("ok"):
        reply = (f"I've created ticket {result['ref']} (priority: {state['escalation']['priority']}). "
                 "An IT technician will review it with the details and steps we tried, so you won't need to repeat them.")
    else:
        reply = ("Sorry, I wasn't able to create a ticket, so nothing has been submitted to IT. "
                 f"Please contact the helpdesk directly: {config.HELPDESK_CONTACT}")
    return {"ticket": result, "outcome": "escalated", "phase": "done", "reply": reply, "route": "end"}
