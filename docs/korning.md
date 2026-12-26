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
   `python -m fr.motor "<mönster>" ... -k riksarkivet riksdag kb-tidningar mdz --fran --till -o fil.json`.
   Se *Källor i verktyget* nedan för vilka källor som finns och vad de passar till.
3. **Läs sammanhanget.** För lovande träffar: läs hela sidan (ALTO-texten eller bilden),
   gärna sidorna före och efter, och följ upp vilka personer det gäller. Sök vidare på
   namnen. Det är ofta där det nya finns.
4. **Gå igenom litteraturen.** Sök på webben (Wiktenauer, Acta Periodica Duellatorum,
   HROARR, DiVA, Google Books, Runeberg, Alvin, SSNE, Svenskt biografiskt lexikon) efter
   det du hittat, så att rapporten kan säga vad som redan är känt och vad som är nytt.
5. **Hitta nya källor.** Notera arkiv, samlingar, databaser och tryckta utgåvor som
   borde genomsökas. Lägg till dem i `kallor` (grupp, namn, url, automatisk ja/delvis/nej,
   `tillagd`: dagens datum ÅÅÅÅ-MM-DD, beskrivning med "hittad av <bevakning>"). Källkartan visar
   dem överst med märket Nytt tills Anders har läst dem. Lägg dem också i `config/kallkarta.yaml`. Om en källa går
   att söka via ett API: skriv en ny modul i `fr/kallor/` och registrera den.
6. **Utöka ordlistan.** Nya stavningar och termer som gav träffar läggs i
   `config/ordlista.yaml`.
7. **Uppdatera `arbete`** på bevakningen (update med if_version):
   - `lagesbild`: 2 till 4 meningar om vad som är känt nu och vad som fattas
   - `sokord`: alla sökord som använts hittills (lägg till nya)
   - `termer_nya`: [{term, varfor}] för nya tidstypiska termer
   - `kallor`: källor som genomsökts, `kallor_nya`: [{namn, url, varfor, datum}]
   - `litteratur`: [{titel, kommentar}] som gåtts igenom
   - `spar`: [{text, status: "öppet"|"följt"}]; markera följda spår och lägg till nya
   - `logg`: lägg till {datum, gjort} med en mening om körningen

### Citerad litteratur: hämta den, fråga inte Anders

När en rapport, en artikel eller en källa hänvisar till ett tryckt verk (bok, kapitel,
tidskriftsartikel, utgåva) ska du själv försöka få tag på texten innan den hamnar på
Anders lista. Anders ska aldrig behöva leta upp något som ligger fritt på nätet.

1. Sök efter fri fulltext, i den här ordningen: LUP (lup.lub.lu.se), DiVA, Libris
   (e-resurs/länk i posten), Runeberg, Litteraturbanken, KB:s tidningar och
   tidskrifter, Alvin, Doria, MDZ/digitale-sammlungen, HathiTrust, Google Books,
   archive.org, tidskriftens egen webbplats (t.ex. Acta Periodica Duellatorum),
   författarens eller föreningens webbplats. Prova WebFetch om curl spärras, och den
   inbyggda webbläsaren på Anders dator för Anubis/Cloudflare-spärrade sidor.
2. Hittar du texten: läs de sidor som berörs, citera dem i rapporten med sida och
   länk, och lägg länken i artikelns `tryckta` med `digital: true`.
3. Följ hänvisningarna bakåt. Bygger verket på arkivhandlingar eller äldre tryck
   (konsistorieprotokoll, riksregistraturet, lagutgåvor, Olaus Magnus), hämta och läs
   dem i stället, och bygg på primärkällan. Det moderna verket blir då bara en
   hänvisning till vad som redan är känt.
