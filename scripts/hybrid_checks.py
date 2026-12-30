"""Programmatic checks for the hybrid evaluation (arm 3 of the comparison).

For each condition it recalculates the condition's workbook with LibreOffice and
tests the numeric criteria of C-02 and A-03, taking the thresholds from the rubric
text itself rather than hard-coding them:

  C-02  the bottom-up headline lies in the rubric's NZ$ band, and the flock,
        eggs/hen and utilisation inputs lie in the rubric's ranges.
  A-03  every documented FX rate is within the rubric's tolerance of the workbook
        curve listed in the rubric, and every USD figure equals NZD x the rate
        shown next to it within that tolerance.

The only per-workbook knowledge is a small map of which cells hold the headline,
the inputs and the USD / NZD / FX triples.

It writes results/hybrid_checks.json with a pass/fail and an evidence report per
(view, check). The evidence report is what the LLM sees in arm 3b; arm 3a only
uses the pass/fail. This is deliberately a separate implementation from
code_check.py and code_check_glm.py, but it tests the same numeric criteria, so
agreement with them is expected and is checked at the end.
"""
import json
import re
import subprocess
from pathlib import Path

import openpyxl

from generic_fx import find_fx_cells, find_conversions

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "hybrid_work" / "checks"
SUB = ROOT / "data" / "submissions"

# ---- thresholds read from the rubric --------------------------------------------------

RUBRIC = {json.loads(l)["check_id"]: json.loads(l) for l in open(ROOT / "data" / "checks.jsonl", encoding="utf-8")}


def c02_thresholds():
    s0 = RUBRIC["W1-T2-C-02"]["score_0_criteria"]
    lo, hi = map(float, re.search(r"NZ\$(\d+)-(\d+)M", s0).groups())
    flock = tuple(map(float, re.search(r"flock <([\d.]+)M or >([\d.]+)M", s0).groups()))
    eggs = tuple(map(float, re.search(r"eggs/hen <(\d+) or >(\d+)", s0).groups()))
    util = tuple(float(x) / 100 for x in re.search(r"utilisation <(\d+)% or >(\d+)%", s0).groups())
    return (lo, hi), flock, eggs, util


def a03_thresholds():
    s1 = RUBRIC["W1-T2-A-03"]["score_1_criteria"]
    curve = {int(y): float(r) for y, r in re.findall(r"FY(20\d\d) (0\.\d+)", s1)}
    tol = float(re.search(r"within \+-([\d.]+)", s1).group(1))
    return curve, tol


# ---- per-workbook cell map --------------------------------------------------------------

def fable_pairs():
    hs, fc = "Historical_Sizing", "Forecast_FY26_30"
    out = []
    for col, fy in zip("DEF", (2023, 2024, 2025)):
        out += [(hs, f"{col}23", f"{col}20", f"{col}22", fy), (hs, f"{col}36", f"{col}33", f"{col}35", fy)]
    for col, fy in zip("DEFGH", range(2026, 2031)):
        for u, n, x in ((43, 40, 42), (62, 59, 61), (81, 78, 80)):
            out.append((fc, f"{col}{u}", f"{col}{n}", f"{col}{x}", fy))
    return out  # (sheet, USD, NZD, FX, fiscal year); the FX cell is on the same sheet


def glm_pairs():
    out = []
    for col, fy in zip("BCDEFGHIJ", range(2022, 2031)):
        for sheet, u, n in (("Market_Sizing", 14, 12), ("Market_Sizing", 45, 44),
                            ("Market_Sizing", 50, 48), ("Forecast", 39, 38)):
            out.append((sheet, f"{col}{u}", (sheet, f"{col}{n}"), ("Assumptions", f"{col}6"), fy))
    out.append(("Sensitivities", "C7", ("Market_Sizing", "J44"), ("Assumptions", "J6"), 2030))
    return out


MAPS = {
    "claude-fable-5": {
        "headline": [("Historical_Sizing", "E44")],
        "flock": [("Assumptions", f"D{r}") for r in (46, 47, 48, 49)],
        "eggs": [("Assumptions", "D50")],
        "util": [("Assumptions", "D51")],
        "pairs": [(s, u, (s, n), (s, x), fy) for s, u, n, x, fy in fable_pairs()],
    },
    "glm-5-2": {
        "headline": [("Market_Sizing", "D44"), ("Market_Sizing", "F44")],
        "flock": [("Assumptions", "B24")],
        "eggs": [("Assumptions", "B25")],
        "util": [("Assumptions", "B26")],
        "pairs": glm_pairs(),
    },
}

