#!/usr/bin/env python3
"""Coded dataset export (manual v2.4, Sections 6, 8 and 8.9). Standard library only; frozen at Stage D.

  export_dataset.py --schedule freeze/schedule.json --key freeze/sealed/label_key.json
                    --out DATASET_DIR  PKG.tar [PKG.tar ...]

Reads sealed confirmatory packages (or their release copies) and writes, with arms and E2
conditions replaced by their codes (A/B/C, X/Y) from the label key:
  events.jsonl   one line per intended event of every scored, warm-up and self-test run:
                 experiment, unit (round or session), code, run, location, event type,
                 oracle flag, class, flags, PID checks, late (S7), parent present, hold
  runs.jsonl     one line per run: counts, F, F', recovery, metrics, sensor drop indicator,
                 chain check of its block
Late records (S7) come from the block-final package of the same block when it is given.
The key file is only read for the mapping; nothing that names an arm or condition is written.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import tarfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scorer"))
sys.path.insert(0, os.path.join(ROOT, "controller"))
import attrib_scorer as S  # noqa: E402
import attrib_selftest as T  # noqa: E402

CONTRACT = json.load(open(os.path.join(ROOT, "contract", "field_contract.v1.0.json")))
DROP = re.compile(r"^tetragon_\S*(lost|missed|drop)\S*\s+([0-9.eE+]+)$", re.M)


def ep(s):
    s = s.rstrip("Z")
    s = s[:26] if "." in s else s
    return dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc).timestamp()


def read_tar(path):
    with tarfile.open(path) as t:
        return {m.name[2:]: t.extractfile(m).read().decode(errors="replace") for m in t.getmembers() if m.isfile()}


def drops(metrics):
    return sum(float(v) for _, v in DROP.findall(metrics or ""))


def block_index(schedule):
    idx = {}
    for s in schedule["e1_e3_sessions"]:
        for b in s["blocks"]:
            for r in b["runs"]:
                idx[r] = {"experiment": b["experiment"], "unit": f"R{b['round']}", "block": b["block"],
                          "arm": b["arm"], "condition": None}
    for s in schedule["e2_sessions"]:
        for b in s["blocks"]:
            for r in b["runs"]:
                idx[r] = {"experiment": "E2", "unit": f"S{b['session']}", "block": b["block"],
                          "arm": "HV", "condition": b["condition"]}
    return idx


def main():
    ap = argparse.ArgumentParser(description="coded dataset export")
    ap.add_argument("--schedule", required=True)
    ap.add_argument("--key", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("packages", nargs="+")
    a = ap.parse_args()
    schedule = json.load(open(a.schedule))
    key = json.load(open(a.key))
    idx = block_index(schedule)
    finals, runs = {}, []
    for p in a.packages:
        name = os.path.basename(p)
        if name.endswith("-final.package.tar") or name.endswith("-final.release.tar"):
            finals[re.sub(r"-final\.(package|release)\.tar$", "", name)] = p
        else:
            runs.append(p)
    os.makedirs(a.out, exist_ok=True)
    ev_out = open(os.path.join(a.out, "events.jsonl"), "w")
    run_out = open(os.path.join(a.out, "runs.jsonl"), "w")
    late_cache = {}
    for p in sorted(runs):
        m = read_tar(p)
        plan = json.loads(m["plan.json"])
        aid = plan["attempt_id"]
        if aid not in idx:
            continue                                     # not a confirmatory attempt
        info = idx[aid]
        code = key["e2_conditions"][info["condition"]] if info["experiment"] == "E2" else key["arms"][info["arm"]]
        truth = [json.loads(l) for l in m.get("truth.jsonl", "").splitlines() if l.strip()]
        export = [json.loads(l) for l in m.get("export_window.jsonl", "").splitlines() if l.strip()]
        if info["block"] not in late_cache:
            fp = finals.get(info["block"])
            late_cache[info["block"]] = ([json.loads(l) for l in read_tar(fp).get("export_final.jsonl", "").splitlines()
                                          if l.strip()] if fp else [])
        late = late_cache[info["block"]]
        events = S.Scorer(CONTRACT).score(truth, export, []) if truth else []
        with_late = {e["nonce"]: e for e in S.Scorer(CONTRACT).score(truth, export + late, [])} if truth else {}
        arr = {}
        for line in m.get("export_arrivals.jsonl", "").splitlines():
            if line.strip():
                x = json.loads(line)
                arr.setdefault(x["nonce"], x["arrival_epoch"])
        recs = {}
        for r in export:
            b = r.get(CONTRACT["contracted_record_key"])
            if b and S.get_path(b, CONTRACT["binary_field"]) == CONTRACT["witness_binary"]:
                args = S.get_path(b, CONTRACT["nonce_field"]) or ""
                for t in truth:
                    if t["nonce"] in args and t["nonce"] not in recs:
                        recs[t["nonce"]] = (("parent" in b) or b.get("parent_present", False), r.get("time"))
        run_tag = aid.rsplit("-", 1)[1]
        for t, e in zip(truth, events):
            par, rtime = recs.get(t["nonce"], (None, None))
            hold = (arr[t["nonce"]] - ep(rtime)) if (t["nonce"] in arr and rtime) else None
            ev_out.write(json.dumps({
                "experiment": info["experiment"], "unit": info["unit"], "code": code, "run": run_tag,
                "kind": plan["kind"], "seq": t.get("seq"), "location": t["location"], "event_type": t["event_type"],
                "oracle": t["oracle_subset"], "class": e["class"], "flags": e["flags"],
                "pid_check": e.get("pid_check"), "process_pid_evaluable": t.get("process_pid_evaluable", True),
                "class_with_late": with_late.get(t["nonce"], e)["class"], "parent_present": par,
                "hold_s": hold, "controller_records": e["controller_records"]}, sort_keys=True) + "\n")
        sm = S.summarise(events) if events else {"counts": {}, "metrics": {}, "N_verified": 0}
        chain = None
        cpath = os.path.join(os.path.dirname(p), f"{info['block']}-chain.json")
        if os.path.exists(cpath):
            c = json.load(open(cpath))
            chain = {"pass": all(x["pass"] for x in c.get("checks", [])) if c.get("checks") else None,
                     "containerd_depth": [x["depth"] for x in c["processes"].get("containerd", [])]}
        st = T.score_package(p)["verdict"] if plan["kind"] == "selftest" else None
        run_out.write(json.dumps({
            "experiment": info["experiment"], "unit": info["unit"], "code": code, "run": run_tag, "kind": plan["kind"],
            "counts": sm["counts"], "N_verified": sm["N_verified"], "metrics": sm["metrics"],
            "sensor_drops": drops(m.get("metrics_after.txt")) - drops(m.get("metrics_before.txt")),
            "completed": "error.txt" not in m, "chain": chain, "selftest_verdict": st}, sort_keys=True) + "\n")
    ev_out.close()
    run_out.close()
    print("written:", os.path.join(a.out, "events.jsonl"), os.path.join(a.out, "runs.jsonl"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
