"""Shared helpers: paths, calendar functions, compressed sky tables, the eBL snapshot.

Astronomical years are used in the code: 1 BCE = 0, 2 BCE = -1, 301 BCE = -300.
All calendar dates are Julian.
"""

import io
import json
import lzma
import os
import sys
from functools import lru_cache

import numpy as np

if hasattr(sys.stdout, "reconfigure"):  # Greek letters and dashes on every console
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
RESOURCES = os.path.join(HERE, "resources")
SKY = os.path.join(HERE, "sky")
CACHE = os.path.join(HERE, "cache")  # fragments downloaded from the eBL go here
SNAPSHOT = os.path.join(RESOURCES, "ebl_diaries_2026-12-24.jsonl.xz")


# ---------------------------------------------------------------- calendar
def jd_to_julian(jd):
    """Julian day number -> (astronomical year, month, day) in the Julian calendar."""
    c = int(np.floor(jd + 0.5)) + 32082
    d = (4 * c + 3) // 1461
    e = c - (1461 * d) // 4
    m = (5 * e + 2) // 153
    return d - 4800 + m // 10, m + 3 - 12 * (m // 10), e - (153 * m + 2) // 5 + 1


def bce(year):
    """Astronomical year -> text, e.g. -300 -> '301 BCE'."""
    return f"{1 - year} BCE" if year <= 0 else f"{year} CE"


MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def nice(label):
    """'-300-10-05' -> '5 Oct 301 BCE'."""
    y, m, d = label.lstrip("+").rsplit("-", 2)
    return f"{int(d)} {MONTHS[int(m) - 1]} {bce(int(y))}"


# ---------------------------------------------------------------- compressed sky tables
def _pack(x, q, half=True):
    """float array -> 16-bit integers, second differences along time (all modulo 65536)."""
    k = np.floor(np.asarray(x, float) / q).astype(np.int64) % 65536
    d = np.diff(np.diff(k, axis=0, prepend=0), axis=0, prepend=0) % 65536
    b = np.moveaxis(d, 0, -1).astype("<u2")
    return np.frombuffer(b.tobytes(), np.uint8).reshape(-1, 2).T.copy()


def _unpack(b, shape, q, signed):
    k = np.frombuffer(b.T.tobytes(), "<u2").reshape(shape[1:] + (shape[0],)).astype(np.int64)
    k = np.cumsum(np.cumsum(np.moveaxis(k, -1, 0), axis=0) % 65536, axis=0) % 65536
    if signed:
        k = np.where(k >= 32768, k - 65536, k)
    return (k + 0.5) * q  # centre of the bin: a speed is never exactly zero


LON = (360 / 65536, False)  # 0.0055 degrees
LAT = (0.001, True)
SPEED = (1e-4, True)
MOONSPEED = (5e-4, True)
ARC = (0.01, True)  # lunar intervals, in degrees of time


def save_sky(path, quant, plain):
    """quant: name -> (array, (step, signed)); plain: name -> array stored as it is."""
    out = {}
    for k, (a, (q, s)) in quant.items():
        out["q_" + k] = _pack(a, q)
        out["s_" + k] = np.array(a.shape)
        out["p_" + k] = np.array([q, float(s)])
    out.update(plain)
    f = io.BytesIO()
    np.savez(f, **out)
    with open(path, "wb") as h:
        h.write(lzma.compress(f.getvalue(), preset=6))


def load_sky(name):
    path = os.path.join(SKY, name)
    if not os.path.exists(path):
        raise SystemExit(f"{path} is missing: run  python build_sky.py  (needs pyswisseph, a few minutes)")
    z = np.load(io.BytesIO(lzma.open(path).read()))
    out = {}
    for k in z.files:
        if k.startswith("q_"):
            q, s = z["p_" + k[2:]]
            out[k[2:]] = _unpack(z[k], tuple(int(x) for x in z["s_" + k[2:]]), q, bool(s))
        elif k[:2] not in ("s_", "p_"):
            out[k] = z[k]
    return out


# ---------------------------------------------------------------- the diaries in the eBL
def fragment_id(name):
    """'BM 41497' or 'BM.41497' or 'bm41497' -> 'BM.41497'."""
    import re

    s = name.strip().replace(" ", ".")
    m = re.match(r"^(bm|rm)\.?(.*)$", s, re.I)
    if m:
        s = {"bm": "BM", "rm": "Rm"}[m[1].lower()] + "." + m[2]
    return s


@lru_cache(1)
def snapshot():
    """All diaries of the eBL as they stood on 24 December 2026: id -> record."""
    with lzma.open(SNAPSHOT, "rt", encoding="utf8") as f:
        rows = [json.loads(line) for line in f]
    return {r["id"]: r for r in rows}


def get_fragment(name, live=False):
    """One record: from the snapshot, else from the cache, else from the public eBL interface."""
    k = fragment_id(name)
    if not live and k in snapshot():
        return snapshot()[k], "eBL snapshot of 24 December 2026"
    from fetch_ebl import fetch

    return fetch(k, refresh=live), "eBL, live record"
