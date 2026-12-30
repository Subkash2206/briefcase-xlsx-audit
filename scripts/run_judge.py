"""Grade every workbook view against the binary market-model checks.

Uses the AA-Briefcase binary rubric prompts verbatim (data/prompts/
judge_system.txt and judge_user.txt). The only addition is a one-line
output-format instruction so the verdict comes back as JSON.

Each (model, check, view) is graded REPEATS times so judge noise can be
measured. Results are appended to results/judge_runs.jsonl, and finished
calls are skipped on restart.

Usage (Windows PowerShell):
    $env:DEEPSEEK_API_KEY="sk-..."
    python scripts/run_judge.py
"""
import json
import os
import time
from pathlib import Path

from openai import OpenAI

MODEL = os.environ.get("JUDGE_MODEL", "deepseek-v4-pro")
BASE_URL = os.environ.get("JUDGE_BASE_URL", "https://api.deepseek.com")
REPEATS = int(os.environ.get("REPEATS", "3"))
VIEWS = tuple(os.environ.get("VIEWS", "raw,recalc").split(","))
ONLY_MODELS = [m for m in os.environ.get("MODELS", "").split(",") if m]
ONLY_CHECKS = [c for c in os.environ.get("CHECKS", "").split(",") if c]
# Optional prompt variant: an extra paragraph appended to the system prompt.
EXTRA_INSTRUCTION = os.environ.get("EXTRA_INSTRUCTION", "")
if os.environ.get("EXTRA_INSTRUCTION_FILE"):
    EXTRA_INSTRUCTION = Path(os.environ["EXTRA_INSTRUCTION_FILE"]).read_text(encoding="utf-8").strip()
VARIANT = os.environ.get("VARIANT", "base")
# DRY_RUN=1 builds every prompt (views, rubric, evidence, extra instruction) and counts the
# calls it would make, without calling the API or writing results.
DRY_RUN = os.environ.get("DRY_RUN", "") == "1"
# Hybrid evaluation. CHECKS_FILE swaps in another rubric file (e.g. the qualitative-only
# one used in arm 3a). EVIDENCE_FILE appends the programmatic check report for each
# (workbook, view, check) from results/hybrid_checks.json to the submission (arm 3b).
CHECKS_FILE = os.environ.get("CHECKS_FILE", "data/checks.jsonl")
EVIDENCE_FILE = os.environ.get("EVIDENCE_FILE", "")

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "results" / os.environ.get("RUNS_FILE", "judge_runs.jsonl")

FORMAT_NOTE = (
    '\n\nReturn only JSON in this form: '
    '{"passed": true or false, "reasoning": "<concise reasoning>"}'
)

# Any OpenAI-compatible endpoint works (DeepSeek, OpenRouter). JUDGE_API_KEY wins
# over DEEPSEEK_API_KEY so old commands keep working.
API_KEY = os.environ.get("JUDGE_API_KEY") or os.environ.get("DEEPSEEK_API_KEY") or ("dry-run" if DRY_RUN else None)
if API_KEY is None:
    raise SystemExit("Set JUDGE_API_KEY first")
# "0" by default as before; set JUDGE_TEMPERATURE=none to leave it out, for
# models that only accept their default temperature.
TEMPERATURE = os.environ.get("JUDGE_TEMPERATURE", "0")
# Optional reasoning effort (low/medium/high). Sent as OpenRouter expects it when the
# base URL is OpenRouter, otherwise as a top-level reasoning_effort (Gemini, OpenAI).
REASONING_EFFORT = os.environ.get("JUDGE_REASONING_EFFORT", "")
# Set JUDGE_JSON_MODE=0 for models that reject response_format.
JSON_MODE = os.environ.get("JUDGE_JSON_MODE", "1") != "0"

client = OpenAI(api_key=API_KEY, base_url=BASE_URL)


def parse_verdict(text: str) -> dict:
    """Read the JSON verdict, tolerating code fences or text after the object."""
    text = (text or "").strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text[text.find("{"):]
    start = text.find("{")
    obj, _ = json.JSONDecoder().raw_decode(text[start:])
    return obj


def load_checks() -> list[dict]:
    rows = [json.loads(line) for line in open(ROOT / CHECKS_FILE, encoding="utf-8")]
    rows = [r for r in rows if r["task_id"] == "w1_t2" and r["scoring_type"] == "binary"]
    if ONLY_CHECKS:
        rows = [r for r in rows if r["check_id"] in ONLY_CHECKS]
    return rows


def done_keys() -> set:
    if not OUT.exists():
        return set()
    keys = set()
    for line in open(OUT, encoding="utf-8"):
        r = json.loads(line)
        if r.get("passed") is not None and r.get("judge", MODEL) == MODEL \
                and r.get("variant", "base") == VARIANT:
            keys.add((r["model"], r["check_id"], r["view"], r["rep"]))
    return keys


