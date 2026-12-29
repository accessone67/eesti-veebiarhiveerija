# Õiguslik analüüs

## Eesti veebiarhiveerija vastavus Avaliku teabe seadusele (AvTS)

| | |
|---|---|
| **Dokumendi liik** | Õiguslik analüüs (vastavushinnang) |
| **Reguleerimisese** | käesoleva repositooriumi (`accessone67/eesti-veebiarhiveerija`) skriptid ja nende loodavad/talletatavad/viidatavad andmed |
| **Õiguslik alus** | Avaliku teabe seadus (AvTS), RT I 2000, 92, 597 – kehtiv redaktsioon alates 01.12.2026 (kontrollitud Riigi Teataja ametliku tervikteksti vastu); täiendavalt viidatud Isikuandmete kaitse seadus (IKS) ja autoriõiguse seadus (AutÕS) |
| **Koostamise kuupäev** | 09.12.2026 (viimati üle vaadatud ja täiendatud 29.12.2026 – kogu projekti vastavusaudit: lisatud uued komponendid (avalik andme-API, veebivaade, nädala-/kuu-/aastakokkuvõtted, ajajoone ja struktuuri tagantjärele täitmine, DNS- ja snapshotikontroll, järelevalve, PR-i URL-i kontroll, archive.today peegeldus) ning täiendatud k-anonüümsuse reeglit: künnisealused arvud maskeeritakse nüüd ka baasfailis ja „kahtlaste tuvastuste" tabelis, registrist eemaldati tagasiulatuvalt künnisevastased kirjed; vt ptk 3.5–3.9, 5.2, 5.8, 8.10–8.13 ja 11) |
| **Autor / haldaja** | Tambet Paide ([@accessone67](https://github.com/accessone67)), projekti autor ja haldaja |
| **Staatus** | Informatiivne vastavushinnang; ei asenda üksikjuhtumi õigusnõustamist |

> **Oluline eesmärk:** käesolev dokument kirjeldab **täpselt seda, mida skriptid
> faktiliselt teevad**, ning põhjendab, miks see tegevus on Avaliku teabe seaduse
> (AvTS) kohaselt lubatav. Dokument ei kirjelda kavandatavaid ega tulevasi
> funktsioone – iga väide on tõendatav lähtekoodi ja repositooriumi avalike
> andmefailide põhjal.

---

## 1. Kokkuvõte

1. Projekt arhiveerib **üksnes avalikult, ilma sisselogimiseta kättesaadavaid
   veebilehti** – avaliku sektori kontakt- ja infolehti (sealhulgas jõustruktuuride
   nagu Politsei- ja Piirivalveamet ja Kaitsepolitseiamet avalikke kontaktlehti)
   ning meediaväljaandeid – saates need Internet Archive'i Wayback Machine'i
   (*Save Page Now*) arhiivi.
2. Projekti **enda repositoorium ei salvesta ühtegi lehe sisu** (ei teksti ega
   pilte) ega **ühtegi isikunime, ametikohta ega kontaktandmeid**. Sinna
   salvestatakse üksnes aadressid (URL-id), asutuste nimetused, ajatemplid,
   statistika, viited Waybacki koopiatele ning isikkooseisu **sõrmejäljed**
   (SHA-256 räsid) ja **arvud**.
3. Avaliku sektori lehed on **avalik teave** AvTS § 3 tähenduses, mille
   teabevaldaja on kohustatud ise avalikustama (AvTS § 28, § 29, § 31). Sellise
   juba avalikustatud teabe salvestamine ja edasine kasutamine on AvTS § 3¹
   kohaselt lubatud **teabe taaskasutamine** (avaandmete kasutamine).
4. Isikkooseisu jälgimisel järgib projekt **isikuandmete minimaalsuse**
   põhimõtet: loetavast isikkooseisust arvutatakse üksnes räsid ja isikute arv,
   mida võrreldakse; nimesid ega ametikohti ei salvestata. See vastab AvTS § 3¹
   lõigete 7–8 ning § 35 lg 1 p 12 põhimõttele anda isikuandmeid sisaldav teave
   kasutamiseks **viisil, mis ei kahjusta eraelu puutumatust**. Sama põhimõte
   kehtib ka **lehe struktuurse vahe** kohta (vt ptk 5.7 ja ptk 8 p 11): kirje
   juures näidatakse üksnes loendureid (ridu, e-posti aadresse, telefoninumbreid,
   linke, pilte), mitte lehe teksti ega isikuandmeid.
5. Projekt **ei ole andmekogu** AvTS § 43¹ tähenduses ja selle autor **ei ole
   teabevaldaja** AvTS § 5 tähenduses, sest projekt ei täida seaduse, haldusakti
   ega lepingu alusel avalikke ülesandeid. Seetõttu ei laiene projektile
   riigiasutuste dokumendiregistri ega teabenõuete menetlemise kohustused.
6. **Ühtegi AvTS rikkumist ei tuvastatud.** Peamine tähelepanu nõudev valdkond on
   meediaväljaannete puhul **autoriõigus** (mille kaitset nõuab AvTS § 3¹ lg 3 ja
   § 4 lg 3 ise), kuid projekt ei reprodutseeri kaitstud tekste – ta talletab vaid
   aadresse, nimetusi ja viiteid – ning täiskoopiad hoitakse Internet Archive'is,
   kus kehtivad selle enda arhiivieeskirjad. Soovitused selle riski haldamiseks on
   peatükis 8.
7. **Kogu projekti vastavusaudit (29.12.2026).** Üle vaadati ka kõik hilisemad
   komponendid, mis esialgses analüüsis puudusid: avalik andme-API, veebivaade,
   nädala-/kuu-/aastakokkuvõtted, ajajoone ja struktuuri tagantjärele täitmine,
   DNS-/snapshotikontroll, järelevalve, PR-i URL-i kontroll ja archive.today
   peegeldus (ptk 3.5–3.9, 5.8–5.9). Audit tuvastas **kolm kõrvalekaldet
   projektile endale seatud k-anonüümsuse reeglist** (künnisealused arvud
   võrdlusbaasis, 6 ajaloolist kirjet registris, künnisealused arvud
   „kahtlaste tuvastuste" tabelis); need kõrvaldati 29.12.2026 (ptk 5.2,
   8 p 12–13) ja kinnitati automaatse vastavustestiga.

---

## 2. Dokumendi ulatus ja meetod

Käesolev analüüs:

- tugineb **üksnes** lähtekoodile ja repositooriumi andmefailidele:
  - `archive.sh` (arhiveerimisskript),
  - `dedupe.sh` (duplikaatide kontroll),
  - `detect_isikkooseis.py` (isikkooseisu muutuste tuvastamine),
  - `roster_extract.py` (isikkooseisu ekstraktor),
  - `backfill_timeline.py`, `backfill_structure.py` (ajajoone ja struktuuri
    tagantjärele täitmine),
  - `verify_snapshots.py` (Waybacki koopiate olemasolu kontroll),
  - `dns_check.py` (domeenide DNS-kontroll),
  - `watchlist_log.py` (nimekirja muudatuste logi),
  - `build_api.py` (avalik andme-API ekspordid),
  - `weekly_digest.py` (nädala-/kuu-/aastakokkuvõtted, `digests/`),
  - `watchdog.py` (ajakava järelevalve),
  - `pr_url_check.py` (PR-is lisatud URL-ide kontroll),
  - `mirror_archive_today.sh` (valikuline archive.today peegeldus),
  - `check_md.py`, `coverage_report.py` (sisemised kvaliteedikontrollid),
  - `.github/workflows/*.yml` (käivitus- ja õigusloogika),
  - `master.txt`, `community.txt` (jälgitavad aadressid),
  - `state/`, `exports/`, `digests/`, `STATUS.md`,
    `ISIKKOOSEIS-MUUDATUSED.md` (loodavad ja talletatavad andmed),
  - `site/` (veebivaade, avaldatakse GitHub Pages'is);
- tugineb Avaliku teabe seaduse kehtivale redaktsioonile. Paragrahvide
  numeratsioon ja kõik tsiteeritud lõiked on **kontrollitud Riigi Teataja
  ametliku tervikteksti vastu** (kehtiv redaktsioon alates 01.12.2026,
  akt 130062026010) 09.12.2026 seisuga. Seaduse muutumisel tuleb hinnang uuesti
  üle vaadata.

---

## 3. Faktiline kirjeldus: mida skriptid teevad

### 3.1 `archive.sh` – arhiveerimisskript

1. Loeb aadressid nimekirjadest `master.txt` ja `community.txt` (valideerib ja
   eemaldab duplikaadid mälus; toetab vormi `URL # Nimetus`).
2. Saadab iga aadressi Internet Archive'i **Save Page Now** teenusele
   (`https://web.archive.org/save`) kas autenditud päringuna või anonüümselt
   (`https://web.archive.org/save/<url>`).
3. Kontrollib olekupäringutega (`/save/status/<job_id>`), et hetketõmmis on
   tõepoolest valmis.
4. Peab arvet iga aadressi õnnestumiste/ebaõnnestumiste üle
   (`state/archive-state.tsv`), viimase eduka koopia üle (`state/archive-last.tsv`)
   ning jooksu ajaloo ja statistika üle (`state/archive-history.tsv`,
   `state/archive-monthly.tsv`, `state/archive-totals.json`,
   `state/archive-url-stats.tsv`).
5. Kui aadress ebaõnnestub 6 korda järjest (vaikimisi), kommenteeritakse see
   nimekirjas automaatselt välja; surnud linke proovitakse pärast 7 päeva
   juhusliku tõenäosusega uuesti.
6. Kirjutab pärast iga jooksu avaliku seisulehe `STATUS.md` ning masinloetavad
   ekspordifailid `exports/snapshots.csv`, `exports/events.xml` (Atom-voog) ja
   `exports/status.json`.

**Mida `archive.sh` EI tee:**

- ei lae lehtede sisu (HTML-i ega faile) repositooriumisse – hetketõmmise loob ja
  talletab Internet Archive oma serverites, projekt lisab vaid viite;
- ei salvesta lehe sisu, küpsiseid, ega sisselogimise taga olevaid andmeid;
- ei külasta isikkooseisu võrdluse käigus originaalservereid (vt 3.3);
- austab sihtlehe piiranguid: `robots.txt` keelud, HTTP 403, HTTP 451
  (õiguslik piirang) ja HTTP 429 (päringulimiit) käsitletakse eraldi ning need
  ei vii põhjendamatult linkide kustutamiseni.

### 3.2 `dedupe.sh` – duplikaatide kontroll

Eemaldab nimekirjadest korduvad aadressid (esimene kirje jääb alles), säilitades
valikulise inimloetava nimetuse. Tehniline korrastusskript, mis ise andmeid ei
loo ega avalda.

### 3.3 `detect_isikkooseis.py` + `roster_extract.py` – isikkooseisu muutuste tuvastamine

1. Loeb sisendi `exports/snapshots.csv`-st (ainult kategooria
   „Eesti avalik veeb“).
2. Laeb iga lehe toore HTML-i **Wayback Machine'i hetktõmmiselt**
   (`web.archive.org/web/<ajatempel>id_/<url>`), mitte kunagi originaalserverist.
3. Ekstraheerib mälus lehe isikkooseisu (nimed + ametikohad) ja arvutab sellest
   **sõrmejälje**: `koosseisu_sha` (SHA-256 normaliseeritud nimedest),
   `ametite_sha` (SHA-256 nime+ametikoha paaridest) ja `isikute_arv`.
4. Salvestab gitti **ainult**: lõpliku aadressi, Waybaci ajatempli, kaks räsi,
   isikute arvu, tuvastusmeetodi ja viimase kontrolli aja
   (`state/roster-baseline.tsv`). Nimesid ega ametikohti ei salvestata.
5. Võrdleb sõrmejälge eelmise õnnestunud hetktõmmisega. Muutuse korral lisab
   kande kumulatiivsesse `ISIKKOOSEIS-MUUDATUSED.md`-sse ja
   `exports/roster-muudatused.json`-i ning genereerib RSS-voo
   `exports/roster-muudatused.xml`. Kanded sisaldavad üksnes asutuse nime,
   muutuse tüüpi, isikute arvu muutust, **agregaatarve muutuse suuna kohta**
   (lisandus / lahkus / ametikohamuutus) ning viiteid Waybacki koopiatele ja
   originaallehele. Nimesid ega ametikohti ei salvestata ka suunaarvude
   arvutamisel – need arvutatakse mälus kahe nimekirja vahena ja väljundisse
   kirjutatakse ainult arvud. **RSS- ja JSON-voo kirje põhilink viib Waybacki
   arhiveeritud koopiale** (mitte originaallehele), et feed-lugeja
   eelvaatepäring (nt og:image) ei läheks originaalserveri vastu; originaal-link
   on kirjelduses („Originaal: …") endiselt olemas.
6. Kvaliteediväravad: tühjad lehed, alla k-anonüümsuse läve (`K_ANONYMITY=5`)
   jäävad lahtrid (nii „enne" kui „pärast"), julgeoleku-/jõustruktuuride
   väikeüksused (alla `SECURITY_MIN_ROSTER=15`) ning üle 50% hüpped ei jõua
   avaldatavasse logisse (viimased loetakse lehe/parseri tõrkeks).

Näide: avaliku sektori kontaktlehed – sealhulgas Politsei- ja Piirivalveameti
struktuuriüksuste lehed (`politsei.ee/et/kontaktid/...`) – võivad sisaldada
ametnike nimesid (nt „juht“, „teenistujad“). Neid nimesid kasutatakse **üksnes
mälus** sõrmejälje arvutamiseks; gitti jõuab ainult räsi ja isikute arv (vt 3.4).

### 3.4 Andmed, mida projekt loob, talletab ja viitab

| Kiht | Sisu | Kus talletatakse | Sisaldab isikuandmeid? |
|---|---|---|---|
| Nimekirjad | URL-id + valikuline asutuse/väljaande nimi | `master.txt`, `community.txt` | Ei (asutuse nimi ei ole isikuandmed) |
| Oleku-/statistikafailid | URL-id, loendurid, ajatemplid | `state/` | Ei |
| Seisuleht | asutuste nimed, olekud, % | `STATUS.md` | Ei |
| Ekspordid | URL-id, asutuste nimed, ajatemplid, olekud | `exports/` | Ei |
| Isikkooseisu baas | URL, ajatempel, SHA-256 räsid, isikute arv (maskitud alla künnise), meetod | `state/roster-baseline.tsv` | Ei (pseudonüümsed räsid + künniseülene arv) |
| Isikkooseisu ajajoon | URL, ajatempel, isikute arv (ainult künniseülene) | `state/roster-timeline.tsv`, `exports/koosseis-ajajoon.json` | Ei |
| Isikkooseisu logi/RSS | asutuse nimi, arvud (sh lisandus/lahkus/ametikohamuutus), viited | `ISIKKOOSEIS-MUUDATUSED.md`, `exports/roster-muudatused.*` | Ei |
| **Lehtede täiskoopiad** | kogu lehe sisu (võib sisaldada avalikke nimesi/ametikohti) | **Internet Archive'i** (Wayback) serverid | **Jah, kolmanda osapoole valduses** – juba avalikustatud sisu koopia |

Eristus on õiguslikult määrav: projekt ise **ei reprodutseeri** lehtede sisu ega
isikuandmeid; ta talletab viiteid ja räsisid. Lehe täiskoopia asub sõltumatu
arhiiviasutuse (Internet Archive) valduses, mis tegutseb oma arhiivieeskirjade ja
oma õigusruumi alusel.

### 3.5 Avalik andme-API (`build_api.py`)

`build_api.py` ehitab `exports/`-ist kompactsed masinloetavad koondid (skeemid
`schemas/*.schema.json`):

| Fail | Sisu | Isikuandmeid? |
|---|---|---|
| `exports/index.json` | otsinguindeks: lühend, URL, hierarhia, olekukood, aeg, % | Ei |
| `exports/asutused.json` | asutuste koond: nimi, URL, valdkond, olek, muutuste arv ja saldo | Ei (ainult registris juba avaldatud muutuste agregaat) |
| `exports/link-rot.json` | peatatud (surnud) linkide loend | Ei |
| `exports/trend.json` | päevade kaupa loendurid (kokku, peatatud, valdkondade lõikes) | Ei |
| `exports/summary.json` | hetkeseisu kokkuvõte (jälgitavaid, olekud, muudatusi) | Ei |
| `exports/badge.json` | Shields.io märgi lähteandmed | Ei |
| `exports/changes-by-day.json` | muudatuste arv päevade kaupa | Ei |

API ei sisalda ühtegi nime, ametikohta, e-posti ega telefoninumbrit; kõik
väljad on tuletatud avalikest nimekirjadest ja avaldatud muutuste registrist
(sh k-anonüümsuse künniseid järgivast registrist).

### 3.6 Veebivaade (`site/`, GitHub Pages)

`site/index.html` on staatiline leht, mis laeb andmed repositooriumi
ekspordifailidest (`exports/*.json`, `snapshots.csv` ja `roster-muudatused.json`).
Kõrvuti-võrdluses kuvatakse **Wayback Machine'i koopiaid** `<iframe>`-is
(`web.archive.org/web/...`) – originaallehele ei tehta päringut; iframe'il on
`referrerpolicy="no-referrer"`. Veebivaade ei kuva isikute nimesid, ametikohti
ega kontaktandmeid – ainult asutuste nimesid, olekuid, arve ja viiteid
(struktuurne vahe = loendurid, vt ptk 5.7). Leht avaldatakse GitHub Pages'is
(`pages.yml`), st sama avalik teave, mis on juba repositooriumis.

### 3.7 Nädala-, kuu- ja aastakokkuvõtted (`weekly_digest.py`, `digests/`)

`weekly_digest.py` koostab viimase **7** (nädal), **30** (kuu) või **365** päeva
(aasta) kohta kokkuvõtte (`exports/weekly-digest.md`, `exports/monthly-digest.md`,
`exports/yearly-digest.md`; arhiiv `digests/<periood>.md`, `digests/index.json`)
ning postitab selle GitHub Issue'na (nädal, aasta) või GitHub Release'ina
(kuu). Perioodi liik valitakse päevade arvu järgi (`period_kind`): ≥ 28 päeva →
kuu, ≥ 300 päeva → aasta; aastakokkuvõtte arhiivifail nimetatakse akna alguse
aasta järgi (`digests/2026.md`).
Kokkuvõte sisaldab **ainult agregaatarve**: muudatuste arv, asutuste arv,
lisandunud/lahkunud isikute summa, jooksude statistika, suurimate muutuste tabel
(asutus, muutuse liik, isikute arv enne → pärast) ja viited. Väljundis ei ole
nimesid ega ametikohti. **Issue/Release kehas** teisendatakse suhtelised lingid
absoluutseteks (`absolutize_links`), sest GitHub Issue's ei lahendata suhtelisi
linke (repo-failis jäävad suhtelised lingid kehtima).

### 3.8 Abikontrollid ja hooldus

- **`verify_snapshots.py`** – pärib Waybacki CDX-ilt, kas varasem hetktõmmis on
  endiselt olemas (`state/snapshot-verify.tsv`: URL, ajatempel, kontrolli aeg,
  olek OK/DELETED/ERROR). Ei salvesta lehe sisu.
- **`dns_check.py`** – teeb iga jälgitava domeeni kohta **DNS-päringu**
  (`socket.getaddrinfo`), et tuvastada link rot (`exports/dns-status.json`:
  domeen, olek, viga). Ei laadi lehe sisu.
- **`backfill_timeline.py`** – lisab ajajoone varasemad punktid Waybacki CDX-i
  ja hetktõmmiste põhjal; arv lisatakse **ainult künnise ületamisel** (sama
  k-anonüümsus / `SECURITY_MIN_ROSTER`).
- **`backfill_structure.py`** – täidab vanemate kirjete **struktuurse vahe**
  (loendurid: read, e-postid, telefonid, lingid, pildid) Waybacki hetktõmmistest;
  sisu ega nimesid ei salvestata (vt ptk 5.7).
- **`watchlist_log.py`** – peab arvet nimekirja lisanduste/eemalduste üle
  (`state/watchlist-state.tsv`, `state/watchlist-log.tsv`: URL + aeg).
- **`watchdog.py`** – ajakava järelevalve (loeb GitHubi jooksude nimekirja,
  ei töötle isikuandmeid); käivitab vahelejäänud arhiveerimisjooksu.
- **`pr_url_check.py`** – vt ptk 3.9.
- **`check_md.py`, `coverage_report.py`** – sisemised kvaliteedi-/katvus-
  kontrollid (ei töötle isikuandmeid).
- **`mirror_archive_today.sh`** – vt ptk 3.9.

### 3.9 Ainus otsene päring originaalserverile: PR-i URL-i kontroll (`pr_url_check.py`)

Kogu põhipipeline (arhiveerimine ja isikkooseisu tuvastus) teeb päringuid
**ainult `web.archive.org`-i vastu**. Ainus erand on `pr-url-check.yml` töövoog:

- käivitub **ainult pull requesti puhul**, kui PR muudab `master.txt`-i või
  `community.txt`-i (st kui keegi pakub uut URL-i nimekirja);
- teeb iga **lisatud URL-i** kohta **ühe** HTTP-päringu (kontrollib, kas URL
  vastab, ja loeb ümbersuunamise sihi) ning küsib lisaks Internet Archive'i
  olemasolu-API-lt (`archive.org/wayback/available`), kas koopia on olemas;
- tulemus postitatakse PR-i kommentaarina (Markdown-tabel). Tulemust
  repositooriumi ei salvestata.

Õiguslikult on tegemist üksiku, inimese algatatud kontrollpäringuga, mis on
võrreldav tavalise brauseri lehe avamisega (ei salvesta ega töötle sisu; ei
mööda `robots.txt`-ist ega ligipääsupiirangutest, sest päring on üks ja
avaliku URL-i vastu). Sama kehtib valikulise `mirror_archive_today.sh` kohta:
see saadab URL-i **käsitsi käivitatuna** (või nädalase piiratud cron'iga)
kolmandale osapoolele (archive.today / archive.ph), ei ole põhipipeline'i osa
ega kirjuta repositooriumisse lehe sisu; kui teenus ei vasta või küsib
CAPTCHA-t, ei juhtu midagi.

Peegelduse tulemus salvestatakse **koondfaili `exports/archive-today.tsv`**
(URL, viimane katse ISO-ajaga, HTTP-kood ja olek `ok`/`captcha`/`viga`) – ainult
need neli välja, ilma lehe sisu, pealkirja ega isikuandmeteta. Fail on väike
(üks rida URL-i kohta, varasemad read säilivad) ja `STATUS.md` kuvab selle
põhjal lühikese märke (viimane katse, õnnestumiste arv).

---

## 4. Õiguslik raamistik (Avaliku teabe seadus)

### 4.1 Seaduse eesmärk ja avalik teave

> **AvTS § 1 lg 1.** „Käesoleva seaduse eesmärk on tagada üldiseks kasutamiseks
> mõeldud teabele avalikkuse ja igaühe juurdepääsu võimalus, lähtudes
> demokraatliku ja sotsiaalse õigusriigi ning avatud ühiskonna põhimõtetest, ning
> luua võimalused avalikkuse kontrolliks avalike ülesannete täitmise üle.“

> **AvTS § 3 lg 1.** „Avalik teave (edaspidi teave) on mis tahes viisil ja mis
> tahes teabekandjale jäädvustatud ja dokumenteeritud teave, mis on saadud või
> loodud seaduses või selle alusel antud õigusaktides sätestatud avalikke
> ülesandeid täites.“

Avaliku sektori asutuse kontakt- ja infoleht on loodud avalike ülesannete
täitmise käigus ning on seega **avalik teave**. Asutus on kohustatud selle ise
avalikustama, sealhulgas veebilehel (AvTS § 28 teabevaldaja avalikustamiskohustus,
§ 29 avalikustamise viisid, § 31 veebilehe pidamise kohustus).

### 4.2 Juurdepääs on vaba ja tasuta

> **AvTS § 4 lg 2.** „Teabele juurdepääs tuleb tagada igaühele võimalikult kiirel
> ja hõlpsal viisil.“

> **AvTS § 4 lg 4.** „Juurdepääs teabele võimaldatakse tasuta, välja arvatud
> juhul, kui teabe väljastamisega seotud otseste kulutuste eest maksmine on
> seadusega ette nähtud.“

> **AvTS § 8 lg 2.** „Teabe avalikustamine on teabevaldaja poolt seadusega
> sätestatud korras teabele juurdepääsu võimaldamine, ilma et selleks peaks
> teabenõuet esitama.“

> **AvTS § 8 lg 3.** „Avaandmetele juurdepääs hõlmab ka õigust seda teavet
> taaskasutada. …“

Veebilehel avalikustatud teabele on seega juurdepääs tagatud ilma teabenõueta ja
igaühel on õigus seda taaskasutada.

### 4.3 Teabe taaskasutamine (avaandmed)

> **AvTS § 3¹ lg 1.** „Teabe taaskasutamine on füüsilise või juriidilise isiku
> poolt sellise avaliku teabe kasutamine, mille üldist kasutamist ei ole seadusega
> või seadusega kehtestatud korras piiratud (edaspidi avaandmed), ärilisel või
> mitteärilisel eesmärgil, mis ei lange kokku algse eesmärgiga, mille jaoks see
> teave avalikke ülesandeid täites saadi või loodi. …“

Projekti tegevus – juba avalikustatud avaliku teabe süstemaatiline salvestamine ja
sellele viitamine avaliku kontrolli eesmärgil – on AvTS § 3¹ lg 1 mõttes teabe
taaskasutamine **mitteärilisel eesmärgil**, mis on seadusega otseselt ette nähtud
õigus.

> **AvTS § 3¹ lg 9.** „Avaandmed antakse taaskasutamisse üldjuhul tingimusteta.
> …“

Projekt ei sea avaandmete kasutamisele ühtegi piiravat tingimust ega sõlmi
ainuõiguslikke kokkuleppeid (vastupidi: kogu väljund on avalik, masinloetav ja
avatud).

### 4.4 Piiratud juurdepääsuga teave ja isikuandmed

AvTS kohustab kaitsma piiratud juurdepääsuga teavet (AvTS § 34, § 35) ning isiku
eraelu puutumatust ja autoriõigusi teabe kasutamisel:

> **AvTS § 4 lg 3.** „Teabele juurdepääsu võimaldamisel peab olema tagatud isiku
> eraelu puutumatus ja autoriõiguste kaitse.“

> **AvTS § 3¹ lg 5.** „Teave, millele on seadusega kehtestatud juurdepääsupiirang
> … ei ole üldiseks kasutamiseks.“

> **AvTS § 3¹ lg 7.** „Kui seaduse alusel avalikustatav teave sisaldab
> isikuandmeid, võib sellise teabe üldist kasutamist piirata, kui selle üldiseks
> kasutamiseks andmine kahjustab oluliselt isiku eraelu puutumatust.“

> **AvTS § 3¹ lg 8.** „Kui seaduse alusel avalikustatava ja isikuandmeid sisaldava
> teabe üldiseks kasutamiseks andmine kahjustab isiku eraelu puutumatust, antakse
> see üldiseks kasutamiseks viisil, mis ei kahjusta oluliselt isiku eraelu
> puutumatust.“

Lisaks on isikuandmete kaitse juurdepääsupiirangu alus sätestatud AvTS § 35
lg 1 p 12 (isikuandmeid sisaldav teave, mille avalikuks tulek kahjustaks oluliselt
andmesubjekti eraelu puutumatust) ning isikuandmeid sisaldavale teabele juurdepääsu
reguleerib AvTS § 39 (juurdepääs isikuandmeid sisaldavale teabele, isikuandmete
kaitse üldmääruse alusel).

Projekt täidab neid nõudeid järgmiselt:

- arhiveerib **ainult piiranguta, avalikult kättesaadavaid** lehti;
- **ei** pääse ligi ega kopeeri sisselogimise taga, asutusesiseseks tunnistatud
  ega muul viisil piiratud teabele;
- isikkooseisu (isikuandmete) puhul **ei anna** loetavat nimekirja üldiseks
  kasutamiseks, vaid üksnes pseudonüümsed räsid ja arvud – see on AvTS § 3¹ lg 8
  mõttes viis, mis **ei kahjusta eraelu puutumatust**.

### 4.5 Andmekogud: miks projekt ei ole andmekogu

> **AvTS § 43¹ lg 1.** „Andmekogu on riigi, kohaliku omavalitsuse või muu
> avalik-õigusliku isiku või avalikke ülesandeid täitva eraõigusliku isiku
> infosüsteemis töödeldavate korrastatud andmete kogum, mis asutatakse ja mida
> kasutatakse seaduses, selle alusel antud õigusaktis või rahvusvahelises lepingus
> sätestatud ülesannete täitmiseks.“

Käesolev projekt:

- ei ole asutatud seaduse ega selle alusel antud õigusaktiga;
- ei ole riigi, kohaliku omavalitsuse ega avalik-õigusliku isiku infosüsteem;
- selle autor (füüsiline isik) ei täida seaduse, haldusakti ega lepingu alusel
  avalikke ülesandeid.

Seetõttu **ei ole projekt AvTS 5¹ peatüki tähenduses andmekogu** ega kuulu
andmekogude asutamise, põhimääruse ega registreerimise korra alla. Tegemist on
eraõigusliku isiku andmetöötlusega, mida isikuandmete osas reguleerib Isikuandmete
kaitse seadus (IKS) ja EL isikuandmete kaitse üldmäärus (EL 2016/679).

### 4.6 Teabevaldaja: miks autorile ei laiene AvTS-i asutustekohustused

> **AvTS § 5 lg 1–2.** Teabevaldajaks on riigi- ja kohaliku omavalitsuse asutus,
> avalik-õiguslik juriidiline isik, samuti eraõiguslik juriidiline või füüsiline
> isik **üksnes siis**, kui ta täidab seaduse, haldusakti või lepingu alusel
> avalikke ülesandeid (sh avalikke teenuseid) – teabe osas, mis puudutab nende
> ülesannete täitmist.

Projekti autor on füüsiline isik, kes tegutseb kodanikualgatuse korras ega täida
avalikke ülesandeid. Seega ei ole autor AvTS § 5 mõttes **teabevaldaja** ning
talle ei laiene dokumendiregistri pidamise (AvTS § 11–12), teabenõuete menetlemise
(AvTS 3. peatükk) ega muud asutusele pandud kohustused.

---

## 5. Õiguslik hinnang projekti tegevustele

### 5.1 Avaliku sektori lehtede arhiveerimine – LUBATUD

Avaliku sektori kontakt- ja infolehed on avalik teave (AvTS § 3), mille asutus on
ise avalikustanud (AvTS § 28–31). Nende salvestamine sõltumatusse arhiivi ja
sellele viitamine on taaskasutamine (AvTS § 3¹ lg 1), mis toimub mitteärilisel,
avalikku kontrolli teenival eesmärgil (AvTS § 1). Piiranguid ei rikuta, sest
projekt töötleb üksnes piiranguta, üldiseks kasutamiseks antud teavet.

### 5.2 Isikkooseisu muutuste tuvastamine – LUBATUD (anonümiseeritult)

Isikkooseisu nimekiri avaliku sektori lehel on isikuandmeid sisaldav, kuid
**seaduse alusel avalikustatud** teave. AvTS § 3¹ lg 7–8 kohaselt tuleb sellise
teabe edasisel kasutamisel vältida eraelu puutumatuse olulist kahjustamist ja anda
teave kasutamiseks vajadusel **viisil, mis ei kahjusta eraelu puutumatust**
(näiteks anonümiseeritult). Projekt teeb seda täpselt nii:

- loetavast nimekirjast tuletatakse üksnes **SHA-256 räsid** ja **isikute arv**;
- repositooriumi ei kirjutata ühtegi nime, ametikohta, e-posti ega telefoninumbrit;
- muutuse suund avaldatakse üksnes **agregaatarvudena** (lisandus / lahkus /
  ametikohamuutus), mis ei võimalda isikuid tuvastada;
- rakendatud on **k-anonüümsus**: lahter avaldatakse ainult siis, kui nii
  „enne" kui ka „pärast" sisaldavad vähemalt `K_ANONYMITY = 5` isikut; alla selle
  jäävaid lahtreid ei võrrelda ega avaldata;
- **julgeoleku-/jõustruktuuride väikeüksuseid** (politsei, piirivalve, kaitsevägi,
  Kaitseliit, pääste, sisekontroll jne; alla `SECURITY_MIN_ROSTER = 15` isiku)
  ei võrrelda ega avaldata vaikimisi üldse – nende lävi on teadlikult kõrgem;
- üle 50% hüppeid ei avaldata (valepositiivide kaitse);
- **künnisealused arvud maskeeritakse kõikjal** (29.12.2026): kui üksuse isikute
  arv on 1 … künnis−1, ei kirjutata seda ei muutuste registrisse, ajajoonele
  (`state/roster-timeline.tsv`, `exports/koosseis-ajajoon.json`) ega
  **võrdlusbaasi** (`state/roster-baseline.tsv` – väli jääb tühjaks) ega
  „kahtlaste tuvastuste" tabelisse (kuvatakse „—"). Null (0) jääb 0-ks:
  „isikkooseisu ei tuvastatud" ei ole isikuandmed. Sama reeglit kontrollib
  automaattest `tests/test_compliance.py` igal push'il;
- **tagasiulatuv korrastus (29.12.2026):** registrist eemaldati 6 enne künniste
  kehtestamist (17.12.2026) loodud kirjet, mille „enne" või „pärast" arv jäi alla
  künnise (5 kirjet alla `K_ANONYMITY`, neist 3 ka julgeolekuüksuse alla
  `SECURITY_MIN_ROSTER`; lisaks 1 julgeolekuüksus 5 → 5). Baasfailis maskeeriti
  482 alla künnise jäävat arvu ning ajaloos 7 „kahtlaste tuvastuste" arvu.
  Ühtegi künnisevastast arvu avaldatud artefaktides enam ei ole.

**Koosseisu arv (isikute arv) ei ole isikuandmed** – suurte üksuste puhul.
Avaldatav kuju „isikuid enne → pärast“ (näiteks „42 → 43“) ja muutuse suund
(„lisandus 1, lahkus 0“) on **statistiline agregaat**: see on asutuse töötajate
koguarvu või selle muutuse kirjeldus, mis ei ole seostatav ühegi konkreetse
füüsilise isikuga ega võimalda isikuid tuvastada. Isikuandmete kaitse üldmääruse
(EL 2016/679) artikli 4 lõike 1 ja Isikuandmete kaitse seaduse mõttes on
isikuandmed teave *tuvastatud või tuvastatava* füüsilise isiku kohta; suure
asutuse töötajate arv (või selle muutus) selliseks teabeks ei kvalifitseeru.
**Väikestes üksustes see eeldus aga ei kehti:** kolme-nelja-liikmelise üksuse
arv koos avaliku kontaktlehega võib võimaldada kaudset tuvastamist. Seepärast
on k-anonüümsuse lävi kehtestatud: alla `K_ANONYMITY` isiku lahtreid ei avaldata
üldse ning julgeoleku-/jõustruktuuride puhul on lävi kõrgem
(`SECURITY_MIN_ROSTER`), sest seal on kaudse tuvastamise (ja operatiivse
personaliinfo avalikuks tuleku) risk suurem.

Tulemus on isikuandmete **minimaliseeritud** töötlemine: muutuse fakt on tuvastatav
ja avalikkusele kasulik, kuid konkreetsed isikud ei ole väljundi kaudu
tuvastatavad. See on kooskõlas AvTS § 4 lg 3, § 3¹ lg 7–8, § 35 lg 1 p 12 ja
§ 39 põhimõtetega.

### 5.3 Meedia arhiveerimine – LUBATUD, autoriõiguse reservatsiooniga

Meedia ei ole avalik sektor ning nende sisu on üldjuhul autoriõigusega
kaitstud. AvTS § 4 lg 3 ja § 3¹ lg 3 nõuavad, et teabe kasutamisel oleks tagatud
autoriõiguste kaitse. Projekt vastab sellele järgmiselt:

- repositoorium **ei reprodutseeri** artiklite teksti, pilte ega muud kaitstud
  sisu – sinna salvestatakse ainult aadress, väljaande nimi, olek ja viide;
- lehtede täiskoopiad loob ja hoiab **Internet Archive** (rahvusvaheliselt
  tunnustatud digitaalne raamatukogu/arhiiv), kellel on oma arhiivieeskirjad ja
  õiguste omajatele mõeldud eemaldamisprotsess;
- projekt austab `robots.txt` keelde, HTTP 403 ja HTTP 451 piiranguid ega
  ürita neist mööda minna.

Seega ei riku projekt oma tegevusega autoriõigust, kuid ettevaatusprintsiibist
lähtuvalt on soovitatav riski maandada peatüki 8 punktidega (avalik
eemaldamis-/teavitamiskanal ja piirdumine avalikult kättesaadava sisuga).

### 5.4 Piirangute austamine – KONTROLLITUD

Skripti veaklassifikatsioon ja töökindlusloogika rakendavad AvTS § 3¹ lg 5–6
põhimõtet (piiratud teavet ei kasutata):

- `robots.txt` keeld → arhiveerimine peatatakse (poliitikapiirang);
- HTTP 403 → käsitletakse taristupiiranguna, linki ei sunnita;
- HTTP 451 (õiguslikel põhjustel kättesaamatu) → loetakse püsivaks piiranguks ja
  link peatatakse;
- HTTP 429 → austatakse päringulimiiti adaptiivse viivitusega.

### 5.5 Jõustruktuuride (Politsei- ja Piirivalveamet, Kaitsepolitseiamet jt) kontaktlehed – LUBATUD

Arhiiv hõlmab jõustruktuuride **avalikke** kontaktlehti: Politsei- ja
Piirivalveamet (`politsei.ee`, sh prefektuuride, politseijaoskondade, piirkonna-,
menetlus- ja patrulligruppide jm struktuuriüksuste lehed), Kaitsepolitseiamet
(`kapo.ee`), Kaitsevägi (`mil.ee`), Kaitseressursside Amet (`kra.ee`) jt.

Need lehed on:

- **asutuse enda poolt avalikustatud** – avalik teave AvTS § 3 tähenduses, mille
  teabevaldaja on kohustatud avalikustama (AvTS § 28–31);
- **piiranguta kättesaadavad** – ilma sisselogimiseta; `politsei.ee/robots.txt`
  lubab kõigile agendidele juurdepääsu (`Allow: /`).

AvTS § 35 lg 1 p 3¹ kohustab teabevaldajat tunnistama asutusesiseseks kasutamiseks
mõeldud teabeks **sisejulgeoleku, riigikaitse või riigisaladuse/salastatud
välisteabe kaitsega tegeleva struktuuriüksuse ülesannete ja koosseisu, ametniku ja
tema ülesannete** teabe **üksnes siis, kui selle avalikuks tulek ohustaks riigi
julgeolekut või nimetatud saladuste kaitset**. See säte paneb **asutusele**
kohustuse sellist teavet piirata; see ei keela kolmandal isikul töödelda teavet,
mille asutus on ise avalikustanud. Avalikustades konkreetsed kontaktlehed on
asutus ise hinnanud, et need ei kuulu § 35 lg 1 p 3¹ piirangu alla (vastasel
korral ta neid ei avaldaks).

Projekt:

- arhiveerib **üksnes** neil veebilehtedel juba avalikku teavet;
- **ei taotle, ei hangi ega arhiveeri** sisselogimist nõudvat, asutusesiseseks
  tunnistatud ega muul viisil piiratud struktuuri- ega personaliteavet;
- austab `robots.txt`, HTTP 403 ja HTTP 451 piiranguid.

Isikkooseisu osas: need lehed võivad sisaldada avalikke ametnike nimesid (nt
struktuuriüksuse juht, teenistujad), mille asutus on ise avaldanud. Projekt
tuletab neist **üksnes SHA-256 räsid ja isikute arvu**; nimesid ei salvestata ega
avalkustata. Täiendava kaitsena ei võrrelda ega avaldata projekt julgeoleku-/
jõustruktuuride **väikeüksuseid** (alla `SECURITY_MIN_ROSTER = 15` isiku)
vaikimisi üldse – nende isikkooseisu muutusi ei kanta logisse ega RSS-i. Suurte
üksuste puhul kehtib üldine k-anonüümsuse lävi (`K_ANONYMITY = 5`). See vastab
AvTS § 3¹ lg 7–8 ja § 35 lg 1 p 12 nõuetele ning vähendab oluliselt kaudse
tuvastamise ja operatiivse personaliinfo avalikuks tuleku riski.

**Järeldus:** jõustruktuuride juba avalikustatud kontaktlehtede arhiveerimine on
Avaliku teabe seadusega kooskõlas; nende isikkooseisu muutuste jälgimine piirdub
suurte üksuste anonüümse agregaadiga, väikeüksuseid vaikimisi ei võrrelda ega
avaldata – ühtegi piiratud teavet ei hangita ega avalikustata.


### 5.7 Lehe struktuurne vahe (kõrvuti-võrdlus) – LUBATUD (ainult arvud)

Veebivaate kõrvuti-võrdluses ja muudatuste kirjetes näidatakse lehe kohta
**loendureid**: mitu tekstirida, e-posti aadressi, telefoninumbrit, linki ja
pilti lisandus või kadus (`roster_extract.page_structure`,
`detect_isikkooseis.structure_diff`). Lehe teksti, nimesid ega aadresse ei
salvestata, ei edastata ega kuvata.

- **Autoriõigus:** loendurid on **faktid ja andmed**, millele autoriõigus
  AutÕS § 5 p 7 kohaselt ei laiene. Projekt ei reprodutseeri teost ega suuna
  seda üldsusele, seega ei ole vaja tugineda ka AutÕS § 19 lg 1 p 1
  tsiteerimiserandile. Meediaväljaannete puhul (AutÕS § 4 lg 3 reservatsioon)
  kehtib sama: näidatakse arve, mitte sisu.
- **Isikuandmed:** loenduritest ei ole võimalik ühtegi isikut tuvastada; projekt
  ei töötle selleks eraldi isikuandmeid (AvTS § 3¹ lg 7–8, § 35 lg 1 p 12;
  GDPR art 5(1)(c) minimaalsus).
- **Isikkooseisu muudatuse tuvastus** jääb endiselt räside ja k-anonüümsuse
  tasemele (ptk 5.2): struktuurne vahe on selle kõrval lisainfo *lehe* kohta,
  mitte *isikute* kohta.

- **`exports/snapshots.csv` struktuuriveerud (ainult arvud):** samad loendurid
  (`struktuur_read`, `struktuur_epost`, `struktuur_telefon`, `struktuur_link`,
  `struktuur_pilt`) lisatakse iga lehe kohta ka avalikku snapshots.csv-sse.
  Ka seal on tegu üksnes arvudega – lehe sisu, nimesid ega aadresse ei
  salvestata (andmed on autoriõiguslikult vabad faktid, isikuandmeid ei ole).

**Täielik tekstiline diff** (muutunud lõikude või piltide kuvamine) **ei ole
rakendatud.** See vajaks eraldi õiguslikku hinnangut: meediaväljaannete puhul
oleks tegu reprodutseerimisega, mis ei mahu AutÕS § 19 tsiteerimiserandisse, ja
kontaktlehtede puhul ka isikuandmete (nime, e-posti, telefoni) avaldamisega, mis
oleks vastuolus projekti senise minimaalsuse põhimõttega (ptk 5.2).

**Järeldus:** arvuline struktuurne vahe on kooskõlas AvTS-i, AutÕS-i ja GDPR-i
nõuetega; tekstiline diff jäetakse teadlikult rakendamata.

### 5.8 Avalik andme-API, veebivaade, nädalakokkuvõtted ja ajajoon – LUBATUD (agregaadid ja viited)

Kõik avaldatud väljundid – `exports/index.json`, `asutused.json`, `link-rot.json`,
`trend.json`, `summary.json`, `badge.json`, `changes-by-day.json`,
`koosseis-ajajoon.json`, `STATUS.md`, `exports/weekly-digest.md`,
`digests/*.md` ning `site/` veebivaade – on tuletatud kahest allikast:
(a) avalikest nimekirjadest (URL, asutuse nimi, olek, ajatempel) ja (b) juba
avaldatud muutuste registrist, mis järgib k-anonüümsuse künniseid. Seega:

- **isikuandmeid ega autoriõigusega kaitstud sisu ei ole** üheski väljundis –
  ainult asutuste nimi, URL, ajatempel, olek, arv ja viide Waybacki koopiale;
- **ajajoon** (`koosseis-ajajoon.json`, `state/roster-timeline.tsv`) sisaldab
  ainult künnist ületavaid isikute arve (sama `K_ANONYMITY` /
  `SECURITY_MIN_ROSTER` filter, sh tagantjärele täites `backfill_timeline.py`-s);
- **veebivaade** ei laadi originaalservereid: kõrvuti-võrdluse iframe'id
  näitavad Waybacki koopiaid ning `referrerpolicy="no-referrer"` hoiab ära
  viiteinfo lekkimise (ptk 3.6);
- **nädala-/kuu-/aastakokkuvõtted** sisaldavad üksnes agregaatarve ja viiteid
  (ptk 3.7); Issue/Release kehas on lingid absolutiseeritud, repo-failides
  suhtelised;
- **andmete avaldamine** toimub avatud litsentsi (MIT) ja avatud vormingute
  (JSON, CSV, RSS/Atom, JSON Feed) kaudu, mis vastab AvTS § 3¹ lg 9 põhimõttele
  (avaandmed antakse taaskasutamisse tingimusteta).

**Järeldus:** API, veebivaade ja kokkuvõtted on sama avaliku teabe
taaskasutamine (AvTS § 3¹) ega lisa uusi isikuandmeid ega autoriõiguslikku
riski.

### 5.9 Abikontrollid: DNS, snapshottide olemasolu, PR-i URL-i kontroll

- **DNS-kontroll (`dns_check.py`)** teeb domeenide kohta ainult DNS-päringu ega
  laadi lehe sisu – isikuandmeid ei töötleta (tulemus: domeen, olek, viga).
- **Snapshotide olemasolu kontroll (`verify_snapshots.py`)** küsib Waybacki
  CDX-ilt, kas varasem hetktõmmis on endiselt olemas; salvestab URL-i, ajatempli
  ja oleku (`state/snapshot-verify.tsv`), mitte sisu.
- **PR-i URL-i kontroll (`pr_url_check.py`)** – vt ptk 3.9: ainus otsene
  päring originaalserverile, ainult PR-i puhul, üks päring URL-i kohta, tulemus
  PR-i kommentaarina, repositooriumi ei salvestata.
- **Järeldus:** need abikontrollid ei töötle isikuandmeid ega reprodutseeri
  teoseid; need on projekti hooldusvahendid, mis aitavad hoida arhiivi
  ajakohase ja piiratud teabeta.

---

## 6. Järeldus

1. Projekti tegevus on Avaliku teabe seadusega **kooskõlas**: see kasutab juba
   avalikustatud avalikku teavet (§ 3, § 8 lg 2), seda taaskasutades (§ 3¹),
   sealjuures isikuandmeid anonümiseeritult töödeldes (§ 3¹ lg 7–8, § 35 lg 1 p 12).
2. Projekt **ei ole andmekogu** (§ 43¹) ja selle autor **ei ole teabevaldaja**
   (§ 5), mistõttu asutustele mõeldud AvTS-kohustused projektile ei laiene.
3. **AvTS-i rikkumist ei tuvastatud.** Ainus valdkond, mis nõuab jooksvat
   hoolsust, on meediaväljaannete autoriõigus (AvTS § 3¹ lg 3, § 4 lg 3 kaudu),
   mida projekt juba maandab ja mida saab tugevdada peatüki 8 soovitustega.

---

## 7. Korduma kippuvad küsimused (KKK)

### K1. Kas projekt võib ilma loata salvestada riigiasutuse veebilehe?

**Jah.** Avaliku sektori asutuse veebileht on avalik teave (AvTS § 3), mille
asutus on kohustatud ise avalikustama (§ 28–31). Juurdepääs sellele on vaba ja
tasuta (§ 4 lg 2, lg 4) ning selle taaskasutamine on seadusega ette nähtud
(§ 3¹). Eraldi luba ega teabenõuet selleks vaja ei ole.

### K2. Kas projekt „peab avalikku andmekogu“ ilma õigusliku aluseta?

**Ei.** Projekt ei ole andmekogu AvTS § 43¹ tähenduses, sest seda ei ole
asutatud seadusega ega peeta riigi/omavalitsuse/avalik-õigusliku isiku
infosüsteemis avalike ülesannete täitmiseks. Tegemist on eraõigusliku
kodanikualgatusega.

### K3. Kas projekt on kohustatud vastama teabenõuetele nagu riigiasutus?

**Ei.** Autor ei ole teabevaldaja AvTS § 5 tähenduses, sest ta ei täida avalikke
ülesandeid. AvTS-i teabenõudemenetlus (§ 13–27) projektile ei laiene. (See ei
välista vabatahtlikku suhtlust ja avalikku läbipaistvust.)

### K4. Kas isikkooseisu (nimede) jälgimine ei riku andmekaitset?

**Ei riku.** Projekt töötleb üksnes juba avalikustatud nimekirja, tuletab sellest
räsid ja arvud ega salvesta nimesid, ametikohti ega kontaktandmeid. Muutuse
suunda näidatakse ainult agregaatarvudena (lisandus / lahkus / ametikohamuutus).
Väljund ei võimalda isikuid tuvastada. See on AvTS § 3¹ lg 8 nõutud „eraelu mittekahjustav“ viis ja
ühtlasi IKS/GDPR minimaalsuse põhimõtte rakendus.

### K5. Kas lehtede täiskoopiad, mis sisaldavad nimesid, on probleem?

Täiskoopiad ei asu projekti, vaid **Internet Archive'i** valduses ning on koopiad
lehest, mis oli avalikustamise hetkel kõigile nähtav. Projekt ise neid ei
reprodutseeri ega avalda – ta viitab neile. Kui andmesubjekt või õiguste omaja
soovib koopia eemaldamist, on selleks Internet Archive'i kehtestatud protsess;
projekt pakub täiendavalt kontaktpunkti (peatükk 8).

### K6. Kas meediaväljaande esilehe arhiveerimine on autoriõiguse rikkumine?

Projekt ei kopeeri kaitstud sisu oma repositooriumi – ta talletab aadresse,
nimetusi ja viiteid. Täiskoopia hoiab Internet Archive oma arhiivieeskirjade
alusel. Autoriõiguse kaitset nõudva AvTS § 3¹ lg 3 / § 4 lg 3 täitmiseks soovitab
projekt avalikku eemaldamiskanalit (peatükk 8) ja piirdub avalikult kättesaadava
sisuga.

### K7. Kas projekt „avalikustab“ teavet AvTS mõttes?

Projekt ise ei ole teabevaldaja, seega ei täida ta AvTS-i avalikustamiskohustust
(§ 28). Ta avaldab vabatahtlikult **oma töö tulemused** (seisu, statistikat,
viiteid) avatud vormingus, mis teenib sama eesmärki – avalikkuse kontrolli
avalike ülesannete üle (AvTS § 1).

### K8. Mis siis, kui asutus muudab lehe piiratuks või kustutab selle?

See on just projekti eesmärk: säilitada sõltumatu, ajatembeldatud tõend sellest,
mis oli avalikustatud. AvTS § 3¹ lg 5 keelab piiratud teabe kasutamise, kuid ei
keela varasema, õiguspäraselt avalikustatud seisu säilitamist ega sellele viitamist
avalikkuse kontrolli eesmärgil (AvTS § 1, § 4 lg 5).

### K9. Kas politsei (jõustruktuuri) kontaktlehtede arhiveerimine on lubatud?

**Jah.** Tegemist on asutuse enda poolt avalikustatud avaliku teabega (AvTS § 3,
§ 28–31). Projekt arhiveerib üksnes avalikke lehti ega taotle ega arhiveeri
ligipääsupiiratud, asutusesiseseks tunnistatud ega sisselogimist nõudvat teavet
(AvTS § 34–35). Isikkooseisu (ametnike nimede) jälgimisel salvestab projekt ainult
räsid ja arvud, mitte nimesid (AvTS § 3¹ lg 7–8, § 35 lg 1 p 12). AvTS § 35 lg 1
p 3¹ piirang kohustab **asutust** piirama juurdepääsu sellisele struktuuri- ja
personaliteabele, mille avalikuks tulek ohustaks riigi julgeolekut – asutuse enda
avalikustatud kontaktlehed sellesse kategooriasse ei kuulu.

### K10. Kas koosseisu arvu (isikute arvu) avaldamine RSS-voos on seadusevastane?

**Ei ole.** RSS-voog ja `ISIKKOOSEIS-MUUDATUSED.md` avaldavad üksnes asutuse nime,
isikute arvu muutust („42 → 43 isikut“) ja agregaatset muutuse suunda
(„lisandus 1, lahkus 0“, „ametikohamuutus 6“). See on anonüümne, statistiline
agregaat – mitte isikuandmed EL 2016/679 art 4 lg 1 ega IKS mõttes, sest see ei
ole seostatav ühegi tuvastatud ega tuvastatava füüsilise isikuga. Nimesid,
ametikohti ega kontaktandmeid projekt ei avalda (räsid + arvud üksnes). Lähteandmed
(nimekiri) on asutuse enda avalikustatud avalik teave (AvTS § 3, § 28–31), mille
taaskasutamine on AvTS § 3¹ kohaselt lubatud. Väikeste üksuste kaitseks on
rakendatud **k-anonüümsus** (`K_ANONYMITY = 5`): alla selle jäävaid lahtreid
(„enne" või „pärast") ei võrrelda ega avaldata. **Julgeoleku-/jõustruktuuride
väikeüksused** (politsei, piirivalve, kaitsevägi, Kaitseliit, pääste,
sisekontroll jne) on vaikimisi välistatud veelgi kõrgema lävega
(`SECURITY_MIN_ROSTER = 15`), sest seal on kaudse tuvastamise ja operatiivse
personaliinfo avalikuks tuleku risk suurem. (Vt täpsemalt p 5.2 ja 5.5.)

---

## 8. Soovitused ja parendused

Kuigi rikkumist ei tuvastatud, tugevdavad järgmised meetmed õiguskindlust ja
läbipaistvust:

1. **Avalik eemaldamis-/teavitamiskanal (rakendatud).** Kasutusel on avalik
   eemaldamistaotluse vorm (`.github/ISSUE_TEMPLATE/eemaldamistaotlus.yml`) ning
   kontakt ja kord `SECURITY.md`-s: (a) andmesubjekti taotlus (isikuandmed),
   (b) autoriõiguse omaja taotlus (meediakajastus). Täiskoopiate osas suunatakse
   Internet Archive'i eemaldamisprotsessile.
2. **Piirdumine avaliku sisuga.** Jätkata reeglit: arhiveeritakse üksnes ilma
   sisselogimiseta, piiranguta kättesaadavad lehed; mitte tasulise sisu ega
   suletud keskkondade taha ei minda (kriteeriumid on juba kirjas käsiraamatus).
3. **Piirangute austamine (tehniline kontroll).** Säilitada `robots.txt`/403/451/429
   käsitlus `archive.sh`-s ja dokumenteerida see vastavuskontrollina (vt 5.4).
4. **Räside tugevdamine (defense-in-depth, rakendatud valikuliselt).**
   `roster_extract.py` arvutab isikkooseisu räsid võtmega (HMAC-SHA256), kui
   keskkonnamuutuja `ROSTER_HMAC_KEY` on seatud (töövoos tuleb see
   GitHub Actions'i secret'ist `ROSTER_HMAC_KEY`); võtmeta jääb käitumine
   varasemaga samaks. Võti vähendab hüpoteetilist taas-tuvastamise riski,
   säilitades võrdlusvõime.
5. **Kogukonna sisendi ülevaatus.** Säilitada nõue, et `community.txt` lisandused
   vaadatakse enne ühendamist üle (juba kirjas `SECURITY.md` ja `CONTRIBUTING.md`).
6. **Nimekirja perioodiline hügieen.** Jätkata surnud/piiratud linkide automaatset
   peatamist ja taastamiskatset, et arhiiv ei sisaldaks piiratud teavet.
7. **Jõustruktuuride linkide hoolsus.** Jätkata reeglit, et jõustruktuuride
   (Politsei- ja Piirivalveamet, Kaitsepolitseiamet, Kaitsevägi jt) puhul
   arhiveeritakse üksnes asutuse enda avalikustatud kontaktlehti – mitte
   sisselogimist nõudvaid, asutusesiseseks tunnistatud ega piiratud lehti – ning
   see linkide loetelu vaadatakse perioodiliselt üle.
8. **Dokumendi ajakohasus.** Uuendada käesolevat analüüsi, kui AvTS redaktsioon
   või skriptide käitumine muutub.
9. **Ametlik teavitus asutustele.** Projekti autor on Kaitsepolitseiametit
   ametlikult teavitanud projekti olemasolust (vt `TEAVITUSED.md`). Sarnaste
   vabatahtlike teavituste jätkamine jõustruktuuride linkide puhul (vt p 5.5)
   suurendab läbipaistvust ja õiguskindlust.
10. **k-anonüümsus ja julgeolekuüksuste väikeüksuste välistamine (rakendatud).**
    `detect_isikkooseis.py` ei võrdle ega avalda lahtreid, mis jäävad alla
    `K_ANONYMITY = 5` isiku (enne või pärast); julgeoleku-/jõustruktuuride
    (alarühmad `Jõustruktuurid ja staabid`, `Politsei`, `Pääste`) väikeüksused
    jäetakse vaikimisi võrdlusest ja avaldamisest välja kõrgema lävega
    `SECURITY_MIN_ROSTER = 15`. See välistab kaudse tuvastamise väikestes
    üksustes ja vähendab operatiivse personaliinfo avalikuks tuleku riski.
    **Ajaline märkus:** reeglid lisati 17.12.2026 (commit `3c97114`). Enne seda
    kuupäeva tuvastatud ajaloolised kirjed, mis jäid künnise alla (5 kirjet alla
    `K_ANONYMITY`, neist 3 ka julgeolekuüksuse alla `SECURITY_MIN_ROSTER`,
    lisaks 1 julgeolekuüksus 5 → 5), **eemaldati registrist tagasiulatuvalt
    29.12.2026** (vt ptk 8 p 12 ja ptk 11). Kõik registris olevad kirjed
    järgivad nüüd künniseid.
11. **Struktuurne vahe ilma tekstita (rakendatud).** Veebivaate kõrvuti-võrdluses
    ja muudatuste kirjetes näidatakse lehe kohta **ainult loendureid** – mitu
    tekstirida, e-posti aadressi, telefoninumbrit, linki ja pilti lisandus või
    kadus (`detect_isikkooseis.structure_diff`, `roster_extract.page_structure`).
    Teksti, nimesid ega aadresse ei salvestata ega kuvata. Õiguslik hinnang:
    - **autoriõigus** – loendurid on faktid ja andmed, mis on AutÕS § 5 p 7
      kohaselt autoriõigusega kaitsmata; teose reprodutseerimist ega üldsusele
      suunamist ei toimu, seega ei ole vaja tugineda ka § 19 tsiteerimiserandile;
    - **isikuandmed** – loenduritest ei saa ühtegi isikut tuvastada (k-anonüümsuse
      põhimõte säilib); eraldi isikuandmete töötlust ei toimu;
    - **meediaväljaanded** – ka meediakajastuse puhul näidatakse ainult arve, mis
      on kooskõlas AvTS § 3¹ taaskasutuse ja § 4 lg 3 autoriõiguse kaitse nõudega.
    Täielik tekstiline diff (muutunud lõikude kuvamine) **ei ole** rakendatud ja
    seda ei soovitata ilma täiendava õigusliku hinnanguta (vt ptk 5.7).
12. **Künnisealuste arvude maskeerimine kõikjal (rakendatud 29.12.2026).**
    K-anonüümsuse reegel ei kehti enam ainult muutuste registri kohta:
    `publishable_roster_count()` maskeerib alla künnise jääva isikute arvu (1 …
    künnis−1) ka **võrdlusbaasis** (`state/roster-baseline.tsv` – väli jääb
    tühjaks), **ajajoone** kirjetes ja **„kahtlaste tuvastuste"** tabelis (kuvab
    „—"). Null (0) jääb 0-ks, sest „isikkooseisu ei tuvastatud" ei ole
    isikuandmed. Baasfaili loeb ainult `detect_isikkooseis.py`; tühja arvuga
    rida ei ole võrreldav (`classify` → `None`) ega jõua seega avalikku
    registrisse.
13. **Automaatne vastavuskontroll (rakendatud 29.12.2026).**
    `tests/test_compliance.py` kontrollib igal push'il, et ükski avaldatud
    artefakt (register, `hoiatused`, baasfail, ajajoon, avalik ajajoon,
    nädalakokkuvõtted) ei sisaldaks ühtegi alla künnise jäävat isikute arvu.
    Lisaks eemaldati registrist **tagasiulatuvalt** 6 künnisevastast ajaloolist
    kirjet ning maskeeriti 482 baasfaili ja 7 hoiatuse arvu (vt ptk 5.2, 8 p 10).
    Nii ei saa künnisevastane arv uuesti avalikku väljundisse sattuda ilma, et
    test punaseks läheks.

---

## 9. Õigusaktide viited

- **Avaliku teabe seadus (AvTS)** – RT I 2000, 92, 597; kehtiv redaktsioon.
  Kontrollitud 09.12.2026: https://www.riigiteataja.ee/akt/AvTS
  - § 1 (eesmärk), § 3 (avalik teave), § 3¹ (taaskasutamine), § 4
    (juurdepääsupõhimõtted), § 5 (teabevaldaja), § 8 (juurdepääs teabele),
    § 28–31 (avalikustamise kohustus ja viisid), § 34–35 (piiratud juurdepääs),
    § 35 lg 1 p 12, § 39 (isikuandmed), § 43¹ (andmekogu), § 43⁸ (andmekogu avalikkus).
- **Isikuandmete kaitse seadus (IKS)** – RT I 2007, 24, 127 (isikuandmete
  töötlemise üldraamistik).
- **Euroopa Parlamendi ja nõukogu määrus (EL) 2016/679** (isikuandmete kaitse
  üldmäärus, GDPR) – eelkõige art 5 (minimaalsus), art 6 lg 1 p f (õigustatud
  huvi), art 85 (ajakirjanduslik/arhiivieesmärk).
- **Autoriõiguse seadus (AutÕS)** – RT I 2007, 19, 127 (autoriõiguste kaitse,
  mida AvTS § 3¹ lg 3 ja § 4 lg 3 eeldavad).

---

## 10. Piirang ja vastutuse märge

Käesolev dokument on projekti haldaja koostatud **informatiivne vastavushinnang**,
mis kirjeldab projekti faktilist toimimist ja selle suhet Avaliku teabe seadusega.
See ei ole õigusabi ega asenda õigusnõustamist konkreetses vaidluses. Siduva
hinnangu vajadusel tuleb konsulteerida litsentseeritud õigusnõustajaga.

---

## 11. Dokumendi muudatuste logi

| Kuupäev | Muudatus | Kus |
|---|---|---|
| 09.12.2026 | Esmane vastavushinnang (AvTS, isikuandmed, autoriõigus) | kogu dokument |
| 10.12.2026 | Täiendused (üksikasjad dokumendis; eraldi muudatuste loetelu puudub) | – |
| 16.12.2026 | k-anonüümsus (`K_ANONYMITY = 5`) ja julgeoleku-/jõustruktuuride väikeüksuste välistamine (`SECURITY_MIN_ROSTER = 15`) – commit 3c97114 (17.12.2026) | ptk 5.2, ptk 8 p 10 |
| 21.12.2026 | **Lehe struktuurne vahe** – ainult loendurid (read, e-postid, telefonid, lingid, pildid), tekstiline diff teadlikult rakendamata | ptk 5.7, ptk 8 p 11, kokkuvõtte p 4 |
| 21.12.2026 | Täpsustus: projekti minimaalsuse põhimõte kehtib ka struktuurse vahe kohta | kokkuvõtte p 4 |
| 26.12.2026 | RSS- ja JSON-voo kirje põhilink viib Waybacki arhiveeritud koopiale (mitte originaallehele) – feed-lugeja eelvaatepäring ei lähe originaalserveri vastu; originaal-link jääb kirjeldusse | ptk 3.3 |
| 26.12.2026 | Täpsustus: k-anonüümsuse ja julgeolekuüksuste künnised kehtivad alates 17.12.2026; vähesed varasemad ajaloolised kirjed jäävad registrisse (kumulatiivne) | ptk 8 p 10 |
| 26.12.2026 | `exports/snapshots.csv` struktuuriveerud (`struktuur_read` … `struktuur_pilt`) – ainult arvud, privaatselt/autoriõiguslikult ohutu | ptk 5.7 |
| 29.12.2026 | **Kogu projekti vastavusaudit**: lisatud puudunud komponendid – avalik andme-API (`build_api.py`), veebivaade (`site/`), nädala-/kuu-/aastakokkuvõtted (`weekly_digest.py`, `digests/`), ajajoone ja struktuuri tagantjärele täitmine (`backfill_*`), `verify_snapshots.py`, `dns_check.py`, `watchlist_log.py`, `watchdog.py`, `pr_url_check.py` (PR-i URL-i kontroll – ainus otsene päring originaalserverile), `mirror_archive_today.sh`, `check_md.py`, `coverage_report.py` | ptk 2, 3.5–3.9, 5.8–5.9 |
| 29.12.2026 | **Künnisealuste arvude maskeerimine kõikjal**: `publishable_roster_count()` – baasfail, ajajoon, „kahtlased tuvastused"; 482 baasfaili ja 7 hoiatuse arvu maskeeritud | ptk 5.2, 8 p 12 |
| 29.12.2026 | **Tagasiulatuv korrastus**: registrist eemaldati 6 künnisevastast ajaloolist kirjet (5 alla `K_ANONYMITY`, neist 3 julgeolekuüksuse alla `SECURITY_MIN_ROSTER`; +1 julgeolekuüksus 5 → 5); nädalakokkuvõttest eemaldati vastav rida | ptk 5.2, 8 p 10 |
| 29.12.2026 | **Automaatne vastavuskontroll**: `tests/test_compliance.py` kontrollib kõiki avaldatud artefakte igal push'il | ptk 8 p 13 |
| 29.12.2026 | **Nädalakokkuvõtte Issue/Release keha**: suhtelised lingid absolutiseeritud (`absolutize_links`) – varem andis suhteline link Issue's 404 | ptk 3.7, 5.8 |
| 29.12.2026 | **Aastakokkuvõte**: `weekly_digest.py` toetab nüüd ka aastaperioodi (`--days 365` → `exports/yearly-digest.md`, `digests/<akna alguse aasta>.md`), uus töövoog `yearly-digest.yml` (1. jaanuar, Issue) | ptk 3.7, 5.8 |
| 29.12.2026 | **archive.today peegelduse koondfail**: `exports/archive-today.tsv` (URL, viimane katse, HTTP-kood, olek – ilma lehe sisuta), commititakse töövoost; `STATUS.md` kuvab märke | ptk 3.9 |

Uue muudatuse lisandumisel tuleb lisada rida siia tabelisse **ja** uuendada
vastavat peatükki, et dokument püsiks ajakohane (ptk 8 p 8).

---

_Fail: `OIGUSLIK-ANALUUS.md` · Koostatud 09.12.2026, täiendatud 10.12.2026,
16.12.2026, 21.12.2026 (lehe struktuurne vahe – ptk 5.7 ja ptk 8 p 11),
26.12.2026 (RSS/JSON-i põhilink Waybacki koopiale – ptk 3.3) ja 29.12.2026
(kogu projekti vastavusaudit – ptk 3.5–3.9, 5.8–5.9, 8 p 12–13) ·
Autor: Tambet Paide ([@accessone67](https://github.com/accessone67)) · Seotud käsiraamatu leht: `wiki/Oiguslik-alus-AvTS.md`_
