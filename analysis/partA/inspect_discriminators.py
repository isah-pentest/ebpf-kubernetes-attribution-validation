#!/usr/bin/env python3
"""Read-only search for recorded differences between blocks whose witness records lack the parent-process
field (FAIL) and blocks whose records carry it (WORK).  Standard library only.

usage:  python3 -I inspect_discriminators.py PACKAGE_DIR --out OUT_DIR [--repo REPO_DIR] [--show REGEX] [--panel REGEX]

PACKAGE_DIR  *.package.tar (sealed originals) or *.release.tar (filtered copies); tar files are only read.
OUT_DIR      must be outside PACKAGE_DIR; receives features.csv, hypothesis_panel.csv, report.txt
--repo       optional: repository root; adds the session order from freeze/schedule.json
--panel      regex of feature names (any prefix) written per block to panel_custom.csv
--show       regex of feature names whose string values are printed raw; all other string values are
             replaced by h:<8 hex digits of SHA-256> so that node names and paths are not written out

Groups come from the data: a block is FAIL if all its witness records lack the parent object, WORK if
all carry it, MIXED otherwise (reported, excluded from tests).

Features per block
  m_first::SERIES   value in metrics_before of the first run of the block (state when the block began)
  m_dsum::SERIES    sum over the runs of the block of metrics_after - metrics_before
  m_final::SERIES   value in metrics_final.txt of the block-final package (cumulative)
  f::PATH           value of a field of run_summary.json, plan.json (without events), pods_before.json,
                    pods_after.json, selftest_preflight.json (equal in all runs of the block, else a|b)
  age::PATH         seconds from a timestamp field of pods_before.json to the first export record
A feature "separates" if the FAIL and WORK values are disjoint (ranges for numbers, sets for text).
Three tests: all blocks; E1-WSL only (round 1 against rounds 2-6); E2 only (PID1 against SHAM).
A separating feature is a lead, not a cause: families that are consequences of the missing parent
(event_cache_*) are flagged, and 12 against 21 blocks leaves room for chance separation.
"""
import csv
import hashlib
import json
import math
import os
import re
import sys
import tarfile
from collections import defaultdict
from datetime import datetime, timezone

RUN_ORDER = ["W", "S1", "S2", "ST"]
WANT = {"plan.json", "run_summary.json", "pods_before.json", "pods_after.json", "selftest_preflight.json",
        "metrics_before.txt", "metrics_after.txt", "metrics_final.txt", "export_window.jsonl"}
WITNESS = "/witness"
CONSEQUENCE = re.compile(r"event_cache|handling_latency")
TIMELIKE = re.compile(r"start_time|timestamp|_time_seconds|boot", re.I)
HYPOTHESIS = re.compile(r"msg_op_total|missed_events|process_cache_(size|capacity|evictions)|tetragon_events_total|"
                        r"event_cache_(inserts|entries|fetch_retries)|errors_total|handler_errors|"
                        r"exec_.*|ratelimit|rate_limit|throttle|cgroup", re.I)
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})$")


def parse_metrics(text):
    out = {}
    for line in text.splitlines():
        if not line or line.startswith("#"):
            continue
        s, _, v = line.rpartition(" ")
        try:
            f = float(v)
        except ValueError:
            continue
        if math.isfinite(f):
            out[s.strip()] = f
    return out


def to_ts(s):
    m = re.match(r"^(.*?)(\.\d+)?(Z|[+-]\d{2}:\d{2})$", s)
    frac = (m.group(2) or "")[:7]
    tz = "+00:00" if m.group(3) == "Z" else m.group(3)
    return datetime.fromisoformat(m.group(1) + frac + tz).astimezone(timezone.utc).timestamp()


def strip_hash(name):
    return re.sub(r"(-[a-z0-9]{5,10}){1,2}$", "", name or "")


