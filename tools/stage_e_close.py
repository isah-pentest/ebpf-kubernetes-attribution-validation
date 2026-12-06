#!/usr/bin/env python3
"""Stage E close-out: package inventory against the frozen schedule, and the central attempt ledger.
Standard library only. Read-only on the evidence stores; writes only the report and (with
--build-ledger) a NEW ledger file that must not exist yet.

  python3 -I stage_e_close.py --study STUDY --primary P --mirror M --logs L --out REPORT.md
                              [--build-ledger]

  STUDY   study folder containing freeze/schedule.json, freeze/FREEZE.sha256 and harness/ledger/
  P, M    evidence roots (primary store and OneDrive copy), searched recursively for *.package.tar
  L       folder with the arms' local logs: frx-native_local_log.jsonl, frx-hv_local_log.jsonl,
          wsl2_local_log.jsonl (copies of ~/attrib/staging/local_log.jsonl from each arm)

Checks
  1. FREEZE.sha256 lists schedule.json with the hash of the file read here.
  2. Every planned attempt (120) and every block-final package (33) is present in P and M,
     and each .package.tar matches its .package.sha256 in both stores.
  3. Each E1 and E2 block's chain record (<block>-chain.json) is present in P and M (the frozen
     session_steps.py adds no chain step to E3 live-fault blocks).
  4. The local logs: every planned attempt has a 'completed' entry whose package_sha256 equals
     the stored package; any failed/aborted/invalid entry or unknown attempt ID is listed.
  5. Anything stored that the schedule does not plan is listed.
--build-ledger (only if all three local logs are present and checks 1-4 found no problem):
  writes P/ledger/attempt_ledger.jsonl with one 'planned' entry per planned attempt (from the
  frozen schedule) followed by every confirmatory local-log entry of all arms in time order,
  hash-chained by harness/ledger/attempt_ledger.py, then verifies the chain.
"""
import argparse
import glob
import hashlib
import json
import os
import sys

ARMLOGS = {"NAT": "frx-native_local_log.jsonl", "HV": "frx-hv_local_log.jsonl", "WSL": "wsl2_local_log.jsonl"}


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def planned(schedule):
    att, blocks, chain_blocks = {}, [], []
    for s in schedule["e1_e3_sessions"] + schedule["e2_sessions"]:
        for b in s["blocks"]:
            blocks.append(b["block"])
            if b["experiment"] in ("E1", "E2"):
                chain_blocks.append(b["block"])
            for r in b["runs"]:
                att[r] = {"attempt_id": r, "experiment": b["experiment"], "arm": b["arm"],
                          "round_or_session": b.get("round", b.get("session")), "block": b["block"],
                          "run": r.rsplit("-", 1)[1], "session": s["session"]}
    return att, blocks, chain_blocks


def index(root):
    out = {}
    for p in glob.glob(os.path.join(root, "**", "*.package.tar"), recursive=True):
        aid = os.path.basename(p)[:-len(".package.tar")]
        out.setdefault(aid, []).append(p)
    return out


