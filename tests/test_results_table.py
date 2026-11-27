"""results_table.py: aggregation math + reduction factors + scale probe."""

import json

from scripts.results_table import _aggregate, build_table, to_markdown


def _summary(n, tok_mean, tpt, sec_mean, quality, passed, hit=None,
             verified=0.25, violations=0, searches=0, cost=0.0):
    return {"all": {
        "n": n, "n_passed_quality": passed,
        "m1_seconds": {"mean": sec_mean, "median": sec_mean,
                       "min": sec_mean, "max": sec_mean},
        "m4_total_tokens": {"mean": tok_mean, "median": tok_mean,
                            "min": tok_mean, "max": tok_mean},
        "m5_steps": {"mean": 3.0, "median": 3.0, "min": 3.0, "max": 3.0},
        "m8_quality_auto": {"mean": quality, "median": quality,
                            "min": quality, "max": quality},
        "m10_cost_usd": cost,
        "hit_rate": hit, "abstention_rate": None, "escalation_rate": 0.0,
        "verified_rate": verified, "protocol_violations": violations,
        "tpt_passed": tpt,
    }, "repeat": {"n": 16, "hit_rate": hit}}


def test_aggregate_sums_totals_and_means(tmp_path):
    s = [_summary(36, 6000, 5000, 10.0, 75.0, 27, hit=0.75),
         _summary(36, 7000, 6000, 12.0, 74.0, 26, hit=0.625)]
    agg = _aggregate(s)
    assert agg["n_runs"] == 2
    assert agg["n_tickets"] == 72
    assert agg["total_tokens"] == 36 * 6000 + 36 * 7000
    assert agg["tokens_per_task"] == 6500.0
    assert agg["tokens_per_passing_ticket"] == round(
        (5000 * 27 + 6000 * 26) / 53, 1)
    assert agg["seconds_per_ticket"] == 11.0
    assert agg["quality_mean"] == round((75 * 36 + 74 * 36) / 72, 2)
    assert agg["pass_rate"] == round(53 / 72, 3)
    assert agg["repeat_hit_rate"] == round((0.75 + 0.625) / 2, 3)
    assert agg["cost_usd_total"] == 0.0


def test_reduction_factor_math(tmp_path):
    base = [_summary(36, 9000, 8000, 12.0, 75.0, 27)]
    lean = [_summary(36, 3000, 2500, 9.0, 76.0, 28)]
    # build_table reads from disk; emulate by writing summaries to tmp dirs.
    from pathlib import Path
    rd = Path(tmp_path)
    (rd / "run-BASE1-summary.json").write_text(json.dumps({"all": base[0]["all"], "repeat": base[0]["repeat"]}))
    (rd / "run-LEAN1-summary.json").write_text(json.dumps({"all": lean[0]["all"], "repeat": lean[0]["repeat"]}))
    out = build_table(rd)
    assert out["reduction_factor"]["tokens_per_passing_ticket"] == 3.2
    assert out["reduction_factor"]["tokens_per_task"] == 3.0
    assert out["reduction_factor"]["pct_fewer_tokens_per_passing_ticket"] == 68.8
    assert out["quality_delta_lean_minus_base"] == 1.0
    md = to_markdown(out)
    assert "3.2x" in md and "68.8%" in md


def test_table_with_no_runs_does_not_crash(tmp_path):
    out = build_table(tmp_path)
    assert out["baseline"]["n_runs"] == 0
    assert out["lean"]["n_runs"] == 0
    assert "reduction_factor" not in out
    assert "no runs yet" in to_markdown(out)
