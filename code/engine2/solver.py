"""Engine 2, step 2: score every lunar month from 720 to 41 BCE against a list of entries.

Written independently of engine 1. Entries may come from the translation (parser.py) or from a table that a
reader has filled in by hand (records.py). Positions are compared in ecliptic longitude and latitude.
"""

import numpy as np
import erfa
import os
import json

from common import load_sky, jd_to_julian, RESOURCES

Z = load_sky("engine2.xz")
Z["speed"][..., 1] *= 5  # the Moon is stored with a coarser step
P = np.stack([Z["lon"], Z["lat"], Z["speed"]], axis=-1)
L = Z["L"]
J0 = int(Z["J0"])
El = Z["El"]
N = len(P)
BI = {"Sun": 0, "Moon": 1, "Mercury": 2, "Venus": 3, "Mars": 4, "Jupiter": 5, "Saturn": 6}
w = lambda x: (x + 180) % 360 - 180
ST = {
    "etaPsc": (1, 31, 29.0, 15, 20, 45, 0.028, -0.006),
    "betAri": (1, 54, 38.4, 20, 48, 29, 0.096, -0.111),
    "alpAri": (2, 7, 10.4, 23, 27, 45, 0.190, -0.148),
    "etaTau": (3, 47, 29.1, 24, 6, 18, 0.019, -0.046),
    "alpTau": (4, 35, 55.2, 16, 30, 33, 0.063, -0.190),
    "betTau": (5, 26, 17.5, 28, 36, 27, 0.022, -0.175),
    "zetTau": (5, 37, 38.7, 21, 8, 33, 0, -0.021),
    "etaGem": (6, 14, 52.6, 22, 30, 24, -0.068, -0.012),
    "muGem": (6, 22, 57.6, 22, 30, 49, 0.054, -0.111),
    "gamGem": (6, 37, 42.7, 16, 23, 57, 0.042, -0.042),
    "alpGem": (7, 34, 36, 31, 53, 18, -0.171, -0.098),
    "betGem": (7, 45, 18.9, 28, 1, 34, -0.628, -0.046),
    "theCnc": (8, 31, 35.7, 18, 5, 40, -0.061, -0.058),
    "etaCnc": (8, 32, 42.5, 20, 26, 28, -0.047, -0.043),
    "gamCnc": (8, 43, 17.1, 21, 28, 7, -0.106, -0.039),
    "delCnc": (8, 44, 41.1, 18, 9, 15, -0.018, -0.228),
    "epsLeo": (9, 45, 51.1, 23, 46, 27, -0.046, -0.011),
    "alpLeo": (10, 8, 22.3, 11, 58, 2, -0.248, 0.006),
    "rhoLeo": (10, 32, 48.7, 9, 18, 24, -0.007, -0.003),
    "theLeo": (11, 14, 14.4, 15, 25, 46, -0.061, -0.079),
    "betVir": (11, 50, 41.7, 1, 45, 53, 0.743, -0.271),
    "gamVir": (12, 41, 39.6, -1, 26, 58, -0.565, 0.012),
    "alpVir": (13, 25, 11.6, -11, 9, 41, -0.041, -0.028),
    "alpLib": (14, 50, 52.7, -16, 2, 30, -0.106, -0.067),
    "betLib": (15, 17, 0.4, -9, 22, 59, -0.096, -0.019),
    "piSco": (15, 58, 51.1, -26, 6, 51, -0.011, -0.026),
    "delSco": (16, 0, 20, -22, 37, 18, -0.012, -0.022),
    "betSco": (16, 5, 26.2, -19, 48, 20, -0.006, -0.019),
    "alpSco": (16, 29, 24.4, -26, 25, 55, -0.010, -0.020),
    "theOph": (17, 22, 0.6, -24, 59, 58, -0.004, -0.020),
    "betCap": (20, 21, 0.7, -14, 46, 53, 0.042, 0.002),
    "gamCap": (21, 40, 5.5, -16, 39, 44, 0.190, -0.023),
    "delCap": (21, 47, 2.4, -16, 7, 38, 0.263, -0.297),
}
yg = np.arange(-720, -20, 20)


