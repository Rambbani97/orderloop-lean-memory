#!/usr/bin/env python3
"""Generate the Challenge 8 M8 phone-rating widget HTML from the 72-item sample.

TRUE BLIND pass (blind_human_rating skill):
  - NO assistant suggestion anywhere ("Saran Jarvis" removed).
  - NO auto score anywhere (no m8_quality_auto lookup at all).
  - Controls start BLANK: number input empty, slider thumb hidden until the
    rater chooses a value, verdict "Belum dipilih", Save disabled until chosen.
  - Rater sees only the item + the 0-100 scale (both ends labelled) + rubric
    + ground-truth collapsible.
  - BILINGUAL (28 Nov 2026, user blocker: English): each item shows the
    INDONESIAN text first; the original English sits in a collapsible
    <details> "Teks asli (Inggris)" below it. Translations live in
    files/m8-rating/m8-rating-sample-72-id.json (blind_id-keyed); the
    original English sample file is untouched.

Output: hidden_files/m8-rating-widget.html  (embedded data, <1MB)
State: window.hatchWidget bridge {scores: {blind_id: 0-100}, idx: int}
"""
import json
from pathlib import Path

GOAL = Path.home() / "workspace/goals/contextcon-challenge-8-entry"
items = json.loads((GOAL / "files/m8-rating/m8-rating-sample-72.json").read_text())
items_id = json.loads((GOAL / "files/m8-rating/m8-rating-sample-72-id.json").read_text())
assert len(items) == 72 and len(items_id) == 72
id_by_blind = {i["blind_id"]: i for i in items_id}
assert [i["blind_id"] for i in items] == [i["blind_id"] for i in items_id]

# Data embedded in the widget: item content only. No run/condition labels,
# no auto scores, no suggestions. Blind ids S-001..S-072 only.
# Indonesian fields are primary; *_en holds the original English.
data = []
for i in items:
    t = id_by_blind[i["blind_id"]]
    data.append(
        {
            "blind_id": i["blind_id"],
            "ticket_subject": t["ticket_subject"],
            "ticket_body": t["ticket_body"],
            "fix_text": t["fix_text"],
            "gt_cause": t["ground_truth_root_cause"],
            "gt_fix": t["ground_truth_correct_fix"],
            "ticket_subject_en": i["ticket_subject"],
            "ticket_body_en": i["ticket_body"],
            "fix_text_en": i["fix_text"],
            "gt_cause_en": i["ground_truth_root_cause"],
            "gt_fix_en": i["ground_truth_correct_fix"],
            "text_source": i["text_source"],
        }
    )
data_json = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
seed_json = json.dumps({"scores": {}, "idx": 0}, ensure_ascii=False).replace("<", "\\u003c")

