"""The eclipse records on BM 31990, BM 34182, BM 47631 and BM 32334, computed with the Swiss Ephemeris.

    pip install pyswisseph
    python eclipses.py

This is the only program besides build_sky.py that needs pyswisseph. Times are for Babylon (32.55 N, 44.42 E);
"degrees" are degrees of time, 1 degree = 4 minutes. The Swiss Ephemeris applies its own value of Delta T.
"""

import numpy as np
import swisseph as swe

from common import jd_to_julian, nice

GEO = (44.42, 32.55, 30.0)
F = swe.FLG_MOSEPH


def horizon(jd, body, what, disc=True):
    """next rising or setting of a body after jd"""
    flag = (swe.CALC_RISE if what == "rise" else swe.CALC_SET) | (0 if disc else swe.BIT_DISC_CENTER)
    return swe.rise_trans(jd, body, flag, GEO, 0, 0, F)[1][0]


def altitude(jd, body):
    x = swe.calc_ut(jd, body, F | swe.FLG_EQUATORIAL | swe.FLG_TOPOCTR)[0]
    return swe.azalt(jd, swe.EQU2HOR, GEO, 0, 0, x[:3])[1]


def date(jd):
    return nice("%d-%02d-%02d" % jd_to_julian(jd + GEO[0] / 360))


def solar(name, y, m, d, text, event):
    """middle of the solar eclipse next to a date, counted from the last sunset or sunrise at Babylon"""
    t = swe.sol_eclipse_when_glob(swe.julday(y, m, d, 0, swe.JUL_CAL) - 3, F)[1][0]
    last = horizon(t - 1.01, swe.SUN, event)
    while horizon(last + 0.1, swe.SUN, event) < t:
        last = horizon(last + 0.1, swe.SUN, event)
    print(f"{name}: text {text}; computed middle of the eclipse on Earth {date(t)}, {(t - last) * 360:.1f}° after sun{event}")


def lunar_search():
    """BM 31990: umbral eclipses seen at Babylon with Venus, Mercury and Saturn up, the last two setting before the end,
    and the Moon at the end of Aquarius"""
    swe.set_topo(*GEO)
    jd, end = swe.julday(-719, 1, 1, 0, swe.JUL_CAL), swe.julday(-39, 1, 1, 0, swe.JUL_CAL)
    total = seen = 0
    planets, both = [], []
    while True:
        r = swe.lun_eclipse_when(jd, F, swe.ECL_TOTAL | swe.ECL_PARTIAL)[1]
        if r[0] > end:
            break
        jd = r[0] + 10
        total += 1
        T = np.linspace(r[2], r[3], 60)  # umbral phase
        if not any(altitude(t, swe.MOON) > 0 and altitude(t, swe.SUN) < 0 for t in T[::4]):
            continue
        seen += 1
        P = {b: np.array([altitude(t, b) for t in T]) for b in (swe.SUN, swe.VENUS, swe.MERCURY, swe.SATURN)}
        together = (P[swe.VENUS] > 0) & (P[swe.MERCURY] > 0) & (P[swe.SATURN] > 0) & (P[swe.SUN] < -4)
        if together.any() and P[swe.MERCURY][-1] < 0 and P[swe.SATURN][-1] < 0:
            year = jd_to_julian(r[0])[0]
            spica = 179 - (201.3 + (year - 2000) * 0.013955 + 2.5)  # shift to the Babylonian zodiac, Spica = 29 Virgo
            lon = (swe.calc_ut(r[0], swe.MOON, F)[0][0] + spica) % 360
            planets.append((date(r[0]), round(lon)))
            if 320 <= lon <= 333:
                both.append(date(r[0]))
    print(f"BM 31990: {total} umbral lunar eclipses 720-40 BCE, {seen} of them visible at Babylon;")
    print(f"   Venus, Mercury, Saturn up, then Mercury and Saturn set: {planets} (longitude of the Moon)")
    print(f"   and the Moon at the end of Aquarius (320-333): {both}")


if __name__ == "__main__":
    solar("BM 47631", -223, 12, 20, "71° after sunset, omitted", "set")
    solar("BM 34182", -226, 3, 3, "the 29th, 16° after sunrise", "rise")
    solar("BM 32334", -332, 10, 27, "[x]+1 double-hours (30° each) after sunrise", "rise")
    lunar_search()