def check_pkg(paths):
    if not paths:
        return "MISSING", None
    if len(paths) > 1:
        return f"DUPLICATE ({len(paths)} copies)", None
    p = paths[0]
    side = p[:-len(".tar")] + ".sha256"
    if not os.path.exists(side):
        return "NO .sha256", None
    exp = open(side).read().split()[0].lower()
    act = sha(p)
    return ("OK" if act == exp else "MISMATCH"), act


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--study", required=True); ap.add_argument("--primary", required=True)
    ap.add_argument("--mirror", required=True); ap.add_argument("--logs", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--build-ledger", action="store_true")
    a = ap.parse_args()
    problems, notes, rep = [], [], []
    sched_p = os.path.join(a.study, "freeze", "schedule.json")
    freeze_p = os.path.join(a.study, "freeze", "FREEZE.sha256")
    s_hash = sha(sched_p)
    listed = [l.split()[0] for l in open(freeze_p) if l.strip().endswith("schedule.json")]
    rep.append(f"# Stage E close-out report\n\nschedule.json {s_hash}\nFREEZE.sha256 {sha(freeze_p)}\n")
    if listed != [s_hash]:
        problems.append(f"schedule.json hash {s_hash} not equal to FREEZE.sha256 entry {listed}")
    sched = json.load(open(sched_p))
    att, blocks, chain_blocks = planned(sched)
    finals = [b + "-final" for b in blocks]
    expected = list(att) + finals
    rep.append(f"planned attempts {len(att)}; blocks {len(blocks)}; expected packages {len(expected)}\n")

    stores = {"primary": a.primary, "mirror": a.mirror}
    stored = {}
    for name, root in stores.items():
        idx = index(root)
        stored[name] = {}
        ok = 0
        for aid in expected:
            res, h = check_pkg(idx.get(aid, []))
            stored[name][aid] = h
            if res == "OK":
                ok += 1
            else:
                problems.append(f"{name}: {aid}: {res}")
        extra = sorted(set(idx) - set(expected))
        for e in extra:
            notes.append(f"{name}: stored package not in the schedule: {e}")
        chains = {os.path.basename(p)[:-len("-chain.json")] for p in glob.glob(os.path.join(root, "**", "*-chain.json"), recursive=True)}
        miss_c = [b for b in chain_blocks if b not in chains]
        for b in miss_c:
            problems.append(f"{name}: chain record missing for {b}")
        rep.append(f"## {name} store ({root})\npackages OK {ok}/{len(expected)}; chain records {len(chain_blocks) - len(miss_c)}/{len(chain_blocks)} (E1 and E2 blocks; E3 blocks have no chain step by design); unplanned packages {len(extra)}\n")
    for aid in expected:
        if stored["primary"].get(aid) and stored["mirror"].get(aid) and stored["primary"][aid] != stored["mirror"][aid]:
            problems.append(f"{aid}: primary and mirror hashes differ")

    entries, have = [], {}
    for arm, fn in ARMLOGS.items():
        p = os.path.join(a.logs, fn)
        if not os.path.exists(p):
            notes.append(f"local log for {arm} not present ({fn})")
            continue
        have[arm] = sha(p)
        for n, line in enumerate(open(p, encoding="utf-8"), 1):
            if not line.strip():
                continue
            e = json.loads(line)
            e["_arm_log"], e["_line"] = arm, n
            entries.append(e)
    rep.append("## Local logs\n" + "\n".join(f"{arm} {fn} {have.get(arm, 'NOT PRESENT')}" for arm, fn in ARMLOGS.items()) + "\n")
    conf = [e for e in entries if e.get("attempt_id") in att or e.get("attempt_id") in finals]
    other = sorted({e.get("attempt_id") for e in entries} - {e.get("attempt_id") for e in conf})
    if other:
        notes.append(f"local-log attempt IDs outside the schedule (not confirmatory; not put in the ledger): {', '.join(map(str, other))}")
    for e in conf:
        if e.get("state") in ("failed", "aborted", "invalid"):
            problems.append(f"local log {e['_arm_log']} line {e['_line']}: {e['attempt_id']} state {e['state']} reason {e.get('reason')}")
    done = {}
    for e in conf:
        if e.get("state") == "completed":
            done.setdefault(e["attempt_id"], []).append(e)
    if len(have) == 3:
        for aid in expected:
            c = done.get(aid, [])
            if len(c) != 1:
                problems.append(f"{aid}: {len(c)} 'completed' entries in the local logs")
            elif c[0].get("package_sha256") and c[0]["package_sha256"] != stored["primary"].get(aid):
                problems.append(f"{aid}: local-log package_sha256 differs from the stored package")
    else:
        notes.append("local-log checks of completion incomplete until all three logs are present")

    rep.append("## Problems\n" + ("\n".join("- " + p for p in problems) if problems else "none") + "\n")
    rep.append("## Notes\n" + ("\n".join("- " + n for n in notes) if notes else "none") + "\n")

    if a.build_ledger:
        led = os.path.join(a.primary, "ledger", "attempt_ledger.jsonl")
        if problems or len(have) != 3:
            rep.append("## Ledger\nNOT BUILT: problems present or local logs missing\n")
        elif os.path.exists(led):
            rep.append(f"## Ledger\nNOT BUILT: {led} already exists (a ledger is never overwritten)\n")
        else:
            sys.path.insert(0, os.path.join(a.study, "harness", "ledger"))
            import attempt_ledger as L
            os.makedirs(os.path.dirname(led), exist_ok=True)
            t0 = min(e["time_utc"] for e in conf)
            plan_entries = [dict(v, kind={"W": "warmup", "ST": "selftest", "ST0": "selftest", "STM": "selftest", "STO": "selftest"}.get(v["run"], "scored"),
                                 state="planned", time_utc=t0,
                                 reason=f"planned in frozen schedule.json {s_hash} (FREEZE.sha256); entry written at Stage E close (deviation)")
                            for v in att.values()]
            for p in plan_entries:
                p.pop("session", None)
            conf_sorted = sorted(conf, key=lambda e: (e["time_utc"], e["_arm_log"], e["_line"]))
            local_entries = [{k: v for k, v in e.items() if not k.startswith("_")} | {"source_log": f"{e['_arm_log']}:{e['_line']}"} for e in conf_sorted]
            tmp = led + ".entries.tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                for e in plan_entries + local_entries:
                    f.write(json.dumps(e, sort_keys=True) + "\n")
            n = L.append(led, L.read(tmp))
            os.remove(tmp)
            chk = L.verify(led)
            rep.append(f"## Ledger\nbuilt {led}: {n} entries; chain {'OK' if not chk else 'BROKEN'}; SHA-256 {sha(led)}\n")
    open(a.out, "w", encoding="utf-8").write("\n".join(rep))
    print("\n".join(rep))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
