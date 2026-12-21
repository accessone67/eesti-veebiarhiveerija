# -*- coding: utf-8 -*-
"""roster_extract.py ühiktestid (käivitamine: python3 -m unittest discover -s tests)."""
import hashlib
import os
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import roster_extract


class NormTest(unittest.TestCase):
    def test_nfc_nbsp(self):
        self.assertEqual(roster_extract.nfc("Jüri\u00a0Tamm"), "Jüri Tamm")

    def test_norm_name_lower_and_hyphen(self):
        self.assertEqual(roster_extract.norm_name("  Mari-Liis  Kask "), "mari liis kask")

    def test_norm_name_punktuatsioon(self):
        self.assertEqual(roster_extract.norm_name("Jüri, Tamm"), "jüri tamm")


class CleanNameTest(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(roster_extract.clean_name("Jüri Tamm"), "Jüri Tamm")

    def test_single_token_rejected(self):
        self.assertIsNone(roster_extract.clean_name("Jüri"))

    def test_upper_rejected(self):
        self.assertIsNone(roster_extract.clean_name("TULE KÜLLA"))

    def test_nonname_rejected(self):
        self.assertIsNone(roster_extract.clean_name("Kontakt"))


class ShaTest(unittest.TestCase):
    def test_order_independent(self):
        self.assertEqual(roster_extract.sha(["b", "a"]), roster_extract.sha(["a", "b"]))

    def test_plain_sha256(self):
        with mock.patch.object(roster_extract, "_roster_hmac_key", return_value=None):
            self.assertEqual(roster_extract.sha("x"), hashlib.sha256(b"x").hexdigest())

    def test_hmac_differs_and_stable(self):
        with mock.patch.object(roster_extract, "_roster_hmac_key", return_value=b"salavoti"):
            h1 = roster_extract.sha("x")
            h2 = roster_extract.sha("x")
            self.assertEqual(h1, h2)
            self.assertNotEqual(h1, hashlib.sha256(b"x").hexdigest())


class SlugifyTest(unittest.TestCase):
    def test_slugify(self):
        slug, org, iso = roster_extract.slugify("0001_Riigikohus_20260101120000_abc123.html")
        self.assertEqual(slug, "0001_riigikohus")
        self.assertEqual(org, "Riigikohus")
        self.assertEqual(iso, "2026-01-01T12:00:00Z")


class ExtractTest(unittest.TestCase):
    def test_struct_tier(self):
        raw = ('<div data-employee-name="Jüri Tamm" data-position-name="Spetsialist"></div>'
               '<div data-employee-name="Mari Kask" data-position-name="Analüütik"></div>')
        r = roster_extract.extract_html(raw, "f.html")
        self.assertEqual(r["isikute_arv"], 2)
        self.assertEqual(r["meetod"], "struktuur")
        self.assertTrue(r["koosseisu_sha"])

    def test_table_tier(self):
        raw = ('<table><tr><td>Jüri Tamm</td><td>jüri.tamm@naide.ee</td></tr>'
               '<tr><td>Mari Kask</td><td>+372 5555 5555</td></tr></table>')
        r = roster_extract.extract_html(raw, "f.html")
        self.assertEqual(r["isikute_arv"], 2)
        self.assertEqual(r["meetod"], "tabel")

    def test_empty(self):
        r = roster_extract.extract_html(
            "<html><body><p>Tere tulemast</p></body></html>", "f.html")
        self.assertEqual(r["isikute_arv"], 0)
        self.assertEqual(r["koosseisu_sha"], "")


class ExtractTiersTest(unittest.TestCase):
    def test_json_tier(self):
        raw = '{"name": "Jüri Tamm", "position": "Spetsialist"}'
        out = roster_extract.tier_json(raw)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["nimi"], "Jüri Tamm")
        self.assertEqual(out[0]["amet"], "Spetsialist")

    def test_cards_tier(self):
        raw = ('<div class="contact-card"><h3>Jüri Tamm</h3>'
               '<span class="position">Spetsialist</span></div>')
        out = roster_extract.tier_cards(raw)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["nimi"], "Jüri Tamm")
        self.assertEqual(out[0]["amet"], "Spetsialist")

    def test_email_anchor_tier(self):
        lines = ["Mari Kask", "mari.kask@naide.ee"]
        out = roster_extract.tier_email_anchor(lines)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["nimi"], "Mari Kask")

    def test_rows_tier(self):
        raw = ('<tr><td data-name="Jüri Tamm">'
               '<span class="position">Spetsialist</span></td></tr>')
        out = roster_extract.tier_rows(raw)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["nimi"], "Jüri Tamm")
        self.assertEqual(out[0]["amet"], "Spetsialist")

    def test_ametnik_tier(self):
        # politsei.ee / rescue.ee kontaktilehed: /ametnik/<nimi.slug> lingid.
        raw = ('<strong>teenistujad: </strong>'
               '<div><a href="https://www.politsei.ee/et/kontaktid/.../ametnik/alla.sokolova">Alla Sokolova</a></div>'
               '<div><a href="https://www.politsei.ee/et/kontaktid/.../ametnik/ando.aasma">Ando Aasma</a></div>'
               '<strong>Juht: </strong>'
               '<a href="https://www.rescue.ee/et/kontaktid/.../ametnik/marko.ryy">Marko Rüü</a>')
        out = roster_extract.tier_ametnik(raw)
        self.assertEqual(len(out), 3)
        self.assertEqual(out[0]["nimi"], "Alla Sokolova")
        self.assertEqual(out[0]["amet"], "teenistujad")
        self.assertEqual(out[2]["nimi"], "Marko Rüü")
        self.assertEqual(out[2]["amet"], "Juht")

    def test_ametnik_tier_slug_fallback(self):
        # Ankrutekst puudub – nimi tuletatakse slugist.
        raw = '<a href="https://www.politsei.ee/.../ametnik/alla.sokolova"></a>'
        out = roster_extract.tier_ametnik(raw)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["nimi"], "Alla Sokolova")

    def test_ametnik_tier_multitoken_name(self):
        # Masinloetav /ametnik/ link lubab ka 4–5-osalisi nimesid.
        raw = ('<a href="https://www.politsei.ee/.../ametnik/'
               'manar-marwan-gamil-mohamed.haider">'
               'Manar Marwan Gamil Mohamed Haider</a>')
        out = roster_extract.tier_ametnik(raw)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["nimi"], "Manar Marwan Gamil Mohamed Haider")

    def test_email_anchor_rejects_department_leak(self):
        # Emaili kõrval olev kolmas sõna (osakond) ei tohi nime sisse tulla.
        lines = ["Ave Perve Finants", "ave.perve@naide.ee"]
        out = roster_extract.tier_email_anchor(lines)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["nimi"], "Ave Perve")

    def test_email_anchor_keeps_hyphen_name(self):
        lines = ["Mari-Liis Kask", "mari.liis.kask@naide.ee"]
        out = roster_extract.tier_email_anchor(lines)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["nimi"], "Mari-Liis Kask")

    def test_heuristic_split_name(self):
        lines = ["Katrin", "Koronen", "konsultant"]
        out = roster_extract.tier_heuristic(lines)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["nimi"], "Katrin Koronen")
        self.assertEqual(out[0]["amet"], "konsultant")


