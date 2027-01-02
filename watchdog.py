#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""watchdog.py — `schedule-watchdog.yml` arvutus- ja hoiatusriba-loogika.

Varem oli see loogika töövoo YAML-i sees inline-Pythonina; nüüd eraldi skript,
et seda saaks ühiktestidega testida (vt `tests/test_watchdog.py`).

Kasutus (schedule-watchdog.yml):
    python3 watchdog.py age     # ajakava seis -> "key=value" read stdout-i
    python3 watchdog.py banner  # STATUS.md hoiatusriba uuendus (env: STALE, AGE_HOURS, ...)

`age` loeb:
    RUNS_JSON          – `gh run list --json ...` väljund (KOHUSTUSLIK; vt schedule-watchdog.yml,
                         mis kirjutab selle runneri privaatsesse $RUNNER_TEMP kataloogi –
                         mitte /tmp, mis on kõigile kirjutatav, SonarCloud S5443)
    GRACE_MINUTES      – armuaeg minutites
    DATA_STALE_HOURS   – andmete vanuse künnis tundides
    state/archive-history.tsv         – viimane edukas lõpetamine
    .github/workflows/archive-snapshot.yml – cron (üks tõeallikas)

`banner` uuendab `STATUS.md`-s hoiatusriba `BANNER_START`/`BANNER_END` vahel.
"""
from __future__ import annotations

import sys


def cmd_age() -> int:
    import datetime
    import json
    import os
    import pathlib
    import re

    now = datetime.datetime.now(datetime.timezone.utc)
    grace_min = int(os.environ["GRACE_MINUTES"])
    data_stale_h = int(os.environ["DATA_STALE_HOURS"])
    active_states = {"queued", "in_progress", "requested", "waiting", "pending"}
    failing = {"failure", "timed_out", "startup_failure", "cancelled"}
    recent_failure_h = 6.0


    def parse(ts):
        if not ts:
            return None
        try:
            return datetime.datetime.strptime(
                ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
        except ValueError:
            return None


    # NB! Varem oli siin vaikeväärtus "/tmp/runs.json" – see on turvarisk
    # (SonarCloud S5443: kõigile kirjutatav kataloog, kuhu ründaja saab
    # faili ette panna). Nüüd on RUNS_JSON kohustuslik ja selle annab ette
    # töövoog, kirjutades privaatsesse $RUNNER_TEMP kataloogi.
    runs_json = os.environ.get("RUNS_JSON", "").strip()
    if not runs_json:
        print("Viga: RUNS_JSON keskkonnamuutuja on määramata (vt schedule-watchdog.yml).",
              file=sys.stderr)
        return 1
    with open(runs_json, encoding="utf-8") as fh:
        runs = json.load(fh)
    created = [t for t in (parse(r.get("createdAt")) for r in runs) if t]
    active = [r for r in runs if r.get("status") in active_states]

    # Viimane LÕPETATUD jooks ja selle tulemus. Värske tõrke korral ei tohi
    # järelevalve igal tunnil uuesti käivitada (muidu tekib tõrketsükkel).
    def _finished_at(r):
        """Jooksu lõpphetk: eelistame updatedAt (lõpetamisaeg), muidu createdAt.

        NB! Varem mõõdeti „värsket tõrget" käivitamisajast (createdAt). Kuna
        arhiveerimisjooks kestab kuni ~5,5 h, oli 6-h piirang tegelikult ainult
        ~1 h pikkune ja tõrketsükkel (nt Waybacki blokeering) kordus iga 6 h.
        """
        t = parse(r.get("updatedAt")) or parse(r.get("createdAt"))
        return t

    completed = [r for r in runs
                 if r.get("status") == "completed" and parse(r.get("createdAt"))]
    last_completed = max(completed, key=lambda r: parse(r.get("createdAt"))) if completed else None
    last_conclusion = (last_completed or {}).get("conclusion") or "-"
    lc_age_h = None
    if last_completed:
        fin = _finished_at(last_completed) or parse(last_completed["createdAt"])
        lc_age_h = (now - fin).total_seconds() / 3600.0
    recent_failure = 1 if (last_conclusion in failing and lc_age_h is not None and lc_age_h < recent_failure_h) else 0

    # Viimane EDUKAS lõpetamine ajaloo failist (uusim rida, sõltumata järjekorrast).
    hist = None
    hist_file = pathlib.Path("state/archive-history.tsv")
    if hist_file.is_file():
        best = None
        for line in hist_file.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line or line.startswith("#"):
                continue
            t = parse(line.split("\t", 1)[0].strip())
            if t and (best is None or t > best):
                best = t
        hist = best

    # Ajakava cron loetakse otse arhiveerimistöövoo failist – nii on see
    # alati sama, mis tegelik ajakava (üks tõeallikas, mitte kolm).
    crons = []
    wf = pathlib.Path(".github/workflows/archive-snapshot.yml")
    if wf.is_file():
        for line in wf.read_text(encoding="utf-8", errors="replace").splitlines():
            m = re.match(r'^\s*-\s*cron:\s*[\'"]([^\'"]+)[\'"]', line)
            if m:
                crons.append(m.group(1))


    def parse_cron(cron):
        parts = cron.split()
        if len(parts) != 5:
            return None, None
        if not re.fullmatch(r"\d+", parts[0]):
            return None, None
        hours = []
        for h in parts[1].split(","):
            if not re.fullmatch(r"\d+", h):
                return None, None
            hours.append(int(h))
        return int(parts[0]), hours


    # Kõik cron-read läbi ja parim (hiliseim) viimane ajahetk. Varem loeti
    # ainult ESIMENE `- cron:` rida ja tundmatu vorm (nt vahemik või */N) lülitas
    # vahelejäänud jooksu tuvastuse vaikselt välja.
    last_slot = None
    parsed_any = False
    for cron in crons:
        minute, hours = parse_cron(cron)
        if minute is None or not hours:
            continue
        parsed_any = True
        base = now.replace(hour=0, minute=0, second=0, microsecond=0)
        cands = []
        for day in (0, -1):
            d = base + datetime.timedelta(days=day)
            for h in hours:
                cands.append(d.replace(hour=h, minute=minute))
        past = [c for c in cands if c <= now]
        if past:
            slot = max(past)
            if last_slot is None or slot > last_slot:
                last_slot = slot
    if crons and not parsed_any:
        print("Hoiatus: archive-snapshot.yml cron'i ei suudetud parsida (%s) – "
              "vahelejäänud ajastatud jooksu tuvastus on välja lülitatud." % ", ".join(crons),
              file=sys.stderr)

    after_grace = False
    has_run_since_slot = False
    if last_slot is not None:
        after_grace = now >= last_slot + datetime.timedelta(minutes=grace_min)
        has_run_since_slot = any(t >= last_slot for t in created)

    # Vahelejäänud ajastatud jooks: ajastatud aeg + armuaeg on möödas ja
    # ühtki jooksu ei ole pärast seda käivitunud.
    missed_slot = 1 if (after_grace and not has_run_since_slot) else 0

    # Viimane tõend tegevusest (käivitus või lõpetamine) – kuvamiseks.
    marks = [t for t in ((max(created) if created else None), hist) if t]
    reference = max(marks) if marks else None
    age_h = None if reference is None else (now - reference).total_seconds() / 3600.0

    # Andmete vanus = aeg viimasest EDUKAST lõpetamisest. See on varukäivituse
    # ja hoiatusriba alus: kui eduka jooksu lõpetamisest on liiga kaua möödas,
    # on arhiiv lugeja jaoks aegunud – isegi kui mõni jooks parasjagu töötab.
    data_age_h = None if hist is None else (now - hist).total_seconds() / 3600.0
    data_stale = 1 if (data_age_h is None or data_age_h > data_stale_h) else 0

    # Dispatch-otsus (ilma active/recent_failure'ta – neid kontrollib samm):
    # vahelejäänud ajastatud jooks VÕI andmed kõvasti aegunud.
    stale = 1 if (missed_slot or data_stale) else 0


    def iso(t):
        return "-" if t is None else t.strftime("%Y-%m-%dT%H:%M:%SZ")


    TZ_EET: datetime.tzinfo
    try:
        from zoneinfo import ZoneInfo
        TZ_EET = ZoneInfo("Europe/Tallinn")
    except Exception:  # pragma: no cover – fallback, kui tzdata puudub
        TZ_EET = datetime.timezone(datetime.timedelta(hours=2))


    def eet(t):
        if t is None:
            return "-"
        return t.astimezone(TZ_EET).strftime("%d.%m.%Y %H:%M %Z")


    values = {
        "stale": str(stale),
        "data_stale": str(data_stale),
        "missed_slot": str(missed_slot),
        "grace_minutes": str(grace_min),
        "data_stale_hours": str(data_stale_h),
        "age_hours": "?" if age_h is None else "%.1f" % age_h,
        "data_age_hours": "?" if data_age_h is None else "%.1f" % data_age_h,
        "active": str(len(active)),
        "last_finished": iso(hist),
        "last_created": iso(max(created) if created else None),
        "last_slot": iso(last_slot),
        "last_finished_eet": eet(hist),
        "last_created_eet": eet(max(created) if created else None),
        "last_slot_eet": eet(last_slot),
        "last_conclusion": last_conclusion,
        "recent_failure": str(recent_failure),
    }
    for k, v in values.items():
        print("%s=%s" % (k, v))


    return 0


def cmd_banner() -> int:
    import os
    import pathlib
    import re
    import sys

    start = os.environ["BANNER_START"]
    end = os.environ["BANNER_END"]
    stale = os.environ.get("STALE") == "1"
    age_h = os.environ.get("AGE_HOURS", "?")
    threshold_h = os.environ.get("THRESHOLD_HOURS", "30")
    last = os.environ.get("LAST_FINISHED", "-")
    dispatched = os.environ.get("DISPATCHED") == "1"
    active = os.environ.get("ACTIVE", "0")
    last_conclusion = os.environ.get("LAST_CONCLUSION", "-")
    repo = os.environ.get("GITHUB_REPOSITORY", "")

    path = pathlib.Path("STATUS.md")
    text = path.read_text(encoding="utf-8")
    if end not in text:
        # Isetervendus: kui lõpumärgis on kadunud (käsitsi muudetud/katkine
        # fail), lisa märgised ise tagasi – muidu ei saaks hoiatusriba enam
        # kunagi kirjutada ja hoiatust ei näidataks kellelegi.
        print("::warning::STATUS.md lõpumärgis puudus – lisan märgised tagasi.")
        lines = text.splitlines()
        insert_at = 1 if lines and lines[0].startswith("#") else 0
        block = [start, end]
        lines[insert_at:insert_at] = block
        text = "\n".join(lines) + ("\n" if text.endswith("\n") else "")
    if start not in text:
        print("::warning::STATUS.md algusmärgis puudus – lisan märgised tagasi.")
        lines = text.splitlines()
        insert_at = 1 if lines and lines[0].startswith("#") else 0
        lines[insert_at:insert_at] = [start, end]
        text = "\n".join(lines) + ("\n" if text.endswith("\n") else "")

    failing = {"failure", "timed_out", "startup_failure"}
    if stale:
        if dispatched:
            action = ("Järelevalvetöövoog käivitas uue jooksu automaatselt; "
                      "andmed uuenevad selle lõppedes (~4-5 h).")
        elif active != "0":
            action = ("Parasjagu on jooks juba käimas või järjekorras; "
                      "andmed uuenevad selle lõppedes (~4-5 h).")
        else:
            action = ("Automaatset korduskäivitust ei tehtud, sest viimane jooks "
                      "lõppes tõrkega – vaata töövoo logi.")
        banner = "\n".join([
            "> [!WARNING]",
            "> **Ajastatud arhiveerimisjooks on vahele jäänud või andmed aegunud.** Viimane edukas "
            "jooks: %s (UTC), vanus ~%s h (künnis %s h). %s" % (last, age_h, threshold_h, action),
            ">",
            "> Vaata [töövoo jooksusid](https://github.com/%s/actions/workflows/archive-snapshot.yml). "
            "Üksikasjad: Issue sildiga `stale-run`." % repo,
            "",
        ])
    elif last_conclusion in failing:
        banner = "\n".join([
            "> [!WARNING]",
            "> **Viimane arhiveerimisjooks ebaõnnestus** (`%s`); viimane edukas jooks: %s (UTC). "
            "Andmed võivad olla aegunud – vaata [töövoo logi](https://github.com/%s/actions/workflows/archive-snapshot.yml)."
            % (last_conclusion, last, repo),
            "",
        ])
    else:
        banner = ""

    def rebuild(_match):
        return start + "\n" + banner + end

    updated = re.sub(re.escape(start) + r".*?" + re.escape(end), rebuild, text, flags=re.S)
    if updated == text:
        print("Hoiatusriba on juba ajakohane.")
        sys.exit(0)
    path.write_text(updated, encoding="utf-8")
    print("Hoiatusriba uuendatud (stale=%s)." % os.environ.get("STALE"))


    return 0


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] not in ("age", "banner"):
        print("Kasutus: watchdog.py {age|banner}", file=sys.stderr)
        return 2
    return cmd_age() if argv[0] == "age" else cmd_banner()


if __name__ == "__main__":
    raise SystemExit(main())
