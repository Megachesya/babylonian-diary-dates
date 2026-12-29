"""Tables of entries written down by a reader.

CSV, UTF-8, one row per entry. Only the columns needed for the entry have to be filled:

  fragment      name of the piece (one file may hold several)
  section       surface + number of the month on it: a0, a1 (after a ruling) ... b0 (other side) ...
  day_from, day_to   night or day number of the Babylonian month; a range if the number is broken
  time          evening | morning | (empty = not known)
  kind          position | sign | enters_sign | station | visibility | not_visible | lunar_interval | month_name
  body          Moon, Mercury, Venus, Mars, Jupiter, Saturn, ? ; alternatives with a slash: Venus/Mars
  relation      in front of | behind | above | below | (empty = broken off)
  target        planet or star, alternatives with a slash (betTau/zetTau). Stars: etaPsc betAri alpAri etaTau alpTau
                betTau zetTau etaGem muGem gamGem alpGem betGem theCnc etaCnc gamCnc delCnc epsLeo alpLeo rhoLeo
                theLeo betVir gamVir alpVir alpLib betLib piSco delSco betSco alpSco theOph betCap gamCap delCap;
                "ζ Tauri" is understood as well
  distance_cubits      1 cubit = 24 fingers
  offset_east_cubits   "having passed ... to the east" (+), "back to the west" (-)
  offset_north_cubits  "high to the north" (+), "low to the south" (-)
  sign          Aries ... Pisces
  event         first | last                               (kind = visibility)
  direction     east | west                                (visibility, station)
  interval      sunset to moonrise, moonrise to sunset, moonset to sunrise, sunrise to moonset,
                moonrise to sunrise, sunset to moonset     (kind = lunar_interval)
  value         degrees of time, or the month number 1-12 (kind = month_name)
  uncertain     1 if the editor or the reader put a question mark
"""

import csv

from .parser import SIGN

KINDS = dict(position="near", sign="sign", enters_sign="reach", station="stat", visibility="vis")
KINDS.update(not_visible="invis", lunar_interval="six", month_name="mon")
TIMES = {"evening": "E", "morning": "M", "": "?"}


GREEK = dict(zip("α β γ δ ε ζ η θ ϑ μ π ρ".split(), "alp bet gam del eps zet eta the the mu pi rho".split()))
CONST = dict(Pis="Psc", Ari="Ari", Tau="Tau", Gem="Gem", Can="Cnc", Leo="Leo", Vir="Vir", Lib="Lib", Sco="Sco")
CONST.update(Oph="Oph", Cap="Cap", Psc="Psc", Cnc="Cnc")


def target(x):
    """'zetTau', 'ζ Tauri' or 'Jupiter' -> the name used by the solver"""
    from .solver import BI, ST

    x = x.strip()
    if x in ST or x in BI:
        return x
    p = x.split()
    if len(p) == 2 and p[0] in GREEK and p[1][:3] in CONST and GREEK[p[0]] + CONST[p[1][:3]] in ST:
        return GREEK[p[0]] + CONST[p[1][:3]]
    raise SystemExit(f"unknown star or planet: {x!r}; see the list at the top of engine2/records.py")


def _f(x):
    return None if x in (None, "") else float(x)


def to_entry(r):
    """CSV row -> entry in the form that solver.py uses."""
    r = {k: (v or "").strip() for k, v in r.items() if k}
    d0 = int(r["day_from"] or 1)
    d1 = int(r.get("day_to") or (d0 if r["day_from"] else 30))
    kind = KINDS[r["kind"]]
    o = dict(side=r["section"][0], seg=int(r["section"][1:] or 0), sub=0, day=list(range(d0, d1 + 1)), kind=kind)
    o.update(q=r.get("uncertain") in ("1", "yes", "true"), ph=TIMES[r.get("time", "")], body=r.get("body", ""), row=r)
    sign = r.get("sign")
    s = next(i for i, x in enumerate(SIGN) if sign.startswith(x)) if sign else None
    if kind == "six":
        o.update(what=r["interval"], val=_f(r["value"]), body="Moon", ph="?")
    elif kind == "mon":
        o.update(val=int(float(r["value"])))
    elif kind == "sign":
        o.update(sign=s, part=None)
    elif kind == "reach":
        o.update(sign=s)
    elif kind == "stat":
        o.update(ew=r.get("direction") or "west")
    elif kind == "vis":
        o.update(what=r["event"], ew=r.get("direction") or None, sign=s)
    elif kind == "near":
        o.update(rel=r.get("relation") or None, tg=[target(x) for x in r["target"].split("/")], cub=_f(r.get("distance_cubits")))
        if _f(r.get("offset_east_cubits")) is not None:
            o["dx"] = _f(r["offset_east_cubits"])
        if _f(r.get("offset_north_cubits")) is not None:
            o["lat"] = _f(r["offset_north_cubits"])
    return o


def load(path, fragment=None):
    """-> {fragment: [entries]}"""
    out = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            n = (r.get("fragment") or "fragment").strip()
            if fragment is None or n == fragment:
                out.setdefault(n, []).append(to_entry(r))
    if not out:
        raise SystemExit(f"no entries for {fragment!r} in {path}")
    return out
