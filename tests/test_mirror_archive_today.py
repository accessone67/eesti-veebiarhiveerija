# -*- coding: utf-8 -*-
"""mirror_archive_today.sh testid – peamiselt koondfail (exports/archive-today.tsv).

Päris curl'i asemel kasutatakse ajutist võlts-curl'i (PATH-i ette), mis
vastab URL-i sisu järgi: „ok" → 200, „fail" → 429, muu → 500. Nii ei tehta
ühtegi võrgupäringut.
"""
import os
import subprocess
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(REPO, "mirror_archive_today.sh")

FAKE_CURL = """#!/usr/bin/env bash
# Võlts-curl: viimane argument on URL; -o <fail> kirjutab keha, -w on kood.
out=""; prev=""
for a in "$@"; do
  case "$prev" in
    -o) out="$a" ;;
  esac
  prev="$a"
done
url="${@: -1}"
code=500; body="OK"
case "$url" in
  *captcha*) code=200; body="Please complete the security check to access" ;;
  *ok*)      code=200 ;;
  *fail*)    code=429 ;;
esac
if [[ -n "$out" && "$out" != "/dev/null" ]]; then printf '%s' "$body" > "$out"; fi
printf '%s' "$code"
"""


class MirrorArchiveTodayTest(unittest.TestCase):
    def _run(self, master, env_extra=None):
        d = tempfile.mkdtemp()
        self.addCleanup(lambda: subprocess.run(["rm", "-rf", d]))
        with open(os.path.join(d, "master.txt"), "w", encoding="utf-8") as fh:
            fh.write(master)
        bin_dir = os.path.join(d, "bin")
        os.makedirs(bin_dir)
        fake = os.path.join(bin_dir, "curl")
        with open(fake, "w", encoding="utf-8") as fh:
            fh.write(FAKE_CURL)
        os.chmod(fake, 0o755)
        env = dict(os.environ)
        env.update({
            "PATH": bin_dir + os.pathsep + env.get("PATH", ""),
            "LINKS_FILES": "master.txt",
            "MIRROR_LIMIT": "10",
            "MIRROR_DELAY": "0",
            "MIRROR_LOG": os.path.join(d, "mirror.log"),
            "MIRROR_OUT": os.path.join(d, "exports", "archive-today.tsv"),
        })
        if env_extra:
            env.update(env_extra)
        proc = subprocess.run(["bash", SCRIPT], cwd=d, env=env,
                              capture_output=True, text=True, timeout=60)
        out = env["MIRROR_OUT"]
        rows = {}
        if os.path.exists(out):
            with open(out, encoding="utf-8") as fh:
                for line in fh:
                    if not line.strip() or line.startswith("#"):
                        continue
                    parts = line.rstrip("\n").split("\t")
                    rows[parts[0]] = parts[1:4]
        return proc, rows, d

    def test_creates_consolidated_file(self):
        proc, rows, _ = self._run(
            "https://naide.ee/ok-1\nhttps://naide.ee/fail-2\nhttps://naide.ee/muu\n")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows["https://naide.ee/ok-1"][1:], ["200", "ok"])
        self.assertEqual(rows["https://naide.ee/fail-2"][1:], ["429", "viga"])
        self.assertEqual(rows["https://naide.ee/muu"][1:], ["500", "viga"])
        # ajatempel on ISO-UTC
        self.assertRegex(rows["https://naide.ee/ok-1"][0],
                         r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

    def test_merges_with_previous_rows(self):
        d = tempfile.mkdtemp()
        self.addCleanup(lambda: subprocess.run(["rm", "-rf", d]))
        out = os.path.join(d, "exports", "archive-today.tsv")
        os.makedirs(os.path.dirname(out))
        with open(out, "w", encoding="utf-8") as fh:
            fh.write("# url<TAB>viimane_katse_iso<TAB>http_kood<TAB>olek\n")
            fh.write("https://vana.ee/leht\t2026-01-01T00:00:00Z\t200\tok\n")
        proc, rows, _ = self._run("https://naide.ee/ok-1\n",
                                  env_extra={"MIRROR_OUT": out})
        self.assertEqual(proc.returncode, 0, proc.stderr)
        # vana rida säilis, uus lisandus
        self.assertIn("https://vana.ee/leht", rows)
        self.assertIn("https://naide.ee/ok-1", rows)
        self.assertEqual(rows["https://vana.ee/leht"][1:], ["200", "ok"])

    def test_captcha_body_is_not_success(self):
        # archive.today vastab CAPTCHA-lehele HTTP 200-ga – seda EI tohi lugeda ok-ks.
        proc, rows, _ = self._run("https://naide.ee/captcha-1\nhttps://naide.ee/ok-1\n")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(rows["https://naide.ee/captcha-1"][1:], ["200", "captcha"])
        self.assertEqual(rows["https://naide.ee/ok-1"][1:], ["200", "ok"])
        self.assertIn("captcha=1", proc.stdout)

    def test_all_captcha_emits_warning(self):
        proc, rows, _ = self._run("https://naide.ee/captcha-1\n")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("::warning::", proc.stdout)

    def test_limit_restricts_attempts(self):
        proc, rows, _ = self._run("https://naide.ee/ok-1\nhttps://naide.ee/ok-2\n",
                                  env_extra={"MIRROR_LIMIT": "1"})
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(len(rows), 1)
        # Edenemisnäidik peab näitama piiratud arvu (1/1), mitte kogu nimekirja
        self.assertIn("[1/1]", proc.stdout)

    def test_empty_list_is_noop(self):
        proc, rows, _ = self._run("# ainult kommentaar\n\n")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(rows, {})


if __name__ == "__main__":
    unittest.main()
