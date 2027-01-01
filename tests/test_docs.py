# -*- coding: utf-8 -*-
"""Dokumentatsiooni katvuse testid.

Kontrollitakse, et:
  * `SISUKORD.md` (register kõigest genereeritavast) läbib `check_md.py` kontrolli;
  * iga `exports/` fail, `state/` olekufail ja töövoo `.yml` on SISUKORD-is kirjas
    (uus väljund ei jää dokumenteerimata);
  * `README.md` viitab SISUKORD-ile juba alguses ja selle suhtelised lingid kehtivad.
"""
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import check_md  # noqa: E402


class SisukordCoverageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(ROOT, "SISUKORD.md"), encoding="utf-8") as fh:
            cls.text = fh.read()

    def test_sisukord_passes_check_md(self):
        problems = check_md.check_file(os.path.join(ROOT, "SISUKORD.md"))
        self.assertEqual(problems, [])

    def test_every_export_is_documented(self):
        exp_dir = os.path.join(ROOT, "exports")
        for name in sorted(os.listdir(exp_dir)):
            if name.startswith("."):
                continue
            self.assertIn(name, self.text,
                          "SISUKORD.md ei maini eksporti exports/%s" % name)

    def test_every_state_file_is_documented(self):
        st_dir = os.path.join(ROOT, "state")
        for name in sorted(os.listdir(st_dir)):
            if name.startswith("."):
                continue
            self.assertIn(name, self.text,
                          "SISUKORD.md ei maini olekufaili state/%s" % name)

    def test_every_workflow_is_documented(self):
        wf_dir = os.path.join(ROOT, ".github", "workflows")
        for name in sorted(os.listdir(wf_dir)):
            if not name.endswith((".yml", ".yaml")):
                continue
            self.assertIn(name, self.text,
                          "SISUKORD.md ei maini töövoogu .github/workflows/%s" % name)


class ReadmeDocsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as fh:
            cls.text = fh.read()

    def test_readme_links_to_sisukord_near_top(self):
        head = "\n".join(self.text.splitlines()[:80])
        self.assertIn("SISUKORD.md", head)

    def test_readme_relative_links_exist(self):
        for m in re.finditer(r"\]\(([^)\s#][^)\s]*)\)", self.text):
            target = m.group(1)
            if target.startswith(("http", "mailto")):
                continue
            path = os.path.join(ROOT, target.split("#")[0])
            self.assertTrue(os.path.exists(path),
                            "README.md katkine suhteline link: %s" % target)


class NoNestedCopiesTest(unittest.TestCase):
    """Regressioonitest: genereeritud kataloogid ei tohi iseendasse pesastuda.

    `cp -a SAVE/exports exports` (olemasolevasse kataloogi) tekitab
    `exports/exports/...` – nii tekkisid 29.-30.12.2026 ahelad
    `exports/exports/...`, `arhiiv/arhiiv/...`, `state/state/...` ja
    exports.zip-i 13-kordne pesastus.
    """

    def test_no_self_nested_dirs(self):
        for name in ("exports", "state", "arhiiv", "digests", "wiki", "schemas"):
            nested = os.path.join(ROOT, name, name)
            self.assertFalse(
                os.path.exists(nested),
                "pesastunud kataloog leitud: %s/%s" % (name, name))


if __name__ == "__main__":
    unittest.main()