def flatten(x, path=""):
    if isinstance(x, dict):
        for k, v in x.items():
            if k in ("events", "nonce", "nonces", "managedFields", "uid", "resourceVersion", "ownerReferences"):
                continue
            yield from flatten(v, f"{path}.{k}" if path else k)
    elif isinstance(x, list):
        seen = defaultdict(int)
        for i, v in enumerate(x):
            nm = None
            if isinstance(v, dict):
                nm = (v.get("metadata") or {}).get("name") if isinstance(v.get("metadata"), dict) else v.get("name")
            nm = strip_hash(nm) if nm else str(i)
            seen[nm] += 1
            yield from flatten(v, f"{path}[{nm}#{seen[nm]}]")
    elif isinstance(x, (bool, int, float)) or (isinstance(x, str) and len(x) <= 120):
        yield path, x


def load(path):
    with tarfile.open(path) as t:
        return {m.name.lstrip("./"): t.extractfile(m).read() for m in t.getmembers()
                if m.isfile() and m.name.lstrip("./") in WANT}


def jl(blob):
    for line in (blob or b"").decode(errors="replace").splitlines():
        if line.strip():
            try:
                yield json.loads(line)
            except ValueError:
                pass


def witness_counts(window, nonces):
    w = wo = 0
    first = None
    for r in jl(window):
        t = r.get("time")
        if t and ISO.match(t):
            ts = to_ts(t)
            first = ts if first is None else min(first, ts)
        for k, body in r.items():
            if k == "process_exec" and isinstance(body, dict) and isinstance(body.get("process"), dict):
                p = body["process"]
                if p.get("binary") == WITNESS and any(n in (p.get("arguments") or "") for n in nonces):
                    if "parent" in body or body.get("parent_present"):
                        w += 1
                    else:
                        wo += 1
    return w, wo, first


