"""Engine 1, step 2: score every lunar month from 720 to 40 BCE against the entries of a fragment.

Each entry gives a likelihood ratio (this month against the average month), with a 7 % allowance for
error, 40 % when the editor put a question mark. The nights of a section are treated as a chain, so an
entry whose day number is lost still counts. Sections are linked: after a ruling usually the next month.
"""

import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
import json
import re
import erfa
import warnings

warnings.filterwarnings("ignore")
from common import load_sky, jd_to_julian, RESOURCES
from .parser import parse, PL, norm

z = load_sky("engine1.xz")
z["speed"][..., 1] *= 5  # the Moon is stored with a coarser step
A = np.concatenate([z["lon"][..., None], z["lat"][..., None], z["speed"][..., None]], axis=-1).astype(np.float32)
J0 = int(z["J0"])
S = J0 + np.arange(len(A))[:, None] + z["S"].astype(float) / 86400  # Julian day of sunset and of sunrise
ms = z["ms"].astype(int)  # index of the evening on which each month begins
N = len(A)
ms = ms[(ms > 5) & (ms < N - 420)]
NM = len(ms)
YR = -4712 + (J0 + np.arange(N) - 0) / 365.25  # astronomical year (Julian)
mY = YR[ms]


def ang(x):
    return (x + 180) % 360 - 180


SUN = A[:, :, 0, 0]
OFF = (3.08 - 1.3825 * YR / 100)[:, None]
# --- stars
GR = dict(
    zip(
        "αβγδεζηθικλμνξοπρστυφχψω",
        "Alp Bet Gam Del Eps Zet Eta The Iot Kap Lam Mu Nu Xi Omi Pi Rho Sig Tau Ups Phi Chi Psi Ome".split(),
    )
)
BS = {}
for l in open(os.path.join(RESOURCES, "bright_stars_zodiac.txt"), encoding="latin1"):
    g = l[7:10].strip()
    c = l[11:14].strip()
    if not g or not l[75:77].strip():
        continue
    ra = (float(l[75:77]) + float(l[77:79]) / 60 + float(l[79:83]) / 3600) * 15
    de = (float(l[84:86]) + float(l[86:88]) / 60 + float(l[88:90]) / 3600) * (-1 if l[83] == "-" else 1)
    mag = float(l[102:107] or 9)
    if (g, c) not in BS or mag < BS[(g, c)][2]:
        BS[(g, c)] = (ra, de, mag, float(l[148:154] or 0), float(l[154:160] or 0))
yg = np.arange(-730, -29, 10.0)
SC = {}


def star(g, c):
    k = (GR[g], c)
    if k in SC:
        return SC[k]
    if k not in BS:
        SC[k] = None
        return None
    ra, de, _, pa, pd = BS[k]
    lo = []
    la = []
    for y in yg:
        dt = y - 2000
        r = np.radians(ra + pa * dt / 3600 / np.cos(np.radians(de)))
        d = np.radians(de + pd * dt / 3600)
        v = np.array([np.cos(d) * np.cos(r), np.cos(d) * np.sin(r), np.sin(d)])
        w = erfa.ltecm(y) @ v
        lo.append(np.degrees(np.arctan2(w[1], w[0])))
        la.append(np.degrees(np.arcsin(w[2])))
    lo = np.degrees(np.unwrap(np.radians(lo)))
    SC[k] = (np.interp(YR, yg, lo) % 360, np.interp(YR, yg, la))
    return SC[k]


# --- the Lunar Six
FI = np.radians(32.55)


def eq(lo, la, y):
    e = np.radians(23.4393 - 0.0130 * (y - 2000) / 100)
    lo = np.radians(lo)
    la = np.radians(la)
    ra = np.arctan2(np.sin(lo) * np.cos(e) - np.tan(la) * np.sin(e), np.cos(lo))
    de = np.arcsin(np.sin(la) * np.cos(e) + np.cos(la) * np.sin(e) * np.sin(lo))
    return np.degrees(ra), np.degrees(de)


def H0(de, h=-0.83):
    d = np.radians(de)
    return np.degrees(
        np.arccos(np.clip((np.sin(np.radians(h)) - np.sin(FI) * np.sin(d)) / (np.cos(FI) * np.cos(d)), -1, 1))
    )


