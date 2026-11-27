"""Harness protocol (Challenge 8): BASE = zero Meko calls; LEAN = each of
the three agents context_searches before its own LLM call. Full stub runs
must produce zero protocol violations and sane retrieval classifications."""

import json
from pathlib import Path

import pytest

from app.agents import AgentContext
from app.factory import PROJECT_ROOT, build_kb
from app.harness import Harness, load_tickets, ticket_kind
from app.hitl import HITLQueue
from app.llm import StubLLM
from app.meko_client import make_meko_client

RESULTS = PROJECT_ROOT / "results"


def _run_harness(condition: str, limit: int, tmp_path, hitl_mode: str = "auto"):
    kb = build_kb()
    meko = make_meko_client(condition, "fake" if condition == "LEAN" else "null",
                            None, kb)
    hitl = HITLQueue(tmp_path / "hitl.json")
    harness = Harness(condition=condition, run_no=99, llm=StubLLM(), meko=meko,
                      kb=kb, hitl=hitl, hitl_mode=hitl_mode,
                      results_dir=tmp_path, model="stub-llm/1.0", verbose=False)
    tickets = load_tickets(PROJECT_ROOT / "data" / "tickets.jsonl")[:limit]
    summary = harness.run(tickets)
    return harness, summary


def test_condition_base_makes_zero_meko_calls(tmp_path):
    harness, _ = _run_harness("BASE", 6, tmp_path)
    for rec in harness.recorder.records:
        assert not rec.protocol_violation, f"{rec.ticket_id} violated protocol BASE"
        assert rec.m7_retrieval == "na"
        assert rec.meko_searches == 0
        assert rec.hitl_status == "not_proposed"  # BASE never writes memory
    assert len(harness.meko.calls) == 0


def test_condition_lean_searches_before_each_llm_call(tmp_path):
    harness, _ = _run_harness("LEAN", 6, tmp_path)
    for rec in harness.recorder.records:
        assert not rec.protocol_violation, f"{rec.ticket_id} violated protocol LEAN"
        # every ticket in LEAN: one context_search per agent (3 total)
        assert rec.meko_searches == 3, rec.ticket_id
        assert rec.m6_tool_calls.get("context_search", 0) == 3
        assert set(rec.agent_tokens) == {"triage", "specialist", "verifier"}


def test_condition_lean_repeats_hit_memory(tmp_path):
    # First 6 tickets: C1 seed + 2 repeats, C2 seed + 2 repeats.
    # With auto HITL the seed fixes become memory, so repeats must hit.
    harness, _ = _run_harness("LEAN", 6, tmp_path)
    by_id = {r.ticket_id: r for r in harness.recorder.records}
    assert by_id["T-002"].m7_retrieval == "hit"
    assert by_id["T-003"].m7_retrieval == "hit"
    assert by_id["T-005"].m7_retrieval == "hit"
    assert by_id["T-006"].m7_retrieval == "hit"
    assert by_id["T-001"].m7_retrieval == "na"  # seed: no memory yet


def test_protocol_checker_catches_violations():
    harness = Harness(condition="LEAN", run_no=0, llm=StubLLM(),
                      meko=make_meko_client("LEAN", "fake"), kb=build_kb(),
                      hitl=HITLQueue(RESULTS / "hitl-test.json"),
                      results_dir=RESULTS, verbose=False)

    def _ctx(events):
        ctx = AgentContext(condition="LEAN", meko=harness.meko, kb=harness.kb,
                           mock=None, llm=StubLLM(), agent_id="x")
        for event, agent in events:
            ctx.log(event, {"agent": agent} if agent else {})
        return ctx

    # fix op before the specialist searched
    assert harness._check_protocol(
        _ctx([("ticket_received", None), ("mock_op", None),
              ("context_search", "specialist")]), 0, 0) is True
    # search before LLM call for every agent: clean
    assert harness._check_protocol(
        _ctx([("context_search", "triage"), ("llm_call", "triage"),
              ("context_search", "specialist"), ("llm_call", "specialist"),
              ("mock_op", None),
              ("context_search", "verifier"), ("llm_call", "verifier")]),
        0, 0) is False
    # verifier never searched: violation
    assert harness._check_protocol(
        _ctx([("context_search", "triage"), ("llm_call", "triage"),
              ("context_search", "specialist"), ("llm_call", "specialist"),
              ("llm_call", "verifier")]), 0, 0) is True
    # BASE with a Meko call: violation
    base = Harness(condition="BASE", run_no=0, llm=StubLLM(),
                   meko=make_meko_client("BASE", "null"), kb=build_kb(),
                   hitl=HITLQueue(RESULTS / "hitl-test.json"),
                   results_dir=RESULTS, verbose=False)
    assert base._check_protocol(_ctx([]), 0, 1) is True
    assert base._check_protocol(_ctx([]), 0, 0) is False


def test_ticket_kinds():
    tickets = load_tickets(PROJECT_ROOT / "data" / "tickets.jsonl")
    kinds = {ticket_kind(t) for t in tickets}
    assert kinds == {"first-time", "repeat", "distractor", "unique"}
