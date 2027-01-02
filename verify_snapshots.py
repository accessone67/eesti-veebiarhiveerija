#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
verify_snapshots.py — kontrollib, kas archive.sh tehtud Waybacki snapshotid on
endiselt Internet Archive'is olemas (ei ole sealt kustutatud/eemaldatud).

Tööpõhimõte
-----------
1. Loeb `state/archive-last.tsv` (URL, wayback_ts, final_url) – iga lehe viimane
   edukas hetktõmmis, mille arhiveerimisskript on teinud.
2. Kontrollib iga koopia olemasolu Wayback Machine'i CDX API-st, otsides
   hetktõmmist VÄIKESES ajaaknas ümber salvestatud `wayback_ts`. Aken on
   teadlikult laiem kui täpne sekund, sest:
   - muutumatud lehed salvestatakse `warc/revisit` kirjetena, mille CDX-i
     ajatempel võib SPN-i tagastatud ajatemplist veidi erineda;
   - CDX-i indekseerimine võib jääda mõne minuti/h tunniga maha.
   Kui aknas ei leidu ÜHTEGI hetktõmmist, on koopia Waybackist eemaldatud.
3. Tulemus kirjutatakse `state/snapshot-verify.tsv`-sse
   (`url<TAB>wayback_ts<TAB>checked_iso<TAB>status<TAB>detail`), kus status on:
   - `OK`        – hetktõmmis on endiselt olemas;
   - `DELETED`   – hetktõmmist indeksis ei leidu (kustutatud/eemaldatud);
   - `ERROR`     – kontroll ebaõnnestus (võrgu-/ajutine tõrge), mitte kustutamine.

Ohutus
------
- Skript EI muuda arhiivi ega originaallehti – ta ainult pärib Waybacki CDX API-t.
- Väga värskeid hetktõmmiseid (alla MIN_AGE_HOURS) EI kontrollita, et CDX-i
  indekseerimise viivis ei tekitaks valepositiivseid "kustutatud" märkeid.
- Juba `OK`-ks kontrollitud hetktõmmiseid kontrollitakse uuesti REFRESH_HOURS
  möödudes (vaikimisi kord ööpäevas), et kustutamine hiljem siiski tuvastataks.
- Võrgu-/HTTP-tõrked märgitakse `ERROR`-iks – neid ei loeta kustutamiseks.

Kasutus
-------
    python3 verify_snapshots.py                 # vaikeväärtustega
    python3 verify_snapshots.py --delay 1.0     # rahulikum päringutempo
    python3 verify_snapshots.py --refresh 48    # OK-kontroll kord 48 h järel
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
import time
import urllib.parse

# IPv4 eelistus + curl fallback + robustne http_get tuleb otse detect-skriptist
# (sama kooditee, mida kasutab isikkooseisu tuvastus). Import on ohutu –
# module-tasemel ainult konstandid/funktsioonid, mitte võrgupäringud.
import detect_isikkooseis as detect

LAST_FILE = "state/archive-last.tsv"
VERIFY_FILE = "state/snapshot-verify.tsv"
CDX = "https://web.archive.org/cdx/search/cdx"

MIN_AGE_HOURS = 24      # nooremad snapshotid jäetakse vahele (CDX viivise kaitse)
TOL_DAYS = 3            # CDX otsinguaken ümber wayback_ts (± päeva)
REFRESH_HOURS = 24      # OK-kirjet kontrollitakse uuesti pärast N tundi
TIMEOUT = 25            # ühe CDX päringu timeout
DELAY = 0.4             # paus päringute vahel (sekundit)
BUDGET = 30             # ühe URL-i kontrolli ajaeelarve (sekundit)

VERIFY_HEADER = (
    "# url<TAB>wayback_ts<TAB>checked_iso<TAB>status<TAB>detail\n"
    "# status: OK | DELETED | ERROR. Ainult viited ja olekud – lehe sisu ei salvestata.\n"
)


def _utcnow() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


