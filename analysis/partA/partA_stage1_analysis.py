#!/usr/bin/env python3
"""Part A, stage 1: exploratory analyses of the coded dataset (post-unblinding; not confirmatory).

  partA_stage1_analysis.py --dataset DATASET_DIR --results results.json --key label_key.opened.json
                           --schedule schedule.json --out OUT_DIR

Uses only the coded dataset and frozen outputs that make_tables_v4.py used (same hashes), plus the
helpers of make_outputs_v3.py (same directory). Nothing here changes a confirmatory result.

  A3   block-level bounds: exact one-sided 95% upper bounds on the probability that a block (or a scored
       run) contains any M, U or L event, per condition, per experiment and over all 30 blocks; reported
       next to the event-level bound that assumes independent events.
  A2.2 WSL2 round profile: per round, the WSL2 position in the round order, parent-field share and maximum
       hold (results.json diagnostics), and every scalar field of the WSL2 runs and their `chain` record
       flattened and compared between round 1 and rounds 2-6 (no field name is assumed).
  A2.3 export hold by event type and by location for every condition (n, held > 5 s, min, median, max).

Guards: before any Part A table is written, the script recomputes the numbers already reported in the
manuscript (class totals; hold n per condition; WSL2 and PID+1 events held > 5 s; events without a hold
value) and stops if any differs. OUT_DIR must not exist; outputs are hashed in SHA256SUMS.txt.
"""
import argparse
import collections
import csv
import hashlib
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_outputs_v3 import (ARM_NAME, ARM_ORDER, COND_NAME, COND_ORDER, Decoder,  # noqa: E402
                             cp_upper_one_sided, pct)

EXPECTED = {  # outputs_v4_verification.md (study record): first 8 and last 4 hex digits of SHA-256
    "events.jsonl": ("d0d39b6b", "8f7d"),
    "runs.jsonl": ("849bce92", "9d55"),
    "results.json": ("a31d0a08", "3ebd"),
    "schedule.json": ("73a88e7f", "d5b3"),
    "label key": ("c5bb26f0", "a8bf"),
}
# Numbers already reported in the manuscript (Results 4.1, 4.5; Figures 2 and 3). Any mismatch stops the script.
GUARD = {
    "scored_C_total": 7200,
    "scored_MUL_total": 0,
    "hold_n": {("E1", "NAT"): 1435, ("E1", "HV"): 1434, ("E1", "WSL"): 1439, ("E2", "SHAM"): 1435, ("E2", "PID1"): 1440},
    "held_gt5": {("E1", "NAT"): 0, ("E1", "HV"): 0, ("E1", "WSL"): 1200, ("E2", "SHAM"): 0, ("E2", "PID1"): 1440},
    "no_hold": {"E1": 12, "E2": 5},
}
HOLD_THRESHOLD_S = 5.0


def fail(msg):
    sys.exit("STOP: " + msg)


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def quantile(sorted_v, q):
    """Nearest-rank quantile of a sorted list (no interpolation)."""
    if not sorted_v:
        return None
    k = max(1, math.ceil(q * len(sorted_v)))
    return sorted_v[min(k, len(sorted_v)) - 1]


def flatten(obj, prefix=""):
    out = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            out.update(flatten(v, f"{prefix}.{k}" if prefix else str(k)))
    elif isinstance(obj, list):
        out[prefix] = json.dumps(obj, sort_keys=True)
    else:
        out[prefix] = obj
    return out