def six():
    out = {}
    for t, dt in ((0, -1.2 / 24), (1, 1.2 / 24)):
        ms_ = A[:, t, 1]
        mo = ms_[:, 0] + ms_[:, 2] * dt
        su = SUN[:, t] + A[:, t, 0, 2] * dt
        rm, dm = eq(mo, ms_[:, 1], YR)
        rs, ds = eq(su, 0 * su, YR)
        hs = H0(ds) * (1 if t == 0 else -1)  # hour angle of the Sun at sunset/sunrise
        hm = ang(hs + rs - rm)
        k = 0.965
        out[t] = (ang(H0(dm) - hm) / k, ang(-H0(dm) - hm) / k)  # to moonset; to moonrise (degrees of time)
    return out


X6 = six()
six_val = {  # value for every night i
    "sunset to moonset": X6[0][0],
    "sunset to moonrise": X6[0][1],
    "moonset to sunrise": -X6[1][0],
    "sunrise to moonset": X6[1][0],
    "moonrise to sunrise": -X6[1][1],
    "moonrise to sunset": -np.r_[X6[0][1][1:], 0],
}


# a planet: its rising -> sunrise, sunset -> its setting (degrees of time)
def pris(p):
    o = {}
    for w, t, dt in (("W", 0, -1.2 / 24), ("E", 1, 1.2 / 24)):
        su = SUN[:, t] + A[:, t, 0, 2] * dt
        rs, ds = eq(su, 0 * su, YR)
        rp, dp = eq(A[:, t, p, 0] + A[:, t, p, 2] * dt, A[:, t, p, 1], YR)
        hs = H0(ds) * (1 if t == 0 else -1)
        hp = ang(hs + rs - rp)
        o[w] = ang(H0(dp, -0.6) - hp) if w == "W" else ang(hp + H0(dp, -0.6))
    return o


_PR = {}


def pr(p, w):
    if p not in _PR:
        _PR[p] = pris(p)
    return _PR[p][w]


# syzygies (geocentric): latitude of the Moon and time, attached to evening i
def _syz():
    lat = np.full((2, N), 9.0)
    jd = np.zeros((2, N))
    for k in (0, 1):
        i = z["syz_index%d" % k].astype(int)
        lat[k, i] = z["syz_lat%d" % k]
        jd[k, i] = z["syz_jd%d" % k]
    return lat, jd


_SL, _SJ = _syz()
_S1 = np.r_[S[1:, 0], S[-1, 0] + 1]


def eclL(e):
    o = np.zeros(N)
    for k, n in enumerate(("lunar", "solar")):
        if e["w"] not in (n, "?"):
            continue
        w = box(_SL[k], -1, 1.65 if k == 0 and e["om"] else 1.2 if k == 0 else 1.6, 0.08)
        if e.get("v") is not None:
            J = _SJ[k]
            a, r = e["ref"]
            x = {
                ("after", "sunset"): J - S[:, 0],
                ("before", "sunrise"): S[:, 1] - J,
                ("after", "sunrise"): J - S[:, 1],
                ("before", "sunset"): _S1 - J,
            }[(a, r)] * 360
            w = w * (0.85 * np.exp(-0.5 * ((x - e["v"]) / 15.0) ** 2) / 15.0 + 0.15 / 150) * 40
        o += w
    return o


def g(x, m, s):
    return np.exp(-0.5 * ((x - m) / s) ** 2) / s


def box(x, a, b, s):
    return 1 / (1 + np.exp(-(x - a) / s * 1.7)) / (1 + np.exp((x - b) / s * 1.7)) / (b - a)


CUB = 2.2


def pdf_rel(dl, db, e, moon):
    s0 = 1.1 if moon else 0.9
    r = e["rel"]
    am = e["am"]
    ex = e["ex"]
    ey = e["ey"]
    if r in ("to the east of",):
        r = "behind"
    if r in ("to the west of",):
        r = "in front of"
    if r in ("in front of", "behind"):
        sg = -1 if r == "in front of" else 1
        p = g(dl, sg * am * CUB, s0 + 0.12 * am * CUB) if am is not None else box(sg * dl, 0, 11, 0.8)
        p = p * (g(db, ey * CUB, 1.3) if ey is not None else g(db, 0, 4.0))
    elif r == "any":
        p = box(np.hypot(dl, db), -1, 9, 1.5)
    elif r in ("above", "below"):
        sg = 1 if r == "above" else -1
        p = g(db, sg * am * CUB, s0 + 0.12 * am * CUB) if am is not None else box(sg * db, 0, 8, 0.6)
        p = p * (g(dl, ex * CUB, 1.4) if ex is not None else g(dl, 0, 2.6))
    else:
        return None
    return p


