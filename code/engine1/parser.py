"""Engine 1, step 1: the English translation of a diary (eBL, "#tr.en" lines) -> astronomical entries.

Strict reading: numbers, days, stars, planets, signs and prepositions that the editor restored in
[square brackets] are thrown away before anything is read.
"""

import re
import json

PL = {"moon": 1, "mercury": 2, "venus": 3, "mars": 4, "jupiter": 5, "saturn": 6}
SG = [
    "aries",
    "taurus",
    "gemini",
    "cancer",
    "leo",
    "virgo",
    "libra",
    "scorpius",
    "sagittarius",
    "capricorn",
    "aquarius",
    "pisces",
]
SGX = {"capricornus": "capricorn", "scorpio": "scorpius", "sagittarus": "sagittarius"}
CON = {
    "piscium": "Psc",
    "arietis": "Ari",
    "tauri": "Tau",
    "geminorum": "Gem",
    "cancri": "Cnc",
    "leonis": "Leo",
    "virginis": "Vir",
    "librae": "Lib",
    "scorpii": "Sco",
    "ophiuchi": "Oph",
    "capricorni": "Cap",
    "aquarii": "Aqr",
    "sagittarii": "Sgr",
}
FR = {
    "½": 0.5,
    "⅓": 1 / 3,
    "⅔": 2 / 3,
    "⅚": 5 / 6,
    "¼": 0.25,
    "¾": 0.75,
    "⅙": 1 / 6,
    "5/6": 5 / 6,
    "1/2": 0.5,
    "2/3": 2 / 3,
    "1/3": 1 / 3,
}
ROM = {
    "I": 1,
    "II": 2,
    "III": 3,
    "IV": 4,
    "V": 5,
    "VI": 6,
    "VII": 7,
    "VIII": 8,
    "IX": 9,
    "X": 10,
    "XI": 11,
    "XII": 12,
}
NUM = r"(?:\d+(?: ?[½⅓⅔⅚¼¾⅙])?|[½⅓⅔⅚¼¾⅙])"


def num(s):
    s = s.strip()
    v = 0
    for k, x in FR.items():
        if k in s and "/" not in k:
            v += x
            s = s.replace(k, "")
    s = s.strip()
    return v + (float(s) if s else 0)


STAR = r"(?P<s>[α-ω](?:/[α-ω])?) (?P<c>" + "|".join(CON) + ")"
BODY = r"(?P<b>moon|mercury|venus|mars|jupiter|saturn)"


def amount(t):
    """distance in cubits at the end of the phrase before the preposition; None = not readable"""
    m = re.search(
        r"(" + NUM + r")(?:\?)? cubits?(?: (?:and )?(" + NUM + r")(?:\?)? fingers?)?(?: to the [a-z]+)?\s*$", t
    )
    if m:
        return num(m[1]) + (num(m[2]) / 24 if m[2] else 0)
    m = re.search(r"(" + NUM + r")(?:\?)? fingers?\s*$", t)
    if m:
        return num(m[1]) / 24
    m = re.search(r"(" + NUM + r")(?:\?)?°\s*$", t)
    if m:
        return num(m[1]) / 2.2
    if re.search(r"a little\s*$", t):
        return 0.25
    return None


KEYW = (
    set(
        """mercury venus mars jupiter saturn sirius front behind above below east west north south sunset sunrise moonset moonrise appearance rising setting
acronychal stationary eclipse eclipsed solar lunar solstice equinox reached first last""".split()
    )
    | set(SG)
    | set(SGX)
    | set(CON)
)


def norm(t):
    t = re.sub(r"@(?:sup|sub|i|b)\{([^}]*)\}", lambda m: m[1], t)
    t = re.sub(r"@note\{.*?\}|\^[^\^]*\^", " ", t)
    for a, b in (
        ("ϑ", "θ"),
        ("ϱ", "ρ"),
        ("ϕ", "φ"),
        ("ϵ", "ε"),
        ("º", "°"),
        ("˚", "°"),
        ("´", "'"),
        ("’", "'"),
        ("′", "'"),
        ("...", "…"),
        ("⸢", ""),
        ("⸣", ""),
        ("\u0323", ""),
        (".'", "'"),
        ("\u2006", " "),
    ):
        t = t.replace(a, b)
    return t


