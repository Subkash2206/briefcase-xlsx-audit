"""Compare judge verdicts between the raw and recalculated views.

Affected workbooks: formulas saved without values (raw view loses numbers).
Control workbooks : raw and recalc views are identical, so any raw/recalc
                    disagreement there is pure judge noise.

Outputs results/summary.md and prints it.
"""
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "results" / "judge_runs.jsonl"
STATS = json.loads((ROOT / "results" / "code_checks.json").read_text())


def majority(votes: list[bool]) -> bool | None:
    if not votes:
        return None
    return sum(votes) > len(votes) / 2


def main() -> None:
    v = defaultdict(list)  # (model, check, view) -> [passed, ...]
    for line in open(RUNS, encoding="utf-8"):
        r = json.loads(line)
        if r.get("passed") is None:
            continue
        v[(r["model"], r["check_id"], r["view"])].append(r["passed"])

    models = sorted({k[0] for k in v})
    checks = sorted({k[1] for k in v})
    affected = {m for m in models if STATS.get(m, {}).get("formulas_blank", 0) > 0}

    lines = ["# Raw vs recalculated view: judge verdicts on the market-model checks", ""]
    lines.append("| Model | Blank formula cells | Pass rate raw | Pass rate recalc | "
                  "Checks that flip (majority vote) | Raw-vs-recalc disagreement (all runs) |")
    lines.append("|---|---|---|---|---|---|")
    flips_by_model = {}
    for m in models:
        raw_maj, rec_maj, flips, disagree, pairs = [], [], [], 0, 0
        for c in checks:
            a, b = v.get((m, c, "raw"), []), v.get((m, c, "recalc"), [])
            ma, mb = majority(a), majority(b)
            if ma is not None:
                raw_maj.append(ma)
            if mb is not None:
                rec_maj.append(mb)
            if ma is not None and mb is not None and ma != mb:
                flips.append(f"{c} ({'pass' if ma else 'fail'}->{'pass' if mb else 'fail'})")
            for x in a:
                for y in b:
                    pairs += 1
                    disagree += x != y
        flips_by_model[m] = flips
        tag = " (affected)" if m in affected else " (control)"
        pr = lambda xs: f"{sum(xs)}/{len(xs)}" if xs else "-"
        rate = f"{disagree / pairs:.0%}" if pairs else "-"
        lines.append(f"| {m}{tag} | {STATS.get(m, {}).get('formulas_blank', '?')} | "
                     f"{pr(raw_maj)} | {pr(rec_maj)} | {len(flips)} | {rate} |")

    lines += ["", "## Flipped checks", ""]
    for m in models:
        if flips_by_model[m]:
            lines.append(f"- **{m}**: " + ", ".join(flips_by_model[m]))
    lines += ["", "## Run-to-run noise (same view, different repeats)", ""]
    for m in models:
        unstable = [c for c in checks for view in ("raw", "recalc")
                    if len(set(v.get((m, c, view), []))) > 1]
        lines.append(f"- {m}: {len(unstable)} unstable (check, view) cells")

    text = "\n".join(lines)
    (ROOT / "results" / "summary.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
