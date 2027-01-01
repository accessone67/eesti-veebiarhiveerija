# SISUKORD — kõik, mida projekt genereerib

See fail on **ühtne alguspunkt**: register kõigest, mida projekt automaatselt
genereerib — keskkohad, failid, voogud ja vaated, kus neid leida ning mis neid
uuendab. Kõik allolev on masina kirjutatud (v.a märgitud) — käsitsi muutmise
asemel paranda algallikat (skripti või nimekirja) ja lase töövoogudel uuesti
joosta.

> **Kiireim tee:** ava veebivaade →
> [**accessone67.github.io/eesti-veebiarhiveerija**](https://accessone67.github.io/eesti-veebiarhiveerija/)
> · peamine seisuleht → [**STATUS.md**](STATUS.md) ·
> isikkooseisu muudatused → [**ISIKKOOSEIS-MUUDATUSED.md**](ISIKKOOSEIS-MUUDATUSED.md)

## Sisukord

1. [Kust alustada — kiirlingid](#1-kust-alustada--kiirlingid)
2. [Inimloetavad väljundfailid](#2-inimloetavad-väljundfailid)
3. [Veebivaade (GitHub Pages)](#3-veebivaade-github-pages)
4. [Avalik andme-API (exports/)](#4-avalik-andme-api-exports)
5. [Olekufailid (state/)](#5-olekufailid-state)
6. [Töövood, ajastus ja väljundid](#6-töövood-ajastus-ja-väljundid)
7. [Skriptid → väljundid](#7-skriptid--väljundid)
8. [Privaatsus ja ohutusreeglid](#8-privaatsus-ja-ohutusreeglid)
9. [Käsiraamat ja õiguslikud dokumendid](#9-käsiraamat-ja-õiguslikud-dokumendid)

---

## 1. Kust alustada — kiirlingid

| Mida otsin? | Ava |
|---|---|
| Otsitav, filtreeritav veebivaade | [**accessone67.github.io/eesti-veebiarhiveerija**](https://accessone67.github.io/eesti-veebiarhiveerija/) |
| Kas arhiiv töötab? Millal viimati jooks? | [**STATUS.md**](STATUS.md) |
| Kes asutustes muutunud on? | [**ISIKKOOSEIS-MUUDATUSED.md**](ISIKKOOSEIS-MUUDATUSED.md) |
| Kõik lehed ühe tabelina | [arhiiv/eesti-avalik-veeb.md](arhiiv/eesti-avalik-veeb.md) |
| Viimase nädala kokkuvõte | [exports/weekly-digest.md](exports/weekly-digest.md) · [kõigi perioodide arhiiv](digests/README.md) |
| Uudisvoog (RSS / JSON Feed) | [roster-muudatused.xml](exports/roster-muudatused.xml) · [feed.json](exports/feed.json) · [events.xml](exports/events.xml) |
| Masinloetav andme-API | [ekspordid allpool](#4-avalik-andme-api-exports) |
| Kuidas ise kontrollida (räsid ja allkirjad) | [kontrolli.html](https://accessone67.github.io/eesti-veebiarhiveerija/kontrolli.html) |
| Käsiraamat | [wiki/](wiki/Home.md) |

---

## 2. Inimloetavad väljundfailid

| Fail | Mida sisaldab | Uuendab | Rütm |
|---|---|---|---|
| [**STATUS.md**](STATUS.md) | Peamine juhtpaneel: KPI read (jälgitavaid lehti, värskelt salvestatud, viimase jooksu õnnestumine), „Tähelepanu", viimase jooksu vahe, kättesaamatud lehed, arhiivi ülevaade, jooksude ajalugu, metoodika ja sõnastik. | `archive.sh` | iga arhiveerimisjooks (3×/päevas) |
| [**arhiiv/eesti-avalik-veeb.md**](arhiiv/eesti-avalik-veeb.md) | Kõigi 825 jälgitava lehe täielik tabel valdkondade kaupa (hoiab `STATUS.md` väikese ja loetavana). | `archive.sh` | iga jooks |
| [**ISIKKOOSEIS-MUUDATUSED.md**](ISIKKOOSEIS-MUUDATUSED.md) | Kumulatiivne isikkooseisu muudatuste logi — ainult viited, arvud ja suunad (nimesid ei kuvata). | `detect_isikkooseis.py` | iga arhiveerimisjooks |
| [**exports/weekly-digest.md**](exports/weekly-digest.md) | Viimase nädala kokkuvõte (muudatused, saldo, jooksude seis, hoiatused). | `weekly_digest.py` | esmaspäeviti 06:07 UTC |
| [**digests/README.md**](digests/README.md) | Kokkuvõtete arhiiv: iga nädal (`digests/2026-W52.md`), kuu (`digests/2026-12.md`) ja aasta (`digests/2026.md`) eraldi failina + `digests/index.json`. | `weekly_digest.py` | iga kokkuvõtte järel |
| `exports/monthly-digest.md` | Kuukokkuvõte (30 päeva). | `weekly_digest.py` | 1. kuupäev 06:41 UTC |
| `exports/yearly-digest.md` | Aastakokkuvõte (365 päeva). | `weekly_digest.py` | 1. jaanuar 06:43 UTC |
| [**exports/snapshots.csv**](exports/snapshots.csv) | Kõigi lehtede hetkeseis tabelina: olek, ajatemplid, Waybacki viited (ava/võrdle/ajalugu), õnnestumise % ja lehe struktuursed loendurid (`struktuur_read`, `struktuur_epost`, `struktuur_telefon`, `struktuur_link`, `struktuur_pilt`). | `archive.sh` | iga jooks |
| [exports/archive-today.tsv](exports/archive-today.tsv) | archive.today peegelduse koondfail: URL-i kohta viimane katse (ISO aeg), HTTP-kood ja olek (`ok` / `captcha` / `viga`; archive.today vastab CAPTCHA-lehele HTTP 200-ga). | `mirror_archive_today.sh` | iga peegeldusjooksu järel |
| [exports/events.xml](exports/events.xml) | Arhiivisündmused (ümbersuunamised, peatatud lingid, DNS), Atom-voog. | `archive.sh` | iga jooks |
| [exports/status.json](exports/status.json) | Hetkeseis masinloetavalt: viimane jooks, järgmine kontroll (`next_check_eest`), koondarvud. | `archive.sh` | iga jooks |
| `exports/summary.json` | Koondarvud (märgiste ja noscript-vaate jaoks). | `build_api.py` | iga jooks |
| `exports/coverage.json` | Katvus valdkondade kaupa. | `coverage_report.py` | iga jooks |
| `exports/trend.json` | Aegread: lehtede arv valdkondade kaupa, peatatud lingid, jooksude õnnestumine. | `build_api.py` | iga jooks |
| `exports/index.json` | Kompaktne otsinguindeks kõigist lehtedest (~187 KB; veebivaade laeb selle `snapshots.csv` asemel). | `build_api.py` | iga jooks |
| `exports/asutused.json` | Asutuste koond: olek, muudatuste arv, koosseisu ajajoon. | `build_api.py` | iga jooks |
| `exports/roster-riik.xml` · `exports/roster-maakonnad.xml` | Valdkondlikud isikkooseisu RSS-voogud. | `detect_isikkooseis.py` | iga jooks |
| `exports/link-rot.json` | Peatatud lingid koos peatamise ajaga. | `build_api.py` | iga jooks |
| `exports/dns-status.json` | Domeenide DNS-seis (kas domeen resolvib). | `dns_check.py` | iga jooks |
| `exports/watchlist.json` | Nimekirjade (`master.txt` / `community.txt`) muudatuste logi. | `build_api.py` | iga jooks |
| `exports/badge.json` | shields.io dünaamiline märgis (uueneb ise iga jooksuga). | `build_api.py` | iga jooks |
| `exports/koosseis-ajajoon.json` | Isikute arv ajas asutuse kohta (ainult k-anonüümsuse läve ületavad arvud). | `detect_isikkooseis.py` | iga jooks |
| `state/site-quality.json` | Saidi kvaliteediskoor (Lighthouse + axe-core). | `site-quality.yml` | sait muutusel + nädalane cron |

---

## 3. Veebivaade (GitHub Pages)

**Link:** [https://accessone67.github.io/eesti-veebiarhiveerija/](https://accessone67.github.io/eesti-veebiarhiveerija/)

Viis vahekaarti (**Arhiiv · Muutused · Sündmused · Asutused · Statistika**), ühine
otsing ja filtrid (filter on URL-is → vaade on jagatav lingina).

| Vahekaart | Mida seal teha saab |
|---|---|
| **Arhiiv** | Otsi asutust/domeeni/aadressi; filtrid: olek, valdkond, „👥 Muutunud (7 p)"; **Puu**- ja **Tabel**-vaade (veerust sorteerimine); „⬇ CSV" ja „⬇ JSON" eksport praegustest filtreeritud tulemustest; „🔗 Kopeeri vaate link"; „🖨 Prindi". |
| **Muutused** | Isikkooseisu muudatused ajas; filtrid: ajavahemik (24 h / 7 p / 30 p / kogu ajalugu), **vaba kuupäevavahemik** („Alates" / „Kuni"), muutuse liik (koosseis / ametikohad / **sündmused**), otsing; **Kaardid / Tabel** vaade; „📋" kopeerib **Markdown-viite**; „🖼" avab **kõrvuti-võrdluse** (laadimisindikaator iga paneeli peal + eraldi „↻" uuestilaadimise nupud); „🔗" püsilink `#muudatus/<id>`; lingid RSS / RSS (riik) / RSS (maakonnad) / JSON Feed / CSV. |
| **Sündmused** | Arhiivisündmused (ümbersuunamised, peatatud lingid, DNS), kirje pealkiri viib Waybacki ajalukku. |
| **Asutused** | Sorteeritav register kõigist asutustest (muudatuste arv, õnnestumine, viimane muudatus); **kõik asutused on klikitavad** → asutuse aken (muutused, ajalugu, ajajoon, koopia-lingid, „Kopeeri asutuse link"). |
| **Statistika** | Katvus valdkondade kaupa, domeenid, maakonnad, jooksude ajalugu, muudatuste kuumakaart, arhiivi kasv, link rot, saidi kvaliteet. |

Muud veebivaate võimalused: **globaalne otsing** päises (otsib korraga lehti ja isikkooseisu muudatusi), klaviatuur **otseteed** (`/` → aktiivse vahekaardi
otsing, `↓`/`↑` tulemustes, `Esc` tühjendab filtrid), **tume/hele režiim**,
**kaks keelt** (`?lang=en`), **PWA / offline** (`manifest.webmanifest` + `sw.js`),
koosseisu **sparkline**-ajajoon asutuse aknas, otsingutabamuste esiletõstmine,
**andmed tulevad sama-origin artefaktist** (`site/data/`, kopeeritakse deploy
käigus; puudumisel langetakse `raw.githubusercontent.com` peale).

**Deploy:** `pages.yml` — käivitub push'i peale, kui muutuvad `site/**`,
`exports/**`, `master.txt`, `community.txt`, `ISIKKOOSEIS-MUUDATUSED.md`,
`STATUS.md`, `state/archive-history.tsv` või `state/roster-timeline.tsv`; lisaks
käivitavad `archive` ja `detect-isikkooseis` jobid pärast oma commit'i pages
deploy **eraldi `workflow_dispatch`-iga** (`gh workflow run pages.yml`), sest
`GITHUB_TOKEN`-iga tehtud push ei käivita uusi töövooge.

Seotud lehed: [kontrolli.html](https://accessone67.github.io/eesti-veebiarhiveerija/kontrolli.html)
(räsi-/allkirjakontrolli juhend + SHA-256 kalkulaator).

---

## 4. Avalik andme-API (exports/)

Kõik ekspordid on staatilised JSON/CSV/XML-failid — piisab `GET`-päringust,
autentimist ega API-võtit ei ole. Sama sisu on saadaval GitHub Pages'i alt:
`https://accessone67.github.io/eesti-veebiarhiveerija/data/<fail>`.

| Fail | Sisu | Skeem |
|---|---|---|
| [`exports/index.json`](exports/index.json) | Kompaktne otsinguindeks kõigist lehtedest | [`schemas/index.schema.json`](schemas/index.schema.json) |
| [`exports/asutused.json`](exports/asutused.json) | Asutuste koond: olek, muutuste arv, ajajoon | [`schemas/asutused.schema.json`](schemas/asutused.schema.json) |
| [`exports/roster-muudatused.json`](exports/roster-muudatused.json) | Isikkooseisu muudatuste kumulatiivne register | [`schemas/roster-muudatused.schema.json`](schemas/roster-muudatused.schema.json) |
| [`exports/status.json`](exports/status.json) | Arhiivi hetkeseis, viimane jooks, järgmine kontroll | [`schemas/status.schema.json`](schemas/status.schema.json) |
| [`exports/link-rot.json`](exports/link-rot.json) | Peatatud lingid koos peatamise ajaga | [`schemas/link-rot.schema.json`](schemas/link-rot.schema.json) |
| [`exports/trend.json`](exports/trend.json) | Aegread: kasv, link rot, jooksude õnnestumine | [`schemas/trend.schema.json`](schemas/trend.schema.json) |
| [`exports/summary.json`](exports/summary.json) | Koondarvud | [`schemas/summary.schema.json`](schemas/summary.schema.json) |
| [`exports/badge.json`](exports/badge.json) | shields.io „endpoint" märgis | [`schemas/badge.schema.json`](schemas/badge.schema.json) |
| [`exports/dns-status.json`](exports/dns-status.json) | Domeenide DNS-seis | [`schemas/dns-status.schema.json`](schemas/dns-status.schema.json) |
| [`exports/feed.json`](exports/feed.json) | JSON Feed 1.1 muudatustest | [`schemas/feed.schema.json`](schemas/feed.schema.json) |
| [`exports/roster-muudatused.xml`](exports/roster-muudatused.xml) | RSS 2.0 voog isikkooseisu muudatustest | – |
| [`exports/roster-muudatused.csv`](exports/roster-muudatused.csv) | Muudatuste register CSV-na | – |
| [`exports/roster-riik.xml`](exports/roster-riik.xml) · [`exports/roster-maakonnad.xml`](exports/roster-maakonnad.xml) | Valdkondlikud RSS-voogud | – |
| [`exports/events.xml`](exports/events.xml) | Sündmuste Atom-voog | – |
| [`exports/watchlist.json`](exports/watchlist.json) | Nimekirja muudatused (lisandus/eemaldus) | [`schemas/watchlist.schema.json`](schemas/watchlist.schema.json) |
| [`exports/koosseis-ajajoon.json`](exports/koosseis-ajajoon.json) | Isikute arv ajas | [`schemas/koosseis-ajajoon.schema.json`](schemas/koosseis-ajajoon.schema.json) |
| [`exports/changes-by-day.json`](exports/changes-by-day.json) | Muudatuste arv päevade kaupa | [`schemas/changes-by-day.schema.json`](schemas/changes-by-day.schema.json) |
| [`exports/snapshots.csv`](exports/snapshots.csv) | Kõigi lehtede hetkeseis | – |
| [`exports/coverage.json`](exports/coverage.json) | Katvus valdkondade kaupa | [`schemas/coverage.schema.json`](schemas/coverage.schema.json) |
| [`exports/archive-today.tsv`](exports/archive-today.tsv) | archive.today peegelduse koondfail (URL, aeg, HTTP-kood, olek) | – |

Igas JSON-failis on väli `schema_version`; skeemidele vastavust kontrollib CI
(`tests/test_schemas.py`). Veebivaates kuvatavate kirjete sisu (kirjeldused,
lingid) on samuti andmefailidest — vt [wiki/Kogutavad-andmed-ja-kasutusjuhud.md](wiki/Kogutavad-andmed-ja-kasutusjuhud.md).

---

## 5. Olekufailid (state/)

Masinloetav süsteemi siseolek — **ainult räsid, arvud ja viited** (isikuandmeid
ei salvestata).

| Fail | Sisu |
|---|---|
| `state/archive-history.tsv` | Viimased 30 arhiveerimisjooksu (staatus, kestus, õnnestumine %). |
| `state/archive-last.tsv` | Iga URL-i viimane edukas koopia (unix-aeg, Waybacki ajatempel, lõpp-URL). |
| `state/archive-url-stats.tsv` | URL → katsete ja õnnestumiste arv (eluea õnnestumine). |
| `state/archive-state.tsv` | Aktiivsed järjestikuste ebaõnnestumiste loendurid. |
| `state/archive-dead.tsv` | Väljakommenteeritud (peatatud) lingid ja peatamise aeg. |
| `state/archive-events.tsv` | Sündmuste logi (ringpuhver). |
| `state/archive-monthly.tsv` · `state/archive-totals.json` · `state/archive-trend.tsv` | Kuu- ja päevakoondid, koondarvud. |
| `state/archive-status-prev.tsv` | Eelmise jooksu olek „viimase jooksu vahe" võrdluseks. |
| `state/roster-baseline.tsv` | Isikkooseisu sõrmejäljed (räsi + arv + viide) iga lehe kohta; isikute arv on maskitud (tühi), kui see jääb alla k-anonüümsuse künnise. |
| `state/roster-timeline.tsv` | Asutuse isikute arv ajas (k-anonüümsuse läve ületavad arvud). |
| `state/roster-cdx-cache.tsv` | Waybacki CDX vahemälu (URL + ajatempel). |
| `state/roster-structure.tsv` | Lehe struktuursed loendurid URL-i kohta (read, epost, telefon, link, pilt) `snapshots.csv` struktuuriveergude jaoks. |
| `state/snapshot-verify.tsv` | Koopiate olemasolu kontrolli tulemused (OK / DELETED / ERROR). |
| `state/watchlist-log.tsv` · `state/watchlist-state.tsv` | Nimekirjade muudatuste logi ja olek. |
| `state/weekly-digest-state.json` | Eelmise nädala numbrid võrdluseks. |
| `state/monthly-digest-state.json` | Eelmise kuu numbrid võrdluseks. |
| `state/yearly-digest-state.json` | Eelmise aasta numbrid võrdluseks. |
| `state/site-quality.json` | Lighthouse + axe tulemused. |

---

## 6. Töövood, ajastus ja väljundid

| Töövoog | Fail | Ajastus (UTC) | Mida teeb / väljundid |
|---|---|---|---|
| **Wayback arhiveerimine** | [`archive-snapshot.yml`](.github/workflows/archive-snapshot.yml) | `41 1,9,17 * * *` → 01:41, 09:41, 17:41 (3× päevas) + väline ajastaja `workflow_dispatch` | 3 jobi: **`archive`** (arhiveerib, uuendab `STATUS.md`, `arhiiv/`, `exports/`, `state/`), **`detect-isikkooseis`** (isikkooseisu tuvastus → `ISIKKOOSEIS-MUUDATUSED.md`, `roster-*`, `feed.json`, `koosseis-ajajoon.json`), **`verify-snapshots`** (koopiate olemasolu, `state/snapshot-verify.tsv`). |
| **Ajakava järelevalve** | [`schedule-watchdog.yml`](.github/workflows/schedule-watchdog.yml) | `23 * * * *` (iga tund) | Kontrollib, kas ajastatud jooks käivitus; käivitab vahelejäänu; haldab `stale-run` Issue't ja `STATUS.md` hoiatusriba; koristab vanad jooksulogid. |
| **Surnud linkide ja tõrkejooksude hoiatus** | [`dead-links-alert.yml`](.github/workflows/dead-links-alert.yml) | `41 5 * * *` (iga päev) | Avab/sulgab `wayback-blocked` Issue, kui 0%-õnnestumisega jooksusid on ≥ 3 (või < 3). Tõrkejooksuks loetakse vaid jooks, mis katab ≥ 10% nimekirjast (min 25 katset) – päeva lõpu jääkkordused (nt 0/8) ei ole blokeering. |
| **Nädala kokkuvõte** | [`weekly-digest.yml`](.github/workflows/weekly-digest.yml) | `7 6 * * 1` (esmaspäev) | `exports/weekly-digest.md`, `digests/<periood>.md` + `digests/index.json`, Issue. |
| **Kuukokkuvõte ja väljaanne** | [`monthly-release.yml`](.github/workflows/monthly-release.yml) | `41 6 1 * *` (1. kuupäev) | `exports/monthly-digest.md`, `digests/<YYYY-MM>.md`, GitHub Release + `exports.zip`. |
| **Aasta kokkuvõte** | [`yearly-digest.yml`](.github/workflows/yearly-digest.yml) | `43 6 1 1 *` (1. jaanuar) | `exports/yearly-digest.md`, `digests/<aasta>.md` (akna alguse aasta), Issue. |
| **Ajajoone tagantjärele täitmine** | [`backfill-timeline.yml`](.github/workflows/backfill-timeline.yml) | `17 4 * * 0` (pühapäev) | Täidab ajaloolised koosseisu ajajoone punktid (`state/roster-timeline.tsv`). |
| **GitHub Pages** | [`pages.yml`](.github/workflows/pages.yml) | push (paths) + `workflow_dispatch` | `build_api.py --prerender site/index.html`, kopeerib ekspordid `site/data/`, avaldab saidi. |
| **Saidi kvaliteet** | [`site-quality.yml`](.github/workflows/site-quality.yml) | push/PR `site/**` + nädalane cron (teisipäev 06:27) | axe-core + Lighthouse → `state/site-quality.json`. |
| **Lint ja kontroll** | [`lint.yml`](.github/workflows/lint.yml) | push/PR | bash -n, ShellCheck, ruff, mypy, `check_md.py`, cron'i ühtsus, YAML, nimekirjad, wiki, dedupe, suitsutest. |
| **Testid** | [`test.yml`](.github/workflows/test.yml) | push/PR | 367 ühiktesti + katvus (lävend 70%). |
| **SonarCloud** | [`sonarcloud.yml`](.github/workflows/sonarcloud.yml) | push (koodimuudatused) | Staatiline analüüs. |
| **Wiki sünkroonimine** | [`wiki-sync.yml`](.github/workflows/wiki-sync.yml) | push `wiki/**` | Kopeerib `wiki/*.md` GitHub Wiki'sse. |
| **PR-i URL-i kontroll** | [`pr-url-check.yml`](.github/workflows/pr-url-check.yml) | PR | Kontrollib uusi URL-e (vorming, duplikaadid). |
| **archive.today peegeldamine** | [`mirror-archive-today.yml`](.github/workflows/mirror-archive-today.yml) | käsitsi (`workflow_dispatch`) + nädalane piiratud cron (laupäev 03:17, limit 10) | Peegeldab lehed archive.today'sse (archive.ph) ja uuendab koondfaili `exports/archive-today.tsv` (commititakse). |
| **Dependabot automaatne liitmine** | [`dependabot-auto-merge.yml`](.github/workflows/dependabot-auto-merge.yml) | `pull_request` (ainult `dependabot[bot]` PR-id; vt märkus allpool) | Kinnitab ja lubab squash-liitmise (`--auto`); jätab vahele PR-id, mis muudavad seda töövoogu ennast. **NB! Varem `pull_request_target` – GitHub blokeerib selle avalikes repositooriumides alates 02.12.2026 (jooksud `startup_failure`).** |

Ajastus on **ankurdatud UTC-le**: iga leht teeb ühe eduka kontrolli ööpäevas,
kolm jooksu ööpäevas katavad kogu nimekirja. Ajastus ja `archive.sh`
`SCHEDULE_*` väärtused peavad kattuma (`lint.yml` kontrollib).

---

## 7. Skriptid → väljundid

| Skript | Mida teeb | Väljundid |
|---|---|---|
| [`archive.sh`](archive.sh) | Arhiveerib lehed Wayback Machine'i, haldab olekut ja aruandeid. | `STATUS.md`, `arhiiv/*.md`, `exports/snapshots.csv`, `exports/status.json`, `exports/events.xml`, `state/archive-*` |
| [`detect_isikkooseis.py`](detect_isikkooseis.py) | Isikkooseisu muutuste tuvastus Waybacki koopiatelt. | `ISIKKOOSEIS-MUUDATUSED.md`, `exports/roster-muudatused.{json,xml,csv}`, `exports/feed.json`, `exports/roster-<valdkond>.xml`, `exports/koosseis-ajajoon.json`, `state/roster-*` |
| [`roster_extract.py`](roster_extract.py) | Isikkooseisu ekstraktor (`detect_isikkooseis.py` sõltuvus; 4 tasandit: struktuur, tabel, heuristika, e-posti ankur). | (mälus — räsid `detect_isikkooseis.py` kaudu) |
| [`verify_snapshots.py`](verify_snapshots.py) | Kontrollib, kas koopiad on Waybackis olemas. | `state/snapshot-verify.tsv` |
| [`coverage_report.py`](coverage_report.py) | Katvus valdkondade kaupa. | `exports/coverage.json` |
| [`build_api.py`](build_api.py) | Ehitab avaliku andme-API ja eelrenderdab noscript-vaate. | `exports/index.json`, `asutused.json`, `link-rot.json`, `summary.json`, `badge.json`, `trend.json`, `watchlist.json`, `state/archive-trend.tsv`; `--prerender site/index.html` |
| [`dns_check.py`](dns_check.py) | Domeenide DNS-seis. | `exports/dns-status.json` |
| [`watchlist_log.py`](watchlist_log.py) | Nimekirjade muudatuste logi. | `state/watchlist-log.tsv`, `state/watchlist-state.tsv` |
| [`weekly_digest.py`](weekly_digest.py) | Nädala/kuu/aasta kokkuvõte (`--days 7/30/365`). | `exports/weekly-digest.md`, `exports/monthly-digest.md`, `exports/yearly-digest.md`, `digests/*`, `state/{weekly,monthly,yearly}-digest-state.json` |
| [`backfill_timeline.py`](backfill_timeline.py) · [`backfill_structure.py`](backfill_structure.py) | Ajalooliste andmete tagantjärele täitmine. | `state/roster-timeline.tsv`, ajaloolised kirjed |
| [`check_md.py`](check_md.py) | Genereeritud Markdowni tervisekontroll (suurus, ankrud, lingid, ajatempel). | kontrolli väljund (CI) |
| [`dedupe.sh`](dedupe.sh) | Nimekirjade duplikaatide kontroll/eemaldus. | `master.txt`, `community.txt` |
| [`verify_autorsus.sh`](verify_autorsus.sh) | Kontrollib autorluse deklaratsiooni allkirja. | kontrolli väljund |
| [`pr_url_check.py`](pr_url_check.py) | PR-i URL-i kontroll. | kontrolli väljund (CI) |
| [`watchdog.py`](watchdog.py) | Ajakava järelevalve arvutus ja `STATUS.md` hoiatusriba (schedule-watchdog.yml). | väljund `GITHUB_OUTPUT`-i + `STATUS.md` hoiatusriba |

---

## 8. Privaatsus ja ohutusreeglid

- **Originaallehti ei külastata** — kogu võrdlus toimub Wayback Machine'i
  koopiatelt; ka RSS/JSON-voogude kirje **põhilink viib Waybacki koopiale**
  (originaal-link on kirjelduses), et feed-lugeja eelvaatepäring ei läheks
  originaalserveri vastu.
- **Nimesid ei salvestata** — gitti jõuavad ainult sõrmejäljed (räsid), arvud ja
  viited (`state/roster-baseline.tsv`, `ISIKKOOSEIS-MUUDATUSED.md`).
- **k-anonüümsus** (`K_ANONYMITY = 5`) ja **julgeoleku-/jõustruktuuride
  väikeüksuste kõrgem lävi** (`SECURITY_MIN_ROSTER = 15`), kehtivad alates
  17.12.2026; künnisealused arvud maskeeritakse kõikjal (register, baasfail,
  ajajoon, „kahtlased tuvastused") ja seda kontrollib `tests/test_compliance.py`
  (vt [OIGUSLIK-ANALUUS.md](OIGUSLIK-ANALUUS.md) ptk 5.2, 8 p 10, 12–13).
- **Meedia välja jäetud** isikkooseisu võrdlusest (alarühm `Meedia`).
- Täielik õiguslik hinnang: [OIGUSLIK-ANALUUS.md](OIGUSLIK-ANALUUS.md) ·
  teavitused asutustele: [TEAVITUSED.md](TEAVITUSED.md) ·
  turvapõhimõtted: [SECURITY.md](SECURITY.md).

---

## 9. Käsiraamat ja õiguslikud dokumendid

| Fail | Sisu |
|---|---|
| [README.md](README.md) | Projekti peamine tutvustus ja kiirligipääs. |
| [wiki/Home.md](wiki/Home.md) | Käsiraamatu avaleht (sünkroonitakse GitHub Wiki'sse). |
| [wiki/Ajakirjaniku-kiirjuhend.md](wiki/Ajakirjaniku-kiirjuhend.md) | Ajakirjaniku kiirjuhend. |
| [wiki/Isikkooseisu-muudatuste-jalgimine.md](wiki/Isikkooseisu-muudatuste-jalgimine.md) | Isikkooseisu muudatuste jälgimine ja RSS. |
| [wiki/Metoodika-ja-piirangud.md](wiki/Metoodika-ja-piirangud.md) | Metoodika ja piirangud. |
| [wiki/Kogutavad-andmed-ja-kasutusjuhud.md](wiki/Kogutavad-andmed-ja-kasutusjuhud.md) | Kogutavad andmed ja kasutusjuhud. |
| [wiki/Oiguslik-alus-AvTS.md](wiki/Oiguslik-alus-AvTS.md) | Õiguslik alus (avaliku teabe seadus). |
| [wiki/Viitamine-ja-toendatavus.md](wiki/Viitamine-ja-toendatavus.md) | Viitamine ja tõendatavus. |
| [wiki/Kogukonna-panus.md](wiki/Kogukonna-panus.md) | Kogukonna panus (uute URL-ide lisamine). |
| [OIGUSLIK-ANALUUS.md](OIGUSLIK-ANALUUS.md) | Täielik õiguslik vastavushinnang. |
| [TEAVITUSED.md](TEAVITUSED.md) | Ametlikud teavitused asutustele. |
| [AUTORLUS.md](AUTORLUS.md) | Autorluse deklaratsioon (GPG-allkirjastatud). |
| [CHANGELOG.md](CHANGELOG.md) | Muudatuste ajalugu (Keep a Changelog). |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Kaastöö juhend. |

---

_Viimati uuendatud: `2026-12-26T14:40:00Z`_
