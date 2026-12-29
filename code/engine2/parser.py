"""Engine 2, step 1: the English translation of a diary (eBL) -> entries. Written independently of engine 1.

Everything that the editor restored in [square brackets] is dropped first.
"""

import re
import json

STAR = {
    "Piscium": ["eta"],
    "Arietis": ["alp", "bet"],
    "Tauri": ["alp", "bet", "zet", "eta"],
    "Geminorum": ["alp", "bet", "gam", "eta", "mu"],
    "Cancri": ["gam", "del", "eta", "the"],
    "Leonis": ["alp", "eps", "rho", "the"],
    "Virginis": ["alp", "bet", "gam"],
    "Librae": ["alp", "bet"],
    "Scorpii": ["alp", "bet", "del", "pi"],
    "Ophiuchi": ["the"],
    "Capricorni": ["bet", "gam", "del"],
}
CON = {
    "Piscium": "Psc",
    "Arietis": "Ari",
    "Tauri": "Tau",
    "Geminorum": "Gem",
    "Cancri": "Cnc",
    "Leonis": "Leo",
    "Virginis": "Vir",
    "Librae": "Lib",
    "Scorpii": "Sco",
    "Ophiuchi": "Oph",
    "Capricorni": "Cap",
}
GR = {
    "α": "alp",
    "β": "bet",
    "γ": "gam",
    "δ": "del",
    "ε": "eps",
    "ζ": "zet",
    "η": "eta",
    "θ": "the",
    "ϑ": "the",
    "μ": "mu",
    "π": "pi",
    "ρ": "rho",
}
SIGN = [
    "Aries",
    "Taurus",
    "Gemini",
    "Cancer",
    "Leo",
    "Virgo",
    "Libra",
    "Scorp",
    "Sagittarius",
    "Capricorn",
    "Aquarius",
    "Pisces",
]
PL = "Mercury|Venus|Mars|Jupiter|Saturn"
FR = {
    "½": 0.5,
    "1/4": 0.25,
    "⅓": 1 / 3,
    "⅔": 2 / 3,
    "⅚": 5 / 6,
    "¼": 0.25,
    "¾": 0.75,
    "5/6": 5 / 6,
    "1/2": 0.5,
    "2/3": 2 / 3,
    "1/3": 1 / 3,
}


def strip(s):
    """drop [brackets]; a word cut by a bracket stays; of a number the visible part stays, marked ~"""
    out = []
    i = 0
    n = len(s)
    while i < n:
        c = s[i]
        if c == "[":
            j = s.find("]", i)
            j = n if j < 0 else j
            q = s[i + 1 : j]
            prev = s[i - 1] if i else " "
            nxt = s[j + 1] if j + 1 < n else " "
            a = ""
            b = ""
            if prev.isalpha() and q[:1].isalpha():
                a = re.match(r"[^\W\d]+", q)[0]
            if nxt.isalpha() and q[-1:].isalpha():
                b = re.search(r"[^\W\d]+$", q)[0]
            if a and a == q:
                out.append(a)
            else:
                mid = (
                    " … "
                    if (
                        "…" in q
                        or i == 0
                        or j >= n - 1
                        or re.search(r"[Nn]ight of|\d(?:th|st|nd|rd)\b|[Tt]he \d", q)
                        or len(q) > 60
                    )
                    else " ~ "
                )
                if nxt.isdigit() and q[-1:].isdigit():
                    b = "§"  # the leading digit is restored
                out.append(a + mid + b)
            i = j + 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def norm(s):
    s = re.sub(r"@(?:sup|i|sub)\{([^}]*)\}", r"\1", s)
    s = (
        s.replace("@akk{", "")
        .replace("}", "")
        .replace("(moon)", "moon")
        .replace("(the moon)", "the moon")
        .replace("(Mars)", "")
    )
    return s


