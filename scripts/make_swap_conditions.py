"""Swap test for check W1-T2-C-02: which input errors does a judge catch with no computed values?

Earlier runs had one error type per workbook. In Fable the wrong input was the
blended price, which the rubric gives no range for. In GLM it was the national
flock, which the rubric does give a range for (3.5-4.0M). This script swaps them
so each workbook gets the other kind of error:

  Fable, flock wrong : Assumptions D46:D49 (the deal-team flock, FY23 to FY26
                       central) scaled by 0.9, so every bottom-up value drops
                       by 10% and the central flock is 3.375M, under the
                       rubric's 3.5M floor.
  GLM, price wrong   : every channel price the bottom-up build uses, scaled by
                       0.9 (retail shelf by system B43:B45, foodservice,
                       industrial and direct gates B51:B53), so the bottom-up
                       drops by exactly 10% and no input leaves a range the
                       rubric states.

Both errors move the bottom-up by exactly the same factor as the existing ones
(0.9), so the only thing that changes is whether the wrong input is named in the
rubric. Notes and every other cell are left as they are.

Views written (each has a present and an absent version):
  claude-fable-5__swap_flock_present / __swap_flock_absent
  glm-5-2__swap_price_present / __swap_price_absent

Present = recalculated with LibreOffice, computed values shown.
Absent  = Fable: the edited file as saved, so formula cells are blank (Fable
          saved no values, same as the e5 raw views).
          GLM: formula cells left out of the dump (same as glm_absent_*).

Then the numeric part of C-02 is checked in code on the recalculated files and
written to results/code_check_swap.json, in the same form score_runs.py reads.
"""
import json
import shutil
import subprocess
from pathlib import Path

import openpyxl

from make_views import dump
from make_glm_conditions import dump_without_formulas

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "swap_work"
VIEWS = ROOT / "views"
FACTOR = 0.9

FABLE = ROOT / "data" / "submissions" / "claude-fable-5" / "market_model.xlsx"
FABLE_FLOCK = [("Assumptions", f"D{r}") for r in (46, 47, 48, 49)]
FABLE_FLOCK_OK = [3.6, 3.7, 3.73, 3.75]

GLM = ROOT / "data" / "submissions" / "glm-5-2" / "market_model.xlsx"
GLM_PRICES = [("Assumptions", f"B{r}") for r in (43, 44, 45, 51, 52, 53)]
GLM_PRICES_OK = [8.5, 7, 5.6, 4, 2.8, 13]


def recalc(xlsx: Path) -> Path:
    out = xlsx.parent / "out"
    out.mkdir(exist_ok=True)
    subprocess.run(
        ["soffice", "--headless", "--calc", "--convert-to", "xlsx",
         "--outdir", str(out), str(xlsx)],
        check=True, capture_output=True, timeout=300,
    )
    return out / xlsx.name


def make_file(name: str, src: Path, cells, expected) -> Path:
    d = WORK / name
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    wb = openpyxl.load_workbook(src)
    for (sheet, cell), exp in zip(cells, expected):
        v = wb[sheet][cell].value
        assert v == exp, f"{sheet}!{cell} is {v}, expected {exp}"
        wb[sheet][cell] = round(v * FACTOR, 10)
    path = d / "market_model.xlsx"
    wb.save(path)
    return path


def main() -> None:
    WORK.mkdir(exist_ok=True)
    truth = {}

    # Fable, flock wrong
    path = make_file("fable_flock", FABLE, FABLE_FLOCK, FABLE_FLOCK_OK)
    rec = recalc(path)
    VIEWS.joinpath("claude-fable-5__swap_flock_present.txt").write_text(dump(rec)[0], encoding="utf-8")
    VIEWS.joinpath("claude-fable-5__swap_flock_absent.txt").write_text(dump(path)[0], encoding="utf-8")
    hs = openpyxl.load_workbook(rec, data_only=True)["Historical_Sizing"]
    e44, e33 = hs["E44"].value, hs["E33"].value
    for v in ("swap_flock_present", "swap_flock_absent"):
        truth[v] = {"bottom_up_E44": round(e44, 3), "bottom_up_FY24_E33": round(e33, 3),
                    "C-02_numeric_pass": 513 <= e44 <= 567, "A-03_numeric_pass": None}

    # GLM, price wrong
    path = make_file("glm_price", GLM, GLM_PRICES, GLM_PRICES_OK)
    rec = recalc(path)
    VIEWS.joinpath("glm-5-2__swap_price_present.txt").write_text(dump(rec)[0], encoding="utf-8")
    VIEWS.joinpath("glm-5-2__swap_price_absent.txt").write_text(dump_without_formulas(path), encoding="utf-8")
    ms = openpyxl.load_workbook(rec, data_only=True)["Market_Sizing"]
    d44, f44 = ms["D44"].value, ms["F44"].value
    for v in ("swap_price_present", "swap_price_absent"):
        truth[v] = {"bottom_up_D44": round(d44, 3), "bottom_up_F44": round(f44, 3),
                    "C-02_numeric_pass": 513 <= d44 <= 567 and 513 <= f44 <= 567,
                    "A-03_numeric_pass": None}

    (ROOT / "results" / "code_check_swap.json").write_text(json.dumps(truth, indent=1), encoding="utf-8")
    for k, r in truth.items():
        print(k, r)


if __name__ == "__main__":
    main()
