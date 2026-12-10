#!/usr/bin/env python3
"""Read-only check of the process ancestry of witness records in SEALED evidence packages.

usage:  python3 -I check_parent_chain.py SEALED_DIR --csv OUT.csv

SEALED_DIR holds the sealed originals (*.package.tar, including the block-final packages
<block>-final.package.tar). Only the tar files are read; nothing is extracted or modified.
Give --csv a path outside SEALED_DIR. Output holds counts and binary base names only (no node
names, paths, arguments or addresses).

For every witness record of a run package (plan.json) it decodes parent_exec_id
(base64 of node:ktime:pid; the node name is discarded) and walks up to four ancestors through
the full export of the block-final package, matching by host PID and taking the latest record of
that PID not later than the witness record. For each level it reports whether a record exists, the
base name of its binary, its flags, whether its exec_id carries kernel time 0, whether its exec_id
equals the identifier that the child named (level 1 only) and whether its PID namespace is the host's.

Groups: block type (NAT, HV, WSL, SHAM, PID1, LF-*) and run kind (scored S1/S2; other).
"""
import base64
import csv
import io
import json
import os
import sys
import tarfile
from collections import Counter

WITNESS = "/witness"
LEVELS = 4


def dec(x):
    try:
        _n, k, p = base64.b64decode(x).decode().rsplit(":", 2)
        return int(k), int(p)
    except Exception:
        return None


def lines(blob):
    for ln in blob.decode(errors="replace").splitlines():
        if ln.strip():
            try:
                yield json.loads(ln)
            except ValueError:
                continue


def proc_of(r):
    for k, b in r.items():
        if isinstance(b, dict) and "process" in b:
            return k, b, b["process"]
    return None, None, None


def load(path, want):
    with tarfile.open(path) as t:
        return {m.name.lstrip("./"): t.extractfile(m).read() for m in t.getmembers()
                if m.isfile() and m.name.lstrip("./") in want}


def base(b):
    return (b or "").rsplit("/", 1)[-1] or "?"


def group(attempt):
    parts = attempt.split("-")
    kind = "scored" if parts[-1] in ("S1", "S2") and parts[0] != "E3" else "other"
    if parts[0] == "E3":
        typ = "LF-" + parts[2]
    elif parts[0] == "E2":
        typ = parts[2]
    else:
        typ = parts[2]
    return typ, kind


def block_of(attempt):
    return attempt.rsplit("-", 1)[0]


def main():
    a = sys.argv[1:]
    if len(a) < 3 or a[1] != "--csv":
        sys.exit(__doc__)
    root, out = a[0], a[2]
    if os.path.abspath(out).startswith(os.path.abspath(root) + os.sep):
        sys.exit("give --csv a path outside the package directory")
    paths = sorted(os.path.join(d, f) for d, _, fs in os.walk(root) for f in fs if f.endswith(".package.tar"))
    finals, runs = {}, []
    for p in paths:
        name = os.path.basename(p)[:-len(".package.tar")]
        if name.endswith("-final"):
            finals[name[:-len("-final")]] = p
        else:
            runs.append((name, p))
    cnt = Counter()
    for name, p in runs:
        blk = block_of(name)
        m = load(p, ("plan.json", "export_window.jsonl"))
        if "plan.json" not in m or "export_window.jsonl" not in m or blk not in finals:
            continue
        nonces = {e["nonce"] for e in json.loads(m["plan.json"])["events"]}
        fin = load(finals[blk], ("export_final.jsonl",)).get("export_final.jsonl", b"")
        by_pid = {}
        for r in lines(fin):
            k, body, pr = proc_of(r)
            if k != "process_exec" or not pr or pr.get("pid") is None:
                continue
            by_pid.setdefault(pr["pid"], []).append((r.get("time", ""), pr))
        for v in by_pid.values():
            v.sort(key=lambda x: x[0])
        typ, kind = group(name)
        for r in lines(m["export_window.jsonl"]):
            k, body, pr = proc_of(r)
            if k != "process_exec" or not pr or pr.get("binary") != WITNESS:
                continue
            if not any(n in (pr.get("arguments") or "") for n in nonces):
                continue
            has = "with_parent" if "parent" in body else "without_parent"
            d = dec(pr.get("parent_exec_id", "")) if pr.get("parent_exec_id") else None
            tmax, want = r.get("time", ""), pr.get("parent_exec_id")
            cnt[(blk, typ, kind, has, 0, "witness", "", "", "", "", "")] += 1
            pid = d[1] if d else None
            for lvl in range(1, LEVELS + 1):
                if pid is None:
                    break
                cands = [x for x in by_pid.get(pid, []) if x[0] <= tmax]
                if not cands:
                    cnt[(blk, typ, kind, has, lvl, "no_record", "", "", "", "", "")] += 1
                    break
                _t, q = cands[-1]
                dq = dec(q.get("exec_id", "")) if q.get("exec_id") else None
                ns = (q.get("ns") or {}).get("pid", {})
                cnt[(blk, typ, kind, has, lvl, "record", base(q.get("binary")), q.get("flags", ""),
                     "ktime0" if dq and dq[0] == 0 else "ktime>0",
                     ("exact" if q.get("exec_id") == want else "other") if lvl == 1 else "",
                     {True: "host", False: "nested"}.get(ns.get("is_host"), "?"))] += 1
                nxt = dec(q.get("parent_exec_id", "")) if q.get("parent_exec_id") else None
                pid = nxt[1] if nxt else None
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["block", "block_type", "run_kind", "witness_parent", "level", "status", "binary", "flags",
                    "exec_id_ktime", "level1_identifier_match", "pid_namespace", "count"])
        for key in sorted(cnt):
            w.writerow(list(key) + [cnt[key]])
    tot = Counter()
    for (blk, typ, kind, has, lvl, status, *_r), n in cnt.items():
        if status == "witness":
            tot[(typ, kind, has)] += n
    for k in sorted(tot):
        print(*k, tot[k])
    print("wrote", out)


if __name__ == "__main__":
    main()
