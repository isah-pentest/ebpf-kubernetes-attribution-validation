#!/usr/bin/env python3
"""Compare the sensor's process table (execve_map dump) with the processes alive at the time of the dump.
usage: python3 -I table_vs_proc.py PROBE_DIR [--tol 0.25]
Reads probe.json, execve_map.json, proc_list.json, export.jsonl.  Standard library only.
Value layout read, and checked against the data: bytes 0-3 = PID (must equal the key), bytes 8-15 = start time (ns since boot)."""
import datetime, json, os, sys

def hexbytes(a):
    return bytes(int(x, 16) for x in a)

def parse_utc(s):
    head, _, frac = s.rstrip("Z").partition(".")
    return datetime.datetime.strptime(head, "%Y-%m-%dT%H:%M:%S") + datetime.timedelta(microseconds=int((frac + "000000")[:6]))

def main():
    d = sys.argv[1]
    tol = float(sys.argv[sys.argv.index("--tol") + 1]) if "--tol" in sys.argv else 0.25
    P = json.load(open(os.path.join(d, "probe.json")))
    raw = json.load(open(os.path.join(d, "execve_map.json")))
    ents = raw if isinstance(raw, list) else raw.get("elements", raw)
    rows = []
    for e in ents:
        k, v = e.get("key"), e.get("value")
        if k is None:
            f = e.get("formatted") or {}
            k, v = f.get("key"), f.get("value")
        if isinstance(k, list) and isinstance(v, list) and len(v) >= 16:
            kb, vb = hexbytes(k), hexbytes(v)
            rows.append((int.from_bytes(kb[:4], "little"), int.from_bytes(vb[:4], "little"),
                         int.from_bytes(vb[8:16], "little") / 1e9))
    if not rows:
        sys.exit("no readable entries (keys/values are not byte arrays)")
    print(f"label {P['label']}  uptime_s {P['uptime_s']}  table entries {len(rows)}")
    same = sum(1 for r in rows if r[0] == r[1])
    print(f"value starts with the key PID in {same} of {len(rows)} entries; start times {min(r[2] for r in rows):.1f}..{max(r[2] for r in rows):.1f} s after boot")
    pl = json.load(open(os.path.join(d, "proc_list.json")))
    clk = os.sysconf("SC_CLK_TCK")
    live = [(p["pid"], p.get("comm", ""), p["start_ticks"] / clk) for p in pl if "start_ticks" in p]
    cand = sorted((abs(lt - r[2]), i, j) for i, (_, _, lt) in enumerate(live) for j, r in enumerate(rows) if abs(lt - r[2]) <= tol)
    used_l, used_e, pair = set(), set(), []
    for diff, i, j in cand:
        if i not in used_l and j not in used_e:
            used_l.add(i); used_e.add(j); pair.append((i, j, diff))
    print(f"live processes {len(live)}; entries matched to a live process by start time (tolerance {tol} s): {len(pair)} of {len(rows)}")
    if pair:
        dl = sorted({rows[j][0] - live[i][0] for i, j, _ in pair})
        print(f"  key minus distro PID over matched pairs: min {dl[0]}, max {dl[-1]}, {len(dl)} distinct values")
    tmax = max(r[2] for r in rows)
    later = [x for x in live if x[2] > tmax + tol]
    print(f"newest table entry started {tmax:.2f} s after boot; live processes that started later: {len(later)}")
    for pid, comm, st in sorted(later, key=lambda x: x[2])[:12]:
        print(f"   distro PID {pid:6d} {comm:16s} started {st:8.2f} s")
    c = next((x for x in live if x[0] == P["canary"]["pid"]), None)
    if c:
        print(f"canary: started {c[2]:.2f} s after boot; later than the newest table entry by {c[2]-tmax:.2f} s; matched={any(live[i][0]==c[0] for i,_,_ in pair)}")
    print("start-time windows (live processes / of which matched to a table entry):")
    m = {live[i][0] for i, _, _ in pair}
    win = {}
    for pid, _, st in live:
        w = int(st // 10) * 10
        a, b = win.get(w, (0, 0)); win[w] = (a + 1, b + (pid in m))
    print("  " + "  ".join(f"[{w},{w+10}):{a}/{b}" for w, (a, b) in sorted(win.items())))
    boot = parse_utc(P["utc"]) - datetime.timedelta(seconds=float(P["uptime_s"]))
    ts = []
    for ln in open(os.path.join(d, "export.jsonl"), errors="replace"):
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        pr = (r.get("process_exec") or {}).get("process")
        if pr and "procFS" not in (pr.get("flags") or "") and r.get("time"):
            ts.append((parse_utc(r["time"]) - boot).total_seconds())
    if ts:
        print(f"export: {len(ts)} exec records from the kernel programs, first at about {min(ts):.1f} s after boot, last {max(ts):.1f} s")

main()
