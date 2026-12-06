"""Tests for the frozen confirmatory analysis. Run: python3 -I tests/test_analysis.py"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "analysis"))
import confirmatory_analysis as A  # noqa: E402


def events_for(F_by_unit, exp="E1", n=240):
    """F_by_unit: {(unit, code): number of non-C events of n}; non-C are L."""
    ev = []
    for (u, c), bad in F_by_unit.items():
        for i in range(n):
            ev.append({"experiment": exp, "unit": u, "code": c, "run": "S1" if i < n // 2 else "S2",
                       "kind": "scored", "seq": i, "location": "T-a", "event_type": "api_exec", "oracle": False,
                       "class": "L" if i < bad else "C", "class_with_late": "C", "flags": [],
                       "parent_present": True, "hold_s": 0.0, "controller_records": 1})
    return ev


class AnalysisTests(unittest.TestCase):
    def test_sign_flip_exact(self):
        t, p = A.sign_flip([0.01] * 6)
        self.assertAlmostEqual(t, 0.01)
        self.assertAlmostEqual(p, 2 / 64)                    # minimum p 0.031
        self.assertEqual(A.sign_flip([0.0] * 6)[1], 1.0)     # all zero -> p = 1
        self.assertAlmostEqual(A.sign_flip([1, 1, 1, 1, 1, -1])[1], 14 / 64)  # |sum| >= 4: 7 vectors each side

    def test_interpretation(self):
        self.assertEqual(A.interpret(0.03, 0.01, 0.05, False), "differs")
        self.assertEqual(A.interpret(0.5, -0.01, 0.015, False), "practically negligible under these conditions")
        self.assertEqual(A.interpret(0.5, -0.03, 0.01, False), "inconclusive")
        self.assertTrue(A.interpret(0.5, -0.01, 0.01, True).startswith("inconclusive"))

    def test_primary_detects_consistent_difference(self):
        data = {}
        for u in range(1, 7):
            data[(f"R{u}", "A")] = 0
            data[(f"R{u}", "B")] = 24                         # 10 points lower F in every round
            data[(f"R{u}", "C")] = 0
        res = A.analyse(events_for(data), [])
        ab = next(r for r in res["primary"]["E1"] if r["contrast"] == "A-B")
        self.assertAlmostEqual(ab["estimate"], 0.10)
        self.assertAlmostEqual(ab["p"], 2 / 64)
        self.assertEqual(ab["wording"], "differs")
        ac = next(r for r in res["primary"]["E1"] if r["contrast"] == "A-C")
        self.assertEqual(ac["p"], 1.0)
        self.assertEqual(ac["wording"], "practically negligible under these conditions")
        self.assertEqual(res["m_events"], [])

    def test_m_event_listed_and_blocks_negligible(self):
        data = {(f"R{u}", c): 0 for u in range(1, 7) for c in "AB"}
        ev = events_for(data)
        ev[0]["class"] = "M"
        res = A.analyse(ev, [])
        self.assertEqual(len(res["m_events"]), 1)
        ab = res["primary"]["E1"][0]
        self.assertTrue(ab["wording"].startswith("inconclusive"))

    def test_late_records_sensitivity(self):
        data = {(f"R{u}", c): (12 if c == "B" else 0) for u in range(1, 7) for c in "AB"}
        res = A.analyse(events_for(data), [])
        s7 = res["sensitivity"]["S7_late_records_counted"]["E1"][0]
        self.assertAlmostEqual(s7["estimate"], 0.0)          # all L recovered as late -> no difference


class ExportTests(unittest.TestCase):
    def test_export_codes_arms_and_scores(self):
        import json, subprocess, tarfile, tempfile
        sys.path.insert(0, os.path.join(ROOT, "controller"))
        import make_schedule as M
        with tempfile.TemporaryDirectory() as d:
            sch, key, _ = M.write(55, os.path.join(d, "freeze"))
            plan = json.load(open(os.path.join(d, "freeze", "plans", "E1-R1-HV-S1.plan.json")))
            ident = {"namespace": "attrib", "pod_name": "target", "pod_uid": "u", "container_id": "containerd://" + "a" * 64, "container_name": "a"}
            truth = [{"nonce": e["nonce"], "location": e["location"], "event_type": e["event_type"], "seq": e["seq"],
                      "verified": True, "oracle_subset": e["oracle"], "identity": ident, "expected_pids": {}} for e in plan["events"]]
            pod = {"namespace": "attrib", "name": "target", "uid": "u", "container": {"id": "containerd://" + "a" * 64, "name": "a"}}
            export = [{"process_exec": {"process": {"binary": "/witness", "arguments": f"--nonce {t['nonce']}", "pod": pod},
                                        "parent": {}}, "time": "2027-01-01T00:00:00Z"} for t in truth[:-1]]
            src = os.path.join(d, "src"); os.makedirs(src)
            for n, rows in (("truth.jsonl", truth), ("export_window.jsonl", export)):
                with open(os.path.join(src, n), "w") as f:
                    f.write("".join(json.dumps(r) + "\n" for r in rows))
            json.dump(plan, open(os.path.join(src, "plan.json"), "w"))
            pkg = os.path.join(d, "E1-R1-HV-S1.package.tar")
            with tarfile.open(pkg, "w") as t:
                t.add(src, arcname=".")
            out = os.path.join(d, "ds")
            r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "analysis", "export_dataset.py"),
                                "--schedule", os.path.join(d, "freeze", "schedule.json"),
                                "--key", os.path.join(d, "freeze", "label_key.json"), "--out", out, pkg],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            evs = [json.loads(l) for l in open(os.path.join(out, "events.jsonl"))]
            self.assertEqual(len(evs), 120)
            self.assertEqual({e["code"] for e in evs}, {key["arms"]["HV"]})
            self.assertEqual(sum(e["class"] == "L" for e in evs), 1)
            text = open(os.path.join(out, "events.jsonl")).read() + open(os.path.join(out, "runs.jsonl")).read()
            for name in ("HV", "WSL", "NAT", "frx", "SHAM", "PID1"):
                self.assertNotIn(f'"{name}', text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
