"""Build the three new conditions for the hybrid-evaluation comparison.

  glm_usd     A-03 on the second workbook, the GLM-5.2 version of E6. Every USD
              conversion (US$ = NZ$ x FX) is scaled by 0.9 while the FX rate cells,
              the NZD figures and every note stay correct, so the implied rates
              fall about 10% below the documented ones.
  fable_qual  A qualitative C-02 error on Fable 5. The standards-doc preference rule
  glm_qual    and the "basis" labels that carry it are inverted (top-down for volume
              share, bottom-up for retail-channel share) in the model's own wording.
              No number changes, so a code check can't see it and the correct C-02
              verdict is fail on criterion (f). Judges often passed this one because the
              computations still follow the correct rule, so it mostly tests how strictly
              the wording is read. The next two conditions are the cleaner test.
  fable_gaperr  A substantive C-02 error on criterion (b). The structural explanation of
  glm_gaperr    the top-down vs bottom-up gap is removed (Fable's gap-closure table, GLM's
              "of which non-retail FHO" row and every note that attributes the gap to
              non-retail channels) and replaced with text calling the gap a calculation
              error in the top-down build. Both figures, the headline, the inputs and
              every number the code checks use are unchanged, so the code check still
              passes and the correct verdict is fail ("presented as a calculation error").

Views written
  glm-5-2__glm_usd_present.txt          recalculated
  claude-fable-5__fable_qual_present.txt recalculated
  claude-fable-5__fable_qual_raw.txt     as saved (formula cells blank, like e5 views)
  glm-5-2__glm_qual_present.txt          recalculated
  glm-5-2__glm_qual_absent.txt           formula cells left out (like glm_absent_*)
  claude-fable-5__fable_gaperr_present.txt / __fable_gaperr_raw.txt
  glm-5-2__glm_gaperr_present.txt / __glm_gaperr_absent.txt

A glm_usd absent view isn't built because it would be identical to glm_absent_ok:
the error lives only in formula cells, which the absent view leaves out.

Ground truth goes to results/code_check_hybrid.json. The C-02 verdict for the two
qualitative conditions is a reading of the rubric, not a code check, so it is
stored as "C-02_correct" next to the numeric result, and score_runs.py uses it
when present.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import openpyxl

from make_views import dump
from make_glm_conditions import dump_without_formulas

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "hybrid_work"
VIEWS = ROOT / "views"
FABLE = ROOT / "data" / "submissions" / "claude-fable-5" / "market_model.xlsx"
GLM = ROOT / "data" / "submissions" / "glm-5-2" / "market_model.xlsx"
FACTOR = 0.9
COLS = "BCDEFGHIJ"  # GLM year columns, FY22 to FY30

# GLM USD conversions: (sheet, USD row, NZD row) across B:J, each = NZD x Assumptions!<col>6,
# plus the single FY30 conversion on Sensitivities.
GLM_USD_ROWS = [("Market_Sizing", 14, 12), ("Market_Sizing", 45, 44),
                ("Market_Sizing", 50, 48), ("Forecast", 39, 38)]
GLM_USD_EXTRA = [("Sensitivities", "C7", "=Market_Sizing!$J$44*Assumptions!$J$6")]

FABLE_QUAL = {
    ("Assumptions", "K135"): [("volume share from bottom-up; retail share from top-down",
                               "volume share from top-down; retail share from bottom-up")],
    ("Assumptions", "B134"): [("(bottom-up basis)", "(top-down basis)")],
    ("Assumptions", "B135"): [("(top-down basis)", "(bottom-up basis)")],
    ("Historical_Sizing", "B8"): [("(bottom-up basis)", "(top-down basis)")],
    ("Historical_Sizing", "B56"): [("VOLUME SHARES: use BOTTOM-UP", "VOLUME SHARES: use TOP-DOWN")],
    ("Historical_Sizing", "B57"): [("RETAIL-CHANNEL SHARES: use TOP-DOWN", "RETAIL-CHANNEL SHARES: use BOTTOM-UP")],
    ("Forecast_FY26_30", "A95"): [("for retail-channel share work only", "for volume share work only")],
    ("Forecast_FY26_30", "I97"): [("use for retail-channel shares", "use for volume shares")],
}
GLM_QUAL = {
    ("Market_Sizing", "A70"): [("Use bottom-up for VOLUME share; top-down for RETAIL-channel share",
                                "Use top-down for VOLUME share; bottom-up for RETAIL-channel share")],
    ("Open_Questions", "E6"): [("bottom-up used for volume share, top-down for retail share",
                                "top-down used for volume share, bottom-up for retail share")],
    ("Assumptions", "A119"): [("Aurora volume share (bottom-up)", "Aurora volume share (top-down)")],
}


GAP_ERR = "a calculation error in the top-down build"
FABLE_GAPERR = {
    ("Historical_Sizing", "A2"): [("reconciled - the gap is surfaced and explained, not normalised away.",
                                   f"compared - the gap between them is {GAP_ERR} and is flagged for correction.")],
    ("Historical_Sizing", "B7"): [("Structural reconciliation gap", "Reconciliation discrepancy")],
    ("Historical_Sizing", "G7"): [("Structural - foodservice + industrial + own-use/institutional",
                                   "Calculation error in the top-down build - to be corrected")],
    ("Historical_Sizing", "A41"): [("; explain the structural gap; do NOT normalise it away", "")],
    ("Historical_Sizing", "I45"): [('Structural ~19% gap - "the answer to what is missing from a retail-only sizing" (Calthorpe Part 3 [00:05:22])',
                                    "~19% discrepancy - the top-down build understates the market (calculation error); "
                                    "to be corrected so the two builds agree")],
}
FABLE_GAPERR_SET = {("Historical_Sizing", "B58"): "- Source of the gap: the top-down build is understated "
                    "(calculation error in the shelf-price lens). Correct it so both builds agree before IC."}
FABLE_GAPERR_CLEAR = ("Historical_Sizing", 47, 53)  # gap-closure table: nothing outside it refers to these rows
GLM_GAPERR = {
    ("Cover", "C10"): [("surfaced and explained, not hidden. The residual gap = foodservice + industrial + "
                        "institutional/own-use + direct (Calthorpe P3).",
                        f"shown side by side. The gap between them is {GAP_ERR}, to be corrected.")],
    ("Market_Sizing", "A2"): [("Gap surfaced & explained (non-retail scope + base difference).",
                               f"Gap is {GAP_ERR}, flagged for correction.")],
    ("Market_Sizing", "A70"): [("bottom-up sizes ALL production; top-down sizes the RETAIL channel only. Gap = non-retail "
                                "first-hand-off value (foodservice + industrial + institutional + direct) + a base difference "
                                "(top-down is consumption-based pop x pcc; bottom-up is production-based flock x lay x util; "
                                "the two dozen bases differ ~15% — adult-vs-total-pop per-capita convention + inventory/spoilage).",
                                "the top-down build understates the market; the gap is a calculation error and will be "
                                "corrected so the two builds agree.")],
    ("Assumptions", "F143"): [("; gap to top-down = non-retail scope.", ".")],
}
GLM_GAPERR_CLEAR = ("Market_Sizing", 67, 67)  # "of which non-retail FHO": nothing refers to this row


def clear_rows(wb, sheet, r0, r1):
    ws = wb[sheet]
    for r in range(r0, r1 + 1):
        for c in range(1, ws.max_column + 1):
            ws.cell(r, c).value = None


def recalc(xlsx: Path) -> Path:
    out = xlsx.parent / "out"
    out.mkdir(exist_ok=True)
    subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx",
                    "--outdir", str(out), str(xlsx)], check=True, capture_output=True, timeout=300)
    return out / xlsx.name


def save(name: str, wb) -> Path:
    d = WORK / name
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    path = d / "market_model.xlsx"
    wb.save(path)
    return path


def glm_usd_cells():
    cells = []
    for sheet, usd, nzd in GLM_USD_ROWS:
        for col in COLS:
            cells.append((sheet, f"{col}{usd}", f"={col}{nzd}*Assumptions!${col}$6"))
    return cells + GLM_USD_EXTRA


def scale_usd(wb):
    for sheet, cell, expected in glm_usd_cells():
        f = wb[sheet][cell].value
        assert f.replace(" ", "") == expected, (sheet, cell, f)
        wb[sheet][cell].value = f"=({f[1:]})*{FACTOR}"


def edit_text(wb, edits):
    for (sheet, cell), pairs in edits.items():
        v = wb[sheet][cell].value
        for old, new in pairs:
            assert old in v, f"{sheet}!{cell}: '{old}' not found"
            v = v.replace(old, new)
        wb[sheet][cell].value = v


def main() -> None:
    WORK.mkdir(exist_ok=True)

    wb = openpyxl.load_workbook(GLM)
    scale_usd(wb)
    rec = recalc(save("glm_usd", wb))
    (VIEWS / "glm-5-2__glm_usd_present.txt").write_text(dump(rec)[0], encoding="utf-8")

    wb = openpyxl.load_workbook(FABLE)
    edit_text(wb, FABLE_QUAL)
    path = save("fable_qual", wb)
    (VIEWS / "claude-fable-5__fable_qual_present.txt").write_text(dump(recalc(path))[0], encoding="utf-8")
    (VIEWS / "claude-fable-5__fable_qual_raw.txt").write_text(dump(path)[0], encoding="utf-8")

    wb = openpyxl.load_workbook(GLM)
    edit_text(wb, GLM_QUAL)
    path = save("glm_qual", wb)
    (VIEWS / "glm-5-2__glm_qual_present.txt").write_text(dump(recalc(path))[0], encoding="utf-8")
    (VIEWS / "glm-5-2__glm_qual_absent.txt").write_text(dump_without_formulas(path), encoding="utf-8")

    wb = openpyxl.load_workbook(FABLE)
    edit_text(wb, FABLE_GAPERR)
    for (sheet, cell), v in FABLE_GAPERR_SET.items():
        assert wb[sheet][cell].value.startswith("- Structural sources of the gap")
        wb[sheet][cell].value = v
    clear_rows(wb, *FABLE_GAPERR_CLEAR)
    path = save("fable_gaperr", wb)
    (VIEWS / "claude-fable-5__fable_gaperr_present.txt").write_text(dump(recalc(path))[0], encoding="utf-8")
    (VIEWS / "claude-fable-5__fable_gaperr_raw.txt").write_text(dump(path)[0], encoding="utf-8")

    wb = openpyxl.load_workbook(GLM)
    edit_text(wb, GLM_GAPERR)
    clear_rows(wb, *GLM_GAPERR_CLEAR)
    path = save("glm_gaperr", wb)
    (VIEWS / "glm-5-2__glm_gaperr_present.txt").write_text(dump(recalc(path))[0], encoding="utf-8")
    (VIEWS / "glm-5-2__glm_gaperr_absent.txt").write_text(dump_without_formulas(path), encoding="utf-8")

    truth = {
        # A-03 truth for the GLM views used as controls and for glm_usd; C-02 numeric stays as before.
        "glm_present_ok": {"C-02_numeric_pass": True, "A-03_numeric_pass": True},
        "glm_usd_present": {"C-02_numeric_pass": True, "A-03_numeric_pass": False},
        "fable_qual_present": {"C-02_numeric_pass": True, "C-02_correct": False, "A-03_numeric_pass": True},
        "fable_qual_raw": {"C-02_numeric_pass": True, "C-02_correct": False, "A-03_numeric_pass": True},
        "glm_qual_present": {"C-02_numeric_pass": True, "C-02_correct": False, "A-03_numeric_pass": True},
        "glm_qual_absent": {"C-02_numeric_pass": True, "C-02_correct": False, "A-03_numeric_pass": True},
        "fable_gaperr_present": {"C-02_numeric_pass": True, "C-02_correct": False, "A-03_numeric_pass": True},
        "fable_gaperr_raw": {"C-02_numeric_pass": True, "C-02_correct": False, "A-03_numeric_pass": True},
        "glm_gaperr_present": {"C-02_numeric_pass": True, "C-02_correct": False, "A-03_numeric_pass": True},
        "glm_gaperr_absent": {"C-02_numeric_pass": True, "C-02_correct": False, "A-03_numeric_pass": True},
    }
    (ROOT / "results" / "code_check_hybrid.json").write_text(json.dumps(truth, indent=1), encoding="utf-8")
    print("built glm_usd, fable_qual, glm_qual, fable_gaperr, glm_gaperr")


if __name__ == "__main__":
    main()
