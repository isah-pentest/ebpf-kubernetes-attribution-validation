#!/usr/bin/env bash
# Reproduce the published analysis from this repository and the Zenodo evidence record.
#   ./reproduce.sh [PATH/TO/attrib-evidence-release-v1.tar]
# Needs Python 3.10+; numpy and matplotlib only for step 5 (versions used: analysis/python-env.txt).
#  1 file hashes (SHA256SUMS)            2 frozen schedule and harness (freeze/)
#  3 ledger hash chain                   4 confirmatory analysis re-run, results.json hash compared
#  5 tables and captions regenerated     6 with the evidence archive: coded dataset re-exported from
#                                          the public release copies and compared field by field
# Stops at the first failed step.
set -euo pipefail
trap 'echo "[FAILED] step above did not reproduce (line $LINENO)"' ERR
cd "$(dirname "$0")"
PY=${PYTHON:-python3}
W=$(mktemp -d); trap 'chmod -R u+w "$W" 2>/dev/null; rm -rf "$W"' EXIT
sha256sum -c --quiet SHA256SUMS
echo "[ok] 1 file hashes ($(wc -l < SHA256SUMS) files)"
(cd freeze && sha256sum -c --quiet --ignore-missing FREEZE.sha256)
sha256sum -c --quiet freeze/harness.sha256
echo "[ok] 2 frozen schedule, plans and harness (sealed key listed by hash only; opened key in analysis/)"
$PY -I harness/ledger/attempt_ledger.py verify --ledger ledger/attempt_ledger.jsonl >/dev/null
echo "[ok] 3 ledger chain ($(wc -l < ledger/attempt_ledger.jsonl) entries)"
$PY -I harness/analysis/confirmatory_analysis.py --data analysis/dataset --out "$W/results" >/dev/null
[ "$(sha256sum "$W/results/results.json" | cut -c1-64)" = "$(grep ' results/results.json$' analysis/results.sha256 | cut -c1-64)" ]
echo "[ok] 4 confirmatory analysis reproduced (results.json hash equal)"
if $PY -c "import numpy, matplotlib" 2>/dev/null; then
  $PY -I analysis/make_outputs.py --dataset analysis/dataset --results analysis/results.json \
     --key analysis/label_key.opened.json --schedule freeze/schedule.json --input analysis/package_hashes \
     --e3 analysis/e3_record --out "$W/outputs" >/dev/null
  for t in analysis/outputs/*.md; do cmp "$t" "$W/outputs/$(basename "$t")"; done
  echo "[ok] 5 all tables and captions regenerated identically (figures: renderer versions may differ)"
else
  echo "[skip] 5 numpy and matplotlib not installed"
fi
if [ -n "${1:-}" ]; then
  mkdir -p "$W/ev"; tar -xf "$1" -C "$W/ev"
  (cd "$W/ev/packages" && sha256sum -c --quiet ../release.sha256)
  echo "[ok] 6a evidence archive hashes"
  $PY -I harness/analysis/export_dataset.py --schedule freeze/schedule.json --key analysis/label_key.opened.json \
     --out "$W/ds" "$W"/ev/packages/*.release.tar >/dev/null
  $PY -I tools/compare_datasets.py analysis/dataset "$W/ds"
  echo "[ok] 6b coded dataset re-exported from the release copies"
else
  echo "[skip] 6 evidence archive not given"
fi
echo "ALL STEPS REPRODUCED"