def lines(d):
    """[(side, section, text)]: a new section after every ruling"""
    side = "f"
    seg = 0
    out = []
    buf = []

    def fl():
        nonlocal buf
        if buf:
            out.append((side, seg, " ".join(buf)))
        buf = []

    for l in d["atf"].split("\n"):
        if l.startswith("@"):
            fl()
            side = "".join(l[1:].split()[:2] if l.startswith("@face") else l[1:].split()[:1]).rstrip("?!*") or "f"
            if side in ("left", "top", "bottom", "right"):
                side = "edge"
            seg = 0
        elif "ruling" in l and l.startswith("$"):
            fl()
            seg += 1
        elif l.startswith("#tr.en"):
            buf.append(norm(re.sub(r"^#tr\.en(\.\([^)]*\))?:?\s*", "", l)))
    fl()
    return out


Q = r"(?:(?:~ |… )?(?:\d+\??\+?)?\s?(?:½|⅓|⅔|⅚|¼|¾|5/6)?\??\s?)"


def num(s):
    s = s.strip()
    v = 0
    ok = False
    for k, f in FR.items():
        if k in s:
            v += f
            s = s.replace(k, " ")
            ok = True
    m = re.search(r"\d+", s)
    if m:
        v += int(m[0])
        ok = True
    return v if ok else None


qty = r"(?P<q>(?:x ?\+ ?)?(?:\d+\??\s?)?(?:½|⅓|⅔|⅚|5/6|1/2|2/3|1/3|1/4|¼|¾)?\??\s?(?:cubits?|fingers?|°)\??(?: \d+\?? fingers?)?)"
rel = r"(?P<r>in front of|behind|above|below)"
starre = r"(?:(?P<g>[α-ωϑ](?: ?/ ?[α-ωϑ])*)\?? )?\s*(?P<c>" + "|".join(CON) + r")(?P<cq>\?)?"
P_OBS = re.compile(
    r"(?:(?P<s>the moon|"
    + PL
    + r")\??,? (?:was|stood|being|~|…|having been)\s*,?\s*)?(?:it stood |stood )?(?:(?P<e>~|…) )?(?:"
    + qty
    + r"\s*)?(?P<gap>… |~ )*(?:"
    + rel
    + r"\??\s+)?(?:[,;] )?(?:~ |… )?(?P<t>"
    + starre
    + r"|(?P<p>"
    + PL
    + r")(?P<pq>\?)?)"
)
P_LAT = re.compile(
    r"^[\s,;]*(?:the moon|it|"
    + PL
    + r")?\s*being\s+"
    + qty.replace("?P<q>", "?P<q2>")
    + r"\s*(?:~ |… )?(?P<h>high|low|back)(?: to)?"
)
P_PASS = re.compile(
    r"^[\s,;]*(?:the moon|it|" + PL + r")?\s*having passed\s+(?:" + qty.replace("?P<q>", "?P<q2>") + r"|a little)?"
)


def cub(q):
    if not q:
        return None
    if "°" in q and "cubit" not in q and "finger" not in q:
        return None
    v = 0
    m = re.match(r"(.*?)cubits?", q)
    if m:
        a = num(m[1])
        v += a if a is not None else 0
        if a is None:
            return None
        q = q[m.end() :]
    m = re.match(r"(.*?)fingers?", q)
    if m:
        a = num(m[1])
        if a is not None:
            v += a / 24
    return v