def main():
    ap = argparse.ArgumentParser(description="Part A stage 1: exploratory analyses (coded dataset)")
    for k in ("dataset", "results", "key", "schedule", "out"):
        ap.add_argument("--" + k, required=True)
    a = ap.parse_args()
    if os.path.exists(a.out):
        fail(f"{a.out} exists: outputs are never overwritten")
    log = []
    ev_path, runs_path = os.path.join(a.dataset, "events.jsonl"), os.path.join(a.dataset, "runs.jsonl")
    for name, path in (("events.jsonl", ev_path), ("runs.jsonl", runs_path), ("results.json", a.results),
                       ("schedule.json", a.schedule), ("label key", a.key)):
        h = sha256_file(path)
        pre, suf = EXPECTED[name]
        if not (h.startswith(pre) and h.endswith(suf)):
            fail(f"{name} hash {h} does not match the study record {pre}...{suf}")
        log.append(f"input {name}: {h} (matches study record)")

    ev = [json.loads(l) for l in open(ev_path) if l.strip()]
    runs = [json.loads(l) for l in open(runs_path) if l.strip()]
    res = json.load(open(a.results))
    dec = Decoder(json.load(open(a.key)))
    sched = json.load(open(a.schedule))
    scored = [e for e in ev if e["kind"] == "scored"]
    labels = [("E1", l) for l in ARM_ORDER] + [("E2", l) for l in COND_ORDER]
    names = {("E1", l): ARM_NAME[l] for l in ARM_ORDER} | {("E2", l): COND_NAME[l] for l in COND_ORDER}

    def lab(e):
        return (e["experiment"], dec.label(e["experiment"], e["code"]))

    # ---------------------------------------------------------------- guards (manuscript numbers)
    cls = collections.Counter(e["class"] for e in scored)
    if cls["C"] != GUARD["scored_C_total"] or cls["M"] + cls["U"] + cls["L"] != GUARD["scored_MUL_total"]:
        fail(f"scored class totals {dict(cls)} differ from the manuscript")
    holds = collections.defaultdict(list)
    no_hold = collections.Counter()
    for e in scored:
        if e.get("hold_s") is None:
            no_hold[e["experiment"]] += 1
        else:
            holds[lab(e)].append(e["hold_s"])
    for k in labels:
        n, gt = len(holds[k]), sum(x > HOLD_THRESHOLD_S for x in holds[k])
        if n != GUARD["hold_n"][k] or gt != GUARD["held_gt5"][k]:
            fail(f"{names[k]}: hold n {n}, > 5 s {gt}; manuscript {GUARD['hold_n'][k]}, {GUARD['held_gt5'][k]}")
    if dict(no_hold) != GUARD["no_hold"]:
        fail(f"events without hold {dict(no_hold)} differ from the manuscript {GUARD['no_hold']}")
    log.append("guards: class totals, hold n, held > 5 s and events without hold equal the manuscript")
    os.makedirs(os.path.join(a.out, "tables"))

    def write(tid, header, rows):
        with open(os.path.join(a.out, "tables", tid + ".csv"), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
        md = ["| " + " | ".join(map(str, header)) + " |", "|" + "---|" * len(header)]
        md += ["| " + " | ".join(map(str, r)) + " |" for r in rows]
        return "\n".join(md)

    V = ["# Part A stage 1: exploratory analyses (post-unblinding; not confirmatory)\n"]

    # ---------------------------------------------------------------- A3 block- and run-level bounds
    sruns = [r for r in runs if r["kind"] == "scored"]
    blocks = collections.defaultdict(collections.Counter)
    for r in sruns:
        blocks[(r["experiment"], r["unit"], r["code"])].update(r["counts"])
    if len(blocks) != 30:
        fail(f"{len(blocks)} scored blocks, expected 30")

    def bad(c):
        return c["M"] + c["U"] + c["L"] > 0

    rows = []
    groups = [(names[k], [b for b in blocks if b[0] == k[0] and dec.label(b[0], b[2]) == k[1]],
               [r for r in sruns if (r["experiment"], dec.label(r["experiment"], r["code"])) == k]) for k in labels]
    groups += [("E1 (all arms)", [b for b in blocks if b[0] == "E1"], [r for r in sruns if r["experiment"] == "E1"]),
               ("E2 (both conditions)", [b for b in blocks if b[0] == "E2"], [r for r in sruns if r["experiment"] == "E2"]),
               ("All confirmatory blocks", list(blocks), sruns)]
    for gname, bl, rr in groups:
        xb = sum(bad(blocks[b]) for b in bl)
        xr = sum(bad(collections.Counter(r["counts"])) for r in rr)
        nev = sum(blocks[b]["C"] + blocks[b]["M"] + blocks[b]["U"] + blocks[b]["L"] for b in bl)
        xev = sum(blocks[b]["M"] + blocks[b]["U"] + blocks[b]["L"] for b in bl)
        rows.append([gname, f"{xb}/{len(bl)}", pct(cp_upper_one_sided(xb, len(bl)), 1),
                     f"{xr}/{len(rr)}", pct(cp_upper_one_sided(xr, len(rr)), 1),
                     f"{xev}/{nev}", pct(cp_upper_one_sided(xev, nev), 3)])
    V += ["## A3. Block-, run- and event-level one-sided 95% upper bounds\n",
          "A block (or scored run) is failing if it contains any M, U or L event. Exact binomial (Clopper-Pearson) "
          "one-sided bounds; the block- and run-level bounds do not assume independence of events within a block, "
          "only of blocks (runs); the event-level bound assumes independent events, as in Table 5.\n",
          write("A3_bounds", ["Group", "Failing blocks", "Block bound %", "Failing runs", "Run bound %",
                              "Error events", "Event bound %"], rows), ""]

    # ---------------------------------------------------------------- A2.3 holds by event type and by location
    def hold_rows(field):
        out = []
        cats = sorted({str(e.get(field)) for e in scored})
        for k in labels:
            for c in cats:
                v = sorted(e["hold_s"] for e in scored if lab(e) == k and str(e.get(field)) == c
                           and e.get("hold_s") is not None)
                nn = sum(1 for e in scored if lab(e) == k and str(e.get(field)) == c and e.get("hold_s") is None)
                if not v and not nn:
                    continue
                gt = sum(x > HOLD_THRESHOLD_S for x in v)
                out.append([names[k], c, len(v), nn, f"{gt} ({100 * gt / len(v):.1f}%)" if v else "n/a",
                            f"{v[0]:.2f}" if v else "n/a", f"{quantile(v, 0.5):.2f}" if v else "n/a",
                            f"{v[-1]:.2f}" if v else "n/a"])
        return out

    hdr = ["Condition", "{}", "n with hold", "n without hold", "held > 5 s", "min s", "median s", "max s"]
    for field, tid in (("event_type", "A23_holds_by_event_type"), ("location", "A23_holds_by_location")):
        if all(e.get(field) is None for e in scored):
            log.append(f"A2.3: field `{field}` absent from events.jsonl; table {tid} not written")
            continue
        V += [f"## A2.3. Export hold by `{field}`\n",
              write(tid, [h.format(field) for h in hdr], hold_rows(field)), ""]

    # ---------------------------------------------------------------- A2.2 WSL2 round profile
    diag = {tuple(k.split("|")): v for k, v in res["diagnostics"].items()}
    wc = dec.arm_code["WSL"]
    order = {f"R{r['round']}": r["order"] for r in sched["e1_rounds"]}
    prof = []
    for i in range(1, 7):
        u = f"R{i}"
        d = diag.get(("E1", u, wc)) or {}
        pos = order[u].index("WSL") + 1
        prev = ARM_NAME[order[u][pos - 2]] if pos > 1 else "(first in round)"
        v = [e["hold_s"] for e in scored if e["experiment"] == "E1" and e["unit"] == u and e["code"] == wc
             and e.get("hold_s") is not None]
        prof.append([u, " → ".join(ARM_NAME[x] for x in order[u]), pos, prev,
                     pct(d.get("parent_share"), 1), "n/a" if d.get("hold_max_s") is None else f"{d['hold_max_s']:.2f}",
                     f"{sum(x > HOLD_THRESHOLD_S for x in v)}/{len(v)}"])
    V += ["## A2.2. WSL2 blocks by round\n",
          write("A22_wsl2_rounds", ["Round", "Arm order", "WSL2 position", "Preceding arm", "Parent field %",
                                    "Max hold s", "Held > 5 s"], prof), ""]

    wruns = sorted((r for r in sruns if r["experiment"] == "E1" and r["code"] == wc), key=lambda r: (r["unit"], r["run"]))
    ident = {"counts", "experiment", "unit", "run", "code", "kind"}       # identifiers and outcomes, not run properties
    flat = {(r["unit"], r["run"]): flatten({k: v for k, v in r.items() if k not in ident}) for r in wruns}
    paths = sorted({p for f in flat.values() for p in f})
    diff_rows = []
    for p in paths:
        r1 = sorted({json.dumps(f.get(p), sort_keys=True) for (u, _), f in flat.items() if u == "R1"})
        rest = sorted({json.dumps(f.get(p), sort_keys=True) for (u, _), f in flat.items() if u != "R1"})
        if r1 == rest and len(r1) == 1:
            continue                                   # identical in every WSL2 run: not reported
        if len(rest) == 1 and r1 != rest:
            kind = "R1 differs; R2-R6 identical"
        elif set(r1) & set(rest):
            kind = "varies; R1 value also occurs in R2-R6"
        else:
            kind = "varies across rounds; R1 value not in R2-R6"
        diff_rows.append([p, kind, "; ".join(r1)[:200], "; ".join(rest)[:300]])
    V += ["### A2.2. Run fields that are not identical across the 12 WSL2 scored runs\n",
          "All run fields except identifiers (experiment, unit, run, code, kind) and `counts`, flattened; values shown as JSON (truncated). Fields identical in every "
          "WSL2 run are omitted. This lists differences; it does not identify a cause.\n",
          write("A22_wsl2_field_diff", ["Field path", "Pattern", "R1 values", "R2-R6 values"], diff_rows), ""]
    log.append(f"A2.2: {len(diff_rows)} run fields differ among WSL2 scored runs; "
               f"{sum(r[1].startswith('R1 differs') for r in diff_rows)} with R1 distinct and R2-R6 identical")

    with open(os.path.join(a.out, "values_partA.md"), "w") as f:
        f.write("\n".join(V) + "\n")
    with open(os.path.join(a.out, "log.txt"), "w") as f:
        f.write("\n".join(log) + "\n")
    lines = []
    for root, _, files in os.walk(a.out):
        for fn in sorted(files):
            p = os.path.join(root, fn)
            lines.append(f"{sha256_file(p)}  {os.path.relpath(p, a.out)}")
    with open(os.path.join(a.out, "SHA256SUMS.txt"), "w") as f:
        f.write("\n".join(sorted(lines, key=lambda s: s[66:])) + "\n")
    print("\n".join(log))
    print(f"written: {a.out} ({len(lines)} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
