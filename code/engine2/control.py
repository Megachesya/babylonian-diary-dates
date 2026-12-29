"""Control of engine 2 on dated diaries. Half of them were used to tune the reading rules, half only for the test."""

import random
import re

import numpy as np

from . import parser, solver as s


def published_year(d):
    t = " ".join(d["traditionalReferences"]) + " " + d["description"]
    m = re.search(r"(?:AD \d |AD |no\.? ?|No\. )-(\d{2,3})\b", t)
    return -int(m[1]) if m else None


def adart_year(i):
    """Year of the edition: the months before about 20 March belong to the year before."""
    m = s.YMD[i, 1] + s.YMD[i, 2] / 31
    return s.YMD[i, 0] - (m < 3 + 20 / 31).astype(int)


def dated(records):
    """[(record, year)] of ADART I-III in the original order: first half for tuning, second half for the test."""
    D = []
    for d in sorted(records, key=lambda d: d["id"] + ".json"):
        ids = [r["id"] for r in d["references"]]
        if "#tr.en" in d["atf"] and published_year(d) is not None and "hunger2022astronomical" not in ids:
            D.append((d, published_year(d)))
    random.Random(20261224).shuffle(D)
    return D


def cut(d, rng, n=(10, 20)):
    """a random window of 10-20 lines"""
    ls = d["atf"].split("\n")
    idx = [i for i, l in enumerate(ls) if l.startswith("#tr.en")]
    k = rng.randint(*n)
    if len(idx) <= k:
        return d
    a = rng.randrange(len(idx) - k + 1)
    i0, i1 = idx[a], idx[a + k - 1]
    head = [l for l in ls[:i0] if l.startswith("@")][-1:]
    e = dict(d)
    e["atf"] = "\n".join(head + ls[i0 : i1 + 1])
    return e


def seed(name, rep):
    return rep * 1000003 + sum((i + 1) * ord(c) for i, c in enumerate(name))


def in_year(month, g):
    """Does a month that begins on this Julian date fall in the year of the edition (months I to XIII)?"""
    y, mo, d = month.rsplit("-", 2)
    t = int(y) + (int(mo) - 1 + int(d) / 31) / 12
    return g + 0.14 <= t <= g + 1.33


def date_one(obs, uniform=False):
    if not obs:
        return dict(n=0, year=None, p_year=0.0, p_month=0.0, month=None)
    T, _, _ = s.total(obs)
    q = s.post(T, np.full(s.M, 1 / s.M) if uniform else s.prior())
    i = int(np.argmax(q))
    Y = adart_year(np.arange(s.M))
    G = {}
    for a, b in zip(Y, q):
        G[int(a)] = G.get(int(a), 0) + float(b)
    y = max(G, key=G.get)
    return dict(n=len(obs), month=s.lab(i), p_month=float(q[i]), year=y, p_year=G[y])


def job(a):
    d, mode, rep = a
    if mode == "broken":
        d = cut(d, random.Random(seed(d["id"], rep)))
    o = date_one(parser.parse(d))
    T = published_year(d)
    o.update(id=d["id"], rep=rep, group="D", published_year=T)
    o["correct"] = None if o["month"] is None else in_year(o["month"], T)
    return o
