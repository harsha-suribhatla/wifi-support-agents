"""Knowledge Agent: RAG over the approved guide. Only ever outputs steps that exist verbatim in the guide."""
from ..rag.retriever import get_retriever
from ..state import CATEGORY_LABELS


def _query(state):
    parts = [CATEGORY_LABELS.get(state.get("category") or "", ""), state.get("description", ""), state.get("error_message") or ""]
    return " ".join(p for p in parts if p)


def run(state: dict) -> dict:
    retriever = get_retriever()
    section_id = state.get("section_id")
    if section_id is None:
        hit = retriever.best(_query(state))
        if hit is None:
            return {"route": "escalate", "escalation": {"reason": "no_guide_match"}}
        if hit.section.id == "OUT_OF_SCOPE" or not hit.section.steps:
            return {"route": "escalate", "escalation": {"reason": "out_of_scope"}, "section_id": hit.section.id}
        section_id = hit.section.id
    section = retriever.get(section_id)
    tried = {a["id"] for a in state.get("attempted", [])}
    remaining = [s for s in section.steps if s["id"] not in tried]
    if not remaining:
        return {"route": "escalate", "escalation": {"reason": "steps_exhausted"}, "section_id": section_id}
    step = remaining[0]
    number = section.steps.index(step) + 1
    intro = ("Thanks, that's what I need. I'll take you through the steps from the IT guide one at a time.\n\n"
             if not tried else "")
    reply = (f"{intro}Step {number} of {len(section.steps)}: {step['text']}\n\n"
             "Did that fix it? Reply yes or no (or say 'skip' if you can't do this step).")
    return {"route": "ask", "section_id": section_id, "pending_step": step, "phase": "troubleshooting", "reply": reply, "clarified": False}
