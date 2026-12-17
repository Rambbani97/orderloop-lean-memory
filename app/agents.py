"""OrderLoop Lean Memory — 3-agent pipeline (Challenge 8).

Three agents share context through one of two modes (the single variable
of the experiment):

- :class:`TriageAgent` (``orderloop-triage``) — first contact: classifies
  the ticket, retrieves context, plans the fix, routes.
- :class:`SpecialistAgent` (``orderloop-specialist``) — deep diagnosis,
  executes the fix against the mock, verifies it.
- :class:`VerifierAgent` (``orderloop-verifier``) — NEW vs Theme 2: checks
  the executed fix against the evidence and writes the customer-facing
  reply.

Modes (``AgentContext.condition``):

- ``"BASE"`` — baseline WITHOUT Meko: each agent receives the FULL
  knowledge-base text (all 12 articles) + the FULL conversation history
  so far (every prior agent's output verbatim), the way naive multi-agent
  systems pass context. Zero Meko calls; the harness enforces it.
- ``"LEAN"`` — WITH Meko: each agent performs ``context_search`` for its
  own step and receives only the retrieved snippets (top-k). Fixes enter
  memory only after human HITL approval (same rule as Theme 2).

Control flow is deterministic code; the LLM only produces structured JSON.
The agent never sees ground truth: :func:`sanitize_ticket` strips
``root_cause``, ``correct_fix``, ``memory_key``, ``target_cluster`` and
``wrong_fix`` before anything is shown to the agent or the LLM. The full
ticket (with ground truth) is only passed to
:meth:`MockOrderLoop.verify_fix` by the harness — never into a prompt.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field

from app.kb import LocalKB
from app.llm import LLMClient
from app.meko_client import BaseMekoClient
from app.mock_orderloop import MockOrderLoop

CONDITION_BASE = "BASE"
CONDITION_LEAN = "LEAN"

SYSTEM_PROMPT_BASE = """You are a support agent for OrderLoop, a SaaS product for order, inventory \
and fulfilment management for online sellers (plans: Starter $29, Growth $79, \
Scale $199, Enterprise custom). You answer customer tickets in English.

