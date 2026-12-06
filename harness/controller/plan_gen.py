#!/usr/bin/env python3
"""Run-plan generator (manual v2.2, Sections 3 and 5). Runs once, centrally, with NumPy.

Writes one JSON plan per run. A plan fixes, before execution: the nonces, the event order,
the balance of locations x event types, and the PID-oracle subset. The controller in each
arm only executes plans; it never draws random numbers.

  plan_gen.py --seed S --attempt-prefix ID --kind scored --events 120 --oracle 10 --out DIR
  kinds: warmup (20 events, no oracle), scored (120 events, 10 oracle), selftest (K events, no oracle)
"""
import argparse
import hashlib
import json
import os

import numpy as np

LOCATIONS = ("T-a", "T-b", "D")
TYPES = ("api_exec", "in_pod_child")
STRATA = [(l, t) for l in LOCATIONS for t in TYPES]


def make_plan(seed, attempt_id, kind, n_events, n_oracle):
    rng = np.random.default_rng(np.random.SeedSequence([seed, int.from_bytes(
        hashlib.sha256(attempt_id.encode()).digest()[:8], "big")]))
    base, extra = divmod(n_events, len(STRATA))
    counts = [base] * len(STRATA)
    for i in rng.choice(len(STRATA), size=extra, replace=False):
        counts[i] += 1
    events = []
    for (loc, typ), c in zip(STRATA, counts):
        events += [{"location": loc, "event_type": typ} for _ in range(c)]
    order = rng.permutation(len(events))
    events = [events[i] for i in order]
    oracle_idx = set()
    if n_oracle:
        by_stratum = {s: [i for i, e in enumerate(events) if (e["location"], e["event_type"]) == s]
                      for s in STRATA}
        k_base, k_extra = divmod(n_oracle, len(STRATA))
        k = {s: k_base for s in STRATA}
        for i in rng.choice(len(STRATA), size=k_extra, replace=False):
            k[STRATA[i]] += 1
        for s in STRATA:
            pool = by_stratum[s]
            take = min(k[s], len(pool))
            oracle_idx.update(int(x) for x in rng.choice(pool, size=take, replace=False))
    nonces = set()
    for i, e in enumerate(events):
        while True:
            n = rng.bytes(16).hex()
            if n not in nonces:
                nonces.add(n)
                break
        e.update({"seq": i + 1, "nonce": n, "oracle": i in oracle_idx})
    return {"attempt_id": attempt_id, "kind": kind, "seed": seed,
            "generator": f"numpy {np.__version__} default_rng(PCG64) SeedSequence([seed, sha256(attempt_id)[:8]])",
            "n_events": len(events), "n_oracle": len(oracle_idx), "events": events}


def main():
    ap = argparse.ArgumentParser(description="write one run plan")
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--attempt-id", required=True)
    ap.add_argument("--kind", choices=("warmup", "scored", "selftest"), required=True)
    ap.add_argument("--events", type=int, required=True)
    ap.add_argument("--oracle", type=int, default=0)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    plan = make_plan(a.seed, a.attempt_id, a.kind, a.events, a.oracle)
    os.makedirs(a.out, exist_ok=True)
    path = os.path.join(a.out, f"{a.attempt_id}.plan.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=1, sort_keys=True)
    print(hashlib.sha256(open(path, "rb").read()).hexdigest(), path)


if __name__ == "__main__":
    main()
