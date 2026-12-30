# Round 3, Gemini 3.1 Pro, about 50 calls (~Rs 225). In priority order: if credit runs out,
# only the last block is lost. Set your Gemini key first:
#   $env:JUDGE_API_KEY="..."
# Then from the repo folder:  powershell -ExecutionPolicy Bypass -File scripts\hybrid_runs\run_r3_gemini.ps1
# Resumable: finished calls are skipped if you run it again.
$ErrorActionPreference = "Stop"
$env:JUDGE_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
$env:JUDGE_MODEL = "gemini-3.1-pro-preview"
$env:JUDGE_REASONING_EFFORT = "high"; $env:JUDGE_JSON_MODE = "0"
$env:REPEATS = "5"; $env:RUNS_FILE = "hybrid_gemini_r3.jsonl"

function Run($variant, $model, $check, $views, $checksFile, $evidence, $temp) {
    $env:VARIANT = $variant; $env:MODELS = $model; $env:CHECKS = $check; $env:VIEWS = $views
    $env:CHECKS_FILE = $checksFile; $env:EVIDENCE_FILE = $evidence; $env:JUDGE_TEMPERATURE = $temp
    python scripts/run_judge.py
    if ($LASTEXITCODE -ne 0) { throw "run_judge failed" }
}
$full = "data/checks.jsonl"; $qual = "data/checks_qualitative.jsonl"; $ev = "results/hybrid_checks.json"

# 1. Gap-as-error (substantive qualitative error), recalculated view, without and with the code report
Run "base" "claude-fable-5" "W1-T2-C-02" "fable_gaperr_present" $full "" "none"
Run "base" "glm-5-2" "W1-T2-C-02" "glm_gaperr_present" $full "" "none"
Run "hybrid_evidence" "claude-fable-5" "W1-T2-C-02" "fable_gaperr_present" $full $ev "none"
Run "hybrid_evidence" "glm-5-2" "W1-T2-C-02" "glm_gaperr_present" $full $ev "none"
# 2. Does removing the notes beside Fable's USD rows change Gemini's E6 verdict?
Run "base" "claude-fable-5" "W1-T2-A-03" "e6_nonotes" $full "" "none"
# 3. Same conversion errors at temperature 0 (settings check)
Run "base_t0" "claude-fable-5" "W1-T2-A-03" "e6_usd" $full "" "0"
Run "base_t0" "glm-5-2" "W1-T2-A-03" "glm_usd_present" $full "" "0"
# 4. Coverage condition, recalculated view
Run "base" "claude-fable-5" "W1-T2-A-03" "e6_partial" $full "" "none"
# 5. Gap-as-error in the split arm (lowest priority)
Run "hybrid_split" "claude-fable-5" "W1-T2-C-02" "fable_gaperr_present" $qual "" "none"
Run "hybrid_split" "glm-5-2" "W1-T2-C-02" "glm_gaperr_present" $qual "" "none"
Write-Host "Round 3 Gemini runs done"
