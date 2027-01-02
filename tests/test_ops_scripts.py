# -*- coding: utf-8 -*-
"""Operatsiooniskriptide testid: dns_check, watchlist_log, backfill_timeline, pr_url_check."""
import json
import os
import socket
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import backfill_structure  # noqa: E402
import backfill_timeline  # noqa: E402
import detect_isikkooseis as detect  # noqa: E402
import dns_check  # noqa: E402
import pr_url_check  # noqa: E402
import watchlist_log  # noqa: E402


# ---------------------------------------------------------------------------
# dns_check
# ---------------------------------------------------------------------------
class DnsCheckTest(unittest.TestCase):
    def test_host_of_strips_www(self):
        self.assertEqual(dns_check.host_of("https://www.naide.ee/kontakt"), "naide.ee")
        self.assertEqual(dns_check.host_of("https://naide.ee"), "naide.ee")
        self.assertEqual(dns_check.host_of(""), "")

    def test_dead_domain_detected_in_run(self):
        with tempfile.TemporaryDirectory() as d:
            master = os.path.join(d, "master.txt")
            with open(master, "w", encoding="utf-8") as fh:
                fh.write("# ===== Eesti avalik veeb =====\n")
                fh.write("https://kadunud.ee/kontakt\n")
                fh.write("https://terve.ee/\n")

            def checker(host, timeout=5.0):
                if host == "kadunud.ee":
                    return {"domeen": host, "ok": False, "viga": "domeen ei resolvi (NXDOMAIN)"}
                return {"domeen": host, "ok": True, "viga": ""}

            out = dns_check.run([master], workers=2, timeout=1.0, checker=checker)
        self.assertEqual(out["kontrollitud"], 2)
        self.assertEqual(out["ei_resolvi"], 1)
        dead = [r for r in out["domeenid"] if not r["ok"]]
        self.assertEqual(dead[0]["domeen"], "kadunud.ee")
        self.assertEqual(out["schema"], "eesti-veebiarhiiv/dns")

    def test_gaierror_codes(self):
        real = socket.getaddrinfo

        def fake_getaddrinfo(host, port, *a, **kw):
            if host == "kadunud.ee":
                raise socket.gaierror(socket.EAI_NONAME, "Name or service not known")
            if host == "ajutine.ee":
                raise socket.gaierror(socket.EAI_AGAIN, "Temporary failure in name resolution")
            return []

        socket.getaddrinfo = fake_getaddrinfo
        try:
            self.assertFalse(dns_check.check_host("kadunud.ee")["ok"])
            self.assertTrue(dns_check.check_host("ajutine.ee")["ok"])
            self.assertTrue(dns_check.check_host("terve.ee")["ok"])
        finally:
            socket.getaddrinfo = real


# ---------------------------------------------------------------------------
# watchlist_log
# ---------------------------------------------------------------------------
class WatchlistLogTest(unittest.TestCase):
    def test_first_run_creates_no_events(self):
        with tempfile.TemporaryDirectory() as d:
            master = os.path.join(d, "master.txt")
            with open(master, "w", encoding="utf-8") as fh:
                fh.write("https://a.ee/\nhttps://b.ee/\n")
            entries = watchlist_log.run([master], os.path.join(d, "state.tsv"),
                                        os.path.join(d, "log.tsv"), iso="2026-01-01T00:00:00Z")
            self.assertEqual(entries, [])
            state = watchlist_log.read_state(os.path.join(d, "state.tsv"))
            self.assertEqual(sorted(state), ["https://a.ee/", "https://b.ee/"])

    def test_add_and_remove_detected(self):
        with tempfile.TemporaryDirectory() as d:
            master = os.path.join(d, "master.txt")
            state = os.path.join(d, "state.tsv")
            log = os.path.join(d, "log.tsv")
            with open(master, "w", encoding="utf-8") as fh:
                fh.write("https://a.ee/\nhttps://b.ee/\n")
            watchlist_log.run([master], state, log, iso="2026-01-01T00:00:00Z")

            with open(master, "w", encoding="utf-8") as fh:
                fh.write("https://a.ee/\nhttps://c.ee/\n")
            entries = watchlist_log.run([master], state, log, iso="2026-01-08T00:00:00Z")
            events = {(e["sundmus"], e["url"]) for e in entries}
            self.assertEqual(events, {("lisandus", "https://c.ee/"), ("eemaldus", "https://b.ee/")})
            logged = watchlist_log.read_log(log)
            self.assertEqual(len(logged), 2)


