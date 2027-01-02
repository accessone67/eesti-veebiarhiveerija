#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
detect_isikkooseis.py — isikkooseisu (personali) muutuste tuvastamine
Wayback Machine'i hetketõmmistelt, ilma originaallehti külastamata.

Tööpõhimõte
-----------
1. Loeb arhiveerimispipeline'i väljundi `exports/snapshots.csv` (veerg
   `ava_koopia_url` on täpne Wayback Machine'i hetketõmmise URL).
2. Laeb iga lehe kohta toore HTML-i Waybackist (URL-i `id_` kuju), mitte kunagi
   originaalserverist.
3. Arvutab isikkooseisu sõrmejälje (koosseisu_sha + ametite_sha + isikute arv)
   mooduli `roster_extract.py` abil. Nimesid EI salvestata kuhugi giti.
4. Võrdleb sõrmejälge eelmise eduka hetktõmmisega:
   - baseline on failis `state/roster-baseline.tsv` (ainult hashid, arvud, viited);
   - kui baseline puudub, otsitakse eelmine õnnestunud hetktõmmis Waybacki CDX
     API-st ja võrreldakse selle vastu (kõige värskem, mis õnnestus).
5. Muutuse korral:
   - lisab kande kumulatiivsesse `ISIKKOOSEIS-MUUDATUSED.md`-sse (ainult viited),
   - lisab kande `exports/roster-muudatused.json`-i (masinloetav ajalugu),
   - genereerib RSS-voo `exports/roster-muudatused.xml` (feed-lugejatele),
   - genereerib JSON Feedi `exports/feed.json` (kaasaegsemad lugejad/API-d),
   - genereerib CSV-registri `exports/roster-muudatused.csv` (tabelarvutus).

Ohutusreeglid (võrreldes eelmisega):
   - originaal URL-e EI külastata – kogu diff toimub Waybackist;
   - gitti EI salvestata loetavat isikkooseisu (nimesid/ametikohti);
   - `puudub` (0 isikut) lehti ei diffta;
   - k-anonüümsus: alla `K_ANONYMITY` isiku lahtreid (enne või pärast) ei
     võrrelda ega avaldata, et välistada kaudne isikute tuvastamine;
   - julgeoleku-/jõustruktuuride VÄIKEÜKSUSI (politsei, piirivalve, kaitsevägi,
     Kaitseliit, pääste, sisekontroll jne) ei võrrelda ega avaldata vaikimisi
     üldse – nende lävi on `SECURITY_MIN_ROSTER` (kõrgem kui üldine k-anonüümsus);
   - > 50% hüpe isikute arvus loetakse KAHTLASEKS (parseri tõrge, mitte
     personalimuutus) ja seda ei avaldata .md/RSS-väljundis.

Kasutus
-------
    python3 detect_isikkooseis.py                         # tootmisrežiim (vaikimisi 1 lõim, 4 s vahe)
    python3 detect_isikkooseis.py --workers 8             # rohkem paralleelsust (NB! uputab Waybacki ja toob soft-bani)
    python3 detect_isikkooseis.py --workers 1             # järjestikune (konservatiivne, soovitatav)
    python3 detect_isikkooseis.py --dry-run               # kuivkäivitus
    python3 detect_isikkooseis.py --limit 5               # ainult 5 lehte (test)
    python3 detect_isikkooseis.py --max-runtime 1500      # graatsiline peatus + osalised tulemused
    python3 detect_isikkooseis.py --timeout 20            # lühem võrguaeg (vaikimisi 20 s)
    python3 detect_isikkooseis.py --include-media         # kaasa ka meediaväljaanded

Meediaväljaanded (alarühmas 'Meedia') jäetakse vaikimisi vahele – nende toimetus
ei ole asutuse personalinimekiri, mida projekt jälgiks.

Timeoutikindlus: skript salvestab tulemusi jooksvalt (--checkpoint-interval,
vaikimisi 25) ning lõpetab SIGTERM/SIGINT või --max-runtime saabudes graatsiliselt,
säilitades senise baasi/ajaloo.

Kohalik testimine kahe päeva kaustadega (võrguvaba):
    python3 detect_isikkooseis.py \
        --local-current  ../tulemus/archivefast \
        --local-previous "../../archive_downloader/snapshots_html (Copy)" \
        --snapshots-csv  exports/snapshots.csv
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import html
import json
import os
import random
import re
import shutil
import signal
import socket
import ssl
import subprocess
import sys
import threading
import time
import traceback
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import zlib
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait as futures_wait
from datetime import datetime, timedelta, timezone

try:
    from zoneinfo import ZoneInfo  # Python 3.9+
    TALLINN_TZ: ZoneInfo | None = ZoneInfo("Europe/Tallinn")
except Exception:  # pragma: no cover – fallback, kui tzdata puudub
    TALLINN_TZ = None

import roster_extract

# -----------------------------------------------------------------------------
# IPv4 eelistus urllib-ile (vastab curl fallback'i `-4` lipule)
# -----------------------------------------------------------------------------
# GitHubi hosted runnerite (Azure datacenter) IPv6-trajektoor web.archive.org-i
# on logide põhjal ebausaldusväärne: urllib saab IPv6 kaudu kas "Connection
# refused" (soft-ban sümptom) või timeouti, samal ajal kui `curl -4` (IPv4)
# jõuab läbi. Suuname protsessi getaddrinfo päringud IPv4-le, et urllib
# käituks nagu curl -4 ega raiskaks aega IPv6 katsetele. Skript suhtleb
# võrgu kaudu ainult web.archive.org-iga, seega on protsessiülene eelistus
# ohutu (kohalikud faililugemised ei puuduta getaddrinfo't).
_ORIG_GETADDRINFO = socket.getaddrinfo


def _getaddrinfo_ipv4(host, port, family=0, type=0, proto=0, flags=0):
    """Nagu socket.getaddrinfo, aga sunnib aadressipereks AF_INET (IPv4)."""
    return _ORIG_GETADDRINFO(host, port, socket.AF_INET, type, proto, flags)


socket.getaddrinfo = _getaddrinfo_ipv4

# -----------------------------------------------------------------------------
# Seaded
# -----------------------------------------------------------------------------
USER_AGENT = "eesti-veebiarhiveerija/1.0 (+https://github.com/accessone67/eesti-veebiarhiveerija)"
DEFAULT_CATEGORY = "Eesti avalik veeb"
# Avalik veebivaade (asutuse vaate sügavlinkide jaoks).
SITE_URL = "https://accessone67.github.io/eesti-veebiarhiveerija"

# Tervisehoiatuse miinimumvalim: kui jooks töötles vähem kui nii mitu lehte
# (nt päeva lõpus jäi järele 2 lehte), ei ole 100% tõrge „suur osa lehtedest”
# ega anna informatiivset hoiatust.
HEALTH_MIN_SAMPLE = 10

# Domeenid, mida vaikimisi ignoreeritakse (sama poliitika nagu allalaadimisskriptil).
# Eesti.ee riigiportaal on SPA, mille kontaktandmed laetakse alles brauseris –
# toor-Waybacki HTML on tühi ja sellest pole midagi võrrelda.
IGNORED_DOMAINS = ("eesti.ee",)

# Alarühmade nimetuskomponent, mille korral isikkooseisu EI tuvastata.
# Meediaväljaanded (uudised, tele/raadio, ajakirjad) pole personalinimekirjadega
# asutused – nende "isikkooseis" oleks toimetus, mida me ei jälgi.
MEDIA_GROUP_MARKERS = ("Meedia",)

# k-anonüümsus: üksuse isikkooseisu lahter avaldatakse ainult siis, kui mõlemad
# pooled ("enne" JA "pärast") sisaldavad vähemalt nii palju isikuid. Väiksemad
# lahtrid võimaldaksid koos avaliku kontaktlehega kaudset isikute tuvastamist.
K_ANONYMITY = 5

# Julgeoleku-/jõustruktuuride (politsei, piirivalve, kaitsevägi, Kaitseliit, pääste,
# sisekontroll jne) üksused on tundlikumad. Nende VÄIKEÜKSUSI ei võrrelda ega
# avaldata vaikimisi üldse – lävi on kõrgem kui üldine k-anonüümsus.
SECURITY_MIN_ROSTER = 15

# Alarühma teekomponendid, mille korral loetakse leht julgeoleku-/jõustruktuuri
# üksuseks. Katab nii "Riik - Jõustruktuurid ja staabid" haru (kaitsevägi, Kapo,
# Välisluureamet, Kaitseliit, PPA staap, pääste/kriisihaldus, õiguskaitse ja
# justiits) kui ka maakondlikud "Politsei" ja "Pääste" harud (prefektuurid,
# jaoskonnad, komandod, talitused ja grupid).
# NB! Võrdlus on NIHUTAMATU (väiketähtedega alamstring kogu alarühmast), mitte
# täpne komponendivõrdlus: kui keegi nimetab master.txt-s pealkirja ümber
# (nt „Politsei" → „Politsei ja piirivalve"), langes varem lävi KÕRGELT (15)
# tagasi üldisele (5) ja politsei-/päästeüksuste väikearvud hakkasid avalduma.
SECURITY_GROUP_MARKERS = ("jõustruktuur", "politsei", "pääste", "piirivalve",
                          "kaitsevägi", "vangla")


def is_ignored_domain(url: str) -> bool:
    """Kas URL-i host on (või kuulub) ignoreeritud domeeni alla."""
    host = (urllib.parse.urlsplit(url).hostname or "").lower()
    return any(host == d or host.endswith("." + d) for d in IGNORED_DOMAINS)


def _has_marker(subgroup: str, markers: tuple) -> bool:
    """Kas alarühma tekst sisaldab mõnda märksõna (väiketäht, alamstring)."""
    low = (subgroup or "").lower()
    return any(m.lower() in low for m in markers)


def is_media_group(subgroup: str) -> bool:
    """Kas alarühm märgib meediaväljaannet (nt 'Riik - Meedia - ...')."""
    return _has_marker(subgroup, MEDIA_GROUP_MARKERS)


def is_security_group(subgroup: str) -> bool:
    """Kas alarühm märgib julgeoleku-/jõustruktuuri üksust (politsei, pääste, ...).

    Katab nii „Riik - Jõustruktuurid ja staabid" haru kui ka maakondlikud
    „Politsei" ja „Pääste" harud (prefektuurid, jaoskonnad, komandod, talitused,
    grupid). Võrdlus on NIHUTAMATU alamstring: pealkirja ümbernimetamine
    („Politsei" → „Politsei ja piirivalve") ei langeta enam k-anonüümsuse läve.
    """
    return _has_marker(subgroup, SECURITY_GROUP_MARKERS)


def publishable_roster_count(count: int | None, min_roster: int = K_ANONYMITY) -> int | None:
    """Avaldatav isikute arv: alla künnise (1 … min_roster-1) → ``None`` (maskitud).

    K-anonüümsuse reegel: üksuse täpset isikute arvu, mis jääb alla läve
    (üldine ``K_ANONYMITY``, julgeolekuüksusel ``SECURITY_MIN_ROSTER``), ei
    avaldata – ka mitte baasfailis ega „kahtlaste tuvastuste" tabelis.
    Null (0) jääb 0-ks: „isikkooseisu ei tuvastatud" ei ole isikuandmed ega
    võimalda kedagi tuvastada.
    """
    if count is None:
        return None
    n = int(count)
    if 0 < n < min_roster:
        return None
    return n


def _skip_if_checked_today(prev_row: dict | None, wayback_ts: str,
                           today_utc: str) -> bool:
    """Kas leht tuleb selles jooksus vahele jätta (juba täna tehtud).

    Sama loogika nagu `archive.sh` ööpäevane tsükkel: ankur on **UTC
    kalendripäeval**, mitte libiseval 24 h aknal (libisev aken triivib).
    Leht on "täna juba tehtud", kui tema viimane edukas kontroll
    (`viimane_kontroll_iso`) jääb tänasesse UTC päeva. Lisaks kehtib
    idempotentsus: sama hetktõmmist ei võrrelda kunagi uuesti.
    """
    if prev_row is None:
        return False
    if (prev_row.get("wayback_ts") or "") == (wayback_ts or ""):
        return True
    checked_iso = (prev_row.get("viimane_kontroll_iso") or "").strip()
    if checked_iso and checked_iso[:10] == today_utc:
        return True
    return False


class RateLimiter:
    """Globaalne, lõimeturvaline päringupiiraja web.archive.org päringutele.

    Garanteerib, et kahe Waybacki päringu alguse vahel jääb vähemalt
    `min_interval` sekundit – see kehtib ka paralleelsete töölõimede korral,
    nii et `--workers` kiirendab, aga serverit ei uputata.

    Lisaks peab arvet järjestikuste tõrgete kohta (connection refused,
    429/5xx, timeout). Kui neid koguneb üle `circuit_break_limit`, tehakse
    pikem paus (cooldown). Wayback Machine paneb liiga kiire kliendi
    tulemüüri taha ja see paistab "Connection refused"-ina (soft-ban), mis
    kestab minuteid – seepärast on cooldown vaikimisi 300 s, mitte sekundid.
    """

    def __init__(self, min_interval: float,
                 circuit_break_limit: int = 8, circuit_cooldown: float = 300.0) -> None:
        self.min_interval = max(0.0, min_interval)
        self.circuit_break_limit = max(1, circuit_break_limit)
        self.circuit_cooldown = max(0.0, circuit_cooldown)
        self._lock = threading.Lock()
        self._next = 0.0
        self._consecutive_failures = 0

    def acquire(self) -> None:
        with self._lock:
            now = time.monotonic()
            wait = self._next - now
            if wait > 0:
                time.sleep(wait)
            self._next = time.monotonic() + self.min_interval

    def penalize(self, wait_seconds: float) -> None:
        """Pärast 429/5xx lükka järgmine lubatud päring kaugemale."""
        with self._lock:
            target = time.monotonic() + max(wait_seconds, self.min_interval)
            if target > self._next:
                self._next = target

    def register_success(self) -> None:
        """Õnnestunud päring lähtestab tõrgete loenduri."""
        with self._lock:
            self._consecutive_failures = 0

    def register_failure(self) -> None:
        with self._lock:
            self._consecutive_failures += 1

    def maybe_circuit_break(self) -> bool:
        """Kui tõrkeid on liiga palju järjest, lükka järgmine päring kaugemale.

        Tagastab True, kui kaitselüliti rakendus (ja loendur lähtestati).
        """
        with self._lock:
            if self._consecutive_failures >= self.circuit_break_limit:
                self._consecutive_failures = 0
                target = time.monotonic() + self.circuit_cooldown
                if target > self._next:
                    self._next = target
                return True
            return False

# Wayback Machine'i vealehed, mida ei tohi päris HTML-ina parsida.
WAYBACK_MISSING_MARKERS = (
    b"Wayback Machine has not archived that URL",
    b"This URL has been excluded from the Wayback Machine",
    b"This page is temporarily unavailable",
    b"Wayback Machine is temporarily unavailable",
)

# RFC 822 kuupäev RSS-i pubDate jaoks (UTC).
_WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
           "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_utc(iso: str) -> datetime:
    return datetime.strptime(iso.replace("Z", "+00:00"), "%Y-%m-%dT%H:%M:%S%z")


def safe_parse_utc(iso: str) -> datetime:
    """Nagu parse_utc, aga ei viska kunagi – vigase kuupäeva korral 'now'.

    Kaitseb aastatepikkuse töö puhul käsitsi rikutud/pärandandmete eest.
    """
    try:
        return parse_utc(iso)
    except Exception:
        return datetime.now(timezone.utc)


def estonian_time(utc_dt: datetime) -> datetime:
    """UTC -> Eesti kohalik aeg (EET/EEST), fallback +2 h."""
    if TALLINN_TZ is not None:
        return utc_dt.astimezone(TALLINN_TZ)
    return utc_dt + timedelta(hours=2)


def rfc822_local(utc_dt: datetime) -> str:
    """RFC 822 kuupäev Eesti kohalikus ajavööndis (EET/EEST), nt
    'Mon, 14 Dec 2026 10:06:35 +0200'. RSS-i pubDate/lastBuildDate jaoks."""
    if TALLINN_TZ is not None:
        local = utc_dt.astimezone(TALLINN_TZ)
        offset = local.strftime("%z")
    else:  # pragma: no cover – fallback, kui tzdata puudub
        local = utc_dt + timedelta(hours=2)
        offset = "+0200"
    return "%s, %02d %s %04d %02d:%02d:%02d %s" % (
        _WEEKDAYS[local.weekday()], local.day, _MONTHS[local.month - 1],
        local.year, local.hour, local.minute, local.second, offset)


def ts_to_iso(ts: str) -> str:
    """Waybacki 14-kohaline ajatempel -> ISO 8601."""
    if len(ts) < 14:
        return ""
    return "%s-%s-%sT%s:%s:%sZ" % (ts[0:4], ts[4:6], ts[6:8], ts[8:10], ts[10:12], ts[12:14])


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


# -----------------------------------------------------------------------------
# Waybacki URL-id
# -----------------------------------------------------------------------------
WAYBACK_RE = re.compile(r"^(https?://web\.archive\.org/web/(\d+))/")


def wayback_ts_from_url(ava_url: str) -> str:
    m = WAYBACK_RE.match(ava_url)
    return m.group(2) if m else ""


def strip_fragment(url: str) -> str:
    """Eemaldab URL-i fragmendi (`#...`) – Waybacki CDX ja toorlaadimine seda ei vaja."""
    return url.split("#", 1)[0]


