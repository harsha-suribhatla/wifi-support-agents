import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from src import config
from src.agents import rules
from src.graph import Session
from src.rag.guide_parser import parse_guide
from src.rag.retriever import Retriever, build_index

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def retriever():
    return Retriever(build_index(persist=False))


def run(messages):
    s = Session()
    replies = [s.send(m) for m in messages]
    return s, replies


def test_guide_parses_all_sections():
    secs = {s.id: s for s in parse_guide(config.GUIDE_PATH)}
    assert set(secs) == {"CONNECT", "NOINTERNET", "SLOW", "AUTH", "OUT_OF_SCOPE"}
    assert all(secs[i].steps for i in ("CONNECT", "NOINTERNET", "SLOW", "AUTH"))
    assert not secs["OUT_OF_SCOPE"].steps


@pytest.mark.parametrize("query,expected", [
    ("I can't connect to Company-Secure, network not showing", "CONNECT"),
    ("connected to WiFi but no internet, websites won't load", "NOINTERNET"),
    ("WiFi is slow and video calls keep freezing", "SLOW"),
    ("authentication failed certificate warning", "AUTH"),
    ("I forgot my password and my account is locked", "OUT_OF_SCOPE"),
])
def test_retrieval(retriever, query, expected):
    assert retriever.best(query).section.id == expected


def test_retrieval_returns_none_for_unrelated(retriever):
    assert retriever.best("what is the cafeteria lunch menu today banana") is None


def test_classification_rules():
    assert rules.classify("my wifi is really slow") == "slow"
    assert rules.classify("connected to wifi but no internet") == "no_internet"
    assert rules.classify("I forgot my password") == "other"
    assert rules.classify("hello") is None


def test_resolved_flow_creates_no_ticket():
    s, r = run(["My iPhone WiFi is slow and keeps dropping on the 2nd floor", "just me", "this morning", "yes it works now"])
    assert s.state["outcome"] == "resolved" and s.state["ticket"] is None
    assert s.state["resolved_by"] == "SLOW-01"


def test_steps_never_repeat_and_come_from_guide():
    guide = {st["text"] for sec in parse_guide(config.GUIDE_PATH) for st in sec.steps}
    s, replies = run(["Windows laptop cannot connect to Company-Secure on the 3rd floor", "no", "since monday"] + ["no"] * 6)
    texts = [m.group(1).strip() for r in replies if (m := re.search(r"Step \d+ of \d+: (.+?)\n\nDid that", r, re.S))]
    assert texts and len(texts) == len(set(texts))
    assert all(t in guide for t in texts)


def test_outage_escalates_without_troubleshooting():
    s, r = run(["connected but no internet on my Mac in building B", "yes, several coworkers too", "this morning", "Sam Lee sam@corp.example"])
    assert s.state["outcome"] == "escalated" and s.state["escalation"]["priority"] == "high"
    assert s.state["attempted"] == []
    assert s.state["ticket"]["ok"]


def test_out_of_scope_escalates():
    s, r = run(["I forgot my password and locked out of WiFi", "Sam Lee sam@corp.example"])
    assert s.state["escalation"]["reason"] == "out_of_scope"


def test_ticket_failure_gives_helpdesk_contact(monkeypatch):
    monkeypatch.setenv("TICKET_FORCE_FAIL", "1")
    s, r = run(["I forgot my password", "Sam Lee sam@corp.example"])
    assert s.state["ticket"]["ok"] is False
    assert "no ticket" in r[-1].lower() or "nothing has been submitted" in r[-1].lower()
    assert config.HELPDESK_CONTACT in r[-1]


def test_ticket_contains_required_fields():
    s, r = run(["Windows laptop can't connect to Company-Secure on the 3rd floor", "no", "yesterday"] + ["no"] * 6 + ["Ana Gomez ana@corp.example"])
    tickets = [json.loads(f.read_text()) for f in Path(os.environ["MOCK_TICKET_DIR"]).glob("TICKET-*.json")]
    body = next(t["body"] for t in tickets if "Ana Gomez" in t["body"])
    for needle in ("Ana Gomez", "ana@corp.example", "Windows", "3rd floor", "CONNECT-01", "Suggested priority"):
        assert needle in body


def test_never_asks_for_passwords():
    s, r = run(["Windows laptop authentication failed on the 2nd floor", "no", "today", "no"])
    for reply in r:
        for sent in re.split(r"[.!?\n]", reply):
            if re.search(r"password|verification code|\bPIN\b", sent, re.I):
                assert re.search(r"\b(do not|don't|never)\b", sent, re.I), sent


# ---- secret handling ----
def test_gitignore_blocks_env():
    gi = (ROOT / ".gitignore").read_text()
    assert re.search(r"^\.env$", gi, re.M)


def test_scrub_removes_secret_values(monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "ghp_SUPERSECRETTOKEN123")
    assert "SUPERSECRET" not in config.scrub("error with ghp_SUPERSECRETTOKEN123 inside")


def test_no_hardcoded_secrets_in_repo():
    pat = re.compile(r"(sk-ant-[A-Za-z0-9_-]{10,}|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})")
    for p in ROOT.rglob("*"):
        if p.is_file() and p.suffix in {".py", ".md", ".json", ".txt", ".example"} and ".git/" not in str(p):
            assert not pat.search(p.read_text(errors="ignore")), p
