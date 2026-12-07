#!/usr/bin/env python3
"""Part A, stage 3: export holds and event-cache counters against the deployed cache settings (exploratory).

  partA_stage3_mechanism.py --dataset DATASET_DIR --key label_key.opened.json
                            --stage2-blocks A21_block_parent_and_cache.csv
                            --manifest tetragon-1.8.0-attrib-rendered.yaml --out OUT_DIR

The deployed sensor read event-cache-retries (N) and event-cache-retry-delay (D, seconds) from the
rendered manifest. In Tetragon v1.8.0 (commit a5a667837d4b1ecd9018797994bb4e39b98702e1,
pkg/eventcache/eventcache.go lines 168-196, 218-243, 317), a cached event is re-examined once per tick
of D seconds and exported after its N-th unsuccessful attempt, so an event that never obtains its parent
is exported between (N - 1) * D and N * D seconds after it entered the cache, depending on its arrival
between ticks. This script reads N and D from the manifest itself and reports, without changing any
prespecified result:

  M1  per condition: events held longer than 5 s, their minimum and maximum hold, and how many lie in
      [(N - 1) * D, N * D] (exact) and within +/- 0.05 s of that interval (export watcher resolution);
  M2  per block with parent-info retries: retries per cache insertion (stage 2 counters), and the number
      of blocks with retries by runtime PID depth (0: frx-native, frx-hv, sham; 1: WSL2, PID+1, Table 3).

Inputs are checked by hash (study record and stage 2 output); OUT_DIR must not exist.
"""
import argparse
import collections
import csv
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_outputs_v3 import ARM_NAME, ARM_ORDER, COND_NAME, COND_ORDER, Decoder  # noqa: E402

EXPECTED_PREFIX = {"events.jsonl": ("d0d39b6b", "8f7d"), "label key": ("c5bb26f0", "a8bf")}
STAGE2_BLOCKS_SHA256 = "8e5a4692450ce23527a93eb4519cfd65f08972993b4e79228c58e3e24818158a"
DEPTH = {"frx-native": 0, "frx-hv": 0, "sham": 0, "WSL2": 1, "PID+1": 1}   # Table 3 and E2 manipulation check
TOL = 0.05


