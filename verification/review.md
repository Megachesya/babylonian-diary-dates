# Review of the dates

This is the report of the check that decided which dates are kept. It was made by a separate run of the same kind of AI system (Claude) that had proposed the dates, with instructions to try to refute them. It is not an independent human review.

## How it was done

- New code from scratch: sky table (Swiss Ephemeris, every evening and morning), reading rules, scoring. The code of program 1 was not opened. This code is now `code/engine2`.
- The translations of all 33 candidates were read line by line and 350 entries written into a table before they were compared with the sky. Nothing restored in [brackets] was used. The proposed dates were already known at that moment, so there is a second, blind path: the parser of program 2 reads the same texts without any table.
- All 8,409 months from 720 to 41 BCE were scored for every fragment.

| Test | Result |
|---|---|
| Direct reading, same year as proposed | 33 of 33 (31 of 33 in the first run, before one reading rule was corrected: an entry directly before “the Nth” belongs to night N); probability ≥ 0.95 for 28, without the survival weighting for 26 |
| Blind reading by program 2 | same year for 28 of 33; where it reaches 0.95, 25 of 25 |
| Control: 609 random pieces of dated diaries not used for tuning | ≥ 0.95: 278 of 281 right; ≥ 0.99: 253 of 254; 0.90–0.95: only 18 of 23 |
| Control: 205 complete dated diaries not used for tuning | ≥ 0.95: 130 of 131 right |
| 40 random dated pieces (`blind_control_40.csv`): program 2 sees only the piece, program 1 the whole tablet | program 2 sure for 18, right 17; program 1 sure for 21, right 21; both sure 16, same year 15 |

**Conclusion on the method.** The threshold of 0.95 is honest; the band 0.90–0.95 is not (78 % right). A date below the threshold may only stand with a second witness. (BM 35752 was kept against this rule, with 0.93, because the rival years lack an evening Mercury that the text has; a strict count is 30.)

## Verdict

31 of 33 dates hold. The estimates for the single dates add up to 30.5 of 31.

**Withdrawn to “probable”**

- **BM 34729** (157 BCE), estimate 0.65. The sky gives 157 and 181 BCE nearly equal weight. In night 10 the text puts something “above Mars”; in 157 BCE the moon was below it. In night 11 something stands 3 cubits from a star in Virgo: in 157 BCE nothing was there, in 181 BCE it was Mars. The weather agrees with the dated BM 45731 on days 8–9 (clouds, south wind) but not on day 2.
- **BM 35822** (173 BCE), estimate 0.85. As the text stands only 0.34–0.75; 0.98 if “night 5?” is read as night 6. The text has “Antioch which is on the Sea”, attested in dated diaries only from 156 BCE.

**Disputed dates that were kept**

- **BM 31730** (210 BCE), 0.97. 14 of 15 entries agree. For night 15 the text has the moon “1 cubit behind β Capricorni”; computed, and in the dated BM 45608, it is 3 cubits in front. Mercury disappeared in Gemini on the 4th and there was a strong wind in night 8 in both. The conflict with “[Arsa]ces, king” is not settled.
- **BM 36778**, 0.97: 4 of 4 entries, the nearest rival 10,000 times weaker. **BM 46068**, 0.99. **BM 42818**, 0.95: in BM 45870 of the same month Venus stands under the next star a day or two later.
- Weakest of the 31 (0.95 each): BM 46007, BM 32554, BM 42818, BM 35752.

**Support found in the review**

- BM 36684: the editor’s restoration “[Can]cer” on the 14th does not fit; only “northern” is preserved. The moon stood at β Tauri, the “northern” star of the Chariot; with it the probability is 0.9999.
- BM 35126: “[…] King, ½ cubit” on the 14th is Mars at ρ Leonis, computed 0.5 cubit. The rival, 321 BCE, falls away because Mercury was not visible.
- BM 34182: rain before night 13 and on the 25th also in the dated BM 36889. BM 55564: first appearance of Venus on the 9th also in the dated BM 34671. BM 35479: “13°” in the translation is a slip, the transliteration has 8°; computed 6.9°.

## The eclipse records

- **BM 47631**: without the eclipse line, of 4,453 months (400–40 BCE) one passes the strict test, the month from 22 November 224 BCE. Predicted eclipse 71° after sunset, computed 71.0°. The number also stands, damaged, in ADART VI no. 15. The exact agreement is luck: half of all Babylonian predictions of solar eclipses miss by more than 2.3 hours (after Steele 1998).
- **BM 34182**: one month passes, from 2 February 227 BCE. Predicted 16° after sunrise, computed 17.3°.
- Background: a solar eclipse somewhere on Earth at the end of the month happens in 18.8 % of all months, within ±15° of the stated time in 1.6 %, within ±5° in 0.5 %.
- **BM 31990**: the date 21 August 255 BCE holds (95 %). An earlier claim that the record limits the clock error ΔT was withdrawn: it rested on restored words and on the visibility of Mercury at an altitude of 2°.

## Was any of them dated before?

In the eBL all 33 stand under “ADART IV, Undated Diaries” (pp. 97–550), with an empty date field. CDLI has no dates for 32 of them. The fragments do not occur in the joins published by Mitsuma. For BM 33887 the editor himself read “year 100+x, King? Antiochus?”. BM 35105 was joined in the eBL to BM 35477 on 11 December 2026, without a date. Not seen: the printed ADART IV and the book of van der Spek et al. 2025.

## Added when this package was made

- BM 35479 and its second copy BM 36724 share more than the sky: “8°” for night 13 of month V, the moon 2½ cubits low at β Tauri, mustard at 2 kur.
- Venus in BM 45870 was listed as a second witness of BM 42818. It is the same kind of evidence as the entries themselves and is no longer counted: 15 dates, not 16, have further support.
- All control runs and all 31 dates were recomputed with the published code in a new environment (`code/expected_output.txt`, `verification/control_*.csv`). They agree with the original runs; probabilities differ by at most 0.002, because the sky tables are now stored with a step of 0.0055°.
- **A correction.** The figures 246 of 248 and 359 of 359, quoted in our earlier notes for program 1, belong to a threshold on the probability of the *month*. The dates are accepted by the probability of the *year*; there the figures are 264 of 266 and 386 of 387, with one more error (BM 35629, published −291, found −257).
- For two declined entries of arXiv 2610.34297 with a small first group (Rm 719, BM 31730) our year is not in that group.
