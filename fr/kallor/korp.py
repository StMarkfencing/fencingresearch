"""Språkbankens Korp: fulltext i äldre svenska texter (fornsvenska,
1700-talsbrev och dagböcker, äldre tidningar via Kubhist)."""

from __future__ import annotations

import re

from . import Traff, hamta

API = "https://ws.spraakbanken.gu.se/ws/korp/v8"
NAMN = "korp"

# Historiska korpusar. Kubhist-tidningar väljs automatiskt fram till SLUTAR.
FASTA = [
    "FSV-ALDRELAGAR", "FSV-ALDRERELIGIOSPROSA", "FSV-NYSVENSKBIBEL", "FSV-NYSVENSKDALIN",
    "FSV-NYSVENSKKRONIKOR", "FSV-NYSVENSKLAGAR", "FSV-NYSVENSKOVRIGT", "FSV-PROFANPROSA",
    "FSV-VERSER", "FSV-YNGRELAGAR", "FSV-YNGRERELIGIOSPROSA", "FSV-YNGRETANKEBOCKER",
    "DAGBOCKER1700TAL", "FSBBREV1700TAL", "FSBSAKPROSA1700TAL", "FORARBETEN1734", "EKEBLAD",
]
SLUTAR = 1770  # fler korpusar gör sökningen mycket långsam


def korpusar() -> list[str]:
    alla = hamta(f"{API}/info").json().get("corpora", [])
    valda = [c for c in FASTA if c in alla]
    for c in alla:
        m = re.match(r"KUBHIST2?-.*-(\d{4})$", c)
        if m and int(m.group(1)) <= SLUTAR:
            valda.append(c)
    return valda


def monster_till_cqp(monster: str) -> str:
    ord_ = monster.split()
    delar = []
    for o in ord_:
        rx = re.escape(o).replace(r"\*", ".*")
        delar.append(f'[word = "{rx}" %c]')
    return " ".join(delar)


def sok(monster: str, max_poster: int = 200, korpus: list[str] | None = None, **_) -> list[Traff]:
    korpus = korpus or korpusar()
    params = {
        "corpus": ",".join(korpus),
        "cqp": monster_till_cqp(monster),
        "start": 0,
        "end": max_poster - 1,
        "default_context": "1 sentence",
        "show_struct": "text_title,text_date,text_author,text_datefrom,text_url,text_librisid,page_n",
    }
    d = hamta(f"{API}/query", params=params, timeout=120).json()
    ut = []
    for k in d.get("kwic", []):
        tok = [w["word"] for w in k["tokens"]]
        s, e = k["match"]["start"], k["match"]["end"]
        text = " ".join(tok[:s] + ["*" + " ".join(tok[s:e]) + "*"] + tok[e:])
        st = k.get("structs", {})
        titel = st.get("text_title") or k["corpus"]
        datum = st.get("text_date") or st.get("text_datefrom") or ""
        q = re.escape(" ".join(tok[s:e]))
        url = (f"https://spraakbanken.gu.se/korp/?#?corpus={k['corpus'].lower()}"
               f"&cqp=%5Bword%20%3D%20%22{q}%22%5D&search=cqp")
        ut.append(Traff(
            kalla=NAMN,
            kalla_id=f"{k['corpus']}|{titel}|{datum}|{text[:80]}",
            titel=f"{titel}{' – ' + st['text_author'] if st.get('text_author') else ''}",
            datum=datum,
            referens=f"Korp {k['corpus']}{', s. ' + st['page_n'] if st.get('page_n') else ''}",
            arkivplats="Språkbanken Text, Göteborgs universitet",
            text=text,
            url=st.get("text_url") or url,
            sokord=monster,
            extra={"korpus": k["corpus"]},
        ))
    return ut
