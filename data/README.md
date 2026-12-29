# Data dictionary

All files: CSV, UTF-8, comma, one header line. Years: *astronomical* (1 BCE = 0, 301 BCE = −300) or *BCE*. Calendar dates are Julian, written year-month-day with an astronomical year (−300-10-05 = 5 October 301 BCE). A Babylonian day begins at sunset; “evening” dates name the civil day on whose evening it begins. 1 cubit = 24 fingers = 2.25° here. “Computed” means the Swiss Ephemeris (Moshier), checked against JPL DE441. Licence: CC BY-NC-SA 4.0, because the readings come from the eBL.

## dates.csv: the 31 proposed dates

| Column | Meaning |
|---|---|
| fragment, edition, ebl, cdli | museum number, page of ADART IV, links |
| babylonian_date | regnal or Seleucid Era (SE) year and month(s); Roman numerals are Babylonian months |
| year_bce, year_astronomical, julian_month | Julian year and month in which that Babylonian month begins (the first one, if a range is given) |
| month_begins_julian_evening | its computed first evening (new crescent), ± 1 day |
| first_day_from_entries_julian_evening | the same, moved by a day where the entries ask for it |
| all_months_on_fragment | first evenings of all months recognised on the piece; BM 35479 begins one month earlier than its main date, and BM 33887 also has lines of the month before |
| babylonian_year_astronomical | the year that begins in spring, as used in ADART numbers (no. −300) |
| our_estimate | our estimate that the date is right, all evidence together; not a computed probability |
| review_verdict | result of the review (`verification/review.md`) |
| entries_read | astronomical entries read directly from the translation, line by line |
| entries_that_agree_computed | entries marked “yes” in `records.csv` |
| entries_that_agree_review | the count given in the review |
| p_year_direct | probability of the Babylonian year from those entries (program 2) |
| p_year_direct_uniform_prior | the same without weighting by the survival of dated diaries |
| second_candidate_month, second_candidate_lnL_gap, second_candidate_p | best month of the strongest other year by likelihood; difference in ln likelihood; probability of the second most probable year (with the survival weighting this can be a different year) |
| engine1_entries, engine1_month, engine1_p_month, engine1_p_year, engine1_second_year, engine1_second_p | program 1, reading the translation by itself |
| engine2_auto_entries, engine2_auto_month, engine2_auto_p_year | program 2, reading the translation by itself |
| both_automatic_readings_agree | whether these two give the same year |
| further_support_type, further_support | support besides the entries scored: second copy, proposed join, dated diary of the same month, eclipse, words of the text |
| support_not_used_by_the_programs | “yes” (10 fragments) or “partly” (5), with the reason where it needs one; empty if there is no support |
| what_speaks_against | entries that do not fit, restorations that contradict, few entries |
| arxiv_2610_34297_claim, arxiv_top_group_years, our_year_in_their_top_group | “ranked” or “decline” in that preprint, size of its first group, whether our year is in it (empty if the group is all or nearly all years) |
| ebl_date_field_24_dec_2026 | state of the date field in the eBL on that day |

## records.csv: every entry used (336)

`fragment, entry, section, line, transliteration, translation`: where it stands. *section* is the surface (a, b …) and the number of the month on it (0, 1 …). Notes in [our reading …] are ours.
`day_from … uncertain`: the entry as it was scored; the same columns that `code/date_diary.py --records` reads, explained in `code/engine2/records.py`.

