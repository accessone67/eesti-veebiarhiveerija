# Eesti veebiarhiveerija

[![Wayback arhiveerimine](https://github.com/accessone67/eesti-veebiarhiveerija/actions/workflows/archive-snapshot.yml/badge.svg)](https://github.com/accessone67/eesti-veebiarhiveerija/actions/workflows/archive-snapshot.yml)
[![Ajakava järelevalve](https://github.com/accessone67/eesti-veebiarhiveerija/actions/workflows/schedule-watchdog.yml/badge.svg)](https://github.com/accessone67/eesti-veebiarhiveerija/actions/workflows/schedule-watchdog.yml)
[![Lint ja kontroll](https://github.com/accessone67/eesti-veebiarhiveerija/actions/workflows/lint.yml/badge.svg)](https://github.com/accessone67/eesti-veebiarhiveerija/actions/workflows/lint.yml)
[![Testid](https://github.com/accessone67/eesti-veebiarhiveerija/actions/workflows/test.yml/badge.svg)](https://github.com/accessone67/eesti-veebiarhiveerija/actions/workflows/test.yml)
[![SonarQube kvaliteedivärav](https://sonarcloud.io/api/project_badges/measure?project=accessone67_eesti-veebiarhiveerija&metric=alert_status)](https://sonarcloud.io/summary/new_code?id=accessone67_eesti-veebiarhiveerija)

[![Arhiivi seis](https://img.shields.io/badge/arhiivi_seis-STATUS.md-informational)](STATUS.md)
[![Sisukord](https://img.shields.io/badge/sisukord-SISUKORD.md-informational)](SISUKORD.md)
[![Arhiivi seis (dünaamiline)](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/accessone67/eesti-veebiarhiveerija/main/exports/badge.json)](STATUS.md)
[![Isikkooseisu muudatused](https://img.shields.io/badge/isikkooseisu_muudatused-ISIKKOOSEIS--MUUDATUSED.md-informational)](ISIKKOOSEIS-MUUDATUSED.md)
[![Ametlikud teavitused](https://img.shields.io/badge/ametlikud_teavitused-TEAVITUSED.md-informational)](TEAVITUSED.md)
[![Autorluse tõend](https://img.shields.io/badge/autorluse_tõend-AUTORLUS.md-informational)](AUTORLUS.md)
[![Veebivaade](https://img.shields.io/badge/veebivaade-GitHub_Pages-blue)](https://accessone67.github.io/eesti-veebiarhiveerija/)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Autor](https://img.shields.io/badge/autor-accessone67-2563eb)](https://github.com/accessone67/accessone67)

**Eesti avaliku veebi automaatne arhiiv.** Projekt salvestab Eesti
meediaväljaannete ning avaliku sektori asutuste avalikult kättesaadavaid
kontakt- ja infolehti [Internet Archive'i Wayback Machine'i](https://web.archive.org/)
ning jätab igast lehest muutumatu, ajatembeldatud koopia. Kogu süsteem jookseb
täielikult **GitHub Actions'is** – eraldi serverit, kohalikku seadistust ega
käsitsi haldamist pole vaja.

> [!TIP]
> **Kõik genereeritud failid ja väljundid ühest kohast:** [**SISUKORD.md**](SISUKORD.md)
> – register, mis näitab, kus asub iga automaatselt uuenev fail ja vaade
> (`STATUS.md`, `ISIKKOOSEIS-MUUDATUSED.md`, nädalakokkuvõtted, API-ekspordid,
> veebivaade, töövood) ning kes neid uuendab.

> [!IMPORTANT]
> **Ametlikud teavitused asutustele.** Projekti seaduslikkuse läbipaistvuseks on
> projekti autor ametlikult teavitanud **Kaitsepolitseiametit** ja
> **Politsei- ja Piirivalveametit** projekti olemasolust ja toimimisest.
> Täielik ülevaade saadetud teavitustest: [**TEAVITUSED.md**](TEAVITUSED.md) ·
> õiguslik analüüs: [OIGUSLIK-ANALUUS.md](OIGUSLIK-ANALUUS.md).

> [!IMPORTANT]
> **Kavandatav küberturvalisuse ja IT ministeerium (seis: detsember 2026).**
> Lähtudes avalikus meedias kajastatust, Eesti riigi senistest sammudest ning minu
> enda arusaamast – millest olen eelnevalt teavitanud ka pädevaid julgeolekuasutusi –,
> on 2026. aasta detsembri seisuga Eesti Vabariigis kavandamisel uue, spetsiifiliselt
> küberturvalisuse ja infotehnoloogia valdkonnale keskenduva ministeeriumi loomine.
> Käesolev märge **ei kujuta endast kinnitatud ametlikku fakti**, vaid fikseerib minu
> avaliku info põhjal kujunenud arusaama 2026. aasta detsembri seisuga tulevikuarengute
> osas. Antud kontekstis soovin käesoleva repositooriumi abil tagada avaliku huvi ning
> läbipaistvuse põhimõttest lähtudes kõigile osapooltele ühese, selge ja kontrollitava
> ülevaate juba **enne vastavate struktuurimuudatuste ametlikku jõustumist**.

> 🌐 **Veebivaade:** ava [accessone67.github.io/eesti-veebiarhiveerija](https://accessone67.github.io/eesti-veebiarhiveerija/) —
> otsitav, filtreeritav ja jagatav ülevaade **viies vahekaardis** (**Arhiiv ·
> Muutused · Sündmused · Asutused · Statistika**):
>
> - **Otsing ja filtrid** – nimi, domeen või aadress; olek (🟢/🟡/🔴), valdkond ja
>   „👥 muutunud (7 p)” lüliti. Filter on **URL-is** (`?q=politsei&olek=…`), seega
>   on iga vaade jagatav lingina. Otsingutulemused tuuakse automaatselt nähtavale.
> - **Asutuse vaade** – klõpsa muudatuste vahekaardil asutuse nimel ja näed selle
>   asutuse kõiki muutusi ja arhiiviseisu ühes aknas (püsiv link `#asutus/<nimi>`,
>   asutuse aknas ka „🔗 Kopeeri asutuse link” nupp).
>   **Kõik asutused on klikitavad** ka **Asutused** vahekaardil (ka need, kellel
>   isikkooseisu muudatusi pole – vaade avaneb asutused.json registrist).
> - **Sündmused** – arhiivisündmused (ümbersuunamised, peatatud lingid, DNS-i
>   kadumised) on klikitavad ja viivad Waybacki ajaloo vaatesse.
> - **Muutuste vahekaart** – ajaline filter (24 h / 7 p / 30 p / kogu ajalugu / vaba
>   kuupäevavahemik), muutuse liik (👥 koosseis / 📋 ametikohad / 📅 sündmused) ja
>   otsing; iga kirje näitab suunda (📈 kasv · 📉 kahanemine · 🔁 vahetus);
>   vaatelüliti **☰ Kaardid / ▦ Tabel**.
> - **Statistika** – katvus valdkondade kaupa, enim jälgitud domeenid, maakondade
>   ülevaade, jooksude ajalugu (0% õnnestunud jooksud on eraldi esile tõstetud).
> - **Mugavus** – tume/hele režiim (järgib süsteemi eelistust, valik salvestatakse),
>   CSV- ja **JSON-eksport** praegustest filtreeritud tulemustest („⬇ CSV” ·
>   „⬇ JSON”), trükkimiseks kohandatud stiil, andmete värskuse indikaator (hoiatab,
>   kui andmed on üle 36 h vanad), klaviatuuriga navigeeritav puu ja ekraanilugeja
>   sildid; suurte tabelite puhul „Näita rohkem” (vaikimisi 200 rida).
> - **Globaalne otsing** – päises olev otsingväli otsib korraga lehti ja
>   isikkooseisu muudatusi (tulemustele klõpsates suunab õigele vahekaardile).
> - **Kopeeri viide (Markdown)** – iga muudatuse juures nupp „📋”, mis kopeerib
>   valmis viite (asutus, kuupäev, arhiveeritud koopia + originaalleht) – mõeldud
>   ajakirjanikule artiklisse kopeerimiseks.
> - **Kopeeri vaate link** – „🔗 Kopeeri vaate link” nupp igal vahekaardil
>   (kopeerib kehtivate filtritega URL-i, vaade on jagatav).
> - **Vaba kuupäevavahemik** – Muutused vahekaardil lisaks kiirvalikutele
>   (24 h / 7 p / 30 p / kogu ajalugu) ka „Alates” ja „Kuni” kuupäevaväljad.
> - **Valdkondlikud RSS-voogud saidil** – Muutused vahekaardi päises ja jaluses
>   lingid „RSS (riik)” ja „RSS (maakonnad)”
>   (`exports/roster-riik.xml`, `exports/roster-maakonnad.xml`).
> - **Andmed tulevad saidi enda artefaktist** (`site/data/`, kopeeritakse deploy
>   käigus) – kiire, sama-origin, ei sõltu `raw.githubusercontent.com`-ist; kui
>   kohalik koopia puudub, langetakse automaatselt raw-lingile. Kui `index.json`
>   on olemas, laetakse see 570 KB `snapshots.csv` asemel (~170 KB).
> - **Enne/pärast kõrvuti** – muudatuste kirjel nupp „🖼 Võrdle kõrvuti”, mis avab
>   kaks Wayback Machine'i koopiat kõrvuti (iframe'id) ja otselingid uude vahelehte.
>   Kummalgi paneelil on **laadimisindikaator** („Laen…”) ja **eraldi
>   uuestilaadimise nupp** oma paneeli päises („↻ Laadi „enne” uuesti” vasakul,
>   „↻ Laadi „pärast” uuesti” paremal) – saab laadida ainult ühe paneeli, mitte
>   mõlemat korraga.
> - **Lehe struktuurne vahe** – iga muudatuse juures näidatakse **ainult arve**
>   („📄 +3 rida · ✉️ +1 · ☎️ −1 · 🔗 +2 · 🖼 0”): lehe teksti, nimesid ega
>   aadresse ei kuvata. Vt ka `OIGUSLIK-ANALUUS.md` ptk 5.7.
>   Nupp „🔗 Sünkroonitud kerimine” (vaikimisi **sees**, valik jääb meelde) paneb
>   mõlemad lehed koos kerima; välja lülitatuna on kummalgi paneelil oma kerimisriba.
> - **Koosseisu ajajoon** – asutuse aknas ja statistikas väike trendigraafik (vt
>   `exports/koosseis-ajajoon.json`); aegrida koguneb iga arhiveerimisjooksuga.
> - **Muudatuste kuumakaart** – viimase 12 nädala aktiivsus päevade kaupa.
> - **Peatatud lingid (link rot)** – millised lehed on maas ja mis ajast.
> - **Kaks keelt** – `?lang=en` (või päise nupp „ET/EN”) vahetab liidese keele.
> - **PWA / offline** – `manifest.webmanifest` + `sw.js`: viimati laaditud andmed
>   jäävad kättesaadavaks ka võrguühenduseta.
> - **Soovitusvorm** – jaluses sisesta URL ja nimi, avaneb eeltäidetud GitHubi
>   issue-vorm uue lehe lisamiseks.
> - **Asutuste vahekaart** – sorteeritav register kõigist asutustest (muudatuste arv,
>   õnnestumine, viimane muudatus, ajajoone sparkline); klõps avab asutuse aken.
> - **Sündmuste vahekaart** – ümbersuunamised ja muud sündmused (`events.xml`),
>   nimekirja muudatused (lisandus/eemaldus) ja domeenid, mis ei resolvi.
> - **Tabelivaade** – lüliti „🌳 Puu / ▦ Tabel”; veerupealkirjast sorteerimine,
>   otsingufiltrid kehtivad mõlemale.
> - **Arhiivi kasv ajas** – graafik (jälgitavad lehed + peatatud lingid päevade
>   kaupa, `exports/trend.json`) ja saidi kvaliteediskoor (Lighthouse + axe).
> - **Otseteed ja jagamine** – `/` viib aktiivse vahekaardi otsinguvälja, `↓`/`↑`
>   tulemustes, `Esc` tühjendab; muudatusel „🔗” nupp, mis kopeerib püsilingi
>   (`#muudatus/<id>`); „🖨 Prindi”. Otsingutulemused on esile tõstetud (`<mark>`).
> - **Kontrollileht** – `kontrolli.html`: kuidas ise räsi ja allkirju kontrollida
>   (SHA-256 kalkulaator jookseb brauseris).
> - **Ilma JavaScriptita** – `<noscript>` plokk päris arvudega (genereeritakse
>   deploy ajal `build_api.py --prerender` abil).

## Miks see projekt?

- Veeb on püsimatu: lehti muudetakse, suletakse ja kustutatakse pidevalt
  (*link rot*). Ilma arhiveerimiseta kaoks suur osa avalikust infost jäädavalt.
- Projekt jätab avalikust teabest **sõltumatu, muutumatu ja ajatembeldatud
  jälje**, mida igaüks saab hiljem Wayback Machine'is kontrollida.
- See muudab avaliku sektori tegevuse **ajas jälgitavaks ja kontrollitavaks**
  ning hõlbustab ajakirjanduse, teadustöö ja kodanikukontrolli tööd.

## Kuidas see töötab lühidalt

1. Nimekirjad [`master.txt`](master.txt) ja [`community.txt`](community.txt)
   sisaldavad jälgitavaid URL-e.
2. Kolm korda ööpäevas (01:41, 09:41, 17:41 UTC) käivitab GitHub Actions
   töövoo, mis arhiveerib lehed Wayback Machine'i (kuni 10 lehte korraga lennus).
   Iga leht saab ööpäevas täpselt ühe koopia: jooks jätkab eelmise poolelijäänud
   tööst ("vanim-enne") ja lõpetab kohe, kui kõik lehed on 100% läbi proovitud.
3. Tulemus kirjutatakse avalikku seisulehte [`STATUS.md`](STATUS.md) ja
   masinloetavatesse ekspordifailidesse ([`exports/`](https://github.com/accessone67/eesti-veebiarhiveerija/tree/main/exports)).
4. Eraldi töövoo job **`verify-snapshots`** kontrollib hiljem
   [`verify_snapshots.py`](verify_snapshots.py)-ga, et kõik tehtud snapshotid on
   Wayback Machine'is endiselt olemas; kustutatud koopiad tuuakse `STATUS.md`-s
   eraldi välja (sektsioon „🚫 Waybackist kustutatud koopiad", ühe tsükli
   hilinemisega – kontroll on best-effort ega blokeeri arhiveerimise commit'i).

> [!IMPORTANT]
> **Vaata tulemust: [`STATUS.md`](STATUS.md)** – see on projekti peamine, iga
> arhiveerimisjooksu järel automaatselt uuenev seisuleht (iga lehe viimane
> koopia, õnnestumise %, muudatused ja hoiatused).
> **Jooksu käivitumist ja seisu näed:** [GitHub Actions → Wayback arhiveerimine](https://github.com/accessone67/eesti-veebiarhiveerija/actions/workflows/archive-snapshot.yml)
> (ajatemplid, kestus, logi).

## Sisukord

- [🗂️ SISUKORD.md – kõik genereeritud failid ja väljundid](SISUKORD.md)
- [Kiirligipääs (kogukonnale ja ajakirjanikele)](#kiirligipääs-kogukonnale-ja-ajakirjanikele)
- [Mis on Internet Archive?](#mis-on-internet-archive)
- [Mida see projekt arhiveerib](#mida-see-projekt-arhiveerib)
- [Eesmärk](#eesmärk)
- [Isikkooseisu muudatuste tuvastamine](#isikkooseisu-muudatuste-tuvastamine)
- [URL-ide lisamine](#url-ide-lisamine)
- [Kus näen, millal töövoog käivitub?](#kus-näen-millal-töövoog-käivitub)
- [Kuidas süsteem töötab ja töökindlus](#kuidas-süsteem-töötab-ja-töökindlus)
- [Repositooriumi ülesehitus](#repositooriumi-ülesehitus)
- [Õiguslik alus (Avaliku teabe seadus)](#õiguslik-alus-avaliku-teabe-seadus)
- [Turvalisus](#turvalisus)
- [Autor ja litsents](#autor-ja-litsents)

## Kiirligipääs (kogukonnale ja ajakirjanikele)

| Mida vajad? | Link |
|---|---|
| 🗂️ **Kõik genereeritud failid ja väljundid ühest kohast** | 👉 [**SISUKORD.md →**](SISUKORD.md) |
| ⚖️ **Õiguslik alus (Avaliku teabe seadus)** | [**OIGUSLIK-ANALUUS.md**](OIGUSLIK-ANALUUS.md) |
| 📜 **Ametlikud teavitused asutustele** | [**TEAVITUSED.md**](TEAVITUSED.md) |
| 🔏 **Autorluse tõend** | [**AUTORLUS.md**](AUTORLUS.md) |
| 📖 Käsiraamat ajakirjanikele ja kogukonnale | [Ava Wiki](https://github.com/accessone67/eesti-veebiarhiveerija/wiki) |
| 🟢 **Reaalajas arhiivi seis ja muudatused** | 👉 [**Ava STATUS.md →**](STATUS.md) · [kogu nimekiri valdkondade kaupa](arhiiv/) |
| ⏱️ **Kas töövoog jookseb praegu? Millal viimati käivitus?** | [GitHub Actions'i jooksud](https://github.com/accessone67/eesti-veebiarhiveerija/actions/workflows/archive-snapshot.yml) |
| 📊 Exceli-valmis tabel kõigist lehtedest | [snapshots.csv](https://raw.githubusercontent.com/accessone67/eesti-veebiarhiveerija/main/exports/snapshots.csv) |
| 🔔 Muudatuste RSS/Atom voog | [events.xml](https://raw.githubusercontent.com/accessone67/eesti-veebiarhiveerija/main/exports/events.xml) |
| 👥 Isikkooseisu muudatused | [ISIKKOOSEIS-MUUDATUSED.md](ISIKKOOSEIS-MUUDATUSED.md) · [RSS](https://raw.githubusercontent.com/accessone67/eesti-veebiarhiveerija/main/exports/roster-muudatused.xml) · [JSON Feed](https://raw.githubusercontent.com/accessone67/eesti-veebiarhiveerija/main/exports/feed.json) · [CSV](https://raw.githubusercontent.com/accessone67/eesti-veebiarhiveerija/main/exports/roster-muudatused.csv) |
| 🧾 **Avalik andme-API** (JSON) | [index.json](https://raw.githubusercontent.com/accessone67/eesti-veebiarhiveerija/main/exports/index.json) · [asutused.json](https://raw.githubusercontent.com/accessone67/eesti-veebiarhiveerija/main/exports/asutused.json) · [skeemid](schemas/) |
| 🗂️ Valdkondlikud RSS-voogud | [Riik](https://raw.githubusercontent.com/accessone67/eesti-veebiarhiveerija/main/exports/roster-riik.xml) · [Maakonnad](https://raw.githubusercontent.com/accessone67/eesti-veebiarhiveerija/main/exports/roster-maakonnad.xml) |
| 🗓️ **Nädala kokkuvõte** | [weekly-digest.md](exports/weekly-digest.md) · [kõigi perioodide arhiiv](digests/README.md) (`digests/2026-W52.md`, `digests/2026-12.md`, …) · [Issue'd](https://github.com/accessone67/eesti-veebiarhiveerija/issues?q=label%3Aweekly-digest) |
| ⏸️ Peatatud lingid (link rot) | [link-rot.json](https://raw.githubusercontent.com/accessone67/eesti-veebiarhiveerija/main/exports/link-rot.json) |
| 🗓️ **Kuukokkuvõte ja väljaanne** | [Väljaanded (Release'id)](https://github.com/accessone67/eesti-veebiarhiveerija/releases) · `exports/monthly-digest.md` (tekib iga kuu 1. kuupäeval) |
| 🗓️ **Aastakokkuvõte** | `exports/yearly-digest.md` (tekib 1. jaanuaril) · [arhiiv](digests/README.md) (`digests/2026.md`) · [Issue'd](https://github.com/accessone67/eesti-veebiarhiveerija/issues?q=label%3Ayearly-digest) |
| 🔍 **Kuidas ise kontrollida** | [kontrolli.html](https://accessone67.github.io/eesti-veebiarhiveerija/kontrolli.html) · [verify_autorsus.sh](verify_autorsus.sh) |
| 🌐 Domeenide DNS-seis | [dns-status.json](https://raw.githubusercontent.com/accessone67/eesti-veebiarhiveerija/main/exports/dns-status.json) |
| 📈 Aegread (kasv, link rot, jooksud) | [trend.json](https://raw.githubusercontent.com/accessone67/eesti-veebiarhiveerija/main/exports/trend.json) |
| 🪞 archive.today peegeldus | [archive-today.tsv](https://raw.githubusercontent.com/accessone67/eesti-veebiarhiveerija/main/exports/archive-today.tsv) (URL, viimane katse, HTTP-kood, olek) |
| ➕ Uue lehe soovitamise veebivorm | [Lisa uus veebileht](https://github.com/accessone67/eesti-veebiarhiveerija/issues/new?template=lisa-url.yml) |
| 🌐 **Otsitav veebivaade** | [Ava veebileht](https://accessone67.github.io/eesti-veebiarhiveerija/) |

> 💡 Veebivaade laeb andmed otse `main` haru ekspordifailidest, mistõttu on see
> alati värske. Esmakordseks kasutamiseks luba repositooriumi seadetes
> **Settings → Pages → Source: GitHub Actions** (töövoog `pages.yml` avaldab
> kausta `site/`).

## Avalik andme-API

Kõik ekspordid on staatilised JSON/CSV/XML-failid – piisab `GET`-päringust, autentimist
ega API-võtit ei ole. Sama sisu on saadaval ka GitHub Pages'i alt (sama-origin
veebivaatega): `https://accessone67.github.io/eesti-veebiarhiveerija/data/<fail>`.

| Fail | Sisu | Skeem |
|---|---|---|
| [`exports/index.json`](exports/index.json) | Kompaktne otsinguindeks kõigist lehtedest (~170 KB, lühivõtmed `n`, `f`, `h`, `o`, `t`, `pct`, `ts`) | [`schemas/index.schema.json`](schemas/index.schema.json) |
| [`exports/asutused.json`](exports/asutused.json) | Asutuste koond: olek, muutuste arv, koosseisu ajajoon | [`schemas/asutused.schema.json`](schemas/asutused.schema.json) |
| [`exports/roster-muudatused.json`](exports/roster-muudatused.json) | Isikkooseisu muudatuste kumulatiivne register | [`schemas/roster-muudatused.schema.json`](schemas/roster-muudatused.schema.json) |
| [`exports/status.json`](exports/status.json) | Arhiivi hetkeseis, viimane jooks, järgmine kontroll | [`schemas/status.schema.json`](schemas/status.schema.json) |
| [`exports/link-rot.json`](exports/link-rot.json) | Peatatud lingid koos peatamise ajaga | [`schemas/link-rot.schema.json`](schemas/link-rot.schema.json) |
| [`exports/feed.json`](exports/feed.json) | JSON Feed 1.1 muudatustest | [`schemas/feed.schema.json`](schemas/feed.schema.json) |
| [`exports/roster-<valdkond>.xml`](exports/) | Valdkondlikud RSS-voogud (`roster-riik.xml`, `roster-maakonnad.xml`) | – |
| [`exports/koosseis-ajajoon.json`](exports/koosseis-ajajoon.json) | Isikute arv ajas asutuse kohta (ainult k-anonüümsuse läve ületavad arvud) | [`schemas/koosseis-ajajoon.schema.json`](schemas/koosseis-ajajoon.schema.json) |
| [`exports/changes-by-day.json`](exports/changes-by-day.json) | Muudatuste arv päevade kaupa (kuumakaardi andmed API-le) | [`schemas/changes-by-day.schema.json`](schemas/changes-by-day.schema.json) |
| [`exports/trend.json`](exports/trend.json) | Aegread: lehtede arv valdkondade kaupa, peatatud lingid, jooksude õnnestumine | [`schemas/trend.schema.json`](schemas/trend.schema.json) |
| [`exports/summary.json`](exports/summary.json) | Koondarvud (märgiste ja noscript-vaate jaoks) | [`schemas/summary.schema.json`](schemas/summary.schema.json) |
| [`exports/badge.json`](exports/badge.json) | shields.io „endpoint” märgis (uueneb ise iga jooksuga) | [`schemas/badge.schema.json`](schemas/badge.schema.json) |
| [`exports/dns-status.json`](exports/dns-status.json) | Kas domeenid resolvivad (NXDOMAIN = kadunud domeen) | [`schemas/dns-status.schema.json`](schemas/dns-status.schema.json) |
| [`exports/watchlist.json`](exports/watchlist.json) | Nimekirja muudatused: lisandus/eemaldus | [`schemas/watchlist.schema.json`](schemas/watchlist.schema.json) |
| [`exports/snapshots.csv`](exports/snapshots.csv) | Kõigi lehtede hetkeseis: olek, ajatemplid, Waybacki viited, õnnestumise % ja **struktuursed loendurid** (`struktuur_read`, `struktuur_epost`, `struktuur_telefon`, `struktuur_link`, `struktuur_pilt`) | – |

Igas JSON-failis on väli `schema_version` – tarbija saab formaadi muutumisel
varakult reageerida. Skeemidele vastavust kontrollitakse CI-s (`tests/test_schemas.py`).

Näited (ilma autentimiseta):

```bash
# Kõigi lehtede hetkeseis
curl -s https://raw.githubusercontent.com/accessone67/eesti-veebiarhiveerija/main/exports/snapshots.csv | head

# Arhiivi status ja järgmine kontroll
curl -s https://raw.githubusercontent.com/accessone67/eesti-veebiarhiveerija/main/exports/status.json | jq '{run_status, next_check_eest, last_run}'

# Isikkooseisu muudatused (JSON)
curl -s https://raw.githubusercontent.com/accessone67/eesti-veebiarhiveerija/main/exports/roster-muudatused.json | jq '.items | length'

# Sama GitHub Pages'i kaudu (sama-origin veebivaatega)
curl -s https://accessone67.github.io/eesti-veebiarhiveerija/data/changes-by-day.json
```

## Mis on Internet Archive?

[Internet Archive](https://archive.org) on 1996. aastal asutatud mittetulunduslik
digitaalne raamatukogu, mille eesmärk on **"universaalne juurdepääs kogu
teadmisele"**. See säilitab digitaalset ja digiteeritud kultuuripärandit:
raamatuid, heli, videot, tarkvara ja – ehk kõige tuntumalt – veebi.

**Wayback Machine** (web.archive.org) on Internet Archive'i veebiarhiiv, mis teeb
veebilehtedest perioodilisi **snapshote** (hetketõmmiseid). Iga snapshot saab
muutumatu ajatempli ja on hiljem kõigile tasuta kättesaadav. Wayback Machine
säilitab veebi ajalooliseks, teaduslikuks, ajakirjanduslikuks ja õiguslikuks
kasutuseks.

## Mida see projekt arhiveerib

- **Eesti avalik veeb** – põhiseaduslikud institutsioonid (Riigikohus, president,
  Riigikogu, õiguskantsler, riigikontroll), valitsus ja ministeeriumid, ametid ja
  inspektsioonid, politsei ja piirivalve, prokuratuur ja vanglateenistus, kohtud,
  riigi IT-majad, avalik-õiguslikud asutused, riigiosalusega äriühingud ja
  sihtasutused ning maakonnad ja kohalikud omavalitsused (linnad ja vallad).
- **Meedia** – üleriigilised uudisteportaalid, maakonnalehed,
  kultuuri- ja erialaväljaanded, tele- ja raadiokanalid, ajakirjad ning
  vene- ja ingliskeelsed Eesti väljaanded (riigi puu all eraldi alamgrupina).
- **Kogukonna lingid** – URL-id, mida kogukond [`community.txt`](community.txt)
  kaudu lisab.

## Eesmärk

Projekti eesmärk on muuta **avaliku sektori tegevus läbipaistvaks,
kontrollitavaks ja ajas jälgitavaks**. Asutuste veebilehed sisaldavad olulist
avalikku teavet – kontakte, teadaandeid, otsuseid ja dokumente – mida aja
jooksul muudetakse või eemaldatakse. Regulaarne, ajatembeldatud arhiveerimine
loob sellest infost sõltumatu, muutumatu jälje, mida igaüks saab hiljem
Wayback Machine'is kontrollida.

See toetab kodanikukontrolli, ajakirjandust, teadustööd ja ajaloolist täpsust
ning aitab vähendada tulevikus kodanike bürokraatiakoormust – avalikku infot ei
saa enam lihtsalt "kaduma panna" ega korduvalt ümber küsida.

## Isikkooseisu muudatuste tuvastamine

Lisaks lehtede arhiveerimisele tuvastab projekt automaatselt, kui mõne asutuse
**isikkooseis** (kontaktide/personali nimekiri) on muutunud:

- pärast iga arhiveerimisjooksu võrreldakse iga lehe **viimast** Waybacki
  hetktõmmist **eelmise õnnestunud** hetktõmmisega;
- võrdlus toimub **ainult Wayback Machine'i koopiate põhjal** – originaallehti ei
  külastata;
- isikkooseisust arvutatakse sõrmejälg (räsi) ja gitti salvestatakse **ainult
  räsid, arvud ja viited** – nimesid ega ametikohti ei salvestata;
- isikkooseisu ekstraktib [`roster_extract.py`](roster_extract.py) nelja tasandi
  liiduna: **struktuur** (`data-employee-name`, JSON-props, kontaktiread ja
  `/ametnik/<nimi.slug>` lingid, nt politsei.ee/rescue.ee), **tabel** (`<tr>`
  read), **heuristika** (tekstiread ±3 kontekstiga) ja **e-posti ankur**
  (`eesnimi.perekonnanimi@domeen`);
- iga muudatuse juurde lisandub **lehe struktuurne vahe** – ainult loendurid
  (mitu tekstirida, e-posti aadressi, telefoninumbrit, linki ja pilti lisandus või
  kadus). Lehe sisu, nimesid ega aadresse ei salvestata ega kuvata
  (`OIGUSLIK-ANALUUS.md` ptk 5.7);
- muutus jääb kirja kumulatiivsesse
  [`ISIKKOOSEIS-MUUDATUSED.md`](ISIKKOOSEIS-MUUDATUSED.md)-sse ja
  [RSS-voo](https://raw.githubusercontent.com/accessone67/eesti-veebiarhiveerija/main/exports/roster-muudatused.xml)
  (ning [JSON Feedi](https://raw.githubusercontent.com/accessone67/eesti-veebiarhiveerija/main/exports/feed.json))
  kaudu saab sellest automaatselt teada. Kirje **põhilink viib Waybacki
  arhiveeritud koopiale** (mitte originaallehele) – nii ei tee feed-lugeja
  eelvaatepildi päringut originaalserveri vastu; originaal-link on kirjelduses
  („Originaal: …") endiselt olemas;
- tuvastus kasutab Internet Archive'i **API-võtit** (`IA_ACCESS_KEY` /
  `IA_SECRET_KEY`, samad mis arhiveerimisel) ja **rahulikku päringutempot**
  (≈15 päringut/min), et mitte ületada Wayback Machine'i limiiti ega saada
  ajutist blokeeringut ("Connection refused"). Päringud suunatakse **IPv4-le**
  (nagu `curl -4`), sest GitHubi datacenter-IP-l on `web.archive.org` IPv6-trakt
  tihti katki; kui urllib siiski saab `Connection refused` või **timeout'i**,
  proovitakse sama päringut **curl-iga** ja ebaõnnestumisel **ei põletata aega
  kasutute kordustega** – leht jäetakse järgmisse jooksu;
- tuvastus **ei hõlma meediaväljaandeid** (uudised, tele/raadio, ajakirjad):
  need jäetakse alarühma `Meedia` järgi vaikimisi välja, sest meedia toimetus
  ei ole asutuse personalinimekiri (tagasilülitamiseks: `--include-media`);
- rakendatud on **k-anonüümsus** (`K_ANONYMITY = 5`): lahtrit, mille „enne" või
  „pärast" pool jääb alla 5 isiku, ei võrrelda ega avaldata – nii välditakse
  kaudset isikute tuvastamist väikestes üksustes;
- **künnisealuseid arve ei avaldata kusagil**: alla künnise jääv isikute arv
  maskeeritakse muutuste registris, võrdlusbaasis (`state/roster-baseline.tsv`),
  ajajoones ja „kahtlaste tuvastuste" tabelis („—"); seda kontrollib
  `tests/test_compliance.py` igal push'il;
- **julgeoleku-/jõustruktuuride väikeüksused** (politsei, piirivalve, kaitsevägi,
  Kaitseliit, pääste, sisekontroll jne; alarühmad `Jõustruktuurid ja staabid`,
  `Politsei`, `Pääste`) jäetakse vaikimisi võrdlusest ja avaldamisest välja
  kõrgema lävega (`SECURITY_MIN_ROSTER = 15`) – nende isikkooseisu muutusi ei
  kanta logisse ega RSS-i;
- **iga leht teeb ühe eduka kontrolli ööpäevas** (UTC kalendripäeva ankur,
  sama loogika nagu arhiveerimisel): lehed, mida on juba **täna** edukalt
  kontrollitud, jäetakse vahele ja ei laeta uuesti alla.

Täpsem ülevaade: Wiki leht
[Isikkooseisu muudatuste jälgimine](https://github.com/accessone67/eesti-veebiarhiveerija/wiki/Isikkooseisu-muudatuste-jalgimine).

## URL-ide lisamine

### 1. Lihtne viis (ilma Gitita)

Täida veebivorm – tehnilisi oskusi pole vaja:

👉 **[Lisa uus veebileht](https://github.com/accessone67/eesti-veebiarhiveerija/issues/new?template=lisa-url.yml)**

Vormis küsin veebiaadressi, asutuse või väljaande nime, valdkonna ja lühikese
põhjenduse. Pärast ülevaatust lisatakse leht arhiivi.

### 2. Arendajatele (Pull Request)

Lisa rida faili `community.txt` – iga link omaette reale:

```txt
https://naide.ee/mingi-leht
```

Võid lisada ka valikulise inimloetava nimetuse (URL-i järele tühik, siis `#` ja
nimi) – seda kuvatakse arhiivi aruandes ja Exceli tabelis:

```txt
https://www.riigikohus.ee/et/kontaktid # Riigikohus
```

- `#` algusega read on kommentaarid ja neid ignoreeritakse.
- Kasuta täisaadressi koos `https://` eesliitega.
- Duplikaadid eemaldab skript automaatselt – `master.txt` on `community.txt`
  suhtes prioriteetne (esimene kirje jääb alles).
- Täpsem juhend: [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Kus näen, millal töövoog käivitub?

Arhiveerimine töötab ainult GitHub Actions'is, seega **ei pea jooksu aega kuskilt
eraldi otsima**:

| Mida vaadata? | Kus? |
|---|---|
| Kas jooks töötab praegu? Millal viimati käivitus ja kui kaua kestis? | [**Wayback arhiveerimise jooksud**](https://github.com/accessone67/eesti-veebiarhiveerija/actions/workflows/archive-snapshot.yml) – iga jooksu ajatempel, kestus ja täielik logi |
| Millal on järgmine kontroll? | [`STATUS.md`](STATUS.md) päises märgis **„järgmine kontroll EET/EEST“**; masinloetavalt [`exports/status.json`](https://raw.githubusercontent.com/accessone67/eesti-veebiarhiveerija/main/exports/status.json) väli `next_check_eest` |
| Kõik töövood korraga (arhiveerimine, lint, wiki sünkroonimine, ajakava järelevalve) | [Actions'i avaleht](https://github.com/accessone67/eesti-veebiarhiveerija/actions) |
| Kas andmed on värsked? Kas jooks jäi vahele või ebaõnnestus? | [`STATUS.md`](STATUS.md) hoiatusriba ja Issue silt [`stale-run`](https://github.com/accessone67/eesti-veebiarhiveerija/issues?q=label%3Astale-run) |

Ajastatud jooks algab kolm korda ööpäevas kell **01:41, 09:41 ja 17:41 UTC**
(Eesti aja järgi talvel **03:41, 11:41, 19:41 EET**) ja kestab sõltuvalt
ootel olevate lehtede arvust kuni ~5,5 tundi (paralleelne arhiveerimine; kuni
10 lehte korraga lennus). Kuna GitHubi `schedule` võib tunde hilineda, käivitab
sama ajakava ka väline ajastaja (cron-job.org) – vt täpsemalt jaotist
[Kuidas süsteem töötab ja töökindlus](#kuidas-süsteem-töötab-ja-töökindlus).
Seega vahetult pärast ajastatud aega on töövoog
Actions'i lehel enamasti veel olekus *in progress* ning [`STATUS.md`](STATUS.md)
uueneb alles jooksu **lõpus** – kui leht on mõne tunni vanune, ei tähenda see
veel, et jooks ei tööta.

## Kuidas süsteem töötab ja töökindlus

- **Ajastus** – töövoog käivitub **3× ööpäevas** kell **01:41, 09:41 ja
  17:41 UTC** (Eesti aja järgi talvel 03:41, 11:41, 19:41 EET). Minut
  ei ole juhuslik: GitHub dokumenteerib täistunni alguse GitHub Actionsi kõrge
  koormuse ajana, mil `schedule`-jooksud hilinevad või jäävad sootuks vahele.
  Iga jooksu toimumist ja seisu näed
  [Actions'i lehelt](https://github.com/accessone67/eesti-veebiarhiveerija/actions/workflows/archive-snapshot.yml);
  tulemus kirjutatakse alati [`STATUS.md`](STATUS.md)-i.
- **Väline ajastaja (cron-job.org)** – GitHubi `schedule`-trigger on 2026. aasta
  seisuga teadaolevalt ebausaldusväärne: jooksud võivad tunde (kuni >12 h)
  hilineda või sootuks vahele jääda, ilma et sellest jääks maha ebaõnnestunud
  jooksu. Seetõttu käivitab töövoo täiendavalt **väline ajastaja**
  ([cron-job.org](https://cron-job.org)) `workflow_dispatch` API kaudu – see ei
  sõltu GitHubi ajastaja koormusest ja käivitub täpselt. GitHubi enda `schedule`
  jääb **varuks**; duplikaatkäivitused on ööpäevase ankru tõttu kahjutud (iga
  leht arhiveeritakse päevas siiski ühe korra). Seadistus on kirjeldatud
  allpool jaotises „Tehniline seadistus".
- **Sharding (suure nimekirja poolitamine)** – kui ühe jooksu 6 h limiit jääb
  väikeseks, saab nimekirja jagada `SHARD_TOTAL` osaks ja käivitada iga osa eraldi
  (`SHARD_INDEX` 0-põhine, töövoos `shard_total` / `shard_index` sisendid).
  Iga jooks töötleb ainult oma osa URL-e (deterministlik SHA-256 mod N jaotus).
- **Ajakava järelevalve (24 h garantii)** – kuna ajastatud jooks võib vahele
  jääda nii, et maha ei jää ühtki ebaõnnestunud jooksu, kontrollib
  `schedule-watchdog.yml` igal tunnil, kas ajastatud jooks on tegelikult
  käivitunud: kui viimase ajastatud aja möödudes (pluss ~2 h varu) ei ole ühtki
  jooksu käivitunud ega käimas, käivitab see arhiveerimise
  `workflow_dispatch`-iga, avab sildiga `stale-run` Issue ning lisab
  `STATUS.md`-i hoiatusriba (sama riba ilmub ka siis, kui viimane jooks
  ebaõnnestus). Tulemus: arhiveerimine toimub kindlalt vähemalt kord 24 tunni
  jooksul – vahelejäänud jooksu järel ei jää süsteem ootama järgmist päeva,
  vaid parandab end ~1–2 tunni jooksul ise. Tõrketsükli vältimiseks ei korrata
  automaatset käivitust, kui viimane jooks ebaõnnestus vähem kui 6 tunni eest.
- **Ööpäevane tsükkel (kalendripäeva ankur)** – iga leht arhiveeritakse päevas
  **täpselt ühe korra**. Tsükkel on ankurdatud UTC kalendripäevale, mitte
  libisevale 24 h aknale: jooks jätkab eelmise poolelijäänud tööst ja lõpetab,
  kui kõik lehed on läbi proovitud, nii et ükski leht ei jää triivi tõttu vahele.
- **Rohelised snapid püsivad 24 h** – `FRESH_WINDOW` (vaikimisi 86 400 s = 24 h)
  määrab, kui kaua loetakse viimast edukat koopiat "värskelt salvestatuks".
  Aruanded ja GitHub Pagesi vaade kuvavad lehe rohelisena kuni 24 h pärast
  viimast õnnestunud koopiat, nii et mitme jooksu vahel jagatud päev ei muuda
  esimese jooksu snapisid teise jooksu järel kohe kollaseks.
- **Töötlemisjärjekord** – URL-id töödeldakse **LRU** põhimõttel (vanim-enne)
  koos **juhusliku nihkega**, nii et ühegi domeeni snapshotid ei satu alati
  samale kellaajale; `Meedia` töödeldakse teadlikult viimastena
  (`PRIORITY_LAST_CATEGORIES`).
- **Paralleelne arhiveerimine** – korraga hoitakse lennus kuni **`PARALLEL`**
  (vaikimisi 10) SPN2 capture-tööd, nii et lehe salvestamise ooteaeg kattub
  teiste lehtedega ja jooks kiireneb umbes 5×.
- **Taastamiskatse** – jooksu lõpus proovitakse ajutiselt ebaõnnestunud lehti
  (taristuviga, rate-limit, pending-timeout) üks kord uuesti; püsivaid linkivigu
  ja tulemüüri/`robots.txt` blokeeringuid uuesti ei proovita.
- **Jooksu tervisekontroll** – jooks läheb punaseks ainult siis, kui **kogu**
  aktiivne nimekiri vajas arhiveerimist ja ükski leht ei õnnestunud ega jäänud
  järjekorda. Kui vaid üksikud eelmiste jooksude jäägid ebaõnnestuvad ajutiselt
  (nt Waybacki rate-limit), jääb jooks roheliseks ja need lehed proovitakse
  järgmises jooksus uuesti.
- **Duplikaadid** – `dedupe.sh` eemaldab korduvad URL-id igal jooksul
  (single-pass, atomaarne; esimene kirje jääb alles).
- **Kategooriad, koondgrupid ja nimetused** – nimekirjad kasutavad kahte
  sõnaselget taset (`# ===== Põhikategooria =====`, `# Alakategooria`); koondgrupp
  (nt `Riik` / `Maakonnad`) tuletatakse alarühma tee **esimesest ` - ` segmendist**.
  Valikuline `URL # Nimetus` vorming annab aruannetesse inimloetavad nimed,
  valdkondi ja pesastatud koondgruppe.
- **Muudatuste jälgimine** – sündmuste logisse salvestatakse
  `REDIRECT_CHANGED` (ümbersuunamine muutus), `COMMENTED_OUT` (link peatati),
  `RECOVERED` (link taastus), `AUTH_EXPIRED` / `AUTH_RECOVERED` ja
  `CIRCUIT_BREAKER` sündmused.
- **Ajaeelarve** – pehme ajapiirang **`MAX_RUNTIME`** (vaikimisi 18 000 s = 5 h)
  hoiab jooksu GitHub Actions'i eelarves (jobi kõva limiit on **330 min**; puhver
  ~30 min). Loop kirjutab oleku kettale **kontrollpunktina iga 30 min**
  (`CHECKPOINT_INTERVAL`), nii et ootamatu katkestus kaotab max 30 min, mitte
  kogu jooksu.
- **Kaitselüliti** – liiga palju järjestikuseid taristuvigu peatab jooksu
  puhtalt, et vältida mõttetut API koormust.
- **Adaptiivne viivitus** – viivitus suureneb rate-limit'i (HTTP 429) korral
  automaatselt.
- **HTTP 401 fallback** – Internet Archive'i võtmete aegumisel lülitub skript
  automaatselt anonüümsele režiimile **ega hakka linke massiliselt eemaldama**;
  töövoog avab vajadusel automaatse Issue teavituse.
- **Katkised lingid** – kommenteeritakse välja alles pärast **6 kordset
  püsivat ebaõnnestumist** (≈ 6 päeva); surnud linke proovitakse uuesti pärast
  minimaalselt **7 päeva** juhusliku tõenäosusega (**25%** jooksus).
- **Hooldus** – Dependabot hoiab tegevused ajakohasena ja CI (`lint.yml`)
  kontrollib skripte, YAML-e ja nimekirju iga muudatuse korral.

## Repositooriumi ülesehitus

| Fail / kataloog | Kirjeldus |
|---|---|
| [**`SISUKORD.md`**](SISUKORD.md) | **Kõige algus: register kõigest, mida projekt genereerib** – iga faili/vaate asukoht, sisu, uuendaja ja rütm (STATUS.md, ISIKKOOSEIS-MUUDATUSED.md, nädalakokkuvõtted, API-ekspordid, veebivaade, töövood). |
| [**`STATUS.md`**](STATUS.md) | **Peamine tulemusleht (juhtpaneel, ~15 KB):** KPI read, „Tähelepanu”, viimase jooksu vahe, rikked, arhiivi ülevaade, jooksude tabel, metoodika ja sõnastik – genereeritakse automaatselt iga jooksu järel. |
| [`arhiiv/`](arhiiv) | Valdkondade **täielikud lehtede nimekirjad** (üks fail valdkonna kohta, nt `arhiiv/eesti-avalik-veeb.md`) – hoiavad `STATUS.md`-i väikese ja GitHubis loetavana. |
| [**`ISIKKOOSEIS-MUUDATUSED.md`**](ISIKKOOSEIS-MUUDATUSED.md) | Kumulatiivne isikkooseisu muudatuste logi (ainult viited Waybacki koopiatele ja originaallehtedele). |
| [`master.txt`](master.txt) | Peamine nimekiri – avaliku sektori asutused, Päästeameti struktuur ja meedia (hierarhiline `Riik` / `Maakonnad` puu alammenüüdega). |
| [`community.txt`](community.txt) | Kogukonna nimekiri – siia saab igaüks lisada oma URL-e. |
| [`exports/`](https://github.com/accessone67/eesti-veebiarhiveerija/tree/main/exports) | Ajakirjandusele ja arendajale: `snapshots.csv`, `events.xml` (RSS/Atom), `roster-muudatused.xml` (isikkooseisu RSS), `feed.json` (JSON Feed 1.1), `roster-muudatused.csv` (muudatuste register), `roster-muudatused.json`, `status.json` (sh `next_check_eest`), `coverage.json` (katvus). |
| [`wiki/`](https://github.com/accessone67/eesti-veebiarhiveerija/wiki) | Käsiraamatu lähtelehed – sünkroonitakse automaatselt GitHub Wiki-sse. |
| [`site/`](site) | GitHub Pages'i veebivaade: `index.html` (viis vahekaarti), `kontrolli.html` (räsi-/allkirjakontroll), `sw.js` + `manifest.webmanifest` (PWA), `sitemap.xml`, `robots.txt`, `icon.svg`. |
| [`state/`](https://github.com/accessone67/eesti-veebiarhiveerija/tree/main/state) | Masinloetavad olekufailid (jooksu ajalugu, sündmused, loendurid, isikkooseisu aegread `roster-timeline.tsv`). |
| [`.github/workflows/`](https://github.com/accessone67/eesti-veebiarhiveerija/tree/main/.github/workflows) | Töövood: [`archive-snapshot.yml`](https://github.com/accessone67/eesti-veebiarhiveerija/actions/workflows/archive-snapshot.yml) (arhiveerimine), [`schedule-watchdog.yml`](https://github.com/accessone67/eesti-veebiarhiveerija/actions/workflows/schedule-watchdog.yml) (ajakava järelevalve), [`dead-links-alert.yml`](https://github.com/accessone67/eesti-veebiarhiveerija/actions/workflows/dead-links-alert.yml) (surnud linkide hoiatus), [`mirror-archive-today.yml`](https://github.com/accessone67/eesti-veebiarhiveerija/actions/workflows/mirror-archive-today.yml) (archive.today peegeldus, käsitsi + nädalane piiratud cron), `lint.yml` (bash/python + ShellCheck + ruff + mypy), `test.yml` (367 testi + katvus, lävend 70%), `sonarcloud.yml`, `wiki-sync.yml`, `pages.yml`, `weekly-digest.yml` (nädalakokkuvõte + Issue), `yearly-digest.yml` (aastakokkuvõte + Issue), `site-quality.yml` (axe-core + Lighthouse → `state/site-quality.json`; iganädalane cron), `backfill-timeline.yml` (ajajoone täitmine), `pr-url-check.yml` (PR-i URL-i kontroll), `monthly-release.yml` (kuukokkuvõte + Release), `dependabot-auto-merge.yml`. **`archive-snapshot.yml` koosneb kolmest jobist:** `archive` (arhiveerimine), `detect-isikkooseis` (isikkooseisu tuvastus) ja `verify-snapshots` (koopiate olemasolu kontroll, best-effort). Kuna `github-actions[bot]`-i commit'id `GITHUB_TOKEN`-iga ei käivita uusi töövooge, käivitavad `archive` ja `detect-isikkooseis` pärast commit'i **`pages.yml` deploy eraldi `workflow_dispatch`-iga** (`gh workflow run pages.yml`). |
| [`.github/ISSUE_TEMPLATE/`](https://github.com/accessone67/eesti-veebiarhiveerija/tree/main/.github/ISSUE_TEMPLATE) | Vormid: uue lehe soovitamine (`lisa-url.yml`) ja eemaldamistaotlus (`eemaldamistaotlus.yml`). |
| [`archive.sh`](archive.sh) | Peamine arhiveerimisskript. |
| [`detect_isikkooseis.py`](detect_isikkooseis.py) | Isikkooseisu muutuste tuvastamine Waybacki hetktõmmistelt (käivitatakse arhiveerimisjooksu järel). |
| [`verify_snapshots.py`](verify_snapshots.py) | Kontrollib, kas tehtud Waybacki snapshotid on endiselt olemas; tulemus `state/snapshot-verify.tsv` → `STATUS.md` sektsioon „🚫 Waybackist kustutatud koopiad". Jookseb eraldi töövoo jobis **`verify-snapshots`** (best-effort, ei blokeeri arhiveerimist). |
| [`roster_extract.py`](roster_extract.py) | Isikkooseisu sõrmejälje ekstraktor (`detect_isikkooseis.py` sõltuvus) – struktuur (`data-employee-name`, JSON, `/ametnik/` lingid), tabel, heuristika ja e-posti ankur. |
| [`dedupe.sh`](dedupe.sh) | Duplikaatide kontroll ja eemaldamine. |
| [`mirror_archive_today.sh`](mirror_archive_today.sh) | Valikuline best-effort peegeldus archive.today-sse (mitteametlik sisestuspunkt; käivitatav käsitsi või töövooga `mirror-archive-today.yml`). Tulemus: koondfail [`exports/archive-today.tsv`](exports/archive-today.tsv) (URL, aeg, HTTP-kood, olek). |
| [`coverage_report.py`](coverage_report.py) | Katvuse aruanne: URL-id valdkondade/koondgruppide kaupa (`exports/coverage.json`) – käivitub automaatselt arhiveerimisjooksus. |
| [`build_api.py`](build_api.py) | Ehitab avaliku andme-API: `exports/index.json`, `exports/asutused.json`, `exports/link-rot.json` – käivitub automaatselt arhiveerimisjooksus. |
| [`weekly_digest.py`](weekly_digest.py) | Nädala/kuu/aasta kokkuvõte (`--days 7/30/365` → `exports/{weekly,monthly,yearly}-digest.md`), võrdlus eelmise perioodiga ja arhiiv `digests/<periood>.md` – `weekly-digest.yml` (Issue), `monthly-release.yml` (Release) ja `yearly-digest.yml` (Issue). |
| [`check_md.py`](check_md.py) | Genereeritud Markdowni tervisekontroll: failisuurus (< 500 KB), ankrud, suhtelised lingid, ajatempel – jookseb `lint.yml`-is. |
| [`dns_check.py`](dns_check.py) | Kontrollib domeenide DNS-i → `exports/dns-status.json` (eristab „ajutine tõrge” ja „domeen kadus”). |
| [`watchlist_log.py`](watchlist_log.py) | Jälgib `master.txt`/`community.txt` muudatusi → `state/watchlist-log.tsv`. |
| [`backfill_timeline.py`](backfill_timeline.py) | Täidab koosseisu ajajoont ajalooliste Waybacki hetktõmmistega (`backfill-timeline.yml`). |
| [`backfill_structure.py`](backfill_structure.py) | Täidab vanemate muudatuste **lehe struktuurse vahe** (read, e-postid, telefonid, lingid, pildid – ainult arvud). |
| [`pr_url_check.py`](pr_url_check.py) | Kontrollib PR-is lisatud URL-e (vastab? duplikaat? Wayback?) – `pr-url-check.yml` kommenteerib tulemuse PR-i. |
| [`watchdog.py`](watchdog.py) | Ajakava järelevalve arvutus (`age`) ja `STATUS.md` hoiatusriba (`banner`) – `schedule-watchdog.yml` kasutab seda. |
| [`schemas/`](schemas) | JSON-skeemid ekspordifailidele (draft 2020-12). |
| [`tests/`](tests) | Ühiktestid (**367 testi**: `archive.sh`, `detect_isikkooseis.py`, `roster_extract.py`, `verify_snapshots.py`, `coverage_report.py`, `build_api.py`, `weekly_digest.py`, `dns_check.py`, `watchlist_log.py`, `backfill_timeline.py`, `pr_url_check.py`, `watchdog.py`, skeemid, `site/index.html`, `dedupe.sh`, dokumentatsiooni- ja töövood-testid) – CI töövoog `test.yml`. |
| [`TEAVITUSED.md`](TEAVITUSED.md) | Vabatahtlike teavituste logi – kellele ja millal on projekti olemasolust teavitatud (ainult originaalrepositooriumi autori tegevuse kohta). |
| [`AUTORLUS.md`](AUTORLUS.md) | Autorluse tõend – GPG-allkirjastatav deklaratsioon autorlusest. |
| [`verify_autorsus.sh`](verify_autorsus.sh) | Autorluse tõendi kontrollskript (GPG-allkiri + commit'ide allkirjad). |
| [`CITATION.cff`](CITATION.cff) | Viitamisinfo (GitHubi „Cite this repository” nupp, BibTeX/APA). |
| [`schemas/`](schemas) | JSON-skeemid kõigile ekspordifailidele (draft 2020-12). |
| [`digests/`](digests) | Nädala- ja kuukokkuvõtete arhiiv (`2026-W52.md`, `2026-12.md`) + indeks. |
| [`CHANGELOG.md`](CHANGELOG.md) | Versiooniajalugu (Keep a Changelog, SemVer). |
| [`OIGUSLIK-ANALUUS.md`](OIGUSLIK-ANALUUS.md) | Õiguslik vastavushinnang (Avaliku teabe seadus). |
| [`SECURITY.md`](SECURITY.md) | Turvaprobleemidest teavitamine ja turvapõhimõtted. |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | Panustamise juhend (URL-ide lisamine, PR, lint ja testid). |
| [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md) | Käitumisjuhend kogukonnale. |
| [`LICENSE`](LICENSE) | MIT litsents (eestikeelse tõlkega). |

## Õiguslik alus (Avaliku teabe seadus)

Projekt arhiveerib **üksnes avalikult, ilma sisselogimiseta kättesaadavaid**
lehti ja talletab oma repositooriumis ainult aadresse, asutuste nimesid,
ajatempleid, statistikat ning isikkooseisu **räsisid ja arve** – mitte lehtede
sisu ega inimeste nimesid. Avaliku sektori lehed on **avalik teave** (AvTS § 3),
mille kasutamine on **teabe taaskasutamine** (AvTS § 3¹); isikuandmeid töödeldakse
anonümiseeritult (AvTS § 3¹ lg 7–8).

- 📜 **Täielik juriidiline analüüs:** [`OIGUSLIK-ANALUUS.md`](OIGUSLIK-ANALUUS.md)
- 📖 **Inimkeelne selgitus:** [Wiki: Õiguslik alus (AvTS)](https://github.com/accessone67/eesti-veebiarhiveerija/wiki/Oiguslik-alus-AvTS)
- 🔔 **Teavitused asutustele:** [`TEAVITUSED.md`](TEAVITUSED.md)
- 🗑️ **Eemaldamistaotlus:** [Eemalda leht / andmed](https://github.com/accessone67/eesti-veebiarhiveerija/issues/new?template=eemaldamistaotlus.yml)

## Turvalisus

Turvaprobleemidest teavitamise juhised: [`SECURITY.md`](SECURITY.md).

## Autor ja litsents

Projekti autor ja haldaja: **Tambet Paide**
([@accessone67](https://github.com/accessone67) ·
[About me](https://github.com/accessone67/accessone67)).

Litsents: [MIT](LICENSE) © 2026 Tambet Paide (accessone67). Failis sisalduv
ingliskeelne originaal on õiguslikult siduv; lisaks on kaasas informatiivne
eestikeelne tõlge.

Autorluse tõend: [**AUTORLUS.md**](AUTORLUS.md) sisaldab GPG-allkirjastatavat
autorlusdeklaratsiooni (commit'id on allkirjastatud) ja skript
[`verify_autorsus.sh`](verify_autorsus.sh) kontrollib selle kehtivust.

<details>
<summary><b>⚙️ Tehniline seadistus ja kohalik käivitamine (arendajatele)</b></summary>

Kohalik kuivkäivitus (ei tee päringuid ega muuda linkide faile, kuid kirjutab
oleku- ja aruandefailid):

```bash
DRY_RUN=1 DRY_RUN_WRITE=1 bash archive.sh
```

Skript vajab `bash`, `curl`, `jq` ja `awk`. Olulisemad
keskkonnamuutujad (kõik valikulised):

**SPN2 valeteadu („success" ilma koopiata).** Internet Archive'i Save Page Now 2
API võib lõpetada staatusega `status: "success"` ja anda ajatempli, ilma et
koopiat tegelikult salvestataks. Kuni 24.12.2026 usaldas skript seda vastust:
leht loeti „täna tehtuks" ja jäi järgmistes jooksudes vahele, kuigi Waybackis
polnud koopiat (25.12.2026–02.01.2027 jäi nii sadu lehti hetktõmmiseta, samal
ajal kui `STATUS.md` näitas 90%+ õnnestumist). Nüüd kontrollib skript iga
väidetud koopia CDX-indeksist (`cdx_ts_exists`, `verify_run_successes`): kui
koopiat seal pole, võetakse „edu" tagasi (loendurid, `exports/url-stats`,
`state/archive-last.tsv`) ja leht läheb järgmises jooksus uuesti järjekorda.
Teine kaitsekiht on `verify_snapshots.py`: kui see on märkinud mõne koopia
`DELETED`, ei loe `archive.sh` seda lehte „täna tehtuks" (vt `build_queue`).

| Muutuja | Vaikimisi | Kirjeldus |
|---|---|---|
| `LINKS_FILES` | `master.txt community.txt` | Linkide failid tühikuga eraldatult. |
| `PARALLEL` | `10` | Samaaegsete SPN2 capture-tööde arv (1 = järjestikune). |
| `PRIORITY_LAST_CATEGORIES` | `Meedia` | Kategooriad (tühikuga eraldatult), mida töödeldakse viimastena. |
| `DELAY` | `5` (autenditud) / `30` (anonüümne) | Paus sekundites esituste vahel. |
| `MAX_RUNTIME` | `18000` | Pehme ajapiirang sekundites (5 h). Jobi kõva limiit on 330 min. |
| `CHECKPOINT_INTERVAL` | `1800` | Olekufailide kontrollpunkti intervall sekundites (ootamatu katkestuse kaitse). |
| `MAX_FAILURES` | `6` | Kordsete ebaõnnestumiste arv enne väljakommenteerimist. |
| `DEAD_RETRY_AFTER` | `604800` | Minimaalne vanus sekundites enne surnud lingi taaskatset (7 p). |
| `DEAD_RETRY_PROB` | `25` | Tõenäosus protsentides, et surnud linki jooksus uuesti proovitakse. |
| `CIRCUIT_BREAKER_LIMIT` | `10` | Järjestikuste taristuvigade arv enne seiskamist. |
| `DRY_RUN` | `0` | `1` = ei tee curl päringuid ega muuda linkide faile. |
| `DRY_RUN_WRITE` | `0` | `1` = kirjuta oleku-/aruandefailid ka DRY_RUN korral. |
| `REPORT_ONLY` | `0` | `1` = taasesita ainult `STATUS.md` olemasolevatest andmetest (arhiveerimata). |
| `RUN_OK_SEED_FILE` | *(tühi)* | `REPORT_ONLY` korral: `URL<TAB>wayback_ts<TAB>final_url` seemnefail „värskendatud" oleku taastamiseks. |
| `CDX_VERIFY` | `1` | Kontrolli iga SPN2 „success" Waybacki CDX-indeksist enne õnnestumiseks lugemist. SPN2 võib teatada edust ka siis, kui koopiat ei salvestatud (vt allpool „SPN2 valeteadu"). |
| `CDX_VERIFY_DELAY` | `1` | Paus CDX-päringute vahel (s). |
| `CDX_VERIFY_WINDOW` / `CDX_VERIFY_TOL` | `1800` / `600` | CDX-otsingu aken ja ajatemplite võrdluse tolerants (± s). |
| `CDX_VERIFY_BUDGET` | `1200` | Kontrollile kuluv maks. aeg jooksu kohta (s); põhitsükkel lõpeb selle võrra varem. |
| `CDX_VERIFY_MIN_AGE` | `1800` | Nooremaid koopiaid ei kontrollita (CDX-i indekseerimine jääb salvestusest maha). |
| `CDX_VERIFY_TRIES` / `CDX_VERIFY_RETRY_WAIT` | `3` / `10` | Korduskatsed ja ooteaeg, kui CDX ei vasta korralikult (429/HTML). |

Kogu seadistuste loetelu koos selgitustega on `archive.sh` päises.

**HMAC-räsimine (valikuline):** isikkooseisu räsid arvutatakse võtmega, kui
GitHub Actions'i secret `ROSTER_HMAC_KEY` on seatud (väärtus nt
`openssl rand -hex 32`). Võtmeta jääb käitumine varasemaga samaks.
**NB!** Võtme sisselülitamisel kustuta `state/roster-baseline.tsv`, et basseinid
taastuksid HMAC-räsides (muidu tekib ühekordne „kõik lehed muutusid" signaal).
Loe lähemalt: `OIGUSLIK-ANALUUS.md` p 8.4.

**archive.today peegeldus (valikuline):** skript `mirror_archive_today.sh` saadab
URL-id best-effort viisil archive.today-sse. Tegemist on **mitteametliku**
sisestuspunktiga (puudub ametlik API, esineb CAPTCHA-t ja sageduspiiranguid) –
käivita käsitsi, nt `MIRROR_LIMIT=20 MIRROR_DELAY=30 bash mirror_archive_today.sh`.

**Väline käivitamine (cron-job.org):** kuna GitHubi `schedule`-trigger võib
jooksud tunde hiljaks jätta või sootuks vahele jätta, käivitab tootmisajakava
väline ajastaja `workflow_dispatch` API kaudu. Käsk käsitsi testimiseks
(token keskkonnamuutujas `GH_PAT`):

```bash
curl -X POST \
  -H "Authorization: Bearer ${GH_PAT}" \
  -H "Accept: application/vnd.github+json" \
  -H "X-GitHub-Api-Version: 2022-11-28" \
  https://api.github.com/repos/accessone67/eesti-veebiarhiveerija/actions/workflows/archive-snapshot.yml/dispatches \
  -d '{"ref":"main"}'
```

cron-job.org seadistus (töö „Wayback arhiveerimine"):

| Väli | Väärtus |
|---|---|
| URL | `https://api.github.com/repos/accessone67/eesti-veebiarhiveerija/actions/workflows/archive-snapshot.yml/dispatches` |
| Meetod | `POST` |
| Ajakava | `41 1,9,17 * * *` (ajatsoon **UTC**) |
| Päised | `Authorization: Bearer <GH_PAT>` · `Accept: application/vnd.github+json` · `X-GitHub-Api-Version: 2022-11-28` · `Content-Type: application/json` |
| Body | `{"ref":"main"}` |

Analoogne töö **watchdogile** (`23 * * * *`) saadab sama keha aadressile
`…/actions/workflows/schedule-watchdog.yml/dispatches`, et `stale-run` hoiatus ja
`STATUS.md` hoiatusriba endiselt töötaksid. Token on **fine-grained PAT**,
õigus `Actions: Read and write` vaid sellele repositooriumile; seda hoitakse
ainult cron-job.org-s (mitte gitis).

</details>
