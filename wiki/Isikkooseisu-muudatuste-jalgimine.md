# Isikkooseisu muudatuste jälgimine

See leht selgitab, kuidas projekt tuvastab avaliku sektori asutuste
**isikkooseisu** (personali, kontaktide nimekirja) muutusi ja kuidas ajakirjanik
või kodanik saab neid muutusi mugavalt jälgida – ilma ühegi tehnilise oskuseta.

## Mis on isikkooseisu muudatus?

Paljud asutused avaldavad oma veebilehel kontaktide nimekirja: kes asutuses
töötab, mis ametikohal ja millised on kontaktandmed. Kui sealt keegi **lisandub**,
**lahkub** või kellegi **ametikoht muutub**, on see isikkooseisu muudatus – sageli
avaliku huvi seisukohalt oluline signaal (uued juhid, nõunikud, pressiesindajad,
struktuurimuutused).

## Kuidas muudatus tuvastatakse?

1. Arhiveerimispipeline salvestab iga lehe **üks kord ööpäevas**
   **Internet Archive'i Wayback Machine'i**.
2. Pärast arhiveerimist võrdleb eraldi skript iga lehe **viimast** arhiveeritud
   koopiat **eelmise õnnestunud** koopiaga.
3. Võrdlus toimub **ainult Wayback Machine'i hetktõmmistelt** – originaallehti ei
   külastata. Lehe isikkooseisust arvutatakse **sõrmejälg** (rüsi), mida
   võrreldakse; nimesid ega ametikohti süsteem **gitti ei salvesta**.
   Isikkooseisu ekstraktib `roster_extract.py` nelja tasandi liiduna: struktuur
   (`data-employee-name`, JSON, `/ametnik/<nimi.slug>` lingid nt
   politsei.ee/rescue.ee lehtedel), tabel (`<tr>` read), heuristika (tekstiread
   ±3 kontekstiga) ja e-posti ankur (`eesnimi.perekonnanimi@domeen`).
4. Kui sõrmejälg muutus, kirjutatakse sellest kumulatiivne märge koos
   **Wayback Machine'i viitega** ja **originaallehe lingiga**.

Tuvastus **ei hõlma meediaväljaandeid** (uudised, tele/raadio, ajakirjad) –
nende toimetus ei ole asutuse personalinimekiri, mida projekt jälgiks. Meedia
jäetakse vaikimisi alarühma `Meedia` järgi välja.

**Privaatsuskaitse:** rakendatud on **k-anonüümsus** (`K_ANONYMITY = 5`) – alla
5 isiku jäävaid lahtreid (enne või pärast) ei võrrelda ega avaldata. Lisaks
jäetakse **julgeoleku-/jõustruktuuride väikeüksused** (politsei, piirivalve,
kaitsevägi, Kaitseliit, pääste, sisekontroll jne) vaikimisi võrdlusest ja
avaldamisest välja kõrgema lävega (`SECURITY_MIN_ROSTER = 15`), sest seal võiks
väike arv koos avaliku kontaktlehega võimaldada kaudset tuvastamist.

> **Ajaline märkus:** need künnised lisati **17.12.2026**. Registris on veel
> vähesed enne seda kuupäeva tuvastatud ajaloolised kirjed (mõned alla 5 isiku,
> mõned julgeoleku-väikeüksused alla 15), mis on loodud tolleaegse loogikaga ega
> ole kumulatiivsest registrist kustutatud. Kõik pärast 17.12.2026 lisandunud
> kirjed järgivad künniseid.

**Iga leht teeb ühe eduka kontrolli ööpäevas** (UTC kalendripäeva ankur, sama
loogika nagu arhiveerimistsüklis): lehed, mida on juba **täna** edukalt
kontrollitud, jäetakse vahele ja neid ei laeta uuesti alla – nii ei korrata
sama päeva jooksul juba tehtud tööd.

Wayback Machine'i päringud tehakse projekti Internet Archive'i **API-võtmega**
(kõrgem limiit, väiksem blokeeringuoht) ja **rahuliku tempoga**
(≈15 päringut/min), et mitte ületada Wayback Machine'i limiiti ega saada
ajutist "Connection refused" blokeeringut. Võtme puudumisel või aegumisel
jätkub töö automaatselt anonüümselt. Soovi korral saab töövoo käima panna ka
läbi **proxy** (`HTTPS_PROXY`/`HTTP_PROXY` secretid), kui Internet Archive
GitHubi datacenter-IP-d blokib.

