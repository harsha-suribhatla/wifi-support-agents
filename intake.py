"""Intake Agent: collects details and classifies the problem."""
from .. import config
from ..llm import ask_json
from ..state import CATEGORIES, CATEGORY_LABELS
from . import rules

QUESTIONS = {
    "category": ("I want to make sure I point you to the right steps. Which best describes the problem?\n"
                 "  1. Can't connect to Company-Secure WiFi\n  2. Connected but no internet\n"
                 "  3. Slow or dropping connection\n  4. Authentication / sign-in error"),
    "device_os": "What device are you using, and which operating system (for example, Windows laptop or iPhone)?",
    "location": "Where are you working (office, floor or area)?",
    "others_affected": "Are other people near you having the same problem?",
    "started": "When did the problem start?",
}
ORDER = ["device_os", "location", "others_affected", "started"]
SYSTEM = (
    "You are the intake step of an IT WiFi support assistant. Extract facts from the employee's message. "
    "Never invent values: use null if a field is not stated. Fields: category (one of connect, no_internet, slow, auth, other), "
    "error_message (exact text or null), device_os, location, started, others_affected (true if other people have the same problem, "
    "false if only the employee, null if not stated). Categories: connect=cannot connect to Company-Secure WiFi; "
    "no_internet=connected but no internet; slow=slow or dropping; auth=authentication errors; "
    "other=passwords, accounts, hardware or anything else. Never include passwords or codes."
)


def _extract(text, state):
    asking = state.get("asking")
    out = None
    if config.use_llm():
        try:
            known = {k: v for k, v in state.get("fields", {}).items()}
            raw = ask_json(SYSTEM, f"Known so far: {known}\nQuestion just asked about: {asking}\nEmployee message: {text}")
            out = {k: v for k, v in raw.items() if v not in (None, "", "null")}
            if out.get("category") not in CATEGORIES:
                out.pop("category", None)
            if "others_affected" in out and not isinstance(out["others_affected"], bool):
                out.pop("others_affected")
        except Exception:
            out = None  # fall back to rules
    if out is None:
        out = rules.extract_intake(text, asking)
    return rules.apply_asked_fallback(out, text, asking)


def run(state: dict) -> dict:
    text = state["messages"][-1]["content"]
    fields = dict(state.get("fields", {}))
    category = state.get("category")
    description = state.get("description") or text
    error = state.get("error_message")

    out = _extract(text, state)
    if out.get("wants_human") or rules.classify_reply(text) == "wants_human":
        return {"route": "escalate", "description": description, "fields": fields, "category": category or "other",
                "escalation": {"reason": "employee_requested"}, "asking": None}
    category = category or out.get("category")
    error = error or out.get("error_message")
    for k in ORDER:
        if k in out and k not in fields:
            fields[k] = out[k]

    update = {"description": description, "fields": fields, "category": category, "error_message": error,
              "asking": None, "clarified": False}

    if category is None and state.get("asking") != "category":
        update.update(route="ask", asking="category", reply=QUESTIONS["category"])
        return update

    if category == "other":
        update.update(route="escalate", escalation={"reason": "out_of_scope"})
        return update

    outage = fields.get("others_affected") is True
    for f in ORDER:  # always collect every detail so the ticket is complete
        if f not in fields:
            update.update(route="ask", asking=f, reply=QUESTIONS[f])
            return update

    if outage:
        update.update(route="escalate", escalation={"reason": "outage_suspected"})
    else:
        update["route"] = "knowledge"
    return update