def _parse_ts(ts: str) -> datetime.datetime | None:
    ts = (ts or "").strip()
    if len(ts) != 14 or not ts.isdigit():
        return None
    try:
        return datetime.datetime.strptime(ts, "%Y%m%d%H%M%S").replace(
            tzinfo=datetime.timezone.utc)
    except ValueError:
        return None


def read_last(path: str) -> list[dict]:
    """Loeb state/archive-last.tsv: url, wayback_ts, final_url."""
    out: list[dict] = []
    if not os.path.exists(path):
        return out
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if not line.strip() or line.startswith("#"):
                continue
            cols = line.rstrip("\n").split("\t")
            if len(cols) < 3:
                continue
            url = cols[0].strip()
            wb = cols[2].strip()
            if not url.startswith("http") or not _parse_ts(wb):
                continue
            final = cols[3].strip() if len(cols) > 3 else url
            out.append({"url": url, "wayback_ts": wb, "final_url": final or url})
    return out


def load_cache(path: str) -> dict[str, dict]:
    out: dict[str, dict] = {}
    if not os.path.exists(path):
        return out
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if not line.strip() or line.startswith("#"):
                continue
            cols = line.rstrip("\n").split("\t")
            if len(cols) < 4:
                continue
            url, wb, iso, status = cols[0], cols[1], cols[2], cols[3]
            out[url] = {
                "wayback_ts": wb,
                "checked_iso": iso,
                "status": status,
                "detail": cols[4] if len(cols) > 4 else "",
            }
    return out


def save_cache(path: str, cache: dict[str, dict]) -> None:
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(VERIFY_HEADER)
        for url in sorted(cache):
            e = cache[url]
            fh.write("%s\t%s\t%s\t%s\t%s\n" % (
                url, e["wayback_ts"], e["checked_iso"], e["status"], e.get("detail", "")))
    os.replace(tmp, path)


# Jagatud kiiruspiirang: kõik CDX-päringud käivad ühest limiterist läbi, et
# 429 (rate-limit) korral aeglustuks kogu kontroll, mitte ei pommitataks edasi.
CDX_LIMITER = None


def _limiter(delay: float):
    global CDX_LIMITER
    if CDX_LIMITER is None:
        CDX_LIMITER = detect.RateLimiter(delay)
    return CDX_LIMITER


def cdx_has_snapshot(url: str, from_ts: str, to_ts: str) -> bool | None:
    """Tagastab True/False/None (None = kontroll ebaõnnestus)."""
    q = urllib.parse.urlencode({
        "url": url, "from": from_ts, "to": to_ts,
        "limit": "1", "output": "json",
    })
    cdx_url = "%s?%s" % (CDX, q)
    data = detect.http_get(cdx_url, TIMEOUT, retries=2, delay=1.0,
                           limiter=_limiter(DELAY), budget=BUDGET)
    if data is None:
        return None
    try:
        arr = json.loads(data.decode("utf-8", "replace"))
    except (ValueError, UnicodeDecodeError):
        return None
    if not isinstance(arr, list):
        return None
    # CDX output=json: tühi tulemus = [] ; tulemusega = [päis, rida, ...].
    return len(arr) >= 2


