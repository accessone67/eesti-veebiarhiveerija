# -*- coding: utf-8 -*-
"""detect_isikkooseis.py ühiktestid (käivitamine: python3 -m unittest discover -s tests)."""
import csv
import gzip
import io
import json
import os
import ssl
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zlib
from datetime import datetime, timedelta, timezone
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import detect_isikkooseis as detect


# ---------------------------------------------------------------------------
# Ajatemplid ja kuupäevad
# ---------------------------------------------------------------------------
class TimeTest(unittest.TestCase):
    def test_parse_utc_z(self):
        self.assertEqual(
            detect.parse_utc("2026-01-01T12:00:00Z"),
            datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc))

    def test_parse_utc_offset(self):
        self.assertEqual(
            detect.parse_utc("2026-01-01T12:00:00+00:00"),
            datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc))

    def test_safe_parse_utc_valid(self):
        self.assertEqual(
            detect.safe_parse_utc("2026-01-01T12:00:00Z"),
            datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc))

    def test_safe_parse_utc_invalid_falls_back(self):
        # Ei tohi kunagi visata – tagastab mõne datetime'i.
        self.assertIsInstance(detect.safe_parse_utc("pole-kuupäev"), datetime)

    def test_ts_to_iso(self):
        self.assertEqual(detect.ts_to_iso("20260101120000"), "2026-01-01T12:00:00Z")

    def test_ts_to_iso_short(self):
        self.assertEqual(detect.ts_to_iso("20260101"), "")

    def test_rfc822_local_uses_eet(self):
        # 02.01.2026 on reede; EET (talveaeg) = UTC+2.
        utc = datetime(2026, 1, 2, 3, 4, 5, tzinfo=timezone.utc)
        self.assertEqual(
            detect.rfc822_local(utc),
            "Fri, 02 Jan 2026 05:04:05 +0200")

    def test_estonian_time(self):
        utc = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        et = detect.estonian_time(utc)
        if detect.TALLINN_TZ is not None:
            self.assertEqual(et, utc.astimezone(detect.TALLINN_TZ))
        else:
            self.assertEqual(et, utc + timedelta(hours=2))

    def test_eet_date_empty(self):
        self.assertEqual(detect._eet_date(""), "")

    def test_eet_date_known(self):
        # Keskpäeval UTC jääb ka EET/EEST samale kuupäevale.
        self.assertEqual(detect._eet_date("2026-01-01T12:00:00Z"), "01.01.2026")


# ---------------------------------------------------------------------------
# Normaliseerimine
# ---------------------------------------------------------------------------
class NormTest(unittest.TestCase):
    def test_norm_strips_accents(self):
        self.assertEqual(detect.norm("Jüri Õunapuu"), "juri ounapuu")

    def test_norm_lower_whitespace(self):
        self.assertEqual(detect.norm("  MARI-LIIS  Kask "), "mari liis kask")


# ---------------------------------------------------------------------------
# Waybacki URL-id
# ---------------------------------------------------------------------------
class WaybackUrlTest(unittest.TestCase):
    def test_wayback_ts_from_url(self):
        self.assertEqual(
            detect.wayback_ts_from_url(
                "https://web.archive.org/web/20260101120000/https://naide.ee"),
            "20260101120000")

    def test_wayback_ts_from_non_wayback(self):
        self.assertEqual(detect.wayback_ts_from_url("https://naide.ee"), "")

    def test_strip_fragment(self):
        self.assertEqual(
            detect.strip_fragment("https://naide.ee#pealkiri"), "https://naide.ee")

    def test_raw_wayback_url(self):
        self.assertEqual(
            detect.raw_wayback_url(
                "https://web.archive.org/web/20260101120000/https://naide.ee"),
            "https://web.archive.org/web/20260101120000id_/https://naide.ee")

    def test_raw_wayback_url_non_wayback(self):
        self.assertEqual(
            detect.raw_wayback_url("https://naide.ee#x"), "https://naide.ee")

    def test_wayback_snapshot_url(self):
        self.assertEqual(
            detect.wayback_snapshot_url("20260101120000", "https://naide.ee"),
            "https://web.archive.org/web/20260101120000/https://naide.ee")


# ---------------------------------------------------------------------------
# Domeenide ignoreerimine
# ---------------------------------------------------------------------------
class IgnoredDomainTest(unittest.TestCase):
    def test_exact(self):
        self.assertTrue(detect.is_ignored_domain("https://eesti.ee/"))

    def test_subdomain(self):
        self.assertTrue(detect.is_ignored_domain("https://www.eesti.ee/"))

    def test_not_ignored(self):
        self.assertFalse(detect.is_ignored_domain("https://naide.ee/"))

    def test_similar_but_not_suffix(self):
        self.assertFalse(detect.is_ignored_domain("https://eesti-ee.naide.ee/"))


# ---------------------------------------------------------------------------
# Sisu dekodeerimine
# ---------------------------------------------------------------------------
class DecodeTest(unittest.TestCase):
    def test_plain(self):
        self.assertEqual(detect._decode_content(b"abc"), b"abc")

    def test_empty(self):
        self.assertEqual(detect._decode_content(b""), b"")

    def test_gzip(self):
        self.assertEqual(detect._decode_content(gzip.compress(b"abc")), b"abc")

    def test_zlib(self):
        self.assertEqual(detect._decode_content(zlib.compress(b"abc")), b"abc")

    def test_bad_gzip_returns_original(self):
        # Gzipi võlumaagia, aga vigane sisu – ei tohi visata.
        self.assertEqual(detect._decode_content(b"\x1f\x8b" + b"junk"), b"\x1f\x8bjunk")


# ---------------------------------------------------------------------------
# Sõrmejälg
# ---------------------------------------------------------------------------
class FingerprintTest(unittest.TestCase):
    def test_struct(self):
        raw = ('<div data-employee-name="Jüri Tamm" data-position-name="Spetsialist"></div>'
               '<div data-employee-name="Mari Kask" data-position-name="Analüütik"></div>').encode()
        fp = detect.fingerprint(raw, "f.html", "")
        self.assertEqual(fp["meetod"], "struktuur")
        self.assertEqual(fp["isikute_arv"], 2)
        self.assertTrue(fp["koosseisu_sha"])
        self.assertTrue(fp["ametite_sha"])
        self.assertIn("jüri tamm", fp["names"])

    def test_empty(self):
        fp = detect.fingerprint(b"<html><body>Tere</body></html>", "f.html", "")
        self.assertEqual(fp["isikute_arv"], 0)
        self.assertEqual(fp["koosseisu_sha"], "")


# ---------------------------------------------------------------------------
# Muutuste klassifitseerimine
# ---------------------------------------------------------------------------
class DiffTest(unittest.TestCase):
    def test_diff_counts(self):
        prev = {"names": {"a", "b"}, "pairs": {"a": "x", "b": "y"}}
        cur = {"names": {"b", "c"}, "pairs": {"b": "y", "c": "z"}}
        self.assertEqual(detect.diff_counts(prev, cur), (1, 1, 0))

    def test_diff_counts_ametikohad(self):
        prev = {"names": {"a"}, "pairs": {"a": "x"}}
        cur = {"names": {"a"}, "pairs": {"a": "y"}}
        self.assertEqual(detect.diff_counts(prev, cur), (0, 0, 1))

    def test_diff_counts_missing_names(self):
        self.assertEqual(detect.diff_counts({}, {}), (None, None, None))


