"""Collects name and work email needed for a ticket."""
from . import rules


def run(state: dict) -> dict:
    contact = dict(state.get("contact", {}))
    found = rules.extract_contact(state["messages"][-1]["content"])
    for k, v in found.items():
        contact.setdefault(k, v)
    if contact.get("name") and contact.get("email"):
        return {"contact": contact, "route": "ticket"}
    missing = "work email" if contact.get("name") else ("name" if contact.get("email") else "name and work email")
    return {"contact": contact, "route": "ask", "reply": f"Thanks. I still need your {missing} to create the ticket."}