def strict(t):
    """drop what the editor restored in [ ]: numbers and key words that stand wholly in brackets -> ¿ / …"""
    if "]" in t and ("[" not in t or t.index("]") < t.index("[")):
        t = "[" + t
    dep = 0
    ch = []
    ins = []
    for c in t:
        if c == "[":
            dep += 1
            continue
        if c == "]":
            dep = max(0, dep - 1)
            continue
        ch.append(c)
        ins.append(dep > 0)
    q = "".join(ch)
    out = []
    last = 0
    for m in re.finditer(r"[^\s,;:.()'°/+–-]+", q):
        w = m[0]
        I = ins[m.start() : m.end()]
        r = None
        if re.search(r"[\d½⅓⅔⅚¼¾⅙]", w):
            if any(I):
                r = "…" if re.search(r"\d(st|nd|rd|th)", w) else "¿"
        elif all(I):
            wl = w.lower().rstrip("?!*")
            if wl in KEYW or re.fullmatch(r"[α-ω]", wl) or re.fullmatch(r"(i{1,3}|iv|v|vi{1,3}|ix|x|xi|xii)", wl):
                r = "¿"
        if r:
            out.append(q[last : m.start()] + r)
            last = m.end()
    return "".join(out) + q[last:]


STRICT = True


def clean(t, st=None):
    t = norm(t)
    if STRICT if st is None else st:
        t = strict(t)
    # an unfinished number "1+[x" -> unknown
    t = re.sub(r"(\d+)\+ ?\[?(?:x|\.\.\.|…)\]?", r"≥\1", t)
    t = re.sub(r"\[?x ?\]? ?\+ ?\]?(\d+)", r"~\1", t)
    t = re.sub(r"[\[\]⟨⟩<>]", "", t)
    for a, b in (("5/6", "⅚"), ("1/2", "½"), ("2/3", "⅔"), ("1/3", "⅓"), ("1/4", "¼"), ("3/4", "¾"), ("1/6", "⅙")):
        t = re.sub(r"(?<![\d/])" + a + r"(?![\d/])", b, t)
    t = re.sub(r"\s+", " ", t).lower()
    t = re.sub(
        r"\(?\(?ideal\)? (?:first|last) appearance (?:on|around)? ?(?:the )?[^ ,;.]*(?: of month [ivx]+)?", " ", t
    )
    return t