def fail(msg):
    sys.exit("STOP: " + msg)


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description="Part A stage 3: holds and counters against cache settings")
    for k in ("dataset", "key", "stage2-blocks", "manifest", "out"):
        ap.add_argument("--" + k, required=True)
    a = ap.parse_args()
    if os.path.exists(a.out):
        fail(f"{a.out} exists: outputs are never overwritten")
    log = []
    ev_path = os.path.join(a.dataset, "events.jsonl")
    for name, path in (("events.jsonl", ev_path), ("label key", a.key)):
        h = sha256_file(path)
        pre, suf = EXPECTED_PREFIX[name]
        if not (h.startswith(pre) and h.endswith(suf)):
            fail(f"{name} hash {h} does not match the study record {pre}...{suf}")
        log.append(f"input {name}: {h} (matches study record)")
    h = sha256_file(a.stage2_blocks)
    if h != STAGE2_BLOCKS_SHA256:
        fail(f"stage 2 block table hash {h} != {STAGE2_BLOCKS_SHA256}")
    log.append(f"input stage 2 block table: {h} (matches stage 2 SHA256SUMS)")
    mtext = open(a.manifest).read()
    log.append(f"input rendered manifest: {sha256_file(a.manifest)} ({a.manifest})")
    vals = {}
    for k in ("event-cache-retries", "event-cache-retry-delay"):
        found = re.findall(r'^\s*' + re.escape(k) + r':\s*"?(\d+)"?\s*$', mtext, re.M)
        if len(set(found)) != 1:
            fail(f"{k}: expected exactly one value in the manifest, found {found}")
        vals[k] = int(found[0])
    N, D = vals["event-cache-retries"], vals["event-cache-retry-delay"]
    lo, hi = (N - 1) * D, N * D
    log.append(f"manifest: event-cache-retries = {N}, event-cache-retry-delay = {D} s; window [{lo}, {hi}] s")

    dec = Decoder(json.load(open(a.key)))
    ev = [json.loads(l) for l in open(ev_path) if l.strip()]
    names = {("E1", l): ARM_NAME[l] for l in ARM_ORDER} | {("E2", l): COND_NAME[l] for l in COND_ORDER}
    held = collections.defaultdict(list)
    for e in ev:
        if e["kind"] == "scored" and e.get("hold_s") is not None and e["hold_s"] > 5:
            held[names[(e["experiment"], dec.label(e["experiment"], e["code"]))]].append(e["hold_s"])
    V = ["# Part A stage 3: holds and cache counters against the deployed cache settings (exploratory)\n",
         f"Deployed settings (rendered manifest): event-cache-retries N = {N}, event-cache-retry-delay D = {D} s. "
         f"Export window for an event that never obtains its parent: [(N − 1)·D, N·D] = [{lo}, {hi}] s.\n",
         "## M1. Scored events held longer than 5 s\n",
         "| Condition | Held > 5 s | Min hold s | Max hold s | In window (exact) | In window ± 0.05 s |",
         "|---|---|---|---|---|---|"]
    for c in ("frx-native", "frx-hv", "WSL2", "sham", "PID+1"):
        v = sorted(held.get(c, []))
        if not v:
            V.append(f"| {c} | 0 | n/a | n/a | n/a | n/a |")
            continue
        ex = sum(lo <= x <= hi for x in v)
        tol = sum(lo - TOL <= x <= hi + TOL for x in v)
        V.append(f"| {c} | {len(v)} | {v[0]:.2f} | {v[-1]:.2f} | {ex}/{len(v)} | {tol}/{len(v)} |")

    rows = list(csv.DictReader(open(a.stage2_blocks)))
    V += ["\n## M2. Parent-info retries per cache insertion (stage 2 counters, per block)\n",
          "| Condition | Unit | Δ parent_retries | Δ cache_inserts | Retries per insertion |", "|---|---|---|---|---|"]
    by_depth = collections.Counter()
    tot_depth = collections.Counter()
    ratios = collections.defaultdict(list)
    pooled = collections.defaultdict(lambda: [0.0, 0.0])
    for r in rows:
        c = r["Condition"]
        pr, ci = float(r["Δ parent_retries"]), float(r["Δ cache_inserts"])
        tot_depth[DEPTH[c]] += 1
        if pr > 0:
            by_depth[DEPTH[c]] += 1
        if ci > 0:
            ratios[c].append(pr / ci)
            pooled[c][0] += pr
            pooled[c][1] += ci
            V.append(f"| {c} | {r['Unit']} | {pr:.0f} | {ci:.0f} | {pr / ci:.2f} |")
    V += ["", "| Runtime PID depth | Blocks | Blocks with parent-info retries > 0 |", "|---|---|---|"]
    for d in sorted(tot_depth):
        V.append(f"| {d} | {tot_depth[d]} | {by_depth[d]} |")
    allr = [x for v in ratios.values() for x in v]
    V += ["", "| Condition | Blocks with insertions | Retries per insertion (min–max) | Pooled |", "|---|---|---|---|"]
    for c, v in ratios.items():
        V.append(f"| {c} | {len(v)} | {min(v):.2f}–{max(v):.2f} | {pooled[c][0] / pooled[c][1]:.2f} |")
    if allr:
        V.append(f"\nAll blocks with insertions: {len(allr)}; retries per insertion {min(allr):.2f}–{max(allr):.2f} "
                 f"(N = {N}).")
    log.append(f"M2: blocks with parent-info retries by depth: " +
               ", ".join(f"depth {d} {by_depth[d]}/{tot_depth[d]}" for d in sorted(tot_depth)))

    os.makedirs(a.out)
    with open(os.path.join(a.out, "values_stage3.md"), "w") as f:
        f.write("\n".join(V) + "\n")
    with open(os.path.join(a.out, "log.txt"), "w") as f:
        f.write("\n".join(log) + "\n")
    lines = [f"{sha256_file(os.path.join(a.out, fn))}  {fn}" for fn in sorted(os.listdir(a.out))]
    with open(os.path.join(a.out, "SHA256SUMS.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(log))
    print(f"written: {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
