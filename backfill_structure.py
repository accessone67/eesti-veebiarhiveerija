#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
backfill_structure.py — lisab vanematele muudatustele lehe struktuurse vahe.

Uued muudatused saavad struktuurse vahe (read, e-postid, telefonid, lingid,
pildid – AINULT arvud) automaatselt `detect_isikkooseis.py`-lt. Vanematel
kirjetel seda välja ei ole, sest see lisandus hiljem. See skript täidab selle
ajalooliste kirjete jaoks: laeb Wayback Machine'ist mõlemad hetktõmmised ja
loendab struktuursed näitajad.

Privaatsus ja autoriõigus: salvestatakse ja avaldatakse AINULT arvud – ei
teksti, nimesid ega aadresse.

Kasutus:
    python3 backfill_structure.py [--limit 10] [--delay 3.0] [--max-runtime 900]
"""
from __future__ import annotations

import argparse
import json
import os
import time
from datetime import datetime, timezone

import detect_isikkooseis as detect
import roster_extract


def structure_from_url(url: str, timeout: int, delay: float, limiter,
                       fetch=None) -> dict | None:
    """Laeb hetktõmmise ja tagastab struktuursed loendurid (või None)."""
    if not url:
        return None
    fetch = fetch or (lambda u: detect.download_snapshot(u, timeout, delay, limiter))
    raw = fetch(url)
    if raw is None:
        return None
    try:
        text = raw.decode("utf-8", errors="ignore")
    except AttributeError:
        return None
    return roster_extract.page_structure(text)


def fill_item(it: dict, timeout: int, delay: float, limiter,
              fetch=None, structure_fn=None) -> bool:
    """Täidab ühe kirje `muudatused` välja. Tagastab True, kui midagi lisandus."""
    if it.get("staatus") != "muutus" or it.get("muudatused"):
        return False
    enne_url = it.get("snapshot_enne_url") or ""
    parast_url = it.get("snapshot_parast_url") or ""
    if not enne_url or not parast_url:
        return False
    structure_fn = structure_fn or (lambda u: structure_from_url(u, timeout, delay, limiter, fetch))
    a = structure_fn(enne_url)
    b = structure_fn(parast_url)
    if not a or not b:
        return False
    it["muudatused"] = detect.structure_diff({"struktuur": a}, {"struktuur": b})
    return bool(it["muudatused"])


ATTEMPTS_FILE = "state/backfill-structure-attempts.tsv"
MAX_ATTEMPTS = 5


def _item_key(it: dict) -> str:
    return "%s\t%s" % (it.get("snapshot_parast_iso") or "", it.get("final_url") or "")


def load_attempts(path: str) -> dict[str, int]:
    out: dict[str, int] = {}
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.rstrip("\n")
                if not line or line.startswith("#"):
                    continue
                parts = line.split("\t")
                if len(parts) >= 3:
                    key = parts[0] + "\t" + parts[1]
                    try:
                        out[key] = int(parts[2])
                    except ValueError:
                        continue
    except OSError:
        pass
    return out


def save_attempts(path: str, attempts: dict[str, int]) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write("# snapshot_parast_iso<TAB>final_url<TAB>katsed\n")
        for key in sorted(attempts):
            fh.write("%s\t%d\n" % (key, attempts[key]))
    os.replace(tmp, path)


def order_candidates(items: list[dict], attempts: dict[str, int]) -> tuple[list[dict], int]:
    """Järjestab kirjed: vähem proovitud ette, sama arvu juures uuemad ette.

    Katseloendur kaitseb kinni jäämise eest: kui sama kirje ebaõnnestub korduvalt
    (nt Wayback ei anna selle URL-i hetktõmmist), ei tohi ta igavesti järjekorra
    ette jääda ja vanemate kirjete täitmist blokeerida (varem valiti alati
    10 uusimat ja üks vigane kirje peatas kogu täitmise).

    Tagastab (järjestatud kirjed, kõrvale jäetud arv).
    """
    candidates = []
    skipped = 0
    for it in items:
        n = attempts.get(_item_key(it), 0)
        if n >= MAX_ATTEMPTS:
            skipped += 1
            continue
        candidates.append((n, it))
    # Uuemad ette (stabiilne sort), siis vähem proovitud ette.
    candidates.sort(key=lambda pair: str(pair[1].get("snapshot_parast_iso") or ""), reverse=True)
    candidates.sort(key=lambda pair: pair[0])
    return [it for _, it in candidates], skipped


def main() -> int:
    ap = argparse.ArgumentParser(description="Täida vanemate muudatuste struktuurne vahe.")
    ap.add_argument("--json", default="exports/roster-muudatused.json")
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--delay", type=float, default=3.0)
    ap.add_argument("--timeout", type=int, default=20)
    ap.add_argument("--max-runtime", type=int, default=900)
    ap.add_argument("--attempts", default=ATTEMPTS_FILE,
                    help="katseloendur (URL-i kohta), et mitte kinni jääda korduvalt ebaõnnestuvatesse kirjetesse")
    args = ap.parse_args()

    if not os.path.isfile(args.json):
        print("roster-muudatused.json puudub – midagi teha ei ole.")
        return 0
    with open(args.json, encoding="utf-8") as fh:
        history = json.load(fh)

    items = [i for i in history.get("items", [])
             if i.get("staatus") == "muutus" and not i.get("muudatused")
             and i.get("snapshot_enne_url") and i.get("snapshot_parast_url")]

    attempts = load_attempts(args.attempts)
    items, skipped = order_candidates(items, attempts)

    limiter = detect.RateLimiter(args.delay)
    started = time.time()
    done = 0
    for it in items[: args.limit]:
        if time.time() - started > args.max_runtime:
            print("Ajapiirang täis – jätkan järgmisel korral.")
            break
        ok = fill_item(it, args.timeout, args.delay, limiter)
        done += 1 if ok else 0
        key = _item_key(it)
        if ok:
            attempts.pop(key, None)
        else:
            attempts[key] = attempts.get(key, 0) + 1
        print("  %s: %s" % (it.get("asutus") or it.get("final_url"),
                            json.dumps(it.get("muudatused"), ensure_ascii=False) if ok else "–"))

    if args.attempts:
        save_attempts(args.attempts, attempts)

    if done:
        history["generated_at_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        # Kasuta SAMA kirjutajat kui detect_isikkooseis (indent=2): varem kirjutas
        # see koht indent=1-ga, mis tekitas kogu faili ulatuses konflikti ja
        # `git rebase -X theirs` tekstiiline liitmine rikkus JSON-i
        # (27.12.2026 kaotati nii 162 ajaloosõnet – vt detect.load_history).
        detect.save_history(args.json, history)
        # Tuleta väljundid uuesti (need sisaldavad struktuuri rida / veergu).
        _rerender(history)
    print("Struktuurne vahe: täidetud %d / %d kirjel (%d puudus, %d jäetud kõrvale pärast %d katset)." % (
        done, min(args.limit, len(items)), len(items), skipped, MAX_ATTEMPTS))
    return 0


def _rerender(history: dict) -> None:
    """Kirjutab Markdowni, RSS-i, JSON Feedi ja CSV uuesti (sama loogika kui detect.main)."""
    repo = os.environ.get("GITHUB_REPOSITORY", "accessone67/eesti-veebiarhiveerija")
    base = "https://raw.githubusercontent.com/%s/main" % repo
    repo_url = "https://github.com/%s" % repo
    lookup = detect.read_status_lookup("exports/snapshots.csv")
    tracked = 0
    if os.path.isfile("exports/status.json"):
        try:
            with open("exports/status.json", encoding="utf-8") as fh:
                tracked = int(json.load(fh).get("watched_urls") or 0)
        except (OSError, ValueError):
            tracked = 0
    feeds = detect.render_valdkond_feeds(
        history, base + "/exports/roster-muudatused.xml", repo_url, status_lookup=lookup)
    feed_list = [{"nimi": f["nimi"], "url": f["url"], "arv": len(f["kirjed"])}
                 for f in feeds.values()]
    detect._atomic_write_text(
        "ISIKKOOSEIS-MUUDATUSED.md",
        detect.render_md(history, base + "/exports/roster-muudatused.xml",
                         tracked=tracked or 757, repo_url=repo_url, valdkond_feeds=feed_list))
    detect._atomic_write_text(
        "exports/roster-muudatused.xml",
        detect.render_rss(history, base + "/exports/roster-muudatused.xml", repo_url,
                          status_lookup=lookup))
    detect._atomic_write_text(
        "exports/feed.json",
        detect.render_json_feed(history, base + "/exports/feed.json", repo_url,
                                status_lookup=lookup))
    detect._atomic_write_text("exports/roster-muudatused.csv",
                              detect.render_csv(history, status_lookup=lookup))
    for fname, feed in sorted(feeds.items()):
        detect._atomic_write_text(
            os.path.join("exports", fname),
            detect.render_rss(
                {"items": feed["kirjed"], "hoiatused": {},
                 "generated_at_utc": history.get("generated_at_utc") or detect.utc_now()},
                feed["url"], repo_url, status_lookup=lookup,
                channel_title="Eesti avaliku veebi arhiiv – isikkooseisu muudatused – %s" % feed["nimi"],
                channel_desc="Isikkoisu muutuste voog valdkonnale „%s”." % feed["nimi"]))


if __name__ == "__main__":
    raise SystemExit(main())
