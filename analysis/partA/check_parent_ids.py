#!/usr/bin/env python3
"""Read-only check of parent execution identifiers in evidence packages (standard library only).

usage:  python3 -I check_parent_ids.py PACKAGE_DIR [--csv OUT.csv]

PACKAGE_DIR holds *.tar evidence packages (sealed originals, *.package.tar, or filtered release
copies, *.release.tar). The script only reads the tar files; it never extracts or modifies them.
It writes nothing except the optional --csv file (give a path outside PACKAGE_DIR).

For every run package (one with plan.json) it takes the witness records of export_window.jsonl
that carry a nonce of the plan, and splits them into records with and without a parent object.
For records WITHOUT a parent object it decodes parent_exec_id (base64 of node:ktime:pid; the node
name is discarded and never printed) and reports:
  ktime0         parent_exec_id encodes kernel time 0 (the sensor's kernel program did not find the parent)
  exact_window   a record with exactly that exec_id exists in export_window.jsonl of the same package
  exact_final    ... exists only in the block-final export (export_final.jsonl) of the same batch
  same_pid_other a record with that host PID but a different exec_id exists in the package
  cpid_only      the PID equals the container-namespace PID of some record and no host PID
  none           none of the above
Block-final packages (no plan.json) are used only as an extra lookup index for their batch.
"""
import base64
import csv
import io
import json
import os
import sys
import tarfile
from collections import Counter, defaultdict

WITNESS = "/witness"


def dec(x):
    try:
        _node, k, p = base64.b64decode(x).decode().rsplit(":", 2)
        return int(k), int(p)
    except Exception:
        return None


def records(blob):
    for line in blob.decode(errors="replace").splitlines():
        if line.strip():
            try:
                yield json.loads(line)
            except ValueError:
                continue


def proc_of(r):
    for k, body in r.items():
        if isinstance(body, dict) and "process" in body:
            return k, body, body["process"]
    return None, None, None


def load(path):
    with tarfile.open(path) as t:
        return {m.name[2:] if m.name.startswith("./") else m.name: t.extractfile(m).read()
                for m in t.getmembers() if m.isfile() and m.name.lstrip("./") in
                ("plan.json", "export_window.jsonl", "export_final.jsonl")}


def index(blob):
    ex, hp, cp = set(), defaultdict(set), set()
    for r in records(blob or b""):
        _k, _b, p = proc_of(r)
        if not p:
            continue
        if p.get("exec_id"):
            ex.add(p["exec_id"])
            if p.get("pid") is not None:
                hp[p["pid"]].add(p["exec_id"])
        c = (p.get("pod") or {}).get("container", {}).get("pid")
        if c is not None:
            cp.add(c)
    return ex, hp, cp


def main():
    args = sys.argv[1:]
    if not args or args[0].startswith("-"):
        sys.exit(__doc__)
    root, out_csv = args[0], None
    if "--csv" in args:
        out_csv = args[args.index("--csv") + 1]
        if os.path.abspath(out_csv).startswith(os.path.abspath(root) + os.sep):
            sys.exit("give --csv a path outside the package directory")
    paths = sorted(os.path.join(d, f) for d, _, fs in os.walk(root) for f in fs if f.endswith(".tar"))
    rows = []
    for path in paths:
        try:
            m = load(path)
        except Exception as e:
            print("skip", os.path.basename(path), type(e).__name__)
            continue
        if "plan.json" not in m or "export_window.jsonl" not in m:
            continue                                   # block-final package: not analysed on its own
        plan = json.loads(m["plan.json"])
        nonces = {e["nonce"] for e in plan["events"]}
        wex, whp, wcp = index(m["export_window.jsonl"])
        fex, _fhp, _fcp = index(m.get("export_final.jsonl"))
        c = Counter()
        for r in records(m["export_window.jsonl"]):
            key, body, p = proc_of(r)
            if key != "process_exec" or not p or p.get("binary") != WITNESS:
                continue
            if not any(n in (p.get("arguments") or "") for n in nonces):
                continue
            has_parent = ("parent" in body) or bool(r.get("process_exec", {}).get("parent_present"))
            g = "with_parent" if has_parent else "without_parent"
            c[g] += 1
            d = dec(p.get("parent_exec_id", "")) if p.get("parent_exec_id") else None
            if d is None:
                c[g + ":no_parent_exec_id"] += 1
                continue
            k, pid = d
            if k == 0:
                c[g + ":ktime0"] += 1
            if p["parent_exec_id"] in wex:
                c[g + ":exact_window"] += 1
            elif p["parent_exec_id"] in fex:
                c[g + ":exact_final"] += 1
            if any(e != p["parent_exec_id"] for e in whp.get(pid, ())):
                c[g + ":same_pid_other"] += 1
            if pid in wcp and pid not in whp:
                c[g + ":cpid_only"] += 1
        rows.append({"package": os.path.basename(path), "attempt": plan.get("attempt_id", ""), **c})
    keys = ["package", "attempt"] + sorted({k for r in rows for k in r} - {"package", "attempt"})
    tot = Counter()
    for r in rows:
        for k, v in r.items():
            if k not in ("package", "attempt"):
                tot[k] += v
    print("packages analysed:", len(rows))
    for k in sorted(tot):
        print(f"{k:34s} {tot[k]}")
    if out_csv:
        with open(out_csv, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=keys)
            w.writeheader()
            for r in rows:
                w.writerow({k: r.get(k, 0) for k in keys})
        print("wrote", out_csv)


if __name__ == "__main__":
    main()
