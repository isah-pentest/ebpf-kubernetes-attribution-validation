#!/usr/bin/env python3
"""Privacy screen for evidence packages (manual v2.3, Q10 and 11.7). Standard library only.

  privacy_scan.py --terms TERMS.txt PKG.tar [PKG.tar ...]

TERMS.txt holds one identifying string per line (usernames, hostnames, Windows user names,
network names); the file itself stays private. The scan also finds IPv4 addresses outside
the kind pod/service ranges and loopback, MAC addresses and home-directory paths. It
reports counts per file inside each package and a few redacted examples; it never prints
a whole record.
"""
import argparse
import ipaddress
import re
import sys
import tarfile

IPV4 = re.compile(rb"(?<![\d.])(\d{1,3}(?:\.\d{1,3}){3})(?![\d.])")
MAC = re.compile(rb"\b[0-9a-fA-F]{2}(?::[0-9a-fA-F]{2}){5}\b")
HOME = re.compile(rb"/home/[A-Za-z0-9._-]+|C:\\\\Users\\\\[A-Za-z0-9._-]+", re.I)
SAFE_NETS = [ipaddress.ip_network(n) for n in ("10.244.0.0/16", "10.96.0.0/12", "127.0.0.0/8", "0.0.0.0/32")]


def ip_flag(b):
    try:
        ip = ipaddress.ip_address(b.decode())
    except ValueError:
        return False
    return not any(ip in n for n in SAFE_NETS)


def scan(data, terms):
    hits = {}
    for t in terms:
        c = data.lower().count(t.lower().encode())
        if c:
            hits["term:" + t[:2] + "***"] = c
    ips = [m for m in IPV4.findall(data) if ip_flag(m)]
    if ips:
        hits["ipv4"] = len(ips)
    for name, rx in (("mac", MAC), ("home_path", HOME)):
        n = len(rx.findall(data))
        if n:
            hits[name] = n
    return hits


def main():
    ap = argparse.ArgumentParser(description="privacy screen")
    ap.add_argument("--terms", required=True)
    ap.add_argument("packages", nargs="+")
    a = ap.parse_args()
    terms = [l.strip() for l in open(a.terms) if l.strip()]
    total = 0
    for p in a.packages:
        with tarfile.open(p) as t:
            for m in t.getmembers():
                if not m.isfile():
                    continue
                h = scan(t.extractfile(m).read(), terms)
                if h:
                    total += sum(h.values())
                    print(p.split("/")[-1], m.name, h)
    print("identifying items found:", total)
    return 0 if total == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