def main():
    a = sys.argv[1:]
    if not a or a[0].startswith("-") or "--out" not in a:
        sys.exit(__doc__)
    root = a[0]
    out = a[a.index("--out") + 1]
    repo = a[a.index("--repo") + 1] if "--repo" in a else None
    show = re.compile(a[a.index("--show") + 1]) if "--show" in a else None
    panel_rx = re.compile(a[a.index("--panel") + 1]) if "--panel" in a else None
    if os.path.abspath(out).startswith(os.path.abspath(root) + os.sep):
        sys.exit("give --out a path outside the package directory")
    if repo and not os.path.isfile(os.path.join(repo, "freeze", "schedule.json")):
        sys.exit(f"--repo: {repo}/freeze/schedule.json not found; give the real repository root or omit --repo")
    os.makedirs(out, exist_ok=True)

    paths = sorted(os.path.join(d, f) for d, _, fs in os.walk(root) for f in fs
                   if f.endswith(".package.tar") or f.endswith(".release.tar"))
    runs, finals = defaultdict(dict), {}
    for p in paths:
        name = os.path.basename(p).rsplit(".", 2)[0]
        try:
            m = load(p)
        except Exception as e:
            print("skip", name, type(e).__name__)
            continue
        if name.endswith("-final"):
            finals[name[:-6]] = m
        elif "plan.json" in m:
            runs[name.rsplit("-", 1)[0]][name.rsplit("-", 1)[1]] = m
    blocks = {}
    for blk, rr in runs.items():
        w = wo = 0
        firsts = {}
        for tok, m in rr.items():
            plan = json.loads(m["plan.json"])
            nonces = {e["nonce"] for e in plan.get("events", [])}
            x, y, first = witness_counts(m.get("export_window.jsonl"), nonces)
            w, wo = w + x, wo + y
            firsts[tok] = first
        grp = "WORK" if wo == 0 and w else "FAIL" if w == 0 and wo else "MIXED"
        blocks[blk] = {"group": grp, "with": w, "without": wo, "feat": {}, "firsts": firsts}
    print("blocks:", len(blocks), {g: sum(1 for b in blocks.values() if b["group"] == g) for g in ("FAIL", "WORK", "MIXED")})
    if not blocks:
        sys.exit("no run packages found")

    def val(feat, v):
        if isinstance(v, str) and not (show and show.search(feat)):
            return "h:" + hashlib.sha256(v.encode()).hexdigest()[:8]
        return v

    for blk, b in blocks.items():
        rr = runs[blk]
        order = [t for t in RUN_ORDER if t in rr] + sorted(t for t in rr if t not in RUN_ORDER)
        F = b["feat"]
        before0 = parse_metrics(rr[order[0]].get("metrics_before.txt", b"").decode()) if rr[order[0]].get("metrics_before.txt") else {}
        for s, v in before0.items():
            F["m_first::" + s] = v
        st = before0.get("process_start_time_seconds")
        f0 = b["firsts"].get(order[0])
        if st and f0:
            F["age::agent_uptime_at_first_export_s"] = round(f0 - st, 1)
        dsum = defaultdict(float)
        for t in order:
            mb, ma = rr[t].get("metrics_before.txt"), rr[t].get("metrics_after.txt")
            if mb and ma:
                B, A = parse_metrics(mb.decode()), parse_metrics(ma.decode())
                for s in A:
                    if s in B:
                        dsum[s] += A[s] - B[s]
        for s, v in dsum.items():
            F["m_dsum::" + s] = v
        if blk in finals and finals[blk].get("metrics_final.txt"):
            for s, v in parse_metrics(finals[blk]["metrics_final.txt"].decode()).items():
                F["m_final::" + s] = v
        vals = defaultdict(set)
        for t in order:
            first = b["firsts"].get(t)
            for fn in ("run_summary.json", "plan.json", "pods_before.json", "pods_after.json", "selftest_preflight.json"):
                if fn not in rr[t]:
                    continue
                try:
                    doc = json.loads(rr[t][fn])
                except ValueError:
                    continue
                for path, v in flatten(doc):
                    key = f"{fn.split('.')[0]}:{path}"
                    if path.endswith("attempt_id"):
                        continue
                    if isinstance(v, str) and ISO.match(v):
                        if fn == "pods_before.json" and first:
                            F_age = round(first - to_ts(v), 3)
                            vals["age::" + key].add(F_age)
                        continue
                    vals["f::" + key].add(val("f::" + key, v))
        for k, s in vals.items():
            F[k] = sorted(s)[0] if len(s) == 1 else "|".join(sorted(map(str, s)))
            if k.startswith("age::") and len(s) > 1:
                F[k] = round(sum(s) / len(s), 3)
    if repo:
        sched = json.load(open(os.path.join(repo, "freeze", "schedule.json")))
        pos = {}
        sessions = sched.get("e1_e3_sessions", []) + sched.get("e2_sessions", [])
        seen_arm = defaultdict(int)
        for i, s in enumerate(sessions):
            for bl in s.get("blocks", []):
                nm = bl["block"]
                pos[nm] = {"session_index": i, "arm_sessions_before": seen_arm[s.get("arm", "")],
                           "previous_session_is_same_arm": int(i > 0 and sessions[i - 1].get("arm") == s.get("arm"))}
            seen_arm[s.get("arm", "")] += 1
        for blk, b in blocks.items():
            for k, v in pos.get(blk, {}).items():
                b["feat"]["order::" + k] = v

    def sub(name):
        if name == "all":
            return lambda b: True
        if name == "wsl":
            return lambda b: b.endswith("-WSL") and b.startswith("E1-")
        return lambda b: b.startswith("E2-")

    names = sorted({k for b in blocks.values() for k in b["feat"]})
    rows, report = [], []
    for k in names:
        row = {"feature": k, "consequence": int(bool(CONSEQUENCE.search(k))), "timelike": int(bool(TIMELIKE.search(k)))}
        for tname in ("all", "wsl", "e2"):
            sel = sub(tname)
            F = [b["feat"][k] for n, b in blocks.items() if sel(n) and b["group"] == "FAIL" and k in b["feat"]]
            W = [b["feat"][k] for n, b in blocks.items() if sel(n) and b["group"] == "WORK" and k in b["feat"]]
            row[f"fail_n_{tname}"], row[f"work_n_{tname}"] = len(F), len(W)
            sep = 0
            if F and W:
                num = all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in F + W)
                if num:
                    sep = int(max(F) < min(W) or max(W) < min(F))
                    row[f"fail_range_{tname}"] = f"{min(F):g}..{max(F):g}"
                    row[f"work_range_{tname}"] = f"{min(W):g}..{max(W):g}"
                else:
                    sep = int(not (set(map(str, F)) & set(map(str, W))))
                    row[f"fail_range_{tname}"] = "|".join(sorted(set(map(str, F)))[:4])
                    row[f"work_range_{tname}"] = "|".join(sorted(set(map(str, W)))[:4])
                if len(set(map(str, F + W))) < 2:
                    sep = 0
                if not num and len(set(map(str, F + W))) >= 0.8 * len(F + W) and len(F + W) > 3:
                    sep = 0                      # text unique per block (identifiers), not a discriminator
            row[f"separates_{tname}"] = sep
        rows.append(row)
    cols = sorted({c for r in rows for c in r}, key=lambda c: (c != "feature", c))
    with open(os.path.join(out, "features.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in cols})
    # hypothesis panel: per block values of fork/exec message counts, cache, missed events
    panel_feats = [k for k in names if (k.startswith("m_dsum::") or k.startswith("m_final::")) and HYPOTHESIS.search(k)
                   and not k.endswith("_bucket") and any(b["feat"].get(k, 0) for b in blocks.values())]
    with open(os.path.join(out, "hypothesis_panel.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["block", "group"] + panel_feats)
        for n in sorted(blocks):
            w.writerow([n, blocks[n]["group"]] + [blocks[n]["feat"].get(k, "") for k in panel_feats])
    if panel_rx:
        pf = [k for k in names if panel_rx.search(k)]
        with open(os.path.join(out, "panel_custom.csv"), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["block", "group"] + pf)
            for n in sorted(blocks):
                w.writerow([n, blocks[n]["group"]] + [blocks[n]["feat"].get(k, "") for k in pf])
        print("panel_custom.csv:", len(pf), "features")
    sepall = [r for r in rows if r["separates_all"] and not r["timelike"]]
    sepwsl = [r for r in rows if r.get("separates_wsl") and not r["timelike"]]
    sepe2 = [r for r in rows if r.get("separates_e2") and not r["timelike"]]
    lines = [f"blocks {len(blocks)}; features {len(rows)}; separating all blocks: {len(sepall)} "
             f"(non-consequence {sum(1 for r in sepall if not r['consequence'])}); WSL-only {len(sepwsl)}; E2-only {len(sepe2)}",
             "time-like features are excluded from these lists (they separate by calendar order)", ""]
    for title, lst in (("SEPARATES ALL BLOCKS, not a consequence family", [r for r in sepall if not r["consequence"]]),
                       ("SEPARATES WSL ROUND 1 FROM ROUNDS 2-6 AND ALL BLOCKS", [r for r in sepall if r.get("separates_wsl")]),
                       ("SEPARATES WSL ONLY", [r for r in sepwsl if not r["separates_all"]])):
        lines.append("== " + title + f" ({len(lst)})")
        for r in lst[:60]:
            lines.append(f"  {r['feature'][:110]}  FAIL {r.get('fail_range_all', r.get('fail_range_wsl', ''))}  "
                         f"WORK {r.get('work_range_all', r.get('work_range_wsl', ''))}")
        lines.append("")
    lines.append("MIXED blocks: " + ", ".join(n for n, b in blocks.items() if b["group"] == "MIXED"))
    open(os.path.join(out, "report.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines[:40]))
    print("wrote", out)


if __name__ == "__main__":
    main()