class HelperTest(unittest.TestCase):
    def test_looks_org(self):
        self.assertTrue(roster_extract.looks_org("Pärnu Vallavalitsus"))
        self.assertFalse(roster_extract.looks_org("Jüri Tamm"))

    def test_is_title(self):
        self.assertTrue(roster_extract.is_title("konsultant"))
        self.assertFalse(roster_extract.is_title("Jüri Tamm"))

    def test_text_lines(self):
        lines = roster_extract.text_lines("<p>Rida üks</p><p>Rida kaks</p>")
        self.assertIn("Rida üks", lines)
        self.assertIn("Rida kaks", lines)

    def test_deslug(self):
        self.assertEqual(
            roster_extract._deslug("kindralleitnant-andrus-merilo"),
            "Andrus Merilo")

    def test_extract_file(self):
        with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False,
                                         encoding="utf-8") as fh:
            fh.write('<div data-employee-name="Jüri Tamm" data-position-name="Spetsialist"></div>')
            path = fh.name
        try:
            r = roster_extract.extract(path)
            self.assertEqual(r["isikute_arv"], 1)
            self.assertEqual(r["meetod"], "struktuur")
            self.assertTrue(r["koosseisu_sha"])
        finally:
            os.unlink(path)


class MainTest(unittest.TestCase):
    def test_main_cli(self):
        with tempfile.TemporaryDirectory() as d:
            snap = os.path.join(d, "snapshots")
            os.makedirs(snap)
            with open(os.path.join(snap, "0001_Riigikohus_20260101120000_abc.html"),
                      "w", encoding="utf-8") as fh:
                fh.write('<div data-employee-name="Jüri Tamm" data-position-name="Spetsialist"></div>')
            out = os.path.join(d, "roster")
            with mock.patch("sys.argv", ["roster_extract.py", "--dir", snap, "--out", out]):
                rc = roster_extract.main()
            self.assertEqual(rc, 0)
            self.assertTrue(os.path.exists(os.path.join(out, "roster_index.csv")))
            self.assertTrue(os.path.exists(os.path.join(out, "roster_all.jsonl")))


class PageStructureTest(unittest.TestCase):
    def test_counts_only_numbers(self):
        html = ('<html><body><h1>Kontakt</h1>'
                '<p>Mari Kask, mari@naide.ee, +372 5555 1234</p>'
                '<p>Jaan Tamm, jaan@naide.ee</p>'
                '<a href="/x">x</a><a href="/y">y</a>'
                '<img src="a.png"><img src="b.png"><img src="c.png">'
                '</body></html>')
        got = roster_extract.page_structure(html)
        self.assertEqual(got["epost"], 2)
        self.assertEqual(got["telefon"], 1)
        self.assertEqual(got["link"], 2)
        self.assertEqual(got["pilt"], 3)
        self.assertGreaterEqual(got["read"], 3)
        # ainult arvud – mitte ühtegi nime ega aadressi
        for value in got.values():
            self.assertIsInstance(value, int)

    def test_duplicate_emails_and_phones_counted_once(self):
        html = ('<p>a@b.ee</p><p>A@B.EE</p>'
                '<p>+372 5555 1234</p><p>+37255551234</p><p>372 5555 1234</p>')
        got = roster_extract.page_structure(html)
        self.assertEqual(got["epost"], 1)
        self.assertEqual(got["telefon"], 1)

    def test_short_numbers_are_not_phones(self):
        html = "<p>nr 12345</p><p>aasta 2026</p>"
        self.assertEqual(roster_extract.page_structure(html)["telefon"], 0)

    def test_empty_page(self):
        got = roster_extract.page_structure("")
        self.assertEqual(got, {"read": 0, "epost": 0, "telefon": 0, "link": 0, "pilt": 0})


if __name__ == "__main__":
    unittest.main()
