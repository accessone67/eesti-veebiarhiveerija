#!/usr/bin/env bash
# =============================================================================
# archive.today peegeldamine (best-effort, MITTE ametlik API).
#
# Saadab nimekirja URL-id archive.today arhiivi (archive.ph) GET-i teel.
# Tegemist on MITTEAMETLIKU sisestuspunktiga: archive.today-l puudub avalik,
# stabiilne API (erinevalt Wayback Machine'i Save Page Now'st). Teenus võib
# küsida CAPTCHA-t, piirata sagedust või muuta sisestuspunkti – seetõttu on see
# skript vaikimisi iseseisev ja mõeldud käsitsi, best-effort käivitamiseks.
# See EI mõjuta põhipipeline'i (archive.sh) ega peata seda ühelgi juhul.
#
# Kasutamine:
#   MIRROR_LIMIT=20 MIRROR_DELAY=30 bash mirror_archive_today.sh
#
# Seadistamine:
#   LINKS_FILES   – failid tühikuga eraldatult (vaikimisi: master.txt community.txt)
#   MIRROR_LIMIT  – max URL-ide arv (0 = kõik)
#   MIRROR_DELAY  – paus sekundites esituste vahel (vaikimisi 30)
#   MIRROR_LOG    – jooksulogi (vaikimisi: mirror_archive_today.log)
#   MIRROR_OUT    – püsiv koondfail (vaikimisi: exports/archive-today.tsv) –
#                   URL-i kohta viimane katse (ISO aeg), HTTP-kood ja olek;
#                   varasemad read säilivad, sama URL kirjutatakse üle
#
# Nõuded: bash, curl, python3.
# =============================================================================
set -uo pipefail

LINKS_FILES="${LINKS_FILES:-master.txt community.txt}"
MIRROR_LIMIT="${MIRROR_LIMIT:-0}"
MIRROR_DELAY="${MIRROR_DELAY:-30}"
MIRROR_LOG="${MIRROR_LOG:-mirror_archive_today.log}"
MIRROR_OUT="${MIRROR_OUT:-exports/archive-today.tsv}"

SUBMIT="https://archive.ph/submit/"

command -v curl >/dev/null 2>&1 || { echo "Viga: curl puudub" >&2; exit 2; }
command -v python3 >/dev/null 2>&1 || { echo "Viga: python3 puudub" >&2; exit 2; }

