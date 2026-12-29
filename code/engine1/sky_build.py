"""Engine 1: the sky over Babylon for every evening and morning, 720-40 BCE.

Swiss Ephemeris in Moshier mode (no data files needed). Evening = 1.2 h after sunset, morning = 1.2 h
before sunrise. Months begin on the evening when the crescent first becomes visible (Yallop-type limit).
"""

import numpy as np
import swisseph as swe
from multiprocessing import Pool

from common import LAT as Q_LAT, LON as Q_LON, SPEED, save_sky

LAT, LON = 32.55, 44.42
Y0, Y1 = -720, -40  # astronomical years
J0 = int(swe.julday(Y0, 1, 1, 12.0, swe.JUL_CAL))
J1 = int(swe.julday(Y1, 1, 1, 12.0, swe.JUL_CAL))
bod = [swe.SUN, swe.MOON, swe.MERCURY, swe.VENUS, swe.MARS, swe.JUPITER, swe.SATURN]


def alt(jd, lon, lat):
    x = swe.azalt(jd, swe.ECL2HOR, (LON, LAT, 0), 0, 0, (lon, lat, 1))
    return x[0], x[1]


def sunev(jdnoon):
    out = []
    base = jdnoon - LON / 360
    for sgn in (1, -1):
        t = base + (0.25 if sgn == 1 else 0.75)
        for _ in range(2):
            x = swe.calc_ut(t, swe.SUN, swe.FLG_MOSEPH | swe.FLG_EQUATORIAL)[0]
            d = np.radians(x[1])
            f = np.radians(LAT)
            H = np.degrees(np.arccos((np.sin(np.radians(-0.83)) - np.sin(f) * np.sin(d)) / (np.cos(f) * np.cos(d))))
            lst = (swe.sidtime(t) * 15 + LON) % 360
            ha = (lst - x[0] + 180) % 360 - 180
            want = H if sgn == 1 else -H
            t += ((want - ha + 180) % 360 - 180) / 360.98565
        out.append(t)
    return out


def block(r):
    A = np.zeros((r[1] - r[0], 2, 7, 3), np.float32)
    S = np.zeros((r[1] - r[0], 2))
    for i, j in enumerate(range(*r)):
        ss, sr = sunev(float(j))
        S[i] = ss, sr
        for t, jd in ((0, ss + 1.2 / 24), (1, sr - 1.2 / 24)):
            for b, B in enumerate(bod):
                x = swe.calc_ut(jd, B, swe.FLG_MOSEPH | swe.FLG_SPEED)[0]
                if B == swe.MOON:
                    x2 = swe.calc_ut(jd, B, swe.FLG_MOSEPH | swe.FLG_SPEED | swe.FLG_TOPOCTR)[0]
                    A[i, t, b] = x2[0], x2[1], x[3]
                else:
                    A[i, t, b] = x[0], x[1], x[3]
    return A, S


def syzygies(A, S):
    """Latitude of the Moon and time of every full moon (0) and new moon (1), by the evening they follow."""
    el = (A[:, 0, 1, 0] - A[:, 0, 0, 0] + 180) % 360 - 180
    out = {}
    for k, c in enumerate((180.0, 0.0)):
        x = (el - c + 180) % 360 - 180
        idx, lat, jd = [], [], []
        for i in np.where((x[:-1] < 0) & (x[1:] >= 0) & (x[1:] - x[:-1] < 40))[0]:
            t = S[i, 0] - x[i] / (x[i + 1] - x[i]) * (S[i + 1, 0] - S[i, 0])
            for _ in range(5):
                m = swe.calc_ut(t, swe.MOON, swe.FLG_MOSEPH | swe.FLG_SPEED)[0]
                u = swe.calc_ut(t, swe.SUN, swe.FLG_MOSEPH | swe.FLG_SPEED)[0]
                t -= ((m[0] - u[0] - c + 180) % 360 - 180) / (m[3] - u[3])
            idx.append(int(np.searchsorted(S[:, 0], t) - 1))
            lat.append(abs(m[1]))
            jd.append(t)
        out["syz_index%d" % k] = np.array(idx, np.int32)
        out["syz_lat%d" % k] = np.array(lat, np.float32)
        out["syz_jd%d" % k] = np.array(jd)
    return out


def topo():
    swe.set_topo(LON, LAT, 30)


def build(path, procs=4):
    topo()
    n = 16 * 8
    ed = np.linspace(J0, J1, n + 1).astype(int)
    with Pool(procs, initializer=topo) as p:
        Z = p.map(block, [(ed[i], ed[i + 1]) for i in range(n)], chunksize=1)
    A = np.concatenate([z[0] for z in Z])
    S = np.concatenate([z[1] for z in Z])
    # first visibility of the crescent
    ms = []
    k = 0
    N = len(A)
    el = (A[:, 0, 1, 0] - A[:, 0, 0, 0] + 180) % 360 - 180
    i = 1
    while i < N - 40:
        if el[i - 1] < 0 <= el[i]:
            for d in range(0, 5):
                q = i + d
                jd = S[q, 0]
                s = swe.calc_ut(jd, swe.SUN, swe.FLG_MOSEPH)[0]
                m = swe.calc_ut(jd, swe.MOON, swe.FLG_MOSEPH | swe.FLG_TOPOCTR)[0]
                a1, h1 = alt(jd, s[0], s[1])
                a2, h2 = alt(jd, m[0], m[1])
                daz = abs((a1 - a2 + 180) % 360 - 180)
                arcv = h2 - h1
                need = 10.3743 - 0.0137 * daz - 0.0097 * daz * daz
                if arcv > need:
                    ms.append((q, arcv - need))
                    break
            i += 25
        else:
            i += 1
    ms = np.array(ms)
    print(A.shape, len(ms), np.bincount(np.diff(ms[:, 0]).astype(int))[27:33])
    speed = A[..., 2].astype(float)
    speed[..., 1] /= 5  # the Moon is stored with a coarser step
    seconds = (S - J0 - np.arange(len(S))[:, None]) * 86400
    save_sky(
        path,
        dict(lon=(A[..., 0], Q_LON), lat=(A[..., 1], Q_LAT), speed=(speed, SPEED), S=(seconds, (1.0, False))),
        dict(ms=ms[:, 0].astype(np.int32), J0=np.array(J0), **syzygies(A, S)),
    )