SGN = lambda e: (A[:, :, PL[e["body"]], 0] + OFF) % 360


def phase(b, ph, om=False):
    p = PL[b]
    e = ang(A[:, 1 if ph[1] == "east" else 0, p, 0] - A[:, 1 if ph[1] == "east" else 0, 0, 0])
    v = A[:, 0, p, 2] - A[:, 0, 0, 2]
    grow = np.sign(e) * v > 0
    a = np.abs(e)
    if ph[0] in ("first appearance", "last appearance"):
        first = ph[0][0] == "f"
        if p in (2, 3):
            lo, hi = {2: (8, 19), 3: (5, 13)}[p]
            w = box(a, lo, hi, 1.2) * (hi - lo) * (grow if first else ~grow)
            if om:
                w = 0.5 * w + 0.5 * box(a, 2, 22, 1.5) * 20
            if ph[1] == "east":
                w = w * (e < 0)
            elif ph[1] == "west":
                w = w * (e > 0)
        else:
            lo, hi = {4: (9, 26), 5: (8, 17), 6: (9, 19)}[p]
            w = box(a, lo, hi, 1.5) * (hi - lo) * ((e < 0) if first else (e > 0))
    elif ph[0] == "invisible":
        w = box(a, -1, {2: 14, 3: 9, 4: 16, 5: 12, 6: 14}[p], 3) * 12
    elif ph[0].startswith("station"):
        th = {2: 0.35, 3: 0.2, 4: 0.12, 5: 0.035, 6: 0.02}[p]
        w = np.exp(-0.5 * (A[:, 0, p, 2] / th) ** 2)
        if p > 3 and ph[1] == "east":
            w = w * (e < 0)
        if p > 3 and ph[1] == "west":
            w = w * (e > 0)
        if p <= 3 and ph[1] == "east":
            w = w * (e < 0)
        if p <= 3 and ph[1] == "west":
            w = w * (e > 0)
    else:
        w = box(a, 167, 181, 2) * 14 if p > 3 else np.ones(N)
    return w


SIR = {"first appearance": 111.0, "last appearance": 49.6, "acronychal rising": 278.0}


def nightly(e):
    """likelihood of an entry for every night: array [N] (or None)"""
    k = e["k"]
    t = e.get("part")
    if k == "rel":
        if e["rel"] == "balanced with":
            return None
        bods = (
            [(e["body"], 1.0)]
            if e["body"]
            else [
                ("moon", 0.6),
                ("mercury", 0.08),
                ("venus", 0.08),
                ("mars", 0.08),
                ("jupiter", 0.08),
                ("saturn", 0.08),
            ]
        )
        out = np.zeros(N)
        T = e["tgt"]
        for b, w in bods:
            p = PL[b]
            if T[0] == "pl" and T[1] == b:
                continue
            tt = [t] if t in (0, 1) else [0, 1]
            q = np.zeros(N)
            for h in tt:
                lo, la = A[:, h, p, 0], A[:, h, p, 1]
                if T[0] == "star":
                    ss = [star(x, T[2]) for x in T[1].split("/")]
                    ss = [x for x in ss if x]
                    if not ss:
                        return None
                else:
                    ss = [(A[:, h, PL[T[1]], 0], A[:, h, PL[T[1]], 1])]
                for s in ss:
                    q += pdf_rel(ang(lo - s[0]), la - s[1], e, p == 1) / len(ss) / len(tt)
            out += w * q
        return out
    if k == "sgn":
        x = SGN(e)[:, 0]
        a = 30 * e["sg"]
        d = ang(x - a - 15) + 15
        if e["zp"] == "reach":
            v = A[:, 0, PL[e["body"]], 2]
            return np.where(v > 0, box(d, -1, 3, 1.5), box(d, 27, 31, 1.5))
        w = box(
            d,
            *{None: (0, 30), "beginning": (0, 10), "middle": (9, 21), "end": (20, 30)}[e["zp"]],
            1.5 if e["zp"] is None else 2.5,
        )
        if e["ph"]:
            w = w * phase(e["body"], e["ph"], e.get("om"))
        return w
    if k == "pha":
        return phase(e["body"], e["ph"], e.get("om"))
    if k == "six":
        return 0.85 * g(six_val[e["w"]], e["v"], 1.2) + 0.15 * g(six_val[e["w"]], e["v"], 4.0)
    if k == "ris":
        return g(pr(PL[e["body"]], e["w"]), e["v"], 2.2)
    if k == "near":
        T = e["tgt"]
        h = e["part"] if e["part"] in (0, 1) else 0
        if T[0] == "star":
            o = star(T[1].split("/")[0], T[2])
            if not o:
                return None
        else:
            o = (A[:, h, PL[T[1]], 0], A[:, h, PL[T[1]], 1])
        return box(np.hypot(ang(A[:, h, 1, 0] - o[0]), A[:, h, 1, 1] - o[1]), -1, 21, 2)
    if k == "ecl":
        return eclL(e)
    if k == "sir":
        c = SIR[e["ph"]]
        d = ang(SUN[:, 0] - c)
        return 0.8 * g(d, 0, 1.8) + 0.2 * g(d, 0, 6.0)
    if k == "len":
        return LEN30 if e["v"] == 30 else 1 - LEN30
    if k == "sun":
        l = SUN[:, 0]
        d = np.minimum(
            np.abs(ang(l - (90.7 if e["w"] == "solstice" else 4.3))),
            np.abs(ang(l - (272.8 if e["w"] == "solstice" else 179.9))),
        )
        return 0.8 * g(d, 0, 1.5) + 0.2 * g(d, 0, 5.0)


