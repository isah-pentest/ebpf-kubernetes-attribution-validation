#!/usr/bin/env python3
"""Of the kernel-recorded PIDs whose process is still alive at the dump (host PID in proc_list.json), how many are keys?
Valid only where the sensor PID equals the host PID (canary difference 0).   usage: python3 -I alive_keys.py PROBE_DIR [PROBE_DIR ...]"""
import json, os, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from decode_execve_map import keyval

for d in sys.argv[1:]:
    raw = json.load(open(os.path.join(d, "execve_map.json")))
    ents = raw if isinstance(raw, list) else raw.get("elements", raw)
    keys = set()
    for e in ents:
        if isinstance(e, dict):
            k = e.get("key") if e.get("key") is not None else (e.get("formatted") or {}).get("key")
            kv = keyval(k)
            if kv is not None:
                keys.add(kv)
    kern = {}
    for ln in open(os.path.join(d, "export.jsonl"), errors="replace"):
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        p = (r.get("process_exec") or {}).get("process")
        if p and "procFS" not in (p.get("flags") or ""):
            kern[p["pid"]] = p.get("binary") or "?"
    live = {p["pid"] for p in json.load(open(os.path.join(d, "proc_list.json")))}
    alive = sorted(k for k in kern if k in live)
    yes = [k for k in alive if k in keys]
    no = [k for k in alive if k not in keys]
    print(f"{os.path.basename(d.rstrip('/'))}: kernel-recorded PIDs {len(kern)}; alive at the dump {len(alive)}; of these keys {len(yes)}, not keys {len(no)}")
    print("   alive and not keys, by program:", dict(Counter(os.path.basename(kern[k]) for k in no).most_common(8)))