| Column | Meaning |
|---|---|
| month_begins_julian_evening, night_used, julian_evening | month, night and Julian date at which the entry is compared; for an entry whose day is broken, the best night in the possible range |
| computed | what stood there |
| computed_value, stated_minus_computed, unit | the number that corresponds to the text, and text minus computation; cubits, degrees, degrees of time or days |
| east_cubits, north_cubits | body minus star or planet: positive = east (“behind”), north (“above”) |
| ln_likelihood_ratio | natural logarithm of (this month / average month) for this entry |
| agrees | yes: ≥ 0.25; weak: between −0.25 and 0.25; no: below −0.25. Where the name of the body is lost (`body = ?`), the Moon is assumed to be far more likely than a planet, so an entry can count as “no” although a planet fits the numbers (BM 46007, line 2') |

## weather_prices.csv: the “earthly” lines of the dated fragments (257)

`line, translation, transliteration`; `month_begins_julian_evening, babylonian_date` (the date of the fragment); `days_named_in_line` (N14 = night of the 14th, D14 = the 14th, daytime); `day_carried_over_from_line_above`; `julian_date_from, julian_date_to` (range of the days named, ± 1 day; prices and river levels refer to longer periods); `topics` (rain, wind, price, river_level, …; found by key words). BM 35819 and BM 42818 have no such lines. `note`: “month not determined” where a section has no astronomical entry.

## prices.csv: prices converted (54)

| Column | Meaning |
|---|---|
| fragment, line, ebl | where the price stands |
| babylonian_year_astronomical, babylonian_month, month_begins_julian_evening, year_bce | the month of the line |
| commodity | as named in the line; “broken off” if the name is lost |
| text | the price as translated in the eBL |
| amount_for_1_shekel, unit | converted: qa (about 1 litre; 1 kur = 5 pān = 30 sūt = 180 qa) or minas of wool for one shekel of silver |
| text_damaged_next_to_number | yes: treat the number as a lower limit or a guess |
| month_in_published_table, published_value_same_commodity | whether van Leeuwen, van Zanden and van der Spek 2025 (doi:10.34894/VJZ5Z9) have an entry for that time, and their value converted to the same unit. Their table counts by Julian months and by years BCE with a minus sign (−145 = 145 BCE, not the astronomical year); we looked up every Julian month in which at least ten days of the Babylonian month fall |

The reading of their years and months was checked on dated diaries: for BM 34609 (ADART III no. −144) the text has barley at 66 qa and wool at 2½ minas in months VI and VII, and the table has 66 to 67 qa and 2½ minas under −145, months 8 to 10. For BM 35479, month V, the text has mustard at 2 kur (360 qa), as the table has for August 157 BCE; that value is evidently taken from the second copy, BM 36724. For BM 45798 the text has barley at 90 qa in a month that began on 21 June 123 BCE; the table has 90 qa for June, evidently from the dated neighbour BM 45645, and nothing for July.

## eclipses.csv: eclipse records on four fragments

| Column | Meaning |
|---|---|
| fragment, line, babylonian_date, ebl | where the record stands and the date of the month |
| event | kind of eclipse; predicted or observed |
| transliteration, what_is_preserved | text, and which words are preserved or restored |
| stated | the time or circumstances given in the text |
| computed_date_julian, computed_de441, computed_swiss_ephemeris | the eclipse, computed in two ways; the times refer to the middle of the eclipse on Earth |
| used_for_the_date | whether the programs used the record |
| background | how often such a match would occur by chance |
| second_witness | other texts or entries that agree |
| our_estimate_of_the_date | our estimate that the date of the fragment is right |
| caution | what the record does not show |

BM 31990 is not among the 31 dates. Recompute with `code/eclipses.py`.

## duplicates.csv: BM 41497 with BM 40079, BM 32334 with BM 40099

`undated_fragment, dated_fragment, month, when`; then line, transliteration and translation on the undated piece (`…_undated`) and on the dated one (`…_dated`); `comparison` (agrees, nearly, different, …) and `remark`. Lines that differ are included.

## comparison_arxiv_2610_34297.csv

The preprint of Carrit Delgado Pinheiro et al. for the 28 fragments that we found in their table under the same number.

| Column | Meaning |
|---|---|
| their_entry | museum number as written in their table |
| their_claim | “ranked” (they give candidate years) or “decline” |
| their_strict_set_size | number of years that contradict none of their clauses (strict_count) |
| their_first_group_size, their_first_group_years | years tied at the top of their ranking (listed if at most 140) |
| our_babylonian_year_astronomical, our_year_in_their_first_group | our year; whether it is among them |
| nearest_year_of_their_first_group | the nearest one if it is not |
| their_testable_clauses | number of clauses they could test |

## rejected.csv: withdrawn, probable, rejected, already known (20)

| Column | Meaning |
|---|---|
| status | probable; see https://github.com/Megachesya/alexander-331bc; undecided; already known; rejected |
| best_month_begins_julian_evening, year_bce | best month of program 1 (for BM 46066 the month we prefer) |
| engine1_p_year, engine1_second_year_astronomical | program 1: probability of that year, next best year |
| engine2_auto_month, engine2_auto_p_year | program 2, reading the translation by itself |
| our_estimate | only where the review gave one |
| reason | why the date is not among the 31 |
| fragment, edition, ebl | museum number, page of ADART IV, link |
