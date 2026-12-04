# Fäktarkivet (fencingresearch)

Ett forskningsverktyg som letar efter okända spår av fäktning och våld i
svenska och utländska arkiv, med särskilt fokus på sådant som HEMA-världen
inte känner till.

## Delar

| Del | Var | Vad |
|---|---|---|
| Ordlistan | `config/ordlista.yaml` | Begrepp (fäktmästare, fäktskola, gillen …) med historiska stavningar på svenska, tyska, latin och franska. |
| Bevakningar | `config/bevakningar.yaml` | Sökningar som körs regelbundet. Bara nya träffar rapporteras. |
| Källkartan | `config/kallkarta.yaml` | Var man letar och vilka källor som kan sökas automatiskt. |
| Källkopplingar | `fr/kallor/` | Riksarkivet (AI-tolkade handskrifter och förteckningar), Språkbanken Korp, Libris, K-samsök. |
| Sökmotorn | `fr/motor.py` | Kör begrepp mot källor, filtrerar på årtal, håller reda på sedda träffar. |
| Webbplatsen | `webb/index.html` | Privat Claude-sida med databas: fyndarkiv, granskning, bevakningar, projekt och källkarta. |
| Projekt | `projekt/` | Rapporter från avgränsade forskningsprojekt. |

Webbplatsen: https://claude.ai/artifact/JTZeqAgK2ZM9YGwDb8M97v (privat).

## Arbetsflöde

1. **Sök** – `python -m fr.motor -b fäktmästare -k riksarkivet korp --till 1700`
   eller egna mönster: `python -m fr.motor "fechtm*" "marxbr*"`.
2. **Bevaka** – `python -m fr.motor --bevakningar` kör alla aktiva bevakningar
   och sparar nya träffar i `data/korningar/<datum>.json`.
3. **Granska** – nya träffar läggs i webbplatsens lista *Att granska*.
   AI-tolkad handskrift innehåller fel, så varje träff kontrolleras mot bilden.
4. **Dokumentera** – ett fynd får rubrik, rättad transkription, motivering
   (varför det är viktigt), personer, källhänvisning, bildutsnitt av originalet
   och en kontroll av om det redan är publicerat.

## Lägga till en källa

Skapa `fr/kallor/<namn>.py` med en funktion `sok(monster, max_poster=…) -> list[Traff]`
och registrera den i `KALLOR` i `fr/motor.py`.

## Krav

Python 3.10+, `pip install -r requirements.txt`. Molnmiljön måste tillåta
arkivens värdnamn (se källkartan).