# ---------------------------------------------------------------------------
# backfill_timeline
# ---------------------------------------------------------------------------
class BackfillTest(unittest.TestCase):
    def setUp(self):
        detect._TIMELINE.clear()

    def test_pick_spread_even(self):
        pts = [(str(i), "https://a.ee") for i in range(10)]
        picked = backfill_timeline.pick_spread(pts, 4)
        self.assertEqual(len(picked), 4)
        self.assertEqual(picked[0][0], "0")
        self.assertEqual(picked[-1][0], "9")

    def test_pick_spread_returns_all_when_few(self):
        pts = [("1", "u"), ("2", "u")]
        self.assertEqual(backfill_timeline.pick_spread(pts, 6), pts)

    def test_select_candidates_prefers_empty_timeline(self):
        rows = [
            {"final_url": "https://a.ee", "nimetus": "A", "alarühm": "Riik - Ametid"},
            {"final_url": "https://b.ee", "nimetus": "B", "alarühm": "Riik - Ametid"},
        ]
        timeline = {"https://a.ee": [("1", 10), ("2", 11)]}
        cands = backfill_timeline.select_candidates(rows, timeline, limit=1, max_points=6)
        self.assertEqual([c["url"] for c in cands], ["https://b.ee"])

    def test_backfill_one_adds_points(self):
        cand = {"url": "https://naide.ee/kontakt", "nimi": "Näide", "alarühm": "Riik - Ametid"}
        cdx_rows = json.dumps([
            ["timestamp", "original"],
            ["20260101000000", "https://naide.ee/kontakt"],
            ["20260201000000", "https://naide.ee/kontakt"],
        ]).encode()
        added = backfill_timeline.backfill_one(
            cand, "20251201000000", "20260301000000", 6, 1, 0.0, None,
            fetch_cdx=lambda *a, **kw: cdx_rows,
            fetch_html=lambda ts, orig: b"<html></html>",
            fingerprint_fn=lambda raw, fname, src: {"isikute_arv": 12, "meetod": "tabel"})
        self.assertEqual(added, 2)
        self.assertEqual(len(detect._TIMELINE["https://naide.ee/kontakt"]), 2)

    def test_backfill_respects_anonymity_threshold(self):
        cand = {"url": "https://vaike.ee", "nimi": "Väike", "alarühm": "Riik - Ametid"}
        cdx_rows = json.dumps([["timestamp", "original"],
                               ["20260101000000", "https://vaike.ee"]]).encode()
        added = backfill_timeline.backfill_one(
            cand, "20251201000000", "20260301000000", 6, 1, 0.0, None,
            fetch_cdx=lambda *a, **kw: cdx_rows,
            fetch_html=lambda ts, orig: b"<html></html>",
            fingerprint_fn=lambda raw, fname, src: {"isikute_arv": 3, "meetod": "tabel"})
        self.assertEqual(added, 0)
        self.assertNotIn("https://vaike.ee", detect._TIMELINE)

    def test_security_group_needs_higher_threshold(self):
        self.assertEqual(backfill_timeline.min_roster_for("Riik - Jõustruktuurid ja staabid"),
                         detect.SECURITY_MIN_ROSTER)
        self.assertEqual(backfill_timeline.min_roster_for("Riik - Ametid"), detect.K_ANONYMITY)



