# Methodology — OrderLoop Lean Memory (Challenge 8)

## Research question

Does shared memory *save* tokens? Theme 2 measured the opposite
(+41% tokens per passing ticket when memory is added on top of a lean
pipeline). Challenge 8 inverts the baseline: the naive multi-agent
handoff (full KB + full history in every prompt) is the expensive
condition, and Meko retrieval is the lean one. Hypotheses were stated
before running:

- **H1:** LEAN uses ≥30% fewer tokens per passing ticket than BASE.
- **H2:** LEAN quality is not worse (mean within 5 points; repeat
  quality equal or better).
- **H3:** the reduction factor grows with scale (36-ticket factor >
  12-ticket factor).

All three held (H1: 63.7% fewer; H2: +7.17 better; H3: 2.49× → 2.80×).

## Design

- **One variable.** Same 36 tickets (8 clusters × 3, 3 distractors, 9
  unique), same model and temperature, same per-role prompts, same
  deterministic control flow. Conditions differ only in context
  sharing: BASE = full KB + full history, no Meko; LEAN = one
  `context_search` per agent per ticket, top-k snippets only.
- **3 runs per condition** (108 tickets per condition), run 1 is the
  headline, runs 2–3 are replication. Manual HITL approval between
  tickets in LEAN; BASE never touches Meko.
- **Scale probe:** 12 tickets × 1 run per condition to test H3.
- **Ground truth is never readable by the agent** — only ticket, KB,
  and HITL-formed memory. Verification is a mock-world state check,
  not an LLM judgement.

## Metrics

M1 wall-clock · M2/M3/M4 tokens (exact LLM API usage fields, never
estimated) · M5 steps · M6 tool calls · M7 retrieval (hit / miss /
correct abstention / false reuse) · M8 quality (0–100 rubric proxy,
pass ≥ 70) · M9 escalation · M10 estimated cost ($0 on free tiers).

**M8 human check — blind.** A 72-item stratified sample (36 BASE +
36 LEAN, seed 20261128) was rated by a human with condition hidden and
no auto score shown. Human gap +8.47 (p=0.0009) matches the rubric
gap (+8.07 on the same sample), so the quality advantage is not a
rubric artefact. (This is a true blind rating — unlike Theme 2's
AI-assisted review.)

## Statistics

Unit of analysis is the **ticket (n=36)**: per-ticket means across the
3 runs, paired two-sided t-test + percentile bootstrap 95% CI (10,000
resamples). Human rating: Welch t-test (independent groups).

| Comparison | Result |
|---|---|
| Quality LEAN−BASE | +7.17, CI [2.46, 12.11], p=0.0073 |
| Tokens/task LEAN−BASE | −13,896, CI [−14,298, −13,519], p<0.0001; ratio 0.357 [0.338, 0.375] |
| Human blind LEAN−BASE | +8.47, CI [3.89, 13.06], p=0.0009 |

Normality acceptable (Shapiro–Wilk p=0.33 quality, p=0.11 tokens);
bootstrap agrees. Reproduce with `scripts/significance.py` →
`results/significance.json`.

## Threats to validity

- **BASE is deliberately naive.** Full-KB stuffing is the specified
  baseline ("the naive way"), not a tuned RAG pipeline. The claim is
  "retrieval beats stuffing", not "Meko beats every retriever".
- **Latency trade-off.** LEAN is 2.2× slower per ticket (39.5 vs
  17.6 s) — three sequential retrieval round-trips. Mitigation path
  (parallel prefetch, KB-bucket caching, smaller top-k) is documented
  in the README; headline numbers are unmitigated.
- **Run variation averaged out.** Per-ticket means hide run-to-run
  variance within a ticket; LEAN repeat hit rate varies by run
  (0.562–1.000) with HITL approval timing.
- **Synthetic tickets, one model, one reviewer.** 36 tickets, one
  LLM, coarse human scores (41/72 exactly 70). Effects are large
  enough to survive these, but production generalisation is unproven.
- **Quality-auto is a rubric**, mitigated by the blind human rating.

## Reproduction

```bash
python scripts/run_experiment.py --condition BASE --run 1 --llm stub --meko null --limit 6   # smoke, $0
python scripts/run_experiment.py --condition LEAN --run 1 --llm stub --meko fake --hitl-mode auto --limit 6
python scripts/results_table.py --results-dir results --probe-dir results/probe
python scripts/significance.py
```

Official runs need the registered Meko/Gemini connector CLIs (keys in
a Secure Vault, never in files or env vars). Smoke numbers use a
stub LLM and are never presented as official.
