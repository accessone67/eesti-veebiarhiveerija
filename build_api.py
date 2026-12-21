#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_api.py — avaliku andme-API (kompaktsed JSON-failid) ehitamine.

Miks see olemas on
------------------
`exports/snapshots.csv` on inimestele ja tabelarvutusele mõeldud (570 KB, palju
korduvaid URL-e). Veebivaade ja kolmandad osapooled (uudisrakendused, uurijad,
skriptid) tahavad aga kompaktset masinloetavat koopiat, mis laaditakse kiiresti
ja millel on stabiilne kuju. See skript ehitabki selle eksportidest:

  exports/index.json    – kompaktne otsingu- ja loendusindeks (kõik lehed)
  exports/asutused.json – asutuste koond: olek, muutuste arv, koosseisu ajajoon

Privaatsus: kirjetesse lähevad ainult avalikud väljad (nimi, URL, valdkond,
olek, arvud ja arhiveerimisviited). Isikute nimesid, ametikohti ega
kontaktandmeid ei ole kuskil.

Kasutus
-------
    python3 build_api.py [--snapshots exports/snapshots.csv]
                         [--roster exports/roster-muudatused.json]
                         [--timeline exports/koosseis-ajajoon.json]
                         [--out-dir exports]

Väljundi skeemid on kaustas `schemas/`.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
from urllib.parse import urlparse

import coverage_report

SCHEMA_VERSION = 1
# Olekute koodid (indeks viitab siinsele loendile – hoiab faili väiksena).
# Viimane ("") on „muu/tundmatu”.
OLEKUD = ("Värskelt salvestatud", "Eelmine koopia", "Ajutine tõrge", "")

# Lühikesed võtmed hoiavad faili väiksena (825 kirjet ≈ 150 KB):
#   n = nimetus            u = URL (nimekirjas)        f = lõplik URL
#   v = valdkond (ülemine) g = koondgrupp             p = tee astmed
#   o = olek               t = ajatempel (Eesti aeg)   ts = hetktõmmise ajatempel
#   pct = eluea õnnestumine (%)
# Arhiveerimisviited (ava/võrdle/ajalugu) tuletatakse f + ts põhjal, et mitte
# kolme pikka URL-i iga kirje juures korrata.


