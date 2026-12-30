"""Round-3 conditions for the hybrid comparison.

  e6_partial  Coverage of the code checks. Fable 5 has 60 USD conversions that the generic
              detector (generic_fx.py) finds; the hand-made map in hybrid_checks.py lists only
              21 of them (the headline rows). Here only the other 39 are scaled by 0.9, so the
              mapped check sees nothing wrong while the workbook still breaks A-03 (correct
              verdict fail). This measures what a check that only covers the obvious cells
              misses, and whether generic detection closes that gap.
  e6_nonotes  A test of why judges missed Fable's E6 error but caught GLM's. Fable puts short
              notes beside its FX and USD rows ("halberd_central_financial_assumptions.xlsx",
              "USD headline per firm convention", "USD headline"); GLM's USD rows have none.
              This is the E6 workbook with exactly those row notes removed. The FX table on the
              Assumptions tab keeps its citations, so A-03's documentation criterion is still met
              and the correct verdict stays fail because of the wrong conversions.

Views: claude-fable-5__e6_partial.txt and claude-fable-5__e6_nonotes.txt (both recalculated).
Truth: results/code_check_round3.json ("A-03_correct" is set by construction for e6_partial,
because the mapped ground-truth code only looks at the 21 headline pairs).
"""
import json
import shutil
import subprocess
from pathlib import Path

import openpyxl

from make_views import dump
from generic_fx import find_fx_cells, find_conversions
from hybrid_checks import MAPS

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "round3_work"
VIEWS = ROOT / "views"
FABLE = ROOT / "data" / "submissions" / "claude-fable-5" / "market_model.xlsx"
E6 = ROOT / "probe_work" / "e6_usd" / "market_model.xlsx"
NOTES = [("Historical_Sizing", c) for c in ("I22", "I23", "I78")] + \
        [("Forecast_FY26_30", c) for c in ("I43", "I62", "I81", "I90")]


def recalc(xlsx: Path) -> Path:
    out = xlsx.parent / "out"
    out.mkdir(exist_ok=True)
    subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx", "--outdir", str(out), str(xlsx)],
                   check=True, capture_output=True, timeout=300)
    return out / xlsx.name


def save(name, wb):
    d = WORK / name
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    p = d / "market_model.xlsx"
    wb.save(p)
    return p


def main():
    WORK.mkdir(exist_ok=True)
    # e6_partial
    vals = openpyxl.load_workbook(recalc_copy(FABLE), data_only=True)
    wb = openpyxl.load_workbook(FABLE)
    conv = find_conversions(wb, find_fx_cells(vals))
    mapped = {(s, u) for s, u, _, _, _ in MAPS["claude-fable-5"]["pairs"]}
    targets = sorted({c for c, _, _ in conv} - mapped)
    assert len(targets) == 39, len(targets)
    for sheet, cell in targets:
        f = wb[sheet][cell].value
        wb[sheet][cell].value = f"=({f[1:]})*0.9"
    rec = recalc(save("e6_partial", wb))
    (VIEWS / "claude-fable-5__e6_partial.txt").write_text(dump(rec)[0], encoding="utf-8")

    # e6_nonotes
    wb = openpyxl.load_workbook(E6)
    for sheet, cell in NOTES:
        v = wb[sheet][cell].value
        assert isinstance(v, str) and ("USD headline" in v or "halberd_central" in v), (sheet, cell, v)
        wb[sheet][cell].value = None
    rec = recalc(save("e6_nonotes", wb))
    (VIEWS / "claude-fable-5__e6_nonotes.txt").write_text(dump(rec)[0], encoding="utf-8")

    truth = {"e6_partial": {"C-02_numeric_pass": True, "A-03_numeric_pass": True, "A-03_correct": False},
             "e6_nonotes": {"C-02_numeric_pass": True, "A-03_numeric_pass": False}}
    (ROOT / "results" / "code_check_round3.json").write_text(json.dumps(truth, indent=1), encoding="utf-8")
    print("e6_partial: scaled", len(targets), "conversions not in the hand-made map; e6_nonotes: removed", len(NOTES), "notes")


def recalc_copy(src: Path) -> Path:
    d = WORK / "_orig"
    d.mkdir(parents=True, exist_ok=True)
    p = d / "market_model.xlsx"
    shutil.copy(src, p)
    return recalc(p)


if __name__ == "__main__":
    main()
