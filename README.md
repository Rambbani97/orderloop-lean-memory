# OrderLoop Lean Memory

**ContextCon hackathon — Challenge 8: Do More with Fewer Tokens.**

A three-agent support pipeline (Triage + Specialist + Verifier) that
measures whether shared memory *saves* tokens. The experiment compares a
baseline WITHOUT Meko — each agent receives the FULL knowledge base (all
12 articles) + the FULL conversation history so far — against LEAN with
Meko, where each agent retrieves only what is relevant for its own step
(`context_search`, top-k snippets). Same tickets, same model
(gemini-3.5-flash-lite), same prompts per role; the only variable is how
context is shared.

The honest sequel to Theme 2: there we measured that shared memory COST
+41% tokens per passing ticket. Challenge 8 asks whether memory can be
made to SAVE tokens — Meko claims "up to 15x fewer tokens". We measure
it ourselves, with exact token counts from the LLM API usage fields.

## The idea in one paragraph

A customer reports a Stripe webhook 400. Triage searches shared memory,
finds nothing, escalates; the Specialist diagnoses a rotated webhook secret,
fixes it, and a human approves the fix into memory. A week later a different
customer hits the same 400 — Triage searches memory, finds the fix the
*Specialist* wrote, reuses it in one step. A third ticket *looks* the same
but is a wrong webhook URL, not a secret — the agent must notice the
difference and abstain. That is the whole demo: reuse where it helps,
abstention where it would hurt.

## Live demo

**Demo video:** [docs/videos/demo.mp4](docs/videos/demo.mp4) — 4-minute narrated walkthrough (problem, setup, results, honest costs).

Live static demo (results, charts, methodology): https://rambbani-orderloop-lean-memory.static.hf.space/ — hosted as a free Hugging Face Static Space from `hf-static/` in this repo. GitHub Pages mirror: https://rambbani97.github.io/orderloop-lean-memory/demo.html. Meko depth evidence (decision traces, token tracking, artifacts): [docs/MEKO_DEPTH.md](docs/MEKO_DEPTH.md).

The demo runs with the stub LLM + FakeMeko (no credentials, $0), so anyone
can open it, run a ticket in condition BASE or LEAN, and approve a fix into
memory from the dashboard.

## Quick start (no keys needed)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Smoke test — stub LLM + FakeMeko (in-memory), no credentials, no cost
python scripts/run_experiment.py --condition BASE --run 1 --llm stub --meko null --limit 6
python scripts/run_experiment.py --condition LEAN --run 1 --llm stub --meko fake --hitl-mode auto --limit 6

