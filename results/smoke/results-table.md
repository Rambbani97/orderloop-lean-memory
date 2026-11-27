# OrderLoop Lean Memory — results table (Challenge 8)

Tokens are exact input+output counts from the LLM API usage fields, summed across the three agents (Triage + Specialist + Verifier). Cost is the actual spend: $0 on free tiers.

| condition | runs × tickets | total tokens | tokens/task | tokens/passing ticket | sec/ticket | cost | quality mean | pass rate | repeat hit rate | verified rate | protocol violations |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE (full-history handoff, no Meko) | 1 × 36 | 716,738 | 19909.4 | 19896.9 | 0.0 | $0.00 | 94.35 | 0.917 | None | 0.917 | 0 |
| LEAN (Meko retrieve-only) | 1 × 36 | 252,873 | 7024.2 | 6963.5 | 0.0 | $0.00 | 94.35 | 0.917 | 1.0 | 0.917 | 0 |

Reduction factor (BASE / LEAN): **2.86x** tokens per passing ticket, **2.83x** tokens per task (65.0% fewer tokens per passing ticket).
Quality delta (LEAN − BASE): **0.0** points.
