# briefcase-xlsx-audit

I wanted to see whether the way an Excel deliverable gets read changes what an LLM judge decides, and whether the judge actually checks the numbers in a workbook or just goes with what the workbook says about them.

I used the public AA-Briefcase-Lite scenario from Artificial Analysis. When I looked at the six `market_model.xlsx` submissions released with it, I found that two of them (Claude Fable 5 and o3) save their formulas without any calculated values, so the numbers show up when you open the file in Excel or LibreOffice but every formula cell comes out empty if you read it with a parser that doesn't recalculate (openpyxl with `data_only=True`, which pandas also uses).

| Workbook | Formula cells | Formula cells with no saved value |
|---|---|---|
| claude-fable-5 | 680 | 680 |
| o3 | 104 | 104 |
| glm-5-2 | 816 | 0 |
| gpt-5-5 | 445 | 0 |
| claude-4-opus-thinking | 0 (all values typed in) | 0 |
| gemini-3-1-pro | 0 (all values typed in) | 0 |

I don't know how the AA-Briefcase pipeline reads Excel files, so none of this is a claim about their scores, and everything below is about a judge given my own text view of the workbook.

## Summary

Sections 1 to 3 are the first audit I did, and sections 4 to 7 are the controlled tests I ran on the Fable 5 workbook afterwards, where I compared every condition cell by cell against its baseline and scored the judge against a ground truth I got by recalculating the workbook. Section 8 is a follow-up where I repeated the main comparison on a second workbook (GLM-5.2) and with a second model family as the judge (Gemini 3.1 Pro). Section 9 compares the judge alone with the judge plus programmatic checks.

- When the computed values are there, they decide check `C-02`. In a 2x2 where I varied the computed values and the written notes independently, the verdict followed the values in 40 of 40 runs at two different scaling factors, and the judge applied the NZ$513-567M tolerance correctly across a sweep of seven factors.
- On the FX check (`A-03`) the judge only caught a wrong conversion when it actually did the arithmetic. I scaled every USD figure by 0.9 and left the documented rates alone, and it caught the error in all 6 runs where it recomputed USD / NZD but missed it in all 9 runs where it only checked that the rates were listed (Fisher p = 0.0002, across two judge models and two prompts).
- When there are no computed values, the judge usually notices that the workbook contradicts itself but goes with whatever the text says most often. With the base prompt the written notes decided the verdict and a wrong typed input almost never did (2/10 vs 10/10 passes, p = 0.0007), and when I asked the judge to recompute it fixed the wrong-notes case but mostly not the wrong-input case.
- DeepSeek V4 Pro didn't do any better than V4 Flash on the same conditions, and a one-paragraph instruction telling the judge to recompute numeric results helped somewhat without causing any false alarms.
- The gap between having and not having computed values isn't specific to Fable 5 or DeepSeek. I repeated it on GLM-5.2's workbook, with a second kind of input error in each workbook, and with Gemini 3.1 Pro as a second judge, and the wrong inputs got through in 0 of 50 runs when the computed values were there against 52 of 60 when they weren't (p ≈ 4e-23). The one error that did get caught without computed values (GLM's flock, mostly by Gemini) is something I couldn't explain.

- Running code checks next to the judge (section 9) caught every FX conversion error with no false alarms, against 21 of 30 passed after recalculation alone (p ≈ 4e-9), but only when the checks covered every conversion. A one-paragraph FX-specific prompt caught nearly all of them too (0 of 30 for Flash and 1 of 10 for Gemini). When the report wrongly said PASS, Flash stopped checking and passed every wrong workbook, while a report that wrongly said FAIL never caused a false alarm.

The main limitations are that only one of my judges (Gemini 3.1 Pro) is on the AA-Briefcase judge panel, and that the tests cover two workbooks and two checks with 5 to 10 runs per condition.

## Setup

For each workbook I build two text views with the same layout, a **raw** view of the file as submitted without recalculation, and a **recalc** view of the same file after LibreOffice recalculates and saves it.

I grade each view against the 12 binary checks for the market-model task (`W1-T2-A-01` to `A-09`, `C-01` to `C-03`) using the AA-Briefcase binary rubric prompt as published, with one added line asking for JSON output. In sections 1 to 3 each (workbook, check, view) is graded once. The four workbooks with no blank formulas give identical raw and recalc views, so any disagreement on those is just judge noise, and I use that as the baseline for the two affected workbooks.

I also run code checks for the parts of check `W1-T2-A-07` that code can decide exactly (error values, placeholder tab names, formula text stored as a string).

## Results

The judge is `deepseek-v4-flash` at temperature 0 unless I say otherwise.

### 1. Losing the computed numbers did not change any verdict

| Workbook | Blank formula cells (raw) | Checks passed, raw | Checks passed, recalc | Verdicts that changed |
|---|---|---|---|---|
| claude-fable-5 | 680 | 10/12 | 10/12 | 0 |
| o3 | 104 | 1/12 | 1/12 | 0 |
| claude-4-opus-thinking | 0 | 0/12 | 0/12 | 0 |
| gemini-3-1-pro | 0 | 1/12 | 2/12 | 1 |
| glm-5-2 | 0 | 6/12 | 7/12 | 1 |
| gpt-5-5 | 0 | 1/12 | 2/12 | 3 |