class BackfillStructureAttemptsTest(unittest.TestCase):
    """Katseloendur: korduvalt ebaõnnestuv kirje ei tohi backfill'i blokeerida."""

    def test_save_and_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "katsed.tsv")
            attempts = {"20260101120000\thttps://a.ee/": 2}
            backfill_structure.save_attempts(path, attempts)
            got = backfill_structure.load_attempts(path)
            self.assertEqual(got, attempts)

    def test_load_missing_and_garbage(self):
        self.assertEqual(backfill_structure.load_attempts("/puudub/katsed.tsv"), {})
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "katsed.tsv")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("# päis\nprügi\n\nurl\t1\tmitte-arv\n")
            self.assertEqual(backfill_structure.load_attempts(path), {})

    def test_order_candidates_prefers_fewer_attempts(self):
        items = [
            {"final_url": "https://uus.ee/", "snapshot_parast_iso": "2026-03-01T00:00:00Z"},
            {"final_url": "https://vana.ee/", "snapshot_parast_iso": "2026-01-01T00:00:00Z"},
        ]
        attempts = {backfill_structure._item_key(items[0]): 2}
        ordered, skipped = backfill_structure.order_candidates(items, attempts)
        self.assertEqual(skipped, 0)
        self.assertEqual([i["final_url"] for i in ordered],
                         ["https://vana.ee/", "https://uus.ee/"])

    def test_order_candidates_drops_exhausted(self):
        it = {"final_url": "https://halb.ee/", "snapshot_parast_iso": "2026-01-01T00:00:00Z"}
        ordered, skipped = backfill_structure.order_candidates(
            [it], {backfill_structure._item_key(it): backfill_structure.MAX_ATTEMPTS})
        self.assertEqual((ordered, skipped), ([], 1))

    def test_item_key_uses_ts_and_url(self):
        it = {"snapshot_parast_iso": "2026-01-01T12:00:00Z", "final_url": "https://a.ee/"}
        self.assertEqual(backfill_structure._item_key(it),
                         "2026-01-01T12:00:00Z\thttps://a.ee/")

    def test_main_skips_exhausted_items_and_counts_attempts(self):
        items = []
        for i in range(3):
            items.append({
                "staatus": "muutus", "asutus": "Asutus %d" % i,
                "final_url": "https://a%d.ee/" % i,
                "snapshot_parast_iso": "2026-01-%02dT00:00:00Z" % (i + 1),
                "snapshot_enne_url": "https://web.archive.org/web/1/x",
                "snapshot_parast_url": "https://web.archive.org/web/2/x",
            })
        with tempfile.TemporaryDirectory() as d:
            json_path = os.path.join(d, "muudatused.json")
            att_path = os.path.join(d, "katsed.tsv")
            with open(json_path, "w", encoding="utf-8") as fh:
                json.dump({"items": items}, fh)
            # esimene kirje on juba 5 korda ebaõnnestunud → jäetakse kõrvale
            backfill_structure.save_attempts(
                att_path, {backfill_structure._item_key(items[0]): 5})

            seen = []

            def fake_fill(it, timeout, delay, limiter, **kw):
                seen.append(it["final_url"])
                return False

            old_fill = backfill_structure.fill_item
            backfill_structure.fill_item = fake_fill
            try:
                old_argv = sys.argv
                sys.argv = ["backfill_structure.py", "--json", json_path,
                            "--attempts", att_path, "--limit", "2", "--delay", "0"]
                try:
                    self.assertEqual(backfill_structure.main(), 0)
                finally:
                    sys.argv = old_argv
            finally:
                backfill_structure.fill_item = old_fill

            # vähem proovitud ette; sama arvu juures uuemad (a2) enne
            self.assertEqual(seen, ["https://a2.ee/", "https://a1.ee/"])
            got = backfill_structure.load_attempts(att_path)
            self.assertEqual(got[backfill_structure._item_key(items[1])], 1)
            self.assertEqual(got[backfill_structure._item_key(items[2])], 1)

