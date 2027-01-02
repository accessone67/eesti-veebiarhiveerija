# -*- coding: utf-8 -*-
"""archive.sh puhaste funktsioonide testid.

archive.sh on üks pikk skript, mille põhiprotsess käivitatakse alles faili
lõpus ('# Põhiprotsess'). Testid laadivad ainult funktsioonide definitsioonide
osa (enne põhiprotsessi) ja kutsuvad puhasfunktsioone bash'i alamprotsessis.
"""
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCHIVE = os.path.join(ROOT, "archive.sh")


def _functions_only_source() -> str:
    """Tagastab archive.sh sisu kuni '# Põhiprotsess' pealkirjani (ainult defid + seaded)."""
    with open(ARCHIVE, encoding="utf-8") as fh:
        lines = fh.readlines()
    for i, line in enumerate(lines):
        if line.strip() == "# Põhiprotsess":
            return "".join(lines[:i])
    return "".join(lines)


class ArchiveFnTest(unittest.TestCase):
    SRC = None

    @classmethod
    def setUpClass(cls):
        fd, cls.SRC = tempfile.mkstemp(suffix=".sh", text=True)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(_functions_only_source())

    @classmethod
    def tearDownClass(cls):
        if cls.SRC:
            os.unlink(cls.SRC)

    def run_fn(self, expr, env=None):
        e = dict(os.environ)
        e["SRC"] = self.SRC
        if env:
            e.update(env)
        proc = subprocess.run(
            ["bash", "-c", 'source "${SRC}"; ' + expr],
            env=e, capture_output=True, text=True, timeout=30)
        return proc


class TextTest(ArchiveFnTest):
    def test_clean_err_pipe_to_space(self):
        self.assertEqual(self.run_fn('clean_err "a|b c"').stdout, "a b c")

    def test_clean_label_collapses_double_space(self):
        self.assertEqual(self.run_fn('clean_label "a|b"').stdout, "a b")

    def test_default_label_strips_scheme_and_www(self):
        self.assertEqual(self.run_fn('default_label "https://www.naide.ee/kontakt"').stdout, "naide.ee/kontakt")

    def test_md_url_parentheses(self):
        self.assertEqual(self.run_fn('md_url "https://naide.ee/a(b)c"').stdout, "https://naide.ee/a%28b%29c")

    def test_md_text_escapes_pipe(self):
        self.assertEqual(self.run_fn('md_text "a|b"').stdout, "a\\|b")

    def test_html_escape(self):
        self.assertEqual(
            self.run_fn('html_escape "<a & \\"b\\">"').stdout,
            "&lt;a &amp; &quot;b&quot;&gt;")

    def test_ext_link(self):
        self.assertEqual(
            self.run_fn('ext_link "naide.ee/a&b"').stdout,
            '<a href="https://naide.ee/a&amp;b" target="_blank" rel="noopener noreferrer">naide.ee/a&amp;b</a>')

    def test_xml_escape(self):
        self.assertEqual(
            self.run_fn('xml_escape "a&b<c>\\"d\'e"').stdout,
            "a&amp;b&lt;c&gt;&quot;d&apos;e")


class ValidateTest(ArchiveFnTest):
    def test_valid_url_ok(self):
        r = self.run_fn('valid_url "https://naide.ee/kontakt" && echo OK')
        self.assertEqual(r.stdout.strip(), "OK")

    def test_valid_url_rejects_space(self):
        r = self.run_fn('valid_url "https://naide.ee/ bad" && echo OK || echo BAD')
        self.assertEqual(r.stdout.strip(), "BAD")

    def test_valid_url_rejects_no_scheme(self):
        r = self.run_fn('valid_url "naide.ee/kontakt" && echo OK || echo BAD')
        self.assertEqual(r.stdout.strip(), "BAD")

    def test_valid_url_rejects_semicolon(self):
        r = self.run_fn('valid_url "https://naide.ee/a;rm" && echo OK || echo BAD')
        self.assertEqual(r.stdout.strip(), "BAD")


