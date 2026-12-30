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
for _extra in ("code_check_glm.json", "code_check_swap.json", "code_check_hybrid.json",
               "code_check_round3.json", "code_check_round4.json"):
    _p = ROOT / "results" / _extra
    if _p.exists():
        for _k, _v in json.loads(_p.read_text(encoding="utf-8")).items():
            TRUTH.setdefault(_k, {}).update(_v)
KEY = {"W1-T2-C-02": "C-02_numeric_pass", "W1-T2-A-03": "A-03_numeric_pass"}
# Arm 3a (variant hybrid_split): the LLM only judges the qualitative criteria, and the final
# verdict is the code check AND the LLM, so it is scored on that combined verdict. The code
# result comes from results/hybrid_checks.json (the mapped checks, which arm 3a used).
_HC = ROOT / "results" / "hybrid_checks.json"
CODE = json.loads(_HC.read_text(encoding="utf-8")) if _HC.exists() else {}


def truth(view, check):
    cond = "original" if view == "recalc" else view
    if cond.startswith("c02_") and cond not in TRUTH:
        cond = cond  # names already match c02_work keys
    t = TRUTH.get(cond)
    if t is None:
        return None
    # "<check>_correct" overrides the numeric result where the correct verdict is not
    # numeric (the qualitative conditions); otherwise the numeric result is the verdict.
    short = check.replace("W1-T2-", "")
    return t.get(f"{short}_correct", t.get(KEY[check]))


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
            verdict = r["passed"]
            if r.get("variant") == "hybrid_split":
                verdict = verdict and CODE[f"{r['model']}__{r['view']}"][r["check_id"]]["passed"]
            c = cells[(setup, r["check_id"], r["view"])]
            c[0] += int(verdict == t)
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
