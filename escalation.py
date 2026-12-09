"""Escalation Agent: decides priority and prepares the handoff summary."""
from ..state import CATEGORY_LABELS

REASON_TEXT = {
    "outage_suspected": "Several employees in the same area report the problem, so a wider outage is suspected.",
    "steps_exhausted": "All guide troubleshooting steps were tried and the problem remains.",
    "no_guide_match": "The approved guide has no relevant instructions for this issue.",
    "out_of_scope": "The issue needs an IT technician (accounts, passwords, equipment or other items outside self-service steps).",
    "employee_requested": "The employee asked to speak to IT.",
}


def priority_for(state, reason):
    if reason == "outage_suspected" or state.get("fields", {}).get("others_affected") is True:
        return "high"
    if reason in ("out_of_scope", "no_guide_match") or state.get("category") in ("auth", "other"):
        return "medium"
    return "low"


def build_summary(state, reason, priority):
    f = state.get("fields", {})
    att = state.get("attempted", [])
    lines = [
        f"Problem: {CATEGORY_LABELS.get(state.get('category') or 'other')}",
        f"Employee description: {state.get('description') or 'not provided'}",
        f"Error message: {state.get('error_message') or 'none reported'}",
        f"Device / OS: {f.get('device_os', 'not provided')}",
        f"Location: {f.get('location', 'not provided')}",
        f"Started: {f.get('started', 'not provided')}",
        f"Other employees affected: {_yn(f.get('others_affected'))}",
        f"Reason for escalation: {REASON_TEXT.get(reason, reason)}",
        f"Suggested priority: {priority}",
        "Troubleshooting steps already attempted:",
    ]
    if att:
        lines += [f"  - {a['id']}: {a['text']} -> {'skipped by employee' if a['result']=='skipped' else 'did not resolve'}" for a in att]
    else:
        lines.append("  - none")
    return "\n".join(lines)


def _yn(v):
    return {True: "yes", False: "no"}.get(v, "unknown")


def run(state: dict) -> dict:
    esc = dict(state.get("escalation") or {})
    reason = esc.get("reason", "steps_exhausted")
    priority = priority_for(state, reason)
    esc.update(reason=reason, priority=priority, summary=build_summary(state, reason, priority))
    update = {"escalation": esc, "category": state.get("category") or "other", "pending_step": None}
    contact = state.get("contact", {})
    lead = {
        "outage_suspected": "Since other people nearby are affected, this may be a wider outage, so I'll pass it to IT now instead of having you troubleshoot your own device.",
        "steps_exhausted": "We've been through all the steps in the guide without fixing it, so I'll hand this to an IT technician with everything we tried.",
        "no_guide_match": "The IT guide doesn't cover this, so I'll hand it to an IT technician rather than guess.",
        "out_of_scope": "This one needs an IT technician, so I'll create a ticket for them.",
        "employee_requested": "No problem, I'll hand this to an IT technician with everything so far.",
    }[reason]
    if contact.get("name") and contact.get("email"):
        update["route"] = "ticket"
    else:
        update.update(route="ask", phase="collecting_contact",
                      reply=f"{lead}\n\nTo create the ticket, what is your name and work email? (Please don't share any passwords or codes.)")
    return update