class ErrorTest(ArchiveFnTest):
    def test_classify_not_found(self):
        r = self.run_fn('classify_error "error:not-found"; echo $?')
        self.assertEqual(r.stdout.strip(), "2")

    def test_classify_robots(self):
        r = self.run_fn('classify_error "error:robots-txt"; echo $?')
        self.assertEqual(r.stdout.strip(), "4")

    def test_classify_transient(self):
        r = self.run_fn('classify_error "midagi muud"; echo $?')
        self.assertEqual(r.stdout.strip(), "1")

    def test_human_error_404(self):
        self.assertEqual(self.run_fn('human_error "error:not-found"').stdout.strip(), "Lehte ei eksisteeri enam (404/410)")

    def test_human_error_451(self):
        self.assertEqual(self.run_fn('human_error "error:unavailable-for-legal-reasons"').stdout.strip(), "Õiguslik piirang (451)")

    def test_human_error_429(self):
        self.assertEqual(self.run_fn('human_error "error:too-many-daily-captures"').stdout.strip(), "Wayback Machine'i päringulimiit (429)")

    def test_human_error_default(self):
        self.assertEqual(self.run_fn('human_error "midagi arusaamatut"').stdout.strip(), "Veebiserver ei vastanud õigeaegselt (ajutine tõrge)")

    def test_event_human(self):
        self.assertEqual(self.run_fn('event_human "COMMENTED_OUT"').stdout.strip(), "Link peatati (korduvad tõrked)")

    def test_event_human_unknown(self):
        self.assertEqual(self.run_fn('event_human "X"').stdout.strip(), "X")


class FormatTest(ArchiveFnTest):
    def test_progress_bar(self):
        self.assertEqual(self.run_fn('progress_bar 3 5').stdout, "███░░")

    def test_csv_field_plain(self):
        self.assertEqual(self.run_fn('csv_field "abc"').stdout, "abc")

    def test_csv_field_comma(self):
        self.assertEqual(self.run_fn('csv_field "a,b"').stdout, '"a,b"')

    def test_csv_field_quote(self):
        self.assertEqual(self.run_fn('csv_field "a\\"b"').stdout, '"a""b"')

    def test_csv_row(self):
        self.assertEqual(self.run_fn('csv_row "a" "b,c" "d"').stdout, 'a,"b,c",d\n')

    def test_utc_iso_epoch(self):
        self.assertEqual(self.run_fn('utc_iso "0"').stdout, "1970-01-01T00:00:00Z")


class ScheduleTest(ArchiveFnTest):
    ENV = {"SCHEDULE_MINUTE_UTC": "41", "SCHEDULE_HOURS_UTC": "1,7,13,19"}

    def test_schedule_hours_text(self):
        self.assertEqual(
            self.run_fn("schedule_hours_text", self.ENV).stdout,
            "01:41 ja 07:41 ja 13:41 ja 19:41 UTC")

    def test_schedule_hours_single(self):
        env = {"SCHEDULE_MINUTE_UTC": "41", "SCHEDULE_HOURS_UTC": "1"}
        self.assertEqual(self.run_fn("schedule_hours_text", env).stdout, "01:41 UTC")

    def test_next_check_epoch_is_future(self):
        r = self.run_fn("next_check_epoch", self.ENV)
        self.assertTrue(r.stdout.strip().isdigit())
        self.assertGreater(int(r.stdout.strip()), 0)


class UrlIsPresentTest(ArchiveFnTest):
    def test_present(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "a.txt")
            with open(f, "w", encoding="utf-8") as fh:
                fh.write("https://naide.ee/kontakt\n")
            r = self.run_fn(
                'FILES_ARR=("${F}"); url_is_present "https://naide.ee/kontakt" && echo OK || echo MISSING',
                {"F": f})
            self.assertEqual(r.stdout.strip(), "OK")

    def test_missing(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "a.txt")
            with open(f, "w", encoding="utf-8") as fh:
                fh.write("https://naide.ee/teine\n")
            r = self.run_fn(
                'FILES_ARR=("${F}"); url_is_present "https://naide.ee/kontakt" && echo OK || echo MISSING',
                {"F": f})
            self.assertEqual(r.stdout.strip(), "MISSING")


class UrlStatsTest(ArchiveFnTest):
    def test_stats_accumulate(self):
        r = self.run_fn(
            'declare -A URL_STATS=(); '
            'url_stats_add "https://naide.ee" 1; '
            'url_stats_add "https://naide.ee" 0; '
            'printf "%s" "${URL_STATS[https://naide.ee]}"')
        self.assertEqual(r.stdout, "2\t1")

    def test_undo_removes_one_attempt(self):
        # Taastamiskatse (retry) ei tohi sama URL-i kahte katsena loendada:
        # esimene (ebaõnnestunud) katse võetakse enne korduskatse tulemust tagasi.
        r = self.run_fn(
            'declare -A URL_STATS=(); '
            'url_stats_add "https://naide.ee" 0; '
            'url_stats_undo "https://naide.ee"; '
            'url_stats_add "https://naide.ee" 1; '
            'printf "%s" "${URL_STATS[https://naide.ee]}"')
        self.assertEqual(r.stdout, "1\t1")

    def test_undo_does_not_go_negative(self):
        r = self.run_fn(
            'declare -A URL_STATS=(); '
            'url_stats_undo "https://naide.ee"; '
            'printf "%s" "${URL_STATS[https://naide.ee]:-}"')
        self.assertEqual(r.stdout.strip(), "")