class ClassifyTest(unittest.TestCase):
    def _prev(self, arv, ksha="a", asha="x"):
        return {"isikute_arv": arv, "koosseisu_sha": ksha, "ametite_sha": asha}

    def test_puudub(self):
        self.assertIsNone(detect.classify({}, {"meetod": "puudub", "isikute_arv": 0}))

    def test_liiga_vaike(self):
        cur = {"meetod": "struktuur", "isikute_arv": 2}
        self.assertIsNone(detect.classify(self._prev(2), cur))

    def test_vanast_tuhjast(self):
        cur = {"meetod": "struktuur", "isikute_arv": 5}
        self.assertEqual(detect.classify({"isikute_arv": 0}, cur), "KAHTLANE")

    def test_suur_hype(self):
        cur = {"meetod": "struktuur", "isikute_arv": 20, "koosseisu_sha": "b", "ametite_sha": "x"}
        self.assertEqual(detect.classify(self._prev(10), cur), "KAHTLANE")

    def test_koosseis(self):
        cur = {"meetod": "struktuur", "isikute_arv": 11, "koosseisu_sha": "b", "ametite_sha": "x"}
        self.assertEqual(detect.classify(self._prev(10), cur), "koosseis")

    def test_ametikohad(self):
        cur = {"meetod": "struktuur", "isikute_arv": 10, "koosseisu_sha": "a", "ametite_sha": "y"}
        self.assertEqual(detect.classify(self._prev(10), cur), "ametikohad")

    def test_muutust_pole(self):
        cur = {"meetod": "struktuur", "isikute_arv": 10, "koosseisu_sha": "a", "ametite_sha": "x"}
        self.assertIsNone(detect.classify(self._prev(10), cur))

    def test_k_anonuumsus_parast_alla_lave(self):
        # "pärast" lahter (4) jääb alla K_ANONYMITY=5 – ei võrrelda ega avaldata.
        cur = {"meetod": "struktuur", "isikute_arv": 4, "koosseisu_sha": "b", "ametite_sha": "x"}
        self.assertIsNone(detect.classify(self._prev(10), cur))

    def test_k_anonuumsus_enne_alla_lave(self):
        # "enne" lahter (4) jääb alla läve, kuigi "pärast" on üle (10) – ei avaldata.
        cur = {"meetod": "struktuur", "isikute_arv": 10, "koosseisu_sha": "b", "ametite_sha": "x"}
        self.assertIsNone(detect.classify(self._prev(4), cur))

    def test_security_min_roster_korgem_lavi(self):
        # Julgeolekuüksuste puhul kehtib SECURITY_MIN_ROSTER=15: 10 isikut on
        # üldise k-anonüümsuse jaoks küll piisav, kuid tundliku üksuse jaoks
        # väike – ei tohi võrrelda/avaldata.
        cur = {"meetod": "struktuur", "isikute_arv": 10, "koosseisu_sha": "b", "ametite_sha": "x"}
        self.assertIsNone(detect.classify(self._prev(10), cur, min_roster=detect.SECURITY_MIN_ROSTER))

    def test_security_min_roster_suur_uksus_lubatud(self):
        # Suur julgeolekuüksus (20 isikut) jääb üle läve ja seda võib võrrelda.
        cur = {"meetod": "struktuur", "isikute_arv": 21, "koosseisu_sha": "b", "ametite_sha": "x"}
        self.assertEqual(detect.classify(self._prev(20), cur, min_roster=detect.SECURITY_MIN_ROSTER), "koosseis")


# ---------------------------------------------------------------------------
# Baseline ja ajalugu (faili I/O)
# ---------------------------------------------------------------------------
class PersistenceTest(unittest.TestCase):
    def test_baseline_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "baseline.tsv")
            data = {
                "https://naide.ee/kontakt": detect.baseline_row(
                    "https://naide.ee/kontakt", "20260101120000",
                    {"koosseisu_sha": "k", "ametite_sha": "a", "isikute_arv": 7, "meetod": "struktuur"}),
            }
            detect.save_baseline(p, data)
            loaded = detect.load_baseline(p)
            self.assertIn("https://naide.ee/kontakt", loaded)
            self.assertEqual(loaded["https://naide.ee/kontakt"]["koosseisu_sha"], "k")
            self.assertEqual(loaded["https://naide.ee/kontakt"]["isikute_arv"], 7)

    def test_baseline_missing_file(self):
        self.assertEqual(detect.load_baseline("/puudub/baseline.tsv"), {})

    def test_cdx_cache_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "cdx.tsv")
            detect.save_cdx_cache(p, {"https://naide.ee": ("20260101120000", "https://naide.ee/")})
            loaded = detect.load_cdx_cache(p)
            self.assertEqual(loaded["https://naide.ee"], ("20260101120000", "https://naide.ee/"))

    def test_structure_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "structure.tsv")
            detect.save_structure(p, {"https://naide.ee/kontakt": {
                "wayback_ts": "20260101120000", "read": 42, "epost": 3,
                "telefon": 2, "link": 17, "pilt": 4}})
            loaded = detect.load_structure(p)
            e = loaded["https://naide.ee/kontakt"]
            self.assertEqual(e["wayback_ts"], "20260101120000")
            self.assertEqual(e["read"], 42)
            self.assertEqual(e["epost"], 3)
            self.assertEqual(e["telefon"], 2)
            self.assertEqual(e["link"], 17)
            self.assertEqual(e["pilt"], 4)

    def test_history_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "history.json")
            history = {"items": [{"id": "x"}], "hoiatused": {}}
            detect.save_history(p, history)
            loaded = detect.load_history(p)
            self.assertEqual(loaded["items"], [{"id": "x"}])

    def test_history_corrupt_aborts_and_keeps_file(self):
        # NB! Varem teisaldati vigane fail *.corrupt-iks ja jätkati TÜHJA
        # ajalooga → järgmine salvestus kustutas kogu registri (27.12.2026).
        # Nüüd: vigase ajaloo korral PEATUTAKSE ja faili ei puututa.
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "history.json")
            with open(p, "w", encoding="utf-8") as fh:
                fh.write("{ see pole json")
            with self.assertRaises(SystemExit) as cm:
                detect.load_history(p)
            self.assertNotEqual(cm.exception.code, 0)
            # Fail jääb alles (ei teisaldata ega kustutata).
            self.assertTrue(os.path.exists(p))
            self.assertFalse(os.path.exists(p + ".corrupt"))

    def test_history_missing_returns_empty(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "history.json")
            self.assertEqual(detect.load_history(p)["items"], [])

    def test_change_id_deterministic(self):
        a = detect.change_id("https://naide.ee", "20260101120000", "koosseis")
        b = detect.change_id("https://naide.ee", "20260101120000", "koosseis")
        self.assertEqual(a, b)
        self.assertEqual(len(a), 16)