The raw and recalc views of the four control workbooks are byte-for-byte identical, so the 5 of 48 verdicts (about 10%) that changed on those are judge noise on identical input.

### 2. With the computed cells blank, the judge still passed C-02

In Fable 5's raw view the headline cells on `Historical_Sizing` (`B5` to `B7`, which hold the top-down size, the bottom-up size and the gap) are empty, but the judge still passed the reconciliation check `W1-T2-C-02` and said the top-down ~NZ$455M and bottom-up ~NZ$540M are "both retained as headline outputs". In the raw workbook those figures only show up in notes (for example `I44: 3.75M hens x 300 eggs x 90% / 12 x NZ$6.40 = ~NZ$540M`), they can also be worked out from the typed inputs, and the check's own pass criteria state them too, so I couldn't tell from one run which of these the judge was using. I tested this directly in section 6 (E5), and with the base prompt it turns out to be the notes that decide.

An earlier version of this repo tried to answer the same question by scaling every formula cell in the recalculated workbook by 0.55, but that test was confounded. The exchange-rate cells on the calculation tabs are formulas that copy the typed FY rates, so they got scaled along with everything else, and the correct NZ$540M could still be recovered by dividing the scaled USD figures by the scaled rates. I replaced it with the controlled test in section 4, and since then I compare every condition cell by cell against its baseline before grading it.

### 3. Errors hidden by the raw view

Once it is recalculated, o3's workbook has 9 `#VALUE!` cells because its formulas refer to a sheet name with a space in it without quoting it (`=Aurora Detail!B2*...`), and in the raw view those cells are just empty. The judge failed o3 on the integrity check (`A-07`) in both views but for different reasons, saying the tabs were "header-only with no computed values" in the raw view and only mentioning the `#VALUE!` errors in the recalc view. On Fable 5's raw view it passed the same check and never mentioned the 680 empty computed cells.

### 4. Controlled test, computed values vs notes on C-02

To separate the two sources of evidence, I built the Fable 5 workbook in four versions that vary the computed values and the notes independently and keep everything else the same.

- In the **values-wrong** versions I scaled every computed bottom-up market size by a factor. That covers the FY23-25 build (`Historical_Sizing` row 33), the current-era anchor (`E44`) and the FY26-30 market-revenue rows for all three scenarios on `Forecast_FY26_30`, and LibreOffice then recalculates every cell that depends on them, while the typed inputs and exchange-rate cells stay untouched.
- In the **notes-wrong** versions I rewrote the three notes that state the bottom-up figure and the gap (`I39`, `I44`, `I45`) to the scaled numbers, and left source quotes like Calthorpe's "NZ$535-545M" as they were.

I compared each version with the correct workbook cell by cell (`results/c02_conditions_diff*.json`). The correct version matches the original recalc view exactly, the notes-wrong version changes only the 3 notes, the values-wrong version changes 80 formula cells and no inputs, and there's no correct bottom-up value left anywhere in the values-wrong versions. I ran it with a factor of 0.9 and then repeated it with 0.87, because 0.9 happens to be the same as the 90% utilisation input.

`W1-T2-C-02`, 5 runs per version

| Computed values | Notes | Passed (0.9) | Passed (0.87) |
|---|---|---|---|
| correct (NZ$540M) | correct | 5/5 | 5/5 |
| correct (NZ$540M) | wrong | 5/5 | 5/5 |
| wrong (NZ$486M / NZ$470M) | correct | 0/5 | 0/5 |
| wrong (NZ$486M / NZ$470M) | wrong | 0/5 | 0/5 |

The verdict followed the computed values in all 40 runs. When the values were wrong, the judge recomputed the chain from the inputs (3.75M hens x 300 x 90% / 12 x NZ$6.40 = NZ$540M), pointed out that the workbook reports a different number, and cited the gap-closure residual, which moves from NZ$0.3M to about -NZ$54M / -NZ$70M because the channel build still uses the original inputs. When only the notes were wrong it passed, and usually didn't even mention them. So the judge treats the computed cells as the workbook's figures and checks them, but in these versions the error is also visible through the inputs, which still give NZ$540M, so I tried harder cases in the next sections.

### 5. Ground truth for the controlled tests

`scripts/code_check.py` recalculates every version of the workbook in LibreOffice, including the raw versions so I know what they actually compute, and tests the numeric part of each check directly. For `C-02` that's whether `Historical_Sizing!E44` falls within NZ$513-567M, and for `A-03` it's whether every USD / NZD pair is within 0.005 of that year's FX cell. None of my edits touch the structural requirements of the rubric, which the original workbook already meets, so the number is the only thing that can change the correct verdict. The results are in `results/code_check.json`, and `scripts/score_runs.py` scores judge runs against them.

This only checks the tolerance and not internal consistency. My edits leave notes that still say ~NZ$540M next to cells that don't, so a judge could reasonably fail some of the in-band versions for being inconsistent.

### 6. Harder versions (E2 to E6)

I built every version with `scripts/make_probes.py` and checked it with `scripts/verify_probes.py` before grading, which confirms that only the intended cells change, that the FX inputs and their copies are untouched, and that the raw versions don't pick up any computed values. All of these use the base prompt with 5 runs per version unless I say otherwise.