def star(k):
    h, m, s, dd, dm, ds, pa, pd = ST[k]
    sg = -1 if (dd < 0) else 1
    ra = np.radians(15 * (h + m / 60 + s / 3600))
    de = np.radians(sg * (abs(dd) + dm / 60 + ds / 3600))
    out = []
    for y in yg:
        T = y - 2000
        r2 = ra + np.radians(pa * T / 3600) / np.cos(de)
        d2 = de + np.radians(pd * T / 3600)
        v = np.array([np.cos(d2) * np.cos(r2), np.cos(d2) * np.sin(r2), np.sin(d2)])
        q = erfa.ltecm(float(y)) @ v
        out.append((np.degrees(np.arctan2(q[1], q[0])) % 360, np.degrees(np.arcsin(q[2]))))
    o = np.array(out)
    lon = np.degrees(np.unwrap(np.radians(o[:, 0])))
    return lon, o[:, 1]


SL = {k: star(k) for k in ST}
yr = np.arange(N) / 365.25 - 722.0 + (0)  # approximate year of every day (enough for the stars)


def spos(k, j):
    return np.interp(yr[j], yg, SL[k][0]) % 360, np.interp(yr[j], yg, SL[k][1])


# Babylonian longitude: Spica = 29 Virgo (179)
off = 179 - np.interp(yr, yg, SL["alpVir"][0])
# --- months
conj = np.where((El[:-1] > 300) & (El[1:] < 60))[0] + 1  # first evening after conjunction
start = []
for c in conj:
    for j in range(c - 1, c + 4):
        if 0 <= j < N and El[j] < 80 and L[j, 1] >= 11.0:
            start.append(j)
            break
S = np.array(start)
S = S[(S > 5) & (S < N - 400)]


def jd2y(j):
    return jd_to_julian(J0 + int(j))


YMD = np.array([jd2y(j) for j in S])
ok = (YMD[:, 0] >= -719) & (YMD[:, 0] <= -40)
S = S[ok]
YMD = YMD[ok]
M = len(S)
SIN = P[S, 0, 0, 0]  # longitude of the Sun at the beginning of the month
C = 2.25  # degrees in a cubit
PSH = np.array([0.06, 0.88, 0.06])
SH = [-1, 0, 1]


# stations
def stations(b):
    v = P[:, 0, b, 2]
    s = np.where(v[:-1] * v[1:] < 0)[0]
    return s, (v[s] > 0)  # True: first station (motion turns retrograde)


STAT = {b: stations(BI[b]) for b in ("Mars", "Jupiter", "Saturn", "Mercury", "Venus")}


def g(x, s):
    return 0.8 * np.exp(-0.5 * (x / s) ** 2) / (s * 2.5066) + 0.2 * np.exp(-0.5 * (x / (2.5 * s)) ** 2) / (
        2.5 * s * 2.5066
    )


def near1(o, body, tg, j):
    """density in longitude and latitude relative to the background; j is an array of days"""
    phs = {"E": [0], "M": [1], "?": [0, 1]}[o["ph"]]
    r = 0
    for ph in phs:
        x = P[j, ph, BI[body]]
        if tg in BI:
            y = P[j, ph, BI[tg]]
            sl, sb = y[..., 0], y[..., 1]
        else:
            sl, sb = spos(tg, j)
        dl = w(x[..., 0] - sl)
        db = x[..., 1] - sb
        c = o.get("cub")
        moon = body == "Moon"
        s0 = 1.25 if moon else 0.6
        bl = 1 / 360 if moon or tg not in BI else 1 / 200
        bb = 1 / 11 if moon else 1 / 7
        dx = o.get("dx")
        rel = o.get("rel")
        lat = o.get("lat")

        def F(rel):
            if rel in ("in front of", "behind"):
                sg = 1 if rel == "behind" else -1
                if c is not None:
                    a = g(dl - sg * c * C, np.hypot(s0, 0.17 * c * C)) / bl
                else:
                    a = np.where((sg * dl > -1) & (sg * dl < 10), 1 / 11.0, 1e-9) / bl
                if lat is not None:
                    a = a * g(db - lat * C, np.hypot(0.8, 0.2 * lat * C)) / bb
                else:
                    a = a * np.where(np.abs(db) < 9, 1, 0.05)
                return a
            sg = 1 if rel == "above" else -1
            d0 = (dx or 0) * C
            a = g(dl - d0, 1.9 if moon else 1.4) / bl
            if c is not None:
                a = a * g(db - sg * c * C, np.hypot(0.7 if moon else 0.45, 0.17 * c * C)) / bb
            else:
                a = a * np.where((sg * db > -1) & (sg * db < 10), 1 / 8.0, 1e-9) / bb
            return a

        if rel:
            v = F(rel)
        elif lat is not None:
            v = 0.5 * F("in front of") + 0.5 * F("behind")
        elif dx is not None:
            v = 0.5 * F("above") + 0.5 * F("below")
        else:
            v = 0.25 * (F("in front of") + F("behind") + F("above") + F("below"))
        r = r + v / len(phs)
    return r


