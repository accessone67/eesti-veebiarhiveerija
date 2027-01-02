#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
weekly_digest.py — nädala-, kuu- ja aastakokkuvõte.

Koostab viimase perioodi kohta lühikese, inimloetava kokkuvõtte:
  - mitu isikkooseisu muutust, mitmelt asutuselt, milline saldo;
  - millised olid suurimad muutused;
  - kuidas arhiveerimine töötas (jooksud, õnnestumine);
  - kas mõni link peatati.

Perioodi liik valitakse päevade arvu järgi (`period_kind`):
  - `--days 7`   → nädala kokkuvõte (`digests/2026-W52.md`);
  - `--days 30`  → kuu kokkuvõte (`digests/2026-12.md`);
  - `--days 365` → **aasta kokkuvõte** (`digests/2026.md`, vt `period_key`).

Kasutus:
    python3 weekly_digest.py [--days 7] [--out exports/weekly-digest.md]

Väljund: Markdown-fail (prinditakse ka terminali) + GitHub Actionsi
step-summary, kui `GITHUB_STEP_SUMMARY` on seatud.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import tempfile
from datetime import datetime, timedelta, timezone

# Eesti aeg: suvel EEST (UTC+3), talvel EET (UTC+2). Varem oli siin kõva
# +02:00, mis tegi suvel kõik kellaajad tunni võrra valeks – nüüd kasutame
# õiget ajavööndit (ja kui tz-andmebaas puudub, langeme +2 h peale).
try:
    from zoneinfo import ZoneInfo
    TALLINN_TZ: ZoneInfo | None = ZoneInfo("Europe/Tallinn")
except Exception:                                    # pragma: no cover
    TALLINN_TZ = None


def _ee(dt: datetime | None, fmt: str = "%d.%m.%Y %H:%M") -> str:
    """UTC-hetk Eesti kohalikus ajas (suvine/talvine aeg õigesti)."""
    if not dt:
        return "–"
    if TALLINN_TZ is not None:
        return dt.astimezone(TALLINN_TZ).strftime(fmt)
    return dt.astimezone(timezone(timedelta(hours=2))).strftime(fmt)


SITE_URL = "https://accessone67.github.io/eesti-veebiarhiveerija"

# Perioodi liigi künnised päevades: alla 28 → nädal, 28 … 299 → kuu,
# 300 ja rohkem → aasta (vt period_kind / period_key).
PERIOD_MONTH_DAYS = 28
PERIOD_YEAR_DAYS = 300


def period_kind(days: int) -> str:
    """Perioodi liik päevade arvu järgi: ``week`` | ``month`` | ``year``."""
    d = int(days or 0)
    if d >= PERIOD_YEAR_DAYS:
        return "year"
    if d >= PERIOD_MONTH_DAYS:
        return "month"
    return "week"


def period_key(now: datetime, days: int) -> str:
    """Perioodi võti arhiivifaili jaoks.

    - nädal → ``2026-W51``
    - kuu   → ``2026-12``
    - aasta → ``2026`` – **perioodi alguse aasta järgi**: aastakokkuvõte algab
      oma akna algusest (nt 1.01.2027 jooks, 365 päeva → algus 01.01.2026)
      ja kirjutab faili ``digests/2026.md``.
    """
    kind = period_kind(days)
    if kind == "year":
        return (now - timedelta(days=int(days))).strftime("%Y")
    if kind == "month":
        return now.strftime("%Y-%m")
    iso = now.isocalendar()
    return "%s-W%02d" % (iso[0], iso[1])


def _load_json(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def _parse_iso(value: str) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).astimezone(timezone.utc)
    except ValueError:
        return None


def _ee_date(dt: datetime | None) -> str:
    return _ee(dt, "%d.%m.%Y")


def read_watchlist_log(path: str, start: datetime, end: datetime) -> dict:
    """Nimekirja muudatused (lisandus/eemaldus) ajavahemikus."""
    out: dict[str, list[dict]] = {"lisandus": [], "eemaldus": []}
    if not path or not os.path.isfile(path):
        return out
    with open(path, encoding="utf-8") as fh:
        for raw in fh:
            line = raw.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) < 3:
                continue
            dt = _parse_iso(parts[0])
            if not dt or not (start <= dt <= end):
                continue
            key = "lisandus" if parts[1] == "lisandus" else "eemaldus"
            out[key].append({"url": parts[2], "nimi": parts[3] if len(parts) > 3 else ""})
    return out


