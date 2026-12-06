#!/usr/bin/env python3
"""Hash-chained attempt ledger (manual v2.0, Section 11.2). Standard library only.

  append  --ledger L --entries E   append entries (JSONL, without chain fields) in order
  verify  --ledger L               recompute the chain; exit 1 on any break

Each stored line gains prev_entry_sha256 and entry_sha256, where entry_sha256 is the
SHA-256 of the canonical JSON (sorted keys, no spaces, UTF-8) of the entry without
entry_sha256. Existing lines are never rewritten.
"""
import argparse
import hashlib
import json
import os
import sys

ZERO = "0" * 64
REQUIRED = ("attempt_id", "state", "time_utc")
STATES = {"planned", "running", "completed", "failed", "aborted", "invalid"}


def canonical(entry):
    body = {k: v for k, v in entry.items() if k != "entry_sha256"}
    return json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def entry_hash(entry):
    return hashlib.sha256(canonical(entry)).hexdigest()


def read(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def verify(path):
    prev, problems = ZERO, []
    for i, e in enumerate(read(path), 1):
        if e.get("prev_entry_sha256") != prev:
            problems.append(f"line {i}: prev_entry_sha256 does not match line {i - 1}")
        if e.get("entry_sha256") != entry_hash(e):
            problems.append(f"line {i}: entry_sha256 does not match its content")
        prev = e.get("entry_sha256")
    return problems


def append(path, new_entries):
    problems = verify(path)
    if problems:
        raise SystemExit("ledger chain broken; not appending:\n" + "\n".join(problems))
    existing = read(path)
    prev = existing[-1]["entry_sha256"] if existing else ZERO
    lines = []
    for e in new_entries:
        missing = [k for k in REQUIRED if k not in e]
        if missing:
            raise SystemExit(f"entry {e.get('attempt_id')}: missing {missing}")
        if e["state"] not in STATES:
            raise SystemExit(f"entry {e['attempt_id']}: unknown state {e['state']}")
        if e["state"] in {"failed", "aborted", "invalid"} and not e.get("reason"):
            raise SystemExit(f"entry {e['attempt_id']}: state {e['state']} needs a reason")
        e = {k: v for k, v in e.items() if k not in ("prev_entry_sha256", "entry_sha256")}
        e["prev_entry_sha256"] = prev
        e["entry_sha256"] = entry_hash(e)
        prev = e["entry_sha256"]
        lines.append(json.dumps(e, sort_keys=True, ensure_ascii=False))
    with open(path, "a", encoding="utf-8") as f:
        for l in lines:
            f.write(l + "\n")
    return len(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="hash-chained attempt ledger")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("append"); a.add_argument("--ledger", required=True); a.add_argument("--entries", required=True)
    v = sub.add_parser("verify"); v.add_argument("--ledger", required=True)
    args = ap.parse_args(argv)
    if args.cmd == "append":
        print(f"appended {append(args.ledger, read(args.entries))} entries")
        return 0
    problems = verify(args.ledger)
    print("chain OK" if not problems else "\n".join(problems))
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
