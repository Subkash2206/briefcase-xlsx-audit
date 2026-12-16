"""Build two text views of every submitted market_model.xlsx.

raw   : the file exactly as submitted, read the way a plain Python parser
        (openpyxl data_only=True, which pandas also uses) reads it. Formula
        cells with no saved value come out empty.
recalc: the same file after LibreOffice opens it, recalculates every
        formula and saves it again, then read the same way.

Each view is a plain text dump, sheet by sheet, one non-empty cell per line,
so the judge sees the same layout in both views. Only the cell values differ.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parents[1]
SUBS = ROOT / "data" / "submissions"
VIEWS = ROOT / "views"
RECALC_DIR = ROOT / "recalc"


def dump(path: Path) -> tuple[str, dict]:
    """Return a text dump of the workbook values and simple stats."""
    wb_vals = openpyxl.load_workbook(path, data_only=True)
    wb_form = openpyxl.load_workbook(path, data_only=False)
    lines, stats = [], {"cells": 0, "formulas": 0, "formulas_blank": 0}
    for ws in wb_vals.worksheets:
        ws_form = wb_form[ws.title]
        lines.append(f"=== Sheet: {ws.title} ===")
        for row in ws_form.iter_rows():
            for cell in row:
                if cell.value is None:
                    continue
                is_formula = isinstance(cell.value, str) and cell.value.startswith("=")
                value = ws[cell.coordinate].value
                stats["cells"] += 1
                if is_formula:
                    stats["formulas"] += 1
                    if value is None:
                        stats["formulas_blank"] += 1
                if value is None:
                    continue
                if isinstance(value, float):
                    value = f"{value:.6g}"
                lines.append(f"{cell.coordinate}: {value}")
    return "\n".join(lines), stats


def recalculate(src: Path, model: str) -> Path:
    """Open the file in LibreOffice headless and save it again, recalculated."""
    out_dir = RECALC_DIR / model
    out_dir.mkdir(parents=True, exist_ok=True)
    work = out_dir / "in.xlsx"
    shutil.copy(src, work)
    subprocess.run(
        ["soffice", "--headless", "--calc", "--convert-to", "xlsx", "--outdir",
         str(out_dir / "out"), str(work)],
        check=True, capture_output=True, timeout=300,
    )
    return out_dir / "out" / "in.xlsx"


def main() -> None:
    VIEWS.mkdir(exist_ok=True)
    summary = {}
    for sub in sorted(SUBS.iterdir()):
        src = sub / "market_model.xlsx"
        if not src.exists():
            continue
        model = sub.name
        raw_text, raw_stats = dump(src)
        recalc_text, recalc_stats = dump(recalculate(src, model))
        (VIEWS / f"{model}__raw.txt").write_text(raw_text)
        (VIEWS / f"{model}__recalc.txt").write_text(recalc_text)
        summary[model] = {
            "raw": raw_stats,
            "recalc": recalc_stats,
            "raw_lines": raw_text.count("\n") + 1,
            "recalc_lines": recalc_text.count("\n") + 1,
        }
        print(model, json.dumps(summary[model]), file=sys.stderr)
    (ROOT / "results" / "view_stats.json").write_text(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
