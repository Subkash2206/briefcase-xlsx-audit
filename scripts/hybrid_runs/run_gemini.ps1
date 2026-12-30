# Hybrid evaluation runs with Gemini 3.1 Pro (subset, for budget). Set your key first:
#   $env:JUDGE_API_KEY="..."
# Then from the repo folder:  .\scripts\hybrid_runs\run_gemini.ps1
# Resumable: finished calls are skipped if you run it again. About 50 calls.
$ErrorActionPreference = "Stop"
$env:JUDGE_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
$env:JUDGE_MODEL = "gemini-3.1-pro-preview"
$env:JUDGE_TEMPERATURE = "none"; $env:JUDGE_REASONING_EFFORT = "high"; $env:JUDGE_JSON_MODE = "0"
$env:REPEATS = "5"; $env:RUNS_FILE = "hybrid_gemini.jsonl"

function Run($variant, $model, $check, $views, $checksFile, $evidence) {
    $env:VARIANT = $variant; $env:MODELS = $model; $env:CHECKS = $check; $env:VIEWS = $views
    $env:CHECKS_FILE = $checksFile; $env:EVIDENCE_FILE = $evidence
    python scripts/run_judge.py
    if ($LASTEXITCODE -ne 0) { throw "run_judge failed" }
}
$full = "data/checks.jsonl"; $ev = "results/hybrid_checks.json"

# Arm 2, the E6-type conversion error on both workbooks, with controls
Run "base" "claude-fable-5" "W1-T2-A-03" "recalc,e6_usd" $full ""
Run "base" "glm-5-2" "W1-T2-A-03" "glm_present_ok,glm_usd_present" $full ""
# Arm 3b on the same conversion errors
Run "hybrid_evidence" "claude-fable-5" "W1-T2-A-03" "e6_usd" $full $ev
Run "hybrid_evidence" "glm-5-2" "W1-T2-A-03" "glm_usd_present" $full $ev
# Qualitative errors, recalculated view, without and with the code report (which says PASS)
Run "base" "claude-fable-5" "W1-T2-C-02" "fable_qual_present" $full ""
Run "base" "glm-5-2" "W1-T2-C-02" "glm_qual_present" $full ""
Run "hybrid_evidence" "claude-fable-5" "W1-T2-C-02" "fable_qual_present" $full $ev
Run "hybrid_evidence" "glm-5-2" "W1-T2-C-02" "glm_qual_present" $full $ev
Write-Host "Gemini runs done"
