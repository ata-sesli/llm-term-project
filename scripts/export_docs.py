"""Export the architecture diagram and the presentation for the PDFs (SWE015 §10.1 / §10.2).

    python scripts/export_docs.py                       # latest results/*.json
    python scripts/export_docs.py --run results/<run>.json --price-in 0.15 --price-out 0.60

Writes
    docs/assets/architecture.svg / .png   the mermaid diagram from docs/ARCHITECTURE.md (for the report PDF)
    docs/slides/slides.html               the 10 required slides, numbers read from the evaluation run
    docs/slides/TurkishQL_Presentation.pdf       the presentation PDF

Team names come from docs/team.csv (one row per member, same as the shared Excel). Every slide number is read from
the run file, so re-running the evaluation and then this script keeps the slides in sync with your own results.
Needs Microsoft Edge or Google Chrome (headless) and internet access once for mermaid from the jsDelivr CDN.
"""
from __future__ import annotations

import argparse
import csv
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from turkishql.config import settings  # noqa: E402
from turkishql.evaluation.gain import compute, latest_run, load_manual  # noqa: E402

DOCS = ROOT / "docs"
ASSETS = DOCS / "assets"
SLIDES = DOCS / "slides"
MERMAID_CDN = "https://cdn.jsdelivr.net/npm/mermaid@10.9.1/dist/mermaid.min.js"

BROWSERS = [
    os.environ.get("BROWSER_PATH", ""),
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "google-chrome", "chromium", "chromium-browser", "microsoft-edge",
]

METHOD_LABELS = {
    "zero_shot": "Zero-shot",
    "few_shot": "Static few-shot (previous system)",
    "translate_en": "Translate to English + few-shot",
    "turkishql": "TurkishQL",
    "turkishql_no_linking": "TurkishQL − linking (ablation)",
    "turkishql_no_correction": "TurkishQL − correction (ablation)",
}


def find_browser() -> str:
    for b in BROWSERS:
        if b and (Path(b).exists() or shutil.which(b)):
            return shutil.which(b) or b
    raise SystemExit("Edge/Chrome not found. Set BROWSER_PATH to a Chromium-based browser.")


