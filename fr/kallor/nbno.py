"""Norges nasjonalbibliotek (nb.no): fulltext i böcker, tidningar, tidskrifter och
småtryck. Bra för danska och norska uttryck (fegtemester, fægtemester) och för
Danmark-Norge före 1814. Citattecken ger fras. Ger textutdrag för de första träffarna."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET

from . import Traff, hamta

API = "https://api.nb.no/catalog/v1/items"
NAMN = "nb-no"


def sidtext(pid: str, sid: str) -> str:
    """Hela sidans maskinlästa text (ALTO), ett textblock per stycke. Bilderna ligger på www.nb.no."""
    rot = ET.fromstring(hamta(f"https://api.nb.no/catalog/v1/metadata/{pid}/altos/{sid}").content)
    namn = lambda e: e.tag.rsplit("}", 1)[-1]
    block = []
    for b in rot.iter():
        if namn(b) == "TextBlock":
            rader = [" ".join(o.get("CONTENT", "") for o in r if namn(o) == "String") for r in b if namn(r) == "TextLine"]
            block.append("\n".join(rader))
    return "\n\n".join(block)


def _runt_traffen(text: str, ordet: str, tecken: int = 350) -> str:
    i = text.lower().find(ordet.lower())
    return re.sub(r"\s+", " ", text[max(0, i - tecken):i + tecken]).strip() if i >= 0 else ""


def _utdrag(pid: str, monster: str) -> tuple[str, str]:
    """Textutdrag och sid-id för träffen, eller tomt om verket inte har öppen text."""
    try:
        d = hamta(f"{API}/{pid}/contentfragments", params={"q": monster, "fragments": 3, "fragSize": 300}).json()
    except Exception:  # utdraget är en förbättring, träffen gäller ändå
        return "", ""
    f = d.get("contentFragments") or []
    text = " … ".join(re.sub(r"</?em>", "*", x.get("text", "")).strip() for x in f)
    sid = f[0].get("pageid", "") if f else ""
    # Fragmenten är ofta bara själva ordet. Hämta då texten runt träffen ur sidans ALTO.
    m = re.search(r"\*([^*]+)\*", text)
    if sid and m and len(text) < 120:
        try:
            text = _runt_traffen(sidtext(pid, sid), m.group(1).strip()) or text
        except Exception:  # verk utan öppen text svarar 401
            pass
    return text, sid


def sok(monster: str, max_poster: int = 100, fran: int | None = None, till: int | None = None, **_) -> list[Traff]:
    ut: list[Traff] = []
    sida = 0
    while len(ut) < max_poster:
        params = {"q": monster, "searchType": "FULL_TEXT_SEARCH", "size": min(50, max_poster), "page": sida}
        if fran or till:
            params["filter"] = f"date:[{fran or 1000}0101 TO {till or 2100}1231]"
        d = hamta(API, params=params).json()
        poster = (d.get("_embedded") or {}).get("items") or []
        for p in poster:
            m = p.get("metadata") or {}
            o = m.get("originInfo") or {}
            urn = (m.get("identifiers") or {}).get("urn", "")
            text, sid = _utdrag(p["id"], monster) if len(ut) < 40 else ("", "")
            ut.append(Traff(
                kalla=NAMN, kalla_id=p["id"], titel=m.get("title", ""), datum=str(o.get("issued", "")),
                referens=", ".join(filter(None, ["; ".join(m.get("creators") or []), o.get("publisher", ""),
                                                 str(o.get("issued", ""))])),
                arkivplats="Nasjonalbiblioteket, Oslo", text=text or m.get("title", ""),
                url=f"https://www.nb.no/items/{urn}" if urn else f"https://www.nb.no/items/{p['id']}",
                sokord=monster, extra={"sida": sid, "typ": "; ".join(m.get("mediaTypes") or []),
                                       "visning": (p.get("accessInfo") or {}).get("viewability", "")},
            ))
        sida += 1
        if not poster or sida >= d["page"]["totalPages"]:
            break
    return ut[:max_poster]
