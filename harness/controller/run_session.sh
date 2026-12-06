#!/usr/bin/env bash
# One confirmatory session (manual v2.4; Stage E). Run from ~/attrib after session_gate.sh passed:
#   bash harness/controller/run_session.sh <session-id>        e.g. E1-R1-WSL, E2-S3
# Blocks run with config.arm.json into ~/attrib/staging; E2 sessions switch the containerd/dockerd
# wrapper before each block (sudo) and restore it at the end.
set -u
cd ~/attrib || exit 1
S=$1
export ATTRIB_CFG=harness/controller/config.arm.json ATTRIB_STAGING=staging
mkdir -p staging
mapfile -t LINES < <(python3 -I harness/controller/session_steps.py freeze/schedule.json freeze/plans "$S") || exit 1
[ ${#LINES[@]} -gt 0 ] || { echo "no steps for $S"; exit 1; }
sudo -v || exit 1                                   # chain records (every block) and E2 wrapper
( while true; do sudo -n true 2>/dev/null; sleep 50; done ) & KEEP=$!
if printf '%s\n' "${LINES[@]}" | grep -q '^WRAP'; then
  trap 'kill $KEEP 2>/dev/null; sudo bash harness/controller/e2_wrapper.sh off >/dev/null' EXIT
else
  trap 'kill $KEEP 2>/dev/null' EXIT
fi
echo "[session $S] start $(date -u +%Y-%m-%dT%H:%M:%SZ)"
for line in "${LINES[@]}"; do
  read -r kind block rest <<< "$line"
  if [ "$kind" = WRAP ]; then
    sudo bash harness/controller/e2_wrapper.sh "$block" | grep -E 'drop-in|driver|active' || { echo "[session $S] WRAPPER FAILED ($block)"; exit 1; }
    continue
  fi
  bash harness/controller/qual_session.sh "$block" $rest || { echo "[session $S] block $block STOPPED"; exit 1; }
done
echo "[session $S] end $(date -u +%Y-%m-%dT%H:%M:%SZ)"
