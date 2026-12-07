#!/usr/bin/env python3
"""Check any scorer implementation against the 26 conformance vectors.

Usage: python3 -I check_conformance.py --scorer <attrib_scorer.py> --contract <contract.json>

Runs the scorer's command-line interface on truth.jsonl, records.jsonl and late.jsonl in this
directory and compares per-event class, flags, matched location, controller and lifecycle
record counts, and PID checks with expected.json. Exit status 0 means every case matched.
The vectors use the Tetragon 1.8.0 contract (v1.0); an implementation for another sensor needs
its own vectors in the same file formats. Standard library only.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scorer", required=True)
    ap.add_argument("--contract", required=True)
    a = ap.parse_args()
    with open(os.path.join(HERE, "expected.json"), encoding="utf-8") as f:
        exp = json.load(f)
    with tempfile.TemporaryDirectory() as d:
        ev, sm = os.path.join(d, "events.jsonl"), os.path.join(d, "summary.json")
        subprocess.run([sys.executable, "-I", a.scorer, "--contract", a.contract,
                        "--truth", os.path.join(HERE, "truth.jsonl"),
                        "--records", os.path.join(HERE, "records.jsonl"),
                        "--late", os.path.join(HERE, "late.jsonl"),
                        "--out-events", ev, "--out-summary", sm],
                       check=True, capture_output=True)
        events = [json.loads(l) for l in open(ev, encoding="utf-8") if l.strip()]
        summary = json.load(open(sm, encoding="utf-8"))
    bad = []
    if len(events) != len(exp["cases"]):
        bad.append(("event count", len(events), len(exp["cases"])))
    for e in events:
        x = exp["cases"][e["nonce"]]
        if e["class"] != x["class"]:
            bad.append((e["nonce"], "class", e["class"], x["class"]))
        if sorted(e["flags"]) != sorted(x["flags"]):
            bad.append((e["nonce"], "flags", e["flags"], x["flags"]))
        if x["match"] is not None:
            got = [r.get("matches_location") for r in e.get("records", []) if r["class"] == "M"]
            if x["match"] not in got:
                bad.append((e["nonce"], "match", got, x["match"]))
        if e["controller_records"] != x["controller_records"]:
            bad.append((e["nonce"], "controller_records", e["controller_records"], x["controller_records"]))
        if e["lifecycle_records"] != x["lifecycle_records"]:
            bad.append((e["nonce"], "lifecycle_records", e["lifecycle_records"], x["lifecycle_records"]))
        if e["nonce"] in exp["pid_check"] and e.get("pid_check") != exp["pid_check"][e["nonce"]]:
            bad.append((e["nonce"], "pid_check", e.get("pid_check"), exp["pid_check"][e["nonce"]]))
    got_counts = {k: v for k, v in summary["counts"].items() if v}
    if got_counts != exp["counts"]:
        bad.append(("counts", got_counts, exp["counts"]))
    if bad:
        print("FAIL:", len(bad), "mismatches")
        for b in bad:
            print("  ", b)
        return 1
    print("PASS: all", len(events), "conformance cases matched")
    return 0


if __name__ == "__main__":
    sys.exit(main())
