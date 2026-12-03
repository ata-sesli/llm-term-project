"""Compare evaluation runs (results/*.json) side by side, e.g. base vs fine-tuned model.

    python scripts/compare_runs.py base7b=results/...-base7b.json ft7b=results/...-ft7b.json \
        [laptop_q4=results/...-qwen7b-v2.json] --a base7b --b ft7b --out results/finetune_comparison.md

Writes one Markdown file: overall accuracy per run and method, accuracy by difficulty and category,
the questions that flipped between run A and run B (per method), and an exact McNemar test on those flips.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from math import comb
from pathlib import Path


def load(path: str) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    recs = {(r["method"], r["id"]): r for r in data["records"]}
    return {"meta": data["meta"], "recs": recs}


def pct(xs: list[bool]) -> str:
    return f"{100 * sum(xs) / len(xs):.1f}" if xs else "-"


def median(xs: list[float]) -> float:
    s = sorted(xs)
    n = len(s)
    return (s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2) if s else 0.0


def mcnemar_p(b_only: int, a_only: int) -> float:
    """Exact two-sided McNemar test (binomial on the discordant pairs)."""
    n = b_only + a_only
    if n == 0:
        return 1.0
    k = min(b_only, a_only)
    p = 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, p)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+", help="label=path/to/run.json")
    ap.add_argument("--a", required=True, help="label of the reference run (e.g. base)")
    ap.add_argument("--b", required=True, help="label of the compared run (e.g. fine-tuned)")
    ap.add_argument("--out", default="results/comparison.md")
    args = ap.parse_args()

    runs = {}
    for spec in args.runs:
        label, path = spec.split("=", 1)
        runs[label] = load(path)
    a, b = runs[args.a], runs[args.b]
    methods = [m for m in a["meta"]["methods"] if m in b["meta"]["methods"]]

    out = [f"# Run comparison: `{args.a}` vs `{args.b}`", ""]
    for label, run in runs.items():
        m = run["meta"]
        out.append(f"- **{label}**: run `{m['run_id']}`, model `{m['model']}`, {m['n_questions']} questions")
    out += ["", "## Overall (execution accuracy %, latency p50 in ms)", "",
            "| Method | " + " | ".join(f"{l} strict | {l} relaxed | {l} exec | {l} p50" for l in runs) + " |",
            "|---|" + "---|" * (4 * len(runs))]
    all_methods = list(dict.fromkeys(m for r in runs.values() for m in r["meta"]["methods"]))
    for method in all_methods:
        cells = []
        for run in runs.values():
            rs = [r for (mm, _), r in run["recs"].items() if mm == method]
            if not rs:
                cells += ["-"] * 4
                continue
            cells += [pct([r["ex_strict"] for r in rs]), pct([r["ex_relaxed"] for r in rs]),
                      pct([r["executable"] for r in rs]), f"{median([r['latency_ms'] for r in rs]):.0f}"]
        out.append(f"| {method} | " + " | ".join(cells) + " |")

    for key in ("difficulty", "category"):
        order = {"easy": 0, "medium": 1, "hard": 2}
        groups = sorted({r[key] for r in a["recs"].values()}, key=lambda g: (order.get(g, 9), g))
        out += ["", f"## Strict accuracy by {key} (`{args.a}` → `{args.b}`)", "",
                "| Method | " + " | ".join(groups) + " |", "|---|" + "---|" * len(groups)]
        for method in methods:
            cells = []
            for g in groups:
                ids = [i for (mm, i), r in a["recs"].items() if mm == method and r[key] == g]
                xa = [a["recs"][(method, i)]["ex_strict"] for i in ids]
                xb = [b["recs"][(method, i)]["ex_strict"] for i in ids if (method, i) in b["recs"]]
                cells.append(f"{pct(xa)} → {pct(xb)} (n={len(ids)})")
            out.append(f"| {method} | " + " | ".join(cells) + " |")

    out += ["", f"## Question-level flips (strict) and McNemar test", "",
            f"| Method | both right | only `{args.b}` right | only `{args.a}` right | both wrong | McNemar p |",
            "|---|---|---|---|---|---|"]
    flips = defaultdict(lambda: {"gained": [], "lost": []})
    for method in methods:
        cnt = {"both": 0, "b": 0, "a": 0, "none": 0}
        for (mm, i), ra in a["recs"].items():
            if mm != method or (method, i) not in b["recs"]:
                continue
            rb = b["recs"][(method, i)]
            if ra["ex_strict"] and rb["ex_strict"]:
                cnt["both"] += 1
            elif rb["ex_strict"]:
                cnt["b"] += 1
                flips[method]["gained"].append((ra, rb))
            elif ra["ex_strict"]:
                cnt["a"] += 1
                flips[method]["lost"].append((ra, rb))
            else:
                cnt["none"] += 1
        out.append(f"| {method} | {cnt['both']} | {cnt['b']} | {cnt['a']} | {cnt['none']} | "
                   f"{mcnemar_p(cnt['b'], cnt['a']):.3f} |")

    for method in methods:
        for kind, title in (("gained", f"fixed by `{args.b}`"), ("lost", f"broken by `{args.b}`")):
            items = flips[method][kind]
            if not items:
                continue
            out += ["", f"### {method}: {len(items)} question(s) {title}", ""]
            for ra, rb in sorted(items, key=lambda t: t[0]["id"]):
                out += [f"**{ra['id']}** ({ra['difficulty']}, {ra['category']}): {ra['question']}", "",
                        f"- gold: `{ra['gold_sql']}`",
                        f"- {args.a}: `{ra['pred_sql'] or ra.get('error')}`",
                        f"- {args.b}: `{rb['pred_sql'] or rb.get('error')}`", ""]

    Path(args.out).write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