class CommentTest(ArchiveFnTest):
    def test_comment_and_uncomment_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "a.txt")
            with open(f, "w", encoding="utf-8") as fh:
                fh.write("https://naide.ee/kontakt # Asutus\n")

            r = self.run_fn('comment_out_url "${F}" "https://naide.ee/kontakt" && echo OK', {"F": f})
            self.assertEqual(r.stdout.strip(), "OK")
            with open(f, encoding="utf-8") as fh:
                self.assertEqual(fh.read(), "# https://naide.ee/kontakt # Asutus\n")

            r = self.run_fn('uncomment_url "${F}" "https://naide.ee/kontakt" && echo OK', {"F": f})
            self.assertEqual(r.stdout.strip(), "OK")
            with open(f, encoding="utf-8") as fh:
                self.assertEqual(fh.read(), "https://naide.ee/kontakt # Asutus\n")


class UrlEncodeTest(ArchiveFnTest):
    def test_url_encode_spaces(self):
        self.assertEqual(self.run_fn('url_encode "a b"').stdout.strip(), "a%20b")


class EeTimeTest(ArchiveFnTest):
    def test_ee_time_epoch(self):
        # 1767225600 = 2026-01-01 00:00 UTC → EET 02:00.
        r = self.run_fn('ee_time "1767225600"')
        self.assertRegex(r.stdout, r"^01\.01\.2026 02:00")


class ArchiveTodayLoadTest(ArchiveFnTest):
    """archive.today koondfaili (exports/archive-today.tsv) lugemine."""

    def test_loads_counts_and_last(self):
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".tsv", delete=False,
                                         encoding="utf-8") as fh:
            fh.write("# url<TAB>viimane_katse_iso<TAB>http_kood<TAB>olek\n")
            fh.write("https://a.ee/\t2026-12-01T10:00:00Z\t200\tok\n")
            fh.write("https://b.ee/\t2026-12-20T11:00:00Z\t429\tviga\n")
            path = fh.name
        try:
            r = self.run_fn(
                'MIRROR_FILE="%s"; load_archive_today; '
                'echo "$MIRROR_TOTAL $MIRROR_OK $MIRROR_FAIL $MIRROR_LAST"' % path)
            self.assertEqual(r.stdout.strip(),
                             "2 1 1 2026-12-20T11:00:00Z")
        finally:
            os.unlink(path)

    def test_missing_file_gives_zeros(self):
        r = self.run_fn(
            'MIRROR_FILE="/puudub/archive-today.tsv"; load_archive_today; '
            'echo "$MIRROR_TOTAL-$MIRROR_OK-$MIRROR_FAIL-$MIRROR_LAST"')
        self.assertEqual(r.stdout.strip(), "0-0-0-")


class ZeroRunMinTotalTest(ArchiveFnTest):
    """0% õnnestumisega jooksu tuvastamise künnis (vt Issue #9 valehäire)."""

    def test_uses_tenth_of_list(self):
        self.assertEqual(self.run_fn('zero_run_min_total 825').stdout, "82")

    def test_floor_is_25(self):
        self.assertEqual(self.run_fn('zero_run_min_total 100').stdout, "25")
        self.assertEqual(self.run_fn('zero_run_min_total 0').stdout, "25")
        self.assertEqual(self.run_fn('zero_run_min_total ""').stdout, "25")

    def test_non_numeric_input(self):
        self.assertEqual(self.run_fn('zero_run_min_total "abc"').stdout, "25")


class AuthStateTest(ArchiveFnTest):
    def test_expired(self):
        r = self.run_fn(
            'declare -a EVENTS=(); '
            'EVENTS=("2026-01-01T00:00:00Z\tAUTH_EXPIRED\t-"); '
            'auth_state_has_expired; echo "rc=$?"')
        self.assertEqual(r.stdout.strip(), "rc=0")

    def test_recovered(self):
        r = self.run_fn(
            'declare -a EVENTS=(); '
            'EVENTS=("2026-01-01T00:00:00Z\tAUTH_RECOVERED\t-"); '
            'auth_state_has_expired; echo "rc=$?"')
        self.assertEqual(r.stdout.strip(), "rc=1")

    def test_no_events(self):
        r = self.run_fn('declare -a EVENTS=(); auth_state_has_expired; echo "rc=$?"')
        self.assertEqual(r.stdout.strip(), "rc=1")