# ---------------------------------------------------------------------------
# CSV sisendi lugemine
# ---------------------------------------------------------------------------
class CsvReadTest(unittest.TestCase):
    CSV = (
        "nimekiri,kategooria,nimetus,url,final_url,ava_koopia_url,olek,ajatempel_eesti,"
        "vordle_muudatusi_url,ajalugu_url,onnestumine\n"
        "master.txt,Eesti avalik veeb,Asutus A,https://a.ee/kontakt,https://a.ee/kontakt,"
        "https://web.archive.org/web/20260101120000/https://a.ee/kontakt,"
        "Värskelt salvestatud,01.01.2026 14:00 EET,"
        "https://web.archive.org/web/changes/https://a.ee/kontakt,"
        "https://web.archive.org/web/*/https://a.ee/kontakt,100\n"
        "master.txt,Muu kategooria,Asutus B,https://b.ee,https://b.ee,"
        "https://web.archive.org/web/20260101120000/https://b.ee,"
        "Värskelt salvestatud,01.01.2026 14:00 EET,,,100\n"
        "master.txt,Eesti avalik veeb,Eesti.ee,https://eesti.ee,https://eesti.ee,"
        "https://web.archive.org/web/20260101120000/https://eesti.ee,"
        "Värskelt salvestatud,01.01.2026 14:00 EET,,,100\n"
    )

    def _write_csv(self, d, content):
        p = os.path.join(d, "snapshots.csv")
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(content)
        return p

    def test_read_snapshot_entries(self):
        with tempfile.TemporaryDirectory() as d:
            p = self._write_csv(d, self.CSV)
            entries = detect.read_snapshot_entries(p, "Eesti avalik veeb")
            # Asutus A kaasatakse, eesti.ee ignoreeritakse, "Muu kategooria" jäetakse välja.
            self.assertEqual([e["final_url"] for e in entries], ["https://a.ee/kontakt"])
            self.assertEqual(entries[0]["wayback_ts"], "20260101120000")

    def test_is_media_group(self):
        self.assertTrue(detect.is_media_group("Riik - Meedia - Üleriigilised uudisteportaalid"))
        self.assertTrue(detect.is_media_group("Maakonnad - Harjumaa - Meedia"))
        self.assertFalse(detect.is_media_group("Riik - Ministeeriumid"))
        self.assertFalse(detect.is_media_group(""))

    def test_is_security_group(self):
        self.assertTrue(detect.is_security_group("Riik - Jõustruktuurid ja staabid - Riigikaitse ja luure"))
        self.assertTrue(detect.is_security_group("Riik - Jõustruktuurid ja staabid - Politsei- ja Piirivalveamet (Staap) - Sisekontrollibüroo"))
        self.assertTrue(detect.is_security_group("Maakonnad - Harjumaa - Linnad - Tallinn - Politsei - Ida-Harju politseijaoskond"))
        self.assertTrue(detect.is_security_group("Maakonnad - Harjumaa - Maakondlik - Pääste - Põhja päästekeskus"))
        self.assertFalse(detect.is_security_group("Riik - Ministeeriumid"))
        self.assertFalse(detect.is_security_group("Maakonnad - Harjumaa - Linnad - Tallinn - Kohtud"))
        self.assertFalse(detect.is_security_group(""))

    def test_read_snapshot_entries_skips_media(self):
        csv = (
            "nimekiri,kategooria,alarühm,nimetus,url,final_url,ava_koopia_url,olek,ajatempel_eesti,vordle_muudatusi_url,ajalugu_url,onnestumine\n"
            "master.txt,Eesti avalik veeb,Asutus,Asutus A,https://a.ee,https://a.ee,https://web.archive.org/web/20260101120000/https://a.ee,Värskelt salvestatud,01.01.2026 14:00 EET,,,100\n"
            "master.txt,Eesti avalik veeb,Riik - Meedia - Üleriigilised uudisteportaalid,Delfi,https://www.delfi.ee/,https://www.delfi.ee/,https://web.archive.org/web/20260101120000/https://www.delfi.ee/,Värskelt salvestatud,01.01.2026 14:00 EET,,,100\n"
        )
        with tempfile.TemporaryDirectory() as d:
            p = self._write_csv(d, csv)
            entries = detect.read_snapshot_entries(p, "Eesti avalik veeb")
            self.assertEqual([e["final_url"] for e in entries], ["https://a.ee"])

    def test_read_snapshot_entries_include_media_flag(self):
        csv = (
            "nimekiri,kategooria,alarühm,nimetus,url,final_url,ava_koopia_url,olek,ajatempel_eesti,vordle_muudatusi_url,ajalugu_url,onnestumine\n"
            "master.txt,Eesti avalik veeb,Asutus,Asutus A,https://a.ee,https://a.ee,https://web.archive.org/web/20260101120000/https://a.ee,Värskelt salvestatud,01.01.2026 14:00 EET,,,100\n"
            "master.txt,Eesti avalik veeb,Riik - Meedia - Üleriigilised uudisteportaalid,Delfi,https://www.delfi.ee/,https://www.delfi.ee/,https://web.archive.org/web/20260101120000/https://www.delfi.ee/,Värskelt salvestatud,01.01.2026 14:00 EET,,,100\n"
        )
        with tempfile.TemporaryDirectory() as d:
            p = self._write_csv(d, csv)
            entries = detect.read_snapshot_entries(p, "Eesti avalik veeb", skip_media=False)
            self.assertEqual(len(entries), 2)

    def test_read_all_watched_urls(self):
        with tempfile.TemporaryDirectory() as d:
            p = self._write_csv(d, self.CSV)
            urls = detect.read_all_watched_urls(p)
            # eesti.ee on ignoreeritud domeen – prügikoristus ei tohiks seda
            # baasis alles hoida (see pole isikkooseisu jälgimise all).
            self.assertIn("https://a.ee/kontakt", urls)
            self.assertIn("https://b.ee", urls)
            self.assertNotIn("https://eesti.ee", urls)
            self.assertEqual(len(urls), 2)

    def test_read_all_watched_urls_skips_media(self):
        csv = (
            "nimekiri,kategooria,alarühm,nimetus,url,final_url,ava_koopia_url,olek,ajatempel_eesti,vordle_muudatusi_url,ajalugu_url,onnestumine\n"
            "master.txt,Eesti avalik veeb,Asutus,Asutus A,https://a.ee,https://a.ee,https://web.archive.org/web/20260101120000/https://a.ee,Värskelt salvestatud,01.01.2026 14:00 EET,,,100\n"
            "master.txt,Eesti avalik veeb,Riik - Meedia - Üleriigilised uudisteportaalid,Delfi,https://www.delfi.ee/,https://www.delfi.ee/,https://web.archive.org/web/20260101120000/https://www.delfi.ee/,Värskelt salvestatud,01.01.2026 14:00 EET,,,100\n"
        )
        with tempfile.TemporaryDirectory() as d:
            p = self._write_csv(d, csv)
            urls = detect.read_all_watched_urls(p)
            self.assertEqual(urls, {"https://a.ee"})

    def test_read_status_lookup(self):
        with tempfile.TemporaryDirectory() as d:
            p = self._write_csv(d, self.CSV)
            lookup = detect.read_status_lookup(p)
            self.assertEqual(lookup["https://a.ee/kontakt"]["olek"], "Värskelt salvestatud")
            self.assertEqual(lookup["https://a.ee/kontakt"]["onnestumine"], "100")

    def test_read_status_lookup_www_alias(self):
        """Vana ajakirje URL ilma www-ta leiab liigituse ka www-ga kirjest."""
        with tempfile.TemporaryDirectory() as d:
            p = self._write_csv(d, (
                "nimekiri,kategooria,nimetus,url,final_url,ava_koopia_url,olek,"
                "ajatempel_eesti,vordle_muudatusi_url,ajalugu_url,onnestumine,alarühm\n"
                "master.txt,Eesti avalik veeb,Asutus A,https://www.fin.ee/kontakt,"
                "https://www.fin.ee/kontakt,https://web.archive.org/web/20260101120000/"
                "https://www.fin.ee/kontakt,Värskelt salvestatud,01.01.2026 14:00 EET,,,100,"
                "Riik - Ministeeriumid\n"))
            lookup = detect.read_status_lookup(p)
            # Otsene võti ja normaliseeritud (ilma www-ta) alias viitavad samale kirjele
            self.assertEqual(lookup["https://www.fin.ee/kontakt"]["alarühm"],
                             "Riik - Ministeeriumid")
            self.assertEqual(lookup["https://fin.ee/kontakt"]["alarühm"],
                             "Riik - Ministeeriumid")
            # Valdkondlikusse voogu peab kirje jõudma ka ilma www-ta final_url-iga
            hist = {"items": [{
                "staatus": "muutus", "asutus": "Asutus A",
                "final_url": "https://fin.ee/kontakt", "url": "https://fin.ee/kontakt",
                "id": "x", "isikuid_enne": 10, "isikuid_parast": 11,
            }]}
            feeds = detect.render_valdkond_feeds(
                hist, "https://x/exports/roster-muudatused.xml",
                "https://github.com/x/y", status_lookup=lookup)
            self.assertIn("roster-riik.xml", feeds)
            self.assertEqual(len(feeds["roster-riik.xml"]["kirjed"]), 1)


# ---------------------------------------------------------------------------
# 24 h vahelejätmine (üks edukas jooks lehe kohta päevas)
# ---------------------------------------------------------------------------
class SkipCheckedTest(unittest.TestCase):
    TODAY = "2026-01-02"

    def test_no_previous(self):
        self.assertFalse(detect._skip_if_checked_today(None, "20260102120000", self.TODAY))

    def test_same_snapshot_skipped(self):
        prev = {"wayback_ts": "20260102120000", "viimane_kontroll_iso": "2020-01-01T00:00:00Z"}
        self.assertTrue(detect._skip_if_checked_today(prev, "20260102120000", self.TODAY))

    def test_checked_today_skipped(self):
        prev = {"wayback_ts": "20260101120000", "viimane_kontroll_iso": "2026-01-02T06:00:00Z"}
        self.assertTrue(detect._skip_if_checked_today(prev, "20260102120000", self.TODAY))

    def test_checked_yesterday_not_skipped(self):
        # Kalendripäeva ankur: eile (isegi 23:59) tehtud kontroll EI blokeeri
        # tänast jooksu – iga leht saab uue kontrolli uuel UTC päeval.
        prev = {"wayback_ts": "20260101120000", "viimane_kontroll_iso": "2026-01-01T23:59:00Z"}
        self.assertFalse(detect._skip_if_checked_today(prev, "20260102120000", self.TODAY))

    def test_empty_checked_iso_not_skipped(self):
        prev = {"wayback_ts": "20260101120000", "viimane_kontroll_iso": ""}
        self.assertFalse(detect._skip_if_checked_today(prev, "20260102120000", self.TODAY))

    def test_invalid_checked_iso_not_skipped(self):
        prev = {"wayback_ts": "20260101120000", "viimane_kontroll_iso": "pole-kuupäev"}
        self.assertFalse(detect._skip_if_checked_today(prev, "20260102120000", self.TODAY))


# ---------------------------------------------------------------------------
# Eskapeerimine ja abifunktsioonid
# ---------------------------------------------------------------------------
class EscapeTest(unittest.TestCase):
    def test_md_escape(self):
        self.assertEqual(detect.md_escape("a|b\nc"), "a\\|b c")

    def test_xml_escape(self):
        self.assertEqual(detect.xml_escape("a&b<c>"), "a&amp;b&lt;c&gt;")

    def test_direction_detail_koosseis(self):
        it = {"muutus": "koosseis", "lisandus": 2, "lahkus": 1}
        self.assertEqual(detect._direction_detail(it), "lisandus 2, lahkus 1")

    def test_direction_detail_koosseis_puudub(self):
        # Suund teadmata JA arv muutus – suunda ei näita (aga arvud on näha).
        it = {"muutus": "koosseis", "lisandus": None, "lahkus": None,
              "isikuid_enne": 10, "isikuid_parast": 11}
        self.assertEqual(detect._direction_detail(it), "")

    def test_direction_detail_koosseis_vahetus(self):
        # Suund teadmata JA arv jäi samaks – koosseis vahetus sama arvu piires.
        it = {"muutus": "koosseis", "lisandus": None, "lahkus": None,
              "isikuid_enne": 5, "isikuid_parast": 5}
        self.assertEqual(detect._direction_detail(it), "koosseis vahetus")

    def test_direction_detail_ametikohad(self):
        it = {"muutus": "ametikohad", "ametikoht_muutus": 3}
        self.assertEqual(detect._direction_detail(it), "ametikohamuutus 3")

    def test_normalize_direction_fixes_inconsistent(self):
        # 73 -> 74, aga „lisandus 0, lahkus 0" on vastuoluline – suund nullitakse.
        it = {"muutus": "koosseis", "isikuid_enne": 73, "isikuid_parast": 74,
              "lisandus": 0, "lahkus": 0, "ametikoht_muutus": 0}
        detect._normalize_direction(it)
        self.assertIsNone(it["lisandus"])
        self.assertIsNone(it["lahkus"])
        self.assertIsNone(it["ametikoht_muutus"])

    def test_normalize_direction_keeps_consistent(self):
        it = {"muutus": "koosseis", "isikuid_enne": 73, "isikuid_parast": 74,
              "lisandus": 1, "lahkus": 0, "ametikoht_muutus": 0}
        detect._normalize_direction(it)
        self.assertEqual(it["lisandus"], 1)
        self.assertEqual(it["lahkus"], 0)
        self.assertEqual(it["ametikoht_muutus"], 0)

    def test_status_icon(self):
        self.assertEqual(detect._status_icon("Värskelt salvestatud"), "🟢")
        self.assertEqual(detect._status_icon("Ajutine tõrge"), "🟠")
        self.assertEqual(detect._status_icon("Järjekorras"), "⏳")
        self.assertEqual(detect._status_icon(""), "")


