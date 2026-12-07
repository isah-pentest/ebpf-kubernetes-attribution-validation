#!/usr/bin/env python3
"""Part A, stage 2: parent fields and sensor event-cache metrics from the release copies (exploratory).

  partA_stage2_packages.py --dataset DATASET_DIR --results results.json --key label_key.opened.json
                           --schedule schedule.json --packages PACKAGE_DIR --out OUT_DIR

Reads the release copies (<EXP>-<UNIT>-<CONDITION>-<RUN>.release.tar) in memory only; nothing is
extracted. Field and metric names are those confirmed by stage 0 (packages.md, 6 Dec 2026):

  export_window.jsonl   process_exec.parent_present (bool), process_exec.process.parent_exec_id (str)
  metrics_before.txt / metrics_after.txt   Prometheus text; counters listed in COUNTERS below

  A2.1   per scored block: witness records, records with the parent field, and records without it whose
         parent_exec_id is non-empty (the parent object itself is not kept in the release copies, so
         whether the identifier resolves to another record is not evaluable here).
  A2.1b  per scored run and block: increase of each event-cache counter between metrics_before and
         metrics_after. Counters cover every process the agent saw, not only witness executions.

Guards (stop on failure): inputs match the study record; every release tar matches release.sha256 when
that file is found beside or above PACKAGE_DIR; every scored block has exactly 2 runs; each scored run has
as many witness records as the run's verified events; per-block parent share equals results.json
diagnostics; no counter decreases between snapshots (a decrease would mean an agent restart).
"""
import argparse
import collections
import csv
import hashlib
import json
import os
import re
import sys
import tarfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_outputs_v3 import ARM_NAME, ARM_ORDER, COND_NAME, COND_ORDER, Decoder  # noqa: E402

EXPECTED = {  # outputs_v4_verification.md (study record): first 8 and last 4 hex digits of SHA-256
    "events.jsonl": ("d0d39b6b", "8f7d"),
    "runs.jsonl": ("849bce92", "9d55"),
    "results.json": ("a31d0a08", "3ebd"),
    "schedule.json": ("73a88e7f", "d5b3"),
    "label key": ("c5bb26f0", "a8bf"),
}
COUNTERS = [  # (short name, metric, labels as written in the exposition text); confirmed by stage 0
    ("parent_retries", "tetragon_event_cache_fetch_retries_total", '{entry_type="parent_info"}'),
    ("parent_fail_exec", "tetragon_event_cache_fetch_failures_total", '{entry_type="parent_info",event_type="PROCESS_EXEC"}'),
    ("ancestors_retries", "tetragon_event_cache_fetch_retries_total", '{entry_type="ancestors_info"}'),
    ("pod_retries", "tetragon_event_cache_fetch_retries_total", '{entry_type="pod_info"}'),
    ("pod_fail_exec", "tetragon_event_cache_fetch_failures_total", '{entry_type="pod_info",event_type="PROCESS_EXEC"}'),
    ("process_retries", "tetragon_event_cache_fetch_retries_total", '{entry_type="process_info"}'),
    ("cache_inserts", "tetragon_event_cache_inserts_total", ""),
    ("finalize_failed", "tetragon_errors_total", '{error="event_finalize_process_info_failed"}'),
    ("watcher_pod_errors", "tetragon_watcher_errors_total", '{error="failed_to_get_pod",watcher="k8s"}'),
]
NAME_RE = re.compile(r"^(E[123])-([RS]\d)-([A-Za-z0-9+]+)-([A-Za-z0-9]+)\.release\.tar$")
EPS = 1e-9


def fail(msg):
    sys.exit("STOP: " + msg)


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_metrics(text):
    out = {}
    for line in text.splitlines():
        if not line or line.startswith("#"):
            continue
        series, _, value = line.rpartition(" ")
        try:
            out[series.strip()] = float(value)
        except ValueError:
            continue
    return out


def member(tf, suffix):
    for m in tf.getmembers():
        if m.isfile() and m.name.lstrip("./") == suffix:
            return tf.extractfile(m).read()
    return None


