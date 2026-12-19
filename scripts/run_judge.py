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

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "results" / os.environ.get("RUNS_FILE", "judge_runs.jsonl")

FORMAT_NOTE = (
    '\n\nReturn only JSON in this form: '
    '{"passed": true or false, "reasoning": "<concise reasoning>"}'
)

client = OpenAI(api_key=os.environ["DEEPSEEK_API_KEY"], base_url=BASE_URL)


def load_checks() -> list[dict]:
    rows = [json.loads(line) for line in open(DATA / "checks.jsonl", encoding="utf-8")]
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
        if r.get("passed") is not None:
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
    done = done_keys()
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
                    t0 = time.time()
                    rec = {"model": model, "check_id": chk["check_id"], "view": view,
                           "rep": rep, "judge": MODEL, "variant": VARIANT}
                    for attempt in range(6):
                        try:
                            resp = client.chat.completions.create(
                                model=MODEL,
                                messages=[{"role": "system", "content": system},
                                          {"role": "user", "content": user}],
                                temperature=0.0,
                                response_format={"type": "json_object"},
                            )
                            out = json.loads(resp.choices[0].message.content)
                            rec["passed"] = bool(out["passed"])
                            rec["reasoning"] = out.get("reasoning", "")
                            rec.pop("error", None)
                            break
                        except Exception as e:
                            msg = str(e)
                            rec["passed"] = None
                            rec["error"] = msg[:300]
                            if "402" in msg or "Insufficient Balance" in msg:
                                print("Out of DeepSeek balance. Top up and rerun; finished calls are kept.")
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


if __name__ == "__main__":
    main()