def read_dead_domains(path: str) -> list[dict]:
    """Domeenid, mis ei resolvi (exports/dns-status.json)."""
    data = _load_json(path)
    return [r for r in data.get("domeenid", []) if not r.get("ok")]


def zero_run_min_total(watched: int) -> int:
    """Väikseim katsearv, millega 0% õnnestumisega jooks loetakse tõrkejooksuks.

    Päeva lõpus jääb järjekorda vaid üksikud kangekaelsed lehed (nt 8 URL-i
    825-st): nende 0/8 on ootuspärane jääkkordus, mitte Waybacki blokeering.
    Tõrkejooks peab katma arvestatava osa nimekirjast – sama reegel kehtib
    `archive.sh`-is ja `dead-links-alert.yml`-is.
    """
    return max(25, int(watched) // 10)


def collect(history: dict, status: dict, runs: list[dict], dead: list[dict] | dict,
            now: datetime, days: int = 7, watchlist: dict | None = None,
            dead_domains: list[dict] | None = None) -> dict:
    """Kogub kokkuvõtte andmed (viimased `days` päeva kuni `now`)."""
    start = now - timedelta(days=days)
    items = []
    for it in history.get("items", []):
        if it.get("staatus") != "muutus":
            continue
        dt = _parse_iso(it.get("snapshot_parast_iso") or it.get("avastatud_utc") or "")
        if dt and start <= dt <= now:
            items.append((dt, it))
    items.sort(key=lambda pair: pair[0], reverse=True)

    asutused: dict[str, dict] = {}
    plus = minus = 0
    for _dt, it in items:
        name = str(it.get("asutus") or it.get("nimetus") or "?")
        rec = asutused.setdefault(name, {"n": 0, "plus": 0, "minus": 0})
        rec["n"] += 1
        if it.get("muutus") == "koosseis":
            rec["plus"] += int(it.get("lisandus") or 0)
            rec["minus"] += int(it.get("lahkus") or 0)
        plus += int(it.get("lisandus") or 0) if it.get("muutus") == "koosseis" else 0
        minus += int(it.get("lahkus") or 0) if it.get("muutus") == "koosseis" else 0

    window_runs = [r for r in runs if (_parse_iso(r.get("iso", "")) or now) >= start]
    ok_runs = [r for r in window_runs if int(r.get("total") or 0) > 0 and int(r.get("success") or 0) > 0]
    _min_total = zero_run_min_total(int(status.get("watched_urls") or 0))
    zero_runs = [r for r in window_runs
                 if int(r.get("total") or 0) >= _min_total and int(r.get("success") or 0) == 0]
    ok, zero = len(ok_runs), len(zero_runs)
    # NB! Keskmine arvutatakse AINULT õnnestunud jooksudest. Kui 0% jooksud
    # (Waybacki blokeeringud) kaasa arvata, kukub keskmine nt 94% -> 57% ja
    # jätab arhiivist eksliku mulje.
    # NB! Kaalutud keskmine (õnnestunud lehed / katsed), MITTE protsentide
    # aritmeetiline keskmine: muidu annaks 3/12 jooks (25%) sama kaalu kui
    # 610/620 jooks (98%) ja näit 7-päeva kokkuvõttes kukkus 93% -> 75%.
    avg = 0
    if ok_runs:
        _succ = sum(int(r.get("success") or 0) for r in ok_runs)
        _tot = sum(int(r.get("total") or 0) for r in ok_runs)
        if _tot > 0:
            avg = round(100 * _succ / _tot)

    return {
        "start": start,
        "end": now,
        "items": items,
        "asutused": asutused,
        "plus": plus,
        "minus": minus,
        "runs": len(window_runs),
        "runs_ok": ok,
        "runs_zero": zero,
        "avg_pct": avg,
        "watched": int(status.get("watched_urls") or 0),
        "paused": len(dead),
        "days": days,
        "watchlist": watchlist or {"lisandus": [], "eemaldus": []},
        "dead_domains": dead_domains or [],
    }


def render(agg: dict, dead: list[dict] | None = None,
           prev: dict | None = None, site_url: str = SITE_URL) -> str:
    """Renderdab nädala-, kuu- või aastakokkuvõtte Markdown-ina.

    `prev` on eelmise perioodi kokkuvõtte numbrid (state-failist) – kui antud,
    lisatakse tabelisse võrdlus („eelmisel nädalal X, muutus ±Y”).
    """
    dead = dead or []
    prev = prev or {}

    def delta(key: str, cur: int, word: str = "") -> str:
        """Võrdlus eelmise perioodiga, nt „ (eelmisel korral 54, +12)”."""
        if key not in prev or prev.get(key) is None:
            return ""
        old = int(prev.get(key) or 0)
        diff = cur - old
        if diff == 0:
            return " (eelmisel korral %d)" % old
        sign = "+%d" % diff if diff > 0 else "−%d" % abs(diff)
        return " (eelmisel korral %d, %s)" % (old, sign)
    start, end = agg["start"], agg["end"]
    items = agg["items"]
    days = int(agg.get("days") or 7)
    kind = period_kind(days)
    title_word = {"year": "Aasta kokkuvõte", "month": "Kuu kokkuvõte"}.get(
        kind, "Nädala kokkuvõte")
    period_word = {"year": "aastast", "month": "kuust"}.get(kind, "nädalast")
    empty_word = {"year": "Sel aastal", "month": "Sel kuul"}.get(kind, "Sel nädalal")
    lines = [
        "# %s — %s … %s" % (title_word, _ee_date(start), _ee_date(end)),
        "",
        "> Automaatne kokkuvõte Eesti avaliku veebi arhiivi viimasest %s." % period_word,
        "> Aeg: Eesti aeg (EET/EEST). Alusandmed: `exports/roster-muudatused.json`,",
        "> `exports/status.json`, `state/archive-history.tsv`.",
        "",
        "| Näitaja | Väärtus |",
        "|---|---|",
        "| Isikkooseisu muudatusi | **%d**%s |" % (len(items), delta("muudatusi", len(items))),
        "| Asutusi, mille koosseis muutus | **%d**%s |" % (len(agg["asutused"]), delta("asutusi", len(agg["asutused"]))),
        "| Lisandunud / lahkunud isikuid | +%d / −%d%s |" % (agg["plus"], agg["minus"], delta("plus", agg["plus"])),
        "| Arhiveerimisjookse | %d (õnnestunud %d, täielikult ebaõnnestunud %d)%s |"
        % (agg["runs"], agg["runs_ok"], agg["runs_zero"], delta("runs", agg["runs"])),
        "| Keskmine õnnestumine (edukad jooksud) | %d%%%s |" % (agg["avg_pct"], delta("avg", agg["avg_pct"])),
        "| Jälgitavaid lehti | %d%s |" % (agg["watched"], delta("watched", agg["watched"])),
        "| Peatatud linke | %d%s |" % (agg["paused"], delta("peatatud", agg["paused"])),
        "| Domeene, mis ei resolvi | %d |" % len(agg.get("dead_domains") or []),
        "",
    ]
    if agg.get("runs_zero"):
        lines += ["> ⚠️ **%d** jooksu ebaõnnestus täielikult (0%% õnnestumine) – tavaliselt "
                  "Internet Archive'i ajutine blokeering, mitte lehtede kadumine." % agg["runs_zero"], ""]

    if not items:
        lines += ["> %s isikkooseisu muudatusi ei tuvastatud." % empty_word, ""]
    else:
        lines += [
            "## Suurimad muutused",
            "",
            "| Kuupäev | Asutus | Muutus | Isikuid |",
            "|---|---|---|---|",
        ]
        ranked = sorted(items, key=lambda pair: (
            abs(int(pair[1].get("isikuid_parast") or 0) - int(pair[1].get("isikuid_enne") or 0)),
            pair[0]), reverse=True)[:10]
        for dt, it in ranked:
            enne = int(it.get("isikuid_enne") or 0)
            parast = int(it.get("isikuid_parast") or 0)
            net = parast - enne
            sign = "+%d" % net if net > 0 else ("−%d" % abs(net) if net < 0 else "0")
            cid = it.get("id") or ""
            name_cell = "**%s**" % (it.get("asutus") or it.get("nimetus") or "?")
            if cid and site_url:
                name_cell += " · [#%s](%s/#muudatus/%s)" % (cid[:8], site_url, cid)
            lines.append("| %s | %s | %s | %d → %d (%s) |" % (
                _ee(dt), name_cell,
                "👥 koosseis" if it.get("muutus") == "koosseis" else "📋 ametikohad",
                enne, parast, sign))

        active = sorted(agg["asutused"].items(), key=lambda kv: (-kv[1]["n"], kv[0]))[:5]
        lines += ["", "## Kõige aktiivsemad asutused", "",
                  "| Asutus | Muutusi | + / − |", "|---|---:|---|"]
        for name, rec in active:
            lines.append("| **%s** | %d | +%d / −%d |" % (name, rec["n"], rec["plus"], rec["minus"]))
        lines.append("")

    wl = agg.get("watchlist") or {}
    adds = wl.get("lisandus") or []
    rems = wl.get("eemaldus") or []
    if adds or rems:
        lines += ["## Jälgitava nimekirja muudatused", "",
                  "- Lisandus **%d** uut lehte" % len(adds),
                  "- Eemaldati **%d** lehte" % len(rems), ""]
        for row in adds[:10]:
            lines.append("- ➕ %s" % (row.get("url") or ""))
        for row in rems[:10]:
            lines.append("- ➖ %s" % (row.get("url") or ""))
        lines.append("")

    dd = agg.get("dead_domains") or []
    if dd:
        lines += ["## Domeenid, mis ei resolvi", "",
                  "Need domeenid ei vasta DNS-päringule (NXDOMAIN) – tõenäoliselt on asutus lõplikult kadunud. Koopiad on endiselt Wayback Machine'is.", "",
                  "| Domeen | Leht |", "|---|---|"]
        for row in dd[:15]:
            lines.append("| `%s` | %s |" % (row.get("domeen") or "", row.get("url") or "–"))
        lines.append("")

    if dead:
        lines += ["## Peatatud lingid", "", "| Leht | Peatatud |", "|---|---|"]
        for row in dead[:10]:
            lines.append("| %s | %s |" % (row.get("nimi") or row.get("url") or "?",
                                          (row.get("peatatud_utc") or "")[:10]))
        lines.append("")

    lines += [
        "---",
        "",
        "**Kuidas lugeda:** *muutus* = isikkooseisu (personali) suuruse või ametikohtade",
        "muutus, mis tuvastati kahe Wayback Machine'i koopia võrdlemisel. Registris on",
        "ainult viited ja arvud – isikute nimesid ei avaldata (k-anonüümsuse lävi).",
        "„Ebaõnnestunud jooks” tähendab, et Internet Archive blokeeris selle jooksu –",
        "varasemad koopiad on endiselt olemas.",
        "",
        "- Kogu register: [ISIKKOOSEIS-MUUDATUSED.md](../ISIKKOOSEIS-MUUDATUSED.md)",
        "- RSS: <%s> · JSON Feed: <%s>" % (site_url + "/data/roster-muudatused.xml",
                                            site_url + "/data/feed.json"),
        "- Veebivaade: <%s/>" % site_url,
        "",
        "_Genereeritud: `%s`_" % end.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "",
    ]
    return "\n".join(lines)


# Suhteline Markdown-link (mitte https://, mailto: ega #ankur).
_REL_LINK_RE = re.compile(r"\]\((?!https?://|mailto:|#)([^)\s]+)\)")


def absolutize_links(text: str, repo: str, ref: str = "main") -> str:
    """Teisenda suhtelised Markdown-lingid absoluutseteks GitHubi URL-ideks.

    `exports/weekly-digest.md` ja `digests/<periood>.md` on mõeldud repo sees
    lugemiseks – seal on suhteline link (nt `../ISIKKOOSEIS-MUUDATUSED.md`)
    õige. GitHub Issue ja Release kirjelduses lahendatakse suhteline link aga
    URL-i tee suhtes (`.../issues/../ISIKKOOSEIS-MUUDATUSED.md` → 404), seega
    Issue/Release keha jaoks tuleb link absoluutseks teha.
    """
    if not repo:
        return text

    def repl(m: "re.Match[str]") -> str:
        rel = re.sub(r"^(?:\.\./)+|^\./", "", m.group(1))
        return "](https://github.com/%s/blob/%s/%s)" % (repo, ref, rel)

    return _REL_LINK_RE.sub(repl, text)


def _atomic_write(path: str, text: str) -> None:
    """Kirjutab faili atomaarselt (tmp + os.replace) – katkine kirjutus ei jää alles."""
    d = os.path.dirname(path) or "."
    fd, tmp = tempfile.mkstemp(prefix="." + os.path.basename(path) + ".", dir=d)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def _rebuild_entries(archive_dir: str) -> dict:
    """Taastab indeksi kirjed olemasolevatest kokkuvõttefailidest.

    Kui index.json on katki (katkestatud kirjutus, rebase'i konflikt), ei tohi
    kogu ajalugu kaduda – failid digests/*.md on alles ja indeks taastatakse
    nende pealt (pealkiri = esimene `# ` rida).
    """
    entries: dict = {}
    try:
        names = os.listdir(archive_dir)
    except OSError:
        return entries
    for name in names:
        if not name.endswith(".md") or name == "README.md":
            continue
        key = name[:-3]
        title = key
        try:
            with open(os.path.join(archive_dir, name), encoding="utf-8") as fh:
                for line in fh:
                    if line.startswith("# "):
                        title = line[2:].strip()
                        break
        except OSError:
            continue
        entries[key] = {"pealkiri": title, "muudatusi": 0, "asutusi": 0, "peatatud": 0}
    return entries


def write_archive(archive_dir: str, key: str, title: str, text: str, agg: dict) -> None:
    """Salvestab kokkuvõtte perioodi failina ja uuendab indeksit."""
    os.makedirs(archive_dir, exist_ok=True)
    path = os.path.join(archive_dir, key + ".md")
    _atomic_write(path, text)
    index_path = os.path.join(archive_dir, "index.json")
    try:
        with open(index_path, encoding="utf-8") as fh:
            index = json.load(fh)
    except (OSError, ValueError):
        # Katkine või puuduv indeks – taasta olemasolevatest .md failidest.
        index = {}
    entries = index.get("perioodid") if isinstance(index, dict) else None
    if not isinstance(entries, dict) or not entries:
        entries = _rebuild_entries(archive_dir)
    entries[key] = {"pealkiri": title, "muudatusi": len(agg["items"]),
                    "asutusi": len(agg["asutused"]), "peatatud": agg["paused"]}
    _atomic_write(index_path,
                  json.dumps({"perioodid": entries}, ensure_ascii=False, indent=1) + "\n")
    # Inimloetav indeks
    lines = ["# Kokkuvõtete arhiiv", "",
             "Iga nädala, kuu ja aasta kokkuvõte eraldi failina.", "",
             "| Periood | Muudatusi | Asutusi | Fail |", "|---|---:|---:|---|"]
    for k in sorted(entries, reverse=True):
        e = entries[k]
        lines.append("| %s | %d | %d | [%s.md](%s.md) |" % (
            k, e.get("muudatusi", 0), e.get("asutusi", 0), k, k))
    lines += ["", "_Uuendatud: `%s`_" % datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), ""]
    _atomic_write(os.path.join(archive_dir, "README.md"), "\n".join(lines))


