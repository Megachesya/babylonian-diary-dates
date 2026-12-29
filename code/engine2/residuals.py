"""Compare every entry with the computed sky of one month: what stood there, and how far off the text is."""

import numpy as np

from common import jd_to_julian
from . import solver as s
from .parser import SIGN

ARCS = {
    "sunset to moonrise": (0, 1),
    "moonrise to sunset": (0, -1),
    "sunrise to moonset": (2, 1),
    "moonset to sunrise": (2, -1),
    "moonrise to sunrise": (3, 1),
    "sunset to moonset": (1, 1),
}


def degree_in_sign(x):
    return f"{SIGN[int(x // 30)].replace('Scorp', 'Scorpius')} {x % 30:.0f}°"


def _place(body, target, j, ph):
    """difference body - target in cubits: (east +, north +)"""
    x = s.P[j, ph, s.BI[body]]
    if target in s.BI:
        y = s.P[j, ph, s.BI[target]]
        lon, lat = y[0], y[1]
    else:
        a, b = s.spos(target, np.array([j]))
        lon, lat = a[0], b[0]
    return float(s.w(x[0] - lon)) / s.C, float(x[1] - lat) / s.C


def _planet(o, body, j):
    """longitude in the Babylonian zodiac, elongation from the Sun, daily motion"""
    p = s.P[j, 0, s.BI[body]]
    return float((p[0] + s.off[j]) % 360), float(s.w(p[0] - s.P[j, 0, 0, 0])), float(p[2])


def describe(o, j):
    """entry o on evening j -> dict(computed text, computed value, residual, unit)"""
    k = o["kind"]
    if k == "near":
        # which body, star and time of night fit the entry best (an unnamed body is most often the Moon)
        if o["body"] == "?":
            bodies = [("Moon", 0.75)] + [(b, 0.05) for b in ("Mercury", "Venus", "Mars", "Jupiter", "Saturn")]
        else:
            bodies = [(b, 1.0) for b in o["body"].split("/")]
        c = []
        for b, weight in bodies:
            for t in o["tg"]:
                for ph, name in ((0, "evening"), (1, "morning")):
                    if t != b and (o["ph"] == "?" or "EM"[ph] == o["ph"]):
                        e, n = _place(b, t, j, ph)
                        q = float(np.ravel(s.near1(dict(o, ph="EM"[ph]), b, t, np.array([j])))[0]) * weight
                        c.append((q, -abs(e) - abs(n), b, t, name, e, n))
        _, _, b, t, name, e, n = max(c)
        r = dict(body=b, target=t, time=name, east=round(e, 2), north=round(n, 2))
        r["text"] = f"{b} {abs(e):.1f} cubits {'behind' if e > 0 else 'in front of'}, {abs(n):.1f} {'above' if n > 0 else 'below'} {t} ({name})"
        v = {"in front of": -e, "behind": e, "above": n, "below": -n}.get(o["rel"])
        if v is not None:
            r["value"] = round(v, 2)
            if o.get("cub") is not None:
                r["residual"] = round(o["cub"] - v, 2)
        r["unit"] = "cubits"
        return r
    if k == "six":
        i, sg = ARCS[o["what"]]
        v = float(sg * s.L[j, i])
        return dict(text=f"{v:.1f}°", value=round(v, 1), residual=round(o["val"] - v, 1), unit="degrees of time")
    if k == "mon":
        v = float(s.SINj(j)) / 30 + 1
        return dict(text=f"Sun at longitude {float(s.SINj(j)):.0f}°", value=round(v % 12, 1), unit="month")
    best = None
    for b in o["body"].split("/"):
        x, el, v = _planet(o, b, j)
        t = dict(body=b, text=f"{b} in {degree_in_sign(x)}, elongation {el:+.0f}°", unit="degrees")
        if k in ("sign", "reach"):
            a = float(s.w(x - o["sign"] * 30 - 15))
            t["value"] = round(x, 1)
            t["residual"] = round(max(0, abs(a) - 15), 1) if k == "sign" else round(float(s.w(x - o["sign"] * 30)), 1)
        elif k == "stat":
            st, ret = s.STAT[b]
            st = st[ret] if o["ew"] == "east" else st[~ret]
            d = int(st[np.argmin(np.abs(st - j))]) - j
            t.update(text=t["text"] + f", computed station {abs(d)} d {'later' if d > 0 else 'earlier'}", value=d)
            t.update(residual=-d, unit="days")
        else:
            t.update(value=round(el, 1))
        q = float(np.ravel(s.dens(dict(o, body=b), np.array([j])))[0])
        if best is None or q > best[0]:
            best = (q, t)
    return best[1]


def compare(obs, month):
    """entries of one fragment against month number `month` (index of solver.YMD): list of dicts in the same order"""
    T, main, shifts = s.total(obs)
    off = {main: 0}
    for side, A in shifts.items():
        off[side] = int(np.argmax(A[:, month])) - 7
    G = {}
    for n, o in enumerate(obs):
        G.setdefault((o["side"], o["seg"] + o["sub"]), []).append((n, o))
    out = [None] * len(obs)
    for (side, k), v in G.items():
        m = min(max(month + k + off[side], 0), s.M - 1)
        _, each, X = s.seglike([o for _, o in v])
        a = int(np.argmax(X[:, m] + np.log(s.PSH)))
        for (n, o), l in zip(v, each):
            j = max(
                (int(s.S[m]) + s.SH[a] + d - 1 for d in o["day"]),
                key=lambda j: float(np.ravel(s.dens(o, np.array([j])))[0]),
            )
            r = describe(o, j)
            r.update(month=s.lab(m), night=j - int(s.S[m]) - s.SH[a] + 1, lnL=round(float(l[a, m]), 2))
            r["evening"] = "%d-%02d-%02d" % jd_to_julian(s.J0 + j)
            out[n] = r
    return out