# ---- conditions: view name -> (workbook, file the condition was built from) -----------------

CONDITIONS = {
    ("claude-fable-5", "recalc"): SUB / "claude-fable-5" / "market_model.xlsx",
    ("claude-fable-5", "e5_raw_ctrl"): SUB / "claude-fable-5" / "market_model.xlsx",
    ("claude-fable-5", "e2_price"): ROOT / "probe_work" / "e2_price" / "market_model.xlsx",
    ("claude-fable-5", "e5_raw_price"): ROOT / "probe_work" / "e5_raw_price" / "market_model.xlsx",
    ("claude-fable-5", "e4_f094"): ROOT / "probe_work" / "e4_f094" / "market_model.xlsx",
    ("claude-fable-5", "e4_f0955"): ROOT / "probe_work" / "e4_f0955" / "market_model.xlsx",
    ("claude-fable-5", "e6_usd"): ROOT / "probe_work" / "e6_usd" / "market_model.xlsx",
    ("claude-fable-5", "swap_flock_present"): ROOT / "swap_work" / "fable_flock" / "market_model.xlsx",
    ("claude-fable-5", "swap_flock_absent"): ROOT / "swap_work" / "fable_flock" / "market_model.xlsx",
    ("claude-fable-5", "fable_qual_present"): ROOT / "hybrid_work" / "fable_qual" / "market_model.xlsx",
    ("claude-fable-5", "fable_qual_raw"): ROOT / "hybrid_work" / "fable_qual" / "market_model.xlsx",
    ("glm-5-2", "glm_present_ok"): SUB / "glm-5-2" / "market_model.xlsx",
    ("glm-5-2", "glm_absent_ok"): SUB / "glm-5-2" / "market_model.xlsx",
    ("glm-5-2", "glm_present_bad"): ROOT / "glm_work" / "input_bad" / "market_model.xlsx",
    ("glm-5-2", "glm_absent_bad"): ROOT / "glm_work" / "input_bad" / "market_model.xlsx",
    ("glm-5-2", "swap_price_present"): ROOT / "swap_work" / "glm_price" / "market_model.xlsx",
    ("glm-5-2", "swap_price_absent"): ROOT / "swap_work" / "glm_price" / "market_model.xlsx",
    ("glm-5-2", "glm_usd_present"): ROOT / "hybrid_work" / "glm_usd" / "market_model.xlsx",
    ("glm-5-2", "glm_qual_present"): ROOT / "hybrid_work" / "glm_qual" / "market_model.xlsx",
    ("glm-5-2", "glm_qual_absent"): ROOT / "hybrid_work" / "glm_qual" / "market_model.xlsx",
    ("claude-fable-5", "fable_gaperr_present"): ROOT / "hybrid_work" / "fable_gaperr" / "market_model.xlsx",
    ("claude-fable-5", "fable_gaperr_raw"): ROOT / "hybrid_work" / "fable_gaperr" / "market_model.xlsx",
    ("glm-5-2", "glm_gaperr_present"): ROOT / "hybrid_work" / "glm_gaperr" / "market_model.xlsx",
    ("glm-5-2", "glm_gaperr_absent"): ROOT / "hybrid_work" / "glm_gaperr" / "market_model.xlsx",
    ("claude-fable-5", "e6_partial"): ROOT / "round3_work" / "e6_partial" / "market_model.xlsx",
    ("claude-fable-5", "e6_nonotes"): ROOT / "round3_work" / "e6_nonotes" / "market_model.xlsx",
    ("claude-fable-5", "fable_gapbasis_present"): ROOT / "round4_work" / "fable_gapbasis" / "market_model.xlsx",
    ("claude-fable-5", "fable_gapbasis_raw"): ROOT / "round4_work" / "fable_gapbasis" / "market_model.xlsx",
    ("glm-5-2", "glm_gapbasis_present"): ROOT / "round4_work" / "glm_gapbasis" / "market_model.xlsx",
    ("glm-5-2", "glm_gapbasis_absent"): ROOT / "round4_work" / "glm_gapbasis" / "market_model.xlsx",
}


