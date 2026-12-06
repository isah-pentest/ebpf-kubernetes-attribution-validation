"""Tests for the confirmatory schedule generator. Run: python3 -I tests/test_schedule.py (needs NumPy)."""
import collections
import itertools
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "controller"))
import make_schedule as M  # noqa: E402


class ScheduleTests(unittest.TestCase):
    def test_design(self):
        sch, key = M.make(123456789)
        orders = [tuple(r["order"]) for r in sch["e1_rounds"]]
        self.assertEqual(sorted(orders), sorted(itertools.permutations(M.ARMS)))      # six orders once each
        blocks = [b for s in sch["e1_e3_sessions"] for b in s["blocks"]]
        e1 = [b for b in blocks if b["experiment"] == "E1"]
        e3 = [b for b in blocks if b["experiment"] == "E3"]
        self.assertEqual(len(e1), 18)
        self.assertEqual(collections.Counter(b["arm"] for b in e1), {"NAT": 6, "HV": 6, "WSL": 6})
        self.assertEqual(sorted(b["arm"] for b in e3), ["HV", "NAT", "WSL"])
        self.assertTrue(all(b["round"] == 6 for b in e3))
        for s in sch["e1_e3_sessions"]:                         # live-fault build follows the E1 block
            if len(s["blocks"]) == 2:
                self.assertEqual([b["experiment"] for b in s["blocks"]], ["E1", "E3"])
        self.assertEqual(len(sch["e2_sessions"]), 6)
        for s in sch["e2_sessions"]:
            self.assertEqual(sorted(s["order"]), ["PID1", "SHAM"])
        self.assertEqual(sorted(key["arms"].values()), ["A", "B", "C"])
        self.assertEqual(sorted(key["e2_conditions"].values()), ["X", "Y"])

    def test_deterministic_and_seed_specific(self):
        self.assertEqual(M.make(1), M.make(1))
        self.assertNotEqual(M.make(1)[0]["e1_rounds"], M.make(2)[0]["e1_rounds"])

    def test_write_counts_and_plans(self):
        with tempfile.TemporaryDirectory() as d:
            sch, key, n = M.write(777, d)
            self.assertEqual(n, 18 * 4 + 3 * 4 + 12 * 3)           # 120 plans
            self.assertEqual(len(os.listdir(os.path.join(d, "plans"))), n)
            p = json.load(open(os.path.join(d, "plans", "E1-R1-HV-S1.plan.json")))
            self.assertEqual((p["n_events"], p["n_oracle"], p["kind"]), (120, 10, "scored"))
            st = json.load(open(os.path.join(d, "plans", "E3-LF-WSL-STM.plan.json")))
            self.assertEqual((st["n_events"], st["kind"]), (120, "selftest"))
            nonces = []
            for f in os.listdir(os.path.join(d, "plans")):
                nonces += [e["nonce"] for e in json.load(open(os.path.join(d, "plans", f)))["events"]]
            self.assertEqual(len(nonces), len(set(nonces)))      # no nonce repeats across the study


if __name__ == "__main__":
    unittest.main(verbosity=2)
