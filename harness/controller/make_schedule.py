#!/usr/bin/env python3
"""Confirmatory schedule, plans and coded labels (manual v2.4, Sections 3, 5 and 7; Stage D).
Runs once, centrally, with NumPy, at the freeze.

  make_schedule.py --master-seed N --out DIR      (N: the frozen master seed)
  make_schedule.py --draw-seed                     (prints a fresh 63-bit seed from the OS)

Writes to DIR:
  schedule.json      E1 rounds (the six arm orders, in a seeded order), E2 sessions (sham or
                     PID+1 first, each with probability 1/2), E3 live-fault builds (after the
                     E1 block of each arm in round 6); every block with its plan IDs in order
  plans/<id>.plan.json   one plan per run (plan_gen.make_plan with the master seed; the attempt
                     ID makes every plan distinct)
  plans.sha256       hash list of all plans
  label_key.json     coded labels for blinded analysis (arms -> A/B/C, E2 conditions -> X/Y);
                     kept sealed until the analysis is frozen; only its hash is published early
Everything is a deterministic function of the master seed.
"""
import argparse
import hashlib
import itertools
import json
import os
import secrets
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import plan_gen  # noqa: E402

ARMS = ("NAT", "HV", "WSL")          # frx-native, frx-hv, WSL2
E2_CONDS = ("SHAM", "PID1")
K = 120


def rng_for(master, tag):
    return np.random.default_rng(np.random.SeedSequence([master, int.from_bytes(
        hashlib.sha256(tag.encode()).digest()[:8], "big")]))


def e1_block(r, arm):
    p = f"E1-R{r}-{arm}"
    return {"block": p, "experiment": "E1", "round": r, "arm": arm,
            "runs": [(f"{p}-W", "warmup", 20, 0), (f"{p}-S1", "scored", 120, 10),
                     (f"{p}-S2", "scored", 120, 10), (f"{p}-ST", "selftest", K, 0)],
            "steps": ["run W", "run S1", "run S2", "selftest ST"]}


def e3_block(arm):
    p = f"E3-LF-{arm}"
    return {"block": p, "experiment": "E3", "round": 6, "arm": arm,
            "runs": [(f"{p}-W", "warmup", 20, 0), (f"{p}-ST0", "selftest", K, 0),
                     (f"{p}-STM", "selftest", K, 0), (f"{p}-STO", "selftest", K, 0)],
            "steps": ["run W", "selftest ST0", "fault meta-off", "selftest STM", "fault sensor-off", "selftest STO"]}


def e2_block(s, cond):
    p = f"E2-S{s}-{cond}"
    return {"block": p, "experiment": "E2", "session": s, "condition": cond, "arm": "HV",
            "runs": [(f"{p}-W", "warmup", 20, 0), (f"{p}-S1", "scored", 120, 10),
                     (f"{p}-S2", "scored", 120, 10)],
            "steps": ["run W", "run S1", "run S2"]}


def make(master):
    orders = list(itertools.permutations(ARMS))                  # the six arm orders
    perm = rng_for(master, "E1-round-order").permutation(len(orders))
    rounds = [{"round": r + 1, "order": list(orders[int(i)])} for r, i in enumerate(perm)]
    sessions = []
    for r in rounds:
        for arm in r["order"]:
            blocks = [e1_block(r["round"], arm)]
            if r["round"] == 6:
                blocks.append(e3_block(arm))
            sessions.append({"session": f"E1-R{r['round']}-{arm}", "arm": arm, "blocks": blocks})
    e2rng = rng_for(master, "E2-condition-order")
    e2 = []
    for s in range(1, 7):
        first = "SHAM" if e2rng.random() < 0.5 else "PID1"
        order = [first, "PID1" if first == "SHAM" else "SHAM"]
        e2.append({"session": f"E2-S{s}", "arm": "HV", "order": order,
                   "blocks": [e2_block(s, c) for c in order]})
    lab = rng_for(master, "coded-labels")
    arm_codes = dict(zip(ARMS, [["A", "B", "C"][int(i)] for i in lab.permutation(3)]))
    cond_codes = dict(zip(E2_CONDS, [["X", "Y"][int(i)] for i in lab.permutation(2)]))
    schedule = {"master_seed_sha256": hashlib.sha256(str(master).encode()).hexdigest(),
                "generator": f"numpy {np.__version__}; plan_gen with the master seed; tags: E1-round-order, E2-condition-order, coded-labels",
                "e1_rounds": rounds, "e1_e3_sessions": sessions, "e2_sessions": e2}
    key = {"arms": arm_codes, "e2_conditions": cond_codes}
    return schedule, key


def write(master, out):
    schedule, key = make(master)
    pdir = os.path.join(out, "plans")
    os.makedirs(pdir, exist_ok=True)
    lines = []
    for sess in schedule["e1_e3_sessions"] + schedule["e2_sessions"]:
        for b in sess["blocks"]:
            for (aid, kind, n, o) in b["runs"]:
                plan = plan_gen.make_plan(master, aid, kind, n, o)
                path = os.path.join(pdir, f"{aid}.plan.json")
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(plan, f, indent=1, sort_keys=True)
                lines.append(f"{hashlib.sha256(open(path, 'rb').read()).hexdigest()}  {aid}.plan.json")
            b["runs"] = [r[0] for r in b["runs"]]
    with open(os.path.join(out, "plans.sha256"), "w") as f:
        f.write("\n".join(sorted(lines, key=lambda l: l.split()[1])) + "\n")
    with open(os.path.join(out, "schedule.json"), "w") as f:
        json.dump(schedule, f, indent=1, sort_keys=True)
    with open(os.path.join(out, "label_key.json"), "w") as f:
        json.dump(key, f, indent=1, sort_keys=True)
    return schedule, key, len(lines)


def main():
    ap = argparse.ArgumentParser(description="confirmatory schedule and plans")
    ap.add_argument("--master-seed", type=int)
    ap.add_argument("--out")
    ap.add_argument("--draw-seed", action="store_true")
    a = ap.parse_args()
    if a.draw_seed:
        print(secrets.randbits(63))
        return 0
    if a.master_seed is None or not a.out:
        ap.error("--master-seed and --out are required")
    schedule, _, n = write(a.master_seed, a.out)
    for r in schedule["e1_rounds"]:
        print(f"E1 round {r['round']}: {' -> '.join(r['order'])}")
    for s in schedule["e2_sessions"]:
        print(f"{s['session']}: {' -> '.join(s['order'])}")
    print(f"plans: {n}")
    for name in ("schedule.json", "plans.sha256", "label_key.json"):
        print(hashlib.sha256(open(os.path.join(a.out, name), "rb").read()).hexdigest(), name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
