#!/usr/bin/env python3
"""Measure real context_search round-trip latency (quota-conscious).

Budget: 12 searches total (est. lifetime usage after FRAUD6 ≈ 972/1000).
Uses the existing LEAN3 datapack read-only (searches only, no writes).

Arms (3 real ticket queries each):
  seq5  — sequential, limit=5 (official protocol)
  seq2  — sequential, limit=2 (mitigation 3: smaller top-k)
  par5  — the same 3 queries issued in parallel threads, limit=5
          (upper bound for prefetch overlap)
  seq5b — sequential limit=5 again (variance check)

Writes results/latency-measurement.json.
"""

from __future__ import annotations

import json
import os
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.factory import PROJECT_ROOT, build_kb, build_meko
from app.harness import load_tickets


def timed_search(meko, query: str, limit: int, agent_id: str) -> dict:
    t0 = time.monotonic()
    res = meko.context_search(query, limit=limit,
                              conversation_id="latency-measure",
                              agent_id=agent_id)
    dt = time.monotonic() - t0
    buckets = res.get("buckets") or {}
    chars = sum(len(json.dumps(v)) for v in buckets.values())
    return {"seconds": round(dt, 3), "chars": chars,
            "match_quality": res.get("match_quality")}


def main() -> int:
    os.environ.setdefault(
        "MEKO_DATAPACK_ID", "05cdb728-496f-4b60-b106-0f7209701548")
    kb = build_kb()
    meko = build_meko("LEAN", "real", kb)
    tickets = load_tickets(PROJECT_ROOT / "data" / "tickets.jsonl")[:3]
    queries = [(f"{t['subject']}\n{t['body']}", "orderloop-triage")
               for t in tickets]

    arms: dict[str, list[dict]] = {}
    arms["seq5"] = [timed_search(meko, q, 5, a) for q, a in queries]
    arms["seq2"] = [timed_search(meko, q, 2, a) for q, a in queries]
    t0 = time.monotonic()
    with ThreadPoolExecutor(max_workers=3) as pool:
        arms["par5"] = list(pool.map(
            lambda qa: timed_search(meko, qa[0], 5, qa[1]), queries))
    par_wall = time.monotonic() - t0
    arms["seq5b"] = [timed_search(meko, q, 5, a) for q, a in queries]

    def med(arm: str, key: str = "seconds") -> float:
        return round(statistics.median(r[key] for r in arms[arm]), 3)

    seq5_all = arms["seq5"] + arms["seq5b"]
    summary = {
        "datapack": "orderloop-lean-3 (read-only searches)",
        "searches_used": 12,
        "median_round_trip_s": {
            "limit5": round(statistics.median(
                r["seconds"] for r in seq5_all), 3),
            "limit2": med("seq2"),
        },
        "median_chars_returned": {
            "limit5": round(statistics.median(
                r["chars"] for r in seq5_all)),
            "limit2": med("seq2", "chars"),
        },
        "sequential_3_searches_s": round(
            sum(r["seconds"] for r in arms["seq5"]), 3),
        "parallel_3_searches_wall_s": round(par_wall, 3),
        "arms": arms,
    }
    out = PROJECT_ROOT / "results" / "latency-measurement.json"
    out.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
