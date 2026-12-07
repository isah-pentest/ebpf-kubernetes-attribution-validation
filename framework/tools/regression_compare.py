#!/usr/bin/env python3
"""Regression gate: the frozen scorer and a candidate scorer must produce identical output.

Usage:
  python3 -I regression_compare.py --old <frozen attrib_scorer.py> --new <candidate attrib_scorer.py> \
      --contract <contract.json> --truth <truth.jsonl> --records <records.jsonl> [--late <late.jsonl>]

Both scorers are run through their command-line interface on the same inputs. The per-event
file must be byte-identical. The summary must be identical after the single field that
identifies the scorer file itself (scorer_sha256) is removed; that field is required to differ
and is reported. Exit status 0 means identical. Standard library only.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile


def run(scorer, a, d, tag):
    ev, sm = os.path.join(d, tag + ".events.jsonl"), os.path.join(d, tag + ".summary.json")
    cmd = [sys.executable, "-I", scorer, "--contract", a.contract, "--truth", a.truth,
           "--records", a.records, "--out-events", ev, "--out-summary", sm]
    if a.late:
        cmd += ["--late", a.late]
    subprocess.run(cmd, check=True, capture_output=True)
    return ev, sm


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--old", required=True)
    ap.add_argument("--new", required=True)
    ap.add_argument("--contract", required=True)
    ap.add_argument("--truth", required=True)
    ap.add_argument("--records", required=True)
    ap.add_argument("--late")
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as d:
        e_old, s_old = run(a.old, a, d, "old")
        e_new, s_new = run(a.new, a, d, "new")
        events_same = open(e_old, "rb").read() == open(e_new, "rb").read()
        so, sn = json.load(open(s_old)), json.load(open(s_new))
        scorer_hash_differs = so.pop("scorer_sha256") != sn.pop("scorer_sha256")
        summary_same = so == sn
        print("events.jsonl identical:", events_same, sha(e_old)[:16])
        print("summary identical apart from scorer_sha256:", summary_same)
        print("scorer_sha256 differs (expected):", scorer_hash_differs)
    ok = events_same and summary_same
    print("REGRESSION GATE:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
