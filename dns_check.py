#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dns_check.py — kas jälgitavate lehtede domeenid üldse resolvivad?

Miks: „leht ei vasta” ja „domeeni enam ei ole” on kaks eri asja. Kui domeen ei
resolvi (NXDOMAIN), on asutus tõenäoliselt lõplikult kadunud – see on
ajakirjandusele ja arhiivile tugevam signaal kui ajutine tõrge. Tulemus läheb
`exports/dns-status.json`-i ja sealt link rot'i vaatesse.

Ajutisi tõrkeid (EAI_AGAIN, timeout) EI loeta „kadunud domeeniks” – need on
tavaliselt võrguprobleem.

Kasutus:
    python3 dns_check.py [--lists "master.txt community.txt"]
                         [--out exports/dns-status.json] [--workers 8]
"""
from __future__ import annotations

import argparse
import json
import os
import socket
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from urllib.parse import urlparse

import coverage_report

# Ajutised võrguvead (ei tähenda, et domeeni enam pole).
TEMPORARY_CODES = {getattr(socket, "EAI_AGAIN", -3), getattr(socket, "EAI_FAIL", -4)}
PERMANENT_CODES = {getattr(socket, "EAI_NONAME", -2), getattr(socket, "EAI_NODATA", -5)}


def host_of(url: str) -> str:
    try:
        host = (urlparse(url).hostname or "").lower()
    except ValueError:
        return ""
    return host[4:] if host.startswith("www.") else host


def collect_hosts(files: list[str]) -> dict[str, dict]:
    """host -> {nimi, url} (esimene ettejuhtuv leht selle domeeni alt)."""
    out: dict[str, dict] = {}
    for row in coverage_report.parse_lists(files):
        host = host_of(row["url"])
        if host and host not in out:
            name = ""
            out[host] = {"nimi": name, "url": row["url"]}
    return out


def check_host(host: str, timeout: float = 5.0) -> dict:
    """Resolvib domeeni. Tagastab {domeen, ok, viga}.

    NB! `socket.setdefaulttimeout()` EI mõjuta `socket.getaddrinfo()`-t (C-kutse
    ei kasuta Pythoni socketi ajapiirangut) ja ühise globaali muutmine 8 lõime
    vahel oli võidujooks. Seetõttu jooksutame päringu eraldi lõimes ja ootame
    selle tulemust `timeout` sekundit – aeglane resolver ei blokeeri enam
    töölõime määramata ajaks.
    """
    result: dict = {}

    def _resolve() -> None:
        try:
            socket.getaddrinfo(host, 80, proto=socket.IPPROTO_TCP)
            result.update({"domeen": host, "ok": True, "viga": ""})
        except socket.gaierror as e:
            code = e.args[0] if e.args else 0
            if code in TEMPORARY_CODES:
                result.update({"domeen": host, "ok": True, "viga": "ajutine võrguviga"})
            elif code in PERMANENT_CODES:
                result.update({"domeen": host, "ok": False, "viga": "domeen ei resolvi (NXDOMAIN)"})
            else:
                result.update({"domeen": host, "ok": False, "viga": str(e)})
        except OSError as e:
            result.update({"domeen": host, "ok": True, "viga": "ajutine viga: %s" % e})

    t = threading.Thread(target=_resolve, daemon=True)
    t.start()
    t.join(timeout)
    if t.is_alive() or not result:
        # Aeglane/rippunud resolver – loeme ajutiseks võrguveaks, mitte surnud
        # domeeniks (vale „surnud link" oleks hullem kui hilinenud kontroll).
        return {"domeen": host, "ok": True, "viga": "DNS-vastus ei mahtunud %ss ajaaknasse" % timeout}
    return result


def run(files: list[str], workers: int = 8, timeout: float = 5.0,
        checker=check_host) -> dict:
    hosts = collect_hosts(files)
    names = sorted(hosts)
    results: list[dict] = []
    if names:
        with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            for row in pool.map(lambda h: checker(h, timeout), names):
                meta = hosts.get(row["domeen"]) or {}
                row["url"] = meta.get("url", "")
                results.append(row)
    results.sort(key=lambda r: r["domeen"])
    dead = [r for r in results if not r["ok"]]
    return {
        "schema": "eesti-veebiarhiiv/dns",
        "schema_version": 1,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "kontrollitud": len(results),
        "ei_resolvi": len(dead),
        "domeenid": results,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Kontrolli domeenide DNS-i.")
    ap.add_argument("--lists", default="master.txt community.txt")
    ap.add_argument("--out", default="exports/dns-status.json")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--timeout", type=float, default=5.0)
    args = ap.parse_args()

    payload = run(args.lists.split(), args.workers, args.timeout)
    if args.out:
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        tmp = args.out + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
        os.replace(tmp, args.out)
    print("DNS: kontrollitud %d domeeni · ei resolvi %d" % (
        payload["kontrollitud"], payload["ei_resolvi"]))
    for row in payload["domeenid"]:
        if not row["ok"]:
            print("  ✗ %s – %s" % (row["domeen"], row["viga"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
