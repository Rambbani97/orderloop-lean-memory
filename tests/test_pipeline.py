"""Challenge 8 pipeline tests: 3 agents run per ticket; BASE hands each
agent the full KB + full history, LEAN hands each agent only retrieved
snippets; the verifier confirms resolved tickets and flags unresolved
ones; the scale probe (--limit 12) runs 12 tickets per condition."""

from app.agents import (CONDITION_BASE, CONDITION_LEAN, AgentContext,
                        VerifierAgent, run_pipeline, sanitize_ticket)
from app.factory import PROJECT_ROOT, build_kb
from app.harness import Harness, load_tickets
from app.hitl import HITLQueue
from app.llm import StubLLM
from app.meko_client import make_meko_client
from app.mock_orderloop import MockOrderLoop
from tests.test_harness_protocol import _run_harness

TICKETS = {t["id"]: t for t in
           load_tickets(PROJECT_ROOT / "data" / "tickets.jsonl")}


def _pipeline(condition, ticket_id, meko_kind="fake"):
    kb = build_kb()
    meko = make_meko_client(condition, meko_kind, None, kb)
    ticket = TICKETS[ticket_id]
    mock = MockOrderLoop()
    mock.reset_for_ticket(ticket)
    ctx = AgentContext(condition=condition, meko=meko, kb=kb, mock=mock,
                       llm=StubLLM(), agent_id="orderloop-triage",
                       conversation_id=f"TEST-{ticket_id}")
    return run_pipeline(sanitize_ticket(ticket), ctx, ticket), ctx


def test_pipeline_runs_three_agents_with_token_breakdown(tmp_path):
    result, ctx = _pipeline("BASE", "T-001", meko_kind="null")
    assert result.llm_calls == 3
    assert set(result.agent_tokens) == {"triage", "specialist", "verifier"}
    total = sum(v["input"] + v["output"]
                for v in result.agent_tokens.values())
    assert result.input_tokens + result.output_tokens == total
    assert result.input_tokens > 0 and result.output_tokens > 0
    assert result.verified is True
    assert result.verifier_verdict == "confirmed"
    assert result.final_answer  # verifier wrote the reply
    assert result.agent == "pipeline"


def test_base_context_is_full_kb_plus_growing_history(tmp_path):
    kb = build_kb()
    kb_chars = len(kb.full_text())
    assert kb_chars > 20000  # all 12 articles, not a top-3 excerpt
    result, ctx = _pipeline("BASE", "T-001", meko_kind="null")
    # Triage gets the whole KB; later agents get KB + prior outputs.
    assert result.context_chars["triage"] >= kb_chars
    assert result.context_chars["specialist"] > result.context_chars["triage"]
    assert result.context_chars["verifier"] > result.context_chars["specialist"]
    assert result.meko_searches == 0
    assert len(ctx.history) == 3  # one raw output per agent


def test_lean_context_is_retrieval_only_and_much_smaller(tmp_path):
    base, _ = _pipeline("BASE", "T-001", meko_kind="null")
    lean, _ = _pipeline("LEAN", "T-001", meko_kind="fake")
    # LEAN context per agent is snippets only — far below the full KB.
    for agent_name in ("triage", "specialist", "verifier"):
        assert lean.context_chars[agent_name] < len(build_kb().full_text())
        assert lean.context_chars[agent_name] < base.context_chars[agent_name]
    assert lean.meko_searches == 3
    # Token gap is visible even with the stub's chars/4 estimate.
    assert lean.input_tokens < base.input_tokens


def test_verifier_flags_unresolved_ticket(tmp_path):
    # D-01 is a distractor: the stub detects the C1 webhook pattern and
    # runs the C1 recipe, which does not fix the moved endpoint — the mock
    # verification fails, so the verifier must flag needs_rework.
    result, _ = _pipeline("BASE", "D-01", meko_kind="null")
    assert result.verified is False
    assert result.verifier_verdict == "needs_rework"
    assert result.escalated is True


def test_verifier_agent_unit(tmp_path):
    kb = build_kb()
    meko = make_meko_client("BASE", "null", None, kb)
    ticket = TICKETS["T-001"]
    mock = MockOrderLoop()
    mock.reset_for_ticket(ticket)
    ctx = AgentContext(condition="BASE", meko=meko, kb=kb, mock=mock,
                       llm=StubLLM(), agent_id="orderloop-verifier",
                       conversation_id="TEST-V")
    agent = VerifierAgent(StubLLM())
    out = agent.handle(sanitize_ticket(ticket), ctx, ticket, {
        "plan": {"diagnosis": "Webhook secret rotated."},
        "actions": [{"op": "customer_update_webhook_secret",
                     "args": {}, "ok": True, "message": ""}],
        "verify": {"resolved": True, "checks": {"secret_rotated": True}},
    })
    assert out["verdict"] == "confirmed"
    assert "verified" in out["final_answer"].lower()


def test_scale_probe_limit_12_runs_12_tickets(tmp_path):
    for condition in ("BASE", "LEAN"):
        harness, summary = _run_harness(condition, 12, tmp_path)
        assert len(harness.recorder.records) == 12
        assert summary["all"]["n"] == 12
        # First 12 tickets = C1–C4 seeds + repeats (dataset order).
        assert [r.ticket_id for r in harness.recorder.records][:3] == [
            "T-001", "T-002", "T-003"]
