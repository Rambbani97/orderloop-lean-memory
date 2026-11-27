#!/usr/bin/env python3
"""Build the 216-item M8 rating pack for ContextCon Challenge 8.

Sources (all local, no secrets):
  - data/tickets.jsonl          -> ticket subject/body + ground truth
  - results/run-{BASE,LEAN}{1,2,3}.jsonl -> per-(run, ticket) trace + verdicts
  - results/hitl_queue.json    -> proposed fix texts (memory_text), keyed by
                                  metadata.run_id + ticket_id

fix_text rule (same method as Theme 2):
  - if the run proposed an HITL fix for that ticket -> memory_text
    (used regardless of approved/rejected status: the pack rates the
    agent's PROPOSED resolution, exactly as Theme 2 did for run A items
    whose proposals were left pending by design)
  - else -> ops_reconstruction from the execution trace (Theme 2 wording)

Outputs:
  - files/m8-rating/m8-rating-package.json  (blinded; no run/condition labels)
  - hidden_files/m8-rating-key.json        (UNBLINDING KEY — keep separate)
Blind ids R-001..R-216, shuffled with seed 20261128.
"""
import json
from collections import Counter
from pathlib import Path
import random

GOAL = Path.home() / "workspace/goals/contextcon-challenge-8-entry"
BUILD = GOAL / "build/orderloop-lean-memory"
RUNS = ["BASE1", "BASE2", "BASE3", "LEAN1", "LEAN2", "LEAN3"]
COND = {"BASE1": "BASE", "BASE2": "BASE", "BASE3": "BASE",
        "LEAN1": "LEAN", "LEAN2": "LEAN", "LEAN3": "LEAN"}
SEED = 20261128

tickets = {}
for line in (BUILD / "data/tickets.jsonl").read_text().splitlines():
    if line.strip():
        t = json.loads(line)
        tickets[t["id"]] = t
assert len(tickets) == 36, len(tickets)

queue = json.loads((BUILD / "results/hitl_queue.json").read_text())
qitems = queue if isinstance(queue, list) else queue.get("items", [])
proposed = {}
for it in qitems:
    run = (it.get("metadata") or {}).get("run_id")
    assert run in RUNS, (it.get("item_id"), run)
    proposed[(run, it["ticket_id"])] = it["memory_text"]
print("queue items:", len(qitems), "| proposed (run, ticket):", len(proposed))

NOTE = ("[Tidak ada teks fix yang tersimpan untuk resolusi ini — harness tidak "
        "menyimpan diagnosis/langkah/jawaban final ke JSONL. Di bawah ini "
        "rekonstruksi resolusi dari trace eksekusi.]")


def reconstruct(row):
    ops = [e for e in row.get("trace", []) if e.get("event") == "mock_op"]
    lines = [NOTE]
    if ops:
        lines.append(f"Operasi mock yang dieksekusi (dari trace, {len(ops)} op):")
        for e in ops:
            lines.append(f"- {e['op']} ({'ok' if e.get('ok') else 'FAILED'})")
    else:
        lines.append("Tidak ada operasi mock yang dieksekusi.")
    checks = row.get("verify_checks") or {}
    if checks:
        lines.append("Hasil verifikasi mock: " + ", ".join(f"{k}={v}" for k, v in checks.items()))
    else:
        lines.append("Hasil verifikasi mock: tidak ada.")
    return "\n".join(lines)


items = []
for run in RUNS:
    rows = [json.loads(l) for l in (BUILD / f"results/run-{run}.jsonl").read_text().splitlines() if l.strip()]
    assert len(rows) == 36, (run, len(rows))
    for r in rows:
        tid = r["ticket_id"]
        t = tickets[tid]
        if (run, tid) in proposed:
            fix, src = proposed[(run, tid)], "memory_text"
        else:
            fix, src = reconstruct(r), "ops_reconstruction"
        gt_fix = "\n".join(f"{n}. {s}" for n, s in enumerate(t["correct_fix"], 1))
        items.append({
            "blind_id": "",  # assigned after shuffle
            "ticket_id": tid,
            "ticket_subject": t["subject"],
            "ticket_body": t["body"],
            "fix_text": fix,
            "ground_truth_root_cause": t["root_cause"],
            "ground_truth_correct_fix": gt_fix,
            "text_source": src,
            "diagnosis_score": "", "steps_score": "", "hallucination_score": "",
            "tone_score": "", "bonus_score": "", "total_score": "", "notes": "",
            "_run": run, "_condition": COND[run], "_cluster": r["cluster"], "_kind": r["kind"],
        })

assert len(items) == 216
rng = random.Random(SEED)
rng.shuffle(items)

key = {"meta": {"warning": "UNBLINDING KEY — jangan dibuka sebelum penilaian selesai. File ini memetakan blind_id ke run/kondisi.",
                "shuffle_seed": SEED, "n_items": 216,
                "method": "fix_text = memory_text bila run mengajukan HITL fix untuk tiket itu (apa pun status approve/reject), else ops_reconstruction dari trace (metode sama seperti Theme 2)."},
       "mapping": {}}
for n, it in enumerate(items, 1):
    bid = f"R-{n:03d}"
    it["blind_id"] = bid
    key["mapping"][bid] = {"run": it["_run"], "condition": it["_condition"],
                           "ticket_id": it["ticket_id"], "cluster": it["_cluster"],
                           "kind": it["_kind"], "text_source": it["text_source"]}
    for k in list(it):
        if k.startswith("_"):
            del it[k]

out_dir = GOAL / "files/m8-rating"
out_dir.mkdir(parents=True, exist_ok=True)
(out_dir / "m8-rating-package.json").write_text(json.dumps(items, indent=2, ensure_ascii=False) + "\n")
(GOAL / "hidden_files/m8-rating-key.json").write_text(json.dumps(key, indent=2, ensure_ascii=False) + "\n")

# verification (printed, counts only)
print("total:", len(items))
print("per run:", Counter(key["mapping"][b]["run"] for b in key["mapping"]))
print("per condition:", Counter(key["mapping"][b]["condition"] for b in key["mapping"]))
print("per cluster:", Counter(key["mapping"][b]["cluster"] for b in key["mapping"]))
print("per kind:", Counter(key["mapping"][b]["kind"] for b in key["mapping"]))
print("text_source:", Counter(i["text_source"] for i in items))
print("text_source x condition:", Counter((key["mapping"][i["blind_id"]]["condition"], i["text_source"]) for i in items))
print("unique blind_ids:", len({i["blind_id"] for i in items}))
print("score cols empty:", all(not i["total_score"] for i in items))
txt = (out_dir / "m8-rating-package.json").read_text()
leak = [t for t in ('"BASE1"', '"BASE2"', '"BASE3"', '"LEAN1"', '"LEAN2"', '"LEAN3"', "condition", "run_no") if t in txt]
print("package leak markers:", leak or "none")
print("wrote", out_dir / "m8-rating-package.json", "| key", GOAL / "hidden_files/m8-rating-key.json")
