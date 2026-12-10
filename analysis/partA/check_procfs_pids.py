#!/usr/bin/env python3
"""Read-only test of one explanation for the missing parent entries: the sensor's startup scan writes
process-table entries under the PIDs shown in the agent's /proc, whereas the kernel program looks processes
up by the thread-group ID of the initial PID namespace.  If the node ran one PID-namespace level below the
initial one, scanned entries would then not be found by the kernel program.  Standard library only.

usage:  python3 -I check_procfs_pids.py SEALED_DIR --csv OUT.csv [--roots BLOCK_REGEX]

SEALED_DIR holds *.package.tar (sealed originals; the filtered copies lack the non-witness records needed).
Per block it unions the records of export_window.jsonl (run packages) and export_final.jsonl (block-final
package) and reports, separately for records flagged procFS (startup scan) and all others (kernel program):
  n_procfs, n_kernel                   record counts
  procfs_pid_{min,med,max}, kernel_pid_{min,med,max}
  parent_pids                          distinct parent PIDs named by kernel-program records
  parents_in_procfs_pids               of these, how many equal the PID of some procFS record
  parents_in_kernel_pids               of these, how many equal the PID of some kernel-program record
  containerd_pids_procfs               PIDs of procFS records whose binary is containerd
  shim_parent_pids                     distinct parent PIDs of containerd-shim records
  containerd_is_shim_parent            1 if a procFS containerd PID equals a shim parent PID
--roots REGEX  additionally prints, for blocks whose name matches, every parent PID named by containerd-shim and
               runc records (kernel numbering), how many such records name it, and the binaries of the procFS
               (scan) and kernel records that carry that PID.
Group (FAIL = witness records without the parent object, WORK = with) is derived from the witness records.
Nothing is extracted or modified; node names inside identifiers are not printed.
"""
import base64
import csv
import json
import os
import re
import statistics
import sys
import tarfile
from collections import defaultdict

WITNESS = "/witness"


def dec(x):
    try:
        _n, k, p = base64.b64decode(x).decode().rsplit(":", 2)
        return int(k), int(p)
    except Exception:
        return None


def recs(blob):
    for line in (blob or b"").decode(errors="replace").splitlines():
        if line.strip():
            try:
                yield json.loads(line)
            except ValueError:
                pass


def read(path):
    want = ("plan.json", "export_window.jsonl", "export_final.jsonl")
    with tarfile.open(path) as t:
        return {m.name.lstrip("./"): t.extractfile(m).read() for m in t.getmembers()
                if m.isfile() and m.name.lstrip("./") in want}


def stats(v):
    return (min(v), int(statistics.median(v)), max(v)) if v else ("", "", "")