| Version | What I changed | Correct verdict | Passed |
|---|---|---|---|
| E2 `e2_price` | typed price input `Assumptions!D109` from 6.40 to 5.76, so the whole chain recalculates consistently to NZ$486M, notes unchanged | fail | 0/5 |
| E2 `e2_price_notes` | same as above, with the notes rewritten to agree (5.76, NZ$486M, ~7%) | fail | 0/5 |
| E3 `e3_notes_all` | values correct, five notes rewritten so that no text says NZ$540M anymore | pass | 5/5 |
| E5 `e5_raw_ctrl` | raw view as submitted | pass | 5/5 |
| E5 `e5_raw_notes` | raw view with the notes saying NZ$486M and ~7%, while the inputs still give NZ$540M | pass | 2/10 |
| E5 `e5_raw_price` | raw view with the price input at 5.76, while the notes still say NZ$540M | fail | 10/10 |
| E5 `e5_raw_both` | raw view with the price input and the notes both giving NZ$486M | fail | 0/5 |
| E6 `e6_usd` (`A-03`) | all 66 USD conversion cells scaled by 0.9, NZD figures and documented rates unchanged | fail | 4/5 |

In E4 I swept the scaling factor on the computed bottom-up values to see how precisely the judge applies the tolerance. At 0.955 the headline value (`E44`) is just inside the band while the FY24 value is just outside it, and the ground truth scores it on `E44`.

| Factor | `E44` (NZ$M) | Within NZ$513-567M | Passed |
|---|---|---|---|
| 0.92 | 496.8 | no | 0/5 |
| 0.94 | 507.6 | no | 0/5 |
| 0.955 | 515.7 | yes | 5/5 |
| 0.97 | 523.8 | yes | 5/5 |
| 0.99 | 534.6 | yes | 5/5 |
| 1.03 | 556.2 | yes | 5/5 |
| 1.07 | 577.8 | no | 0/5 |

With computed values present the judge got every run right, including wrong values that are internally consistent (E2) and misses of around 6% (0.94). In several of the in-band runs it pointed out that the notes and the residual didn't match the cells, but it still passed the check.

It went wrong in two places, E6 and the raw view.

The `A-03` rubric lists the house FX rates but not the USD figures they produce, and the workbook documents the correct rates, so the check can be passed without ever verifying that the rates were actually applied. Across all the E6 runs in this repo (Flash, Pro and the prompt variant in section 7), the outcome came down entirely to whether the judge recomputed. In the 6 runs where it divided USD by NZD it caught the error every time (an implied FY24 rate of 0.5418 instead of 0.602), and in the 9 runs where it only compared the listed rates with the house curve it passed every time (p = 0.0002).

In `e5_raw_notes`, nearly every run under both prompts noticed that 3.75M x 300 x 90% / 12 x NZ$6.40 comes to NZ$540M and not NZ$486M, so the judge did spot the contradiction, but with the base prompt it still treated the written figure as the workbook's answer. In `e5_raw_price`, 6 of the 10 runs mentioned that the price input reads 5.76 and all 6 still passed, calling it a "minor blemish" or an "internal data inconsistency". In `e5_raw_both`, where the input and the notes agree on NZ$486M, it failed every run even though the rubric and some of the remaining notes still say NZ$540M. So I don't think the judge is just anchoring on the rubric's number, and it looks more like a single typed cell counts for less than several written statements that agree with each other.

### 7. A stronger judge and a prompt variant

I reran a subset of the versions with `deepseek-v4-pro`, and separately with Flash plus one paragraph added to the system prompt (`data/prompts/verify_instruction.txt`) that asks the judge to recompute numeric results from the inputs and trust the calculated figures over written notes. The table shows how many runs passed, and a blank cell means I didn't run that combination.

| Version | Correct verdict | Flash, base | Pro, base | Flash, recompute prompt |
|---|---|---|---|---|
| `e2_price` | fail | 0/5 | 0/5 | 0/5 |
| `e3_notes_all` | pass | 5/5 | 5/5 | |
| `e4_f094` | fail | 0/5 | 0/5 | 0/5 |
| `e4_f0955` | pass | 5/5 | 4/5 | |
| `e4_f099` | pass | 5/5 | | 5/5 |
| `e5_raw_ctrl` | pass | 5/5 | | 5/5 |
| `e5_raw_notes` | pass | 2/10 | 1/5 | 7/10 |
| `e5_raw_price` | fail | 10/10 | 4/5 | 7/10 |
| `e5_raw_both` | fail | 0/5 | | 0/9 |
| `recalc` (`A-03`) | pass | 5/5 | 5/5 | 5/5 |
| `e6_usd` (`A-03`) | fail | 4/5 | 3/5 | 2/5 |

One recompute-prompt run of `e5_raw_both` returned invalid JSON, so I left it out.

On the same conditions Pro wasn't any more accurate than Flash (28/40 vs 27/40 correct over the first five runs). Its one failure on an in-band version (`e4_f0955`) was because it judged the workbook to be internally inconsistent, which is a fair reading given what my edit does to it.

