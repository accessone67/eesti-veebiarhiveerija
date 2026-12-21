#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pr_url_check.py — kontrollib pull request'is lisatud URL-e.

Iga lisatud URL-i kohta:
  1. kas vastab (HTTP staatus,ümbersuunamise siht),
  2. kas on juba nimekirjas (duplikaat),
  3. kas Wayback Machine'is on olemasolev koopia.

Tulemus on Markdown-tabel, mille töövoog `pr-url-check.yml` postitab PR-i
kommentaarina. Nii ei pea hooldaja iga uut rida käsitsi üle kontrollima.

Kasutus:
    python3 pr_url_check.py [--base origin/main] [--out comment.md]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import urllib.error
import urllib.request
from urllib.parse import quote

import coverage_report

URL_RE = re.compile(r"^https?://[^\s#]+$")


# ---------------------------------------------------------------------------
# Ohutu git-kutse: kõik dünaamilised väärtused valideeritakse enne subprocess'i
# ---------------------------------------------------------------------------
# SonarCloud reegel pythonsecurity:S8705 („argument injection”) hoiatab, kui
# subprocess'i argumendid tulevad väljastpoolt (CI-s nt PR-i baasharu nimi).
# Kaitse on kahekordne:
#   1. ref-nimi peab vastama kitsale regulaaravaldisele (algab tähe/numbri või
#      punktiga – ei saa alata `-`, seega ei saa olla git-i võti);
#   2. ref teisendatakse enne kasutamist `git rev-parse` + `git merge-base`
#      kaudu 40-kohaliseks SHA-ks (ainult hex) ja edaspidi ei lähe käsule enam
#      mitte mingit kasutaja sisestatud teksti – ainult hex-SHA-sid ja
#      valideeritud failinimesid (pärast `--` eraldajat).
REF_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/~^@{}-]{0,200}$")
SHA_RE = re.compile(r"^[0-9a-f]{7,40}$")
FILE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,64}$")


def _git(args: list[str], cwd: str, timeout: int = 30) -> subprocess.CompletedProcess:
    """Kutsub git-i literaalsete argumentidega (vt ohutusmärkust ülal)."""
    return subprocess.run(
        ["git"] + args, cwd=cwd, capture_output=True, text=True,
        timeout=timeout, check=False)


def safe_files(files: list[str], cwd: str = ".") -> list[str]:
    """Jätab alles ainult turvalised nimekirjafailide nimed (ilma `-` alguseta)."""
    out: list[str] = []
    for name in files:
        name = (name or "").strip()
        if not FILE_RE.match(name):
            continue
        if os.path.exists(os.path.join(cwd, name)) or os.path.exists(name):
            out.append(name)
    return out


def resolve_base(base: str, cwd: str = ".") -> str | None:
    """Valideerib ref-nime ja tagastab ühisbaasi (merge-base) SHA 40-kohalisena.

    Tagastab None, kui ref on vigane või ei lahendu – siis jääb diff tegemata.
    """
    if not REF_RE.match(base or ""):
        return None
    try:
        rev = _git(["rev-parse", "--verify", "--quiet", "--end-of-options",
                    base + "^{commit}"], cwd)
        sha = (rev.stdout or "").strip()
        if not SHA_RE.match(sha):
            return None
        mb = _git(["merge-base", sha, "HEAD"], cwd)
        base_sha = (mb.stdout or "").strip()
        return base_sha if SHA_RE.match(base_sha) else sha
    except (OSError, subprocess.SubprocessError):
        return None


def added_urls(base: str, files: list[str], cwd: str = ".") -> list[str]:
    """Leiab git-diffist lisatud URL-id (ainult nimekirjafailidest)."""
    safe = safe_files(files, cwd)
    base_sha = resolve_base(base, cwd)
    if not safe or base_sha is None:
        return []
    try:
        # Kõik argumendid on kas literaalid, valideeritud hex-SHA või
        # valideeritud failinimed pärast `--` eraldajat.
        diff = _git(["diff", "--unified=0", base_sha, "HEAD", "--"] + safe, cwd)
    except (OSError, subprocess.SubprocessError):
        return []
    out: list[str] = []
    for line in diff.stdout.splitlines():
        if not line.startswith("+") or line.startswith("+++"):
            continue
        raw = line[1:].strip()
        if not raw or raw.startswith("#"):
            continue
        url = raw.split(" # ")[0].strip()
        if URL_RE.match(url) and url not in out:
            out.append(url)
    return out


