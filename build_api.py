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
TREND_MAX_DAYS = 120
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


def _read_status(path: str) -> dict:
    if not path or not os.path.isfile(path):
        return {}
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def _today() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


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


def read_dns(path: str) -> dict[str, dict]:
    """Loeb exports/dns-status.json: host -> {ok, viga}."""
    if not path or not os.path.isfile(path):
        return {}
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return {}
    out: dict[str, dict] = {}
    for row in data.get("domeenid", []):
        host = (row.get("domeen") or "").strip().lower()
        if host:
            out[host] = {"ok": bool(row.get("ok")), "viga": row.get("viga") or ""}
    return out


def build_badge(link_rot: dict, status: dict, summary: dict, dns: dict) -> dict:
    """Shields.io „endpoint” märgis (dünaamiline, ei pea teksti käsitsi muutma).

    Kasutus README-s:
      https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/.../exports/badge.json
    """
    lr = status.get("last_run") or {}
    pct = int(lr.get("success_percent") or 0)
    watched = int(summary.get("jalgitavaid") or 0)
    color = "brightgreen" if pct >= 95 else ("yellow" if pct >= 80 else "red")
    if not watched:
        color = "lightgrey"
    return {
        "schemaVersion": 1,
        "label": "arhiivi seis",
        "message": "%d lehte · %d%%" % (watched, pct),
        "color": color,
        "cacheSeconds": 3600,
    }


def build_summary(status: dict, snapshots: list[dict], roster: dict, link_rot: dict,
                  dead_domains: int = 0) -> dict:
    """Kokkuvõtlikud arvud (noscript-vaate, märgiste ja kiirpilgu jaoks)."""
    olekud: dict[str, int] = {}
    for s in snapshots:
        olekud[s["olek"]] = olekud.get(s["olek"], 0) + 1
    muutusi = sum(r.get("muutusi", 0) for r in roster.values())
    asutusi = sum(1 for r in roster.values() if r.get("muutusi", 0) > 0)
    return {
        "schema": "eesti-veebiarhiiv/summary",
        "schema_version": SCHEMA_VERSION,
        "generated_at_utc": status.get("generated_at_utc", ""),
        "generated_at_eest": status.get("generated_at_eest", ""),
        "jalgitavaid": len(snapshots),
        "olekud": olekud,
        "viimase_jooksu_onnestumine": (status.get("last_run") or {}).get("success_percent"),
        "jarjekordne_kontroll": status.get("next_check_eest", ""),
        "muudatusi": muutusi,
        "muudetud_asutusi": asutusi,
        "peatatud_lingid": link_rot.get("kokku", 0),
        "surnud_domeene": dead_domains,
    }


def append_daily_series(path: str, row: dict, day: str) -> list[dict]:
    """Lisab päeva rea aegrida TSV-i (sama päeva rida kirjutatakse üle).

    Vorming: iso_paev<TAB>kokku<TAB>peatatud<TAB>valdkonnad_json
    """
    import json as _json
    rows: list[dict] = []
    if path and os.path.isfile(path):
        with open(path, encoding="utf-8") as fh:
            for raw in fh:
                line = raw.rstrip("\n")
                if not line or line.startswith("#"):
                    continue
                parts = line.split("\t")
                if len(parts) < 4:
                    continue
                try:
                    rows.append({"paev": parts[0], "kokku": int(parts[1]),
                                 "peatatud": int(parts[2]), "valdkonnad": _json.loads(parts[3])})
                except ValueError:
                    continue
    rows = [r for r in rows if r["paev"] != day]
    rows.append({"paev": day, **row})
    rows.sort(key=lambda r: r["paev"])
    rows = rows[-TREND_MAX_DAYS:]
    if path:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write("# iso_paev<TAB>kokku<TAB>peatatud<TAB>valdkonnad_json\n")
            for r in rows:
                fh.write("%s\t%d\t%d\t%s\n" % (r["paev"], r["kokku"], r["peatatud"],
                                                  _json.dumps(r["valdkonnad"], ensure_ascii=False)))
        os.replace(tmp, path)
    return rows