def days(e):
    if e["k"] == "len":
        return [1], [1.0]
    d = e["day"]
    nx = e.get("next")
    if e["k"] == "sgn" and e.get("per") and e.get("sum") and not e.get("ph"):
        u, w = e["per"]
        r = {"beginning": range(1, 9), "middle": range(8, 22, 2), "end": range(21, 31)}[w]
        if u == "upto":
            r = {"middle": range(1, 14, 2), "end": range(1, 25, 3)}[w]
        if u == "until":
            r = {"beginning": range(1, 9), "middle": range(1, 16, 2), "end": range(11, 31, 3)}[w]
        r = list(r)
        return r, [1 / len(r)] * len(r)
    if d is not None and not e.get("gap", True) and e.get("ar"):
        return [x for x in range(d - 2, d + 3) if 1 <= x <= 30], [
            [0.1, 0.2, 0.4, 0.2, 0.1][x - d + 2] for x in range(d - 2, d + 3) if 1 <= x <= 30
        ]
    if d is not None and not e.get("gap", True):
        return (
            ([d], [1.0])
            if e["k"] in ("rel", "six", "near", "ris")
            else ([max(1, d - 1), d, min(30, d + 1)], [0.25, 0.5, 0.25])
        )
    if e.get("sum") and d is None:
        r = range(1, 31, 2)
    else:
        a = d if d is not None else (max(1, nx - 7) if nx else 1)
        b = nx if nx else (min(30, d + 7) if d is not None else 30)
        if b < a:
            b = min(30, a + 3)
        r = range(a, b + 1)
    r = list(r)
    return r, [1 / len(r)] * len(r)


sunstart = SUN[ms, 0]
LEN30 = np.full(N, 0.5)
_d = np.diff(ms)
LEN30[ms[1:]] = np.where(_d >= 30, 0.82, 0.18)


def mon_like(m):
    n, inter = m
    exp = sunstart / 29.6  # 0..12
    d = ang((exp - (n - 1) - (1 if inter else 0) - 0.45) * 360 / 12.16) / 29.6
    return np.exp(-0.5 * (d / 0.55) ** 2)


CAP = 5.5
SHIFT = [(-1, 0.12), (0, 0.76), (1, 0.12)]
DD = 32
IDX = ms[:, None] + np.arange(-1, DD + 1)[None, :]  # column j = day j (1..32), j=0 is the evening before
_k = np.arange(30)[None, :] - np.arange(30)[:, None]  # from day (row) to day (column)
KGAP = np.where(_k >= 0, 0.6 * np.exp(-_k / 2.0) / 2.5 + 0.4 * np.exp(-_k / 7.0) / 7.5, 0.004)
KDAY = np.where(_k >= 0, np.exp(-_k / 1.5) + 0.03, 0.02)
KNEXT = np.where(_k >= 1, KGAP, 0.002)


def emis(e):
    """(1-eps)*L/B+eps on [month, day 0..DD+1]"""
    if e["k"] == "rel" and e["rel"] == "balanced with":
        return None
    L = nightly(e)
    if L is None:
        return None
    if e["k"] == "six" and e.get("roll"):
        L = e["roll"] * np.r_[L[0], L[:-1]] + (1 - e["roll"]) * L
    if e["k"] in ("sgn", "pha", "ecl"):
        L = 0.5 * L + 0.25 * np.r_[L[0], L[:-1]] + 0.25 * np.r_[L[1:], L[-1]]
    if e["k"] == "six":
        w = six_val[e["w"]]
        B = L[(w > 0) & (w < 14)].mean()
    else:
        B = L.mean()
    if not B > 0:
        return None
    eps = 0.4 if e.get("q") else 0.07
    return np.minimum((1 - eps) * L[IDX] / B + eps, np.exp(CAP))


