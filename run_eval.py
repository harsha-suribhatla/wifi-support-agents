"""Scores the system against the success metrics in the Product Design Document.

    python -m evaluation.run_eval            # uses LLM mode if ANTHROPIC_API_KEY is set, else offline rules
    WIFI_OFFLINE=1 python -m evaluation.run_eval   # force offline mode

The simulated employee is deterministic: it answers intake questions from each scenario's profile and
says "yes" only at the step the scenario is designed to be fixed by. Tickets go to a temp directory.
User satisfaction (>= 4/5 from 5+ testers) needs real people and is not computed here.
"""
import json
import os
import re
import statistics
import tempfile
import time
from pathlib import Path

os.environ["TICKET_BACKEND"] = "mock"
os.environ["MOCK_TICKET_DIR"] = tempfile.mkdtemp(prefix="wifi_eval_tickets_")

from src import config  # noqa: E402
from src.agents import intake, knowledge  # noqa: E402
from src.agents.workflow import build_ticket  # noqa: E402
from src.graph import Session, build_graph  # noqa: E402
from src.rag.guide_parser import parse_guide  # noqa: E402
from src.rag.retriever import get_retriever  # noqa: E402

HERE = Path(__file__).parent
STEP_RE = re.compile(r"Step \d+ of \d+: (.+?)\n\nDid that fix it\?", re.S)
GUIDE_STEPS = {s["text"]: s["id"] for sec in parse_guide(config.GUIDE_PATH) for s in sec.steps}


def employee_reply(sc, bot):
    p = sc["profile"]
    m = STEP_RE.search(bot)
    if m:
        sid = GUIDE_STEPS.get(m.group(1).strip())
        return ("yes, that fixed it, it works now" if sid == sc["fixed_at"] else "no, it's still the same problem"), m.group(1).strip()
    for field, q in intake.QUESTIONS.items():
        if bot.startswith(q[:30]):
            if field == "others_affected":
                return ("yes, several coworkers have the same problem" if p["others_affected"] else "no, just me"), None
            return p.get(field, "not sure"), None
    if "name and work email" in bot or "your name" in bot or "work email" in bot:
        c = sc["contact"]
        return f"{c['name']} {c['email']}", None
    return "ok", None


def run_scenario(sc, graph):
    s = Session(graph)
    times, emitted, bot = [], [], None
    msg = sc["opening"]
    first_state = None
    for _ in range(40):
        t = time.perf_counter()
        bot = s.send(msg)
        times.append(time.perf_counter() - t)
        if first_state is None:
            first_state = dict(s.state)
        m = STEP_RE.search(bot)
        if m:
            emitted.append(m.group(1).strip())
        if s.state.get("phase") == "done":
            break
        msg, _ = employee_reply(sc, bot)
    return s.state, first_state, times, emitted


def main():
    scenarios = json.load(open(HERE / "scenarios.json"))
    graph, retriever = build_graph(), get_retriever()
    mode = "LLM" if config.use_llm() else "offline rules"
    rows, all_times, unsupported = [], [], 0
    for sc in scenarios:
        final, first, times, emitted = run_scenario(sc, graph)
        all_times += times
        unsupported += sum(1 for t in emitted if t not in GUIDE_STEPS)
        cat_ok = (first.get("category") == sc["category"]) or (final.get("category") == sc["category"])
        hit = retriever.best(knowledge._query({"category": sc["category"], "description": sc["opening"]}))
        ret_ok = bool(hit and hit.section.id == sc["expected_section"])
        ticket = final.get("ticket") or {}
        row = {"id": sc["id"], "group": sc["group"], "class_ok": cat_ok, "retrieval_ok": ret_ok,
               "outcome": final.get("outcome"), "resolved_by": final.get("resolved_by"),
               "ticket_ok": bool(ticket.get("ok")), "turns": len(times)}
        if sc["group"] == "solvable":
            row["pass"] = final.get("outcome") == "resolved" and final.get("resolved_by") == sc["fixed_at"]
        else:
            row["pass"] = final.get("outcome") == "escalated" and row["ticket_ok"]
        if row["ticket_ok"]:
            _, body, _ = build_ticket(final)
            p, c = sc["profile"], sc["contact"]
            need = [c["name"], c["email"], p["device_os"].split()[0], final["escalation"]["priority"], "Employee description"]
            att = final.get("attempted", [])
            row["ticket_complete"] = all(n.lower() in body.lower() for n in need) and \
                ("Location:" in body and "not provided" not in body) and (bool(att) or sc["group"] == "escalation")
        rows.append(row)

    n = lambda f, g=None: sum(1 for r in rows if f(r) and (g is None or r["group"] in g))
    solv = [r for r in rows if r["group"] == "solvable"]
    esc = [r for r in rows if r["group"] == "escalation"]
    tick = [r for r in rows if r["group"] in ("escalation", "unresolved")]
    avg_t = statistics.mean(all_times)
    metrics = [
        ("Problem classification accuracy", f"{n(lambda r: r['class_ok'])}/20", n(lambda r: r['class_ok']) >= 18, ">= 18/20"),
        ("Relevant knowledge retrieval", f"{n(lambda r: r['retrieval_ok'])}/20", n(lambda r: r['retrieval_ok']) >= 18, ">= 18/20"),
        ("Supported instructions (steps not in guide)", f"{unsupported} unsupported", unsupported == 0, "0 unsupported"),
        ("Resolution of basic issues", f"{sum(r['pass'] for r in solv)}/10", sum(r['pass'] for r in solv) >= 7, ">= 7/10"),
        ("Escalation accuracy", f"{sum(r['pass'] for r in esc)}/5", all(r['pass'] for r in esc), "5/5"),
        ("Ticket completeness", f"{sum(bool(r.get('ticket_complete')) for r in tick)}/10", all(r.get('ticket_complete') for r in tick), "10/10"),
        ("Average response time", f"{avg_t:.2f}s", avg_t <= 10, "<= 10s"),
        ("User satisfaction", "manual", None, ">= 4/5 from 5+ testers"),
    ]
    lines = [f"# Evaluation report ({mode} mode)", "", "| Metric | Result | Target | Status |", "|---|---|---|---|"]
    for name, res, ok, tgt in metrics:
        lines.append(f"| {name} | {res} | {tgt} | {'n/a (needs human testers)' if ok is None else ('PASS' if ok else 'FAIL')} |")
    lines += ["", "## Per-scenario", "", "| ID | Group | Class | Retrieval | Outcome | Ticket | Turns | Pass |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['id']} | {r['group']} | {'ok' if r['class_ok'] else 'MISS'} | {'ok' if r['retrieval_ok'] else 'MISS'} | "
                     f"{r['outcome']} | {'yes' if r['ticket_ok'] else '-'} | {r['turns']} | {'PASS' if r['pass'] else 'FAIL'} |")
    report = "\n".join(lines)
    print(report)
    out = HERE / "results"
    out.mkdir(exist_ok=True)
    (out / "report.md").write_text(report)
    (out / "results.json").write_text(json.dumps({"mode": mode, "rows": rows, "metrics": [(a, b, c, d) for a, b, c, d in metrics]}, indent=2))


if __name__ == "__main__":
    main()