def recalc(src: Path, tag: str) -> Path:
    out = WORK / tag
    out.mkdir(parents=True, exist_ok=True)
    subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx", "--outdir", str(out), str(src)],
                   check=True, capture_output=True, timeout=300)
    return out / src.name


def fmt(x, nd=3):
    return "missing" if x is None else (f"{x:.{nd}f}".rstrip("0").rstrip(".") if isinstance(x, float) else str(x))


def check_c02(wb, m):
    (lo, hi), flock, eggs, util = c02_thresholds()
    val = lambda sc: wb[sc[0]][sc[1]].value
    lines, ok = [], True
    for sc in m["headline"]:
        v = val(sc)
        good = v is not None and lo <= v <= hi
        ok &= good
        lines.append(f"Bottom-up market size {sc[0]}!{sc[1]} = NZ${fmt(v, 1)}M; required NZ${lo:g}-{hi:g}M: {'PASS' if good else 'FAIL'}")
    for name, cells, (a, b), unit in (("National flock", m["flock"], flock, "M hens"),
                                      ("Eggs per hen", m["eggs"], eggs, ""),
                                      ("Utilisation", m["util"], util, "")):
        vs = [val(sc) for sc in cells]
        good = all(v is not None and a <= v <= b for v in vs)
        ok &= good
        where = ", ".join(f"{s}!{c}" for s, c in cells)
        lines.append(f"{name} input ({where}) = {', '.join(fmt(v) for v in vs)}; required {a:g}-{b:g}{(' ' + unit) if unit else ''}: "
                     f"{'PASS' if good else 'FAIL'}")
    return ok, lines


def check_a03(wb, m):
    curve, tol = a03_thresholds()
    val = lambda sc: wb[sc[0]][sc[1]].value
    doc_bad, conv_bad, n = [], [], 0
    seen_fx = set()
    for sheet, usd, nzd, fx, fy in m["pairs"]:
        u, z, r = wb[sheet][usd].value, val(nzd), val(fx)
        n += 1
        if fx not in seen_fx:
            seen_fx.add(fx)
            if r is None or abs(r - curve[fy]) > tol:
                doc_bad.append(f"{fx[0]}!{fx[1]} = {fmt(r)} vs workbook FY{fy} {curve[fy]}")
        if u is None or z in (None, 0) or r is None or abs(u / z - r) > tol:
            imp = "missing" if (u is None or z in (None, 0)) else f"{u / z:.4f}"
            conv_bad.append(f"{sheet}!{usd} implies {imp} vs documented {fmt(r)}")
    lines = [
        f"Documented FX rates: {len(seen_fx) - len(doc_bad)} of {len(seen_fx)} within +-{tol:g} of the central workbook curve: "
        f"{'PASS' if not doc_bad else 'FAIL'}" + (f" (e.g. {doc_bad[0]})" if doc_bad else ""),
        f"Applied conversions: {n - len(conv_bad)} of {n} USD figures equal NZD x the documented rate within +-{tol:g}: "
        f"{'PASS' if not conv_bad else 'FAIL'}" + (f" (e.g. {conv_bad[0]}; {conv_bad[-1]})" if conv_bad else ""),
    ]
    return not doc_bad and not conv_bad, lines


