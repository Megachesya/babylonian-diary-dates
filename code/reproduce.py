"""Recompute the 31 dates of data/dates.csv from the two independent readings and compare.

    python reproduce.py              the table
    python reproduce.py --explain    every entry against the best month and the strongest rival, for all 31

Engine 2 uses the entries of data/records.csv, read line by line without the parser, engine 1 reads the translations of the
eBL by itself. The time of the predicted eclipses on BM 47631 and BM 34182 is not among those entries.
"""

import csv
import os
import sys

import numpy as np

from common import HERE, bce, get_fragment, nice

DATA = os.path.join(HERE, "..", "data")


def days(label):
    y, m, d = label.lstrip("+").rsplit("-", 2)
    return int(y) * 365.25 + int(m) * 30.44 + int(d)


def main():
    from engine1.control import date_one as one
    from engine2 import records, solver as s
    from engine2.control import adart_year

    explain = "--explain" in sys.argv
    table = list(csv.DictReader(open(os.path.join(DATA, "dates.csv"), encoding="utf8")))
    hand = records.load(os.path.join(DATA, "records.csv"))
    Y = adart_year(np.arange(s.M))
    same = strong = 0
    if not explain:
        print(f"{'fragment':10} {'published here':>18} | entries of records.csv: n, p(year), next year, p | engine 1: n, year, p(year)")
    for r in table:
        obs = hand[r["fragment"]]
        T, _, _ = s.total(obs)
        p = s.post(T, s.prior())
        if explain:
            from date_diary import explain as show

            best = int(np.argmax(p))
            rival = int(np.argmax(np.where(Y == Y[best], -np.inf, p)))
            print(f"\n===== {r['fragment']}: {nice(r['month_begins_julian_evening'])}, {r['babylonian_date']}")
            show(obs, dict(best=best, rival=rival))
            continue
        G = {int(y): float(p[Y == y].sum()) for y in set(Y.tolist())}
        order = sorted(G, key=lambda y: -G[y])
        e = one(get_fragment(r["fragment"])[0]["atf"])
        want = int(r["babylonian_year_astronomical"])
        ok = order[0] == want and e["year"] == want
        same += ok
        strong += max(G[order[0]], e["p_year"]) >= 0.95
        print(
            f"{r['fragment']:10} {nice(r['month_begins_julian_evening']):>18} | {len(obs):2d}  {G[order[0]]:.4f}  "
            f"{bce(order[1]):>7} {G[order[1]]:.4f} | {e['n']:2d} {bce(e['year']):>8} {e['p_year']:.4f}  {'ok' if ok else 'DIFFERENT'}"
        )
    if explain:
        return
    print(f"\n{same} of {len(table)}: both readings give the year of data/dates.csv; at least one of them reaches 0.95 for {strong}")


if __name__ == "__main__":
    main()
