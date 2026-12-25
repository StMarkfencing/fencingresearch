"""Sökmotorn: kör begrepp ur ordlistan mot valda källor, sorterar bort
dubbletter och håller reda på vilka träffar som redan setts."""

from __future__ import annotations

import json
import re
import sys
from datetime import date
from pathlib import Path

import yaml

from .kallor import Traff, archiveorg, europeana, googlebooks, kbtidningar, korp, ksamsok, kubhist, libris, mdz, nbno, riksarkivet

ROT = Path(__file__).resolve().parent.parent
KALLOR = {
    "riksarkivet": riksarkivet.sok,
    "riksarkivet-forteckning": lambda m, **kw: riksarkivet.sok(m, handskrift=False, **kw),
    "korp": korp.sok,
    "riksdag": korp.sok_riksdag,
    "libris": libris.sok,
    "ksamsok": ksamsok.sok,
    "kb-tidningar": kbtidningar.sok,
    "kubhist": kubhist.sok,
    "europeana": europeana.sok,
    "mdz": mdz.sok,
    "nb-no": nbno.sok,
    "google-books": googlebooks.sok,
    "archive-org": archiveorg.sok,
    "archive-org-text": archiveorg.sok_text,
}
SEDDA = ROT / "data" / "sedda.json"


def ordlista() -> dict:
    return yaml.safe_load((ROT / "config" / "ordlista.yaml").read_text())["begrepp"]


def bevakningar() -> list[dict]:
    return yaml.safe_load((ROT / "config" / "bevakningar.yaml").read_text())["bevakningar"]


def monster_for(begrepp: list[str] | None = None, extra: list[str] | None = None) -> list[tuple[str, str]]:
    ol = ordlista()
    ut = []
    for namn in begrepp or []:
        for m in ol[namn]["monster"]:
            ut.append((namn, m))
    for m in extra or []:
        ut.append(("eget", m))
    return ut


def _ar(datum: str) -> int | None:
    m = re.search(r"\d{4}", str(datum or ""))
    return int(m.group()) if m else None


def kor(monster: list[tuple[str, str]], kallor: list[str], fran: int | None = None,
        till: int | None = None, max_poster: int = 100, logg=print) -> list[Traff]:
    """Kör alla mönster mot alla källor. Filtrerar på årtal när datering finns."""
    alla: dict[str, Traff] = {}
    for kalla in kallor:
        for begrepp, m in monster:
            if kalla == "korp" and " " in m and "'" in m:
                continue
            try:
                traffar = KALLOR[kalla](m, max_poster=max_poster, fran=fran, till=till)
            except Exception as e:  # en trasig källa ska inte stoppa resten
                logg(f"  ! {kalla} '{m}': {e}")
                continue
            n = 0
            for t in traffar:
                ar = _ar(t.datum)
                if ar and ((fran and ar < fran) or (till and ar > till)):
                    continue
                t.begrepp = begrepp
                if t.id not in alla:
                    alla[t.id] = t
                    n += 1
            logg(f"  {kalla:24} {m:22} {n:4} träffar")
    return list(alla.values())


def las_sedda() -> set[str]:
    return set(json.loads(SEDDA.read_text())) if SEDDA.exists() else set()


def spara_sedda(ids: set[str]):
    SEDDA.parent.mkdir(exist_ok=True)
    SEDDA.write_text(json.dumps(sorted(ids), indent=0))


def las_db_fil(fil: str | Path) -> list[dict]:
    """Läser dokument exporterade ur sidans databas: en lista med {id, ...fält},
    en lista med {id, data}, eller en katalog med en JSON-fil per dokument."""
    p = Path(fil)
    if p.is_dir():
        rader = []
        for f in sorted(p.glob("*.json")):
            d = json.loads(f.read_text())
            rader.append({"id": d.get("id", f.stem), **d.get("data", d)})
        return rader
    d = json.loads(p.read_text())
    return [{"id": x["id"], **x.get("data", x)} for x in d]


def _monster(b: dict) -> list[tuple[str, str]]:
    """Sökord från en bevakning eller sökning. Sidan sparar färdiga sokord;
    YAML-filen anger begrepp och egna monster."""
    if b.get("sokord"):
        ol = ordlista()
        till_begrepp = {m: namn for namn, v in ol.items() for m in v["monster"]}
        return [(till_begrepp.get(m, "eget"), m) for m in b["sokord"]]
    return monster_for(b.get("begrepp"), b.get("monster"))


