#!/usr/bin/env python3
"""Build the static demo site for the Hugging Face Static Space.

Reads the official run results (results/run-{A1,A2,A3,B1,B2,B3}), the ticket
dataset (data/tickets.jsonl), the HITL queues and the M8 human-review
summary, and emits a self-contained static site:

  <out>/index.html   (vanilla JS, fetches data.json)
  <out>/data.json    (all recorded runs, tickets, HITL decisions)
  <out>/README.md    (HF Space frontmatter, sdk: static)

The site is an honest record of the runs as executed on 26 Nov 2026. It does
NOT run tickets live (no backend); the full app is in the GitHub repo.

Usage:
  python3 scripts/build_static_site.py [out_dir]
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = ["A1", "A2", "A3", "B1", "B2", "B3"]
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent.parent / "hf-static"


def load_tickets():
    tickets = {}
    for line in open(ROOT / "data" / "tickets.jsonl"):
        t = json.loads(line)
        tickets[t["id"]] = {
            "subject": t["subject"],
            "body": t["body"],
            "persona": t["persona"],
            "channel": t["channel"],
        }
    return tickets


def load_runs(tickets):
    per_ticket = {tid: {"runs": {}} for tid in tickets}
    for run in RUNS:
        for line in open(ROOT / "results" / f"run-{run}" / f"run-{run}.jsonl"):
            r = json.loads(line)
            tid = r["ticket_id"]
            per_ticket[tid]["cluster"] = r["cluster"]
            per_ticket[tid]["kind"] = r["kind"]
            per_ticket[tid]["runs"][run] = {
                "q": r["m8_quality_auto"],
                "verified": r["verified"],
                "used_memory": r["used_memory"],
                "hitl_status": r.get("hitl_status"),
                "m1": round(r["m1_seconds"], 2),
                "tokens": r["m4_total_tokens"],
                "escalated": r["m9_escalated"],
                "trace": r.get("trace", []),
            }
    return per_ticket


def load_hitl():
    items = []
    for run in ["B1", "B2", "B3"]:
        q = json.load(open(ROOT / "results" / f"run-{run}" / "hitl_queue.json"))
        for it in q["items"]:
            items.append({
                "run": run,
                "item_id": it["item_id"],
                "ticket_id": it["ticket_id"],
                "cluster": it["cluster"],
                "memory_text": it["memory_text"],
                "status": it["status"],
                "reject_reason": it.get("reject_reason", ""),
            })
    return items


def load_aggregates():
    agg = {}
    for cond, runs in [("A", ["A1", "A2", "A3"]), ("B", ["B1", "B2", "B3"])]:
        rows = []
        for run in runs:
            s = json.load(open(ROOT / "results" / f"run-{run}" / f"run-{run}-summary.json"))
            rows.append(s)
        all_sec = [r["all"] for r in rows]
        rep_sec = [r["repeat"] for r in rows]
        agg[cond] = {
            "quality_mean": round(sum(r["m8_quality_auto"]["mean"] for r in all_sec) / 3, 2),
            "passed": sum(r["n_passed_quality"] for r in all_sec),
            "total": sum(r["n"] for r in all_sec),
            "verified_rate": round(sum(r["verified_rate"] for r in all_sec) / 3, 3),
            "tpt_passed": round(sum(r["tpt_passed"] for r in all_sec) / 3, 1),
            "tokens_mean": round(sum(r["m4_total_tokens"]["mean"] for r in all_sec) / 3),
            "m1_mean": round(sum(r["m1_seconds"]["mean"] for r in all_sec) / 3, 2),
            "escalation_rate": round(sum(r["escalation_rate"] for r in all_sec) / 3, 3),
            "repeat_hit_rate": round(sum((r["hit_rate"] or 0) for r in rep_sec) / 3, 3),
            "violations": sum(r["protocol_violations"] for r in all_sec),
            "cost_usd": sum(r["m10_cost_usd"] for r in all_sec),
        }
    return agg


def load_m8():
    m = json.load(open(ROOT / "results" / "m8-human-review.json"))
    return {
        "method": m["method"],
        "n": m["n"],
        "A": m["by_condition"]["A"],
        "B": m["by_condition"]["B"],
    }


HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>OrderLoop Memory — ContextCon Demo</title>
<style>
  :root { --bg:#0f1115; --card:#171a21; --text:#e8eaf0; --muted:#9aa3b2; --line:#2a2f3a; --acc:#7aa2ff; --green:#3fb97f; --red:#e06c75; --amber:#e5b567; }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--bg); color:var(--text); font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif; line-height:1.55; }
  main { max-width:1020px; margin:0 auto; padding:28px 18px 60px; }
  h1 { font-size:30px; margin:0 0 4px; }
  h2 { font-size:20px; margin:34px 0 10px; border-bottom:1px solid var(--line); padding-bottom:6px; }
  h3 { font-size:16px; margin:18px 0 6px; }
  p, li { color:var(--text); }
  .sub { color:var(--muted); margin:0 0 14px; }
  .badges span { display:inline-block; border:1px solid var(--line); border-radius:999px; padding:2px 10px; margin:0 6px 6px 0; font-size:13px; color:var(--muted); }
  .note { background:#1c2333; border:1px solid #2e3d5c; border-radius:8px; padding:12px 14px; margin:16px 0; font-size:14px; }
  .note b { color:var(--acc); }
  a { color:var(--acc); }
  table { width:100%; border-collapse:collapse; font-size:14px; margin:10px 0; }
  th, td { border-bottom:1px solid var(--line); padding:7px 8px; text-align:left; vertical-align:top; }
  th { color:var(--muted); font-weight:600; }
  td.num, th.num { text-align:right; }
  tr.clickable { cursor:pointer; }
  tr.clickable:hover td { background:#1b1f29; }
  .pill { display:inline-block; border-radius:999px; padding:1px 9px; font-size:12px; font-weight:600; }
  .pass { background:#123524; color:var(--green); }
  .fail { background:#3a1d20; color:var(--red); }
  .ok { color:var(--green); font-weight:600; }
  .bad { color:var(--red); font-weight:600; }
  .mut { color:var(--muted); }
  .filters button { background:var(--card); color:var(--text); border:1px solid var(--line); border-radius:999px; padding:5px 13px; margin:0 6px 8px 0; cursor:pointer; font-size:13px; }
  .filters button.on { border-color:var(--acc); color:var(--acc); }
  input[type=search] { background:var(--card); color:var(--text); border:1px solid var(--line); border-radius:8px; padding:7px 10px; width:100%; margin:4px 0 12px; font-size:14px; }
  #detail { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:16px; margin-top:14px; }
  #detail h3 { margin-top:0; }
  pre { white-space:pre-wrap; word-break:break-word; background:#0b0d11; border:1px solid var(--line); border-radius:8px; padding:12px; font-size:13px; overflow-x:auto; }
  .grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:10px; margin:12px 0; }
  .stat { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:12px; }
  .stat .v { font-size:22px; font-weight:700; }
  .stat .k { color:var(--muted); font-size:13px; }
  .hitl { border:1px solid var(--line); border-radius:10px; padding:12px; margin:10px 0; background:var(--card); }
  .small { font-size:13px; color:var(--muted); }
</style>
</head>
<body>
<main>
  <h1>OrderLoop Memory</h1>
  <p class="sub">A support agent that never solves the same ticket twice — it reuses approved fixes from shared memory (Meko) instead of solving from scratch.</p>
  <div class="badges">
    <span>ContextCon · Theme 2 “Never Solve It Twice”</span>
    <span>Team: Rambbani's Team (solo)</span>
    <span>6 runs × 36 tickets · 216 resolutions</span>
    <span>Cost: $0</span>
    <span>0 protocol violations</span>
  </div>
  <div class="note"><b>Static demo.</b> This page shows the recorded runs from 26 Nov 2026 — every ticket, every score, every human decision. It cannot run a ticket live (no backend on a static page). The full app (FastAPI + Meko + Gemini, with live runs and human-in-the-loop approvals) is in the <a href="https://github.com/Rambbani97/orderloop-memory">GitHub repo</a>.</div>

  <h2>Results: memory (B) vs no memory (A)</h2>
  <div id="metrics"></div>
  <p class="small">Auto quality rubric 0–100 (diagnosis 30, steps 40, no hallucination 20, tone 10, verification bonus +5; pass ≥ 70). “Tokens / passed ticket” counts only tickets that passed quality in both conditions. Verified rate is the share of tickets whose fix passed the mock verification checks.</p>

  <h2>Human rating (M8)</h2>
  <div id="m8"></div>

  <h2>Ticket explorer</h2>
  <p class="small">36 synthetic tickets: 8 repeat clusters × 3 (first, repeat, repeat), 3 near-miss distractors, 9 unique. Click a ticket to see its runs, trace and fix.</p>
  <div class="filters" id="filters"></div>
  <input type="search" id="q" placeholder="Search tickets…">
  <table><thead><tr><th>Ticket</th><th>Kind</th><th class="num">A quality (mean of 3)</th><th class="num">B quality (mean of 3)</th><th>Memory</th><th>Verified</th></tr></thead><tbody id="rows"></tbody></table>
  <div id="detail"></div>

  <h2>Human-in-the-loop decisions</h2>
  <p class="small">Every fix the B agent proposed entered shared memory only after a human approved it in chat. 51 fixes proposed across B1–B3: <span id="hitl-count"></span>. Rejected fixes never entered memory.</p>
  <div id="hitl"></div>

  <h2>How it works</h2>
  <ul>
    <li><b>Two agents, one shared memory.</b> Triage routes, Specialist solves. Before solving, the agent must run <code>context_search</code> against the shared datapack.</li>
    <li><b>Condition A</b> never touches Meko (knowledge base served in-process). <b>Condition B</b> shares one datapack per run; fixes enter memory only after human approval.</li>
    <li><b>Dataset:</b> fictional product OrderLoop, 36 tickets per run, 3 runs per condition, fresh datapack per B run.</li>
    <li><b>Finding:</b> memory bought repeat-ticket quality (B repeat pass 66.7% vs A 46.2% in the human sample) but cost +41% tokens on tickets that passed in both conditions — no token savings.</li>
  </ul>
  <p class="small">License: MIT · <a href="https://github.com/Rambbani97/orderloop-memory">github.com/Rambbani97/orderloop-memory</a> · Built for ContextCon, deadline 17 Jan 2027.</p>
</main>
<script>
let D = null;
const fmt = (x, d=2) => (x === null || x === undefined) ? "—" : Number(x).toFixed(d);
async function load() {
  D = await (await fetch("data.json")).json();
  renderMetrics(); renderM8(); renderFilters(); renderRows(); renderHitl();
}
function renderMetrics() {
  const a = D.agg.A, b = D.agg.B;
  const row = (k, av, bv, f) => `<tr><td>${k}</td><td class="num">${f(av)}</td><td class="num">${f(bv)}</td></tr>`;
  document.getElementById("metrics").innerHTML =
    `<div class="grid">
      <div class="stat"><div class="v">${fmt(a.quality_mean)} vs ${fmt(b.quality_mean)}</div><div class="k">Auto quality mean (A vs B)</div></div>
      <div class="stat"><div class="v">${a.passed} vs ${b.passed}</div><div class="k">Passed / 108 (pass ≥ 70)</div></div>
      <div class="stat"><div class="v">${fmt(a.repeat_hit_rate*100,1)}% vs ${fmt(b.repeat_hit_rate*100,1)}%</div><div class="k">Repeat memory hit rate</div></div>
      <div class="stat"><div class="v">${fmt(a.tpt_passed,0)} vs ${fmt(b.tpt_passed,0)}</div><div class="k">Tokens / passed ticket</div></div>
    </div>
    <table><thead><tr><th>Metric (mean of 3 runs)</th><th class="num">A — no memory</th><th class="num">B — shared memory</th></tr></thead><tbody>
    ${row("Auto quality mean", a.quality_mean, b.quality_mean, x=>fmt(x))}
    ${row("Passed (of 108)", a.passed, b.passed, x=>x)}
    ${row("Verified rate", a.verified_rate, b.verified_rate, x=>fmt(x*100,1)+"%")}
    ${row("Repeat hit rate", a.repeat_hit_rate, b.repeat_hit_rate, x=>fmt(x*100,1)+"%")}
    ${row("Escalation rate", a.escalation_rate, b.escalation_rate, x=>fmt(x*100,1)+"%")}
    ${row("Mean seconds / ticket", a.m1_mean, b.m1_mean, x=>fmt(x,1)+"s")}
    ${row("Mean tokens / ticket", a.tokens_mean, b.tokens_mean, x=>fmt(x,0))}
    ${row("Tokens / passed ticket", a.tpt_passed, b.tpt_passed, x=>fmt(x,0))}
    ${row("Protocol violations", a.violations, b.violations, x=>x)}
    ${row("Cost (USD)", a.cost_usd, b.cost_usd, x=>"$"+fmt(x,2))}
    </tbody></table>`;
}
function renderM8() {
  const m = D.m8;
  document.getElementById("m8").innerHTML =
    `<p>72-item stratified sample (12 per run), rated by a human on the 0–100 rubric. Method: <b>${m.method}</b> — not a blind rating; the rater saw the agent's pre-labels. Pass (≥70) was identical in both conditions.</p>
    <table><thead><tr><th></th><th class="num">Mean</th><th class="num">Pass</th><th class="num">Mean tokens (passed-both tickets)</th></tr></thead><tbody>
    <tr><td>A — no memory</td><td class="num">${fmt(m.A.mean)}</td><td class="num">${m.A.pass_n}/36 (${fmt(m.A.pass_rate*100,1)}%)</td><td class="num">${fmt(m.A.mean_tokens,0)}</td></tr>
    <tr><td>B — shared memory</td><td class="num">${fmt(m.B.mean)}</td><td class="num">${m.B.pass_n}/36 (${fmt(m.B.pass_rate*100,1)}%)</td><td class="num">${fmt(m.B.mean_tokens,0)}</td></tr>
    </tbody></table>
    <p class="small">Repeat tickets: B wins (pass 66.7% vs A 46.2%). First-time tickets: A wins (81.8% vs 66.7%). On tickets passing in both conditions, B used +41% tokens (2,887 vs 2,047).</p>`;
}
let curFilter = "all";
function renderFilters() {
  const kinds = ["all","first-time","repeat","distractor","unique"];
  document.getElementById("filters").innerHTML = kinds.map(k =>
    `<button data-k="${k}" class="${k===curFilter?"on":""}">${k==="all"?"All":k}</button>`).join("");
  document.querySelectorAll("#filters button").forEach(b => b.onclick = () => { curFilter = b.dataset.k; renderFilters(); renderRows(); });
  document.getElementById("q").oninput = renderRows;
}
function meanQ(t, cond) {
  const rs = cond === "A" ? ["A1","A2","A3"] : ["B1","B2","B3"];
  return rs.reduce((s,r) => s + (t.runs[r]?t.runs[r].q:0), 0) / rs.length;
}
function renderRows() {
  const q = (document.getElementById("q").value || "").toLowerCase();
  const ids = Object.keys(D.tickets).sort().filter(id => {
    const t = D.tickets[id];
    if (curFilter !== "all" && t.kind !== curFilter) return false;
    if (q && !(id.toLowerCase().includes(q) || t.subject.toLowerCase().includes(q))) return false;
    return true;
  });
  document.getElementById("rows").innerHTML = ids.map(id => {
    const t = D.tickets[id];
    const aq = meanQ(t,"A"), bq = meanQ(t,"B");
    const mem = ["B1","B2","B3"].some(r => t.runs[r] && t.runs[r].used_memory) ? '<span class="ok">hit</span>' : '<span class="mut">—</span>';
    const ver = ["B1","B2","B3","A1","A2","A3"].some(r => t.runs[r] && t.runs[r].verified) ? '<span class="ok">yes</span>' : '<span class="mut">no</span>';
    return `<tr class="clickable" onclick="showDetail('${id}')"><td><b>${id}</b><br><span class="mut">${t.subject}</span></td><td>${t.kind}<br><span class="mut">${t.cluster}</span></td><td class="num">${fmt(aq)}</td><td class="num">${fmt(bq)}</td><td>${mem}</td><td>${ver}</td></tr>`;
  }).join("");
}
function showDetail(id) {
  const t = D.tickets[id];
  const runs = ["A1","A2","A3","B1","B2","B3"].map(r => {
    const x = t.runs[r];
    if (!x) return "";
    return `<tr><td>${r}</td><td class="num">${fmt(x.q)}</td><td>${x.verified?'<span class="ok">yes</span>':'<span class="mut">no</span>'}</td><td>${x.used_memory?'<span class="ok">memory</span>':'<span class="mut">—</span>'}</td><td>${x.hitl_status||"—"}</td><td class="num">${x.tokens}</td></tr>`;
  }).join("");
  const fixes = D.hitl.filter(h => h.ticket_id === id).map(h =>
    `<h3>Fix proposed in ${h.run} — <span class="${h.status==="approved"?"ok":"bad"}">${h.status}</span>${h.reject_reason?` (${h.reject_reason})`:""}</h3><pre>${esc(h.memory_text)}</pre>`).join("");
  const trace = (t.runs.B1 && t.runs.B1.trace) ? t.runs.B1.trace.map(e => `<li>${esc(e.event)}${e.memory_hits!==undefined?` — memory_hits: ${e.memory_hits}`:""}${e.reason?` — ${esc(e.reason)}`:""}</li>`).join("") : "<li class='mut'>No trace recorded.</li>";
  document.getElementById("detail").innerHTML =
    `<h3>${id} — ${esc(t.subject)}</h3>
     <p class="small">${esc(t.persona.name)} · ${esc(t.persona.role)} · ${esc(t.persona.company)} · ${esc(t.persona.plan)} plan · ${t.channel} · ${t.cluster} · ${t.kind}</p>
     <pre>${esc(t.body)}</pre>
     <h3>Runs</h3>
     <table><thead><tr><th>Run</th><th class="num">Quality</th><th>Verified</th><th>Memory</th><th>HITL</th><th class="num">Tokens</th></tr></thead><tbody>${runs}</tbody></table>
     <h3>Trace (B1)</h3><ul>${trace}</ul>${fixes}`;
  document.getElementById("detail").scrollIntoView({behavior:"smooth", block:"nearest"});
}
function esc(s) { return String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;"); }
function renderHitl() {
  const items = D.hitl;
  const ap = items.filter(i => i.status === "approved").length;
  const rj = items.filter(i => i.status === "rejected").length;
  document.getElementById("hitl-count").innerHTML = `<b>${ap} approved</b>, <b>${rj} rejected</b> (of ${items.length})`;
  document.getElementById("hitl").innerHTML = items.map(h =>
    `<div class="hitl"><b>${h.ticket_id}</b> · ${h.run} · ${h.cluster} — <span class="pill ${h.status==="approved"?"pass":"fail"}">${h.status}</span>${h.reject_reason?` <span class="mut">(${esc(h.reject_reason)})</span>`:""}<pre>${esc(h.memory_text)}</pre></div>`).join("");
}
load();
</script>
</body>
</html>
"""

