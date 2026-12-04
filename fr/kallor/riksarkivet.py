"""Riksarkivet: sök i AI-tolkade handskrifter (transcribed_text) och i
arkivförteckningar (text). Ger exakt arkivreferens och bildutsnitt via IIIF."""

from __future__ import annotations

import re

from . import Traff, hamta

API = "https://data.riksarkivet.se/api/records"
IIIF = "https://lbiiif.riksarkivet.se/v3/arkis!{bild}"
VISNING = "https://sok.riksarkivet.se/bildvisning/{bild}"

NAMN = "riksarkivet"


def _bildid(item: dict, sid: str) -> str:
    sid = sid.lstrip("_")
    if "_" in sid:  # redan fullständigt bildid, t.ex. A0038853_00083
        return sid
    for m in item.get("_links", {}).get("image", []) or []:
        mm = re.search(r"arkis!([^/]+)/manifest", m)
        if mm:
            return f"{mm.group(1)}_{sid}"
    return sid


def _utsnitt(bild: str, region: dict | None, hl: dict | None) -> str:
    """Bygger en IIIF-länk till ett utsnitt runt träffen."""
    if region:
        x1, y1, x2, y2 = region["ulx"], region["uly"], region["lrx"], region["lry"]
    elif hl:
        x1, y1, x2, y2 = hl["ulx"] - 1500, hl["uly"] - 400, hl["lrx"] + 1500, hl["lry"] + 400
    else:
        return f"{IIIF.format(bild=bild)}/full/1200,/0/default.jpg"
    pad = 150
    x1, y1 = max(0, x1 - pad), max(0, y1 - pad)
    w, h = (x2 - x1) + 2 * pad, (y2 - y1) + 2 * pad
    return f"{IIIF.format(bild=bild)}/{x1},{y1},{w},{h}/1400,/0/default.jpg"


def sok(monster: str, max_poster: int = 100, handskrift: bool = True, **_) -> list[Traff]:
    """Söker efter `monster` (jokertecken * tillåtet).
    handskrift=True söker i AI-tolkad text, annars i arkivförteckningar."""
    traffar: list[Traff] = []
    offset = 0
    while offset < max_poster:
        params = {"max": min(100, max_poster - offset), "offset": offset}
        if handskrift:
            params.update({"transcribed_text": monster, "only_digitised_materials": "true"})
        else:
            params["text"] = monster
        d = hamta(API, params=params).json()
        items = d.get("items", [])
        for it in items:
            traffar.extend(_tolka(it, monster, handskrift))
        offset += len(items)
        if not items or offset >= d.get("totalHits", 0):
            break
    return traffar


def _tolka(it: dict, monster: str, handskrift: bool) -> list[Traff]:
    m = it.get("metadata", {})
    hier = " > ".join(h["caption"].replace("\n", " ") for h in m.get("hierarchy", []))
    inst = ", ".join(a["caption"] for a in m.get("archivalInstitution", []))
    ref = m.get("referenceCode", "")
    datum = (m.get("date") or "").strip(" -")
    post_url = it.get("_links", {}).get("html", f"https://sok.riksarkivet.se/arkiv/{it.get('id')}")
    base = dict(kalla=NAMN, titel=f"{hier}{' – ' + m['note'] if m.get('note') else ''}" or it.get("caption", ref),
                datum=datum, referens=ref, arkivplats=f"{inst} | {hier}", sokord=monster)
    if not handskrift:
        return [Traff(kalla_id=it.get("id", ref), url=post_url,
                      text=(m.get("description") or it.get("caption") or "")[:600], **base)]
    ut = []
    for s in it.get("transcribedText", {}).get("snippets", []):
        if not s.get("pages"):
            continue
        sid = s["pages"][0]["id"]
        bild = _bildid(it, sid)
        regions = s.get("regions") or []
        hls = s.get("highlights") or [[]]
        hl = hls[0][0] if hls and hls[0] else None
        region = regions[hl["parentRegionIdx"]] if hl and regions else (regions[0] if regions else None)
        text = re.sub(r"</?em>", "*", s.get("text", ""))
        ut.append(Traff(
            kalla_id=f"{bild}|{text[:60]}",
            url=VISNING.format(bild=bild),
            bild_url=_utsnitt(bild, region, hl),
            helsida_url=f"{IIIF.format(bild=bild)}/full/1600,/0/default.jpg",
            text=text,
            extra={"bildid": bild, "post": post_url,
                   "kallhanvisning": f"{hier}, {ref} ({datum}), bildid: {bild}"},
            **base,
        ))
    return ut
