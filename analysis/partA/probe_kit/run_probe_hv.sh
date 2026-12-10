#!/usr/bin/env bash
# usage: bash ~/kit_v67/run_probe_hv.sh pid1|sham      (post hoc probe session on frx-hv; always restores the wrapper to off)
set -u
M=${1:-}; case "$M" in pid1) U=PID1;; sham) U=SHAM;; *) echo "usage: run_probe_hv.sh pid1|sham"; exit 2;; esac
cd ~/attrib || exit 1
K=$HOME/kit_v67
B=PROBE-$U-1
export ATTRIB_CFG=harness/controller/config.arm.json ATTRIB_STAGING=probe_staging_hv_$M
[ ! -e /etc/systemd/system/containerd.service.d/attrib-e2.conf ] || { echo "STOP: wrapper already on"; exit 1; }
[ -z "$(kind get clusters 2>/dev/null)" ] || { echo "STOP: a kind cluster exists"; exit 1; }
[ ! -e "$ATTRIB_STAGING" ] || { echo "STOP: $ATTRIB_STAGING already exists"; exit 1; }
sudo -v || exit 1
( while true; do sudo -n true 2>/dev/null; sleep 50; done ) & KEEP=$!
cleanup() {
  kill $KEEP 2>/dev/null
  kind delete cluster --name attrib >/dev/null 2>&1
  bash $K/pre_canary.sh stop
  sudo bash harness/controller/e2_wrapper.sh off | grep -E 'drop-in|driver|active'
  echo "[probe $B] wrapper restored $(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
trap cleanup EXIT
mkdir -p "$ATTRIB_STAGING"
echo "[probe $B] start $(date -u +%Y-%m-%dT%H:%M:%SZ) uptime_s=$(cut -d' ' -f1 /proc/uptime)"
sudo bash harness/controller/e2_wrapper.sh "$M" >/dev/null || { echo "WRAPPER FAILED"; exit 1; }
sudo bash harness/controller/e2_wrapper.sh status
bash $K/pre_canary.sh start
bash $K/probe_session.sh "$B" probe:t0 freeze/plans/E2-S1-$U-W.plan.json probe:t1 chain:$M
echo "[probe $B] end $(date -u +%Y-%m-%dT%H:%M:%SZ)"
