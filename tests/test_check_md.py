# -*- coding: utf-8 -*-
"""check_md.py ühiktestid (genereeritud Markdowni tervisekontroll)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import check_md  # noqa: E402

TS = "_Genereeritud: `2026-12-21T09:00:00Z`_"


def _write(dirpath: str, name: str, text: str) -> str:
    path = os.path.join(dirpath, name)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return path


class SlugTest(unittest.TestCase):
    def test_slug_basic(self):
        self.assertEqual(check_md.slugify("Kogu arhiiv valdkondade kaupa"),
                         "kogu-arhiiv-valdkondade-kaupa")

    def test_slug_keeps_estonian_letters(self):
        # GitHub hoiab täpitähed ankrus alles
        self.assertEqual(check_md.slugify("Tähelepanu – mida tasub vaadata"),
                         "tähelepanu--mida-tasub-vaadata")


class AnchorTest(unittest.TestCase):
    def test_collects_headings_and_explicit_ids(self):
        text = "# Pealkiri\n\n## Osa kaks\n\n<a id=\"tahelepanu\"></a>\n<a name=\"vana-ankur\"></a>\n"
        anchors = check_md.collect_anchors(text)
        self.assertIn("pealkiri", anchors)
        self.assertIn("osa-kaks", anchors)
        self.assertIn("tahelepanu", anchors)
        self.assertIn("vana-ankur", anchors)

    def test_ignores_headings_inside_code_fence(self):
        text = "## Päris\n\n```\n## Mitte pealkiri\n```\n"
        anchors = check_md.collect_anchors(text)
        self.assertIn("päris", anchors)
        self.assertNotIn("mitte-pealkiri", anchors)


class CheckFileTest(unittest.TestCase):
    def test_valid_file_passes(self):
        with tempfile.TemporaryDirectory() as d:
            path = _write(d, "ok.md", "# Pealkiri\n\n[Sisukord](#pealkiri)\n\n" + TS + "\n")
            self.assertEqual(check_md.check_file(path), [])

    def test_broken_anchor_detected(self):
        with tempfile.TemporaryDirectory() as d:
            path = _write(d, "bad.md", "# Pealkiri\n\n[Link](#olematu)\n\n" + TS + "\n")
            problems = check_md.check_file(path)
            self.assertTrue(any("katkine ankur" in p for p in problems))

    def test_missing_relative_file_detected(self):
        with tempfile.TemporaryDirectory() as d:
            path = _write(d, "bad.md", "# P\n\n[Fail](puudub.md)\n\n" + TS + "\n")
            problems = check_md.check_file(path)
            self.assertTrue(any("lingi siht puudub" in p for p in problems))

    def test_existing_relative_file_ok(self):
        with tempfile.TemporaryDirectory() as d:
            _write(d, "olemas.md", "# Olemas\n")
            path = _write(d, "ok.md", "# P\n\n[Fail](olemas.md)\n\n" + TS + "\n")
            self.assertEqual(check_md.check_file(path), [])

    def test_external_links_ignored(self):
        with tempfile.TemporaryDirectory() as d:
            path = _write(d, "ok.md", "# P\n\n[Väline](https://naide.ee/x) · [Hüppab](https://x.ee#y)\n\n" + TS + "\n")
            self.assertEqual(check_md.check_file(path), [])

    def test_missing_timestamp_detected(self):
        with tempfile.TemporaryDirectory() as d:
            path = _write(d, "bad.md", "# Pealkiri\n\nilma ajatemplita\n")
            problems = check_md.check_file(path)
            self.assertTrue(any("genereerimisaeg" in p for p in problems))

    def test_oversize_detected(self):
        with tempfile.TemporaryDirectory() as d:
            path = _write(d, "big.md", "# P\n\n" + ("rida\n" * 500) + "\n" + TS + "\n")
            problems = check_md.check_file(path, size_limit=1024)
            self.assertTrue(any("piir" in p for p in problems))

    def test_missing_file_reported(self):
        problems = check_md.check_file("/tmp/ei-ole-olemas-12345.md")
        self.assertTrue(any("ei saa avada" in p for p in problems))

    def test_relative_links_resolved_from_file_dir(self):
        # Lingid lahendatakse faili enda kataloogist (nt arhiiv/*.md -> ../STATUS.md)
        with tempfile.TemporaryDirectory() as d:
            sub = os.path.join(d, "arhiiv")
            os.makedirs(sub)
            _write(d, "STATUS.md", "# Seis\n")
            path = _write(sub, "osa.md", "# Osa\n\n[Tagasi](../STATUS.md)\n\n" + TS + "\n")
            self.assertEqual(check_md.check_file(path), [])


class MainTest(unittest.TestCase):
    def test_main_exit_codes(self):
        with tempfile.TemporaryDirectory() as d:
            good = _write(d, "good.md", "# P\n\n" + TS + "\n")
            bad = _write(d, "bad.md", "# P\n\n[#x](#puudub)\n\n" + TS + "\n")
            old = sys.argv
            try:
                sys.argv = ["check_md.py", good]
                self.assertEqual(check_md.main(), 0)
                sys.argv = ["check_md.py", bad]
                self.assertEqual(check_md.main(), 1)
            finally:
                sys.argv = old


if __name__ == "__main__":
    unittest.main()
