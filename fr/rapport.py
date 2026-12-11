"""Gör om en rapportfil (rapporter/*.yaml) till skrivningar för sidans databas.

En rapport samlar träffarna från en sökning, bevakning eller ett projekt i grupper
med förklaring, värdering (vikt 1–5) och förslag på uppföljning.

    python -m fr.rapport rapporter/2026-12-04-pilot.yaml --traffar <dump-katalog> --ut /tmp/db

<dump-katalog> är traffar exporterade från databasen (ArtifactData list med out_dir),
en JSON-fil per träff. Nyskapade träffar har version 1, vilket antas om filen
saknar version. Skriptet kontrollerar att
varje angiven träff finns. Träffarna själva ändras inte: sidan räknar en träff som
rapporterad när den finns i någon rapports grupper.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

# Valfria fält i en grupp som förs vidare till databasen (se docs/korning.md, "Fältet för varje fynd").
EXTRA = ("kalltyp", "citat", "utdrag", "utdrag_kalla", "oversattning", "kontext", "kalla_info", "kontroll")
KALLA_INFO = ("var", "nar", "vem", "vad")
VIKT = {5: "Mycket stort", 4: "Stort", 3: "Intressant", 2: "Bakgrund", 1: "Brus"}


def las_dump(katalog: Path) -> dict[str, dict]:
    ut = {}
    for f in katalog.glob("*.json"):
        d = json.loads(f.read_text())
        if "data" not in d:  # ArtifactData out_dir sparar bara fälten
            d = {"id": f.stem, "version": 1, "data": d}
        ut[d.get("id", f.stem)] = d
    return ut


def bygg(rapportfil: Path, traffar: dict[str, dict]):
    data = yaml.safe_load(rapportfil.read_text())["rapporter"]
    writes, saknas, sedda = [], [], {}
    for r in data:
        grupper = []
        for gi, g in enumerate(r["grupper"]):
            ids = []
            for pref in g["traffar"]:
                m = [i for i in traffar if i.startswith(str(pref))]
                if len(m) != 1:
                    saknas.append((r["id"], pref, len(m)))
                    continue
                if m[0] in sedda:
                    saknas.append((r["id"], pref, "dubblett i " + sedda[m[0]]))
                sedda[m[0]] = r["id"]
                ids.append(m[0])
            ny = {"rubrik": g["rubrik"], "vikt": g["vikt"], "forklaring": g.get("forklaring", "").strip(),
                  "hema": (g.get("hema") or "").strip(), "uppfoljning": g.get("uppfoljning", ""),
                  "traffar": ids}
            # Fälten som fyndsidan visar: citat, översättning, sammanhang och en beskrivning av källan.
            for k in EXTRA:
                if g.get(k):
                    ny[k] = g[k].strip() if isinstance(g[k], str) else g[k]
            if g["vikt"] >= 2:
                brist = [k for k in ("kalla_info", "oversattning", "kontroll") if not g.get(k)]
                brist += [f"kalla_info.{k}" for k in KALLA_INFO if g.get("kalla_info") and not g["kalla_info"].get(k)]
                if brist:
                    saknas.append((r["id"], g["rubrik"][:40], "saknar " + ", ".join(brist)))
            grupper.append(ny)
        grupper.sort(key=lambda g: -g["vikt"])
        doc = {k: r.get(k, "") for k in ("titel", "typ", "kalla", "datum", "syfte", "sammanfattning")}
        doc["bevakningar"] = r.get("bevakningar") or ([r["kalla"]] if r.get("typ") == "bevakning" else [])
        doc.update(grupper=grupper, antal=sum(len(g["traffar"]) for g in grupper),
                   hogsta_vikt=max((g["vikt"] for g in grupper), default=0))
        writes.append(("rapporter", r["id"], doc))
    return writes, saknas


if __name__ == "__main__":
    src = Path(sys.argv[1])
    dump = Path(sys.argv[sys.argv.index("--traffar") + 1])
    ut = Path(sys.argv[sys.argv.index("--ut") + 1]) if "--ut" in sys.argv else Path("/tmp/db")
    writes, saknas = bygg(src, las_dump(dump))
    for s in saknas:
        print("VARNING", s)
    from .publicera import skriv_batchar
    for f in skriv_batchar(writes, ut):
        print(f, f.read_text())