# ---------------------------------------------------------------------------
# Võrgufunktsioonid (fake curl abil)
# ---------------------------------------------------------------------------
FAKE_CURL = r'''#!/usr/bin/env bash
# Fake curl: kirjutab kontrollitud vastused HDR_FILE/BODY_FILE-sse.
out=""; hdr=""; prev=""
for a in "$@"; do
  [ "$prev" = "-o" ] && out="$a"
  [ "$prev" = "-D" ] && hdr="$a"
  prev="$a"
done
printf 'HTTP/1.1 200 OK\r\n\r\n' > "$hdr"
if [[ "$*" == *"/save/status/"* ]]; then
  printf '%s' '{"status":"success","timestamp":"20260101120000","original_url":"https://naide.ee"}' > "$out"
else
  printf '%s' '{"status":"success","job_id":"job123"}' > "$out"
fi
exit 0
'''


class NetworkMockTest(ArchiveFnTest):
    def test_submit_and_wait_with_fake_curl(self):
        with tempfile.TemporaryDirectory() as d:
            bindir = os.path.join(d, "bin")
            os.makedirs(bindir)
            curl = os.path.join(bindir, "curl")
            with open(curl, "w", encoding="utf-8") as fh:
                fh.write(FAKE_CURL)
            os.chmod(curl, 0o755)
            body = os.path.join(d, "body.txt")
            hdr = os.path.join(d, "hdr.txt")
            env = {"PATH": bindir + ":" + os.environ["PATH"], "B": body, "H": hdr}
            r = self.run_fn(
                'AUTH=1; BODY_FILE="${B}"; HDR_FILE="${H}"; '
                'submit_capture "https://naide.ee"; echo "submit_rc=$? job=${G_JOB_ID}"; '
                'wait_for_status "${G_JOB_ID}" "https://naide.ee"; echo "wait_rc=$? ts=${G_TS} final=${G_FINAL}"',
                env)
            out = r.stdout
            self.assertIn("submit_rc=0", out)
            self.assertIn("job=job123", out)
            self.assertIn("wait_rc=0", out)
            self.assertIn("ts=20260101120000", out)
            self.assertIn("final=https://naide.ee", out)


class HdrTest(ArchiveFnTest):
    def test_http_code_from_hdr(self):
        with tempfile.TemporaryDirectory() as d:
            h = os.path.join(d, "h.txt")
            with open(h, "w") as fh:
                fh.write("HTTP/1.1 200 OK\r\n\r\n")
            r = self.run_fn('HDR_FILE="${H}"; http_code_from_hdr', {"H": h})
            self.assertEqual(r.stdout, "200")

    def test_find_snapshot_path(self):
        with tempfile.TemporaryDirectory() as d:
            h = os.path.join(d, "h.txt")
            with open(h, "w") as fh:
                fh.write("HTTP/1.1 200 OK\r\nLocation: https://web.archive.org/web/20260101120000/https://naide.ee\r\n\r\n")
            r = self.run_fn(
                'HDR_FILE="${H}"; find_snapshot_path && echo "ts=${G_TS} final=${G_FINAL}"',
                {"H": h})
            self.assertIn("ts=20260101120000", r.stdout)
            self.assertIn("final=https://naide.ee", r.stdout)


class RecordResultTest(ArchiveFnTest):
    def test_success(self):
        r = self.run_fn(
            'declare -A URL_STATS=(); declare -A RUN_OK=(); declare -A LAST_OK=(); '
            'declare -A FAILCOUNT=(); declare -A FAIL_SET=(); declare -A QUEUE_SET=(); '
            'SUCCESS=0; G_TS="20260101120000"; G_FINAL="https://naide.ee"; '
            'record_result "https://naide.ee" "master.txt" 0; '
            'echo "SUCCESS=$SUCCESS"; '
            'printf "RUN_OK=%s\\n" "${RUN_OK[https://naide.ee]}"; '
            'printf "STATS=%s\\n" "${URL_STATS[https://naide.ee]}";')
        self.assertIn("SUCCESS=1", r.stdout)
        self.assertIn("RUN_OK=20260101120000\thttps://naide.ee", r.stdout)
        self.assertIn("STATS=1\t1", r.stdout)

    def test_permanent_link_error_counts_failure(self):
        r = self.run_fn(
            'declare -A URL_STATS=(); declare -A FAILCOUNT=(); declare -A FAIL_SET=(); '
            'declare -A QUEUE_SET=(); declare -A RUN_OK=(); declare -A LAST_OK=(); '
            'FAILED=0; G_ERR="error:not-found"; G_COUNT=1; '
            'record_result "https://naide.ee" "master.txt" 2; '
            'echo "FAILED=$FAILED"; printf "FAILCOUNT=%s\\n" "${FAILCOUNT[https://naide.ee]}"; '
            'printf "STATS=%s\\n" "${URL_STATS[https://naide.ee]}";')
        self.assertIn("FAILED=1", r.stdout)
        self.assertIn("FAILCOUNT=1", r.stdout)
        self.assertIn("STATS=1\t0", r.stdout)


