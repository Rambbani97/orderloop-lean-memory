#!/usr/bin/env python3
"""Significance tests for OrderLoop Lean Memory (Challenge 8).

Unit of analysis = the TICKET (n=36), not the run observation (108):
the same 36 tickets were solved in 3 runs per condition, so per-ticket
means across the 3 runs are the independent-ish units. Paired tests
compare LEAN vs BASE on the same ticket.

Human rating: two independent groups (different sampled items per
condition, n=36 each) -> Welch t-test + bootstrap CI of the mean diff.

Outputs results/significance.json. Deterministic (fixed seeds).
"""
import json
import os
import statistics

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)  # build/orderloop-lean-memory
GOAL = os.path.dirname(os.path.dirname(ROOT))  # goal workspace
RESULTS = os.path.join(ROOT, "results")
RNG = np.random.default_rng(20261128)
N_BOOT = 10000


def load_runs(condition):
    """Return {ticket_id: [quality, ...], [tokens, ...]} across 3 runs."""
    q, t = {}, {}
    for run in (1, 2, 3):
        path = os.path.join(RESULTS, f"run-{condition}{run}.jsonl")
        with open(path) as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                r = json.loads(line)
                q.setdefault(r["ticket_id"], []).append(r["m8_quality_auto"])
                t.setdefault(r["ticket_id"], []).append(r["m4_total_tokens"])
    assert len(q) == 36 and len(t) == 36, (len(q), len(t))
    assert all(len(v) == 3 for v in q.values())
    return q, t


def per_ticket_mean(d):
    return {k: float(np.mean(v)) for k, v in d.items()}


def bootstrap_ci(diff, n_boot=N_BOOT, seed=20261128):
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(diff), size=(n_boot, len(diff)))
    means = diff[idx].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return float(lo), float(hi), float(means.mean())


def paired_analysis(base, lean, label):
    tickets = sorted(base)
    b = np.array([base[t] for t in tickets])
    l = np.array([lean[t] for t in tickets])
    diff = l - b
    t_stat, p_val = stats.ttest_rel(l, b)
    shapiro_w, shapiro_p = stats.shapiro(diff)
    lo, hi, boot_mean = bootstrap_ci(diff)
    return {
        "label": label,
        "n_tickets": len(tickets),
        "base_mean": round(float(b.mean()), 2),
        "lean_mean": round(float(l.mean()), 2),
        "mean_diff_lean_minus_base": round(float(diff.mean()), 2),
        "median_diff": round(float(np.median(diff)), 2),
        "sd_diff": round(float(diff.std(ddof=1)), 2),
        "paired_t": round(float(t_stat), 3),
        "p_two_sided": float(p_val),
        "p_two_sided_rounded": round(float(p_val), 4),
        "bootstrap_95ci_diff": [round(lo, 2), round(hi, 2)],
        "bootstrap_n": N_BOOT,
        "bootstrap_seed": 20261128,
        "shapiro_wilk_diff": {"W": round(float(shapiro_w), 3),
                              "p": round(float(shapiro_p), 4)},
        "n_tickets_lean_better": int((diff > 0).sum()),
        "n_tickets_base_better": int((diff < 0).sum()),
        "n_tickets_tied": int((diff == 0).sum()),
    }


