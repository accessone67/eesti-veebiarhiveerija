# CHANGELOG

Kõik olulised muudatused selles projektis on kirjas selles failis.

Vorming järgib standardit [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/)
ning versiooninumbrid järgivad [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html)
standardit.

## [Avaldamata]

### Lisatud

- **archive.today peegelduse koondfail ja märge STATUS.md-s.**
  `mirror_archive_today.sh` uuendab nüüd püsivat koondfaili
  `exports/archive-today.tsv` (URL, viimane katse ISO-ajaga, HTTP-kood, olek
  `ok`/`viga`; varasemad read säilivad, sama URL kirjutatakse üle).
  `mirror-archive-today.yml` commitib faili (permissions: contents: write) ja
  `archive.sh`/`STATUS.md` kuvab „Kiirtööriistade“ tabelis rea
  „🪞 archive.today peegeldus“ + lühikese märke (viimane katse, õnnestumiste
  arv). Seega pole tulemus enam ainult Actionsi logis/artefaktis.
- **Aastakokkuvõte.** `weekly_digest.py` toetab nüüd ka aastaperioodi
  (`--days 365`): pealkiri „Aasta kokkuvõte“, arhiivifail akna alguse aasta
  järgi (`digests/2026.md`), `exports/yearly-digest.md`. Uus töövoog
  `yearly-digest.yml` (1. jaanuar 06:43 UTC + `workflow_dispatch`) avab
  kokkuvõtte GitHub Issue'na sildiga `yearly-digest`. `period_kind()` /
  `period_key()` eristavad nüüd nädala (7 p), kuu (≥ 28 p) ja aasta (≥ 300 p)
  perioodi; `check_md.py` kontrollib ka `exports/yearly-digest.md`-i.
- **Ajakava järelevalve loogika eraldi skriptis:** inline-Python tõsteti
  `schedule-watchdog.yml`-st faili `watchdog.py` (`age` ja `banner`
  alamkäsud). Lisatud `tests/test_watchdog.py` (8 testi: andmete värskus,
  aktiivsed jooksud, tõrke tuvastus, hoiatusriba kirjutamine/puhastamine).
- **`snapshots.csv` struktuursed loendurid:** `detect_isikkooseis.py`
  salvestab iga laetud lehe kohta arvud `state/roster-structure.tsv`-i
  (read/epost/telefon/link/pilt) ja `archive.sh` `write_csv` lisab need
  `snapshots.csv` veergudena (`struktuur_read` … `struktuur_pilt`).
- **Globaalne otsing veebivaates:** päise otsingväli otsib korraga lehti ja
  isikkooseisu muudatusi; klikk suunab õigele vahekaardile ja rakendab filtri.
- **Dokumentatsiooni ja CI katvus:**
  - `check_md.py` vaikefailid hõlmavad nüüd ka `SISUKORD.md`-d;
  - uued testid `tests/test_docs.py` (SISUKORD katab kõik `exports/`, `state/` ja
    töövood; README suhtelised lingid kehtivad) ja `tests/test_workflows.py`
    (töövoogude loogika regressioonikontrollid);
  - uued skeemid: `coverage.schema.json`, `koosseis-ajajoon.schema.json`,
    `watchlist.schema.json`, `feed.schema.json`, `changes-by-day.schema.json`
    (+ `tests/test_schemas.py`); skeemidele vastavust kontrollitakse nüüd
    kõigil eksportidel;
  - uus eksport `exports/changes-by-day.json` (muudatuste arv päevade kaupa);
  - CI katvuse lävend **70%** (`coverage report --fail-under=70`);
  - `site-quality.yml` nädalane cron (teisipäev 06:27 UTC);
  - veebivaade: „Kopeeri asutuse link” asutuse aknas, „📅 Sündmused” filter
    Muutuste vahekaardil, „☰ Kaardid / ▦ Tabel” vaatelüliti Muutuste
    vahekaardil, SISUKORD link footeris;
  - README: API `curl`-näited, skeemilingid, katkine `monthly-digest.md` link
    eemaldatud; wiki: uued veebivaate võimalused + SISUKORD link.
- **`SISUKORD.md` – kõige algus: register kõigest, mida projekt genereerib.**
  Ühtne koht, kust näha iga automaatse väljundi (STATUS.md,
  ISIKKOOSEIS-MUUDATUSED.md, arhiiv/, nädala- ja kuukokkuvõtted, kõik
  `exports/` API-failid, `state/` olekufailid, veebivaade ja selle vahekaardid,
  töövood ja ajastus, skript → väljund kaart, privaatsusreeglid, käsiraamat).
  README-s on sellele viide kohe alguses (märgis, „Kõik genereeritud failid ja
  väljundid ühest kohast" rida kiirligipääsus ja esimene rida ülesehituse
  tabelis).
- **Veebivaade (`site/index.html`):**
  - **„📋 Kopeeri viide”** – muudatuse kirjel (ja asutuse aknas) nupp, mis
    kopeerib valmis Markdown-viite (asutus, kuupäev, arhiveeritud koopia +
    originaalleht) artiklisse kopeerimiseks.
  - **„⬇ JSON” eksport** – Arhiiv/Muutused/Asutused vahekaartidel lisaks CSV-le
    ka JSON-faili allalaadimine praegustest filtreeritud tulemustest.
  - **Vaba kuupäevavahemik** – Muutused vahekaardil „Alates” ja „Kuni”
    kuupäevaväljad (lisaks 24 h / 7 p / 30 p / kogu ajalugu kiirvalikutele).
  - **Valdkondlikud RSS-voogud saidil** – lingid „RSS (riik)” ja „RSS
    (maakonnad)” Muutused vahekaardi päises ja jaluses.
  - **„🔗 Kopeeri vaate link”** – igal vahekaardil nupp, mis kopeerib kehtivate
    filtritega URL-i (muutuste filtrite muutmisel uuendatakse nüüd ka URL).
  - **Asutuse aken** – kui rec puudub, antakse ikkagi otselink „Kogu ajalugu
    (Wayback)”.
  - Otseteed: `/` viib **aktiivse** vahekaardi otsinguvälja; otsingutabamused on
    Muutused vahekaardil samuti esile tõstetud (`<mark>`).
- **Dokumentatsioon:** k-anonüümsuse/julgeoleku künniste ajaline märkus
  (kehtivad alates 17.12.2026; vähesed varasemad ajaloolised kirjed jäävad
  kumulatiivsesse registrisse) – `wiki/Isikkooseisu-muudatuste-jalgimine.md`,
  `OIGUSLIK-ANALUUS.md` ptk 8 p 10 ja ptk 11.

- **`STATUS.md` „🔄 Viimase jooksu vahe”** – mis taastus, mis katkes, mis lisandus
  (võrdlus eelmise aruande seisuga, `state/archive-status-prev.tsv`).
- **`STATUS.md` KPI read, jooksude tabel (10 viimast, ⚠️ 0% jooksud), sõnastik ja
  valmis viitelause** ajakirjanikule (numbrid skriptiga täidetud).
- **Olekutele lühitekst** (`🟢 värske`, `🟡 vana`, `⏳ ootel`, `🔴 tõrge`) –
  loetav ka ekraanilugejaga ja otsitav.
- **`ISIKKOOSEIS-MUUDATUSED.md`** – kuude koondtabel + ankur iga kuu juures,
  asutuse nimi viib veebivaate asutuse aknasse (`#asutus/<slug>`), jaotis
  „📮 Teata veast või vaidlustage kanne”.
- **`check_md.py`** – genereeritud Markdowni kontroll (failisuurus, ankrute
  kehtivus, suhteliste linkide sihid, ISO-UTC ajatempel), jookseb `lint.yml`-is.
- **Ajatemplid** – `ISIKKOOSEIS-MUUDATUSED.md`, nädala-/kuukokkuvõtted ja
  `digests/README.md` sisaldavad nüüd ISO-UTC genereerimisaega.

- **Lehe struktuurne vahe (ainult arvud)** – iga isikkooseisu muudatuse juures
  näidatakse, mis lehel muutus: mitu tekstirida, e-posti aadressi, telefoninumbrit,
  linki ja pilti lisandus või kadus („📄 +3 rida · ✉️ +1 · ☎️ −1 · 🔗 +2”).
  Sisu, nimesid ega aadresse ei salvestata ega kuvata – loendurid on faktid ja
  andmed (AutÕS § 5 p 7), isikuandmeid ei töödelda (vt `OIGUSLIK-ANALUUS.md`
  ptk 5.7 ja ptk 8 p 11). Nähtav veebivaates, `ISIKKOOSEIS-MUUDATUSED.md`-s,
  RSS-is, JSON Feedis ja CSV-s (veerg `lehe_struktuur`); vanemad kirjed täidab
  `backfill_structure.py`.
- **Sünkroonitud kerimine kõrvuti-võrdluses** – nupp „🔗 Sünkroonitud kerimine”
  (vaikimisi sees, valik salvestub `localStorage`-i): sünkroonitud režiimis on
  iframe'id kogu lehe kõrgused ja ühine väliskonteiner kerib mõlemat paneeli
  korraga; välja lülitatuna kerib kumbki paneel eraldi. (Ristorigin'i iframe'i
  sisu ei saa JavaScriptiga kerida, seega kasutatakse ühist kerimiskonteinerit.)
- **„Asutused” vahekaart** veebivaates – sorteeritav register kõigist asutustest
  (muudatused, õnnestumine, viimane muudatus, ajajoone sparkline) koos CSV-ekspordiga.
- **„Sündmused” vahekaart** – `events.xml` sündmused, nimekirja muudatused
  (`state/watchlist-log.tsv` → `exports/watchlist.json`) ja domeenid, mis ei resolvi.
- **Tabelivaade** („🌳 Puu / ▦ Tabel”) sorteeritavate veergudega; otsingufiltrid
  kehtivad mõlemale vaatele.
- **Arhiivi kasv ajas** (`exports/trend.json`): jälgitavate lehtede arv valdkondade
  kaupa, peatatud lingid ja jooksude õnnestumine päevade kaupa.
- **Saidi kvaliteediskoor** – `site-quality.yml` kirjutab Lighthouse'i ja axe-core'i
  tulemused `state/site-quality.json`-i ja commitib need; vaade näitab neid statistikas.
- **Otseteed ja jagamine** – `/` otsingusse, `↓`/`↑` tulemustes, `Esc` tühjendab;
  muudatusel „🔗” püsilink (`#muudatus/<id>`); „🖨 Prindi” nupp; `aria-live`
  tulemuste arvule.
- **Ilma JavaScriptita** – `build_api.py --prerender` kirjutab deploy ajal
  `<noscript>` ploki päris arvudega.
- **`site/kontrolli.html`** – „Kuidas ise kontrollida”: SHA-256 kalkulaator
  (jookseb brauseris), räside ja allkirjade selgitus, otselingid andmetele.
- **`CITATION.cff`** – GitHubi „Cite this repository” (BibTeX/APA).
- **Dünaamiline märgis** – `exports/badge.json` (shields.io endpoint) uueneb iga
  jooksuga, ei pea README-s teksti käsitsi muutma.
- **DNS-kontroll** (`dns_check.py` → `exports/dns-status.json`) – eristab
  „ajutine tõrge” ja „domeen kadus” (NXDOMAIN); `link-rot.json`-is `domeen_ok`.
- **Nimekirja muudatuste logi** (`watchlist_log.py`) – millal üks leht
  `master.txt`-i lisandus või sealt eemaldati.
- **Ajajoone tagantjärele täitmine** (`backfill_timeline.py` + `backfill-timeline.yml`)
  – kuni 25 asutust nädalas, kuni 6 ajaloolist punkti, k-anonüümsuse lävega.
- **PR-i URL-i kontroll** (`pr_url_check.py` + `pr-url-check.yml`) – bot kontrollib
  lisatud aadressid (HTTP staatus, duplikaat, Wayback) ja kommenteerib PR-i.
- **Kuukokkuvõte ja väljaanne** (`monthly-release.yml`) – igal kuul Release
  `arhiiv-YYYY-MM` koos `exports/monthly-digest.md` ja `exports.zip`-iga
  (ühtlasi meie enda andmete varukoopia).

- **Avalik andme-API** (`build_api.py` → `exports/index.json`, `exports/asutused.json`,
  `exports/link-rot.json`) koos JSON-skeemidega (`schemas/`, draft 2020-12) ja
  CI-s kontrollitava vastavusega (`tests/test_schemas.py`). `index.json` on
  kompaktne otsinguindeks (~170 KB vs 570 KB `snapshots.csv`), mida veebivaade
  eelistab laadida.
- **Valdkondlikud RSS-voogud** – `exports/roster-<valdkond>.xml` (nt
  `roster-riik.xml`, `roster-maakonnad.xml`), et tellida ainult ühte valdkonda.
- **Koosseisu ajajoon** – `state/roster-timeline.tsv` (olek) ja
  `exports/koosseis-ajajoon.json` (avalik), külvatakse esimesel käivitusel
  baasist. Veebivaates näitab asutuse aken ja statistikavahekaart trendigraafikut.
- **Nädala kokkuvõte** – `weekly_digest.py` + töövoog `weekly-digest.yml`
  (iga esmaspäev): `exports/weekly-digest.md` ja automaatne Issue sildiga
  `weekly-digest`.
- **Veebivaate uued võimalused** – enne/pärast võrdlusvaade (Wayback iframe'id
  kõrvuti), muudatuste kuumakaart (12 nädalat), peatatud linkide paneel,
  EN/ET keelelüliti (`?lang=en`), PWA (`manifest.webmanifest` + `sw.js`, offline
  vahemälu), soovitusvorm jaluses (eeltäidetud GitHubi issue).
