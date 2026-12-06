"""Tests for the hash-chained ledger. Run: python3 -I tests/test_ledger.py"""
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "ledger"))
import attempt_ledger as L  # noqa: E402


def e(aid, state, t, **kw):
    d = {"attempt_id": aid, "state": state, "time_utc": t}
    d.update(kw)
    return d


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.d.name, "ledger.jsonl")

    def tearDown(self):
        self.d.cleanup()

    def test_append_and_verify(self):
        L.append(self.path, [e("A1", "planned", "2027-01-01T00:00:00Z"),
                             e("A2", "planned", "2027-01-01T00:00:00Z")])
        L.append(self.path, [e("A1", "running", "2027-01-02T10:00:00Z"),
                             e("A1", "completed", "2027-01-02T10:30:00Z", package_sha256="f" * 64)])
        self.assertEqual(L.verify(self.path), [])
        self.assertEqual(len(L.read(self.path)), 4)

    def test_edited_line_is_detected(self):
        L.append(self.path, [e("A1", "planned", "t"), e("A2", "planned", "t")])
        rows = L.read(self.path)
        rows[0]["state"] = "completed"
        with open(self.path, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
        self.assertTrue(L.verify(self.path))
        with self.assertRaises(SystemExit):
            L.append(self.path, [e("A3", "planned", "t")])

    def test_deleted_line_is_detected(self):
        L.append(self.path, [e("A1", "planned", "t"), e("A2", "planned", "t"), e("A3", "planned", "t")])
        rows = L.read(self.path)
        del rows[1]
        with open(self.path, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
        self.assertTrue(L.verify(self.path))

    def test_failure_states_need_reason(self):
        with self.assertRaises(SystemExit):
            L.append(self.path, [e("A1", "aborted", "t")])
        L.append(self.path, [e("A1", "aborted", "t", reason="host crash")])
        self.assertEqual(L.verify(self.path), [])

    def test_unknown_state_rejected(self):
        with self.assertRaises(SystemExit):
            L.append(self.path, [e("A1", "done", "t")])


if __name__ == "__main__":
    unittest.main(verbosity=2)
