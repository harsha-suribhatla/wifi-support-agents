"""LangGraph orchestration. One invocation = one employee message; the graph routes it to the right agent(s).

Flow (mirrors docs/workflow.png):
  intake -> (outage? -> escalation) | knowledge -> ask step -> [employee reply] -> review
  review -> resolve | knowledge (next step) | escalation
  escalation -> (ask name/email) -> contact -> workflow (MCP ticket) -> done
"""
import uuid

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from . import config
from .agents import contact, escalation, intake, knowledge, review, workflow
from .state import SupportState, new_state

ASK_REPLY = lambda s: {"messages": [{"role": "assistant", "content": s["reply"]}]}


def _wrap(fn):
    """Run an agent and append its reply (if any) to the message history."""
    def node(state):
        update = fn(state)
        merged = {**state, **update}
        if update.get("reply") and update.get("route") in ("ask", "end"):
            update["messages"] = [{"role": "assistant", "content": merged["reply"]}]
        return update
    return node


def resolve(state):
    step = next(a for a in state["attempted"] if a["id"] == state["resolved_by"])
    reply = (f"Great, glad that fixed it. I've recorded that step {step['id']} resolved the problem. "
             "If it comes back, start a new chat and I'll help again.")
    return {"outcome": "resolved", "phase": "done", "reply": reply, "route": "end",
            "messages": [{"role": "assistant", "content": reply}]}


def closed(state):
    reply = "This conversation has ended. Please start a new chat if you need more help."
    return {"reply": reply, "route": "end", "messages": [{"role": "assistant", "content": reply}]}


def _entry(state):
    return {"intake": "intake", "troubleshooting": "review", "collecting_contact": "contact"}.get(state.get("phase"), "closed")


def _route(state):
    return state.get("route", "end")


def build_graph():
    g = StateGraph(SupportState)
    g.add_node("intake", _wrap(intake.run))
    g.add_node("knowledge", _wrap(knowledge.run))
    g.add_node("review", _wrap(review.run))
    g.add_node("escalation", _wrap(escalation.run))
    g.add_node("contact", _wrap(contact.run))
    g.add_node("workflow", _wrap(workflow.run))
    g.add_node("resolve", resolve)
    g.add_node("closed", closed)

    g.add_conditional_edges(START, _entry, ["intake", "review", "contact", "closed"])
    g.add_conditional_edges("intake", _route, {"ask": END, "escalate": "escalation", "knowledge": "knowledge"})
    g.add_conditional_edges("knowledge", _route, {"ask": END, "escalate": "escalation"})
    g.add_conditional_edges("review", _route, {"ask": END, "escalate": "escalation", "knowledge": "knowledge", "resolve": "resolve"})
    g.add_conditional_edges("escalation", _route, {"ask": END, "ticket": "workflow"})
    g.add_conditional_edges("contact", _route, {"ask": END, "ticket": "workflow"})
    g.add_edge("workflow", END)
    g.add_edge("resolve", END)
    g.add_edge("closed", END)
    return g.compile(checkpointer=MemorySaver())


class Session:
    """One employee conversation."""

    def __init__(self, graph=None):
        self.graph = graph or build_graph()
        self.cfg = {"configurable": {"thread_id": str(uuid.uuid4())}}
        self.started = False

    def send(self, text: str) -> str:
        msg = {"role": "user", "content": text}
        if not self.started:
            self.started = True
            state = self.graph.invoke({**new_state(), "messages": [msg]}, self.cfg)
        else:
            state = self.graph.invoke({"messages": [msg]}, self.cfg)
        return state["reply"]

    @property
    def state(self) -> dict:
        return self.graph.get_state(self.cfg).values
