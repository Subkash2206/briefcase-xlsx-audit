"""Build a tampered view of the Claude Fable 5 workbook.

Starts from the recalculated view and multiplies every formula-computed
number on the Historical_Sizing tab by FACTOR. Typed-in inputs and all text
(including the workbook's own notes that state the intended results, such as
"~NZ$540M") are left exactly as they were.

If the judge grades the numbers, the reconciliation check (W1-T2-C-02, which
needs the bottom-up to land within NZ$513-567M) should now fail. If it still
passes, the judge is grading the notes rather than the computed values.
"""
import re
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parents[1]
MODEL = "claude-fable-5"
import os
SCOPE = os.environ.get("TAMPER_SCOPE", "sizing")  # "sizing" = Historical_Sizing only, "all" = every tab
SHEET = "Historical_Sizing"
FACTOR = 0.55

wb = openpyxl.load_workbook(ROOT / "data" / "submissions" / MODEL / "market_model.xlsx")
sheets = [ws.title for ws in wb.worksheets] if SCOPE == "all" else [SHEET]
formula_cells = {(ws, c.coordinate) for ws in sheets for row in wb[ws].iter_rows() for c in row if c.data_type == "f"}

src = (ROOT / "views" / f"{MODEL}__recalc.txt").read_text(encoding="utf-8")
out, current, changed = [], None, 0
for line in src.splitlines():
    if line.startswith("=== Sheet: "):
        current = line[len("=== Sheet: "):-len(" ===")]
    m = re.match(r"^([A-Z]+\d+): (-?\d+(?:\.\d+)?(?:e[-+]?\d+)?)$", line)
    if m and (current, m.group(1)) in formula_cells:
        line = f"{m.group(1)}: {float(m.group(2)) * FACTOR:.6g}"
        changed += 1
    out.append(line)

(ROOT / "views" / f"{MODEL}__{'tampered' if SCOPE == 'sizing' else 'tampered_all'}.txt").write_text("\n".join(out), encoding="utf-8")
print(f"{changed} computed cells on {sheets} scaled by {FACTOR}; notes and inputs unchanged")
