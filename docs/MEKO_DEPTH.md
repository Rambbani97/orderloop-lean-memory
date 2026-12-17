# Decision traces & Meko depth evidence — OrderLoop Lean Memory (Challenge 8)

Judging criteria name four Meko depths beyond basic retrieval:
learning, artifacts, decision tracing, and blending structured
(Postgres-style) data into context. This page collects the evidence
for each, from the official runs and from Meko itself. Added during
the Dec 2026 polish; all numbers are from the official run records
in `results/` — no new experiment was run for this page.

## Decision tracing

- Every LEAN memory write passed the same gate: Verifier state-check → HITL proposal → human approval → `memory_add`. The queue and audit log are in `app/hitl.py`; per-ticket decisions (`m7_retrieval`, `used_memory`, `hitl_status`) are in `results/run-LEAN*.jsonl`.
- Repeat hit rate varies by run (1.000 / 0.562 / 0.938) with approval timing — the trace shows memory availability, not model variance, drives the difference.
- Scale probe decisions: 11/12 LEAN tickets passed with repeat hit rate 1.0 once memory was warm.

The decision-trace summary above is also recorded **inside Meko**:
conversation `2bc54a81ace5447c88f99f48dc6dd970`, message `397dfa44f1bbb776b07ddc588884fdef` (datapack `96b74deb-8eaf-4393-aa50-e5b93d9fcece`), so another
agent reading the datapack context can trace why memory contains
what it contains.

## Token tracking in Meko

`track_token_usage` was called for the official runs of this
submission (model `gemini-3.5-flash-lite`, total 833,077 tokens,
recorded=true) under conversation `2bc54a81ace5447c88f99f48dc6dd970` — Meko's own counters now
reflect the run spend, alongside the exact LLM API usage fields in
`results/`.

## Artifacts

A run-summary artifact is stored as a Meko memory in datapack `96b74deb-8eaf-4393-aa50-e5b93d9fcece`
(memory id `79724538-4026-47a1-ada1-710920926cfe`, metadata type=run_artifact): headline numbers,
caveats, and a pointer to the full data in this repo. Chart artifacts
are in `docs/charts/polish-*.png`.

## Learning

HITL approve/reject decisions change what memory holds, and later
tickets measurably behave differently because of it — see the
decision traces above (Fraud: approver label corrections; Theme 2:
abstention after look-alike retrieval; Lean: hit rate tracking
approval timing). Rejected proposals never enter memory.

## Blending structured data

Structured operational metadata (per-ticket cluster, memory key,
difficulty, verified fix operations) is blended into the context as
a structured document (`ticket_metadata.md`, uploaded to the Lean
datapack KB on 18 Dec 2026; KB file count 12 → 13) so retrieval
returns structured rows alongside narrative KB passages and memories.
The same structured file ships in the Lean repo at
`data/structured/ticket_metadata.md`.