# Demo dashboard (same test doubles)
python -m app.server   # http://127.0.0.1:8000
```

## Official runs (needs keys)

```bash
cp .env.example .env   # fill MEKO_DATAPACK_ID (no keys — see below)
python scripts/seed_kb.py --dry-run
python scripts/seed_kb.py
# 3 runs per condition, Gemini free tier, Meko Cloud, manual HITL (LEAN only)
python scripts/run_experiment.py --condition BASE --run 1 --llm gemini --meko null
python scripts/run_experiment.py --condition LEAN --run 1 --llm gemini --meko real
# ... repeat --run 2 and --run 3 for each condition
python scripts/results_table.py --results-dir results --probe-dir results/probe
```

> `--hitl-mode auto` approves fixes immediately. It is **test-only** — it
> violates the human-in-the-loop rule. Official LEAN runs always use
> `manual`: fixes wait in the queue and a human approves them in the
> dashboard. BASE runs never touch Meko and need no HITL.

## Results

Official results are written to `results/` (per-run `.jsonl` + summaries)
and aggregated by `scripts/results_table.py` into the Challenge 8 table
(total tokens, tokens/task, tokens/passing ticket, latency, cost, quality,
repeat hit rate, verified rate) plus the BASE/LEAN reduction factor and the
12-ticket scale probe.

Hypotheses (stated before running):
- **H1:** LEAN uses ≥30% fewer tokens per passing ticket than BASE.
- **H2:** LEAN quality is not worse than BASE (mean within 5 points;
  repeat quality equal or better).
- **H3:** the token reduction factor grows with scale (36-ticket factor >
  12-ticket factor).

Smoke-test preview (stub LLM, chars/4 token estimate — NOT official):
36 tickets, BASE 716,738 tokens vs LEAN 252,873 tokens, **2.86x**
reduction, quality-auto identical (94.35 vs 94.35), 0 protocol
violations. Real Gemini numbers will differ; the mechanism is proven.

## Official results (Gemini `gemini-3.5-flash-lite`, Meko FREE tier, 26–27 Nov 2026)

3 runs × 36 tickets per condition = 108 tickets per condition. Same
tickets, same model, same prompts per role; the only variable is how
context is shared. Tokens are exact counts from the LLM API usage fields
(input + output), never estimated. Cost $0 on free tiers. 0 protocol
violations in all 6 runs.

### BASE (no Meko — full KB + full history handoff)

| run | quality mean | passed | verified rate | tokens/task | sec/ticket | violations |
|---|---|---|---|---|---|---|
| BASE1 | 67.61 | 15/36 | 0.083 | 21,543.9 | 19.95 | 0 |
| BASE2 | 68.12 | 14/36 | 0.167 | 21,700.7 | 16.00 | 0 |
| BASE3 | 66.23 | 15/36 | 0.056 | 21,583.3 | 16.78 | 0 |
| **Aggregate** | **67.32** | **44/108** | **0.102** | **21,609.3** | **17.58** | **0** |

Total tokens 2,333,805 · cost $0 · Meko searches 0 (BASE never touches Meko).
Scale probe (12 tickets × 1 run): 21,671.5 tokens/task, quality 67.24,
pass 3/12 — per-ticket cost is scale-independent for BASE, as expected
(full KB every ticket). Context: quality/verified are below Theme 2's A
runs (quality ~74–78, verified 0.19–0.28) — the 3-agent full-KB pipeline
under-executes fixes (check ops instead of fix ops; occasional wrong arg
names). That is the honest baseline as specified: the naive way costs
more AND solves worse.

### LEAN (Meko — retrieve only what's relevant)

| run | quality mean | passed | verified rate | repeat hit rate | tokens/task | sec/ticket | violations |
|---|---|---|---|---|---|---|---|
| LEAN1 | 73.15 | 23/36 | 0.222 | 1.000 | 8,049.1 | 33.82 | 0 |
| LEAN2 | 75.84 | 21/36 | 0.417 | 0.562 | 7,331.6 | 53.10 | 0 |
| LEAN3 | 74.47 | 21/36 | 0.333 | 0.938 | 7,760.3 | 31.57 | 0 |
| **Aggregate** | **74.49** | **65/108** | **0.324** | **0.833** | **7,713.7** | **39.50** | **0** |

Total tokens 833,077 · cost $0 · Meko searches 324 (3 agents × 1
`context_search` per ticket).

### Headline: BASE vs LEAN (3 × 36 each)

![Challenge 8 results](docs/charts/polish-lean-results.png)

![Challenge 8 architecture](docs/charts/polish-lean-arch.png)

| metric | BASE | LEAN | delta |
|---|---|---|---|
| tokens/task | 21,609.3 | 7,713.7 | **2.8× fewer (63.7% less)** |
| quality mean | 67.32 | 74.49 | **+7.17** |
| pass rate (≥70) | 0.407 (44/108) | 0.602 (65/108) | +0.195 |
| verified rate | 0.102 | 0.324 | +0.222 |
| repeat hit rate | — | 0.833 | — |
| cost | $0 | $0 | $0 |

Hypotheses (stated before running): **H1 ✅** — ≥30% fewer tokens per
passing ticket (measured 63.7% fewer). **H2 ✅** — quality not worse
(LEAN is +7.17 better). **H3 ✅** — reduction factor grows with scale
(see probe below).

### Scale probe (H3): 12 tickets × 1 run per condition

| metric | BASE probe | LEAN probe |
|---|---|---|
| tokens/task | 21,671.5 | 8,712.0 |
| quality mean | 67.24 | 78.38 |
| passed | 3/12 | 11/12 |
| repeat hit rate | — | 1.0 |
| verified rate | 0.083 | 0.167 |

Reduction factor 2.49× at 12 tickets vs 2.80× at 36 tickets
(tokens/task) — the saving grows with scale, as hypothesised. BASE
per-ticket cost is scale-independent (full KB every ticket); LEAN gets
cheaper per ticket as memory fills.

### Blind human rating (72 items, seed 20261128)

A human rater scored 72 sampled replies blind (36 BASE + 36 LEAN,
shuffled, condition hidden): human mean BASE 66.81 vs LEAN 75.28
(gap **+8.47**); human pass rate BASE 75.0% vs LEAN 94.4%. The human gap
(+8.47) matches the automatic-rubric gap on the same sample (+8.07), so
the quality advantage is not a rubric artefact.

### Statistical significance

Unit of analysis is the **ticket (n = 36)**, not the run observation:
the same 36 tickets were solved in 3 runs per condition, so per-ticket
means across the 3 runs are the units. Tests are two-sided; full numbers
in `results/significance.json` (`scripts/significance.py` reproduces them).

| test | result |
|---|---|
| Quality (auto rubric), LEAN − BASE per ticket | **+7.17, 95% CI [2.46, 12.11], paired t = 2.85, p = 0.0073** — LEAN better on 22/36 tickets, BASE better on 12, tied 2 |
| Tokens/task, LEAN − BASE per ticket | **−13,896, 95% CI [−14,298, −13,519], paired t = −69.57, p < 0.0001** — LEAN cheaper on 36/36 tickets; ratio LEAN/BASE 0.357, 95% CI [0.338, 0.375] |
| Blind human rating, LEAN − BASE | **+8.47, 95% CI [3.89, 13.06], Welch t = 3.47, p = 0.0009** (two independent groups, n = 36 each) |

Normality of the paired differences is acceptable (Shapiro–Wilk:
quality W = 0.966, p = 0.33; tokens W = 0.951, p = 0.11), and the
bootstrap CIs (10,000 resamples) agree with the t-tests. Caveats:
run-to-run variation within a ticket is averaged out, not modelled;
quality is an auto-rubric score, so the blind human rating is the
independent check; human scores are coarse (41/72 exactly 70), but both
conditions were rated the same way.

Trade-off to note: LEAN is slower per ticket (39.5 vs 17.6 sec/ticket)
— it trades latency for tokens and quality.

### Latency: where the extra 22 seconds go, and the mitigation path

The 2.2× latency gap is almost entirely retrieval: LEAN makes three
sequential `context_search` calls per ticket (one per agent, each
before that agent's step), and each Meko round-trip dominates the
per-agent wall-clock, while BASE pays zero retrieval time and instead
spends its budget stuffing the full KB into every prompt. The token
saving (13,896 tokens/ticket) is bought with those three round-trips.

Mitigations, in order of safety:

1. **Prefetch the verifier search in parallel (implemented,
   measured transport).** The verifier's query is fully known at
   ticket start (subject + body + "Verify the executed fix.") and
   no memory write happens inside a ticket, so its search can run
   concurrently with the triage/specialist LLM calls with identical
   semantics. Implemented behind `--prefetch-verifier`
   (`app/agents.py`, unit-tested: same three searches, same
   queries, less wall-clock). Triage's own search cannot overlap
   the specialist's — that query carries the triage diagnosis.
2. **Cache the KB bucket per datapack version.** The 12 KB articles
   change only when reseeded; caching their snippets locally (keyed by
   datapack + query terms) removes the KB portion of later searches.
   Memory hits must stay live — they are the variable under test.
   (Design only; not implemented.)
3. **Smaller top-k with score floor.** The official runs used
   `limit=5`; `--search-limit` now exposes the knob. Measured
   round-trip time does not improve at limit 2 (below), so this is
   a token lever, not a latency lever.

**Measured 18 Dec 2026** (`scripts/measure_retrieval_latency.py`,
12 searches on the LEAN3 datapack; full data in
`results/latency-measurement.json`):

| Measurement | Result |
|---|---|
| Median context_search round-trip, limit 5 | 3.9 s |
| Median round-trip, limit 2 | 4.1 s (no improvement) |
| 3 searches sequential | 16.9 s |
| 3 searches in parallel (wall) | 5.0 s |

Honest caveats: the Meko free-tier lifetime cap of 1,000
`context_search` calls was reached during this measurement, so
calls after the cap returned `free_tier_limit_reached` with empty
buckets — round-trip times after the cap measure the error path
over the same transport, and the token effect of limit trimming
could not be measured. The parallel-vs-sequential wall-time
contrast (16.9 s → 5.0 s) is transport-real. Projection, labelled
as such: verifier prefetch hides one full round-trip behind two
LLM calls, worth roughly one median round-trip (~4–7 s of the
22 s gap) per ticket at zero protocol change. A full mitigated
re-run for quality re-validation is quota-blocked until the Meko
plan is upgraded; the headline numbers above remain the
unmitigated official ones. At list prices the trade is still
lopsided: 13,896 fewer tokens per ticket at ~22 s extra
wall-clock — for a support queue, latency is parallelisable
across tickets, tokens are billed per ticket.

## Layout

```
app/
  agents.py       Triage + Specialist + Verifier (deterministic loop; LLM only plans)
  factory.py      client construction from connector CLIs (CLI + server share it)
  harness.py      A/B replay, protocol enforcement, auto quality proxy, HITL
  hitl.py         human approval queue + audit log
  kb.py           local KB retriever (BASE baseline: full KB in context)
  llm.py          Gemini client + deterministic StubLLM (test double)
  meko_client.py  real Meko MCP client + FakeMeko + NullMeko (test doubles)
  metrics.py      metrics M1–M10, aggregation, summary CSV
  mock_orderloop.py  in-process OrderLoop world (state, fix ops, verification)
  server.py       FastAPI demo: inbox, live trace, HITL queue, metrics
