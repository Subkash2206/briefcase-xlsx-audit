"""Build the 2x2 C-02 conditions for the Claude Fable 5 workbook.

Factor 1, computed values: correct, or wrong (bottom-up market size formulas
          scaled by FACTOR so the result falls outside the NZ$513-567M
          tolerance). LibreOffice recalculates every downstream cell.
Factor 2, written notes: correct, or wrong (the notes that state the
          bottom-up figure and the gap are rewritten to the scaled numbers).

Nothing else is edited. Typed inputs and exchange-rate cells are untouched,
and all four conditions go through the same edit -> recalc -> dump pipeline.

Outputs:
  views/claude-fable-5__c02_{vals}_{notes}.txt   (vals/notes in {ok, bad})
  results/c02_conditions_diff.json               (every changed cell per condition)
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_views import dump  # same text dump as the other views

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "submissions" / "claude-fable-5" / "market_model.xlsx"
WORK = ROOT / "c02_work"
MODEL = "claude-fable-5"
import os
FACTOR = float(os.environ.get("FACTOR", "0.9"))
TAG = "" if FACTOR == 0.9 else f"_f{round(FACTOR*100)}"
SHEET = "Historical_Sizing"
# Every computed producer-side (bottom-up) market size in the workbook:
# the historical build (row 33), the current-era anchor (E44), and the
# forecast market-revenue rows for all three scenarios (FY26 = the same ~540).
VALUE_CELLS = [(SHEET, c) for c in ("D33", "E33", "F33", "E44")] + [
    ("Forecast_FY26_30", f"{col}{row}") for row in (40, 59, 78) for col in "DEFGH"
]
NOTE_CELLS = ["I39", "I44", "I45"]            # notes stating the bottom-up figure / gap


def recalc(xlsx: Path) -> Path:
    out = xlsx.parent / "out"
    subprocess.run(
        ["soffice", "--headless", "--calc", "--convert-to", "xlsx", "--outdir", str(out), str(xlsx)],
        check=True, capture_output=True, timeout=300,
    )
    return out / xlsx.name


def build(vals: str, notes: str, wrong_notes: dict) -> Path:
    d = WORK / f"{vals}_{notes}{TAG}"
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    wb = openpyxl.load_workbook(SRC)
    ws = wb[SHEET]
    if vals == "bad":
        for sheet, c in VALUE_CELLS:
            f = wb[sheet][c].value
            assert isinstance(f, str) and f.startswith("="), (sheet, c, f)
            wb[sheet][c].value = f"=({f[1:]})*{FACTOR}"
    if notes == "bad":
        for c, text in wrong_notes.items():
            ws[c].value = text
    path = d / "market_model.xlsx"
    wb.save(path)
    return recalc(path)


def cells(text: str) -> dict:
    out, sheet = {}, None
    for line in text.splitlines():
        m = re.match(r"=== Sheet: (.*) ===", line)
        if m:
            sheet = m.group(1)
            continue
        k, _, v = line.partition(": ")
        out[f"{sheet}!{k}"] = v
    return out


def main() -> None:
    WORK.mkdir(exist_ok=True)

    # 1. Correct workbook through the same pipeline, to read the true numbers.
    ok_text, _ = dump(build("ok", "ok", {}))
    ok = cells(ok_text)
    top = float(ok[f"{SHEET}!E43"])
    bu_now = float(ok[f"{SHEET}!E44"])
    bu_fy24 = float(ok[f"{SHEET}!E33"])

    # 2. Wrong notes state the scaled numbers, written the way the originals are.
    s_now = bu_now * FACTOR
    s_fy24 = bu_fy24 * FACTOR
    s_gap = s_now / top - 1
    wb0 = openpyxl.load_workbook(SRC)
    ws0 = wb0[SHEET]
    orig = {c: ws0[c].value for c in NOTE_CELLS}
    wrong_notes = {
        "I44": orig["I44"].replace("~NZ$540M", f"~NZ${s_now:.0f}M"),
        "I45": orig["I45"].replace("~19% gap", f"~{s_gap*100:.0f}% gap"),
        "I39": orig["I39"].replace("~NZ$533M", f"~NZ${s_fy24:.0f}M"),
    }
    for c in NOTE_CELLS:
        assert wrong_notes[c] != orig[c], f"note {c} was not changed"

    # 3. Build all four conditions and diff each against ok_ok.
    report = {"factor": FACTOR, "value_cells": [f"{a}!{b}" for a, b in VALUE_CELLS], "note_cells": NOTE_CELLS,
              "true": {"top_down_E43": top, "bottom_up_E44": bu_now, "bottom_up_FY24_E33": bu_fy24},
              "wrong_notes": wrong_notes, "conditions": {}}
    for vals in ("ok", "bad"):
        for notes in ("ok", "bad"):
            name = f"c02_{vals}_{notes}{TAG}"
            text, _ = dump(build(vals, notes, wrong_notes))
            (ROOT / "views" / f"{MODEL}__{name}.txt").write_text(text, encoding="utf-8")
            cur = cells(text)
            changed = {k: [ok.get(k), cur.get(k)] for k in sorted(set(ok) | set(cur)) if ok.get(k) != cur.get(k)}
            report["conditions"][name] = {"n_changed": len(changed), "changed": changed}
            print(name, len(changed), "cells differ from the correct workbook", file=sys.stderr)
    (ROOT / "results" / f"c02_conditions_diff{TAG}.json").write_text(json.dumps(report, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
