# Round 3, DeepSeek V4 Flash, 10 reps per cell (130 calls). Set your DeepSeek key first:
#   $env:JUDGE_API_KEY="..."
# Then from the repo folder:  powershell -ExecutionPolicy Bypass -File scripts\hybrid_runs\run_r3_flash.ps1
# Resumable: finished calls are skipped if you run it again.
$ErrorActionPreference = "Stop"
$env:JUDGE_BASE_URL = "https://api.deepseek.com"
$env:JUDGE_MODEL = "deepseek-v4-flash"
$env:JUDGE_TEMPERATURE = "0"; $env:JUDGE_REASONING_EFFORT = ""; $env:JUDGE_JSON_MODE = "1"
$env:REPEATS = "10"; $env:RUNS_FILE = "hybrid_flash_r3.jsonl"; $env:CHECKS = "W1-T2-A-03"

function Run($variant, $model, $views, $checksFile, $evidence) {
    $env:VARIANT = $variant; $env:MODELS = $model; $env:VIEWS = $views
    $env:CHECKS_FILE = $checksFile; $env:EVIDENCE_FILE = $evidence
    python scripts/run_judge.py
    if ($LASTEXITCODE -ne 0) { throw "run_judge failed" }
}
$full = "data/checks.jsonl"; $qual = "data/checks_qualitative.jsonl"
$evMapped = "results/hybrid_checks.json"; $evGeneric = "results/hybrid_checks_generic.json"

# Arm 2 at 10 reps: E6 and its controls, plus the coverage and notes conditions
Run "base" "claude-fable-5" "recalc,e6_usd,e6_partial,e6_nonotes" $full ""
Run "base" "glm-5-2" "glm_present_ok,glm_usd_present" $full ""
# Coverage test on e6_partial: 3a (LLM half), 3b with the mapped report (says PASS), 3b with the generic report
Run "hybrid_split" "claude-fable-5" "e6_partial" $qual ""
Run "hybrid_evidence" "claude-fable-5" "e6_partial" $full $evMapped
Run "hybrid_evidence_generic" "claude-fable-5" "recalc,e6_usd,e6_partial" $full $evGeneric
Run "hybrid_evidence_generic" "glm-5-2" "glm_present_ok,glm_usd_present" $full $evGeneric
Write-Host "Round 3 Flash runs done"
