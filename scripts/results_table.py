#!/usr/bin/env python3
"""Build the Challenge 8 results table from run summaries.

Reads ``results/run-BASE{1..3}-summary.json`` and
``results/run-LEAN{1..3}-summary.json`` (and, with ``--probe-dir``,
the 12-ticket scale probe) and writes a Markdown table + JSON with:

- total tokens, tokens per task, tokens per passing ticket
- latency (seconds/ticket, wall clock)
- cost (actual $0 on free tiers)
- quality score (auto rubric 0–100, pass >= 70) + repeat hit rate +
  verified rate
- reduction factor BASE/LEAN (tokens per passing ticket, tokens per task)
- scale comparison: reduction factor at 12 tickets vs 36 tickets (H3)

Usage (from the repo root):

    python scripts/results_table.py
    python scripts/results_table.py --results-dir results --probe-dir results/probe
    python scripts/results_table.py --out results/results-table.md
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.factory import PROJECT_ROOT


def _load_summary(results_dir: Path, run_id: str) -> dict | None:
    path = results_dir / f"run-{run_id}-summary.json"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _aggregate(summaries: list[dict]) -> dict:
    """Mean across runs of the 'all' group (+ totals summed)."""
    alls = [s["all"] for s in summaries if s and "all" in s]
    if not alls:
        return {"n_runs": 0}
    n = sum(a["n"] for a in alls)
    total_tokens = sum(a["m4_total_tokens"]["mean"] * a["n"] for a in alls)
    total_seconds = sum(a["m1_seconds"]["mean"] * a["n"] for a in alls)
    passed = sum(a["n_passed_quality"] for a in alls)
    total_cost = sum(a["m10_cost_usd"] for a in alls)
    tpt_passed_vals = [a["tpt_passed"] for a in alls if a.get("tpt_passed")]
    repeat = [s.get("repeat", {}) for s in summaries if s]
    repeat_hits = [r.get("hit_rate") for r in repeat if r.get("hit_rate") is not None]
    return {
        "n_runs": len(alls),
        "n_tickets": n,
        "total_tokens": round(total_tokens),
        "tokens_per_task": round(total_tokens / n, 1) if n else None,
        "tokens_per_passing_ticket": (
            round(sum(a["tpt_passed"] * a["n_passed_quality"] for a in alls
                      if a.get("tpt_passed")) / passed, 1) if passed else None),
        "seconds_per_ticket": round(total_seconds / n, 2) if n else None,
        "cost_usd_total": round(total_cost, 4),
        "quality_mean": round(
            sum(a["m8_quality_auto"]["mean"] * a["n"] for a in alls) / n, 2) if n else None,
        "n_passed_quality": passed,
        "pass_rate": round(passed / n, 3) if n else None,
        "repeat_hit_rate": (
            round(sum(repeat_hits) / len(repeat_hits), 3) if repeat_hits else None),
        "verified_rate": round(
            sum(a["verified_rate"] * a["n"] for a in alls
                if a.get("verified_rate") is not None) / n, 3) if n else None,
        "protocol_violations": sum(a["protocol_violations"] for a in alls),
        "meko_searches_total": sum(a.get("meko_searches_total", 0) for a in alls),
    }


def build_table(results_dir: Path, probe_dir: Path | None = None) -> dict:
    base = _aggregate([_load_summary(results_dir, f"BASE{i}") for i in (1, 2, 3)])
    lean = _aggregate([_load_summary(results_dir, f"LEAN{i}") for i in (1, 2, 3)])
    out: dict = {"baseline": base, "lean": lean}
    if base.get("n_runs") and lean.get("n_runs"):
        b_tpt = base.get("tokens_per_passing_ticket")
        l_tpt = lean.get("tokens_per_passing_ticket")
        b_task = base.get("tokens_per_task")
        l_task = lean.get("tokens_per_task")
        out["reduction_factor"] = {
            "tokens_per_passing_ticket": (
                round(b_tpt / l_tpt, 2) if b_tpt and l_tpt else None),
            "tokens_per_task": (
                round(b_task / l_task, 2) if b_task and l_task else None),
            "pct_fewer_tokens_per_passing_ticket": (
                round(100 * (1 - l_tpt / b_tpt), 1) if b_tpt and l_tpt else None),
        }
        out["quality_delta_lean_minus_base"] = (
            round(lean["quality_mean"] - base["quality_mean"], 2)
            if base.get("quality_mean") is not None
            and lean.get("quality_mean") is not None else None)
    if probe_dir is not None:
        p_base = _aggregate([_load_summary(probe_dir, "BASE1")])
        p_lean = _aggregate([_load_summary(probe_dir, "LEAN1")])
        out["probe_12"] = {"baseline": p_base, "lean": p_lean}
        if p_base.get("n_runs") and p_lean.get("n_runs"):
            pb = p_base.get("tokens_per_passing_ticket")
            pl = p_lean.get("tokens_per_passing_ticket")
            out["probe_12"]["reduction_factor_tokens_per_passing_ticket"] = (
                round(pb / pl, 2) if pb and pl else None)
    return out


def to_markdown(table: dict) -> str:
    def row(label: str, agg: dict) -> str:
        if not agg.get("n_runs"):
            return f"| {label} | — no runs yet — |"
        return (
            f"| {label} | {agg['n_runs']} × {agg['n_tickets'] // agg['n_runs']} "
            f"| {agg['total_tokens']:,} | {agg['tokens_per_task']} "
            f"| {agg['tokens_per_passing_ticket']} | {agg['seconds_per_ticket']} "
            f"| ${agg['cost_usd_total']:.2f} | {agg['quality_mean']} "
            f"| {agg['pass_rate']} | {agg['repeat_hit_rate']} "
            f"| {agg['verified_rate']} | {agg['protocol_violations']} |")
    lines = [
        "# OrderLoop Lean Memory — results table (Challenge 8)",
        "",
        "Tokens are exact input+output counts from the LLM API usage fields, "
        "summed across the three agents (Triage + Specialist + Verifier). "
        "Cost is the actual spend: $0 on free tiers.",
        "",
        "| condition | runs × tickets | total tokens | tokens/task | "
        "tokens/passing ticket | sec/ticket | cost | quality mean | pass rate | "
        "repeat hit rate | verified rate | protocol violations |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
        row("BASE (full-history handoff, no Meko)", table.get("baseline", {})),
        row("LEAN (Meko retrieve-only)", table.get("lean", {})),
        "",
    ]
    rf = table.get("reduction_factor") or {}
    if rf:
        lines += [
            f"Reduction factor (BASE / LEAN): **{rf.get('tokens_per_passing_ticket')}x** "
            f"tokens per passing ticket, **{rf.get('tokens_per_task')}x** tokens per task "
            f"({rf.get('pct_fewer_tokens_per_passing_ticket')}% fewer tokens per passing ticket).",
            f"Quality delta (LEAN − BASE): **{table.get('quality_delta_lean_minus_base')}** points.",
            "",
        ]
    probe = table.get("probe_12") or {}
    if probe.get("baseline", {}).get("n_runs") and probe.get("lean", {}).get("n_runs"):
        lines += [
            "## Scale probe (12 tickets, 1 run per condition)",
            "",
            "| condition | total tokens | tokens/task | tokens/passing ticket | sec/ticket | quality mean |",
            "|---|---|---|---|---|---|",
            f"| BASE | {probe['baseline']['total_tokens']:,} | {probe['baseline']['tokens_per_task']} | "
            f"{probe['baseline']['tokens_per_passing_ticket']} | {probe['baseline']['seconds_per_ticket']} | "
            f"{probe['baseline']['quality_mean']} |",
            f"| LEAN | {probe['lean']['total_tokens']:,} | {probe['lean']['tokens_per_task']} | "
            f"{probe['lean']['tokens_per_passing_ticket']} | {probe['lean']['seconds_per_ticket']} | "
            f"{probe['lean']['quality_mean']} |",
            "",
            f"Probe reduction factor (12 tickets): "
            f"**{probe.get('reduction_factor_tokens_per_passing_ticket')}x** tokens per passing ticket.",
            "",
        ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Challenge 8 results table")
    parser.add_argument("--results-dir", default=str(PROJECT_ROOT / "results"))
    parser.add_argument("--probe-dir", default=None)
    parser.add_argument("--out", default=None,
                        help="Markdown output path (default: print to stdout)")
    parser.add_argument("--json-out", default=None,
                        help="JSON output path (default: <results-dir>/results-table.json)")
    args = parser.parse_args()

    table = build_table(Path(args.results_dir),
                        Path(args.probe_dir) if args.probe_dir else None)
    md = to_markdown(table)
    json_path = Path(args.json_out) if args.json_out else \
        Path(args.results_dir) / "results-table.json"
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(table, indent=2), encoding="utf-8")
    if args.out:
        Path(args.out).write_text(md, encoding="utf-8")
        print(f"wrote {args.out} + {json_path}")
    else:
        print(md)
        print(f"(JSON -> {json_path})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
