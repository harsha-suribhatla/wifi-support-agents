"""Shared LangGraph state passed between agents."""
import operator
from typing import Annotated, Any, Optional, TypedDict

# Fields the Intake Agent collects, in the order it asks for them.
INTAKE_FIELDS = ["device_os", "location", "others_affected", "started"]

CATEGORIES = ["connect", "no_internet", "slow", "auth", "other"]
CATEGORY_LABELS = {
    "connect": "Unable to connect to Company-Secure WiFi",
    "no_internet": "Connected to WiFi but unable to access the internet",
    "slow": "Slow WiFi or frequently dropped connections",
    "auth": "WiFi authentication errors",
    "other": "Other / out of scope",
}


class SupportState(TypedDict, total=False):
    messages: Annotated[list, operator.add]  # {"role": "user"|"assistant", "content": str}
    phase: str            # intake | troubleshooting | collecting_contact | done
    category: Optional[str]
    description: str      # employee's own words describing the problem
    error_message: Optional[str]
    fields: dict          # device_os, location, others_affected (bool|None|"unknown"), started
    asking: Optional[str]  # which intake field the last question was about
    section_id: Optional[str]
    pending_step: Optional[dict]   # {"id", "text"} step currently awaiting an answer
    attempted: list       # [{"id", "text", "result": "no_change"|"skipped"|"resolved"}]
    clarified: bool       # True once we already re-asked about an unclear answer
    escalation: Optional[dict]     # {"reason", "priority", "summary"}
    contact: dict         # {"name", "email"}
    ticket: Optional[dict]         # {"ok", "ref", "url", "error"}
    outcome: Optional[str]         # resolved | escalated
    resolved_by: Optional[str]
    reply: str            # what to show the employee this turn


def new_state() -> dict:
    return {
        "messages": [],
        "phase": "intake",
        "category": None,
        "description": "",
        "error_message": None,
        "fields": {},
        "asking": None,
        "section_id": None,
        "pending_step": None,
        "attempted": [],
        "clarified": False,
        "escalation": None,
        "contact": {},
        "ticket": None,
        "outcome": None,
        "resolved_by": None,
        "reply": "",
    }