def raw_wayback_url(ava_url: str) -> str:
    """`.../web/<ts>/<orig>` -> `.../web/<ts>id_/<orig>` (toororiginaal)."""
    m = WAYBACK_RE.match(ava_url)
    if not m:
        return strip_fragment(ava_url)
    return strip_fragment(ava_url[:m.end(1)] + "id_" + ava_url[m.end(1):])


def wayback_snapshot_url(ts: str, original: str) -> str:
    return "https://web.archive.org/web/%s/%s" % (ts, original)


# -----------------------------------------------------------------------------
# Võrguabi
# -----------------------------------------------------------------------------
def _decode_content(data: bytes) -> bytes:
    """Lahti pakib Waybacki `id_` sisu (gzip/zlib), kui see on pakitud.

    urllib ei dekompresseeri automaatselt. Toetame gzip + zlib/deflate, et skript
    püsiks töös ka siis, kui Internet Archive tulevikus pakkimisviisi muudab.
    """
    if not data:
        return data
    if data[:2] == b"\x1f\x8b":
        try:
            return gzip.decompress(data)
        except Exception:
            return data
    if data[:2] in (b"\x78\x9c", b"\x78\x01", b"\x78\xda"):
        try:
            return zlib.decompress(data)
        except Exception:
            return data
    return data


def _auth_header() -> dict:
    """Internet Archive'i LOW-autentimispäis, kui IA võtmed on keskkonnas.

    Wayback Machine tõstab autenditud päringute limiiti ja ei pane neid nii
    kergesti tulemüüri taha ("Connection refused" soft-ban). Võtmed on samad,
    mida kasutab archive.sh (IA_ACCESS_KEY / IA_SECRET_KEY); puudumisel jääb
    käitumine anonüümseks nagu varem.
    """
    acc = os.environ.get("IA_ACCESS_KEY", "").strip()
    sec = os.environ.get("IA_SECRET_KEY", "").strip()
    if acc and sec:
        return {"Authorization": "LOW %s:%s" % (acc, sec)}
    return {}


def _curl_get(url: str, timeout: int) -> bytes | None:
    """Varuallalaadimine curl-iga (sama transport, mida kasutab archive.sh).

    Kasutatakse siis, kui urllib saab Waybackilt "Connection refused" (soft-ban):
    curl läbiräägib ühenduse teistmoodi ja on GitHub Actions'i runneritel sageli
    usaldusväärsem. Tagastab toored baidid või None (curl puudub / ebaõnnestus).
    """
    if shutil.which("curl") is None:
        return None
    acc = os.environ.get("IA_ACCESS_KEY", "").strip()
    sec = os.environ.get("IA_SECRET_KEY", "").strip()
    cmd = ["curl", "-sS", "-4", "-L", "--fail",
           "--connect-timeout", "15",
           "--max-time", str(timeout),
           "-H", "User-Agent: %s" % USER_AGENT]
    if acc and sec:
        cmd += ["-H", "Authorization: LOW %s:%s" % (acc, sec)]
    cmd += ["--", url]
    try:
        proc = subprocess.run(cmd, capture_output=True, check=False, timeout=timeout + 10)
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout


def _is_connection_refused(err: Exception) -> bool:
    """Kas tegu on TCP-taseme "Connection refused" (Errno 111) veaga.

    See on Waybacki soft-ban/IP-bloki sümptom, mitte hetkeline kõikumine:
    sekundite-minutite jooksul uuesti proovimine seda ei lahenda.
    """
    if isinstance(err, urllib.error.URLError):
        reason = err.reason
        if isinstance(reason, ConnectionRefusedError):
            return True
        if isinstance(reason, OSError) and getattr(reason, "errno", None) == 111:
            return True
    return False


def _is_ssl_handshake_error(err: Exception) -> bool:
    """Kas tegu on TLS-kätluse tõrkega (nt 'handshake operation timed out').

    Ka see on ühenduse loomise tõrge, mitte lehe sisu probleem – seda ei tasu
    samas jooksus korduvalt uuesti proovida.
    """
    if isinstance(err, urllib.error.URLError):
        return isinstance(err.reason, ssl.SSLError)
    return isinstance(err, ssl.SSLError)


def _is_timeout(err: Exception) -> bool:
    """Kas tegu on aegumisega (timeout), mitte lehe sisu- ega HTTP-veaga.

    Wayback Machine'i aeglane vastus (sh GitHubi datacenter-IP tuntud
    IPv6/ühenduseprobleem, mille tõttu urllib jääb 20 s-ks rippuma, samal ajal
    kui `curl -4` jõuab läbi) ei parane samas jooksus sama URL-i urllib-iga
    mitu korda uuesti proovides. Tõhus taastumistee on juba olemas – curl
    fallback (IPv4) esimesel katsel. Kui ka see ebaõnnestub, on korduskatsed
    puhas ajaeelarve põletamine: leht tuleb järgmises ööpäevatsüklis uuesti
    proovimisele. Seetõttu loeme timeouti kiire ebaõnnestumise vääriliseks
    nagu connection refused / TLS-kätlust.
    """
    if isinstance(err, urllib.error.URLError):
        return isinstance(err.reason, TimeoutError)
    return isinstance(err, TimeoutError)


def _should_fail_fast(err: Exception) -> bool:
    """Ühenduse loomise/edastuse tõrked → ära põleta eelarvet kasututele kordustele."""
    return _is_connection_refused(err) or _is_ssl_handshake_error(err) or _is_timeout(err)


def _failure_kind(err: Exception | None) -> str:
    """Liigitab vea lühikeseks sildiks (ainult diagnostika jaoks)."""
    if err is None:
        return "unknown"
    if isinstance(err, urllib.error.HTTPError):
        return "http_%d" % err.code
    if isinstance(err, urllib.error.URLError):
        reason = err.reason
        if isinstance(reason, ConnectionRefusedError) or (
                isinstance(reason, OSError) and getattr(reason, "errno", None) == 111):
            return "connection_refused"
        if isinstance(reason, ssl.SSLError):
            return "ssl_handshake"
        if isinstance(reason, TimeoutError):
            return "timeout"
        return "url_error"
    if isinstance(err, ssl.SSLError):
        return "ssl_handshake"
    if isinstance(err, TimeoutError):
        return "timeout"
    return "other"


# Veatüüpide loendurid (AINULT arvud, mitte lehe sisu ega isikuandmed).
_FAILURE_COUNTS: dict[str, int] = {}
_FAILURE_LOCK = threading.Lock()


def _count_failure(kind: str) -> None:
    with _FAILURE_LOCK:
        _FAILURE_COUNTS[kind] = _FAILURE_COUNTS.get(kind, 0) + 1


def _failure_summary() -> str:
    with _FAILURE_LOCK:
        if not _FAILURE_COUNTS:
            return "tõrkeid: 0"
        parts = sorted(_FAILURE_COUNTS.items(), key=lambda kv: -kv[1])
        return "tõrkeid: " + ", ".join("%s=%d" % (k, v) for k, v in parts)


def _emit_health_warnings(processed: int, already_done: int, skipped: int) -> None:
    """Kirjutab GitHub Actions'i `::warning::` annotatsioone ebatervisliku jooksu korral.

    Detect on töövoos `continue-on-error`, nii et need hoiatused on ainus koht,
    kus "detect vaikselt lakkas töötamast" tuleb nähtavale – ilma kogu jooksu
    punaseks tegemata.

    Kui enamus lehti on sama päeva jooksul juba kontrollitud (nt 754/756), jääb
    järele vaid üksikud lehed. Kui need üksikud (nt 2/2) peaksid ebaõnnestuma,
    EI ole tegu „suure osa lehtedest" probleemiga – liiga väikese valimi korral
    jätame hoiatuse tegemata (vt HEALTH_MIN_SAMPLE).
    """
    if processed == 0 and already_done == 0:
        print("::warning::Isikkooseisu tuvastus ei töödelnud ühtki lehte "
              "(jooks peatati kohe või tekkis viga).")
    elif processed >= HEALTH_MIN_SAMPLE and skipped * 2 >= processed:
        print("::warning::Isikkooseisu tuvastusel ebaõnnestus suur osa lehtedest "
              "(%d/%d tõrkus)." % (skipped, processed))


def http_get(url: str, timeout: int, retries: int = 4, delay: float = 4.0,
             limiter: "RateLimiter | None" = None, budget: float = 90.0) -> bytes | None:
    """Tagastab sisu baitidena (gzip lahti pakitud) või None (ebaõnnestumine).

    Ajutisi HTTP-tõrkeid (429/5xx, 403) korratakse kasvava taganemisega
    (koos jitter'iga). Ühenduse loomise/edastuse tõrked (connection refused,
    TLS-kätlus, timeout) ebaõnnestuvad kiiresti – pärast esimese katse curl
    fallback'i neid samas jooksus rohkem ei korrata. Järjestikused tõrked
    käivitavad kaitselüliti (vt RateLimiter). Kogu katse on piiratud `budget`
    sekundiga, et ükski leht ei sööks ebaproportsionaalselt aega.
    """
    last_err: Exception | None = None
    use_auth = bool(_auth_header())
    started = time.monotonic()
    for attempt in range(retries):
        if limiter is not None:
            limiter.acquire()
        headers = {"User-Agent": USER_AGENT}
        if use_auth:
            headers.update(_auth_header())
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = _decode_content(resp.read())
                if limiter is not None:
                    limiter.register_success()
                return data
        except urllib.error.HTTPError as e:
            last_err = e
            # 401 autenditud päringul = võtmed aegunud/valed: lange anonüümsele
            # režiimile (nagu archive.sh), selle asemel et kõik päringud tappa.
            if e.code == 401 and use_auth:
                use_auth = False
                continue
            # 403/429/5xx on taristu – proovi uuesti; 404/410/451 jätame rahule.
            if e.code not in (403, 429, 500, 502, 503, 504):
                break
            if e.code == 429 and limiter is not None:
                limiter.penalize(delay * (attempt + 1) * 2)
        except Exception as e:  # URLError (sh connection refused), timeout jne
            last_err = e
            # Kui urllib sai ühenduse loomise tõrke (soft-ban/TLS), proovi sama
            # päringut esimesel katsel korra curl-iga – sama transport, mida
            # kasutab archive.sh. Logist on näha, kas curl jõuab läbi.
            if attempt == 0:
                curled = _curl_get(url, timeout)
                if curled is not None:
                    sys.stderr.write("  ↪ urllib ebaõnnestus (%s) – curl fallback õnnestus: %s\n" % (last_err, url))
                    if limiter is not None:
                        limiter.register_success()
                    return _decode_content(curled)
            # Ühenduse loomise/edastuse tõrge on IP-blokk/TLS-tõrge/aeglus,
            # mitte hetkeline kõikumine: ära põleta eelarvet kasututele kordustele.
            if _should_fail_fast(e):
                break

        # Ajutine tõrge: loenda järjestikused tõrked ja vajadusel rakenda
        # kaitselüliti (pikk paus), enne järgmist katset.
        if limiter is not None:
            limiter.register_failure()
            limiter.maybe_circuit_break()
        if time.monotonic() - started > budget:
            break
        if attempt < retries - 1:
            # Jitter väldib sünkroonset uuesti-tabamist (thundering herd).
            time.sleep(min(30.0, delay * (2 ** attempt)) * random.uniform(0.7, 1.3))

    _count_failure(_failure_kind(last_err))
    sys.stderr.write("  ! allalaadimine ebaõnnestus: %s (%s)\n" % (url, last_err))
    return None


def download_snapshot(ava_url: str, timeout: int, delay: float,
                      limiter: "RateLimiter | None" = None) -> bytes | None:
    """Laeb toore HTML-i Waybackist; lükkab tagasi Waybacki vealehed."""
    raw_url = raw_wayback_url(ava_url)
    data = http_get(raw_url, timeout, delay=delay, limiter=limiter)
    if data is None:
        return None
    for marker in WAYBACK_MISSING_MARKERS:
        if marker in data:
            return None
    return data


# Domeenipõhine CDX-eelvaade: kui ühe domeeni alt on palju lehti (nt
# politsei.ee 324 lehte), teeks iga leht eraldi CDX-päringu. Üks
# `matchType=domain` päring annab kõigi selle domeeni lehtede ajatemplid
# korraga – säästab aega ja Waybacki koormust. Kui domeeni vastus on liiga
# suur (lõikab limiidi peale), langetakse ausalt üksikpäringute peale.
_CDX_DOMAIN: dict[str, "dict[str, list[tuple[str, str]]] | None"] = {}
_CDX_DOMAIN_MAX_ROWS = 1500
_CDX_DOMAIN_WINDOW_DAYS = 21
CDX_DOMAIN_PREFETCH = True


def _domain_of(url: str) -> str:
    try:
        host = (urllib.parse.urlparse(url).hostname or "").lower()
    except ValueError:
        return ""
    return host[4:] if host.startswith("www.") else host


def cdx_domain_prefetch(domain: str, current_ts: str, timeout: int, delay: float,
                        limiter: "RateLimiter | None" = None) -> "dict[str, list[tuple[str, str]]] | None":
    """Üks CDX-päring kogu domeeni kohta (viimased N päeva).

    Tagastab `url -> [(ts, original), ...]` või None, kui vastus on liiga suur
    või päring ebaõnnestus (siis tuleb teha üksikpäringud).
    """
    if not domain:
        return None
    try:
        end = datetime.strptime(current_ts[:8], "%Y%m%d")
    except ValueError:
        return None
    from_ts = (end - timedelta(days=_CDX_DOMAIN_WINDOW_DAYS)).strftime("%Y%m%d") + "000000"
    q = urllib.parse.quote(domain, safe="")
    url = ("https://web.archive.org/cdx/search/cdx?url=%s&matchType=domain&output=json"
           "&fl=timestamp,original&filter=statuscode:200&from=%s&limit=%d"
           % (q, from_ts, _CDX_DOMAIN_MAX_ROWS))
    data = http_get(url, timeout, retries=3, delay=delay, limiter=limiter)
    if data is None:
        return None
    try:
        rows = json.loads(data.decode("utf-8", errors="ignore"))
    except Exception:
        return None
    if not isinstance(rows, list):
        return None
    body = rows[1:]
    if len(body) >= _CDX_DOMAIN_MAX_ROWS:
        return None                      # limiit täis – vastus võib olla puudulik
    out: dict[str, list[tuple[str, str]]] = {}
    for row in body:
        if not isinstance(row, list) or len(row) < 2:
            continue
        ts, original = str(row[0]), str(row[1])
        if ts.isdigit() and original.startswith("http"):
            out.setdefault(strip_fragment(original), []).append((ts, original))
    for k in out:
        out[k].sort()
    return out


def _cdx_from_domain(key: str, current_ts: str, timeout: int, delay: float,
                     limiter: "RateLimiter | None") -> "tuple[str, str] | None":
    """Otsib eelvaatest kõige värskema hetktõmmise enne current_ts."""
    domain = _domain_of(key)
    if not domain or not CDX_DOMAIN_PREFETCH:
        return None
    if domain not in _CDX_DOMAIN:
        _CDX_DOMAIN[domain] = cdx_domain_prefetch(domain, current_ts, timeout, delay, limiter)
    dmap = _CDX_DOMAIN.get(domain)
    if not dmap:
        return None
    best: tuple[str, str] | None = None
    for ts, original in dmap.get(key, []):
        if ts < current_ts:
            best = (ts, original)
    if best is None:
        return None
    with _CDX_CACHE_LOCK:
        _CDX_CACHE[key] = best
    return best


def cdx_previous(final_url: str, current_ts: str, timeout: int,
                 delay: float = 0.5, limiter: "RateLimiter | None" = None) -> tuple[str, str] | None:
    """Leiab CDX API-st kõige värskema õnnestunud hetktõmmise ENNE current_ts.

    Tagastab (wayback_ts, original) või None. Tulemus hoitakse vahemälus
    (AINULT URL + ajatemplid), et esimesel jooksul CDX-päringuid mitte korrata.
    Enne üksikpäringut proovitakse domeenipõhist eelvaadet (vt ülal).
    """
    key = strip_fragment(final_url)
    with _CDX_CACHE_LOCK:
        cached = _CDX_CACHE.get(key)
    # Vahemälu kirje peab olema PÄRISELT varasem kui current_ts – muidu võib
    # ajaloost kadunud baasirea korral „enne" viidata hilisemale/valesse koopiasse.
    if cached is not None and cached[0] < current_ts:
        return cached

    from_domain = _cdx_from_domain(key, current_ts, timeout, delay, limiter)
    if from_domain is not None:
        return from_domain

    q = urllib.parse.quote(key, safe="")
    url = ("https://web.archive.org/cdx/search/cdx?url=%s&output=json"
           "&fl=timestamp,original&filter=statuscode:200&limit=-5" % q)
    data = http_get(url, timeout, retries=4, delay=delay, limiter=limiter)
    if data is None:
        return None
    try:
        rows = json.loads(data.decode("utf-8", errors="ignore"))
    except Exception:
        return None
    if not isinstance(rows, list) or len(rows) < 2:
        return None
    # Esimene rida on päis ['timestamp','original'], ülejäänud tõusvas järjekorras.
    for row in reversed(rows[1:]):
        if not isinstance(row, list) or len(row) < 2:
            continue
        ts, original = str(row[0]), str(row[1])
        if ts.isdigit() and ts < current_ts and original.startswith("http"):
            with _CDX_CACHE_LOCK:
                _CDX_CACHE[key] = (ts, original)
            return ts, original
    return None


