# Architecture — OrderLoop Lean Memory (Challenge 8)

## What it is

A three-agent support pipeline (Triage → Specialist → Verifier) over a
mock OrderLoop world, built to answer one question: does shared memory
*save* tokens? The only variable between conditions is how context is
shared:

- **BASE** — no Meko. Every agent receives the FULL knowledge base (all
  12 articles) plus the FULL conversation history so far. This is the
  naive way most multi-agent systems hand off context today.
- **LEAN** — each agent retrieves only what is relevant for its own
  step: exactly one Meko `context_search` per agent per ticket (3 per
  ticket), before that agent acts. Prompts carry top-k snippets, not
  the whole KB.

Same 36 tickets, same model (`gemini-3.5-flash-lite`, temperature 0),
same prompts per role, same deterministic control flow. Tokens are
exact counts from the LLM API usage fields.

## Pipeline

```
ticket ──► Triage ──► Specialist ──► Verifier ──► reply + verified fix
              │            │             │
              │ 1 context_search per agent (LEAN only, before its step)
              ▼            ▼             ▼
          Meko datapack: memory (HITL-approved fixes) + KB (12 articles)
```

- **Triage** classifies the ticket and searches memory first; on a
  repeat it can reuse a fix another agent wrote.
- **Specialist** diagnoses and executes fix ops against the mock
  world (`app/mock_orderloop.py`).
- **Verifier** checks the world state (secret updated, test event
  200, …) — `verified` is a state check, not the LLM's opinion.

The LLM only plans; plain code executes ops, enforces the protocol
(one search per agent, ground truth never readable), and scores.

## Memory lifecycle

1. A fix that passes verification is proposed to the HITL queue
   (`app/hitl.py`, JSON-backed with an audit log).
2. A human approves or rejects it. Agents never approve their own
   fixes.
3. Approved fixes are written with `memory_add` (metadata: ticket,
   cluster, memory key, agent, approver) and become retrievable by
   every agent via `context_search` — cross-agent reuse needs no
   `memory_promote` step (verified in the Theme 2 spike).
4. Look-alike tickets must **abstain**: retrieval hits are re-ranked
   so agent-stored fixes outrank auto-extracted facts
   (`prefer_fix_memories`), and the agent must match the root cause
   before reusing.

## Why LEAN is cheaper *and* better here

BASE pays the full-KB cost on every ticket (21,609 tokens/task,
scale-independent) and the stuffed context dilutes the relevant
article — quality 67.32, verified rate 0.102. LEAN pays retrieval
latency instead (39.5 vs 17.6 s/ticket) but each agent reasons over a
short, relevant context: 7,714 tokens/task (2.8× fewer), quality
74.49 (+7.17, p=0.0073), verified rate 0.324. The 12-ticket scale
probe shows the saving grows with scale (2.49× at 12 tickets → 2.80×
at 36) because memory fills while BASE's per-ticket cost never drops.

## Components

| File | Role |
|---|---|
| `app/agents.py` | Triage + Specialist + Verifier, deterministic loop |
| `app/harness.py` | A/B replay, protocol enforcement, HITL proposals, scoring |
| `app/meko_client.py` | Meko MCP client + FakeMeko/NullMeko test doubles |
| `app/mock_orderloop.py` | in-process OrderLoop world + verification checks |
| `app/hitl.py` | human approval queue + audit log |
| `app/server.py` | FastAPI demo dashboard (stub + FakeMeko, $0) |
| `scripts/build_static_site.py` | builds the static results demo |
| `scripts/results_table.py`, `scripts/significance.py` | aggregation + statistics from run JSONLs |

## Demo surfaces

- Static results demo (always on): https://rambbani-orderloop-lean-memory.static.hf.space/
- Local dashboard: `python -m app.server` (stub LLM + FakeMeko, no
  credentials).
- Render blueprint (`render.yaml`) for the interactive dashboard.
