"""Libris: tryckt litteratur och tidigare forskning. Används för att se om
något redan är publicerat och för att hitta äldre tryck."""

from __future__ import annotations

from . import Traff, hamta

API = "https://libris.kb.se/xsearch"
NAMN = "libris"


def sok(monster: str, max_poster: int = 50, **_) -> list[Traff]:
    d = hamta(API, params={"query": monster, "format": "json", "n": max_poster}).json()
    ut = []
    for r in d.get("xsearch", {}).get("list", []):
        fri = r.get("free") or []
        lank = next((x for x in fri if isinstance(x, str) and x.startswith("http")), "")
        ut.append(Traff(
            kalla=NAMN,
            kalla_id=r.get("identifier", ""),
            titel=r.get("title", ""),
            datum=str(r.get("date", "")),
            referens=", ".join(filter(None, [r.get("creator", ""), r.get("publisher", ""), str(r.get("date", ""))])),
            arkivplats="Libris (svenska bibliotek)",
            text=r.get("title", ""),
            url=lank or r.get("identifier", ""),
            sokord=monster,
            extra={"digitaliserad": bool(lank), "sprak": r.get("language", "")},
        ))
    return ut