class IsFreshTest(ArchiveFnTest):
    """is_fresh: viimase eduka koopia vanus (FRESH_WINDOW) määrab rohelise oleku."""

    def test_recent(self):
        r = self.run_fn(
            'declare -A LAST_OK=(); FRESH_WINDOW=86400; now=$(date -u +%s); '
            'LAST_OK["https://a.ee"]="$((now-21600))\t20260101120000\thttps://a.ee"; '
            'is_fresh "https://a.ee" && echo FRESH || echo STALE')
        self.assertEqual(r.stdout.strip(), "FRESH")

    def test_old(self):
        r = self.run_fn(
            'declare -A LAST_OK=(); FRESH_WINDOW=86400; now=$(date -u +%s); '
            'LAST_OK["https://a.ee"]="$((now-90000))\t20260101120000\thttps://a.ee"; '
            'is_fresh "https://a.ee" && echo FRESH || echo STALE')
        self.assertEqual(r.stdout.strip(), "STALE")

    def test_no_record(self):
        r = self.run_fn(
            'declare -A LAST_OK=(); FRESH_WINDOW=86400; '
            'is_fresh "https://a.ee" && echo FRESH || echo STALE')
        self.assertEqual(r.stdout.strip(), "STALE")


class WriteCsvOlekTest(ArchiveFnTest):
    """write_csv: mitme jooksu vahel jagatud päev jääb roheliseks 24 h."""

    def test_fresh_and_stale(self):
        with tempfile.TemporaryDirectory() as d:
            c = os.path.join(d, "snapshots.csv")
            r = self.run_fn(
                'declare -A ACTIVE_URLS=(); declare -A URL_CATEGORY=(); '
                'declare -A URL_LABEL=(); declare -A URL_STATS=(); '
                'declare -A LAST_OK=(); declare -A RUN_OK=(); '
                'declare -A QUEUE_SET=(); declare -A FAIL_SET=(); '
                'FRESH_WINDOW=86400; CSV_FILE="${C}"; now=$(date -u +%s); '
                'ACTIVE_URLS["https://a.ee"]="master.txt"; '
                'ACTIVE_URLS["https://b.ee"]="master.txt"; '
                'URL_CATEGORY["https://a.ee"]="Test"; URL_CATEGORY["https://b.ee"]="Test"; '
                'LAST_OK["https://a.ee"]="$((now-21600))\t20260101120000\thttps://a.ee"; '
                'LAST_OK["https://b.ee"]="$((now-90000))\t20260101120000\thttps://b.ee"; '
                'write_csv; cat "${C}";', {"C": c})
            out = r.stdout
            line_a = next(l for l in out.splitlines() if "https://a.ee" in l)
            line_b = next(l for l in out.splitlines() if "https://b.ee" in l)
            self.assertIn("Värskelt salvestatud", line_a)
            self.assertIn("Eelmine koopia", line_b)

    def test_structure_columns_from_state(self):
        with tempfile.TemporaryDirectory() as d:
            c = os.path.join(d, "snapshots.csv")
            stf = os.path.join(d, "roster-structure.tsv")
            with open(stf, "w", encoding="utf-8") as fh:
                fh.write("# final_url\twayback_ts\tread\tepost\ttelefon\tlink\tpilt\n")
                fh.write("https://a.ee\t20260101120000\t42\t3\t2\t17\t4\n")
            r = self.run_fn(
                'declare -A ACTIVE_URLS=(); declare -A URL_CATEGORY=(); '
                'declare -A URL_LABEL=(); declare -A URL_STATS=(); '
                'declare -A LAST_OK=(); declare -A RUN_OK=(); '
                'declare -A QUEUE_SET=(); declare -A FAIL_SET=(); '
                'FRESH_WINDOW=86400; CSV_FILE="${C}"; STRUCTURE_FILE="${S}"; '
                'now=$(date -u +%s); '
                'ACTIVE_URLS["https://a.ee"]="master.txt"; '
                'URL_CATEGORY["https://a.ee"]="Test"; '
                'LAST_OK["https://a.ee"]="$((now-3600))\t20260101120000\thttps://a.ee"; '
                'write_csv; cat "${C}";', {"C": c, "S": stf})
            lines = r.stdout.splitlines()
            self.assertIn("struktuur_read", lines[0])
            row = next(l for l in lines if "https://a.ee" in l and "Värskelt" in l)
            self.assertTrue(row.endswith("42,3,2,17,4"), row)


