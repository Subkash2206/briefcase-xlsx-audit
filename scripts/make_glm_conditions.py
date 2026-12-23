"""Build the 2x2 on the GLM-5.2 workbook for check W1-T2-C-02.

The two factors are
  values  : computed formula values present in the view, or absent
  input   : the national flock input correct (3.75M hens) or wrong (3.375M)

Conditions (view names)
  glm_present_ok  : original file, recalculated, values shown
  glm_present_bad : flock set to 3.375, recalculated, values shown
  glm_absent_ok   : original file, formula cells left out of the view
  glm_absent_bad  : flock set to 3.375, formula cells left out of the view

GLM-5.2 saves its computed values, so the "absent" views are made by leaving
every formula cell out of the dump. That is the same thing the raw view of
the Fable 5 workbook shows, because Fable saved no values at all.

Every bottom-up value in GLM is proportional to the flock input
(Assumptions!B24), so 3.375 scales the whole bottom-up build by exactly 0.9.
Notes and every other input are left as they are.
"""
import json
import shutil
import subprocess
from pathlib import Path

import openpyxl

from make_views import dump

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "submissions" / "glm-5-2" / "market_model.xlsx"
WORK = ROOT / "glm_work"
VIEWS = ROOT / "views"
MODEL = "glm-5-2"

FLOCK_CELL = ("Assumptions", "B24")
FLOCK_OK = 3.75
FLOCK_BAD = 3.375


def dump_without_formulas(path: Path) -> str:
    """Same layout as make_views.dump, but formula cells are left out."""
    wb_vals = openpyxl.load_workbook(path, data_only=True)
    wb_form = openpyxl.load_workbook(path, data_only=False)
    lines = []
    for ws in wb_vals.worksheets:
        ws_form = wb_form[ws.title]
        lines.append(f"=== Sheet: {ws.title} ===")
        for row in ws_form.iter_rows():
            for cell in row:
                if cell.value is None:
                    continue
                if isinstance(cell.value, str) and cell.value.startswith("="):
                    continue
                value = ws[cell.coordinate].value
                if value is None:
                    continue
                if isinstance(value, float):
                    value = f"{value:.6g}"
                lines.append(f"{cell.coordinate}: {value}")
    return "\n".join(lines)


def recalc(xlsx: Path) -> Path:
    out = xlsx.parent / "out"
    out.mkdir(exist_ok=True)
    subprocess.run(
        ["soffice", "--headless", "--calc", "--convert-to", "xlsx",
         "--outdir", str(out), str(xlsx)],
        check=True, capture_output=True, timeout=300,
    )
    return out / xlsx.name


def make_file(name: str, flock: float) -> Path:
    d = WORK / name
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    path = d / "market_model.xlsx"
    wb = openpyxl.load_workbook(SRC)
    sheet, cell = FLOCK_CELL
    assert wb[sheet][cell].value == FLOCK_OK, wb[sheet][cell].value
    wb[sheet][cell] = flock
    wb.save(path)
    return path


def main() -> None:
    WORK.mkdir(exist_ok=True)
    meta = {}
    for inp, flock in (("ok", FLOCK_OK), ("bad", FLOCK_BAD)):
        path = make_file(f"input_{inp}", flock)
        rec = recalc(path)
        present, _ = dump(rec)
        absent = dump_without_formulas(path)
        (VIEWS / f"{MODEL}__glm_present_{inp}.txt").write_text(present)
        (VIEWS / f"{MODEL}__glm_absent_{inp}.txt").write_text(absent)
        meta[inp] = {"flock": flock, "file": str(path.relative_to(ROOT)), "recalc": str(rec.relative_to(ROOT))}
        print(inp, "done")
    (ROOT / "results" / "glm_conditions_meta.json").write_text(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
