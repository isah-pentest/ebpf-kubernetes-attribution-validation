"""Unit tests for ground-truth building (no cluster needed). Run: python3 -I tests/test_truth.py"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "controller"))
import attrib_run as R  # noqa: E402

IDS = {"T-a": {"namespace": "attrib", "pod_name": "target", "pod_uid": "u1", "container_id": "containerd://a", "container_name": "a"}}
PLAN = {"events": [{"seq": 1, "nonce": "a" * 32, "location": "T-a", "event_type": "api_exec", "oracle": True},
                   {"seq": 2, "nonce": "b" * 32, "location": "T-a", "event_type": "in_pod_child", "oracle": False},
                   {"seq": 3, "nonce": "c" * 32, "location": "T-a", "event_type": "api_exec", "oracle": False}]}
WIT = {"T-a": '{"nonce": "%s", "location": "T-a", "pid_in_container": 17}\n'
              '{"nonce": "%s", "location": "T-a", "pid_in_container": 18}\n' % ("a" * 32, "b" * 32)}


def results(vantage):
    return {1: {"exit_code": 0, "oracle": {"found": True, "nspid": [149205, 4280, 17], "vantage_pid_ns": vantage}},
            2: {"exit_code": 0}, 3: {"exit_code": 0}}


class TruthTests(unittest.TestCase):
    def test_initial_namespace_makes_host_pid_checkable(self):
        t = R.build_truth(PLAN, results(R.INITIAL_PID_NS), WIT, IDS, IDS)
        self.assertEqual(t[0]["expected_pids"], {"process.pid": 149205, "process.pod.container.pid": 17})
        self.assertNotIn("process_pid_evaluable", t[0])

    def test_nested_vantage_marks_host_pid_not_evaluable(self):
        t = R.build_truth(PLAN, results("pid:[4026532223]"), WIT, IDS, IDS)
        self.assertEqual(t[0]["expected_pids"], {"process.pod.container.pid": 17})
        self.assertFalse(t[0]["process_pid_evaluable"])

    def test_verification_and_identity_change(self):
        ids_after = {"T-a": dict(IDS["T-a"], pod_uid="u2")}
        t = R.build_truth(PLAN, results(R.INITIAL_PID_NS), WIT, IDS, ids_after)
        self.assertTrue(t[1]["verified"])
        self.assertFalse(t[2]["verified"])
        self.assertEqual(t[2]["unverified_reason"], "witness_lines=0")
        self.assertFalse(t[0]["identity_unchanged"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
