"""Väljer nästa självgående forskningsvarv när sökkön är tom.

    python -m fr.plan nasta --bevakningar /tmp/dbx/bevakningar      # föreslår nästa varv
    python -m fr.plan svep mdz mastare -o /tmp/svep.json            # kör en ruta i svepplanen
    python -m fr.plan klar svep "mdz x mastare" --traffar 40 --nya 3 --fil /tmp/svep.json # skriver i täckningen
    python -m fr.plan laget                                         # hur mycket som är genomsökt

Varven går runt i ordningen VARV, så att öppna spår, breda svep, personkedjor och nya
källor alla blir gjorda. Loggen data/tackning.json committas efter varje varv.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import yaml

from .motor import ROT, kor, las_db_fil, las_sedda, spara_sedda

SVEP = ROT / "config" / "svep.yaml"
TACKNING = ROT / "data" / "tackning.json"
VARV = ["spår", "svep", "kedja", "svep", "spår", "svep", "ny källa", "svep"]
SAMTIDIGA = 3
VILA_SPAR = 21    # dagar innan ett spår som inte gick att lösa prövas igen
VILA_SVEP = 90    # dagar innan en genomsökt ruta söks om (källorna växer)


def svepplan() -> dict:
    return yaml.safe_load(SVEP.read_text())


def las() -> list[dict]:
    return json.loads(TACKNING.read_text()) if TACKNING.exists() else []


def _senast(logg: list[dict], typ: str) -> dict[str, str]:
    return {r["nyckel"]: r["datum"] for r in logg if r["typ"] == typ}


def _vilar(datum: str | None, dagar: int, idag: date) -> bool:
    return bool(datum) and date.fromisoformat(datum) > idag - timedelta(days=dagar)


def spar_nyckel(bevakning: str, text: str) -> str:
    return f"{bevakning}:{hashlib.sha1(text.encode()).hexdigest()[:8]}"


def nasta_spar(bev: list[dict], logg: list[dict], idag: date) -> dict | None:
    """Ett öppet spår ur den bevakning som längst varit utan spårvarv."""
    gjorda = _senast(logg, "spår")
    per_bev = {}
    for k, d in gjorda.items():
        b = k.rsplit(":", 1)[0]
        per_bev[b] = max(per_bev.get(b, ""), d)
    val = []
    for b in bev:
        if not b.get("aktiv", True) or b.get("schema") == "pausad":
            continue
        for i, s in enumerate((b.get("arbete") or {}).get("spar") or []):
            k = spar_nyckel(b["id"], s["text"])
            if s.get("status") == "öppet" and not _vilar(gjorda.get(k), VILA_SPAR, idag):
                val.append((gjorda.get(k, ""), per_bev.get(b["id"], ""), i, b["id"], k, s["text"]))
    if not val:
        return None
    *_, bid, k, text = min(val)
    return {"typ": "spår", "nyckel": k, "bevakning": bid, "uppdrag": text}


def nasta_svep(logg: list[dict], idag: date, hoppa: set[str] = frozenset()) -> dict | None:
    """Nästa ruta: aldrig sökta först, och växla källa så att ett tema prövas brett."""
    plan, gjorda = svepplan(), _senast(logg, "svep")
    val = []
    for ti, (tema, t) in enumerate(plan["teman"].items()):
        for ki, (kalla, k) in enumerate(plan["kallor"].items()):
            nyckel = f"{kalla} x {tema}"
            if kalla in hoppa or not any(t.get(s) for s in k["sprak"]) or _vilar(gjorda.get(nyckel), VILA_SVEP, idag):
                continue
            val.append((gjorda.get(nyckel, ""), sum(g.startswith(kalla + " x") for g in gjorda), ti, ki, nyckel, t["fraga"]))
    if not val:
        return None
    *_, nyckel, fraga = min(val)
    kalla, tema = nyckel.split(" x ")
    return {"typ": "svep", "nyckel": nyckel, "uppdrag": fraga,
            "kommando": f"python -m fr.plan svep {kalla} {tema} -o /tmp/svep.json"}


def nasta(bev: list[dict], logg: list[dict] | None = None, idag: date | None = None,
          hoppa: set[str] = frozenset()) -> dict:
    logg, idag = las() if logg is None else logg, idag or date.today()
    typ = VARV[len(logg) % len(VARV)]
    forslag = None
    if typ == "spår":
        forslag = nasta_spar(bev, logg, idag)
    elif typ == "svep":
        forslag = nasta_svep(logg, idag, hoppa)
    if forslag or typ in ("kedja", "ny källa"):
        return forslag or {"typ": typ, "nyckel": "", "uppdrag": f"Följ avsnittet om {typ} i docs/korning.md."}
    # Slut på rutor eller spår: byt hellre typ än att stå still.
    return (nasta_svep(logg, idag, hoppa) or nasta_spar(bev, logg, idag)
            or {"typ": "kedja", "nyckel": "", "uppdrag": "Följ avsnittet om kedja i docs/korning.md."})


def kor_svep(kalla: str, tema: str, max_poster: int = 40, logg=print) -> dict:
    """Kör alla ord i ett tema mot en källa, period för period. Bara nya träffar returneras.
    tak = ord som slog i taget för antal träffar, där det alltså finns mer att hämta."""
    plan = svepplan()
    k, t = plan["kallor"][kalla], plan["teman"][tema]
    # kallord = ord som bara passar en viss källa, t.ex. tidens stavningar i handskrifter
    ord_ = list(dict.fromkeys([o for s in k["sprak"] for o in t.get(s) or []] + (t.get("kallord") or {}).get(kalla, [])))
    fel: list[str] = []
    tak: list[str] = []
    monster = []
    for o in ord_:
        if " " in o:
            o = f'"{o}"'
        elif k["jokertecken"]:
            o += "*"
        monster.append((tema, o))
    jobb = [(m, fran, till) for fran, till in k["perioder"] for m in monster]

    def ett(j):
        m, fran, till = j
        rader: list[str] = []
        tr = kor([m], [kalla], fran, till, max_poster, rader.append)
        return f"{fran}-{till} {m[1]}", tr, rader

    alla = {}
    with ThreadPoolExecutor(SAMTIDIGA) as pool:  # få samtidiga, för att vara skonsam mot arkiven
        for namn, tr, rader in pool.map(ett, jobb):
            for rad in rader:
                logg(f"{namn}: {rad.strip()}")
                if rad.lstrip().startswith("!"):
                    fel.append(rad.strip())
            if len(tr) >= max_poster:
                tak.append(namn)
            for x in tr:
                alla.setdefault(x.id, x)
    sedda = las_sedda()
    nya = [x for i, x in alla.items() if i not in sedda]
    return {"totalt": len(alla), "nya": [x.som_dict() for x in nya], "fel": fel, "tak": tak,
            "sokningar": len(monster) * len(k["perioder"])}


def skriv_klar(typ: str, nyckel: str, traffar: int, nya: int, anteckning: str = "", idag: date | None = None,
               fil: str | None = None):
    """Loggar varvet. Träffarna i fil räknas som sedda först nu, så att ett avbrutet varv görs om."""
    if fil:
        spara_sedda(las_sedda() | {t["id"] for t in json.loads(Path(fil).read_text())})
    logg = las()
    logg.append({"datum": (idag or date.today()).isoformat(), "typ": typ, "nyckel": nyckel,
                 "traffar": traffar, "fynd": nya, "anteckning": anteckning})
    TACKNING.parent.mkdir(exist_ok=True)
    TACKNING.write_text(json.dumps(logg, ensure_ascii=False, indent=1) + "\n")


def laget() -> str:
    plan, logg = svepplan(), las()
    rutor = [f"{k} x {t}" for k, kv in plan["kallor"].items() for t, tv in plan["teman"].items()
             if any(tv.get(s) for s in kv["sprak"])]
    gjorda = _senast(logg, "svep")
    return (f"{sum(r in gjorda for r in rutor)} av {len(rutor)} rutor genomsökta, {len(logg)} varv totalt, "
            f"{sum(r['fynd'] for r in logg)} fynd")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Självgående forskningsvarv")
    u = p.add_subparsers(dest="lage", required=True)
    a = u.add_parser("nasta")
    a.add_argument("--bevakningar", required=True, help="bevakningar exporterade ur sidans databas")
    a.add_argument("--hoppa", nargs="*", default=[], help="källor som inte svarar i dag")
    a = u.add_parser("svep")
    a.add_argument("kalla")
    a.add_argument("tema")
    a.add_argument("--max", type=int, default=40, help="träffar per ord och period")
    a.add_argument("-o", "--ut", required=True)
    a = u.add_parser("klar")
    a.add_argument("typ", choices=sorted(set(VARV)))
    a.add_argument("nyckel")
    a.add_argument("--traffar", type=int, default=0)
    a.add_argument("--nya", type=int, default=0, help="antal fynd i rapporten (vikt 2 eller mer)")
    a.add_argument("--anteckning", default="")
    a.add_argument("--fil", help="svepets JSON-fil, vars träffar nu räknas som sedda")
    u.add_parser("laget")
    a = p.parse_args()
    if a.lage == "nasta":
        print(json.dumps(nasta(las_db_fil(a.bevakningar), hoppa=set(a.hoppa)), ensure_ascii=False, indent=1))
    elif a.lage == "svep":
        r = kor_svep(a.kalla, a.tema, a.max)
        Path(a.ut).write_text(json.dumps(r["nya"], ensure_ascii=False, indent=1))
        print(f"{r['totalt']} träffar, {len(r['nya'])} nya, {len(r['fel'])} av {r['sokningar']} sökningar gav fel")
        if r["tak"]:
            print("Slog i taget, sök djupare med --max eller snävare fras: " + "; ".join(r["tak"]))
    elif a.lage == "klar":
        skriv_klar(a.typ, a.nyckel, a.traffar, a.nya, a.anteckning, fil=a.fil)
        print(laget())
    else:
        print(laget())