# -----------------------------------------------------------------------------
# Sõrmejälg
# -----------------------------------------------------------------------------
def fingerprint(raw: bytes, fname: str, allikas: str) -> dict:
    """Arvutab isikkooseisu sõrmejälje + mälus hoitavad nime/ameti võtmed.

    NB! `names` ja `pairs` on AINULT mälus suunaarvude (lisandus/lahkus/
    ametikohamuutus) arvutamiseks – neid EI tohi kuhugi giti kirjutada.
    Püsivaks salvestamiseks kasutatakse ainult räsisid ja arve.
    """
    text = raw.decode("utf-8", errors="ignore")
    r = roster_extract.extract_html(text, fname, allikas)
    names: set[str] = set()
    pairs: dict[str, str] = {}
    for p in r.get("isikud", []):
        n = roster_extract.norm_name(p.get("nimi") or "")
        if not n:
            continue
        names.add(n)
        pairs[n] = roster_extract.norm_name(p.get("amet") or "")
    return {
        "meetod": r["meetod"],
        "isikute_arv": r["isikute_arv"],
        "koosseisu_sha": r["koosseisu_sha"],
        "ametite_sha": r["ametite_sha"],
        # Lehe struktuursed loendurid (ainult arvud) – nende vahest saab
        # kirjele „mis lehel muutus” välja ilma sisu reprodutseerimata.
        "struktuur": r.get("struktuur") or {},
        "names": names,
        "pairs": pairs,
    }


STRUCT_KEYS = (("read", "read"), ("epost", "epost"), ("telefon", "telefon"),
               ("link", "link"), ("pilt", "pilt"))


def structure_diff(prev: dict | None, cur: dict) -> dict | None:
    """Kahe hetktõmmise struktuurne vahe – AINULT ARVUD.

    Näitab, mis lehel muutus (read, e-postid, telefonid, lingid, pildid),
    ilma ühtegi tekstilõiku, nime ega aadressi avaldamata. Autoriõiguslikult
    ohutu (faktid ja andmed) ja privaatselt minimaalne.
    Tagastab None, kui mõlemal hetkel puudub struktuur (vanemad kirjed).
    """
    a = (prev or {}).get("struktuur")
    b = (cur or {}).get("struktuur")
    if not isinstance(a, dict) or not isinstance(b, dict) or not a or not b:
        return None
    out: dict = {}
    for key, _ in STRUCT_KEYS:
        try:
            before = int(a.get(key) or 0)
            after = int(b.get(key) or 0)
        except (TypeError, ValueError):
            continue
        out[key + "_enne"] = before
        out[key + "_parast"] = after
        out[key] = after - before
    out["read_enne"] = out.get("read_enne", 0)
    out["read_parast"] = out.get("read_parast", 0)
    return out


def diff_counts(prev: dict, cur: dict) -> tuple[int | None, int | None, int | None]:
    """Arvutab (lisandus, lahkus, ametikohamuutus) – puhtad arvud, mitte nimed.

    Vajab mõlemal poolel `names` ja `pairs` (mälus). Kui need puuduvad
    (nt baseline'ist loetud eelmine seis), tagastab (None, None, None).
    """
    if "names" not in prev or "names" not in cur:
        return None, None, None
    p_names = prev.get("names") or set()
    c_names = cur.get("names") or set()
    p_pairs = prev.get("pairs") or {}
    c_pairs = cur.get("pairs") or {}
    lisandus = len(c_names - p_names)
    lahkus = len(p_names - c_names)
    common = p_names & c_names
    amk = sum(1 for n in common if p_pairs.get(n) != c_pairs.get(n))
    return lisandus, lahkus, amk


def classify(prev: dict, cur: dict, min_roster: int = K_ANONYMITY) -> str | None:
    """Tagastab 'koosseis', 'ametikohad', 'KAHTLANE' või None.

    `min_roster` on k-anonüümsuse lävi: mõlemad pooled ("enne" JA "pärast")
    peavad sisaldama vähemalt nii palju isikuid, muidu ei ole lahter võrreldav
    ega avaldatav. Julgeoleku-/jõustruktuuride puhul antakse kõrgem lävi
    (SECURITY_MIN_ROSTER), et nende väikeüksuseid üldse mitte võrrelda ega
    avaldata.

    NB! Baasfailis on alla läve jääv arv MASKITUD (`None`) – sellist eelmist
    seisu ei saa võrrelda ja tagastatakse `None` (muutust ei emiteerita).
    """
    vana_raw = prev.get("isikute_arv")
    vana = None if vana_raw in (None, "") else int(vana_raw)
    uus = int(cur.get("isikute_arv") or 0)

    # Quality gate: tühi leht ei ole võrreldav; k-anonüümsus: alla läve lahtrit
    # ei võrrelda ega avaldata.
    if cur.get("meetod") == "puudub" or uus < min_roster:
        return None

    # Eelmine arv oli alla läve (maskitud) – ei saa võrrelda ega avaldada.
    if vana is None:
        return None

    # Eelmine hetktõmmis oli tühi/katkine, praegune on loetav – see on
    # peaaegu alati lehe/parseri paranemine, mitte massiline palkamine.
    if vana == 0:
        return "KAHTLANE"

    # k-anonüümsus: ka "enne" lahter peab olema üle läve.
    if vana < min_roster:
        return None

    # Sanity: liiga suur hüpe on peaaegu alati parseri/lehe tõrge.
    if (abs(uus - vana) / float(vana)) > 0.5:
        return "KAHTLANE"

    if prev.get("koosseisu_sha") != cur.get("koosseisu_sha"):
        return "koosseis"
    if prev.get("ametite_sha") != cur.get("ametite_sha"):
        return "ametikohad"
    return None


# -----------------------------------------------------------------------------
# Baseline (state/roster-baseline.tsv) – ainult hashid + arvud + viited
# -----------------------------------------------------------------------------
BASELINE_SCHEME_PREFIX = "# skeem: "
BASELINE_SEC_PREFIX = "# julgeoleku_urle: "

# Kui julgeolekurühmade arv kukub järsult (nt keegi nimetas master.txt-s
# pealkirja ümber niivõrd, et märksõna ei taba), lülitub skript KÕIGI lehtede
# jaoks kõrgemale privaatsuslävele (SECURITY_MIN_ROSTER) kuni olukord paraneb.
_FORCE_STRICT = False
_SECURITY_URL_COUNT = 0

BASELINE_HEADER = (
    "# final_url<TAB>wayback_ts<TAB>iso<TAB>koosseisu_sha<TAB>ametite_sha"
    "<TAB>isikute_arv<TAB>meetod<TAB>viimane_kontroll_iso\n"
    "# Ainult isikkooseisu sõrmejäljed ja viited – nimesid ega ametikohti ei salvestata.\n"
    "# isikute_arv on TÜHI, kui arv jääb alla k-anonüümsuse künnise (K_ANONYMITY /\n"
    "# SECURITY_MIN_ROSTER) – väikeüksuste täpseid isikute arve ei avaldata.\n"
)


def baseline_scheme_of(path: str) -> str:
    """Loe baasfaili päisest räskeem (puuduv päis = vana fail = „sha256")."""
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                if line.startswith(BASELINE_SCHEME_PREFIX):
                    return line[len(BASELINE_SCHEME_PREFIX):].strip()
                if not line.startswith("#"):
                    break
    except OSError:
        return ""
    return "sha256"


def baseline_security_count(path: str) -> int:
    """Baasfaili päisesse kirja pandud julgeoleku-URL-ide arv (0 = teadmata)."""
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                if line.startswith(BASELINE_SEC_PREFIX):
                    try:
                        return int(line[len(BASELINE_SEC_PREFIX):].strip())
                    except ValueError:
                        return 0
                if not line.startswith("#"):
                    break
    except OSError:
        return 0
    return 0


def check_security_coverage(sec_now: int, sec_prev: int) -> bool:
    """Kas julgeolekurühmade hulk on usutav (ei kukkunud üle 20%)?

    Kui kukkus, on tõenäoline, et pealkirja ümbernimetamise tõttu ei taba
    märksõna enam kõiki üksusi – siis lülitub skript kõigile kõrgemale lävele.
    """
    global _FORCE_STRICT
    if sec_prev >= 20 and sec_now * 5 < sec_prev * 4:
        _FORCE_STRICT = True
        print("::warning::Julgeolekurühmade URL-e on nüüd %d (varem %d) – "
              "kohaldan KÕIGILE lehtedele kõrgemat privaatsusläve (%d) kuni see paraneb. "
              "Kontrolli master.txt pealkirju (märksõnad: %s)."
              % (sec_now, sec_prev, SECURITY_MIN_ROSTER, ", ".join(SECURITY_GROUP_MARKERS)),
              file=sys.stderr)
        return False
    return True


def load_baseline(path: str) -> dict[str, dict]:
    out: dict[str, dict] = {}
    if not os.path.exists(path):
        return out
    # Skeemimuudatus (nt HMAC-võtme sisse- või väljalülitamine, normaliseerimise
    # muutus): vanad räsid ei ole uutega võrreldavad. Selle asemel et teatada
    # ~825 valemuutusest, loeme baasi tühjaks → iga leht lihtsalt baasitakse
    # uuesti (muutusi ei emiteerita).
    want = roster_extract.fingerprint_scheme()
    have = baseline_scheme_of(path)
    if have and have != want:
        print("::warning::Baasfaili räskeem %r erineb praegusest %r – "
              "loen baasi tühjaks ja baasin lehed uuesti (muutusi ei emiteerita)."
              % (have, want), file=sys.stderr)
        return out
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip() or line.startswith("#"):
                continue
            cols = line.rstrip("\n").split("\t")
            if len(cols) < 7 or not cols[0].startswith("http"):
                continue
            try:
                raw_n = cols[5].strip()
                out[cols[0]] = {
                    "wayback_ts": cols[1],
                    "iso": cols[2],
                    "koosseisu_sha": cols[3],
                    "ametite_sha": cols[4],
                    # tühi väli = alla künnise (maskitud), vt publishable_roster_count
                    "isikute_arv": (int(raw_n) if raw_n else None),
                    "meetod": cols[6],
                    "viimane_kontroll_iso": cols[7] if len(cols) > 7 else "",
                }
            except (ValueError, IndexError):
                continue
    return out