def verify_one(entry: dict, tol_days: int) -> tuple[str, str]:
    """Kontrollib üht koopiat; tagastab (status, detail)."""
    wb_dt = _parse_ts(entry["wayback_ts"])
    if wb_dt is None:
        return "ERROR", "vigane wayback_ts"
    from_ts = (wb_dt - datetime.timedelta(days=tol_days)).strftime("%Y%m%d%H%M%S")
    to_ts = (wb_dt + datetime.timedelta(days=tol_days)).strftime("%Y%m%d%H%M%S")
    exists = cdx_has_snapshot(entry["url"], from_ts, to_ts)
    if exists is None:
        return "ERROR", "CDX päring ebaõnnestus"
    if exists:
        return "OK", ""
    return "DELETED", "snapshotit pole indeksis ajavahemikus %s–%s" % (from_ts, to_ts)


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Kontrolli, kas archive.sh tehtud Waybacki snapshotid on endiselt olemas.")
    ap.add_argument("--last", default=LAST_FILE)
    ap.add_argument("--out", default=VERIFY_FILE)
    ap.add_argument("--min-age", type=int, default=MIN_AGE_HOURS, help="jätab nooremad vahele (h)")
    ap.add_argument("--tol-days", type=int, default=TOL_DAYS, help="CDX ajaaken (päeva)")
    ap.add_argument("--refresh", type=int, default=REFRESH_HOURS, help="OK-kirje korduskontroll (h)")
    ap.add_argument("--delay", type=float, default=DELAY, help="paus päringute vahel (s)")
    ap.add_argument("--limit", type=int, default=0, help="max URL-ide arv (0 = kõik)")
    args = ap.parse_args()
    global CDX_LIMITER
    CDX_LIMITER = detect.RateLimiter(max(0.0, args.delay))

    all_entries = read_last(args.last)
    if not all_entries:
        print("archive-last.tsv on tühi – pole midagi kontrollida.")
        return 0
    entries = all_entries
    if args.limit > 0:
        entries = entries[: args.limit]

    cache = load_cache(args.out)
    now = _utcnow()

    checked = 0
    skipped_fresh = 0
    skipped_cached = 0
    ok = deleted = errors = 0

    for entry in entries:
        wb_dt = _parse_ts(entry["wayback_ts"])
        if wb_dt is None:
            continue
        age_h = (now - wb_dt).total_seconds() / 3600.0

        # CDX viivise kaitse: värsket koopiat ei saa veel usaldusväärselt
        # kontrollida (indeks ei pruugi seda veel sisaldada).
        if age_h < args.min_age:
            skipped_fresh += 1
            continue

        cached = cache.get(entry["url"])
        if (cached and cached["wayback_ts"] == entry["wayback_ts"]
                and cached["status"] == "OK"):
            try:
                checked_dt = datetime.datetime.strptime(
                    cached["checked_iso"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
                if (now - checked_dt).total_seconds() < args.refresh * 3600:
                    skipped_cached += 1
                    continue
            except ValueError:
                pass

        status, detail = verify_one(entry, args.tol_days)
        checked += 1
        cache[entry["url"]] = {
            "wayback_ts": entry["wayback_ts"],
            "checked_iso": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "status": status,
            "detail": detail,
        }
        if status == "OK":
            ok += 1
        elif status == "DELETED":
            deleted += 1
            sys.stderr.write("  ! KUSTUTATUD: %s (%s)\n" % (entry["url"], entry["wayback_ts"]))
        else:
            errors += 1

        # Salvesta vahemälu aeg-ajalt, et `timeout` (SIGTERM) või katkestus ei
        # kaotaks kogu senist kontrolli edenemist – muidu kontrollitakse iga
        # jooksuga ikka samu URL-e ja verify ei jõua kunagi lõpuni.
        if checked % 25 == 0:
            save_cache(args.out, cache)

        time.sleep(args.delay)

    # Prügikoristus: eemalda vahemälust URL-id, mida enam archive-last.tsv-s pole.
    # NB! Kasuta KOGU nimekirja (all_entries), mitte --limit-iga lõigatud loendit –
    # muidu kustutaks --limit iga kord vahemälust kõik ülejäänud URL-id.
    active = {e["url"] for e in all_entries}
    for url in list(cache):
        if url not in active:
            del cache[url]

    save_cache(args.out, cache)

    print("Kontrollitud: %d · OK: %d · kustutatud: %d · tõrkeid: %d" % (
        checked, ok, deleted, errors))
    print("Vahele jäetud: värskeid %d · hiljuti kontrollitud (OK) %d" % (
        skipped_fresh, skipped_cached))
    return 0


if __name__ == "__main__":
    sys.exit(main())
