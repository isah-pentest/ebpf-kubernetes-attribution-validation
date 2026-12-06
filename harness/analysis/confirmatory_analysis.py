#!/usr/bin/env python3
"""Frozen confirmatory analysis (manual v2.4, Section 8; frozen at Stage D). Standard library only.

  confirmatory_analysis.py --data DATASET_DIR --out RESULTS_DIR

Works on the coded dataset (export_dataset.py): arms are A/B/C and E2 conditions X/Y. Because
the analysis is blind, every E1 pair (A-B, A-C, B-C) and the E2 contrast X-Y are tested with the
identical procedure; the label key, opened only after this output is hashed, says which E1 pair
is the confirmatory one (WSL2 - frx-hv) and the orientation of X-Y (PID+1 - sham).

Primary metric per block: F = C / N over the two scored runs (N = C + U + M + L).
Test (8.2): paired differences d_i over the six units, T = mean(d_i), two-sided exact sign-flip
over all 2^6 sign vectors (|T*| >= |T_obs| - 1e-12). Interval: [min d_i, max d_i] (exact
coverage 96.9%). Interpretation (8.3) with the margin of 2 percentage points; every M event is
listed. Sensitivity analyses S1-S7 (8.5) and self-test tables (Section 9) follow.
"""
import argparse
import collections
import itertools
import json
import os
import sys

DELTA = 0.02


def load(d):
    ev = [json.loads(l) for l in open(os.path.join(d, "events.jsonl")) if l.strip()]
    runs = [json.loads(l) for l in open(os.path.join(d, "runs.jsonl")) if l.strip()]
    return ev, runs


def sign_flip(d):
    n = len(d)
    t_obs = sum(d) / n
    hits = 0
    for signs in itertools.product((1, -1), repeat=n):
        t = sum(s * x for s, x in zip(signs, d)) / n
        hits += abs(t) >= abs(t_obs) - 1e-12
    return t_obs, hits / 2 ** n


def interpret(p, lo, hi, any_m):
    if p <= 0.05:
        w = "differs"
    elif -DELTA <= lo and hi <= DELTA:
        w = "practically negligible under these conditions"
    else:
        w = "inconclusive"
    if any_m and w == "practically negligible under these conditions":
        w = "inconclusive (misattribution present; never negligible)"
    return w


def block_F(events, keep=lambda e: True, cls="class", denom_x=False):
    """F per (experiment, unit, code) over scored runs."""
    acc = collections.defaultdict(lambda: collections.Counter())
    for e in events:
        if e["kind"] != "scored" or not keep(e):
            continue
        acc[(e["experiment"], e["unit"], e["code"])][e[cls]] += 1
    out = {}
    for k, c in acc.items():
        n = c["C"] + c["U"] + c["M"] + c["L"] + (c["X"] if denom_x else 0)
        out[k] = c["C"] / n if n else None
    return out


def contrasts(F, experiment, pairs):
    res = []
    units = sorted({u for (x, u, _) in F if x == experiment})
    for a, b in pairs:
        d = [F[(experiment, u, a)] - F[(experiment, u, b)] for u in units
             if F.get((experiment, u, a)) is not None and F.get((experiment, u, b)) is not None]
        if len(d) < 2:
            res.append({"contrast": f"{a}-{b}", "n": len(d), "note": "too few units"})
            continue
        t, p = sign_flip(d)
        res.append({"contrast": f"{a}-{b}", "n": len(d), "d": d, "estimate": t, "p": p,
                    "interval": [min(d), max(d)], "coverage": 1 - 2 / 2 ** len(d)})
    return res


