#!/usr/bin/env python3
"""Clock-domain check for the export hold (read-only; standard library only; Python 3.8+).

Question: do the sensor's record time and the controller's clock agree, so that
hold = arrival_epoch - record time is a difference within one clock?

For every scored event the package holds four times:
  issue_epoch, done_epoch   controller clock (events.jsonl, written by attrib_run.py)
  record time               sensor clock (top-level "time" of the witness record, export_window.jsonl)
  arrival_epoch             controller clock (export_arrivals.jsonl)
The witness process starts after issue and before done. If the record time shares the controller's clock
domain (offset d = sensor clock - controller clock), then
  a = record_time - issue >= d      and      b = done - record_time >= -d,
so -min(b) <= d <= min(a). A block-level bound on d follows from these minima. Retried records (hold
28 to 30 s) carry the original event time, so they must satisfy the same inequalities.

Input (any mix):
  - the release archive attrib-evidence-release-v1.tar (nested *.release.tar), or
  - a directory (searched recursively) with sealed *.package.tar or *.release.tar files.
Integrity checks (a package that fails is excluded from the statistics unless --allow-unverified):
  - outer archive SHA-256 against --expect-outer (default: digest quoted in the manuscript)
  - *.package.tar against its sibling *.package.sha256
  - *.release.tar against release_manifest.jsonl (release_sha256), when that file is found
  - --hashes-dir (analysis/package_hashes of the repository): sealed-package hashes; the source_sha256 of
    each release manifest entry is compared with them
Nothing is written into the input. Outputs go to --out (default: current directory):
  clock_domain_summary.json, clock_domain_events.csv

Usage:
  python clock_domain_check.py --input attrib-evidence-release-v1.tar --hashes-dir <repo>/analysis/package_hashes
  python clock_domain_check.py --input C:\\ATTRIB\\evidence --hashes-dir <repo>\\analysis\\package_hashes
"""
import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import os
import re
import statistics
import sys
import tarfile

EXPECT_OUTER = "3630ce03b1c09e3a64a39643f3564f809d0df666c31d85e9c2e5a8d3996dd605"
REC_KEY, BINARY, NONCE_FIELD, WITNESS = "process_exec", "binary", "arguments", "/witness"
INCOMPLETE = {"E1-R2-WSL", "E1-R4-WSL", "E1-R5-WSL", "E1-R5-NAT"}   # sessions with an incomplete clock check


def sha(b):
    return hashlib.sha256(b).hexdigest()


def ep(s):
    s = s.rstrip("Z")
    s = s[:26] if "." in s else s
    return dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc).timestamp()


def read_members(data):
    out = {}
    with tarfile.open(fileobj=io.BytesIO(data)) as t:
        for m in t.getmembers():
            if m.isfile():
                name = m.name[2:] if m.name.startswith("./") else m.name
                out[name] = t.extractfile(m).read()
    return out


def jl(b):
    return [json.loads(l) for l in (b or b"").decode(errors="replace").splitlines() if l.strip()]


def collect(paths):
    """Return (outer_checks, packages{name: bytes}, manifest{attempt: entry}, sidecars{name: sha})."""
    outer, pk, man, side = [], {}, {}, {}
    for p in paths:
        if os.path.isdir(p):
            for root, _, files in os.walk(p):
                for f in files:
                    fp = os.path.join(root, f)
                    if f.endswith(".package.sha256"):
                        side[f[:-len(".sha256")] + ".tar"] = open(fp).read().split()[0]
                    elif f == "release_manifest.jsonl":
                        for e in jl(open(fp, "rb").read()):
                            man[e["attempt"]] = e
                    elif f.endswith((".package.tar", ".release.tar")):
                        pk[f] = open(fp, "rb").read()
        else:
            data = open(p, "rb").read()
            outer.append((os.path.basename(p), sha(data)))
            try:
                members = read_members(data)
            except tarfile.TarError:
                continue
            nested = {os.path.basename(n): b for n, b in members.items() if n.endswith((".package.tar", ".release.tar"))}
            if nested:
                pk.update(nested)
                for n, b in members.items():
                    if os.path.basename(n) == "release_manifest.jsonl":
                        for e in jl(b):
                            man[e["attempt"]] = e
            else:
                pk[os.path.basename(p)] = data
    return outer, pk, man, side


def witness_times(export):
    out = {}
    for r in export:
        b = r.get(REC_KEY)
        if not b:
            continue
        proc = b.get("process", {})
        if proc.get(BINARY) != WITNESS:
            continue
        out.setdefault("_rows", []).append((proc.get(NONCE_FIELD) or "", r.get("time")))
    return out.get("_rows", [])


