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
}


def _ar(datum: str):
    m = re.search(r"\d{4}", datum or "")
    return int(m.group()) if m else None


def traff_till_dok(t: dict, bevakning: str = "") -> dict:
    inst = (t.get("arkivplats") or "").split(" | ")[0]
    return {
        "kalla": t["kalla"], "titel": t.get("titel", "")[:300], "datum": t.get("datum", ""),
        "ar": _ar(t.get("datum", "")), "referens": t.get("referens", ""),
        "arkivplats_kort": inst or KORT.get(t["kalla"], t["kalla"]),
        "text": t.get("text", "")[:1200], "url": t.get("url", ""), "bild_url": t.get("bild_url", ""),
        "begrepp": t.get("begrepp", ""), "sokord": t.get("sokord", ""), "bevakning": bevakning,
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
        if isinstance(data, dict):  # resultat från bevakningar
            docs = [("traffar", t["id"], traff_till_dok(t, v["namn"])) for v in data.values() for t in v["nya"]]
        else:
            docs = [("traffar", t["id"], traff_till_dok(t)) for t in data]
        for f in skriv_batchar(docs, ut):
            print(f)
    elif lage == "bilder":
        rot = Path(__file__).resolve().parent.parent / "fynd" / "bilder"
        for f in data:
            if f.get("bild_iiif"):
                print(hamta_bild(f["bild_iiif"], rot / f"{f['id']}.jpg"))