# ---------------------------------------------------------------------------
# RateLimiter
# ---------------------------------------------------------------------------
class RateLimiterTest(unittest.TestCase):
    def test_penalize_extends(self):
        rl = detect.RateLimiter(0.1)
        rl.penalize(60)
        self.assertGreater(rl._next, 60)

    def test_acquire_sets_next(self):
        rl = detect.RateLimiter(0.1)
        rl.acquire()
        self.assertGreater(rl._next, 0.0)

    def test_negative_min_interval(self):
        rl = detect.RateLimiter(-5)
        self.assertEqual(rl.min_interval, 0.0)


# ---------------------------------------------------------------------------
# Markdown ja RSS väljund
# ---------------------------------------------------------------------------
def _item(**overrides):
    it = {
        "id": "abc123",
        "staatus": "muutus",
        "muutus": "koosseis",
        "asutus": "Riigikohus",
        "nimetus": "Riigikohus",
        "isikuid_enne": 10,
        "isikuid_parast": 11,
        "lisandus": 1,
        "lahkus": 0,
        "snapshot_enne_url": "https://web.archive.org/web/20260101000000/https://naide.ee",
        "snapshot_parast_url": "https://web.archive.org/web/20260102000000/https://naide.ee",
        "snapshot_enne_iso": "2026-01-01T00:00:00Z",
        "snapshot_parast_iso": "2026-01-02T00:00:00Z",
        "avastatud_utc": "2026-01-02T12:00:00Z",
        "final_url": "https://naide.ee",
    }
    it.update(overrides)
    return it


class RenderTest(unittest.TestCase):
    def test_render_md_contains_items(self):
        history = {"generated_at_utc": "2026-01-02T12:00:00Z", "items": [_item()], "hoiatused": {}}
        md = detect.render_md(history, "https://naide.ee/feed", tracked=1)
        self.assertIn("Riigikohus", md)
        self.assertIn("10 → 11", md)

    def test_render_md_skips_non_muutus(self):
        history = {"items": [{"staatus": "hoiatus"}], "hoiatused": {}}
        md = detect.render_md(history, "https://naide.ee/feed")
        self.assertNotIn("Riigikohus", md)

    def test_render_rss_well_formed(self):
        history = {"items": [_item()], "hoiatused": {}}
        rss = detect.render_rss(history, "https://naide.ee/feed", "https://github.com/x/y")
        self.assertIn("<rss version=\"2.0\"", rss)
        self.assertIn("<channel>", rss)
        self.assertIn("<item>", rss)
        self.assertIn("Riigikohus", rss)
        # Põhilink = Waybacki koopia (mitte originaalleht), et lugeja
        # eelvaatepäring ei läheks originaalserveri vastu.
        self.assertIn(
            "<link>https://web.archive.org/web/20260102000000/https://naide.ee</link>", rss)
        # Originaal-link on kirjelduses endiselt alles.
        self.assertIn("Originaal:", rss)

    def test_render_rss_no_items(self):
        rss = detect.render_rss({"items": [], "hoiatused": {}}, "https://naide.ee/feed", "https://github.com/x/y")
        self.assertNotIn("<item>", rss)

    def test_render_md_sorted_chronologically(self):
        # Kirjed tuleb järjestada sündmuse aja järgi, mitte lisamise järjekorras.
        vana = _item(id="vana", asutus="Vana Asutus", snapshot_parast_iso="2026-01-01T00:00:00Z")
        uus = _item(id="uus", asutus="Uus Asutus", snapshot_parast_iso="2026-03-01T00:00:00Z",
                    avastatud_utc="2026-01-02T00:00:00Z")
        keskmine = _item(id="kesk", asutus="Keskmine Asutus", snapshot_parast_iso="2026-02-01T00:00:00Z")
        history = {"items": [vana, uus, keskmine], "hoiatused": {}}
        md = detect.render_md(history, "https://naide.ee/feed")
        self.assertLess(md.index("Uus Asutus"), md.index("Keskmine Asutus"))
        self.assertLess(md.index("Keskmine Asutus"), md.index("Vana Asutus"))

    def test_render_md_month_sections(self):
        items = [_item(id="a%d" % i, asutus="Asutus %d" % i,
                       snapshot_parast_iso="2026-01-%02dT00:00:00Z" % (i + 1)) for i in range(7)]
        items.append(_item(id="b1", asutus="Veebruari Asutus", snapshot_parast_iso="2026-02-05T00:00:00Z"))
        md = detect.render_md({"items": items, "hoiatused": {}}, "https://naide.ee/feed")
        self.assertIn("<summary><b>jaanuar 2026</b>", md)
        self.assertIn("<summary><b>veebruar 2026</b>", md)
        self.assertIn("Kokkuvõte", md)

    def test_render_md_delta_symbols(self):
        md = detect.render_md({"items": [_item()], "hoiatused": {}}, "https://naide.ee/feed")
        self.assertIn("📈", md)          # 10 -> 11 kasv
        self.assertIn("10 → 11 (+1)", md)

    def test_render_rss_channel_metadata(self):
        rss = detect.render_rss({"items": [_item()], "hoiatused": {}},
                                "https://naide.ee/feed", "https://github.com/x/y")
        for tag in ("<ttl>60</ttl>", "<managingEditor>", "<generator>", "<pubDate>",
                    "<copyright>", "<category>isikkooseis</category>"):
            self.assertIn(tag, rss)
        # XML peab olema läbivormindatav (sh kanali metaandmetega).
        ET.fromstring(rss)

    def test_render_rss_pubdate_on_snapshot_time(self):
        # pubDate peab olema sündmuse (hetktõmmise) aeg, mitte tuvastusaeg.
        it = _item(snapshot_parast_iso="2026-01-02T00:00:00Z",
                   avastatud_utc="2026-01-09T12:00:00Z")
        rss = detect.render_rss({"items": [it], "hoiatused": {}},
                                "https://naide.ee/feed", "https://github.com/x/y")
        self.assertIn("<pubDate>Fri, 02 Jan 2026 02:00:00 +0200</pubDate>", rss)
        self.assertIn("<strong>Tuvastatud:</strong> 09.01.2026", rss)

    def test_render_rss_item_title_has_date_and_delta(self):
        rss = detect.render_rss({"items": [_item()], "hoiatused": {}},
                                "https://naide.ee/feed", "https://github.com/x/y")
        self.assertIn("02.01.2026 · Riigikohus: koosseis 10 → 11 (+1)", rss)
        self.assertIn("<category>muutus:koosseis</category>", rss)

    def test_render_json_feed_valid(self):
        feed = json.loads(detect.render_json_feed(
            {"items": [_item()], "hoiatused": {}}, "https://naide.ee/feed.json",
            "https://github.com/x/y"))
        self.assertEqual(feed["version"], "https://jsonfeed.org/version/1.1")
        self.assertEqual(len(feed["items"]), 1)
        it = feed["items"][0]
        self.assertEqual(it["id"], "abc123")
        # Põhilink = Waybacki arhiveeritud koopia (mitte originaalleht), et
        # feed-lugeja eelvaatepäring ei läheks originaalserveri vastu.
        self.assertEqual(it["url"], "https://web.archive.org/web/20260102000000/https://naide.ee")
        self.assertIn("Riigikohus", it["title"])
        self.assertEqual(it["date_published"], "2026-01-02T00:00:00Z")

    def test_render_csv_header_and_rows(self):
        csv_text = detect.render_csv({"items": [_item(), _item(id="teine", asutus="Kui, komaga")]})
        read = list(csv.reader(io.StringIO(csv_text)))
        self.assertEqual(read[0][0], "id")
        self.assertEqual(len(read), 3)
        self.assertEqual({r[0] for r in read[1:]}, {"abc123", "teine"})
        # Komaga asutuse nimi peab olema CSV-s korrektselt eskapitud.
        self.assertIn("Kui, komaga", [r[3] for r in read[1:]])

    def test_normalize_direction_zeroes_inconsistent(self):
        it = _item(isikuid_enne=10, isikuid_parast=11, lisandus=0, lahkus=0)
        out = detect._normalize_direction(it)
        self.assertIsNone(out["lisandus"])
        self.assertIsNone(out["lahkus"])

    def test_render_md_includes_kahtlased(self):
        hoiatus = {
            "staatus": "kahtlane",
            "muutus": "KAHTLANE",
            "asutus": "Riigikohus",
            "nimetus": "Riigikohus",
            "isikuid_enne": 10,
            "isikuid_parast": 20,
            "snapshot_enne_url": "https://web.archive.org/web/20260101000000/https://naide.ee",
            "snapshot_parast_url": "https://web.archive.org/web/20260102000000/https://naide.ee",
            "snapshot_parast_iso": "2026-01-02T00:00:00Z",
            "avastatud_utc": "2026-01-02T12:00:00Z",
            "final_url": "https://naide.ee",
        }
        history = {"items": [], "hoiatused": {"https://naide.ee": hoiatus}}
        md = detect.render_md(history, "https://naide.ee/feed")
        self.assertIn("Kahtlased tuvastused", md)
        self.assertIn("⚠️ kahtlane", md)