4. Först när allt detta har misslyckats får verket stå med `digital: false`, och då
   med `sokt`: var du har letat (t.ex. "LUP, DiVA, Libris, Google Books: ingen fri
   text") och vad Anders behöver kontrollera.

## Källor i verktyget

Automatiska källor (`-k`):

| Källa | Vad | Tips |
|---|---|---|
| `riksarkivet` | Riksarkivets AI-tolkade handskrifter | Jokertecken; ger bildutsnitt. Nästan inget före 1600. |
| `riksarkivet-forteckning` | Arkivförteckningar (NAD) | Hittar volymer, inte text. |
| `riksdag` | Ståndsriksdagens protokoll 1627–1865 | Snabb. Stavningar: fechtm\*, fächtm\*, fäktm\*, fechtschol\*, fäktskol\*. Registren ger namn och sidor. |
| `korp` | Fornsvenska, 1700-talsbrev, dagböcker, Kubhist-tidningar till 1770 | Långsam med alla korpusar. |
| `kb-tidningar` | KB:s tidningar och småtryck från 1645 (data.kb.se) | Jokertecken; årtal skickas till API:t. Bild på hela sidan i `bild_url`. |
| `kubhist` | Svenska tidningar 1645 till 1829 (Språkbanken Kubhist 2), med de 1700-talsnummer som `kb-tidningar` saknar | Tål OCR-fel (ä, ck). `fäktm*` ger mest; välj bort "aktmästare" (vaktmästare). `kubhist.sidbild()` ger IIIF-adressen till sidan: läs alltid på bild, OCR:en är dålig. |
| `mdz` | Bayerische Staatsbibliothek, OCR-fulltext | Flera ord = något av dem; `+ord +ord` för och, "fras". Ger bildutsnitt. |
| `europeana` | Europeiska museer och bibliotek | Mest bilder; årtalsfiltret utesluter poster utan år. |
| `nb-no` | Norges nasjonalbibliotek, fulltext i böcker och tidningar | Danska och norska stavningar, även böjda former (fegtemesteren). Inga jokertecken. Hitta stället med `nbno.sidtext(id, sida)` och läs citatet på bild: `https://www.nb.no/services/image/resolver/<sid-URN>/pct:x,y,w,h/1000,/0/default.jpg`, med procent räknade ur ALTO-sidans WIDTH och HEIGHT. |
| `google-books` | Fulltext i alla skannade böcker, även de som bara visas som utdrag | Nyckeln är inlagd i miljön (25 dec 2026). Söks före 1931 tas bara böcker med fri fulltext, och före 1801 läggs ord i tidens stavning till av sig själva (vnd, seyn). Utdraget är OCR: läs sidan på bild innan något kallas belagt, för de flesta gamla tyska tryck finns samma bok i MDZ. Inga jokertecken: skriv hela stavningar och fraser. Årtalet är den skannade bokens. |
| `archive-org` | Internet Archives katalog | Titel, ämne, beskrivning. Fulltext i en bok: WebFetch på `archive.org/stream/<id>/<id>_djvu.txt`. |
| `archive-org-text` | Fulltext i alla böcker på archive.org | Inofficiell tjänst; svarade med fel 2026-12-24 och är därför inte prövad med riktiga svar. |
| `libris`, `ksamsok` | Bibliotek, museer | Libris är lågprio (modern litteratur). |

Källor med bot-spärr som bara nås via webbläsaren på Anders dator (Claude-appens
inbyggda webbläsare, när datorn är ansluten till tråden): **Alvin** (öppna en ny flik
för varje sökning, annars staplas sökorden; `resultList.jsf?query=<ord>&searchType=EXTENDED`),
**DiVA** (Uppsalas konsistorieprotokoll 1624–, Sallanders utgåva, fri PDF), **Tartu ADA**
(dspace.ut.ee) och **Deutsche Digitale Bibliothek / Archivportal-D**. **Doria** (Åbos
konsistorieprotokoll) kräver en Cloudflare-kontroll som Anders själv klickar i; Claude
gör det aldrig. Doria OAI-PMH (`www.doria.fi/oai/request`) ger metadata och
bitstream-adresser från molnet. Finska **Digi** släpper inte in molnet; Åbotidningarna
finns i `kb-tidningar`. Schemalagda körningar utan ansluten dator hoppar över dessa och
nämner dem som öppna spår.

## A. Sökkön (varje timme 08–22)

1. Exportera `sokningar` och `bevakningar`. Om ingen sökning har `status: "väntar"` och
   ingen bevakning har `kor_nu: "väntar"`, gör ett självgående varv (avsnitt *A2*). En tom
   kö betyder alltså att Claude själv väljer vad som ska sökas, aldrig att inget görs.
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

### A2. Självgående varv (när kön är tom)

Anders 2026-12-24: verktyget ska söka djupare och bredare och hela tiden fortsätta leta, i
befintliga och nya källor. Varje varv är en avgränsad undersökning som blir klar i samma
körning. Kör ett varv varannan timme (udda klockslag, svensk tid: 9, 11 ... 21), så att
användningsgränsen räcker till Anders egna beställningar. Jämna timmar med tom kö avslutas.

1. **Krocka inte.** Finns en sökning med `auto: true` och `status: "pågår"` som är yngre än
   två timmar (`startad`) kör en annan körning redan: avsluta. Är den äldre har den avbrutits:
   ta över den med samma uppdrag.
2. **Välj varv.** `python -m fr.plan nasta --bevakningar /tmp/dbx/bevakningar`. Skriptet
   växlar mellan fyra slags varv och håller reda på vad som är gjort i `data/tackning.json`:
   - **spår**: ett öppet spår ur en bevakning. Lös det: läs akten, boken eller brevet och
     följ det tills det är besvarat eller bevisligen inte går att nå. Sätt spåret till
     `följt` med svaret, eller låt det stå `öppet` och skriv till vad som hindrade.
   - **svep**: en källa och ett tema ur `config/svep.yaml`, på flera språk och period för
     period (`python -m fr.plan svep <källa> <tema> -o /tmp/svep.json`). Läs listan "Slog i
     taget": där finns mer att hämta, så sök vidare med högre `--max` eller en snävare fras.
   - **kedja**: ta en person, plats eller institution ur de 20 senaste fynden som inte har
     följts upp. Sök namnet med alla stavningar i alla källor, och sedan arbetsgivare, elever
     och kollegor som dyker upp. Nyckel i loggen: namnet.
   - **ny källa**: ta reda på ett arkiv, en databas eller en digital samling som vi inte
     söker i (se `kallkarta.yaml` och `kallor` först). Prova den på riktigt med tre sökord. Lägg
     till den i `kallor` med `tillagd`, och skriv en modul i `fr/kallor/` och en rad i
     `config/svep.yaml` om den går att söka automatiskt. Nås den inte: skriv vilket värdnamn
     som är spärrat. Nyckel i loggen: källans namn.
3. **Visa vad som pågår.** Skapa `sokningar/auto-<ÅÅÅÅMMDD>-<TT>`: `namn` (vad som söks, i
   klartext), `uppdrag`, `auto: true`, `status: "pågår"`, `startad`, `skapad`, `kallor`, `sokord`,
   `begrepp: []`, `fran`, `till`.
4. **Sålla hårt, läs djupt.** Ett svep ger ofta hundratals träffar. Gå igenom utdragen,
   släng ordböcker, bildliga uttryck ("förfäktare", teologiska Federfechter) och antika gladiatorer,
   och välj de tre till sex bästa. Läs dem på bild med sidan före och efter. Följ sedan
   minst en av dem vidare i en annan källa.
5. **Känt eller nytt?** Kontrollera varje kandidat mot `traffar` och `rapporter` i databasen,
   Wiktenauer, Fencing Guild Sources och webben. Säg i `hema` vad som kontrollerats. `traffar`
   har fler än 1 000 poster: bläddra med `cursor`.
6. **Rapportera.** Publicera de valda träffarna (inte hela svepet) och en rapport med
   `kalla` = sökningens id och `bevakningar` = de bevakningar fynden hör till, enligt
   *Rapporter*. Gav varvet inget med vikt 2 eller mer: skriv ingen rapport.
7. **Lär av varvet.** Nya stavningar och fraser som gav träff läggs i `config/svep.yaml`, ord
   som bara gav brus tas bort med en kommentar. Nya spår läggs i bevakningens `arbete.spar`.
8. **Avsluta.** Sätt sökningen till `klar` med `antal` och `rapport`, eller, utan
   rapport, `anteckning` med en mening om vad som söktes. Logga varvet:
   `python -m fr.plan klar <typ> "<nyckel>" --traffar N --nya N --anteckning "..." [--fil /tmp/svep.json]`
   och committa `data/tackning.json`, `data/sedda.json`, `rapporter/` och `config/`. Hela svepfilen
   committas inte.

Svarar en källa med fel: skriv det i anteckningen och välj en annan ruta med
`python -m fr.plan nasta ... --hoppa <källa>`. Logga inte rutan som klar.

### Bildbeställningar

Sökningar med `typ: "bilder"` kommer från artikelverktyget (knappen Beställ under
*Bilder ur källorna*, eller när Anders ber Claude i artikelchatten om bilder). De ska inte
ge en rapport, utan bilder i artikelns fält `bilder`. Ta dem i samma körning som sökkön.

1. Sätt `status: "pågår"`. Läs artikeln (`artiklar/<artikel>`): `beskrivning` säger vad som
   ska hämtas, texten och källförteckningen säger var. Hoppa över bildid som redan finns i
   `bilder`.
2. Skriv en beställningsfil (JSON-lista) med en post per sida: `bildid` (Riksarkivet och
   Stockholms stadsarkiv) eller `iiif` (bas-URL för annan IIIF-tjänst), `region` (x,y,b,h
   kring det citerade stället; finns ofta i träffens `bild_url`), annars `sok` (ett sökmönster
   som hittar stället i Riksarkivets AI-text), samt `referens`, `datum`, `avsnitt` (artikelns
   mellanrubrik) och `bildtext` på artikelns språk. Se `artiklar/bildbestallning_*.json`.
3. `python -m fr.bilder <fil> --ut ~/bilder-<id>` hämtar hela uppslaget (2000 px) och
   utsnittet (1600 px) och skriver `manifest.json` med länkar och rättigheter.
   Filerna måste ligga under hemkatalogen, inte /tmp, för att kunna laddas upp.
4. Ladda upp filerna som assets på sajten (upload_asset, högst 10 per anrop). Para ihop
   svaren med filerna via sha256.
5. Lägg till posterna i artikelns `bilder` (update med if_version, behåll de befintliga):
   `{bildid, utsnitt: "/_blob/…", helsida: "/_blob/…", bildtext, referens, datum, avsnitt,
   lank, iiif, region, rattigheter, kalla, hamtad}`. Spara också listan i
   `artiklar/bilder_<artikel>.json` i repot.
6. Sätt `status: "klar"`, `klar`, `antal` (antal nya bilder). Vid fel `status: "fel"` och `fel`.

Källor som är spärrade från molnet (Alvin, Tartu, Doria): öppna sidan i den
inbyggda webbläsaren på Anders dator om den är ansluten. Alvin och Doria har IIIF; hittar du
IIIF-adressen i sidan, försök med `iiif` från molnet först. Går bilden inte att hämta, lägg
en post utan `utsnitt`/`helsida` men med `lank` och `bildtext`, och skriv i `fel` vad som
saknas så att Anders kan spara bilden själv. Kontrollera rättigheterna: Riksarkivets bilder
är märkta Public Domain Mark (fältet `rights` i info.json), andra arkiv kan ha villkor.

Bilder till fynd: fyndsidorna visar redan Riksarkivets utsnitt direkt (träffens `bild_url`).
Behövs en uppladdad kopia, lägg den i fyndets eller rapportgruppens fält `bild`.
### Läsa och söka inne i en bok hos MDZ

Google Books ger bara ett utdrag, och sidan går inte att läsa därifrån. Samma bok finns ofta hos MDZ:
sök titeln eller två ovanliga ord med `mdz`. Provat 25 december 2026, utan nyckel:

- Sök i en bok: `https://api.digitale-sammlungen.de/iiif/services/search/v1/<bsb-id>?q=fechtm*`.
  Ger bildnummer och text runt varje träff. Jokertecken fungerar.
- Text på en sida: `https://api.digitale-sammlungen.de/ocr/<bsb-id>/<bildnr>`.
- Bild: `https://api.digitale-sammlungen.de/iiif/image/v2/<bsb-id>_<bildnr med fem siffror>/full/1100,/0/default.jpg`.

Hos Google Books visar en ny sökning på en fras ur utdraget texten före eller efter.

### Uppsala universitets konsistorieprotokoll (DiVA)

Sedan 25 december 2026 går PDF:erna att ladda ner från molnet på `www.diva-portal.org`
(`uu.diva-portal.org` är fortfarande spärrat):

    curl -sL -o band.pdf "https://www.diva-portal.org/smash/get/diva2:<id>/FULLTEXT01.pdf"
    pdftotext -layout band.pdf band.txt      # sök; sidbrytning = \f
    pdftoppm -r 100 -f <pdfsida> -l <pdfsida> -jpeg band.pdf sida    # läs på bild

Band och diva2-id: I (1624–36) 1077219, II (1637–40) 1077220, III (1641–49) 1077224,
IV (1650–55) 1077226, V (1656–60) 1077227, VI (1661–63) 1077228, VII (1664–66) 1077229,
VIII (1667–70) 1077230, IX (1671–72) 1077231, X (1673) 1077233, XI (1674–75) 1077234,
XII (1675–77) 1077236, XIII (1678–79) 1077237, XIV (1680–81) 1077238, XV (1681–82) 1077239,
XVI (1683–84) 1077240, XVII (1684–85) 1077241, XVIII (1686–87) 1077242, XIX (1688–90) 1077243,
XX (1691–94) 1077244, XXI (1695–96) 1077245, XXII (1697–99) 1077246.
Sök på stammarna fächt, fecht, fäckt och fåcht (så läser maskinen ofta ä). PDF-sidan ligger
noll till tre sidor efter den tryckta. Lägg inte PDF:erna i repot.

### Fria böcker hos Kungliga biblioteket (weburn.kb.se)

Provat 26 december 2026: äldre svenska tryck som KB har skannat går att ladda ner som PDF från
molnet, till exempel de Badas fäktbok `https://weburn.kb.se/eod/9700/NLS14A019700.pdf`. OCR-texten är
oanvändbar för frakturstil, så gör om sidorna till bilder med `pdftoppm` och läs dem. Länken till
boken står i Libris-posten (fältet `free` i `https://libris.kb.se/xsearch?query=<ord>&format=json`).

### Vem ägde boken: exemplaruppgifter i Libris och KB:s bilder

Provat 26 december 2026. Biblioteken beskriver ofta sina egna exemplar av gamla böcker: ägarens namn,
band och gåvoanteckningar. Sidan libris.kb.se är spärrad för webbläsaren härifrån, men öppna data fungerar:

    python -c "from fr.kallor.libris import exemplar; print(exemplar('r82rbxv30x7rzrq'))"   # Meyer 1570

Post-id:t fås med `https://libris.kb.se/find.jsonld?q=<ord>&@type=Instance`. Ägarnotisen ligger i `custodialHistory`.
Böcker i KB Digitalt läses på bild via `https://data.kb.se/iiif/3/<dark-id>%2FJP2000%2F<nummer>_0001.jp2/full/1200,/0/default.jpg`.
Nummret står i sidans bildadress: hämta `https://digitalt.kb.se/<dark-id>` med WebFetch (curl är spärrat).
Skriv inte `^` i storleken okodat: då svarar servern med KB:s logotyp i stället för sidan. Titta alltid på pärmarnas insidor och de tomma bladen
först och sist, även upp och ned.

### Kontroller (`typ: "kontroll"`)

Artikelchatten köar en kontroll i stället för att be Anders läsa något. Anders ska aldrig
få en lista med länkar att kontrollera. Allt som kan läsas digitalt läser körningen själv.

1. Kör inte `fr.motor` för kontroller (de har ofta inga sökord). Läs uppdraget: det säger
   vilka bildid, sidor eller URL:er som ska läsas och vad som ska avgöras.
2. Läs källan själv:
   - Riksarkivet och Stockholms stadsarkiv: hämta bilden via IIIF
     (`https://lbiiif.riksarkivet.se/v3/arkis!<bildid>/<x,y,w,h>/<bredd>,/0/default.jpg`,
     bredden får inte vara större än regionen) och läs handstilen i utsnitt. Ta hela
     uppslaget först i liten storlek för att hitta stället.
   - Tryck: LUP och fria PDF:er via WebFetch; archive.org, Google Books, Alvin och DiVA
     via den inbyggda webbläsaren på Anders dator (Google Books: `books?id=<id>&pg=PA<sida>`,
     zooma in med knappen och läs bilden).
3. Ändra artikelns `text` direkt med `db_str_replace` (läs version först): ta bort
   `[verifiera]` där källan stämmer, rätta citat, översättning och noter där den inte gör
   det. Skriv en kort punkt i arbetsnoterna (vad som lästes, på vilken bild, resultat).
4. Rapport som vanligt, med `kalla` = sökningens id. Sätt sökningen till `klar`.
5. Bara om källan bevisligen inte går att nå (original i arkiv, inget digitalt efter sökning
   i Alvin, LUP, DiVA, Riksarkivet, Google Books och archive.org): skriv i rapportens
   sammanfattning en enda punkt till Anders med vad han ska göra, vad han ska titta efter
   och var det har sökts.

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
okontrollerat utkast. Den schemalagda kompletteringen ska exportera `rapporter`,
`fynd`, `fyndinfo` och `traffar` och komplettera upp
till 10 fynd, nyaste och viktigaste först: de som saknar `fyndinfo` eller vars
`kontroll` säger att texten är skriven av Claude på sidan. Läs källan (bilden för
Riksarkivet), skriv fälten ovan med `merge` och sätt `kontroll` efter vad som faktiskt
lästs. Den ska inte skriva något annat i databasen.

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
