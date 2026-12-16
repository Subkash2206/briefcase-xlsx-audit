"""Deterministic checks for the mechanical parts of the market-model rubric.

These cover only sub-criteria that code can decide exactly. They are not a
full replacement for any rubric item.

W1-T2-A-07 (render integrity), the parts code can check:
  (a) no error values (#REF!, #DIV/0!, #VALUE!, #NAME?, #N/A) in populated cells
  (c) descriptive tab names, not Sheet1 / Sheet2
  (d) no formula text stored as a literal string
  ('###' truncation depends on column width when rendered and is not checked.)

Also reported for every workbook:
  formulas_blank: formula cells with no saved value, i.e. what a parser that
  does not recalculate sees as empty.
"""
import json
import re
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parents[1]
SUBS = ROOT / "data" / "submissions"
ERRORS = ("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "#NULL!")
PLACEHOLDER_TAB = re.compile(r"^sheet\d*$", re.IGNORECASE)
# Text that looks like real formula syntax: a function call, a sheet reference
# or a cell reference right after "=". Labels such as "= survey growth" do not match.
FORMULA_TEXT = re.compile(r"^=\s*([A-Z][A-Z0-9.]*\(|'[^']+'!|[A-Za-z_]\w*!|\$?[A-Z]{1,3}\$?\d)")


def check(path: Path, recalc_path: Path | None) -> dict:
    wb_f = openpyxl.load_workbook(path, data_only=False)
    wb_v = openpyxl.load_workbook(recalc_path or path, data_only=True)
    wb_raw = openpyxl.load_workbook(path, data_only=True)
    errors, text_formulas, formulas, blank = [], [], 0, 0
    for ws in wb_f.worksheets:
        for row in ws.iter_rows():
            for c in row:
                if c.value is None:
                    continue
                if c.data_type == "f":
                    formulas += 1
                    if wb_raw[ws.title][c.coordinate].value is None:
                        blank += 1
                elif isinstance(c.value, str) and FORMULA_TEXT.match(c.value.strip()):
                    text_formulas.append(f"{ws.title}!{c.coordinate}")
                v = wb_v[ws.title][c.coordinate].value
                if isinstance(v, str) and v.strip() in ERRORS:
                    errors.append(f"{ws.title}!{c.coordinate}={v}")
    tabs = [ws.title for ws in wb_f.worksheets]
    placeholder_tabs = [t for t in tabs if PLACEHOLDER_TAB.match(t.strip())]
    return {
        "tabs": tabs,
        "formulas": formulas,
        "formulas_blank": blank,
        "a07_error_cells": errors[:20],
        "a07_error_count": len(errors),
        "a07_placeholder_tabs": placeholder_tabs,
        "a07_formula_text_cells": text_formulas[:20],
        "a07_mechanical_pass": not errors and not placeholder_tabs and not text_formulas,
    }


def main() -> None:
    out = {}
    for sub in sorted(SUBS.iterdir()):
        src = sub / "market_model.xlsx"
        if not src.exists():
            continue
        recalc = ROOT / "recalc" / sub.name / "out" / "in.xlsx"
        out[sub.name] = check(src, recalc if recalc.exists() else None)
        r = out[sub.name]
        print(f"{sub.name:24s} formulas={r['formulas']:4d} blank={r['formulas_blank']:4d} "
              f"errors={r['a07_error_count']} placeholder_tabs={r['a07_placeholder_tabs']} "
              f"text_formulas={len(r['a07_formula_text_cells'])} "
              f"A-07 mechanical pass={r['a07_mechanical_pass']}")
    (ROOT / "results" / "code_checks.json").write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
