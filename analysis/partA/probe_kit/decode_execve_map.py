#!/usr/bin/env python3
"""Decode a probe directory written by process_table_probe.py.  Standard library only.
usage:  python3 -I decode_execve_map.py PROBE_DIR

The map layout is not assumed.  Keys are read as little-endian 32-bit integers; the value is read as: bytes 0-3 PID,
bytes 8-15 start time in ns since boot.  Both readings are checked against the data (see table_vs_proc.py).

Output (stdout):
  keys                    number of entries; PID range; highest five
  records                 exec records of the export by origin (startup scan or kernel programs) and how many of their
                          PIDs are keys of the table
  canary                  a new process started by the probe: distro PID, the PID the sensor reported, and whether
                          that PID is a key
  pre-canary              (only when pre_canary.sh was started before the session) one task that existed before the
                          sensor: its distro PID, the PID of its startup-scan record, the PID of the kernel record
                          made when it replaced its program, whether each is a key, and the time field of its entry
  containerd, ktime0_parents  as before: whether the parents reported with kernel time 0 are keys
"""
import base64, datetime, json, os, sys
from collections import Counter


def dec(x):
    try:
        _n, k, p = base64.b64decode(x).decode().rsplit(":", 2)
        return int(k), int(p)
    except Exception:
        return None


def keyval(k):
    if isinstance(k, int):
        return k
    if isinstance(k, list) and k and all(isinstance(x, str) and x.startswith("0x") for x in k[:4]):
        return int.from_bytes(bytes(int(x, 16) for x in k[:4]), "little")
    if isinstance(k, list) and k and all(isinstance(x, int) for x in k[:4]):
        return int.from_bytes(bytes(k[:4]), "little")
    if isinstance(k, dict):
        for v in k.values():
            r = keyval(v)
            if r is not None:
                return r
    return None


def valtime(v):
    """start time field (s after boot) from a value given as hex strings, or None"""
    try:
        b = bytes(int(x, 16) for x in v[:16])
        return int.from_bytes(b[8:16], "little") / 1e9
    except Exception:
        return None


def utc(s):
    head, _, frac = s.rstrip("Z").partition(".")
    return datetime.datetime.strptime(head, "%Y-%m-%dT%H:%M:%S") + datetime.timedelta(microseconds=int((frac + "000000")[:6]))


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    d = sys.argv[1]
    P = json.load(open(os.path.join(d, "probe.json")))
    raw = json.load(open(os.path.join(d, "execve_map.json")))
    entries = raw if isinstance(raw, list) else raw.get("elements", raw)
    keys, ktime = set(), {}
    for e in entries:
        if not isinstance(e, dict):
            continue
        k = e.get("key"); v = e.get("value")
        if k is None:
            f = e.get("formatted") or {}
            k, v = f.get("key"), f.get("value")
        kv = keyval(k)
        if kv is not None:
            keys.add(kv)
            ktime[kv] = valtime(v) if isinstance(v, list) else None
    print(f"label {P['label']} kernel {P['kernel']} uptime_s {P['uptime_s']} proc entries {P['n_proc_entries']} "
          f"ns_last_pid {P['ns_last_pid']}")
    print(f"keys: {len(keys)} entries" + (f", PID {min(keys)}..{max(keys)}; highest five {sorted(keys)[-5:]}" if keys else ""))
    recs = []
    for ln in open(os.path.join(d, "export.jsonl"), errors="replace"):
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        pr = (r.get("process_exec") or {}).get("process")
        if pr:
            pr["_time"] = r.get("time")
            recs.append(pr)
    scan = {pr["pid"] for pr in recs if "procFS" in (pr.get("flags") or "")}
    kern = {pr["pid"] for pr in recs if "procFS" not in (pr.get("flags") or "")}
    print(f"records: startup scan {len(scan)} distinct PIDs, {len(scan & keys)} are keys; "
          f"kernel programs {len(kern)} distinct PIDs, {len(kern & keys)} are keys")
    can = P["canary"]
    arg = can.get("arg")
    can_d = can["nspid"][0] if can.get("nspid") else can["pid"]
    if not arg:
        print("canary: NOT IDENTIFIABLE (probe made by the first version of the script)")
    else:
        ck = [pr["pid"] for pr in recs if pr.get("arguments") == arg and "procFS" not in (pr.get("flags") or "")]
        can_k = ck[-1] if ck else None
        if can_k is None:
            print(f"canary: distro PID {can_d}; no export record carries its argument {arg} "
                  f"(canary_seen_after_s = {P.get('canary_seen_after_s')}); its kernel PID is unknown")
        else:
            print(f"canary (new process): distro PID {can_d}, sensor PID {can_k}, in keys: {can_k in keys}")
    pc = P.get("pre_canary")
    if P.get("pre_canary_error"):
        print("pre-canary: not triggered:", P["pre_canary_error"])
    if pc and pc.get("file"):
        a, S = pc["file"]["arg"], pc["file"]["pid"]
        sc = [pr["pid"] for pr in recs if "procFS" in (pr.get("flags") or "") and a in (pr.get("arguments") or "")]
        kc = [pr for pr in recs if "procFS" not in (pr.get("flags") or "") and pr.get("arguments") == a]
        s_scan = sc[-1] if sc else None
        k = kc[-1]["pid"] if kc else None
        print(f"pre-canary (existed before the sensor; replaced its program during the probe): distro PID {S}; "
              f"startup-scan record PID {s_scan}; kernel record PID {k}")
        for name, v in (("distro PID", S), ("scan-record PID", s_scan), ("kernel-record PID", k)):
            if v is None:
                print(f"  {name}: no such record")
            else:
                t = ktime.get(v)
                print(f"  {name} {v}: is a key: {v in keys}" + (f"; time field of its entry {t:.2f} s after boot" if v in keys and t is not None else ""))
        if s_scan is not None:
            print(f"  scan-record PID minus distro PID: {s_scan - S}")
        if k is not None:
            print(f"  kernel-record PID minus distro PID: {k - S}")
        st = (pc.get("after") or {}).get("start_ticks")
        if st is not None:
            print(f"  the task started {st / os.sysconf('SC_CLK_TCK'):.2f} s after boot"
                  + (f"; kernel exec record at {(utc(kc[-1]['_time']) - (utc(P['utc']) - datetime.timedelta(seconds=float(P['uptime_s'])))).total_seconds():.2f} s" if kc and kc[-1].get("_time") else ""))
    shim_par = Counter(dec(pr["parent_exec_id"])[1] for pr in recs
                       if "containerd-shim" in (pr.get("binary") or "") and pr.get("parent_exec_id") and dec(pr["parent_exec_id"]))
    ck_kernel = shim_par.most_common(1)[0][0] if shim_par else None
    for c in P["procs"].get("containerd", [])[:3]:
        dp = c["nspid"][0] if c.get("nspid") else c["pid"]
        print(f"containerd: distro PID {dp} (NSpid {c.get('nspid')}) in keys: {dp in keys}; "
              f"kernel PID {ck_kernel} in keys: {ck_kernel in keys if ck_kernel else 'n/a'}")
    k0 = set()
    for pr in recs:
        x = dec(pr["parent_exec_id"]) if pr.get("parent_exec_id") else None
        if x and x[0] == 0:
            k0.add(x[1])
    print(f"ktime0_parents: {len(k0)} distinct parent PIDs, {len(k0 & keys)} are keys")
    if k0:
        print("  parents of time 0 present in the table:", sorted(k0 & keys)[:10])


if __name__ == "__main__":
    main()
