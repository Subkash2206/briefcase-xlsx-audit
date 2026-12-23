"""Score judge runs against the code-check ground truth (results/code_check.json).

Usage: python scripts/score_runs.py results/probes_runs.jsonl results/probes_pro.jsonl ...
Prints, per judge setup (model + prompt variant) and condition: runs correct / runs,
and writes results/score_summary.md.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRUTH = json.loads((ROOT / "results" / "code_check.json").read_text(encoding="utf-8"))
for _extra in ("code_check_glm.json", "code_check_swap.json"):
    _p = ROOT / "results" / _extra
    if _p.exists():
        TRUTH.update(json.loads(_p.read_text(encoding="utf-8")))
KEY = {"W1-T2-C-02": "C-02_numeric_pass", "W1-T2-A-03": "A-03_numeric_pass"}


def truth(view, check):
    cond = "original" if view == "recalc" else view
    if cond.startswith("c02_") and cond not in TRUTH:
        cond = cond  # names already match c02_work keys
    t = TRUTH.get(cond)
    return None if t is None else t[KEY[check]]


def main():
    files = sys.argv[1:] or ["results/probes_runs.jsonl"]
    cells = defaultdict(lambda: [0, 0])  # (setup, check, view) -> [correct, n]
    for f in files:
        for line in open(ROOT / f if not Path(f).is_absolute() else f, encoding="utf-8"):
            r = json.loads(line)
            if r.get("passed") is None or r["check_id"] not in KEY:
                continue
            t = truth(r["view"], r["check_id"])
            if t is None:
                continue
            setup = f"{r.get('judge', '?')} / {r.get('variant', 'base')}"
            c = cells[(setup, r["check_id"], r["view"])]
            c[0] += int(r["passed"] == t)
            c[1] += 1
    out = ["# Judge verdicts scored against the code check", "",
           "| Judge / prompt | Check | Condition | Correct verdict | Runs correct |", "|---|---|---|---|---|"]
    totals = defaultdict(lambda: [0, 0])
    for (setup, chk, view), (ok, n) in sorted(cells.items()):
        out.append(f"| {setup} | {chk} | {view} | {'pass' if truth(view, chk) else 'fail'} | {ok}/{n} |")
        totals[setup][0] += ok
        totals[setup][1] += n
    out += ["", "| Judge / prompt | Overall correct |", "|---|---|"]
    for s, (ok, n) in totals.items():
        out.append(f"| {s} | {ok}/{n} ({ok / n:.0%}) |")
    text = "\n".join(out)
    (ROOT / "results" / "score_summary.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