def norm_url(url: str) -> str:
    """Normaliseerib URL-i võrdlemiseks (skeem, www, lõppkaldkriips)."""
    u = (url or "").strip()
    if not u:
        return ""
    try:
        p = urlparse(u)
    except ValueError:
        return u
    host = (p.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    path = p.path.rstrip("/")
    return "%s%s" % (host, path)


def read_snapshots(path: str) -> list[dict]:
    """Loeb exports/snapshots.csv read (ilma BOM-i ja tühjade ridadeta)."""
    if not path or not os.path.isfile(path):
        return []
    out: list[dict] = []
    with open(path, encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            url = (row.get("url") or "").strip()
            final = (row.get("final_url") or url).strip()
            if not final.startswith("http"):
                continue
            out.append({
                "nimetus": (row.get("nimetus") or "").strip(),
                "url": url or final,
                "final_url": final,
                "kategooria": (row.get("kategooria") or "").strip(),
                "alarühm": (row.get("alarühm") or "").strip(),
                "olek": (row.get("olek") or "").strip(),
                "ajatempel_eesti": (row.get("ajatempel_eesti") or "").strip(),
                "pct": _to_int(row.get("onnestumine_protsent")),
                # Waybacki hetktõmmise ajatempel tuleb ava_koopia_url-ist
                # (final_url ise ajatemplit ei sisalda).
                "ts": snapshot_ts((row.get("ava_koopia_url") or "").strip()),
            })
    return out


def _to_int(value) -> int:
    try:
        return int(float(str(value).strip()))
    except (TypeError, ValueError):
        return 0


def snapshot_ts(ava_url: str) -> str:
    """Tõmbab Waybacki koopia URL-ist 14-kohalise ajatempli (või tühja)."""
    if not ava_url:
        return ""
    for part in ava_url.split("/"):
        if part.isdigit() and len(part) == 14:
            return part
    return ""


def read_dead(path: str) -> dict[str, int]:
    """Loeb state/archive-dead.tsv: URL -> peatamise unix-aeg."""
    if not path or not os.path.isfile(path):
        return {}
    out: dict[str, int] = {}
    with open(path, encoding="utf-8") as fh:
        for raw in fh:
            line = raw.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) < 2:
                continue
            url, ts = parts[0].strip(), parts[1].strip()
            if not url.startswith("http") or not ts.isdigit():
                continue
            out[url] = int(ts)
    return out


def build_link_rot(snapshots: list[dict], dead: dict[str, int]) -> dict:
    """Link rot'i arhiiv: peatatud lingid koos peatamise aja ja viimase koopiaga.

    Masinloetav vastus küsimusele „mis on arhiivist kadunud ja mis ajast?”.
    """
    from datetime import datetime, timezone

    by_url = {norm_url(s["url"]): s for s in snapshots}
    by_final = {norm_url(s["final_url"]): s for s in snapshots}
    lingid: list[dict] = []
    for url in sorted(dead):
        ts = dead[url]
        snap = by_url.get(norm_url(url)) or by_final.get(norm_url(url)) or {}
        lingid.append({
            "nimi": snap.get("nimetus", ""),
            "url": url,
            "peatatud_utc": datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "viimane_koopia": snap.get("ajatempel_eesti", ""),
            "viimane_koopia_ts": snap.get("ts", ""),
            "onnestumine_protsent": snap.get("pct", 0),
        })
    return {
        "schema": "eesti-veebiarhiiv/link-rot",
        "schema_version": SCHEMA_VERSION,
        "kokku": len(lingid),
        "lingid": lingid,
    }


def read_roster(path: str) -> dict[str, dict]:
    """Asutuse nimelõik -> {muutusi, viimane_iso, koosseis, lisandus, lahkus}."""
    if not path or not os.path.isfile(path):
        return {}
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return {}
    out: dict[str, dict] = {}
    for it in data.get("items", []):
        if it.get("staatus") != "muutus":
            continue
        key = norm_url(it.get("final_url") or it.get("url") or "")
        if not key:
            continue
        rec = out.setdefault(key, {"muutusi": 0, "koosseis": 0, "lisandus": 0,
                                  "lahkus": 0, "viimane_iso": ""})
        rec["muutusi"] += 1
        if it.get("muutus") == "koosseis":
            rec["koosseis"] += 1
            rec["lisandus"] += _to_int(it.get("lisandus"))
            rec["lahkus"] += _to_int(it.get("lahkus"))
        iso = str(it.get("snapshot_parast_iso") or it.get("avastatud_utc") or "")
        if iso > rec["viimane_iso"]:
            rec["viimane_iso"] = iso
    return out


def read_timeline(path: str) -> dict[str, list]:
    """URL -> [[iso, arv], ...] ajajoon (exports/koosseis-ajajoon.json)."""
    if not path or not os.path.isfile(path):
        return {}
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return {}
    out: dict[str, list] = {}
    for org in data.get("asutused", []):
        key = norm_url(org.get("url") or "")
        pts = org.get("punktid") or []
        if key and pts:
            out[key] = pts
    return out


def build_index(snapshots: list[dict]) -> dict:
    """Kompaktne otsinguindeks kõigist jälgitavatest lehtedest."""
    # Hierarhia tuleb linkide nimekirjast (master.txt / community.txt) –
    # sama tee, mida STATUS.md ja veebivaade kasutavad.
    rows = coverage_report.parse_lists(["master.txt", "community.txt"])
    hier: dict[str, dict] = {}
    for r in rows:
        key = norm_url(r["url"])
        if key and key not in hier:
            hier[key] = r

    hierarchies: list[dict] = []
    hindex: dict[tuple, int] = {}

    def hier_ref(top: str, cohort: str, path: list[str]) -> int:
        key = (top, cohort, tuple(path))
        if key not in hindex:
            hindex[key] = len(hierarchies)
            hierarchies.append({"v": top, "g": cohort, "p": path})
        return hindex[key]

    kirjed: list[dict] = []
    for s in snapshots:
        h = hier.get(norm_url(s["url"])) or hier.get(norm_url(s["final_url"])) or {}
        path_str = (h.get("sub") or s["alarühm"] or "").strip()
        path = [p.strip() for p in path_str.split(" - ") if p.strip()] if path_str else []
        top = (h.get("top") or s["kategooria"] or "").strip()
        cohort = (h.get("cohort") or (path[0] if path else "")).strip()
        rec: dict = {
            "n": s["nimetus"],
            "f": s["final_url"],
            "h": hier_ref(top, cohort, path),
            "o": OLEKUD.index(s["olek"]) if s["olek"] in OLEKUD else len(OLEKUD) - 1,
            "t": s["ajatempel_eesti"],
            "pct": s["pct"],
        }
        # `u` (nimekirja URL) lisatakse ainult siis, kui see erineb lõplikust
        # URL-ist – see oli 825 kirjest 820-l ühesugune ja ainult paisutas faili.
        if s["url"] and norm_url(s["url"]) != norm_url(s["final_url"]):
            rec["u"] = s["url"]
        if s.get("ts"):
            rec["ts"] = s["ts"]
        kirjed.append(rec)

    kirjed.sort(key=lambda r: (r["n"].lower(), r["f"]))
    valdkonnad = sorted({h["v"] for h in hierarchies if h["v"]})
    return {
        "schema": "eesti-veebiarhiiv/index",
        "schema_version": SCHEMA_VERSION,
        "valdkonnad": valdkonnad,
        "olekud": list(OLEKUD),
        "hierarhiad": hierarchies,
        "kirjed": kirjed,
    }


def build_asutused(snapshots: list[dict], roster: dict[str, dict],
                   timeline: dict[str, list]) -> dict:
    """Asutuste koond: olek + muutuste arv + koosseisu ajajoon."""
    asutused: dict[str, dict] = {}
    for s in snapshots:
        key = norm_url(s["final_url"])
        if not key:
            continue
        rec = asutused.setdefault(key, {
            "nimi": s["nimetus"],
            "url": s["final_url"],
            # Valdkond = ülemine kategooria, koondgrupp = selle esimene aste
            # (nt „Riik” / „Maakonnad”). Täpne tee on index.json-is (hierarhiad).
            "valdkond": s["kategooria"],
            "koondgrupp": (s["alarühm"] or "").split(" - ", 1)[0].strip(),
            "olek": s["olek"],
            "viimane_koopia": s["ajatempel_eesti"],
            "onnestumine_protsent": s["pct"],
        })
        if s["nimetus"] and not rec["nimi"]:
            rec["nimi"] = s["nimetus"]

    for key, rec in asutused.items():
        r = roster.get(key) or {}
        rec["muutusi"] = r.get("muutusi", 0)
        rec["koosseisumuutusi"] = r.get("koosseis", 0)
        rec["lisandus"] = r.get("lisandus", 0)
        rec["lahkus"] = r.get("lahkus", 0)
        rec["viimane_muutus"] = r.get("viimane_iso", "")
        pts = timeline.get(key) or []
        if pts:
            rec["ajajoon"] = pts
            rec["koosseis_viimane"] = pts[-1][1]
            if len(pts) > 1:
                rec["koosseis_muutus"] = int(pts[-1][1]) - int(pts[0][1])

    kirjed = sorted(asutused.values(), key=lambda r: r["nimi"].lower())
    return {
        "schema": "eesti-veebiarhiiv/asutused",
        "schema_version": SCHEMA_VERSION,
        "kokku": len(kirjed),
        "asutused": kirjed,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Ehita avalik andme-API (index.json, asutused.json).")
    ap.add_argument("--snapshots", default="exports/snapshots.csv")
    ap.add_argument("--roster", default="exports/roster-muudatused.json")
    ap.add_argument("--timeline", default="exports/koosseis-ajajoon.json")
    ap.add_argument("--dead", default="state/archive-dead.tsv")
    ap.add_argument("--out-dir", default="exports")
    args = ap.parse_args()

    snapshots = read_snapshots(args.snapshots)
    if not snapshots:
        print("snapshots.csv puudub või on tühi – API-t ei ehitata.")
        return 0

    os.makedirs(args.out_dir, exist_ok=True)
    index = build_index(snapshots)
    asutused = build_asutused(snapshots, read_roster(args.roster), read_timeline(args.timeline))

    link_rot = build_link_rot(snapshots, read_dead(args.dead))
    for name, payload in (("index.json", index), ("asutused.json", asutused),
                          ("link-rot.json", link_rot)):
        path = os.path.join(args.out_dir, name)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, separators=(",", ":"))
            fh.write("\n")
        os.replace(tmp, path)

    print("API: index.json (%d kirjet) · asutused.json (%d asutust) · link-rot.json (%d peatatud)" % (
        len(index["kirjed"]), asutused["kokku"], link_rot["kokku"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