**Privaatsus:** giti salvestatakse ainult räsid, arvud, URL-id ja ajatemplid.
CDX-vahemälu (`state/roster-cdx-cache.tsv`) sisaldab **ainult** lehtede URL-e
ja Waybacki ajatempleid – sinna ei kirjutata lehtede HTML-i, nimesid, ametikohti
ega muid isikuandmeid.

**Tervisehoiatused:** kui tuvastus ei töötle ühtki lehte või üle poole lehtedest
ebaõnnestub, kirjutab skript GitHub Actions'i jooksu `::warning::` annotatsiooni –
nii ei jää detecti vaikne seiskumine märkamatuks, ilma et kogu töövoog punaseks
läheks.

> ℹ️ **Mis jääb alles?** Ainult viide muutusele: asutuse nimi, muutuse tüüp,
> isikute arvu muutus (enne → pärast) ning lingid arhiveeritud koopiatele ja
> originaallehele. Konkreetseid nimesid, e-poste ega telefoninumbreid ei kopeerita.

## Kust muutusi näeb?

| Mida vajad? | Link | Milleks? |
|---|---|---|
| 👥 **Muudatuste logi** | [ISIKKOOSEIS-MUUDATUSED.md](https://github.com/accessone67/eesti-veebiarhiveerija/blob/main/ISIKKOOSEIS-MUUDATUSED.md) | Kumulatiivne, inimloetav nimekiri kõigist tuvastatud muutustest. |
| 🔔 **RSS-voog** | [roster-muudatused.xml](https://raw.githubusercontent.com/accessone67/eesti-veebiarhiveerija/main/exports/roster-muudatused.xml) | Telli oma RSS-lugejasse ja saad muudatustest automaatselt teada. |
| 🧾 **JSON Feed** | [feed.json](https://raw.githubusercontent.com/accessone67/eesti-veebiarhiveerija/main/exports/feed.json) | Sama sisu masinloetavalt (JSON Feed 1.1) – skriptidele ja rakendustele. |
| 🗂️ **Valdkondlikud RSS-voogud** | [roster-riik.xml](https://raw.githubusercontent.com/accessone67/eesti-veebiarhiveerija/main/exports/roster-riik.xml) · [roster-maakonnad.xml](https://raw.githubusercontent.com/accessone67/eesti-veebiarhiveerija/main/exports/roster-maakonnad.xml) | Telli ainult sind huvitav valdkond (riigiasutused või kohalikud omavalitsused). |
| 🗓️ **Nädala kokkuvõte** | [weekly-digest.md](https://raw.githubusercontent.com/accessone67/eesti-veebiarhiveerija/main/exports/weekly-digest.md) | Ühe lehe kokkuvõte viimasest nädalast (muudatused, saldo, jooksude seis). |
| 🧮 **Asutuste koond + ajajoon** | [asutused.json](https://raw.githubusercontent.com/accessone67/eesti-veebiarhiveerija/main/exports/asutused.json) · [koosseis-ajajoon.json](https://raw.githubusercontent.com/accessone67/eesti-veebiarhiveerija/main/exports/koosseis-ajajoon.json) | Asutuse olek, muutuste arv ja isikute arv ajas (ainult k-anonüümsuse läve ületavad arvud). |
| 🔍 **Kuidas ise kontrollida** | [kontrolli.html](https://accessone67.github.io/eesti-veebiarhiveerija/kontrolli.html) | Räsi ja allkirjade kontrollimise juhend + SHA-256 kalkulaator brauseris. |
| 📑 **Muudatuste register (CSV)** | [roster-muudatused.csv](https://raw.githubusercontent.com/accessone67/eesti-veebiarhiveerija/main/exports/roster-muudatused.csv) | Ava Excelis või Google Sheetsis ja tee oma analüüs. |
| 🌐 **Veebivaade** | [accessone67.github.io/eesti-veebiarhiveerija](https://accessone67.github.io/eesti-veebiarhiveerija/) | Puu vaates on 👥 märk lehtedel, mille isikkooseis on muutunud viimase **7 päeva** jooksul. **Muutused** vahekaardil saad valida ajavahemikku (24 h / 7 p / 30 p), muutuse liiki (👥 koosseis / 📋 ametikohad), otsida asutuse nime järgi ja klõpsata asutusel, et näha kõiki selle asutuse muutusi ühes aknas. **Asutused** vahekaardil on klikitavad kõik asutused (ka need, kellel muudatusi pole) ja **Sündmused** vahekaardil viib kirje pealkiri Waybacki ajalukku. |
| 📊 **Alusandmed** | [snapshots.csv](https://raw.githubusercontent.com/accessone67/eesti-veebiarhiveerija/main/exports/snapshots.csv) | Kõikide lehtede hetkeseis ja viited koopiatele. |

## Kuidas RSS-voogu tellida?

1. Kopeeri voo aadress:
   `https://raw.githubusercontent.com/accessone67/eesti-veebiarhiveerija/main/exports/roster-muudatused.xml`
2. Ava oma RSS-lugeja (näiteks Feedly, Inoreader, NewsBlur, Thunderbird või
   mõni mobiilirakendus) ja vali **Lisa voog / Subscribe**.
3. Kleebi aadress ja kinnita. Edaspidi näed uued isikkooseisu muudatused
   automaatselt, nagu uudiste pealkirju.

### Kõige lihtsam viis Chrome'is – laiendus „The RSS Aggregator“

Chrome'i (või Edge'i) kasutajale on kõige mugavam tellida otse brauseris, ilma
eraldi lugeja kontot loomata:

1. Lisa Chrome'i tasuta laiendus
   [**The RSS Aggregator**](https://chromewebstore.google.com/detail/the-rss-aggregator/ffhafkagcdhnhamiaecajogjcfgienom?hl=en)
   (klõpsa lehel **Add to Chrome**).
2. Mine otse RSS-lingile:
   `https://raw.githubusercontent.com/accessone67/eesti-veebiarhiveerija/main/exports/roster-muudatused.xml`
3. Laiendus tunneb voo automaatselt ära ja näitab nuppu **Subscribe**.
4. Klõpsa **Subscribe** – voog lisatakse sinu loendisse ja edaspidi näed
   uued isikkooseisu muudatused laienduse ikoonil, kus kuvatakse ka lugemata
   kirjete arv.

Iga voo kirje sisaldab:

- asutuse nime ja muutuse tüüpi (koosseis või ametikohad),
- **muutuse suunda arvudena**: kui mitu isikut *lisandus* või *lahkus* ning kui
  mitmel isikul *ametikoht muutus* (nimesid seejuures ei avaldata),
- **põhilink viib Wayback Machine'i arhiveeritud koopiale** (nii ei tee
  feed-lugeja eelvaatepildi päringut originaalserveri vastu), lisaks lingid
  arhiveeritud koopiatele (enne ja pärast),
- linki **originaallehele** (kirjelduses, „Originaal: …"),
- isikute arvu muutust (enne → pärast).

## Kuidas muutust kontrollida ja artiklis viidata?

1. Ava muudatuste logis huvipakkuv rida.
2. Klõpsa lingil **„pärast“** – see avab Wayback Machine'is täpse arhiveeritud
   koopia hetkest, mil muutus tuvastati.
3. Võrdle lingiga **„enne“** – nii näed, mis on kahe koopia vahel muutunud.
4. Artiklis viita arhiveeritud koopiale (Waybacki link on püsiv ja tõendusjõuline);
   originaallehe link näitab, kus leht praegu asub.

Täpsemad viitamisjuhised: [Viitamine ja tõendatavus](Viitamine-ja-toendatavus).

## Mida süsteem teadlikult EI tee

- **Ei salvesta nimesid ega ametikohti** giti loetaval kujul – ainult sõrmejäljed,
  arvud ja viited.
- **Ei külasta originaallehti** muutuste tuvastamisel – kogu võrdlus toimub
  Wayback Machine'i arhiveeritud koopiate põhjal.
- **Ei kustuta vanu kandeid** – muudatuste logi ja RSS-voog on kumulatiivsed,
  ajalugu jääb alles.
- **Ei kuuluta kahtlaseid hüppeid muutuseks** – kui isikute arv muutub järsult
  üle 50% või leht on tühi, loetakse see pigem lehe/parseri tõrkeks kui
  personalimuutuseks ja seda ei avaldata logis.

Isikkooseisu jälgimise õiguslik alus ja selle vastavus Avaliku teabe seadusele
(AvTS) ning isikuandmete kaitse põhimõtetele on selgitatud lehel
[Õiguslik alus (AvTS)](Oiguslik-alus-AvTS).
