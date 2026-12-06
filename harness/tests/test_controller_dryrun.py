"""Dry run of plan_gen + controller + scorer without a cluster (needs Linux and root, because
the stand-in kubectl runs the real witness from /witness). Build the witness and trigger first:
  CGO_ENABLED=0 go build -o $BIN/witness ./workload/cmd/witness   (and trigger)
  ATTRIB_TEST_BIN=$BIN python3 -I tests/test_controller_dryrun.py
"""
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.environ.get("ATTRIB_TEST_BIN", "")
sys.path.insert(0, os.path.join(ROOT, "controller"))
sys.path.insert(0, os.path.join(ROOT, "scorer"))
import plan_gen  # noqa: E402
import attrib_scorer as S  # noqa: E402


@unittest.skipUnless(BIN and os.geteuid() == 0, "needs ATTRIB_TEST_BIN and root")
class DryRun(unittest.TestCase):
    def test_full_run(self):
        shutil.copy(os.path.join(BIN, "witness"), "/witness")
        os.chmod("/witness", 0o755)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                state = os.path.join(tmp, "state"); os.makedirs(state)
                plan = plan_gen.make_plan(42, "QUAL-DRY-0001", "scored", 12, 3)
                plan_path = os.path.join(tmp, "plan.json")
                json.dump(plan, open(plan_path, "w"))
                fk = [sys.executable, os.path.join(ROOT, "tests", "fakes", "fake_kubectl.py")]
                cfg = {"kubectl": fk, "docker": [sys.executable, os.path.join(ROOT, "tests", "fakes", "fake_docker.py"), "--"],
                       "namespace": "attrib", "node_container": "fake-node",
                       "hold_ms": 300, "spacing_s": 0.05, "window_s": 0.5, "watch_export": True,
                       "locations": {
                           "T-a": {"pod": "target", "container": "a", "remote_port": 8080, "local_port": 28080, "witness_file": "/w/witness-a.jsonl"},
                           "T-b": {"pod": "target", "container": "b", "remote_port": 8081, "local_port": 28081, "witness_file": "/w/witness-b.jsonl"},
                           "D": {"pod": "decoy", "container": "a", "remote_port": 8080, "local_port": 28082, "witness_file": "/w/witness-a.jsonl"}}}
                cfg_path = os.path.join(tmp, "config.json"); json.dump(cfg, open(cfg_path, "w"))
                staging = os.path.join(tmp, "staging")
                env = dict(os.environ, FAKE_STATE=state, FAKE_TRIGGER=os.path.join(BIN, "trigger"))
                r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "controller", "attrib_run.py"), "run",
                                    "--config", cfg_path, "--plan", plan_path, "--staging", staging],
                                   env=env, capture_output=True, text=True, timeout=120)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                entry = json.loads(r.stdout.strip().splitlines()[-1])
                self.assertEqual(entry["state"], "completed")
                tar = os.path.join(staging, "QUAL-DRY-0001.package.tar")
                side = os.path.join(staging, "QUAL-DRY-0001.package.sha256")
                self.assertEqual(open(side).read().split()[0], entry["package_sha256"])
                with tarfile.open(tar) as t:
                    names = set(t.getnames())
                    for need in ("./truth.jsonl", "./export_window.jsonl", "./events.jsonl", "./plan.json",
                                 "./pods_before.json", "./pods_after.json", "./contents.sha256",
                                 "./metrics_before.txt", "./metrics_after.txt", "./run_summary.json"):
                        self.assertIn(need, names)
                    truth = [json.loads(l) for l in t.extractfile("./truth.jsonl").read().decode().splitlines()]
                    export = [json.loads(l) for l in t.extractfile("./export_window.jsonl").read().decode().splitlines()]
                    summary = json.loads(t.extractfile("./run_summary.json").read().decode())
                    self.assertIn("./export_arrivals.jsonl", names)
                self.assertEqual(summary["timing"]["arrived"], 12)
                self.assertEqual(summary["timing"]["missing"], 0)
                self.assertGreaterEqual(summary["timing"]["latency_max_s"], 0)
                self.assertLess(summary["timing"]["latency_max_s"], 5)
                self.assertEqual(len(truth), 12)
                self.assertTrue(all(x["verified"] for x in truth))
                self.assertEqual(sum(1 for x in truth if x.get("oracle", {}).get("found")), 3)
                for x in truth:
                    if x["oracle_subset"]:
                        self.assertEqual(x["oracle"]["nspid"][-1], x["witness"]["pid_in_container"])
                contract = json.load(open(os.path.join(ROOT, "contract", "field_contract.v1.0.json")))
                events = S.Scorer(contract).score(truth, export, [])
                self.assertEqual({e["class"] for e in events}, {"C"})
                self.assertTrue(all(e["controller_records"] == 1 for e in events))
                vantage = os.readlink("/proc/self/ns/pid")
                for e, x in zip(events, truth):
                    if x["oracle_subset"]:
                        if vantage == "pid:[4026531836]":
                            self.assertIn("process.pid", x["expected_pids"])
                            self.assertEqual(e["pid_check"], {"process.pid": True, "process.pod.container.pid": True})
                        else:
                            self.assertFalse(x["process_pid_evaluable"])
                log = [json.loads(l) for l in open(os.path.join(staging, "local_log.jsonl"))]
                self.assertEqual([l["state"] for l in log], ["running", "completed"])
        finally:
            os.remove("/witness")


    def test_selftest_pass_and_unsupported(self):
        shutil.copy(os.path.join(BIN, "witness"), "/witness")
        os.chmod("/witness", 0o755)
        try:
            for off, want in (("0", "PASS"), ("1", "UNSUPPORTED")):
                with tempfile.TemporaryDirectory() as tmp:
                    state = os.path.join(tmp, "state"); os.makedirs(state)
                    plan = plan_gen.make_plan(9, "QUAL-DRY-ST" + off, "selftest", 12, 0)
                    plan_path = os.path.join(tmp, "plan.json"); json.dump(plan, open(plan_path, "w"))
                    fk = [sys.executable, os.path.join(ROOT, "tests", "fakes", "fake_kubectl.py")]
                    cfg = {"kubectl": fk, "docker": [sys.executable, os.path.join(ROOT, "tests", "fakes", "fake_docker.py"), "--"],
                           "namespace": "attrib", "node_container": "fake-node", "hold_ms": 0, "spacing_s": 0.02, "window_s": 0.3,
                           "locations": {
                               "T-a": {"pod": "target", "container": "a", "remote_port": 8080, "local_port": 28180, "witness_file": "/w/a"},
                               "T-b": {"pod": "target", "container": "b", "remote_port": 8081, "local_port": 28181, "witness_file": "/w/b"},
                               "D": {"pod": "decoy", "container": "a", "remote_port": 8080, "local_port": 28182, "witness_file": "/w/a"}}}
                    cfg_path = os.path.join(tmp, "config.json"); json.dump(cfg, open(cfg_path, "w"))
                    staging = os.path.join(tmp, "staging")
                    env = dict(os.environ, FAKE_STATE=state, FAKE_TRIGGER=os.path.join(BIN, "trigger"), FAKE_SENSOR_OFF=off)
                    r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "controller", "attrib_selftest.py"), "run",
                                        "--config", cfg_path, "--plan", plan_path, "--staging", staging],
                                       env=env, capture_output=True, text=True, timeout=120)
                    self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                    res = json.load(open(os.path.join(staging, plan["attempt_id"] + ".selftest.json")))
                    self.assertEqual(res["verdict"], want, res)
                    with tarfile.open(os.path.join(staging, plan["attempt_id"] + ".package.tar")) as t:
                        self.assertIn("./selftest_preflight.json", t.getnames())
        finally:
            os.remove("/witness")

    def test_apparatus_failure_is_sealed_and_logged(self):
        with tempfile.TemporaryDirectory() as tmp:
            plan = plan_gen.make_plan(7, "QUAL-DRY-FAIL", "warmup", 6, 0)
            plan_path = os.path.join(tmp, "plan.json")
            with open(plan_path, "w") as f:
                json.dump(plan, f)
            fk = [sys.executable, os.path.join(ROOT, "tests", "fakes", "fake_kubectl.py")]
            cfg = {"kubectl": fk, "namespace": "attrib", "node_container": "fake-node", "hold_ms": 0,
                   "spacing_s": 0, "window_s": 0, "port_forward_timeout_s": 2,
                   "locations": {"T-a": {"pod": "target", "container": "a", "remote_port": 9999,
                                         "local_port": 28090, "witness_file": "/w/x"}}}
            cfg_path = os.path.join(tmp, "config.json")
            with open(cfg_path, "w") as f:
                json.dump(cfg, f)
            staging = os.path.join(tmp, "staging")
            env = dict(os.environ, FAKE_STATE=tmp, FAKE_TRIGGER="/nonexistent")
            r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "controller", "attrib_run.py"), "run",
                                "--config", cfg_path, "--plan", plan_path, "--staging", staging],
                               env=env, capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 1)
            entry = json.loads(r.stdout.strip().splitlines()[-1])
            self.assertEqual(entry["state"], "failed")
            self.assertIn("port-forward not ready", entry["reason"])
            self.assertTrue(os.path.exists(os.path.join(staging, "QUAL-DRY-FAIL.package.tar")))
            r2 = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "controller", "attrib_run.py"), "run",
                                 "--config", cfg_path, "--plan", plan_path, "--staging", staging],
                                env=env, capture_output=True, text=True, timeout=60)
            self.assertNotEqual(r2.returncode, 0)
            self.assertIn("never overwritten", r2.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
