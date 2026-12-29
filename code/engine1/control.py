"""Control of engine 1 on diaries whose date is known from the edition.

Groups (from the eBL references):
  D  dated in ADART I-III: the reading rules were tuned on these;
  A  "Addenda" of ADART IV (pp. 6-91), dated by H. Hunger himself: never used for tuning;
  S  "undated" pieces of ADART IV that van der Spek et al. (2025) dated: never used for tuning;
  U  the undated diaries of ADART IV, p. 95 and after: these are searched;
  X  other diaries without a number.
"""

import random
import re

import numpy as np

from . import parser as par
from .solver import label, mY, solve

BY = np.floor(mY - 0.222).astype(int)  # Babylonian year (from April), astronomical count
SEED = "/data/dnevniki/raw/ebl/f/%s.json%s"  # the original random seeds, kept so that the same windows come out


def truth(d):
    """The year in the edition: 'no. -381' in the eBL references or description."""
    s = " ".join(d.get("traditionalReferences") or []) + " " + (d["publication"] or "") + " " + d["description"]
    s += " ".join(r["pages"] or "" for r in d["references"])
    m = re.search(r"(?:AD \d |no\.? ?|No\. )-(\d{2,3})\b", s)
    return -int(m[1]) if m else None


def cat(d):
    ref = {r["id"]: r for r in d["references"]}
    u = ref.get("hunger2022astronomical")
    T = truth(d)
    if u is None:
        return ("D", T) if T is not None else ("X", None)
    pg = min(
        [
            int(x)
            for r in d["references"]
            if r["id"] == "hunger2022astronomical"
            for x in re.findall(r"\d+", r["pages"] or "")
        ]
        or [999]
    )
    o = [re.search(r"Addenda: no\. -(\d+)", r["notes"] or "") for r in d["references"] if r["id"] == "RN698"]
    o = [int(m[1]) for m in o if m]
    if pg < 95:
        return "A", (-o[0] if o else (T if T is not None else None))
    sp = [r["notes"] or "" for r in d["references"] if r["id"] == "vanderspek2025babylonian"]
    m = re.search(r"Diary -(\d+)", " ".join(sp))
    if m:
        return "S", -int(m[1])
    return "U", (T if T is not None else None)


def cut(atf, rnd):
    """break a dated diary: a random window of lines and of line width, the size of an undated fragment"""
    L = atf.split("\n")
    tr = [i for i, l in enumerate(L) if l.startswith("#tr.en")]
    n = min(len(tr), max(4, int(rnd.gauss(13, 6))))
    two = rnd.random() < 0.5 and "@reverse" in atf
    w = rnd.uniform(0.35, 1.0)
    o = rnd.uniform(0, 1 - w)
    if two:
        rv = [i for i, l in enumerate(L) if l.startswith("@reverse")][0]
        a = [i for i in tr if i < rv]
        b = [i for i in tr if i > rv]
        n1 = max(2, n // 2)
        s1 = rnd.randrange(max(1, len(a) - n1 + 1))
        s2 = max(0, min(len(b) - n1, len(b) - n1 - s1 + rnd.randrange(-2, 3)))
        keep = set(a[s1 : s1 + n1]) | set(b[s2 : s2 + n1])
    else:
        s1 = rnd.randrange(len(tr) - n + 1)
        keep = set(tr[s1 : s1 + n])
    out = []
    for i, l in enumerate(L):
        if l.startswith("@") or (l.startswith("$") and "rul" in l and any(j in keep for j in range(i - 3, i + 4))):
            out.append(l)
        elif i in keep:
            h, t = l.split(":", 1)
            t = t.strip()
            a = int(o * len(t))
            b = int((o + w) * len(t))
            while 0 < a < len(t) and t[a] != " ":
                a += 1
            while b < len(t) and t[b] != " ":
                b += 1
            q = t[a:b]
            pre = "[…] " if a > 0 else ""
            dep = t[:a].count("[") - t[:a].count("]")
            out.append(h + ": " + pre + ("[" if dep > 0 else "") + q + (" […]" if b < len(t) else ""))
    return "\n".join(out)


def shuffle(atf, rnd):
    """negative control: the stars and signs of a fragment are replaced by random ones"""
    X = re.compile(
        r"(\b\d{1,2}(?=(?:st|nd|rd|th)\b))|([α-ωϑ] (?:"
        + "|".join(c.capitalize() for c in par.CON)
        + r"))|(\b(?:"
        + "|".join(c.capitalize() for c in par.SG)
        + r")\b)"
    )
    L = atf.split("\n")
    T = [i for i, l in enumerate(L) if l.startswith("#tr.en")]
    pool = {1: [], 2: [], 3: []}
    for i in T:
        for m in X.finditer(L[i]):
            pool[m.lastindex].append(m[0])
    pool[1] = sorted(pool[1], key=int)  # the days stay in order
    sh = rnd.randrange(3, 27)
    rnd.shuffle(pool[2])
    pool[3] = [rnd.choice([c.capitalize() for c in par.SG]) for _ in pool[3]]
    st = [
        "η Piscium",
        "β Arietis",
        "α Arietis",
        "η Tauri",
        "α Tauri",
        "β Tauri",
        "ζ Tauri",
        "η Geminorum",
        "γ Geminorum",
        "α Geminorum",
        "β Geminorum",
        "δ Cancri",
        "ε Leonis",
        "α Leonis",
        "ρ Leonis",
        "θ Leonis",
        "β Virginis",
        "γ Virginis",
        "α Virginis",
        "α Librae",
        "β Librae",
        "δ Scorpii",
        "β Scorpii",
        "α Scorpii",
        "θ Ophiuchi",
        "β Capricorni",
        "δ Capricorni",
    ]
    pool[2] = [rnd.choice(st) for _ in pool[2]]
    it = {k: iter(v) for k, v in pool.items()}

    def r(m):
        k = m.lastindex
        m0 = m[0]
        if k == 1:
            return m0
        return next(it[k], m0)

    for i in T:
        L[i] = X.sub(r, L[i])
    return "\n".join(L)


def date_one(atf):
    """Answer of the engine for one text: month, year, probabilities."""
    r = solve(atf)
    if not r:
        return dict(n=0, year=None, p_year=0.0, p_month=0.0, month=None)
    P = np.exp(r["post"])
    t0 = int(r["top"][0])
    y = int(BY[t0])
    return dict(n=r["ne"], month=label(t0), p_month=float(P[t0]), year=y, p_year=float(P[BY == y].sum()))


def job(a):
    """a = (record, mode, repetition); mode: whole | broken | shuffled"""
    d, mode, rep = a
    c, T = cat(d)
    atf = d["atf"]
    if mode != "whole":
        atf = (cut if mode == "broken" else shuffle)(atf, random.Random(SEED % (d["id"], rep)))
    o = date_one(atf)
    o.update(id=d["id"], rep=rep, group=c, published_year=T)
    o["correct"] = None if T is None or o["year"] is None else o["year"] == T
    return o
