#!/usr/bin/env bash
# Read the two process-table dumps (t0, t1) of one session with the FROZEN
# decoder and write one combined decoder-output file.
# usage: bash regen_decode.sh SRC SESSION DUMPROOT
#   e.g. bash regen_decode.sh ~/stage5_src WSL-1c ~/attrib
# Needs:  DUMPROOT/**/PROBE-SESSION-t0 and -t1 (folders with probe.json,
#         execve_map.json, SHA256SUMS ...) and SRC/decode_execve_map.py
# Writes: SRC/PROBE-SESSION-decode.txt   (refuses to overwrite)
# The dump folders are only read; each is first verified against its SHA256SUMS.
set -euo pipefail
SRC=${1:?SRC}; S=${2:?SESSION}; ROOT=${3:?DUMPROOT}
DEC="${DECODER:-$SRC/decode_execve_map.py}"; OUT="$SRC/PROBE-$S-decode.txt"
[ -f "$DEC" ] || { echo "STOP: decoder $DEC not found"; exit 1; }
[ ! -e "$OUT" ] || { echo "STOP: $OUT exists; not overwritten"; exit 1; }
if [ -z "${DECODER:-}" ]; then
  [ "$(sha256sum "$DEC" | cut -c1-64)" = \
    7b9c9aa39e0a64c1ab73c353350e7aec45a8ae7cfa7dfd185fca5f1195b77e9f ] \
    || { echo "STOP: decoder is not the recorded version (7b9c9aa3...)"; exit 1; }
fi
tmp=$(mktemp); trap 'rm -f "$tmp"' EXIT
for t in t0 t1; do
  mapfile -t D < <(find "$ROOT" -maxdepth 4 -type d -name "PROBE-$S-$t" | sort)
  [ ${#D[@]} -eq 1 ] || { echo "STOP: ${#D[@]} folders named PROBE-$S-$t under $ROOT (need exactly 1)"; printf '  %s\n' "${D[@]}"; exit 1; }
  d=${D[0]}
  ( cd "$d" && sha256sum -c --quiet SHA256SUMS ) \
    || { echo "STOP: $d does not match its SHA256SUMS"; exit 1; }
  echo "[ok] $d verified against its SHA256SUMS"
  echo "== $t" >> "$tmp"
  python3 -I "$DEC" "$d" >> "$tmp"
done
mv "$tmp" "$OUT"; chmod 644 "$OUT"; trap - EXIT
echo "written $OUT"
grep -E '^(label|keys:|records:|ktime0_parents:)' "$OUT" | cut -c1-140
