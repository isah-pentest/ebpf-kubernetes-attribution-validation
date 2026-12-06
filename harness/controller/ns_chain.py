#!/usr/bin/env python3
"""Namespace chains of the E2 processes (manual v2.3, Q7 and confound 13). Standard library only.
Run with sudo in the arm while the qualification cluster is up.

  ns_chain.py [--expect unwrapped|sham|pid1] [--out FILE]

Finds containerd, the kind node's init, the Tetragon agent and the target trigger by scanning
/proc of the initial PID namespace, and records for each: NSpid chain, depth (PID-namespace
levels below the initial namespace), PID- and mount-namespace inodes. With --expect it checks:
  unwrapped  containerd depth 0 and in the host mount namespace
  sham       containerd depth 0, in a mount namespace different from the host's
  pid1       containerd depth 1 (one added level) and a different mount namespace
and, for every condition, node init = containerd depth + 1, Tetragon agent = node depth + 1,
trigger = node depth + 1 (the node's own containerd, inside the node, is not the runtime under test) (so sham leaves the chains of all four unchanged and pid1 adds
exactly one level to all four).
"""
import argparse
import json
import os
import sys

INITIAL_PID_NS = "pid:[4026531836]"


def read(pid, name):
    try:
        with open(f"/proc/{pid}/{name}", "rb") as f:
            return f.read()
    except OSError:
        return b""


def info(pid):
    st = read(pid, "status").decode(errors="replace")
    nspid = next((l.split()[1:] for l in st.splitlines() if l.startswith("NSpid:")), [])
    ns = {}
    for n in ("pid", "mnt"):
        try:
            ns[n] = os.readlink(f"/proc/{pid}/ns/{n}")
        except OSError:
            ns[n] = None
    return {"pid": int(pid), "nspid": [int(x) for x in nspid], "depth": len(nspid) - 1,
            "pid_ns": ns["pid"], "mnt_ns": ns["mnt"]}


def find():
    found = {"containerd": [], "dockerd": [], "node_init": [], "tetragon": [], "trigger": []}
    for pid in filter(str.isdigit, os.listdir("/proc")):
        argv = read(pid, "cmdline").split(b"\0")
        exe0 = argv[0].decode(errors="replace") if argv else ""
        comm = read(pid, "comm").decode(errors="replace").strip()
        if comm == "containerd" and exe0.endswith("containerd"):
            found["containerd"].append(info(pid))
        elif comm == "dockerd":
            found["dockerd"].append(info(pid))
        elif exe0 == "/sbin/init":
            i = info(pid)
            if i["depth"] >= 1 and i["nspid"][-1] == 1:
                found["node_init"].append(i)
        elif comm == "tetragon":
            found["tetragon"].append(info(pid))
        elif exe0 == "/trigger":
            found["trigger"].append(info(pid))
    return found


def check(found, expect, host_mnt):
    """The kind node runs its own containerd inside the node; the runtime under test is the
    containerd outside the node's PID namespace. The Tetragon agent runs in its own pod PID
    namespace (not hostPID), one level below the node, like the triggers."""
    out = []
    def one(k):
        return found[k][0] if len(found[k]) >= 1 else None
    n = one("node_init")
    outer = [x for x in found["containerd"] if not n or x["pid_ns"] != n["pid_ns"]]
    c, t = (outer[0] if outer else None), one("tetragon")
    trig = found["trigger"]
    want_c = 1 if expect == "pid1" else 0
    out.append(("runtime containerd (outside the node) present, exactly one", len(outer) == 1))
    if c:
        out.append((f"containerd depth == {want_c}", c["depth"] == want_c))
        out.append(("containerd mount ns " + ("== host" if expect == "unwrapped" else "!= host"),
                    (c["mnt_ns"] == host_mnt) == (expect == "unwrapped")))
    dk = found.get("dockerd", [])
    if c:
        out.append(("dockerd (exactly one) shares containerd's PID and mount namespaces",
                    len(dk) == 1 and dk[0]["pid_ns"] == c["pid_ns"] and dk[0]["mnt_ns"] == c["mnt_ns"]))
    if c and n:
        out.append(("node init depth == containerd depth + 1", n["depth"] == c["depth"] + 1))
    if n and t:
        out.append(("tetragon depth == node depth + 1 (agent pod)", t["depth"] == n["depth"] + 1))
    if n and trig:
        out.append(("every trigger depth == node depth + 1", all(x["depth"] == n["depth"] + 1 for x in trig)))
    out.append(("node, tetragon and >= 3 triggers found", bool(n and t and len(trig) >= 3)))
    return out


def main():
    ap = argparse.ArgumentParser(description="namespace chains for E2 (Q7)")
    ap.add_argument("--expect", choices=("unwrapped", "sham", "pid1"))
    ap.add_argument("--out")
    ap.add_argument("--from-file", help="re-evaluate a saved record instead of scanning /proc")
    a = ap.parse_args()
    if a.from_file:
        rec = json.load(open(a.from_file))
        res = check(rec["processes"], a.expect, rec["host_mnt_ns"])
        for k, v in res:
            print(("PASS " if v else "FAIL ") + k)
        ok = all(v for _, v in res) and rec["vantage_pid_ns"] == INITIAL_PID_NS
        print("Q7 chain check (re-evaluated):", "PASS" if ok else "FAIL")
        return 0 if ok else 1
    if os.geteuid() != 0:
        sys.exit("run with sudo")
    vantage = os.readlink("/proc/self/ns/pid")
    found = find()
    host_mnt = os.readlink("/proc/1/ns/mnt")
    rec = {"vantage_pid_ns": vantage, "host_mnt_ns": host_mnt, "processes": found}
    ok = True
    if a.expect:
        res = check(found, a.expect, host_mnt)
        rec["expect"] = a.expect
        rec["checks"] = [{"check": k, "pass": v} for k, v in res]
        ok = all(v for _, v in res) and vantage == INITIAL_PID_NS
    txt = json.dumps(rec, indent=1, sort_keys=True)
    if a.out:
        with open(a.out, "w") as f:
            f.write(txt + "\n")
    for k in ("containerd", "dockerd", "node_init", "tetragon", "trigger"):
        for i in found[k]:
            print(f"{k:11} pid {i['pid']:>7} depth {i['depth']} NSpid {i['nspid']} {i['pid_ns']} {i['mnt_ns']}")
    for c in rec.get("checks", []):
        print(("PASS " if c["pass"] else "FAIL ") + c["check"])
    if a.expect:
        print("Q7 chain check:", "PASS" if ok else "FAIL", "(vantage " + vantage + ")")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
