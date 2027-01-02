# -*- coding: utf-8 -*-
"""watchdog.py ühiktestid (ajakava järelevalve arvutus ja hoiatusriba)."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import watchdog  # noqa: E402

BANNER_START = "<!-- ALGUS: ajakava hoiatus -->"
BANNER_END = "<!-- LÕPP: ajakava hoiatus -->"


def _iso(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


class AgeTest(unittest.TestCase):
    def setUp(self):
        self._cwd = os.getcwd()
        self._tmp = tempfile.TemporaryDirectory()
        os.chdir(self._tmp.name)
        os.makedirs(".github/workflows", exist_ok=True)
        os.makedirs("state", exist_ok=True)
        with open(".github/workflows/archive-snapshot.yml", "w", encoding="utf-8") as fh:
            fh.write("on:\n  schedule:\n    - cron: '41 1,9,17 * * *'\n")
        now = datetime.now(timezone.utc)
        with open("state/archive-history.tsv", "w", encoding="utf-8") as fh:
            fh.write("# iso_utc<TAB>status<TAB>dur_sec<TAB>success<TAB>total<TAB>pct<TAB>auth\n")
            fh.write("%s\tTäielik\t100\t10\t10\t100\t1\n" % _iso(now - timedelta(hours=1)))
        self.runs_path = os.path.join(self._tmp.name, "runs.json")
        self._now = now

    def tearDown(self):
        os.chdir(self._cwd)
        self._tmp.cleanup()

    def _write_runs(self, runs):
        with open(self.runs_path, "w", encoding="utf-8") as fh:
            json.dump(runs, fh)

    def _run_age(self, **env):
        e = dict(os.environ)
        e.update({"GRACE_MINUTES": "120", "DATA_STALE_HOURS": "30",
                  "RUNS_JSON": self.runs_path})
        e.update(env)
        buf = io.StringIO()
        old = dict(os.environ)
        try:
            os.environ.update(e)
            with contextlib.redirect_stdout(buf):
                rc = watchdog.cmd_age()
        finally:
            os.environ.clear()
            os.environ.update(old)
        self.assertEqual(rc, 0)
        vals = {}
        for line in buf.getvalue().splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                vals[k] = v
        return vals

    def test_fresh_data_and_successful_run(self):
        self._write_runs([{
            "status": "completed", "conclusion": "success",
            "createdAt": _iso(self._now - timedelta(minutes=30)),
        }])
        vals = self._run_age()
        self.assertEqual(vals["data_stale"], "0")
        self.assertEqual(vals["stale"], "0")
        self.assertEqual(vals["active"], "0")
        self.assertEqual(vals["last_conclusion"], "success")

    def test_active_runs_counted(self):
        self._write_runs([
            {"status": "in_progress", "conclusion": None,
             "createdAt": _iso(self._now - timedelta(minutes=10))},
            {"status": "queued", "conclusion": None,
             "createdAt": _iso(self._now - timedelta(minutes=5))},
        ])
        vals = self._run_age()
        self.assertEqual(vals["active"], "2")

    def test_old_data_marks_stale(self):
        old = self._now - timedelta(hours=40)
        with open("state/archive-history.tsv", "w", encoding="utf-8") as fh:
            fh.write("%s\tTäielik\t100\t10\t10\t100\t1\n" % _iso(old))
        self._write_runs([{
            "status": "completed", "conclusion": "success",
            "createdAt": _iso(old),
        }])
        vals = self._run_age()
        self.assertEqual(vals["data_stale"], "1")
        self.assertEqual(vals["stale"], "1")

    def test_failing_conclusion_detected(self):
        self._write_runs([{
            "status": "completed", "conclusion": "failure",
            "createdAt": _iso(self._now - timedelta(minutes=20)),
        }])
        vals = self._run_age()
        self.assertEqual(vals["last_conclusion"], "failure")

    def test_missing_runs_json_is_an_error(self):
        # RUNS_JSON on kohustuslik: varem oli vaikeväärtuseks /tmp/runs.json
        # (SonarCloud S5443 – kõigile kirjutatav kataloog).
        e = dict(os.environ)
        e.update({"GRACE_MINUTES": "120", "DATA_STALE_HOURS": "30"})
        e.pop("RUNS_JSON", None)
        buf = io.StringIO()
        err = io.StringIO()
        old = dict(os.environ)
        try:
            os.environ.clear()
            os.environ.update(e)
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
                rc = watchdog.cmd_age()
        finally:
            os.environ.clear()
            os.environ.update(old)
        self.assertEqual(rc, 1)
        self.assertIn("RUNS_JSON", err.getvalue())


class BannerTest(unittest.TestCase):
    def setUp(self):
        self._cwd = os.getcwd()
        self._tmp = tempfile.TemporaryDirectory()
        os.chdir(self._tmp.name)
        with open("STATUS.md", "w", encoding="utf-8") as fh:
            fh.write("# Seis\n\n%s\n%s\n\nLõpp.\n" % (BANNER_START, BANNER_END))
        self._env = dict(os.environ)
        os.environ.update({
            "BANNER_START": BANNER_START, "BANNER_END": BANNER_END,
            "STALE": "1", "AGE_HOURS": "41", "THRESHOLD_HOURS": "30",
            "LAST_FINISHED": "2026-12-20T00:00:00Z", "DISPATCHED": "0",
            "ACTIVE": "0", "LAST_CONCLUSION": "success",
            "GITHUB_REPOSITORY": "accessone67/eesti-veebiarhiveerija",
        })

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self._env)
        os.chdir(self._cwd)
        self._tmp.cleanup()

    def _run_banner(self):
        buf = io.StringIO()
        rc = 0
        with contextlib.redirect_stdout(buf):
            try:
                rc = watchdog.cmd_banner()
            except SystemExit as exc:  # cmd_banner kasutab varajaseks väljumiseks sys.exit(0)
                rc = exc.code if isinstance(exc.code, int) else 0
        self.assertEqual(rc, 0)
        with open("STATUS.md", encoding="utf-8") as fh:
            return fh.read()

    def test_stale_banner_written(self):
        text = self._run_banner()
        self.assertIn("> [!WARNING]", text)
        self.assertIn("vahele jäänud või andmed aegunud", text)

    def test_banner_cleared_when_ok(self):
        os.environ["STALE"] = "0"
        os.environ["LAST_CONCLUSION"] = "success"
        text = self._run_banner()
        self.assertNotIn("> [!WARNING]", text)
        self.assertIn(BANNER_START, text)
        self.assertIn(BANNER_END, text)

    def test_failed_run_banner(self):
        os.environ["STALE"] = "0"
        os.environ["LAST_CONCLUSION"] = "failure"
        text = self._run_banner()
        self.assertIn("> [!WARNING]", text)
        self.assertIn("ebaõnnestus", text)

    def test_missing_markers_are_restored(self):
        # Isetervendus: kui märgised on STATUS.md-st kadunud, lisab watchdog
        # need ise tagasi ja kirjutab hoiatuse (muidu ei näidataks hoiatust).
        with open("STATUS.md", "w", encoding="utf-8") as fh:
            fh.write("# Pealkiri\n\nSisu ilma märgisteta.\n")
        text = self._run_banner()
        self.assertIn(BANNER_START, text)
        self.assertIn(BANNER_END, text)
        self.assertIn("> [!WARNING]", text)
        self.assertIn("Sisu ilma märgisteta.", text)


class MainTest(unittest.TestCase):
    def test_usage_on_unknown_command(self):
        buf = io.StringIO()
        with contextlib.redirect_stderr(buf):
            rc = watchdog.main(["olematu"])
        self.assertEqual(rc, 2)
        self.assertIn("Kasutus", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
