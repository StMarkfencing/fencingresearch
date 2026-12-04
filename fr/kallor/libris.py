"""Libris: tryckt litteratur och tidigare forskning. Används för att se om
något redan är publicerat och för att hitta äldre tryck."""

from __future__ import annotations

from . import Traff, hamta

API = "https://libris.kb.se/xsearch"
NAMN = "libris"


def _s(v) -> str:
    if isinstance(v, list):
        return "; ".join(_s(x) for x in v)
    return "" if v is None else str(v)


def sok(monster: str, max_poster: int = 50, **_) -> list[Traff]:
    d = hamta(API, params={"query": monster, "format": "json", "n": max_poster}).json()
    ut = []
    for r in d.get("xsearch", {}).get("list", []):
        fri = r.get("free") or []
        lank = next((x for x in fri if isinstance(x, str) and x.startswith("http")), "")
        ut.append(Traff(
            kalla=NAMN,
            kalla_id=_s(r.get("identifier")),
            titel=_s(r.get("title")),
            datum=_s(r.get("date")),
            referens=", ".join(filter(None, [_s(r.get("creator")), _s(r.get("publisher")), _s(r.get("date"))])),
            arkivplats="Libris (svenska bibliotek)",
            text=_s(r.get("title")),
            url=lank or _s(r.get("identifier")),
            sokord=monster,
            extra={"digitaliserad": bool(lank), "sprak": _s(r.get("language"))},
        ))
    return ut
