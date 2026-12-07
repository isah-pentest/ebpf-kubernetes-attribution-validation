#!/usr/bin/env python3
"""Run the unchanged v1.0.0 scorer test file against the refactored scorer.

Usage: python3 -I test_frozen_on_candidate.py <repository root>

Builds a temporary harness tree from the repository's own frozen files (contract, test file,
smoke records) and the candidate scorer in framework/scorer, then runs the test file. The
repository is only read. Exit status 0 means every test passed. Standard library only.
"""
import os
import shutil
import subprocess
import sys
import tempfile


def main():
    repo = os.path.abspath(sys.argv[1])
    cand = os.path.join(repo, "framework", "scorer", "attrib_scorer.py")
    with tempfile.TemporaryDirectory() as d:
        for sub in ("scorer", "contract", "tests/data"):
            os.makedirs(os.path.join(d, sub))
        shutil.copy(cand, os.path.join(d, "scorer", "attrib_scorer.py"))
        shutil.copy(os.path.join(repo, "harness", "contract", "field_contract.v1.0.json"),
                    os.path.join(d, "contract"))
        shutil.copy(os.path.join(repo, "harness", "tests", "test_scorer_corpus.py"),
                    os.path.join(d, "tests"))
        shutil.copy(os.path.join(repo, "harness", "tests", "data", "smoke_laptop_records.jsonl"),
                    os.path.join(d, "tests", "data"))
        r = subprocess.run([sys.executable, "-I", os.path.join(d, "tests", "test_scorer_corpus.py")],
                           capture_output=True, text=True)
        print(r.stderr.strip().splitlines()[-1] if r.stderr.strip() else r.stdout.strip())
        return r.returncode


if __name__ == "__main__":
    sys.exit(main())