def parse(d, strict=True):
    obs = []
    S = lines(d)
    for si, (side, seg, t) in enumerate(S):
        if strict:
            t = strip(t)
        t = re.sub(r"\s+", " ", t).replace(" ,", ",").replace("conjunction", "")
        t = re.sub(r"\((?:the 1st |of |which )[^)]*\)", "", t)
        t = re.sub(r"(\d+) ?(?:st|nd|rd|th)(\?)?", r"\1th\2", t)
        # events in order
        ev = []
        for m in re.finditer(
            r"([Nn]ight)(?: ~)? of the (x ?\+ ?)?(§)?(\d+)(\+)?(?:th)?(\?)?|([Tt]he|[Aa]round the|from the|until the|and the|\(and\) the) (x ?\+ ?)?(§)?(\d+)(\+)?(?:th)(\?)?|\bNight\b(?! ?(?:~ )?of)|…",
            t,
        ):
            if m[0] == "…":
                ev.append((m.start(), "gap", None, 0))
                continue
            if m[1]:
                n = int(m[4])
                k = "N"
                unc = bool(m[2] or m[3] or m[5])
                q = bool(m[6])
            elif m[7]:
                n = int(m[10])
                unc = bool(m[8] or m[9] or m[11])
                q = bool(m[12])
                k = "D" if m[7].lower() in ("the",) else "x"
                if re.search(
                    r"first appearance on $|on $|equivalent|level[^.]*$|(barley|dates|mustard|cress|sesame|wool)[^.]*$",
                    t[max(0, m.start() - 60) : m.start()],
                ):
                    k = "x"
            else:
                ev.append((m.start(), "N?", None, 0))
                continue
            if n > 30:
                continue
            ds = [n]
            if m[3] or m[9]:
                ds = [x for x in (n, n + 10, n + 20) if x <= 30] if n < 10 else [n]
            if m[5] or m[11]:
                ds = list(range(n + 1, min(30, n + 9) + 1)) if n in (10, 20) else list(range(n, min(30, n + 5) + 1))
            if m[2] or m[8]:
                ds = [x for x in (n, n + 10, n + 20) if x <= 30]
            ev.append((m.start(), k, ds, q))
        marks = [e for e in ev if e[1] in ("N", "D")]
        # a new month without a ruling: the day number falls by more than 6
        sub = 0
        last = None
        mk = []
        for e in marks:
            if last is not None and min(e[2]) < max(last) - 6 and max(e[2]) < max(last) - 6:
                sub += 1
            last = e[2]
            mk.append((e[0], e[1], e[2], e[3], sub))

        def when(pos, end=None):
            prev = [m for m in mk if m[0] <= pos]
            nxt = [m for m in mk if m[0] > pos]
            gap = False
            if prev:
                gap = any(e[1] in ("gap", "N?") for e in ev if prev[-1][0] < e[0] < pos)
                sb = prev[-1][4]
            else:
                sb = 0
                gap = True
            if prev and not gap:
                return prev[-1][1], prev[-1][2], sb, prev[-1][3]
            a = min(prev[-1][2]) if prev else 1
            b = 30
            if nxt and not any(e[1] in ("gap", "N?") for e in ev if (end or pos) <= e[0] < nxt[0][0]):
                # directly before "the Nth" (day) it is night N; before "night of the Nth" it is N-1
                k_ = 0 if nxt[0][1] == "D" else 1
                ds = [x - k_ for x in nxt[0][2] if x - k_ >= 1]
                if ds and (nxt[0][4] == sb or not prev):
                    return "=", ds, nxt[0][4], nxt[0][3]
            if nxt and nxt[0][4] == sb:
                b = max(nxt[0][2]) - (0 if nxt[0][1] == "D" else 1)
            if b < a:
                b = a
            return "?", list(range(a, b + 1)), sb, False

        base = dict(side=side, seg=seg)

        def phase(pos, k):
            a = max([m[0] for m in mk if m[0] <= pos] + [max(0, pos - 400)])
            z = t[a:pos]
            if "…" in z:
                z = z[z.rindex("…") :]
            best = [
                (z.rfind(w), v)
                for w, v in (
                    ("beginning of the night", "E"),
                    ("first part of the night", "E"),
                    ("last part of the night", "M"),
                    ("morning watch", "M"),
                    ("in the morning", "M"),
                )
            ]
            p, v = max(best)
            return v if p >= 0 else "?"

        used = []
        for m in P_OBS.finditer(t):
            if not (m["r"] or (m["q"] and m["c"])):
                continue
            if m["p"] and not m["r"]:
                continue
            if m["q"] and "°" in m["q"] and "cubit" not in m["q"]:
                continue
            pos = m.start()
            k, ds, sb, dq = when(pos, m.end())
            sj = m["s"]
            if not sj:
                pre = t[max(0, pos - 45) : pos]
                mm = re.search(r"(the moon|" + PL + r")[^.;…~]*$", pre)
                if mm:
                    sj = mm[1]
            body = {"the moon": "Moon"}.get(sj, sj) if sj else "?"
            if m["c"]:
                gs = [GR[x] for x in re.findall(r"[α-ωϑ]", m["g"] or "") if x in GR] or STAR[m["c"]]
                tg = [g + CON[m["c"]] for g in gs]
            else:
                tg = [m["p"]]
            if tg == [body]:
                continue
            ph_ = phase(pos, k)
            if ph_ == "?" and body in ("Moon", "?"):
                ph_ = "E" if max(ds) <= 13 else "M" if min(ds) >= 17 else "?"
            o = dict(
                base,
                kind="near",
                sub=sb,
                day=ds,
                dk=k,
                ph=ph_,
                body=body,
                rel=m["r"],
                cub=cub(m["q"]),
                tg=tg,
                q=bool(m["cq"] or m["pq"] or dq or "?" in (m["q"] or "")),
                txt=m[0].strip(),
                pos=pos,
            )
            rest = t[m.end() : m.end() + 160]
            l = P_LAT.match(rest)
            if l and l["h"] in ("high", "low") and cub(l["q2"]) is not None:
                o["lat"] = cub(l["q2"]) * (1 if l["h"] == "high" else -1)
                o["txt"] += l[0]
            elif l and l["h"] == "back":
                o["dx"] = -(cub(l["q2"]) or 0.2)
                o["txt"] += l[0]
            l = P_PASS.match(rest)
            if l:
                o["dx"] = (cub(l["q2"]) if l["q2"] else 0.15) or 0.15
                o["txt"] += l[0]
            obs.append(o)
        for m in re.finditer(
            r"("
            + PL
            + r")\??(?=[ ,])(?P<mid>(?:(?!"
            + PL
            + r"|\. ).){0,70}?)\b(?:was |)in (the beginning of |the end of |the middle of )?("
            + "|".join(SIGN)
            + r")\w*(\?)?",
            t,
        ):
            mid = m["mid"]
            if "appearance" in mid or "reached" in mid or "…" in mid or "stationary" in mid:
                continue
            a, b = 1, 30
            if "beginning of the month" in mid:
                a, b = 1, 10
            elif "middle of the month" in mid:
                a, b = 1, 17
            elif "end of the month" in mid:
                a, b = 20, 30
            obs.append(
                dict(
                    base,
                    kind="sign",
                    sub=0,
                    day=list(range(a, b + 1)),
                    any=1,
                    body=m[1],
                    sign=[i for i, s in enumerate(SIGN) if s == m[4]][0],
                    part=m[3],
                    q=bool(m[5]) or t[m.end(1) : m.end(1) + 1] == "?",
                    ph="?",
                    txt=m[0],
                    pos=m.start(),
                )
            )
            r2 = t[m.end() : m.end() + 70]
            m2 = re.match(
                r",? (?:until|at|in|from|around) the (end|middle|beginning) of the month,?(?: was)? in (?:the \w+ of )?("
                + "|".join(SIGN)
                + r")",
                r2,
            )
            if m2:
                obs.append(
                    dict(
                        base,
                        kind="sign",
                        sub=0,
                        day=list(range(20, 31)) if m2[1] == "end" else list(range(8, 23)),
                        any=1,
                        body=m[1],
                        sign=[i for i, s in enumerate(SIGN) if s == m2[2]][0],
                        part=None,
                        q=False,
                        ph="?",
                        txt=m[1] + m2[0],
                        pos=m.start() + 1,
                    )
                )
        for m in re.finditer(
            r"("
            + PL
            + r")(\?)?’s? (?:~ )?(first|last) appearance(?: ~)?(?: in the (east|west))?(?:[ ,~]*in (the beginning of |the end of |the middle of )?("
            + "|".join(SIGN)
            + r"))?(\?)?",
            t,
        ):
            k, ds, sb, dq = when(m.start(), m.end())
            obs.append(
                dict(
                    base,
                    kind="vis",
                    sub=sb,
                    day=ds,
                    body=m[1],
                    what=m[3],
                    ew=m[4],
                    sign=([i for i, s in enumerate(SIGN) if s == m[6]] or [None])[0],
                    q=bool(m[2] or m[7] or dq),
                    ph="?",
                    txt=m[0],
                    pos=m.start(),
                )
            )
        for m in re.finditer(r"(" + PL + r")(\?)? (?:~ )?became stationary to the (east|west)", t):
            k, ds, sb, dq = when(m.start(), m.end())
            obs.append(
                dict(
                    base,
                    kind="stat",
                    sub=sb,
                    day=ds,
                    body=m[1],
                    ew=m[3],
                    q=bool(m[2]),
                    ph="?",
                    txt=m[0],
                    pos=m.start(),
                )
            )
        for m in re.finditer(r"(" + PL + r")(\?)? (?:~ )?reached (" + "|".join(SIGN) + r")", t):
            k, ds, sb, dq = when(m.start(), m.end())
            w = re.search(r"round the (\d+)th\??,? $", t[max(0, m.start() - 25) : m.start()])
            if w:
                ds = [int(w[1])]
            obs.append(
                dict(
                    base,
                    kind="reach",
                    sub=sb,
                    day=ds,
                    body=m[1],
                    sign=[i for i, s in enumerate(SIGN) if s == m[3]][0],
                    q=bool(m[2]),
                    ph="?",
                    txt=m[0],
                    pos=m.start(),
                )
            )
        for m in re.finditer(
            r"((?:"
            + PL
            + r")(?:\??(?:,| and|, and) (?:"
            + PL
            + r"))*)\??,? which had set, (?:was|were) not (?:visible|~)",
            t,
        ):
            for b in re.findall(PL, m[1]):
                obs.append(
                    dict(
                        base,
                        kind="invis",
                        sub=0,
                        day=list(range(1, 31)),
                        body=b,
                        q=False,
                        ph="?",
                        txt=b + " not visible",
                        pos=m.start(),
                    )
                )
        for m in re.finditer(
            r"(sunset to moonrise|moonrise to sunset|sunrise to moonset|moonset to sunrise|moonrise to sunrise|sunset to moonset): (?:(\d+)(\?)?°(\?)?)?(?: ?(\d+)(?:′|\.'|\.’|`)\??)?(?=[ ;,.?])",
            t,
        ):
            if not (m[2] or m[5]):
                continue
            if re.search(
                r"x ?\+ ?$|\+ ?$",
                t[max(0, m.start(2) - 3 if m[2] else m.start()) : m.start(2) if m[2] else m.start()],
            ):
                continue
            v = (int(m[2]) if m[2] else 0) + (int(m[5]) / 60 if m[5] else 0)
            if "…" in t[m.end(1) : m.start(2)] if m[2] else False:
                continue
            k, ds, sb, dq = when(m.start(), m.end())
            obs.append(
                dict(
                    base,
                    kind="six",
                    sub=sb,
                    day=ds,
                    body="Moon",
                    what=m[1],
                    val=v,
                    q=bool(m[3] or m[4] or dq),
                    ph="?",
                    txt=m[0],
                    pos=m.start(),
                )
            )
        for m in re.finditer(r"\bMonth (XII2|XII|XI|IX|X|VIII|VII|VI2|VI|IV|V|III|II|I)(\?)?(?=[ ,])", t):
            obs.append(
                dict(
                    base,
                    kind="mon",
                    sub=0,
                    day=[1],
                    body="",
                    val=["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"].index(
                        m[1].replace("2", "")
                    )
                    + 1,
                    q=bool(m[2]),
                    ph="?",
                    txt=m[0],
                    pos=m.start(),
                )
            )
    # remove duplicates
    seen = set()
    o2 = []
    for o in sorted(obs, key=lambda o: (o["side"], o["seg"], o["pos"])):
        k = (
            o["side"],
            o["seg"],
            o["kind"],
            o["body"],
            str(o.get("tg")),
            str(o.get("sign")),
            str(o["day"][:1]),
            str(o.get("what")),
            o.get("cub"),
        )
        if k in seen:
            continue
        seen.add(k)
        o2.append(o)
    from_st = set(
        "etaPsc betAri alpAri etaTau alpTau betTau zetTau etaGem muGem gamGem alpGem betGem theCnc etaCnc gamCnc delCnc epsLeo alpLeo rhoLeo theLeo betVir gamVir alpVir alpLib betLib piSco delSco betSco alpSco theOph betCap gamCap delCap Mercury Venus Mars Jupiter Saturn".split()
    )
    for o in o2:
        if o["kind"] == "near":
            o["tg"] = [t for t in o["tg"] if t in from_st]
    return [o for o in o2 if o["kind"] != "near" or o["tg"]]
