"""Q5 scorer test corpus and mutation check (manual v2.0, Section 10, Q5).

Run:  python3 -I tests/test_scorer_corpus.py   (from the harness root)
Every case has a known expected class and flags. The frozen scorer must pass all
cases; each deliberately broken variant must fail at least one case.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scorer"))
import attrib_scorer as S  # noqa: E402

CONTRACT_PATH = os.path.join(ROOT, "contract", "field_contract.v1.0.json")
with open(CONTRACT_PATH, encoding="utf-8") as _f:
    CONTRACT = json.load(_f)

CID = {
    "T-a": "a" * 64,
    "T-b": "b" * 64,
    "D": "d" * 64,
}
IDS = {
    "T-a": {"namespace": "attrib", "pod_name": "target", "pod_uid": "uid-target",
            "container_id": "containerd://" + CID["T-a"], "container_name": "a"},
    "T-b": {"namespace": "attrib", "pod_name": "target", "pod_uid": "uid-target",
            "container_id": "containerd://" + CID["T-b"], "container_name": "b"},
    "D": {"namespace": "attrib", "pod_name": "decoy", "pod_uid": "uid-decoy",
          "container_id": "containerd://" + CID["D"], "container_name": "a"},
}


def nonce(i):
    return f"{i:032x}"


def pod(ident, **override):
    p = {"namespace": ident["namespace"], "name": ident["pod_name"], "uid": ident["pod_uid"],
         "container": {"id": ident["container_id"], "name": ident["container_name"], "pid": 7}}
    for k, v in override.items():
        if k in ("id", "name_c", "pid"):
            p["container"][{"name_c": "name"}.get(k, k)] = v
        else:
            p[k] = v
    return p


def exec_rec(n, pod_obj, pid=1234, args=None, binary="/witness"):
    proc = {"binary": binary, "arguments": args if args is not None else f"--nonce {n}",
            "pid": pid}
    if pod_obj is not None:
        proc["pod"] = pod_obj
    return {"process_exec": {"process": proc}}


def exit_rec(n):
    return {"process_exit": {"process": {"binary": "/witness", "arguments": f"--nonce {n}"}}}


def build_corpus():
    truth, records, late, expected = [], [], [], {}

    def add(i, loc="T-a", verified=True, oracle=False, pids=None, cls=None, flags=(),
            match=None, lifecycle=0, controller=0):
        n = nonce(i)
        truth.append({"nonce": n, "location": loc, "event_type": "api_exec",
                      "verified": verified, "oracle_subset": oracle,
                      "identity": IDS[loc], "expected_pids": pids or {}})
        expected[n] = {"class": cls, "flags": sorted(flags), "match": match,
                       "lifecycle": lifecycle, "controller": controller}
        return n

    # locations must be present for misattribution matching
    n = add(1, "T-a", cls="C"); records.append(exec_rec(n, pod(IDS["T-a"])))
    n = add(2, "T-b", cls="C"); records.append(exec_rec(n, pod(IDS["T-b"])))
    n = add(3, "D", cls="C"); records.append(exec_rec(n, pod(IDS["D"])))
    # misattribution: other container in the same pod
    n = add(4, "T-a", cls="M", match="T-b"); records.append(exec_rec(n, pod(IDS["T-b"])))
    # misattribution: decoy pod
    n = add(5, "T-a", cls="M", match="D"); records.append(exec_rec(n, pod(IDS["D"])))
    # misattribution: same pod name, different UID
    n = add(6, "T-a", cls="M", match="unknown")
    records.append(exec_rec(n, pod(IDS["T-a"], uid="uid-old-target")))
    # misattribution: same container name, different container ID
    n = add(7, "T-a", cls="M", match="unknown")
    records.append(exec_rec(n, pod(IDS["T-a"], id="containerd://" + "e" * 64)))
    # unattributed: empty pod UID
    n = add(8, "T-a", cls="U"); records.append(exec_rec(n, pod(IDS["T-a"], uid="")))
    # unattributed: host level (no pod object)
    n = add(9, "T-a", cls="U"); records.append(exec_rec(n, None))
    # lost: no record
    add(10, "T-a", cls="L")
    # lost: record only after the window
    n = add(11, "T-a", cls="L", flags=["late_only"]); late.append(exec_rec(n, pod(IDS["T-a"])))
    # unverified: excluded even though a correct record exists
    n = add(12, "T-a", verified=False, cls="X"); records.append(exec_rec(n, pod(IDS["T-a"])))
    # contradiction: one correct and one wrong record
    n = add(13, "T-a", cls="M", flags=["contradiction", "duplicate"], match="T-b")
    records.append(exec_rec(n, pod(IDS["T-a"]))); records.append(exec_rec(n, pod(IDS["T-b"])))
    # duplicate correct records
    n = add(14, "T-a", cls="C", flags=["duplicate"])
    records.append(exec_rec(n, pod(IDS["T-a"]))); records.append(exec_rec(n, pod(IDS["T-a"])))
    # incomplete duplicate: correct + unattributed
    n = add(15, "T-a", cls="C", flags=["duplicate", "incomplete_duplicate"])
    records.append(exec_rec(n, pod(IDS["T-a"]))); records.append(exec_rec(n, None))
    # lifecycle record only (process exit): not an observation
    n = add(16, "T-a", cls="L", lifecycle=1); records.append(exit_rec(n))
    # lifecycle record plus correct exec
    n = add(17, "T-a", cls="C", lifecycle=1)
    records.append(exec_rec(n, pod(IDS["T-a"]))); records.append(exit_rec(n))
    # truncated arguments without the nonce
    n = add(18, "T-a", cls="L"); records.append(exec_rec(n, pod(IDS["T-a"]), args="--nonce 0000"))
    # container-ID normalisation: no prefix and upper case
    n = add(19, "T-a", cls="C")
    records.append(exec_rec(n, pod(IDS["T-a"], id=CID["T-a"].upper())))
    # one record carrying two nonces (identity of T-a): T-a event C, T-b event M
    n1 = add(20, "T-a", cls="C", flags=["multi_nonce_record"])
    n2 = add(21, "T-b", cls="M", flags=["multi_nonce_record"], match="T-a")
    records.append(exec_rec(n1, pod(IDS["T-a"]), args=f"--nonce {n1} --x {n2}"))
    # PID check (oracle subset): correct and incorrect process PID
    n = add(22, "T-a", oracle=True, pids={"process.pid": 1234, "process.pod.container.pid": 7},
            cls="C"); records.append(exec_rec(n, pod(IDS["T-a"]), pid=1234))
    n = add(23, "T-a", oracle=True, pids={"process.pid": 1234, "process.pod.container.pid": 7},
            cls="C"); records.append(exec_rec(n, pod(IDS["T-a"]), pid=27))
    # controller commands carrying the nonce (kubectl exec, curl): never observations
    n = add(24, "T-a", cls="L", controller=1)
    records.append(exec_rec(n, None, args=f"exec target -c a -- /witness --nonce {n}", binary="/usr/local/bin/kubectl"))
    n = add(25, "T-a", cls="C", controller=1)
    records.append(exec_rec(n, None, args=f"exec target -c a -- /witness --nonce {n}", binary="/usr/local/bin/kubectl"))
    records.append(exec_rec(n, pod(IDS["T-a"])))
    n = add(26, "T-a", cls="U", controller=1)
    records.append(exec_rec(n, None, args=f"-s -X POST http://127.0.0.1:18080/fire?nonce={n}", binary="/usr/bin/curl"))
    records.append(exec_rec(n, None))
    # a controller grep carrying two nonces must not raise multi_nonce_record
    n1, n2 = nonce(24), nonce(25)
    records.append(exec_rec(n1, None, args=f"-E {n1}|{n2}", binary="/usr/bin/grep"))
    expected[n1]["controller"] += 1; expected[n2]["controller"] += 1
    pid_expect = {nonce(22): {"process.pid": True, "process.pod.container.pid": True},
                  nonce(23): {"process.pid": False, "process.pod.container.pid": True}}
    return truth, records, late, expected, pid_expect


class IgnoreUID(S.Scorer):
    def compared_keys(self):
        return tuple(k for k in S.IDENTITY_KEYS if k != "pod_uid")


class IgnoreContainerID(S.Scorer):
    def compared_keys(self):
        return tuple(k for k in S.IDENTITY_KEYS if k != "container_id")


class BestClassWins(S.Scorer):
    def combine(self, classes):
        for c in ("C", "U", "M"):
            if c in classes:
                return c
        return "L"


class CountsControllerRecords(S.Scorer):
    """Mutant: treats every record carrying a nonce as an observation (the pre-fix behaviour)."""
    def __init__(self, contract):
        super().__init__(contract)
        self.binary_field = "__absent__"
        self.witness_binary = None


def failures(scorer_cls):
    truth, records, late, expected, pid_expect = build_corpus()
    events = scorer_cls(CONTRACT).score(truth, records, late)
    bad = []
    for e in events:
        exp = expected[e["nonce"]]
        if e["class"] != exp["class"]:
            bad.append((e["nonce"], "class", e["class"], exp["class"]))
        if sorted(e["flags"]) != exp["flags"]:
            bad.append((e["nonce"], "flags", sorted(e["flags"]), exp["flags"]))
        if exp["match"] is not None:
            got = [r.get("matches_location") for r in e.get("records", []) if r["class"] == "M"]
            if exp["match"] not in got:
                bad.append((e["nonce"], "match", got, exp["match"]))
        if e["controller_records"] != exp["controller"]:
            bad.append((e["nonce"], "controller", e["controller_records"], exp["controller"]))
        if e["lifecycle_records"] != exp["lifecycle"]:
            bad.append((e["nonce"], "lifecycle", e["lifecycle_records"], exp["lifecycle"]))
        if e["nonce"] in pid_expect and e.get("pid_check") != pid_expect[e["nonce"]]:
            bad.append((e["nonce"], "pid", e.get("pid_check"), pid_expect[e["nonce"]]))
    return bad, events


class CorpusTests(unittest.TestCase):
    def test_frozen_scorer_passes_every_case(self):
        bad, events = failures(S.Scorer)
        self.assertEqual(bad, [], f"scorer failed corpus cases: {bad}")
        self.assertEqual(len(events), 26)

    def test_mutant_ignoring_uid_is_caught(self):
        self.assertTrue(failures(IgnoreUID)[0])

    def test_mutant_ignoring_container_id_is_caught(self):
        self.assertTrue(failures(IgnoreContainerID)[0])

    def test_mutant_best_class_wins_is_caught(self):
        self.assertTrue(failures(BestClassWins)[0])

    def test_mutant_counting_controller_records_is_caught(self):
        self.assertTrue(failures(CountsControllerRecords)[0])

    def test_nonce_collision_in_truth_is_rejected(self):
        truth, records, late, _, _ = build_corpus()
        truth.append(dict(truth[0]))
        with self.assertRaises(SystemExit):
            S.Scorer(CONTRACT).score(truth, records, late)

    def test_cli_end_to_end_and_summary(self):
        truth, records, late, _, _ = build_corpus()
        with tempfile.TemporaryDirectory() as d:
            paths = {}
            for name, rows in (("truth", truth), ("records", records), ("late", late)):
                paths[name] = os.path.join(d, name + ".jsonl")
                with open(paths[name], "w", encoding="utf-8") as f:
                    for r in rows:
                        f.write(json.dumps(r) + "\n")
            out_e, out_s = os.path.join(d, "events.jsonl"), os.path.join(d, "summary.json")
            subprocess.run([sys.executable, "-I", os.path.join(ROOT, "scorer", "attrib_scorer.py"),
                            "--contract", CONTRACT_PATH, "--truth", paths["truth"],
                            "--records", paths["records"], "--late", paths["late"],
                            "--out-events", out_e, "--out-summary", out_s],
                           check=True, capture_output=True)
            with open(out_s, encoding="utf-8") as f:
                summ = json.load(f)
        self.assertEqual(summ["counts"], {"C": 11, "M": 6, "U": 3, "L": 5, "X": 1})
        self.assertEqual(summ["N_verified"], 25)
        self.assertAlmostEqual(summ["metrics"]["fidelity_F"], 11 / 25)
        self.assertAlmostEqual(summ["metrics"]["F_prime_S6"], 11 / 26)
        self.assertEqual(len(summ["scorer_sha256"]), 64)


class RealRecordTests(unittest.TestCase):
    """Records exported by Tetragon 1.8.0 in the laptop smoke test (3 Dec 2026)."""

    def test_smoke_records(self):
        path = os.path.join(ROOT, "tests", "data", "smoke_laptop_records.jsonl")
        with open(path, encoding="utf-8") as f:
            records = [json.loads(l) for l in f if l.strip()]
        ident = {"namespace": "attrib", "pod_name": "target",
                 "pod_uid": "cf6302f6-35c9-4be1-a36b-2016b959f202",
                 "container_id": "containerd://c859379cf81fa460781d0864bf0043798c66f50a2971888780ea38d41effd6fd",
                 "container_name": "a"}
        truth = [{"nonce": "3c5250240ae00adf734798c1f7160252", "location": "T-a", "event_type": "api_exec",
                  "verified": True, "oracle_subset": True, "identity": ident,
                  "expected_pids": {"process.pod.container.pid": 15}},
                 {"nonce": "545559e0349a1910d5af22e399677ca7", "location": "T-a", "event_type": "in_pod_child",
                  "verified": True, "oracle_subset": True, "identity": ident,
                  "expected_pids": {"process.pod.container.pid": 26}}]
        events = {e["nonce"]: e for e in S.Scorer(CONTRACT).score(truth, records, [])}
        for n in events:
            self.assertEqual(events[n]["class"], "C")
            self.assertEqual(events[n]["flags"], [])
            self.assertEqual(events[n]["controller_records"], 2)
            self.assertEqual(events[n]["pid_check"], {"process.pod.container.pid": True})


if __name__ == "__main__":
    unittest.main(verbosity=2)
