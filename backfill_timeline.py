#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
backfill_timeline.py — koosseisu ajajoone ajalooline täitmine.

Ajajoon (`state/roster-timeline.tsv`) saab iga jooksu kohta ühe punkti, seega
päris trend tekib alles kuude pärast. See skript kiirendab protsessi: valib
väikese hulga asutusi (kõige vähem punkte), otsib Waybacki CDX-ist nende
varasemad hetktõmmised ja lisab isikute arvud ajajoonele juurde.

Privaatsus: arv lisatakse ajajoonele ainult siis, kui see ületab k-anonüümsuse
läve (tundlike rühmade puhul kõrgeima) – täpselt sama reegel nagu
`detect_isikkooseis.py`-s. Nimesid ega ametikohti ei salvestata.

Kasutus:
    python3 backfill_timeline.py [--limit 25] [--days 180] [--max-points 6]
                                 [--delay 3.0] [--max-runtime 900]

Käivitub nädalase töövooga `backfill-timeline.yml`.
"""
from __future__ import annotations

import argparse
import json
import os
import time
import urllib.parse
from datetime import datetime, timedelta, timezone

import detect_isikkooseis as detect


def cdx_range(final_url: str, from_ts: str, to_ts: str, timeout: int, delay: float,
              limiter=None, limit: int = 200,
              fetch=None) -> list[tuple[str, str]]:
    """CDX-päring ajavahemikus (üks kirje päeva kohta)."""
    fetch = fetch or detect.http_get
    q = urllib.parse.quote(detect.strip_fragment(final_url), safe="")
    url = ("https://web.archive.org/cdx/search/cdx?url=%s&output=json"
           "&fl=timestamp,original&filter=statuscode:200"
           "&from=%s&to=%s&collapse=timestamp:8&limit=%d" % (q, from_ts, to_ts, limit))
    data = fetch(url, timeout, retries=3, delay=delay, limiter=limiter)
    if data is None:
        return []
    try:
        rows = json.loads(data.decode("utf-8", errors="ignore"))
    except Exception:
        return []
    if not isinstance(rows, list) or len(rows) < 2:
        return []
    out: list[tuple[str, str]] = []
    for row in rows[1:]:
        if not isinstance(row, list) or len(row) < 2:
            continue
        ts, original = str(row[0]), str(row[1])
        if ts.isdigit() and original.startswith("http"):
            out.append((ts, original))
    out.sort()
    return out


def pick_spread(points: list[tuple[str, str]], max_points: int) -> list[tuple[str, str]]:
    """Valib ajaliselt ühtlaselt jaotatud max_points punkti (kõige uuem alati sees)."""
    if max_points <= 0 or not points:
        return []
    if len(points) <= max_points:
        return list(points)
    if max_points == 1:
        return [points[-1]]
    step = (len(points) - 1) / float(max_points - 1)
    picked = {int(round(i * step)) for i in range(max_points)}
    return [points[i] for i in sorted(picked)]


def select_candidates(snapshots: list[dict], timeline: dict, limit: int = 25,
                      max_points: int = 6) -> list[dict]:
    """Asutused, kelle ajajoon on kõige hõredam (võrdne koht → nimi tähestikus)."""
    scored = []
    for row in snapshots:
        url = row["final_url"]
        have = len(timeline.get(url) or [])
        if have >= max_points:
            continue
        scored.append({"url": url, "nimi": row["nimetus"], "alarühm": row.get("alarühm", ""),
                       "punkte": have})
    scored.sort(key=lambda r: (r["punkte"], r["nimi"].lower() or r["url"]))
    return scored[:limit]


def min_roster_for(alarühm: str) -> int:
    return (detect.SECURITY_MIN_ROSTER if detect.is_security_group(alarühm)
            else detect.K_ANONYMITY)


def backfill_one(cand: dict, from_ts: str, to_ts: str, max_points: int, timeout: int,
                 delay: float, limiter, fetch_cdx=None, fetch_html=None,
                 fingerprint_fn=None) -> int:
    """Täidab ühe asutuse ajajoone. Tagastab lisatud punktide arvu."""
    fingerprint_fn = fingerprint_fn or detect.fingerprint
    fetch_html = fetch_html or (
        lambda ts, original: detect.download_snapshot(
            detect.wayback_snapshot_url(ts, original), timeout, delay, limiter))
    points = cdx_range(cand["url"], from_ts, to_ts, timeout, delay, limiter,
                       fetch=fetch_cdx)
    if not points:
        return 0
    threshold = min_roster_for(cand.get("alarühm", ""))
    added = 0
    for ts, original in pick_spread(points, max_points):
        raw = fetch_html(ts, original)
        if raw is None:
            continue
        fp = fingerprint_fn(raw, "%s_%s" % (cand["nimi"], ts), "backfill")
        count = int(fp.get("isikute_arv") or 0)
        if fp.get("meetod") == "puudub" or count < threshold:
            continue
        before = len(detect._TIMELINE.get(cand["url"]) or [])
        detect.timeline_add(cand["url"], ts, count)
        if len(detect._TIMELINE.get(cand["url"]) or []) != before:
            added += 1
    return added


def main() -> int:
    ap = argparse.ArgumentParser(description="Täida koosseisu ajajoont ajalooliste hetktõmmistega.")
    ap.add_argument("--snapshots", default="exports/snapshots.csv")
    ap.add_argument("--timeline", default="state/roster-timeline.tsv")
    ap.add_argument("--timeline-json", default="exports/koosseis-ajajoon.json")
    ap.add_argument("--limit", type=int, default=25)
    ap.add_argument("--days", type=int, default=180)
    ap.add_argument("--max-points", type=int, default=6)
    ap.add_argument("--delay", type=float, default=3.0)
    ap.add_argument("--timeout", type=int, default=20)
    ap.add_argument("--max-runtime", type=int, default=900)
    args = ap.parse_args()

    snapshots = detect.read_status_lookup(args.snapshots)
    rows = [{"nimetus": (v.get("alarühm") or "").split(" - ")[-1], "final_url": url,
             "alarühm": v.get("alarühm") or ""} for url, v in snapshots.items()]
    if not rows:
        print("snapshots.csv puudub – tagantjärele täitmist ei tehta.")
        return 0

    detect._TIMELINE.clear()
    detect._TIMELINE.update(detect.load_timeline(args.timeline))
    before = sum(len(v) for v in detect._TIMELINE.values())

    now = datetime.now(timezone.utc)
    to_ts = (now - timedelta(days=1)).strftime("%Y%m%d235959")
    from_ts = (now - timedelta(days=args.days)).strftime("%Y%m%d000000")

    cands = select_candidates(rows, detect._TIMELINE, args.limit, args.max_points)
    limiter = detect.RateLimiter(args.delay)
    started = time.time()
    added = 0
    used = 0
    for cand in cands:
        if time.time() - started > args.max_runtime:
            print("Ajapiirang täis – jätkan järgmisel korral.")
            break
        used += 1
        added += backfill_one(cand, from_ts, to_ts, args.max_points, args.timeout,
                              args.delay, limiter)
        print("  %s: +%d punkti (kokku %d)" % (
            cand["nimi"] or cand["url"], added,
            len(detect._TIMELINE.get(cand["url"]) or [])))

    detect.save_timeline(args.timeline)
    if args.timeline_json:
        try:
            os.makedirs(os.path.dirname(args.timeline_json) or ".", exist_ok=True)
            with open(args.timeline_json, "w", encoding="utf-8") as fh:
                fh.write(detect.render_timeline_json(
                    detect._TIMELINE, datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")))
        except OSError:
            pass
    after = sum(len(v) for v in detect._TIMELINE.values())
    print("Tagantjärele täitmine: %d asutust, +%d punkti (%d -> %d)" % (
        used, added, before, after))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