class MaskedCountRenderTest(unittest.TestCase):
    """K-anonüümsuse mask (isikuid_* = None) ei tohi voogude renderdamist tappa."""

    def test_item_body_handles_none_counts(self):
        it = {"muutus": "koosseis", "isikuid_enne": None, "isikuid_parast": 18,
              "lisandus": None, "lahkus": None, "ametikoht_muutus": None}
        html, text = detect._item_body(it, None)
        self.assertIn("— → 18", text)
        self.assertIn("— → 18", html)

    def test_rss_and_feed_render_masked_item(self):
        hist = {"items": [{
            "id": "x", "avastatud_utc": "2027-01-02T00:00:00Z", "staatus": "muutus",
            "muutus": "koosseis", "asutus": "Asutus", "nimetus": "Asutus",
            "url": "https://a.ee/", "final_url": "https://a.ee/",
            "isikuid_enne": None, "isikuid_parast": 18, "lisandus": None, "lahkus": None,
            "ametikoht_muutus": None, "snapshot_enne_url": "", "snapshot_parast_url": "",
            "snapshot_parast_ts": "20270102000000", "meetod": "json",
        }]}
        rss = detect.render_rss(hist, "https://x/feed.xml", "https://github.com/o/r")
        self.assertIn("<rss", rss)
        feed = detect.render_json_feed(hist, "https://x/feed.json", "https://github.com/o/r")
        self.assertIn("Asutus", feed)



class SchemeAndPrivacyGuardTest(unittest.TestCase):
    """Räskeemi tunnus, duplikaatsed URL-id ja julgeolekurühmade kaitse."""

    def test_scheme_written_and_read(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "baas.tsv")
            detect.save_baseline(path, {})
            self.assertEqual(detect.baseline_scheme_of(path),
                             detect.roster_extract.fingerprint_scheme())

    def test_missing_scheme_means_legacy_sha256(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "baas.tsv")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("# vana päis\nhttps://a.ee/\t1\tiso\tsha\tsha\t5\tjson\t\n")
            self.assertEqual(detect.baseline_scheme_of(path), "sha256")

    def test_scheme_change_resets_baseline(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "baas.tsv")
            detect.save_baseline(path, {"https://a.ee/": {
                "wayback_ts": "1", "iso": "x", "koosseisu_sha": "a", "ametite_sha": "b",
                "isikute_arv": 10, "meetod": "json", "viimane_kontroll_iso": "y"}})
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            text = text.replace("# skeem: ", "# skeem: hmac-sha256\n# vana: ")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
            # skeem erineb → baas loetakse tühjaks (muutusi ei emiteerita)
            with mock.patch.object(detect.roster_extract, "fingerprint_scheme",
                                   return_value="sha256"):
                self.assertEqual(detect.load_baseline(path), {})

    def test_security_count_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "baas.tsv")
            detect._SECURITY_URL_COUNT = 505
            detect.save_baseline(path, {})
            self.assertEqual(detect.baseline_security_count(path), 505)
            detect._SECURITY_URL_COUNT = 0

    def test_security_drop_forces_strict_mode(self):
        detect._FORCE_STRICT = False
        try:
            ok = detect.check_security_coverage(10, 505)
            self.assertFalse(ok)
            self.assertTrue(detect._FORCE_STRICT)
        finally:
            detect._FORCE_STRICT = False
        self.assertTrue(detect.check_security_coverage(500, 505))

    def test_security_count_missing_or_garbage(self):
        self.assertEqual(detect.baseline_security_count("/puudub/baas.tsv"), 0)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "baas.tsv")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("# julgeoleku_urle: palju\n")
            self.assertEqual(detect.baseline_security_count(path), 0)

    def test_no_baseline_count_does_not_trigger_strict(self):
        detect._FORCE_STRICT = False
        self.assertTrue(detect.check_security_coverage(0, 0))
        self.assertFalse(detect._FORCE_STRICT)

    def test_security_group_survives_heading_rename(self):
        for sub in ("Maakonnad - Tartumaa - Politsei ja piirivalve - jaoskond",
                    "Riik - Päästeamet - osakond",
                    "Riik - Jõustruktuurid - Kaitsevägi",
                    "Riik - Vanglad - osakond"):
            self.assertTrue(detect.is_security_group(sub), sub)
        self.assertFalse(detect.is_security_group("Riik - Ministeeriumid - kontakt"))

    def test_dedupe_entries_keeps_first_per_final_url(self):
        entries = [
            {"final_url": "https://a.ee/", "nimetus": "A1"},
            {"final_url": "https://a.ee/", "nimetus": "A2"},
            {"final_url": "https://b.ee/", "nimetus": "B"},
        ]
        out, dropped = detect.dedupe_entries(entries)
        self.assertEqual(dropped, 1)
        self.assertEqual([e["nimetus"] for e in out], ["A1", "B"])

class CheckpointAndPruneTest(unittest.TestCase):
    """Kontrollpunkt kirjutab ajaloo enne baasi; CDX-vahemälu koristus."""

    def test_merge_items_dedupes_by_id(self):
        new = [{"id": "a"}, {"id": "b"}]
        old = [{"id": "b"}, {"id": "c"}]
        merged = detect.merge_items(new, old)
        self.assertEqual([i["id"] for i in merged], ["a", "b", "c"])

    def test_write_checkpoint_merges_new_items_into_history(self):
        with tempfile.TemporaryDirectory() as d:
            base = os.path.join(d, "baas.tsv")
            js = os.path.join(d, "ajalugu.json")
            history = {"items": [{"id": "vana"}]}
            detect.write_checkpoint(base, js, {"https://a.ee/": {}}, history, [{"id": "uus"}])
            with open(js, encoding="utf-8") as fh:
                saved = json.load(fh)
            self.assertEqual([i["id"] for i in saved["items"]], ["uus", "vana"])

    def test_write_checkpoint_survives_baseline_failure(self):
        # Kui baasi kirjutamine ebaõnnestub, peab ajalugu ikkagi kirjas olema
        # (muidu kaoksid tuvastatud muutused jäädavalt).
        with tempfile.TemporaryDirectory() as d:
            js = os.path.join(d, "ajalugu.json")
            with mock.patch.object(detect, "save_baseline", side_effect=OSError("ketas täis")):
                detect.write_checkpoint(os.path.join(d, "baas.tsv"), js, {}, {"items": []},
                                        [{"id": "uus"}])
            with open(js, encoding="utf-8") as fh:
                self.assertEqual([i["id"] for i in json.load(fh)["items"]], ["uus"])

    def test_prune_cdx_cache_removes_unwatched(self):
        cache = {"https://a.ee/": ("20260101000000", "https://a.ee/"),
                 "https://b.ee/": ("20260101000000", "https://b.ee/")}
        removed = detect.prune_cdx_cache(cache, {"https://a.ee/"})
        self.assertEqual(removed, 1)
        self.assertEqual(list(cache), ["https://a.ee/"])


