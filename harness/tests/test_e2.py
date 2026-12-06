"""Tests for the E2 namespace-chain checks (Q7). Run: python3 -I tests/test_e2.py"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "controller"))
import ns_chain as N  # noqa: E402

HOST = "mnt:[4026531841]"


def found(c_depth, c_mnt, node=None, tet=None, trig=None, n_trig=3):
    node = c_depth + 1 if node is None else node
    tet = node + 1 if tet is None else tet
    trig = node + 1 if trig is None else trig
    return {"containerd": [{"depth": c_depth, "mnt_ns": c_mnt, "pid_ns": "pid:[host]"},
                           {"depth": node, "mnt_ns": "mnt:[node]", "pid_ns": "pid:[node]"}],   # node's own containerd
            "dockerd": [{"depth": c_depth, "mnt_ns": c_mnt, "pid_ns": "pid:[host]"}],
            "node_init": [{"depth": node, "pid_ns": "pid:[node]"}],
            "tetragon": [{"depth": tet}], "trigger": [{"depth": trig}] * n_trig}


def ok(f, expect):
    return all(v for _, v in N.check(f, expect, HOST))


class ChainTests(unittest.TestCase):
    def test_expected_layouts_pass(self):
        self.assertTrue(ok(found(0, HOST), "unwrapped"))
        self.assertTrue(ok(found(0, "mnt:[1]"), "sham"))
        self.assertTrue(ok(found(1, "mnt:[1]"), "pid1"))

    def test_wrong_layouts_fail(self):
        self.assertFalse(ok(found(0, HOST), "sham"))            # mount namespace not changed
        self.assertFalse(ok(found(0, "mnt:[1]"), "pid1"))       # no added PID level
        self.assertFalse(ok(found(1, "mnt:[1]"), "sham"))       # sham must not add a level
        self.assertFalse(ok(found(1, "mnt:[1]", node=2, tet=2), "pid1"))   # sensor not one level below the node
        self.assertFalse(ok(found(1, "mnt:[1]", trig=4), "pid1"))          # extra level for the workload
        self.assertFalse(ok(found(0, HOST, n_trig=2), "unwrapped"))        # triggers missing

    def test_dockerd_outside_runtime_namespaces_fails(self):
        f = found(1, "mnt:[1]"); f["dockerd"] = [{"depth": 0, "mnt_ns": HOST, "pid_ns": "pid:[other]"}]
        self.assertFalse(ok(f, "pid1"))
        f = found(0, "mnt:[1]"); f["dockerd"] = [{"depth": 0, "mnt_ns": HOST, "pid_ns": "pid:[host]"}]
        self.assertFalse(ok(f, "sham"))

    def test_two_containerd_processes_fail(self):
        f = found(0, HOST); f["containerd"].append({"depth": 0, "mnt_ns": HOST, "pid_ns": "pid:[host]"})
        self.assertFalse(ok(f, "unwrapped"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
