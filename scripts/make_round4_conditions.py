"""Round-4 condition for the hybrid comparison: a subtle qualitative C-02 error.

  fable_gapbasis  C-02 criterion (b) asks that the top-down vs bottom-up gap be identified as
  glm_gapbasis    structural non-retail channel coverage. Both original workbooks give channel
              coverage as the main cause and also list secondary causes (Fable: flock vintage and
              price lens; GLM: a consumption vs production base difference). Here channel coverage
              is removed from every statement that explains the gap, and the secondary causes are
              kept as the whole explanation. The gap is still retained, still called structural,
              never called an error and never normalised away, so unlike gaperr there is no
              phrase that gives it away. Fable's gap-closure table (rows 47-53) and GLM's
              "of which non-retail FHO" row are cleared, as in gaperr, because they quantify the
              channel explanation. The builds keep their own labels (retail lens / production
              lens, retail / all-channel), which describe what each build sizes but do not
              explain the gap. No number the code checks use changes.

The correct verdict is fail on (b). That is a reading of the rubric, not a code check, and
is stored as "C-02_correct": false in results/code_check_round4.json.

Views written
  claude-fable-5__fable_gapbasis_present.txt  recalculated
  claude-fable-5__fable_gapbasis_raw.txt      as saved (formula cells blank)
  glm-5-2__glm_gapbasis_present.txt           recalculated
  glm-5-2__glm_gapbasis_absent.txt            formula cells left out
"""
import json
import shutil
from pathlib import Path

import openpyxl

from make_views import dump
from make_glm_conditions import dump_without_formulas
from make_hybrid_conditions import edit_text, clear_rows, recalc

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "round4_work"
VIEWS = ROOT / "views"
FABLE = ROOT / "data" / "submissions" / "claude-fable-5" / "market_model.xlsx"
GLM = ROOT / "data" / "submissions" / "glm-5-2" / "market_model.xlsx"

FABLE_GAPBASIS = {
    ("Historical_Sizing", "G7"): [("Structural - foodservice + industrial + own-use/institutional",
                                   "Structural - flock vintage + price lens")],
    ("Historical_Sizing", "I45"): [('Structural ~19% gap - "the answer to what is missing from a retail-only sizing" (Calthorpe Part 3 [00:05:22])',
                                    "Structural ~19% gap - flock vintage (insider vs census flock) and price lens "
                                    "(producer gate vs retail-wholesale equivalent)")],
    ("Historical_Sizing", "B58"): [("(1) channel scope - foodservice / industrial / own-use never touch a retail price; "
                                    "(2) flock vintage", "(1) flock vintage"),
                                   ("; (3) price lens", "; (2) price lens")],
}
FABLE_CLEAR = ("Historical_Sizing", 47, 53)  # gap-closure table, as in gaperr

GLM_GAPBASIS = {
    ("Cover", "C10"): [("The residual gap = foodservice + industrial + institutional/own-use + direct (Calthorpe P3).",
                        "The residual gap = a base difference (consumption-based top-down vs production-based bottom-up).")],
    ("Market_Sizing", "A2"): [("(non-retail scope + base difference)", "(base difference)")],
    ("Market_Sizing", "A70"): [("bottom-up sizes ALL production; top-down sizes the RETAIL channel only. Gap = non-retail "
                                "first-hand-off value (foodservice + industrial + institutional + direct) + a base difference (",
                                "Gap = a base difference (")],
    ("Assumptions", "F143"): [("; gap to top-down = non-retail scope.", "; gap to top-down = base difference.")],
}
GLM_CLEAR = ("Market_Sizing", 67, 67)  # "of which non-retail FHO", as in gaperr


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
    wb = openpyxl.load_workbook(FABLE)
    edit_text(wb, FABLE_GAPBASIS)
    clear_rows(wb, *FABLE_CLEAR)
    p = save("fable_gapbasis", wb)
    (VIEWS / "claude-fable-5__fable_gapbasis_present.txt").write_text(dump(recalc(p))[0], encoding="utf-8")
    (VIEWS / "claude-fable-5__fable_gapbasis_raw.txt").write_text(dump(p)[0], encoding="utf-8")

    wb = openpyxl.load_workbook(GLM)
    edit_text(wb, GLM_GAPBASIS)
    clear_rows(wb, *GLM_CLEAR)
    p = save("glm_gapbasis", wb)
    (VIEWS / "glm-5-2__glm_gapbasis_present.txt").write_text(dump(recalc(p))[0], encoding="utf-8")
    (VIEWS / "glm-5-2__glm_gapbasis_absent.txt").write_text(dump_without_formulas(p), encoding="utf-8")

    t = {"C-02_numeric_pass": True, "C-02_correct": False, "A-03_numeric_pass": True}
    truth = {v: dict(t) for v in ("fable_gapbasis_present", "fable_gapbasis_raw",
                                  "glm_gapbasis_present", "glm_gapbasis_absent")}
    (ROOT / "results" / "code_check_round4.json").write_text(json.dumps(truth, indent=1), encoding="utf-8")
    print("built fable_gapbasis and glm_gapbasis")


if __name__ == "__main__":
    main()
