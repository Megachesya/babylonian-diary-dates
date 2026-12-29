# Dates for 31 undated Babylonian Astronomical Diaries, and a program that dates others

> **Status.** This work was done by an AI system (Claude, Anthropic) under the direction of the repository owner (Megachesya, independent researcher). No specialist has checked it. These are proposals. Corrections are very welcome: https://github.com/Megachesya/babylonian-diary-dates/issues

**What we suggest.** Thirty-one fragments that were published in 2022 without a date (Hunger, ADART IV, “Undated Diaries”) can be given a month and a year between 376 and 103 BCE from the sky they record. Fifteen of the dates have further support: a second copy, a proposed join, a dated diary of the same month, a predicted eclipse (for ten of them neither program used it; for five a part of it was used by a program or is the same astronomy). The program that found them, its measured error rate and every entry it used are here, so that you can check these dates or date your own fragment.

**How sure is it.** On dated diaries, answers with a probability of 0.95 or more were right in 264 of 266 cases (program 1) and, on broken texts kept out of the tuning, in 278 of 281 (program 2, written separately as a check). Our estimates for the 31 dates add up to 30.5: expect one of them to be wrong. These are proposals. No museum, editor or other specialist has confirmed them.

## Look first

1. `article/article-en.pdf`: seven pages; Table 2 lists the dates; section 8 lists what does not fit.
2. `data/dates.csv`: one row per fragment, with the second candidate and what speaks against the date.
3. `documents/README.md`: transliteration and translation of each fragment, line by line, next to the computed sky.
4. A check that takes one minute: open https://www.ebl.lmu.de/library/BM.41497 (undated) and https://www.ebl.lmu.de/library/BM.40079 (dated, Seleucid Era 11). Compare night 14 (thunderstorm), night 16 (“10°”) and the rainbow before night 23.

## Repeat it, or date your own fragment

```
cd code
python -m venv venv && . venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt                 # numpy, pyerfa
python date_diary.py --ebl "BM 41497" --explain # a fragment of the eBL
python date_diary.py --text my_translation.txt  # your own text
python date_diary.py --records my_entries.csv   # your own table of entries
python reproduce.py                             # all 31 dates, half a minute
```

No network is needed: the diary corpus and the sky table are included. See `code/README.md`.

## Folders

| Folder | Contents |
|---|---|
| `article/` | the note in English (docx, pdf) and Russian (docx) |
| `data/` | tables; `data/README.md` explains every column |
| `code/` | the programs, the sky table, the corpus snapshot, the output of a clean run |
| `documents/` | the texts line by line; `sources.csv`: everything used, with links and licences |
| `figures/` | figures and photographs, with `CREDITS.csv` |
| `verification/` | the review of the dates, the control runs, every entry against the best month and its strongest rival |

## What speaks against it

- 35 of the 336 entries do not fit the proposed months, 9 fit weakly. They are marked in `data/records.csv`.
- BM 31730: the editor restored “[Arsa]ces, king”, which contradicts our date (210 BCE).
- BM 46068: a date for this fragment has been tried before; see the re-check note in `verification/`.
- BM 35752, BM 46007, BM 32554 and BM 42818 are the weakest. BM 35752 does not reach 0.95 in any reading and has no other support: count 30 dates if you want to be strict.
- For Rm 719 and BM 31730 our year is not in the first group of arXiv 2610.34297 (`data/comparison_arxiv_2610_34297.csv`).
- Two dates were withdrawn in the review; eighteen more answers are listed as probable, rejected, or already known in `data/rejected.csv`.

## What we did not check

- The printed comments in ADART IV and the full text of the book of van der Spek, Finkel, Pirngruber and Stevens (2025). On 25 December that book was only searched by museum number (Google Books snippets): we saw no date there for these 31. Some of the dates may still have been proposed or excluded in one of these.
- The clay. We worked from the transliterations and translations of the eBL and looked at photographs only in a few cases.
- The proposed joins have not been tried on the objects (see the package on joins, https://github.com/Megachesya/babylonian-diary-joins).
- BM 37037 and BM 35112 (we suggest August 331 BCE, against the published "297 BCE?" for BM 37037) are treated in a separate package, https://github.com/Megachesya/alexander-331bc.

We found no earlier publication of these dates (searched on 24 December 2026: the live eBL records, CDLI, the data of arXiv 2610.34297, GitHub, the web).

## Earlier work
Dating diaries from the sky is how these texts have long been dated. R. J. van der Spek with T. de Jong and H. Hunger dated nineteen fragments and found four joins (WAW 44, 2025, p. xv); Hunger thanks de Jong and F. R. Stephenson in ADART IV for dating a number of tablets; Pinheiro et al. 2026 date diaries by program (arXiv:2610.34297); the ERC project RECC works with the program CuneiDate (https://cordis.europa.eu/project/id/101171038).

The fifteen supports mentioned above include our own proposed joins, which nobody has verified. Seven fragments are both here and in the joins list, so the two lists must not be added up. The two programs and the review are the work of the same AI system, so they are not independent checks. See `verification/recheck-2026-12-25.md`.

## Who made this

The analysis, the programs, the reading of the entries, the review and the drafts were made by Claude, an AI system of Anthropic. A human, Megachesya, set the task and is responsible for the publication.

## Cite

Megachesya (2026). *Dates for 31 undated Babylonian Astronomical Diaries from the sky they record, and a program that dates others.* https://github.com/Megachesya/babylonian-diary-dates. See `CITATION.cff`. Please cite the eBL and ADART IV for the texts.

## Licences

Texts, photographs and tables with readings: CC BY-NC-SA 4.0 (from the eBL and the British Museum). Our text and figures: CC BY 4.0. Programs: MIT. Details in `LICENSE.md`.
