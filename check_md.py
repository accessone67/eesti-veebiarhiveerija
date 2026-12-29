#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_md.py — genereeritud Markdown-failide tervisekontroll.

Kontrollib seda, mida silm igapäevaselt ei märka:
  1. **suurus** – GitHub ei renderda enamasti üle ~512 KB Markdown-faile
     (STATUS.md oli kord 499 KB ja piirini jäi 13 KB);
  2. **ankrud** – iga `](#ankur)` link peab vastama mõnele pealkirjale või
     eksplitsiitsele `<a id="…">` / `<a name="…">` ankrule;
  3. **suhtelised lingid** – viidatud fail peab kettal olemas olema
     (püüab kinni nt vale tee pärast faili poolitamist);
  4. **genereerimisaeg** – failis peab olema ISO-UTC ajatempel.

Kasutus:
    python3 check_md.py                       # vaikefailid
    python3 check_md.py STATUS.md arhiiv/*.md # või etteantud failid
"""
from __future__ import annotations

import argparse
import glob
import os
import re

DEFAULT_SIZE_LIMIT = 500 * 1024          # 500 KB (GitHubi piir ~512 KB)
ISO_UTC_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
ANCHOR_ID_RE = re.compile(r'<a\s+(?:id|name)="([^"]+)"')
# NB! `\s+(.*)$` põhjustas SonarCloudi S8786 (superlineaarne tagasipöördumine):
# `\s+` ja `(.*)` võivad mõlemad tühikuid neelata. `(\S.*)$` teeb jaotuse
# üheselt määratuks (pealkirja tekst algab mitte-tühikuga).
HEADING_RE = re.compile(r"^(#{1,6})\s+(\S.*)$")
CODE_FENCE_RE = re.compile(r"^```")


def slugify(text: str) -> str:
    """GitHubi-laadne ankur: väiketähed, kirjavahemärgid maha, tühikud sidekriipsuks."""
    text = text.strip().lower()
    out: list[str] = []
    for ch in text:
        if ch.isalnum() or ch in "-_":
            out.append(ch)
        elif ch == " ":
            out.append("-")
    return "".join(out)


def collect_anchors(text: str) -> set[str]:
    """Kõik ankrud, millele saab lingiga viidata (pealkirjad + eksplitsiitsed)."""
    anchors: set[str] = set()
    in_code = False
    for line in text.splitlines():
        if CODE_FENCE_RE.match(line.strip()):
            in_code = not in_code
            continue
        if in_code:
            continue
        m = HEADING_RE.match(line)
        if m:
            base = slugify(m.group(2))
            anchors.add(base)
            # GitHub lisab kordustele -1, -2 järgud
            for i in range(1, 10):
                anchors.add("%s-%d" % (base, i))
        for a in ANCHOR_ID_RE.findall(line):
            anchors.add(a)
    return anchors


def check_file(path: str, size_limit: int = DEFAULT_SIZE_LIMIT,
               base_dir: str | None = None) -> list[str]:
    """Tagastab probleemide nimekirja (tühi = korras)."""
    problems: list[str] = []
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except OSError as e:
        return ["%s: ei saa avada (%s)" % (path, e)]

    size = len(text.encode("utf-8"))
    if size > size_limit:
        problems.append("%s: %.0f KB > piir %.0f KB (GitHub ei renderda enam)" % (
            path, size / 1024, size_limit / 1024))

    anchors = collect_anchors(text)
    root = base_dir or os.path.dirname(os.path.abspath(path))

    for target in LINK_RE.findall(text):
        if target.startswith("#"):
            name = target[1:]
            if name and name not in anchors:
                problems.append("%s: katkine ankur (#%s)" % (path, name))
        elif target.startswith(("http://", "https://", "mailto:", "data:")):
            continue
        elif target.startswith("//"):
            continue
        else:
            rel = target.split("#", 1)[0]
            if not rel:
                continue
            if not os.path.exists(os.path.join(root, rel)):
                problems.append("%s: lingi siht puudub (%s)" % (path, target))

    if not ISO_UTC_RE.search(text):
        problems.append("%s: genereerimisaeg (ISO UTC) puudub" % path)
    return problems


def default_files() -> list[str]:
    files = ["STATUS.md", "ISIKKOOSEIS-MUUDATUSED.md", "SISUKORD.md",
             "exports/weekly-digest.md"]
    files += sorted(glob.glob("arhiiv/*.md"))
    files += sorted(glob.glob("digests/*.md"))
    # Kuu- ja aastakokkuvõtted (tekivad kuu/aasta töövoogudest).
    files += sorted(glob.glob("exports/monthly-digest.md"))
    files += sorted(glob.glob("exports/yearly-digest.md"))
    return [f for f in files if os.path.exists(f)]


def main() -> int:
    ap = argparse.ArgumentParser(description="Kontrolli genereeritud Markdown-faile.")
    ap.add_argument("files", nargs="*", help="kontrollitavad failid (vaikimisi genereeritud failid)")
    ap.add_argument("--size-limit", type=int, default=DEFAULT_SIZE_LIMIT,
                    help="maksimaalne failisuurus baitides (vaikimisi 500 KB)")
    args = ap.parse_args()

    files = args.files or default_files()
    if not files:
        print("Kontrollitavaid Markdown-faile ei leitud.")
        return 0

    problems: list[str] = []
    for path in files:
        problems += check_file(path, args.size_limit)

    if problems:
        print("Markdown-kontroll: LEITI %d PROBLEEMI:" % len(problems))
        for p in problems[:60]:
            print("  ✗ %s" % p)
        if len(problems) > 60:
            print("  … ja veel %d" % (len(problems) - 60))
        return 1

    total = sum(os.path.getsize(f) for f in files)
    print("Markdown-kontroll OK: %d faili (%.0f KB kokku), kõik ankrud ja lingid korras." % (
        len(files), total / 1024))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
