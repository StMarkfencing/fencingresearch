"""Münchener DigitalisierungsZentrum (digitale-sammlungen.de): Bayerische
Staatsbibliotheks digitaliserade tryck och handskrifter, med OCR-fulltext
och sidkoordinater. Bra för Fechtschulen, Fechtbücher, tyska tryck med
svenska fäktare. Jokertecken (*) fungerar; flera ord = något av orden,
använd citattecken för fras."""

from __future__ import annotations

import re

from . import Traff, hamta

API = "https://www.digitale-sammlungen.de/api/search"
NAMN = "mdz"
IIIF = "https://api.digitale-sammlungen.de/iiif/image/v2"


def sok(monster: str, max_poster: int = 100, fran: int | None = None, till: int | None = None,
        **_) -> list[Traff]:
    ut: list[Traff] = []
    sida = 0
    while len(ut) < max_poster:
        params = [("query", monster), ("handler", "simple-all"), ("ocrContext", 1),
                  ("pageSize", min(50, max_poster - len(ut))), ("startPage", sida)]
        if fran or till:
            params.append(("filter", f"date_facet:[{fran or 1400} TO {till or 2000}]"))
        d = hamta(API, params=params).json()
        docs = d.get("docs", [])
        if not docs:
            break
        for x in docs:
            snip = x.get("ocrSnippets") or []
            text = " … ".join(re.sub(r"</?em>", "*", s.get("text", "")) for s in snip[:3])
            bild = helsida = ""
            sid_id = ""
            if snip and snip[0].get("pages"):
                sid_id = snip[0]["pages"][0]["id"]
                helsida = f"{IIIF}/{sid_id}/full/1400,/0/default.jpg"
                reg = (snip[0].get("regions") or [{}])[0]
                if reg.get("width"):
                    x0, y0 = max(0, reg["x"] - 200), max(0, reg["y"] - 250)
                    bild = f"{IIIF}/{sid_id}/{x0},{y0},{reg['width'] + 400},{reg['height'] + 500}/1400,/0/default.jpg"
            sidnr = sid_id.rsplit("_", 1)[-1].lstrip("0") if sid_id else ""
            ut.append(Traff(
                kalla=NAMN,
                kalla_id=f"{x['id']}|{sid_id}",
                titel=x.get("title", ""),
                datum=x.get("publicationDate", ""),
                referens=", ".join(filter(None, ["; ".join(x.get("shelfNos") or []),
                                                 "; ".join(x.get("publicationPlaces") or []),
                                                 x.get("publicationDate", "")])),
                arkivplats=x.get("provenance", "Bayerische Staatsbibliothek"),
                text=text or x.get("title", ""),
                url=(f"https://www.digitale-sammlungen.de/de/view/{x['id']}?page={sidnr}"
                     if sidnr else f"https://www.digitale-sammlungen.de/de/details/{x['id']}"),
                bild_url=bild,
                helsida_url=helsida,
                sokord=monster,
                extra={"typ": x.get("manufacturingType"), "traffar_i_verket": x.get("totalOcrSnippets")},
            ))
        sida += 1
        if len(ut) >= d.get("numTotal", 0):
            break
    return ut
