# -*- coding: utf-8 -*-
"""build_api.py ühiktestid (avaandmete API ehitamine)."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import build_api  # noqa: E402


def _snap(**kw):
    row = {
        "nimetus": "Näidisasutus",
        "url": "https://naide.ee/kontakt",
        "final_url": "https://naide.ee/kontakt",
        "kategooria": "Eesti avalik veeb",
        "alarühm": "Riik - Ministeeriumid",
        "olek": "Värskelt salvestatud",
        "ajatempel_eesti": "21.12.2026 05:11 EET",
        "pct": 100,
        "ts": "20261220031953",
    }
    row.update(kw)
    return row


class HelperTest(unittest.TestCase):
    def test_norm_url_strips_www_and_slash(self):
        self.assertEqual(build_api.norm_url("https://www.naide.ee/Kontakt/"),
                         "naide.ee/Kontakt")

    def test_snapshot_ts_extracts_timestamp(self):
        url = "https://web.archive.org/web/20261220031953/https://naide.ee/"
        self.assertEqual(build_api.snapshot_ts(url), "20261220031953")
        self.assertEqual(build_api.snapshot_ts(""), "")

    def test_to_int_tolerates_garbage(self):
        self.assertEqual(build_api._to_int("91"), 91)
        self.assertEqual(build_api._to_int(""), 0)
        self.assertEqual(build_api._to_int(None), 0)


class BuildIndexTest(unittest.TestCase):
    def test_index_is_compact(self):
        idx = build_api.build_index([_snap()])
        self.assertEqual(idx["schema"], "eesti-veebiarhiiv/index")
        self.assertEqual(idx["schema_version"], build_api.SCHEMA_VERSION)
        rec = idx["kirjed"][0]
        # u jäetakse välja, kui see kattub lõpliku URL-iga
        self.assertNotIn("u", rec)
        self.assertEqual(rec["n"], "Näidisasutus")
        # olek on kodeeritud, hierarhia viitega
        self.assertEqual(idx["olekud"][rec["o"]], "Värskelt salvestatud")
        self.assertIsInstance(rec["h"], int)
        self.assertIn("hierarhiad", idx)
        self.assertIn("ts", idx["kirjed"][0])

    def test_index_keeps_different_url(self):
        idx = build_api.build_index([
            _snap(url="https://naide.ee/", final_url="https://naide.ee/et/kontakt")])
        self.assertEqual(idx["kirjed"][0]["u"], "https://naide.ee/")

    def test_index_hierarchy_dedupe(self):
        idx = build_api.build_index([
            _snap(nimetus="A"), _snap(nimetus="B", final_url="https://b.ee")])
        self.assertEqual(len(idx["hierarhiad"]), 1)
        self.assertEqual(idx["kirjed"][0]["h"], idx["kirjed"][1]["h"])

    def test_index_sorted_by_name(self):
        idx = build_api.build_index([
            _snap(nimetus="Zeta", final_url="https://z.ee"),
            _snap(nimetus="Alfa", final_url="https://a.ee")])
        self.assertEqual([r["n"] for r in idx["kirjed"]], ["Alfa", "Zeta"])


class BuildAsutusedTest(unittest.TestCase):
    def test_merges_roster_and_timeline(self):
        roster = {build_api.norm_url("https://naide.ee/kontakt"): {
            "muutusi": 3, "koosseis": 2, "lisandus": 4, "lahkus": 1,
            "viimane_iso": "2026-12-20T16:50:00Z"}}
        timeline = {build_api.norm_url("https://naide.ee/kontakt"): [
            ["2026-12-01T00:00:00Z", 10], ["2026-12-20T00:00:00Z", 13]]}
        out = build_api.build_asutused([_snap()], roster, timeline)
        self.assertEqual(out["schema"], "eesti-veebiarhiiv/asutused")
        self.assertEqual(out["kokku"], 1)
        org = out["asutused"][0]
        self.assertEqual(org["muutusi"], 3)
        self.assertEqual(org["koosseisumuutusi"], 2)
        self.assertEqual(org["koosseis_viimane"], 13)
        self.assertEqual(org["koosseis_muutus"], 3)
        self.assertEqual(org["viimane_muutus"], "2026-12-20T16:50:00Z")
        self.assertEqual(org["koondgrupp"], "Riik")

    def test_no_timeline_no_extra_fields(self):
        out = build_api.build_asutused([_snap()], {}, {})
        org = out["asutused"][0]
        self.assertNotIn("ajajoon", org)
        self.assertEqual(org["muutusi"], 0)


class MainTest(unittest.TestCase):
    def test_main_writes_outputs(self):
        with tempfile.TemporaryDirectory() as d:
            snap = os.path.join(d, "snapshots.csv")
            with open(snap, "w", encoding="utf-8") as fh:
                fh.write("nimetus,url,final_url,kategooria,alarühm,olek,ajatempel_eesti,"
                         "onnestumine_protsent\n")
                fh.write("Näidis,https://naide.ee/kontakt,https://naide.ee/kontakt,"
                         "Eesti avalik veeb,Riik - Ministeeriumid,Värskelt salvestatud,"
                         "21.12.2026 05:11 EET,100\n")
            out_dir = os.path.join(d, "out")
            old = sys.argv
            # NB! --trend-state ja --watchlist-log peavad olema temp-kataloogis:
            # muidu kirjutab test_main_writes_outputs üle reaalse
            # state/archive-trend.tsv (jätab töökataloogi mustaks).
            sys.argv = ["build_api.py", "--snapshots", snap, "--roster",
                        os.path.join(d, "puudub.json"), "--timeline",
                        os.path.join(d, "puudub.json"), "--out-dir", out_dir,
                        "--trend-state", os.path.join(d, "archive-trend.tsv"),
                        "--watchlist-log", os.path.join(d, "watchlist-log.tsv")]
            try:
                self.assertEqual(build_api.main(), 0)
            finally:
                sys.argv = old
            for name in ("index.json", "asutused.json"):
                with open(os.path.join(out_dir, name), encoding="utf-8") as fh:
                    payload = json.load(fh)
                self.assertIn("schema", payload)

    def test_main_without_snapshots_is_noop(self):
        with tempfile.TemporaryDirectory() as d:
            old = sys.argv
            sys.argv = ["build_api.py", "--snapshots", os.path.join(d, "puudub.csv"),
                        "--out-dir", d]
            try:
                self.assertEqual(build_api.main(), 0)
            finally:
                sys.argv = old
            self.assertFalse(os.path.exists(os.path.join(d, "index.json")))


if __name__ == "__main__":
    unittest.main()