def dens(o, j):
    k = o["kind"]
    if "/" in o["body"]:
        bs = o["body"].split("/")
        return sum(dens(dict(o, body=b), j) for b in bs) / len(bs)
    if k == "near":
        bs = (
            [(o["body"], 1.0)]
            if o["body"] != "?"
            else [("Moon", 0.75)] + [(b, 0.05) for b in ("Mercury", "Venus", "Mars", "Jupiter", "Saturn")]
        )
        return sum(wt * sum(near1(o, b, t, j) for t in o["tg"] if t != b) / len(o["tg"]) for b, wt in bs)
    if k == "sign":
        x = (P[j, 0, BI[o["body"]], 0] + off[j]) % 360
        a = o["sign"] * 30
        a0, a1 = a, a + 30
        if o.get("part") == "the beginning of ":
            a1 = a + 13
        if o.get("part") == "the end of ":
            a0 = a + 17
        m = w(x - (a0 + a1) / 2)
        h = (a1 - a0) / 2
        p = 1 / (1 + np.exp((np.abs(m) - h) / 1.0))
        return p * 360 / (a1 - a0)
    if k == "reach":
        x = w((P[j, 0, BI[o["body"]], 0] + off[j]) - o["sign"] * 30)
        return g(x, 2.0) * 360
    if k == "stat":
        s, ret = STAT[o["body"]]
        s = s[ret] if o["ew"] == "east" else s[~ret]
        i = np.clip(np.searchsorted(s, j), 1, len(s) - 1)
        d = np.minimum(np.abs(s[i] - j), np.abs(s[i - 1] - j))
        per = {"Mars": 780, "Jupiter": 399, "Saturn": 378, "Mercury": 116, "Venus": 584}[o["body"]]
        return g(d.astype(float), 7.0) * per
    if k in ("vis", "invis"):
        b = BI[o["body"]]
        e = w(P[j, 0, b, 0] - P[j, 0, 0, 0])
        if k == "invis":
            lim = {"Mercury": 17, "Venus": 11, "Mars": 17, "Jupiter": 13, "Saturn": 14}[o["body"]]
            f = {"Mercury": 0.5, "Venus": 0.12, "Mars": 0.25, "Jupiter": 0.1, "Saturn": 0.12}[o["body"]]
            return 1 / (1 + np.exp((np.abs(e) - lim) / 2)) / f
        de = w(P[j, 0, b, 2] - P[j, 0, 0, 2])
        inner = o["body"] in ("Mercury", "Venus")
        ew = o.get("ew")
        wh = o["what"]
        r = 0
        cases = [(q,) for q in (["east", "west"] if not ew else [ew])]
        for (q,) in cases:
            sgn = 1 if q == "west" else -1
            if inner:
                grow = wh == "first"  # first appearance: the elongation grows
            else:
                if (q == "east") != (wh == "first"):
                    continue
                grow = wh == "first"
            c0, s0 = {
                "Mercury": (13, 4.0),
                "Venus": (8, 3.5),
                "Mars": (15, 4.0),
                "Jupiter": (11, 3.0),
                "Saturn": (13, 3.0),
            }[o["body"]]
            good = np.sign(de) == (sgn if grow else -sgn)
            r = r + g(sgn * e - c0, s0) * np.where(good, 1, 0.02) * {
                "Mercury": 45,
                "Venus": 90,
                "Mars": 360,
                "Jupiter": 360,
                "Saturn": 360,
            }[o["body"]] * (2 if inner else 1)
        r = r / len(cases)
        if o.get("sign") is not None:
            x = (P[j, 0, b, 0] + off[j]) % 360
            r = r * 12 / (1 + np.exp((np.abs(w(x - o["sign"] * 30 - 15)) - 15) / 1.5))
        return r
    if k == "six":
        v = o["val"]
        i, sg = {
            "sunset to moonrise": (0, 1),
            "moonrise to sunset": (0, -1),
            "sunrise to moonset": (2, 1),
            "moonset to sunrise": (2, -1),
            "moonrise to sunrise": (3, 1),
            "sunset to moonset": (1, 1),
        }[o["what"]]
        x = sg * L[j, i]
        return g(x - v, 1.9) * 30
    if k == "mon":
        lo = (o["val"] - 1) * 30
        return np.where(np.abs(w(SINj(j) - lo - 5)) < 26, 1, 0.02) * 360 / 60
    raise ValueError(k)


