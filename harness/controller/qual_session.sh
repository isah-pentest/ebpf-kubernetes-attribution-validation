#!/usr/bin/env bash
# Qualification block (manual v2.3, Section 10): one fresh kind cluster, the given plans in
# order, final export collection, cluster deleted. Engineering only; outcomes are logged.
#   qual_session.sh <block-id> <step> [<step> ...]
# A step is a plan file (run), selftest:<plan file> (self-test), fault:meta-off|sensor-off (live fault),
# kill:<seconds>:<plan file> (Q10 drill: controller killed, attempt recovered and sealed as failed),
# or chain:<unwrapped|sham|pid1|record> (namespace chains written to <staging>/<block>-chain.json; needs sudo).
# Runs from ~/attrib with build/ and harness/ in place; config harness/controller/config.qual.json.
set -u
cd ~/attrib || exit 1
BLOCK=$1; shift
CFG=${ATTRIB_CFG:-harness/controller/config.qual.json}   # confirmatory: config.arm.json
STG=${ATTRIB_STAGING:-qual}                                # confirmatory: staging
K="kubectl --context kind-attrib"
log() { echo "[$BLOCK] $1 $(date -u +%Y-%m-%dT%H:%M:%SZ)"; }
fail() { log "STOPPED: $1"; kind delete cluster --name attrib >/dev/null 2>&1; exit 1; }
log "block start"
[ -z "$(kind get clusters 2>/dev/null)" ] || fail "a kind cluster already exists"
docker image inspect kindest/node:v1.37.0 --format '{{.Id}}' | grep -q 1aac8018c42eb5d48fae5be507caaee789fc6d9b9b3f560359dd4157ac00d4f6 || fail "node image ID"
kind create cluster --name attrib --config build/cluster/kind-attrib.yaml >/dev/null 2>&1 || fail "kind create"
kind load image-archive build/images/attrib-images.tar --name attrib >/dev/null || fail "image archive"
IDS=$(docker exec attrib-control-plane crictl images --no-trunc | grep -E 'attrib/workload|tetragon' | awk '{print $3}' | sort | tr '\n' ' ')
echo "[$BLOCK] in-node IDs: $IDS"
for want in 27f4a951a32a7882f724c814bc8d37c9fecf1f9d5ba4d3635ea6900ade76e4af 7949ffda3d942495cf152ace94ad55e1f332975896fc221199be7d78b7011a9b 189763672677480d714c762aeb693e129d186597e7d84319c66615c1725ec297; do
  case "$IDS" in *"$want"*) ;; *) fail "in-node image ID $want missing";; esac
done
$K apply -f build/tetragon/tetragon-1.8.0-attrib-rendered.yaml >/dev/null || fail "tetragon apply"
$K -n kube-system rollout status ds/tetragon --timeout=180s >/dev/null || fail "tetragon rollout"
$K apply -f build/cluster/attrib-workload.yaml >/dev/null || fail "workload apply"
$K -n attrib wait --for=condition=Ready pod --all --timeout=120s >/dev/null || fail "pods not Ready"
log "cluster ready"
for p in "$@"; do
  case "$p" in
    fault:*)    bash harness/controller/live_fault.sh "${p#fault:}" || fail "live fault ${p#fault:}" ;;
    chain:*)    # runtime depth / manipulation check of this block (manual: measured every block; Q7, S3)
                e=${p#chain:}; arg=""; [ "$e" != record ] && arg="--expect $e"
                sleep 15; sudo -n python3 -I harness/controller/ns_chain.py $arg --out "$STG/$BLOCK-chain.json" | tail -1 || log "chain record not written" ;;
    kill:*)     # Q10 recovery drill: kill the controller after N s, then seal the attempt as failed
                n=${p#kill:}; secs=${n%%:*}; plan=${n#*:}
                id=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['attempt_id'])" "$plan")
                timeout -s KILL "$secs" python3 -I harness/controller/attrib_run.py run --config "$CFG" --plan "$plan" --staging "$STG" --note "$BLOCK drill"
                pkill -u "$(id -u)" -f "kubectl --context kind-attrib -n attrib port-forward" ; pkill -u "$(id -u)" -f "tail -F -n 0 /var/log/tetragon"
                docker exec attrib-control-plane sh -c "$(python3 -c 'import sys; sys.path.insert(0,"harness/controller"); import attrib_run; print(attrib_run.STOP_TAIL)')" ; sleep 2
                python3 -I harness/controller/attrib_run.py recover --staging "$STG" --attempt-id "$id" --reason "controller killed after ${secs}s (Q10 drill)" ;;
    selftest:*) python3 -I harness/controller/attrib_selftest.py run --config "$CFG" --plan "${p#selftest:}" --staging "$STG" --note "$BLOCK" ;;
    *)          python3 -I harness/controller/attrib_run.py run --config "$CFG" --plan "$p" --staging "$STG" --note "$BLOCK" ;;
  esac
done
python3 -I harness/controller/attrib_run.py collect-final --config "$CFG" --staging "$STG" --block-id "$BLOCK" >/dev/null && log "final export collected"
R=$($K -n kube-system get pods -l app.kubernetes.io/name=tetragon -o jsonpath='{.items[*].status.containerStatuses[*].restartCount}' 2>/dev/null)
echo "${R:-no agent pod} (tetragon restarts)"
kind delete cluster --name attrib >/dev/null 2>&1
log "block end"