class PrUrlCheckSafetyTest(unittest.TestCase):
    """Argument injection (SonarCloud pythonsecurity:S8705) kaitse testid.

    Kaitse põhimõte: kasutaja sisend ei jõua subprocess'i argumentideni –
    lubatud ref-nimed ja failinimed on konstandid (REF_LITERALS, SAFE_FILES).
    """

    def test_ref_allowlist_contains_only_safe_literals(self):
        self.assertIn("origin/main", pr_url_check.REF_LITERALS)
        self.assertIn("HEAD", pr_url_check.REF_LITERALS)
        for key, value in pr_url_check.REF_LITERALS.items():
            self.assertEqual(key, value)                       # literaal -> literaal
            self.assertFalse(value.startswith("-"), value)
            self.assertRegex(value, r"^[A-Za-z0-9][A-Za-z0-9._/-]*$")

    def test_unknown_or_malicious_ref_rejected(self):
        for bad in ("--output=/tmp/x", "-c", "main; rm -rf /", "", "a b",
                    "origin/feature", "main;id"):
            self.assertIsNone(pr_url_check.resolve_base(bad), bad)
        # ümber olev tühik ei tee ref-ist midagi muud (otsing on literaalitabelist)
        self.assertEqual(pr_url_check.resolve_base(" main "),
                         pr_url_check.resolve_base("main"))

    def test_safe_files_filters_dangerous_names(self):
        with tempfile.TemporaryDirectory() as d:
            for name in ("master.txt", "community.txt"):
                open(os.path.join(d, name), "w").close()
            got = pr_url_check.safe_files(
                ["master.txt", "community.txt", "--exec=sh", "../etc/passwd", "olematu.txt"], d)
            self.assertEqual(got, ["master.txt", "community.txt"])

    def test_safe_files_returns_literals_from_constant(self):
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, "master.txt"), "w").close()
            got = pr_url_check.safe_files(["master.txt"], d)
            self.assertEqual(got, list(pr_url_check.SAFE_FILES[:1]))

    def test_added_urls_with_malicious_base_returns_empty(self):
        self.assertEqual(pr_url_check.added_urls("--output=/tmp/hack", ["master.txt"]), [])

    def test_added_urls_with_malicious_file_returns_empty(self):
        self.assertEqual(pr_url_check.added_urls("HEAD", ["--exec=sh"]), [])


class PrUrlCheckGitTest(unittest.TestCase):
    """Päris git-hoidla: kas turbekaitse järel funktsionaalsus ikka töötab."""

    @staticmethod
    def _git(cwd, *args):
        return subprocess.run(["git"] + list(args), cwd=cwd, check=True,
                              capture_output=True, text=True)

    def test_added_urls_finds_new_line(self):
        with tempfile.TemporaryDirectory() as d:
            self._git(d, "init", "-q", "-b", "main")
            self._git(d, "config", "user.email", "t@example.com")
            self._git(d, "config", "user.name", "Test")
            with open(os.path.join(d, "master.txt"), "w", encoding="utf-8") as fh:
                fh.write("https://a.ee/\n")
            self._git(d, "add", "master.txt")
            self._git(d, "commit", "-qm", "init")
            self._git(d, "checkout", "-qb", "feature")
            with open(os.path.join(d, "master.txt"), "a", encoding="utf-8") as fh:
                fh.write("https://uus.ee/kontakt # Uus leht\n")
            self._git(d, "add", "master.txt")
            self._git(d, "commit", "-qm", "lisa")

            # base on lubatud ref-nimi (origin/main või main), mitte suvaline SHA
            got = pr_url_check.added_urls("main", ["master.txt"], cwd=d)
            self.assertEqual(got, ["https://uus.ee/kontakt"])

    def test_resolve_base_returns_hex_sha(self):
        with tempfile.TemporaryDirectory() as d:
            self._git(d, "init", "-q", "-b", "main")
            self._git(d, "config", "user.email", "t@example.com")
            self._git(d, "config", "user.name", "Test")
            open(os.path.join(d, "master.txt"), "w").close()
            self._git(d, "add", "master.txt")
            self._git(d, "commit", "-qm", "init")
            sha = pr_url_check.resolve_base("HEAD", cwd=d)
            self.assertIsNotNone(sha)
            self.assertRegex(sha, r"^[0-9a-f]{7,40}$")