- **Saidi kvaliteedikontroll** – töövoog `site-quality.yml` (axe-core WCAG
  kontroll + Lighthouse audit, raportid artefaktidena).
- **Link rot'i arhiiv** – `STATUS.md` peatatud linkide tabelis on nüüd veerg
  „Peatatud (Eesti)” ja masinloetav `exports/link-rot.json`.

- **Veebivaate (GitHub Pages) suurendus** – otsing (nimi/domeen/aadress) ja filtrid
  (olek, valdkond, „👥 muutunud 7 p”), URL-i salvestuv filtriseis (jagatavad lingid),
  asutuse vaate aken (`#asutus/<nimi>`), muutuste ajaline ja liigifilter, CSV-eksport
  filtreeritud tulemustest, tume/hele režiim, andmete värskuse indikaator,
  trükkimiseks kohandatud stiil ning klaviatuuri ja ekraanilugeja tugi (ARIA rollid,
  fookusringid, `prefers-reduced-motion`). Sait loeb andmeid nüüd oma enda artefaktist
  (`site/data/`), raw.githubusercontent.com jääb varuvariandiks.
- **`exports/feed.json`** – JSON Feed 1.1 isikkooseisu muudatustest (RSS-i kõrval).
- **`exports/roster-muudatused.csv`** – muudatuste register tabelarvutusele.
- **`site/sitemap.xml`, `site/robots.txt`, `site/icon.svg`** ja schema.org `Dataset`
  JSON-LD lehe päises (otsitavus, masinloetavus).
- **STATUS.md „📌 Tähelepanu” plokk** – koondvaade selle kohta, mis on katki (tõrkes
  olevad lehed, peatatud lingid, kadunud koopiad, 0% jooksud, isikkooseisu muutused).
- **STATUS.md „🎯 Kõige ebatöökindlamad lehed”** – lehed, mille eluea õnnestumine on
  alla 80%.
- **Tõrkejooksude hoiatus** – 0% õnnestumisega jooksud tuuakse STATUS.md-s ja saidil
  eraldi esile ning nende kohta avatakse automaatselt Issue sildiga
  `wayback-blocked` (seni näisid need „Täielik” jooksudena).

- **Snapshotide olemasolu kontroll (kustutamise tuvastamine)** – uus
  `verify_snapshots.py` kontrollib pärast iga jooksu, kas `archive.sh` tehtud
  Waybacki hetktõmmised on endiselt indeksis (CDX API, ajaaken ümber
  `wayback_ts`); tulemus kirjutatakse `state/snapshot-verify.tsv`-sse.
  `STATUS.md` näitab nüüd hoiatusmärgist „Waybackist kustutatud koopiaid" ja
  sektsiooni „🚫 Waybackist kustutatud koopiad" (best-effort, ei mõjuta
  arhiveerimise tulemust).
- **Jooksu ajaloo koristus (Ajakava järelevalve)** – töövoo `Ajakava järelevalve`
  (`schedule-watchdog.yml`) viimane samm kustutab selle töövoo enda **vanad
  lõpetatud jooksud** ja jätab alles ainult viimased `RETENTION_RUNS`
  (vaikimisi 12). Kustutatakse AINULT `Ajakava järelevalve` jookse;
  käimasolevaid/järjekorras olevaid jookse ega ühtki teist töövoogu ei puudutata.