class MainLocalRunTest(unittest.TestCase):
    """Päästik-otsast-lõpuni kohalikus režiimis (ilma võrguta)."""

    @staticmethod
    def _html(n: int) -> str:
        return "".join(
            '<div data-employee-name="Isik %d" data-position-name="Spetsialist"></div>' % i
            for i in range(n))

    def _argv(self, d: str, cur: str) -> list[str]:
        return [
            "--local-current", cur,
            "--baseline", os.path.join(d, "baas.tsv"),
            "--json", os.path.join(d, "ajalugu.json"),
            "--rss", os.path.join(d, "rss.xml"),
            "--json-feed", os.path.join(d, "feed.json"),
            "--csv", os.path.join(d, "muudatused.csv"),
            "--changelog", os.path.join(d, "MUUDATUSED.md"),
            "--timeline", os.path.join(d, "ajajoon.tsv"),
            "--timeline-json", os.path.join(d, "ajajoon.json"),
            "--structure", os.path.join(d, "struktuur.tsv"),
            "--cdx-cache", os.path.join(d, "cdx.tsv"),
            "--snapshots-csv", os.path.join(d, "puudub.csv"),
            "--delay", "0", "--timeout", "5", "--checkpoint-interval", "1",
            "--max-runtime", "60",
        ]

    def test_change_detected_between_two_runs(self):
        with tempfile.TemporaryDirectory() as d:
            cur = os.path.join(d, "cur")
            os.makedirs(cur)
            with open(os.path.join(cur, "0001_Riigikohus_20270101120000_aaaa.html"),
                      "w", encoding="utf-8") as fh:
                fh.write(self._html(20))
            with open(os.path.join(cur, "0002_Asutus_20270101120000_bbbb.html"),
                      "w", encoding="utf-8") as fh:
                fh.write(self._html(30))
            old_argv = sys.argv
            try:
                sys.argv = ["detect_isikkooseis.py"] + self._argv(d, cur)
                self.assertEqual(detect.main(), 0)

                # teine päev: Riigikohus sai ühe inimese juurde, Asutus ei muutunud
                os.remove(os.path.join(cur, "0001_Riigikohus_20270101120000_aaaa.html"))
                with open(os.path.join(cur, "0001_Riigikohus_20270102120000_cccc.html"),
                          "w", encoding="utf-8") as fh:
                    fh.write(self._html(21))
                sys.argv = ["detect_isikkooseis.py"] + self._argv(d, cur)
                self.assertEqual(detect.main(), 0)
            finally:
                sys.argv = old_argv

            with open(os.path.join(d, "ajalugu.json"), encoding="utf-8") as fh:
                hist = json.load(fh)
            self.assertEqual(len(hist["items"]), 1)
            self.assertEqual(hist["items"][0]["nimetus"], "Riigikohus")
            self.assertTrue(os.path.isfile(os.path.join(d, "muudatused.csv")))
            self.assertTrue(os.path.isfile(os.path.join(d, "ajalugu.json")))

class StructureDiffTest(unittest.TestCase):
    def test_structure_diff_counts_only(self):
        prev = {"struktuur": {"read": 10, "epost": 2, "telefon": 1, "link": 5, "pilt": 3}}
        cur = {"struktuur": {"read": 13, "epost": 3, "telefon": 0, "link": 7, "pilt": 3}}
        got = detect.structure_diff(prev, cur)
        self.assertEqual(got["read"], 3)
        self.assertEqual(got["epost"], 1)
        self.assertEqual(got["telefon"], -1)
        self.assertEqual(got["link"], 2)
        self.assertEqual(got["pilt"], 0)
        self.assertEqual(got["read_enne"], 10)
        self.assertEqual(got["read_parast"], 13)

    def test_structure_diff_none_when_missing(self):
        self.assertIsNone(detect.structure_diff({}, {"struktuur": {"read": 1}}))
        self.assertIsNone(detect.structure_diff({"struktuur": {}}, {"struktuur": {"read": 1}}))

    def test_structure_text_rendering(self):
        it = _item(muudatused={"read": 3, "epost": 1, "telefon": -1, "link": 2, "pilt": 0})
        text = detect._structure_text(it)
        self.assertIn("📄 +3 rida", text)
        self.assertIn("✉️ +1", text)
        self.assertIn("☎️ −1", text)
        plain = detect._structure_text(it, plain=True)
        self.assertIn("read +3", plain)
        self.assertIn("telefon −1", plain)
        # ilma struktuurita kirje -> tühi tekst
        self.assertEqual(detect._structure_text(_item()), "")

    def test_render_md_shows_structure(self):
        it = _item(muudatused={"read": 3, "epost": 1, "telefon": 0, "link": 2, "pilt": 0})
        md = detect.render_md({"items": [it], "hoiatused": {}}, "https://naide.ee/feed")
        self.assertIn("📄 +3 rida", md)

    def test_render_csv_has_structure_column(self):
        it = _item(muudatused={"read": 3, "epost": 1, "telefon": 0, "link": 2, "pilt": 0})
        rows = list(csv.reader(io.StringIO(detect.render_csv({"items": [it]}))))
        self.assertEqual(rows[0][-1], "lehe_struktuur")
        self.assertIn("read +3", rows[1][-1])

    def test_json_feed_body_has_structure_row(self):
        it = _item(muudatused={"read": 3, "epost": 1, "telefon": 0, "link": 2, "pilt": 0})
        feed = json.loads(detect.render_json_feed(
            {"items": [it], "hoiatused": {}}, "https://naide.ee/feed.json", "https://github.com/x/y"))
        self.assertIn("Lehe struktuur", feed["items"][0]["content_html"])
        # sisus ei tohi olla nimesid ega aadresse
        self.assertNotIn("@", feed["items"][0]["content_html"].split("Lehe struktuur")[1][:200])


class TimelineTest(unittest.TestCase):
    def setUp(self):
        detect._TIMELINE.clear()

    def test_timeline_add_dedupes_same_timestamp(self):
        detect.timeline_add("https://naide.ee", "20260102000000", 10)
        detect.timeline_add("https://naide.ee", "20260102000000", 12)
        self.assertEqual(detect._TIMELINE["https://naide.ee"], [("20260102000000", 12)])

    def test_timeline_add_keeps_sorted_order(self):
        detect.timeline_add("https://naide.ee", "20260103000000", 12)
        detect.timeline_add("https://naide.ee", "20260101000000", 10)
        self.assertEqual([ts for ts, _ in detect._TIMELINE["https://naide.ee"]],
                         ["20260101000000", "20260103000000"])

    def test_timeline_json_shape(self):
        detect.timeline_add("https://naide.ee", "20260101000000", 10)
        out = json.loads(detect.render_timeline_json(detect._TIMELINE, "2026-01-02T00:00:00Z"))
        self.assertEqual(out["generated_at_utc"], "2026-01-02T00:00:00Z")
        self.assertEqual(out["asutused"][0]["url"], "https://naide.ee")
        self.assertEqual(out["asutused"][0]["punktid"], [["2026-01-01T00:00:00Z", 10]])

    def test_timeline_roundtrip_tsv(self):
        detect.timeline_add("https://naide.ee", "20260101000000", 10)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "tl.tsv")
            detect.save_timeline(path)
            again = detect.load_timeline(path)
        self.assertEqual(again, {"https://naide.ee": [("20260101000000", 10)]})

    def test_seed_from_baseline_respects_anonymity(self):
        baseline = {
            "https://suur.ee": {"wayback_ts": "20260101000000", "isikute_arv": 12},
            "https://vaike.ee": {"wayback_ts": "20260101000000", "isikute_arv": 3},
            "https://politsei.ee/jaoskond": {"wayback_ts": "20260101000000", "isikute_arv": 10},
        }
        lookup = {"https://politsei.ee/jaoskond": {"alarühm": "Riik - Jõustruktuurid ja staabid"}}
        seeded = detect.seed_timeline_from_baseline(baseline, lookup)
        self.assertEqual(seeded, 1)
        self.assertIn("https://suur.ee", detect._TIMELINE)
        self.assertNotIn("https://vaike.ee", detect._TIMELINE)      # alla K_ANONYMITY
        self.assertNotIn("https://politsei.ee/jaoskond", detect._TIMELINE)  # alla SECURITY_MIN_ROSTER


class ValdkondFeedTest(unittest.TestCase):
    def test_valdkond_feeds_group_items(self):
        lookup = {
            "https://a.ee": {"alarühm": "Riik - Ministeeriumid"},
            "https://b.ee": {"alarühm": "Riik - Ametid"},
            "https://c.ee": {"alarühm": "Maakonnad - Tartumaa"},
        }
        items = [
            _item(id="1", final_url="https://a.ee", asutus="A"),
            _item(id="2", final_url="https://b.ee", asutus="B"),
            _item(id="3", final_url="https://c.ee", asutus="C"),
        ]
        feeds = detect.render_valdkond_feeds(
            {"items": items, "hoiatused": {}, "generated_at_utc": "2026-01-02T00:00:00Z"},
            "https://naide.ee/exports/roster-muudatused.xml", "https://github.com/x/y",
            status_lookup=lookup)
        self.assertEqual(sorted(feeds), ["roster-maakonnad.xml", "roster-riik.xml"])
        self.assertEqual(feeds["roster-riik.xml"]["nimi"], "Riik")
        self.assertEqual(len(feeds["roster-riik.xml"]["kirjed"]), 2)
        self.assertTrue(feeds["roster-riik.xml"]["url"].endswith("/exports/roster-riik.xml"))

    def test_valdkond_slug_ascii(self):
        self.assertEqual(detect._valdkond_slug("Maakonnad"), "maakonnad")
        self.assertEqual(detect._valdkond_slug("Väljaanded & Meedia"), "valjaanded-meedia")


