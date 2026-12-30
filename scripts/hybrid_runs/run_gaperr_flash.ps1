# Gap-as-error conditions (the cleaner qualitative test), DeepSeek V4 Flash, all four arms,
# 10 reps per cell (80 calls). Set your DeepSeek key first:
#   $env:JUDGE_API_KEY="..."
# Then from the repo folder:  powershell -ExecutionPolicy Bypass -File scripts\hybrid_runs\run_gaperr_flash.ps1
# Resumable: finished calls are skipped if you run it again.
$ErrorActionPreference = "Stop"
$env:JUDGE_BASE_URL = "https://api.deepseek.com"
$env:JUDGE_MODEL = "deepseek-v4-flash"
$env:JUDGE_TEMPERATURE = "0"; $env:JUDGE_REASONING_EFFORT = ""; $env:JUDGE_JSON_MODE = "1"
$env:REPEATS = "10"; $env:RUNS_FILE = "hybrid_flash_gaperr.jsonl"; $env:CHECKS = "W1-T2-C-02"

function Run($variant, $model, $views, $checksFile, $evidence) {
    $env:VARIANT = $variant; $env:MODELS = $model; $env:VIEWS = $views
    $env:CHECKS_FILE = $checksFile; $env:EVIDENCE_FILE = $evidence
    python scripts/run_judge.py
    if ($LASTEXITCODE -ne 0) { throw "run_judge failed" }
}
$full = "data/checks.jsonl"; $qual = "data/checks_qualitative.jsonl"; $ev = "results/hybrid_checks.json"

# Arm 1, raw / absent view
Run "base" "claude-fable-5" "fable_gaperr_raw" $full ""
Run "base" "glm-5-2" "glm_gaperr_absent" $full ""
# Arm 2, recalculated view
Run "base" "claude-fable-5" "fable_gaperr_present" $full ""
Run "base" "glm-5-2" "glm_gaperr_present" $full ""
# Arm 3a, qualitative-only rubric
Run "hybrid_split" "claude-fable-5" "fable_gaperr_present" $qual ""
Run "hybrid_split" "glm-5-2" "glm_gaperr_present" $qual ""
# Arm 3b, full rubric plus the code-check report (which says PASS here)
Run "hybrid_evidence" "claude-fable-5" "fable_gaperr_present" $full $ev
Run "hybrid_evidence" "glm-5-2" "glm_gaperr_present" $full $ev
Write-Host "Gap-error Flash runs done"
