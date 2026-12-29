"""Engine 2 (written independently as a check of engine 1): the sky for every evening and morning, 723-39 BCE.

Swiss Ephemeris in Moshier mode. Evening = 0.8 h after sunset, morning = 1 h before sunrise.
The four lunar intervals at the horizon are computed directly, not approximated.
"""

import numpy as np
import swisseph as swe
from multiprocessing import Pool

from common import ARC, LAT as Q_LAT, LON as Q_LON, SPEED, save_sky

LAT, LON = 32.54, 44.42
J0 = int(swe.julday(-722, 1, 1, 12.0, swe.JUL_CAL))
J1 = int(swe.julday(-38, 1, 1, 12.0, swe.JUL_CAL))
F = swe.FLG_MOSEPH | swe.FLG_SPEED
B = [swe.SUN, swe.MOON, swe.MERCURY, swe.VENUS, swe.MARS, swe.JUPITER, swe.SATURN]
r = np.radians


def eqh(t, lon, lat):
    """ecliptic -> hour angle and declination (degrees)"""
    eps = swe.calc_ut(t, swe.ECL_NUT, 0)[0][0]
    ra, de, _ = swe.cotrans((lon, lat, 1), -eps)
    return ((swe.sidtime(t) * 15 + LON - ra + 180) % 360) - 180, de


def H0(de, h):
    c = (np.sin(r(h)) - np.sin(r(LAT)) * np.sin(r(de))) / (np.cos(r(LAT)) * np.cos(r(de)))
    return np.degrees(np.arccos(np.clip(c, -1, 1)))


def event(t, body, rise, h):
    """rising or setting of a body nearest to t"""
    for _ in range(5):
        x = swe.calc_ut(t, body, F)[0]
        ha, de = eqh(t, x[0], x[1])
        w = H0(de, h) * (-1 if rise else 1)
        d = ((w - ha + 180) % 360) - 180
        t += d / (360.98565 - (x[3]))
    return t


def day(j):
    noon = j - LON / 360
    ss = event(noon + 0.25, swe.SUN, False, -0.833)
    sr = event(noon + 0.75, swe.SUN, True, -0.833)
    P = np.zeros((2, 7, 3))
    for k, t in enumerate((ss + 0.8 / 24, sr - 1.0 / 24)):
        for i, b in enumerate(B):
            x = swe.calc_ut(t, b, F)[0]
            if b == swe.MOON:
                y = swe.calc_ut(t, b, F | swe.FLG_TOPOCTR)[0]
                P[k, i] = y[0], y[1], x[3]
            else:
                P[k, i] = x[0], x[1], x[3]
    # lunar intervals in degrees of time (1 degree = 4 min); h = +0.125: parallax - refraction - radius
    mr = event(ss, swe.MOON, True, 0.125)
    ms = event(ss, swe.MOON, False, 0.125)
    ms2 = event(sr, swe.MOON, False, 0.125)
    mr2 = event(sr, swe.MOON, True, 0.125)
    L = [(mr - ss) * 360, (ms - ss) * 360, (ms2 - sr) * 360, (sr - mr2) * 360]
    g = swe.calc_ut(ss, swe.MOON, F)[0]
    s = swe.calc_ut(ss, swe.SUN, F)[0]
    return P, L, (ss, sr), (g[0] - s[0]) % 360


def blk(a):
    swe.set_topo(LON, LAT, 30)
    z = [day(j) for j in range(*a)]
    return tuple(np.array([q[i] for q in z]) for i in range(4))


def build(path, procs=4):
    n = 96
    e = np.linspace(J0, J1, n + 1).astype(int)
    with Pool(procs) as p:
        Z = p.map(blk, [(e[i], e[i + 1]) for i in range(n)], chunksize=1)
    P, L, S, El = [np.concatenate([z[i] for z in Z]) for i in range(4)]
    speed = P[..., 2].astype(float)
    speed[..., 1] /= 5  # the Moon is stored with a coarser step
    save_sky(
        path,
        dict(lon=(P[..., 0], Q_LON), lat=(P[..., 1], Q_LAT), speed=(speed, SPEED), L=(L, ARC), El=(El, Q_LON)),
        dict(J0=np.array(J0)),
    )
    print(P.shape)
