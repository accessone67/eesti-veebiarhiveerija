# -*- coding: utf-8 -*-
"""Töövoogude loogika regressioonitestid (YAML-i ja archive.sh seadete sisu).

Need on kerged "teksti-kontrollid", mis püüavad kinni konkreetsed varasemad
vead/käitumise regressioonid ilma raskete integratsioonijooksudeta CI-s.
"""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WF_DIR = os.path.join(ROOT, ".github", "workflows")


def _read_workflow(name: str) -> str:
    with open(os.path.join(WF_DIR, name), encoding="utf-8") as fh:
        return fh.read()


class ScheduleWatchdogTest(unittest.TestCase):
    """`stale-run` Issue sulgemine (vt CHANGELOG: active == '0' nõue oli viga)."""

    @classmethod
    def setUpClass(cls):
        cls.text = _read_workflow("schedule-watchdog.yml")

    def test_close_condition_ignores_active_counter(self):
        # Sulgev samm: `if:` rida, kus on data_stale ja last_conclusion.
        lines = [ln for ln in self.text.splitlines()
                 if ln.strip().startswith("if:") and "data_stale" in ln
                 and "last_conclusion" in ln]
        self.assertTrue(lines, "sulgeva sammu `if:` tingimust ei leitud")
        for ln in lines:
            self.assertIn("data_stale == '0'", ln)
            self.assertIn("last_conclusion == 'success'", ln)
            self.assertNotIn("active == '0'", ln,
                             "active == '0' nõue takistab Issue sulgemist (jooksud on pidevalt aktiivsed)")


class ArchiveSnapshotWorkflowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = _read_workflow("archive-snapshot.yml")

    def test_archive_timeout_budget(self):
        self.assertRegex(self.text, r"timeout-minutes:\s*330\b")

    def test_commit_steps_run_on_cancelled(self):
        # Vähemalt kaks committi-sammu (archive + detect) peavad sisaldama cancelled()
        self.assertGreaterEqual(self.text.count("cancelled())"), 2)

    def test_pages_deploy_is_dispatched_after_commit(self):
        self.assertIn("gh workflow run pages.yml", self.text)

    def test_verify_is_separate_job(self):
        self.assertIn("verify-snapshots:", self.text)
        self.assertNotIn("run_snapshot_verify", self.text)


class PagesWorkflowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = _read_workflow("pages.yml")

    def test_triggers_on_generated_outputs(self):
        for needle in ("exports/**", "ISIKKOOSEIS-MUUDATUSED.md", "STATUS.md"):
            self.assertIn(needle, self.text)

    def test_copies_changes_by_day(self):
        self.assertIn("exports/changes-by-day.json", self.text)


class DeadLinksAlertWorkflowTest(unittest.TestCase):
    """`wayback-blocked` loendur peab jätma välja päeva lõpu jääkkordused."""

    @classmethod
    def setUpClass(cls):
        cls.text = _read_workflow("dead-links-alert.yml")

    def test_zero_run_counter_requires_meaningful_attempts(self):
        # Ilma künniseta loeti 0/8 jääkkordused (8 URL-i 825-st) Waybacki
        # blokeeringuks → vale Issue (vt Issue #9).
        self.assertIn("zero_min", self.text)
        self.assertIn("zero_min < 25", self.text)
        self.assertIn('$5+0 >= min', self.text)

    def test_zero_run_counter_has_time_window(self):
        self.assertIn("cutoff", self.text)


class ArchiveScriptDefaultsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(ROOT, "archive.sh"), encoding="utf-8") as fh:
            cls.text = fh.read()

    def test_max_runtime_default_is_18000(self):
        self.assertIn('MAX_RUNTIME="${MAX_RUNTIME:-18000}"', self.text)

    def test_checkpoint_interval_default(self):
        self.assertIn('CHECKPOINT_INTERVAL="${CHECKPOINT_INTERVAL:-1800}"', self.text)

    def test_retry_undoes_previous_counters(self):
        # Taastamiskatse ei tohi sama URL-i kaks korda loendada (vt CHANGELOG).
        self.assertIn("url_stats_undo", self.text)
        m = re.search(r"url_stats_undo \"\$\{url\}\"", self.text)
        self.assertIsNotNone(m)


if __name__ == "__main__":
    unittest.main()
