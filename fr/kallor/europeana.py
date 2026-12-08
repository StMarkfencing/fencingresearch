"""Europeana: samlad sökning i europeiska museer, bibliotek och arkiv
(bl.a. tyska, österrikiska och baltiska samlingar). Använder Europeanas
öppna demonyckel om EUROPEANA_KEY inte är satt."""

from __future__ import annotations

import os

from . import Traff, hamta

API = "https://api.europeana.eu/record/v2/search.json"
NAMN = "europeana"


def _f(v) -> str:
    if isinstance(v, list):
        return "; ".join(str(x) for x in v if x)
    return "" if v is None else str(v)


def sok(monster: str, max_poster: int = 100, fran: int | None = None, till: int | None = None,
        **_) -> list[Traff]:
    params = [("wskey", os.environ.get("EUROPEANA_KEY", "api2demo")), ("query", monster),
              ("rows", min(100, max_poster)), ("profile", "standard")]
    if fran or till:
        params.append(("qf", f"YEAR:[{fran or 1000} TO {till or 2100}]"))
    d = hamta(API, params=params).json()
    ut = []
    for i in d.get("items", []):
        beskr = _f(i.get("dcDescription"))
        ut.append(Traff(
            kalla=NAMN,
            kalla_id=i.get("id", ""),
            titel=_f(i.get("title")),
            datum=_f(i.get("year")),
            referens=", ".join(filter(None, [_f(i.get("dcCreator")), _f(i.get("type")), _f(i.get("year"))])),
            arkivplats=f"{_f(i.get('dataProvider'))} ({_f(i.get('country'))})",
            text=(beskr or _f(i.get("title")))[:600],
            url=(i.get("guid") or "").split("?")[0],
            bild_url=_f((i.get("edmPreview") or [""])[0]) if i.get("edmPreview") else "",
            sokord=monster,
            extra={"sprak": _f(i.get("language")), "rattigheter": _f(i.get("rights"))},
        ))
    return ut
