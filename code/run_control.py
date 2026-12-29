"""Blind control: date diaries whose date is known, and count how often the programs are right.

    python run_control.py quick        60 dated diaries, both engines                    (about 2 min)
    python run_control.py engine1      D whole, D broken x4, A+S, U shuffled x2           (about 15 min on 4 cores)
    python run_control.py engine2      test half: whole, broken x3                        (about 5 min on 4 cores)

The programs never see the published year; words restored in [brackets] are dropped before reading.
Rows go to output/control_*.csv, the calibration tables to the screen.
"""

import csv
import os
import sys
from multiprocessing import Pool

from common import HERE, snapshot

OUT = os.path.join(HERE, "output")
BINS = ((0.99, 1.01), (0.95, 0.99), (0.9, 0.95), (0.8, 0.9), (0.6, 0.8), (0.0, 0.6))


def save(name, rows):
    os.makedirs(OUT, exist_ok=True)
    cols = ["id", "rep", "group", "published_year", "n", "month", "p_month", "year", "p_year", "correct"]
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: (round(v, 5) if isinstance(v, float) else v) for k, v in r.items()})


def table(title, rows):
    rows = [r for r in rows if r["n"] and r["correct"] is not None]
    print(f"\n{title}: {len(rows)} texts with at least one entry")
    for lo, hi in BINS:
        x = [r for r in rows if lo <= r["p_year"] < hi]
        print(f"   probability of the year {lo:4.2f}-{min(hi, 1):4.2f}: right {sum(r['correct'] for r in x):4d} of {len(x):4d}")
    x = [r for r in rows if r["p_year"] >= 0.95]
    print(f"   >= 0.95 together: right {sum(r['correct'] for r in x)} of {len(x)}")
    for r in x:
        if not r["correct"]:
            print(f"      wrong: {r['id']} published {r['published_year']}, found {r['month']} (p = {r['p_year']:.3f})")


def run(job, jobs, procs):
    with Pool(procs) as p:
        return p.map(job, jobs, chunksize=4)


def main(what, procs):
    recs = [d for d in snapshot().values() if "#tr.en" in d["atf"]]
    if what in ("engine1", "quick"):
        from engine1 import control as c1

        G = {}
        for d in recs:
            G.setdefault(c1.cat(d)[0], []).append(d)
        D = sorted(G["D"], key=lambda d: d["id"])
        if what == "quick":
            table("Engine 1, 60 dated diaries", run(c1.job, [(d, "whole", None) for d in D[::7][:60]], procs))
        else:
            r = run(c1.job, [(d, "whole", None) for d in D], procs)
            save("control_engine1_dated.csv", r)
            table("Engine 1, dated diaries (reading rules tuned on them)", r)
            r = run(c1.job, [(d, "whole", None) for d in G["A"] + G["S"]], procs)
            save("control_engine1_addenda.csv", r)
            table("Engine 1, Addenda of ADART IV and van der Spek 2025 (never used for tuning)", r)
            r = run(c1.job, [(d, "broken", k) for d in D for k in range(4)], procs)
            save("control_engine1_broken.csv", r)
            table("Engine 1, dated diaries broken to the size of a fragment", r)
            r = run(c1.job, [(d, "shuffled", k) for d in G["U"] for k in range(2)], procs)
            save("control_engine1_shuffled.csv", r)
            n = [x for x in r if x["n"]]
            x = [x for x in n if x["p_year"] >= 0.95]
            print(f"\nEngine 1, undated fragments with random stars and signs: {len(x)} of {len(n)} reach 0.95")
            for y in x:
                print(f"      {y['id']} -> {y['month']}")
    if what in ("engine2", "quick"):
        from engine2 import control as c2

        D = c2.dated(recs)
        T = [d for d, _ in D[len(D) // 2 :]]
        if what == "quick":
            table("Engine 2, 60 dated diaries", run(c2.job, [(d, "whole", 0) for d in T[:60]], procs))
        else:
            r = run(c2.job, [(d, "whole", 0) for d in T], procs)
            save("control_engine2_dated.csv", r)
            table("Engine 2, test half of the dated diaries", r)
            r = run(c2.job, [(d, "broken", k) for d in T for k in range(3)], procs)
            save("control_engine2_broken.csv", r)
            table("Engine 2, test half broken to 10-20 lines", r)


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("quick", "engine1", "engine2"):
        raise SystemExit(__doc__)
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 4)