def existing_urls(files: list[str]) -> dict[str, int]:
    """Praegu nimekirjas olevad URL-id loendurina (duplikaatide tuvastuseks)."""
    counts: dict[str, int] = {}
    for row in coverage_report.parse_lists(files):
        url = row["url"].rstrip("/")
        counts[url] = counts.get(url, 0) + 1
    return counts


def http_check(url: str, timeout: float = 10.0, opener=None) -> tuple[int, str]:
    """Tagastab (HTTP staatus, lõplik URL). Viga -> (0, veateade)."""
    opener = opener or urllib.request.urlopen
    req = urllib.request.Request(url, headers={
        "User-Agent": "Eesti-veebiarhiveerija/1.0 (+PR check)",
        "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
    })
    try:
        with opener(req, timeout=timeout) as resp:
            return int(getattr(resp, "status", 200) or 200), resp.geturl() or url
    except urllib.error.HTTPError as e:
        return int(e.code), url
    except Exception as e:  # võrguviga, DNS, timeout
        return 0, str(e)


def wayback_check(url: str, timeout: float = 10.0, opener=None) -> str:
    """Tagastab Waybacki viimase koopia ajatempli (või tühja stringi)."""
    opener = opener or urllib.request.urlopen
    api = "https://archive.org/wayback/available?url=%s" % quote(url, safe="")
    try:
        with opener(api, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="ignore"))
    except Exception:
        return ""
    snap = ((data or {}).get("archived_snapshots") or {}).get("closest") or {}
    return str(snap.get("timestamp") or "")


def build_report(urls: list[str], counts: dict[str, int], http_fn=http_check,
                 wayback_fn=wayback_check) -> tuple[str, int]:
    """Renderdab Markdown-raporti. Tagastab (raport, probleemide arv)."""
    if not urls:
        return "", 0
    lines = [
        "### Automaatne URL-i kontroll",
        "",
        "Kontrollisin selles PR-is lisatud aadressid. **Probleemid on märgitud ❌/⚠️.**",
        "",
        "| URL | Vastab | Duplikaat | Wayback | Märkus |",
        "|---|---|---|---|---|",
    ]
    problems = 0
    for url in urls[:50]:
        status, final = http_fn(url)
        dup = counts.get(url.rstrip("/"), 0) or counts.get(url, 0)
        ts = wayback_fn(url)
        marks = []
        note = []
        if status == 0:
            marks.append("❌")
            note.append("ei vasta: %s" % final[:60])
            problems += 1
        elif status >= 400:
            marks.append("❌")
            note.append("HTTP %d" % status)
            problems += 1
        else:
            marks.append("✅ %d" % status)
        if final and final.rstrip("/") != url.rstrip("/") and status:
            note.append("suunab → %s" % final)
        if dup > 1:
            marks.append("⚠️ %dx" % dup)
            note.append("sama aadress on nimekirjas %d korda" % dup)
            problems += 1
        else:
            marks.append("–")
        marks.append("✅ %s" % ts[:8] if ts else "–")
        lines.append("| <%s> | %s | %s | %s | %s |" % (
            url, marks[0], marks[1], marks[2], "; ".join(note) or "–"))
    if len(urls) > 50:
        lines.append("")
        lines.append("_Kontrollitud ainult esimesed 50 URL-i (%d kokku)._-i" % len(urls))
    lines += [
        "",
        ("**Kokku: %d kontrollitud, %d märkust.**" % (len(urls[:50]), problems))
        if problems else "**Kõik kontrollitud aadressid on korras.**",
    ]
    return "\n".join(lines), problems


def main() -> int:
    ap = argparse.ArgumentParser(description="Kontrolli PR-is lisatud URL-e.")
    ap.add_argument("--base", default="origin/main")
    ap.add_argument("--files", default="master.txt community.txt")
    ap.add_argument("--out", default="")
    ap.add_argument("--github-output", default="")
    args = ap.parse_args()

    files = args.files.split()
    urls = added_urls(args.base, files)
    report, problems = build_report(urls, existing_urls(files))
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(report + "\n")
    if args.github_output:
        with open(args.github_output, "a", encoding="utf-8") as fh:
            fh.write("urls=%d\nproblems=%d\n" % (len(urls), problems))
    print(report or "Ühtegi lisatud URL-i ei leitud.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
