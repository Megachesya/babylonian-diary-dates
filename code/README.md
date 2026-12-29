# Dating program

Dates a fragment of a Babylonian Astronomical Diary from the sky it records. No network, no compiler, no
ephemeris files: the sky over Babylon for every evening and morning from 720 to 40 BCE is in `sky/` (8.6 MB).

```
python -m venv venv && . venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt                   # numpy and pyerfa; Python 3.10 or later
python date_diary.py --ebl "BM 41497" --explain   # a fragment from the eBL
```

## Your own fragment

1. **It is in the eBL with an English translation:** `python date_diary.py --ebl "BM 12345"`. The package holds all
   1,554 records of the diary corpus as they stood on 24 December 2026; `--live` asks the eBL for the present text.
2. **You have a translation:** put it in a text file, one line per line of the tablet (see
   `examples/fragment_translation.txt`), and run `python date_diary.py --text my_file.txt`. The program knows the
   wording of ADART and the eBL ("Night of the 10th, beginning of the night, the moon was 2 cubits behind η Piscium").
3. **You read the signs yourself:** fill in a table, one row per entry (`examples/my_entries.csv`; the columns are
   explained at the top of `engine2/records.py`), and run `python date_diary.py --records my_entries.csv --explain`.
   This is the safest way: reading entry by entry decides cases where the automatic reading does not.

If history narrows the period, say so: `--from -330 --to -140` (astronomical years, 331 to 141 BCE).

**How far to trust the answer.** On dated diaries a probability of the *year* of 0.95 or more was right in 264 of 266
cases (engine 1), and in 278 of 281 on broken texts that played no part in tuning (engine 2). Between 0.90 and 0.95
engine 2 was right only in 18 of 23. Fewer than four entries hardly ever give a date. Look at `--explain`: an entry that
does not fit the best month should have a reason. A second witness (a join, a second copy, a dated diary of the same
month) is worth more than a third digit of probability.

## Files

| File | What it does |
|---|---|
| `date_diary.py` | the one command described above |
| `reproduce.py` | recomputes the 31 dates of `../data/dates.csv` from both readings (half a minute) |
| `run_control.py` | blind control on dated diaries: `quick`, `engine1`, `engine2` |
| `eclipses.py` | the eclipse records on BM 31990, 34182, 47631, 32334 (needs `pyswisseph`) |
| `build_sky.py` | rebuilds `sky/` (needs `pyswisseph`; about 3 minutes on 8 cores) |
| `fetch_ebl.py` | downloads single records from the public interface of the eBL, with a 3-second pause |
| `engine1/` | first program: reads the translation, follows the nights as a chain |
| `engine2/` | second program, written independently as a check: own sky table, own reading, own scoring; also takes tables |
| `resources/` | the diary corpus of the eBL (CC BY-NC-SA 4.0), star positions (Bright Star Catalogue), years of the dated diaries |
| `expected_output.txt` | what a clean run printed |

## How it works, in short

Every entry ("the moon was 2 cubits behind η Piscium", "Venus in Virgo", "sunset to moonrise: 10°") gets a likelihood in
each of about 8,400 lunar months, relative to the average month, with an allowance for errors of scribe, editor and
program (5-12 %, more for readings marked "?"). The logarithms are added along the text; the day numbers and the rulings
between months tie the entries together. The sum, weighted by how many dated diaries survive from each period (switch
this off with `--uniform`), gives the probability of each month. Words that the editor restored in [brackets] are never
used.

`pyswisseph` has no ready-made package for the newest Python versions: it installed with Python 3.12 and did not build with
Python 3.14. Everything else was tested with both.

The program code is under the MIT licence. `pyswisseph`, needed only for two optional programs, is under the AGPL.
