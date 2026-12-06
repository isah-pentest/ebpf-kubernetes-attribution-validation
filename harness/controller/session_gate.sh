#!/usr/bin/env bash
# Session gate inside an arm (manual v2.4, Section 4 and D41). Run from ~/attrib before every
# confirmatory session:   bash harness/controller/session_gate.sh <NAT|HV|WSL>
# Checks the locked state against freeze/ (arm-baseline.txt, harness.sha256, build.sha256,
# plans.sha256) and the clock gate. Prints PASS/FAIL per item; exit 0 only if all pass.
# VM arms: waits up to 120 s for chrony leap status Normal; if |offset| > 1 ms, one
# `chronyc makestep` (sudo) and a recheck (D26). frx-native: htpdate active, and the median
# offset of the reference servers (htpdate -q) below 1 s.
set -u
A=${1:?arm NAT|HV|WSL}; cd ~/attrib || exit 1
F=freeze; ok=1
chk() { if eval "$2" >/dev/null 2>&1; then echo "PASS $1"; else echo "FAIL $1"; ok=0; fi; }
want_k=$(awk -v a="$A" '$1==a{print $2}' $F/arm-baseline.txt)
want_p=$(awk -v a="$A" '$1==a{print $3}' $F/arm-baseline.txt)
[ -n "$want_k" ] || { echo "FAIL unknown arm $A"; exit 1; }
echo "[gate $A] $(date -u +%Y-%m-%dT%H:%M:%SZ)"
chk "kernel $want_k" '[ "$(uname -r)" = "$want_k" ]'
P=$(dpkg-query -W -f='${Package}\t${Version}\t${Architecture}\n' | sort | sha256sum | cut -c1-64)
chk "package list ${want_p:0:12}… (now ${P:0:12}…)" '[ "$P" = "$want_p" ]'
chk "harness files equal the freeze" 'sha256sum -c --quiet $F/harness.sha256'
chk "plans equal the freeze" '(cd $F/plans && sha256sum -c --quiet ../plans.sha256)'
chk "build files equal the freeze" '(cd build && sha256sum -c --quiet ../$F/build.sha256)'
chk "kind and kubectl binaries" '[ "$(sha256sum < "$(command -v kind)" | cut -c1-64)" = aee6151561422756b764a4ae28e7f44cda5af5a9eead3cc9985112b1de8d8e0d ] && [ "$(sha256sum < "$(command -v kubectl)" | cut -c1-64)" = 6129359f4e1f3848a5572ccb0b26cf28b8ca08cef38c95a765b2f64a2c961a2f ]'
chk "runtime held (docker.io containerd runc)" '[ "$(apt-mark showhold | grep -cE "^(docker.io|containerd|runc)$")" = 3 ]'
chk "automatic apt updates off" '! systemctl is-enabled --quiet apt-daily.timer && ! systemctl is-enabled --quiet apt-daily-upgrade.timer'
chk "node image 1aac8018…" 'docker image inspect kindest/node:v1.37.0 --format "{{.Id}}" | grep -q 1aac8018c42eb5d48fae5be507caaee789fc6d9b9b3f560359dd4157ac00d4f6'
chk "no kind cluster" '[ -z "$(kind get clusters 2>/dev/null)" ]'
chk "every attempt in staging is sealed" '( for d in staging/*/; do [ -d "$d" ] || continue; n=$(basename "$d"); [ -e "staging/$n.package.tar" ] || exit 1; done )'
if [ "$A" = HV ]; then
  chk "E2 wrapper off at session start" '[ ! -e /etc/systemd/system/containerd.service.d/attrib-e2.conf ]'
fi
if [ "$A" = NAT ]; then
  chk "htpdate active" 'systemctl is-active --quiet htpdate'
  OFF=$(htpdate -q www.ntp.org www.example.com www.google.com www.microsoft.com 2>&1 | awk '/Offset/{v=$2; u=$3; if(u=="ms") v=v/1000; print v}' | tail -1)
  echo "     reference-server offset: ${OFF:-none} s"
  chk "clock within 1 s of the reference servers" 'awk -v o="${OFF:-x}" "BEGIN{exit !(o!=\"x\" && o<1 && o>-1)}"'
else
  for i in $(seq 24); do chronyc tracking | grep -q 'Leap status *: Normal' && break; sleep 5; done
  OFF=$(chronyc tracking | awk '/^System time/{print $4}')
  if awk -v o="$OFF" 'BEGIN{exit !(o>0.001)}'; then echo "     offset $OFF s > 1 ms: one makestep"; sudo chronyc makestep >/dev/null; sleep 5; OFF=$(chronyc tracking | awk '/^System time/{print $4}'); fi
  echo "     chrony: $(chronyc tracking | awk -F': ' '/Reference ID/{print $2}') offset $OFF s"
  chk "chrony leap status Normal" 'chronyc tracking | grep -q "Leap status *: Normal"'
  chk "chrony offset <= 1 ms" 'awk -v o="$OFF" "BEGIN{exit !(o<=0.001)}"'
fi
[ $ok = 1 ] && echo "[gate $A] ALL PASS" || echo "[gate $A] STOP: the session does not start"
[ $ok = 1 ]
