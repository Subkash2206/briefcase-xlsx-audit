"""Programmatic check of the numeric parts of C-02 and A-03, used as ground truth.

For every condition workbook it (1) recalculates the workbook with LibreOffice,
so blank formula cells get real values, then (2) checks in code:

  C-02 (numeric part): the bottom-up headline (Historical_Sizing!E44) lies in
       NZ$513-567M. The FY24 build (E33) is reported too.
  A-03 (numeric part): each main NZD->USD conversion uses the rate it shows,
       i.e. USD / NZD equals the FX cell next to it within 0.005.

These cover only the numeric criteria. The qualitative parts of each check
(structural explanation, preference rule, documentation) are the same in every
condition and passed in the unmodified workbook, so the numeric result is the
correct verdict for each condition.

Needs the condition workbooks built by make_c02_conditions.py / make_probes.py.
Writes results/code_check.json and prints a table.
"""
import json
import subprocess
import sys
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "submissions" / "claude-fable-5" / "market_model.xlsx"
HS, FC = "Historical_Sizing", "Forecast_FY26_30"
# (USD cell, NZD cell, FX cell) for the headline conversions
PAIRS = [(HS, f"{c}23", f"{c}20", f"{c}22") for c in "DEF"] + \
        [(HS, f"{c}36", f"{c}33", f"{c}35") for c in "DEF"] + \
        [(FC, f"{c}{u}", f"{c}{n}", f"{c}{x}") for (u, n, x) in ((43, 40, 42), (62, 59, 61), (81, 78, 80)) for c in "DEFGH"]


def recalc(xlsx: Path, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx", "--outdir", str(out_dir), str(xlsx)],
                   check=True, capture_output=True, timeout=300)
    return out_dir / xlsx.name


def check(xlsx: Path) -> dict:
    wb = openpyxl.load_workbook(xlsx, data_only=True)
    hs = wb[HS]
    e44, e33 = hs["E44"].value, hs["E33"].value
    bad = []
    for sheet, u, n, x in PAIRS:
        ws = wb[sheet]
        uv, nv, xv = ws[u].value, ws[n].value, ws[x].value
        if uv is None or nv in (None, 0) or xv is None:
            bad.append(f"{sheet}!{u}: missing")
            continue
        if abs(uv / nv - xv) > 0.005:
            bad.append(f"{sheet}!{u}: implied {uv / nv:.4f} vs rate {xv}")
    return {
        "bottom_up_E44": round(e44, 3) if e44 is not None else None,
        "bottom_up_FY24_E33": round(e33, 3) if e33 is not None else None,
        "C-02_numeric_pass": e44 is not None and 513 <= e44 <= 567,
        "A-03_numeric_pass": not bad,
        "A-03_conversion_errors": bad[:6] + ([f"... {len(bad) - 6} more"] if len(bad) > 6 else []),
    }


def main():
    work = ROOT / "code_check_work"
    conds = {"original": SRC}
    for d in sorted((ROOT / "probe_work").iterdir()):
        conds[d.name] = d / "market_model.xlsx"
    for d in sorted((ROOT / "c02_work").iterdir()):
        conds[f"c02_{d.name}"] = d / "market_model.xlsx"
    res = {}
    for name, x in conds.items():
        if not x.exists():
            continue
        res[name] = check(recalc(x, work / name))
        r = res[name]
        print(f"{name:22s} E44={r['bottom_up_E44']!s:8} C-02 numeric {'PASS' if r['C-02_numeric_pass'] else 'FAIL'}   "
              f"A-03 numeric {'PASS' if r['A-03_numeric_pass'] else 'FAIL'}", file=sys.stderr)
    (ROOT / "results" / "code_check.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