class AddEventTest(ArchiveFnTest):
    def test_add_event_newest_first(self):
        r = self.run_fn(
            'declare -a EVENTS=(); '
            'add_event "AUTH_EXPIRED" "-" "-" "detail"; '
            'echo "n=${#EVENTS[@]}"; echo "${EVENTS[0]}";')
        self.assertIn("n=1", r.stdout)
        self.assertIn("AUTH_EXPIRED", r.stdout)
        self.assertIn("detail", r.stdout)

    def test_add_event_caps_at_20(self):
        r = self.run_fn(
            'declare -a EVENTS=(); '
            'for i in $(seq 1 25); do add_event "X" "-" "-" "-"; done; '
            'echo "n=${#EVENTS[@]}";')
        self.assertIn("n=20", r.stdout)


class StateWriteTest(ArchiveFnTest):
    def test_write_state(self):
        with tempfile.TemporaryDirectory() as d:
            s = os.path.join(d, "state.tsv")
            r = self.run_fn(
                'declare -A FAILCOUNT=(); FAILCOUNT["https://a.ee"]=3; FAILCOUNT["https://b.ee"]=0; '
                'STATE_FILE="${S}"; write_state; cat "${S}";', {"S": s})
            self.assertIn("https://a.ee\t3", r.stdout)
            self.assertNotIn("https://b.ee", r.stdout)

    def test_write_last(self):
        with tempfile.TemporaryDirectory() as d:
            l = os.path.join(d, "last.tsv")
            r = self.run_fn(
                'declare -A LAST_OK=(); LAST_OK["https://a.ee"]="123\t20260101120000\thttps://a.ee"; '
                'LAST_FILE="${L}"; write_last; cat "${L}";', {"L": l})
            self.assertIn("https://a.ee\t123\t20260101120000\thttps://a.ee", r.stdout)


class CollectUrlsTest(ArchiveFnTest):
    def test_collect(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "master.txt")
            with open(f, "w", encoding="utf-8") as fh:
                fh.write(
                    "# ===== Eesti avalik veeb =====\n"
                    "# Riik - Ministeeriumid\n"
                    "https://naide.ee/kontakt # Näidisasutus\n"
                    "# kommenteeritud link jäetakse vahele\n"
                    "# https://vana.ee/kontakt\n")
            r = self.run_fn(
                'declare -A ACTIVE_URLS=(); declare -A URL_CATEGORY=(); '
                'declare -A URL_GROUP=(); declare -A URL_LABEL=(); declare -a ORDERED_URLS=(); '
                'collect_urls "${F}" >/dev/null; '
                'echo "n=${#ACTIVE_URLS[@]}"; '
                'printf "cat=%s\\n" "${URL_CATEGORY[https://naide.ee/kontakt]}"; '
                'printf "group=%s\\n" "${URL_GROUP[https://naide.ee/kontakt]}"; '
                'printf "label=%s\\n" "${URL_LABEL[https://naide.ee/kontakt]}";', {"F": f})
            self.assertIn("n=1", r.stdout)
            self.assertIn("cat=Eesti avalik veeb", r.stdout)
            self.assertIn("group=Riik - Ministeeriumid", r.stdout)
            self.assertIn("label=Näidisasutus", r.stdout)


class BuildQueueTest(ArchiveFnTest):
    def test_queue_entries(self):
        r = self.run_fn(
            'declare -A ACTIVE_URLS=(); declare -A LAST_OK=(); '
            'ACTIVE_URLS["https://a.ee"]="master.txt"; '
            'ACTIVE_URLS["https://b.ee"]="master.txt"; '
            'build_queue; echo "n=${#ENTRIES[@]}"; printf "%s\\n" "${ENTRIES[@]}";')
        lines = r.stdout.strip().splitlines()
        self.assertEqual(lines[0], "n=2")
        self.assertEqual(
            sorted(lines[1:]),
            sorted(["master.txt\thttps://a.ee", "master.txt\thttps://b.ee"]))


class HumanReasonTest(ArchiveFnTest):
    def test_human_reason(self):
        r = self.run_fn('G_ERR="error:not-found"; human_reason')
        self.assertEqual(r.stdout.strip(), "Lehte ei eksisteeri enam (404/410)")