def analyse(events, runs):
    m_events = [e for e in events if e["class"] == "M" and e["kind"] == "scored"]
    out = {"m_events": [{k: e[k] for k in ("experiment", "unit", "code", "run", "location", "event_type", "seq")}
                        for e in m_events]}
    codes1 = sorted({e["code"] for e in events if e["experiment"] == "E1"})
    codes2 = sorted({e["code"] for e in events if e["experiment"] == "E2"})
    pairs1 = list(itertools.combinations(codes1, 2))
    pairs2 = list(itertools.combinations(codes2, 2))

    def primary(F):
        r1 = contrasts(F, "E1", pairs1)
        r2 = contrasts(F, "E2", pairs2)
        for r in r1 + r2:
            if "p" in r:
                exp = "E1" if r in r1 else "E2"
                a, b = r["contrast"].split("-")
                any_m = any(e["experiment"] == exp and e["code"] in (a, b) for e in m_events)
                r["wording"] = interpret(r["p"], *r["interval"], any_m)
        return {"E1": r1, "E2": r2}

    F = block_F(events)
    out["primary"] = primary(F)
    out["block_F"] = {"|".join(k): v for k, v in sorted(F.items())}
    # secondary: per code mean and range of run metrics over scored runs
    sec = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in runs:
        if r["kind"] == "scored":
            for k, v in r["metrics"].items():
                if v is not None:
                    sec[f"{r['experiment']}|{r['code']}"][k].append(v)
    out["secondary"] = {g: {k: {"mean": sum(v) / len(v), "min": min(v), "max": max(v), "n": len(v)}
                            for k, v in m.items()} for g, m in sorted(sec.items())}
    # sensitivity analyses
    drop_runs = {(r["experiment"], r["unit"], r["code"], r["run"]) for r in runs if r["kind"] == "scored" and r["sensor_drops"] > 0}
    bad_chain = {(r["experiment"], r["unit"], r["code"]) for r in runs if r.get("chain") and r["chain"].get("pass") is False}
    out["sensitivity"] = {
        "S1_exclude_runs_with_sensor_drops": primary(block_F(events, lambda e: (e["experiment"], e["unit"], e["code"], e["run"]) not in drop_runs)),
        "S3_exclude_failed_manipulation_checks": primary(block_F(events, lambda e: (e["experiment"], e["unit"], e["code"]) not in bad_chain)),
        "S6_F_prime_C_over_N_plus_X": primary(block_F(events, denom_x=True)),
        "S7_late_records_counted": primary(block_F(events, cls="class_with_late")),
    }
    by = collections.defaultdict(collections.Counter)
    for e in events:
        if e["kind"] == "scored":
            by[f"S2|{e['experiment']}|{e['code']}|{e['location']}|{e['event_type']}"][e["class"]] += 1
            by[f"S4|{e['experiment']}|{e['code']}|{'held' if e['oracle'] else 'not_held'}"][e["class"]] += 1
            by[f"S5|{e['experiment']}|{e['code']}|{e['run']}"][e["class"]] += 1
    out["sensitivity"]["S2_S4_S5_class_counts"] = {k: dict(v) for k, v in sorted(by.items())}
    # diagnostics: parent presence and holds per block
    diag = collections.defaultdict(lambda: {"records": 0, "parent": 0, "holds": []})
    for e in events:
        if e["kind"] == "scored" and e["parent_present"] is not None:
            g = diag[f"{e['experiment']}|{e['unit']}|{e['code']}"]
            g["records"] += 1
            g["parent"] += bool(e["parent_present"])
            if e["hold_s"] is not None:
                g["holds"].append(e["hold_s"])
    out["diagnostics"] = {k: {"parent_share": v["parent"] / v["records"] if v["records"] else None,
                              "hold_max_s": max(v["holds"]) if v["holds"] else None} for k, v in sorted(diag.items())}
    # self-test (Section 9)
    scored_err = collections.defaultdict(int)
    for e in events:
        if e["kind"] == "scored" and e["class"] in ("U", "M", "L"):
            scored_err[(e["experiment"], e["unit"], e["code"])] += 1
    st = []
    for r in runs:
        if r["kind"] == "selftest":
            row = {"experiment": r["experiment"], "unit": r["unit"], "code": r["code"], "run": r["run"],
                   "verdict": r["selftest_verdict"]}
            if r["experiment"] == "E1":
                row["scored_errors_in_block"] = scored_err[(r["experiment"], r["unit"], r["code"])]
                row["false_assurance"] = r["selftest_verdict"] == "PASS" and row["scored_errors_in_block"] > 0
            st.append(row)
    out["selftest"] = st
    return out


def main():
    ap = argparse.ArgumentParser(description="frozen confirmatory analysis")
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    events, runs = load(a.data)
    res = analyse(events, runs)
    os.makedirs(a.out, exist_ok=True)
    path = os.path.join(a.out, "results.json")
    with open(path, "w") as f:
        json.dump(res, f, indent=1, sort_keys=True)
    for exp in ("E1", "E2"):
        for r in res["primary"][exp]:
            if "p" in r:
                print(f"{exp} {r['contrast']}: estimate {r['estimate']*100:+.2f} pts, p = {r['p']:.4f}, "
                      f"interval [{r['interval'][0]*100:+.2f}, {r['interval'][1]*100:+.2f}] pts -> {r['wording']}")
    print("M events:", len(res["m_events"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