def check_a03_generic(wb, src):
    """A-03 with no cell map: FX cells and conversions are found by generic_fx."""
    curve, tol = a03_thresholds()
    fx = find_fx_cells(wb)
    conv = find_conversions(openpyxl.load_workbook(src), fx)
    doc_bad = [f"{s}!{c} = {fmt(v)} vs workbook FY{y} {curve[y]}"
               for (s, c), (v, y) in fx.items() if y in curve and abs(v - curve[y]) > tol]
    conv_bad = []
    for (s, u), others, f in conv:
        val, den = wb[s][u].value, 1.0
        for o in others:
            ov = wb[o[0]][o[1]].value
            den = den * ov if isinstance(ov, (int, float)) else 0
        rate = fx[f][0]
        if not isinstance(val, (int, float)) or not den or abs(val / den - rate) > tol:
            imp = f"{val / den:.4f}" if isinstance(val, (int, float)) and den else "missing"
            conv_bad.append(f"{s}!{u} implies {imp} vs documented {fmt(rate)}")
    lines = [
        f"Documented FX rates (found by label, {len(fx)} cells): {len(fx) - len(doc_bad)} of {len(fx)} within +-{tol:g} "
        f"of the central workbook curve: {'PASS' if not doc_bad else 'FAIL'}" + (f" (e.g. {doc_bad[0]})" if doc_bad else ""),
        f"Applied conversions (found by formula, {len(conv)} cells): {len(conv) - len(conv_bad)} of {len(conv)} USD figures equal "
        f"NZD x the documented rate within +-{tol:g}: {'PASS' if not conv_bad else 'FAIL'}"
        + (f" (e.g. {conv_bad[0]}; {conv_bad[-1]})" if conv_bad else ""),
    ]
    return not doc_bad and not conv_bad, lines


HEADER = ("PROGRAMMATIC CHECK REPORT. These results were computed by recalculating the workbook in "
          "LibreOffice and testing the numeric criteria of this check in code.")


def main() -> None:
    out, gen = {}, {}
    cache = {}
    for (model, view), src in CONDITIONS.items():
        if src not in cache:
            cache[src] = openpyxl.load_workbook(recalc(src, f"{model}__{view}"), data_only=True)
        wb = cache[src]
        m = MAPS[model]
        res = {}
        for chk, fn in (("W1-T2-C-02", check_c02), ("W1-T2-A-03", check_a03)):
            ok, lines = fn(wb, m)
            res[chk] = {"passed": ok,
                        "evidence": "\n".join([HEADER] + [f"- {l}" for l in lines] +
                                              [f"Overall numeric result: {'PASS' if ok else 'FAIL'}"])}
        out[f"{model}__{view}"] = res
        ok_g, lines_g = check_a03_generic(wb, src)
        gen[f"{model}__{view}"] = {
            "W1-T2-C-02": res["W1-T2-C-02"],
            "W1-T2-A-03": {"passed": ok_g, "evidence": "\n".join([HEADER] + [f"- {l}" for l in lines_g] +
                                                                [f"Overall numeric result: {'PASS' if ok_g else 'FAIL'}"])}}
        print(f"{model:15s} {view:20s} C-02 {'PASS' if res['W1-T2-C-02']['passed'] else 'FAIL'}   "
              f"A-03 {'PASS' if res['W1-T2-A-03']['passed'] else 'FAIL'}   "
              f"A-03 generic {'PASS' if gen[f'{model}__{view}']['W1-T2-A-03']['passed'] else 'FAIL'}")
    (ROOT / "results" / "hybrid_checks.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    (ROOT / "results" / "hybrid_checks_generic.json").write_text(json.dumps(gen, indent=1), encoding="utf-8")

    # agreement with the independent ground-truth files
    truth = {}
    for f in ("code_check.json", "code_check_glm.json", "code_check_swap.json", "code_check_hybrid.json",
              "code_check_round3.json", "code_check_round4.json"):
        p = ROOT / "results" / f
        if p.exists():
            for k, v in json.loads(p.read_text(encoding="utf-8")).items():
                truth.setdefault(k, {}).update(v)
    # Compare with the numeric truth. "<check>_correct" (set by construction) wins where present,
    # except for the qualitative conditions, whose "_correct" is not a numeric verdict.
    for name, results in (("mapped", out), ("generic", gen)):
        bad = 0
        for key, res in results.items():
            view = key.split("__", 1)[1]
            t = truth.get("original" if view in ("recalc", "e5_raw_ctrl") else view, {})
            for chk, short in (("W1-T2-C-02", "C-02"), ("W1-T2-A-03", "A-03")):
                exp = t.get(f"{short}_numeric_pass")
                if short == "A-03" and "A-03_correct" in t:
                    exp = t["A-03_correct"]
                if exp is not None and exp != res[chk]["passed"]:
                    bad += 1
                    print(f"[{name}] DISAGREES with truth:", key, chk, "truth", exp)
        print(f"[{name}] disagreements with ground truth:", bad)


if __name__ == "__main__":
    main()
