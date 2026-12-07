#!/usr/bin/env python3
"""Part A, stage 0: read-only inventory of the frozen study inputs (exploratory revision, post-unblinding).

  partA_stage0_probe.py --dataset DATASET_DIR --results results.json --key label_key.opened.json
                        --schedule schedule.json --input PACKAGE_DIR --out OUT_DIR

Purpose: establish, from the files themselves, which fields exist before any Part A analysis is written
against them. It reports structure (key paths, value types, counts, metric names), never interprets values,
and never modifies an input. OUT_DIR must not exist; every output file is listed in SHA256SUMS.txt.

Input identity: each frozen input must match the hash recorded in outputs_v4_verification.md
(first 8 and last 4 hex digits); a mismatch stops the script before anything is read further.

Package inventory: every regular file under PACKAGE_DIR is listed with size and SHA-256. Files inside
.tar, .tar.gz/.tgz and .zip archives are listed from the archive index and read in memory only;
nothing is extracted to disk. For JSON-lines members that contain process_exec records, the probe
counts the key paths present under process_exec (for example process_exec.parent.exec_id and
process_exec.process.parent_exec_id). For text members that look like Prometheus exposition format,
it lists metric names that contain event_cache, errors_total or parent, with their label sets.
"""
import argparse
import collections
import hashlib
import io
import json
import os
import sys
import tarfile
import zipfile

EXPECTED = {  # outputs_v4_verification.md (study record): first 8 and last 4 hex digits of SHA-256
    "events.jsonl": ("d0d39b6b", "8f7d"),
    "runs.jsonl": ("849bce92", "9d55"),
    "results.json": ("a31d0a08", "3ebd"),
    "schedule.json": ("73a88e7f", "d5b3"),
    "label key": ("c5bb26f0", "a8bf"),
}
METRIC_TERMS = ("event_cache", "errors_total", "parent")
MAX_MEMBER_BYTES = 512 * 1024 * 1024


def fail(msg):
    sys.exit("STOP: " + msg)


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check_expected(name, path, log):
    h = sha256_file(path)
    pre, suf = EXPECTED[name]
    ok = h.startswith(pre) and h.endswith(suf)
    log.append(f"input {name}: {h} ({'matches study record' if ok else 'DOES NOT MATCH study record'})")
    if not ok:
        fail(f"{name} hash {h} does not match the study record {pre}...{suf}")
    return h


def type_name(v):
    return "null" if v is None else type(v).__name__


def key_paths(obj, prefix="", out=None, depth=0, max_depth=6):
    """Collect key paths with value types; lists are summarized as path[] with the element types."""
    if out is None:
        out = collections.Counter()
    if isinstance(obj, dict) and depth < max_depth:
        for k, v in obj.items():
            p = f"{prefix}.{k}" if prefix else str(k)
            out[(p, type_name(v))] += 1
            key_paths(v, p, out, depth + 1, max_depth)
    elif isinstance(obj, list) and depth < max_depth:
        for v in obj[:50]:
            out[(prefix + "[]", type_name(v))] += 1
            key_paths(v, prefix + "[]", out, depth + 1, max_depth)
    return out


def summarize_jsonl(path, title, lines_out, distinct_fields=()):
    recs = [json.loads(l) for l in open(path) if l.strip()]
    kp = collections.Counter()
    for r in recs:
        key_paths(r, out=kp, max_depth=3)
    lines_out.append(f"\n## {title}: {len(recs)} records\n")
    lines_out.append("| key path | type | records |\n|---|---|---|")
    for (p, t), n in sorted(kp.items()):
        lines_out.append(f"| {p} | {t} | {n} |")
    for f in distinct_fields:
        vals = collections.Counter(str(r.get(f)) for r in recs)
        if len(vals) <= 40:
            lines_out.append(f"\n- distinct `{f}`: " + ", ".join(f"{k} ({v})" for k, v in sorted(vals.items())))
        else:
            lines_out.append(f"\n- distinct `{f}`: {len(vals)} values")
    return recs


