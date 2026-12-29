"""Date a fragment of a Babylonian Astronomical Diary from the sky it records.

    python date_diary.py --ebl "BM 41497"                 text from the eBL (snapshot in the package, else live)
    python date_diary.py --atf my_fragment.atf            your own transliteration with #tr.en: lines
    python date_diary.py --text my_translation.txt        plain English translation, one line per line of the tablet
    python date_diary.py --records my_entries.csv         your own table of entries (see engine2/records.py)

Options:
    --fragment NAME    which piece to take from a table that holds several
    --from -400 --to -300   allow only these astronomical years (301 BCE = -300)
    --uniform          every month equally likely beforehand (default: weighted by how many dated diaries survive)
    --explain          compare every entry with the computed sky of the best month and of the best rival year
    --top N            number of months to print (default 8)
    --engine 1|2|both  default both; a table of entries can only be read by engine 2
    --json FILE        write the result as JSON
    --live             ignore the snapshot and ask the eBL

How to read the answer: a probability of the year of 0.95 or more was right 264 times out of 266 (engine 1) and
278 out of 281 (engine 2, broken texts) on dated diaries. Between 0.90 and 0.95 engine 2 was right only 18 times out
of 23, so treat such a date as a suggestion and look for a second witness.
"""

import argparse
import json
import os
import re

import numpy as np

from common import bce, get_fragment, nice


def text_to_atf(t):
    """Plain translation -> minimal ATF. A line of dashes is a ruling; '@reverse' starts the other side."""
    out, n = [], 0
    for line in t.splitlines():
        line = line.strip()
        if line.startswith("@"):
            out.append(line)
        elif re.fullmatch(r"[-_=–—]{3,}", line):
            out.append("$ single ruling")
        elif line and not line.startswith("//"):
            n += 1
            out += [f"{n}. x", "#tr.en: " + line]
    return "\n".join(out)


def babylonian(month):
    """approximate Babylonian month and Seleucid year (19-year cycle; year 1 SE begins 3 April 311 BCE)"""
    import engine1.solver as a

    labels = [a.label(m) for m in range(a.NM)]
    y0, m0, d0 = month.rsplit("-", 2)
    t = int(y0) * 365.25 + (int(m0) - 1) * 30.44 + int(d0)
    f = lambda q: (lambda y, m, d: int(y) * 365.25 + (int(m) - 1) * 30.44 + int(d))(*q.rsplit("-", 2))
    M = min(range(a.NM), key=lambda k: abs(f(labels[k]) - t))
    m = next(k for k in range(a.NM) if labels[k].startswith("-310-04"))
    length = lambda y: 13 if y % 19 in (1, 4, 7, 9, 12, 15, 18) else 12
    y = 1
    while m > M:
        y -= 1
        m -= length(y)
    while m + length(y) <= M:
        m += length(y)
        y += 1
    k = M - m + 1
    roman = "I II III IV V VI VII VIII IX X XI XII".split()
    if length(y) == 13 and y % 19 == 18:
        name = "VI2" if k == 7 else roman[k - 2 if k > 7 else k - 1]
    else:
        name = "XII2" if k == 13 else roman[k - 1]
    return (f"SE {y}, " if y >= 1 else "") + "month " + name + ("" if y >= -70 else " (±1)")


def summary(name, labels, years, logp, args, n):
    """posterior -> the answer of one engine"""
    lo, hi = args.year_from, args.year_to
    y = np.array([int(x.rsplit("-", 2)[0]) for x in labels])
    logp = np.where((y >= lo) & (y <= hi), logp, -np.inf)
    p = np.exp(logp - np.logaddexp.reduce(logp))
    G = {}
    for a, b in zip(years, p):
        G[int(a)] = G.get(int(a), 0.0) + float(b)
    order = np.argsort(-p)
    best = int(order[0])
    rival = next(int(i) for i in order if years[i] != years[best])
    return dict(
        engine=name,
        entries=n,
        months=[dict(begins=labels[i].lstrip("+"), p=round(float(p[i]), 4)) for i in order[: args.top]],
        year=int(years[best]),
        p_year=round(G[int(years[best])], 4),
        second_year=int(years[rival]),
        p_second_year=round(G[int(years[rival])], 4),
        best=best,
        rival=rival,
    )


def engine_one(atf, args):
    if args.uniform:
        os.environ["NOPRIOR"] = "1"
    from engine1 import solver as a
    from engine1.control import BY

    r = a.solve(atf)
    if not r:
        return None
    return summary("engine 1", [a.label(m) for m in range(a.NM)], BY, r["post"], args, r["ne"])