def static(e):
    L = nightly(e)
    if L is None:
        return None
    ds, ws = days(e)
    eps = 0.4 if e.get("q") else 0.07
    v = []
    for s, _ in SHIFT:
        v.append(sum(w * L[ms + d - 1 + s] for d, w in zip(ds, ws)))
    B = v[1].mean()
    if B <= 0:
        return None
    return [np.minimum(np.log((1 - eps) * x / B + eps), CAP) for x in v]


def chunk(c, detail=None):
    tot = [np.full(NM, np.log(p)) for _, p in SHIFT]
    n = 0
    its = []
    for it in c["seq"]:
        if it[0] == "ev":
            E = emis(it[1])
            if E is not None:
                its.append(("ev", E, it[1]))
                n += 1
        else:
            its.append(it)
    if n:
        for j, (s, _) in enumerate(SHIFT):
            a = np.full((NM, 30), 1 / 30.0)
            lg = np.zeros(NM)
            gap = False
            lp = None
            for it in its:
                if it[0] == "gap":
                    gap = True
                    continue
                if it[0] == "soft":
                    a = a @ KGAP
                    a *= np.exp(-np.abs(np.arange(1, 31) - it[1]) / 4.0) + 0.1
                    gap = True
                    continue
                if it[0] == "day":
                    x = a @ (KGAP if gap else KDAY)[:, it[1] - 1]
                    er = 0.15 if it[2] else 0.01
                    y = (a @ KGAP) * er / 30
                    a = y
                    a[:, it[1] - 1] += x * (1 - er)
                    gap = False
                    lp = None
                else:
                    pt = it[2].get("part")
                    if gap:
                        a = a @ KGAP
                    elif lp == 1 and pt == 0:
                        a = a @ KNEXT
                    a = a * it[1][:, 1 + s : 31 + s]
                    gap = False
                    lp = pt if pt is not None else lp
                z = a.sum(1) + 1e-300
                lg += np.log(z)
                a = a / z[:, None]
            tot[j] += lg - np.log(np.exp(lg - lg.max()).mean()) - lg.max() if False else lg
    for e in c["ev"]:
        if not e.get("st"):
            continue
        v = static(e)
        if v is None:
            continue
        n += 1
        for j in range(3):
            tot[j] += v[j]
        if detail is not None:
            detail.append((e, v))
    r = np.logaddexp.reduce(tot, axis=0)
    if c["mon"]:
        m = mon_like(c["mon"])
        r = r + np.log(m / m.mean() * 0.95 + 0.05)
    if detail is not None:
        c["_its"] = its
    return r, n


def explain(c, M, j):
    """best days of the entries for one month M and shift j: [(entry, day, log contribution)]"""
    s = SHIFT[j][0]
    its = c["_its"]
    lv = np.log(np.full(30, 1 / 30.0))
    bp = []
    gap = False
    lp = None
    ev = []

    def step(lv, K):
        x = lv[:, None] + np.log(K)
        return x.max(0), x.argmax(0)

    I = np.arange(30)
    for it in its:
        if it[0] == "gap":
            gap = True
            continue
        if it[0] == "soft":
            lv, b = step(lv, KGAP)
            lv = lv + np.log(np.exp(-np.abs(np.arange(1, 31) - it[1]) / 4.0) + 0.1)
            gap = True
            bp.append(b)
            ev.append(None)
            continue
        if it[0] == "day":
            lv, b = step(lv, KGAP if gap else KDAY)
            lv = lv + np.log(np.where(I == it[1] - 1, 1.0, 0.01 / 30))
            gap = False
            lp = None
            bp.append(b)
            ev.append(None)
        else:
            pt = it[2].get("part")
            if gap:
                lv, b = step(lv, KGAP)
            elif lp == 1 and pt == 0:
                lv, b = step(lv, KNEXT)
            else:
                b = I
            lv = lv + np.log(it[1][M, 1 + s : 31 + s])
            gap = False
            lp = pt if pt is not None else lp
            bp.append(b)
            ev.append(it)
    d = int(lv.argmax())
    out = []
    for b, it in zip(bp[::-1], ev[::-1]):
        if it is not None:
            out.append((it[2], d + 1, float(np.log(it[1][M, 1 + s + d]))))
        d = int(b[d])
    return out[::-1]


