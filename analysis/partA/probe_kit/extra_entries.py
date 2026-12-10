#!/usr/bin/env python3
"""List the table entries that are NOT startup-scan PIDs, with what is known about each.   usage: python3 -I extra_entries.py PROBE_DIR"""
import base64, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from decode_execve_map import keyval, valtime, dec

d = sys.argv[1]
raw = json.load(open(os.path.join(d, "execve_map.json")))
ents = raw if isinstance(raw, list) else raw.get("elements", raw)
tab = {}
for e in ents:
    if not isinstance(e, dict):
        continue
    k, v = e.get("key"), e.get("value")
    if k is None:
        f = e.get("formatted") or {}
        k, v = f.get("key"), f.get("value")
    kv = keyval(k)
    if kv is not None:
        tab[kv] = valtime(v) if isinstance(v, list) else None
recs = []
for ln in open(os.path.join(d, "export.jsonl"), errors="replace"):
    try:
        r = json.loads(ln)
    except ValueError:
        continue
    pr = (r.get("process_exec") or {}).get("process")
    if pr:
        recs.append(pr)
scan = {p["pid"] for p in recs if "procFS" in (p.get("flags") or "")}
kern = {}
for p in recs:
    if "procFS" not in (p.get("flags") or ""):
        kern.setdefault(p["pid"], p.get("binary"))
parent = {}
for p in recs:
    x = dec(p["parent_exec_id"]) if p.get("parent_exec_id") else None
    if x and x[1] != 0:
        parent.setdefault(x[1], 0); parent[x[1]] += 1
pl = {p["pid"]: p for p in json.load(open(os.path.join(d, "proc_list.json")))}
clk = os.sysconf("SC_CLK_TCK")
extra = sorted(k for k in tab if k not in scan)
print(f"{os.path.basename(d.rstrip('/'))}: {len(tab)} entries, {len(scan)} scan PIDs, {len(extra)} entries that are not scan PIDs")
for k in extra:
    lp = pl.get(k)
    live = (f"live host PID {k}: {lp.get('comm')} NSpid {lp.get('nspid')} started {lp['start_ticks']/clk:.1f} s" if lp and "start_ticks" in lp
            else "no live process with this host PID")
    t = tab[k]
    print(f"  key {k}: table time {t if t is None else round(t, 2)}; kernel exec record with this PID: {kern.get(k, 'none')}; "
          f"named as parent in {parent.get(k, 0)} records; {live}")