def engine_two(obs, args):
    from engine2 import solver as b
    from engine2.control import adart_year

    if not obs:
        return None
    T, main, _ = b.total(obs)
    q = b.post(T, np.full(b.M, 1 / b.M) if args.uniform else b.prior())
    # name the month of the first section that has an entry (a section without entries may stand before it)
    first = min(o["seg"] + o["sub"] for o in obs if o["side"] == main)
    i = np.minimum(np.arange(b.M) + first, b.M - 1)
    return summary("engine 2", [b.lab(k) for k in i], adart_year(i), np.log(q + 1e-300), args, len(obs))


def explain(obs, r):
    from engine2.residuals import compare
    from engine2 import solver as b

    for title, m in (("best month", r["best"]), ("best month of the strongest rival year", r["rival"])):
        C = compare(obs, m)
        months = sorted({c["month"] for c in C}, key=lambda x: [b.lab(k) for k in range(b.M)].index(x))
        print(f"\n   Entry by entry, {title} (months beginning {', '.join(nice(x) for x in months)}):")
        print("     ln L | night | entry -> computed")
        for o, c in zip(obs, C):
            r = o.get("row") or {}
            words = [r.get(k) or "" for k in ("body", "distance_cubits", "relation", "target", "event", "direction")]
            words[1] += " cubits" if words[1] else ""
            words += [r.get(k) or "" for k in ("sign", "interval", "value")]
            t = o.get("txt") or f"[{r.get('kind')}] " + " ".join(words)
            print(f"    {c['lnL']:+5.1f} | {c['night']:>3} | {' '.join(t.split())[:80]} -> {c['text']}")


def show(r, top):
    print(f"\n{r['engine']}: {r['entries']} entries read")
    for m in r["months"]:
        if m["p"] >= 0.0005 or m is r["months"][0]:
            print(f"   month beginning in the evening of {nice(m['begins']):>17}   p = {m['p']:.4f}   {babylonian(m['begins'])}")
    print(f"   year (spring to spring) {bce(r['year'])}/{bce(r['year'] + 1)}: p = {r['p_year']:.4f};", end=" ")
    print(f"next best {bce(r['second_year'])}: {r['p_second_year']:.4f}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group(required=True)
    for k in ("ebl", "atf", "text", "records"):
        src.add_argument("--" + k)
    ap.add_argument("--fragment")
    ap.add_argument("--from", dest="year_from", type=int, default=-720)
    ap.add_argument("--to", dest="year_to", type=int, default=-40)
    ap.add_argument("--uniform", action="store_true")
    ap.add_argument("--explain", action="store_true")
    ap.add_argument("--top", type=int, default=8)
    ap.add_argument("--engine", choices=("1", "2", "both"), default="both")
    ap.add_argument("--json")
    ap.add_argument("--live", action="store_true")
    args = ap.parse_args()

    atf = None
    if args.records:
        from engine2.records import load

        T = load(args.records, args.fragment)
        if len(T) > 1:
            raise SystemExit("the table holds several pieces, choose one with --fragment: " + ", ".join(T))
        name, obs = next(iter(T.items()))
        where = os.path.basename(args.records)
        if args.engine == "1":
            raise SystemExit("engine 1 reads translations only")
    else:
        if args.ebl:
            d, where = get_fragment(args.ebl, args.live)
            name, atf = d["id"].replace(".", " ", 1), d["atf"]
        else:
            where = os.path.basename(args.atf or args.text)
            atf = open(args.atf or args.text, encoding="utf-8-sig").read()
            name = args.fragment or "your fragment"
            if args.text:
                atf = text_to_atf(atf)
        if "#tr.en" not in atf:
            raise SystemExit("no English translation (#tr.en: lines) in this text; use --text or --records")
        from engine2.parser import parse

        obs = parse(dict(atf=atf))

    print(f"{name}   [{where}]")
    res = []
    if atf and args.engine in ("1", "both"):
        res.append(engine_one(atf, args))
    if args.engine in ("2", "both"):
        res.append(engine_two(obs, args))
    if not any(res):
        raise SystemExit("no astronomical entry could be read from this text")
    for r in res:
        if r:
            show(r, args.top)
        else:
            print("\none engine found no entry it can use")
    r = [x for x in res if x]
    if len(r) == 2:
        same = r[0]["year"] == r[1]["year"]
        ok = same and max(x["p_year"] for x in r) >= 0.95
        print("\nThe two engines", "agree on the year." if same else "DISAGREE: do not use this date without other evidence.")
        if same and not ok:
            print("Neither engine reaches 0.95: a suggestion, not a date.")
    elif r[0]["p_year"] < 0.95:
        print("\nBelow 0.95: a suggestion, not a date.")
    if args.explain and args.engine != "1" and res[-1]:
        explain(obs, res[-1])
    if args.json:
        for x in r:
            x.pop("best"), x.pop("rival")
        json.dump(dict(fragment=name, source=where, results=r), open(args.json, "w", encoding="utf8"), indent=1)


if __name__ == "__main__":
    main()
