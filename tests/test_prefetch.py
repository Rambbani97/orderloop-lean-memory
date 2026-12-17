"""Verifier-prefetch latency mitigation: identical protocol, less wall-clock.

A SlowFakeMeko adds a fixed delay to every context_search. With
prefetch on, the verifier's search overlaps the triage/specialist
steps, so the ticket finishes faster while issuing exactly the same
three searches with the same queries.
"""

from __future__ import annotations

import time

from app.agents import AgentContext, run_pipeline, sanitize_ticket
from app.factory import build_kb, build_llm, build_meko
from app.harness import load_tickets
from app.mock_orderloop import MockOrderLoop


class SlowFakeMeko:
    """Wraps FakeMekoClient with a fixed per-search delay + call log."""

    def __init__(self, inner, delay_s: float = 0.30):
        self.inner = inner
        self.delay_s = delay_s
        self.calls: list[dict] = []

    def context_search(self, query, limit=5, conversation_id="",
                       agent_id=None, **kw):
        time.sleep(self.delay_s)
        self.calls.append({"query": query, "limit": limit,
                           "agent_id": agent_id})
        return self.inner.context_search(
            query, limit=limit, conversation_id=conversation_id,
            agent_id=agent_id, **kw)

    def __getattr__(self, name):
        return getattr(self.inner, name)


def _run_one(prefetch: bool, search_limit: int = 5):
    kb = build_kb()
    llm = build_llm("stub")
    meko = SlowFakeMeko(build_meko("LEAN", "fake", kb))
    ticket = load_tickets("data/tickets.jsonl")[0]
    mock = MockOrderLoop()
    mock.reset_for_ticket(ticket)
    ctx = AgentContext(condition="LEAN", meko=meko, kb=kb, mock=mock,
                       llm=llm, agent_id="orderloop-triage",
                       conversation_id="test-prefetch",
                       prefetch_verifier=prefetch,
                       search_limit=search_limit)
    started = time.monotonic()
    result = run_pipeline(sanitize_ticket(ticket), ctx, full_ticket=ticket)
    return result, meko, time.monotonic() - started


def test_prefetch_same_searches_less_wallclock():
    seq_result, seq_meko, seq_t = _run_one(prefetch=False)
    pre_result, pre_meko, pre_t = _run_one(prefetch=True)

    # Same three searches, same queries, same limits.
    assert len(seq_meko.calls) == 3
    assert len(pre_meko.calls) == 3
    assert sorted(c["query"] for c in seq_meko.calls) == \
        sorted(c["query"] for c in pre_meko.calls)
    assert all(c["limit"] == 5 for c in pre_meko.calls)

    # Same outcome surface.
    assert pre_result.meko_searches == seq_result.meko_searches == 3
    assert pre_result.verified == seq_result.verified

    # The verifier round-trip (0.30 s) overlaps triage+specialist, so
    # the prefetched ticket must finish measurably sooner.
    assert pre_t < seq_t - 0.15


def test_search_limit_passes_through():
    _, meko, _ = _run_one(prefetch=True, search_limit=2)
    assert len(meko.calls) == 3
    assert all(c["limit"] == 2 for c in meko.calls)
