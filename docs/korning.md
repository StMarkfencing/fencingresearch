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

## Grundprincip: uppdrag, inte ordlistor

Primärkällor (arkiv, handskrifter, tryck före 1800) går före modern litteratur i allt
arbete. Se *Primärkällor först* under Vikt.

Varje sökning och bevakning har ett `uppdrag` i fritext. Sökorden (`sokord`) är bara
startpunkter. Claude ska arbeta som en forskare med uppdraget:

1. **Tolka uppdraget.** Vad är frågan, vilken period, vilka miljöer och vilka typer av
   källor kan svara på den? Läs bevakningens `arbete` (lägesbild, öppna spår, tidigare
   termer och källor) så att du bygger vidare och inte gör om.
2. **Bredda sökorden.** Ta fram tidstypiska stavningar och synonymer (svenska, tyska,
   latin, franska, danska), fäkttermer från perioden (vapen, garder, hugg, stötar,
   lektioner, uppvisningar, titlar), namn och orter från tidigare fynd. Kör dem med
   `python -m fr.motor "<mönster>" ... -k riksarkivet libris ksamsok --fran --till -o fil.json`.
3. **Läs sammanhanget.** För lovande träffar: läs hela sidan (ALTO-texten eller bilden),
   gärna sidorna före och efter, och följ upp vilka personer det gäller. Sök vidare på
   namnen. Det är ofta där det nya finns.
4. **Gå igenom litteraturen.** Sök på webben (Wiktenauer, Acta Periodica Duellatorum,
   HROARR, DiVA, Google Books, Runeberg, Alvin, SSNE, Svenskt biografiskt lexikon) efter
   det du hittat, så att rapporten kan säga vad som redan är känt och vad som är nytt.
5. **Hitta nya källor.** Notera arkiv, samlingar, databaser och tryckta utgåvor som
   borde genomsökas. Lägg till dem i `kallor` (grupp, namn, url, automatisk ja/delvis/nej,
   beskrivning med "hittad av <bevakning>") och i `config/kallkarta.yaml`. Om en källa går
   att söka via ett API: skriv en ny modul i `fr/kallor/` och registrera den.
6. **Utöka ordlistan.** Nya stavningar och termer som gav träffar läggs i
   `config/ordlista.yaml`.
7. **Uppdatera `arbete`** på bevakningen (update med if_version):
   - `lagesbild`: 2 till 4 meningar om vad som är känt nu och vad som fattas
   - `sokord`: alla sökord som använts hittills (lägg till nya)
   - `termer_nya`: [{term, varfor}] för nya tidstypiska termer
   - `kallor`: källor som genomsökts, `kallor_nya`: [{namn, url, varfor}]
   - `litteratur`: [{titel, kommentar}] som gåtts igenom
   - `spar`: [{text, status: "öppet"|"följt"}]; markera följda spår och lägg till nya
   - `logg`: lägg till {datum, gjort} med en mening om körningen

## A. Sökkön (varje timme 08–22)

1. Exportera `sokningar` och `bevakningar`. Om ingen sökning har `status: "väntar"` och
   ingen bevakning har `kor_nu: "väntar"`, komplettera äldre fynd (se *Fälten för varje
   fynd*) och avsluta sedan.
   Bevakningar med `kor_nu: "väntar"` har Anders beställt med knappen Kör nu: se avsnittet
   *Kör nu* nedan. Ta dem först.
2. Sätt varje väntande sökning till `status: "pågår"` (update med if_version).
3. Arbeta med uppdraget enligt grundprincipen ovan. Startorden kan köras med
   `python -m fr.motor --sokningar-fil /tmp/dbx/sokningar` (skriver `data/sokningar/<id>.json`).
   Lägg ihop alla träffar du vill rapportera i en JSON-lista.
4. `python -m fr.publicera traffar <fil> --ut /tmp/db/<id> --finns /tmp/dbx/traffar` och
   skicka varje `batch_*.json` som ArtifactData batch.
5. Skriv en rapport (se nedan) med `kalla` = sökningens id och publicera den.
6. Uppdatera sökningen: `status: "klar"`, `klar` (dagens datum), `antal`, `rapport` (rapportens id).
   Vid fel: `status: "fel"` och `fel` med en kort förklaring. Har sökningen fältet
   `artikel` kommer den från artikelverktyget: nämn det i sammanfattningen. Har den fältet
   `lucka` ska rapportens sammanfattning börja med om luckan gick att fylla, och de
   relevanta grupperna läggs till i artikelns `underlag` (id `g:<rapport-id>:<index>`).

