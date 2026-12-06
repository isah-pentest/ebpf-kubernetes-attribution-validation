"""Tests for the self-test verdicts and record-level fault injection (Q9).
Run: python3 -I tests/test_selftest.py   (record-fault tests need NumPy)."""
import copy
import json
import os
import sys
import tarfile
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "controller"))
sys.path.insert(0, os.path.join(ROOT, "scorer"))
sys.path.insert(0, os.path.join(ROOT, "analysis"))
import attrib_scorer as S  # noqa: E402
import attrib_selftest as T  # noqa: E402

CONTRACT = json.load(open(os.path.join(ROOT, "contract", "field_contract.v1.0.json")))
LOCS = {"T-a": ("target", "uid-t", "a" * 64, "a"), "T-b": ("target", "uid-t", "b" * 64, "b"),
        "D": ("decoy", "uid-d", "d" * 64, "a")}


def ident(loc):
    pod, uid, cid, c = LOCS[loc]
    return {"namespace": "attrib", "pod_name": pod, "pod_uid": uid, "container_id": "containerd://" + cid,
            "container_name": c}


def rec(n, loc, pod=True):
    i = ident(loc)
    p = {"binary": "/witness", "arguments": f"--nonce {n}", "pid": 1}
    if pod:
        p["pod"] = {"namespace": i["namespace"], "name": i["pod_name"], "uid": i["pod_uid"],
                    "container": {"id": i["container_id"], "name": i["container_name"], "pid": 7}}
    return {"process_exec": {"process": p}, "time": "2026-12-04T00:00:00Z"}


def run_data(k=120, pod=True):
    locs = ["T-a", "T-b", "D"]
    truth, export = [], []
    for i in range(k):
        n = f"{i + 1:032x}"; loc = locs[i % 3]
        truth.append({"nonce": n, "location": loc, "event_type": "api_exec", "verified": True,
                      "oracle_subset": False, "identity": ident(loc), "expected_pids": {}})
        export.append(rec(n, loc, pod))
    return truth, export


def verdict(truth, export, sensor=True, completed=True, k=120):
    events = S.Scorer(CONTRACT).score(truth, export, [])
    return T.decide(events, k, sensor, completed, export, CONTRACT)


class VerdictTests(unittest.TestCase):
    def test_pass_with_bound(self):
        v, d = verdict(*run_data())
        self.assertEqual(v, "PASS")
        self.assertAlmostEqual(d["upper_bound_95"], 0.0247, places=4)

    def test_fail_on_one_lost_event(self):
        t, e = run_data(); e.pop(5)
        self.assertEqual(verdict(t, e)[0], "FAIL")

    def test_fail_on_one_misattribution(self):
        t, e = run_data(); e[0] = rec(t[0]["nonce"], "D")
        self.assertEqual(verdict(t, e)[0], "FAIL")

    def test_inconclusive_when_unverified(self):
        t, e = run_data(); t[3]["verified"] = False
        self.assertEqual(verdict(t, e)[0], "INCONCLUSIVE")

    def test_inconclusive_when_run_incomplete(self):
        self.assertEqual(verdict(*run_data(), completed=False)[0], "INCONCLUSIVE")

    def test_unsupported_when_sensor_down(self):
        self.assertEqual(verdict(*run_data(), sensor=False)[0], "UNSUPPORTED")

    def test_unsupported_without_contracted_records(self):
        t, _ = run_data()
        self.assertEqual(verdict(t, [])[0], "UNSUPPORTED")

    def test_unsupported_when_no_record_has_pod(self):
        self.assertEqual(verdict(*run_data(pod=False))[0], "UNSUPPORTED")

    def test_never_pass_under_live_fault_shapes(self):
        t, e = run_data()
        for half in (e[:60] + [rec(x["nonce"], x["location"], pod=False) for x in t[60:]],):
            self.assertNotEqual(verdict(t, half)[0], "PASS")


def make_package(path, truth, export):
    with tempfile.TemporaryDirectory() as d:
        for name, rows in (("truth.jsonl", truth), ("export_window.jsonl", export)):
            with open(os.path.join(d, name), "w") as f:
                for r in rows:
                    f.write(json.dumps(r) + "\n")
        with open(os.path.join(d, "plan.json"), "w") as f:
            json.dump({"attempt_id": "QUAL-TEST", "n_events": len(truth)}, f)
        with tarfile.open(path, "w") as t:
            t.add(d, arcname=".")


try:
    import numpy  # noqa: F401
    import record_faults as F
except ImportError:
    F = None


@unittest.skipUnless(F, "needs NumPy")
class RecordFaultTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.pkgs = []
        for j in range(3):
            t, e = run_data(120)
            for x in t:
                x["nonce"] = f"{j:02x}" + x["nonce"][2:]
            e = [rec(x["nonce"], x["location"]) for x in t]
            p = os.path.join(cls.tmp.name, f"p{j}.tar"); make_package(p, t, e); cls.pkgs.append(p)
        cls.pool = F.load_pool(cls.pkgs)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_pool_and_package_verdict(self):
        self.assertEqual(len(self.pool), 360)
        self.assertEqual(T.score_package(self.pkgs[0])["verdict"], "PASS")

    def test_exact_injection_loss_and_swap(self):
        for fault in ("loss", "swap"):
            r = F.exact(self.pool, fault, 0.05, 7)
            self.assertEqual(r["injected"], 18)
            self.assertTrue(r["exact"], r)

    def test_detection_rate_matches_analytic(self):
        r = F.simulate(self.pool, "swap", 0.02, 120, 400, 11)
        self.assertLessEqual(r["ci95"][0], r["analytic"])
        self.assertGreaterEqual(r["ci95"][1], r["analytic"])
        z = F.simulate(self.pool, "loss", 0.0, 120, 50, 3)
        self.assertEqual(z["fail"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
