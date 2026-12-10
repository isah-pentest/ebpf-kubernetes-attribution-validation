#!/usr/bin/env python3
"""Read-only check of the host-namespace PID of witness records against the PID read by the controller inside
the hosting environment.  Standard library only.  Needs no sealed original: the filtered copies hold truth.jsonl
(unchanged) and the witness records with their PIDs.

usage:  python3 -I wsl_pid_offset.py PACKAGE_DIR --out OUT_DIR

PACKAGE_DIR   *.release.tar (filtered copies) or *.package.tar (sealed originals); tar files are only read.
OUT_DIR       must be outside PACKAGE_DIR; receives pid_offset_events.csv and pid_offset_blocks.csv.

For every event of the PID-validation subset (truth.jsonl: oracle.found, oracle.nspid) it matches the witness
record by nonce and reports
  delta = process.pid (sensor, kernel numbering) - oracle.nspid[0] (PID in the controller's PID namespace)
  inner_ok = oracle.nspid[-1] == process.pod.container.pid  (container-namespace PID, already scored)
Where the controller runs in the kernel's initial namespace (frx-native, frx-hv, sham) delta must be 0; this is the
control.  Where it runs one level down (WSL2, PID+1 controller outside, so 0) delta is the offset between the two
numberings.  The check measures the offset; it does not validate the host-namespace PID, because no reference
value from the initial namespace exists in WSL2.
Per block: n, delta min / median / max, number of distinct deltas, and whether delta is constant.
"""
import csv, json, os, re, statistics, sys, tarfile
from collections import defaultdict

WITNESS = "/witness"


def lines(blob):
    for ln in (blob or b"").decode(errors="replace").splitlines():
        if ln.strip():
            try:
                yield json.loads(ln)
            except ValueError:
                pass


def read(path):
    want = ("plan.json", "truth.jsonl", "export_window.jsonl")
    with tarfile.open(path) as t:
        return {m.name.lstrip("./"): t.extractfile(m).read() for m in t.getmembers()
                if m.isfile() and m.name.lstrip("./") in want}


def get(d, dotted):
    for p in dotted.split("."):
        if not isinstance(d, dict) or p not in d:
            return None
        d = d[p]
    return d


def main():
    a = sys.argv[1:]
    if len(a) != 3 or a[1] != "--out":
        sys.exit(__doc__)
    root, out = a[0], a[2]
    if os.path.abspath(out).startswith(os.path.abspath(root) + os.sep):
        sys.exit("give --out a path outside the package directory")
    os.makedirs(out, exist_ok=True)
    pk = sorted(os.path.join(d, f) for d, _, fs in os.walk(root) for f in fs
                if f.endswith((".package.tar", ".release.tar")))
    rows, blocks = [], defaultdict(list)
    for p in pk:
        name = re.sub(r"\.(package|release)\.tar$", "", os.path.basename(p))
        if name.endswith("-final"):
            continue
        block, run = name.rsplit("-", 1)
        if run not in ("S1", "S2"):          # scored runs only
            continue
        try:
            m = read(p)
        except Exception as e:
            print("skip", name, type(e).__name__)
            continue
        truth = {t["nonce"]: t for t in lines(m.get("truth.jsonl")) if t.get("nonce")}
        for r in lines(m.get("export_window.jsonl")):
            body = r.get("process_exec")
            pr = (body or {}).get("process") if isinstance(body, dict) else None
            if not pr or pr.get("binary") != WITNESS:
                continue
            for n, t in truth.items():
                o = t.get("oracle") or {}
                if n in (pr.get("arguments") or "") and o.get("found") and o.get("nspid"):
                    pid = pr.get("pid")
                    cpid = get(pr, "pod.container.pid")
                    delta = pid - o["nspid"][0] if isinstance(pid, int) else None
                    rows.append({"block": block, "run": run, "nonce": n, "location": t.get("location"),
                                 "event_type": t.get("event_type"), "sensor_pid": pid,
                                 "oracle_nspid": " ".join(map(str, o["nspid"])), "oracle_depth": len(o["nspid"]) - 1,
                                 "delta": delta,
                                 "inner_ok": int(isinstance(cpid, int) and o["nspid"][-1] == cpid)})
                    if delta is not None:
                        blocks[block].append(delta)
                    break
    with open(os.path.join(out, "pid_offset_events.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["block"])
        w.writeheader()
        w.writerows(rows)
    summ = []
    for b in sorted(blocks):
        d = blocks[b]
        summ.append({"block": b, "n": len(d), "delta_min": min(d), "delta_median": int(statistics.median(d)),
                     "delta_max": max(d), "distinct_deltas": len(set(d)), "constant": int(len(set(d)) == 1)})
    with open(os.path.join(out, "pid_offset_blocks.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["block", "n", "delta_min", "delta_median", "delta_max",
                                          "distinct_deltas", "constant"])
        w.writeheader()
        w.writerows(summ)
    print(f"{len(rows)} PID-validation events in {len(summ)} blocks")
    for s in summ:
        print("  {block:16s} n={n:<4d} delta {delta_min}..{delta_median}..{delta_max}  distinct={distinct_deltas}".format(**s))


if __name__ == "__main__":
    main()
