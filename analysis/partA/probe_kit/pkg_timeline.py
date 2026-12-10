#!/usr/bin/env python3
"""Walk the dpkg log backwards from now and report where the installed-package
hash equals the frozen value.  Read-only.
usage: python3 -I pkg_timeline.py CHANGES.txt FROZEN_PREFIX
CHANGES.txt = lines of /var/log/dpkg.log with action install/upgrade/remove/purge
The hash is the one used by session_gate.sh:
  dpkg-query -W -f='${Package}\t${Version}\t${Architecture}\n' | sort | sha256sum
"""
import hashlib, subprocess, sys

def gate_hash(rows):
    text = "".join(f"{p}\t{v}\t{a}\n" for (p, a), v in rows.items())
    s = subprocess.run(["sort"], input=text, capture_output=True, text=True, check=True).stdout
    return hashlib.sha256(s.encode()).hexdigest()

def main():
    changes_file, want = sys.argv[1], sys.argv[2].lower()
    out = subprocess.run(["dpkg-query", "-W", "-f=${Package}\t${Version}\t${Architecture}\n"],
                         capture_output=True, text=True, check=True).stdout
    rows = {}
    for line in out.splitlines():
        p, v, a = line.split("\t")
        rows[(p, a)] = v
    ch = [l.split() for l in open(changes_file) if l.strip()]
    ch.sort(key=lambda f: (f[0], f[1]))
    print(f"changes read: {len(ch)}; frozen prefix: {want}")
    h = gate_hash(rows)
    print(f"now                      {h[:12]}{'  <-- MATCH' if h.startswith(want) else ''}")
    unhandled = 0
    for f in reversed(ch):
        d, t, act, pa = f[0], f[1], f[2], f[3]
        p, _, a = pa.partition(":")
        if act == "install":
            rows.pop((p, a), None)
        elif act == "upgrade":
            rows[(p, a)] = f[4]
        else:
            unhandled += 1
            print(f"unhandled action {act} {pa}")
            continue
        h = gate_hash(rows)
        print(f"before {d} {t} {act:8s} {pa:40s} {h[:12]}{'  <-- MATCH' if h.startswith(want) else ''}")
    print(f"unhandled actions: {unhandled}")

main()
