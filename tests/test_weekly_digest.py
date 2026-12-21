# -*- coding: utf-8 -*-
"""weekly_digest.py ühiktestid."""
import json
import os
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
            {"iso": (NOW - timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ"), "success": 0, "total": 18, "pct": 0},
            {"iso": (NOW - timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ"), "success": 10, "total": 10, "pct": 100},
        ]
        agg = weekly_digest.collect({}, {}, runs, [], NOW, 7)
        self.assertEqual(agg["runs"], 2)
        self.assertEqual(agg["runs_zero"], 1)
        self.assertEqual(agg["runs_ok"], 1)
        self.assertEqual(agg["avg_pct"], 45)          # (90 + 0) / 2

    def test_zero_run_is_flagged(self):
        runs = [{"iso": (NOW - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                 "success": 0, "total": 18, "pct": 0}]
        agg = weekly_digest.collect({}, {}, runs, [], NOW, 7)
        self.assertEqual(agg["runs_zero"], 1)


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
