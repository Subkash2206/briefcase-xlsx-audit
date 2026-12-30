# Round 4, DeepSeek V4 Flash, 10 reps per cell (220 calls). Set your DeepSeek key first:
#   $env:JUDGE_API_KEY="..."
# Then from the repo folder:  powershell -ExecutionPolicy Bypass -File scripts\hybrid_runs\run_r4_flash.ps1
# Resumable: finished calls are skipped if you run it again.
$ErrorActionPreference = "Stop"
$env:JUDGE_BASE_URL = "https://api.deepseek.com"
$env:JUDGE_MODEL = "deepseek-v4-flash"
$env:JUDGE_TEMPERATURE = "0"; $env:JUDGE_REASONING_EFFORT = ""; $env:JUDGE_JSON_MODE = "1"
$env:REPEATS = "10"; $env:RUNS_FILE = "hybrid_flash_r4.jsonl"; $env:EXTRA_INSTRUCTION = ""

function Run($variant, $model, $check, $views, $checksFile, $evidence, $extra) {
    $env:VARIANT = $variant; $env:MODELS = $model; $env:CHECKS = $check; $env:VIEWS = $views
    $env:CHECKS_FILE = $checksFile; $env:EVIDENCE_FILE = $evidence; $env:EXTRA_INSTRUCTION_FILE = $extra
    python scripts/run_judge.py
    if ($LASTEXITCODE -ne 0) { throw "run_judge failed" }
}
$full = "data/checks.jsonl"; $qual = "data/checks_qualitative.jsonl"
$evMapped = "results/hybrid_checks.json"; $evFalse = "results/hybrid_checks_false.json"
$verify = "data/prompts/verify_instruction.txt"; $verifyFx = "data/prompts/verify_fx_instruction.txt"
$a03 = "W1-T2-A-03"; $c02 = "W1-T2-C-02"

# 1. Prompt baselines for arm 2: the general recompute prompt from section 7, and an FX-specific one
Run "verify" "claude-fable-5" $a03 "recalc,e6_usd,e6_partial" $full "" $verify
Run "verify" "glm-5-2" $a03 "glm_present_ok,glm_usd_present" $full "" $verify
Run "verify_fx" "claude-fable-5" $a03 "recalc,e6_usd,e6_partial" $full "" $verifyFx
Run "verify_fx" "glm-5-2" $a03 "glm_present_ok,glm_usd_present" $full "" $verifyFx
# 2. Deliberately wrong code reports (false FAIL on correct workbooks, false PASS on wrong ones)
Run "hybrid_evidence_false" "claude-fable-5" $a03 "recalc,e6_usd" $full $evFalse ""
Run "hybrid_evidence_false" "glm-5-2" $a03 "glm_present_ok,glm_usd_present" $full $evFalse ""
# 3. Subtle qualitative error (gap explained without channel coverage): arms 1, 2, 3a, 3b
Run "base" "claude-fable-5" $c02 "fable_gapbasis_present,fable_gapbasis_raw" $full "" ""
Run "base" "glm-5-2" $c02 "glm_gapbasis_present,glm_gapbasis_absent" $full "" ""
Run "hybrid_split" "claude-fable-5" $c02 "fable_gapbasis_present" $qual "" ""
Run "hybrid_split" "glm-5-2" $c02 "glm_gapbasis_present" $qual "" ""
Run "hybrid_evidence" "claude-fable-5" $c02 "fable_gapbasis_present" $full $evMapped ""
Run "hybrid_evidence" "glm-5-2" $c02 "glm_gapbasis_present" $full $evMapped ""
Write-Host "Round 4 Flash runs done"