data/
  tickets.jsonl   36 synthetic tickets (8 clusters x 3, 3 distractors, 9 unique)
  kb/kb-01..12.md 12 knowledge-base articles
  ground_truth.md rater-only reference (never shown to the agent)
scripts/
  run_experiment.py  CLI harness
  seed_kb.py         upload the 12 KB articles to a Meko datapack (REST)
  make_charts.py     BASE vs LEAN charts from run summaries
  build_static_site.py  builds the static results demo (hf-static/)
tests/            pytest suite (dataset, mock, harness protocol, meko, stub)
docs/
  ARCHITECTURE.md  system design
  METHODOLOGY.md   experiment design, metrics, threats to validity
  MEKO_USAGE.md    how Meko is used (tools, datapacks, quotas)
results/
  run-BASE{1,2,3} / run-LEAN{1,2,3}  official run data (.jsonl, summary .json/.csv)
  results-table.json   BASE vs LEAN aggregate + scale probe
  probe/               12-ticket scale probe runs
  smoke/               stub-LLM smoke-test results (not official)
render.yaml       Render Blueprint (free-tier web service)
```

## Metrics (M1–M10)

M1 wall-clock · M2 tokens in · M3 tokens out · M4 total tokens ·
M5 steps · M6 tool calls · M7 retrieval (hit / miss / correct abstention /
false reuse) · M8 quality (rubric 0–100 automatic proxy, plus a blind
human rating of a 72-item sample for the official runs) · M9 escalation ·
M10 estimated cost.

## Rules that are load-bearing

- Ground truth is never readable by the agent — only ticket + KB + HITL-formed memory.
- Each agent does exactly **one** `context_search` per ticket, before its
  own step (3 searches per ticket in LEAN; 324 total across 3 × 36).
- Only human-approved fixes become memory. Agents never approve their own.
- 3 runs per condition; run 1 is the headline, runs 2–3 are replication.
- Hit rate < 70% → savings are not presented as a "memory effect".

## Credentials

No API keys, tokens, or private keys are in this repo — ever. The real
Meko/Gemini clients call registered connector CLIs that hold keys in a
Secure Vault; on any machine without them the factory falls back loudly
to the stub LLM + FakeMeko. See `.env.example`.

## License

MIT (see LICENSE).
