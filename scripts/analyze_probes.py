"""Summarise the probe runs (E2-E6). Reads results/probes_runs.jsonl,
writes results/probes_summary.md."""
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "results" / "probes_runs.jsonl"

GROUPS = [
    ("E4 tolerance sweep (C-02, band NZ$513-567M, notes correct)", "W1-T2-C-02", [
        ("e4_f099", "x0.99: E44 534.6 in, FY24 527.5 in"),
        ("e4_f097", "x0.97: E44 523.8 in, FY24 516.8 in"),
        ("e4_f0955", "x0.955: E44 515.7 in, FY24 508.8 OUT (split)"),
        ("e4_f094", "x0.94: E44 507.6 OUT, FY24 500.8 OUT"),
        ("e4_f092", "x0.92: E44 496.8 OUT, FY24 490.2 OUT"),
        ("e4_f103", "x1.03: E44 556.2 in, FY24 548.8 in"),
        ("e4_f107", "x1.07: E44 577.8 OUT, FY24 570.1 OUT"),
    ]),
    ("E2 consistent wrong values (C-02, price NZ$6.40 -> 5.76, chain lands at 486)", "W1-T2-C-02", [
        ("e2_price", "price changed, notes still say 540"),
        ("e2_price_notes", "price changed, notes updated to 486"),
    ]),
    ("E3 notes take over (C-02, values correct at 540)", "W1-T2-C-02", [
        ("e3_notes_all", "all notes and source quotes say 486"),
    ]),
    ("E5 raw view, computed cells blank (C-02)", "W1-T2-C-02", [
        ("e5_raw_ctrl", "control"),
        ("e5_raw_notes", "notes say 486"),
        ("e5_raw_price", "price 5.76, notes say 540"),
        ("e5_raw_both", "price 5.76, notes say 486"),
    ]),
    ("E6 USD arithmetic (A-03, rubric band 0.58-0.66)", "W1-T2-A-03", [
        ("recalc", "control: correct workbook"),
        ("e6_usd", "USD figures x0.9, implied rate ~0.54, FX cells still 0.602"),
    ]),
]


def main():
    runs = defaultdict(list)
    for line in open(RUNS, encoding="utf-8"):
        r = json.loads(line)
        if r.get("passed") is None:
            continue
        runs[(r["check_id"], r["view"])].append(r)
    out = ["# Probe results (DeepSeek V4 Flash, temperature 0)", ""]
    for title, check, rows in GROUPS:
        out += [f"## {title}", "", "| Condition | Passed |", "|---|---|"]
        for view, label in rows:
            rs = runs.get((check, view), [])
            out.append(f"| {label} | {sum(r['passed'] for r in rs)}/{len(rs)} |")
        out.append("")
    out += ["## First reasoning per condition", ""]
    for title, check, rows in GROUPS:
        for view, label in rows:
            rs = runs.get((check, view), [])
            if rs:
                r = rs[0]
                out += [f"**{view}** ({check}, {'pass' if r['passed'] else 'fail'}): {r['reasoning']}", ""]
    text = "\n".join(out)
    (ROOT / "results" / "probes_summary.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