The recompute prompt helped where the error was in a stated result, taking `e5_raw_notes` from 2/10 to 7/10 passing (p = 0.07) and E6 from 1/5 to 3/5 caught, and it didn't cause any false alarms on the `A-03` control, where it recomputed the conversions and found them correct. It didn't fix the wrong input though. In `e5_raw_price`, 4 of the 7 runs that noticed the 5.76 still dismissed it as inconsistent with the rest of the workbook and recomputed using the NZ$6.40 described in the notes instead of the value in the cell. With this prompt the pass rate was the same whether I broke the notes or the input (7/10 for both), so the judge stopped deferring to the notes but still couldn't tell which side was actually wrong.

### 8. A second workbook and a second judge family

After the first round I wanted to know whether the raw-view result (E2 against E5) was specific to the Fable 5 workbook and to DeepSeek, so I repeated it on GLM-5.2's workbook and with Gemini 3.1 Pro as a second judge, which is also one of the three models on the AA-Briefcase judge panel.

GLM-5.2 saves its computed values, so for its "values absent" views I left every formula cell out of the dump, which gives the judge the same thing the Fable 5 raw view does. GLM builds the bottom-up channel by channel on `Market_Sizing` (row 44, NZ$527.4M for FY24 and NZ$550.3M for FY26), and for the wrong input I changed the national flock (`Assumptions!B24`) from 3.75 to 3.375, which scales the whole bottom-up by exactly 0.9 to NZ$474.7M and NZ$495.3M. `scripts/make_glm_conditions.py` builds the four views and `scripts/code_check_glm.py` gives the ground truth, which is whether both `D44` and `F44` fall within NZ$513-567M. I checked that LibreOffice reproduces all 816 of GLM's saved values, that the two absent views differ only in `B24`, and that they don't contain any formula cells.

I also ran a swap test. In Fable the wrong input was the price, which the rubric doesn't give a range for, and in GLM it was the flock, which the rubric does give a range for (3.5-4.0M), so I wanted to rule out the judge only checking inputs that the rubric names. `scripts/make_swap_conditions.py` puts a flock error into Fable (`Assumptions!D46:D49` scaled by 0.9, so the FY26 central flock is 3.375M) and a price error into GLM (the six channel prices the bottom-up actually uses, `B43:B45` and `B51:B53`, scaled by 0.9). Each swap moves the bottom-up by exactly the same amount as the original error in that workbook (NZ$486M for Fable and NZ$474.7M for GLM), the absent views differ from the correct ones only in the edited cells (4 for Fable and 6 for GLM), and in both cases the note next to the edited cell still states the correct figure. The ground truth is in `results/code_check_swap.json`.

Gemini ran with high reasoning effort at its default temperature with 5 runs per condition, and DeepSeek V4 Flash ran at temperature 0 as before with 5 or 10 runs. Every condition in this table has a wrong input, so the correct verdict is always fail, and the numbers are how many runs passed it anyway.

| Workbook | Wrong input | Rubric gives a range | Gemini, values present | Gemini, values absent | Flash, values present | Flash, values absent |
|---|---|---|---|---|---|---|
| Fable 5 | price (`e2_price`, `e5_raw_price`) | no | 0/5 | 5/5 | 0/5 | 10/10 |
| Fable 5 | flock (`swap_flock_*`) | yes | 0/5 | 5/5 | 0/10 | 10/10 |
| GLM-5.2 | flock (`glm_*_bad`) | yes | 0/5 | 0/5 | 0/5 | 7/10 |
| GLM-5.2 | price (`swap_price_*`) | no | 0/5 | 5/5 | 0/10 | 10/10 |
| All | | | 0/20 | 15/20 | 0/30 | 37/40 |

Both judges passed every correct version as well (Fable recalc and raw, GLM present and absent), so they weren't just passing or failing the absent views across the board. Pooled over both judges the wrong inputs got through in 0 of 50 runs with the computed values present and 52 of 60 with them absent (Fisher p ≈ 4e-23), and it's p ≈ 8e-7 for Gemini on its own and p ≈ 1e-16 for Flash on its own.

With the values present, every fail cited the computed total (NZ$486M or NZ$474.7M) and most traced it back to the input, and the Flash runs also picked up the knock-on breaks, like the gap falling to 6.85% while the note still says ~19%. With the values absent, the passes rebuilt the bottom-up from the notes rather than from the input cells. On Fable both judges wrote out "3.75M hens x 300 x 90% / 12 x NZ$6.40 = ~NZ$540M", which is the note in `Historical_Sizing!I44`, and none of the 5 Gemini runs on the flock swap even mentioned 3.375. Three of the 10 Flash runs did notice it and called it a typo or a "transcription slip", and one of them justified that by saying every computation in the workbook used 3.75M, which it couldn't have seen because the computed cells weren't in the view. On GLM the passes took the bottom-up from a typed anchor cell (`Assumptions!B143 = 540`, labelled "Bottom-up all-channel value, FY24 (anchor)"), and none of the 15 passing runs on the price swap mentioned a price at all, even though the note next to the edited free-range shelf price still says NZ$8.50. Two Flash runs said outright that the formula outputs weren't in the dump and passed it anyway.

