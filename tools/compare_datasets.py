#!/usr/bin/env python3
"""Compare a coded dataset re-exported from the public release copies with the published one.

  compare_datasets.py PUBLISHED_DIR REEXPORTED_DIR

Events are matched by (experiment, unit, code, run, seq) and runs by (experiment, unit, code, run).
Two differences are expected and reported, not counted as failures:
  controller_records  the release filter removes the controller's own nonce-carrying commands
                      (kubectl, curl); this diagnostic count is therefore 0 in the release copies;
  E3 STM selftest_verdict
                      with Kubernetes metadata enrichment switched off (fault F-meta) the verdict
                      rule finds no identity field in the filtered export and returns UNSUPPORTED;
                      the sealed package (all records) gives FAIL. Both satisfy "never PASS".
Every other field must be identical. Exit status 0 if so.
"""
import collections
import json
import sys


def load(path, key):
    return {tuple(x[k] for k in key): x for x in map(json.loads, open(path))}


def main(a, b):
    bad = 0
    for f, key in (("events.jsonl", ("experiment", "unit", "code", "run", "seq")),
                   ("runs.jsonl", ("experiment", "unit", "code", "run"))):
        x, y = load(f"{a}/{f}", key), load(f"{b}/{f}", key)
        if x.keys() != y.keys():
            print(f"{f}: different records ({len(x)} vs {len(y)})")
            bad += 1
            continue
        expected, other = collections.Counter(), collections.Counter()
        for k in x:
            for fld in sorted(set(x[k]) | set(y[k])):
                if x[k].get(fld) == y[k].get(fld):
                    continue
                if fld == "controller_records" or (fld == "selftest_verdict" and k[0] == "E3" and k[3] == "STM"):
                    expected[fld] += 1
                else:
                    other[fld] += 1
        print(f"{f}: {len(x)} records; expected differences {dict(expected)}; other differences {dict(other) or 'none'}")
        bad += sum(other.values())
    print("REPRODUCED" if bad == 0 else "NOT REPRODUCED")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