README = """---
title: OrderLoop Memory — ContextCon Demo
emoji: 🧠
colorFrom: blue
colorTo: purple
sdk: static
pinned: false
---

# OrderLoop Memory — live demo (static)

Support agent that never solves the same ticket twice: it reuses approved fixes from shared memory (Meko) instead of solving from scratch.

This Space is a **static record of the runs executed on 26 Nov 2026** — all 216 resolutions, scores, traces and human-in-the-loop decisions. It cannot run a ticket live (no backend on a static page).

- **Theme:** ContextCon Theme 2 — "Never Solve It Twice"
- **Full code + methodology:** https://github.com/Rambbani97/orderloop-memory
- **Team:** Rambbani's Team (solo)
"""


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tickets = load_tickets()
    per_ticket = load_runs(tickets)
    for tid, t in tickets.items():
        per_ticket[tid].update(t)
    data = {
        "generated": "2026-11-26",
        "runs": RUNS,
        "agg": load_aggregates(),
        "m8": load_m8(),
        "tickets": per_ticket,
        "hitl": load_hitl(),
    }
    (OUT / "data.json").write_text(json.dumps(data), encoding="utf-8")
    (OUT / "index.html").write_text(HTML, encoding="utf-8")
    (OUT / "README.md").write_text(README, encoding="utf-8")
    n_hitl = len(data["hitl"])
    print(f"Wrote {OUT}/index.html + data.json ({len(data['tickets'])} tickets, "
          f"{n_hitl} HITL items, {sum(1 for t in per_ticket.values() for _ in t['runs'])} resolutions)")


if __name__ == "__main__":
    main()