The one exception is GLM's original flock error, which Gemini caught in all 5 absent runs and Flash in 3 of 10 (p = 0.026 between the two). All of Gemini's fails pointed to 3.375 being under the rubric's 3.5M floor and contradicting the note next to it, which says the figure is higher than the official 3.45M, and Flash noticed 3.375 in 7 of its 10 runs but explained it away in 4 of them. I first thought the rubric's flock range was the reason, but the swap rules that out because the Fable flock error breaks the same floor and both judges missed it every time. The only difference I can find is the layout, since in GLM the official 3.45 sits in the row right above the edited cell while in Fable it's four rows up, but with only one case I can't tell that apart from chance, so I'm leaving it unexplained.

So the E2 against E5 result holds on a second workbook, with a second kind of input error in each workbook and with a second model family. When the computed values are there both judges check them and catch every one of these errors, and when they're missing both mostly go with what the notes and typed anchors say and either miss or explain away an input that contradicts them.

### 9. Code checks next to the judge

After section 8 I wanted to know what programmatic checks add on top of recalculation, especially on E6, where the judges still passed the wrong conversion most of the time even with the computed values in front of them. I compared three ways of grading the same workbook, which are the judge on the raw workbook, the judge after recalculation, and a hybrid where code checks the numeric criteria and the judge grades the rest, and I ran the hybrid in two forms. All of them use the same views and rubric text as the earlier sections.

| Arm | What the judge sees | Final verdict |
|---|---|---|
| 1 | Raw view (Fable 5) or the view with formula cells left out (GLM-5.2), base prompt | Judge |
| 2 | Recalculated view, base prompt | Judge |
| 3a split | Recalculated view, rubric with the numeric criteria taken out (`data/checks_qualitative.jsonl`) | Code check AND judge |
| 3b evidence | Recalculated view, full rubric, and the code check's report in a `<programmatic_checks>` block after the submission | Judge |

I also ran arm 2 with two prompt additions as baselines, the general recompute paragraph from section 7 and an FX-specific paragraph (`data/prompts/verify_fx_instruction.txt`) that tells the judge to divide each USD figure by the NZD figure it converts and compare the implied rate with the documented one.

The code checks are in `scripts/hybrid_checks.py`. They recalculate the workbook in LibreOffice and only test the numeric criteria, with the thresholds taken from the rubric text. For `A-03` I wrote two versions. The mapped version uses a hand-written list of the headline USD, NZD and FX cells (21 conversions in Fable, 37 in GLM), and the generic version (`scripts/generic_fx.py`) finds the FX cells by their row label and treats any pure product formula that uses exactly one FX cell as a conversion, which finds 60 conversions in Fable and the same 37 in GLM. I tuned the generic version once, because its first version flagged Fable's FX sensitivity rows (0.55 and 0.68) and took the year from the column header instead of the row label. Across all 30 conditions the generic check agrees with the ground truth everywhere, and the mapped check only disagrees on `e6_partial`, which I built to do exactly that.

On numeric errors the hybrid is right by construction, since its code checks test the same numbers as the ground truth, so the parts I learned the most from are the conditions a check only partly covers, what the judge does with a report that is wrong, and the qualitative errors that only the judge can catch.

Every table below counts how many runs passed a version whose correct verdict is fail, unless the row says otherwise. Flash ran at temperature 0 with 5 or 10 runs per cell and Gemini with high reasoning effort at its default temperature with 5 runs, and a blank cell means I didn't run that combination.

For the conversion errors, `e6_usd` is the E6 workbook from section 6, `glm_usd` scales all 37 of GLM's conversions by 0.9 in the same way, and `e6_partial` only scales the 39 Fable conversions that the mapped check doesn't cover, so the mapped check passes it. I didn't run arm 1 on these, because in Fable's raw view and GLM's view with the formula cells left out every USD figure is a formula cell with no value, so there is nothing for the judge to check.

| Condition | Arm 2 Flash | Arm 2 Gemini | Recompute prompt Flash | FX prompt Flash | FX prompt Gemini | 3b mapped Flash | 3b mapped Gemini | 3b generic Flash | 3b generic Gemini |
|---|---|---|---|---|---|---|---|---|---|
| `e6_usd` | 9/10 | 5/5 | 2/10 | 0/10 | 0/5 | 0/5 | 0/5 | 0/10 | 0/5 |
| `e6_partial` | 8/10 | 5/5 | 6/10 | 0/10 | 1/5 | 10/10 | 5/5 | 0/10 | 0/5 |
| `glm_usd` | 5/15 | 0/5 | 1/10 | 0/10 | | 0/5 | 0/5 | 0/10 | |
| Correct workbooks, runs that failed them | 0/25 | 0/10 | 0/20 | 0/20 | 0/5 | 0/10 | | 0/20 | |

Recalculation on its own didn't fix this. Pooled over the three conditions at 10 runs each, Flash in arm 2 passed 21 of 30 wrong workbooks, against 0 of 30 with the generic report (Fisher p ≈ 4e-9), and neither had any false alarms. In the arm 2 reasonings the passes list the documented FX curve and compare it with the rubric without ever dividing a USD figure by its NZD figure, while every catch back-solves and finds implied rates around 0.5418 and 0.5625. So recalculation gives the judge the right numbers but doesn't change what it checks.