class MigrateStateTest(ArchiveFnTest):
    def test_moves_legacy_files(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.run_fn(
                'cd "${D}"; touch archive-state.tsv; mkdir -p state; migrate_state; '
                'test -f state/archive-state.tsv && echo MOVED || echo NOTMOVED', {"D": d})
            self.assertEqual(r.stdout.strip(), "MOVED")



class CdxVerifyTest(ArchiveFnTest):
    """SPN2 „success" kontroll CDX-indeksist (vt archive.sh verify_run_successes)."""

    def test_cdx_window_around_ts(self):
        out = self.run_fn(
            'cdx_window_for_ts 20270102030036',
            env={"CDX_VERIFY_WINDOW": "1800"})
        self.assertEqual(out.stdout.strip(), "20270102023036\t20270102033036")

    def test_cdx_window_rejects_bad_ts(self):
        out = self.run_fn('cdx_window_for_ts "ei-ole-ts"; echo $?')
        self.assertEqual(out.stdout.strip(), "1")

    def _body_rc(self, body, ts="20270102030036"):
        out = self.run_fn(
            'printf %s "${BODY}" | cdx_body_has_ts "${TS}"; echo $?',
            env={"BODY": body, "TS": ts})
        return out.stdout.strip().splitlines()[-1]

    def test_cdx_body_timestamp_found(self):
        self.assertEqual(
            self._body_rc('[["timestamp"],["20270102030036"]]'), "0")

    def test_cdx_body_timestamp_found_within_tolerance(self):
        # CDX-i ajatempel võib SPN2 omast veidi erineda (revisit-kirjed).
        self.assertEqual(
            self._body_rc('[["timestamp"],["20270102030500"]]'), "0")

    def test_cdx_body_timestamp_absent(self):
        # Päis + mõni muu päeva ajatempel, kuid mitte otsitav.
        self.assertEqual(
            self._body_rc('[["timestamp"],["20270102000000"],["20270102090000"]]'), "1")

    def test_cdx_body_empty_result_is_absent(self):
        self.assertEqual(self._body_rc('[]'), "1")

    def test_cdx_body_html_rate_limit_is_unknown(self):
        self.assertEqual(self._body_rc('<html><h1>429 Too Many Requests</h1></html>'), "2")

    def test_cdx_body_empty_is_unknown(self):
        self.assertEqual(self._body_rc(''), "2")

    def test_cdx_body_bad_json_is_unknown(self):
        self.assertEqual(self._body_rc('[["timestamp"'), "2")

    def test_url_stats_fail_keeps_attempts(self):
        out = self.run_fn(
            'URL_STATS["https://a.ee/"]="3\t2"; url_stats_fail "https://a.ee/"; '
            'printf "%s" "${URL_STATS[https://a.ee/]}"')
        self.assertEqual(out.stdout, "3\t1")

    def test_url_stats_fail_does_not_go_negative(self):
        out = self.run_fn(
            'URL_STATS["https://a.ee/"]="1\t0"; url_stats_fail "https://a.ee/"; '
            'printf "%s" "${URL_STATS[https://a.ee/]}"')
        self.assertEqual(out.stdout, "1\t0")


class CdxVerifyWiringTest(unittest.TestCase):
    """Kontroll, et CDX-verifitseerimine on põhivooks päriselt küljes."""

    @classmethod
    def setUpClass(cls):
        with open(ARCHIVE, encoding="utf-8") as fh:
            cls.text = fh.read()

    def test_verify_switched_on_by_default(self):
        self.assertIn('CDX_VERIFY="${CDX_VERIFY:-1}"', self.text)

    def test_verify_runs_after_retry_pass(self):
        i_retry = self.text.index("# Taastamiskatse: proovi üks kord uuesti")
        i_call = self.text.index("\nverify_run_successes\n")
        self.assertGreater(i_call, i_retry)

    def test_verify_rolls_back_false_success(self):
        i = self.text.index("verify_run_successes() {")
        body = self.text[i:i + 6000]
        for needle in ("SUCCESS=$((SUCCESS - 1))", "FAILED=$((FAILED + 1))",
                       'unset "RUN_OK[${url}]"', "url_stats_fail",
                       'LAST_OK["${url}"]="${PREV_LAST[${url}]}"'):
            self.assertIn(needle, body)

    def test_prev_last_saved_before_overwrite(self):
        i = self.text.index("record_result() {")
        body = self.text[i:i + 2500]
        self.assertIn('PREV_LAST["${url}"]="${LAST_OK[${url}]:-}"', body)


class StatusPriorityTest(ArchiveFnTest):
    """Viimase katse olek peab olema vana koopia taga nähtav (🔴/⏳)."""

    def test_fail_beats_old_ok(self):
        out = self.run_fn(
            'LAST_OK["https://a.ee/"]="1\\t20261220000000\\thttps://a.ee/"; '
            'FAIL_SET["https://a.ee/"]="tõrge"; '
            'url_status_code "https://a.ee/"')
        self.assertEqual(out.stdout.strip(), "fail")

    def test_queue_beats_old_ok(self):
        out = self.run_fn(
            'LAST_OK["https://a.ee/"]="1\\t20261220000000\\thttps://a.ee/"; '
            'QUEUE_SET["https://a.ee/"]=1; '
            'url_status_code "https://a.ee/"')
        self.assertEqual(out.stdout.strip(), "todo")

    def test_ok_when_only_last_ok(self):
        out = self.run_fn(
            'LAST_OK["https://a.ee/"]="1\\t20261220000000\\thttps://a.ee/"; '
            'url_status_code "https://a.ee/"')
        self.assertIn(out.stdout.strip(), ("warn", "ok"))


class CdxToleranceMidnightTest(ArchiveFnTest):
    def _rc(self, body, ts):
        out = self.run_fn(
            'printf %s "${BODY}" | cdx_body_has_ts "${TS}"; echo $?',
            env={"BODY": body, "TS": ts})
        return out.stdout.strip().splitlines()[-1]

    def test_tolerance_spans_midnight(self):
        # 00:01:00 vs eelmise päeva 23:51:00 = 600 s → tolerantsi piiril sees.
        self.assertEqual(
            self._rc('[["timestamp"],["20270101235100"]]', "20270102000100"), "0")

    def test_tolerance_outside(self):
        # 00:01:00 vs 23:41:00 = 1200 s → väljas.
        self.assertEqual(
            self._rc('[["timestamp"],["20270101234100"]]', "20270102000100"), "1")


class VerifyFreshSkipTest(ArchiveFnTest):
    """Väga värsket koopiat ei kontrollita (CDX viivis) – edu jääb alles."""

    def test_fresh_capture_not_rolled_back(self):
        import time
        fresh = time.strftime("%Y%m%d%H%M%S", time.gmtime())
        script = (
            "CDX_VERIFY=1; CDX_VERIFY_DELAY=0; CDX_VERIFY_MIN_AGE=1800; "
            "START_TS=$(date -u +%s); MAX_RUNTIME=18000; SUCCESS=1; FAILED=0; "
            "RUN_OK=(); LAST_OK=(); PREV_LAST=(); URL_STATS=(); ACTIVE_URLS=(); EVENTS=(); "
            "T=$(printf '\\t'); "
            "LAST_OK['https://a.ee/']=\"1${T}20261220000000${T}https://a.ee/\"; "
            "PREV_LAST['https://a.ee/']=\"${LAST_OK[https://a.ee/]}\"; "
            "RUN_OK['https://a.ee/']=\"" + fresh + "${T}https://a.ee/\"; "
            "cdx_ts_exists() { return 1; }; "
            "verify_run_successes >/dev/null 2>&1; "
            "echo \"${SUCCESS}/${FAILED}/${#RUN_OK[@]}\""
        )
        out = self.run_fn(script)
        self.assertEqual(out.stdout.strip().splitlines()[-1], "1/0/1")

    def test_old_missing_capture_rolled_back(self):
        script = (
            "CDX_VERIFY=1; CDX_VERIFY_DELAY=0; CDX_VERIFY_MIN_AGE=1800; "
            "START_TS=$(date -u +%s); MAX_RUNTIME=18000; SUCCESS=1; FAILED=0; "
            "RUN_OK=(); LAST_OK=(); PREV_LAST=(); URL_STATS=(); ACTIVE_URLS=(); EVENTS=(); "
            "T=$(printf '\\t'); "
            "LAST_OK['https://a.ee/']=\"1${T}20261220000000${T}https://a.ee/\"; "
            "PREV_LAST['https://a.ee/']=\"${LAST_OK[https://a.ee/]}\"; "
            "RUN_OK['https://a.ee/']=\"20261225000000${T}https://a.ee/\"; "
            "cdx_ts_exists() { return 1; }; "
            "verify_run_successes >/dev/null 2>&1; "
            "echo \"${SUCCESS}/${FAILED}/${#RUN_OK[@]}/${FAIL_SET[https://a.ee/]:+on}\""
        )
        out = self.run_fn(script)
        self.assertEqual(out.stdout.strip().splitlines()[-1], "0/1/0/on")

if __name__ == "__main__":
    unittest.main()