def main() -> None:
    system = (DATA / "prompts" / "judge_system.txt").read_text(encoding="utf-8")
    if EXTRA_INSTRUCTION:
        system += "\n\n" + EXTRA_INSTRUCTION
    system += FORMAT_NOTE
    user_tmpl = (DATA / "prompts" / "judge_user.txt").read_text(encoding="utf-8")
    task_md = (DATA / "tasks" / "w1_t2.md").read_text(encoding="utf-8")
    checks = load_checks()
    models = sorted(p.name for p in (DATA / "submissions").iterdir() if p.is_dir())
    if ONLY_MODELS:
        models = [m for m in models if m in ONLY_MODELS]
    evidence = json.loads((ROOT / EVIDENCE_FILE).read_text(encoding="utf-8")) if EVIDENCE_FILE else None
    done = done_keys()
    dry = []
    total = len(models) * len(checks) * len(VIEWS) * REPEATS
    print(f"{len(models)} models x {len(checks)} checks x {len(VIEWS)} views x {REPEATS} reps = {total} calls")

    for rep in range(REPEATS):
        for model in models:
            for view in VIEWS:
                content = (ROOT / "views" / f"{model}__{view}.txt").read_text(encoding="utf-8")
                for chk in checks:
                    key = (model, chk["check_id"], view, rep)
                    if key in done:
                        continue
                    user = user_tmpl.format(
                        task_markdown=task_md,
                        check_description=chk["check_description"],
                        score_1_criteria=chk["score_1_criteria"],
                        score_0_criteria=chk["score_0_criteria"],
                    ).replace("<<<SUBMISSION CONTENT MESSAGES>>>",
                              "File: market_model.xlsx\n\n" + content)
                    if evidence:
                        # Outside the submission block, so it reads as grader-side evidence
                        # and not as something the submitter wrote.
                        user += ("\n\n<programmatic_checks>\n"
                                 + evidence[f"{model}__{view}"][chk["check_id"]]["evidence"]
                                 + "\n</programmatic_checks>")
                    if DRY_RUN:
                        dry.append((model, view, chk["check_id"], len(system), len(user)))
                        continue
                    t0 = time.time()
                    rec = {"model": model, "check_id": chk["check_id"], "view": view,
                           "rep": rep, "judge": MODEL, "variant": VARIANT,
                           "temperature": TEMPERATURE, "reasoning_effort": REASONING_EFFORT or None}
                    for attempt in range(6):
                        try:
                            kwargs = dict(
                                model=MODEL,
                                messages=[{"role": "system", "content": system},
                                          {"role": "user", "content": user}],
                            )
                            if TEMPERATURE.lower() != "none":
                                kwargs["temperature"] = float(TEMPERATURE)
                            if JSON_MODE:
                                kwargs["response_format"] = {"type": "json_object"}
                            if REASONING_EFFORT:
                                if "openrouter" in BASE_URL:
                                    kwargs["extra_body"] = {"reasoning": {"effort": REASONING_EFFORT}}
                                else:
                                    # Gemini's OpenAI-compatible endpoint (and OpenAI itself)
                                    # take reasoning_effort as a top-level field.
                                    kwargs["extra_body"] = {"reasoning_effort": REASONING_EFFORT}
                            resp = client.chat.completions.create(**kwargs)
                            out = parse_verdict(resp.choices[0].message.content)
                            rec["passed"] = bool(out["passed"])
                            rec["reasoning"] = out.get("reasoning", "")
                            rec.pop("error", None)
                            break
                        except Exception as e:
                            msg = str(e)
                            rec["passed"] = None
                            rec["error"] = msg[:300]
                            if "402" in msg or "Insufficient Balance" in msg:
                                print("Out of API credit. Top up and rerun; finished calls are kept.")
                                raise SystemExit(1)
                            if "429" in msg or "rate" in msg.lower() or "503" in msg or "500" in msg:
                                wait = 10 * (attempt + 1)
                                print(f"   rate limited or server busy, waiting {wait}s", flush=True)
                                time.sleep(wait)
                                continue
                            break  # other errors: log and move on, retried on next run
                    rec["seconds"] = round(time.time() - t0, 1)
                    with open(OUT, "a", encoding="utf-8") as f:
                        f.write(json.dumps(rec) + "\n")
                    print(f"rep{rep} {model:24s} {view:6s} {chk['check_id']}: "
                          f"{rec.get('passed')} ({rec['seconds']}s)", flush=True)
                    time.sleep(1)
    if DRY_RUN:
        print(f"DRY RUN {VARIANT}: {len(dry)} calls would be made; "
              f"extra instruction {'on' if EXTRA_INSTRUCTION else 'off'}; evidence {'on' if evidence else 'off'}")


if __name__ == "__main__":
    main()