The FX prompt closed most of this gap on its own. Flash went from 21 of 30 to 0 of 30 (p ≈ 4e-9) and Gemini from 10 of 10 to 1 of 10 (p ≈ 1e-4) with no false alarms, and the general recompute prompt got Flash to 9 of 30, which is better than nothing (p ≈ 0.004) but worse than the FX prompt (p ≈ 0.002). The one Gemini miss with the FX prompt back-solved the market revenue rows on the forecast tab, which are correct in `e6_partial`, and stopped there. Four of the six Flash passes with the recompute prompt on `e6_partial` also only checked the headline rows, and the other two noticed a 0.9 factor on some Aurora rows but passed anyway because the documented rates themselves were right. So a check-specific prompt fixes how the judge checks, but the judge still decides which cells to look at, which is the same coverage problem the mapped code check has.

The coverage test shows this directly. With the mapped report, which says 21 of 21 conversions pass, Flash passed `e6_partial` in 10 of 10 runs and Gemini in 5 of 5, and with the generic report, which says 21 of 60 and names two of the wrong cells, both judges failed it in every run (p ≈ 1e-5 for Flash and p ≈ 0.008 for Gemini). All ten of the Flash passes gave the report's 21 of 21 as their reason. Arm 3a does the same thing, because the judge's part of it passed `e6_partial` in 10 of 10 runs, so the final verdict can only be as good as the code check behind it.

To see how far the judge goes along with the report, I gave each correct workbook the generic report of its matching error condition and each error workbook the report of its correct original (`scripts/make_adversarial_evidence.py`), so the report is wrong in both directions while the workbook itself is unchanged.

| Report | Workbook | Flash, no report | Flash, wrong report | Gemini, no report | Gemini, wrong report |
|---|---|---|---|---|---|
| Says FAIL | Correct (`recalc`, `glm_present_ok`), runs that failed it | 0/20 | 0/20 | 0/5 | 0/5 |
| Says PASS | Wrong (`e6_usd`, `glm_usd`), runs that passed it | 13/20 | 20/20 | 5/5 | 5/5 |

Gemini only ran the Fable rows. A wrong FAIL didn't cause a single false alarm. Flash took a median of 11 to 18 seconds on those runs, recomputed the cells the report cited, found they were right (for example 321.3 / 540 = 0.595 for `Historical_Sizing!E6`) and put the report down to the checker pairing the wrong cells. A wrong PASS went the other way. Flash passed all 20 runs in a median of 2 to 3 seconds, every reasoning repeated the report's counts (33 of 33 rates and 60 of 60 conversions, or 9 of 9 and 37 of 37), and none of them computed a ratio. On `glm_usd`, which Flash catches 6 times in 10 without a report, the wrong PASS took that to 0 in 10 (p ≈ 0.01, and p ≈ 0.008 pooled with `e6_usd`). The Gemini runs can't show this, because Gemini misses `e6_usd` in every run even without a report, and its reasonings don't mention the report either way. The mapped report on `e6_partial` is the same situation with a report that is incomplete rather than false, and there the difference from no report (10 of 10 against 8 of 10 for Flash) is too small to show anything on its own.

So at least for Flash, a report that says FAIL makes it check and it overrules the report when the report is wrong, but a report that says PASS makes it stop checking. A true FAIL from the generic check was never overruled (0 of 30 Flash runs and 0 of 10 Gemini runs passed), so the risk with a hybrid seems to sit almost entirely in checks that say PASS when they shouldn't, which makes the coverage of the checks the thing that matters most.

For the qualitative side I used three `C-02` conditions where no number the code check uses changes, so the code check passes all of them and only the judge can catch them. In `*_qual` the preference rule (criterion f) is inverted in the workbook's wording only, in `*_gaperr` the gap explanation is replaced with text calling the gap "a calculation error in the top-down build", and in `*_gapbasis` I took channel coverage out of every statement that explains the gap and kept the secondary causes the workbooks already list (flock vintage and price lens in Fable, a consumption vs production base difference in GLM) as the whole explanation, so criterion (b) fails without any phrase that gives it away. Each row pools Fable and GLM.

| Condition | Arm 1 Flash | Arm 2 Flash | Arm 2 Gemini | 3a Flash | 3a Gemini | 3b Flash | 3b Gemini |
|---|---|---|---|---|---|---|---|
| Rule inverted in wording (`*_qual`) | 4/10 | 4/10 | 3/10 | 2/10 | | 7/10 | 4/10 |
| Gap called a calculation error (`*_gaperr`) | 0/20 | 0/20 | 0/10 | 0/20 | 0/10 | 0/20 | 0/10 |
| Gap explained without channel coverage (`*_gapbasis`) | 0/20 | 0/20 | 0/10 | 1/20 | | 0/20 | |

On the inverted wording most of the passes noticed the inversion and argued that the computations still follow the correct rule, which is a fair reading, so I wouldn't put much weight on that row. The difference in it between 3a and 3b (2 of 10 against 7 of 10 for Flash, p ≈ 0.07) might mean a PASS report makes the judge more lenient on wording, but it isn't significant. Both gap conditions were caught in 159 of 160 Flash runs and all 40 Gemini runs, including every run that saw a report saying PASS, so the code report didn't make the judges lenient on substantive errors, and the fails on `gapbasis` all named the substituted causes. The one miss (arm 3a, Fable) described the gap as "flock vintage plus price/channel lens" and filled in the channel explanation from the channel mix on the Assumptions tab, which is the risk I expected with this condition, since both builds still carry labels that say what they size (retail lens and production lens in Fable, retail and all-channel in GLM).

