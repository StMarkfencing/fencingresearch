"""Internet Archive (archive.org). Två källor:

archive-org         katalogen: titel, ämne och beskrivning. Lucene-syntax fungerar
                    (title:, subject:, AND, OR, *).
archive-org-text    fulltexten i alla skannade böcker (samma sökning som "Search text
                    contents" på sajten). Tjänsten är inofficiell och kan svara fel."""

from __future__ import annotations

import re

from . import Traff, _session, hamta

KATALOG = "https://archive.org/advancedsearch.php"
FULLTEXT = "https://archive.org/services/search/beta/page_production/"


def _s(v) -> str:
    return "; ".join(str(x) for x in v) if isinstance(v, list) else str(v or "")


def _traff(kalla: str, f: dict, text: str, monster: str) -> Traff:
    datum = _s(f.get("date"))[:10]
    return Traff(
        kalla=kalla, kalla_id=f["identifier"], titel=_s(f.get("title")), datum=datum,
        referens=", ".join(filter(None, [_s(f.get("creator")), datum[:4]])),
        arkivplats="Internet Archive", text=(text or _s(f.get("title")))[:1200],
        url=f"https://archive.org/details/{f['identifier']}", sokord=monster,
        extra={"sprak": _s(f.get("language"))},
    )


def sok(monster: str, max_poster: int = 100, fran: int | None = None, till: int | None = None, **_) -> list[Traff]:
    q = f"mediatype:texts AND ({monster})"
    if fran or till:
        q += f" AND date:[{fran or 1000}-01-01 TO {till or 2100}-12-31]"
    d = hamta(KATALOG, params=[("q", q), ("rows", max_poster), ("output", "json")]
              + [("fl[]", x) for x in ("identifier", "title", "date", "creator", "language", "description")]).json()
    if "response" not in d:
        raise RuntimeError(f"archive.org: {str(d)[:200]}")
    # Moderna översättningar och AI-utgåvor bär originalets årtal i datumfältet.
    docs = [f for f in d["response"]["docs"] if not f["identifier"].startswith("hema-treatise-")]
    return [_traff("archive-org", f, _s(f.get("description")), monster) for f in docs]


def sok_text(monster: str, max_poster: int = 100, fran: int | None = None, till: int | None = None, **_) -> list[Traff]:
    ut: list[Traff] = []
    sida = 1
    while len(ut) < max_poster:
        # inte hamta(): felet står i svarets kropp och ska synas i loggen
        r = _session.get(FULLTEXT, timeout=60, params={
            "service_backend": "fts", "user_query": monster, "hits_per_page": 50, "page": sida})
        svar = r.json().get("response") or {}
        if not (svar.get("header") or {}).get("succeeded"):
            raise RuntimeError(f"archive.org fulltext: {(svar.get('error') or {}).get('message', r.status_code)}")
        hits = svar["body"]["hits"].get("hits") or []
        for h in hits:
            f = h.get("fields") or {}
            ar = re.match(r"\d{4}", _s(f.get("date")))
            if ar and ((fran and int(ar.group()) < fran) or (till and int(ar.group()) > till)):
                continue
            bitar = (h.get("highlight") or {}).get("text") or []
            text = " … ".join(re.sub(r"\{\{\{|\}\}\}|</?em>", "*", b) for b in bitar[:3])
            if f.get("identifier"):
                ut.append(_traff("archive-org-text", f, text, monster))
        if len(hits) < 50 or sida >= 10:
            break
        sida += 1
    return ut[:max_poster]
