#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
weekly_digest.py — nädala kokkuvõte (exports/weekly-digest.md).

Koostab viimase 7 päeva kohta lühikese, inimloetava kokkuvõtte:
  - mitu isikkooseisu muutust, mitmelt asutuselt, milline saldo;
  - millised olid suurimad muutused;
  - kuidas arhiveerimine töötas (jooksud, õnnestumine);
  - kas mõni link peatati.

Kasutus:
    python3 weekly_digest.py [--days 7] [--out exports/weekly-digest.md]

Väljund: Markdown-fail (prinditakse ka terminali) + GitHub Actionsi
step-summary, kui `GITHUB_STEP_SUMMARY` on seatud.
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timedelta, timezone

EET = timezone(timedelta(hours=2))          # Eesti aeg (talvel UTC+2)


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


def _ee(dt: datetime | None) -> str:
    return dt.astimezone(EET).strftime("%d.%m.%Y %H:%M") if dt else "–"


def _ee_date(dt: datetime | None) -> str:
    return dt.astimezone(EET).strftime("%d.%m.%Y") if dt else "–"


def collect(history: dict, status: dict, runs: list[dict], dead: list[dict] | dict,
            now: datetime, days: int = 7) -> dict:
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
    ok = sum(1 for r in window_runs if r.get("total", 0) > 0 and r.get("success", 0) > 0)
    zero = sum(1 for r in window_runs if r.get("total", 0) > 0 and r.get("success", 0) == 0)
    avg = 0
    if window_runs:
        pcts = [int(r.get("pct") or 0) for r in window_runs if int(r.get("total") or 0) > 0]
        avg = round(sum(pcts) / len(pcts)) if pcts else 0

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
    }


def render(agg: dict, dead: list[dict] | None = None) -> str:
    """Renderdab nädalakokkuvõtte Markdown-ina."""
    dead = dead or []
    start, end = agg["start"], agg["end"]
    items = agg["items"]
    lines = [
        "# Nädala kokkuvõte — %s … %s" % (_ee_date(start), _ee_date(end)),
        "",
        "> Automaatne kokkuvõte Eesti avaliku veebi arhiivi viimasest nädalast.",
        "> Aeg: Eesti aeg (EET/EEST). Alusandmed: `exports/roster-muudatused.json`,",
        "> `exports/status.json`, `state/archive-history.tsv`.",
        "",
        "| Näitaja | Väärtus |",
        "|---|---|",
        "| Isikkooseisu muudatusi | **%d** |" % len(items),
        "| Asutusi, mille koosseis muutus | **%d** |" % len(agg["asutused"]),
        "| Lisandunud / lahkunud isikuid | +%d / −%d |" % (agg["plus"], agg["minus"]),
        "| Arhiveerimisjookse | %d (õnnestunud %d, täielikult ebaõnnestunud %d) |"
        % (agg["runs"], agg["runs_ok"], agg["runs_zero"]),
        "| Keskmine õnnestumine | %d%% |" % agg["avg_pct"],
        "| Jälgitavaid lehti | %d |" % agg["watched"],
        "| Peatatud linke | %d |" % agg["paused"],
        "",
    ]

    if not items:
        lines += ["> Sel nädalal isikkooseisu muudatusi ei tuvastatud.", ""]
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
            lines.append("| %s | **%s** | %s | %d → %d (%s) |" % (
                _ee(dt), it.get("asutus") or it.get("nimetus") or "?",
                "👥 koosseis" if it.get("muutus") == "koosseis" else "📋 ametikohad",
                enne, parast, sign))

        active = sorted(agg["asutused"].items(), key=lambda kv: (-kv[1]["n"], kv[0]))[:5]
        lines += ["", "## Kõige aktiivsemad asutused", "",
                  "| Asutus | Muutusi | + / − |", "|---|---:|---|"]
        for name, rec in active:
            lines.append("| **%s** | %d | +%d / −%d |" % (name, rec["n"], rec["plus"], rec["minus"]))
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
        "- Kogu register: [ISIKKOOSEIS-MUUDATUSED.md](../ISIKKOOSEIS-MUUDATUSED.md)",
        "- RSS: [roster-muudatused.xml](roster-muudatused.xml) · JSON Feed: [feed.json](feed.json)",
        "- Veebivaade: <https://accessone67.github.io/eesti-veebiarhiveerija/>",
        "",
    ]
    return "\n".join(lines)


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
    ap = argparse.ArgumentParser(description="Koosta nädala kokkuvõte.")
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--history", default="exports/roster-muudatused.json")
    ap.add_argument("--status", default="exports/status.json")
    ap.add_argument("--runs", default="state/archive-history.tsv")
    ap.add_argument("--link-rot", default="exports/link-rot.json")
    ap.add_argument("--out", default="exports/weekly-digest.md")
    args = ap.parse_args()

    now = datetime.now(timezone.utc)
    dead_payload = _load_json(args.link_rot)
    dead = dead_payload.get("lingid", []) if isinstance(dead_payload, dict) else []
    agg = collect(_load_json(args.history), _load_json(args.status),
                  _read_runs(args.runs), dead, now, args.days)
    text = render(agg, dead)

    if args.out:
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text)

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