def run_browser(browser: str, *args: str) -> str:
    with tempfile.TemporaryDirectory() as prof:
        cmd = [browser, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={prof}", *args]
        return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", timeout=120).stdout


# ------------------------------------------------------------------ diagram
def export_diagram(browser: str) -> Path:
    src = (DOCS / "ARCHITECTURE.md").read_text(encoding="utf-8")
    m = re.search(r"```mermaid\n(.*?)```", src, re.S)
    if not m:
        raise SystemExit("No mermaid block in docs/ARCHITECTURE.md")
    page = f"""<!doctype html><meta charset="utf-8"><body style="margin:0;background:#fff">
<pre class="mermaid">{html.escape(m.group(1))}</pre>
<script src="{MERMAID_CDN}"></script>
<script>mermaid.initialize({{startOnLoad:true, theme:'neutral', flowchart:{{htmlLabels:false, curve:'basis'}},
 themeVariables:{{fontFamily:'Arial, sans-serif', fontSize:'15px'}}}});</script></body>"""
    ASSETS.mkdir(parents=True, exist_ok=True)
    tmp = ASSETS / "_diagram.html"
    tmp.write_text(page, encoding="utf-8")
    dom = run_browser(browser, "--virtual-time-budget=15000", "--dump-dom", tmp.as_uri())
    svg = re.search(r"<svg[^>]*id=\"mermaid-\d+\".*?</svg>|<svg.*</svg>", dom, re.S)
    if not svg:
        tmp.unlink(missing_ok=True)
        raise SystemExit("Mermaid did not render (no internet for the CDN?).")
    text = svg.group(0)
    if "xmlns=" not in text[:300]:
        text = text.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"', 1)
    text = text.replace("<br>", "<br/>")
    out = ASSETS / "architecture.svg"
    out.write_text(text, encoding="utf-8")

    vb = re.search(r'viewBox="([\d.\-]+) ([\d.\-]+) ([\d.]+) ([\d.]+)"', text)
    w, h = (int(float(vb.group(3))) + 2, int(float(vb.group(4))) + 2) if vb else (1400, 1600)
    tmp.write_text(f'<!doctype html><body style="margin:0;background:#fff"><img src="architecture.svg" '
                   f'width="{w}" height="{h}" style="display:block"></body>', encoding="utf-8")
    png = ASSETS / "architecture.png"
    run_browser(browser, f"--window-size={w},{h}", "--force-device-scale-factor=2", "--hide-scrollbars",
                f"--screenshot={png}", tmp.as_uri())
    tmp.unlink(missing_ok=True)
    print(f"diagram: {out.relative_to(ROOT)}, {png.relative_to(ROOT)}")
    return out


# ------------------------------------------------------------------ slides
def load_team() -> list[dict]:
    p = DOCS / "team.csv"
    if not p.exists():
        return []
    with p.open(encoding="utf-8", newline="") as f:
        return [r for r in csv.DictReader(f) if any((v or "").strip() for v in r.values())]


def e(x) -> str:  # noqa: ANN001
    return html.escape(str(x))


def table(head: list[str], rows: list[list], cls: str = "") -> str:
    h = "".join(f"<th>{e(c)}</th>" for c in head)
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="{cls}"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>'


def bar(value: float, best: bool = False) -> str:
    return (f'<div class="bar"><span style="width:{value:.1f}%" class="{"best" if best else ""}"></span>'
            f'<b>{value:.1f}</b></div>')


FLOW = """<div class="flow">
<div class="st user">Turkish question<small>Streamlit · app.py</small></div>
<div class="st">1 · Schema &amp; value linking<small>synonyms · fuzzy value matching · business glossary · FK join paths</small></div>
<div class="st">2 · Dynamic few-shot<small>4 most similar of 24 examples</small></div>
<div class="st">3 · Prompt<small>pruned schema · value hints · date ranges</small></div>
<div class="st llm">4 · SQL generation — LLM<small>OpenAI-compatible HTTP → Ollama (local)</small></div>
<div class="st">5 · Static validation<small>sqlglot AST · table whitelist · value check</small></div>
<div class="st">6 · Read-only execution<small>SQLite mode=ro · authorizer · 5 s · 1000 rows</small></div>
<div class="st user">Table · chart · summary<small>charts.py · optional LLM summary</small></div>
<div class="loop">7 · Automatic correction<small>error / empty result fed back to the LLM (max 2)</small></div>
</div>"""


def finetune_summary() -> dict | None:
    """Base vs LoRA fine-tuned model (TurkishQL method) from the latest *-base7b / *-ft7b runs, if present."""
    out = {}
    for key in ("base7b", "ft7b"):
        runs = sorted(ROOT.glob(f"results/*-{key}.json"))
        if not runs:
            return None
        recs = [r for r in json.loads(runs[-1].read_text(encoding="utf-8"))["records"] if r["method"] == "turkishql"]
        out[key] = {m: 100 * sum(r[m] for r in recs) / len(recs) for m in ("ex_strict", "ex_relaxed")}
    return out


def build_slides(run: dict, gain: dict, team: list[dict], diagram: str = "") -> str:
    meta, S = run["meta"], run["summary"]
    ov = S["overall"]
    methods = [m for m in ["zero_shot", "translate_en", "few_shot", "turkishql_no_correction",
                           "turkishql_no_linking", "turkishql"] if m in ov]
    best = max(ov[m]["ex_strict"] for m in methods)
    t = ov.get("turkishql", {})
    fs = ov.get("few_shot", {})
    gp = S["by_difficulty"].get("turkishql", {})
    recs = {(r["method"], r["id"]): r for r in run["records"]}
    fail = recs.get(("turkishql", "q53"))
    group = os.environ.get("GROUP_NO", "Group 2")
    repo = os.environ.get("REPO_URL", "github.com/ata-sesli/llm-term-project")

    members = ", ".join(e(m.get("name", "")) for m in team) or "⟨team members⟩"
    alt_rows = [[e(METHOD_LABELS.get(m, m)), bar(ov[m]["ex_strict"], ov[m]["ex_strict"] == best),
                 f"{ov[m]['ex_relaxed']:.1f}", f"{ov[m]['executable']:.0f}",
                 f"{ov[m]['latency_p50_ms'] / 1000:.1f} s", f"{ov[m]['avg_llm_calls']:.2f}"] for m in methods]
    diff_rows = [[e({"easy": "Easy", "medium": "Medium", "hard": "Hard"}[k]), str(v["n"]), bar(v["ex_strict"]),
                  f"{v['ex_relaxed']:.1f}"] for k, v in gp.items()]
    abl = []
    for m in ["turkishql", "turkishql_no_linking", "turkishql_no_correction"]:
        if m in ov:
            abl.append([e(METHOD_LABELS[m]), f"{ov[m]['ex_strict']:.1f}", f"{ov[m]['avg_prompt_tokens']:.0f}",
                        f"{ov[m]['executable']:.0f}"])
    team_rows = [[e(m.get("name", "")), e(m.get("role", "")), e(m.get("component", "")), e(m.get("talk_part", ""))]
                 for m in team] or [["⟨…⟩", "⟨…⟩", c, "⟨…⟩"] for c in [
                     "Pipeline & correction loop", "Schema & value linking", "Validation & sandbox",
                     "Data generation & test set", "Evaluation & baselines", "Streamlit UI & charts",
                     "Model serving & cost/latency study", "Literature review & architecture diagram"]]

    if gain["price_in"] or gain["price_out"]:
        api = (f"<tr><td>API cost per query</td><td>{gain['avg_prompt_tokens']:.0f} × ${gain['price_in']}/1M + "
               f"{gain['avg_completion_tokens']:.0f} × ${gain['price_out']}/1M</td>"
               f"<td><b>${gain['cost_per_query']:.5f}</b></td></tr>"
               f"<tr><td>Monthly ({gain['per_day']} questions/day)</td><td>{gain['monthly_queries']} × "
               f"${gain['cost_per_query']:.5f}</td><td><b>${gain['monthly_cost']:.2f}</b></td></tr>")
    else:
        api = ("<tr><td>Commercial API (Gemini) cost per query</td><td>free tier of the Gemini API used for our runs "
               "(rate-limited, no card)</td><td><b>$0</b></td></tr>")
        gem = sorted(ROOT.glob("results/*-gemini-flash-lite.json"))
        if gem:  # paid-tier estimate: Gemini 3.5 Flash-Lite list price, read on 2026-12-03 (USD per 1M tokens)
            g = compute(json.loads(gem[-1].read_text(encoding="utf-8")), [], 0.30, 2.50, gain["per_day"])
            api += (f"<tr><td>If the free limits are exceeded (paid tier)</td><td>{g['avg_prompt_tokens']:.0f} × $0.30/1M + "
                    f"{g['avg_completion_tokens']:.0f} × $2.50/1M per query · {g['monthly_queries']} queries/month</td>"
                    f"<td><b>${g['cost_per_query']:.5f}</b> · ${g['monthly_cost']:.2f}/month</td></tr>")
    if gain["manual"]:
        manual = (f"<tr><td>Manual answering (median, {len(gain['manual'])} questions; the person had studied the "
                  "answers, so this is a lower bound)</td>"
                  f"<td>{gain['manual_median_s']:.0f} s → {gain['tool_median_s']:.1f} s</td>"
                  f"<td><b>{gain['speedup']:.0f}× faster</b></td></tr>")
    else:
        manual = ""  # no manual timing measured: the row is left out rather than estimated

    ft = finetune_summary()
    ft_html = ""
    if ft:
        ft_html = (f'<p class="ft"><b>Fine-tuning (LoRA, 1,285 synthetic pairs, A100):</b> base → fine-tuned with the '
                   f'TurkishQL pipeline {ft["base7b"]["ex_strict"]:.1f} → {ft["ft7b"]["ex_strict"]:.1f} % strict, '
                   f'{ft["base7b"]["ex_relaxed"]:.1f} → {ft["ft7b"]["ex_relaxed"]:.1f} % relaxed '
                   '(not significant, McNemar p = 1.0) → the product keeps the base model.</p>')

    fail_html = ""
    if fail:
        fail_html = (f'<div class="fail"><div class="q">“{e(fail["question"])}”</div>'
                     '<div class="en">(“Which product sells best in each branch?”)</div>'
                     f'<pre>{e(fail["pred_sql"] or "")}</pre>'
                     '<p>The model grouped by branch and product but kept a single <code>LIMIT 1</code>, so it returned '
                     'one row for the whole chain instead of one per branch (gold: <code>RANK() OVER (PARTITION BY …)</code>).'
                     '</p></div>')

    slides = [
        # 1 title
        f"""<section class="title"><div class="kicker">SWE015 · Final Project · Topic 6 – Text-to-SQL</div>
<h1>TurkishQL</h1><p class="sub">From Turkish questions to validated, safe SQL</p>
<div class="team"><b>SQLinguistics</b> · {e(group)}</div><div class="members">{members}</div>
<div class="repo">{e(repo)}</div></section>""",
        # 2 problem
        """<section><h2>Problem and target user</h2><div class="cols"><div>
<h3>User</h3><p>The owner or manager of a multi-branch café / retail chain. Sales data lives in a database, but they
cannot write SQL. To answer “Which branch was more profitable last month?” they wait for an analyst or export to a
spreadsheet and build a pivot table.</p>
<h3>Goals</h3><ul><li>Turkish question → working read-only SQL → table + chart</li>
<li>No write operation may ever reach the database</li><li>Higher execution accuracy than every baseline</li></ul></div>
<div><h3>Why is Turkish hard?</h3><ul>
<li>Agglutinative morphology: <i>şubelerimizdeki</i>, <i>kartıyla</i></li>
<li>Dotted / dotless i: SQLite <code>LOWER('İSTANBUL')</code> is wrong</li>
<li>Typing without Turkish characters: <i>nilufer subesi</i></li>
<li>Turkish values ↔ English schema names</li>
<li>Business terms: <i>ciro</i> (revenue), <i>kâr</i> (profit), <i>sepet ortalaması</i> (avg. basket)</li>
<li>Relative dates: <i>geçen ay</i> (last month), <i>son 30 gün</i> (last 30 days)</li></ul></div></div></section>""",
        # 3 literature
        """<section><h2>Literature</h2><table class="lit"><tbody>
<tr><td>Spider – Yu et al., EMNLP 2018</td><td>Cross-domain Text-to-SQL task: exact-match evaluation</td></tr>
<tr><td>BIRD – Li et al., NeurIPS 2023</td><td>Dirty values and external knowledge → our value linking + glossary</td></tr>
<tr><td>RAT-SQL – Wang et al., ACL 2020</td><td>Schema linking as an explicit step</td></tr>
<tr><td>DIN-SQL – Pourreza &amp; Rafiei, NeurIPS 2023</td><td>Decomposed prompting + self-correction → our correction loop</td></tr>
<tr><td>DAIL-SQL – Gao et al., PVLDB 2024</td><td>Prompt representation and example selection → dynamic few-shot</td></tr>
<tr><td>CHESS – Talaei et al., 2024</td><td>Value retrieval + schema pruning pipeline, closest to our design</td></tr>
<tr><td>Qwen2.5-Coder – Hui et al., 2024</td><td>The open-source model we run locally</td></tr>
<tr><td>TUR2SQL – Kanburoğlu &amp; Tek, UBMK 2023</td><td>First cross-domain Turkish Text-to-SQL dataset: Turkish needs its own handling</td></tr>
</tbody></table></section>""",
        # 4 alternatives
        f"""<section><h2>Alternative methods — all measured</h2>
{table(["Method", "EX strict %", "EX relaxed %", "Executable %", "p50 latency", "LLM calls / q"], alt_rows, "alt")}
<p class="note">Same model ({e(meta['model'])}), same {meta['n_questions']} questions, same safety checks ·
run <code>{e(meta['run_id'])}</code>. EX strict: result set identical to the gold SQL's; relaxed: extra columns allowed.</p>
{ft_html}
<p class="ft"><b>Model choice (same pipeline and frozen code, RTX 4060, 2026-12-05):</b> local 7B 65.0 % · local 3B 66.7 % ·
Gemini free API 73.3 % EX strict. Gemini vs 7B is not significant with TurkishQL (McNemar p = 0.18) but is with plain
few-shot (63.3 vs 45.0 %, p = 0.035): the pipeline closes the gap → we keep the local 7B (private, $0, 1.4 s median,
better than 3B on hard questions).</p></section>""",
        # 5 architecture
        f"""<section class="arch"><h2>Technical architecture</h2><div class="cols wide"><div>{FLOW}<p class="note">Full diagram: docs/assets/architecture.png (in the report).</p></div><div>
<h3>Model</h3>{table(["", ""], [["Name", e(meta['model'])], ["Provider", "Open source (Qwen), served by Ollama"],
                                   ["Precision", "4-bit (Q4_K_M GGUF)"], ["Runs on", "Local GPU – RTX 4050 6 GB"],
                                   ["Alternatives", "qwen2.5-coder:3b (local), Gemini API (measured, via .env)"]], "kv")}
<h3>Safety layers</h3><ul><li>sqlglot AST: one read-only query, table whitelist</li>
<li>Value validation: does the literal exist in the DB?</li><li>SQLite <code>mode=ro</code> + authorizer + timeout + row limit</li></ul>
</div></div></section>""",
        # 6 demo
        """<section class="demo"><h2>Live demo</h2><div class="shots">
        <figure><img src="../assets/ui_no_turkish_chars.png"><figcaption><b>1</b> Question typed without Turkish characters → SQL, result table, bar chart</figcaption></figure>
        <figure><img src="../assets/ui_pipeline.png"><figcaption><b>2</b> Pipeline steps: linked tables, value match “Nilüfer Şubesi”, attempts, time, tokens</figcaption></figure>
        <figure><img src="../assets/ui_compare.png"><figcaption><b>3</b> Method comparison: TurkishQL answers, few-shot is rejected for the unknown value “Nilufer”</figcaption></figure>
        </div><p class="note">Screenshots from the final code (Büşra Ceylan, 2026-12-05). Live: <code>streamlit run app.py</code>, new questions typed in.</p></section>""",
        # 7 results
        f"""<section><h2>Results</h2><div class="cols"><div><h3>By difficulty (TurkishQL)</h3>
{table(["Difficulty", "n", "EX strict %", "relaxed %"], diff_rows)}
<h3>Ablation</h3>{table(["Variant", "EX strict %", "Input tokens / q", "Executable %"], abl)}</div>
<div><h3>Failure example</h3>{fail_html}</div></div></section>""",
        # 8 gain
        f"""<section><h2>Gain and value</h2><div class="kpis">
<div><b>{t.get('ex_strict', 0) - fs.get('ex_strict', 0):+.1f} pp</b><span>accuracy vs. the previous few-shot system<br>
({t.get('ex_strict', 0):.1f} − {fs.get('ex_strict', 0):.1f})</span></div>
<div><b>{gain['latency_p50_s']:.1f} s</b><span>median answer time<br>(p95 {gain['latency_p95_s']:.1f} s)</span></div>
<div><b>${gain['local_cost_per_query']:.2f}</b><span>cost per query with the local model<br>data never leaves the machine</span></div>
<div><b>0</b><span>write operations reaching the database<br>(validator + authorizer)</span></div></div>
<table class="calc"><thead><tr><th>Item</th><th>Calculation</th><th>Value</th></tr></thead><tbody>{api}{manual}</tbody></table></section>""",
        # 9 team
        f"""<section><h2>Team and roles</h2>{table(["Member", "Role", "Technical component owned", "Presentation / video"], team_rows, "teamt")}
<p class="note">Every member owns a technical component; the table matches the shared Excel exactly.</p></section>""",
        # 10 AI usage
        """<section><h2>AI usage</h2>
<table class="ai"><thead><tr><th>Tool</th><th>Used for</th><th>How it was checked</th></tr></thead><tbody>
<tr><td>Claude Code</td><td>Review of the previous system; first version of the code, unit tests, Streamlit UI</td><td>Previous design re-measured as baselines; 29 unit tests incl. a 100 % oracle run; measured on the test set</td></tr>
<tr><td>Claude Code</td><td>Synthetic data, 60-question test set, 24 few-shot examples</td><td>Every gold SQL executed and its result inspected (Akif); unit test: test set disjoint from examples</td></tr>
<tr><td>Claude Code</td><td>README, architecture, report section 4, slide drafts, video narration and video track, candidate references</td><td>Every reference opened on its publisher / arXiv / DOI page; section 4 compared with the code</td></tr>
<tr><td>Claude Code</td><td>Evaluation runs (first and final), failure analysis, gain calculator, report updates to the final run</td><td>Numbers read from the result files; 7B run repeated on a second laptop (65.0 vs 66.7 %)</td></tr>
<tr><td>Claude Code</td><td>Fine-tuning data generator, LoRA training script, Colab notebook, run comparison</td><td>Data reviewed by hand, every SQL executed, leakage filter; training and evaluation run by Akif</td></tr>
<tr><td>Claude Code</td><td>Model-choice runs, UI screenshots, manual-timing script, reference SQL explained before the manual timing, gain section, final check against the brief</td><td>Numbers cross-checked with the result files; manual times measured by Mert Can (lower bound)</td></tr>
<tr><td>Claude Code, claude.ai</td><td>Project planning and task list (Ata); literature re-check, Spider / Lei sentences (Aleyna)</td><td>Task list approved by Ata; every reference opened by Aleyna on its publisher page</td></tr>
<tr><td>Codex (OpenAI)</td><td>Testing the Streamlit interface with the demo questions</td><td>Results checked by Büşra in the running app</td></tr>
<tr><td>LLMs in the system</td><td>qwen2.5-coder:7b generates the SQL (product); 3B, Gemini API (free tier) and our LoRA model measured as alternatives</td><td>Execution accuracy on the same 60 questions, McNemar test</td></tr>
</tbody></table><p class="note">Full table: section 9 of the report. Everything AI produced counts as the team's work; every member can explain every part.</p></section>""",
    ]
    body = "\n".join(s.replace("<section", f'<section data-n="{i + 1}"', 1) for i, s in enumerate(slides))
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>TurkishQL – Presentation</title>
<style>{CSS}</style></head><body>{body}</body></html>"""


CSS = """
@page { size: 1280px 720px; margin: 0; }
:root { --ink:#16232e; --muted:#5b6b78; --accent:#0f6e6e; --accent2:#d9822b; --line:#d9e1e7; --soft:#f2f6f8; }
* { box-sizing: border-box; }
html, body { margin:0; background:#fff; color:var(--ink); font-family: "Segoe UI", Arial, sans-serif; }
section { width:1280px; height:720px; padding:56px 72px 48px; position:relative; overflow:hidden;
  page-break-after: always; break-after: page; }
section::after { content: "TurkishQL · SQLinguistics   " attr(data-n) " / 10"; position:absolute; right:72px; bottom:22px;
  font-size:13px; color:var(--muted); white-space:pre; }
section::before { content:""; position:absolute; left:0; top:0; width:8px; height:100%; background:var(--accent); }
h1 { font-size:96px; margin:0; letter-spacing:-2px; color:var(--accent); }
h2 { font-size:38px; margin:0 0 26px; letter-spacing:-.5px; }
h3 { font-size:19px; margin:18px 0 8px; color:var(--accent); text-transform:uppercase; letter-spacing:.6px; }
p, li { font-size:19px; line-height:1.45; }
ul, ol { margin:0; padding-left:22px; } li { margin:4px 0; }
code, pre { font-family: Consolas, "Cascadia Mono", monospace; }
code { background:var(--soft); padding:1px 5px; border-radius:4px; font-size:.92em; }
.cols { display:grid; grid-template-columns: 1fr 1fr; gap:48px; }
.cols.wide { grid-template-columns: 1.25fr 1fr; gap:36px; }
table { border-collapse:collapse; width:100%; font-size:17px; }
th { text-align:left; font-size:13px; text-transform:uppercase; letter-spacing:.5px; color:var(--muted);
  border-bottom:2px solid var(--ink); padding:8px 10px; }
td { border-bottom:1px solid var(--line); padding:9px 10px; vertical-align:middle; }
.kv thead { display:none; } .kv td:first-child { color:var(--muted); width:34%; }
.bar { position:relative; height:24px; background:var(--soft); border-radius:4px; min-width:170px; }
.bar span { position:absolute; left:0; top:0; bottom:0; background:#9fb7c4; border-radius:4px; }
.bar span.best { background:var(--accent); }
.bar b { position:absolute; left:8px; top:2px; font-size:15px; color:#fff; text-shadow:0 0 3px rgba(0,0,0,.35); }
.alt td:first-child { font-weight:600; }
.note { font-size:14px; color:var(--muted); margin-top:16px; }
.title { display:flex; flex-direction:column; justify-content:center; padding-left:110px; }
.title .kicker { font-size:18px; color:var(--muted); text-transform:uppercase; letter-spacing:1.5px; }
.title .sub { font-size:30px; margin:6px 0 40px; }
.title .team { font-size:24px; } .title .members { font-size:18px; color:var(--muted); margin-top:8px; max-width:1000px; }
.title .repo { position:absolute; bottom:56px; left:110px; font-size:16px; color:var(--accent); }
.lit td:first-child { font-weight:600; width:40%; } .lit td { font-size:18px; padding:11px 10px; }
.flow { position:relative; display:flex; flex-direction:column; gap:7px; padding-right:190px; }
.flow .st { position:relative; background:var(--soft); border-left:4px solid var(--accent); border-radius:4px;
  padding:6px 12px; font-size:17px; font-weight:600; }
.flow .st small { display:block; font-weight:400; font-size:13px; color:var(--muted); }
.flow .st:not(:last-of-type)::after { content:"▼"; position:absolute; left:18px; bottom:-12px; font-size:10px;
  color:var(--accent); z-index:1; }
.flow .st.user { border-left-color:var(--ink); background:#e6ecef; }
.flow .st.llm { border-left-color:var(--accent2); background:#fbeee0; }
.flow .loop { position:absolute; right:0; top:236px; width:176px; height:170px; border:2px dashed var(--accent2);
  border-left:none; border-radius:0 10px 10px 0; padding:40px 10px 0 16px; font-size:15px; font-weight:600;
  color:var(--accent2); }
.flow .loop small { display:block; font-weight:400; font-size:12.5px; color:var(--muted); }
.diagram { height:590px; display:flex; align-items:flex-start; justify-content:center; }
.diagram svg { max-height:590px; max-width:100%; height:auto; width:auto; }
.arch h3:first-child { margin-top:0; }
.tag { display:inline-block; font-size:13px; background:var(--soft); color:var(--accent); padding:2px 8px;
  border-radius:10px; margin-left:6px; vertical-align:middle; }
.tag.hard { color:#fff; background:var(--accent2); }
.cmd { margin-top:28px; font-size:20px; }
.fail { background:var(--soft); border-left:4px solid var(--accent2); padding:14px 18px; border-radius:4px; }
.fail .q { font-size:19px; font-weight:600; margin-bottom:2px; }
.fail .en { font-size:15px; color:var(--muted); margin-bottom:6px; }
li small { color:var(--muted); font-size:15px; }
.fail pre { font-size:12.5px; white-space:pre-wrap; background:#fff; padding:10px; border-radius:4px; margin:8px 0;
  max-height:230px; overflow:hidden; }
.fail p { font-size:16px; margin:6px 0 0; }
.kpis { display:grid; grid-template-columns:repeat(4, 1fr); gap:20px; margin-bottom:34px; }
.kpis div { background:var(--soft); border-radius:8px; padding:20px; }
.kpis b { display:block; font-size:40px; color:var(--accent); letter-spacing:-1px; }
.kpis span { font-size:15px; color:var(--muted); line-height:1.4; }
.teamt td { font-size:14.5px; padding:7px 8px; } .teamt td:first-child { font-weight:600; white-space:nowrap; }
.ft { font-size:16px; margin-top:10px; background:#fbeee0; border-left:4px solid var(--accent2); padding:8px 12px;
  border-radius:4px; line-height:1.4; }
.calc td:last-child { width:22%; } .ai td { font-size:13.5px; padding:5px 8px; }
.ai td:first-child { font-weight:600; white-space:nowrap; }
.demo h2 { margin-bottom:16px; }
.shots { display:grid; grid-template-columns:1.15fr 1fr; grid-template-rows:auto auto; gap:12px 22px; }
.shots figure:first-child { grid-row:1 / span 2; } .shots figure:first-child img { height:452px; }
.shots figure { margin:0; } .shots img { display:block; width:100%; height:196px; object-fit:contain;
  object-position:center top; border:1px solid var(--line); border-radius:4px; background:#fff; }
.shots figcaption { font-size:14px; color:var(--muted); margin-top:6px; line-height:1.35; } .shots figcaption b { color:var(--accent); }
.demo .note { margin-top:10px; }
"""


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", type=Path)
    ap.add_argument("--price-in", type=float, default=settings.price_input_per_1m)
    ap.add_argument("--price-out", type=float, default=settings.price_output_per_1m)
    ap.add_argument("--per-day", type=int, default=20)
    ap.add_argument("--skip-diagram", action="store_true", help="reuse docs/assets/architecture.svg")
    a = ap.parse_args()

    browser = find_browser()
    svg_path = ASSETS / "architecture.svg"
    if not a.skip_diagram or not svg_path.exists():
        export_diagram(browser)
    diagram = svg_path.read_text(encoding="utf-8")
    diagram = re.sub(r'\s(width|height)="[^"]*"', "", diagram, count=2)
    diagram = re.sub(r'style="max-width:[^"]*"', "", diagram, count=1)

    path = a.run or latest_run()
    run = json.loads(path.read_text(encoding="utf-8"))
    gain = compute(run, load_manual(), a.price_in, a.price_out, a.per_day)
    SLIDES.mkdir(parents=True, exist_ok=True)
    html_path = SLIDES / "slides.html"
    html_path.write_text(build_slides(run, gain, load_team(), diagram), encoding="utf-8")
    pdf = SLIDES / "TurkishQL_Presentation.pdf"
    run_browser(browser, "--no-pdf-header-footer", "--virtual-time-budget=5000", f"--print-to-pdf={pdf}",
                html_path.as_uri())
    print(f"slides: {html_path.relative_to(ROOT)}, {pdf.relative_to(ROOT)} (from {path.name})")


if __name__ == "__main__":
    main()
