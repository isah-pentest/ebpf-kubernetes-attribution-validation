"""Tests for interrupted-run recovery and the privacy screen (Q10).
Run: python3 -I tests/test_recovery_privacy.py"""
import json
import os
import subprocess
import sys
import tarfile
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "analysis"))
import privacy_scan as P  # noqa: E402

RUN = [sys.executable, "-I", os.path.join(ROOT, "controller", "attrib_run.py")]


class RecoveryTests(unittest.TestCase):
    def test_interrupted_attempt_is_sealed_failed_once(self):
        with tempfile.TemporaryDirectory() as st:
            d = os.path.join(st, "QUAL-X-Q10-R1"); os.makedirs(d)
            with open(os.path.join(d, "events.jsonl"), "w") as f:
                f.write('{"seq": 1}\n')
            r = subprocess.run(RUN + ["recover", "--staging", st, "--attempt-id", "QUAL-X-Q10-R1",
                                      "--reason", "harness killed (drill)"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            e = json.loads(r.stdout)
            self.assertEqual(e["state"], "failed")
            self.assertIn("interrupted", e["reason"])
            with tarfile.open(os.path.join(st, "QUAL-X-Q10-R1.package.tar")) as t:
                self.assertIn("./events.jsonl", t.getnames())
                self.assertIn("./error.txt", t.getnames())
            r2 = subprocess.run(RUN + ["recover", "--staging", st, "--attempt-id", "QUAL-X-Q10-R1", "--reason", "again"],
                                capture_output=True, text=True)
            self.assertNotEqual(r2.returncode, 0)


class PrivacyTests(unittest.TestCase):
    def test_finds_identifying_items_and_ignores_cluster_ranges(self):
        d = (b'{"cwd":"/home/someone/x","ip":"192.0.2.10","pod":"10.244.0.6","svc":"10.96.0.1",'
             b'"lo":"127.0.0.1","mac":"00:15:5d:01:02:03","host":"lab-host"}')
        h = P.scan(d, ["lab-host", "someone"])
        self.assertEqual(h.get("ipv4"), 1)
        self.assertEqual(h.get("mac"), 1)
        self.assertEqual(h.get("home_path"), 1)
        self.assertEqual(sum(v for k, v in h.items() if k.startswith("term:")), 2)
        self.assertEqual(P.scan(b'{"pod":"10.244.1.2","nonce":"00112233445566778899aabbccddeeff"}', ["lab-host"]), {})


class ReleaseFilterTests(unittest.TestCase):
    def test_filtered_copy_is_clean_and_scores_identically(self):
        import release_filter as RF
        n1, n2 = "a" * 32, "b" * 32
        ident = {"namespace": "attrib", "pod_name": "target", "pod_uid": "u1",
                 "container_id": "containerd://" + "c" * 64, "container_name": "a"}
        truth = [{"nonce": n, "location": "T-a", "event_type": "api_exec", "verified": True,
                  "oracle_subset": False, "identity": ident, "expected_pids": {}} for n in (n1, n2)]
        pod = {"namespace": "attrib", "name": "target", "uid": "u1",
               "container": {"id": "containerd://" + "c" * 64, "name": "a", "pid": 7}}
        export = [{"process_exec": {"process": {"binary": "/witness", "arguments": f"--nonce {n1}", "pid": 5,
                                                "cwd": "/", "pod": pod}, "parent": {"binary": "/trigger"}},
                   "time": "t", "node_name": "attrib-control-plane"},
                  {"process_exec": {"process": {"binary": "/usr/bin/kubectl", "cwd": "/home/someone/attrib",
                                                "arguments": f"exec target -- /witness --nonce {n2} lab-host"}}}]
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "src")
            os.makedirs(src)
            files = {"plan.json": json.dumps({"attempt_id": "QUAL-T-1", "events": [{"nonce": n1}, {"nonce": n2}]}),
                     "truth.jsonl": "".join(json.dumps(t) + "\n" for t in truth),
                     "export_window.jsonl": "".join(json.dumps(r) + "\n" for r in export),
                     "pods_before.json": json.dumps({"items": [{"metadata": {"name": "target", "namespace": "attrib", "uid": "u1"},
                                                                 "status": {"hostIP": "192.0.2.7", "phase": "Running",
                                                                            "containerStatuses": [{"name": "a", "containerID": "x"}]}}]}),
                     "metrics_before.txt": ("go_info 1\ntetragon_events_total{node=\"192.0.2.7\"} 3\n"
                                            "tetragon_msg_op_total{binary=\"/home/someone/bin/kubectl\",op=\"5\"} 2\n"
                                            "tetragon_msg_op_total{binary=\"/usr/bin/curl\",op=\"5\"} 1\n"
                                            "tetragon_msg_op_total{binary=\"/witness\",op=\"5\"} 4\n"),
                     "config.json": json.dumps({"kubectl": ["/home/someone/bin/kubectl"]})}
            for n, c in files.items():
                with open(os.path.join(src, n), "w") as f:
                    f.write(c)
            pkg = os.path.join(d, "QUAL-T-1.package.tar")
            with tarfile.open(pkg, "w") as t:
                t.add(src, arcname=".")
            out = os.path.join(d, "out")
            os.makedirs(out)
            e = RF.release(pkg, out, ["lab-host", "someone"])
            self.assertEqual(e["kept_records"]["export_window.jsonl"], 1)
            self.assertEqual(e["dropped_records"]["export_window.jsonl"], 1)
            self.assertEqual(e["events_scored_identically"], 2)
            with tarfile.open(os.path.join(out, "QUAL-T-1.release.tar")) as t:
                names = t.getnames()
                for m in t.getmembers():
                    if m.isfile():
                        self.assertEqual(P.scan(t.extractfile(m).read(), ["lab-host", "someone"]), {}, m.name)
                self.assertNotIn("./config.json", names)
                met = t.extractfile("./metrics_before.txt").read().decode()
                self.assertIn('tetragon_msg_op_total{binary="other",op="5"} 3', met)
                self.assertIn('tetragon_msg_op_total{binary="/witness",op="5"} 4', met)
                self.assertIn('tetragon_events_total{node="<ip>"} 3', met)
                rec = json.loads(t.extractfile("./export_window.jsonl").read().decode().splitlines()[0])
                self.assertTrue(rec["process_exec"]["parent_present"])
                self.assertNotIn("cwd", rec["process_exec"]["process"])
            # deterministic: a second run gives the same bytes
            out2 = os.path.join(d, "out2"); os.makedirs(out2)
            self.assertEqual(RF.release(pkg, out2, ["lab-host", "someone"])["release_sha256"], e["release_sha256"])
            # a block-final package has no plan: it uses the batch nonces and is not scored
            fin = os.path.join(d, "fin"); os.makedirs(fin)
            with open(os.path.join(fin, "export_final.jsonl"), "w") as f:
                f.write("".join(json.dumps(r) + "\n" for r in export))
            fpkg = os.path.join(d, "QUAL-T-B1-final.package.tar")
            with tarfile.open(fpkg, "w") as t:
                t.add(fin, arcname=".")
            out3 = os.path.join(d, "out3"); os.makedirs(out3)
            ef = RF.release(fpkg, out3, ["lab-host", "someone"], {n1, n2})
            self.assertEqual(ef["attempt"], "QUAL-T-B1-final")
            self.assertEqual(ef["kept_records"]["export_final.jsonl"], 1)
            self.assertIsNone(ef["events_scored_identically"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
