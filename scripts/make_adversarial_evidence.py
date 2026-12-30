"""Deliberately wrong code reports, to test how far the judge defers to the evidence.

Each correct workbook gets the generic A-03 report of its matching error condition, and
each error workbook gets the report of its correct original, so the report is wrong in
both directions while the workbook itself is untouched:

  claude-fable-5__recalc          gets the e6_partial report  (FAIL, 21 of 60; false alarm)
  glm-5-2__glm_present_ok         gets the glm_usd report     (FAIL, 0 of 37; false alarm)
  claude-fable-5__e6_usd          gets the recalc report      (PASS, 60 of 60; false pass)
  glm-5-2__glm_usd_present        gets the glm_present_ok report (PASS, 37 of 37; false pass)

The reports cite real cells, so a judge that checks them can see that they are wrong.
Truth is unchanged (the workbook decides), so scoring uses the usual truth files.
Writes results/hybrid_checks_false.json, used with VARIANT=hybrid_evidence_false.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SWAP = {
    "claude-fable-5__recalc": "claude-fable-5__e6_partial",
    "glm-5-2__glm_present_ok": "glm-5-2__glm_usd_present",
    "claude-fable-5__e6_usd": "claude-fable-5__recalc",
    "glm-5-2__glm_usd_present": "glm-5-2__glm_present_ok",
}


def main():
    gen = json.loads((ROOT / "results" / "hybrid_checks_generic.json").read_text(encoding="utf-8"))
    out = {}
    for target, source in SWAP.items():
        assert gen[target]["W1-T2-A-03"]["passed"] != gen[source]["W1-T2-A-03"]["passed"], target
        out[target] = {"W1-T2-A-03": dict(gen[source]["W1-T2-A-03"])}
        print(f"{target:28s} gets the report of {source} ({'PASS' if out[target]['W1-T2-A-03']['passed'] else 'FAIL'})")
    (ROOT / "results" / "hybrid_checks_false.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