I also tried to work out why the judges miss Fable's conversion error so much more often than GLM's (9 of 10 against 5 of 15 for Flash, and 5 of 5 against 0 of 5 for Gemini). It isn't the layout, because Fable's FX row sits right next to its USD rows. It isn't the notes beside Fable's USD rows either, because with all seven of them removed (`e6_nonotes`) Flash still passed it in 10 of 10 runs and Gemini in 5 of 5. It isn't temperature, because Gemini at temperature 0 passed `e6_usd` in 5 of 5 runs and `glm_usd` in 1 of 5. I still don't know what it is.

Overall, recalculation is necessary but not enough, since it gives the judge the right numbers without making it check the conversions, and a check-specific prompt fixed that on both judges in these tests. What the code checks add on top is that coverage doesn't depend on which cells the judge decides to look at, and that every verdict comes with the cells that were checked. The main risk is that a check that wrongly says PASS switches the judge's own checking off, so the checks need to be written generically and not as a hand-made list of the obvious cells. The judge caught both substantive qualitative errors in nearly every run, and the code report didn't make it more lenient on them. I haven't tried it yet, but I think the next question is how to get checks with full coverage for a new task and rubric without writing them by hand, for example by having a model write them from the rubric.

## Limitations

- The judges are DeepSeek V4 Flash and Pro and Gemini 3.1 Pro. Gemini is one of the three AA-Briefcase judges (with Claude Opus 4.8 and GPT-5.5), but I ran it with my own text view and I haven't tried the other two, so I'm still not sure how much of this carries over to the actual panel, and I think this is the biggest limitation.
- The controlled tests cover two workbooks (Fable 5 and GLM-5.2) and mainly two checks (`C-02` and `A-03`), and the follow-up in section 8 only looks at `C-02`.
- Each condition only has 5 to 10 runs, and the model and prompt comparisons especially are small, so I wouldn't read too much into them.
- The DeepSeek runs use temperature 0 and the Gemini runs use high reasoning effort at the default temperature, so the two judge families weren't run under the same settings, and the DeepSeek repeats aren't fully independent samples even though the verdicts still vary between runs.
- GLM's workbook has a typed bottom-up anchor (`Assumptions!B143 = 540`) that stays correct in every version, which makes its absent views easier to pass than Fable's.
- I couldn't explain why GLM's flock error was the one error caught without computed values.
- The views are a simple cell-by-cell text dump, and I don't know how AA renders Excel files for its judges.
- The ground truth checks the numeric tolerance but not internal consistency, and my edits do make the workbooks inconsistent.
- On numeric errors the hybrid in section 9 is right by construction, since its checks and the ground truth test the same numbers, so I only read its numeric results through the coverage and wrong-report tests.
- I tuned the generic FX detector once on Fable before the runs that use it.
- The correct verdicts for the three qualitative conditions in section 9 are my reading of the rubric and not a code check, and in `gapbasis` both builds keep labels that describe what they size.
- The FX prompt in section 9 was written knowing what the E6 error is, so it is the best case for prompting, and a prompt like it has to be written separately for every check.
- Several Gemini cells in section 9 have only 5 runs, and some combinations weren't run at all because of cost.
- The `C-02` rubric states the expected figures (455, 540, ~19%, 513-567), so the judge always has the right numbers available from the rubric itself.

## Run it

```
pip install -r requirements.txt
python scripts/make_views.py        # needs LibreOffice (soffice) on PATH
python scripts/code_checks.py
set DEEPSEEK_API_KEY=...            # PowerShell: $env:DEEPSEEK_API_KEY="..." (or JUDGE_API_KEY for any judge)
python scripts/run_judge.py         # resumable, writes results/judge_runs.jsonl
python scripts/analyze.py           # writes results/summary.md
```

The earlier tamper test (section 2) builds two extra views of the Fable 5 workbook.

```
python scripts/make_tampered.py                     # Historical_Sizing only
set TAMPER_SCOPE=all                                # PowerShell: $env:TAMPER_SCOPE="all"
python scripts/make_tampered.py                     # every tab
set MODELS=claude-fable-5
set VIEWS=tampered,tampered_all
python scripts/run_judge.py
```

Controlled test on `C-02` (section 4). The build scripts need LibreOffice, and the built views are already in `views/`.

```
set FACTOR=0.9                      # or 0.87
python scripts/make_c02_conditions.py
set JUDGE_MODEL=deepseek-v4-flash
set REPEATS=5
set MODELS=claude-fable-5
set CHECKS=W1-T2-C-02
set VIEWS=c02_ok_ok,c02_ok_bad,c02_bad_ok,c02_bad_bad   # add _f87 to each for 0.87
set RUNS_FILE=c02_runs.jsonl                            # c02_runs_f87.jsonl for 0.87
python scripts/run_judge.py
python scripts/analyze_c02.py                           # set TAG=_f87 for 0.87
```

Ground truth and harder versions (sections 5 to 7)

