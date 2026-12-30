# Round 4, Gemini 3.1 Pro, 50 calls (~Rs 245). In priority order: if credit runs out,
# only the last blocks are lost. Set your Gemini key first:
#   $env:JUDGE_API_KEY="..."
# Then from the repo folder:  powershell -ExecutionPolicy Bypass -File scripts\hybrid_runs\run_r4_gemini.ps1
# Resumable: finished calls are skipped if you run it again.
$ErrorActionPreference = "Stop"
$env:JUDGE_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
$env:JUDGE_MODEL = "gemini-3.1-pro-preview"
$env:JUDGE_TEMPERATURE = "none"; $env:JUDGE_REASONING_EFFORT = "high"; $env:JUDGE_JSON_MODE = "0"
$env:REPEATS = "5"; $env:RUNS_FILE = "hybrid_gemini_r4.jsonl"; $env:EXTRA_INSTRUCTION = ""

function Run($variant, $model, $check, $views, $checksFile, $evidence, $extra) {
    $env:VARIANT = $variant; $env:MODELS = $model; $env:CHECKS = $check; $env:VIEWS = $views
    $env:CHECKS_FILE = $checksFile; $env:EVIDENCE_FILE = $evidence; $env:EXTRA_INSTRUCTION_FILE = $extra
    python scripts/run_judge.py
    if ($LASTEXITCODE -ne 0) { throw "run_judge failed" }
}
$full = "data/checks.jsonl"
$evMapped = "results/hybrid_checks.json"; $evGeneric = "results/hybrid_checks_generic.json"
$evFalse = "results/hybrid_checks_false.json"; $verifyFx = "data/prompts/verify_fx_instruction.txt"
$a03 = "W1-T2-A-03"; $c02 = "W1-T2-C-02"

# 1. Coverage test on a second judge family: mapped report (says PASS) vs generic report
Run "hybrid_evidence" "claude-fable-5" $a03 "e6_partial" $full $evMapped ""
Run "hybrid_evidence_generic" "claude-fable-5" $a03 "e6_partial,e6_usd" $full $evGeneric ""
# 2. FX-specific prompt on arm 2, with the correct workbook as the false-alarm control
Run "verify_fx" "claude-fable-5" $a03 "recalc,e6_usd,e6_partial" $full "" $verifyFx
# 3. Deliberately wrong code reports
Run "hybrid_evidence_false" "claude-fable-5" $a03 "recalc,e6_usd" $full $evFalse ""
# 4. Subtle qualitative error, recalculated view
Run "base" "claude-fable-5" $c02 "fable_gapbasis_present" $full "" ""
Run "base" "glm-5-2" $c02 "glm_gapbasis_present" $full "" ""
Write-Host "Round 4 Gemini runs done"