### Kör nu

För varje bevakning med `kor_nu: "väntar"`:

1. Sätt `kor_nu: "pågår"` och `kor_nu_start` (datum och klockslag, svensk tid) med if_version.
2. Kör bevakningen precis som i B (steg 2 till 6), även om den är pausad eller nyss körd.
3. Sätt `kor_nu: null` (ta bort beställningen), `senast`, `totalt` och `arbete`. Vid fel:
   `kor_nu: null` och en rad i `arbete.logg` som säger vad som gick fel.

## B. Veckobevakningen (måndagar)

1. Exportera `bevakningar`, `fynd`, `rapporter` och `traffar`.
2. För varje aktiv bevakning (inte `aktiv: false` eller `schema: "pausad"`): arbeta med
   uppdraget enligt grundprincipen. Börja med de öppna spåren. Kör också startorden med
   `python -m fr.motor --bevakningar-fil /tmp/dbx/bevakningar`, som bara ger träffar som
   inte setts förut (`data/sedda.json`).
3. Publicera träffarna som i A4. Fältet `bevakning` blir bevakningens id.
4. Skriv en rapport per bevakning med `typ: bevakning`, `kalla` = bevakningens id och
   `bevakningar` = alla bevakningar rapporten rör. Skriv rapport även när det inte finns
   nya arkivträffar men litteraturen eller spåren gav något.
5. Uppdatera varje körd bevakning: `senast`, `totalt` och `arbete`.
6. Fyndarkivet byggs automatiskt: varje rapportgrupp med vikt 2 eller mer räknas som ett fynd
   på sajten, utan att någon sparar det. Därför ska rapporten sätta `bevakningar` rätt.
   Grupper som Anders markerat som brus har `brus: true`; ta inte upp dem igen i senare
   rapporter, och sänk vikten för liknande träffar. Äldre fynd i samlingen `fynd` med
   `brus: true` visas inte heller.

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
- Varje grupp med vikt 2 eller mer blir ett fynd med en egen sida på sajten och ska ha fälten
  i *Fälten för varje fynd* nedan (`kalla_info`, `citat`, `oversattning`, `kontroll`).
  `fr.rapport` varnar när de saknas. För vikt 3 och högre ska gruppen också ha:
  - `utdrag`: ett längre sammanhängande utdrag ur källan (hela stycket, brevet eller kapitlet,
    inte bara träffraden). För Korp: hämta större kontext via API:t
    (`https://ws.spraakbanken.gu.se/ws/korp/v8/query`, `default_context=8 sentence`).
    För Riksarkivet: hela sidans ALTO-text. `utdrag_kalla` säger exakt var utdraget kommer ifrån.
  - `oversattning`: översättning av utdraget till modern svenska, [?] vid osäkra ställen.
  - `kontext`: 2 till 4 stycken om källan (typ, datering, utgåva), personerna, orden och
    fäkttermerna i sin tid, och vad det betyder för fäktningens historia.

### Fälten för varje fynd

Fyndarkivet visar de senast inkomna fynden först och markerar nya fynd efter vikt. Varje
fynd ska gå att förstå utan förkunskaper, så varje grupp med vikt 2 eller mer har:

- `citat`: det viktigaste stället ordagrant i originalspråket, som det faktiskt står i källan
  (läst på bild när det går). Kortare än `utdrag`. Utelämna fältet hellre än att gissa.
- `oversattning`: citatet (eller utdraget) på modern svenska, [?] vid osäkra ställen. Är
  källan redan på modern svenska: skriv det.
- `kalla_info`: fyra korta svar på vanlig svenska:
  - `vad`: vad det är för slags källa (ett kungligt brev, en räkenskap, ett domboksprotokoll,
    en tryckt bok, en kyrkmålning) och vad den användes till.
  - `nar`: när den skrevs eller trycktes, så exakt som källan säger.
  - `vem`: vem som skrev, utfärdade eller förde den. "Framgår inte" om det inte går att se.
  - `var`: var den finns i dag: arkiv eller bibliotek, referens och bildnummer.
