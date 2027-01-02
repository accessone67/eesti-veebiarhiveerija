#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
watchlist_log.py — jälgitavate lehtede nimekirja muudatuste logi.

`master.txt` ja `community.txt` kasvavad ja muutuvad pidevalt, aga kuskilt ei
näe, MILLAL üks leht nimekirja lisandus või sealt eemaldati. See skript peab
olekut (`state/watchlist-state.tsv`) ja kirjutab sündmused logisse
(`state/watchlist-log.tsv`).

Kasutus:
    python3 watchlist_log.py [--lists "master.txt community.txt"]
                             [--state state/watchlist-state.tsv]
                             [--log state/watchlist-log.tsv]

Vorming:
    state  (URL<TAB>lisatud_iso<TAB>nimi)
    log    (iso<TAB>sundmus<TAB>url<TAB>nimi)   sundmus ∈ {lisandus, eemaldus}
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timezone

import coverage_report


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_state(path: str) -> dict[str, dict]:
    out: dict[str, dict] = {}
    if not path or not os.path.isfile(path):
        return out
    with open(path, encoding="utf-8") as fh:
        for raw in fh:
            line = raw.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) < 2:
                continue
            out[parts[0]] = {"lisatud": parts[1], "nimi": parts[2] if len(parts) > 2 else ""}
    return out


def write_state(path: str, state: dict[str, dict]) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write("# URL<TAB>lisatud_iso<TAB>nimi\n")
        for url in sorted(state):
            row = state[url]
            fh.write("%s\t%s\t%s\n" % (url, row.get("lisatud") or "", row.get("nimi") or ""))
    os.replace(tmp, path)


def read_log(path: str) -> list[dict]:
    rows: list[dict] = []
    if not path or not os.path.isfile(path):
        return rows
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
    return rows


def append_log(path: str, entries: list[dict]) -> None:
    if not entries:
        return
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    exists = os.path.isfile(path)
    with open(path, "a", encoding="utf-8") as fh:
        if not exists:
            fh.write("# iso<TAB>sundmus<TAB>url<TAB>nimi\n")
        for e in entries:
            fh.write("%s\t%s\t%s\t%s\n" % (e["iso"], e["sundmus"], e["url"], e.get("nimi") or ""))


def diff_lists(current: dict[str, str], state: dict[str, dict], iso: str) -> tuple[list[dict], dict[str, dict]]:
    """Võrdleb praegust nimekirja olekuga.

    Tagastab (logikirjed, uus olek). Esimesel käivitusel (tühi olek) kirjeid ei
    tekitata – muidu näeks logi välja nagu kogu nimekiri oleks korraga lisatud.
    """
    entries: list[dict] = []
    baseline = bool(state)
    new_state: dict[str, dict] = {}
    for url, name in current.items():
        if url in state:
            new_state[url] = state[url]
        else:
            new_state[url] = {"lisatud": iso, "nimi": name}
            if baseline:
                entries.append({"iso": iso, "sundmus": "lisandus", "url": url, "nimi": name})
    for url, row in state.items():
        if url not in current and baseline:
            entries.append({"iso": iso, "sundmus": "eemaldus", "url": url, "nimi": row.get("nimi") or ""})
    entries.sort(key=lambda e: (e["iso"], e["sundmus"], e["url"]))
    return entries, new_state


def run(lists: list[str], state_path: str, log_path: str, iso: str | None = None) -> list[dict]:
    iso = iso or now_iso()
    current: dict[str, str] = {}
    for row in coverage_report.parse_lists(lists):
        current.setdefault(row["url"], "")
    state = read_state(state_path)
    # Kaitse: tühi või katkine nimekiri ei tohi olekut üle kirjutada. Ilma selleta
    # logiks üks katkine jooks kõik ~825 URL-i „eemaldus"-ena, kirjutaks
    # state/watchlist-state.tsv tühjaks ja kaotaks kõik lisamise ajad jäädavalt.
    if not current:
        print("Hoiatus: nimekiri on tühi või loetamatu – olekut ei muudeta.", file=sys.stderr)
        return []
    if state and len(current) * 2 < len(state):
        print("Hoiatus: nimekiri kahanes %d → %d URL-i (üle poole) – olekut ei muudeta."
              % (len(state), len(current)), file=sys.stderr)
        return []
    entries, new_state = diff_lists(current, state, iso)
    write_state(state_path, new_state)
    append_log(log_path, entries)
    return entries


def main() -> int:
    ap = argparse.ArgumentParser(description="Jälgi nimekirja muudatusi.")
    ap.add_argument("--lists", default="master.txt community.txt")
    ap.add_argument("--state", default="state/watchlist-state.tsv")
    ap.add_argument("--log", default="state/watchlist-log.tsv")
    args = ap.parse_args()

    entries = run(args.lists.split(), args.state, args.log)
    adds = sum(1 for e in entries if e["sundmus"] == "lisandus")
    rems = sum(1 for e in entries if e["sundmus"] == "eemaldus")
    print("Nimekirja muudatused: +%d lisandus, -%d eemaldus" % (adds, rems))
    for e in entries[:20]:
        print("  %s %s %s" % (e["iso"][:10], e["sundmus"], e["url"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