- **Autorluse tõend** – uus `AUTORLUS.md` (GPG-allkirjastatav autorlusdeklaratsioon,
  mis seob autori repositooriumiga) ja `verify_autorsus.sh` (kontrollib dokumendi
  GPG-allkirja ning commit'ide allkirju). Dokument on seotud `TEAVITUSED.md`,
  `README.md`, `LICENSE` ja `OIGUSLIK-ANALUUS.md`-ga.
- **Päästeameti täielik kontaktstruktuur** – `master.txt`-sse lisati Päästeameti
  kogu `/et/kontaktid/` üksuste puu (170 lehte: keskasutus, 4 päästekeskust,
  päästepiirkonnad, komandod ja PK-üksused) ning Häirekeskus.
- **Arhiveerimise sharding** – `archive.sh` toetab nüüd `SHARD_TOTAL` /
  `SHARD_INDEX` keskkonnamuutujaid, millega nimekiri jaotatakse
  deterministlikult (SHA-256 mod N) osadeks; töövoos on vastavad `shard_total` /
  `shard_index` `workflow_dispatch` sisendid.
- **Isikkooseisu muudatuste tuvastamine** – uus skript `detect_isikkooseis.py`
  käivitatakse automaatselt pärast Waybacki arhiveerimispipeline'i (`archive.sh`)
  lõppu. See võrdleb iga avaliku sektori lehe viimast arhiveeritud hetktõmmist
  eelmise õnnestunud hetktõmmisega **ainult Wayback Machine'i koopiate põhjal**
  (originaallehti ei külastata). Isikkooseisust arvutatakse sõrmejäljed
  (`koosseisu_sha`, `ametite_sha`) ja gitti salvestatakse ainult rüsid, isikute
  arvud ja viited – nimesid ega ametikohti ei salvestata.
- **`ISIKKOOSEIS-MUUDATUSED.md`** – kumulatiivne, inimloetav muudatuste logi
  (asutus, muutuse tüüp, isikute arv enne → pärast, lingid Waybacki koopiatele
  ja originaallehele). Vanu kandeid ei kustutata.
- **`exports/roster-muudatused.xml`** – RSS 2.0 voog isikkooseisu muudatustest,
  mida saab tellida tavalise RSS-lugejaga. Samuti masinloetav
  `exports/roster-muudatused.json` (kumulatiivne ajalugu).
- **`state/roster-baseline.tsv`** – lehe kaupa viimase hea seisu sõrmejälg
  (räsi + arv + viide), et võrdlus oleks kiire ja ei nõuaks iga päev ajaloo
  uuesti allalaadimist.
- **Isikkooseisu allalaadimine** – `detect_isikkooseis.py --workers N` laeb
  hetktõmmised vajadusel mitme lõimega (vaikimisi 1 ehk järjestikune).
  Globaalne lõimeturvaline `RateLimiter` hoiab Waybacki päringute vahel
  vähemalt `--delay` (vaikimisi 4,0 s ≈ 15 päringut/min), nii et serverit ei
  uputata; 429/soft-bani korral viivitus kasvab.
- **Baseline'i prügikoristus** – kui URL on `master.txt`/`community.txt`-st
  eemaldatud (kadunud ka `snapshots.csv`-st), eemaldatakse selle vananenud
  rida automaatselt `state/roster-baseline.tsv`-st.
- **`roster_extract.py`** – isikkooseisu sõrmejälje ekstraktor (kolm tasandit:
  struktuur, tabel, heuristika), mida kasutab `detect_isikkooseis.py`.
- Töövoog `archive-snapshot.yml` käivitab tuvastuse arhiveerimise järel
  eraldiseisva jobina (`detect-isikkooseis`) ja commitib
  `ISIKKOOSEIS-MUUDATUSED.md` koos isikkooseisu oleku- ja ekspordifailidega.
- `lint.yml` kontrollib nüüd ka Pythoni failide süntaksit.
- **AvTS õiguslik analüüs** – uus `OIGUSLIK-ANALUUS.md` (vastavushinnang
  Avaliku teabe seadusele) ning käsiraamatu leht `wiki/Oiguslik-alus-AvTS.md`
  (seotud külgriba ja avalehega). Viited lisati `README.md`-sse, `SECURITY.md`-sse
  ja `CONTRIBUTING.md`-sse ning `lint.yml` kontrollib nüüd uue lehe olemasolu.
- **Ametlike teavituste logi** – uus `TEAVITUSED.md` dokumenteerib projekti
  autori poolt asutustele saadetud vabatahtlikud teavitused (esimene:
  Kaitsepolitseiamet, 10.12.2026) ning sisaldab forkide/kloonide kohta käivat
  piirangut. Viide lisati `README.md`-sse.
- **Eemaldamistaotluse vorm** – uus issue-template
  `.github/ISSUE_TEMPLATE/eemaldamistaotlus.yml` isikuandmete, autoriõiguse või
  asutuse taotluse jaoks; kontakt ja kord lisati `SECURITY.md`-sse.
- **Katvuse aruanne** – uus skript `coverage_report.py` koostab `exports/coverage.json`
  ja terminali kokkuvõtte URL-idest põhikategooriate ja koondgruppide kaupa;
  käivitub automaatselt arhiveerimisjooksus (tulemus commititakse koos seisuga).
- **Ühiktestid** – `tests/` sisaldab nüüd 164 testi, mis katavad kõik komponendid:
  `archive.sh` (Bash puhtad funktsioonid + mockitud võrk), `detect_isikkooseis.py`,
  `roster_extract.py`, `coverage_report.py`, `site/index.html` (Node'i kaudu) ja
  `dedupe.sh`. CI töövoog `.github/workflows/test.yml` jooksutab need automaatselt.
- **SonarCloud koodiskanner** – uus `.github/workflows/sonarcloud.yml` ja
  `sonar-project.properties`; analüüsib Pythoni skripte igal pushil/PR-il.
  Nõuab GitHub Secret `SONAR_TOKEN` ja SonarCloud'is imporditud projekti.
- **Ruff (Pythoni linter)** – `lint.yml` jooksutab nüüd `ruff`-i
  (kriitilised reeglid E4/E7/E9 + F), mis leiab määratlemata nimed, kasutamata
  impordid ja muud pyflakes-vead.
- **Mypy (tüübikontroll)** – `lint.yml` jooksutab nüüd `mypy`-t kolme Pythoni
  skripti vastu; selle käigus parandati 10 reaalset tüübiviga
  (`str | None`, `bytes | None`, annotatsioonid, return-tüübid).
- **Testide katvus** – `test.yml` mõõdab nüüd katvust
  (`coverage.py` + `coverage report -m`).
- **Surnud linkide hoiatus** – uus töövoog `.github/workflows/dead-links-alert.yml`
  avab automaatselt GitHub Issue (silt `dead-links`), kui peatatud linkide arv
  ületab künnise (5), ja sulgeb selle, kui arv langeb alla künnise.
- **Kahtlaste tuvastuste ülevaade** – `detect_isikkooseis.py` renderdab nüüd
  `ISIKKOOSEIS-MUUDATUSED.md`-sse eraldi jaotise „Kahtlased tuvastused
  (käsitsi ülevaatus)", kus on tabelis kõik üle 50% hüppega (tõenäoliselt
  parseri-tõrge) kanded.
- **HMAC-räsimine (valikuline)** – `roster_extract.py` arvutab isikkooseisu räsid
  võtmega, kui keskkonnamuutuja `ROSTER_HMAC_KEY` on seatud; võtmeta jääb
  käitumine varasemaga samaks (vt `OIGUSLIK-ANALUUS.md` p 8.4).
- **GitHub Pages'i veebivaade** – uus `site/index.html` ning töövoog
  `.github/workflows/pages.yml`. Leht laeb andmed otse `main` haru ekspordifailidest
  (alati värske) ja pakub: debounce-otsingut, jagatavaid filtreeritud vaateid
  (URL-hash), sortimist nooltega, kiirfiltreid, suhtelist aega, pagineerimist,
  grupeeritud vaadet (master.txt hierarhia järgi) koos laienda/sulge-kõik-nuppudega,
  muutuste vaadet (isikkooseisu RSS + sündmuste voog), jooksude ajalugu
  (`state/archive-history.tsv`), peatatud linkide loendit (`state/archive-dead.tsv`),
  rea detailvaadet (sh stabiilsus ja tsitaadi kopeerimine), olekute jaotuse
  kokkuvõtet, filtri lähtestamist, jagatavaid vahekaarte (URL-hash `tab`/`view`),
  klikitavat katvuse graafikut, tume režiimi, CSV-eksporti, lingi kopeerimist,
  veergude peitmist, olekute legendi, meta-/OG-silte ja favicon'i ning
  RSS-/dokumentatsioonilinke.
- **archive.today peegeldus (valikuline)** – uus skript `mirror_archive_today.sh`
  saadab URL-id best-effort viisil archive.today-sse (mitteametlik sisestuspunkt;
  käsitsi käivitatav, ei mõjuta põhipipeline'i).
- **Avaliku sektori URL-ide laiendamine** – `master.txt`-sse lisati 71 uut
  avalikku URL-i kuues uues alarühmas: riigiosalusega äriühingud, HVA haiglad,
  riiklikud rakenduskõrgkoolid, keskvalitsuse portaalid/registrid, KOV-ide
  liidud ja maakondlikud arenduskeskused ning riigi kultuuriasutused ja mõttekojad.
- **Politsei- ja Piirivalveameti kontaktide puu** – `master.txt`-s asendati
  senine üksik PPA kontaktide kirje terve `/et/kontaktid/` struktuuriüksuste
  puuga (324 lehte: 4 prefektuuri ning nende jaoskonnad, bürood, talitused ja
  grupid). Teenistujate (`/ametnik/*`) lehed jäeti nimekirjast välja.
- **Paralleelne arhiveerimine** – `archive.sh` hoiab nüüd korraga lennus kuni
  `PARALLEL` (vaikimisi 10) SPN2 capture-tööd: esitab uue URL-i iga `DELAY`
  järel ning pollib kõiki lennus olevaid töid mittelblokeerivalt, kuni need
  valmivad. Lehe salvestamise ooteaeg kattub teiste lehtedega, mis kiirendab
  jooksu umbes 5× (657 URL-i ≈ 1 tund varasema 3,5–5 tunni asemel). Uued
  funktsioonid `submit_capture`, `poll_capture_once`, `record_result`;
  `archive_url` säilib sünkroonse variandina.
- **Ajutiste tõrgete taastamiskatse** – jooksu lõpus proovitakse üks kord uuesti
  URL-e, mis ebaõnnestusid ajutisel põhjusel (taristuviga, rate-limit,
  pending-timeout); püsivaid linkivigu (`error:not-found` jne) ning
  tulemüüri/`robots.txt` blokeeringuid uuesti ei proovita. Õnnestumisel
  kustutatakse eelmine tõrkekanne ja leht kuvatakse aruandes värskena.
- **`STATUS.md` kahetasemeline hierarhia** – `Avaliku sektori asutused` ja
  `Meediaväljaanded` on nüüd jaotatud temaatilistesse koondgruppidesse
  (pesastatud `<details>` plokid); iga koondgrupi päis näitab koondolekut ja
  loendurit (`— 🟢 X / Y värskendatud`). Nimekirjades mainimata alakategooriad
  paigutatakse põhiploki lõppu koondgruppi „Muud allikad".
- **`master.txt` koondgrupi pealkirjad** – nimekiri toetab nüüd kolme taset:
  `# ===== Põhikategooria =====`, `# === Koondgrupp ===` ja `# Alakategooria`.
  `master.txt` sorteeriti ümber nii, et `Avaliku sektori asutused` on esimene ja
  `Meediaväljaanded` teine; PPA duplikaatpealkiri liideti üheks ja PPA allüksused
  jäävad selle kategooria alla. Koondgrupid loetakse otse `master.txt`-st
  (`URL_COHORT`) – eraldi kaardistust skriptis enam ei ole.
- **`Meediaväljaanded` viimaseks** – uus seadistus `PRIORITY_LAST_CATEGORIES`
  (vaikimisi `Meediaväljaanded`) töötleb määratud kategooriad järjekorras
  viimastena, nii et avaliku sektori (juriidiliselt olulisemad) lehed saavad
  esmajärjekorras arhiveeritud.
- **Aruanderežiim `REPORT_ONLY`** – `REPORT_ONLY=1` taasesitab ainult
  `STATUS.md` olemasolevatest `state/` andmetest ilma arhiveerimiseta ega
  olekufailide muutmiseta; `RUN_OK_SEED_FILE` võimaldab taastada „värskendatud"
  oleku viimasest jooksust.

### Muudetud

- **Dokumentatsiooni ajakohastus (2026-12-26):** testide arv 367 (README,
  CONTRIBUTING, SISUKORD), `watchdog.py` kirjeldus, `site-quality.yml` ja
  `mirror-archive-today.yml` nädalased cron'id, `snapshots.csv` viis uut
  `struktuur_*` veergu (wiki veergude kirjeldus, 20 veergu) ja
  `OIGUSLIK-ANALUUS.md` ptk 5.7 + ptk 11 kirje nende kohta.
- **`archive.sh`:** eemaldatud kasutamata massiivid `R_FAIL`, `R_QUEUED`,
  `R_RETRIES` (surnud kood).
- **`CHANGELOG.md`:** `[Avaldamata]` ploki korduvad alapealkirjad koondatud
  üheks plokiks kategooria kohta (Lisatud / Muudetud / Parandatud / Turvalisus).
- **Kõik 105 ajaloolist isikkooseisu muudatust said lehe struktuurse vahe**
  (`backfill_structure.py` – read, e-postid, telefonid, lingid, pildid, ainult
  arvud). Uued muudatused saavad selle automaatselt.
- **`OIGUSLIK-ANALUUS.md` sai dokumendi muudatuste logi** (ptk 11) – millal ja
  milliseid peatükke täiendati (viimati 21.12.2026: ptk 5.7 ja ptk 8 p 11).
- **`STATUS.md` poolitatud** – fail oli 499 KB (98% sellest oli üks 825-leheline
  tabel) ja GitHubi 512 KB renderduspiiri lähedal. Nüüd on `STATUS.md` ~15 KB
  juhtpaneel ja iga valdkonna täielik nimekiri eraldi failis
  `arhiiv/<valdkond>.md`; tabeliveerust kärbiti „Võrdle muudatusi” ja „Ajalugu”
  lingid (tuletatavad koopia-URL-ist, olemas veebivaates ja `snapshots.csv`-s).
- **Nädalakokkuvõtte ajavöönd** – varem oli kõva `+02:00`, mis tegi suvel (EEST)
  kõik kellaajad tunni võrra valeks; nüüd `zoneinfo("Europe/Tallinn")`.
- **„Keskmine õnnestumine”** arvutatakse ainult õnnestunud jooksudest (0% jooksud
  ehk Waybacki blokeeringud ei tiri enam keskmist 94% → 57%) ja tõrkejooksud
  tuuakse eraldi hoiatusena välja.
- **Nädala-/kuukokkuvõte** – võrdlus eelmise perioodiga („eelmisel korral 54,
  +12”), top-muudatuste juures püsilingid veebivaatesse (`#muudatus/<id>`),
  perioodi arhiiv `digests/<periood>.md` + indeks ja selgitav „Kuidas lugeda”.

- **`detect_isikkooseis.py`**: CDX-päringute koondamine domeeni kaupa
  (`matchType=domain`) – üks päring annab kõigi sama domeeni lehtede ajatemplid;
  limiidi täitumisel langetakse ausalt üksikpäringute peale.
- **`weekly_digest.py`** oskab ka kuukokkuvõtet (`--days 30`) ning lisab
  nimekirja muudatused ja mitteresolvuvad domeenid.
- **Skeemid**: lisandusid `badge`, `trend`, `dns-status` ja `summary` skeemid.

- `STATUS.md` „📌 Tähelepanu” plokk viitab eksplitsiitsetele ankrutele
  (`#tahelepanu`, `#ei-vastanud`, `#kustutatud-koopiad`, `#peatatud`,
  `#tehniline-info`), sisukord on täielikult töökindel.
- `pages.yml` kopeerib saidi artefakti ka uued ekspordid (API-failid, ajajoon,
  valdkondlikud RSS-voogud, nädalakokkuvõte) ja käivitub `state/roster-timeline.tsv`
  muutumisel.
- `lint.yml` / `test.yml` katvad nüüd ka `build_api.py` ja `weekly_digest.py`.

- **Väline ajastaja (cron-job.org) käivitab tootmisajakava** – GitHubi
  `schedule`-trigger on 2026. aastal teadaolevalt ebausaldusväärne (jooksud
  hilinevad tunde või jäävad sootuks vahele). Seetõttu käivitab töövoo nüüd
  täiendavalt väline ajastaja `workflow_dispatch` API kaudu (cron-job.org,
  cron `41 1,9,17 * * *` UTC), mis ei sõltu GitHubi ajastaja koormusest.
  GitHubi enda `schedule` jääb varuks; duplikaadid on ööpäevase ankru tõttu
  kahjutud. Watchdogile on analoogne töö (`23 * * * *`). Seadistus on
  dokumenteeritud README.md-s.
- **Detect kasutab IPv4 ja ebaõnnestub timeout'iga kiiresti** –
  `detect_isikkooseis.py` suunab nüüd kõik `web.archive.org` päringud **IPv4-le**
  (nagu `curl -4`), sest GitHubi datacenter-IP-l on Waybacki IPv6-trakt tihti
  katki/soft-bannitud (paistab "Connection refused" või timeout'ina, samal ajal
  kui `curl -4` jõuab läbi). Lisaks loetakse **timeout** nüüd fail-fast veaks:
  pärast esimese katse curl-fallback'i ei korrata urllib-päringut 4× (see
  põletas varem kogu 4 h eelarve) – leht jäetakse järgmisse ööpäevatsüklisse.
- **Isikkooseisu RSS on parandatud** – kirje `<link>` viib nüüd
  **originaallehele** (mitte web.archive.org-le, nagu varem), `pubDate`/
  `lastBuildDate` on Eesti ajavööndis (`+0200`/`+0300`), iga kirje saab
  `<category>` sildi (alarühm, nt `Riik - Ministeeriumid`) ja kirjelduses on
  **Valdkond** rida.
- **STATUS.md näitab isikkooseisu muutusi** – `archive.sh` loeb
  `exports/roster-muudatused.json`-ist muutunud lehed ja märgib need „Kogu
  arhiiv" tabelis 👥 indikaatoriga (legend viitab ISIKKOOSEIS-MUUDATUSED.md-le).
- **Suunaarvud ei näita enam eksitavaid nulle** – kui eelmise hetktõmmise
  allalaadimine suuna (lisandus/lahkus) arvutamiseks on praegusega identne
  (Wayback teenib samalt ajatemplilt nüüd teistsugust sisu), jäetakse suund
  teadmata, mitte ei kuvata „lisandus 0, lahkus 0". Sama arvu piires toimuv
  muutus kuvatakse selgesõnaliselt **„koosseis vahetus"**; ajaloolised
  vastuolulised kanded normaliseeritakse laadimisel.
- **Koondgrupid tuletatakse alarühmast** – `master.txt` ei kasutanud
  sõnaselget `# === X ===` koondgrupi taset, mistõttu `STATUS.md` kuvas mõttetut
  „Muud allikad" vahetaset ja `coverage.json` oli tühi. Nüüd tuletatakse
  koondgrupp alarühma tee **esimesest ` - ` segmendist** (nt `Riik`, `Maakonnad`)
  nii `archive.sh`-s kui `coverage_report.py`-s.
- **`healthy_streak` ei nulli enam osalisi jookse** – „Osaline – ajapiirang"
  (825+ URL-i ei mahu ühte jooksu) loetakse nüüd tervislikuks, kui tõrkeid ei
  olnud; varem hoidis `QUEUED > 0` streak'i alatiseks nullis.
- **Meedia/ignoreeritud lehed koristatakse baasist** – `read_all_watched_urls`
  jätab nüüd vahele meediaväljaanded ja `IGNORED_DOMAINS`, nii et aegunud
  baasikanded (nt meedia, mida enam ei kontrollita) eemaldatakse prügikoristusega.
- **archive.today peegelduse töövoog** – uus `.github/workflows/mirror-archive-today.yml`
  käivitab `mirror_archive_today.sh` `workflow_dispatch`-iga (limit/delay/failid
  sisendid, logi artefaktina). Peegeldus on endiselt best-effort ega mõjuta
  põhipipeline'i.
- **`master.txt` struktuur korrastatud** – päästekeskused (Põhja/Lõuna/Ida/Lääne)
  on nüüd maakondade all (`Maakonnad - [maakond] - Maakondlik - Pääste - ...`,
  analoogselt politsei prefektuuridega; keskaparaat jääb `Riik` alla) ning
  politsei prefektuuride/jaoskondade allüksused on hierarhiliselt grupeeritud
  (büroo → talitus → grupp) URL-i teekonna järgi.
- **GitHub Pagesi veebivaade täiendatud** – iga lehe juures 👥 märk, kui
  isikkooseis on muutunud viimase **7 päeva** jooksul, ning puu rühma nimele
  klõps avab/sulgeb nüüd rühma (mitte ei ava web.archive.org linki); rühma enda
  leht kuvatakse rühma sees lehena.
- **Eemaldatud kasutamata `rfc822()`** – asendati funktsiooniga `rfc822_local`
  (RSS-i EET-ajas kuvamiseks).

- **Ööpäevane arhiveerimistsükkel (kalendripäeva ankur)** – `archive.sh`
  arhiveerib nüüd iga lehe ööpäevas täpselt ühe korra. Tsükkel on ankurdatud
  UTC kalendripäevale (mitte libisevale 24 h aknale), nii et ükski leht ei jää
  triivi tõttu vahele isegi siis, kui nimekiri jookseb läbi kauem kui ööpäev.
  Jooks jätkab eelmise poolelijäänud tööst ("vanim-enne") ja lõpetab kohe, kui
  kõik lehed on 100% läbi proovitud; töövoog käivitub **3× ööpäevas**
  (`41 1,9,17 * * *`).
- **Rohelised snapid püsivad rohelisena 24 h** – uus `FRESH_WINDOW`
  (vaikimisi 86 400 s = 24 h). Aruanded ja GitHub Pagesi vaade loevad lehe
  "värskelt salvestatuks" (roheliseks) seni, kuni viimane edukas koopia on
  sellest aknast noorem – mitte ainult käesolevas jooksus tehtud. Nii ei lähe
  esimese jooksu snapid teise jooksu järel enam kohe kollaseks, kui nimekiri
  jaguneb mitme jooksu vahel.
- **Isikkooseisu tuvastus on nüüd jätkuv ja tõrkekindlam** –
  `detect_isikkooseis.py` jätab vahele lehed, mille praegune hetktõmmis on juba
  baasis (`roster-baseline.tsv`), ja võtab järgmises jooksus sealt edasi.
  `http_get` kordab ajutisi tõrkeid kasvava taganemisega ning `RateLimiter`
  sai kaitselüliti: pärast mitut järjestikust tõrget (nt Waybacki
  "Connection refused") tehakse pikem paus (vaikimisi 300 s), et mitte põletada
  kogu jooksu eelarvet maas oleva serveri pihta.
- **Isikkooseisu tuvastus kasutab API-võtit ja rahulikku päringutempot** –
  Wayback Machine soft-banib liiga kiire anonüümse kliendi (see paistab
  "Connection refused", error 111). Seetõttu saadab `detect_isikkooseis.py`
  nüüd IA `LOW`-autentimispäise (`IA_ACCESS_KEY` / `IA_SECRET_KEY` – samad
  võtmed, mida kasutab `archive.sh`) ja töövoog käivitab selle
  `--workers 1 --delay 4.0` (≈15 päringut/min). Võtmete puudumisel või
  aegumisel langeb skript automaatselt anonüümsele režiimile.
- **Jooks ei lähe enam punaseks väikese jääkpartii pärast** – `archive.sh`
  tervisekontroll (`exit 1`) käivitub nüüd ainult siis, kui KOGU aktiivne
  nimekiri vajas arhiveerimist ja ükski snapshot ei õnnestunud ega jäänud
  järjekorda. Kui vaid üksikud eelmiste jooksude jäägid ebaõnnestuvad ajutiselt
  (nt Waybacki rate-limit), jääb jooks roheliseks ja need lehed proovitakse
  järgmises jooksus uuesti. Lisaks logib `poll_capture_once` nüüd SPN2
  `status: error` põhjuse, et sellised juhtumid oleksid logist diagnoositavad.
- **Isikkooseisu tuvastus: curl-fallback, fail-fast ja nähtavad õnnestumised** –
  kui urllib saab Waybackilt `Connection refused` (error 111), proovib
  `detect_isikkooseis.py` nüüd sama päringut esimesel katsel **curl-iga** (sama
  transport, mida kasutab `archive.sh`) ning logib, kui curl läbi saab. Kui ka
  curl ebaõnnestub, **ei korrata katset ega jääda kaitselüliti pausile** –
  `Connection refused` on IP-bloki sümptom, mitte hetkeline kõikumine, nii et
  kasutud kordused põletasid varem kogu jooksu eelarve (üks jooks jõudis vaid
  31/785 leheni). Lisaks prindib skript nüüd iga õnnestunud lehe kohta
  `✓ <nimetus>`, sest varem olid logis näha ainult tõrked.
- **Isikkooseisu tuvastust ei tehta meediaväljaannetele** – `snapshots.csv`
  sai uue `alarühm` veeru ning `detect_isikkooseis.py` jätab vaikimisi vahele
  lehed, mille alarühm sisaldab `Meedia` (uudised, tele/raadio, ajakirjad).
  Meedia toimetus ei ole personalinimekiri, mida projekt jälgiks. Vajadusel
  saab meedia taas sisse lülitada lipuga `--include-media`.
- **Üks edukas tuvastusjooks lehe kohta ööpäevas (UTC kalendripäeva ankur)** –
  `detect_isikkooseis.py` jätab nüüd vahele lehed, millel on juba **täna**
  (UTC kalendripäev) üks edukas kontroll tehtud (baseline'i
  `viimane_kontroll_iso`) – sama kalendripäeva ankur nagu `archive.sh`
  arhiveerimistsüklis, mitte libisev 24 h aken. Lisaks kehtib sama hetktõmmise
  idempotentsus. Nii ei laeta juba tehtud lehti uuesti alla, kui töövoog käib
  päevas mitu korda.
- **Isikkooseisu tuvastuse töökindlus ja vaadeldavus** –
  `detect_isikkooseis.py` sai mitu täiendust: TLS-kätluse tõrked (nt
  "handshake operation timed out") ebaõnnestuvad nüüd kiiresti nagu
  `Connection refused`; HTTP 403 loetakse ajutiseks ja proovitakse uuesti;
  korduskatse taganemisele lisati jitter; iga lehe katsele kehtib ajaeelarve
  (vaikimisi 90 s); checkpoint salvestatakse nüüd ka aja järgi (iga 5 min,
  mitte ainult iga 25 lehe järel); CDX-tulemused pannakse vahemällu
  `state/roster-cdx-cache.tsv` (AINULT URL-id ja ajatemplid – isikuandmeid ei
  salvestata); lõpus trükitakse ja kirjutatakse GITHUB_STEP_SUMMARY-sse
  veatüüpide arvestus. Töövoog toetab nüüd ka valikulist `HTTPS_PROXY`/
  `HTTP_PROXY` secretit, et Wayback päringud ei läheks GitHubi datacenter-IP-lt.
- **Detect-jobi ajaeelarve 75 min → 300 min** – GitHubi 6 h limiit kehtib
  job-ile, mitte tervele töövoole, seega detect ei pea olema eraldi töövoog, et
  saada mitu tundi. `--max-runtime` tõsteti 4200 → 14400 s (4 h), nii et üks
  detect-jooks jõuab ~700-leheküljelise nimekirja lõpuni (varem jäi 75 minuti
  jooksul ~361 lehe peale pooleli).
- **Isikkooseisu tuvastuse tervisehoiatused** – detect on töövoos
  `continue-on-error`, mistõttu selle vaikne seiskumine võis jääda märkamatuks.
  Nüüd kirjutab `detect_isikkooseis.py` GitHub Actions'i `::warning::`
  annotatsiooni, kui tööd oli oodata aga ühtki lehte ei töödeldud, või kui üle
  poole töödeldud lehtedest ebaõnnestus.

- **`master.txt` hierarhiline ümberstruktureerimine** – kogu nimekiri on nüüd
  kahe juurharu (`Riik` ja `Maakonnad`) all, sorteeritud riigi
  toimepidevuse/julgeoleku vaatest kahanevalt; politsei prefektuurid on
  prefektuurikeskuste maakondades, PPA staap ja Päästeamet on riigi harus.
- **Arhiveerimise ajakava 4× ööpäevas** – cron `41 1 * * *` →
  `41 1,7,13,19 * * *`; `SCHEDULE_HOURS_UTC` = `1,7,13,19`. Iga jooks jätkab
  suure nimekirja korral "vanim-enne" järjekorrast, kuhu eelmine jooks
  ajapiirangu tõttu pooleli jäi.
- **Kategooria „Meediaväljaanded“ → „Meedia“** – üleriigiline meedia on nüüd
  `Riik - Meedia` alarühmana; `PRIORITY_LAST_CATEGORIES` vaikeväärtus on `Meedia`.
- **Veebivaade struktureeritud ümber ja täiustatud kasutajamugavuseks**: kolm
  vahekaarti (**Arhiiv · Muutused · Statistika**), kompaktne näitajate riba,
  kleepuv filtri-/otsingurida ja eemaldatud tabeli sisemine kerimisriba; lisatud
  alagruppide filter (optgroup'idega) ning kolmetasandiline grupeeritud vaade
  (valdkond → koondgrupp → alagrupp), kus politsei lehed rühmitatakse prefektuuri
  (piirkonna) järgi; asutuse nimi on klikitav link, veerg „Kategooria" asendatud
  veeruga „Alagrupp" ning eemaldatud üleliigne „Nimekiri" veerg; muutused
  grupeeritakse kuupäevade järgi; korrastatud jaluse linkide veerud; lisatud
  „tagasi üles" nupp ja mobiilne horisontaalkerimine.
- **Ajakava järelevalve tagab nüüd 24-tunnise garantii** –
  `schedule-watchdog.yml` ei vaata enam pelgalt viimase jooksu vanust (künnis
  13 h), vaid loeb cron'i otse `archive-snapshot.yml`-st ja kontrollib, kas
  viimase ajastatud aja möödudes (pluss 2 h armuaeg) on mõni jooks tegelikult
  käivitunud. Kui ajastatud jooks jäi vahele, käivitab see asendusjooksu
  `workflow_dispatch`-iga ~1–2 tunni jooksul – mitte alles järgmisel päeval.
  Varukäivitus ja nähtav hoiatus rakenduvad ka siis, kui edukast jooksust on
  möödas üle 30 h (katab ebaõnnestunud jooksud). `stale_after_hours` sisend
  asendati sisenditega `grace_minutes` (vaikimisi 120) ja `stale_data_hours`
  (vaikimisi 30).
- `archive.sh` päises ja dokumentatsioonis kajastatakse, et 6 järjestikust
  ebaõnnestumist tähendab nüüd ~6 päeva (24 h intervall), mitte ~3 päeva.
- `STATUS.md` kiirtööriistade tabelisse lisati lingid isikkooseisu muudatuste
  logile ja RSS-voo.
- Wiki käsiraamatusse lisati leht „Isikkooseisu muudatuste jälgimine“ ja
  uuendati külgriba.
- **`archive.sh` läbilaske seadistusi kiirendati** – autenditud `DELAY` 8 → 5 s
  ning `STATUS_MAX_WAIT` 300 → 180 s, et vähendada kinni jäänud tööde ooteaega.
- **Isikkooseisu tuvastus on timeoutikindel** – `detect_isikkooseis.py` sai
  sisemise ajapiirangu `--max-runtime` (vaikimisi 1500 s), perioodilise
  checkpoint-salvestuse (`--checkpoint-interval`), SIGTERM/SIGINT-käsitleja
  graatsiliseks lõpetamiseks osaliste tulemuste säilitamisega ning lühemad
  võrguajad (`--timeout` 40 → 20 s, korduskatsed 3 → 2). Töövoog teavitab nüüd
  tuvastuse ebaõnnestumisest sildiga `detect-failed` Issue ning sulgeb selle
  taastumisel.

### Parandatud

- **Viimased teadaolevad vead parandatud (veebivaade, k-anonüümsus, räskeem).**
  - `site/index.html`: asutuse slug oli `slugify(nimi)` – korduvate nimede korral
    („Komando” ×10, „Ennetusbüroo” ×4; kokku 51 kokkulangevust 825 asutuse peal)
    liitusid nende ajaloovood üheks ja `#asutus/<slug>` ei eristanud neid. Nüüd
    `orgSlug(nimi, url)`: kokkulangevuse korral lisatakse URL-i 6-kohaline räsi;
  - `site/index.html`: kuumakaart liitis kuupäevi `+86400000 ms` sammuga → suve-/
    talveaja üleminekul loeti sama päev kaks korda; nüüd kalendripäevade kaupa;
  - `site/index.html`: `status.json` ja `snapshots.csv` olid ainsad päringud ilma
    `.catch`-ita – üks tõrge kustutas kogu lehe; nüüd degradeerub leht ilusti;
  - `site/index.html`: RSS-varuvariandi kirjetel oli `final_url` Waybacki URL ja
    puudusid arvud (`isikuid_*`) → nüüd võetakse originaal-URL `<link>`-ist välja
    ja tundmatu arv näidatakse „📋 koosseis” märkena, mitte „0 → 0”;
  - `site/kontrolli.html`: **uus isikkooseisu räsi kalkulaator** (`koosseisu_sha`):
    kleebi nimede nimekiri → sama normaliseerimine nagu `roster_extract.py`
    (NFC, väiketähed, sidekriips→tühik, kirjavahemärgid välja, sorteerimine,
    `\n`-liitmine) → SHA-256 või HMAC-SHA-256 (võtmega). Varem sai lehel arvutada
    ainult toore teksti räsi, mis ei saanudki meie räsiga kattuda;
  - `detect_isikkooseis.py`: **k-anonüümsuse lävi sõltus `master.txt` pealkirjade
    täpsest tekstist** – pealkirja ümbernimetamine („Politsei” → „Politsei ja
    piirivalve”) oleks lasknud politsei-/päästeüksuste läve 15 → 5 ja avanud
    väikeüksuste arvud. Nüüd nihtumatu alamstring-võrdlus (jõustruktuur, politsei,
    pääste, piirivalve, kaitsevägi, vangla; sama meedia märksõnale) **ja**
    kaitseplokk: kui julgeoleku-URL-ide arv kukub üle 20%, lülitub kogu jooksule
    kõrgem privaatsuslävi ja logitakse hoiatus;
  - `detect_isikkooseis.py`: baasfaili päisesse kirjutatakse nüüd **räskeem**
    (`sha256` / `hmac-sha256`) ja julgeoleku-URL-ide arv. Skeemi muutumisel
    (HMAC-võtme sisse-/väljalülitamine, normaliseerimise muudatus) loetakse baas
    tühjaks ja lehed baasitakse uuesti – varem oleks see andnud ~825 valemuutust
    ühes jooksus; lisaks **massilise valehäire kaitse**: kui ühes jooksus „muutub”
    üle 50% lehtedest (≥ 25), ei avaldata neid kirjeid (baas on juba uuendatud);
  - `detect_isikkooseis.py`: duplikaatsed `final_url`-id (nt http:// ja https://
    sissekanne, mis suunavad samale lehele) tekitaksid kaks kirjet, kus teine
    võrdleb esimese just kirjutatud baasrida vastu → vale „muutus”. Nüüd jäetakse
    iga URL-i kohta alles esimene kirje.

- **Isikkooseisu tuvastuse ja veebivaate audit** – parandatud:
  - `detect_isikkooseis.py`: **kontrollpunkt kirjutas enne baasi, ajalugu hiljem** –
    kui protsess tapeti (SIGKILL/OOM/ajaummutus), jättis järgmine jooks need lehed
    vahele (`_skip_if_checked_today`) ja tuvastatud muutused kadusid jäädavalt.
    Nüüd kirjutatakse ajalugu (koos seni kogutud kirjetega) ENNE baasi;
  - `detect_isikkooseis.py`: `_item_body` int(`isikuid_enne`) → krahh, kui
    k-anonüümsuse mask (`null`) satub kirjesse (nt `prev_eff` laaditakse uuesti ja
    osutub alla läve) – katkine kirje jäi ajalukku ja **külmutas KOGU voo
    renderdamise igaveseks**. Nüüd näidatakse `—` ja step-summary ei kasuta `%d`-d;
  - `detect_isikkooseis.py`: „kahtlane tuvastus" hoiatused ei kadunud kunagi, kui
    leht hiljem korralikult võrdles (13 hoiatus 09./17.12 seisuga oli veel
    jaanuaris üleval) → nüüd eemaldatakse;
  - `detect_isikkooseis.py`: ISO-nädala võti ilma kahekohalise numeratsioonita
    (`W5…W9` sorteerus `W46…W52` järele) → nüüd `W05`;
  - `detect_isikkooseis.py`: RSS/JSON-feed piiratud 100 viimase kirjega (kumulatiivne
    ajalugu jääb JSON-i/MD-sse; muidu kasvasid vood aastaga mitme MB-ni),
    `state/roster-cdx-cache.tsv` koristatakse koos ülejäänud olekuga ja vahemälu
    kirjet ei usaldata, kui selle ajatempel pole `current_ts`-ist varasem;
  - `archive.sh`: sündmuste Atom-`content` HTML – dünaamilised väärtused (URL
    nimekirjast, ümbersuunamise siht) HTML-eskEipitakse enne HTML-i panekut
    (varem sai URL-is olev `<script>` lehel päris skriptiks);
  - `site/index.html`: k-anonüümsuse mask (`null`) ei muutu enam 0-ks
    („0 → 18 (+18)" asemel „🔒 kaitstud künnis");
  - **testid**: uued testid kontrollpunkti järjekorrale (ajalugu enne baasi + baasi
    kirjutamise viga ei kaota ajalugu), CDX-vahemälu koristusele, backfill'i
    katseloendurile ja `--skip-if-archived` idempotentsusele; `detect_isikkooseis.py`
    päästik-otsast-lõpuni kohalik jooks (436 testi kokku, uue koodi katvus ~88%).
  - `site/sw.js`: vahemällu lähevad ainult edukad vastused (varem ka 404/500) ja
    andmefaili päring ei tagasta offline'is `index.html`-i (JSON.parse krahh);
    vahemälu versioon `veebiarhiveerija-v2`.

- **archive.today peegeldus eemaldatud.** `mirror_archive_today.sh`, töövoog
  `mirror-archive-today.yml`, fail `exports/archive-today.tsv` ja selle test on
  kustutatud: archive.today vastas kõigile päringutele CAPTCHA-lehega ega
  lasknud ainsatki peegeldust tekkida (viimane jooks 0/10 õnnestus). `archive.sh`
  ei hoia enam `MIRROR_*` loendureid ega kirjuta `STATUS.md`-s archive.today
  rida; `lint.yml`, `README.md`, `SISUKORD.md`, `CONTRIBUTING.md`, `SECURITY.md`
  ja `OIGUSLIK-ANALUUS.md` on ajakohastatud.
- **Töövoogude audit (autonoomne töö järgmiseks aastaks)** – parandatud:
  - `site-quality.yml`: nädalase cron'i tulemus visati ära (commit-samm käivitus
    ainult `push`'il) ja ebaõnnestunud audit **kirjutas tühja tulemuse üle hea
    skoori** → nüüd committakse ka `schedule`/`workflow_dispatch` korral ja
    tühja tulemust ei kirjutata;
  - `schedule-watchdog.yml`: `STATUS.md` hoiatusriba jäi praktiliselt kunagi
    kirjutamata (`active == '0'` ei saabu kunagi) → kirjutatakse alati, kui
    andmed on aegunud;
  - `backfill-timeline.yml`: vahesammud `continue-on-error` + commit-samm
    `if: always()` (varem kaotas `timeout`/CDX-viga kogu jooksu tulemuse);
  - `lint.yml` / `test.yml` / `sonarcloud.yml`: fikseeritud Python 3.13
    (`actions/setup-python@v7`) ja fikseeritud tööriistaversioonid
    (`ruff==0.17.*`, `mypy==2.4.*`, `coverage==7.*`) – uus tööriista- või
    runneri versioon ei muuda enam lint'i punaseks ilma koodimuudatuseta;
  - `weekly-digest.yml` / `monthly-release.yml` / `yearly-digest.yml`:
    **varukatse-cron** (teine aeg järgmisel päeval) + `--skip-if-archived`
    (idempotentne: kui esimene jooks õnnestus, ei tehta uut commit'i/Issue't);
    kuu aken = eelmise kalendrikuu pikkus (28–31 päeva, mitte kõva 30) ja aasta
    aken = eelmise kalendriaasta pikkus (365/366, mitte kõva 365);
  - `weekly-digest.yml`: üks avatud nädala-Issue korraga (vana suletakse, sama
    pealkirjaga ei looda uuesti) – varem kogunes aastaga ~52 avatud Issue't;
  - `pages.yml`: `cancel-in-progress: false` (katkestus enne deploy'd võib jätta
    saidi katki), `exports/weekly-digest.md` duplikaat eemaldatud, lisatud
    `monthly-digest.md` ja `yearly-digest.md`;
  - nädala-/kuu-/aasta-kokkuvõte ja `backfill-timeline.yml` käivitavad pärast
    commit'i `pages.yml` deploy (`gh workflow run pages.yml`) – bot-commit ei
    käivita ise ühtegi töövoogu;
  - `pr-url-check.yml`: uuendatakse õiget kommentaari (markeriga kommentaar
    `gh api PATCH`-iga), mitte „viimast boti kommentaari";
  - **uus töövoog `health-check.yml`** (kolmapäeviti 05:31 UTC): bot-commit'id ei
    käivita CI-d, seega kord nädalas kontrollitakse ühikteste, `check_md.py`-d ja
    kõiki JSON-e; rikke korral avatakse/uuendatakse üks `health-check` Issue,
    kõik korras → suletakse automaatselt;
  - `archive-snapshot.yml`: vigane JSON pärast `git rebase`'i **taastatakse**
    `origin` versioonist (hoiatus) selle asemel, et kogu push peatada;
  - `backfill_structure.py`: katseloendur `state/backfill-structure-attempts.tsv`
    – pärast 5 ebaõnnestunud katset jäetakse kirje kõrvale (varem jäi korduvalt
    ebaõnnestuv kirje igavesti 10 uusima sekka ja blokeeris vanemate täitmise).

- **Auditi parandused (autonoomne töö järgmiseks aastaks).** Üle vaadatud viimase kuu
  jooksud ja kogu koodibaas; parandatud leitud vead ja lisatud isetervendavaid kaitseid:
  - `archive.sh`: ajaeelarve (`LOOP_RUNTIME_MAX` nüüd ka taastamiskatses ja surnud linkide
    katses; CDX-kontrollil absoluutne tähtaeg) – varem võis jooks koos uue kontrolliga
    ületada 330-minutilise jobi piiri ja jääda enne tulemuste kirjutamist katki;
  - `archive.sh`: **ajaloo hävimise kaitse** – kui nimekiri on tühi või kahaneb üle 20%,
    ei kustutata `state/archive-last.tsv` / `archive-url-stats.tsv` / `archive-state.tsv`
    kirjeid (varem oleks üks katkine `master.txt` kustutanud kogu 821-realine ajaloo);
  - `archive.sh`: CDX-kontroll ei kontrolli alla `CDX_VERIFY_MIN_AGE` (1800 s) vanuseid
    koopiaid (CDX-i viivis), puuduva koopia korral täidetakse ka `FAIL_SET` (loendur ja
    „🔴 ei vastanud" tabel on nüüd kooskõlas); `DRY_RUN` ei käivita CDX-kontrolli;
  - `archive.sh`: CDX-ajatemplite tolerants arvutatakse nüüd unix-aegadega (varem
    lahutati `CDX_VERIFY_TOL` otse `YYYYMMDDHHMMSS`-stringist → ±6 min ja üle kesköö
    vigane piir); `ts_to_epoch` abifunktsioon;
  - `archive.sh`: pooleli olevad SPN2 tööd katkestamise hetkel loetakse järjekorda
    jäänuks (varem kadusid nad kõigist loenduritest); SPN2 otsene `success` vastus ilma
    `job_id`-ta (nt `if_not_archived_within`) loetakse nüüd õnnestumiseks;
  - `archive.sh`: `url_status_code`/`render_link_row` – `FAIL_SET`/`QUEUE_SET` on nüüd
    `LAST_OK`-i ees, seega 🔴/⏳ ikoonid ja „⚠️ Katkes" vahe töötavad ka vana koopiaga
    lehtede puhul (varem jäid need harud praktiliselt kättesaamatuks);
  - `archive.sh`: `mapfile` + tsitaaditud massiiv `for u in $(... sort)` asemel (URL-is
    olev `*`/`?` ei laiene enam failinimedeks); nulliga jagamise kaitse (`MAX_RUNTIME=0`);
    sharding'u puhul võrreldakse „kõik ebaõnnestus" kontrolli shardi suurusega;
    `find_snapshot_path` võtab ESIMESE `/web/<ts>/` lõigu (mitte ahne regex'i viimast);
    surnud lingi taastamine kontrollib enne linki taastamist CDX-indeksist;
  - `dedupe.sh`: viimane rida ilma reavahetuseta ei kao enam (andmekadu);
  - `weekly_digest.py`: keskmine õnnestumine on nüüd **kaalutud** (lehed/katsed), mitte
    protsentide keskmine (7-päeva kokkuvõttes 75% → õige 93%); `digests/index.json` ja
    `README.md` kirjutatakse atomaarselt ning katkine indeks taastatakse `digests/*.md`
    failidest;
  - `watchdog.py`: „värske tõrke" vanus arvutatakse lõpetamisajast (`updatedAt`, vt ka
    `schedule-watchdog.yml`), loetakse KÕIK cron-read ja parsimise viga ei lülita enam
    vaikselt vahelejäänud jooksu tuvastust välja; STATUS.md puuduvad hoiatusriba märgised
    lisatakse ise tagasi;
  - `watchlist_log.py`: tühi või üle poole kahanenud nimekiri ei kirjuta olekut üle;
  - `verify_snapshots.py`: `--limit` ei kustuta enam vahemälu ülejäänud kirjeid; CDX-päringud
    käivad jagatud kiiruspiirangu (`RateLimiter`) kaudu;
  - `mirror_archive_today.sh`: rotatsioon (kõige kauem proovimata URL-id esimesena – varem
    jõudis kogu nimekirjast archive.today-sse igavesti ainult esimesed 10); CAPTCHA-tunnuseid
    otsitakse ainult vastuse algusest (lehe enda sisu „captcha" ei loeta blokeeringuks);
  - `dns_check.py`: päris ajapiirang ühe domeeni kohta (lõim + `join(timeout)`; varem oli
    `socket.setdefaulttimeout` mõjutu ja ühise globaali muutmine võidujooks);
  - `build_api.py`: `trend.json` valdkondade aegread on joondatud päevadega (puuduv päev = 0);
  - `archive-snapshot.yml`: `max_runtime` sisendi kirjeldus parandatud (vaikimisi 18000, mitte 20000).

- **Waybacki hetktõmmised jäid tegemata, kuigi SPN2 teatas „success" (25.12.2026–02.01.2027).**
  Internet Archive'i Save Page Now 2 API lõpetas tööd staatusega
  `status: "success"` ja tagastas ajatempli, kuid koopiat ei salvestatud
  (IA koormus). `archive.sh` usaldas vastust: kirjutas `state/archive-last.tsv`-i
  „täna tehtud" ja jättis lehe päeva järgmistes jooksudes vahele, seega jäi
  leht hetktõmmiseta. Kontroll näitas: 02.01.2027 seisuga polnud nt
  `agri.ee/kontakt`, `ut.ee/et/kontakt`, `www.jmh.ee/kontakt/`,
  `www.riks.ee/meist/kontaktid` viimast koopiat CDX-indeksis (juhuslik valim:
  ~40% „õnnestumisi" oli olematuid), samal ajal kui `STATUS.md` näitas
  85–98% õnnestumist.
  **Lahendus:**
  - `archive.sh` **`verify_run_successes`** – jooksu lõpus kontrollitakse iga
    väidetud koopia (`RUN_OK`) Waybacki CDX-indeksist (`cdx_ts_exists`,
    puhtad abifunktsioonid `cdx_window_for_ts`, `cdx_body_has_ts`).
    Kui koopiat indeksis pole, võetakse „edu" tagasi: `SUCCESS--`,
    `FAILED++`, `url_stats_fail`, `RUN_OK` eemaldatud ja `LAST_OK` taastatud
    eelmisele väärtusele (`PREV_LAST`) → leht on järgmises jooksus uuesti
    järjekorras. `FAILCOUNT`-i ei puutu (pole lingi viga → link ei lähe
    automaatselt väljakommenteerituks).
  - Uus sündmus `SNAPSHOT_UNVERIFIED` (kord jooksu kohta) ja kokkuvõte logis.
  - Uued seaded `CDX_VERIFY` (=1), `CDX_VERIFY_DELAY`, `CDX_VERIFY_WINDOW`,
    `CDX_VERIFY_TOL`, `CDX_VERIFY_BUDGET` (põhitsükkel lõpeb `LOOP_RUNTIME_MAX`
    = `MAX_RUNTIME − CDX_VERIFY_BUDGET` võrra varem, et 330-minutiline jobi
    piir ei katkestaks jooksu kirjutamise eel), `CDX_VERIFY_TRIES`,
    `CDX_VERIFY_RETRY_WAIT` (kordab, kui CDX vastab 429/HTML-iga).
  - `build_queue`: kui `verify_snapshots.py` on märkinud koopia `DELETED`,
    ei loeta lehte „täna tehtuks" – see läheb kohe järjekorra ette
    (`load_snapshot_verify` käivitub nüüd enne järjekorra koostamist).
  - Testid: `tests/test_archive_sh.py::CdxVerifyTest` (CDX JSON-i tõlgendus:
    leitud/tolerants/puudub/tühi/HTML → teadmata) ja `CdxVerifyWiringTest`.
- **Genereeritud kataloogide pesastumine (`exports/exports/…`, ka `exports.zip`).**
  `archive-snapshot.yml` archive-jobi commit-samm taastas pärast `git rebase`'i
  kataloogid käsuga `cp -a "${SAVE_DIR}/exports" exports` – kui sihtkataloog
  on juba olemas, kopeerib `cp` allika selle SISSE (`exports/exports`). Iga
  jooks lisas uue taseme: 29.–30.12.2026 tekkisid repos `exports/exports/…`
  (310 faili), `state/state/…` (268) ja `arhiiv/arhiiv/…` (14) ning kuu
  väljaande `exports.zip`-i 13-kordne `exports/exports/exports/…` ahel.
  Parandused: kataloogide taastamine kasutab `cp -a "${SAVE_DIR}/${f}/." "${f}/"`
  (ainult failide puhul jääb endine `cp -a`); pesastunud kataloogid eemaldati
  repost; `monthly-release.yml` kustutab enne pakkimist vana `exports.zip`-i ja
  kontrollib, et pakis pole `exports/…` kirjeid; regressioonitest
  `tests/test_docs.py::NoNestedCopiesTest`. Lisaks **kaitsevõrk** archive- ja
  detect-jobi commit-sammus: enne `git add`-i kustutatakse automaatselt iga
  pesastunud kataloog (`state/state`, `exports/exports`, `arhiiv/arhiiv`,
  `digests/digests`, `wiki/wiki`, `schemas/schemas`). Pesastus oli 02.01.2027
  veel korraks tagasi (commit 31ded54), sest enne parandust (17:42Z) alanud
  archive-jooks kasutas veel vana töövoo koodi – uue koodi jooksud (02.01
  06:44 jt) enam ühtegi pesastunud faili ei lisanud.
- **CI punane Dependaboti PR-idel (PR #13) – 3 põhjust, kõik parandatud:**
  1. `state/monthly-digest-state.json` (loodi 1.01.2027 kuukokkuvõtte jooksus)
     puudus `SISUKORD.md`-st → `test_docs.test_every_state_file_is_documented`
     kukkus läbi („Testid“ ja „SonarCloud“ jooksud); lisatud SISUKORD-i;
  2. `sonarcloud.yml` jooksis ka Dependaboti/fork PR-idel, kus `SONAR_TOKEN`
     pole kättesaadav → „Not authorized or organization not found“; nüüd
     jäetakse sellised PR-jooksud vahele (job-i `if:`);
  3. `dependabot-auto-merge.yml` lõppes `startup_failure`-iga, sest GitHub
     blokeerib avalikes repositooriumides `pull_request_target`-i alates
     02.12.2026 → trigger vahetatud `pull_request`-i vastu, lisatud
     ohutuskontroll (vahele jäävad PR-id, mis muudavad seda töövoogu ennast)
     ning lubatud repositooriumis auto-merge (`allow_auto_merge`).
- **archive.today peegeldus: CAPTCHA-loaga „200” loeti valeks õnnestumiseks.**
  archive.today/archive.ph vastab kaitselehele (CAPTCHA, „One more step”) HTTP
  200-ga – esimene peegeldusjooks (run 52564194633) märkis 10 URL-i „200 ok”,
  kuigi ühtegi koopiat ei tekkinud (`/newest/<url>` → „No results”).
  `mirror_archive_today.sh` salvestab nüüd vastuse keha ja liigitab: `ok` |
  `captcha` | `viga`; kui kõik vastused on CAPTCHA, väljastab `::warning::`.
  Koondfaili `exports/archive-today.tsv` 10 rida märgiti ümber `captcha`-ks
  (`STATUS.md` kuvab „10 CAPTCHA“) ning edenemisnäidik näitab piiratud arvu
  (`[i/10]`, mitte `[i/825]`).
- **Vastavusaudit ja k-anonüümsuse reegli järgimine kõikjal (29.12.2026).**
  Kogu projekti läbivaatus leidis kolm kohta, kus avaldati alla k-anonüümsuse
  künnise jäävaid isikute arve, kuigi `OIGUSLIK-ANALUUS.md` seda keelas:
  1. `state/roster-baseline.tsv` sisaldas 482 alla künnise jäävat arvu (nt 3, 4,
     11 – sealhulgas julgeolekuüksuste väikeüksused) → uus
     `detect_isikkooseis.publishable_roster_count()` maskeerib 1 … künnis−1
     (baasfailis jääb väli tühjaks; `classify` loeb sellise rea
     võrreldamatuks); maskeeritud ka olemasolev baasfail;
  2. registris oli 6 enne künniste kehtestamist (17.12.2026) loodud kirjet alla
     künnise (5 alla `K_ANONYMITY`, neist 3 julgeolekuüksuse alla
     `SECURITY_MIN_ROSTER`; +1 julgeolekuüksus 5 → 5) → eemaldati registrist
     tagasiulatuvalt ja rendati väljundid uuesti (nädalakokkuvõttest W52
     eemaldati vastav rida);
  3. „Kahtlased tuvastused“ tabelis/`hoiatused`-objektis olid künnisealused
     arvud → maskeeritud (kuvatakse „—“).
  Lisatud on **`tests/test_compliance.py`**, mis kontrollib igal push'il, et
  register, `hoiatused`, baasfail, ajajoon, avalik ajajoon ja nädalakokkuvõtted
  ei sisalda ühtegi künnisealust arvu. `OIGUSLIK-ANALUUS.md` täiendati kogu
  projekti auditiga (uued peatükid 3.5–3.9, 5.8–5.9, 8 p 12–13, muudatuste logi).
- **Nädalakokkuvõtte Issue suhteline link (404).** `weekly-digest.yml` postitas
  `exports/weekly-digest.md` sisu muutmata kujul Issue kehana, kus GitHub
  lahendab suhtelise linki URL-i tee suhtes – seega
  `[ISIKKOOSEIS-MUUDATUSED.md](../ISIKKOOSEIS-MUUDATUSED.md)` oli Issue'is
  katki (nii ka „Nädala kokkuvõte — 28.12.2026” puhul). Lisatud
  `weekly_digest.absolutize_links()` + CLI `--issue-out` (suhtelised lingid →
  `https://github.com/<repo>/blob/main/...`), kasutavad nii
  `weekly-digest.yml` (Issue) kui ka `monthly-release.yml` (Release-kirjeldus).
  Repo-failides (`exports/weekly-digest.md`, `digests/*.md`) jäävad suhtelised
  lingid muutmata, sest need on repo sees õiged.
- **Isikkooseisu kumulatiivse ajaloo kadu 27.12.2026 (taastatud).**
  `exports/roster-muudatused.json` kirjutasid kaks töövoogu (detect-isikkooseis
  ja backfill-timeline) ERINEVA JSON-vorminguga (`indent=2` vs `indent=1`).
  Kui backfill 27.12 kell 11:32 sama faili muutis, liitis detect'i commit'i
  `git rebase -X theirs` faili **rida-rea haabul** → tulemus oli katkine
  (1,8 kB, vigane JSON). Järgmine detect'i jooks (13:41) tegi
  `load_history`-s „vigase faili varukoopia + jätka tühjalt" → salvestas
  `items: []` ja **kustutas 162 ajaloosõnet**. Tagajärg: tühjenesid
  `ISIKKOOSEIS-MUUDATUSED.md`, `exports/roster-muudatused.{json,xml,csv}`,
  `exports/feed.json` ja valdkondlikud RSS-voogud; katki läksid nädalakokkuvõtte
  `#muudatus/<id>` lingid. Parandused:
  - `detect_isikkooseis.load_history()` ei nulli enam ajalugu: vigase faili
    korral peatub selge `::error::`-iga ja jätab faili puutumata;
  - `backfill_structure.py` kirjutab ajaloo `detect.save_history()`-ga (sama
    `indent=2`), enam ei teki tervet faili katvat formaadikonflikti;
  - kõigi kolme commit-sammu rebase-tsüklid salvestavad genereeritud väljundid
    enne `git rebase`'i ja kirjutavad need pärast muutmata kujul tagasi ning
    valideerivad kõik `exports/*.json` / `state/*.json` enne pushi;
  - ajalugu taastati (162 vana + 17 uut = 179 kirjet) ja kõik väljundid
    genereeriti uuesti; katkised `#muudatus/`-lingid on jälle terved.
- **Vale „0% õnnestumisega jooks” hoiatus (Issue #9).** Tõrkejooksu loendurid
  (`archive.sh` `Tähelepanu`, `dead-links-alert.yml` `wayback-blocked` Issue,
  `weekly_digest.py`) lugesid iga jooksu, kus `success = 0`, tõrkejooksuks.
  Päeva lõpus jääb järjekorda aga vaid üksikud kangekaelsed lehed (nt 8 URL-i
  825-st): nende 0/8 on ootuspärane jääkkordus ja täitis loenduri valehäiretega
  (12-16…12-19 ja 12-27 0/8 jooksud → „7/9 arhiveerimisjooksu ebaõnnestus
  täielikult”). Nüüd loetakse tõrkejooksuks ainult jooks, mis katab arvestatava
  osa nimekirjast (`zero_run_min_total`: ≥ 10% nimekirjast, kuid mitte alla 25
  katse) ja on viimase 30 päeva sees. `archive.sh` sai testitava abifunktsiooni
  `zero_run_min_total`; `weekly_digest.py` sama künnise ja uue testimise.
- **Isikkooseisu tuvastuse valehäire väikese valimiga.** `detect_isikkooseis.py`
  `_emit_health_warnings` hoiatas „ebaõnnestus suur osa lehtedest (2/2 tõrkus)”,
  kui päeva lõpus jäi järele vaid 2 lehte (754 oli juba kontrollitud). Lisatud
  `HEALTH_MIN_SAMPLE = 10` – alla selle ei ole valim informatiivne.
- **SonarCloud S5443 (avalikult kirjutatav kataloog).** `watchdog.py` luges
  `gh run list` väljundi vaikimisi `/tmp/runs.json`-ist (maailma kirjutatav
  kataloog, ründaja saab faili ette panna). `RUNS_JSON` on nüüd kohustuslik ja
  `schedule-watchdog.yml` kirjutab selle runneri privaatsesse `$RUNNER_TEMP`
  kataloogi.
- **SonarCloud `new_coverage` künnis (18,1% < 80%).** `sonarcloud.yml` mõõtis
  katvust vaid kolmes moodulis – uued failid (nt `watchdog.py`) jäid katvuseta.
  Moodulite loend ühtlustati `test.yml`-iga (sama loend, mida katvustest juba
  mõõdab).
- **Ajakava järelevalve: `stale-run` Issue ei sulgunud automaatselt.** Sulgeva
  sammu tingimus nõudis `active == '0'` (ühtegi käimasolevat/järjekorras jooksu),
  kuid ajakava + väline ajastaja hoiavad jooksusid pidevalt (active 1–2) – seega
  jäi hoiatus-Issue avatuks ka siis, kui andmed olid värsked ja viimane lõpetatud
  jooks õnnestus. Tingimus on nüüd `data_stale == '0' && last_conclusion ==
  'success'` (ilma `active` nõudeta), nii et Issue suletakse järgmisel
  järelevalvejooksul automaatselt.
- **Arhiveerimise loendurid (2026-12-26):** `archive.sh` taastamiskatse
  (`RETRY_ONCE`) kutsus `record_result` uuesti ilma eelmise katse panust
  tühistamata → sama URL loendati kaks korda. Tagajärg: `FAILED`/`QUEUED`
  koondloendurid ja `URL_STATS` (eluea õnnestumine) topeltkasvasid ning
  „viimase jooksu õnnestumine" ja STATUS.md KPI-d olid valed (nt 9 unikaalset
  ebaõnnestunud lehte kuvati 18-na, PCT 91% vs tegelik ~96%). Lisatud
  `url_stats_undo` ja retry tühistab eelmise katse nii loenduris kui
  URL_STATS-is.
- **Valdkondlikud RSS-voogud (www-alias):** `read_status_lookup` tagastab nüüd
  ka `www.`-ta normaliseeritud URL-i aliase. Vana ajakirje URL, mis erineb
  `snapshots.csv` omast (nt `https://fin.ee/kontakt` vs
  `https://www.fin.ee/kontakt`), ei jäänud enam valdkondlikust voost välja
  (varasemalt 84+76=160 kirjet 161-st, nüüd 161/161).
- **Testide kõrvalmõju:** `tests/test_build_api.py` `test_main_writes_outputs`
  ei andnud `--trend-state`/`--watchlist-log` temp-radasid, mistõttu test
  kirjutas üle reaalse `state/archive-trend.tsv`. Nüüd kasutab temp-faile.
- **Isikkooseisu tuvastus:**
  - `roster_extract.py`: uus struktuuritasand **`tier_ametnik`** – politsei.ee ja
    rescue.ee kontaktilehtede `/ametnik/<nimi.slug>` lingid (varem tuvastati
    neil lehtedel 0–2 isikut, tegelikult 10–26). Masinloetavates allikates
    lubatakse nüüd ka 4–5-osalisi nimesid (`clean_name(max_tokens=5)`).
  - `roster_extract.py`: e-posti ankru tasand ei lisa enam nime külge osakonna/
    programmi nime („Ave Perve Finants” → „Ave Perve”).
  - `detect_isikkooseis.py`: RSS- ja JSON-voo kirje **põhilink viib Waybacki
    arhiveeritud koopiale** (mitte originaallehele) – feed-lugeja eelvaatepäring
    ei lähe originaalserveri vastu; originaal-link jääb kirjeldusse.
- **Arhiveerimise töökindlus (GitHub Actions):**
  - `archive.sh`: `MAX_RUNTIME` 20000 → **18000 s** (5 h), jobi limiit 330 min;
    olek kirjutatakse **kontrollpunktina iga 30 min** (`CHECKPOINT_INTERVAL`).
  - `verify_snapshots.py` tõsteti arhiveerimise kriitiliselt teelt eraldi töövoo
    jobi **`verify-snapshots`** (best-effort, `continue-on-error`); vahemälu
    salvestatakse jooksvalt iga 25 kontrolli järel.
  - `archive` ja `detect-isikkooseis` commit-sammud käivituvad ka `cancelled()`
    korral; detect commit kasutab `git add -A`, mis katab ka valdkondlikud
    RSS-vood (`exports/roster-*.xml`).
  - Pärast bot-commit'i käivitatakse **GitHub Pages deploy eraldi
    `workflow_dispatch`-iga** (`gh workflow run pages.yml`), sest
    `GITHUB_TOKEN`-iga push ei käivita uusi töövooge (varem ei uuenenud
    veebivaade pärast 21.12).
- **Veebivaade (`site/index.html`):** **Asutused** vahekaardil on klikitavad
  kõik asutused (ka need, kellel isikkooseisu muudatusi pole – vaade avaneb
  `asutused.json`-ist) ja **Sündmused** vahekaardil viib kirje pealkiri Waybacki
  ajalukku (`parseAtom` loeb nüüd Atom `<link>`-i). Parandatud ka vahekaartide
  ühendus: `wire()` registreeris varem ainult kolm vahekaarti, mistõttu
  **Sündmused** ja **Asutused** nupud ei reageerinud klikile. Võrdlusaknas on
  nüüd kummagi paneeli peal **laadimisindikaator** („Laen…”) ja **eraldi
  uuestilaadimise nupud** („↻ Laadi „enne” uuesti” / „↻ Laadi „pärast” uuesti”) –
  saab laadida ainult ühe paneeli, mitte mõlemat korraga.
- **README:** lisatud märge kavandatava küberturvalisuse ja IT ministeeriumi
  kohta (detsember 2026; ei kujuta endast kinnitatud ametlikku fakti).
- **Testid:** +5 uut ühikutesti; kokku 338.

- **Isikkooseisu muudatuste järjekord** – `ISIKKOOSEIS-MUUDATUSED.md` ja
  `roster-muudatused.xml` järjestatakse nüüd sündmuse aja (`snapshot_parast_iso`)
  järgi, mitte tuvastusaja järgi: varem olid osa kirjeid kuupäevatabelis vales kohas.
- **RSS-i `pubDate`** on sündmuse aeg, mitte tuvastusaeg (tuvastus lisatakse
  kirjeldusse ainult siis, kui see erineb päevast).
- **RSS-i kanali metaandmed** – lisatud `pubDate`, `ttl`, `managingEditor`,
  `copyright`, `generator`, `docs` ja kanalitasandi kategooriad; kirje pealkiri
  sisaldab nüüd kuupäeva ja muutuse suurust (`20.12.2026 · Viljandi Linnavalitsus:
  koosseis 76 → 75 (−1)`), kirjetel on teine kategooria (`muutus:koosseis` /
  `muutus:ametikohad`) filtreerimiseks.
- **STATUS.md** – olekute legend, valdkondade kiirviited ja ankrud, ISO-UTC
  genereerimisaeg ning masinloetavate eksportide lingid kiirtööriistade tabelis.
- **GitHub Actionsi minutid** – `sonarcloud.yml` ja `test.yml` ei käivitu enam
  automaatsete andmecommitide peale (`paths-ignore`), mis säästab kuni 6
  SonarCloudi analüüsi päevas.
- **GitHub Pages deploy** käivitub nüüd ka ekspordifailide muutumisel (varem ainult
  `site/**` muutumisel).

- **`archive.sh` HTML/XML eskeipimine** – `html_escape` ja `xml_escape` ei
  maskeerinud `<`, `>`, `"` ega `'` õigesti (bash'i `${var//&/&lt;}` tõlgendas
  `&` asenduses „sobiva osa" asemel); nüüd kasutatakse `\&`, mistõttu väljund
  on korrektne HTML/XML (nt `<` → `&lt;`).
- **`roster_extract.py` faili sulgemine** – `extract()` avas faili ilma seda
  sulgemata (ResourceWarning); nüüd kasutab kontekstihaldurit.
- **Veebipuu orvukategooria „Avaliku sektori asutused“** – `site/index.html`
  normaliseerib URL-e (`www.` eesliide, päringuosa) ja seob arhiivikirjed
  `master.txt` alagruppidega ka nime järgi; varasemad 7 orbu (Õiguskantsler,
  Rahandusministeerium, Päästeamet, ELVL, Lennuakadeemia, Lõuna-Eesti Haigla,
  Hiiumaa Haigla) kuvatakse nüüd õigetes alagruppides (0 orbu).
- **RSS `<description>`** saadeti varem topelt-eskeituna (feed-lugeja näitas
  tooreid HTML-silte). Nüüd on kirjeldus päris HTML, dünaamilised väärtused
  (nimed, URL-id) eskeitakse eraldi.
- **Kahtlaste tuvastuste kuhjumine** – `KAHTLANE` kanded ei lähe enam
  kumulatiivsesse ajalukku (iga jooks oleks lisanud uue kirje uue snapshoti
  ajatempliga); alles jääb ainult viimane seis URL-i kohta (`hoiatused`).
- **Rikutud ajaloo kaitse** – kui `roster-muudatused.json` on vigane, tehakse
  sellest varukoopia (`.corrupt`) ega kirjutata ajalugu vaikselt üle.
- **URL-i fragment** (`#...`) eemaldatakse CDX päringust ja toorlaadimisest,
  et fragmendiga lehed (nt Eesti Kunstimuuseum) leiaksid eelmise hetktõmmise.
- **Prügikoristuse kaitse** – baseline'i ei tühjendata, kui `snapshots.csv` on
  tühi/vigane.
- **Vigaste kuupäevade kaitse** – `safe_parse_utc()` ei lase käsitsi rikutud/
  pärandajaloo vigasel kuupäeval tervet renderdamist kokku kukkuda.
- **Pakkimisviiside tugi** – lisaks gzip-ile toetatakse ka zlib/deflate'i ning
  tuvastatakse Waybacki „temporarily unavailable" vealehed.
- **Hoiatuskirjete prügikoristus** – ka `hoiatused` kirjetest eemaldatakse URL-id,
  mida enam ei jälgita.
- **Isikkooseisu tuvastus on nüüd omaette job** – `detect_isikkooseis.py`
  jookseb töövoos eraldiseisva `detect-isikkooseis` jobina (mitte enam
  `archive` jobi sammuna), nii et aeglane võrk ega tuvastuse ebaõnnestumine ei
  tarbi enam arhiveerimisjobi 350-minutilist eelarvet ega takista
  arhiveerimistulemuste commit'imist. Job laeb enne tuvastust haru värskeima
  tipu (sh arhiveerimisjobi värske `exports/snapshots.csv`) ning `timeout 1800`
  koos `continue-on-error`-ga tagab, et tuvastus jääb parimal juhul tehtavaks
  ja osalised tulemused commititakse ikkagi.
- **Tuvastus ei lõhu enam arhiveerimistöövoo tulemust** – `detect-isikkooseis`
  jobil on nii sammu- kui jobi-taseme `continue-on-error: true`: isegi kui
  tuvastus või selle commit/push ebaõnnestub, jääb töövoo lõpptulemus
  roheliseks (arhiveerimine on ju õnnestunud) ning `schedule-watchdog` ei
  hakanud valesti „arhiveerimine ebaõnnestus" hoiatust näitama.
- **Tuvastus loeb alati värskeimat andmestikku** – lisaks `checkout` `ref`-ile
  teeb `detect-isikkooseis` job veel eraldi `git fetch` + `git reset --hard`
  haru tippu, nii et arhiveerimisjobi just pushitud `exports/snapshots.csv`
  ei jääks (harvaesineva viite hilinemise tõttu) vanaks.
- **Aatomi(järgne) failikirjutus tuvastuses** – `ISIKKOOSEIS-MUUDATUSED.md` ja
  `exports/roster-muudatused.xml` kirjutatakse nüüd esmalt `.tmp`-faili ja
  vahetatakse `os.replace`-ga kohale (nagu baseline ja JSON juba varem), nii
  et `timeout 1800` SIGTERM ei jäta maha poolikuid faile, mida commit-etapp
  pimedalt pushiks.
- **Tuvastuse ootamatu vea kaitse** – `detect_isikkooseis.py` peamine lõim
  püüab nüüd ootamatu erindi, trükib jälje + GitHub Actionsi `::error::`
  annotatsiooni ning väljub nullist erineva koodiga (osalised, juba
  aatomiliselt kirjutatud tulemused commititakse töövoos ikkagi).
- **Järelevalve ei kirjuta STATUS.md-i arhiveerimisjooksu ajal** –
  `schedule-watchdog.yml` jätab hoiatusriba commit'i vahele, kui arhiveerimis-
  jooks parasjagu käib, vältides kahe töövoo rebase-konflikti samal
  `STATUS.md` failil; riba kirjutatakse järgmisel tunnijooksul lõpliku seisu järgi.
- **Artefaktid varundatakse ka katkestatud jooksu korral** – mõlema jobi
  `upload-artifact` käivitub nüüd `failure()` **või** `cancelled()` korral,
  nii et 350-minutilise timeout'i (või käsitsi katkestamise) tõttu pooleli
  jäänud jooksu tulemused ei kao enam jäädavalt.

### Turvalisus

- **`pr_url_check.py`: argument injection kaitse** (SonarCloud
  `pythonsecurity:S8705`, High). Varem läks PR-i baasharu nimi (`--base`) ja
  failinimed otse `git diff` käsule. SonarCloudi taint-analüüs ei loe
  regulaaravaldisega valideerimist „puhastajaks”, seega muudeti disaini nii, et
  **kasutaja sisend ei jõua üldse `subprocess`-i argumentideni**:
  1. lubatud ref-nimed (`HEAD`, `main`, `master`, `origin/main`, `origin/master`)
     on **konstandid** (`REF_LITERALS`) – käsule antakse tabelist saadud literaal,
     mitte parameeter; tundmatu ref → tühi tulemus, käsku ei käivitata;
  2. lubatud failinimed on samuti konstandid (`SAFE_FILES`: `master.txt`,
     `community.txt`) ja kontrollitakse, et fail on kettal olemas;
  3. `git diff` saab lisaks ainult `git rev-parse`/`merge-base` väljundit
     (valideeritud hex-SHA, `SHA_RE`) pärast `--` eraldajat.
  Rea `subprocess.run` juures on lisaks `# NOSONAR` koos põhjendusega (kaitse on
  disaini tasemel). Lisatud 7 testi (sh päris git-hoidlaga).

- **k-anonüümsus ja julgeoleku-/jõustruktuuride väikeüksuste välistamine**
  isikkooseisu tuvastuses (`detect_isikkooseis.py`). Lahter avaldatakse nüüd
  ainult siis, kui nii „enne" kui „pärast" sisaldavad vähemalt
  `K_ANONYMITY = 5` isikut; julgeoleku-/jõustruktuuride alarühmad
  (`Jõustruktuurid ja staabid`, `Politsei`, `Pääste`) jäetakse vaikimisi
  võrdlusest ja avaldamisest välja kõrgema lävega `SECURITY_MIN_ROSTER = 15`.
  See välistab kaudse isikute tuvastamise väikestes üksustes ja vähendab
  operatiivse personaliinfo avalikuks tuleku riski. Dokumentatsioon on
  ajakohastatud (README, OIGUSLIK-ANALUUS.md, wiki).

## [1.1.0] - 2026-12-09

### Lisatud

- **Ajakava järelevalve töövoog** `.github/workflows/schedule-watchdog.yml`.
  GitHub Actionsi `schedule` on dokumenteeritult "best effort": kõrge koormuse
  ajal jooksud hilinevad või jäävad sootuks vahele, ilma et maha jääks
  ebaõnnestunud jooksu. Uus töövoog töötab iga tund (minut 23) ja arvutab
  viimase arhiveerimistegevuse vanuse kahest allikast (GitHubi API viimase
  jooksu loomise aeg + `state/archive-history.tsv` viimane lõpetamisaeg). Kui
  vanus ületab künnise (vaikimisi 13 h) ja ükski jooks ei ole käimas, käivitab
  see `archive-snapshot.yml`-i `workflow_dispatch`-iga (`permissions: actions:
  write` – GITHUB_TOKEN-iga dispatch on lubatud), avab sildiga `stale-run`
  Issue ning kirjutab `STATUS.md`-i nähtava hoiatusriba. Värske jooksu
  lõppedes suletakse Issue ja hoiatusriba eemaldatakse automaatselt.
  Kaitse tõrketsükli vastu: kui viimane lõpetatud jooks ebaõnnestus vähem kui
  6 tunni eest, automaatset korduskäivitust ei tehta (Issue ja `STATUS.md`
  hoiatusriba jäävad püsima, kuni jooks õnnestub). Eristatakse kahte vanust:
  *tegevuse vanus* (viimase jooksu loomine või lõpetamine) annab
  dispatch-otsuse, *andmete vanus* (ainult viimane lõpetatud jooks) hoiab
  hoiatusriba ja Issue avatuna kogu 4–5-tunnise jooksu vältel – muidu kaoks
  hoiatus hetkel, kui uus jooks alles töötab ja andmed on ikka veel vanad.
  Issue suletakse alles siis, kui jooks on lõppenud, õnnestunud ja andmed
  värsked. Testitav käsitsi (`workflow_dispatch` + valikuline
  `stale_after_hours`).
- `archive.sh` uued seadistusmuutujad `SCHEDULE_MINUTE_UTC` (vaikimisi `17`) ja
  `SCHEDULE_HOURS_UTC` (vaikimisi `2,14`) – ajakava ainus tõeallikas skripti
  jaoks, millest tuletatakse `next_check_epoch`, `STATUS.md` tekst ja
  `exports/status.json` (`next_check_eest`).
- `STATUS.md`-i hoiatusriba märgised (`<!-- ALGUS: ajakava hoiatus ... -->` /
  `<!-- LÕPP: ajakava hoiatus -->`), mille vahele järelevalvetöövoog kirjutab
  hoiatuse; iga uus jooks kirjutab ploki tühjaks.
- `lint.yml`-i uus samm „Ajakava kokkulangevuse kontroll“: cron
  `archive-snapshot.yml`-s peab kattuma `archive.sh` väärtustega
  `SCHEDULE_MINUTE_UTC` / `SCHEDULE_HOURS_UTC`, hoiatab kui minut on `0`
  (GitHubi kõrge koormuse aeg) ning kontrollib, et järelevalvetöövoog on olemas.
- `CHANGELOG.md` (Keep a Changelog 1.1.0 + SemVer 2.0.0) kogu senise töö kirjeldamiseks.
- Autori tagasihoidlik äramärkimine standardsetes kohtades: `LICENSE`
  (autoriõiguse rida), `README.md` (Autor ja litsents) ja käsiraamatu leht
  `wiki/Metoodika-ja-piirangud.md` (sõltumatuse jaotis).
- `archive.sh` lehe kaupa õnnestumise arvestus: uus olekufail
  `state/archive-url-stats.tsv` (iga lehe õnnestunud katsed / katsed eluea
  jooksul; järjekorda jäänuid ei loeta katseks). `STATUS.md` „Kogu arhiiv
  valdkondade kaupa“ tabelisse ja `exports/snapshots.csv`-sse lisati veerg
  „Õnnestumine“ (protsent + `ok/katseid`), et iga lehe töökindlus oleks eraldi
  ülevaatlikult näha. Arvestus algab puhtalt lehelt (0/0) — varasemat lehe
  kaupa ajalugu ei rekonstrueerita, vaid see täitub edaspidi iga jooksu järel.

### Muudetud

- `README.md`: **töövoo käivitumise viide** on nüüd esile tõstetud – `IMPORTANT`
  plokk koos otselingiga GitHub Actions'i jooksude lehele, eraldi jaotis
  „Kus näen, millal töövoog käivitub?“ (jooksude ajatemplid ja kestus, järgmine
  kontroll `STATUS.md`-s ja `exports/status.json`-s `next_check_eest`, kõik
  töövood korraga, värskuse/vahelejäämise signaalid) ning vastav rida ka
  kiirligipääsu tabelis. Selgitati ka, et 3,5–5-tunnise jooksu ajal on
  `STATUS.md` paratamatult eelmise jooksu seisuga.
- `README.md`: **`STATUS.md` viide on selgem** – pealkirja all `IMPORTANT`
  plokk („Vaata tulemust“), kiirligipääsus „👉 Ava STATUS.md →“ ning
  repositooriumi ülesehituses esimene rida on nüüd rasvases kirjas
  „Peamine tulemusleht“. Lisandus ka `.github/workflows/` rida koos linkidega
  arhiveerimise ja järelevalve jooksude lehtedele.
- **Arhiveerimise ajakava nihutati täistunnilt ära: `0 3,15 * * *` → `17 2,14 * * *`**
  (Eestis 04:17 ja 16:17 EET). Põhjus: 2026-12-08 seisuga oli ~8 oodatud
  ajastatud jooksust toimunud ainult üks (ja seegi 80 minutit hiljem) – GitHub
  dokumenteerib täistunni alguse kõrge koormuse ajana, mil `schedule`-jooksud
  hilinevad või jäävad vahele. Uued ajad on kajastatud ka `README.md`-s,
  `wiki/Metoodika-ja-piirangud.md`-s ja `wiki/Kogutavad-andmed-ja-kasutusjuhud.md`-s.
- `archive.sh` ei sisalda enam kõvakodeeritud kellaaegu: `next_check_epoch()`
  ja `STATUS.md` (tehniline tabel + jaluse tekst) kasutavad nüüd
  `SCHEDULE_MINUTE_UTC` / `SCHEDULE_HOURS_UTC` väärtusi, mis kuvatakse nii UTC
  kui Eesti aja järgi. Varem juhtus, et aruanne ja `exports/status.json`
  näitasid juba muudetud cron'i puhul vana „järgmine kontroll“ aega.
- Käsiraamatu kataloog `docs/wiki/` nimetati ümber `wiki/`-ks; viited
  `README.md`-s, `CONTRIBUTING.md`-s, `lint.yml`-s ja `wiki-sync.yml`-s uuendati.
- `CONTRIBUTING.md` kirjutati ümber nii, et see kajastab mõlemat
  panustamisteekonda (veebivorm `lisa-url.yml` ilma Gitita + Pull Request faili
  `community.txt`), valikulist `URL # Asutuse nimi` vormingut,
  `bash dedupe.sh --check` käsku, `lint.yml` reegleid ja `wiki/` muutmist.
- `SECURITY.md` õiguste kirjeldus viidi vastavusse töövooga (`contents: write`
  + `issues: write`) ja täpsustati aegunud linkide automaatset käsitlust.
- `STATUS.md` (automaatselt genereeritav aruanne) aegunud tehnilised viited
  parandati: `juhuslik (shuf)` → vanim-enne + juhuslik nihe (LRU) ning
  `archive-state.tsv` → `state/archive-state.tsv`.
- `archive.sh` aruandlus: `STATUS.md` „Kogu arhiiv valdkondade kaupa“ osas
  rühmitatakse lingid nüüd sektsiooni sees olevate alarühmade kaupa (`# Pealkiri`
  read `# ===== Sektsioon =====` blokkides) ja kuvatakse `#### Alarühm`
  pealkirjade all, säilitades linkide faili ilmumisjärjekorra.
- `archive.sh` läbilaske vaikeväärtusi suurendati: autenditud `DELAY` 15 → 8 s,
  `STATUS_POLL_INTERVAL` 15 → 10 s ning `MAX_RUNTIME` 18000 → 20000 s
  (≈ 5 h 33 min), et 262 lingi nimekiri mahuks ühte jooksu.

### Parandatud

- Sõnastus ühtlustati üle kogu projekti: `dublikaat` → `duplikaat`.
- GFM-i sisukorra ankur `STATUS.md` mallis: `#️-tehniline-info-ja-arendajatele`
  → `#tehniline-info-ja-arendajatele` (emotikoni variatsioonivalija eemaldatud).
- `archive.sh` ShellChecki hoiatused (SC2155, SC2034, SC1111) kõrvaldati –
  skript läbib nüüd `shellcheck --severity=warning` null veaga.
- Aegunud `shuf`-viited eemaldati (skript ei kasuta seda enam; juhuslikkuse
  annab `RANDOM`-põhine nihe).
- `archive.sh` JSON-validatsioon: `jq -e empty` → `jq empty` (autenditud
  `POST /save` ja `status`-API vastuste tuvastamine ei jäänud enam bash 5.x-is
  valesti „vigaseks JSON-iks").
- `archive.sh` assotsiatiivse massiivi `unset` topeltjutumärgid: üksikjutumärgid
  koos `shopt -s assoc_expand_once`-ga ei eemaldanud bash 5.2-s võtit; nüüd
  eemalduvad surnud/taastatud linkide olekud korrektselt.
- `archive.sh` aktiivsete linkide elutsükkel: automaatselt peatatud link
  eemaldatakse `ACTIVE_URLS`-ist, taastatud link kantakse sinna tagasi ning
  peatatud linkide viimane edukas koopia säilib aruannetes.
- `.github/workflows/lint.yml` sisseehitatud skriptid läbivad nüüd ka
  `actionlint`/ShellChecki info-tasemel: parandati Python heredoc'i taane,
  `echo`→`printf` ning ohtlike märkide kontroll (regex-põhine).

### Eemaldatud

- `shuf` sõltuvuskontroll `archive.sh`-st ja sõltuvuste loetelust `README.md`-s.

## [1.0.0] - 2026-12-07

Tootmisvalmis autonoomne arhiveerija: kataloogistruktuur, masinloetavad
ekspordid, kogukonnale ja ajakirjanikele suunatud käsiraamat ning töökindel
tõrketöötlus.

### Lisatud

- Kataloogistruktuur `state/` (masinloetavad olekufailid) ja `exports/`
  (kogukonna/ajakirjanduse ekspordid).
- Ekspordifailid: `exports/snapshots.csv` (UTF-8 koos BOM-iga, Exceli-valmis),
  `exports/events.xml` (RFC 4287 Atom voog) ja `exports/status.json`
  (masinloetav koondseis).
- 7-leheline Wiki käsiraamat kataloogis `docs/wiki/` ning sünkroonimistöövoog
  `.github/workflows/wiki-sync.yml`.
- Veebivorm `.github/ISSUE_TEMPLATE/lisa-url.yml` uute lehtede soovitamiseks
  ilma Gitita.
- `.github/workflows/dependabot-auto-merge.yml` (github-actions uuenduste
  automaatne kinnitamine ja squash-liitmine).
- `master.txt` inimloetavad `# Nimetus` sildid koos sektsioonipealkirjadega.
- Pehme ajapiirang `MAX_RUNTIME` (vaikimisi 18000 s = 5 h).
- Kaitselüliti `CIRCUIT_BREAKER_LIMIT` (vaikimisi 10 järjestikust taristuviga).
- HTTP 401 automaatne teavitus: aegunud Internet Archive'i võtmete korral avab
  töövoog sildiga `auth-expired` GitHubi teate.
- Ajaloofailid `state/archive-history.tsv`, `state/archive-monthly.tsv`,
  `state/archive-events.tsv` ja `state/archive-totals.json`.
- CI suitsutestid (`.github/workflows/lint.yml`): Bashi süntaks, ShellCheck,
  YAML-i valideerimine, nimekirjade ja Wiki lehtede kontroll, duplikaatide
  kontroll ning kuivkäivituse suitsutest.

### Muudetud

- `STATUS.md` kujundati ümber kogukonna- ja ajakirjandussõbralikuks
  armatuurlauaks: Eesti kohalik aeg (`EET`/`EEST`) + UTC, kategooriad,
  Mermaid trendigraafik ning Waybacki „Võrdle muudatusi“ lingid.
- `README.md` ja `CONTRIBUTING.md` uuendati.
- Töötlemisjärjekord: vanim-enne (LRU) + juhuslik nihe – `shuf` asendati
  numbrilise sortimise ja `RANDOM`-põhise nihkega.
- Adaptiivne `DELAY` (15 s autenditult / 30 s anonüümselt; 429 korral suureneb).
- Whitelist-põhine veaklassifikatsioon SPN2 `.status_ext` väärtuste järgi.
- JSON-parsimine `jq` abil (asendab `grep`/`sed`).
- Töövoog: `fetch-depth: 20` ja 3-kordne konflikti-ohutu rebase/push tsükkel
  koos rikkeartefakti varundamisega (säilitusaeg 7 päeva).

### Parandatud

- `dedupe.sh` failisisese duplikaadi andmekao viga: ühekäiguline töötlus ja
  `--check` režiim.
- `wait_for_status` seinakella ajalimiit ja ühesed tagastuskoodid.
- `POST /save` HTTP 200 JSON-vea ja `curl_rc != 0` käsitlus.
- Katkestatav `smart_sleep()` (SIGTERM/SIGINT) ning korrektne signaalikäsitlus.
- CRLF-, kaheksandarvu- ja `awk -v` vältimise vead.
- `retry_dead_links` ja zombie-kirjete puhastus olekufailides.
- `master.txt` `#kontakt` fragmendi ja duplikaat-ümbersuunamise käsitlus.
- Dokumentatsiooni ja linkide audit.

### Turvalisus

- Bashi assotsiatiivse massiivi Command Injection ja aritmeetilise süstimise
  kõrvaldamine (`assoc_expand_once`, üksikjutumärgid `unset`-is).
- `curl` API-võtmete edastamine `chmod 600` konfiguratsioonifailiga (`-K`).
- Range URL-i sisendivalideerimine (skeem, tühikud, ohtlikud märgid).
- Job'i taseme `permissions` iga töövoo jaoks.
- `workflow_dispatch` sisendite edastamine ainult `env:` kaudu (mitte
  vahetult käsureale).

### Eemaldatud

- Vanad juurkataloogi `archive-*.tsv` olekufailid (automaatne ränne `state/` alla).
- Vaikimisi `capture_all=1` lipp (nüüd valikuline `CAPTURE_ALL=1`, vaikimisi väljas).
- `grep`/`sed`-põhine JSON-parsimine.

## [0.1.0] - 2026-12-06

Esialgne seadistus.

### Lisatud

- `archive.sh` – Wayback Machine'i Save Page Now arhiveerimisskript.
- `.github/workflows/archive-snapshot.yml` – ajastatud arhiveerimistöövoog.
- Esimesed Eesti meediaväljaannete lingid.

[1.1.0]: https://github.com/accessone67/eesti-veebiarhiveerija/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/accessone67/eesti-veebiarhiveerija/compare/v0.1.0...v1.0.0
[0.1.0]: https://github.com/accessone67/eesti-veebiarhiveerija/releases/tag/v0.1.0
[Avaldamata]: https://github.com/accessone67/eesti-veebiarhiveerija/compare/v1.1.0...HEAD