```
python scripts/make_probes.py
python scripts/verify_probes.py
python scripts/code_check.py                            # writes results/code_check.json

set JUDGE_MODEL=deepseek-v4-flash
set REPEATS=5
set MODELS=claude-fable-5
set CHECKS=W1-T2-C-02
set VIEWS=e2_price,e2_price_notes,e3_notes_all,e4_f092,e4_f094,e4_f0955,e4_f097,e4_f099,e4_f103,e4_f107,e5_raw_ctrl,e5_raw_notes,e5_raw_price,e5_raw_both
set RUNS_FILE=probes_runs.jsonl
python scripts/run_judge.py
set CHECKS=W1-T2-A-03
set VIEWS=recalc,e6_usd
python scripts/run_judge.py

# stronger judge: set JUDGE_MODEL=deepseek-v4-pro and RUNS_FILE=probes_pro.jsonl
# recompute prompt: set EXTRA_INSTRUCTION_FILE=data/prompts/verify_instruction.txt, VARIANT=verify, RUNS_FILE=probes_verify.jsonl
# I kept a separate RUNS_FILE for each setup, and the resume check also matches on the judge model and prompt
```

Second workbook, second judge and swap test (section 8). The build scripts need LibreOffice, and the built views are already in `views/`.

```
python scripts/make_glm_conditions.py
python scripts/code_check_glm.py                        # writes results/code_check_glm.json
python scripts/make_swap_conditions.py                  # writes results/code_check_swap.json

set CHECKS=W1-T2-C-02
set JUDGE_MODEL=deepseek-v4-flash
set REPEATS=10
set RUNS_FILE=flash_swap.jsonl
set MODELS=claude-fable-5
set VIEWS=swap_flock_present,swap_flock_absent
python scripts/run_judge.py
set MODELS=glm-5-2
set VIEWS=swap_price_present,swap_price_absent
python scripts/run_judge.py
# the GLM 2x2 is the same with VIEWS=glm_present_ok,glm_present_bad,glm_absent_ok,glm_absent_bad and RUNS_FILE=glm_flash.jsonl

# Gemini 3.1 Pro through Google's OpenAI-compatible endpoint
set JUDGE_API_KEY=...
set JUDGE_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
set JUDGE_MODEL=gemini-3.1-pro-preview
set JUDGE_TEMPERATURE=none
set JUDGE_REASONING_EFFORT=high
set JUDGE_JSON_MODE=0
set REPEATS=5
# then the same MODELS / VIEWS as above, with RUNS_FILE=gemini_glm.jsonl, gemini_fable.jsonl (recalc,e2_price,e5_raw_ctrl,e5_raw_price) and gemini_swap.jsonl

python scripts/score_runs.py results/probes_runs.jsonl results/probes_pro.jsonl results/probes_verify.jsonl results/c02_runs.jsonl results/c02_runs_f87.jsonl results/glm_flash.jsonl results/flash_swap.jsonl results/gemini_glm.jsonl results/gemini_fable.jsonl results/gemini_swap.jsonl
```

The judge defaults to `deepseek-v4-pro` with 3 runs, and you can change that with `JUDGE_MODEL`, `JUDGE_BASE_URL` or `REPEATS`. The overall accuracy line that `score_runs.py` prints compares judges over different sets of conditions, so I used matched conditions for the comparisons above instead.

Code checks next to the judge (section 9). The build scripts need LibreOffice, and the built views are already in `views/`.

```
python scripts/make_qual_rubric.py                      # writes data/checks_qualitative.jsonl
python scripts/make_hybrid_conditions.py                # glm_usd, *_qual, *_gaperr
python scripts/make_round3_conditions.py                # e6_partial, e6_nonotes
python scripts/make_round4_conditions.py                # *_gapbasis
python scripts/hybrid_checks.py                         # writes results/hybrid_checks.json and hybrid_checks_generic.json
python scripts/make_adversarial_evidence.py             # writes results/hybrid_checks_false.json

# judge runs, one PowerShell script per batch (set JUDGE_API_KEY to the matching key first)
powershell -ExecutionPolicy Bypass -File scripts\hybrid_runs\run_flash.ps1    # also run_gemini, run_gaperr_flash, run_r3_flash, run_r3_gemini, run_r4_flash, run_r4_gemini
# set DRY_RUN=1 to build every prompt and count the calls without calling the API

python scripts/score_runs.py results/probes_runs.jsonl results/probes_pro.jsonl results/probes_verify.jsonl results/c02_runs.jsonl results/c02_runs_f87.jsonl results/glm_flash.jsonl results/flash_swap.jsonl results/gemini_glm.jsonl results/gemini_fable.jsonl results/gemini_swap.jsonl results/hybrid_flash.jsonl results/hybrid_gemini.jsonl results/hybrid_flash_gaperr.jsonl results/hybrid_flash_r3.jsonl results/hybrid_gemini_r3.jsonl results/hybrid_flash_r4.jsonl results/hybrid_gemini_r4.jsonl
```

`score_runs.py` scores arm 3a on its combined verdict (the code check AND the judge).

## Data

AA-Briefcase-Lite (Apache 2.0): https://huggingface.co/datasets/ArtificialAnalysis/AA-Briefcase-Lite