def probe_member(name, data, rep):
    """Structure of one file's content: process_exec key paths or Prometheus metric names."""
    text = None
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        rep["binary"] += 1
        return
    pe = 0
    paths = collections.Counter()
    for line in text.splitlines():
        s = line.strip()
        if not s.startswith("{"):
            continue
        try:
            obj = json.loads(s)
        except ValueError:
            continue
        if isinstance(obj, dict) and "process_exec" in obj:
            pe += 1
            for (p, t), _ in key_paths(obj["process_exec"], "process_exec", max_depth=4).items():
                paths[(p, t)] += 1
    if pe:
        rep["exec_files"].append((name, pe))
        rep["exec_paths"].update(paths)
    metric_lines = [l for l in text.splitlines() if l and not l.startswith("#") and any(t in l.split("{")[0].split(" ")[0]
                                                                                       for t in METRIC_TERMS)]
    help_lines = [l for l in text.splitlines() if l.startswith("# HELP ") or l.startswith("# TYPE ")]
    if metric_lines and (help_lines or any(l.split(" ")[0].startswith("tetragon_") for l in metric_lines)):
        rep["metric_files"].append(name)
        for l in metric_lines:
            series = l.rsplit(" ", 1)[0]
            metric = series.split("{")[0]
            labels = series[len(metric):]
            rep["metrics"][(metric, labels)] += 1


def walk_packages(root, rep, listing):
    for dp, _, files in os.walk(root):
        for fn in sorted(files):
            p = os.path.join(dp, fn)
            rel = os.path.relpath(p, root)
            size = os.path.getsize(p)
            listing.append((rel, size, sha256_file(p)))
            low = fn.lower()
            try:
                if low.endswith((".tar", ".tar.gz", ".tgz")):
                    with tarfile.open(p, "r:*") as tf:
                        for m in tf.getmembers():
                            rep["members"].append((rel, m.name, m.size, m.isfile()))
                            if m.isfile() and m.size <= MAX_MEMBER_BYTES:
                                fobj = tf.extractfile(m)
                                if fobj is not None:
                                    probe_member(f"{rel}::{m.name}", fobj.read(), rep)
                elif low.endswith(".zip"):
                    with zipfile.ZipFile(p) as zf:
                        for zi in zf.infolist():
                            rep["members"].append((rel, zi.filename, zi.file_size, not zi.is_dir()))
                            if not zi.is_dir() and zi.file_size <= MAX_MEMBER_BYTES:
                                probe_member(f"{rel}::{zi.filename}", zf.read(zi), rep)
                elif size <= MAX_MEMBER_BYTES:
                    with open(p, "rb") as f:
                        probe_member(rel, f.read(), rep)
            except (tarfile.TarError, zipfile.BadZipFile, OSError) as exc:
                rep["errors"].append(f"{rel}: {type(exc).__name__}: {exc}")