def stats(v):
    if not v:
        return None
    return {"n": len(v), "min": min(v), "median": statistics.median(v), "max": max(v)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", nargs="+", required=True)
    ap.add_argument("--hashes-dir")
    ap.add_argument("--expect-outer", default=EXPECT_OUTER)
    ap.add_argument("--allow-unverified", action="store_true")
    ap.add_argument("--out", default=".")
    a = ap.parse_args()

    outer, pk, man, side = collect(a.input)
    for name, h in outer:
        ok = (h == a.expect_outer)
        print(f"outer archive {name}: SHA-256 {h}  {'= expected' if ok else 'DIFFERS from expected ' + a.expect_outer}")
    repo_hash = {}
    if a.hashes_dir:
        for root, _, files in os.walk(a.hashes_dir):
            for f in files:
                if f.endswith(".package.sha256"):
                    repo_hash[f[:-len(".package.sha256")]] = open(os.path.join(root, f)).read().split()[0]

    checked = {"ok": 0, "bad": 0, "unchecked": 0}
    rows, bad_names = [], []
    for name in sorted(pk):
        if "-final." in name or name.endswith("-chain.json"):
            continue
        data = pk[name]
        h = sha(data)
        attempt = re.sub(r"\.(package|release)\.tar$", "", name)
        verdict = None
        if name in side:
            verdict = (h == side[name])
        elif attempt in man and name.endswith(".release.tar"):
            verdict = (h == man[attempt]["release_sha256"])
            if verdict and attempt in repo_hash:
                verdict = (man[attempt]["source_sha256"] == repo_hash[attempt])
        elif name.endswith(".package.tar") and attempt in repo_hash:
            verdict = (h == repo_hash[attempt])
        if verdict is None:
            checked["unchecked"] += 1
        elif verdict:
            checked["ok"] += 1
        else:
            checked["bad"] += 1
            bad_names.append(name)
        if (verdict is False or verdict is None) and not a.allow_unverified:
            continue
        try:
            m = read_members(data)
            plan = json.loads(m["plan.json"])
        except Exception:
            continue
        if plan.get("kind") != "scored":
            continue
        block = plan["attempt_id"].rsplit("-", 1)[0]
        run = plan["attempt_id"].rsplit("-", 1)[1]
        results = {r["nonce"]: r for r in jl(m.get("events.jsonl"))}
        arr = {}
        for x in jl(m.get("export_arrivals.jsonl")):
            arr.setdefault(x["nonce"], x["arrival_epoch"])
        wt = witness_times(jl(m.get("export_window.jsonl")))
        for nonce, r in results.items():
            rt = next((t for args, t in wt if nonce in args), None)
            if rt is None or "issue_epoch" not in r or "done_epoch" not in r:
                continue
            rts = ep(rt)
            rows.append({"block": block, "run": run, "seq": r["seq"], "location": r["location"],
                         "event_type": r["event_type"], "a_ms": (rts - r["issue_epoch"]) * 1e3,
                         "b_ms": (r["done_epoch"] - rts) * 1e3,
                         "hold_s": (arr[nonce] - rts) if nonce in arr else None})
    print(f"packages: verified {checked['ok']}, failed {checked['bad']}, no hash available {checked['unchecked']}"
          + ("" if a.allow_unverified else " (failed and unchecked packages are excluded)"))
    if bad_names:
        print("FAILED:", ", ".join(bad_names))

    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "clock_domain_events.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["block", "run", "seq", "location", "event_type", "a_ms", "b_ms", "hold_s"])
        w.writeheader()
        w.writerows(rows)

    blocks = {}
    for r in rows:
        blocks.setdefault(r["block"], []).append(r)
    summary = {}
    print()
    print("block          n   min a    med a    min b    med b   n(a<0) n(b<0)  max hold  d bound (ms)        incomplete-check")
    for b in sorted(blocks):
        L = blocks[b]
        A = [r["a_ms"] for r in L]
        B = [r["b_ms"] for r in L]
        H = [r["hold_s"] for r in L if r["hold_s"] is not None]
        lo, hi = -min(B), min(A)
        summary[b] = {"n": len(L), "a_ms": stats(A), "b_ms": stats(B), "n_a_negative": sum(x < 0 for x in A),
                      "n_b_negative": sum(x < 0 for x in B), "max_hold_s": max(H) if H else None,
                      "offset_bound_ms": [lo, hi], "incomplete_clock_check": b in INCOMPLETE}
        print(f"{b:13s} {len(L):4d} {min(A):8.2f} {statistics.median(A):8.2f} {min(B):8.2f} {statistics.median(B):8.2f} "
              f"{summary[b]['n_a_negative']:6d} {summary[b]['n_b_negative']:6d} {max(H) if H else float('nan'):9.4f}  "
              f"[{lo:8.2f}, {hi:8.2f}]   {'YES' if b in INCOMPLETE else ''}")
    allA = [r["a_ms"] for r in rows]
    allB = [r["b_ms"] for r in rows]
    ret = [r for r in rows if r["hold_s"] is not None and r["hold_s"] > 5]
    tot = {"events": len(rows), "blocks": len(blocks),
           "a_ms": stats(allA), "b_ms": stats(allB),
           "n_a_negative": sum(x < 0 for x in allA), "n_b_negative": sum(x < 0 for x in allB),
           "retried_events": len(ret),
           "retried_a_ms": stats([r["a_ms"] for r in ret]), "retried_b_ms": stats([r["b_ms"] for r in ret]),
           "verified_packages": checked["ok"], "failed_packages": checked["bad"], "unchecked_packages": checked["unchecked"]}
    print()
    print("TOTAL", json.dumps(tot, indent=1))
    json.dump({"total": tot, "blocks": summary, "outer": outer}, open(os.path.join(a.out, "clock_domain_summary.json"), "w"), indent=1)
    print("\nwritten:", os.path.join(a.out, "clock_domain_summary.json"), "and", os.path.join(a.out, "clock_domain_events.csv"))
    print("Reading: a = record time - issue; b = done - record time (ms, same-run events). d = sensor clock minus controller clock;\n"
          "d is bounded by [-min b, min a]. Negative counts above zero, or a bound that excludes 0, point to a clock offset.")
    return 1 if checked["bad"] else 0


if __name__ == "__main__":
    sys.exit(main())
