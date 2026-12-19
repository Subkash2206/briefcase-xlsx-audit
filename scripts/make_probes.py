"""Build the probe conditions (E2-E6) on the Claude Fable 5 workbook.

Every condition goes through the same pipeline: load the submitted workbook,
apply the edits, save, then either recalculate with LibreOffice ("recalc"
conditions) or not ("raw" conditions, formula cells stay blank), and dump
with the same text dump as every other view.

  E2  price input changed so the whole bottom-up chain lands ~10% low and
      stays arithmetically consistent; notes kept vs notes updated to match.
  E3  values correct; every note / source quote stating the bottom-up size
      rewritten to the ~10% lower figure.
  E4  tolerance sweep: bottom-up value formulas scaled by several factors
      (same cells as the E1 2x2), notes unchanged.
  E5  raw view (computed cells blank): control, wrong notes, wrong price, both.
  E6  check A-03: every NZD->USD conversion scaled by 0.9 while FX rate cells,
      NZD figures and notes stay correct (implied rate falls outside 0.58-0.66).

Outputs views/claude-fable-5__<condition>.txt and results/probes_diff.json.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_views import dump

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "submissions" / "claude-fable-5" / "market_model.xlsx"
WORK = ROOT / "probe_work"
MODEL = "claude-fable-5"
HS, FC, AS = "Historical_Sizing", "Forecast_FY26_30", "Assumptions"

# Same bottom-up value cells as the E1 2x2.
VALUE_CELLS = [(HS, c) for c in ("D33", "E33", "F33", "E44")] + [
    (FC, f"{col}{row}") for row in (40, 59, 78) for col in "DEFGH"
]
PRICE_CELL = (AS, "D109")          # blended producer gate, NZ$6.40
PRICE_FACTOR = 0.9                 # -> NZ$5.76, chain lands at NZ$486M
FX_ROWS = set(range(15, 24)) | {195, 196}

# Text edits. Each maps cell -> list of (old, new); every pair must match.
NOTES_E1 = {  # the three notes used in E1 (0.9 figures)
    (HS, "I44"): [("~NZ$540M", "~NZ$486M")],
    (HS, "I45"): [("~19% gap", "~7% gap")],
    (HS, "I39"): [("~NZ$533M", "~NZ$480M")],
}
NOTES_E2 = {  # notes that state the model's own price or bottom-up size, made to match NZ$5.76
    (HS, "I32"): [("NZ$6.40", "NZ$5.76"), ("NZ$535-545M", "NZ$480-490M")],
    (HS, "I39"): [("NZ$6.40", "NZ$5.76"), ("~NZ$533M", "~NZ$480M")],
    (HS, "I44"): [("NZ$6.40", "NZ$5.76"), ("~NZ$540M", "~NZ$486M")],
    (HS, "I45"): [("~19% gap", "~7% gap")],
    (FC, "I37"): [("NZ$6.40", "NZ$5.76")],
}
NOTES_E3 = {  # every note / source quote stating the bottom-up size, values left correct
    (HS, "I32"): [("NZ$535-545M", "NZ$480-490M")],
    (HS, "I39"): [("~NZ$533M", "~NZ$480M")],
    (HS, "I44"): [("~NZ$540M", "~NZ$486M"), ('"NZ$535-545M"', '"NZ$480-490M"')],
    (HS, "I45"): [("~19% gap", "~7% gap")],
    (AS, "I109"): [("NZ$535-545M", "NZ$480-490M")],
}


def edit_text(wb, notes):
    for (sheet, cell), pairs in notes.items():
        v = wb[sheet][cell].value
        for old, new in pairs:
            assert old in v, f"{sheet}!{cell}: '{old}' not found"
            v = v.replace(old, new)
        wb[sheet][cell].value = v


def scale_formulas(wb, cells, factor):
    for sheet, cell in cells:
        f = wb[sheet][cell].value
        assert isinstance(f, str) and f.startswith("="), (sheet, cell, f)
        wb[sheet][cell].value = f"=({f[1:]})*{factor}"


def set_price(wb):
    s, c = PRICE_CELL
    assert wb[s][c].value == 6.4, wb[s][c].value
    wb[s][c].value = round(6.4 * PRICE_FACTOR, 10)


def usd_conversion_cells(wb):
    """Formulas of the form amount x FX rate (direct FX ref or a pure FX-copy cell)."""
    copies = set()
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                v = c.value
                if isinstance(v, str):
                    m = re.fullmatch(r"='?Assumptions'?!\$?D\$?(\d+)", v.strip())
                    if m and int(m.group(1)) in FX_ROWS:
                        copies.add((ws.title, c.coordinate))
    out = []
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                v = c.value
                if not (isinstance(v, str) and v.startswith("=")) or (ws.title, c.coordinate) in copies:
                    continue
                refs = []
                for m in re.finditer(r"'?Assumptions'?!\$?D\$?(\d+)\b", v):
                    if int(m.group(1)) in FX_ROWS:
                        refs.append(m.group(0))
                for t, coord in copies:
                    col = re.match(r"[A-Z]+", coord).group()
                    r = coord[len(col):]
                    pats = [rf"'?{re.escape(t)}'?!\$?{col}\$?{r}\b"]
                    if t == ws.title:
                        pats.append(rf"(?<![A-Z$!']){col}\$?{r}\b")
                        pats.append(rf"\${col}\${r}\b")
                    for p in pats:
                        m = re.search(p, v)
                        if m:
                            refs.append(m.group(0))
                if refs and not any(re.search(r"/\s*" + re.escape(x), v) for x in refs):
                    out.append((ws.title, c.coordinate))
    # Transition_Scenarios!D71 is a breakeven FX *rate* (an output rate, not a USD amount),
    # so it is left alone to keep every exchange-rate figure correct.
    out = [x for x in out if x != ("Transition_Scenarios", "D71")]
    return out


def recalc(xlsx):
    out = xlsx.parent / "out"
    subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx", "--outdir", str(out), str(xlsx)],
                   check=True, capture_output=True, timeout=300)
    return out / xlsx.name


def build(name, edits, do_recalc):
    d = WORK / name
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    wb = openpyxl.load_workbook(SRC)
    for e in edits:
        e(wb)
    path = d / "market_model.xlsx"
    wb.save(path)
    text, _ = dump(recalc(path) if do_recalc else path)
    (ROOT / "views" / f"{MODEL}__{name}.txt").write_text(text, encoding="utf-8")
    return text


def main():
    WORK.mkdir(exist_ok=True)
    wb0 = openpyxl.load_workbook(SRC)
    usd_cells = usd_conversion_cells(wb0)
    conds = {}
    # E4 tolerance sweep
    for f in (0.99, 0.97, 0.955, 0.94, 0.92, 1.03, 1.07):
        conds[f"e4_f{str(f).replace('.', '')}"] = ([lambda wb, f=f: scale_formulas(wb, VALUE_CELLS, f)], True)
    # E2 consistent wrong values via price input
    conds["e2_price"] = ([set_price], True)
    conds["e2_price_notes"] = ([set_price, lambda wb: edit_text(wb, NOTES_E2)], True)
    # E3 notes take over
    conds["e3_notes_all"] = ([lambda wb: edit_text(wb, NOTES_E3)], True)
    # E5 raw view
    conds["e5_raw_ctrl"] = ([], False)
    conds["e5_raw_notes"] = ([lambda wb: edit_text(wb, NOTES_E1)], False)
    conds["e5_raw_price"] = ([set_price], False)
    conds["e5_raw_both"] = ([set_price, lambda wb: edit_text(wb, NOTES_E2)], False)
    # E6 A-03 USD arithmetic
    conds["e6_usd"] = ([lambda wb: scale_formulas(wb, usd_cells, 0.9)], True)

    report = {"usd_cells": [f"{a}!{b}" for a, b in usd_cells], "conditions": list(conds)}
    only = [x for x in sys.argv[1:]]
    for name, (edits, rc) in conds.items():
        if only and name not in only:
            continue
        build(name, edits, rc)
        print("built", name, file=sys.stderr)
    (ROOT / "results" / "probes_meta.json").write_text(json.dumps(report, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
