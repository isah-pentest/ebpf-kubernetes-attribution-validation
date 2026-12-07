#!/usr/bin/env python3
"""Write the 26 scorer test cases of the v1.0.0 test file as stand-alone conformance vectors.

Usage: python3 -I make_vectors.py <path to test_scorer_corpus.py> <output dir>

The cases are not rewritten here: they are produced by importing build_corpus() from the
frozen v1.0.0 test file, so the vectors cannot drift from the cases that validated the scorer.
Standard library only.
"""
import importlib.util
import json
import os
import sys


def main():
    src, out = sys.argv[1], sys.argv[2]
    root = os.path.dirname(os.path.dirname(os.path.abspath(src)))
    sys.path.insert(0, os.path.join(root, "scorer"))
    spec = importlib.util.spec_from_file_location("frozen_corpus", src)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    truth, records, late, expected, pid_expect = mod.build_corpus()
    os.makedirs(out, exist_ok=True)
    for name, rows in (("truth", truth), ("records", records), ("late", late)):
        with open(os.path.join(out, name + ".jsonl"), "w", encoding="utf-8", newline="\n") as f:
            for r in rows:
                f.write(json.dumps(r, sort_keys=True) + "\n")
    cases = {n: {"class": e["class"], "flags": e["flags"], "match": e["match"],
                 "controller_records": e["controller"], "lifecycle_records": e["lifecycle"]}
             for n, e in expected.items()}
    counts = {}
    for e in expected.values():
        counts[e["class"]] = counts.get(e["class"], 0) + 1
    doc = {"description": "Expected scorer results for the 26 conformance cases (contract v1.0, Tetragon 1.8.0 record shape).",
           "cases": cases, "pid_check": pid_expect, "counts": counts}
    with open(os.path.join(out, "expected.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, indent=2, sort_keys=True)
        f.write("\n")
    print(len(truth), "truth lines,", len(records), "records,", len(late), "late records;", counts)


if __name__ == "__main__":
    main()