def kor_bevakningar(namn: str | None = None, logg=print, lista: list[dict] | None = None) -> dict:
    """Kör bevakningar och returnerar endast nya träffar per bevakning.
    lista = bevakningar exporterade ur sidans databas; annars config/bevakningar.yaml."""
    sedda = las_sedda()
    resultat = {}
    for b in (lista if lista is not None else bevakningar()):
        if namn and b["id"] != namn:
            continue
        if not b.get("aktiv", True):
            continue
        logg(f"Bevakning: {b['namn']}")
        if b.get("schema") == "pausad":
            continue
        tr = kor(_monster(b), b["kallor"],
                 b.get("fran"), b.get("till"), b.get("max_poster", 100), logg)
        nya = [t for t in tr if t.id not in sedda]
        sedda |= {t.id for t in tr}
        resultat[b["id"]] = {"namn": b["namn"], "totalt": len(tr), "nya": [t.som_dict() for t in nya]}
        logg(f"  => {len(tr)} träffar, {len(nya)} nya")
    spara_sedda(sedda)
    ut = ROT / "data" / "korningar" / f"{date.today().isoformat()}.json"
    ut.parent.mkdir(parents=True, exist_ok=True)
    ut.write_text(json.dumps(resultat, ensure_ascii=False, indent=1))
    return resultat


def kor_sokning(s: dict, logg=print) -> Path:
    """Kör en sökning från sidans kö. Alla träffar sparas, även sådana som setts förut."""
    logg(f"Sökning: {s.get('namn') or s['id']}")
    tr = kor(_monster(s), s.get("kallor") or ["riksarkivet"], s.get("fran"), s.get("till"),
             s.get("max_poster", 100), logg)
    tr.sort(key=lambda t: (_ar(t.datum) or 9999))
    ut = ROT / "data" / "sokningar" / f"{s['id']}.json"
    ut.parent.mkdir(parents=True, exist_ok=True)
    ut.write_text(json.dumps({s["id"]: {"namn": s.get("namn", ""), "totalt": len(tr), "nya": [t.som_dict() for t in tr]}},
                             ensure_ascii=False, indent=1))
    logg(f"  => {len(tr)} träffar, sparat i {ut}")
    return ut


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(description="Sök i arkiven med HEMA-glasögon")
    p.add_argument("monster", nargs="*", help="egna sökmönster, * = jokertecken")
    p.add_argument("-b", "--begrepp", nargs="*", default=[], help="begrepp ur ordlistan")
    p.add_argument("-k", "--kallor", nargs="*", default=["riksarkivet", "korp"])
    p.add_argument("--fran", type=int)
    p.add_argument("--till", type=int)
    p.add_argument("--max", type=int, default=100)
    p.add_argument("-o", "--ut", help="spara som JSON")
    p.add_argument("--bevakningar", action="store_true", help="kör alla bevakningar")
    p.add_argument("--bevakningar-fil", help="bevakningar exporterade ur sidans databas (JSON eller katalog)")
    p.add_argument("--sokningar-fil", help="väntande sökningar ur sidans databas (JSON eller katalog)")
    a = p.parse_args()
    if a.sokningar_fil:
        for s in las_db_fil(a.sokningar_fil):
            if s.get("status", "väntar") == "väntar":
                print(kor_sokning(s))
        sys.exit()
    if a.bevakningar or a.bevakningar_fil:
        r = kor_bevakningar(lista=las_db_fil(a.bevakningar_fil) if a.bevakningar_fil else None)
        print(json.dumps({k: (v["totalt"], len(v["nya"])) for k, v in r.items()}, ensure_ascii=False))
        sys.exit()
    tr = kor(monster_for(a.begrepp, a.monster), a.kallor, a.fran, a.till, a.max)
    tr.sort(key=lambda t: (_ar(t.datum) or 9999))
    if a.ut:
        Path(a.ut).write_text(json.dumps([t.som_dict() for t in tr], ensure_ascii=False, indent=1))
    for t in tr:
        print(f"\n[{t.kalla}] {t.datum} {t.referens}\n  {t.titel[:120]}\n  {t.text[:300]}\n  {t.url}")
    print(f"\n{len(tr)} träffar")