# ---------------------------------------------------------------------------
# Võrguabi (mockitud)
# ---------------------------------------------------------------------------
class NetworkTest(unittest.TestCase):
    def setUp(self):
        # Testide isoleerimiseks: CDX vahemälu ja vealoendurid ei tohi
        # ühest testist teise lekkida.
        detect._CDX_CACHE.clear()
        detect._CDX_DOMAIN.clear()
        detect._FAILURE_COUNTS.clear()

    def _ok(self, data: bytes):
        resp = mock.MagicMock()
        resp.__enter__.return_value.read.return_value = data
        return resp

    def _http_err(self, code: int):
        return detect.urllib.error.HTTPError("https://naide.ee", code, "err", {}, None)

    def test_getaddrinfo_ipv4_forces_af_inet(self):
        # IPv4 eelistus peab sunnima aadressipereks AF_INET (nagu curl -4).
        with mock.patch.object(detect, "_ORIG_GETADDRINFO", return_value=[
                (detect.socket.AF_INET, detect.socket.SOCK_STREAM, 6, "", ("1.2.3.4", 443))
        ]) as ga:
            detect._getaddrinfo_ipv4("web.archive.org", 443, 0,
                                     detect.socket.SOCK_STREAM, 0, 0)
            ga.assert_called_once_with("web.archive.org", 443, detect.socket.AF_INET,
                                       detect.socket.SOCK_STREAM, 0, 0)

    @mock.patch("detect_isikkooseis.urllib.request.urlopen")
    def test_http_get_success(self, urlopen):
        urlopen.return_value = self._ok(b"abc")
        self.assertEqual(detect.http_get("https://naide.ee", timeout=10, retries=1), b"abc")

    @mock.patch("detect_isikkooseis.urllib.request.urlopen")
    def test_http_get_404_none(self, urlopen):
        urlopen.side_effect = self._http_err(404)
        self.assertIsNone(detect.http_get("https://naide.ee", timeout=10, retries=1))

    @mock.patch("detect_isikkooseis.time.sleep")
    @mock.patch("detect_isikkooseis.urllib.request.urlopen")
    def test_http_get_429_retries(self, urlopen, sleep):
        urlopen.side_effect = [self._http_err(429), self._ok(b"abc")]
        self.assertEqual(detect.http_get("https://naide.ee", timeout=10, retries=2, delay=0.01), b"abc")

    @mock.patch.dict(os.environ, {}, clear=True)
    def test_auth_header_empty_without_env(self):
        self.assertEqual(detect._auth_header(), {})

    @mock.patch.dict(os.environ, {"IA_ACCESS_KEY": "ak", "IA_SECRET_KEY": "sk"}, clear=True)
    def test_auth_header_present_with_env(self):
        self.assertEqual(detect._auth_header(), {"Authorization": "LOW ak:sk"})

    @mock.patch("detect_isikkooseis.urllib.request.urlopen")
    @mock.patch.dict(os.environ, {"IA_ACCESS_KEY": "ak", "IA_SECRET_KEY": "sk"}, clear=True)
    def test_http_get_sends_auth_header(self, urlopen):
        urlopen.return_value = self._ok(b"abc")
        self.assertEqual(detect.http_get("https://naide.ee", timeout=10, retries=1), b"abc")
        req = urlopen.call_args[0][0]
        self.assertEqual(req.get_header("Authorization"), "LOW ak:sk")

    @mock.patch("detect_isikkooseis.urllib.request.urlopen")
    @mock.patch.dict(os.environ, {"IA_ACCESS_KEY": "ak", "IA_SECRET_KEY": "sk"}, clear=True)
    def test_http_get_401_falls_back_to_anonymous(self, urlopen):
        urlopen.side_effect = [self._http_err(401), self._ok(b"abc")]
        self.assertEqual(detect.http_get("https://naide.ee", timeout=10, retries=2), b"abc")
        second_req = urlopen.call_args_list[1][0][0]
        self.assertIsNone(second_req.get_header("Authorization"))

    @mock.patch("detect_isikkooseis._curl_get")
    @mock.patch("detect_isikkooseis.urllib.request.urlopen")
    def test_http_get_curl_fallback_on_connection_refused(self, urlopen, curl_get):
        urlopen.side_effect = detect.urllib.error.URLError(ConnectionRefusedError(111, "Connection refused"))
        curl_get.return_value = b"abc"
        self.assertEqual(detect.http_get("https://naide.ee", timeout=10, retries=2), b"abc")
        curl_get.assert_called_once()

    @mock.patch("detect_isikkooseis.time.sleep")
    @mock.patch("detect_isikkooseis._curl_get")
    @mock.patch("detect_isikkooseis.urllib.request.urlopen")
    def test_http_get_fails_fast_when_curl_also_fails(self, urlopen, curl_get, sleep):
        urlopen.side_effect = detect.urllib.error.URLError(ConnectionRefusedError(111, "Connection refused"))
        curl_get.return_value = None
        self.assertIsNone(detect.http_get("https://naide.ee", timeout=10, retries=2, delay=0.01))
        # Connection refused = IP-blokk: ära korda katset samas jooksus.
        self.assertEqual(urlopen.call_count, 1)
        curl_get.assert_called_once()
        sleep.assert_not_called()

    @mock.patch("detect_isikkooseis.time.sleep")
    @mock.patch("detect_isikkooseis.urllib.request.urlopen")
    def test_http_get_403_retries(self, urlopen, sleep):
        urlopen.side_effect = [self._http_err(403), self._ok(b"abc")]
        self.assertEqual(detect.http_get("https://naide.ee", timeout=10, retries=2, delay=0.01), b"abc")

    @mock.patch("detect_isikkooseis.time.sleep")
    @mock.patch("detect_isikkooseis._curl_get")
    @mock.patch("detect_isikkooseis.urllib.request.urlopen")
    def test_http_get_ssl_handshake_fails_fast(self, urlopen, curl_get, sleep):
        urlopen.side_effect = detect.urllib.error.URLError(ssl.SSLError("handshake operation timed out"))
        curl_get.return_value = None
        self.assertIsNone(detect.http_get("https://naide.ee", timeout=10, retries=2, delay=0.01))
        self.assertEqual(urlopen.call_count, 1)
        sleep.assert_not_called()

    @mock.patch("detect_isikkooseis._curl_get")
    @mock.patch("detect_isikkooseis.urllib.request.urlopen")
    def test_http_get_curl_fallback_on_timeout(self, urlopen, curl_get):
        urlopen.side_effect = detect.urllib.error.URLError(TimeoutError("timed out"))
        curl_get.return_value = b"abc"
        self.assertEqual(detect.http_get("https://naide.ee", timeout=10, retries=2), b"abc")
        curl_get.assert_called_once()

    @mock.patch("detect_isikkooseis.time.sleep")
    @mock.patch("detect_isikkooseis._curl_get")
    @mock.patch("detect_isikkooseis.urllib.request.urlopen")
    def test_http_get_timeout_fails_fast_after_curl(self, urlopen, curl_get, sleep):
        urlopen.side_effect = detect.urllib.error.URLError(TimeoutError("timed out"))
        curl_get.return_value = None
        self.assertIsNone(detect.http_get("https://naide.ee", timeout=10, retries=4, delay=0.01))
        # Timeout = aeglane server: pärast curl fallbacki ei korrata urllib-päringuid.
        self.assertEqual(urlopen.call_count, 1)
        curl_get.assert_called_once()
        sleep.assert_not_called()

    def test_failure_kind_connection_refused(self):
        err = detect.urllib.error.URLError(ConnectionRefusedError(111, "Connection refused"))
        self.assertEqual(detect._failure_kind(err), "connection_refused")

    def test_failure_kind_ssl_handshake(self):
        err = detect.urllib.error.URLError(ssl.SSLError("handshake operation timed out"))
        self.assertEqual(detect._failure_kind(err), "ssl_handshake")

    def test_failure_kind_http(self):
        self.assertEqual(detect._failure_kind(self._http_err(404)), "http_404")

    @mock.patch("builtins.print")
    def test_health_warning_when_no_work(self, print_):
        detect._emit_health_warnings(0, 0, 0)
        self.assertTrue(any("::warning::" in str(c) for c in print_.call_args_list))

    @mock.patch("builtins.print")
    def test_health_warning_when_high_failure(self, print_):
        detect._emit_health_warnings(100, 0, 60)
        self.assertTrue(any("::warning::" in str(c) for c in print_.call_args_list))

    @mock.patch("builtins.print")
    def test_no_health_warning_on_tiny_sample(self, print_):
        # Päeva lõpus jäi järele 2 lehte ja mõlemad ebaõnnestusid (754 oli juba
        # kontrollitud) – see ei ole „suur osa lehtedest" ja ei tohi hoiatada.
        detect._emit_health_warnings(2, 754, 2)
        print_.assert_not_called()

    @mock.patch("builtins.print")
    def test_no_health_warning_when_healthy(self, print_):
        detect._emit_health_warnings(361, 56, 32)
        print_.assert_not_called()

    @mock.patch("detect_isikkooseis.http_get")
    def test_download_snapshot_rejects_missing_marker(self, http_get):
        http_get.return_value = b"Wayback Machine has not archived that URL"
        self.assertIsNone(detect.download_snapshot(
            "https://web.archive.org/web/20260101120000/https://naide.ee", timeout=10, delay=0.01))

    @mock.patch("detect_isikkooseis.http_get")
    def test_cdx_previous_latest_before(self, http_get):
        http_get.return_value = json.dumps([
            ["timestamp", "original"],
            ["20260101000000", "https://naide.ee"],
            ["20260102000000", "https://naide.ee"],
        ]).encode()
        self.assertEqual(
            detect.cdx_previous("https://naide.ee", "20260103000000", timeout=10, delay=0.01),
            ("20260102000000", "https://naide.ee"))

    @mock.patch("detect_isikkooseis.http_get")
    def test_cdx_domain_prefetch_avoids_per_url_query(self, http_get):
        # Domeeni-eelvaade annab ajatemplid ühe päringuga; üksikpäringut ei tehta.
        http_get.return_value = json.dumps([
            ["timestamp", "original"],
            ["20260102000000", "https://naide.ee/kontakt"],
            ["20260103000000", "https://naide.ee/kontakt"],
        ]).encode()
        got = detect.cdx_previous("https://naide.ee/kontakt", "20260103000000",
                                  timeout=10, delay=0.01)
        self.assertEqual(got, ("20260102000000", "https://naide.ee/kontakt"))
        self.assertEqual(http_get.call_count, 1)
        self.assertIn("matchType=domain", http_get.call_args[0][0])

    @mock.patch("detect_isikkooseis.http_get")
    def test_cdx_domain_prefetch_falls_back_when_too_big(self, http_get):
        # Limiit täis -> eelvaadet ei usaldata, tehakse üksikpäring.
        big = [["timestamp", "original"]] + [
            ["2026010%d000000" % (i % 9), "https://naide.ee/p%d" % i]
            for i in range(detect._CDX_DOMAIN_MAX_ROWS + 5)
        ]
        http_get.return_value = json.dumps(big).encode()
        detect.cdx_previous("https://naide.ee/kontakt", "20260103000000",
                            timeout=10, delay=0.01)
        detect.cdx_previous("https://naide.ee/kontakt", "20260103000000",
                            timeout=10, delay=0.01)
        # esimene päring = domeeni eelvaade, teine = üksikpäring (cache'i ei kirjutatud)
        self.assertGreaterEqual(http_get.call_count, 2)
        self.assertIn("matchType=domain", http_get.call_args_list[0][0][0])
        self.assertNotIn("matchType=domain", http_get.call_args_list[1][0][0])

    def test_domain_of_strips_www(self):
        self.assertEqual(detect._domain_of("https://www.naide.ee/kontakt"), "naide.ee")
        self.assertEqual(detect._domain_of("https://naide.ee"), "naide.ee")

    @mock.patch("detect_isikkooseis.http_get")
    def test_cdx_previous_none(self, http_get):
        http_get.return_value = json.dumps([["timestamp", "original"]]).encode()
        self.assertIsNone(detect.cdx_previous("https://naide.ee", "20260103000000", timeout=10, delay=0.01))


