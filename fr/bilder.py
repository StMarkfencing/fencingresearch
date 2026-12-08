"""Hämtar bilder ur källorna till artiklar och fynd: hela uppslaget och ett
utsnitt kring det citerade stället, via IIIF.

Indata är en JSON-lista med en post per bild:

    {"bildid": "A0038689_00082",           # Riksarkivet/SSA (eller "iiif": bas-URL för annan IIIF-tjänst)
     "region": "3072,472,2232,1035",       # valfri, x,y,b,h i originalets pixlar
     "sok": "Weidigh*",                    # valfri, letar upp regionen i Riksarkivets AI-text
     "referens": "SE/RA/1112.1/B/194", "datum": "1638-04-21",
     "avsnitt": "Uppsala 1638", "bildtext": "..."}

    python -m fr.bilder bestallning.json --ut /tmp/bilder

Skriver <ut>/hel/<namn>.jpg, <ut>/utsnitt/<namn>.jpg och <ut>/manifest.json.
Ladda sedan upp filerna som assets på sajten och skriv manifestet (med
/_blob-adresserna) till artikelns fält `bilder`. Se docs/korning.md.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from .kallor import hamta

RA_IIIF = "https://lbiiif.riksarkivet.se/v3/arkis!{bild}"
RA_VISNING = "https://sok.riksarkivet.se/bildvisning/{bild}"
BREDD_HEL, BREDD_UTSNITT = 2000, 1600


def _region_ur_sok(bildid: str, monster: str) -> str:
    from .kallor import riksarkivet
    for t in riksarkivet.sok(monster, max_poster=300):
        if t.extra.get("bildid") == bildid:
            m = re.search(r"/(\d+,\d+,\d+,\d+)/", t.bild_url)
            if m:
                return m.group(1)
    return ""


def hamta_bild(post: dict, ut: Path) -> dict:
    bas = post.get("iiif") or RA_IIIF.format(bild=post["bildid"])
    namn = post.get("namn") or post.get("bildid") or re.sub(r"\W+", "_", bas)[-40:]
    info = hamta(f"{bas}/info.json").json()
    region = post.get("region") or (_region_ur_sok(post["bildid"], post["sok"]) if post.get("sok") and post.get("bildid") else "")
    (ut / "hel").mkdir(parents=True, exist_ok=True)
    (ut / "utsnitt").mkdir(parents=True, exist_ok=True)
    hel = ut / "hel" / f"{namn}.jpg"
    hel.write_bytes(hamta(f"{bas}/full/{BREDD_HEL},/0/default.jpg").content)
    utsnitt = None
    if region:
        utsnitt = ut / "utsnitt" / f"{namn}.jpg"
        utsnitt.write_bytes(hamta(f"{bas}/{region}/{BREDD_UTSNITT},/0/default.jpg").content)
    return {
        **{k: v for k, v in post.items() if k not in ("sok",)},
        "namn": namn,
        "region": region,
        "fil_hel": str(hel),
        "fil_utsnitt": str(utsnitt) if utsnitt else "",
        "iiif": bas,
        "lank": post.get("lank") or (RA_VISNING.format(bild=post["bildid"]) if post.get("bildid") else bas),
        "rattigheter": info.get("rights", ""),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("bestallning", help="JSON-lista med bilder")
    ap.add_argument("--ut", default="/tmp/bilder")
    a = ap.parse_args(argv)
    ut = Path(a.ut)
    poster = json.loads(Path(a.bestallning).read_text())
    resultat = []
    for p in poster:
        try:
            resultat.append(hamta_bild(p, ut))
            print("ok", resultat[-1]["namn"], resultat[-1]["region"] or "(bara hela sidan)")
        except Exception as e:  # en trasig bild ska inte stoppa resten
            print("fel", p.get("bildid") or p.get("iiif"), e)
            resultat.append({**p, "fel": str(e)})
    (ut / "manifest.json").write_text(json.dumps(resultat, ensure_ascii=False, indent=1))
    print(f"{sum(1 for r in resultat if 'fel' not in r)} av {len(resultat)} bilder i {ut}")


if __name__ == "__main__":
    main()
