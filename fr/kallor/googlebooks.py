"""Google Books (www.googleapis.com/books). Söker i fulltexten i alla skannade
böcker, även dem som bara visas som utdrag. Ger titel, år och ett textutdrag.

Kräver en API-nyckel: utan nyckel svarar Google alltid 429. Nyckeln läggs som
"Network secret" i molnmiljön (värd www.googleapis.com, huvud X-Goog-Api-Key) och
fylls då i av sig själv, eller i miljövariabeln GOOGLE_BOOKS_KEY.

Jokertecken stöds inte: skriv ut hela stavningar. Fras inom citattecken, flera
ord = alla orden. API:t saknar årtalsfilter och ger högst omkring 200 poster, mest
moderna. Söks en äldre period tas därför bara böcker med fri fulltext, och frågan
ställs också med ord i tidens stavning (vnd, vnnd, seyn ...). Provat 2026-12-25:
"Fechtmeister" gav 1 bok före 1701 utan sådana ord och 8 till 9 med."""

from __future__ import annotations

import html
import os
import re

from . import Traff, _session

API = "https://www.googleapis.com/books/v1/volumes"
NAMN = "google-books"

# Vanliga ord som bara finns i tidens stavning drar upp de gamla trycken.
TIDSORD = {
    1700: {"de": ["vnd", "vnnd auff"], "sv": ["och aff", "medh"]},
    1800: {"de": ["seyn", "bey"], "sv": ["wid", "hwilken"]},
}


def _tidsord(monster: str, till: int | None) -> list[str]:
    if not till or till > 1800:
        return []
    ord_ = TIDSORD[1700 if till <= 1700 else 1800]
    if re.search(r"fe[ck]*ht|meister|brüder|degen|schwert|ring[ek]|rappier", monster, re.I):
        return ord_["de"]
    if re.search(r"[åäö]|mästare|skola", monster, re.I):
        return ord_["sv"]
    return []


def sok(monster: str, max_poster: int = 100, fran: int | None = None, till: int | None = None,
        sprak: str | None = None, **_) -> list[Traff]:
    if "*" in monster:
        raise ValueError("Google Books saknar jokertecken, skriv hela stavningen")
    huvud = {}
    if os.environ.get("GOOGLE_BOOKS_KEY"):
        huvud["X-Goog-Api-Key"] = os.environ["GOOGLE_BOOKS_KEY"]
    gammalt = bool(till and till <= 1930)
    ut: dict[str, Traff] = {}
    for tillagg in ["", *_tidsord(monster, till)]:
        _hamta_fraga(f"{monster} {tillagg}".strip(), monster, max_poster, fran, till, sprak, gammalt, huvud, ut)
    return list(ut.values())[:max_poster]


def _hamta_fraga(fraga: str, monster: str, max_poster: int, fran: int | None, till: int | None,
                 sprak: str | None, gammalt: bool, huvud: dict, ut: dict[str, Traff]) -> None:
    for start in range(0, max_poster, 40):
        params = {"q": fraga, "maxResults": 40, "startIndex": start, "printType": "books"}
        if gammalt:
            params["filter"] = "full"
        if sprak:
            params["langRestrict"] = sprak
        r = _session.get(API, params=params, headers=huvud, timeout=60)
        if r.status_code == 429:
            raise RuntimeError("Google Books: kvoten slut eller API-nyckel saknas (429)")
        r.raise_for_status()
        poster = r.json().get("items", [])
        if not poster:
            break
        for p in poster:
            v, a = p.get("volumeInfo", {}), p.get("accessInfo", {})
            datum = v.get("publishedDate", "")
            ar = re.search(r"\d{4}", datum)
            if ar and ((fran and int(ar.group()) < fran) or (till and int(ar.group()) > till)):
                continue
            utdrag = (p.get("searchInfo") or {}).get("textSnippet", "")
            utdrag = html.unescape(re.sub(r"</?b>", "*", utdrag).replace("<br>", " "))
            titel = ". ".join(filter(None, [v.get("title", ""), v.get("subtitle", "")]))
            ut.setdefault(p["id"], Traff(
                kalla=NAMN, kalla_id=p["id"], titel=titel, datum=datum,
                referens=", ".join(filter(None, ["; ".join(v.get("authors") or []), v.get("publisher", ""), datum])),
                arkivplats="Google Books", text=utdrag or titel,
                url=f"https://books.google.com/books?id={p['id']}", sokord=monster,
                extra={"visning": a.get("viewability", ""), "sprak": v.get("language", "")},
            ))