HTML = r"""<div id="m8app" style="font-family:system-ui,-apple-system,sans-serif;color:var(--hatch-widget-text);background:var(--hatch-widget-bg);padding:12px;box-sizing:border-box;max-width:640px;margin:0 auto;">
<style>
#m8app .card{background:var(--hatch-widget-surface);border:1px solid var(--hatch-widget-border);border-radius:12px;padding:12px;margin:10px 0}
#m8app .box{background:var(--hatch-widget-surface-muted);border:1px solid var(--hatch-widget-border);border-radius:8px;padding:10px;max-height:180px;overflow:auto;white-space:pre-wrap;font-size:14px;line-height:1.5;margin:6px 0}
#m8app .lbl{font-size:12px;font-weight:700;letter-spacing:.04em;color:var(--hatch-widget-muted);text-transform:uppercase;margin:10px 0 2px}
#m8app button{font-size:16px;padding:12px 16px;border-radius:10px;border:1px solid var(--hatch-widget-border);background:var(--hatch-widget-surface);color:var(--hatch-widget-text);min-height:48px;cursor:pointer}
#m8app button.primary{background:var(--hatch-widget-accent);color:var(--hatch-widget-on-accent);border-color:var(--hatch-widget-accent);font-weight:700}
#m8app button:disabled{opacity:.45}
#m8app .row{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}
#m8app .row button{flex:1}
#m8app .quick button{flex:1;padding:10px 4px;font-size:15px}
#m8app input[type=range]{width:100%;height:36px}
#m8app input[type=range].unset{opacity:.45}
#m8app input[type=range].unset::-webkit-slider-thumb{opacity:0}
#m8app input[type=range].unset::-moz-range-thumb{opacity:0}
#m8app .bar{height:10px;border-radius:6px;background:var(--hatch-widget-surface-muted);overflow:hidden;margin:6px 0}
#m8app .bar>i{display:block;height:100%;background:var(--hatch-widget-accent)}
#m8app details{font-size:14px}
#m8app summary{cursor:pointer;font-weight:600;padding:6px 0}
#m8app .verdict{font-size:18px;font-weight:700;margin:6px 0}
#m8app .note{font-size:13px;color:var(--hatch-widget-muted)}
#m8app .scaleends{display:flex;justify-content:space-between;font-size:13px;color:var(--hatch-widget-muted)}
</style>
<div style="display:flex;justify-content:space-between;align-items:baseline">
<b style="font-size:18px">Rating M8 — 72 item</b>
<span id="prog" style="font-size:14px;color:var(--hatch-widget-muted)"></span>
</div>
<div class="bar"><i id="barfill" style="width:0%"></i></div>
<details><summary>Rubrik (lulus ≥ 70)</summary>
<div style="font-size:14px;line-height:1.6">Diagnosis 30 · Langkah 40 · Tanpa halusinasi 20 · Nada 10 · Bonus verifikasi +5.<br>Beri skor total 0–100 sesuai rubrik, dari penilaianmu sendiri. Nilai isi fix vs ground truth.</div></details>
<div id="view"></div>
<script>
const ITEMS = __DATA__;
const SEED = __SEED__;
let state = SEED;
let cur = null;
function el(tag, text, cls){ const e=document.createElement(tag); if(text!=null) e.textContent=text; if(cls) e.className=cls; return e; }
function enDetails(text){ const d=document.createElement('details'); d.appendChild(el('summary','Teks asli (Inggris)')); d.appendChild(el('div', text,'box')); return d; }
function load(){ try{ state = window.hatchWidget.getState(SEED) || SEED; }catch(e){} if(!state.scores) state.scores={}; if(state.idx==null) state.idx=0; render(); }
window.addEventListener('hatch-widget-state', function(e){ if(e.detail && e.detail.state){ state=e.detail.state; render(); } });
function persist(){ try{ window.hatchWidget.setState(state); }catch(e){} }
function done(){ return Object.keys(state.scores).length; }
function render(){
  const v=document.getElementById('view'); v.innerHTML='';
  document.getElementById('prog').textContent = done() + '/72 dinilai';
  document.getElementById('barfill').style.width = Math.round(done()/72*100) + '%';
  if(done()>=72){
    const c=el('div',null,'card');
    c.appendChild(el('b','Selesai — 72/72 sudah dinilai.'));
    c.appendChild(el('p','Kabarin Jarvis di chat kalau sudah selesai, nanti Jarvis buka kunci dan hitung hasilnya. Terima kasih, bang.'));
    const b=el('button','Lihat lagi item pertama',''); b.onclick=function(){ state.idx=0; persist(); render(); };
    c.appendChild(b); v.appendChild(c); return;
  }
  if(state.idx<0) state.idx=0; if(state.idx>=ITEMS.length) state.idx=ITEMS.length-1;
  const it=ITEMS[state.idx];
  const saved = state.scores[it.blind_id];
  cur = (saved!=null) ? saved : null;
  const card=el('div',null,'card');
  const head=el('div',null,''); head.style.display='flex'; head.style.justifyContent='space-between';
  head.appendChild(el('b', it.blind_id + '  ·  item ' + (state.idx+1) + '/72'));
  head.appendChild(el('span', saved!=null ? ('Skor tersimpan: ' + saved) : 'Belum dinilai'));
  card.appendChild(head);
  card.appendChild(el('div', it.ticket_subject)); card.lastChild.style.cssText='font-size:17px;font-weight:700;margin:8px 0';
  if(it.text_source==='ops_reconstruction'){
    const n=el('div','Catatan: teks fix ini rekonstruksi dari trace operasi (bukan teks asli) — nilai berdasarkan operasi yang dieksekusi dan hasil verifikasinya.','note'); card.appendChild(n);
  }
  card.appendChild(el('div','Tiket','lbl')); const tb=el('div', it.ticket_body,'box'); card.appendChild(tb);
  card.appendChild(enDetails(it.ticket_subject_en + '\n\n' + it.ticket_body_en));
  card.appendChild(el('div','Fix yang dinilai','lbl')); const fb=el('div', it.fix_text,'box'); card.appendChild(fb);
  card.appendChild(enDetails(it.fix_text_en));
  const det=document.createElement('details'); const sum=el('summary','Ground truth (pembanding)'); det.appendChild(sum);
  det.appendChild(el('div','Akar masalah: ' + it.gt_cause)); det.lastChild.style.cssText='font-size:14px;line-height:1.5;margin:4px 0';
  det.appendChild(el('div','Fix yang benar: ' + it.gt_fix)); det.lastChild.style.cssText='font-size:14px;line-height:1.5;margin:4px 0';
  const gtd=document.createElement('details'); gtd.appendChild(el('summary','Teks asli (Inggris)'));
  gtd.appendChild(el('div','Akar masalah: ' + it.gt_cause_en)); gtd.lastChild.style.cssText='font-size:14px;line-height:1.5;margin:4px 0';
  gtd.appendChild(el('div','Fix yang benar: ' + it.gt_fix_en)); gtd.lastChild.style.cssText='font-size:14px;line-height:1.5;margin:4px 0';
  det.appendChild(gtd);
  card.appendChild(det);
  card.appendChild(el('div','Skor total (0–100)','lbl'));
  const ends=el('div',null,'scaleends');
  ends.appendChild(el('span','0 — tidak bisa dipakai'));
  ends.appendChild(el('span','100 — sempurna'));
  card.appendChild(ends);
  const range=document.createElement('input'); range.type='range'; range.min=0; range.max=100; range.step=1;
  if(saved!=null){ range.value=saved; } else { range.className='unset'; range.value=0; }
  card.appendChild(range);
  const num=document.createElement('input'); num.type='number'; num.min=0; num.max=100; num.placeholder='—';
  if(saved!=null){ num.value=saved; }
  num.style.cssText='width:90px;font-size:18px;padding:8px;border-radius:8px;border:1px solid var(--hatch-widget-border);background:var(--hatch-widget-surface);color:var(--hatch-widget-text)';
  const verdict=el('div','', 'verdict');
  function showVerdict(){
    if(cur==null){ verdict.textContent='Belum dipilih — ketuk angka atau isi skor.'; }
    else { verdict.textContent = cur + ' — ' + (cur>=70 ? 'Lulus' : 'Belum lulus'); }
  }
  function setScore(s){
    s=Math.max(0,Math.min(100,parseInt(s,10)));
    if(isNaN(s)) return;
    cur=s; range.value=s; num.value=s; range.classList.remove('unset'); showVerdict(); saveBtn.disabled=false;
  }
  function clearScore(){
    cur=null; num.value=''; range.classList.add('unset'); showVerdict(); saveBtn.disabled=true;
  }
  range.oninput=function(){ setScore(range.value); };
  num.oninput=function(){ if(num.value===''||num.value==null){ clearScore(); } else { setScore(num.value); } };
  const mid=el('div',null,''); mid.style.cssText='display:flex;gap:10px;align-items:center;margin:6px 0'; mid.appendChild(num); mid.appendChild(verdict); card.appendChild(mid);
  const q=el('div',null,'row quick');
  [0,50,70,85,100].forEach(function(s){ const b=el('button',String(s)); b.onclick=function(){ setScore(s); }; q.appendChild(b); });
  card.appendChild(q); card.appendChild(el('div','Ketuk angka cepat, ketik skor, atau geser slider — lalu simpan.','note'));
  const row=el('div',null,'row');
  const prev=el('button','← Sebelumnya'); prev.disabled = state.idx===0;
  prev.onclick=function(){ state.idx=Math.max(0,state.idx-1); persist(); render(); };
  const saveBtn=el('button', state.idx>=ITEMS.length-1 ? 'Simpan' : 'Simpan & lanjut →','primary');
  saveBtn.disabled = (cur==null);
  saveBtn.onclick=function(){ if(cur==null) return; state.scores[it.blind_id]=cur; if(state.idx<ITEMS.length-1){ state.idx=state.idx+1; } persist(); render(); };
  row.appendChild(prev); row.appendChild(saveBtn); card.appendChild(row);
  const row2=el('div',null,'row');
  const jump=el('button','Ke item yang belum dinilai');
  jump.onclick=function(){ for(let k=0;k<ITEMS.length;k++){ if(state.scores[ITEMS[k].blind_id]==null){ state.idx=k; persist(); render(); return; } } };
  row2.appendChild(jump); card.appendChild(row2);
  v.appendChild(card);
  showVerdict();
}
load();
</script></div>
"""
HTML = HTML.replace("__DATA__", data_json).replace("__SEED__", seed_json)
out = GOAL / "hidden_files/m8-rating-widget.html"
out.write_text(HTML, encoding="utf-8")
print("wrote", out, len(HTML), "bytes")
# verification: embedded data carries only the allowed keys (no run/condition/
# saran/score fields); no suggestion or auto-score markers in the HTML.
# NOTE: bare "saran" is NOT checked — the word occurs legitimately inside
# translated Indonesian prose; the '"saran"' JSON-key check below is the real
# leak test (a suggestion would be embedded as a "saran" field).
EXPECTED_KEYS = {"blind_id", "ticket_subject", "ticket_body", "fix_text",
                 "gt_cause", "gt_fix", "ticket_subject_en", "ticket_body_en",
                 "fix_text_en", "gt_cause_en", "gt_fix_en", "text_source"}
assert all(set(d.keys()) == EXPECTED_KEYS for d in data), "unexpected data keys"
assert all(d[k].strip() for d in data for k in EXPECTED_KEYS - {"blind_id", "text_source"}), "empty field in widget data"
txt = out.read_text()
for marker in ('"BASE1"', '"BASE2"', '"BASE3"', '"LEAN1"', '"LEAN2"', '"LEAN3"',
               '"condition"', '"saran"', "m8_quality_auto", "Saran Jarvis"):
    assert marker not in txt, f"leak: {marker}"
assert "range.className='unset'" in txt and "cur = (saved!=null) ? saved : null" in txt
assert "SEED_STATE" not in txt
print("widget checks: no run/condition labels, no saran, no auto scores, blank-start logic present")
print("size <1MB:", len(HTML) < 1_000_000)