# 1) Kogu unikaalsed URL-id (järjekord säilib).
urls=()
declare -A seen
for f in $LINKS_FILES; do
  [[ -f "$f" ]] || { echo "Viga: faili '$f' ei leidu" >&2; exit 2; }
  while IFS= read -r line; do
    line="${line%%$'\r'}"
    [[ -z "$line" || "${line:0:1}" == "#" ]] && continue
    url="$line"
    [[ "$line" == *" # "* ]] && url="${line%% # *}"
    [[ "$url" =~ ^https?:// ]] || continue
    if [[ -z "${seen[$url]:-}" ]]; then
      seen[$url]=1
      urls+=("$url")
    fi
  done < "$f"
done

total=${#urls[@]}
echo "Leitud $total unikaalset URL-i."
if [[ "$MIRROR_LIMIT" -gt 0 && "$total" -gt "$MIRROR_LIMIT" ]]; then
  # Rotatsioon: varem võeti alati nimekirja ESIMESED URL-id, nii et 825-st
  # lehest jõudis archive.today-sse igavesti ainult 10 esimest. Nüüd valitakse
  # need, mida on KÕIGE KAUEM (või üldse mitte) proovitud – vt MIRROR_OUT.
  mapfile -t urls < <(
    for u in "${urls[@]}"; do
      last=""
      if [[ -f "$MIRROR_OUT" ]]; then
        last=$(awk -F'\t' -v u="$u" '$1 == u { print $2; exit }' "$MIRROR_OUT")
      fi
      [[ -n "$last" ]] || last="0000-00-00T00:00:00Z"
      printf '%s\t%s\n' "$last" "$u"
    done | LC_ALL=C sort -t$'\t' -k1,1 -k2,2 | cut -f2 | head -n "$MIRROR_LIMIT"
  )
  echo "Piiratud $MIRROR_LIMIT URL-ile (rotatsioon: kõige kauem proovimata esimesena)."
  total=${#urls[@]}
fi
if [[ "$total" -eq 0 ]]; then
  echo "URL-e pole – lõpetan."; exit 0
fi

echo "Peegeldan archive.today-sse (delay ${MIRROR_DELAY}s, logi: $MIRROR_LOG)…"
: > "$MIRROR_LOG"

i=0
ok_count=0; captcha_count=0; err_count=0
BODY_FILE="$(mktemp)"
trap 'rm -f "${BODY_FILE}"' EXIT
for url in "${urls[@]}"; do
  i=$((i+1))
  enc=$(python3 -c 'import sys,urllib.parse; print(urllib.parse.quote(sys.argv[1], safe=""))' "$url")
  code=$(curl -s -L --proto '=https' --proto-redir '=https' -m 60 -o "$BODY_FILE" -w "%{http_code}" "${SUBMIT}?url=${enc}" 2>/dev/null || echo "ERR")
  # NB! archive.today vastab ka CAPTCHA/„One more step” lehele HTTP 200-ga –
  # seega 200 EI tõenda, et koopia tekkis. Tuvastame CAPTCHA lehe sisu järgi
  # (muidu loeksime blokeeringu valeks õnnestumiseks).
  olek="viga"
  # CAPTCHA-tunnuseid otsime ainult vastuse ALGUSEST (esimesed 4 KB): kui
  # skaneerida kogu keha, sattus märksõna „captcha" ka arhiveeritava lehe enda
  # sisusse ja tavaline õnnestunud peegeldus loeti valesti blokeeringuks.
  if head -c 4096 "$BODY_FILE" 2>/dev/null | grep -qiE 'security check|recaptcha|h-captcha|one more step|cf-browser-verification'; then
    olek="captcha"
  elif [[ "$code" =~ ^(2|3) ]]; then
    olek="ok"
  fi
  case "$olek" in
    ok) ok_count=$((ok_count + 1)) ;;
    captcha) captcha_count=$((captcha_count + 1)) ;;
    *) err_count=$((err_count + 1)) ;;
  esac
  echo "[$i/$total] $code $olek  $url"
  printf '%s\t%s\t%s\n' "$code" "$url" "$olek" >> "$MIRROR_LOG"
  [[ "$i" -lt "$total" ]] && sleep "$MIRROR_DELAY"
done
echo "Tulemus: ok=${ok_count} captcha=${captcha_count} viga=${err_count} (kokku ${total})."
if [[ "$ok_count" -eq 0 && "$captcha_count" -gt 0 ]]; then
  echo "::warning::archive.today vastas CAPTCHA/kaitsetähega (${captcha_count}/${total}) – ükski peegeldus ei õnnestunud (tõenäoliselt runneri IP blokeeritud)."
fi

# Püsiv koondfail (exports/archive-today.tsv): URL-i kohta viimane katse.
# Varasemad read säilivad, sama URL kirjutatakse üle (vt MIRROR_OUT).
if [[ -f "$MIRROR_LOG" ]]; then
  mkdir -p "$(dirname "$MIRROR_OUT")"
  python3 - "$MIRROR_OUT" "$MIRROR_LOG" <<'PY'
import os
import sys
from datetime import datetime, timezone

out, log = sys.argv[1], sys.argv[2]
now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
rows = {}
if os.path.exists(out):
    with open(out, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip() or line.startswith("#"):
                continue
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 4:
                rows[parts[0]] = parts[1:4]
with open(log, encoding="utf-8") as fh:
    for line in fh:
        parts = line.rstrip("\n").split("\t")
        if len(parts) < 2:
            continue
        code, url = parts[0], parts[1]
        if len(parts) >= 3 and parts[2] in ("ok", "captcha", "viga"):
            status = parts[2]
        else:
            status = "ok" if code[:1] in ("2", "3") else "viga"
        rows[url] = [now, code, status]
tmp = out + ".tmp"
with open(tmp, "w", encoding="utf-8") as fh:
    fh.write("# url<TAB>viimane_katse_iso<TAB>http_kood<TAB>olek\n")
    fh.write("# olek: ok | captcha (archive.today kaitsetäht) | viga (muu kood voi ERR)\n")
    for url in sorted(rows):
        iso, code, status = rows[url]
        fh.write("%s\t%s\t%s\t%s\n" % (url, iso, code, status))
os.replace(tmp, out)
print("Koondfail uuendatud: %s (%d URL-i)" % (out, len(rows)))
PY
fi

echo "Valmis. Logi: $MIRROR_LOG · koondfail: $MIRROR_OUT"
