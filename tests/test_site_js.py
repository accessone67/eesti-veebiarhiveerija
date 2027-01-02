# -*- coding: utf-8 -*-
"""site/index.html puhta JavaScripti funktsioonide testid (käivitatakse Node'iga).

Veebivaate loogika (URL-i normaliseerimine, CSV parsija ja master.txt hierarhia
parsija) on kirjutatud inline-JS-ina failis site/index.html. Testid ekstraktida
need funktsioonid ja kontrollivad neid Node'i abil.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site", "index.html")


def _extract_js() -> str:
    with open(SITE, encoding="utf-8") as fh:
        html = fh.read()
    m = re.search(r"<script>\n(.*)\n</script>", html, re.S)
    assert m, "site/index.html ei sisalda <script> plokki"
    return m.group(1)


def _extract_function(js: str, name: str) -> str:
    """Leiab `function name(...) { ... }` ja tagastab selle (sulgude tasakaaluga)."""
    start = js.index("function %s(" % name)
    i = js.index("{", start)
    depth = 0
    for j in range(i, len(js)):
        if js[j] == "{":
            depth += 1
        elif js[j] == "}":
            depth -= 1
            if depth == 0:
                return js[start:j + 1]
    raise AssertionError("Funktsiooni %s lõppu ei leitud" % name)


@unittest.skipUnless(shutil.which("node"), "node ei ole PATH-is")
class SiteJsTest(unittest.TestCase):
    FUNCS = ["normUrl", "parseCSV", "parseHierarchy"]

    @classmethod
    def setUpClass(cls):
        js = _extract_js()
        cls.func_src = "\n".join(_extract_function(js, f) for f in cls.FUNCS)

    def _run_node(self, assertions: str) -> str:
        script = (
            self.func_src +
            "\n\nfunction eq(a, b, msg) { if (a !== b) { console.error('FAIL ' + msg + ': ' + JSON.stringify(a) + ' != ' + JSON.stringify(b)); process.exit(1); } }\n" +
            assertions +
            "\nconsole.log('JS OK');\n"
        )
        proc = subprocess.run(["node", "-e", script], capture_output=True, text=True, timeout=30)
        if proc.returncode != 0:
            self.fail("Node tõrge:\n" + (proc.stderr or proc.stdout))
        return proc.stdout

    def test_norm_url_www_case_trailing(self):
        self._run_node('eq(normUrl("https://www.NAIDE.ee/kontakt/"), "https://naide.ee/kontakt", "www+case+trailing");')

    def test_norm_url_strips_query(self):
        self._run_node('eq(normUrl("https://naide.ee/kontakt?otsing=x"), "https://naide.ee/kontakt", "query");')

    def test_norm_url_removes_default_port(self):
        self._run_node('eq(normUrl("http://naide.ee:80/"), "http://naide.ee", "port");')

    def test_parse_csv_plain(self):
        self._run_node(
            'eq(JSON.stringify(parseCSV("a,b,c\\n1,2,3\\n")), JSON.stringify([["a","b","c"],["1","2","3"]]), "csv plain");')

    def test_parse_csv_quoted_comma(self):
        self._run_node(
            'eq(JSON.stringify(parseCSV(\'a,"b,c",d\\n\')), JSON.stringify([["a","b,c","d"]]), "csv quoted");')

    def test_parse_hierarchy_paths_and_order(self):
        text = (
            "# ===== Eesti avalik veeb =====\n"
            "\n"
            "# Riik - Ministeeriumid\n"
            "https://www.sm.ee/kontakt # Siseministeerium\n"
            "# Maakonnad - Tartumaa - Linnad - Tartu - Kohtud\n"
            "https://www.kohus.ee/tartu-maakohus # Tartu Maakohus\n"
        )
        self._run_node(
            'var h = parseHierarchy(%s, false);'
            'eq(h.nameMap["Siseministeerium"].path[0], "Riik", "path0");'
            'eq(h.nameMap["Siseministeerium"].path[1], "Ministeeriumid", "path1");'
            'eq(h.nameMap["Tartu Maakohus"].path.join("|"), "Maakonnad|Tartumaa|Linnad|Tartu|Kohtud", "maakond path");'
            'eq(h.map[normUrl("https://www.sm.ee/kontakt")].order, 0, "order 0");' % json.dumps(text))


@unittest.skipUnless(shutil.which("node"), "node ei ole PATH-is")
class ParseRssLinkTest(unittest.TestCase):
    """RSS-varuvariandi link peab andma päris originaal-URL-i, mitte Waybacki oma."""

    def test_wayback_link_is_stripped(self):
        import subprocess
        with open(SITE, encoding="utf-8") as fh:
            html = fh.read()
        i = html.index("function parseRSS(")
        j = html.index("function parseAtom(")
        js = html[i:j]
        assert "/web/\\d+/" in js or "\\/web\\/" in js
        # Kontrollime regex'i otse (DOMParser puudub node'is)
        script = (
            'var link = "https://web.archive.org/web/20270102030000/https://a.ee/kontakt";'
            'var wm = /\\/web\\/\\d+\\/(https?:\\/\\/.*)$/.exec(link);'
            'console.log(wm ? wm[1] : link);'
        )
        proc = subprocess.run(["node", "-e", script], capture_output=True, text=True, timeout=30)
        self.assertEqual(proc.stdout.strip(), "https://a.ee/kontakt")


@unittest.skipUnless(shutil.which("node"), "node ei ole PATH-is")
class OrgSlugTest(unittest.TestCase):
    """Asutuse slug peab olema unikaalne ka korduvate nimede korral."""

    @classmethod
    def setUpClass(cls):
        js = _extract_js()
        names = ["normUrl", "slugify", "shortHash", "orgSlug"]
        cls.func_src = "\n".join(_extract_function(js, f) for f in names)

    def test_slugify_unchanged(self):
        out = self._node('console.log(slugify("Tartu Maakohus"));')
        self.assertEqual(out.strip(), "tartu-maakohus")

    def test_colliding_names_get_distinct_slugs(self):
        out = self._node(
            'slugCollisions = { "komando": 1 };'
            'var a = orgSlug("Komando", "https://a.ee/komando-1");'
            'var b = orgSlug("Komando", "https://b.ee/komando-2");'
            'console.log(a + " " + b);')
        a, b = out.split()
        self.assertNotEqual(a, b)
        self.assertTrue(a.startswith("komando-"))
        self.assertTrue(b.startswith("komando-"))

    def test_unique_names_keep_plain_slug(self):
        out = self._node(
            'slugCollisions = {};'
            'console.log(orgSlug("Riigikohus", "https://www.riigikohus.ee/"));')
        self.assertEqual(out.strip(), "riigikohus")

    def test_same_name_same_url_same_slug(self):
        out = self._node(
            'slugCollisions = { "komando": 1 };'
            'console.log(orgSlug("Komando", "https://a.ee/x") === orgSlug("Komando", "https://www.a.ee/x") ? "same" : "diff");')
        self.assertEqual(out.strip(), "same")

    def _node(self, body: str) -> str:
        script = ("var slugCollisions = null;\n" + self.func_src + "\n" + body)
        proc = subprocess.run(["node", "-e", script], capture_output=True, text=True, timeout=30)
        if proc.returncode != 0:
            self.fail("Node tõrge:\n" + (proc.stderr or proc.stdout))
        return proc.stdout


@unittest.skipUnless(shutil.which("node"), "node ei ole PATH-is")
class KontrolliRosterHashTest(unittest.TestCase):
    """kontrolli.html normaliseerib nimesid TÄPSELT nagu roster_extract.py."""

    @staticmethod
    def _extract_norm() -> str:
        with open(os.path.join(ROOT, "site", "kontrolli.html"), encoding="utf-8") as fh:
            html = fh.read()
        m = re.search(r"function normName\(s\) \{.*?\n  \}", html, re.S)
        assert m, "kontrolli.html: normName puudub"
        return m.group(0)

    def test_matches_python_norm_name(self):
        import roster_extract
        samples = [
            "Mari Maasikas", "  jaan   TAMM ", "Jüri-Üllar Käo",
            "Tõnu (Keskus), juht", "A.B.C. Mees", "„Juhataja” asetäitja",
            "Sidekriips-vahel", "Mitmik  tühik  sees",
        ]
        js = self._extract_norm()
        script = (js + "\nvar out = " + json.dumps(samples) +
                  ".map(normName); console.log(JSON.stringify(out));")
        proc = subprocess.run(["node", "-e", script], capture_output=True, text=True, timeout=30)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        got = json.loads(proc.stdout)
        want = [roster_extract.norm_name(x) for x in samples]
        self.assertEqual(got, want)


if __name__ == "__main__":
    unittest.main()
