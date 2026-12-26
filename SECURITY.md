# Turvalisus

See dokument kirjeldab, kuidas selles projektis turvaprobleemidest teavitada
ning millised on projekti turvapõhimõtted.

## Turvaprobleemist teavitamine

Kui leiad turvaprobleemi, palun **ära avalda seda avaliku issue'na**.

Kasuta GitHubi privaatset teavitamist:

**Security → Report a vulnerability → Private vulnerability reporting**

või saada kirjeldus otse repositooriumi omanikule **Tambet Paide** ([@accessone67](https://github.com/accessone67)). Teavitus peaks sisaldama:

- probleemi kirjeldus,
- võimalusel reprodutseerimise sammud,
- mõju ulatus.

Vastan nii kiiresti kui võimalik ja kinnitan paranduse enne avalikustamist.

## Mis on turvaprobleemi ulatuses

- Skriptide (`archive.sh`, `dedupe.sh`, `detect_isikkooseis.py`,
  `roster_extract.py`) vead, mis võimaldavad volitamata muudatusi
  repositooriumis või tundlike andmete leket.
- Isikkooseisu andmete (nimed, ametikohad, kontaktandmed) lekkimine
  repositooriumisse – neid ei tohi gitti kirjutada.
- Saladuste (`IA_ACCESS_KEY`, `IA_SECRET_KEY`) lekkimine repositooriumi kaudu.
- Töövoo seadistuse vead, mis laiendavad õigusi üle vajaliku.

## Mis on väljaspool ulatust

- Internet Archive'i / Wayback Machine'i kättesaadavus või nende teenuste vead.
- Kolmandate osapoolte veebilehtede sisu või käitumine.
- GitHub Actions'i platvormi enda probleemid.
- Aegunud linkide olemasolu nimekirjades (need kommenteeritakse automaatselt
  välja ja neid proovitakse hiljem uuesti).

## Turvapõhimõtted

- **Saladusi ei hoita repositooriumis** – IA võtmed on ainult GitHub Secrets'is
  ja neid ei logita ega kirjutata ühtegi faili. Välise ajastaja (cron-job.org)
  `workflow_dispatch` token on **fine-grained PAT** (ainult `Actions:
  Read and write` sellele repositooriumile) ja seda hoitakse ainult
  cron-job.org seadistuses – mitte gitis.
- **Minimaalsed õigused** – arhiveerimistöövoog kasutab ainult
  `contents: write` (automaatne uuendus: `STATUS.md`, `state/`, `exports/` ja
  nimekirjad), `issues: write` (automaatsed teavitused: HTTP 401 ja
  isikkooseisu tuvastuse ebaõnnestumine) ning `actions: write` (GitHub Pages
  deploy käivitamine `gh workflow run pages.yml`-iga – vajalik, sest
  `GITHUB_TOKEN`-iga push ei käivita uusi töövooge). Teised
  töövood piiravad õigused oma töö minimaalselt vajalikuni.
- **Kogukonna sisend on piiratud** – välised panused lisatakse üksnes
  `community.txt` andmefaili ning pull requestid vaadatakse enne merge'imist üle.
- **Isikkooseisu andmeid ei salvestata** – isikkooseisu muutuste tuvastamine
  arvutab lehtedest ainult sõrmejäljed (räsid) ja isikute arvud; nimesid,
  ametikohti ega kontaktandmeid ei kirjutata gitti (vt `ISIKKOOSEIS-MUUDATUSED.md`,
  `state/roster-baseline.tsv`, `exports/roster-muudatused.json`).
- **Skript ei käivita välist koodi** – see töötleb ainult URL-ide nimekirju.
  Põhipipeline suhtleb üksnes `web.archive.org` API-ga (arhiveerimine ja
  isikkooseisu võrdlus); valikuline `mirror_archive_today.sh` suhtleb eraldi
  archive.today-sse (mitteametlik sisestuspunkt, ei mõjuta põhipipeline'i).

Projekti tegevuse õiguslik alus Avaliku teabe seaduse (AvTS) järgi on kirjeldatud
failis [`OIGUSLIK-ANALUUS.md`](OIGUSLIK-ANALUUS.md) ja inimkeelselt Wiki lehel
[Õiguslik alus (AvTS)](https://github.com/accessone67/eesti-veebiarhiveerija/wiki/Oiguslik-alus-AvTS).
Asutustele saadetud vabatahtlikud teavitused on dokumenteeritud failis
[`TEAVITUSED.md`](TEAVITUSED.md).

## Andmete eemaldamise taotlus

Kui arhiivis on leht, mis puudutab sinu isikuandmeid või autoriõigusi või mida
soovid muul õigustatud põhjusel eemaldada, täida avalik
[eemaldamistaotluse vorm](https://github.com/accessone67/eesti-veebiarhiveerija/issues/new?template=eemaldamistaotlus.yml)
või kirjuta otse repositooriumi omanikule.

NB! Projekti repositoorium talletab üksnes aadresse, nimesid, ajatempleid ja
statistikat – mitte lehtede sisu ega isikuandmeid. Lehtede täiskoopiad asuvad
Internet Archive'i Wayback Machine'is, kus kehtib selle enda
[eemaldamisprotsess](https://help.archive.org/help/how-do-i-request-to-remove-something-from-archive-org/).