def SINj(j):
    return P[j, 0, 0, 0]


EPS = {"near": 0.05, "sign": 0.06, "reach": 0.12, "stat": 0.08, "vis": 0.12, "invis": 0.1, "six": 0.08, "mon": 0.05}


def like(o):
    """likelihood ratio on [shift of the first day, month]"""
    e = EPS[o["kind"]] + (0.18 if o.get("q") else 0) + (0.1 if o.get("body") == "?" else 0)
    R = np.zeros((3, M))
    for a, sh in enumerate(SH):
        ds = o["day"]
        ds = ds if len(ds) < 16 or o["kind"] != "sign" else ds[::3]
        v = 0
        for d in ds:
            j = np.clip(S + sh + d - 1, 0, N - 1)
            v = v + dens(o, j)
        R[a] = (1 - e) * v / len(ds) + e
    return R


def seglike(obs):
    X = np.zeros((3, M))
    each = []
    for o in obs:
        l = np.log(np.maximum(like(o), 1e-12))
        X += l
        each.append(l)
    return np.log(np.einsum("s,sm->m", PSH, np.exp(np.clip(X, -600, 600))) + 1e-300), each, X


def shiftm(a, k):
    o = np.full(M, -50.0)
    if k >= 0:
        o[: M - k] = a[k:]
    else:
        o[-k:] = a[:k]
    return o


def total(obs, sides=None):
    """obs: list of entries keyed by (side, section). Between obverse and reverse up to 7 months may pass, either way."""
    G = {}
    for o in obs:
        G.setdefault(o["side"], {}).setdefault(o["seg"] + o["sub"], []).append(o)
    F = {}
    for s, g_ in G.items():
        F[s] = sum(shiftm(seglike(v)[0], k) for k, v in g_.items())
    names = list(F)
    main = max(names, key=lambda s: F[s].max()) if names else None
    if main is None:
        return np.zeros(M), None, {}
    T = F[main].copy()
    shifts = {}
    for s in names:
        if s == main:
            continue
        ks = range(-7, 8)
        pr = np.array([1 / (1 + abs(k) * 0.3) for k in ks])
        pr /= pr.sum()
        A = np.stack([shiftm(F[s], k) for k in ks])
        T = T + np.log(np.einsum("k,km->m", pr, np.exp(np.clip(A, -300, 300))) + 1e-130)
        shifts[s] = A
    return T, main, shifts


def prior():
    """Weight of each month by how many dated diaries survive from those years (20 % spread evenly)."""
    ys = np.array(json.load(open(os.path.join(RESOURCES, "dated_diary_years.json")))["engine2"])
    y = YMD[:, 0] + YMD[:, 1] / 12
    p = np.exp(-0.5 * ((y[:, None] - ys[None]) / 8) ** 2).sum(1)
    p /= p.sum()
    return 0.8 * p + 0.2 / M


def post(T, p):
    x = T + np.log(p)
    x -= x.max()
    q = np.exp(x)
    return q / q.sum()


def lab(i):
    return "%d-%02d-%02d" % tuple(YMD[i])