def main():
    ap = argparse.ArgumentParser(description="Part A stage 0: read-only inventory")
    for k in ("dataset", "results", "key", "schedule", "input", "out"):
        ap.add_argument("--" + k, required=True)
    a = ap.parse_args()
    if os.path.exists(a.out):
        fail(f"{a.out} exists: outputs are never overwritten")
    log = []
    ev_path = os.path.join(a.dataset, "events.jsonl")
    runs_path = os.path.join(a.dataset, "runs.jsonl")
    for name, path in (("events.jsonl", ev_path), ("runs.jsonl", runs_path), ("results.json", a.results),
                       ("schedule.json", a.schedule), ("label key", a.key)):
        check_expected(name, path, log)
    os.makedirs(a.out)

    # ---------------------------------------------------------------- coded dataset and frozen outputs
    S = ["# Part A stage 0: schema inventory (structure only; no values interpreted)\n"]
    summarize_jsonl(ev_path, "events.jsonl", S, ("experiment", "kind", "event_type", "location", "class", "oracle"))
    runs = summarize_jsonl(runs_path, "runs.jsonl", S, ("experiment", "kind", "run", "unit"))
    chain_kp = collections.Counter()
    for r in runs:
        if isinstance(r.get("chain"), dict):
            key_paths(r["chain"], "chain", chain_kp, max_depth=5)
    S.append("\n## runs.jsonl `chain` structure (all runs)\n\n| key path | type | runs |\n|---|---|---|")
    for (p, t), n in sorted(chain_kp.items()):
        S.append(f"| {p} | {t} | {n} |")
    res = json.load(open(a.results))
    S.append("\n## results.json top-level keys\n")
    for k, v in res.items():
        S.append(f"- `{k}`: {type_name(v)}" + (f", {len(v)} entries" if isinstance(v, (list, dict)) else ""))
    if isinstance(res.get("diagnostics"), dict) and res["diagnostics"]:
        first = next(iter(res["diagnostics"].values()))
        S.append("- `diagnostics` per-block fields: " + ", ".join(f"{k} ({type_name(v)})" for k, v in first.items()))
    sched = json.load(open(a.schedule))
    skp = collections.Counter()
    key_paths(sched, "", skp, max_depth=4)
    S.append("\n## schedule.json structure\n\n| key path | type | count |\n|---|---|---|")
    for (p, t), n in sorted(skp.items()):
        S.append(f"| {p} | {t} | {n} |")
    with open(os.path.join(a.out, "schema.md"), "w") as f:
        f.write("\n".join(S) + "\n")

    # ---------------------------------------------------------------- packages
    rep = {"members": [], "exec_files": [], "exec_paths": collections.Counter(), "metric_files": [],
           "metrics": collections.Counter(), "binary": 0, "errors": []}
    listing = []
    walk_packages(a.input, rep, listing)
    with open(os.path.join(a.out, "packages_listing.tsv"), "w") as f:
        f.write("path\tbytes\tsha256\n")
        for rel, size, h in listing:
            f.write(f"{rel}\t{size}\t{h}\n")
    with open(os.path.join(a.out, "archive_members.tsv"), "w") as f:
        f.write("archive\tmember\tbytes\tis_file\n")
        for rel, m, size, isf in rep["members"]:
            f.write(f"{rel}\t{m}\t{size}\t{isf}\n")
    P = ["# Part A stage 0: package inventory\n",
         f"- files under --input: {len(listing)}; archive members: {len(rep['members'])}; "
         f"undecodable (binary) members: {rep['binary']}; read errors: {len(rep['errors'])}",
         f"- files with process_exec records: {len(rep['exec_files'])}; "
         f"process_exec records: {sum(n for _, n in rep['exec_files'])}",
         f"- files with matching metric series: {len(rep['metric_files'])}\n",
         "## Key paths under process_exec (records containing each path)\n",
         "| key path | type | records |", "|---|---|---|"]
    for (p, t), n in sorted(rep["exec_paths"].items()):
        P.append(f"| {p} | {t} | {n} |")
    P += ["\n## Metric series whose name contains " + ", ".join(METRIC_TERMS) + "\n",
          "| metric | labels | occurrences (files x series) |", "|---|---|---|"]
    for (m, lab), n in sorted(rep["metrics"].items()):
        P.append(f"| {m} | {lab or '(none)'} | {n} |")
    P += ["\n## First 40 files with process_exec records\n"] + [f"- {n}: {c}" for n, c in rep["exec_files"][:40]]
    P += ["\n## First 40 metric files\n"] + [f"- {n}" for n in rep["metric_files"][:40]]
    if rep["errors"]:
        P += ["\n## Read errors\n"] + [f"- {e}" for e in rep["errors"]]
    with open(os.path.join(a.out, "packages.md"), "w") as f:
        f.write("\n".join(P) + "\n")

    log.append(f"packages: {len(listing)} files, {len(rep['exec_files'])} with process_exec records, "
               f"{len(rep['metric_files'])} with matching metric series")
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