def build_changes_by_day(roster_path: str) -> dict:
    """Muudatuste päevaagregaat (exports/changes-by-day.json) – kuumakaardi andmed."""
    days: dict[str, int] = {}
    if roster_path and os.path.isfile(roster_path):
        try:
            with open(roster_path, encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            data = {}
        for it in data.get("items", []):
            if it.get("staatus") != "muutus":
                continue
            iso = str(it.get("snapshot_parast_iso") or it.get("avastatud_utc") or "")
            day = iso[:10]
            if len(day) == 10 and day[4] == "-":
                days[day] = days.get(day, 0) + 1
    return {
        "schema": "eesti-veebiarhiiv/changes-by-day",
        "schema_version": SCHEMA_VERSION,
        "kokku": sum(days.values()),
        "paevad": [{"paev": k, "muutusi": v} for k, v in sorted(days.items())],
    }


def build_trend(rows: list[dict], runs: list[dict]) -> dict:
    """Aegread: lehtede arv valdkondade kaupa + peatatud lingid + jooksude õnnestumine."""
    paevad = [r["paev"] for r in rows]
    # Iga valdkonna rida peab olema täpselt sama pikk kui `paevad` ja joonduma
    # päevadega. Varem lisati väärtus ainult neil päevil, kus valdkond esines,
    # nii et lühem rida joonistus päevade ALGUSESSE (vale aegrida). Nüüd
    # koostatakse iga päev eraldi (puuduv päev = 0) – kui valdkond on hiljem
    # lisandunud, on varasemad päevad ausalt nullid.
    valdkonnad: dict[str, list[int]] = {}
    for r in rows:
        for k in (r.get("valdkonnad") or {}):
            valdkonnad.setdefault(k, [])
    for r in rows:
        vk = r.get("valdkonnad") or {}
        for k in valdkonnad:
            valdkonnad[k].append(int(vk.get(k, 0) or 0))
    return {
        "schema": "eesti-veebiarhiiv/trend",
        "schema_version": SCHEMA_VERSION,
        "paevad": paevad,
        "kokku": [r["kokku"] for r in rows],
        "peatatud": [r["peatatud"] for r in rows],
        "valdkonnad": valdkonnad,
        "jooksud": runs,
    }


def read_run_series(path: str, limit: int = 120) -> list[dict]:
    """Jooksude ajalugu kõvera jaoks (iso, pct)."""
    runs: list[dict] = []
    if not path or not os.path.isfile(path):
        return runs
    with open(path, encoding="utf-8") as fh:
        for raw in fh:
            line = raw.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) < 6:
                continue
            try:
                runs.append({"iso": parts[0], "pct": int(parts[5] or 0)})
            except ValueError:
                continue
    return runs[-limit:]


def build_watchlist(path: str, limit: int = 100) -> dict:
    """Nimekirja muudatuste logi avalik koopia (exports/watchlist.json)."""
    rows: list[dict] = []
    if path and os.path.isfile(path):
        with open(path, encoding="utf-8") as fh:
            for raw in fh:
                line = raw.rstrip("\n")
                if not line or line.startswith("#"):
                    continue
                parts = line.split("\t")
                if len(parts) < 3:
                    continue
                rows.append({"iso": parts[0], "sundmus": parts[1], "url": parts[2],
                             "nimi": parts[3] if len(parts) > 3 else ""})
    rows = rows[-limit:][::-1]
    return {
        "schema": "eesti-veebiarhiiv/watchlist",
        "schema_version": SCHEMA_VERSION,
        "kokku": len(rows),
        "sundmused": rows,
    }


def inject_noscript(html_path: str, summary: dict, link_rot: dict) -> bool:
    """Asendab HTML-is märgise <!-- NOSCRIPT --> arvudega <noscript> plokiga.

    Nii näeb sisu ka siis, kui JavaScript on välja lülitatud (või otsimootor).
    """
    marker = "<!-- NOSCRIPT -->"
    if not html_path or not os.path.isfile(html_path):
        return False
    with open(html_path, encoding="utf-8") as fh:
        html = fh.read()
    if marker not in html:
        return False
    olekud = summary.get("olekud") or {}
    rows = "".join(
        "<li><b>%s</b>: %d</li>" % (k or "–", v) for k, v in sorted(olekud.items(), key=lambda kv: -kv[1]))
    block = (
        "<noscript><div class=\"noscript\"><h2>Eesti veebiarhiveerija — arhiivi seis</h2>"
        "<p>JavaScript on välja lülitatud. Allpool on viimased teadaolevad arvud ja lingid "
        "andmetele:</p><ul>"
        "<li>Jälgitavaid lehti: <b>%d</b></li>%s"
        "<li>Isikkooseisu muudatusi: <b>%d</b> (%d asutusel)</li>"
        "<li>Peatatud linke: <b>%d</b></li>"
        "</ul><p><a href=\"STATUS.md\">STATUS.md</a> · "
        "<a href=\"ISIKKOOSEIS-MUUDATUSED.md\">ISIKKOOSEIS-MUUDATUSED.md</a> · "
        "<a href=\"exports/snapshots.csv\">snapshots.csv</a> · "
        "<a href=\"exports/roster-muudatused.xml\">RSS</a></p></div></noscript>"
        % (summary.get("jalgitavaid", 0), rows, summary.get("muudatusi", 0),
           summary.get("muudetud_asutusi", 0), summary.get("peatatud_lingid", 0)))
    html = html.replace(marker, block, 1)
    with open(html_path, "w", encoding="utf-8") as fh:
        fh.write(html)
    return True


