# -*- coding: utf-8 -*-
"""verify_snapshots.py ühiktestid (käivitamine: python3 -m unittest discover -s tests)."""
import os
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import verify_snapshots as vs


class ParseTsTest(unittest.TestCase):
    def test_valid(self):
        dt = vs._parse_ts("20261217032914")
        self.assertIsNotNone(dt)
        self.assertEqual(dt.strftime("%Y%m%d%H%M%S"), "20261217032914")

    def test_invalid(self):
        self.assertIsNone(vs._parse_ts(""))
        self.assertIsNone(vs._parse_ts("20261217"))
        self.assertIsNone(vs._parse_ts("not-a-timestamp"))


class ReadLastTest(unittest.TestCase):
    def test_read_skips_malformed(self):
        with tempfile.NamedTemporaryFile("w", suffix=".tsv", delete=False) as f:
            f.write("# url<TAB>last_unix_ts<TAB>wayback_ts<TAB>final_url\n")
            f.write("https://a.ee/x\t1797478329\t20261217032914\thttps://a.ee/x\n")
            f.write("https://b.ee/y\t1\tbad\t\n")          # vigane wayback_ts -> vahele
            f.write("# kommentaar\n")
            f.write("https://c.ee/z\t2\t20261216000000\thttps://c.ee/final\n")
            path = f.name
        try:
            entries = vs.read_last(path)
            self.assertEqual(len(entries), 2)
            self.assertEqual(entries[0]["url"], "https://a.ee/x")
            self.assertEqual(entries[0]["wayback_ts"], "20261217032914")
            self.assertEqual(entries[1]["final_url"], "https://c.ee/final")
        finally:
            os.unlink(path)


class CacheTest(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "verify.tsv")
            cache = {
                "https://a.ee/x": {
                    "wayback_ts": "20261217032914",
                    "checked_iso": "2026-12-17T18:00:00Z",
                    "status": "DELETED",
                    "detail": "x",
                }
            }
            vs.save_cache(path, cache)
            loaded = vs.load_cache(path)
            self.assertEqual(loaded["https://a.ee/x"]["status"], "DELETED")
            self.assertEqual(loaded["https://a.ee/x"]["checked_iso"], "2026-12-17T18:00:00Z")


class CdxHasSnapshotTest(unittest.TestCase):
    def test_empty(self):
        with mock.patch.object(vs.detect, "http_get", return_value=b"[]"):
            self.assertFalse(vs.cdx_has_snapshot("https://a.ee", "20261214000000", "20261220000000"))

    def test_present(self):
        body = b'[["urlkey","timestamp"],[":","20261215083324"]]'
        with mock.patch.object(vs.detect, "http_get", return_value=body):
            self.assertTrue(vs.cdx_has_snapshot("https://a.ee", "20261214000000", "20261220000000"))

    def test_http_error(self):
        with mock.patch.object(vs.detect, "http_get", return_value=None):
            self.assertIsNone(vs.cdx_has_snapshot("https://a.ee", "20261214000000", "20261220000000"))

    def test_invalid_json(self):
        with mock.patch.object(vs.detect, "http_get", return_value=b"not-json"):
            self.assertIsNone(vs.cdx_has_snapshot("https://a.ee", "20261214000000", "20261220000000"))


class VerifyOneTest(unittest.TestCase):
    def _entry(self, wb="20261217032914"):
        return {"url": "https://a.ee/x", "wayback_ts": wb, "final_url": "https://a.ee/x"}

    def test_ok(self):
        with mock.patch.object(vs, "cdx_has_snapshot", return_value=True):
            self.assertEqual(vs.verify_one(self._entry(), 3), ("OK", ""))

    def test_deleted(self):
        with mock.patch.object(vs, "cdx_has_snapshot", return_value=False):
            status, detail = vs.verify_one(self._entry(), 3)
            self.assertEqual(status, "DELETED")
            self.assertIn("indeksis", detail)

    def test_error(self):
        with mock.patch.object(vs, "cdx_has_snapshot", return_value=None):
            self.assertEqual(vs.verify_one(self._entry(), 3)[0], "ERROR")


class MainTest(unittest.TestCase):
    def test_main_writes_statuses(self):
        # Kaks URL-i: üks olemas, üks kustutatud. min_age=0, et värskeid ei jäetaks vahele.
        with tempfile.TemporaryDirectory() as d:
            last = os.path.join(d, "last.tsv")
            out = os.path.join(d, "verify.tsv")
            with open(last, "w", encoding="utf-8") as f:
                f.write("# url<TAB>last_unix_ts<TAB>wayback_ts<TAB>final_url\n")
                f.write("https://a.ee/x\t1797478329\t20261217032914\thttps://a.ee/x\n")
                f.write("https://b.ee/y\t1797478329\t20261217032914\thttps://b.ee/y\n")

            def fake(url, timeout, retries=4, delay=4.0, limiter=None, budget=90.0):
                if "a.ee" in url:
                    return b'[["urlkey","timestamp"],["a","20261215083324"]]'
                return b"[]"

            with mock.patch.object(vs.detect, "http_get", side_effect=fake), \
                 mock.patch.object(vs, "time") as t, \
                 mock.patch.object(sys, "argv", [
                     "verify_snapshots.py",
                     "--last", last, "--out", out,
                     "--min-age", "0", "--tol-days", "3", "--delay", "0"]):
                rc = vs.main()
                self.assertEqual(rc, 0)

            cache = vs.load_cache(out)
            self.assertEqual(cache["https://a.ee/x"]["status"], "OK")
            self.assertEqual(cache["https://b.ee/y"]["status"], "DELETED")


if __name__ == "__main__":
    unittest.main()
