"""Förbereder träffar och fynd för webbplatsens databas.

Skriver en JSON-fil per dokument och en lista med skrivningar i grupper om
högst 50, som Claude skickar till sidans databas (ArtifactData batch).

    python -m fr.publicera traffar data/korningar/2026-12-04.json --ut /tmp/db
    python -m fr.publicera bilder fynd/2026-12-04-pilot.json   # hämtar bildutsnitt
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from .kallor import hamta

KORT = {
    "riksarkivet": "Riksarkivet", "korp": "Språkbanken Korp",
    "libris": "Libris", "ksamsok": "K-samsök",
    "riksdag": "Ståndsriksdagens protokoll", "kb-tidningar": "KB, Svenska dagstidningar",
    "kubhist": "KB, Svenska dagstidningar", "uu-konsistorium": "DiVA, Uppsala universitet", "europeana": "Europeana", "mdz": "MDZ, Bayerische Staatsbibliothek", "alvin": "Alvin", "nb-no": "Nasjonalbiblioteket, Oslo",
    "google-books": "Google Books", "archive-org": "Internet Archive", "archive-org-text": "Internet Archive, fulltext",
}


def _ar(datum: str):
    m = re.search(r"\d{4}", datum or "")
    return int(m.group()) if m else None


def traff_till_dok(t: dict, bevakning: str = "", sokning: str = "") -> dict:
    inst = (t.get("arkivplats") or "").split(" | ")[0]
    return {
        "kalla": t["kalla"], "titel": t.get("titel", "")[:300], "datum": t.get("datum", ""),
        "ar": _ar(t.get("datum", "")), "referens": t.get("referens", ""),
        "arkivplats_kort": inst or KORT.get(t["kalla"], t["kalla"]),
        "text": t.get("text", "")[:1200], "url": t.get("url", ""), "bild_url": t.get("bild_url", ""),
        "begrepp": t.get("begrepp", ""), "sokord": t.get("sokord", ""), "bevakning": bevakning, "sokning": sokning,
        "post": t.get("extra", {}).get("post", ""),
        "kallhanvisning": t.get("extra", {}).get("kallhanvisning", ""), "status": "ny",
    }


def skriv_batchar(dokument: list[tuple[str, str, dict]], ut: Path) -> list[Path]:
    ut.mkdir(parents=True, exist_ok=True)
    writes = []
    for samling, did, d in dokument:
        p = ut / f"{samling}_{did}.json"
        p.write_text(json.dumps(d, ensure_ascii=False))
        writes.append({"op": "set", "collection": samling, "doc_id": did, "file_path": str(p)})
    filer = []
    for i in range(0, len(writes), 50):
        f = ut / f"batch_{i // 50:03d}.json"
        f.write_text(json.dumps(writes[i:i + 50], ensure_ascii=False))
        filer.append(f)
    return filer


def hamta_bild(url: str, mal: Path) -> Path:
    mal.parent.mkdir(parents=True, exist_ok=True)
    mal.write_bytes(hamta(url, timeout=90).content)
    return mal


if __name__ == "__main__":
    lage, src = sys.argv[1], Path(sys.argv[2])
    ut = Path(sys.argv[sys.argv.index("--ut") + 1]) if "--ut" in sys.argv else Path("/tmp/db")
    data = json.loads(src.read_text())
    if lage == "traffar":
        if isinstance(data, dict):  # resultat från bevakningar (data/korningar) eller sökningar (data/sokningar)
            sok = "sokningar" in str(src)
            docs = [("traffar", t["id"], traff_till_dok(t, "" if sok else bid, bid if sok else ""))
                    for bid, v in data.items() for t in v["nya"]]
        else:
            docs = [("traffar", t["id"], traff_till_dok(t)) for t in data]
        if "--finns" in sys.argv:  # katalog med traffar exporterade ur databasen
            finns = {f.stem for f in Path(sys.argv[sys.argv.index("--finns") + 1]).glob("*.json")}
            docs = [d for d in docs if d[1] not in finns]
        for f in skriv_batchar(docs, ut):
            print(f)
    elif lage == "bilder":
        rot = Path(__file__).resolve().parent.parent / "fynd" / "bilder"
        for f in data:
            if f.get("bild_iiif"):
                print(hamta_bild(f["bild_iiif"], rot / f"{f['id']}.jpg"))
