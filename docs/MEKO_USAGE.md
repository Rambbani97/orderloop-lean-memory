# Meko usage — OrderLoop Lean Memory (Challenge 8)

How this submission uses Meko (cloud.mekodata.ai) as its shared
context layer. Meko is the context engine / data layer — it is **not**
an LLM. This document describes the Lean setup specifically; it
replaces an earlier copy that still described the Theme 2 datapacks.

## Connection

- Single MCP endpoint: `https://mcp.mekodata.ai/mcp` (Streamable HTTP).
- Auth: `Authorization: Bearer <mko_tkn_…>` + a mandatory `User-Agent`
  header. The key lives only in a Secure Vault; the app never sees it.
  Calls go through the registered connector CLI (`custom.meko`) as a
  subprocess from `app/meko_client.py`. No key in env vars, files,
  arguments or logs.
- KB upload uses the MCP tool `knowledgebase_upload_document`
  (`scripts/seed_kb.py`); the Meko REST API is not used.

## Datapacks

- Official LEAN runs: one datapack per run (see
  `results/lean-datapacks.json`), so the three runs do not contaminate
  each other; each is seeded with the same 12 KB articles.
- BASE runs never touch Meko (`--meko null`).
- Demo/smoke: `FakeMekoClient` (in-memory, zero quota).

## Tools actually used

| Tool | When | Notes |
|---|---|---|
| `context_search` | 1× per agent per ticket in LEAN (3 per ticket, 324 total), before that agent's step | returns memory + KB + conversation buckets; top-k snippets go into the prompt |
| `memory_add` | after a human approves a verified fix | metadata: ticket_id, cluster, memory_key, agent, approver |
| `conversation_capture` | minimal, only when a fix is proposed to HITL | decision trace only (ticket id, diagnosis, ops, verification — no ticket body) |
| `knowledgebase_upload_document` | seeding the 12 articles per datapack | two-step MCP upload |
| `track_token_usage` | not called by the harness yet | client method exists; tokens are reported from exact LLM API usage fields instead |

`memory_search`/`knowledgebase_search` are not called by agents —
one `context_search` per agent is the whole retrieval budget, which
is what makes the token accounting exact.

## What the retrieval buys (measured)

- Repeat hit rate 0.833 pooled (LEAN1 1.000, LEAN2 0.562, LEAN3
  0.938); cross-agent reuse works without `memory_promote` — a fix
  written by the Specialist is found by Triage on a later ticket.
- Token ratio LEAN/BASE 0.357 (95% CI [0.338, 0.375]); the saving
  grows with scale (2.49× at 12 tickets → 2.80× at 36) as memory
  fills, while BASE's full-KB cost is scale-independent.
- Cost of retrieval: +22 s/ticket wall-clock (three sequential
  round-trips). Mitigation path is documented in the README
  (parallel prefetch, KB-bucket caching, smaller top-k) — headline
  numbers are unmitigated.

## Free-tier quotas (lifetime, never reset)

1,000 `context_search` · 1,000 `memory_search` · 1,000 KB search ·
10,000 `memory_add` · 1,000 conversation turns · 10 datapacks ·
100 MB storage. Lean consumption: 324 `context_search` (official) +
36 (scale probe). Across all three OrderLoop submissions the recorded
total is ≈864 of 1,000 — budget any new run against the remaining
≈136. Deleting data does not restore quota.

## Known Meko behaviours this submission depends on

1. **Cross-agent reuse without promote** (verified 26 Nov 2026).
2. **Auto-extracted fact memories** from conversation turns can
   outrank stored fixes; `prefer_fix_memories` stable-sorts fix
   memories first for both prompt and pick.
3. **Response shapes differ from schema docs** (`results` buckets,
   `conversation_id` required, refusals as `"error"` results);
   `MekoCLIClient._normalize_search` converts them.
