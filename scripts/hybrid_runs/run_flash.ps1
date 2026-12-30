# Hybrid evaluation runs with DeepSeek V4 Flash. Set your key first:
#   $env:JUDGE_API_KEY="..."
# Then from the repo folder:  .\scripts\hybrid_runs\run_flash.ps1
# Resumable: finished calls are skipped if you run it again.
$ErrorActionPreference = "Stop"
$env:JUDGE_BASE_URL = "https://api.deepseek.com"
$env:JUDGE_MODEL = "deepseek-v4-flash"
$env:JUDGE_TEMPERATURE = "0"; $env:JUDGE_REASONING_EFFORT = ""; $env:JUDGE_JSON_MODE = "1"
$env:REPEATS = "5"; $env:RUNS_FILE = "hybrid_flash.jsonl"

function Run($variant, $model, $check, $views, $checksFile, $evidence) {
    $env:VARIANT = $variant; $env:MODELS = $model; $env:CHECKS = $check; $env:VIEWS = $views
    $env:CHECKS_FILE = $checksFile; $env:EVIDENCE_FILE = $evidence
    python scripts/run_judge.py
    if ($LASTEXITCODE -ne 0) { throw "run_judge failed" }
}
$full = "data/checks.jsonl"; $qual = "data/checks_qualitative.jsonl"; $ev = "results/hybrid_checks.json"
$fableC02 = "recalc,e2_price,e4_f094,e4_f0955,swap_flock_present,fable_qual_present"
$glmC02 = "glm_present_ok,glm_present_bad,swap_price_present,glm_qual_present"

# Arm 1, LLM only on the raw / absent view (new conditions only)
Run "base" "claude-fable-5" "W1-T2-C-02" "fable_qual_raw" $full ""
Run "base" "glm-5-2" "W1-T2-C-02" "glm_qual_absent" $full ""
Run "base" "claude-fable-5" "W1-T2-A-03" "e5_raw_ctrl" $full ""
Run "base" "glm-5-2" "W1-T2-A-03" "glm_absent_ok" $full ""
# Arm 2, LLM only after recalculation (new conditions only)
Run "base" "claude-fable-5" "W1-T2-C-02" "fable_qual_present" $full ""
Run "base" "glm-5-2" "W1-T2-C-02" "glm_qual_present" $full ""
Run "base" "glm-5-2" "W1-T2-A-03" "glm_present_ok,glm_usd_present" $full ""
# Arm 3a, code checks the numbers, LLM judges only the qualitative criteria
Run "hybrid_split" "claude-fable-5" "W1-T2-C-02" $fableC02 $qual ""
Run "hybrid_split" "glm-5-2" "W1-T2-C-02" $glmC02 $qual ""
Run "hybrid_split" "claude-fable-5" "W1-T2-A-03" "recalc,e6_usd" $qual ""
Run "hybrid_split" "glm-5-2" "W1-T2-A-03" "glm_present_ok,glm_usd_present" $qual ""
# Arm 3b, LLM sees the full rubric plus the code-check report and decides alone
Run "hybrid_evidence" "claude-fable-5" "W1-T2-C-02" $fableC02 $full $ev
Run "hybrid_evidence" "glm-5-2" "W1-T2-C-02" $glmC02 $full $ev
Run "hybrid_evidence" "claude-fable-5" "W1-T2-A-03" "recalc,e6_usd" $full $ev
Run "hybrid_evidence" "glm-5-2" "W1-T2-A-03" "glm_present_ok,glm_usd_present" $full $ev
Write-Host "Flash runs done"
