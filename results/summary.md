# Raw vs recalculated view: judge verdicts on the market-model checks

| Model | Blank formula cells | Pass rate raw | Pass rate recalc | Checks that flip (majority vote) | Raw-vs-recalc disagreement (all runs) |
|---|---|---|---|---|---|
| claude-4-opus-thinking (control) | 0 | 0/12 | 0/12 | 0 | 0% |
| claude-fable-5 (affected) | 680 | 10/12 | 10/12 | 0 | 0% |
| gemini-3-1-pro (control) | 0 | 1/12 | 2/12 | 1 | 8% |
| glm-5-2 (control) | 0 | 6/12 | 7/12 | 1 | 8% |
| gpt-5-5 (control) | 0 | 1/12 | 2/12 | 3 | 25% |
| o3 (affected) | 104 | 1/12 | 1/12 | 0 | 0% |

## Flipped checks

- **gemini-3-1-pro**: W1-T2-A-04 (fail->pass)
- **glm-5-2**: W1-T2-A-05 (fail->pass)
- **gpt-5-5**: W1-T2-A-01 (fail->pass), W1-T2-A-04 (fail->pass), W1-T2-A-06 (pass->fail)

## Run-to-run noise (same view, different repeats)

- claude-4-opus-thinking: 0 unstable (check, view) cells
- claude-fable-5: 0 unstable (check, view) cells
- gemini-3-1-pro: 0 unstable (check, view) cells
- glm-5-2: 0 unstable (check, view) cells
- gpt-5-5: 0 unstable (check, view) cells
- o3: 0 unstable (check, view) cells