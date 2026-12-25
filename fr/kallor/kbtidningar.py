"""KB:s Svenska dagstidningar (tidningar.kb.se) via data.kb.se. OCR-lästa
tidningar från 1645. Ger tidning, datum, sida, textutdrag och bild (IIIF).
Jokertecken (*) fungerar. Endast fritt tillgängliga (äldre) nummer."""

from __future__ import annotations

import re

from . import Traff, hamta

API = "https://data.kb.se/search"
NAMN = "kb-tidningar"


def _visare(h: dict) -> str:
    """Länk till tidningar.kb.se:s visare: /<librisId>/part/<del>/page/<sida>."""
    ent = ((h.get("hasIntellectualEntity") or {}).get("@id") or "").split("/")[-1].split("#")[0]
    if ent:
        return f"https://tidningar.kb.se/{ent}/part/{h.get('part', 1)}/page/{h.get('page', 1)}"
    return h["@id"]


def sok(monster: str, max_poster: int = 100, fran: int | None = None, till: int | None = None,
        **_) -> list[Traff]:
    ut: list[Traff] = []
    offset = 0
    while len(ut) < max_poster:
        params = {"q": monster, "searchGranularity": "part", "limit": min(50, max_poster - len(ut)),
                  "offset": offset}
        params["from"] = f"{fran or 1645}-01-01"
        params["to"] = f"{till or 1906}-12-31"
        d = hamta(API, params=params, headers={"Accept": "application/json"}).json()
        traffar = d.get("hits", [])
        if not traffar:
            break
        for h in traffar:
            utdrag = " … ".join(h.get("snippets") or [])
            utdrag = re.sub(r"</?em>", "*", utdrag)
            tidning = (h.get("isPartOf") or {}).get("title") or h.get("title", "")
            sida = h.get("page")
            bild = h.get("imageServiceId") or ""
            ut.append(Traff(
                kalla=NAMN,
                kalla_id=h["@id"],
                titel=h.get("title", ""),
                datum=h.get("datePublished", ""),
                referens=f"{tidning} {h.get('datePublished', '')}, s. {sida}",
                arkivplats="Kungliga biblioteket, Svenska dagstidningar",
                text=utdrag,
                url=_visare(h),
                helsida_url=f"{bild}/full/1400,/0/default.jpg" if bild else "",
                sokord=monster,
                extra={"traffar_pa_sidan": h.get("hits_within_doc"), "tidning": tidning},
            ))
        offset += len(traffar)
        if offset >= d.get("total", 0):
            break
    return ut
