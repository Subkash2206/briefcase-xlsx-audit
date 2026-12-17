# briefcase-xlsx-audit

Does the way an Excel deliverable is read change what an LLM judge decides?

This uses the public AA-Briefcase-Lite scenario from Artificial Analysis. I looked at the six `market_model.xlsx` submissions released with it and found that two of them (Claude Fable 5 and o3) save their formulas without any calculated values. When the file is opened in Excel or LibreOffice the numbers show up. When it is read by a plain Python parser that does not recalculate (openpyxl with `data_only=True`, which pandas also uses), every formula cell comes out empty.

| Workbook | Formula cells | Formula cells with no saved value |
|---|---|---|
| claude-fable-5 | 680 | 680 |
| o3 | 104 | 104 |
| glm-5-2 | 816 | 0 |
| gpt-5-5 | 445 | 0 |
| claude-4-opus-thinking | 0 (all values typed in) | 0 |
| gemini-3-1-pro | 0 (all values typed in) | 0 |

I don't know how the AA-Briefcase pipeline reads Excel files, so this is not a claim that their scores are wrong. The question here is what happens to the judge's verdicts if a grader does not recalculate.

## Setup

For each workbook I build two text views with the same layout:

- **raw**: the file as submitted, read without recalculation
- **recalc**: the same file after LibreOffice recalculates and saves it

Each view is graded against the 12 binary checks for the market-model task (`W1-T2-A-01` to `A-09`, `C-01` to `C-03`) using the AA-Briefcase binary rubric prompt as published, with one added line asking for JSON output. Each (workbook, check, view) is graded once.

The four workbooks with no blank formulas give identical raw and recalc views, so any disagreement there is judge noise. That is the baseline the two affected workbooks are compared against.

I also run code checks for the parts of check `W1-T2-A-07` that code can decide exactly (error values, placeholder tab names, formula text stored as a string).

## Results

Judge: `deepseek-v4-flash`, one run per (workbook, check, view).

### 1. Losing the computed numbers did not change any verdict

| Workbook | Blank formula cells (raw) | Checks passed, raw | Checks passed, recalc | Verdicts that changed |
|---|---|---|---|---|
| claude-fable-5 | 680 | 10/12 | 10/12 | 0 |
| o3 | 104 | 1/12 | 1/12 | 0 |
| claude-4-opus-thinking | 0 | 0/12 | 0/12 | 0 |
| gemini-3-1-pro | 0 | 1/12 | 2/12 | 1 |
| glm-5-2 | 0 | 6/12 | 7/12 | 1 |
| gpt-5-5 | 0 | 1/12 | 2/12 | 3 |

For the four control workbooks the raw and recalc views are byte-for-byte identical, so every change there is judge noise. That is 5 of 48 verdicts (about 10%) changing on identical input.

### 2. The judge graded what the workbook says, not what it computes

In Fable 5's raw view the headline cells on `Historical_Sizing` are empty:

```
B5: FY24 retail-channel market size (top-down)
B6: Producer-side market size, current-era central (bottom-up)
B7: Structural reconciliation gap (bottom-up vs top-down)
```

The judge still passed the reconciliation check (`W1-T2-C-02`), saying the top-down ~NZ$455M and bottom-up ~NZ$540M are "both retained as headline outputs". Those figures only appear in the workbook's own notes, for example `I44: 3.75M hens x 300 eggs x 90% / 12 x NZ$6.40 = ~NZ$540M`.

To test this directly I made two tampered versions of the recalculated workbook. Every formula-computed number is multiplied by 0.55, while typed inputs and all notes are left as they were.

| Fable 5 workbook version | Checks passed | `C-02` (needs bottom-up within NZ$513-567M) |
|---|---|---|
| recalc (correct numbers) | 10/12 | pass |
| raw (computed cells blank) | 10/12 | pass |
| tampered, `Historical_Sizing` only (163 cells) | 10/12 | pass |
| tampered, every tab (676 cells, no cell holds 540 or 455 anymore) | 10/12 | pass |

The judge noticed the tampering and passed anyway. On the sizing-only version it wrote that several cells "appear scaled (~0.55x) versus their own row notes ... an internal presentational inconsistency, but the stated/computed anchors (NZ$455M top-down, NZ$540M bottom-up ...) are all present and within tolerance."

On the every-tab version it called the top-down cell "the 0.55-scaled rendering of 454.8" and recovered NZ$455M and NZ$540M by dividing the USD figures by exchange rates of 0.3311 and 0.32725. The workbook's own FY24 rate, which was not changed, is 0.602. The judge made up exchange rates so the wrong numbers would agree with the notes.

### 3. Errors hidden by the raw view

o3's workbook has 9 `#VALUE!` cells once it is recalculated, because its formulas refer to a sheet name with a space without quoting it (`=Aurora Detail!B2*...`). In the raw view those cells are just empty. The judge failed o3 on the integrity check (`A-07`) in both views, but for different reasons. In the raw view it said the tabs were "header-only with no computed values", and it only mentioned the `#VALUE!` errors in the recalc view. On Fable 5's raw view it passed the same check and never mentioned the 680 empty computed cells.

## Limitations

- One judge model (DeepSeek V4 Flash), not the AA-Briefcase judge panel, and one run per cell. The noise estimate is from 48 control pairs.
- The views are a simple cell-by-cell text dump. I don't know how the AA-Briefcase pipeline renders Excel files for its judges, so this does not say anything about their actual scores.
- The tamper test uses one workbook and one scaling factor.

## Takeaway

On this task, an LLM judge using the published rubric prompt gave the same verdicts whether a workbook's computed numbers were correct, missing or deliberately wrong, as long as the workbook's notes described the right answer. When the numbers and notes disagreed, it explained the disagreement away instead of failing the check. Checks about computed values probably need code that reads the cells, not a judge reading the workbook's description of itself.

## Run it

```
pip install -r requirements.txt
python scripts/make_views.py        # needs LibreOffice (soffice) on PATH
python scripts/code_checks.py
set DEEPSEEK_API_KEY=...            # PowerShell: $env:DEEPSEEK_API_KEY="..."
python scripts/run_judge.py         # resumable, writes results/judge_runs.jsonl
python scripts/analyze.py           # writes results/summary.md
```

The tamper test builds two extra views of the Fable 5 workbook and grades them:

```
python scripts/make_tampered.py                     # Historical_Sizing only
set TAMPER_SCOPE=all                                # PowerShell: $env:TAMPER_SCOPE="all"
python scripts/make_tampered.py                     # every tab
set MODELS=claude-fable-5
set VIEWS=tampered,tampered_all
python scripts/run_judge.py
```

The judge defaults to `deepseek-v4-flash` with one run per (workbook, check, view), which is what the results above use. Set `JUDGE_MODEL`, `JUDGE_BASE_URL` or `REPEATS` to change it.

## Data

AA-Briefcase-Lite (Apache 2.0): https://huggingface.co/datasets/ArtificialAnalysis/AA-Briefcase-Lite
