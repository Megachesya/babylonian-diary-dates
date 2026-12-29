"""Download diaries from the public interface of the electronic Babylonian Library (eBL).

    python fetch_ebl.py BM.41497 BM.40079

The texts of the eBL are under CC BY-NC-SA 4.0. Please keep the pause between requests.
"""

import json
import os
import sys
import time
import urllib.parse
import urllib.request

from common import CACHE, fragment_id

API = "https://www.ebl.lmu.de/api/fragments/"
PAUSE = 3.0
KEEP = ("atf", "description", "publication", "traditionalReferences", "date", "joins")


def reduce(d, k):
    """Keep only what the programs need."""
    out = {"id": k, **{x: d.get(x) for x in KEEP}}
    out["references"] = [{x: r.get(x) for x in ("id", "type", "pages", "notes")} for r in d.get("references") or []]
    return out


def fetch(name, refresh=False):
    k = fragment_id(name)
    os.makedirs(CACHE, exist_ok=True)
    fn = os.path.join(CACHE, k.replace("/", "_") + ".json")
    if os.path.exists(fn) and not refresh:
        return json.load(open(fn, encoding="utf8"))
    req = urllib.request.Request(API + urllib.parse.quote(k), headers={"User-Agent": "diary-dating-script"})
    with urllib.request.urlopen(req, timeout=60) as r:
        d = reduce(json.load(r), k)
    json.dump(d, open(fn, "w", encoding="utf8"), ensure_ascii=False)
    time.sleep(PAUSE)
    return d


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    for x in sys.argv[1:]:
        d = fetch(x, refresh=True)
        print(d["id"], "|", d["description"], "|", len((d["atf"] or "").splitlines()), "lines")
