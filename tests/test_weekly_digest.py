# -*- coding: utf-8 -*-
"""weekly_digest.py ühiktestid."""
import json
import os
import re
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import weekly_digest  # noqa: E402

NOW = datetime(2026, 12, 21, 9, 0, tzinfo=timezone.utc)


def _item(days_ago, **kw):
    dt = NOW - timedelta(days=days_ago)
    row = {
        "id": "x%d" % days_ago,
        "staatus": "muutus",
        "muutus": "koosseis",
        "asutus": "Näidisasutus",
        "isikuid_enne": 100,
        "isikuid_parast": 103,
        "lisandus": 3,
        "lahkus": 0,
        "snapshot_parast_iso": dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "avastatud_utc": dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    row.update(kw)
    return row


class CollectTest(unittest.TestCase):
    def test_only_last_week_included(self):
        history = {"items": [_item(1), _item(3), _item(20)]}
        agg = weekly_digest.collect(history, {"watched_urls": 825}, [], [], NOW, 7)
        self.assertEqual(len(agg["items"]), 2)
        self.assertEqual(agg["watched"], 825)

    def test_sums_deltas_per_org(self):
        history = {"items": [
            _item(1, asutus="A", lisandus=3, lahkus=0),
            _item(2, asutus="A", lisandus=0, lahkus=1, isikuid_enne=103, isikuid_parast=102),
            _item(3, asutus="B", muutus="ametikohad", lisandus=None, lahkus=None),
        ]}
        agg = weekly_digest.collect(history, {}, [], [], NOW, 7)
        self.assertEqual(agg["asutused"]["A"]["n"], 2)
        self.assertEqual(agg["asutused"]["B"]["n"], 1)
        self.assertEqual(agg["plus"], 3)
        self.assertEqual(agg["minus"], 1)

    def test_runs_window_and_averages(self):
        runs = [
            {"iso": (NOW - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ"), "success": 90, "total": 100, "pct": 90},
            {"iso": (NOW - timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ"), "success": 0, "total": 200, "pct": 0},
            {"iso": (NOW - timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ"), "success": 10, "total": 10, "pct": 100},
        ]
        agg = weekly_digest.collect({}, {}, runs, [], NOW, 7)
        self.assertEqual(agg["runs"], 2)
        self.assertEqual(agg["runs_zero"], 1)
        self.assertEqual(agg["runs_ok"], 1)
        # Keskmine arvutatakse AINULT õnnestunud jooksudest: 0% jooks (Waybacki
        # blokeering) ei tohi keskmist alla tirida.
        self.assertEqual(agg["avg_pct"], 90)
        self.assertEqual(agg["runs_zero"], 1)

    def test_zero_run_is_flagged(self):
        runs = [{"iso": (NOW - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                 "success": 0, "total": 200, "pct": 0}]
        agg = weekly_digest.collect({}, {}, runs, [], NOW, 7)
        self.assertEqual(agg["runs_zero"], 1)

    def test_leftover_retry_is_not_a_zero_run(self):
        # Päeva lõpu jääkkordus (nt 8 URL-i 825-st) annab 0/8, kuid see ei ole
        # Waybacki blokeeringuna loetav tõrkejooks.
        runs = [{"iso": (NOW - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                 "success": 0, "total": 8, "pct": 0}]
        agg = weekly_digest.collect({}, {"watched_urls": 825}, runs, [], NOW, 7)
        self.assertEqual(agg["runs_zero"], 0)
        self.assertEqual(agg["runs"], 1)

    def test_zero_run_min_total_threshold(self):
        self.assertEqual(weekly_digest.zero_run_min_total(825), 82)
        self.assertEqual(weekly_digest.zero_run_min_total(0), 25)


class RenderTest(unittest.TestCase):
    def test_render_contains_sections(self):
        agg = weekly_digest.collect(
            {"items": [_item(1, asutus="Viljandi Linnavalitsus")]},
            {"watched_urls": 825}, [], [], NOW, 7)
        md = weekly_digest.render(agg, [{"nimi": "Kadunud", "url": "https://kadunud.ee",
                                         "peatatud_utc": "2026-12-18T10:00:00Z"}])
        self.assertIn("Nädala kokkuvõte", md)
        self.assertIn("Viljandi Linnavalitsus", md)
        self.assertIn("Suurimad muutused", md)
        self.assertIn("Kõige aktiivsemad asutused", md)
        self.assertIn("Peatatud lingid", md)
        self.assertIn("ISIKKOOSEIS-MUUDATUSED.md", md)

    def test_render_without_changes(self):
        agg = weekly_digest.collect({}, {}, [], [], NOW, 7)
        md = weekly_digest.render(agg, [])
        self.assertIn("isikkooseisu muudatusi ei tuvastatud", md)
        self.assertNotIn("Peatatud lingid", md)

    def test_render_marks_sign(self):
        agg = weekly_digest.collect(
            {"items": [_item(1, isikuid_enne=76, isikuid_parast=75, lisandus=0, lahkus=1)]},
            {}, [], [], NOW, 7)
        md = weekly_digest.render(agg, [])
        self.assertIn("76 → 75 (−1)", md)


class AbsolutizeLinksTest(unittest.TestCase):
    """Issue/Release kehas ei tohi olla suhtelisi linke (need annavad 404)."""

    REPO = "accessone67/eesti-veebiarhiveerija"

    def test_relative_link_becomes_absolute(self):
        text = "- Kogu register: [ISIKKOOSEIS-MUUDATUSED.md](../ISIKKOOSEIS-MUUDATUSED.md)"
        out = weekly_digest.absolutize_links(text, self.REPO)
        self.assertIn(
            "](https://github.com/%s/blob/main/ISIKKOOSEIS-MUUDATUSED.md)" % self.REPO, out)
        self.assertNotIn("](../ISIKKOOSEIS-MUUDATUSED.md)", out)

    def test_absolute_and_anchor_links_untouched(self):
        text = ("[a](https://naide.ee/x) [b](#ankur) [c](mailto:x@y.ee)")
        self.assertEqual(weekly_digest.absolutize_links(text, self.REPO), text)

    def test_no_repo_returns_text_unchanged(self):
        text = "[x](../ISIKKOOSEIS-MUUDATUSED.md)"
        self.assertEqual(weekly_digest.absolutize_links(text, ""), text)

    def test_rendered_digest_has_no_broken_relative_links(self):
        agg = weekly_digest.collect({"items": [_item(1)]}, {"watched_urls": 825}, [], [], NOW, 7)
        md = weekly_digest.render(agg, [], site_url="https://accessone67.github.io/eesti-veebiarhiveerija")
        out = weekly_digest.absolutize_links(md, self.REPO)
        # Kõik lingid on kas absoluutsed või ankur-linkingid.
        targets = re.findall(r"\]\(([^)\s]+)\)", out)
        self.assertTrue(targets)
        for t in targets:
            self.assertTrue(t.startswith(("http://", "https://", "#")),
                            "suhteline link jäi alles: %s" % t)


class TimezoneTest(unittest.TestCase):
    def test_summer_time_is_eest(self):
        # Suvel (EEST, UTC+3) peab kellaaeg olema õige – varem oli kõva +02:00.
        summer = datetime(2026, 7, 15, 12, 0, tzinfo=timezone.utc)
        self.assertEqual(weekly_digest._ee(summer), "15.07.2026 15:00")

    def test_winter_time_is_eet(self):
        winter = datetime(2026, 12, 21, 12, 0, tzinfo=timezone.utc)
        self.assertEqual(weekly_digest._ee(winter), "21.12.2026 14:00")

    def test_date_helper(self):
        winter = datetime(2026, 12, 21, 23, 30, tzinfo=timezone.utc)
        self.assertEqual(weekly_digest._ee_date(winter), "22.12.2026")   # üle kesköö Eestis


class CompareTest(unittest.TestCase):
    def test_delta_line_rendered(self):
        agg = weekly_digest.collect({"items": [_item(1)]}, {}, [], [], NOW, 7)
        text = weekly_digest.render(agg, [], prev={"muudatusi": 5})
        self.assertIn("(eelmisel korral 5, −4)", text)

    def test_delta_unchanged(self):
        agg = weekly_digest.collect({"items": [_item(1)]}, {}, [], [], NOW, 7)
        text = weekly_digest.render(agg, [], prev={"muudatusi": 1})
        self.assertIn("(eelmisel korral 1)", text)

    def test_no_prev_no_parentheses(self):
        agg = weekly_digest.collect({"items": [_item(1)]}, {}, [], [], NOW, 7)
        text = weekly_digest.render(agg, [], prev={})
        self.assertNotIn("eelmisel korral", text)


class PeriodArchiveTest(unittest.TestCase):
    def test_period_key_week_and_month(self):
        self.assertEqual(weekly_digest.period_key(NOW, 7), "2026-W52")
        self.assertEqual(weekly_digest.period_key(NOW, 30), "2026-12")

    def test_period_key_year_uses_window_start_year(self):
        # 1.01.2027 jooks, 365 päeva → aken algab 01.01.2026 → digests/2026.md
        jan1 = datetime(2027, 1, 1, 6, 43, tzinfo=timezone.utc)
        self.assertEqual(weekly_digest.period_key(jan1, 365), "2026")
        # NOW = 21.12.2026, 365 päeva → algus 21.12.2025
        self.assertEqual(weekly_digest.period_key(NOW, 365), "2025")

    def test_period_kind_thresholds(self):
        self.assertEqual(weekly_digest.period_kind(7), "week")
        self.assertEqual(weekly_digest.period_kind(30), "month")
        self.assertEqual(weekly_digest.period_kind(365), "year")
        self.assertEqual(weekly_digest.period_kind(weekly_digest.PERIOD_YEAR_DAYS), "year")
        self.assertEqual(weekly_digest.period_kind(weekly_digest.PERIOD_MONTH_DAYS), "month")

    def test_year_digest_title_and_wording(self):
        agg = weekly_digest.collect({}, {}, [], [], NOW, 365)
        md = weekly_digest.render(agg, [])
        self.assertTrue(md.startswith("# Aasta kokkuvõte —"))
        self.assertIn("viimasest aastast", md)
        self.assertIn("Sel aastal isikkooseisu muudatusi ei tuvastatud", md)

    def test_month_digest_title_and_wording(self):
        agg = weekly_digest.collect({}, {}, [], [], NOW, 30)
        md = weekly_digest.render(agg, [])
        self.assertTrue(md.startswith("# Kuu kokkuvõte —"))
        self.assertIn("Sel kuul isikkooseisu muudatusi ei tuvastatud", md)

    def test_write_archive_creates_index(self):
        agg = weekly_digest.collect({"items": [_item(1)]}, {}, [], [], NOW, 7)
        text = weekly_digest.render(agg, [])
        with tempfile.TemporaryDirectory() as d:
            weekly_digest.write_archive(d, "2026-W52", "# Nädal", text, agg)
            weekly_digest.write_archive(d, "2026-W50", "# Eelmine", text, agg)
            weekly_digest.write_archive(d, "2026", "# Aasta", text, agg)
            self.assertTrue(os.path.exists(os.path.join(d, "2026-W52.md")))
            self.assertTrue(os.path.exists(os.path.join(d, "2026.md")))
            with open(os.path.join(d, "README.md"), encoding="utf-8") as fh:
                readme = fh.read()
            self.assertIn("2026-W52", readme)
            self.assertIn("2026-W50", readme)
            self.assertIn("aasta", readme)
            # uuem periood on tabelis eespool
            self.assertLess(readme.index("2026-W52"), readme.index("2026-W50"))


class MainTest(unittest.TestCase):
    def test_main_writes_digest(self):
        with tempfile.TemporaryDirectory() as d:
            hist = os.path.join(d, "h.json")
            with open(hist, "w", encoding="utf-8") as fh:
                json.dump({"items": [_item(1)]}, fh)
            out = os.path.join(d, "digest.md")
            old = sys.argv
            sys.argv = ["weekly_digest.py", "--history", hist,
                        "--status", os.path.join(d, "puudub.json"),
                        "--runs", os.path.join(d, "puudub.tsv"),
                        "--link-rot", os.path.join(d, "puudub.json"),
                        "--out", out]
            try:
                self.assertEqual(weekly_digest.main(), 0)
            finally:
                sys.argv = old
            with open(out, encoding="utf-8") as fh:
                text = fh.read()
            self.assertIn("Nädala kokkuvõte", text)

    def test_skip_if_archived_is_idempotent(self):
        """Kordusjooks (varukatse) ei kirjuta midagi, kui perioodi fail on olemas."""
        with tempfile.TemporaryDirectory() as d:
            arch = os.path.join(d, "digests")
            os.makedirs(arch)
            key = weekly_digest.period_key(datetime.now(timezone.utc), 7)
            with open(os.path.join(arch, key + ".md"), "w", encoding="utf-8") as fh:
                fh.write("# olemas\n")
            out = os.path.join(d, "digest.md")
            old = sys.argv
            sys.argv = ["weekly_digest.py", "--history", os.path.join(d, "puudub.json"),
                        "--status", os.path.join(d, "puudub.json"),
                        "--runs", os.path.join(d, "puudub.tsv"),
                        "--link-rot", os.path.join(d, "puudub.json"),
                        "--out", out, "--archive-dir", arch, "--days", "7",
                        "--skip-if-archived"]
            try:
                self.assertEqual(weekly_digest.main(), 0)
            finally:
                sys.argv = old
            self.assertFalse(os.path.exists(out))

    def test_read_runs_ignores_garbage(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "runs.tsv")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("# iso\tstatus\tdur\tsuccess\ttotal\tpct\tauth\n")
                fh.write("2026-12-20T07:25:12Z\tTäielik\t100\t90\t100\t90\t1\n")
                fh.write("prügi\n")
                fh.write("2026-12-20T08:00:00Z\tTäielik\tx\ty\tz\tw\t1\n")
            runs = weekly_digest._read_runs(path)
            self.assertEqual(len(runs), 1)
            self.assertEqual(runs[0]["pct"], 90)


if __name__ == "__main__":
    unittest.main()