def bestshift(c, M):
    """shift of the beginning of the month (-1, 0, +1 day) that fits month M best"""
    b = (-1e9, 1)
    for j in range(3):
        x = (
            sum(z[2] for z in explain(c, M, j))
            + sum(float(static(e)[j][M]) for e in c["ev"] if e.get("st") and static(e) is not None)
            + np.log(SHIFT[j][1])
        )
        if x > b[0]:
            b = (x, j)
    return b[1]


OFFP = {
    "rule": {0: 0.1, 1: 0.9},
    "wrap": {1: 1.0},
    "jump": {0: 0.3, 1: 0.5, 2: 0.2},
    "surface": {0: 0.25, 1: 0.25, 2: 0.12, 3: 0.1, 4: 0.1, 5: 0.1, 6: 0.05, 7: 0.03},
}


def survival_prior():
    """Weight of each month by how many dated diaries survive from those years (15 % spread evenly)."""
    years = json.load(open(os.path.join(RESOURCES, "dated_diary_years.json")))["engine1"]
    k = np.zeros(NM)
    for y in years:
        k += np.exp(-0.5 * ((mY - y - 0.6) / 12) ** 2)
    k = 0.85 * k / k.sum() + 0.15 / NM
    return np.log(k * NM)


PRIOR = np.zeros(NM) if os.environ.get("NOPRIOR") == "1" else survival_prior()
KING = {
    "arsaces": [(-141, -30)],
    "antiochus": [(-293, -128)],
    "seleucus": [(-311, -174)],
    "demetrius": [(-161, -125)],
    "alexander": [(-331, -303), (-150, -144)],
    "philip": [(-323, -315)],
    "artaxerxes": [(-464, -357), (-338, -335)],
    "darius": [(-521, -484), (-424, -403), (-336, -330)],
    "umakuš": [(-424, -357), (-358, -337)],
    "cambyses": [(-529, -521)],
    "nabonidus": [(-555, -538)],
    "nebuchadnezzar": [(-604, -561)],
}


def kings(atf):
    """a royal name next to "king": outside the reign window the weight is multiplied by 0.03"""
    t = norm(" ".join(re.findall(r"#tr\.en[^:]*: ?(.*)", atf)))
    t = re.sub(r"[\[\]?]", "", t).lower()
    w = np.zeros(NM)
    f = []
    for k, W in KING.items():
        if re.search(r"king[^.;]{0,25}" + k + "|" + k + r"[^.;]{0,12}\bking\b", t):
            m = np.zeros(NM, bool)
            for a, b in W:
                m |= (mY >= a) & (mY <= b)
            w += np.where(m, 0, np.log(0.03))
            f.append(k)
    return w, f


def solve(atf):
    ch = parse(atf)
    ch = [c for c in ch if c["ev"] or c["mon"] or c.get("summary")]
    C = [chunk(c) for c in ch]
    ne = sum(n for _, n in C)
    if not C or ne == 0:
        return None
    # backwards: everything is counted from the month of the first section
    acc = C[-1][0]
    for k in range(len(C) - 1, 0, -1):
        off = OFFP.get(ch[k]["sep"], {0: 0.5, 1: 0.5})
        t = np.full((len(off), NM), -60.0)
        for j, (o, p) in enumerate(off.items()):
            t[j, : NM - o] = np.log(p) + acc[o:]
        acc = C[k - 1][0] + np.logaddexp.reduce(t, axis=0)
    kw, kf = kings(atf)
    post0 = acc + PRIOR
    post0 -= np.logaddexp.reduce(post0)
    acc = acc + PRIOR + kw
    post = acc - np.logaddexp.reduce(acc)
    o = np.argsort(-post)[:6]
    # the runner-up that is not a neighbouring month
    far = post.copy()
    far[np.abs(np.arange(NM) - o[0]) <= 1] = -99
    return dict(
        ch=ch,
        ne=ne,
        post=post,
        kings=kf,
        sky=(label(int(np.argmax(post0))), float(np.exp(post0.max()))),
        top=o,
        p=float(np.exp(post[o[0]])),
        gap=float(post[o[0]] - far.max()),
        score=float(acc[o[0]]),
    )


def label(M):
    y, m, d = jd_to_julian(J0 + int(ms[M]))
    return f"{y:+d}-{m:02d}-{d:02d}"