def main():
    ap = argparse.ArgumentParser(description="Part A stage 2: release-copy parent fields and metrics")
    for k in ("dataset", "results", "key", "schedule", "packages", "out"):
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
    runs = [json.loads(l) for l in open(runs_path) if l.strip()]
    res = json.load(open(a.results))
    dec = Decoder(json.load(open(a.key)))

    # ---------------------------------------------------------------- release tar hashes
    tars = sorted(f for f in os.listdir(a.packages) if f.endswith(".release.tar"))
    manifest = None
    for cand in (os.path.join(a.packages, "release.sha256"), os.path.join(os.path.dirname(os.path.abspath(a.packages)), "release.sha256")):
        if os.path.isfile(cand):
            manifest = cand
            break
    if manifest:
        listed = {}
        for line in open(manifest):
            parts = line.split()
            if len(parts) >= 2:
                listed[os.path.basename(parts[-1].lstrip("*"))] = parts[0]
        for t in tars:
            if t not in listed:
                fail(f"{t} not listed in {manifest}")
            if sha256_file(os.path.join(a.packages, t)) != listed[t]:
                fail(f"{t} does not match {manifest}")
        log.append(f"release copies: {len(tars)} tars, all equal to {manifest} ({sha256_file(manifest)})")
    else:
        log.append(f"release copies: {len(tars)} tars; no release.sha256 found beside or above --packages (hashes in stage 0 listing)")

    # ---------------------------------------------------------------- label of a package name
    known = {**{k: ("E1", k) for k in ARM_ORDER}, **{k: ("E2", k) for k in COND_ORDER}}

    def label(exp, tok):
        t = tok.upper().replace("+", "")
        if exp in ("E1", "E3") and t in ARM_ORDER:
            return t
        if exp == "E2" and t in COND_ORDER:
            return t
        if exp == "E2" and t in dec.code_cond:
            return dec.code_cond[t]
        if exp in ("E1", "E3") and t in dec.code_arm:
            return dec.code_arm[t]
        return None

    # ---------------------------------------------------------------- scored runs
    nver = {}
    for r in runs:
        if r["kind"] == "scored":
            nver[(r["experiment"], r["unit"], dec.label(r["experiment"], r["code"]), r["run"])] = r["N_verified"]
    unknown = set()
    per_run = {}
    for t in tars:
        m = NAME_RE.match(t)
        if not m:
            continue
        exp, unit, tok, run = m.groups()
        if exp not in ("E1", "E2") or run not in ("S1", "S2"):
            continue
        lab = label(exp, tok)
        if lab is None:
            unknown.add(f"{exp}:{tok}")
            continue
        with tarfile.open(os.path.join(a.packages, t), "r:") as tf:
            exp_b, mb, ma = member(tf, "export_window.jsonl"), member(tf, "metrics_before.txt"), member(tf, "metrics_after.txt")
        if exp_b is None or mb is None or ma is None:
            fail(f"{t}: export_window.jsonl or a metrics snapshot missing")
        recs = [json.loads(l)["process_exec"] for l in exp_b.decode().splitlines()
                if l.strip() and "process_exec" in json.loads(l)]
        n = len(recs)
        pp = sum(1 for r in recs if r.get("parent_present") is True)
        pid_only = sum(1 for r in recs if r.get("parent_present") is not True
                       and (r.get("process") or {}).get("parent_exec_id"))
        before, after = parse_metrics(mb.decode()), parse_metrics(ma.decode())
        deltas = {}
        for short, metric, lab_s in COUNTERS:
            s = metric + lab_s
            if s not in before or s not in after:
                deltas[short] = None
                continue
            d = after[s] - before[s]
            if d < -EPS:
                fail(f"{t}: {s} decreased between snapshots (agent restart?)")
            deltas[short] = d
        per_run[(exp, unit, lab, run)] = {"n": n, "parent": pp, "pid_only": pid_only, "deltas": deltas}
    if unknown:
        fail("condition tokens in package names not recognized: " + ", ".join(sorted(unknown)))
    if set(per_run) != set(nver):
        miss = sorted(set(nver) - set(per_run))
        fail(f"scored runs without a release copy: {miss[:6]}{' ...' if len(miss) > 6 else ''}")
    for k, v in per_run.items():
        if v["n"] != nver[k]:
            fail(f"{'-'.join(k)}: {v['n']} witness records, {nver[k]} verified events")
    log.append(f"scored runs: {len(per_run)} release copies, witness records = verified events in every run")

    # ---------------------------------------------------------------- per block and guard against diagnostics
    blocks = collections.defaultdict(lambda: {"n": 0, "parent": 0, "pid_only": 0, "runs": 0,
                                              "deltas": collections.defaultdict(float), "missing": set()})
    for (exp, unit, lab, run), v in per_run.items():
        b = blocks[(exp, unit, lab)]
        b["runs"] += 1
        for f in ("n", "parent", "pid_only"):
            b[f] += v[f]
        for short, d in v["deltas"].items():
            if d is None:
                b["missing"].add(short)
            else:
                b["deltas"][short] += d
    if len(blocks) != 30 or any(b["runs"] != 2 for b in blocks.values()):
        fail("expected 30 scored blocks with 2 runs each")
    code_of = {("E1", l): dec.arm_code[l] for l in ARM_ORDER} | {("E2", l): dec.cond_code[l] for l in COND_ORDER}
    for (exp, unit, lab), b in blocks.items():
        ref = (res["diagnostics"].get(f"{exp}|{unit}|{code_of[(exp, lab)]}") or {}).get("parent_share")
        if ref is None or abs(b["parent"] / b["n"] - ref) > 1e-9:
            fail(f"{exp} {unit} {lab}: parent share {b['parent']}/{b['n']} differs from results.json {ref}")
    log.append("guard: per-block parent share from the release copies equals results.json diagnostics in all 30 blocks")

    os.makedirs(os.path.join(a.out, "tables"))
    names = {("E1", l): ARM_NAME[l] for l in ARM_ORDER} | {("E2", l): COND_NAME[l] for l in COND_ORDER}
    order = [("E1", l) for l in ARM_ORDER] + [("E2", l) for l in COND_ORDER]

    def fmt(x):
        return "n/a" if x is None else (f"{x:.0f}" if abs(x - round(x)) < EPS else f"{x:.2f}")

    shorts = [c[0] for c in COUNTERS]
    rows = []
    for exp, lab in order:
        for unit in sorted({k[1] for k in blocks if k[0] == exp and k[2] == lab}):
            b = blocks[(exp, unit, lab)]
            rows.append([names[(exp, lab)], unit, b["n"], b["parent"], b["n"] - b["parent"], b["pid_only"]]
                        + [("n/a" if s in b["missing"] else fmt(b["deltas"][s])) for s in shorts])
    header = ["Condition", "Unit", "Witness records", "Parent field present", "Parent field absent",
              "Absent but parent_exec_id present"] + [f"Δ {s}" for s in shorts]
    with open(os.path.join(a.out, "tables", "A21_block_parent_and_cache.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    run_rows = [["-".join(k)] + [v["n"], v["parent"], v["pid_only"]] + [fmt(v["deltas"][s]) for s in shorts]
                for k, v in sorted(per_run.items())]
    with open(os.path.join(a.out, "tables", "A21_run_parent_and_cache.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Run", "Witness records", "Parent field present", "Absent but parent_exec_id present"]
                   + [f"Δ {s}" for s in shorts])
        w.writerows(run_rows)

    # summary per condition: totals and per-block range of each counter increase
    V = ["# Part A stage 2: parent fields and event-cache counters (release copies; exploratory)\n",
         "Counter increases are metrics_after minus metrics_before of each scored run, summed over the two runs of a "
         "block. They count all processes seen by the agent in that interval, not only witness executions.\n",
         "| Condition | Blocks | Witness records | Parent present | Absent, parent_exec_id present | "
         + " | ".join(f"Δ {s} (block min–max)" for s in shorts) + " |",
         "|---|---|---|---|---|" + "---|" * len(shorts)]
    for exp, lab in order:
        bl = [blocks[k] for k in blocks if k[0] == exp and k[2] == lab]
        cells = []
        for s in shorts:
            vals = [b["deltas"][s] for b in bl if s not in b["missing"]]
            cells.append("n/a" if not vals else f"{fmt(min(vals))}–{fmt(max(vals))}")
        V.append(f"| {names[(exp, lab)]} | {len(bl)} | {sum(b['n'] for b in bl)} | {sum(b['parent'] for b in bl)} | "
                 f"{sum(b['pid_only'] for b in bl)} | " + " | ".join(cells) + " |")
    V += ["\n## Per block\n", "| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    V += ["| " + " | ".join(map(str, r)) + " |" for r in rows]
    with open(os.path.join(a.out, "values_stage2.md"), "w") as f:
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
