#!/usr/bin/env python3
"""Known-answer self-test `attrib-selftest` (manual v2.3, Section 9). Standard library only.

  attrib_selftest.py run     --config CFG --plan PLAN --staging DIR [--note TEXT]
  attrib_selftest.py verdict --package PKG.tar [--k K]

`run` checks that the sensor is running, executes the self-test plan (K witnessed events
over the three locations) with the run controller, scores the sealed package with the
frozen scorer and contract, and writes <attempt>.selftest.json next to the package.
`verdict` recomputes the verdict from an existing package.

Verdicts (checked in this order):
  UNSUPPORTED   sensor not running; or the export holds no record of the contracted type,
                or no witness record carries the pod object at all
  INCONCLUSIVE  fewer than K verified events, or collection incomplete (run not completed)
  FAIL          at least one U, M or L event
  PASS          K verified events, all C; reported with the one-sided 95% upper bound
                1 - 0.05**(1/K) on the per-event error rate (independence assumed)
"""
import argparse
import json
import os
import subprocess
import sys
import tarfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scorer"))
import attrib_scorer as S  # noqa: E402

CONTRACT = os.path.join(ROOT, "contract", "field_contract.v1.0.json")


def upper_bound(k):
    return 1 - 0.05 ** (1 / k)


def get_path(obj, dotted):
    return S.get_path(obj, dotted)


def decide(events, k, sensor_running, run_completed, export, contract):
    """Return (verdict, details). events: scorer output for the self-test plan."""
    key = contract["contracted_record_key"]
    bodies = [r[key] for r in export if isinstance(r, dict) and key in r]
    witness = [b for b in bodies if get_path(b, contract["binary_field"]) == contract["witness_binary"]]
    counts = {c: sum(1 for e in events if e["class"] == c) for c in ("C", "U", "M", "L", "X")}
    verified = len(events) - counts["X"]
    details = {"k": k, "counts": counts, "verified": verified, "sensor_running": sensor_running,
               "run_completed": run_completed, "contracted_records": len(bodies),
               "witness_records": len(witness),
               "witness_records_with_pod": sum(1 for b in witness if get_path(b, contract["pod_object"]) is not None)}
    if not sensor_running or not bodies or (witness and details["witness_records_with_pod"] == 0):
        return "UNSUPPORTED", details
    if not run_completed or verified < k:
        return "INCONCLUSIVE", details
    if counts["U"] or counts["M"] or counts["L"]:
        return "FAIL", details
    details["upper_bound_95"] = upper_bound(k)
    return "PASS", details


def score_package(path, k=None):
    with tarfile.open(path) as t:
        g = lambda n: t.extractfile(n).read().decode()
        names = set(t.getnames())
        truth = [json.loads(l) for l in g("./truth.jsonl").splitlines()] if "./truth.jsonl" in names else []
        export = [json.loads(l) for l in g("./export_window.jsonl").splitlines() if l.strip()] \
            if "./export_window.jsonl" in names else []
        plan = json.loads(g("./plan.json"))
        completed = "./error.txt" not in names and "./truth.jsonl" in names
        pre = json.loads(g("./selftest_preflight.json")) if "./selftest_preflight.json" in names else {}
    contract = json.load(open(CONTRACT))
    events = S.Scorer(contract).score(truth, export, []) if truth else []
    k = k or plan["n_events"]
    verdict, details = decide(events, k, pre.get("sensor_running", True), completed, export, contract)
    details.update({"attempt_id": plan["attempt_id"], "verdict": verdict})
    return details


def sensor_running(cfg):
    r = subprocess.run(cfg["kubectl"] + ["-n", "kube-system", "get", "pods", "-l",
                                         "app.kubernetes.io/name=tetragon", "-o", "json"],
                       capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        return False, r.stderr.strip()[-300:]
    pods = json.loads(r.stdout)["items"]
    ok = any(p["status"].get("phase") == "Running" and
             all(c.get("ready") for c in p["status"].get("containerStatuses", [])) for p in pods)
    return ok, f"{len(pods)} tetragon pod(s)"


def cmd_run(a):
    cfg = json.load(open(a.config))
    plan = json.load(open(a.plan))
    attempt = plan["attempt_id"]
    ok, why = sensor_running(cfg)
    pre = {"sensor_running": ok, "detail": why}
    # the preflight result goes into the package via a sidecar the controller copies
    pre_path = os.path.join(a.staging, f"{attempt}.selftest_preflight.json")
    os.makedirs(a.staging, exist_ok=True)
    with open(pre_path, "w") as f:
        json.dump(pre, f, sort_keys=True)
    env = dict(os.environ, ATTRIB_EXTRA_FILE=pre_path, ATTRIB_EXTRA_NAME="selftest_preflight.json")
    r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "attrib_run.py"), "run", "--config", a.config,
                        "--plan", a.plan, "--staging", a.staging, "--note", a.note or "selftest"],
                       env=env, capture_output=True, text=True)
    sys.stderr.write(r.stderr)
    pkg = os.path.join(a.staging, f"{attempt}.package.tar")
    if not os.path.exists(pkg):
        print(json.dumps({"attempt_id": attempt, "verdict": "INCONCLUSIVE", "reason": "no package"}))
        return 1
    res = score_package(pkg)
    res["package_sha256"] = open(os.path.join(a.staging, f"{attempt}.package.sha256")).read().split()[0]
    out = os.path.join(a.staging, f"{attempt}.selftest.json")
    with open(out, "w") as f:
        json.dump(res, f, indent=1, sort_keys=True)
    print(json.dumps({k: res[k] for k in ("attempt_id", "verdict", "counts", "verified")}))
    return 0


def main():
    ap = argparse.ArgumentParser(description="attrib-selftest")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--config", required=True)
    r.add_argument("--plan", required=True)
    r.add_argument("--staging", required=True)
    r.add_argument("--note")
    v = sub.add_parser("verdict")
    v.add_argument("--package", required=True)
    v.add_argument("--k", type=int)
    a = ap.parse_args()
    if a.cmd == "run":
        return cmd_run(a)
    print(json.dumps(score_package(a.package, a.k), indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