# ---------------------------------------------------------------------------
# Kohalik lugemisrežiim
# ---------------------------------------------------------------------------
class LocalEntriesTest(unittest.TestCase):
    def test_build_from_html_folder(self):
        with tempfile.TemporaryDirectory() as d:
            cur = os.path.join(d, "cur")
            os.makedirs(cur)
            with open(os.path.join(cur, "0001_Riigikohus_20260101120000_abc123.html"),
                      "w", encoding="utf-8") as fh:
                fh.write("<html></html>")
            entries, prev = detect.read_local_entries(cur, None, None)
            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0]["nimetus"], "Riigikohus")
            self.assertEqual(entries[0]["wayback_ts"], "20260101120000")
            self.assertEqual(prev, {})


# ---------------------------------------------------------------------------
# Ühe lehe analüüs (mockitud võrk)
# ---------------------------------------------------------------------------
class AnalyzeEntryTest(unittest.TestCase):
    def _entry(self):
        return {
            "nimetus": "Riigikohus",
            "url": "https://naide.ee/kontakt",
            "final_url": "https://naide.ee/kontakt",
            "ava_url": "https://web.archive.org/web/20260102120000/https://naide.ee/kontakt",
            "wayback_ts": "20260102120000",
        }

    @staticmethod
    def _html(n: int) -> bytes:
        rows = "".join(
            '<div data-employee-name="Isik %d" data-position-name="Spetsialist"></div>' % i
            for i in range(n))
        return rows.encode()

    @mock.patch("detect_isikkooseis.cdx_previous")
    @mock.patch("detect_isikkooseis.download_snapshot")
    def test_first_run_finds_previous_from_cdx(self, download, cdx):
        download.return_value = self._html(5)
        cdx.return_value = ("20260101120000", "https://naide.ee/kontakt")
        args = mock.MagicMock(timeout=10, delay=0.1)
        cur, prev, prev_ts = detect.analyze_entry(self._entry(), {}, {}, args, None)
        self.assertIsNotNone(cur)
        self.assertEqual(cur["isikute_arv"], 5)
        self.assertIsNotNone(prev)
        self.assertEqual(prev_ts, "20260101120000")

    @mock.patch("detect_isikkooseis.download_snapshot")
    def test_uses_baseline_as_previous(self, download):
        download.return_value = self._html(5)
        baseline = {
            "https://naide.ee/kontakt": {
                "wayback_ts": "20260101120000",
                "iso": "2026-01-01T12:00:00Z",
                "koosseisu_sha": "x",
                "ametite_sha": "y",
                "isikute_arv": 4,
                "meetod": "struktuur",
                "viimane_kontroll_iso": "2026-01-01T12:00:00Z",
            }
        }
        args = mock.MagicMock(timeout=10, delay=0.1)
        cur, prev, prev_ts = detect.analyze_entry(self._entry(), baseline, {}, args, None)
        self.assertIsNotNone(cur)
        self.assertIsNotNone(prev)
        self.assertEqual(prev["isikute_arv"], 4)
        self.assertEqual(prev_ts, "20260101120000")

    @mock.patch("detect_isikkooseis.download_snapshot")
    def test_download_failure(self, download):
        download.return_value = None
        args = mock.MagicMock(timeout=10, delay=0.1)
        cur, prev, prev_ts = detect.analyze_entry(self._entry(), {}, {}, args, None)
        self.assertIsNone(cur)


# ---------------------------------------------------------------------------
# Peaprotsess (kohalik režiim, võrguvaba end-to-end)
# ---------------------------------------------------------------------------
class MainLocalTest(unittest.TestCase):
    def _write(self, d, name, people):
        rows = "".join(
            '<div data-employee-name="%s" data-position-name="Spetsialist"></div>' % p
            for p in people)
        path = os.path.join(d, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(rows)
        return path

    @mock.patch("sys.argv", ["detect_isikkooseis.py"])
    def test_main_local_detects_change(self):
        with tempfile.TemporaryDirectory() as d:
            cur = os.path.join(d, "cur")
            prev = os.path.join(d, "prev")
            os.makedirs(cur)
            os.makedirs(prev)
            # NB! k-anonüümsuse lävi on K_ANONYMITY=5: alla selle jäävaid
            # lahtreid ei võrrelda ega avaldata. Kasutame seetõttu 6 -> 5
            # muutust, mis jääb üle läve.
            self._write(cur, "0001_Riigikohus_20260102120000_aaa.html",
                        ["Jüri Tamm", "Mari Kask", "Peeter Pähkel",
                         "Liisa Leht", "Toomas Teder", "Kati Kask"])
            self._write(prev, "0001_Riigikohus_20260101120000_bbb.html",
                        ["Jüri Tamm", "Mari Kask", "Peeter Pähkel",
                         "Liisa Leht", "Toomas Teder"])

            baseline = os.path.join(d, "baseline.tsv")
            cdx_cache = os.path.join(d, "cdx-cache.tsv")
            jfile = os.path.join(d, "history.json")
            rss = os.path.join(d, "feed.xml")
            md = os.path.join(d, "CHANGELOG.md")
            jfeed = os.path.join(d, "feed.json")
            csvfile = os.path.join(d, "muudatused.csv")
            timeline = os.path.join(d, "timeline.tsv")
            timeline_json = os.path.join(d, "timeline.json")
            structure = os.path.join(d, "structure.tsv")
            argv = [
                "detect_isikkooseis.py",
                "--local-current", cur,
                "--local-previous", prev,
                "--baseline", baseline,
                "--cdx-cache", cdx_cache,
                "--json", jfile,
                "--rss", rss,
                "--changelog", md,
                "--json-feed", jfeed,
                "--csv", csvfile,
                "--timeline", timeline,
                "--timeline-json", timeline_json,
                "--structure", structure,
                "--workers", "1",
            ]
            with mock.patch("sys.argv", argv):
                rc = detect.main()
            self.assertEqual(rc, 0)
            self.assertTrue(os.path.exists(jfile))
            # Uued väljundid (JSON Feed, CSV) peavad samuti tekkima – ja
            # temp-kataloogi, mitte repositooriumi exports/ alla.
            self.assertTrue(os.path.exists(jfeed))
            self.assertTrue(os.path.exists(csvfile))
            with open(jfile, encoding="utf-8") as fh:
                history = json.load(fh)
            # 6 -> 5 muutus on tuvastatud ja emiteeritud (üle k-anonüümsuse läve).
            self.assertTrue(any(it.get("staatus") == "muutus" for it in history["items"]))


if __name__ == "__main__":
    unittest.main()