def _read_runs(path: str) -> list[dict]:
    runs: list[dict] = []
    if not path or not os.path.isfile(path):
        return runs
    with open(path, encoding="utf-8") as fh:
        for raw in fh:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) < 6:
                continue
            try:
                runs.append({
                    "iso": parts[0],
                    "status": parts[1],
                    "dur": int(parts[2] or 0),
                    "success": int(parts[3] or 0),
                    "total": int(parts[4] or 0),
                    "pct": int(parts[5] or 0),
                })
            except ValueError:
                continue
    return runs


def main() -> int:
    ap = argparse.ArgumentParser(description="Koosta nädala-, kuu- või aastakokkuvõte.")
    ap.add_argument("--days", type=int, default=7,
                    help="periood päevades: 7 = nädal, 30 = kuu, 365 = aasta")
    ap.add_argument("--history", default="exports/roster-muudatused.json")
    ap.add_argument("--status", default="exports/status.json")
    ap.add_argument("--runs", default="state/archive-history.tsv")
    ap.add_argument("--link-rot", default="exports/link-rot.json")
    ap.add_argument("--dns", default="exports/dns-status.json")
    ap.add_argument("--watchlist-log", default="state/watchlist-log.tsv")
    ap.add_argument("--out", default="exports/weekly-digest.md")
    ap.add_argument("--state", default="",
                    help="eelmise perioodi numbrid (võrdluse jaoks), nt state/weekly-digest-state.json")
    ap.add_argument("--archive-dir", default="",
                    help="perioodi arhiiv, nt digests (kirjutab <perioood>.md + indeksi)")
    ap.add_argument("--skip-if-archived", action="store_true",
                    help="ära kirjuta midagi, kui selle perioodi arhiivifail on juba olemas "
                         "(muudab korduskatse/ajastatud varukäivituse idempotentseks)")
    ap.add_argument("--no-compare", action="store_true",
                    help="ära lisa võrdlust eelmise perioodiga")
    ap.add_argument("--issue-out", default="",
                    help="Issue/Release keha jaoks eraldi fail (suhtelised lingid absoluutseks), nt /tmp/issue.md")
    ap.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", ""),
                    help="GitHubi repo (omanik/nimi) linkide absolutiseerimiseks")
    ap.add_argument("--ref", default=os.environ.get("GITHUB_REF_NAME", "main"),
                    help="haru/ref absoluutsete linkide jaoks (vaikimisi main)")
    args = ap.parse_args()

    now = datetime.now(timezone.utc)

    # Idempotentsus: kui selle perioodi arhiivifail on juba olemas (nt eilne
    # ajastatud jooks õnnestus ja täna jookseb varukatse), ei kirjutata midagi –
    # muidu tekiks iga kord uus commit ja uus Issue.
    if args.skip_if_archived and args.archive_dir:
        _existing = os.path.join(args.archive_dir, period_key(now, args.days) + ".md")
        if os.path.isfile(_existing):
            print("Perioodi kokkuvõte on juba olemas (%s) – midagi ei muudeta." % _existing)
            return 0

    dead_payload = _load_json(args.link_rot)
    dead = dead_payload.get("lingid", []) if isinstance(dead_payload, dict) else []
    start = now - timedelta(days=args.days)
    agg = collect(_load_json(args.history), _load_json(args.status),
                  _read_runs(args.runs), dead, now, args.days,
                  watchlist=read_watchlist_log(args.watchlist_log, start, now),
                  dead_domains=read_dead_domains(args.dns))
    prev = {} if args.no_compare else (_load_json(args.state) if args.state else {})
    text = render(agg, dead, prev=prev)

    if args.out:
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text)

    # Issue / Release keha: suhtelised lingid absoluutseks (vt absolutize_links).
    if args.issue_out:
        os.makedirs(os.path.dirname(args.issue_out) or ".", exist_ok=True)
        with open(args.issue_out, "w", encoding="utf-8") as fh:
            fh.write(absolutize_links(text, args.repo, args.ref))

    # Perioodi arhiiv (iga nädal/kuu oma failina + indeks)
    if args.archive_dir:
        key = period_key(now, args.days)
        title = text.split("\n", 1)[0].lstrip("# ").strip()
        write_archive(args.archive_dir, key, title, text, agg)

    # Järgmise perioodi võrdlusbaas
    if args.state:
        os.makedirs(os.path.dirname(args.state) or ".", exist_ok=True)
        numbers = {
            "periood_lopp_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "muudatusi": len(agg["items"]),
            "asutusi": len(agg["asutused"]),
            "plus": agg["plus"],
            "minus": agg["minus"],
            "runs": agg["runs"],
            "runs_zero": agg["runs_zero"],
            "avg": agg["avg_pct"],
            "watched": agg["watched"],
            "peatatud": agg["paused"],
        }
        with open(args.state, "w", encoding="utf-8") as fh:
            json.dump(numbers, fh, ensure_ascii=False, indent=1)
            fh.write("\n")

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        try:
            with open(summary, "a", encoding="utf-8") as fh:
                fh.write(text + "\n")
        except OSError:
            pass

    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
