# Verification

| File | Contents |
|---|---|
| `review.md` | the review that kept 31 of 33 dates, and corrections made since |
| `entry_by_entry.txt` | all 31 fragments: every entry against the proposed month and against the best month of the strongest rival year (`python reproduce.py --explain`) |
| `control_engine1_dated.csv` | program 1, 413 diaries of ADART I–III |
| `control_engine1_addenda.csv` | program 1, Addenda of ADART IV (group A) and pieces dated by van der Spek et al. 2025 (group S) |
| `control_engine1_broken.csv` | program 1, the diaries of ADART I–III broken into 4 random windows each |
| `control_engine1_shuffled.csv` | program 1, undated fragments with random stars and signs, twice each |
| `control_engine2_dated.csv` | program 2, the half of the dated diaries kept for the test |
| `control_engine2_broken.csv` | program 2, the same half broken into 3 windows of 10–20 lines each |
| `blind_control_40.csv` | 40 random pieces seen by program 2, against the answer of program 1 for the whole tablet |

Columns of `control_*.csv`: `id` (museum number in the eBL), `rep` (window), `group`, `published_year` (ADART number, astronomical), `n` (entries read), `month` (first month of the text), `p_month`, `year`, `p_year`, `correct` (year as published). BM 33478 counts as an error because the control uses the printed year −440; it was moved to −381 by Koch in 1991.

Columns of `blind_control_40.csv`: `fragment`, `published_year`; for program 2, which saw only a piece of the text: month, probability of the year, right (1) or wrong (0); the same for program 1, which read the whole tablet. Empty: no entry could be read.

To repeat: `cd ../code && python run_control.py engine1 && python run_control.py engine2` (about 5 minutes on four free cores).