def save_baseline(path: str, data: dict[str, dict]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(BASELINE_SCHEME_PREFIX + roster_extract.fingerprint_scheme() + "\n")
        fh.write(BASELINE_SEC_PREFIX + str(_SECURITY_URL_COUNT) + "\n")
        fh.write(BASELINE_HEADER)
        for url in sorted(data):
            b = data[url]
            n = b.get("isikute_arv")
            fh.write("%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n" % (
                url, b["wayback_ts"], b["iso"], b["koosseisu_sha"],
                b["ametite_sha"], ("" if n is None else str(int(n))), b["meetod"],
                b["viimane_kontroll_iso"]))
    os.replace(tmp, path)


# -----------------------------------------------------------------------------
# CDX vahemälu (AINULT URL-id + ajatemplid – MITTE isikuandmed ega lehe HTML).
# Väldib kallite CDX-päringute kordamist esimesel jooksul (baasi veel pole).
# -----------------------------------------------------------------------------
CDX_CACHE_HEADER = (
    "# final_url<TAB>wayback_ts<TAB>original\n"
    "# AINULT arhiveeritavate lehtede URL-id ja Waybacki ajatemplid – isikuandmeid ei salvestata.\n"
)


def load_cdx_cache(path: str) -> dict[str, tuple[str, str]]:
    out: dict[str, tuple[str, str]] = {}
    if not os.path.exists(path):
        return out
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip() or line.startswith("#"):
                continue
            cols = line.rstrip("\n").split("\t")
            if len(cols) >= 3 and cols[0].startswith("http"):
                out[cols[0]] = (cols[1], cols[2])
    return out


def save_cdx_cache(path: str, data: dict[str, tuple[str, str]]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(CDX_CACHE_HEADER)
        for url in sorted(data):
            ts, orig = data[url]
            fh.write("%s\t%s\t%s\n" % (url, ts, orig))
    os.replace(tmp, path)


# Käesoleva jooksu vahemälu (laetakse main() alguses, salvestatakse lõpus).
_CDX_CACHE: dict[str, tuple[str, str]] = {}
_CDX_CACHE_LOCK = threading.Lock()


def baseline_row(url: str, wayback_ts: str, fp: dict,
                 min_roster: int = K_ANONYMITY) -> dict:
    return {
        "wayback_ts": wayback_ts,
        "iso": ts_to_iso(wayback_ts),
        "koosseisu_sha": fp["koosseisu_sha"],
        "ametite_sha": fp["ametite_sha"],
        # alla k-anonüümsuse künnise jääv arv maskeeritakse (None → tühi väli)
        "isikute_arv": publishable_roster_count(fp.get("isikute_arv"), min_roster),
        "meetod": fp["meetod"],
        "viimane_kontroll_iso": utc_now(),
    }


# -----------------------------------------------------------------------------
# Kumulatiivne ajalugu (JSON on .md ja RSS-i allikas)
# -----------------------------------------------------------------------------
def load_history(path: str) -> dict:
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
            if not (isinstance(data, dict) and isinstance(data.get("items"), list)):
                raise ValueError("juurelement peab olema objekt väljaga 'items' (loend)")
        except Exception as e:
            # NB! Varem teisaldati vigane fail `*.corrupt`-iks ja jätkati TÜHJA
            # ajalooga – järgmine salvestus KUSTUTAS kogu kumulatiivse registri
            # (27.12.2026: 162 kirjet → 0; põhjuseks kahe töövoo vaheline
            # tekstiline konfliktilahendus `git rebase -X theirs`).
            # Nüüd PEATUME ja jätame faili puutumata (commit samm ei näe
            # muudatusi) – ajalugu ei saa enam vaikselt kaduda.
            sys.stderr.write(
                "::error::Isikkooseisu ajalugu %s on vigane (%s) – PEATUN, et "
                "ajalugu mitte nullida. Taasta fail varasemast commit'ist: "
                "git checkout <hea-commit> -- %s\n" % (path, e, path))
            raise SystemExit(3)
        data.setdefault("hoiatused", {})
        for it in data["items"]:
            _normalize_direction(it)
        return data
    return {"items": [], "hoiatused": {}}


def save_history(path: str, history: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(history, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    os.replace(tmp, path)


def change_id(final_url: str, ts: str, muutus: str) -> str:
    return hashlib.sha256(("%s|%s|%s" % (final_url, ts, muutus)).encode("utf-8")).hexdigest()[:16]


def _ensure_parent(path: str) -> None:
    """Loob sihtfaili kataloogi, kui see veel puudub (fresh clone'i kaitse)."""
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)


def _atomic_write_text(path: str, text: str) -> None:
    """Kirjutab faili aatomi(järgselt) – kaitseb SIGTERM-i (timeout) eest.

    Kirjutatakse esmalt `path.tmp`-sse ja siis vahetatakse `os.replace`-ga
    sihtfaili kohale, nii et katkestus poole kirjutamise pealt ei jäta maha
    poolikut/rikutud faili (mida commit-etapp muidu pimedalt pushiks).
    """
    _ensure_parent(path)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.replace(tmp, path)


# -----------------------------------------------------------------------------
# Sisendi lugemine
# -----------------------------------------------------------------------------
def read_snapshot_entries(csv_path: str, category: str, skip_ignored: bool = True,
                          skip_media: bool = True) -> list[dict]:
    """Loeb snapshots.csv-st ainult eduka Wayback-URL-iga kategooria lehed.

    `skip_ignored=True` jätab vahele IGNORED_DOMAINS-is olevad domeenid (nt
    eesti.ee riigiportaal, mis on SPA ja toor-HTML-is tühi).
    `skip_media=True` jätab vahele meediaväljaanded (alarühmas 'Meedia') –
    nende toimetust ei jälgita isikkooseisuna.
    """
    entries = []
    with open(csv_path, encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            if (row.get("kategooria") or "").strip() != category:
                continue
            ava = (row.get("ava_koopia_url") or "").strip()
            if not ava.startswith("http"):
                continue
            final_url = (row.get("final_url") or row.get("url") or "").strip()
            if not final_url.startswith("http"):
                continue
            if skip_ignored and is_ignored_domain(final_url):
                continue
            if skip_media and is_media_group(row.get("alarühm") or ""):
                continue
            entries.append({
                "nimetus": (row.get("nimetus") or "").strip() or final_url,
                "url": (row.get("url") or final_url).strip(),
                "final_url": final_url,
                "ava_url": ava,
                "wayback_ts": wayback_ts_from_url(ava),
                "alarühm": (row.get("alarühm") or "").strip(),
            })
    entries.sort(key=lambda e: e["final_url"])
    return entries


def read_all_watched_urls(csv_path: str) -> set[str]:
    """Tagastab JÄLGITAVATE lehtede võtmed (ilma meedia/ignoreerituteta).

    Kasutatakse baseline'i prügikoristuseks: kui URL on nimekirjadest
    (master.txt/community.txt) eemaldatud VÕI kuulub vahelejäetud rühma
    (meediaväljaanded, IGNORED_DOMAINS), ei ole see enam isikkooseisu
    jälgimise all – eemaldame selle jäänukrea baasist, et aegunud kanded
    (nt meedia, mille tuvastus jäeti vahele) ei jääks lõputult alles.
    """
    keys: set[str] = set()
    if not os.path.exists(csv_path):
        return keys
    with open(csv_path, encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            final = (row.get("final_url") or row.get("url") or "").strip()
            if not final.startswith("http"):
                continue
            if is_ignored_domain(final):
                continue
            if is_media_group(row.get("alarühm") or ""):
                continue
            keys.add(final)
    return keys


def read_status_lookup(csv_path: str) -> dict[str, dict]:
    """Loeb snapshots.csv-st STATUS.md-ga sama info iga lehe kohta.

    Tagastab `final_url -> {olek, aeg_eesti, onnestumine, ava_url, vordle_url,
    ajalugu_url, kategooria, alarühm}` – kasutatakse RSS-i rikastamiseks
    praeguse arhiiviseisu ja asutuse liigitusega (master.txt struktuur).
    """
    out: dict[str, dict] = {}
    if not os.path.exists(csv_path):
        return out
    with open(csv_path, encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            final = (row.get("final_url") or row.get("url") or "").strip()
            if not final.startswith("http"):
                continue
            out[final] = {
                "olek": (row.get("olek") or "").strip(),
                "aeg_eesti": (row.get("ajatempel_eesti") or "").strip(),
                "onnestumine": (row.get("onnestumine") or "").strip(),
                "ava_url": (row.get("ava_koopia_url") or "").strip(),
                "vordle_url": (row.get("vordle_muudatusi_url") or "").strip(),
                "ajalugu_url": (row.get("ajalugu_url") or "").strip(),
                "kategooria": (row.get("kategooria") or "").strip(),
                "alarühm": (row.get("alarühm") or "").strip(),
            }
    # Normaliseeritud alias ilma www-ta: vanem ajakirje URL võib erineda
    # snapshots.csv omast (nt https://fin.ee/kontakt vs
    # https://www.fin.ee/kontakt). Ilma aliaseta ei leia `_valdkond_of`
    # liigitust ja kirje jääb valdkondlikest RSS-voogudest välja.
    for key in list(out):
        alt = re.sub(r"^(https?://)www\.", r"\1", key)
        if alt != key and alt not in out:
            out[alt] = out[key]
    return out


def read_local_entries(current_dir: str, previous_dir: str | None, csv_path: str | None) -> tuple[list[dict], dict[str, dict]]:
    """Kohalik testimisrežiim: kahe päeva HTML-kaustad + (valikuline) snapshots.csv.

    Tagastab (current_entries, previous_entries).
    """
    lookup: dict[str, str] = {}   # norm(nimetus) -> final_url
    if csv_path and os.path.exists(csv_path):
        with open(csv_path, encoding="utf-8-sig", newline="") as fh:
            for row in csv.DictReader(fh):
                name = (row.get("nimetus") or "").strip()
                final = (row.get("final_url") or row.get("url") or "").strip()
                if name and final.startswith("http"):
                    lookup[norm(name)] = final

    def build(directory: str | None) -> list[dict]:
        out: list[dict] = []
        if not directory or not os.path.isdir(directory):
            return out
        for fname in sorted(os.listdir(directory)):
            if not fname.endswith(".html"):
                continue
            m = re.match(r"^\d+_(.+?)_(\d{14})_[0-9a-f]+\.html$", fname)
            if not m:
                continue
            org, ts = m.group(1).replace("_", " "), m.group(2)
            final_url = lookup.get(norm(org), "")
            if not final_url:
                # Ilma snapshots.csv-ta kasutame stabiilset näidis-URL-i.
                slug = re.sub(r"[^a-z0-9]+", "-", norm(org)).strip("-")
                final_url = "https://example.invalid/%s" % slug
            out.append({
                "nimetus": org,
                "url": final_url,
                "final_url": final_url,
                "file": os.path.join(directory, fname),
                "wayback_ts": ts,
                "ava_url": wayback_snapshot_url(ts, final_url),
            })
        out.sort(key=lambda e: e["final_url"])
        return out

    current = build(current_dir)
    previous = {e["final_url"]: e for e in build(previous_dir)}
    return current, previous


# -----------------------------------------------------------------------------
# Väljundid
# -----------------------------------------------------------------------------
# -----------------------------------------------------------------------------
# Koosseisu ajajoon (aegread)
# -----------------------------------------------------------------------------
# Iga eduka hetktõmmise kohta, mis ületab k-anonüümsuse läve (tundlike rühmade
# puhul kõrgema), salvestatakse AINULT URL + ajatempel + isikute ARV. Nimesid
# ega ametikohti ei salvestata. Nii tekib aegrida, millest saab hiljem näidata
# trendi (nt „koosseis on kolme kuuga kasvanud +7”) ja joonistada graafikuid.
# -----------------------------------------------------------------------------
# Lehe struktuursed loendurid (state/roster-structure.tsv)
# -----------------------------------------------------------------------------
# Iga lehe kohta, mille hetktõmmis selles jooksus alla laaditi, salvestatakse
# AINULT arvud (read, epost, telefon, link, pilt – vt roster_extract.page_structure).
# Neid näitab archive.sh snapshots.csv-s (struktuur_* veerud) ja need on
# autoriõiguslikult/privaatselt ohutud (ainult loendurid).
STRUCTURE_HEADER = "# final_url\twayback_ts\tread\tepost\ttelefon\tlink\tpilt"
_STRUCTURE: dict[str, dict] = {}


def load_structure(path: str) -> dict[str, dict]:
    out: dict[str, dict] = {}
    if not path or not os.path.exists(path):
        return out
    try:
        with open(path, encoding="utf-8") as fh:
            for raw in fh:
                line = raw.rstrip("\n")
                if not line or line.startswith("#"):
                    continue
                parts = line.split("\t")
                if len(parts) < 7:
                    continue
                url = parts[0].strip()
                if not url.startswith("http"):
                    continue
                try:
                    out[url] = {
                        "wayback_ts": parts[1].strip(),
                        "read": int(parts[2]),
                        "epost": int(parts[3]),
                        "telefon": int(parts[4]),
                        "link": int(parts[5]),
                        "pilt": int(parts[6]),
                    }
                except ValueError:
                    continue
    except OSError:
        return {}
    return out


def save_structure(path: str, data: dict[str, dict] | None = None) -> None:
    data = _STRUCTURE if data is None else data
    _ensure_parent(path)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(STRUCTURE_HEADER + "\n")
        for url in sorted(data):
            e = data[url]
            fh.write("%s\t%s\t%d\t%d\t%d\t%d\t%d\n" % (
                url, e.get("wayback_ts", ""),
                int(e.get("read", 0) or 0), int(e.get("epost", 0) or 0),
                int(e.get("telefon", 0) or 0), int(e.get("link", 0) or 0),
                int(e.get("pilt", 0) or 0)))
    os.replace(tmp, path)


TIMELINE_HEADER = "# final_url\twayback_ts\tisikute_arv"
TIMELINE_MAX_POINTS = 200          # vanimad punktid lõigatakse – fail ei kasva lõputult
_TIMELINE: dict[str, list[tuple[str, int]]] = {}


def load_timeline(path: str) -> dict[str, list[tuple[str, int]]]:
    """Loeb ajajoone TSV-ist: final_url -> [(wayback_ts, isikute_arv), ...]."""
    out: dict[str, list[tuple[str, int]]] = {}
    if not path or not os.path.exists(path):
        return out
    try:
        with open(path, encoding="utf-8") as fh:
            for raw in fh:
                line = raw.rstrip("\n")
                if not line or line.startswith("#"):
                    continue
                parts = line.split("\t")
                if len(parts) < 3:
                    continue
                url, ts, cnt = parts[0].strip(), parts[1].strip(), parts[2].strip()
                if not url or not ts or not ts.isdigit():
                    continue
                try:
                    n = int(cnt)
                except ValueError:
                    continue
                out.setdefault(url, []).append((ts, n))
    except OSError:
        return {}
    for url, pts in out.items():
        pts.sort()
        out[url] = pts[-TIMELINE_MAX_POINTS:]
    return out


def timeline_add(url: str, ts: str, count: int) -> None:
    """Lisab ajajoonele punkti (sama ajatempel kirjutab üle, muidu lisab)."""
    if not url or not ts or count < 0:
        return
    pts = _TIMELINE.setdefault(url, [])
    for i, (old_ts, _old_n) in enumerate(pts):
        if old_ts == ts:
            pts[i] = (ts, count)
            return
    pts.append((ts, count))
    pts.sort()
    if len(pts) > TIMELINE_MAX_POINTS:
        del pts[: len(pts) - TIMELINE_MAX_POINTS]


def save_timeline(path: str, timeline: dict[str, list[tuple[str, int]]] | None = None) -> None:
    """Kirjutab ajajoone aatomiliselt TSV-ina (deterministlik järjekord)."""
    data = _TIMELINE if timeline is None else timeline
    _ensure_parent(path)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(TIMELINE_HEADER + "\n")
        for url in sorted(data):
            for ts, n in sorted(data[url]):
                fh.write("%s\t%s\t%d\n" % (url, ts, n))
    os.replace(tmp, path)


def render_timeline_json(timeline: dict[str, list[tuple[str, int]]],
                         now_iso: str) -> str:
    """Ajajoon avaliku JSON-ina (exports/koosseis-ajajoon.json).

    Privaatsus: siia jõuavad ainult need read, mis läbisid `timeline_add`
    kutsumisel k-anonüümsuse värava (vt `apply_result`). Sisaldab ainult
    URL-i ja arve – isikute nimesid mitte.
    """
    asutused = []
    for url in sorted(timeline):
        pts = timeline[url]
        if not pts:
            continue
        asutused.append({
            "url": url,
            "punktid": [[ts_to_iso(ts), n] for ts, n in sorted(pts)],
        })
    return json.dumps({
        "generated_at_utc": now_iso,
        "kirjeldus": ("Isikkooseisu suurus ajas (isikute arv arhiveeritud hetktõmmise "
                      "hetkel). Avaldatakse ainult k-anonüümsuse läve ületavad arvud, "
                      "ilma nimede ja ametikohtadeta."),
        "asutused": asutused,
    }, ensure_ascii=False, indent=1) + "\n"


def seed_timeline_from_baseline(baseline: dict, status_lookup: dict) -> int:
    """Külvab ajajoone baasist, kui ajajoon on veel tühi (esimene käivitus).

    Nii ei alustata tühjalt: iga asutuse viimane teadaolev isikute arv saab
    ajajoone esimeseks punktiks. Lävi on sama mis mujal (k-anonüümsus /
    julgeolekurühmade kõrgem lävi), seega väikeüksuste arve ei külvata.
    """
    seeded = 0
    for url, row in baseline.items():
        if _TIMELINE.get(url):
            continue
        ts = str(row.get("wayback_ts") or "")
        try:
            n = int(row.get("isikute_arv") or 0)
        except (TypeError, ValueError):
            continue
        if not ts or not ts.isdigit() or n <= 0:
            continue
        ala = ((status_lookup.get(url) or {}).get("alarühm") or "")
        min_roster = SECURITY_MIN_ROSTER if is_security_group(ala) else K_ANONYMITY
        if n < min_roster:
            continue
        timeline_add(url, ts, n)
        seeded += 1
    return seeded


def _valdkond_of(it: dict, status_lookup: dict) -> str:
    """Asutuse valdkond (master.txt hierarhia esimene aste), nt „Riik”."""
    st = status_lookup.get(it.get("final_url") or "") or {}
    ala = (st.get("alarühm") or "").strip()
    return ala.split(" - ", 1)[0].strip() if ala else ""


def _org_slug(name: str) -> str:
    """Asutuse nimest URL-i slug (sama loogika nagu veebivaates)."""
    table = str.maketrans({"õ": "o", "ä": "a", "ö": "o", "ü": "u", "š": "s", "ž": "z",
                           "Õ": "o", "Ä": "a", "Ö": "o", "Ü": "u", "Š": "s", "Ž": "z"})
    s = (name or "").translate(table).lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def _valdkond_slug(name: str) -> str:
    """Valdkonna nimest ASCII-failinimi (nt „Maakonnad” -> „maakonnad”)."""
    table = str.maketrans({"õ": "o", "ä": "a", "ö": "o", "ü": "u",
                           "š": "s", "ž": "z", "Õ": "o", "Ä": "a",
                           "Ö": "o", "Ü": "u", "Š": "s", "Ž": "z"})
    s = name.translate(table).lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "muu"


def render_valdkond_feeds(history: dict, feed_url: str, repo_url: str,
                          status_lookup: dict | None = None
                          ) -> dict[str, dict]:
    """Valdkondlikud RSS-voogud.

    Tagastab `failinimi -> {nimi, url, kirjed}`, kus `kirjed` on selle
    valdkonna muutused (uusimad ees). Uudisvoog ainult ühe valdkonna
    (nt ministeeriumid või omavalitsused) muudatustest – ajakirjanik saab
    tellida täpselt selle, mis teda huvitab.
    """
    status_lookup = status_lookup or {}
    items = _sorted_muutused(history)
    groups: dict[str, list[dict]] = {}
    for it in items:
        g = _valdkond_of(it, status_lookup)
        if not g:
            continue
        groups.setdefault(g, []).append(it)
    base = feed_url.rsplit("/", 1)[0] if "/" in feed_url else feed_url
    out: dict[str, dict] = {}
    for g in sorted(groups):
        fname = "roster-%s.xml" % _valdkond_slug(g)
        out[fname] = {
            "nimi": g,
            "url": (base + "/" + fname) if base else fname,
            "kirjed": groups[g],
        }
    return out


def _shield(label: str, value: str, color: str) -> str:
    """shields.io märk (badge) – väärtused URL-kodeeritakse."""
    q = urllib.parse.quote
    return "![%s](https://img.shields.io/badge/%s-%s-%s)" % (label, q(label), q(value), color)


def _chrono_key(it: dict) -> str:
    """Kirje kronoloogiline võti – sündmuse (hetktõmmise) aeg, mitte tuvastusaeg.

    NB! Varem järjestati kirjeid lisamise (tuvastuse) järgi, mis paigutas
    hilinenud tuvastuse korral kirje valesse kohta ja tegi kuupäevatabeli
    järjekorra segane.
    """
    return str(it.get("snapshot_parast_iso") or it.get("avastatud_utc") or "")


def _sorted_muutused(history: dict) -> list[dict]:
    """Kõik avaldatud muutused, uusimad ees (kronoloogiline järjekord)."""
    items = [i for i in history.get("items", []) if i.get("staatus") == "muutus"]
    items.sort(key=_chrono_key, reverse=True)
    return items


_EE_MONTHS = ("jaanuar", "veebruar", "märts", "aprill", "mai", "juuni",
              "juuli", "august", "september", "oktoober", "november", "detsember")


def _month_label(key: str) -> str:
    """'2026-12' -> 'detsember 2026' (tundmatu korral algne võti)."""
    year, _, month = key.partition("-")
    try:
        idx = int(month) - 1
    except ValueError:
        return key
    if 0 <= idx < 12:
        return "%s %s" % (_EE_MONTHS[idx], year)
    return key


def _month_anchor(key: str) -> str:
    """Kuu ankru id (nt '2026-12' -> 'kuu-2026-12'); turvaline ka tundmatu võtmega."""
    safe = re.sub(r"[^0-9A-Za-z-]+", "-", key or "tundmatu").strip("-")
    return "kuu-%s" % (safe or "tundmatu")


def _structure_text(it: dict, plain: bool = False) -> str:
    """Struktuurse vahe lühitekst, nt '📄 +3 rida · ✉️ +1 · ☎️ −1 · 🔗 +2'.

    `plain=True` annab masinloetavama kuju (ilma emojideta, CSV jaoks).
    """
    d = it.get("muudatused")
    if not isinstance(d, dict):
        return ""
    parts: list[str] = []

    def num(key: str) -> int:
        try:
            return int(d.get(key) or 0)
        except (TypeError, ValueError):
            return 0

    def fmt(value: int) -> str:
        if value > 0:
            return "+%d" % value
        if value < 0:
            return "−%d" % abs(value)
        return "0"

    read = num("read")
    if plain:
        parts.append("read %s" % fmt(read))
        for key, word in (("epost", "epost"), ("telefon", "telefon"),
                          ("link", "link"), ("pilt", "pilt")):
            v = num(key)
            if v:
                parts.append("%s %s" % (word, fmt(v)))
    else:
        parts.append("📄 %s rida" % fmt(read))
        for key, icon in (("epost", "✉️"), ("telefon", "☎️"), ("link", "🔗"), ("pilt", "🖼")):
            v = num(key)
            if v:
                parts.append("%s %s" % (icon, fmt(v)))
    return " · ".join(parts)


def _delta_symbol(it: dict) -> str:
    """Muutuse suund: 📈 kasv, 📉 kahanemine, 🔁 vahetus, 📋 ametikohad."""
    if it.get("muutus") != "koosseis":
        return "📋"
    enne, parast = it.get("isikuid_enne"), it.get("isikuid_parast")
    if enne is None or parast is None:
        return "📋"
    net = int(parast) - int(enne)
    if net > 0:
        return "📈"
    if net < 0:
        return "📉"
    return "🔁"


def _delta_short(it: dict) -> str:
    """'76 → 75 (−1)' – lühike arvuline muutus pealkirja ja tabeli jaoks.

    Maskitud arv (None – alla k-anonüümsuse künnise) kuvatakse „—".
    """
    enne, parast = it.get("isikuid_enne"), it.get("isikuid_parast")
    e = "—" if enne is None else str(int(enne))
    p = "—" if parast is None else str(int(parast))
    out = "%s → %s" % (e, p)
    if enne is not None and parast is not None:
        net = int(parast) - int(enne)
        if net > 0:
            out += " (+%d)" % net
        elif net < 0:
            out += " (−%d)" % abs(net)
    return out


def _iso_dt(iso: str) -> datetime | None:
    """ISO-8646 UTC ajatempel -> datetime (None, kui puudub/rikutud)."""
    if not iso:
        return None
    try:
        return datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(timezone.utc)
    except ValueError:
        return None


_SPARK = "▁▂▃▄▅▆▇█"


def _sparkline(values: list[int]) -> str:
    """Väike tekstiline tulpdiagramm (iga märk = üks väärtus)."""
    if not values:
        return ""
    mx = max(values)
    if mx <= 0:
        return _SPARK[0] * len(values)
    out = []
    for v in values:
        idx = int(round(v / mx * (len(_SPARK) - 1)))
        out.append(_SPARK[max(0, min(len(_SPARK) - 1, idx))])
    return "".join(out)


def _render_md_summary(items: list[dict]) -> list[str]:
    """Koondvaade: koguarvud, aktiivseimad asutused ja nädalaaktiva sus."""
    lines: list[str] = ["## 📊 Kokkuvõte", ""]

    asutused: dict[str, dict] = {}
    koosseis = 0
    for it in items:
        name = str(it.get("asutus") or it.get("nimetus") or "?")
        rec = asutused.setdefault(name, {"n": 0, "plus": 0, "minus": 0, "viimane": ""})
        rec["n"] += 1
        if it.get("muutus") == "koosseis":
            koosseis += 1
            rec["plus"] += int(it.get("lisandus") or 0)
            rec["minus"] += int(it.get("lahkus") or 0)
        key = _chrono_key(it)
        if key > rec["viimane"]:
            rec["viimane"] = key

    plus = sum(int(r["plus"]) for r in asutused.values())
    minus = sum(int(r["minus"]) for r in asutused.values())
    newest = _iso_dt(_chrono_key(items[0])) if items else None
    lines += [
        "| Näitaja | Väärtus |",
        "|---|---|",
        "| Muudatusi kokku | **%d** |" % len(items),
        "| Asutusi, mille isikkooseis muutus | %d |" % len(asutused),
        "| Koosseisumuutused / ametikohamuutused | %d / %d |" % (koosseis, len(items) - koosseis),
        "| Teadaolev lisandus / lahkumine | +%d / −%d isikut |" % (plus, minus),
        "| Viimane muutus | %s |" % (
            estonian_time(newest).strftime("%d.%m.%Y %H:%M %Z") if newest else "–"),
        "",
    ]

    top = sorted(asutused.items(), key=lambda kv: (-int(kv[1]["n"]), kv[0]))[:10]
    if top:
        lines += [
            "### 🏆 Kõige aktiivsemad asutused",
            "",
            "| Asutus | Muutusi | Lisandus | Lahkus | Viimane muutus |",
            "|---|---:|---:|---:|---|",
        ]
        for name, rec in top:
            dt = _iso_dt(str(rec["viimane"]))
            when = estonian_time(dt).strftime("%d.%m.%Y %H:%M") if dt else "–"
            plus_cell = "+%d" % int(rec["plus"]) if int(rec["plus"]) else "–"
            minus_cell = "−%d" % int(rec["minus"]) if int(rec["minus"]) else "–"
            lines.append("| **%s** | %d | %s | %s | %s |" % (
                md_escape(name), int(rec["n"]), plus_cell, minus_cell, when))
        lines.append("")

    # Nädalaaktiva sus: viimased kuni 12 nädalat (ISO nädalad).
    weeks: dict[str, int] = {}
    for it in items:
        dt = _iso_dt(_chrono_key(it))
        if not dt:
            continue
        # Kahekohaline nädal (W05, mitte W5): varem sorteeris `sorted(weeks)`
        # lekseemiliselt ja W5..W9 läksid W46..W52 JÄRELE (aastavahetusel
        # segamini sparkline ja vale „N nädala jooksul" silt).
        key = "%s-W%02d" % (dt.isocalendar()[0], dt.isocalendar()[1])
        weeks[key] = weeks.get(key, 0) + 1
    if weeks:
        keys = sorted(weeks)
        recent = keys[-12:]
        counts = [weeks[k] for k in recent]
        lines += [
            "### 📈 Aktiivsus nädalate kaupa",
            "",
            "`%s`" % _sparkline(counts),
            "",
            "_%d muutust %d nädala jooksul (%s … %s). Iga märk = üks nädal, uusim paremal._"
            % (sum(counts), len(recent), recent[0], recent[-1]),
            "",
        ]
    return lines


def _render_md_table(items: list[dict]) -> list[str]:
    out = [
        "| Kuupäev (Eesti aeg) | Asutus | Muutus | Isikuid (enne → pärast) | Arhiveeritud koopiad (Wayback) | Originaal |",
        "|---|---|---|---|---|---|",
    ]
    for it in items:
        iso = it.get("snapshot_parast_iso") or it.get("avastatud_utc") or utc_now()
        dt = estonian_time(safe_parse_utc(iso))
        if it["muutus"] == "koosseis":
            typ = "👥 koosseis"
        elif it["muutus"] == "KAHTLANE":
            typ = "⚠️ kahtlane"
        else:
            typ = "📋 ametikohad"
        cnt = "%s %s" % (_delta_symbol(it), _delta_short(it))
        detail = _direction_detail(it)
        if detail:
            cnt += " (%s)" % detail
        struct = _structure_text(it)
        if struct:
            cnt += "<br><small>%s</small>" % struct
        anchor = ""
        if it.get("id"):
            anchor = '<a name="%s"></a>' % xml_escape(str(it["id"]))
        slug = _org_slug(str(it.get("asutus") or ""))
        asutus_cell = "**%s**" % md_escape(str(it["asutus"]))
        if slug:
            asutus_cell = "[%s](%s/#asutus/%s)" % (asutus_cell, SITE_URL, slug)
        out.append("| %s%s | %s | %s | %s | [enne](%s) → [pärast](%s) | [%s](%s) |" % (
            anchor,
            dt.strftime("%d.%m.%Y %H:%M"),
            asutus_cell,
            typ,
            cnt,
            it.get("snapshot_enne_url") or "", it.get("snapshot_parast_url") or "",
            md_escape(str(it["nimetus"])), it.get("final_url") or ""))
    return out


def _render_md_recent(it: dict) -> list[str]:
    iso = it.get("snapshot_parast_iso") or it.get("avastatud_utc") or utc_now()
    dt = estonian_time(safe_parse_utc(iso))
    emoji = "👥" if it["muutus"] == "koosseis" else "📋"
    typ = "koosseis muutus" if it["muutus"] == "koosseis" else "ametikohad muutusid"
    detail = _direction_detail(it)
    suffix = (" — %s" % detail) if detail else ""
    anchor = " · [#%s](#%s)" % (it["id"], it["id"]) if it.get("id") else ""
    return [
        "- **%s** · %s **%s** — %s: %s %s%s%s" % (
            dt.strftime("%d.%m.%Y %H:%M"), emoji, md_escape(str(it["asutus"])), typ,
            _delta_symbol(it), _delta_short(it), suffix, anchor),
        "  - Arhiiv: [enne](%s) → [pärast](%s) · [Originaal](%s)" % (
            it.get("snapshot_enne_url") or "", it.get("snapshot_parast_url") or "",
            it.get("final_url") or ""),
    ]


def _valdkond_feed_cell(valdkond_feeds: list[dict] | None) -> str:
    """Markdown-lahter valdkondlike RSS-voogude loeteluga (või „–”, kui neid pole)."""
    if not valdkond_feeds:
        return "–"
    parts = []
    for f in valdkond_feeds:
        parts.append("[%s](%s) (%d)" % (md_escape(str(f.get("nimi") or "?")),
                                        f.get("url") or "", int(f.get("arv") or 0)))
    return " · ".join(parts)


def render_md(history: dict, feed_url: str, tracked: int = 0, repo_url: str = "",
              valdkond_feeds: list[dict] | None = None) -> str:
    """Renderdab professionaalse, kumulatiivse isikkooseisu muudatuste logi."""
    items = _sorted_muutused(history)
    generated_iso = history.get("generated_at_utc") or utc_now()
    gen_local = estonian_time(safe_parse_utc(generated_iso))
    total = len(items)

    raw_base = ""
    if repo_url:
        raw_base = repo_url.replace("github.com", "raw.githubusercontent.com").rstrip("/") + "/main"
    snapshots_url = (raw_base + "/exports/snapshots.csv") if raw_base else "./exports/snapshots.csv"
    json_url = (raw_base + "/exports/roster-muudatused.json") if raw_base else "./exports/roster-muudatused.json"
    csv_url = (raw_base + "/exports/roster-muudatused.csv") if raw_base else "./exports/roster-muudatused.csv"
    site_url = "https://accessone67.github.io/eesti-veebiarhiveerija/"
    # NB! Wiki lehe failinimi on ASCII-kujul ("jalgimine", ilma täpitähtedeta) –
    # sellega peab ka URL täpselt kattuma.
    wiki_url = ("https://github.com/accessone67/eesti-veebiarhiveerija/wiki/"
                "Isikkooseisu-muudatuste-jalgimine")
    wiki_rss_url = wiki_url + "#kuidas-rss-voogu-tellida"

    badges = [
        _shield("uuendatud", gen_local.strftime("%d.%m.%Y"), "blue"),
        _shield("muudatusi kokku", str(total), "brightgreen" if total else "lightgrey"),
    ]
    if tracked > 0:
        badges.append(_shield("jälgitavaid lehti", str(tracked), "lightgrey"))
    newest = _iso_dt(_chrono_key(items[0])) if items else None
    if newest:
        badges.append(_shield("viimane muutus", estonian_time(newest).strftime("%d.%m.%Y"), "informational"))

    lines = [
        "# Isikkooseisu muudatuste logi",
        "",
        " ".join(badges),
        "",
        "> Automaatne, **kumulatiivne** register avaliku sektori asutuste **isikkooseisu**",
        "> (personali) muutustest. Muutus tuvastatakse **Wayback Machine'i** arhiveeritud",
        "> koopiate võrdlemisel – originaallehti ei külastata. Siin on ainult **viited** ja",
        "> **arvud**; nimesid, ametikohti ega kontaktandmeid ei salvestata.",
        "",
        "| | |",
        "|---|---|",
        "| 🕒 **Viimati uuendatud** | %s |" % gen_local.strftime("%d.%m.%Y %H:%M %Z"),
        "| 📊 **Muudatusi kokku** | %d |" % total,
        "| 🔔 **RSS-voog** | [roster-muudatused.xml](%s) · [JSON Feed](%s) · [tellimise juhend](%s) |"
        % (feed_url, (raw_base + "/exports/feed.json") if raw_base else "./exports/feed.json", wiki_rss_url),
        "| 🗂️ **Valdkondlikud RSS-voogud** | %s |" % _valdkond_feed_cell(valdkond_feeds),
        "| 📋 **Masinloetav register** | [JSON](%s) · [CSV](%s) |" % (json_url, csv_url),
        "| 🗂️ **Kõik arhiveeritud lehed** | [snapshots.csv](%s) |" % snapshots_url,
        "| 🖥️ **Veebivaade** | [Otsitav vaade GitHub Pages'is](%s) |" % site_url,
        "| 📖 **Lugemisjuhend** | [Wiki: Isikkooseisu muudatuste jälgimine](%s) |" % wiki_url,
        "",
        "---",
        "",
    ]

    if not items:
        lines += [
            "## 📭 Muudatused",
            "",
            "> Hetkel ei ole ühtegi isikkooseisu muudatust tuvastatud. Esimesed kanded ilmuvad",
            "> siia automaatselt, kui mõne asutuse isikkooseis arhiveeritud koopiate vahel muutub.",
            "",
        ]
    else:
        lines += [
            "## 📌 Viimased muudatused",
            "",
        ]
        for it in items[:5]:
            lines += _render_md_recent(it)
        lines.append("")
        lines += _render_md_summary(items)

        if len(items) <= 5:
            lines += ["## 📜 Muudatuste ajalugu", ""]
            lines += _render_md_table(items)
            lines.append("")
        else:
            # Kuude kaupa kokkuvolditavad plokid – 100+ reaga tabel on ühes
            # tükis raskesti loetav, kuu kaupa saab lugeja kohe õige leida.
            months: dict[str, list[dict]] = {}
            for it in items:
                key = (_chrono_key(it) or "")[:7] or "Tundmatu"
                months.setdefault(key, []).append(it)
            # Kuude koondtabel + sisukord: lugeja näeb kohe, millal mis toimus,
            # ilma et peaks kõiki <details> plokke läbi kerima.
            lines += [
                "## 📜 Kogu ajalugu",
                "",
                "_Kirjed on kronoloogilises järjekorras (sündmuse aeg Eesti aja järgi). "
                "Klõpsa kuul, et avada._",
                "",
                "| Kuu | Kirjeid | Lisandus | Lahkus | Avatav plokk |",
                "|---|---:|---:|---:|---|",
            ]
            for key in sorted(months, reverse=True):
                group = months[key]
                m_plus = sum(int(i.get("lisandus") or 0) for i in group)
                m_minus = sum(int(i.get("lahkus") or 0) for i in group)
                lines.append("| **%s** | %d | +%d | −%d | [ava](#%s) |" % (
                    _month_label(key), len(group), m_plus, m_minus, _month_anchor(key)))
            lines.append("")
            for key in sorted(months, reverse=True):
                group = months[key]
                plus = sum(int(i.get("lisandus") or 0) for i in group)
                minus = sum(int(i.get("lahkus") or 0) for i in group)
                lines += [
                    '<a id="%s"></a>' % _month_anchor(key),
                    "",
                    "<details>",
                    "<summary><b>%s</b> — %d muutust · +%d / −%d isikut</summary>"
                    % (_month_label(key), len(group), plus, minus),
                    "",
                ]
                lines += _render_md_table(group)
                lines += [
                    "",
                    "</details>",
                    "",
                ]

    hoiatused = [v for v in history.get("hoiatused", {}).values() if v.get("staatus") == "kahtlane"]
    if hoiatused:
        hoiatused.sort(key=_chrono_key, reverse=True)
        lines += [
            "---",
            "",
            "## ⚠️ Kahtlased tuvastused (käsitsi ülevaatus)",
            "",
            "> Järsud hüpped isikkooseisu arvus (üle 50%) loetakse tõenäoliselt lehe/parseri",
            "> tõrkeks, mitte tegelikuks personalimuutuseks. Need kanded EI lähe põhilogi, kuid on",
            "> siin loetletud, et neid saaks vajadusel käsitsi üle vaadata.",
            "",
        ]
        lines += _render_md_table(hoiatused)
        lines.append("")

    lines += [
        "---",
        "",
        "## 🔍 Kuidas seda logi lugeda",
        "",
        "- **Kuupäev** – hetktõmmise aeg (Eesti aeg), millal muutus arhiveeritud koopias ilmnes.",
        "- **Isikuid (enne → pärast)** – tuvastatud isikkooseisu suurus; arv ei avalda, kes täpselt.",
        "- **Sümbolid** – 📈 koosseis kasvas · 📉 koosseis kahanes · 🔁 koosseis vahetus sama",
        "  suurusega (arv jäi samaks) · 📋 muutusid ainult ametikohad.",
        "- **Arhiveeritud koopiad (Wayback)** – kaks püsivat linki Internet Archive'i: `enne`",
        "  (eelmine seis) ja `pärast` (uus seis).",
        "- **Originaal** – link asutuse praegusele lehele.",
        "- **#id** – kirje püsiv identifikaator; seda saab kasutada ankru- või API-viites.",
        "",
        "Muutuse sisu kontrollimiseks ava link **pärast** ja võrdle seda lingiga **enne** –",
        "näed täpselt, mis kahe arhiveeritud koopia vahel muutus. Kiirem viis: klõpsa\n"
        "veebivaates asutuse nimel ja vaata kõiki selle asutuse muutusi ühest kohast.",
        "",
        "## 🛡️ Metoodika ja privaatsus",
        "",
        "- Võrdlus toimub **ainult Wayback Machine'i** koopiate põhjal; originaalservereid ei külastata.",
        "- Isikkooseisust arvutatakse **sõrmejäljed** (räsid) ja võrreldakse; sellesse faili ega",
        "  gitti ei salvestata nimesid, ametikohti ega kontaktandmeid.",
        "- **k-anonüümsus:** alla %d isiku jäävaid lahtreid (enne või pärast) ei võrrelda ega" % K_ANONYMITY,
        "  avaldata, et välistada kaudne isikute tuvastamine.",
        "- **Julgeoleku-/jõustruktuuride väikeüksuseid** (politsei, piirivalve, kaitsevägi,",
        "  Kaitseliit, pääste, sisekontroll jne; alla %d isiku) ei võrrelda ega avaldata" % SECURITY_MIN_ROSTER,
        "  vaikimisi üldse.",
        "- Järsud, üle 50% hüpped ja tühjad lehed loetakse pigem lehe/parseri tõrkeks ning neid",
        "  logisse **ei** kanta.",
        "- Logi on **kumulatiivne**: uued kanded lisatakse ettepoole, vanu ei kustutata.",
        "",
        "---",
        "",
        "## 📮 Teata veast või vaidlustage kanne",
        "",
        "Register on automaatne ja võib eksida (nt loeb parser mõne asutuse juures",
        "lisarea isikuks või jääb mõni muutus tuvastamata). Kui märkad viga:",
        "",
        "1. **Kontrolli ise:** ava kirje juures lingid `enne` ja `pärast` ning võrdle",
        "   isikkooseisu arvu. Metoodika on kirjeldatud allpool ja",
        "   [veebivaate kontrollilehel](%s/kontrolli.html)." % SITE_URL,
        "2. **Teata:** ava [eemaldamistaotlus](%s/issues/new?template=eemaldamistaotlus.yml)" % repo_url if repo_url else
        "2. **Teata:** ava repositooriumis issue (mall „eemaldamistaotlus”).",
        "   Vajadusel eemaldame kande või asutuse registrist.",
        "3. **Kiire vastus:** kui leht on juba kadunud või muutunud, võib kanne olla",
        "   aegunud – märgi see ära, me lisame paranduse metoodikasse.",
        "",
        "---",
        "",
        "_Fail genereeritakse automaatselt arhiveerimisjooksu järel (`detect_isikkooseis.py`). · "
        "Genereeritud: `%s` · RSS: [roster-muudatused.xml](%s) · Alusandmed: [snapshots.csv](%s)_"
        % (generated_iso, feed_url, snapshots_url),
        "",
    ]
    return "\n".join(lines)


def md_escape(s: str) -> str:
    return s.replace("|", "\\|").replace("\n", " ")


def xml_escape(s: str) -> str:
    return html.escape(s, quote=True)


def _eet_date(iso: str) -> str:
    """ISO (UTC) -> Eesti kohalik kuupäev DD.MM.YYYY (tühi, kui sisend puudub)."""
    if not iso:
        return ""
    return estonian_time(safe_parse_utc(iso)).strftime("%d.%m.%Y")


def _direction_detail(it: dict) -> str:
    """Inimloetav suunakirjeldus (ainult arvud) – tühi, kui andmed puuduvad.

    Õiguslikult ohutu: ei sisalda nimesid ega ametikohti, ainult agregaatarve.
    """
    if it.get("muutus") == "koosseis":
        if it.get("lisandus") is None or it.get("lahkus") is None:
            # Suund teadmata. Kui arv jäi samaks, on tegu koosseisu vahetusega
            # sama arvu piires – näita seda selgesõnaliselt (mitte eksitavat
            # paljast „5 → 5"), et lugeja ei peaks muutust veaks.
            if int(it.get("isikuid_enne") or 0) == int(it.get("isikuid_parast") or 0):
                return "koosseis vahetus"
            return ""
        return "lisandus %d, lahkus %d" % (it["lisandus"], it["lahkus"])
    if it.get("ametikoht_muutus") is None:
        return ""
    return "ametikohamuutus %d" % it["ametikoht_muutus"]


def _normalize_direction(it: dict) -> dict:
    """Parandab ajaloolised kanded, kus suunaarvud on arvumuutusega vastuolus.

    Invariant: isikuid_parast - isikuid_enne == lisandus - lahkus. Kui see ei
    kehti (nt vanem kande „73 → 74, lisandus 0, lahkus 0"), on suund
    ebausaldusväärne – nullime selle, et logi/RSS ei näitaks eksitavaid arve.
    Tagastab sama (muudetud) sõnastiku.
    """
    if (it.get("muutus") == "koosseis"
            and it.get("lisandus") is not None and it.get("lahkus") is not None):
        net = int(it.get("isikuid_parast") or 0) - int(it.get("isikuid_enne") or 0)
        if net != int(it["lisandus"]) - int(it["lahkus"]):
            it["lisandus"] = None
            it["lahkus"] = None
            it["ametikoht_muutus"] = None
    return it


def _status_icon(olek: str) -> str:
    """STATUS.md oleku sildile vastav emoji (RSS-i professionaalsemaks)."""
    if olek in ("Värskelt salvestatud", "Eelmine koopia"):
        return "🟢"
    if olek == "Ajutine tõrge":
        return "🟠"
    if olek in ("Järjekorras", "Ootel"):
        return "⏳"
    return ""


def _item_pub_dt(it: dict, fallback: datetime) -> datetime:
    """Kirje avaldamishetk: sündmuse (hetktõmmise) aeg, mitte tuvastusaeg."""
    return (_iso_dt(str(it.get("snapshot_parast_iso") or ""))
            or _iso_dt(str(it.get("avastatud_utc") or ""))
            or fallback)


def _item_title(it: dict) -> str:
    """Lugejas kuvatav pealkiri: kuupäev · asutus: muutus koos suunaga."""

    dt = _item_pub_dt(it, datetime.now(timezone.utc))
    date_str = estonian_time(dt).strftime("%d.%m.%Y")
    if it.get("muutus") == "koosseis":
        what = "koosseis %s" % _delta_short(it)
    else:
        what = "ametikohad muutusid (%d isikut)" % int(it.get("isikuid_parast") or 0)
    return "%s · %s: %s" % (date_str, it.get("asutus") or it.get("nimetus") or "?", what)


def _item_link(it: dict, status: dict | None) -> str:
    """Kirje põhilink: Waybacki arhiveeritud koopia (MITTE originaalleht).

    RSS/JSON-lugejad teevad lingi lehele lisa-päringu (nt og:image eelvaade),
    seega ei tohi põhilink olla originaalserver – Waybacki lehe varad on
    archive.orgi hostitud ja originaali vastu päringut ei teki. Originaal-link
    on kirjelduses („Originaal: …") endiselt alles.
    """
    return (it.get("snapshot_parast_url")
            or it.get("snapshot_enne_url")
            or (status or {}).get("ava_url")
            or it.get("final_url") or "")


def _item_tags(it: dict, valdkond: str) -> list[str]:
    tags = []
    if valdkond:
        tags.append(valdkond)
    if it.get("muutus") == "koosseis":
        tags.append("muutus:koosseis")
    else:
        tags.append("muutus:ametikohad")
    return tags


def _item_body(it: dict, status: dict | None) -> tuple[str, str]:
    """RSS/JSON-i kirje sisu: (HTML, lihttekstiline kokkuvõte)."""
    detail = _direction_detail(it)
    if it.get("muutus") == "koosseis":
        # NB! isikuid_enne/parast võib olla None (k-anonüümsuse mask) – int(None)
        # viskas siin erindi ja külmutas KOGU voo renderdamise (RSS, feed.json,
        # CSV, MD) igaveseks, sest katkine kirje jäi ajalukku alles.
        def _pv(v: object) -> str:
            return "—" if v is None else str(int(str(v)))

        lead = "Isikkooseis muutus: <strong>%s → %s</strong> isikut" % (
            _pv(it.get("isikuid_enne")), _pv(it.get("isikuid_parast")))
        lead_text = "Isikkooseis muutus: %s → %s isikut" % (
            _pv(it.get("isikuid_enne")), _pv(it.get("isikuid_parast")))
    else:
        lead = "Ametikohad muutusid (isikuid: <strong>%d</strong>" % int(it.get("isikuid_parast") or 0)
        lead_text = "Ametikohad muutusid (isikuid: %d" % int(it.get("isikuid_parast") or 0)
    if detail:
        lead += ", %s" % detail
        lead_text += ", %s" % detail
    if it["muutus"] != "koosseis":
        lead += ")"
        lead_text += ")"
    lead += "."
    lead_text += "."

    # NB! HTML-sildid jäetakse siin tahtlikult alles (RSS-i description on HTML),
    # aga dünaamilised väärtused (nimed, URL-id) tuleb eraldi eskeipida.
    enne = xml_escape(it.get("snapshot_enne_url") or "")
    parast = xml_escape(it.get("snapshot_parast_url") or "")
    orig = xml_escape(it.get("final_url") or "")
    name = xml_escape(it.get("nimetus") or it.get("asutus") or "")
    # Lingi tekstile lisatakse viidatava hetktõmmise kuupäev (Eesti aeg),
    # et oleks kohe selge, millisele kuupäevale kumbki link viitab.
    enne_iso = it.get("snapshot_enne_iso") or ts_to_iso(it.get("snapshot_enne_ts") or "")
    parast_iso = it.get("snapshot_parast_iso") or ts_to_iso(it.get("snapshot_parast_ts") or "")
    enne_date = _eet_date(enne_iso)
    parast_date = _eet_date(parast_iso)
    enne_label = xml_escape("enne" + (" (%s)" % enne_date if enne_date else ""))
    parast_label = xml_escape("pärast" + (" (%s)" % parast_date if parast_date else ""))
    # Faktide read esitatakse loeteluna – skaneeritavam kui üks pikk lõik.
    rows = [
        "<li><strong>Arhiveeritud (Wayback):</strong> <a href=\"%s\">%s</a> → <a href=\"%s\">%s</a></li>"
        % (enne, enne_label, parast, parast_label),
        "<li><strong>Originaal:</strong> <a href=\"%s\">%s</a></li>" % (orig, name),
    ]
    text_rows = [
        "Arhiveeritud (Wayback): %s → %s" % (it.get("snapshot_enne_url") or "", it.get("snapshot_parast_url") or ""),
        "Originaal: %s" % (it.get("final_url") or ""),
    ]

    struct = _structure_text(it, plain=True)
    if struct:
        rows.append("<li><strong>Lehe struktuur (arvud):</strong> %s</li>" % xml_escape(struct))
        text_rows.append("Lehe struktuur (arvud): %s" % struct)

    # Kui tuvastus toimus teisel päeval kui hetktõmmis ise, ütle see välja –
    # muidu näib kirje kuupäev feed-lugejas eksitav.
    pub = _item_pub_dt(it, datetime.now(timezone.utc))
    av = _iso_dt(str(it.get("avastatud_utc") or ""))
    if av and av.date() != pub.date():
        rows.append("<li><strong>Tuvastatud:</strong> %s</li>" % estonian_time(av).strftime("%d.%m.%Y %H:%M"))
        text_rows.append("Tuvastatud: %s" % estonian_time(av).strftime("%d.%m.%Y %H:%M"))

    # Praegune arhiiviseis STATUS.md-st (sama info, mis snapshots.csv) +
    # asutuse valdkondlik liigitus (master.txt ' - ' struktuur).
    valdkond = (status.get("alarühm") or "").strip() if status else ""
    if valdkond:
        rows.append("<li><strong>Valdkond:</strong> %s</li>" % xml_escape(valdkond))
        text_rows.append("Valdkond: %s" % valdkond)
    links_row = ""
    if status and (status.get("olek") or status.get("aeg_eesti") or status.get("onnestumine")):
        parts = []
        text_parts = []
        if status.get("olek"):
            icon = _status_icon(status["olek"])
            parts.append("%s %s" % (icon, xml_escape(status["olek"])) if icon
                         else xml_escape(status["olek"]))
            text_parts.append(status["olek"])
        if status.get("aeg_eesti"):
            parts.append("viimane koopia %s" % xml_escape(status["aeg_eesti"]))
            text_parts.append("viimane koopia %s" % status["aeg_eesti"])
        if status.get("onnestumine"):
            parts.append("õnnestumine %s" % xml_escape(status["onnestumine"]))
            text_parts.append("õnnestumine %s" % status["onnestumine"])
        rows.append("<li><strong>Praegune arhiiviseis:</strong> %s</li>" % " · ".join(parts))
        text_rows.append("Praegune arhiiviseis: %s" % " · ".join(text_parts))
        slinks = []
        tlinks = []
        if status.get("ava_url"):
            slinks.append("<a href=\"%s\">Ava koopia</a>" % xml_escape(status["ava_url"]))
            tlinks.append("Ava koopia: %s" % status["ava_url"])
        if status.get("vordle_url"):
            slinks.append("<a href=\"%s\">Võrdle muudatusi</a>" % xml_escape(status["vordle_url"]))
            tlinks.append("Võrdle muudatusi: %s" % status["vordle_url"])
        if status.get("ajalugu_url"):
            slinks.append("<a href=\"%s\">Ajalugu</a>" % xml_escape(status["ajalugu_url"]))
            tlinks.append("Ajalugu: %s" % status["ajalugu_url"])
        if slinks:
            links_row = "<p><strong>Lingid:</strong> %s</p>" % " · ".join(slinks)
            text_rows.append("Lingid: %s" % " · ".join(tlinks))

    body = "<p>%s</p><ul>%s</ul>" % (lead, "".join(rows))
    if links_row:
        body += "<hr>%s" % links_row
    return body, "\n".join([lead_text] + ["- " + r for r in text_rows])


FEED_MAX_ITEMS = 100


def render_rss(history: dict, feed_url: str, repo_url: str,
               status_lookup: dict | None = None,
               channel_title: str = "", channel_desc: str = "") -> str:
    # Voogudes hoitakse ainult viimased N kirjet (kumulatiivne ajalugu jääb
    # JSON-i/MD-sse): ilma piiranguta kasvaksid RSS/JSON-feed aastaga mitme
    # megabaidini ja lugejad ei jõua neid enam parsida.
    items = _sorted_muutused(history)[:FEED_MAX_ITEMS]
    status_lookup = status_lookup or {}
    now = datetime.now(timezone.utc)
    # Kuupäev pealkirja alguses, et hiljem oleks kohe näha, mis kuupäeva seis
    # voog on (Eesti kohalik aeg).
    feed_title = "%s – %s" % (
        estonian_time(now).strftime("%d.%m.%Y"),
        channel_title or "Eesti avaliku veebi arhiiv – isikkooseisu muudatused")
    site_url = "https://accessone67.github.io/eesti-veebiarhiveerija/"
    last_pub = _item_pub_dt(items[0], now) if items else now
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" '
        'xmlns:content="http://purl.org/rss/1.0/modules/content/">',
        "  <channel>",
        "    <title>%s</title>" % xml_escape(feed_title),
        "    <link>%s</link>" % xml_escape(site_url if not repo_url else repo_url),
        "    <description>%s</description>" % xml_escape(
            channel_desc or
            "Automaatsed teavitused avaliku sektori asutuste isikkooseisu (personali) muutustest. "
            "Kirje sisaldab linki Wayback Machine'i arhiveeritud koopiale ja originaallehele."),
        "    <language>et</language>",
        "    <copyright>%s</copyright>" % xml_escape(
            "Eesti avaliku veebi arhiiv (MIT-litsents) – andmed on vabalt kasutatavad, viita allikale."),
        "    <managingEditor>%s</managingEditor>" % xml_escape(
            "accessone67@users.noreply.github.com (Tambet Paide)"),
        "    <generator>detect_isikkooseis.py (Eesti veebiarhiveerija)</generator>",
        "    <docs>https://www.rssboard.org/rss-specification</docs>",
        "    <ttl>60</ttl>",
        "    <category>isikkooseis</category>",
        "    <category>avalik sektor</category>",
        "    <lastBuildDate>%s</lastBuildDate>" % rfc822_local(now),
        "    <pubDate>%s</pubDate>" % rfc822_local(last_pub),
        "    <atom:link href=\"%s\" rel=\"self\" type=\"application/rss+xml\"/>" % xml_escape(feed_url),
    ]
    for it in items:
        dt = _item_pub_dt(it, now)
        status = status_lookup.get(it.get("final_url") or "")
        valdkond = (status.get("alarühm") or "").strip() if status else ""
        body, _text = _item_body(it, status)

        lines += [
            "    <item>",
            "      <title>%s</title>" % xml_escape(_item_title(it)),
            # Kirje põhilink viib Waybacki arhiveeritud koopiale, MITTE
            # originaallehele. Põhjus: RSS-lugejad teevad lingi lehele
            # lisa-päringu (nt og:image eelvaatepilt) – originaalserverit ei
            # tohi koormata ja WayBacki lehe varad on archive.orgi hostitud,
            # seega ei teki päringut originaali vastu. Originaal-link on
            # kirjelduses ("Originaal: …") endiselt olemas.
            "      <link>%s</link>" % xml_escape(_item_link(it, status)),
            "      <guid isPermaLink=\"false\">%s</guid>" % xml_escape(it.get("id") or ""),
        ]
        # Valdkondlik liigitus (nt 'Riik - Ministeeriumid') + muutuse liik RSS-i
        # kategooriatena, et lugeja saaks voogu filtreerida.
        for tag in _item_tags(it, valdkond):
            lines.append("      <category>%s</category>" % xml_escape(tag))
        lines += [
            "      <pubDate>%s</pubDate>" % rfc822_local(dt),
            # NB! HTML tuleb mähkida CDATA-sse: toored <p>/<a>-sildid oleksid
            # XML-i seisukohalt description'i ALAM-elemendid, mille tulemusel
            # liidab RSS-lugeja teksti üheks pidevaks joruks (vt. vigane feed).
            "      <description><![CDATA[%s]]></description>" % body,
            # content:encoded pakub sama täis-HTML-i lugejatele, mis eelistavad
            # seda kirjet description'i asemel (nt Feedly, Inoreader, Reeder).
            "      <content:encoded><![CDATA[%s]]></content:encoded>" % body,
            "    </item>",
        ]
    lines += [
        "  </channel>",
        "</rss>",
        "",
    ]
    return "\n".join(lines)


def render_json_feed(history: dict, feed_url: str, repo_url: str,
                     status_lookup: dict | None = None) -> str:
    """JSON Feed 1.1 (https://www.jsonfeed.org/version/1.1/) RSS-i kõrval.

    Kaasaegsem ja rangem formaat kui RSS: struktuur on JSON, seega ei ole
    XML-eskeipimise ja CDATA probleeme ning tarbija saab kirjeid otse töödelda.
    """
    items = _sorted_muutused(history)[:FEED_MAX_ITEMS]
    status_lookup = status_lookup or {}
    now = datetime.now(timezone.utc)
    out_items: list[dict] = []
    for it in items:
        status = status_lookup.get(it.get("final_url") or "")
        valdkond = (status.get("alarühm") or "").strip() if status else ""
        body_html, body_text = _item_body(it, status)
        pub = _item_pub_dt(it, now)
        out_items.append({
            "id": it.get("id") or "",
            # Põhilink = Waybacki arhiveeritud koopia (nagu RSS-is), mitte
            # originaalleht – JSON Feed lugejad teevad lingi lehele samuti
            # eelvaatepildi päringu. Originaal on content_html-is alles.
            "url": _item_link(it, status),
            "title": _item_title(it),
            "content_html": body_html,
            # Lühikokkuvõte (üherealine) hoiab feedi kompaktse; täis-HTML on
            # content_html väljas.
            "summary": body_text.split("\n")[0],
            "date_published": pub.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "date_modified": (
                _iso_dt(str(it.get("avastatud_utc") or "")) or pub).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tags": _item_tags(it, valdkond),
            "language": "et",
        })
    feed = {
        "version": "https://jsonfeed.org/version/1.1",
        "title": "Eesti avaliku veebi arhiiv – isikkooseisu muudatused",
        "home_page_url": repo_url or "https://accessone67.github.io/eesti-veebiarhiveerija/",
        "feed_url": feed_url,
        "description": ("Automaatsed teavitused avaliku sektori asutuste isikkooseisu "
                        "(personali) muutustest, tuvastatud Wayback Machine'i koopiate võrdlemisel. "
                        "Avaldatakse ainult viited ja arvud, mitte nimesid."),
        "language": "et",
        "authors": [{"name": "Tambet Paide", "url": "https://github.com/accessone67"}],
        "icon": "https://accessone67.github.io/eesti-veebiarhiveerija/icon.svg",
        "items": out_items,
    }
    return json.dumps(feed, ensure_ascii=False, indent=2) + "\n"


def render_csv(history: dict, status_lookup: dict | None = None) -> str:
    """Muudatuste register CSV-na (tabelarvutus, andmeanalüüs, ajakirjandus)."""
    items = _sorted_muutused(history)
    status_lookup = status_lookup or {}
    now = datetime.now(timezone.utc)
    buf: list[str] = []

    def cell(value) -> str:
        s = "" if value is None else str(value)
        if any(c in s for c in [",", '"', "\n", "\r"]):
            return '"' + s.replace('"', '""') + '"'
        return s

    header = ["id", "kuupaev_eesti", "kuupaev_utc", "asutus", "valdkond", "muutus",
              "isikuid_enne", "isikuid_parast", "muutus_arv", "lisandus", "lahkus",
              "ametikohamuutus", "meetod", "arhiiv_enne", "arhiiv_parast", "originaal",
              "olek", "onnestumine", "lehe_struktuur"]
    buf.append(",".join(header))
    for it in items:
        status = status_lookup.get(it.get("final_url") or "")
        pub = _item_pub_dt(it, now)
        enne = int(it.get("isikuid_enne") or 0)
        parast = int(it.get("isikuid_parast") or 0)
        row = [
            it.get("id") or "",
            estonian_time(pub).strftime("%d.%m.%Y %H:%M"),
            pub.strftime("%Y-%m-%dT%H:%M:%SZ"),
            it.get("asutus") or it.get("nimetus") or "",
            (status.get("alarühm") or "") if status else "",
            it.get("muutus") or "",
            enne, parast, parast - enne,
            "" if it.get("lisandus") is None else it.get("lisandus"),
            "" if it.get("lahkus") is None else it.get("lahkus"),
            "" if it.get("ametikoht_muutus") is None else it.get("ametikoht_muutus"),
            it.get("meetod") or "",
            it.get("snapshot_enne_url") or "",
            it.get("snapshot_parast_url") or "",
            it.get("final_url") or "",
            (status.get("olek") or "") if status else "",
            (status.get("onnestumine") or "") if status else "",
            _structure_text(it, plain=True),
        ]
        buf.append(",".join(cell(v) for v in row))
    return "\n".join(buf) + "\n"
# -----------------------------------------------------------------------------
# Ühe lehe analüüs (allalaadimine + sõrmejäljestamine)
# -----------------------------------------------------------------------------
def analyze_entry(entry: dict, baseline: dict, previous: dict, args, limiter) -> tuple[dict | None, dict | None, str | None]:
    """Laeb ja sõrmejäljestab ühe lehe praeguse (ja vajadusel eelmise) seisu.

    Tagastab (cur, prev, prev_ts):
      - `cur=None` – praegust ei saanud (allalaadimine/lugemine ebaõnnestus);
      - `prev=None` – võrdlusbaasi pole (uus leht või CDX-st eelmist ei leidnud).

    Pretsedents eelmise seisu valikul on sama mis varasemas järjestikuses
    loogikas: 1) baseline, 2) kohalik eelmise päeva kaust, 3) Waybacki CDX.
    """
    key = entry["final_url"]
    local = bool(entry.get("file"))
    try:
        # Praegune hetktõmmis.
        if local:
            try:
                with open(entry["file"], "rb") as fh:
                    raw = fh.read()
            except Exception as e:
                sys.stderr.write("  ! faili lugemine ebaõnnestus: %s (%s)\n" % (entry["file"], e))
                return None, None, ""
        else:
            data = download_snapshot(entry["ava_url"], args.timeout, args.delay, limiter)
            if data is None:
                return None, None, ""
            raw = data
        cur = fingerprint(raw, entry.get("file") or entry["nimetus"], "local" if local else "wayback")

        # Eelmine hetktõmmis.
        prev = baseline.get(key)
        prev_ts = None
        if prev is not None:
            prev = dict(prev)
            prev_ts = prev.get("wayback_ts") or ""
        elif local and key in previous:
            p = previous[key]
            try:
                with open(p["file"], "rb") as fh:
                    praw = fh.read()
            except Exception:
                praw = None
            if praw is not None:
                prev = {
                    "wayback_ts": p["wayback_ts"],
                    "iso": ts_to_iso(p["wayback_ts"]),
                    **fingerprint(praw, p["file"], "local-previous"),
                }
                prev_ts = p["wayback_ts"]
        elif not local:
            # Esimene jooks: otsi Waybackist kõige värskem varasem õnnestunud hetktõmmis.
            cdx = cdx_previous(key, entry["wayback_ts"], args.timeout, args.delay, limiter)
            if cdx is not None:
                pts, poriginal = cdx
                praw = download_snapshot(wayback_snapshot_url(pts, poriginal), args.timeout, args.delay, limiter)
                if praw is not None:
                    prev = {
                        "wayback_ts": pts,
                        "iso": ts_to_iso(pts),
                        "original": poriginal,
                        **fingerprint(praw, "%s_%s" % (entry["nimetus"], pts), "wayback-prev"),
                    }
                    prev_ts = pts
        return cur, prev, prev_ts
    except Exception as e:  # turvavõrk: üks vigane leht ei tohi jooksu peatada
        sys.stderr.write("  ! viga lehel %s: %s\n" % (key, e))
        return None, None, ""


# -----------------------------------------------------------------------------
# Pealoogika
# -----------------------------------------------------------------------------
def dedupe_entries(entries: list[dict]) -> tuple[list[dict], int]:
    """Jäta iga final_url-i kohta ainult ESIMENE kirje.

    Kaks sissekannet, mis suunavad samale lõpp-URL-ile (nt http:// ja https://
    variant), tekitaksid kaks kirjet: teine võrdleks esimese just kirjutatud
    baasrida vastu ja emiteeriks vale „muutuse". Tagastab (kirjed, vahele jäetud).
    """
    seen: set = set()
    out: list[dict] = []
    dropped = 0
    for entry in entries:
        url = entry.get("final_url") or ""
        if url in seen:
            dropped += 1
            continue
        seen.add(url)
        out.append(entry)
    return out, dropped


def merge_items(new_items: list[dict], old_items: list[dict]) -> list[dict]:
    """Uued kirjed + varasem ajalugu, id järgi deduplikeeritult (uusimad ees)."""
    seen: set = set()
    out: list[dict] = []
    for it in list(new_items) + list(old_items):
        iid = it.get("id")
        if iid in seen:
            continue
        seen.add(iid)
        out.append(it)
    return out


def write_checkpoint(baseline_path: str, json_path: str, baseline: dict,
                     history: dict, new_items: list[dict]) -> None:
    """Kontrollpunkt: kirjutab AJALOO (koos seni kogutud kirjetega) ja baasi.

    NB! Ajalugu kirjutatakse ENNE baasi. Varem salvestati esimesena baas (milles
    on juba uus `wayback_ts` ja `viimane_kontroll_iso`), aga uued kirjed lisati
    ajalukku alles jooksu lõpus – kui protsess tapeti (SIGKILL/OOM/ajaummutus)
    pärast kontrollpunkti, jättis järgmine jooks need lehed vahele
    (`_skip_if_checked_today`) ja tuvastatud muutused kadusid jäädavalt.
    """
    history["items"] = merge_items(new_items, history.get("items", []))
    try:
        save_history(json_path, history)
    except Exception:
        pass
    try:
        save_baseline(baseline_path, baseline)
    except Exception:
        pass


def prune_cdx_cache(cache: dict, watched: set) -> int:
    """Eemalda CDX-vahemälust URL-id, mida enam ei jälgita. Tagastab eemaldatute arvu."""
    stale = [u for u in list(cache) if u not in watched]
    for u in stale:
        cache.pop(u, None)
    return len(stale)


def main() -> int:
    ap = argparse.ArgumentParser(description="Tuvasta isikkooseisu muutused Waybacki hetktõmmistelt.")
    ap.add_argument("--snapshots-csv", default="exports/snapshots.csv")
    ap.add_argument("--baseline", default="state/roster-baseline.tsv")
    ap.add_argument("--cdx-cache", default="state/roster-cdx-cache.tsv",
                    help="CDX tulemuste vahemälu (ainult URL-id + ajatemplid)")
    ap.add_argument("--changelog", default="ISIKKOOSEIS-MUUDATUSED.md")
    ap.add_argument("--json", default="exports/roster-muudatused.json")
    ap.add_argument("--rss", default="exports/roster-muudatused.xml")
    ap.add_argument("--json-feed", default="exports/feed.json",
                    help="JSON Feed 1.1 väljund (RSS-i kõrval)")
    ap.add_argument("--csv", default="exports/roster-muudatused.csv",
                    help="muudatuste register CSV-na")
    ap.add_argument("--timeline", default="state/roster-timeline.tsv",
                    help="koosseisu ajajoone olek (URL, ajatempel, isikute arv)")
    ap.add_argument("--timeline-json", default="exports/koosseis-ajajoon.json",
                    help="ajajoone avalik JSON")
    ap.add_argument("--structure", default="state/roster-structure.tsv",
                    help="lehe struktuursete loendurite olek (URL, ajatempel, read/epost/telefon/link/pilt)")
    ap.add_argument("--valdkond-feeds", action="store_true", default=True,
                    help="genereeri ka valdkondlikud RSS-voogud (exports/roster-<valdkond>.xml)")
    ap.add_argument("--category", default=DEFAULT_CATEGORY)
    ap.add_argument("--workers", type=int, default=1,
                    help="paralleelsete allalaadimiste arv (1 = järjestikune; vaikimisi 1). "
                         "NB! paralleelsus on Waybacki soft-bani peamine põhjus.")
    ap.add_argument("--delay", type=float, default=4.0,
                    help="minimaalne paus sekundites kahe Waybacki päringu vahel "
                         "(globaalne piiraja; vaikimisi 4 s ≈ 15 päringut/min)")
    ap.add_argument("--timeout", type=int, default=20,
                    help="ühe võrgupäringu timeout sekundites (vaikimisi 20)")
    ap.add_argument("--max-runtime", type=int, default=1500,
                    help="pehme koguajapiirang sekundites; selle saabudes lõpetab "
                         "skript graatsiliselt ja salvestab osalised tulemused "
                         "(vaikimisi 1500; 0 = piiranguta)")
    ap.add_argument("--checkpoint-interval", type=int, default=25,
                    help="mitme töödeldud lehe järel salvestada baas/ajalugu kettale "
                         "(vaikimisi 25)")
    ap.add_argument("--limit", type=int, default=0, help="max lehtede arv (0 = kõik)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-default-ignore", action="store_true",
                    help="ära ignoreeri vaikimisi domeene (nt eesti.ee)")
    ap.add_argument("--include-media", action="store_true",
                    help="kaasa ka meediaväljaanded (vaikimisi jäetakse need isikkooseisu tuvastusest välja)")
    ap.add_argument("--local-current", default=None, help="kohalik praeguse päeva HTML-kaust (test)")
    ap.add_argument("--local-previous", default=None, help="kohalik eelmise päeva HTML-kaust (test)")
    args = ap.parse_args()

    repo = os.environ.get("GITHUB_REPOSITORY", "accessone67/eesti-veebiarhiveerija")
    ref = os.environ.get("GITHUB_REF_NAME", "main")
    if os.environ.get("GITHUB_REPOSITORY"):
        feed_base = "https://raw.githubusercontent.com/%s/%s" % (repo, ref)
    else:
        feed_base = ""
    feed_url = (feed_base + "/exports/roster-muudatused.xml") if feed_base else args.rss
    repo_url = "https://github.com/%s" % repo

    baseline = load_baseline(args.baseline)
    history = load_history(args.json)
    # Koosseisu ajajoon (aegread) – loe olemasolev olek; kui see on tühi
    # (esimene käivitus), külva baasist, et aegrida algaks kohe andmetega.
    global _TIMELINE
    _TIMELINE = load_timeline(args.timeline)
    global _STRUCTURE
    _STRUCTURE = load_structure(args.structure)
    status_lookup = read_status_lookup(args.snapshots_csv)
    if not _TIMELINE:
        seeded = seed_timeline_from_baseline(baseline, status_lookup)
        if seeded:
            print("Ajajoon: külvatud baasist %d asutuse viimase seisuga." % seeded)
    existing_ids = {it.get("id") for it in history.get("items", []) if it.get("id")}
    new_items: list[dict] = []

    # CDX vahemälu (ainult URL-id + ajatemplid) laetakse jooksu alguses.
    global _CDX_CACHE
    _CDX_CACHE = load_cdx_cache(args.cdx_cache)

    # 1) Sisend: tootmisrežiim (CSV + Wayback) või kohalik testimisrežiim.
    if args.local_current:
        current, previous = read_local_entries(
            args.local_current, args.local_previous, args.snapshots_csv)
    else:
        current = read_snapshot_entries(
            args.snapshots_csv, args.category,
            skip_ignored=not args.no_default_ignore,
            skip_media=not args.include_media)
        current, _dups = dedupe_entries(current)
        if _dups:
            print("Hoiatus: %d kirjel oli sama final_url (nt kaks sissekannet, mis "
                  "suunavad samale lehele) – jätsin hilisemad vahele." % _dups)
        previous = {}

    total_watched = len(current)

    # Julgeolekurühmade katvuse kontroll (vt check_security_coverage): kui
    # pealkirjade ümbernimetamise tõttu kukub tabavus järsult, lülitub kõigile
    # lehtedele kõrgem privaatsuslävi.
    global _SECURITY_URL_COUNT
    _SECURITY_URL_COUNT = sum(1 for e in current
                              if is_security_group(e.get("alarühm") or ""))
    check_security_coverage(_SECURITY_URL_COUNT, baseline_security_count(args.baseline))

    if args.limit > 0:
        current = current[:args.limit]
        total_watched = len(current)

    # 1b) Jätkamine eelmisest jooksust (resume): lehed, mille praegune
    #     hetktõmmis (wayback_ts) on juba baasis, on selles ööpäevatsüklis juba
    #     kontrollitud – neid ei laadi uuesti alla. See muudab tuvastuse
    #     idempotentseks ja laseb kolme ööpäevase jooksu peale kogu nimekirja
    #     lõpuni läbi töötada ka siis, kui üks jooks ajapiirangusse jääb.
    #
    #     Lisaks jäetakse vahele lehed, millel on juba TÄNA (UTC kalendripäev)
    #     üks edukas kontroll tehtud (baseline'i `viimane_kontroll_iso`) – sama
    #     kalendripäeva ankur nagu archive.sh arhiveerimistsüklis. Iga leht saab
    #     ööpäevas ühe eduka kontrolli ja juba tehtud lehti uuesti alla ei laeta.
    already_done = 0
    if not args.local_current:
        todo = []
        today_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        for entry in current:
            if _skip_if_checked_today(baseline.get(entry["final_url"]),
                                      entry.get("wayback_ts") or "", today_utc):
                already_done += 1
                continue
            todo.append(entry)
        current = todo

    if not current:
        if already_done:
            print("Kõik lehed on selles tsüklis juba kontrollitud (%d) – uut tööd pole." % already_done)
        else:
            print("Pole ühtegi võrreldavat lehte – lõpetan.")
        return 0

    # 2) Laadi alla ja sõrmejäljesta lehed ning töötle tulemusi INKREMENTAALSELT.
    #    Võrgupäringuid piirab globaalne RateLimiter, nii et --workers kiirendab,
    #    aga Wayback Machine'i ei uputata. Tulemusi salvestatakse kettale jooksvalt
    #    (checkpoint) ning SIGTERM/SIGINT või --max-runtime korral lõpetatakse
    #    graatsiliselt, et senine töö ei läheks timeouti tõttu kaotsi.
    limiter = RateLimiter(args.delay) if not args.local_current else None

    # Ajaeelarve + signaalid: graatsiline seiskamine osaliste tulemuste säilitamisega.
    stop_event = threading.Event()
    deadline = time.monotonic() + args.max_runtime if args.max_runtime > 0 else None

    def should_stop() -> bool:
        return stop_event.is_set() or (deadline is not None and time.monotonic() >= deadline)

    def _signal_handler(signum: int, frame) -> None:
        if not stop_event.is_set():
            sys.stderr.write("  ! Katkestatud signaaliga (%d) – salvestan osalised tulemused.\n" % signum)
        stop_event.set()

    if threading.current_thread() is threading.main_thread():
        for sig in (signal.SIGTERM, signal.SIGINT):
            try:
                signal.signal(sig, _signal_handler)
            except (ValueError, OSError):
                pass

    def checkpoint() -> None:
        """Salvesta senine baas/ajalugu kettale (aatomiliselt)."""
        if args.dry_run:
            return
        write_checkpoint(args.baseline, args.json, baseline, history, new_items)

    def apply_result(entry: dict, cur: dict | None, prev: dict | None, prev_ts: str | None) -> tuple[bool, bool]:
        """Võrdleb ühe lehe tulemust, uuendab baasi/ajalugu. Tagastab (muutus, vahele jäetud)."""
        key = entry["final_url"]
        if cur is None:
            return False, True

        # k-anonüümsus + julgeoleku-/jõustruktuuride väikeüksuste kaitse:
        # tundlike rühmade puhul kehtib kõrgem lävi, nii et nende väikeüksuseid
        # (nt 3–10-liikmelisi politseijaoskondi, komandosid, talitusi) üldse ei
        # võrrelda ega avaldata. Sama läve järgi maskeeritakse baasfaili arv.
        min_roster = (SECURITY_MIN_ROSTER
                      if (_FORCE_STRICT or is_security_group(entry.get("alarühm") or ""))
                      else K_ANONYMITY)

        # Lehe struktuursed loendurid (ainult arvud) – salvesta iga laetud
        # lehe kohta, et snapshots.csv saaks näidata read/epost/telefon/link/pilt.
        _st = cur.get("struktuur") or {}
        if _st:
            _STRUCTURE[key] = {
                "wayback_ts": str(entry.get("wayback_ts") or ""),
                "read": int(_st.get("read") or 0),
                "epost": int(_st.get("epost") or 0),
                "telefon": int(_st.get("telefon") or 0),
                "link": int(_st.get("link") or 0),
                "pilt": int(_st.get("pilt") or 0),
            }

        if prev is None:
            # Võrdlusbaasi pole – loo baas, muutust ei emiteeri.
            baseline[key] = baseline_row(key, entry["wayback_ts"], cur, min_roster)
            return False, False

        prev_ts = prev_ts or prev.get("wayback_ts") or ""
        same = (prev.get("koosseisu_sha") == cur["koosseisu_sha"]
                and prev.get("ametite_sha") == cur["ametite_sha"])

        if same:
            baseline[key] = baseline_row(key, entry["wayback_ts"], cur, min_roster)
            return False, False

        # Tühi/katkine praegune snapshot: ära kirjuta head baasi üle ega
        # emiteeri „kõik lahkusid" valemuutust. Kui ka eelmine oli tühi,
        # uuendame vaid ajatemplit (et baas ei vananeks asjata).
        if cur["meetod"] == "puudub" or int(cur["isikute_arv"] or 0) == 0:
            if not (int(prev.get("isikute_arv") or 0)):
                baseline[key] = baseline_row(key, entry["wayback_ts"], cur, min_roster)
            return False, False

        # Koosseisu ajajoon: salvesta arv ainult siis, kui see ületab
        # k-anonüümsuse läve (tundlike rühmade puhul kõrgema). Nii ei satu
        # väikeüksuste arve ka aegridasse.
        tl_count = int(cur.get("isikute_arv") or 0)
        if tl_count >= min_roster:
            timeline_add(key, str(entry.get("wayback_ts") or ""), tl_count)
        muutus = classify(prev, cur, min_roster=min_roster)
        if muutus is None:
            # Nt alla k-anonüümsuse läve jääv leht või tundlik väikeüksus –
            # uuenda baas, aga ära emiteeri. Varasem „kahtlane tuvastus" hoiatus
            # kustub: leht võrdles nüüd korralikult (varem jäid hoiatused päriselt
            # kinni – nt 13 hoiatus 09./17.12 seisuga oli veel jaanuaris üleval).
            baseline[key] = baseline_row(key, entry["wayback_ts"], cur, min_roster)
            history.get("hoiatused", {}).pop(key, None)
            return False, False

        # Suunaarvud (lisandus/lahkus/ametikohamuutus) – ainult agregaatarvud,
        # mitte nimed ega ametikohad. Arvutatakse mälus kahe nimekirja vahena.
        lisandus = lahkus = amk = None
        prev_eff = prev   # „enne" seis, mida kasutatakse kande arvväljades
        if muutus != "KAHTLANE":
            if "names" in prev:
                lisandus, lahkus, amk = diff_counts(prev, cur)
            elif not args.local_current and prev_ts:
                # prev tuli baseline'ist (räsid + ajatempel, nimekirja pole):
                # lae eelmine hetktõmmis uuesti, et suunaarvud arvutada.
                praw = download_snapshot(
                    wayback_snapshot_url(prev_ts, prev.get("original") or key),
                    args.timeout, args.delay, limiter)
                if praw is not None:
                    prev_full = fingerprint(
                        praw, "%s_%s" % (entry["nimetus"], prev_ts), "wayback-prev")
                    # Kui värskelt alla laaditud eelmine seis on identne
                    # praegusega, on suund ebausaldusväärne: baseline'i räsi
                    # (esialgne allalaadimine) ütleb, et muutus on reaalne, aga
                    # Wayback teenib samalt ajatemplilt nüüd teistsugust
                    # (nt parandatud) sisu. Ära arvuta sellisel juhul eksitavaid
                    # „lisandus 0, lahkus 0" arve – jäta suund teadmata (None)
                    # ja näita ainult usaldusväärset arvumuutust (enne → pärast).
                    if not (prev_full.get("koosseisu_sha") == cur["koosseisu_sha"]
                            and prev_full.get("ametite_sha") == cur["ametite_sha"]):
                        # Värske eelmine seis on kooskõlas – kasuta seda nii
                        # suunaarvude kui „enne"-väljade alusena.
                        prev_eff = prev_full
                        lisandus, lahkus, amk = diff_counts(prev_full, cur)

        status = "kahtlane" if muutus == "KAHTLANE" else "muutus"
        record = {
            "id": change_id(key, entry["wayback_ts"], muutus),
            "avastatud_utc": utc_now(),
            "staatus": status,
            "muutus": muutus,
            "asutus": entry["nimetus"],
            "nimetus": entry["nimetus"],
            "url": entry["url"],
            "final_url": key,
            "isikuid_enne": publishable_roster_count(prev_eff.get("isikute_arv"), min_roster),
            "isikuid_parast": publishable_roster_count(cur["isikute_arv"], min_roster),
            "lisandus": lisandus,
            "lahkus": lahkus,
            "ametikoht_muutus": amk,
            "meetod": cur["meetod"],
            "snapshot_enne_ts": prev_ts,
            "snapshot_enne_iso": ts_to_iso(prev_ts) if prev_ts else "",
            "snapshot_enne_url": wayback_snapshot_url(prev_ts, prev.get("original") or key) if prev_ts else "",
            "snapshot_parast_ts": entry["wayback_ts"],
            "snapshot_parast_iso": ts_to_iso(entry["wayback_ts"]),
            "snapshot_parast_url": wayback_snapshot_url(entry["wayback_ts"], key),
            "koosseisu_sha_enne": prev_eff.get("koosseisu_sha", ""),
            "koosseisu_sha_parast": cur["koosseisu_sha"],
            "ametite_sha_enne": prev_eff.get("ametite_sha", ""),
            "ametite_sha_parast": cur["ametite_sha"],
        }
        # Lehe struktuurne vahe (AINULT arvud: read, e-postid, telefonid, lingid,
        # pildid). Ei sisalda teksti, nimesid ega aadresse – autoriõiguslikult ja
        # privaatselt ohutu viis näidata, „mis lehel muutus”.
        sd = structure_diff(prev_eff, cur)
        if sd:
            record["muudatused"] = sd

        if muutus == "KAHTLANE":
            # Parseritõrge kahtlus – baasi EI uuendata, et järgmine jooks võrdleks
            # taas viimase hea seisu vastu. Hoiatus EI lähe kumulatiivsesse ajalukku
            # (see kasvaks igal jooksul lõputult, sest igal jooksul on uus snapshoti
            # ajatempel); alles jääb vaid viimane seis URL-i kohta.
            history.setdefault("hoiatused", {})[key] = record
            return False, True

        # Päris muutus: uuenda baas ja lisa kumulatiivsesse ajalukku.
        baseline[key] = baseline_row(key, entry["wayback_ts"], cur, min_roster)
        history.get("hoiatused", {}).pop(key, None)
        if record["id"] not in existing_ids:
            new_items.append(record)
            existing_ids.add(record["id"])
            return True, False
        return False, False

    processed = 0
    changed = 0
    skipped = 0
    checkpoint_every = max(1, args.checkpoint_interval)
    checkpoint_interval_sec = 300.0  # ka aja järgi: iga 5 min, kui ridu vähe
    last_checkpoint = time.monotonic()

    if args.workers > 1 and not args.local_current:
        # Libiseva aknaga paralleeltöö: korraga lendu <= workers päringut, nii et
        # seiskamissignaal peatab uute tööde esitamise kohe.
        ex = ThreadPoolExecutor(max_workers=args.workers)
        try:
            pending: dict = {}
            idx_iter = iter(range(len(current)))
            for _ in range(min(args.workers, len(current))):
                i = next(idx_iter)
                pending[ex.submit(analyze_entry, current[i], baseline, previous, args, limiter)] = i

            while pending:
                if should_stop():
                    break
                done, _ = futures_wait(pending, timeout=1.0, return_when=FIRST_COMPLETED)
                for fut in done:
                    i = pending.pop(fut)
                    entry = current[i]
                    try:
                        cur, prev, prev_ts = fut.result()
                    except Exception as exc:  # turvavõrk lõime tasemel
                        sys.stderr.write("  ! töö lõpetas erindiga %s: %s\n" % (entry["final_url"], exc))
                        cur, prev, prev_ts = None, None, ""
                    if cur is not None:
                        print("  ✓ %s" % (entry.get("nimetus") or entry["final_url"]))
                    c, s = apply_result(entry, cur, prev, prev_ts)
                    if c:
                        changed += 1
                    if s:
                        skipped += 1
                    processed += 1
                    nxt = next(idx_iter, None)
                    if nxt is not None and not should_stop():
                        pending[ex.submit(analyze_entry, current[nxt], baseline, previous, args, limiter)] = nxt
                if processed and (processed % checkpoint_every == 0
                                  or time.monotonic() - last_checkpoint >= checkpoint_interval_sec):
                    checkpoint()
                    last_checkpoint = time.monotonic()
        finally:
            # Ära jää ootama järelejäänud töid: tühista järjekord. Lendu jäänud
            # lõimud lõpetavad taustal (nad ei puuduta baasi/ajalugu).
            ex.shutdown(wait=False, cancel_futures=True)
    else:
        for entry in current:
            if should_stop():
                break
            cur, prev, prev_ts = analyze_entry(entry, baseline, previous, args, limiter)
            if cur is not None:
                print("  ✓ %s" % (entry.get("nimetus") or entry["final_url"]))
            c, s = apply_result(entry, cur, prev, prev_ts)
            if c:
                changed += 1
            if s:
                skipped += 1
            processed += 1
            if processed % checkpoint_every == 0 or time.monotonic() - last_checkpoint >= checkpoint_interval_sec:
                checkpoint()
                last_checkpoint = time.monotonic()

    if should_stop() and processed < len(current):
        print("Ajapiirang/signaal – lõpetasin graatsiliselt (töödeldud %d/%d)." % (processed, len(current)))

    # 3a) Baseline'i prügikoristus: eemalda read, mille URL-i enam nimekirjades
    #     (master.txt/community.txt) ei ole. Ainult tootmisrežiimis – kohalikus
    #     testimisrežiimis võib baas sisaldada näidis-URL-e (example.invalid).
    if not args.local_current and os.path.exists(args.snapshots_csv):
        watched = read_all_watched_urls(args.snapshots_csv)
        # Kaitse: kui snapshots.csv on tühi/vigane, EI tohi kogu baasi kustutada.
        if watched:
            stale = [u for u in baseline if u not in watched]
            for u in stale:
                del baseline[u]
            if stale:
                print("Baseline'i prügikoristus: eemaldatud %d vananenud rida." % len(stale))
            st_stale = [u for u in _STRUCTURE if u not in watched]
            for u in st_stale:
                del _STRUCTURE[u]
            # Sama koristus CDX-vahemälule (kasvaks muidu aastaga tuhandete
            # ridadeni) ja hoiatuskirjetele.
            c_removed = prune_cdx_cache(_CDX_CACHE, watched)
            if c_removed:
                print("CDX-vahemälu prügikoristus: eemaldatud %d vananenud rida." % c_removed)
            h_stale = [u for u in history.get("hoiatused", {}) if u not in watched]
            for u in h_stale:
                history["hoiatused"].pop(u, None)
            if h_stale:
                print("Hoiatuskirjete prügikoristus: eemaldatud %d vananenud rida." % len(h_stale))

    # Kaitseplokk: kui ühel jooksul „muutub" enamik lehti (> 50% ja vähemalt 25
    # lehte), on peaaegu kindlasti tegu skeemi/parseri muutusega, mitte päris
    # sündmusega. Siis EI avaldata midagi (baas on juba uuendatud → järgmine jooks
    # on vaikselt korras) – muidu läheks aastasse üks massiline valehäire.
    if processed >= 25 and changed > processed * 0.5:
        print("::warning::%d/%d lehel „muutus\" ühes jooksus – kahtlustan skeemi/"
              "parseri muutust, EI avalda neid kirjeid (baas uuendatud)."
              % (changed, processed), file=sys.stderr)
        new_items = []
        changed = 0

    # 3b) Kumulatiivne ajalugu: uued (uusimad ees) + vanad alles, id järgi
    # deduplikeeritult (sama loogika kui kontrollpunktis, vt merge_items).
    history["items"] = merge_items(new_items, history.get("items", []))
    history["title"] = "Eesti avaliku veebi arhiiv – isikkooseisu muudatused"
    history["description"] = ("Isikkooseisu muutuste logi. Ainult viited Wayback Machine'i "
                              "arhiveeritud koopiatele ja originaallehtedele – nimesid ei salvestata.")
    history["generated_at_utc"] = utc_now()

    # 4) Kirjuta väljundid.
    if args.dry_run:
        print("DRY-RUN: kirjutamine vahele jäetud.")
    else:
        save_baseline(args.baseline, baseline)
        save_history(args.json, history)
        save_cdx_cache(args.cdx_cache, _CDX_CACHE)
        _atomic_write_text(
            args.rss,
            render_rss(history, feed_url, repo_url, status_lookup=status_lookup))
        _atomic_write_text(
            args.json_feed,
            render_json_feed(history, feed_url, repo_url, status_lookup=status_lookup))
        _atomic_write_text(
            args.csv,
            render_csv(history, status_lookup=status_lookup))
        # Koosseisu ajajoon: olek (TSV) + avalik JSON.
        save_timeline(args.timeline)
        save_structure(args.structure)
        _atomic_write_text(
            args.timeline_json,
            render_timeline_json(_TIMELINE, history["generated_at_utc"]))
        # Valdkondlikud RSS-voogud (nt ainult ministeeriumid või omavalitsused).
        valdkond_feeds = render_valdkond_feeds(history, feed_url, repo_url,
                                               status_lookup=status_lookup)
        valdkond_feed_list = []
        for fname, feed in sorted(valdkond_feeds.items()):
            gname = feed["nimi"]
            gurl = feed["url"]
            _atomic_write_text(
                os.path.join(os.path.dirname(args.rss) or ".", fname),
                render_rss(
                    {"items": feed["kirjed"], "hoiatused": {},
                     "generated_at_utc": history["generated_at_utc"]},
                    gurl, repo_url, status_lookup=status_lookup,
                    channel_title="Eesti avaliku veebi arhiiv – isikkooseisu muudatused – %s" % gname,
                    channel_desc=("Isikkooseisu muutuste voog valdkonnale „%s”. "
                                  "Kirjed sisaldavad linke Wayback Machine'i koopiatele." % gname)))
            valdkond_feed_list.append({"nimi": gname, "url": gurl,
                                       "arv": len(feed["kirjed"])})
        # Logi juurde kuuluvad valdkondlikud voogud.
        _atomic_write_text(
            args.changelog,
            render_md(history, feed_url, tracked=total_watched, repo_url=repo_url,
                      valdkond_feeds=valdkond_feed_list))

    print("Töödeldud lehti: %d | juba kontrollitud: %d | muutusi: %d | kahtlaseid/vahele jäetud: %d" % (
        processed, already_done, changed, skipped))
    print("Veatüübid: %s" % _failure_summary())
    _emit_health_warnings(processed, already_done, skipped)

    # GitHub Actions'i step-summary nähtavuseks.
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        try:
            with open(summary, "a", encoding="utf-8") as fh:
                fh.write("## Isikkooseisu muutuste tuvastamine\n\n")
                fh.write("- Töödeldud lehti: %d\n" % processed)
                fh.write("- Juba kontrollitud (eelmistest jooksudest): %d\n" % already_done)
                fh.write("- Muutusi: %d\n" % changed)
                fh.write("- Kahtlaseid/vahele jäetud: %d\n" % skipped)
                fh.write("- Veatüübid: %s\n" % _failure_summary())
                muutused = [i for i in new_items if i.get("staatus") == "muutus"]
                if muutused:
                    fh.write("\n### Tuvastatud muutused\n\n")
                    for it in muutused:
                        fh.write("- **%s** – %s (%s → %s isikut) — [Wayback](%s) · [Originaal](%s)\n" % (
                            it["asutus"],
                            "koosseis muutus" if it["muutus"] == "koosseis" else "ametikohad muutusid",
                            it.get("isikuid_enne"), it.get("isikuid_parast"),
                            it["snapshot_parast_url"], it["final_url"]))
                fh.write("\n")
        except Exception:
            pass

    return 0


if __name__ == "__main__":
    # Turvavõrk: ootamatu erind ei tohi tervet jooksu vaikselt "roheliseks"
    # jätta. Trüki jälg + GitHub Actionsi annotatsioon, seejärel välju
    # nullist erineva koodiga – töövoos on tuvastusel continue-on-error, nii
    # commititakse juba (aatomiliselt) kirjutatud osalised tulemused ikkagi.
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        sys.stderr.write(
            "::error::detect_isikkooseis.py kukkus ootamatu veaga kokku – "
            "osalised tulemused commititakse, kui neid juba tekkis.\n")
        raise SystemExit(1)
