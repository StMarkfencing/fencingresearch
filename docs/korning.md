# Så kör Claude Fäktarkivet

Instruktioner för de schemalagda körningarna. Webbplatsen är
https://claude.ai/artifact/JTZeqAgK2ZM9YGwDb8M97v och dess databas är sanningen för
bevakningar, sökningar, rapporter och fynd. Sidan kan inte själv nå arkiven, därför
kör Claude sökningarna och skriver tillbaka resultatet.

Skriv allt på svenska, utan tankstreck som skiljetecken i löptext.

## Förberedelse

    pip install -r requirements.txt

Exportera de samlingar som behövs med ArtifactData (action `list`, `query.limit` 1000,
`out_dir`), till exempel `/tmp/dbx`. Varje dokument blir `/tmp/dbx/<samling>/<id>.json`.

## A. Sökkön (flera gånger om dagen)

1. Exportera `sokningar`. Om ingen har `status: "väntar"`, avsluta utan att skriva något.
2. Sätt varje väntande sökning till `status: "pågår"` (update med if_version).
3. `python -m fr.motor --sokningar-fil /tmp/dbx/sokningar` skriver `data/sokningar/<id>.json`.
4. `python -m fr.publicera traffar data/sokningar/<id>.json --ut /tmp/db/<id>` och skicka
   varje `batch_*.json` som ArtifactData batch. Lägg till `--finns /tmp/dbx/traffar`
   (exporterade träffar) så skrivs träffar som redan finns inte över.
5. Skriv en rapport (se nedan) och publicera den.
6. Uppdatera sökningen: `status: "klar"`, `klar` (dagens datum), `antal`, `rapport` (rapportens id).
   Vid fel: `status: "fel"` och `fel` med en kort förklaring.

## B. Veckobevakningen (måndagar)

1. Exportera `bevakningar`.
2. `python -m fr.motor --bevakningar-fil /tmp/dbx/bevakningar` kör alla aktiva bevakningar
   (inte de med `aktiv: false` eller `schema: "pausad"`) och skriver bara nya träffar till
   `data/korningar/<datum>.json`.
3. Publicera träffarna som i A4. Fältet `bevakning` blir bevakningens id.
4. Skriv en rapport per bevakning som fått nya träffar.
5. Uppdatera varje körd bevakning: `senast` och `totalt`.

## Rapporter

En rapport ersätter granskningslistan. Den ska gå att läsa utan att öppna träffarna.
Skriv den som `rapporter/<datum>-<id>.yaml` i samma format som
`rapporter/2026-12-04-pilot.yaml` och gör om den med

    python -m fr.rapport rapporter/<fil>.yaml --traffar /tmp/dbx/traffar --ut /tmp/db/rapport

(exportera `traffar` igen efter publiceringen så att de nya finns med). Skicka batchen.

Så skrivs rapporten:

- Läs varje träff. För Riksarkivet: läs AI-texten och, för allt som kan vara vikt 3 eller
  högre, bildutsnittet (`bild_url`) och gärna hela sidan, eftersom AI-tolkningen har fel.
- Gruppera träffar som handlar om samma person, händelse eller sak.
- Varje grupp får: `rubrik` (vad det är, med namn och år), `forklaring` (vad källan säger,
  med citat, vem som är vem, i klartext), `hema` (varför det spelar roll för HEMA-forskningen
  och om det redan är känt), `uppfoljning` (nästa konkreta steg) och `vikt`.
- `sammanfattning`: 2 till 4 stycken. Börja med svaret på sökningens syfte, även om svaret
  är att inget hittades. Lyft de viktigaste spåren och säg vad de kan användas till.
- Allt brus i en eller två grupper med vikt 1 och en mening om varför det är brus.

### Vikt

Värdera både utifrån sökningens syfte och utifrån var HEMA-forskningen står.

| Vikt | Betyder | Exempel |
|---|---|---|
| 5 | Mycket stort | Okänt fäktmanuskript eller fäktbok. Detaljerad okänd uppgift om ett fäktgille, en Fechtschule eller en fäktmästare (stadgar, elever, lektioner, uppvisningar). |
| 4 | Stort | Ny namngiven fäktmästare eller fäktsal. Ny uppgift om när och varför en institution anställde fäktmästare. Konkreta uppgifter om undervisning. |
| 3 | Intressant | Ny detalj om en känd person eller miljö. Svenska exemplar av kända fäktböcker med möjlig proveniens. |
| 2 | Bakgrund | Dansmästare, adlig uppfostran, kända tryck, sammanhang. |
| 1 | Brus | Ordet betyder något annat, militär exercis, föremål utan fäktkoppling. |

Kända saker i HEMA-litteraturen (sänk vikten om inget nytt tillkommer): exercitiemästarna
i Uppsala från 1663, Thomas Bellenden (SSNE 8267), bröderna Porath i Lund (Tersmeden 2012),
de stora tryckta fäktböckerna (Meyer, Fabris, Capoferro, L'Ange m.fl.). Kontrollera mot
Wiktenauer och Acta Periodica Duellatorum när du är osäker.

## Avslutning

Committa `data/` och `rapporter/` till main och pusha. Sammanfatta kort: antal träffar,
rapporternas viktigaste spår (vikt 4 och 5 först) och fel i någon källa.
