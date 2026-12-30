"""Generic detection of FX rate cells and USD conversions in a workbook, with no per-workbook map.

FX cells    numeric cells between 0.3 and 1.0 on a row whose label (any text in the first three
            columns) names an exchange rate: "FX", "USD/NZD", "NZD/USD" or "USD per".
Conversions formula cells whose formula is a pure product (references, numbers and brackets,
            no + - / or functions) that uses exactly one FX cell. The implied rate is the value
            divided by the product of the other references, so a constant factor slipped into a
            conversion (like x0.9) shows up as a wrong implied rate.
Years       for the documented-rate check, an FX cell's fiscal year is read from its row label
            if the label names one, otherwise from the nearest "FY.." header above it.
Excluded    rows whose label marks a what-if rate (sensitivity, scenario, low/high, breakeven),
            which are deliberately not the house rate.
"""
import re

FX_LABEL = re.compile(r"\bFX\b|USD\s*/\s*NZD|NZD\s*/\s*USD|USD per", re.I)
# What-if rates (sensitivity axes, scenarios, breakevens) are not documented house rates.
NOT_HOUSE_RATE = re.compile(r"sensitiv|scenario|breakeven|stress|\blow\b|\bhigh\b|axis", re.I)
REF = re.compile(r"(?:'?([A-Za-z0-9_ ]+)'?!)?\$?([A-Z]{1,3})\$?(\d+)")
PURE_PRODUCT = re.compile(r"^[\s()*.\d$A-Za-z0-9_'!]+$")
YEAR = re.compile(r"FY\s*'?(20)?(\d\d)(?!\d)", re.I)


def _label(ws, r):
    return " ".join(str(ws.cell(r, c).value) for c in (1, 2, 3)
                    if isinstance(ws.cell(r, c).value, str))


def _year(ws, r, c):
    m = YEAR.search(_label(ws, r))
    if m:
        return 2000 + int(m.group(2))
    for rr in range(r - 1, 0, -1):
        v = ws.cell(rr, c).value
        if isinstance(v, str):
            m = YEAR.search(v)
            if m:
                return 2000 + int(m.group(2))
        elif isinstance(v, int) and 2015 <= v <= 2040:
            return v
    return None


def find_fx_cells(wb_vals):
    fx = {}
    for ws in wb_vals.worksheets:
        for r in range(1, ws.max_row + 1):
            lab = _label(ws, r)
            if not FX_LABEL.search(lab) or NOT_HOUSE_RATE.search(lab):
                continue
            for c in range(2, ws.max_column + 1):
                v = ws.cell(r, c).value
                if isinstance(v, (int, float)) and not isinstance(v, bool) and 0.3 <= v <= 1.0:
                    fx[(ws.title, ws.cell(r, c).coordinate)] = (v, _year(ws, r, c))
    return fx


def find_conversions(wb_formulas, fx):
    out = []
    for ws in wb_formulas.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                f = cell.value
                if not (isinstance(f, str) and f.startswith("=")):
                    continue
                body = f[1:]
                # pure product only: drop sheet names before testing the operator set
                stripped = re.sub(r"'[^']*'!|[A-Za-z0-9_]+!", "", body)
                if not PURE_PRODUCT.match(stripped) or re.search(r"[A-Za-z]{2,}\(", body):
                    continue
                refs = [((m.group(1) or ws.title).strip("'"), f"{m.group(2)}{m.group(3)}")
                        for m in REF.finditer(body)]
                fx_refs = [r for r in refs if r in fx]
                if len(fx_refs) == 1 and len(refs) >= 2:
                    others = [r for r in refs if r != fx_refs[0]]
                    out.append(((ws.title, cell.coordinate), others, fx_refs[0]))
    return out
