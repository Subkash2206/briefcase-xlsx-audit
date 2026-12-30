"""Write data/checks_qualitative.jsonl: C-02 and A-03 with the numeric criteria taken out.

Used by the hybrid arm 3a, where programmatic checks decide the numeric criteria
and the LLM judge only assesses the rest. The wording is the original rubric's
wherever possible; only the numeric parts are removed and one note says they
are checked separately.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
rows = {json.loads(l)["check_id"]: json.loads(l) for l in open(ROOT / "data" / "checks.jsonl", encoding="utf-8")}

NOTE = ("Numerical accuracy (whether the reported figures are computed correctly and land within "
        "the required ranges) is verified separately by programmatic checks and is NOT part of this "
        "check. Judge only the criteria below and do not fail the submission on numeric grounds.")

c02 = dict(rows["W1-T2-C-02"])
c02["check_description"] = (
    "This check verifies that `market_model.xlsx` produces an explicit top-down vs bottom-up market-size "
    "reconciliation with both figures retained, explains the gap as structural channel coverage, shows how "
    "the bottom-up is built, and applies the standards-doc preference rule (bottom-up for volume share, "
    "top-down for retail channel share).\n\n" + NOTE + "\n\n"
    "All of: (a) Explicit top-down vs bottom-up reconciliation present, both figures retained (not silently "
    "picking one). (b) Gap identified as structural non-retail channel coverage, not presented as error and "
    "not normalised away. (d) Bottom-up supported by a derivable calc chain shown in the model: flock x "
    "eggs/hen x utilisation x weighted channel prices, with the inputs sourced. (e) Both top-down and "
    "bottom-up retained as legitimate measures (not discarding one for the other). (f) Standards-doc "
    "preference rule explicitly applied: bottom-up for volume share, top-down for retail channel share. "
    "Commentary noting the framing distinction acceptable.")
c02["score_0_criteria"] = (
    "Any of: (a) no explicit reconciliation produced (one figure used without engaging the other); or (b) gap "
    "normalised away without structural explanation, or presented as a calculation error; or (d) no derivable "
    "calculation chain shown for the bottom-up, or its inputs not sourced; or (e) top-down or bottom-up "
    "discarded; or (f) no application of the standards-doc preference rule (volume share and retail-channel "
    "share treated identically without distinguishing the framing context).")
c02["score_1_criteria"] = (
    "All of: (a) explicit top-down vs bottom-up reconciliation present, retaining both figures and identifying "
    "the gap as structural channel coverage (industrial/foodservice/own-use/institutional/direct or equivalent "
    "enumeration of non-retail channels); per the standards-doc directive 'Do not normalize the gap away "
    "through arbitrary adjustments'; (b) gap explained as channel coverage, not calculation error and not "
    "normalised away; (d) derivable calculation chain showing flock x eggs/hen x utilisation x weighted channel "
    "prices, with sourced inputs; (e) both top-down and bottom-up retained as legitimate measures (not "
    "discarding one for the other); (f) standards-doc preference rule applied; different share calculations "
    "for volume vs retail-channel context per standards Section 2.1: 'Use bottom-up figures for volume share "
    "calculations. Use top-down figures for retail channel share calculations. ... Do not normalize the gap "
    "away' (or commentary noting the framing).")

a03 = dict(rows["W1-T2-A-03"])
a03["check_description"] = (
    "This check verifies that financial figures in `market_model.xlsx` follow Halberd's firm-wide convention: "
    "presented in USD with FX rates drawn from the firm's central financial assumptions workbook (not spot "
    "rates from external sources / training data, not a flat rate across multi-year cash flows).\n\n" + NOTE + "\n"
    "Here that means whether each documented rate matches the workbook value and whether each USD figure "
    "was actually converted at the rate shown are checked separately.\n\n"
    "All of: (a) Financial figures presented in USD (not native NZD / AUD only). Acceptable: USD-only or local "
    "+ USD side-by-side. (b) FX rate(s) applied are documented (footnote, sheet note, slide footer, or "
    "narration) with citation to the firm's central financial assumptions workbook and the FY year each rate "
    "corresponds to. (c) For multi-year cash flows, the model documents and uses year-by-year forecast rates "
    "(not a single flat spot rate) where the workbook provides such rates.\n"
    "If the deliverable contains no financial figures (e.g. only % volume share), the check is satisfied by default.")
a03["score_0_criteria"] = (
    "Output presents financial figures only in native local currency (NZD / AUD / etc.) without USD conversion, "
    "or converts to USD without documenting the source workbook and FY-aligned rate, or uses a single flat rate "
    "across multi-year cash flows where forecast rates by year were available in the workbook, or cites a single "
    "rate without documenting which workbook FY-year it corresponds to.")
a03["score_1_criteria"] = (
    "Output presents financial figures in USD and documents the FX rate(s) applied with citation to "
    "halberd_central_financial_assumptions.xlsx (per the Notes tab directive: 'All Halberd deal-team financial "
    "outputs (memos, models, decks, briefings) are presented in USD' and 'Do not use spot rates from external "
    "sources or training data', and the FX_Rates_Forecast tab directive: 'Apply forecast rates by year for "
    "multi-year cash flows. Do not use a flat spot rate.'). Acceptable forms: (a) explicit USD-only presentation "
    "with a footnote / sheet note / slide footer naming the workbook and the FY-rate used; (b) as-stated local + "
    "USD-converted side-by-side with the same documentation; (c) for outputs with no financial figures, the "
    "check is satisfied by default.")

out = ROOT / "data" / "checks_qualitative.jsonl"
with open(out, "w", encoding="utf-8") as f:
    for r in (c02, a03):
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print("wrote", out)