# ---------------------------------------------------------------------------
# backfill_structure
# ---------------------------------------------------------------------------
class BackfillStructureTest(unittest.TestCase):
    def _item(self, **kw):
        it = {
            "staatus": "muutus",
            "asutus": "Näidis",
            "snapshot_enne_url": "https://web.archive.org/web/1/a",
            "snapshot_parast_url": "https://web.archive.org/web/2/a",
        }
        it.update(kw)
        return it

    def test_fill_item_computes_counts(self):
        it = self._item()
        a = {"read": 10, "epost": 2, "telefon": 1, "link": 5, "pilt": 3}
        b = {"read": 12, "epost": 3, "telefon": 0, "link": 6, "pilt": 3}
        seq = {"https://web.archive.org/web/1/a": a, "https://web.archive.org/web/2/a": b}
        ok = backfill_structure.fill_item(
            it, 1, 0.0, None, structure_fn=lambda u: seq.get(u))
        self.assertTrue(ok)
        self.assertEqual(it["muudatused"]["read"], 2)
        self.assertEqual(it["muudatused"]["epost"], 1)
        self.assertEqual(it["muudatused"]["telefon"], -1)

    def test_fill_item_skips_when_present(self):
        it = self._item(muudatused={"read": 1})
        self.assertFalse(backfill_structure.fill_item(it, 1, 0.0, None,
                                                      structure_fn=lambda u: {"read": 1}))

    def test_fill_item_skips_non_change(self):
        it = self._item(staatus="kahtlane")
        self.assertFalse(backfill_structure.fill_item(it, 1, 0.0, None,
                                                      structure_fn=lambda u: {"read": 1}))

    def test_fill_item_handles_missing_snapshot(self):
        it = self._item()
        self.assertFalse(backfill_structure.fill_item(
            it, 1, 0.0, None, structure_fn=lambda u: None))
        self.assertNotIn("muudatused", it)

    def test_structure_from_url_decodes_html(self):
        raw = b"<p>Mari Kask, mari@naide.ee</p><a href='/x'>x</a>"
        got = backfill_structure.structure_from_url(
            "https://web.archive.org/web/1/a", 1, 0.0, None, fetch=lambda u: raw)
        self.assertEqual(got["epost"], 1)
        self.assertEqual(got["link"], 1)

    def test_structure_from_url_empty_url(self):
        self.assertIsNone(backfill_structure.structure_from_url(
            "", 1, 0.0, None, fetch=lambda u: b""))


# ---------------------------------------------------------------------------
# pr_url_check
# ---------------------------------------------------------------------------
class PrUrlCheckTest(unittest.TestCase):
    def test_report_marks_ok_and_problems(self):
        urls = ["https://ok.ee/", "https://katki.ee/"]

        def http_fn(url):
            return (200, url) if url.startswith("https://ok") else (0, "DNS viga")

        def wayback_fn(url):
            return "20261220000000" if url.startswith("https://ok") else ""

        report, problems = pr_url_check.build_report(
            urls, {"https://ok.ee/": 1}, http_fn=http_fn, wayback_fn=wayback_fn)
        self.assertEqual(problems, 1)
        self.assertIn("✅ 200", report)
        self.assertIn("❌", report)
        self.assertIn("ei vasta", report)

    def test_report_flags_duplicates(self):
        report, problems = pr_url_check.build_report(
            ["https://dup.ee/"], {"https://dup.ee/": 3},
            http_fn=lambda u: (200, u), wayback_fn=lambda u: "")
        self.assertEqual(problems, 1)
        self.assertIn("3x", report)

    def test_report_empty_for_no_urls(self):
        self.assertEqual(pr_url_check.build_report([], {}), ("", 0))

    def test_existing_urls_counts(self):
        with tempfile.TemporaryDirectory() as d:
            master = os.path.join(d, "master.txt")
            with open(master, "w", encoding="utf-8") as fh:
                fh.write("https://a.ee/\nhttps://a.ee/\nhttps://b.ee/\n")
            counts = pr_url_check.existing_urls([master])
            self.assertEqual(counts["https://a.ee"], 2)
            self.assertEqual(counts["https://b.ee"], 1)


if __name__ == "__main__":
    unittest.main()
