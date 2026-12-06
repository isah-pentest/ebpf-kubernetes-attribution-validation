#!/usr/bin/env bash
# Live faults for the self-test validation (manual v2.3, Section 9; Q9 and E3).
#   live_fault.sh meta-off     Kubernetes metadata enrichment disabled (tetragon-config enable-k8s-api=false; agent restarted)
#   live_fault.sh sensor-off   sensor stopped (DaemonSet pinned to a node label that no node has; agent pod removed)
# Each action prints what it changed and stops with exit 1 if the expected setting is not found.
set -u
K="kubectl --context kind-attrib -n kube-system"
ts() { date -u +%Y-%m-%dT%H:%M:%SZ; }
case "${1:-}" in
  meta-off)
    v=$($K get configmap tetragon-config -o jsonpath='{.data.enable-k8s-api}')
    echo "[fault meta-off] enable-k8s-api before: '$v' $(ts)"
    [ "$v" = "true" ] || { echo "[fault meta-off] STOPPED: expected enable-k8s-api=true"; exit 1; }
    $K patch configmap tetragon-config --type merge -p '{"data":{"enable-k8s-api":"false"}}' >/dev/null || exit 1
    $K rollout restart ds/tetragon >/dev/null && $K rollout status ds/tetragon --timeout=180s >/dev/null || exit 1
    sleep 20
    echo "[fault meta-off] enable-k8s-api now: '$($K get configmap tetragon-config -o jsonpath='{.data.enable-k8s-api}')'; agent restarted $(ts)"
    ;;
  sensor-off)
    $K patch ds tetragon --type merge -p '{"spec":{"template":{"spec":{"nodeSelector":{"attrib-sensor-off":"true"}}}}}' >/dev/null || exit 1
    for i in $(seq 60); do
      n=$($K get pods -l app.kubernetes.io/name=tetragon --no-headers 2>/dev/null | wc -l)
      [ "$n" -eq 0 ] && break; sleep 2
    done
    echo "[fault sensor-off] tetragon pods remaining: $n $(ts)"
    [ "$n" -eq 0 ] || { echo "[fault sensor-off] STOPPED: agent pod still present"; exit 1; }
    ;;
  *) echo "usage: live_fault.sh meta-off|sensor-off"; exit 2;;
esac