def main():
    a = sys.argv[1:]
    if len(a) not in (3, 5) or a[1] != "--csv" or (len(a) == 5 and a[3] != "--roots"):
        sys.exit(__doc__)
    root, out = a[0], a[2]
    roots_rx = re.compile(a[4]) if len(a) == 5 else None
    if os.path.abspath(out).startswith(os.path.abspath(root) + os.sep):
        sys.exit("give --csv a path outside the package directory")
    paths = sorted(os.path.join(d, f) for d, _, fs in os.walk(root) for f in fs if f.endswith(".package.tar"))
    blk = defaultdict(lambda: {"rec": {}, "w": 0, "wo": 0})
    for p in paths:
        name = os.path.basename(p)[:-len(".package.tar")]
        isfinal = name.endswith("-final")
        block = name[:-6] if isfinal else name.rsplit("-", 1)[0]
        try:
            m = read(p)
        except Exception as e:
            print("skip", name, type(e).__name__)
            continue
        B = blk[block]
        nonces = {e["nonce"] for e in json.loads(m["plan.json"])["events"]} if "plan.json" in m else set()
        for fn in ("export_window.jsonl", "export_final.jsonl"):
            for r in recs(m.get(fn)):
                body = r.get("process_exec")
                if not isinstance(body, dict) or not isinstance(body.get("process"), dict):
                    continue
                pr = body["process"]
                if fn == "export_window.jsonl" and pr.get("binary") == WITNESS and any(
                        n in (pr.get("arguments") or "") for n in nonces):
                    if "parent" in body or body.get("parent_present"):
                        B["w"] += 1
                    else:
                        B["wo"] += 1
                key = pr.get("exec_id") or id(r)
                B["rec"][key] = (pr.get("binary") or "", pr.get("pid"), "procFS" in (pr.get("flags") or ""),
                                 dec(pr.get("parent_exec_id", "")) if pr.get("parent_exec_id") else None)
    rows = []
    for b in sorted(blk):
        B = blk[b]
        grp = "WORK" if B["wo"] == 0 and B["w"] else "FAIL" if B["w"] == 0 and B["wo"] else "MIXED"
        proc = [(bi, pid) for bi, pid, pf, _ in B["rec"].values() if pf and pid is not None]
        kern = [(bi, pid, par) for bi, pid, pf, par in B["rec"].values() if not pf and pid is not None]
        ppids = {par[1] for _, _, par in kern if par}
        pp, kp = {pid for _, pid in proc}, {pid for _, pid, _ in kern}
        cont = sorted({pid for bi, pid in proc if os.path.basename(bi) == "containerd"})
        shim_par = sorted({par[1] for bi, _, par in kern if par and "containerd-shim" in bi})
        s1, s2 = stats([pid for _, pid in proc]), stats([pid for _, pid, _ in kern])
        rows.append({"block": b, "group": grp, "n_procfs": len(proc), "n_kernel": len(kern),
                     "procfs_pid_min": s1[0], "procfs_pid_med": s1[1], "procfs_pid_max": s1[2],
                     "kernel_pid_min": s2[0], "kernel_pid_med": s2[1], "kernel_pid_max": s2[2],
                     "parent_pids": len(ppids), "parents_in_procfs_pids": len(ppids & pp),
                     "parents_in_kernel_pids": len(ppids & kp),
                     "containerd_pids_procfs": " ".join(map(str, cont)),
                     "shim_parent_pids": " ".join(map(str, shim_par[:8])),
                     "containerd_is_shim_parent": int(bool(set(cont) & set(shim_par)))})
    if roots_rx:
        for b in sorted(blk):
            if not roots_rx.search(b):
                continue
            recs_ = blk[b]["rec"].values()
            scan = defaultdict(set)
            kern = defaultdict(set)
            for bi, pid, pf, _ in recs_:
                (scan if pf else kern)[pid].add(os.path.basename(bi))
            cnt = defaultdict(int)
            for bi, pid, pf, par in recs_:
                if not pf and par and ("containerd-shim" in bi or os.path.basename(bi) == "runc"):
                    cnt[par[1]] += 1
            print(f"== {b}: parent PIDs of shim/runc records (count; scan binary; kernel binary with that PID)")
            for pp_, n in sorted(cnt.items())[:12]:
                print(f"   {pp_:>7} x{n:<4} scan={','.join(sorted(scan.get(pp_, []))) or '-':22s} kernel={','.join(sorted(kern.get(pp_, []))) or '-'}")
            print("   scan containerd/dockerd/kubelet/systemd PIDs:",
                  {os.path.basename(bi): sorted(pid for bi2, pid in proc if bi2 == bi)[:4]
                   for bi in {x for x, _ in proc} if os.path.basename(bi) in ('containerd', 'dockerd', 'kubelet', 'systemd')}
                  if False else sorted({(os.path.basename(bi), pid) for bi, pid, pf, _ in recs_ if pf and os.path.basename(bi) in ('containerd', 'dockerd', 'kubelet', 'systemd')})[:10])
    cols = list(rows[0]) if rows else []
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print(f"{'block':12s} {'grp':5s} procfs kernel  procfs_pid(min/med/max)  kernel_pid(min/med/max)  par_in_procfs/par  containerd=shim_parent")
    for r in rows:
        print(f"{r['block']:12s} {r['group']:5s} {r['n_procfs']:6d} {r['n_kernel']:6d}  "
              f"{r['procfs_pid_min']}/{r['procfs_pid_med']}/{r['procfs_pid_max']}  "
              f"{r['kernel_pid_min']}/{r['kernel_pid_med']}/{r['kernel_pid_max']}  "
              f"{r['parents_in_procfs_pids']}/{r['parent_pids']}  {r['containerd_is_shim_parent']}")
    print("wrote", out)


if __name__ == "__main__":
    main()
