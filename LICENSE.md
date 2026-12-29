# Licences

| Part | Licence | Rights holder |
|---|---|---|
| `code/*.py`, `code/engine1/`, `code/engine2/`, `code/*.sh`, `code/examples/my_entries.csv` | MIT (text below) | Megachesya |
| `README*.md`, `figures/fig1*`, `fig2*`, `fig4*`, `verification/*.md` | CC BY 4.0, https://creativecommons.org/licenses/by/4.0/ | Megachesya |
| `article/` | as a whole CC BY-NC-SA 4.0, because it quotes eBL texts and shows fig. 3; our own words also under CC BY 4.0 | Megachesya; quotations: eBL; photographs: © The Trustees of the British Museum |
| `data/*.csv`, `documents/tablets/`, `verification/entry_by_entry.txt`, `code/examples/fragment_translation.txt` | CC BY-NC-SA 4.0, https://creativecommons.org/licenses/by-nc-sa/4.0/ | contain transliterations and translations of the electronic Babylonian Library (eBL); our additions under the same licence |
| `code/resources/ebl_diaries_2026-12-24.jsonl.xz` | CC BY-NC-SA 4.0 | electronic Babylonian Library, www.ebl.lmu.de; the editors named there (H. Hunger, A. J. Sachs and others). Reduced to the fields that the programs need |
| `figures/fig3*` | CC BY-NC-SA 4.0 | photographs © The Trustees of the British Museum, from the eBL; modified (cropped, resized, labelled) |
| `code/resources/bright_stars_zodiac.txt` | public data | Bright Star Catalogue, 5th revised edition (Hoffleit and Warren 1991), lines of the zodiacal constellations |
| `code/sky/*.xz` | CC BY 4.0 | computed by us with the Swiss Ephemeris |
| `data/comparison_arxiv_2610_34297.csv` | CC BY 4.0 for the quoted columns | Carrit Delgado Pinheiro et al. 2026, github.com/tingyuansen/Babylonian_Dating |

`build_sky.py` and `eclipses.py` import `pyswisseph`, which is under the AGPL (or a commercial licence of Astrodienst). It is not part of this package and is not needed for dating.

## MIT licence (programs)

Copyright (c) 2026 Megachesya

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
