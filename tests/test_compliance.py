# -*- coding: utf-8 -*-
"""K-anonüümsuse ja julgeolekuüksuste künniste järelevalvetest.

Kontrollib, et ükski avaldatud artefakt ei sisalda alla künnise jäävat
isikute arvu:

  * ``exports/roster-muudatused.json``  – avaldatud muutused (items)
  * sama faili ``hoiatused``            – kahtlased tuvastused (maskitud)
  * ``state/roster-baseline.tsv``       – võrdlusbaas (maskitud väli on tühi)
  * ``state/roster-timeline.tsv``       – ajajoon
  * ``exports/koosseis-ajajoon.json``   – avalik ajajoon

Künnis tuleb lehe alarühmast (``exports/snapshots.csv``): julgeoleku-/
jõustruktuuri üksustel ``SECURITY_MIN_ROSTER`` (15), teistel ``K_ANONYMITY`` (5).
Kui lehte nimekirjas enam ei ole, kasutatakse üldist künnist.

Vt õiguslik analüüs: ``OIGUSLIK-ANALUUS.md`` (ptk 5.2, 5.5, 8 p 10).
"""
import csv
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import detect_isikkooseis as detect  # noqa: E402


def _load_subgroups() -> dict[str, str]:
    """final_url/url -> alarühm (exports/snapshots.csv)."""
    out: dict[str, str] = {}
    path = os.path.join(ROOT, "exports", "snapshots.csv")
    with open(path, encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            ala = row.get("alarühm") or ""
            for key in ("final_url", "url"):
                val = (row.get(key) or "").strip()
                if val:
                    out[val] = ala
    return out


class RosterThresholdTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.subgroups = _load_subgroups()

    def threshold(self, url: str) -> int:
        ala = self.subgroups.get(url or "", "")
        return (detect.SECURITY_MIN_ROSTER if detect.is_security_group(ala)
                else detect.K_ANONYMITY)

    # -- abifunktsioon ----------------------------------------------------
    def assertPubLishable(self, n, thr, where):  # noqa: N802
        if n is None:
            return
        self.assertGreaterEqual(
            int(n), thr,
            "%s: avalikustatud isikute arv %s on alla künnise %d" % (where, n, thr))

    # -- registrid --------------------------------------------------------
    def test_register_items_respect_thresholds(self):
        with open(os.path.join(ROOT, "exports", "roster-muudatused.json"),
                  encoding="utf-8") as fh:
            data = json.load(fh)
        for it in data.get("items", []):
            thr = self.threshold(it.get("final_url") or it.get("url") or "")
            where = "register %s (%s)" % (it.get("asutus"), it.get("id"))
            self.assertPubLishable(it.get("isikuid_enne"), thr, where)
            self.assertPubLishable(it.get("isikuid_parast"), thr, where)

    def test_register_warnings_masked(self):
        with open(os.path.join(ROOT, "exports", "roster-muudatused.json"),
                  encoding="utf-8") as fh:
            data = json.load(fh)
        for url, it in (data.get("hoiatused") or {}).items():
            thr = self.threshold(url)
            where = "hoiatus %s" % url
            for field in ("isikuid_enne", "isikuid_parast"):
                val = it.get(field)
                if isinstance(val, int) and 0 < val < thr:
                    self.fail("%s: %s=%d on alla künnise %d (maskimata)" % (
                        where, field, val, thr))

    def test_baseline_counts_masked(self):
        base = detect.load_baseline(os.path.join(ROOT, "state", "roster-baseline.tsv"))
        self.assertTrue(base, "baasfail peaks olema loetav")
        for url, row in base.items():
            thr = self.threshold(url)
            n = row.get("isikute_arv")
            if n is None:
                continue    # maskitud (alla künnise) – õige
            if int(n) == 0:
                continue    # „isikkooseisu ei tuvastatud”
            self.assertGreaterEqual(
                int(n), thr,
                "baas %s: isikute_arv %s on alla künnise %d" % (url, n, thr))

    def test_timeline_counts_respect_thresholds(self):
        path = os.path.join(ROOT, "state", "roster-timeline.tsv")
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                if not line.strip() or line.startswith("#"):
                    continue
                parts = line.rstrip("\n").split("\t")
                if len(parts) < 3:
                    continue
                url, _ts, n = parts[0], parts[1], parts[2]
                thr = self.threshold(url)
                self.assertGreaterEqual(
                    int(n), thr,
                    "ajajoon %s: arv %s on alla künnise %d" % (url, n, thr))

    def test_public_timeline_json_respect_thresholds(self):
        with open(os.path.join(ROOT, "exports", "koosseis-ajajoon.json"),
                  encoding="utf-8") as fh:
            data = json.load(fh)
        for asutus in data.get("asutused", []):
            url = asutus.get("url") or ""
            thr = self.threshold(url)
            for pt in asutus.get("punktid", []):
                if len(pt) < 2:
                    continue
                self.assertGreaterEqual(
                    int(pt[1]), thr,
                    "koosseis-ajajoon %s: arv %s on alla künnise %d" % (url, pt[1], thr))

    def test_digests_have_no_subthreshold_counts(self):
        """Nädalakokkuvõtete „enne → pärast" veerud ei tohi alla künnise näidata."""
        import glob
        import re
        pat = re.compile(r"\|\s*(\d+)\s*→\s*(\d+)")
        for path in sorted(glob.glob(os.path.join(ROOT, "digests", "*.md"))):
            with open(path, encoding="utf-8") as fh:
                for line in fh:
                    m = pat.search(line)
                    if not m:
                        continue
                    enne, parast = int(m.group(1)), int(m.group(2))
                    self.assertTrue(
                        enne >= detect.K_ANONYMITY and parast >= detect.K_ANONYMITY,
                        "%s: alla K_ANONYMITY olev arv (%s → %s): %s" % (
                            os.path.basename(path), enne, parast, line.strip()[:120]))


class PublishableCountTest(unittest.TestCase):
    def test_masks_below_threshold(self):
        self.assertIsNone(detect.publishable_roster_count(1))
        self.assertIsNone(detect.publishable_roster_count(4))
        self.assertEqual(detect.publishable_roster_count(5), 5)

    def test_zero_stays_zero(self):
        self.assertEqual(detect.publishable_roster_count(0), 0)

    def test_security_threshold(self):
        self.assertIsNone(detect.publishable_roster_count(10, detect.SECURITY_MIN_ROSTER))
        self.assertEqual(detect.publishable_roster_count(15, detect.SECURITY_MIN_ROSTER), 15)

    def test_none_input(self):
        self.assertIsNone(detect.publishable_roster_count(None))


class BaselineMaskingTest(unittest.TestCase):
    def test_baseline_row_masks_small(self):
        fp = {"koosseisu_sha": "k", "ametite_sha": "a", "isikute_arv": 3, "meetod": "tabel"}
        row = detect.baseline_row("https://naide.ee/kontakt", "20260101120000", fp)
        self.assertIsNone(row["isikute_arv"])

    def test_baseline_roundtrip_with_masked(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "baseline.tsv")
            data = {
                "https://vaike.ee/kontakt": detect.baseline_row(
                    "https://vaike.ee/kontakt", "20260101120000",
                    {"koosseisu_sha": "k", "ametite_sha": "a",
                     "isikute_arv": 3, "meetod": "tabel"}),
                "https://suur.ee/kontakt": detect.baseline_row(
                    "https://suur.ee/kontakt", "20260101120000",
                    {"koosseisu_sha": "k", "ametite_sha": "a",
                     "isikute_arv": 42, "meetod": "tabel"}),
            }
            detect.save_baseline(p, data)
            loaded = detect.load_baseline(p)
            self.assertIsNone(loaded["https://vaike.ee/kontakt"]["isikute_arv"])
            self.assertEqual(loaded["https://suur.ee/kontakt"]["isikute_arv"], 42)

    def test_classify_ignores_masked_prev(self):
        cur = {"meetod": "tabel", "isikute_arv": 10,
               "koosseisu_sha": "b", "ametite_sha": "x"}
        prev = {"isikute_arv": None, "koosseisu_sha": "a", "ametite_sha": "x"}
        self.assertIsNone(detect.classify(prev, cur))
