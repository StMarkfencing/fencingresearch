"""Svenska tidningar 1645–1829 i Språkbankens korpus Kubhist 2, med sidbild från KB.

data.kb.se/search (källan kb-tidningar) saknar de flesta tidningsnummer från 1700-talet.
Kubhist har dem, men OCR-texten är dålig: ä läses som å, a eller e, och ck som k, c eller ch.
Mönstret görs därför om till ett tåligt reguljärt uttryck. Läs alltid träffen på bild."""

from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache

from . import Traff, hamta

API = "https://ws.spraakbanken.gu.se/ws/korp/v8"
NAMN = "kubhist"
SLUTAR = 1820       # sista decenniet som söks
PER_ANROP = 12      # korpusar per anrop, annars blir svaren mycket långsamma


@lru_cache(maxsize=1)
def _alla() -> tuple[tuple[str, int], ...]:
    namn = hamta(f"{API}/info").json().get("corpora", [])
    return tuple((c, int(m.group(1))) for c in namn if (m := re.match(r"KUBHIST2-.*-(\d{4})$", c)))


def korpusar(fran: int | None = None, till: int | None = None) -> list[str]:
    fran, till = fran or 1640, min(till or SLUTAR + 9, SLUTAR + 9)
    return [c for c, ar in _alla() if ar + 9 >= fran and ar <= till]


def ocr_regex(ord_: str) -> str:
    """fäktm* blir [Ff](ä|å|a|e)(ck|ch|k|c|g)tm.* så att OCR-felen också hittas."""
    ut, i = [], 0
    while i < len(ord_):
        c = ord_[i]
        if c == "*":
            ut.append(".*")
        elif ord_[i:i + 2].lower() in ("ck", "ch") and i > 0:
            ut.append("(ck|ch|k|c|g)")
            i += 1
        elif c.lower() == "k" and i > 0:
            ut.append("(ck|ch|k|c|g)")
        elif c.lower() in "äå":
            ut.append("(ä|å|a|e)" if i else "(Ä|Å|A|ä|å|a)")
        elif c.lower() == "ö":
            ut.append("(ö|o|v)" if i else "(Ö|O|ö|o)")
        elif i == 0 and c.isalpha():
            ut.append(f"[{c.upper()}{c.lower()}]")
        else:
            ut.append(re.escape(c))
        i += 1
    return "".join(ut)


def monster_till_cqp(monster: str) -> str:
    return " ".join(f'[word = "{ocr_regex(o)}"]' for o in monster.replace('"', "").split())


def sidbild(libris: str, datum: str, utgava: str, filnamn: str, sida: str) -> tuple[str, str]:
    """(IIIF-bas, länk till visaren) för en sida. filnamn och övrigt kommer ur träffens extra."""
    url = f"https://tidningar.kb.se/{libris}/{datum}/edition/{utgava}/part/1/page/{sida}/"
    svar = hamta(url)
    bas = filnamn.replace("_alto", "")
    m = re.search(rf"(dark-\d+)%2F{re.escape(bas)}", svar.text)
    return (f"https://data.kb.se/iiif/3/{m.group(1)}%2F{bas}.jp2" if m else "", svar.url)


def _fraga(grupp: list[str], cqp: str, antal: int) -> list[dict]:
    return hamta(f"{API}/query", timeout=120, params={
        "corpus": ",".join(grupp), "cqp": cqp, "start": 0, "end": antal - 1, "default_context": "40 words",
        "show_struct": "text_title,text_date,text_libris,text_edition,Page_filename,Page_n,TextLine_VPOS",
    }).json().get("kwic", [])


def sok(monster: str, max_poster: int = 200, fran: int | None = None, till: int | None = None, **_) -> list[Traff]:
    alla, cqp = korpusar(fran, till), monster_till_cqp(monster)
    grupper = [alla[i:i + PER_ANROP] for i in range(0, len(alla), PER_ANROP)]
    with ThreadPoolExecutor(3) as pool:
        svar = [k for r in pool.map(lambda g: _fraga(g, cqp, max_poster), grupper) for k in r]
    ut = []
    for k in svar:
        tok = [w["word"] for w in k["tokens"]]
        s, e = k["match"]["start"], k["match"]["end"]
        st = k.get("structs", {})
        datum, sida = (st.get("text_date") or "")[:10], st.get("Page_n") or ""
        titel = (st.get("text_title") or k["corpus"]).title()
        ut.append(Traff(
            kalla=NAMN,
            kalla_id=f"{st.get('Page_filename')}|{st.get('TextLine_VPOS')}|{' '.join(tok[s:e])}",
            titel=f"{titel} {datum}", datum=datum, referens=f"{titel} {datum}, s. {sida}",
            arkivplats="Kungliga biblioteket, Svenska dagstidningar",
            text=" ".join(tok[:s] + ["*" + " ".join(tok[s:e]) + "*"] + tok[e:]),
            url=f"https://tidningar.kb.se/{st.get('text_libris')}/{datum}/edition/{st.get('text_edition')}/part/1/page/{sida}/",
            sokord=monster,
            extra={"libris": st.get("text_libris"), "utgava": st.get("text_edition"),
                   "filnamn": st.get("Page_filename"), "sida": sida, "vpos": st.get("TextLine_VPOS")},
        ))
    return sorted(ut, key=lambda t: t.datum)[:max_poster]
