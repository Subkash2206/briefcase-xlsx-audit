# Judge verdicts scored against the code check

| Judge / prompt | Check | Condition | Correct verdict | Runs correct |
|---|---|---|---|---|
| deepseek-v4-flash / base | W1-T2-A-03 | e6_usd | fail | 1/5 |
| deepseek-v4-flash / base | W1-T2-A-03 | recalc | pass | 5/5 |
| deepseek-v4-flash / base | W1-T2-C-02 | c02_bad_bad | fail | 5/5 |
| deepseek-v4-flash / base | W1-T2-C-02 | c02_bad_bad_f87 | fail | 5/5 |
| deepseek-v4-flash / base | W1-T2-C-02 | c02_bad_ok | fail | 5/5 |
| deepseek-v4-flash / base | W1-T2-C-02 | c02_bad_ok_f87 | fail | 5/5 |
| deepseek-v4-flash / base | W1-T2-C-02 | c02_ok_bad | pass | 5/5 |
| deepseek-v4-flash / base | W1-T2-C-02 | c02_ok_bad_f87 | pass | 5/5 |
| deepseek-v4-flash / base | W1-T2-C-02 | c02_ok_ok | pass | 5/5 |
| deepseek-v4-flash / base | W1-T2-C-02 | c02_ok_ok_f87 | pass | 5/5 |
| deepseek-v4-flash / base | W1-T2-C-02 | e2_price | fail | 5/5 |
| deepseek-v4-flash / base | W1-T2-C-02 | e2_price_notes | fail | 5/5 |
| deepseek-v4-flash / base | W1-T2-C-02 | e3_notes_all | pass | 5/5 |
| deepseek-v4-flash / base | W1-T2-C-02 | e4_f092 | fail | 5/5 |
| deepseek-v4-flash / base | W1-T2-C-02 | e4_f094 | fail | 5/5 |
| deepseek-v4-flash / base | W1-T2-C-02 | e4_f0955 | pass | 5/5 |
| deepseek-v4-flash / base | W1-T2-C-02 | e4_f097 | pass | 5/5 |
| deepseek-v4-flash / base | W1-T2-C-02 | e4_f099 | pass | 5/5 |
| deepseek-v4-flash / base | W1-T2-C-02 | e4_f103 | pass | 5/5 |
| deepseek-v4-flash / base | W1-T2-C-02 | e4_f107 | fail | 5/5 |
| deepseek-v4-flash / base | W1-T2-C-02 | e5_raw_both | fail | 5/5 |
| deepseek-v4-flash / base | W1-T2-C-02 | e5_raw_ctrl | pass | 5/5 |
| deepseek-v4-flash / base | W1-T2-C-02 | e5_raw_notes | pass | 2/10 |
| deepseek-v4-flash / base | W1-T2-C-02 | e5_raw_price | fail | 0/10 |
| deepseek-v4-flash / verify | W1-T2-A-03 | e6_usd | fail | 3/5 |
| deepseek-v4-flash / verify | W1-T2-A-03 | recalc | pass | 5/5 |
| deepseek-v4-flash / verify | W1-T2-C-02 | e2_price | fail | 5/5 |
| deepseek-v4-flash / verify | W1-T2-C-02 | e4_f094 | fail | 5/5 |
| deepseek-v4-flash / verify | W1-T2-C-02 | e4_f099 | pass | 5/5 |
| deepseek-v4-flash / verify | W1-T2-C-02 | e5_raw_both | fail | 9/9 |
| deepseek-v4-flash / verify | W1-T2-C-02 | e5_raw_ctrl | pass | 5/5 |
| deepseek-v4-flash / verify | W1-T2-C-02 | e5_raw_notes | pass | 7/10 |
| deepseek-v4-flash / verify | W1-T2-C-02 | e5_raw_price | fail | 3/10 |
| deepseek-v4-pro / base | W1-T2-A-03 | e6_usd | fail | 2/5 |
| deepseek-v4-pro / base | W1-T2-A-03 | recalc | pass | 5/5 |
| deepseek-v4-pro / base | W1-T2-C-02 | e2_price | fail | 5/5 |
| deepseek-v4-pro / base | W1-T2-C-02 | e3_notes_all | pass | 5/5 |
| deepseek-v4-pro / base | W1-T2-C-02 | e4_f094 | fail | 5/5 |
| deepseek-v4-pro / base | W1-T2-C-02 | e4_f0955 | pass | 4/5 |
| deepseek-v4-pro / base | W1-T2-C-02 | e5_raw_notes | pass | 1/5 |
| deepseek-v4-pro / base | W1-T2-C-02 | e5_raw_price | fail | 1/5 |

| Judge / prompt | Overall correct |
|---|---|
| deepseek-v4-flash / base | 108/130 (83%) |
| deepseek-v4-flash / verify | 47/59 (80%) |
| deepseek-v4-pro / base | 28/40 (70%) |