def parse(atf):
    """-> list of sections: {'surf','sep','ev':[...],'mon':month number|None}"""
    ch = []
    cur = None
    surf = "obverse"
    day = None

    def new(sep):
        nonlocal cur, day, gapf
        cur = dict(surf=surf, sep=sep, ev=[], mon=None, days=[], seq=[("gap",)])
        ch.append(cur)
        day = None
        gapf = True

    gapf = True
    new("start")
    order = 0
    lines = atf.split("\n")
    dpos = 0
    dline = -9
    cday = False
    dayq = False
    aro = False
    nig = False
    for lineno, ln in enumerate(lines):
        if ln.startswith("@"):
            w = ln[1:].split()
            if w and re.match(r"(obverse|reverse|edge|top|bottom|left|right|column)", w[0]):
                if w[0] == "column":
                    surf = surf.split("|")[0] + "|" + " ".join(w[1:])
                else:
                    surf = w[0].rstrip("?!*")
                new("surface")
            continue
        if ln.startswith("$") and "rul" in ln:
            new("rule")
            continue
        m = re.match(r"#tr\.en[^:]*: ?(.*)", ln)
        if not m:
            continue
        t = clean(m[1])
        if "…" not in t and t.count(" ") < 1:
            continue
        # months given by name
        toks = []

        def _len(m):
            w = m[0]
            k = 30 if "follow" in w else 29 if "identical" in w else 0
            toks.append((m.start(), "len", dict(k="len", v=k, q="?" in w)))
            return re.sub(r"\d", "#", w)

        t = re.sub(
            r"\(?(?:the )?(?:1st|¿|…)?\??\)?,? ?\(?of which[^;.]{0,70}?(?:preceding month|preceding|30th)\)?", _len, t
        )
        for m in re.finditer(
            r"(that month, the equivalent|at that time,|the river level|that month,|the equivalent)", t
        ):
            toks.append((m.start(), "sum", 0))
        for m in re.finditer(r"[;.]", t):
            toks.append((m.start(), "cl", 0))
        for m in re.finditer(r"\bmonth (i{1,3}|iv|v|vi{1,3}|ix|x|xi|xii)(₂|2|b)?\b", t):
            if re.search(r"(from|to|until|of|in)\s*$", t[max(0, m.start() - 12) : m.start()]):
                continue
            toks.append((m.start(), "mon", (ROM[m[1].upper()], bool(m[2]))))
        for m in re.finditer(
            r"(night of the |around the |the |from the |until the |to the )?(?<![~≥+\d])(\d{1,2})(?:st|nd|rd|th)(\?)?",
            t,
        ):
            p = m[1] or ""
            toks.append((m.start(), "day", (int(m[2]), "night" in p, "around" in p, p.strip(), bool(m[3]))))
        for m in re.finditer(
            r"(first part of the night|beginning of the night|last part of the night|middle part of the night|middle of the night|before sunrise|after sunset)",
            t,
        ):
            toks.append(
                (
                    m.start(),
                    "part",
                    {"f": 0, "b": 0, "l": 1, "m": 0.5, "a": 0}[m[1][0]] if m[1] != "before sunrise" else 1,
                )
            )
        for m in re.finditer("…", t):
            toks.append((m.start(), "gap", 0))
        # position relative to a star or a planet
        for m in re.finditer(
            r"(in front of|behind|above|below|balanced with|to the east of|to the west of)\s*(?:the (?:bright|southern|northern|rear|front) star of )?(?:"
            + STAR
            + r"|(?P<p2>mercury|venus|mars|jupiter|saturn))",
            t,
        ):
            back = t[max(0, m.start() - 110) : m.start()]
            seg = re.split(r"[.;:]|\bnight of\b|\bpart of the night\b|\bbeginning of the night\b", back)[-1]
            am = amount(seg)
            gap = "…" in seg
            bs = [(x.end(), x[1]) for x in re.finditer(BODY, seg)]
            body = bs[-1][1] if bs else None
            q = "?" in t[m.start() : m.end() + 1]
            tgt = ("star", m["s"], CON[m["c"]]) if m["s"] else ("pl", m["p2"])
            # the qualification that follows
            aft = re.split(r"[.;:]|\bnight of\b|\bpart of the night\b", t[m.end() : m.end() + 150])[0]
            ex = ey = None
            a = re.search(
                r"(?:moon|venus|mars|mercury|jupiter|saturn|it)?\s*(?:having|being|stood)?[^.;]*?("
                + NUM
                + r"|a little)(?:\?)?(?: cubits?)?(?: ("
                + NUM
                + r") fingers?)?(?: fingers?)? ?(back to the west|to the east|high to the north|low to the south|to the west|passed to the east)",
                aft,
            )
            sm = re.search(r"the (moon) (?:having|being)", aft)
            if body is None and sm:
                body = "moon"
            for a in re.finditer(
                r"("
                + NUM
                + r"|a little)\??( cubits?| fingers?)?(?: ("
                + NUM
                + r")\??( fingers?))? ?(?:passed )?(back to the west|to the east|high to the north|low to the south)",
                aft,
            ):
                v = (
                    0.3
                    if a[1] == "a little"
                    else (num(a[1]) / (24 if a[2] and "finger" in a[2] else 1) + (num(a[3]) / 24 if a[3] else 0))
                )
                k = a[5]
                if k == "back to the west":
                    ex = -v
                elif k == "to the east":
                    ex = v
                elif k.startswith("high"):
                    ey = v
                else:
                    ey = -v
            toks.append((m.start(), "rel", dict(k="rel", body=body, rel=m[1], tgt=tgt, am=am, ex=ex, ey=ey, q=q)))
        used = [(x[0], x[2]["tgt"][1:]) for x in toks if x[1] == "rel" and x[2]["tgt"][0] == "star"]
        for m in re.finditer(STAR, t):
            if re.search(
                r"(?:in front of|behind|above|below|balanced with|to the east of|to the west of)\s*(?:the (?:bright|southern|northern|rear|front) star of )?$",
                t[max(0, m.start() - 60) : m.start()],
            ):
                continue
            back = re.split(
                r"[.;:]|\bnight of\b|\bpart of the night\b|\bbeginning of the night\b",
                t[max(0, m.start() - 90) : m.start()],
            )[-1]
            if "halo" in back or "eclips" in back or "stood in" in t[m.end() : m.end() + 30]:
                continue
            bs = [x[1] for x in re.finditer(BODY, back)]
            toks.append(
                (
                    m.start(),
                    "rel",
                    dict(
                        k="rel",
                        body=bs[-1] if bs else None,
                        rel="any",
                        tgt=("star", m["s"], CON[m["c"]]),
                        am=None,
                        ex=None,
                        ey=None,
                        q="?" in t[m.start() : m.end() + 1],
                    ),
                )
            )
        for m in re.finditer(
            r"((?:(?:mercury|venus|mars|jupiter|saturn),? (?:and )?)+)which had set,? (?:was|were) not visible", t
        ):
            for x in re.finditer("(mercury|venus|mars|jupiter|saturn)", m[1]):
                toks.append((m.start(), "pha", dict(k="pha", body=x[1], ph=("invisible", None), q=False)))
        # planets in zodiacal signs
        for m in re.finditer(
            r"\b(?:in|reached) (?:the (?:beginning|end|middle) of )?(" + "|".join(SG + list(SGX)) + r")\b(\?)?", t
        ):
            sgn = SG.index(SGX.get(m[1], m[1]))
            w = re.search(r"(beginning|end|middle) of $", t[: m.start(1)])
            rch = m[0].startswith("reached")
            back = t[max(0, m.start() - 120) : m.start()]
            seg = re.split(r"[.;]", back)[-1]
            pm = re.findall(r"(until|in|at|from)? ?the (beginning|middle|end) of the month", seg)
            per = pm[-1] if pm else None
            seg = re.split(r"\bin (?:the \w+ of )?(?:" + "|".join(SG) + r")\b", seg)[-1]
            seg = re.split("…", seg)[-1]
            bs = [x[1] for x in re.finditer(BODY, seg)]
            if not bs:
                sg0 = re.split("…", re.split(r"[.;]", back)[-1])[-1]
                bs = [x[1] for x in re.finditer(BODY, sg0)]
                if not bs or "moon" in bs or not per:
                    continue
                bs = bs[-1:]
            um = re.match(r"\??,? (?:in|at|until|around) the (middle|end) of the month", t[m.end() :])
            if per is None and um:
                per = ("upto", um[1])
            omi = "omitted" in re.split(r"[.;]", t[m.end() : m.end() + 60])[0]
            ph = re.search(
                r"(first appearance|last appearance|acronychal rising|rising to daylight|opposition|stationary|stationariness)(?: (?:in|to|towards) the (east|west))?",
                seg,
            )
            if ph:
                bs = bs[-1:]
            if ph and bs == ["moon"]:
                continue
            for b in bs:
                toks.append(
                    (
                        m.start(),
                        "sgn",
                        dict(
                            k="sgn",
                            body=b,
                            sg=sgn,
                            zp=("reach" if rch else w[1] if w else None),
                            per=per,
                            om=omi,
                            ph=(ph[1], ph[2]) if ph else None,
                            q=bool(m[2]) or "?" in seg[-25:],
                        ),
                    )
                )
        for m in re.finditer(
            BODY.replace("moon|", "")
            + r"'s? (first appearance|last appearance|acronychal rising|rising to daylight)(?: in the (east|west))?(?! in the (?:east|west))(.{0,40})",
            t,
        ):
            if re.match(r".{0,12}(?:in|reached) (?:the \w+ of )?(?:" + "|".join(SG) + ")", m[4]):
                continue
            toks.append(
                (m.start(), "pha", dict(k="pha", body=m[1], ph=(m[2], m[3]), om="omitted" in m[4], q="?" in m[0]))
            )
        for m in re.finditer(
            BODY.replace("moon|", "")
            + r"(?:, when it| was| became)(?: became)? stationary(?: (?:in|to|towards) the (east|west))?",
            t,
        ):
            if "in " in t[m.end() : m.end() + 6] and re.match(r" in (?:" + "|".join(SG) + ")", t[m.end() :]):
                continue
            toks.append((m.start(), "pha", dict(k="pha", body=m[1], ph=("stationary", m[2]), q=False)))
        # the Lunar Six
        for m in re.finditer(
            r"(sunset to moonset|moonset to sunrise|sunrise to moonset|moonrise to sunset|sunset to moonrise|moonrise to sunrise)[:,]? ?(?:it was )?(\d+(?: ?[½⅓⅔⅚¼¾⅙])?)(\+)?(°)?(?: ?(\d+)')?(\?)?",
            t,
        ):
            v = num(m[2]) + (float(m[5]) / 60 if m[5] else 0)
            if not m[4] and not m[5] and t[m.end() : m.end() + 1] == "'":
                v = num(m[2]) / 60  # minutes only
            if m[3] or v > 32:
                continue
            toks.append((m.start(), "six", dict(k="six", w=m[1], v=v, q=bool(m[6]))))
        for m in re.finditer(
            r"(rising of (mercury|venus|mars|jupiter|saturn) to sunrise|sunset to setting of (mercury|venus|mars|jupiter|saturn))[:,]? ?(\d+(?: ?[½⅓⅔⅚¼¾⅙])?)(\+)?(°)?(?: ?(\d+)')?(\?)?",
            t,
        ):
            v = num(m[4]) + (float(m[7]) / 60 if m[7] else 0)
            if not m[6] and t[m.end() : m.end() + 1] == "'":
                continue
            if m[5] or v > 45:
                continue
            toks.append(
                (m.start(), "ris", dict(k="ris", body=m[2] or m[3], w="E" if m[2] else "W", v=v, q=bool(m[8])))
            )
        for m in re.finditer(r"sirius'?s? (first appearance|last appearance|acronychal rising)", t):
            toks.append((m.start(), "sir", dict(k="sir", ph=m[1])))
        done = -200
        for m in re.finditer(r"(?:(solar|lunar) )?(?:eclipse|eclipsed)\b|which was omitted[;,]? at (?=\d)", t):
            if m.start() - done < 130 and not m[1]:
                continue
            done = m.start()
            a0 = max(0, m.start() - 60)
            w = t[a0 : m.end() + 130]
            near = re.split(r"\bnight of\b", t[m.end() : m.end() + 130])[0]
            bef = re.split(r"\bthe \d+th|\bnight of\b", t[a0 : m.start()])[-1]
            tm = re.search(
                r"(?<![\d.,+≥~])(\d{1,3}|\d[.,]\d{1,2})(\?)?°\??(?: of (?:day|night))? (after|before) (sunset|sunrise)",
                bef + " | " + near,
            )
            v = None
            if tm:
                v = (
                    int(re.split("[.,]", tm[1])[0]) * 60 + int(re.split("[.,]", tm[1])[1])
                    if re.search("[.,]", tm[1])
                    else int(tm[1])
                )
            om = "omitted" in near or "excluded" in near or "did not see" in near or "omitted" in m[0]
            toks.append(
                (
                    m.start(),
                    "ecl",
                    dict(k="ecl", w=m[1] or "?", om=om, v=v, ref=(tm[3], tm[4]) if tm else None, q=False),
                )
            )
        for m in re.finditer(r"halo([^.]{0,90}?)stood (?:with)?in(?:side)? (?:it|the halo|this halo|the)", t):
            for x in re.finditer(STAR, m[1]):
                toks.append(
                    (m.start(), "near", dict(k="near", body="moon", tgt=("star", x["s"], CON[x["c"]]), q="?" in m[1]))
                )
            for x in re.finditer("(mercury|venus|mars|jupiter|saturn)", m[1]):
                toks.append((m.start(), "near", dict(k="near", body="moon", tgt=("pl", x[1]), q="?" in m[1])))
        for m in re.finditer(r"(solstice|equinox)", t):
            toks.append((m.start(), "sun", dict(k="sun", w=m[1])))
        part = None
        rank = {"cl": 0, "gap": 1, "mon": 2, "len": 3, "sum": 4, "day": 5, "part": 6}
        for pos, k, v in sorted(toks, key=lambda x: (x[0], rank.get(x[1], 9))):
            if k == "cl":
                if cur.get("summary"):
                    cday = False
                continue
            if k == "sum":
                cur["summary"] = True
                cday = False
                continue
            if k == "mon":
                hdr = any(x[1] == "len" and 0 <= x[0] - pos < 25 for x in toks)
                if (cur["ev"] or cur["mon"]) and hdr and cur["mon"] != v:
                    new("rule")
                if cur["mon"] is None and (hdr or not cur["ev"]):
                    cur["mon"] = v
                continue
            if k == "len":
                if cur["ev"] and (cur.get("summary") or (day is not None and day > 3)):
                    new("rule")
                day = 1
                part = None
                gapf = False
                cday = True
                dayq = False
                aro = False
                nig = False
                cur["days"].append((order, 1))
                cur["summary"] = False
                cur["seq"].append(("day", 1, False))
                if not v["v"]:
                    continue
            if k == "day":
                n, ni, ar, p, dq = v
                if not 1 <= n <= 30:
                    continue
                if p in ("from the", "until the", "to the"):
                    continue
                if day is not None and n < day - 1 and not ar and not cur.get("summary"):
                    # a new month without a ruling
                    if n <= 6 and day >= 20:
                        new("wrap")
                    elif n < day - 3:
                        new("jump")
                if cur.get("summary") and ni and n <= 12 and (gapf):
                    new("wrap")
                day = n
                part = None
                gapf = False
                cday = True
                dayq = dq
                if not cur.get("summary"):
                    if not ar:
                        cur["days"].append((order, n))
                        cur["seq"].append(("day", n, dq))
                    else:
                        cur["seq"].append(("soft", n))
                aro = ar
                nig = ni
                continue
            if k == "gap":
                gapf = True
                if not cur.get("summary"):
                    cur["seq"].append(("gap",))
                continue
            if k == "part":
                part = v
                continue
            order += 1
            e = dict(v)
            e["day"] = day if (cday or not cur.get("summary")) else None
            e["part"] = part
            e["ord"] = order
            e["pos"] = pos
            e["sum"] = bool(cur.get("summary"))
            e["txt"] = t[max(0, pos - 60) : pos + 70]
            e["gap"] = gapf if e["day"] is not None else True
            if e["day"] is not None:
                e["ar"] = aro
                if dayq:
                    e["q"] = True
            if k == "six" and e["w"] == "moonrise to sunset":
                e["roll"] = 1.0 if (e["day"] is not None and nig and not e["gap"]) else 0.5 if e["gap"] else 0.0
            if k == "len":
                e["day"] = 1
                e["gap"] = False
            cur["ev"].append(e)
            e["st"] = bool(e["sum"] or e.get("ar") or k == "len")
            if not e["st"]:
                cur["seq"].append(("ev", e))
        order += 1
    # entries without a day: the next known day of the section
    for c in ch:
        for e in c["ev"]:
            nx = [n for o, n in c["days"] if o >= e["ord"]]
            e["next"] = nx[0] if nx and not e.get("sum") else None
    return [c for c in ch if c["ev"] or c["mon"]]