- `kontroll`: hur säkert det är, i en eller två meningar med orden *belagt* (läst i källan,
  helst på bild), *tolkning* (vår slutsats) och *okontrollerat* (AI-tolkad text som inte
  lästs på bild, eller uppgifter ur litteratur som inte kontrollerats).

Hitta aldrig på något av detta. Står det inte i källan eller underlaget: skriv "Framgår inte".

**Komplettering av äldre fynd.** Äldre fynd saknar ofta fälten. De ligger då i samlingen
`fyndinfo`, med id `<rapport-id>__<index>` för en rapportgrupp och `f__<fynd-id>` för ett
sparat fynd, och fälten `rubrik` (de 30 första tecknen av fyndets rubrik, som kontroll),
`citat`, `oversattning`, `kontext`, `utdrag`, `utdrag_kalla`, `kalla_info` och `kontroll`.
Sidan fyller bara i det som saknas i själva gruppen. Saknas `kalla_info` visar sidan arkiv
och datum ur träffarna; öppnas ett fynd utan översättning låter sidan Claude göra ett
okontrollerat utkast. När sökkön inte har något i kö (A1) ska den exportera `rapporter`,
`fynd`, `fyndinfo` och `traffar` och i stället komplettera upp
till 10 fynd, nyaste och viktigaste först: de som saknar `fyndinfo` eller vars
`kontroll` säger att texten är skriven av Claude på sidan. Läs källan (bilden för
Riksarkivet), skriv fälten ovan med `merge` och sätt `kontroll` efter vad som faktiskt
lästs. Skriv inget annat i databasen den timmen.

Vilka fynd som Anders sett ligger i `installningar/sedda` (`ids`). Rör inte den.

### Vikt

Värdera både utifrån sökningens syfte och utifrån var HEMA-forskningen står.

| Vikt | Betyder | Exempel |
|---|---|---|
| 5 | Mycket stort | Okänt fäktmanuskript eller fäktbok. Detaljerad okänd uppgift om ett fäktgille, en Fechtschule eller en fäktmästare (stadgar, elever, lektioner, uppvisningar). |
| 4 | Stort | Ny namngiven fäktmästare eller fäktsal. Ny uppgift om när och varför en institution anställde fäktmästare. Konkreta uppgifter om undervisning. |
| 3 | Intressant | Ny detalj om en känd person eller miljö. Svenska exemplar av kända fäktböcker med möjlig proveniens. |
| 2 | Bakgrund | Dansmästare, adlig uppfostran, kända tryck, sammanhang. |
| 1 | Brus | Ordet betyder något annat, militär exercis, föremål utan fäktkoppling. |

**Primärkällor först.** Arkivhandlingar, handskrifter och tryck från före 1800 är det som
räknas. Moderna källor (böcker, artiklar, avhandlingar och utgåvor tryckta efter 1800,
Libris- och DiVA-träffar på modern litteratur) är lågprio: de används för att se vad som
redan är publicerat och för att hitta vägen till primärkällan, inte som fynd i sig.
- En grupp som bara bygger på modern litteratur får högst vikt 2 och `kalltyp: litteratur`.
- Pekar litteraturen på en okänd primärkälla: leta upp primärkällan och gör den till fyndet,
  och lägg litteraturen i `hema` som "tidigare publicerat".
- Lägg inte söktid på Libris och DiVA förrän arkivkällorna är genomsökta.
- Sajten lägger automatiskt fynd där alla träffar är från efter 1800 (eller som saknar
  träffar) under "Moderna källor, lågprio". `kalltyp: primar` eller `litteratur` styr det
  uttryckligen.

Kända saker i HEMA-litteraturen (sänk vikten om inget nytt tillkommer): exercitiemästarna
i Uppsala från 1663, Thomas Bellenden (SSNE 8267), bröderna Porath i Lund (Tersmeden 2012),
de stora tryckta fäktböckerna (Meyer, Fabris, Capoferro, L'Ange m.fl.). Kontrollera mot
Wiktenauer och Acta Periodica Duellatorum när du är osäker.

## Avslutning

Committa `data/` och `rapporter/` till main och pusha. Sammanfatta kort: antal träffar,
rapporternas viktigaste spår (vikt 4 och 5 först) och fel i någon källa.
