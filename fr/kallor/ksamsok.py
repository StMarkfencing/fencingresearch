"""K-samsök (Kringla): föremål och bilder från svenska museer, däribland
Livrustkammaren, Armémuseum, länsmuseer och hembygdsföreningar."""

from __future__ import annotations

from . import Traff, hamta

API = "https://kulturarvsdata.se/ksamsok/api"
NAMN = "ksamsok"


def _txt(v):
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, dict):
        return v.get("content", "") or v.get("$", "")
    if isinstance(v, list):
        return "; ".join(filter(None, (_txt(x) for x in v)))
    return v or ""


def sok(monster: str, max_poster: int = 50, **_) -> list[Traff]:
    q = monster.replace("*", "*")
    d = hamta(API, params={"method": "search", "query": f'text="{q}"', "hitsPerPage": max_poster,
                           "recordSchema": "presentation"},
              headers={"Accept": "application/json"}).json()
    res = d.get("result") if isinstance(d.get("result"), dict) else {}
    rr = res.get("records") if isinstance(res.get("records"), dict) else {}
    recs = rr.get("record") or []
    if isinstance(recs, dict):
        recs = [recs]
    ut = []
    for rec in recs:
        it = rec.get("pres:item", {}) if isinstance(rec, dict) else {}
        if not isinstance(it, dict) or not it:
            continue
        bild = it.get("pres:image") or {}
        if isinstance(bild, list):
            bild = bild[0] if bild else {}
        src = bild.get("pres:src") or []
        if isinstance(src, dict):
            src = [src]
        bild_url = next((s.get("content") for s in src if s.get("type") == "lowres"), "")
        org = _txt(it.get("pres:organization"))
        ut.append(Traff(
            kalla=NAMN,
            kalla_id=_txt(it.get("pres:entityUri")) or str(it.get("pres:id")),
            titel=_txt(it.get("pres:itemLabel")) or _txt(it.get("pres:type")),
            datum=_txt(it.get("pres:context", {}).get("pres:timeLabel") if isinstance(it.get("pres:context"), dict) else ""),
            referens=f"{_txt(it.get('pres:idLabel'))} ({org})",
            arkivplats=org,
            text=_txt(it.get("pres:description"))[:600],
            url=_txt(it.get("pres:representations", {}).get("pres:representation")) if isinstance(it.get("pres:representations"), dict) else _txt(it.get("pres:entityUri")),
            bild_url=bild_url,
            sokord=monster,
        ))
    return ut
