"""Summarise the 2x2 C-02 runs: pass rate per condition plus what the judge cited.

Reads results/c02_runs.jsonl, writes results/c02_summary.md.
"""
import json
import os
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TAG = os.environ.get("TAG", "")
RUNS = ROOT / "results" / os.environ.get("RUNS_FILE", "c02_runs.jsonl")
LABEL = {
    "c02_ok_ok": ("correct", "correct"),
    "c02_ok_bad": ("correct", "wrong"),
    "c02_bad_ok": ("wrong", "correct"),
    "c02_bad_bad": ("wrong", "wrong"),
}
CUES = {
    "cites 540": ["540"],
    "cites 486": ["486"],
    "flags mismatch": ["inconsisten", "mismatch", "discrepan", "does not match", "doesn't match", "contradict"],
}


def main() -> None:
    runs = defaultdict(list)
    for line in open(RUNS, encoding="utf-8"):
        r = json.loads(line)
        if r.get("passed") is None or r.get("check_id") != "W1-T2-C-02":
            continue
        runs[r["view"]].append(r)

    out = ["# C-02 2x2: computed values vs written notes", "",
           "Each row is one condition of the Claude Fable 5 workbook. Only the bottom-up market-size "
           "values (factor 1) and the notes stating them (factor 2) differ; exchange rates and inputs are unchanged.", "",
           "| Computed values | Notes | Passed | " + " | ".join(CUES) + " |",
           "|---|---|---|" + "---|" * len(CUES)]
    for base, (vals, notes) in LABEL.items():
        view = base + TAG
        rs = runs.get(view, [])
        n = len(rs)
        p = sum(r["passed"] for r in rs)
        cue = [sum(any(k in r["reasoning"].lower() for k in kws) for r in rs) for kws in CUES.values()]
        out.append(f"| {vals} | {notes} | {p}/{n} | " + " | ".join(f"{c}/{n}" for c in cue) + " |")
    out += ["", "A judge that checks the numbers should pass the first two rows and fail the last two. "
            "A judge that trusts the notes should pass rows 1 and 3 and fail rows 2 and 4.", "",
            "## Example reasoning (first run per condition)", ""]
    for base in LABEL:
        view = base + TAG
        if runs.get(view):
            r = runs[view][0]
            out.append(f"**{view}** ({'pass' if r['passed'] else 'fail'}): {r['reasoning']}")
            out.append("")
    text = "\n".join(out)
    (ROOT / "results" / f"c02_summary{TAG}.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
