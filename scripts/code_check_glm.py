"""Ground truth for the GLM-5.2 conditions on W1-T2-C-02 (numeric part).

GLM's bottom-up is Market_Sizing row 44. The check passes numerically when
both the FY24 value (D44) and the FY26 value (F44) lie in NZ$513-567M
(+/-5% of NZ$540M). The absent views share the truth of the file they come
from, since leaving the values out of the view does not change what the
workbook computes.

Run after make_glm_conditions.py. Writes results/code_check_glm.json.
"""
import json
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "glm_work"
LO, HI = 513, 567


def main() -> None:
    res = {}
    for inp in ("ok", "bad"):
        rec = WORK / f"input_{inp}" / "out" / "market_model.xlsx"
        ws = openpyxl.load_workbook(rec, data_only=True)["Market_Sizing"]
        d44, f44 = ws["D44"].value, ws["F44"].value
        ok = LO <= d44 <= HI and LO <= f44 <= HI
        entry = {"bottom_up_FY24_D44": round(d44, 3), "bottom_up_FY26_F44": round(f44, 3),
                 "C-02_numeric_pass": ok, "A-03_numeric_pass": None}
        for view in (f"glm_present_{inp}", f"glm_absent_{inp}"):
            res[view] = entry
        print(f"input {inp}: D44={d44:.1f} F44={f44:.1f} C-02 numeric {'PASS' if ok else 'FAIL'}")
    (ROOT / "results" / "code_check_glm.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
