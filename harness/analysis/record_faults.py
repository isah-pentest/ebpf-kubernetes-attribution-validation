#!/usr/bin/env python3
"""Record-level fault injection for the self-test (manual v2.3, Sections 8.7 and 9; Q9, E3).
Runs centrally with NumPy, on recorded telemetry; never in an arm.

  record_faults.py simulate --packages P1.tar P2.tar ... --fault loss|swap --q 0.01 --k 120
                            --draws 1000 --seed S [--out results.json]
  record_faults.py exact    --packages ... --fault loss|swap --q 0.05 --seed S

The pool is every verified event classified C in the given packages (with its witness
records). `simulate` draws K events without replacement per draw, injects the fault into
each drawn event independently with probability q, classifies with the frozen scorer and
applies the self-test verdict rule; the FAIL share is compared with 1 - (1 - q)^K.
`exact` injects the fault into exactly round(q * pool) events of the whole pool and checks
that the scorer reports exactly that many non-C events of the expected class (Q9: injected
proportions exact).

  loss: the event's witness records are removed (expected class L)
  swap: the identity of the event's witness records is replaced by that of another
        location of the same run (expected class M)
"""
import argparse
import copy
import json
import math
import os
import sys
import tarfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scorer"))
sys.path.insert(0, os.path.join(ROOT, "controller"))
import attrib_scorer as S  # noqa: E402
import attrib_selftest as T  # noqa: E402

CONTRACT = json.load(open(os.path.join(ROOT, "contract", "field_contract.v1.0.json")))
KEY = CONTRACT["contracted_record_key"]


def set_path(obj, dotted, value):
    parts = dotted.split(".")
    for p in parts[:-1]:
        obj = obj.setdefault(p, {})
    obj[parts[-1]] = value


def load_pool(paths):
    """List of (truth_entry, witness_records, identities_by_location) for C events."""
    pool = []
    for p in sorted(paths):
        with tarfile.open(p) as t:
            g = lambda n: t.extractfile(n).read().decode()
            truth = [json.loads(l) for l in g("./truth.jsonl").splitlines()]
            export = [json.loads(l) for l in g("./export_window.jsonl").splitlines() if l.strip()]
        events = S.Scorer(CONTRACT).score(truth, export, [])
        ids = {x["location"]: x["identity"] for x in truth}
        by_nonce = {}
        for r in export:
            b = r.get(KEY)
            if not b or S.get_path(b, CONTRACT["binary_field"]) != CONTRACT["witness_binary"]:
                continue
            for x in truth:
                if x["nonce"] in (S.get_path(b, CONTRACT["nonce_field"]) or ""):
                    by_nonce.setdefault(x["nonce"], []).append(r)
        for x, e in zip(truth, events):
            if e["class"] == "C":
                pool.append((x, by_nonce.get(x["nonce"], []), ids))
    return pool


def inject(item, fault, rng):
    truth, recs, ids = item
    if fault == "loss":
        return []
    others = sorted(l for l in ids if l != truth["location"])
    tgt = ids[others[int(rng.integers(len(others)))]]
    out = []
    for r in recs:
        r = copy.deepcopy(r)
        for k, path in CONTRACT["identity_fields"].items():
            set_path(r[KEY], path, tgt[k])
        out.append(r)
    return out


def classify(items, faulted, fault, rng):
    truth, export = [], []
    for i, it in enumerate(items):
        truth.append(it[0])
        export += inject(it, fault, rng) if i in faulted else it[1]
    events = S.Scorer(CONTRACT).score(truth, export, [])
    return events, export


def clopper_pearson(x, n, a=0.05):
    def cdf(k, p):
        return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))
    def solve(f):
        lo, hi = 0.0, 1.0
        for _ in range(60):
            mid = (lo + hi) / 2
            if f(mid):
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2
    lower = 0.0 if x == 0 else solve(lambda p: 1 - cdf(x - 1, p) < a / 2)
    upper = 1.0 if x == n else solve(lambda p: cdf(x, p) > a / 2)
    return lower, upper


def simulate(pool, fault, q, k, draws, seed):
    rng = np.random.default_rng(np.random.SeedSequence([seed, int(q * 1e6), k, 0 if fault == "loss" else 1]))
    fails = injected_draws = 0
    for _ in range(draws):
        idx = rng.choice(len(pool), size=k, replace=False)
        items = [pool[i] for i in idx]
        faulted = {i for i in range(k) if rng.random() < q}
        injected_draws += bool(faulted)
        events, export = classify(items, faulted, fault, rng)
        verdict, _ = T.decide(events, k, True, True, export, CONTRACT)
        fails += verdict == "FAIL"
    lo, hi = clopper_pearson(fails, draws)
    return {"fault": fault, "q": q, "k": k, "draws": draws, "seed": seed, "pool": len(pool),
            "fail": fails, "detection_rate": fails / draws, "ci95": [lo, hi],
            "draws_with_injection": injected_draws, "analytic": 1 - (1 - q) ** k,
            "generator": f"numpy {np.__version__} default_rng(PCG64)"}


def exact(pool, fault, q, seed):
    rng = np.random.default_rng(np.random.SeedSequence([seed, int(q * 1e6), 99]))
    n = len(pool)
    m = int(round(q * n))
    faulted = set(int(i) for i in rng.choice(n, size=m, replace=False))
    events, _ = classify(pool, faulted, fault, rng)
    want = "L" if fault == "loss" else "M"
    got = sum(1 for i, e in enumerate(events) if i in faulted and e["class"] == want)
    other = sum(1 for i, e in enumerate(events) if i not in faulted and e["class"] != "C")
    return {"fault": fault, "q": q, "pool": n, "injected": m, "detected_as_" + want: got,
            "non_injected_not_C": other, "exact": got == m and other == 0}


def main():
    ap = argparse.ArgumentParser(description="record-level fault injection")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("simulate", "exact"):
        s = sub.add_parser(name)
        s.add_argument("--packages", nargs="+", required=True)
        s.add_argument("--fault", choices=("loss", "swap"), required=True)
        s.add_argument("--q", type=float, required=True)
        s.add_argument("--seed", type=int, required=True)
        if name == "simulate":
            s.add_argument("--k", type=int, required=True)
            s.add_argument("--draws", type=int, default=1000)
        s.add_argument("--out")
    a = ap.parse_args()
    pool = load_pool(a.packages)
    res = simulate(pool, a.fault, a.q, a.k, a.draws, a.seed) if a.cmd == "simulate" else exact(pool, a.fault, a.q, a.seed)
    txt = json.dumps(res, indent=1, sort_keys=True)
    if a.out:
        with open(a.out, "w") as f:
            f.write(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
