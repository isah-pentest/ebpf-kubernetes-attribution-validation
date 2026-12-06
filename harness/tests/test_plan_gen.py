"""Tests for the run-plan generator. Run: python3 -I tests/test_plan_gen.py (needs NumPy)."""
import collections
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "controller"))
import plan_gen as P  # noqa: E402


class PlanGenTests(unittest.TestCase):
    def test_scored_run_balance_and_oracle(self):
        p = P.make_plan(20261203, "E1-R1-hv-S1-B1-RUN1", "scored", 120, 10)
        c = collections.Counter((e["location"], e["event_type"]) for e in p["events"])
        self.assertEqual(set(c.values()), {20})
        o = collections.Counter((e["location"], e["event_type"]) for e in p["events"] if e["oracle"])
        self.assertEqual(sum(o.values()), 10)
        self.assertTrue(all(v in (1, 2) for v in o.values()) and len(o) == 6)
        self.assertEqual([e["seq"] for e in p["events"]], list(range(1, 121)))
        self.assertEqual(len({e["nonce"] for e in p["events"]}), 120)

    def test_warmup_counts(self):
        p = P.make_plan(20261203, "W", "warmup", 20, 0)
        c = collections.Counter((e["location"], e["event_type"]) for e in p["events"])
        self.assertEqual(sorted(c.values()), [3, 3, 3, 3, 4, 4])
        self.assertFalse(any(e["oracle"] for e in p["events"]))

    def test_deterministic_and_attempt_specific(self):
        a = P.make_plan(1, "A", "scored", 120, 10)
        self.assertEqual(a, P.make_plan(1, "A", "scored", 120, 10))
        self.assertNotEqual(a["events"], P.make_plan(1, "B", "scored", 120, 10)["events"])
        self.assertNotEqual(a["events"], P.make_plan(2, "A", "scored", 120, 10)["events"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