def _host(url: str) -> str:
    try:
        from urllib.parse import urlparse
        return (urlparse(url).hostname or "").lower().removeprefix("www.")
    except ValueError:
        return ""


def build_link_rot(snapshots: list[dict], dead: dict[str, int],
                   dns: dict[str, dict] | None = None) -> dict:
    """Link rot'i arhiiv: peatatud lingid koos peatamise aja ja viimase koopiaga.

    Masinloetav vastus küsimusele „mis on arhiivist kadunud ja mis ajast?”.
    `dns` (exports/dns-status.json) lisab info, kas domeen üldse resolvib –
    „domeen kadus” on tugevam signaal kui „ajutine tõrge”.
    """
    from datetime import datetime, timezone

    dns = dns or {}
    by_url = {norm_url(s["url"]): s for s in snapshots}
    by_final = {norm_url(s["final_url"]): s for s in snapshots}
    lingid: list[dict] = []
    for url in sorted(dead):
        ts = dead[url]
        snap = by_url.get(norm_url(url)) or by_final.get(norm_url(url)) or {}
        host = _host(url)
        dns_row = dns.get(host)
        row = {
            "nimi": snap.get("nimetus", ""),
            "url": url,
            "peatatud_utc": datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "viimane_koopia": snap.get("ajatempel_eesti", ""),
            "viimane_koopia_ts": snap.get("ts", ""),
            "onnestumine_protsent": snap.get("pct", 0),
        }
        if dns_row is not None:
            row["domeen_ok"] = bool(dns_row.get("ok"))
            if not dns_row.get("ok"):
                row["domeeni_viga"] = dns_row.get("viga") or ""
        lingid.append(row)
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
    ap.add_argument("--dns", default="exports/dns-status.json")
    ap.add_argument("--status", default="exports/status.json")
    ap.add_argument("--runs", default="state/archive-history.tsv")
    ap.add_argument("--trend-state", default="state/archive-trend.tsv")
    ap.add_argument("--watchlist-log", default="state/watchlist-log.tsv")
    ap.add_argument("--out-dir", default="exports")
    ap.add_argument("--prerender", default="",
                    help="HTML-fail, mille <!-- NOSCRIPT --> märgis asendatakse arvudega (nt site/index.html)")
    args = ap.parse_args()

    snapshots = read_snapshots(args.snapshots)
    if not snapshots:
        print("snapshots.csv puudub või on tühi – API-t ei ehitata.")
        return 0

    os.makedirs(args.out_dir, exist_ok=True)
    index = build_index(snapshots)
    asutused = build_asutused(snapshots, read_roster(args.roster), read_timeline(args.timeline))

    dns = read_dns(args.dns)
    roster = read_roster(args.roster)
    link_rot = build_link_rot(snapshots, read_dead(args.dead), dns)
    status = _read_status(args.status)
    summary = build_summary(status, snapshots, roster, link_rot,
                            dead_domains=sum(1 for v in dns.values() if not v.get("ok")))
    badge = build_badge(link_rot, status, summary, dns)

    # Aegread: lehtede arv valdkondade kaupa + peatatud lingid päeva kohta.
    valdkonnad: dict[str, int] = {}
    for rec in index["kirjed"]:
        v = (index["hierarhiad"][rec["h"]]["v"] if index["hierarhiad"] else "") or "muu"
        valdkonnad[v] = valdkonnad.get(v, 0) + 1
    day = (summary.get("generated_at_utc") or "")[:10] or _today()
    rows = append_daily_series(args.trend_state, {
        "kokku": len(snapshots), "peatatud": link_rot["kokku"], "valdkonnad": valdkonnad}, day)
    trend = build_trend(rows, read_run_series(args.runs))

    watchlist = build_watchlist(args.watchlist_log)
    changes_by_day = build_changes_by_day(args.roster)
    for name, payload in (("index.json", index), ("asutused.json", asutused),
                          ("link-rot.json", link_rot), ("summary.json", summary),
                          ("badge.json", badge), ("trend.json", trend),
                          ("watchlist.json", watchlist),
                          ("changes-by-day.json", changes_by_day)):
        path = os.path.join(args.out_dir, name)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, separators=(",", ":"))
            fh.write("\n")
        os.replace(tmp, path)

    if args.prerender:
        done = inject_noscript(args.prerender, summary, link_rot)
        print("noscript-eelrenderdus: %s" % ("sisse kirjutatud" if done else "märgist ei leitud"))

    print("API: index.json (%d kirjet) · asutused.json (%d asutust) · link-rot.json (%d peatatud) · "
          "trend.json (%d päeva) · summary.json · badge.json" % (
              len(index["kirjed"]), asutused["kokku"], link_rot["kokku"], len(rows)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
