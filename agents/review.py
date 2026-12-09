"""Interprets the employee's answer to 'did that step fix it?'."""
from .. import config
from ..llm import ask_json
from . import rules

SYSTEM = ("An IT assistant gave an employee one WiFi troubleshooting step and asked if it fixed the problem. "
          "Classify the employee's reply as exactly one of: resolved, not_resolved, cannot_do (they could not or did not do the step), "
          "wants_human (they want to talk to IT / get a ticket), others_affected (they say other people have the same problem), "
          'unclear. Return {"result": "<label>"}.')
LABELS = {"resolved", "not_resolved", "cannot_do", "wants_human", "others_affected", "unclear"}


def classify(state, text):
    if config.use_llm():
        try:
            r = ask_json(SYSTEM, f"Step: {state['pending_step']['text']}\nReply: {text}", 60).get("result")
            if r in LABELS:
                return r
        except Exception:
            pass
    return rules.classify_reply(text)


def run(state: dict) -> dict:
    text = state["messages"][-1]["content"]
    step = state["pending_step"]
    result = classify(state, text)
    attempted = list(state.get("attempted", []))

    if result == "resolved":
        attempted.append({**step, "result": "resolved"})
        return {"route": "resolve", "attempted": attempted, "resolved_by": step["id"]}
    if result == "others_affected":
        fields = {**state.get("fields", {}), "others_affected": True}
        attempted.append({**step, "result": "no_change"})
        return {"route": "escalate", "fields": fields, "attempted": attempted, "escalation": {"reason": "outage_suspected"}}
    if result == "wants_human":
        return {"route": "escalate", "escalation": {"reason": "employee_requested"}}
    if result == "unclear" and not state.get("clarified"):
        return {"route": "ask", "clarified": True,
                "reply": "Sorry, I didn't catch that. Did the step fix the problem? Please answer yes or no, or say 'skip' if you can't do it."}
    attempted.append({**step, "result": "skipped" if result == "cannot_do" else "no_change"})
    return {"route": "knowledge", "attempted": attempted, "pending_step": None}