def main():
    bq, bt = load_runs("BASE")
    lq, lt = load_runs("LEAN")
    base_q = per_ticket_mean(bq)
    lean_q = per_ticket_mean(lq)
    base_t = per_ticket_mean(bt)
    lean_t = per_ticket_mean(lt)

    quality = paired_analysis(base_q, lean_q, "quality_auto_per_ticket_mean")
    tokens = paired_analysis(base_t, lean_t, "total_tokens_per_ticket_mean")

    # Token ratio: per-ticket LEAN/BASE, plus ratio of the two means.
    tickets = sorted(base_t)
    ratios = np.array([lean_t[t] / base_t[t] for t in tickets])
    r_lo, r_hi, _ = bootstrap_ci(ratios)
    tokens["token_ratio"] = {
        "ratio_of_means_lean_over_base": round(
            float(np.mean([lean_t[t] for t in tickets])
                  / np.mean([base_t[t] for t in tickets])), 3),
        "mean_per_ticket_ratio": round(float(ratios.mean()), 3),
        "median_per_ticket_ratio": round(float(np.median(ratios)), 3),
        "bootstrap_95ci_mean_ratio": [round(r_lo, 3), round(r_hi, 3)],
        "savings_factor": round(
            float(np.mean([base_t[t] for t in tickets])
                  / np.mean([lean_t[t] for t in tickets])), 2),
    }

    # ---- human rating (independent groups, n=36 each) ----
    scores = json.load(open(os.path.join(
        GOAL, "hidden_files", "m8-rating-scores.json")))
    key = json.load(open(os.path.join(
        GOAL, "hidden_files", "m8-rating-sample-key.json")))["mapping"]
    human = {"BASE": [], "LEAN": []}
    for sid, sc in scores.items():
        human[key[sid]["condition"]].append(float(sc))
    assert len(human["BASE"]) == 36 and len(human["LEAN"]) == 36
    hb = np.array(human["BASE"])
    hl = np.array(human["LEAN"])
    # Cross-check against the published analysis means.
    analysis = json.load(open(os.path.join(
        GOAL, "hidden_files", "m8-rating-analysis.json")))
    assert abs(hb.mean() - analysis["BASE"]["human_mean"]) < 0.01, hb.mean()
    assert abs(hl.mean() - analysis["LEAN"]["human_mean"]) < 0.01, hl.mean()

    t_stat, p_val = stats.ttest_ind(hl, hb, equal_var=False)
    diff = hl.mean() - hb.mean()
    rng = np.random.default_rng(20261128)
    boot = []
    for _ in range(N_BOOT):
        boot.append(rng.choice(hl, size=36, replace=True).mean()
                    - rng.choice(hb, size=36, replace=True).mean())
    lo, hi = np.percentile(boot, [2.5, 97.5])
    human_out = {
        "label": "human_blind_rating",
        "n_base": 36,
        "n_lean": 36,
        "base_mean": round(float(hb.mean()), 2),
        "lean_mean": round(float(hl.mean()), 2),
        "mean_diff_lean_minus_base": round(float(diff), 2),
        "welch_t": round(float(t_stat), 3),
        "p_two_sided": float(p_val),
        "p_two_sided_rounded": round(float(p_val), 4),
        "bootstrap_95ci_diff": [round(float(lo), 2), round(float(hi), 2)],
        "bootstrap_n": N_BOOT,
        "bootstrap_seed": 20261128,
        "note": ("Two independent groups (different sampled items per "
                 "condition). Human scores are coarse (41/72 exactly 70, "
                 "quick-tap values); the gap is still meaningful because "
                 "both conditions were rated the same way."),
    }

    out = {
        "method": ("Per-ticket means across 3 runs per condition; paired "
                   "t-test (two-sided) + percentile bootstrap 95% CI "
                   "(10,000 resamples, seed 20261128) on LEAN minus BASE. "
                   "Human rating: Welch t-test + bootstrap CI, independent "
                   "groups."),
        "unit_of_analysis": ("ticket (n=36). The 3 runs solve the same 36 "
                             "tickets, so 108 run-observations are NOT "
                             "independent; per-ticket means are the unit."),
        "caveats": [
            "Same 36 tickets in both conditions, so paired tests are valid, "
            "but the 3 runs per condition share tickets — run-to-run "
            "variation within a ticket is averaged out, not modelled.",
            "Quality is an auto rubric score (0-100), not a human gold "
            "standard; the blind human rating is the independent check.",
            "Tokens are exact API usage counts, not estimates.",
            "Human rating groups are independent samples (different items "
            "per condition), hence Welch, not paired.",
        ],
        "quality": quality,
        "tokens": tokens,
        "human_rating": human_out,
    }
    with open(os.path.join(RESULTS, "significance.json"), "w") as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
