"""Stopwatch for the manual baseline of report section 6 (R7): how long a PERSON needs to answer a question by hand.

    python scripts/manual_timing.py                 # every unmeasured question
    python scripts/manual_timing.py --only q55      # just one question

For every unmeasured row of data/manual_timing.csv it shows the question, starts the clock when you press Enter,
runs the SQL you type (read-only sandbox) and tells you whether the result is correct, without showing the gold
answer. The clock stops at the first correct result and the seconds are written to the CSV. A person must do this:
a time produced by an AI tool is not a manual time and must not be reported as one.

Type SQL over one or more lines and finish it with ';'. Commands: \\t lists the tables, \\d <table> shows the
columns, \\skip gives up on the question (nothing is written), \\q stops.
"""
from __future__ import annotations

import csv
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from turkishql.catalog import TABLES  # noqa: E402
from turkishql.db import ensure_database, execute  # noqa: E402
from turkishql.evaluation.metrics import needs_order, relaxed_match  # noqa: E402

CSV_PATH = ROOT / "data" / "manual_timing.csv"
GOLD = {q["id"]: q for q in map(json.loads, (ROOT / "data" / "test_set.jsonl").read_text(encoding="utf-8").splitlines())
        if q}
METHOD = "SQL typed by hand (scripts/manual_timing.py)"
# --rehearsed: the person studied the reference queries before timing; the time is then a lower bound
REHEARSED = "SQL typed by a team member who had studied the reference queries beforehand (lower bound)"


def read_sql() -> str:
    lines: list[str] = []
    while True:
        line = input("sql> " if not lines else "...> ")
        if not lines and line.strip().startswith("\\"):
            return line.strip()
        lines.append(line)
        if line.rstrip().endswith(";"):
            return "\n".join(lines).rstrip().rstrip(";")


def show(res) -> None:  # noqa: ANN001
    print("  " + " | ".join(res.columns))
    for r in res.rows[:10]:
        print("  " + " | ".join(str(v) for v in r))
    if len(res.rows) > 10:
        print(f"  ... {len(res.rows)} rows")


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ensure_database()
    if "--practice" in sys.argv:  # warm-up: no clock, nothing is written
        print("Practice mode: no clock, nothing is saved. \\t tables, \\d <table> columns, \\q quit.")
        while True:
            cmd = read_sql()
            if cmd == "\\q":
                return
            if cmd == "\\t":
                print("  " + ", ".join(t.name for t in TABLES))
            elif cmd.startswith("\\d"):
                for t in TABLES:
                    if t.name == cmd[2:].strip():
                        for c in t.columns:
                            print(f"  {c.name} {c.type}  {c.description}" + (f"  -> {c.fk}" if c.fk else ""))
            else:
                res = execute(cmd)
                show(res) if res.ok else print(f"  error: {res.error}")
    with CSV_PATH.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    fields = list(rows[0].keys())
    todo = [r for r in rows if not (r.get("manual_seconds") or "").strip()]
    if "--only" in sys.argv:  # --only q55: measure just that question
        only = sys.argv[sys.argv.index("--only") + 1]
        todo = [r for r in todo if r["id"] == only]
    if not todo:
        print("Every question is already measured. Clear manual_seconds in the CSV to measure again.")
        return
    who = input("Your name (measured_by): ").strip()
    tables = [t.name for t in TABLES]
    print(__doc__.split("Type SQL")[1].strip(), "\n")
    for row in todo:
        gold = GOLD[row["id"]]
        g = execute(gold["gold_sql"])
        ordered = needs_order(gold["gold_sql"])
        print(f"\n[{row['id']}] {row['question']}")
        input("Press Enter to start the clock...")
        t0, tries = time.perf_counter(), 0
        while True:
            cmd = read_sql()
            if cmd == "\\q":
                return
            if cmd == "\\skip":
                print("skipped, nothing written")
                break
            if cmd == "\\t":
                print("  " + ", ".join(tables))
                continue
            if cmd.startswith("\\d"):
                for t in TABLES:
                    if t.name == cmd[2:].strip():
                        for c in t.columns:
                            print(f"  {c.name} {c.type}  {c.description}" + (f"  -> {c.fk}" if c.fk else ""))
                continue
            tries += 1
            res = execute(cmd)
            if not res.ok:
                print(f"  error: {res.error}")
                continue
            show(res)
            if relaxed_match(g.rows, res.rows, ordered):
                secs = time.perf_counter() - t0
                print(f"  CORRECT after {secs:.0f} s ({tries} queries)")
                row.update(manual_seconds=f"{secs:.0f}",
                           manual_method=REHEARSED if "--rehearsed" in sys.argv else METHOD, measured_by=who,
                           notes=f"{tries} queries until correct")
                with CSV_PATH.open("w", encoding="utf-8", newline="") as f:
                    w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
                    w.writeheader()
                    w.writerows(rows)
                break
            print("  not the expected result yet, keep going (clock is running)")
    print("\nDone. Next: python -m turkishql.evaluation.gain")


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print("\nstopped; measured rows are saved")
