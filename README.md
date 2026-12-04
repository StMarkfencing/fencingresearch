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

Bevakningar och sökningar skapas på webbplatsen (menyn Sök och Bevakningar) och
sparas i dess databas. Schemalagda Claude-körningar hämtar dem, kör dem mot arkiven och
skriver tillbaka träffar och rapporter. Se `docs/korning.md`.

1. **Sök** – på webbplatsen, eller lokalt: `python -m fr.motor -b fäktmästare -k riksarkivet --till 1700`
   eller egna mönster: `python -m fr.motor "fechtm*" "marxbr*"`.
   Sökkön: `python -m fr.motor --sokningar-fil <export>`.
2. **Bevaka** – `python -m fr.motor --bevakningar-fil <export>` kör sidans bevakningar
   (utan argument används `config/bevakningar.yaml`) och sparar nya träffar i
   `data/korningar/<datum>.json`.
3. **Rapportera** – Claude grupperar träffarna, förklarar dem och värderar dem 1–5 i en
   rapport (`rapporter/*.yaml`, `python -m fr.rapport`). Rapporterna visas under Rapporter.
4. **Spara fynd** – det som är värt att behålla sparas i fyndarkivet med en knapp.
   AI-tolkad handskrift innehåller fel, så fynd märks *att verifiera* tills de kontrollerats
   mot bilden.
5. **Skriva** – under Artiklar gör Claude utkast utifrån valda fynd.

## Lägga till en källa

Skapa `fr/kallor/<namn>.py` med en funktion `sok(monster, max_poster=…) -> list[Traff]`
och registrera den i `KALLOR` i `fr/motor.py`.

## Krav

Python 3.10+, `pip install -r requirements.txt`. Molnmiljön måste tillåta
arkivens värdnamn (se källkartan).