Rules:
- Diagnose from evidence, not guesses. Use the retrieved context and knowledge \
base excerpts given to you.
- If a retrieved memory matches this ticket's problem, reuse its fix, adapt it \
to this customer's details (names, order numbers, plan), and say which memory \
you used. Do not copy a memory blindly when the details differ.
- If a memory looks similar but the facts differ (different error code, \
different symptom detail), do NOT use it — say why and diagnose fresh.
- Execute the fix with the tools available (mock admin operations) and verify \
each step before closing the ticket.
- If you cannot solve it confidently, escalate: set needs_human=true and \
explain what you tried.
- Never invent URLs, menu paths, order numbers, or invoice numbers. Never \
suggest deleting data, changing credentials, or refunding money without \
verification.
- Tool arguments: some operations need a value only the customer can supply. \
customer_update_webhook_secret takes args.secret (the new signing secret from \
the customer's Stripe dashboard) — when the customer confirms they rotated \
the secret, pass the value they provide; in this simulated environment use \
'whsec_NEW' as the confirmed new secret. apply_proration_credit needs a \
positive args.amount. Never call an operation with a required argument \
missing or empty — it will fail.
- Answer with a single JSON object only, no other text:
{"diagnosis": "...", "steps": ["..."], "actions": [{"op": "...", "args": {...}}], \
"confidence": 0.0-1.0, "needs_human": false, "used_memory": false, \
"memory_summary": null, "final_answer": "..."}
Available mock operations (op names): get_order, get_webhook_status, \
customer_update_webhook_secret, customer_fix_webhook_url, \
webhook_send_test_event, webhook_replay_failed_events, \
webhook_set_custom_fields, get_saml_status, customer_upload_saml_metadata, \
saml_test_login, saml_assign_user, get_invoice, apply_proration_credit, \
reissue_invoice, refund_charge, get_billing_record, get_device_status, \
customer_toggle_ios_permission, customer_relogin_app, send_test_push, \
get_sync_status, cancel_sync_job, enable_incremental_sync, run_manual_sync, \
set_sync_direction, get_inventory, run_report, schedule_report, \
activate_schedule, send_report_now, regenerate_report, set_currency_rounding, \
validate_csv, customer_convert_csv_utf8, import_products, request_2fa_reset, \
verify_identity, reset_2fa, reenroll_2fa, get_api_usage, increase_rate_limit, \
switch_to_webhooks, erase_customer_data, merge_accounts, set_scanner_mode, \
grant_permissions, pair_scanner_in_app, get_known_issue, \
apply_mobile_workaround, notify_release."""

SYSTEM_PROMPT_MEMORY_SENTENCE = (
    "You have access to shared memory via context_search; search before solving."
)

SYSTEM_PROMPT_VERIFIER = """You are the verifier for OrderLoop, a SaaS product for order, inventory \
and fulfilment management for online sellers. A specialist has already \
executed a fix for a customer ticket. Your job is to check the fix \
against the evidence and write the customer-facing reply.

Rules:
- Judge the fix from the executed operations and the mock verification \
result given to you, not from how confident the specialist sounds.
- If the verification says the ticket is resolved and the executed \
operations match the diagnosis, confirm it.
- If the verification says NOT resolved, or an operation failed, say \
needs_rework and list the concrete issues.
- Write the final answer as a customer-facing reply: confirm what was \
done and verified, or explain the next step honestly. Never invent \
URLs, menu paths, order numbers, or invoice numbers.
- Answer with a single JSON object only, no other text:
{"verification": "confirmed" | "needs_rework", "issues": ["..."], \
"final_answer": "..."}"""


def sanitize_ticket(ticket: dict) -> dict:
    """Return the agent-visible view of a ticket (no ground truth)."""
    return {
        "id": ticket["id"],
        "persona": ticket["persona"],
        "channel": ticket["channel"],
        "subject": ticket["subject"],
        "body": ticket["body"],
        "date": ticket.get("date", ""),
    }


def parse_llm_json(text: str) -> dict | None:
    """Extract the first JSON object from LLM output; None on failure."""
    if not text:
        return None
    start = text.find("{")
    if start < 0:
        return None
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(text[start:i + 1])
                except json.JSONDecodeError:
                    return None
    return None


@dataclass
class AgentContext:
    condition: str  # "BASE" | "LEAN"
    meko: BaseMekoClient
    kb: LocalKB
    mock: MockOrderLoop
    llm: LLMClient
    agent_id: str
    conversation_id: str = ""
    trace: list = field(default_factory=list)
    # Full-history handoff (BASE mode): every prior agent's raw output.
    history: list = field(default_factory=list)
    # Short handoff summaries (LEAN mode): one line per prior agent.
    handoff: dict = field(default_factory=dict)
    # Latency mitigations (default OFF — official runs unchanged):
    # prefetch_verifier issues the verifier's context_search in a thread
    # at pipeline start. The verifier query is static (subject + body +
    # "Verify the executed fix.") and no memory write happens inside a
    # ticket, so the prefetched result is identical to the sequential
    # one; the round-trip overlaps the triage/specialist LLM calls.
    prefetch_verifier: bool = False
    search_limit: int = 5
    _prefetch_futures: dict = field(default_factory=dict)

    def log(self, event: str, detail: dict | None = None) -> None:
        self.trace.append({"event": event, **(detail or {})})


@dataclass
class AgentResult:
    """Pipeline-level result for one ticket (all three agents ran)."""
    agent: str  # "pipeline"
    diagnosis: str  # specialist's diagnosis (drives the quality scorer)
    steps: list  # specialist's steps
    actions: list  # specialist's executed actions [{op, args, ok, message}]
    used_memory: bool
    memory_id: str | None
    memory_cluster: str | None
    confidence: float
    escalated: bool
    escalation_reason: str
    verified: bool
    verify_checks: dict
    final_answer: str  # verifier's customer-facing reply
    input_tokens: int
    output_tokens: int
    tool_calls: dict
    trace: list
    llm_calls: int
    memory_key: str | None = None
    parse_failed: bool = False
    # Challenge 8 extras
    agent_tokens: dict = field(default_factory=dict)  # per agent {in, out}
    context_chars: dict = field(default_factory=dict)  # per agent context size
    meko_searches: int = 0
    verifier_verdict: str = ""  # confirmed | needs_rework
    verifier_issues: list = field(default_factory=list)
    triage_diagnosis: str = ""


def _is_fix_memory(hit: dict) -> bool:
    """True when a memory hit is an agent-stored fix, not an auto-extracted fact.

    Fix memories carry metadata.source == "agent" (and a memory_key);
    auto-extracted facts carry empty metadata. A fix and a fact can match
    the same ticket, and the fact can rank higher — in the Theme 2 spike
    (26 Nov 2026) a fact outranked the T-001 fix on T-003 and the agent
    reused the fact instead of the fix.
    """
    meta = hit.get("metadata") or {}
    return meta.get("source") == "agent" or bool(meta.get("memory_key"))


def prefer_fix_memories(hits: list) -> list:
    """Stable-sort memory hits: agent-stored fixes first, facts after.

    The relative order inside each group is preserved, so the server's
    ranking still decides among fixes and among facts. Classification is
    untouched — only which hit the agent is shown first (and picks) changes.
    """
    return sorted(hits, key=lambda h: 0 if _is_fix_memory(h) else 1)


def _format_search_results(search: dict) -> str:
    """Render context_search buckets as prompt text for the LLM."""
    buckets = search.get("buckets", {}) if isinstance(search, dict) else {}
    lines = [f"match_quality: {search.get('match_quality', 'unknown')}",
             f"agent_hint: {search.get('agent_hint', '')}"]
    for hit in buckets.get("memory", []) or []:
        meta = hit.get("metadata", {}) or {}
        cluster = meta.get("cluster", "?")
        lines.append(f"MEMORY HIT (cluster {cluster}, id {hit.get('memory_id')}): {hit.get('text', '')}")
    for hit in buckets.get("knowledge_base", []) or []:
        lines.append(f"KB ARTICLE [{hit.get('title', '')}]: {hit.get('excerpt', '')}")
    for hit in buckets.get("conversation", []) or []:
        lines.append(f"PAST CONVERSATION: {hit.get('excerpt', '')}")
    if len(lines) <= 2:
        lines.append("(no relevant memory, knowledge base article, or past conversation found)")
    return "\n".join(lines)


def _execute_actions(actions: list, ctx: AgentContext) -> tuple[list, dict]:
    """Run the LLM plan's mock ops. Returns (executed actions, tool counts)."""
    executed = []
    tool_calls: dict[str, int] = {}
    for action in actions or []:
        op = action.get("op")
        args = action.get("args") or {}
        if not isinstance(op, str):
            continue
        res = ctx.mock.execute(op, args)
        tool_calls[op] = tool_calls.get(op, 0) + 1
        ctx.log("mock_op", {"op": op, "ok": res.get("ok")})
        executed.append({"op": op, "args": args, "ok": bool(res.get("ok")),
                         "message": res.get("message", "")})
    return executed, tool_calls


def _fallback_plan(raw_text: str) -> dict:
    return {"diagnosis": "Could not parse a plan; escalating.",
            "steps": [], "actions": [], "confidence": 0.2,
            "needs_human": True, "used_memory": False,
            "memory_summary": None, "final_answer": raw_text[:500]}


def _fallback_verdict(raw_text: str) -> dict:
    return {"verification": "needs_rework",
            "issues": ["Could not parse the verifier output; rework required."],
            "final_answer": raw_text[:500]}


def assemble_context(agent_name: str, agent_id: str, view: dict,
                     ctx: AgentContext, query_extra: str = "") -> tuple[str, dict, dict | None]:
    """Build the shared context for one agent step.

    Returns ``(context_text, stats, memory_hit)`` where ``stats`` holds the
    context size and (LEAN) the search outcome, and ``memory_hit`` is the
    first fix-memory hit (or None).

    BASE: the FULL KB text (all 12 articles) + the FULL history so far
    (every prior agent's raw output verbatim). No Meko call.
    LEAN: one ``context_search`` for this agent's step; only the retrieved
    snippets, plus the short handoff summaries of prior agents.
    """
    if ctx.condition == CONDITION_BASE:
        parts = [f"FULL KNOWLEDGE BASE ({len(ctx.kb.docs)} articles):",
                 ctx.kb.full_text()]
        if ctx.history:
            parts.append("FULL CONVERSATION HISTORY SO FAR:")
            for h in ctx.history:
                parts.append(f"--- {h['agent']} output ---\n{h['text']}")
        text = "\n".join(parts)
        ctx.log("full_context", {"agent": agent_name,
                                 "kb_chars": len(ctx.kb.full_text()),
                                 "history_entries": len(ctx.history)})
        return text, {"context_chars": len(text), "mode": "BASE"}, None

    # LEAN: retrieve only what is relevant for this step.
    query = f"{view['subject']}\n{view['body']}"
    if query_extra:
        query += f"\n{query_extra}"
    future = ctx._prefetch_futures.pop(agent_name, None)
    if future is not None:
        search = future.result()
        ctx.log("context_search", {"agent": agent_name,
                                   "match_quality": search.get("match_quality"),
                                   "prefetched": True})
    else:
        search = ctx.meko.context_search(query, limit=ctx.search_limit,
                                         conversation_id=ctx.conversation_id,
                                         agent_id=agent_id)
        ctx.log("context_search", {"agent": agent_name,
                                   "match_quality": search.get("match_quality")})
    mem_hits = (search.get("buckets") or {}).get("memory", []) or []
    mem_hits = prefer_fix_memories(mem_hits)
    if isinstance(search.get("buckets"), dict):
        search["buckets"]["memory"] = mem_hits
    memory_hit = mem_hits[0] if mem_hits else None
    lines = []
    if ctx.handoff:
        lines.append("HANDOFF FROM PRIOR AGENTS (short summaries):")
        for name, summary in ctx.handoff.items():
            lines.append(f"- {name}: {summary}")
    lines.append(_format_search_results(search))
    text = "\n".join(lines)
    return text, {"context_chars": len(text), "mode": "LEAN",
                  "memory_hits": len(mem_hits)}, memory_hit


def _ticket_header(view: dict) -> str:
    return (f"Ticket {view['id']} ({view['channel']}) from "
            f"{view['persona']['name']}, {view['persona']['role']} at "
            f"{view['persona']['company']} (plan {view['persona']['plan']}):\n"
            f"Subject: {view['subject']}\nBody:\n{view['body']}\n\n"
            f"Retrieved context:\n")


class TriageAgent:
    """First contact: retrieve context, classify, plan. No mock execution."""

    def __init__(self, llm: LLMClient, agent_id: str = "orderloop-triage"):
        self.llm = llm
        self.agent_id = agent_id

    def handle(self, view: dict, ctx: AgentContext) -> dict:
        ctx.log("ticket_received", {"ticket_id": view["id"], "agent": "triage"})
        context_text, stats, memory_hit = assemble_context(
            "triage", self.agent_id, view, ctx)
        system = SYSTEM_PROMPT_BASE
        if ctx.condition == CONDITION_LEAN:
            system += "\n" + SYSTEM_PROMPT_MEMORY_SENTENCE
        user = (_ticket_header(view) + context_text + "\n\n"
                "Classify this ticket, diagnose it, and plan the fix. "
                "Do not execute any operations — the specialist will do that. "
                "Return the JSON plan.")
        result = self.llm.generate(system, user, temperature=0.0)
        ctx.log("llm_call", {"agent": "triage",
                             "input_tokens": result.input_tokens,
                             "output_tokens": result.output_tokens})
        plan = parse_llm_json(result.text)
        parse_failed = plan is None
        if parse_failed:
            plan = _fallback_plan(result.text)
        ctx.history.append({"agent": "triage", "text": result.text})
        ctx.handoff["triage"] = str(plan.get("diagnosis", ""))[:300]
        return {"plan": plan, "result": result, "stats": stats,
                "memory_hit": memory_hit, "parse_failed": parse_failed}


class SpecialistAgent:
    """Deep diagnosis: takes the triage plan, solves, executes, verifies."""

    def __init__(self, llm: LLMClient, agent_id: str = "orderloop-specialist"):
        self.llm = llm
        self.agent_id = agent_id

    def handle(self, view: dict, ctx: AgentContext, full_ticket: dict,
               triage_plan: dict) -> dict:
        ctx.log("specialist_received", {"ticket_id": view["id"]})
        context_text, stats, memory_hit = assemble_context(
            "specialist", self.agent_id, view, ctx,
            query_extra=f"Triage diagnosis: {triage_plan.get('diagnosis', '')}")
        system = SYSTEM_PROMPT_BASE
        if ctx.condition == CONDITION_LEAN:
            system += "\n" + SYSTEM_PROMPT_MEMORY_SENTENCE
        user = (f"You are the specialist. Triage handed this ticket to you.\n"
                f"Triage diagnosis: {triage_plan.get('diagnosis', '')}\n"
                + _ticket_header(view) + context_text + "\n\n"
                "Diagnose carefully, execute the fix with the mock operations, "
                "and verify. Return the JSON plan.")
        result = self.llm.generate(system, user, temperature=0.0)
        ctx.log("llm_call", {"agent": "specialist",
                             "input_tokens": result.input_tokens,
                             "output_tokens": result.output_tokens})
        plan = parse_llm_json(result.text)
        parse_failed = plan is None
        if parse_failed:
            plan = _fallback_plan(result.text)
        actions, tool_calls = _execute_actions(plan.get("actions") or [], ctx)
        verify = ctx.mock.verify_fix(full_ticket)
        ctx.log("verified", {"resolved": verify["resolved"], "checks": verify["checks"]})
        ctx.history.append({"agent": "specialist", "text": result.text})
        steps = list(plan.get("steps") or [])
        ctx.handoff["specialist"] = (
            f"{plan.get('diagnosis', '')} | ops: "
            f"{', '.join(a['op'] for a in actions) or 'no ops'} | "
            f"verified: {verify['resolved']}")[:400]
        return {"plan": plan, "result": result, "stats": stats,
                "memory_hit": memory_hit, "parse_failed": parse_failed,
                "actions": actions, "tool_calls": tool_calls, "verify": verify}


class VerifierAgent:
    """Checks the executed fix against the evidence; writes the reply."""

    def __init__(self, llm: LLMClient, agent_id: str = "orderloop-verifier"):
        self.llm = llm
        self.agent_id = agent_id

    def handle(self, view: dict, ctx: AgentContext, full_ticket: dict,
               specialist: dict) -> dict:
        ctx.log("verifier_received", {"ticket_id": view["id"]})
        verify = specialist["verify"]
        actions = specialist["actions"]
        context_text, stats, memory_hit = assemble_context(
            "verifier", self.agent_id, view, ctx,
            query_extra="Verify the executed fix.")
        ops_lines = "\n".join(
            f"- {a['op']}: {'ok' if a.get('ok') else 'FAILED'}"
            for a in actions) or "(no operations executed)"
        checks = ", ".join(f"{k}={v}" for k, v in (verify.get("checks") or {}).items())
        user = (_ticket_header(view) + context_text + "\n\n"
                f"Specialist diagnosis: {specialist['plan'].get('diagnosis', '')}\n"
                f"Executed operations:\n{ops_lines}\n"
                f"Mock verification: resolved={verify.get('resolved')}, "
                f"checks: {checks or 'none'}\n\n"
                "Check the fix against this evidence and write the "
                "customer-facing reply. Return the JSON verdict.")
        result = self.llm.generate(SYSTEM_PROMPT_VERIFIER, user, temperature=0.0)
        ctx.log("llm_call", {"agent": "verifier",
                             "input_tokens": result.input_tokens,
                             "output_tokens": result.output_tokens})
        plan = parse_llm_json(result.text)
        parse_failed = plan is None
        if parse_failed:
            plan = _fallback_verdict(result.text)
        verdict = str(plan.get("verification", "")).lower()
        if verdict not in ("confirmed", "needs_rework"):
            # No usable verdict from the model: fall back to the mock check.
            verdict = "confirmed" if verify.get("resolved") else "needs_rework"
        ctx.history.append({"agent": "verifier", "text": result.text})
        return {"plan": plan, "result": result, "stats": stats,
                "memory_hit": memory_hit, "parse_failed": parse_failed,
                "verdict": verdict,
                "issues": list(plan.get("issues") or []),
                "final_answer": str(plan.get("final_answer", ""))}


def run_pipeline(view: dict, ctx: AgentContext, full_ticket: dict,
                 pace_s: float = 0.0) -> AgentResult:
    """Run Triage -> Specialist -> Verifier for one ticket.

    Returns the pipeline-level result (specialist's fix + verifier's reply).
    Every agent retrieves its own context first (LEAN) or receives the full
    KB + full history (BASE). Token counts are summed across the three
    agents — the primary measurement of the experiment.

    ``pace_s``: seconds to wait between agent LLM calls (official runs
    only). The three calls per ticket are ~7K input tokens each; without
    pacing the burst trips the free tier's per-minute token limit (429 on
    BASE1/T-007). The stub tests run with pace 0.
    """
    import time as _time

    triage = TriageAgent(ctx.llm)
    specialist = SpecialistAgent(ctx.llm)
    verifier = VerifierAgent(ctx.llm)

    if ctx.condition == CONDITION_LEAN and ctx.prefetch_verifier:
        # The verifier query is fully known at ticket start and memory
        # state cannot change inside a ticket (HITL writes happen
        # between tickets), so issue its search now, in parallel with
        # the triage/specialist LLM calls. assemble_context consumes
        # the future; the search itself is identical to the sequential
        # one (same query, limit, conversation, agent id).
        from concurrent.futures import ThreadPoolExecutor
        vquery = f"{view['subject']}\n{view['body']}\nVerify the executed fix."
        pool = ThreadPoolExecutor(max_workers=1)
        ctx._prefetch_futures["verifier"] = pool.submit(
            ctx.meko.context_search, vquery, limit=ctx.search_limit,
            conversation_id=ctx.conversation_id,
            agent_id=verifier.agent_id)
        pool.shutdown(wait=False)

    t = triage.handle(view, ctx)
    if pace_s:
        _time.sleep(pace_s)
    s = specialist.handle(view, ctx, full_ticket, t["plan"])
    if pace_s:
        _time.sleep(pace_s)
    v = verifier.handle(view, ctx, full_ticket, s)

    # Memory hit: first fix hit found across the pipeline (triage first).
    memory_hit = t["memory_hit"] or s["memory_hit"] or v["memory_hit"]
    used_memory = False
    for step in (t, s):
        if step["memory_hit"] is not None and bool(step["plan"].get("used_memory")):
            used_memory = True
    # The verifier does not solve, so its used_memory flag is ignored.

    tool_calls: dict[str, int] = {}
    for step in (t, s, v):
        for k, val in step.get("tool_calls", {}).items():
            tool_calls[k] = tool_calls.get(k, 0) + val
    tool_calls["context_search"] = sum(
        1 for e in ctx.trace if e.get("event") == "context_search")
    if ctx.condition == CONDITION_BASE:
        tool_calls.pop("context_search", None)

    agent_tokens = {
        "triage": {"input": t["result"].input_tokens,
                   "output": t["result"].output_tokens},
        "specialist": {"input": s["result"].input_tokens,
                       "output": s["result"].output_tokens},
        "verifier": {"input": v["result"].input_tokens,
                     "output": v["result"].output_tokens},
    }
    context_chars = {
        "triage": t["stats"]["context_chars"],
        "specialist": s["stats"]["context_chars"],
        "verifier": v["stats"]["context_chars"],
    }
    total_in = sum(a["input"] for a in agent_tokens.values())
    total_out = sum(a["output"] for a in agent_tokens.values())
    parse_failed = t["parse_failed"] or s["parse_failed"] or v["parse_failed"]

    needs_human = bool(s["plan"].get("needs_human")) or \
        float(s["plan"].get("confidence", 0) or 0) < 0.4
    escalated = needs_human or v["verdict"] == "needs_rework"
    escalation_reason = ""
    if v["verdict"] == "needs_rework":
        escalation_reason = "verifier: needs rework"
    elif needs_human:
        escalation_reason = "specialist could not solve confidently"

    return AgentResult(
        agent="pipeline",
        diagnosis=str(s["plan"].get("diagnosis", "")),
        steps=list(s["plan"].get("steps") or []),
        actions=s["actions"],
        used_memory=used_memory,
        memory_id=(memory_hit or {}).get("memory_id") if memory_hit else None,
        memory_cluster=((memory_hit or {}).get("metadata") or {}).get("cluster"),
        memory_key=((memory_hit or {}).get("metadata") or {}).get("memory_key"),
        confidence=float(s["plan"].get("confidence", 0) or 0),
        escalated=escalated, escalation_reason=escalation_reason,
        verified=bool(s["verify"]["resolved"]), verify_checks=s["verify"]["checks"],
        final_answer=v["final_answer"],
        input_tokens=total_in, output_tokens=total_out,
        tool_calls=tool_calls, trace=list(ctx.trace), llm_calls=3,
        parse_failed=parse_failed,
        agent_tokens=agent_tokens, context_chars=context_chars,
        meko_searches=tool_calls.get("context_search", 0),
        verifier_verdict=v["verdict"], verifier_issues=v["issues"],
        triage_diagnosis=str(t["plan"].get("diagnosis", "")),
    )
