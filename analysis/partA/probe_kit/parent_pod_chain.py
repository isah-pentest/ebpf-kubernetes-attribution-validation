#!/usr/bin/env python3
"""Read-only analysis of the parent of every scored witness record: which binary, which pod, and how reliably
it can be found.  Standard library only.  Needs the SEALED ORIGINAL packages (*.package.tar): the filtered
copies drop the non-witness records that hold the parents.

usage:  python3 -I parent_pod_chain.py SEALED_DIR --out OUT_DIR

SEALED_DIR   *.package.tar; tar files are only read.   OUT_DIR  must be outside SEALED_DIR.
Scored events only (runs S1 and S2 of every block).  Per witness record:
  ppid, ktime        decoded from process.parent_exec_id (ktime 0 = the sensor could not find the parent)
  field              1 if the record carries the parent object
  exact              parent record with that exact exec_id (only if ktime > 0)
  by_pid             among records with that PID that started not later than the witness: the latest kernel-program
                     record (not flagged procFS) and the latest scan record (flagged procFS), counted separately
  mode               exact | pid_kernel | pid_scan_only | none     (how the parent record used below was found)
  pid_agrees         where exact exists: whether the by_pid choice is the same record (calibrates the PID lookup)
  relation           same_container | same_pod_other_container | other_pod | parent_no_pod (parent record has no pod)
Outputs (CSV in OUT_DIR): events.csv, by_block_binary.csv, pid_sharing.csv, pods.csv, pid_calibration.csv.
No node name, exec_id or pod name is written; pods are reported by relation to the witness pod only.

Reading guide for the 'runc share':
  * runc and shim parents of API exec events: if runc parents have about one distinct PID per event (pid_sharing.csv,
    events_per_pid near 1) the parent is a short-lived process in every block, and the share differs by environment;
  * if, in blocks without the field, the PID named for 'runc' parents is shared by many events, or if pid_agrees is
    low in the calibration blocks, the PID-only lookup resolves ambiguously and the share cannot be interpreted.
"""
import base64, csv, json, os, re, sys, tarfile
from collections import Counter, defaultdict

WITNESS = "/witness"
SCORED = ("S1", "S2")


def dec(x):
    try:
        _n, k, p = base64.b64decode(x).decode().rsplit(":", 2)
        return int(k), int(p)
    except Exception:
        return None


def lines(blob):
    for ln in (blob or b"").decode(errors="replace").splitlines():
        if ln.strip():
            try:
                yield json.loads(ln)
            except ValueError:
                pass


def read(path):
    want = ("plan.json", "export_window.jsonl", "export_final.jsonl")
    with tarfile.open(path) as t:
        return {m.name.lstrip("./"): t.extractfile(m).read() for m in t.getmembers()
                if m.isfile() and m.name.lstrip("./") in want}


def tsec(s):
    """seconds since epoch from an RFC 3339 time with up to nanoseconds; None if unparsable"""
    m = re.match(r"(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)(?:\.(\d+))?Z?$", s or "")
    if not m:
        return None
    import calendar
    y, mo, d, h, mi, se = map(int, m.groups()[:6])
    return calendar.timegm((y, mo, d, h, mi, se, 0, 0, 0)) + float("0." + (m.group(7) or "0"))


def podkey(pr):
    pod = pr.get("pod") or {}
    c = pod.get("container") or {}
    return (pod.get("uid") or "", c.get("id") or "")


def relation(w, p):
    wu, wc = podkey(w)
    pu, pc = podkey(p)
    if not pu:
        return "parent_no_pod"
    if pu != wu:
        return "other_pod"
    return "same_container" if pc == wc else "same_pod_other_container"


def main():
    a = sys.argv[1:]
    if len(a) != 3 or a[1] != "--out":
        sys.exit(__doc__)
    root, out = a[0], a[2]
    if os.path.abspath(out).startswith(os.path.abspath(root) + os.sep):
        sys.exit("give --out a path outside the package directory")
    os.makedirs(out, exist_ok=True)
    paths = sorted(os.path.join(d, f) for d, _, fs in os.walk(root) for f in fs)
    if any(p.endswith(".release.tar") for p in paths):
        print("note: *.release.tar files are ignored (they hold witness records only)")
    paths = [p for p in paths if p.endswith(".package.tar")]
    blk = defaultdict(lambda: {"recs": {}, "wit": [], "types": {}})
    for p in paths:
        name = os.path.basename(p)[:-len(".package.tar")]
        isfinal = name.endswith("-final")
        block, run = (name[:-6], "final") if isfinal else name.rsplit("-", 1)
        try:
            m = read(p)
        except Exception as e:
            print("skip", name, type(e).__name__)
            continue
        B = blk[block]
        ev = {}
        if "plan.json" in m:
            for e in json.loads(m["plan.json"]).get("events", []):
                ev[e["nonce"]] = e
        for fn in ("export_window.jsonl", "export_final.jsonl"):
            for r in lines(m.get(fn)):
                body = r.get("process_exec")
                if not isinstance(body, dict) or not isinstance(body.get("process"), dict):
                    continue
                pr = body["process"]
                key = pr.get("exec_id") or id(r)
                B["recs"][key] = pr
                if fn == "export_window.jsonl" and run in SCORED and pr.get("binary") == WITNESS:
                    for n, e in ev.items():
                        if n in (pr.get("arguments") or ""):
                            B["wit"].append((run, n, e, pr, body))
                            break
    ev_rows, mode_c, share, pods_c, calib = [], Counter(), defaultdict(lambda: defaultdict(list)), Counter(), Counter()
    for b in sorted(blk):
        B = blk[b]
        by_pid = defaultdict(list)
        for ex, pr in B["recs"].items():
            if isinstance(pr.get("pid"), int):
                by_pid[pr["pid"]].append((tsec(pr.get("start_time")), ex, pr))
        for run, n, e, w, body in B["wit"]:
            pe = w.get("parent_exec_id")
            d = dec(pe) if pe else None
            ktime, ppid = d if d else (None, None)
            field = int("parent" in body)
            wt = tsec(w.get("start_time"))
            exact_pr = B["recs"].get(pe) if (ktime and ktime > 0) else None
            if exact_pr is None and isinstance(body.get("parent"), dict) and ktime and ktime > 0:
                exact_pr = body["parent"]
            ck, cs = [], []
            for t0, ex, pr in by_pid.get(ppid, []):
                if t0 is not None and wt is not None and t0 > wt + 0.001:
                    continue
                (cs if "procFS" in (pr.get("flags") or "") else ck).append((t0 or 0.0, ex, pr))
            ck.sort(key=lambda x: x[0]); cs.sort(key=lambda x: x[0])
            pid_pr = ck[-1][2] if ck else (cs[-1][2] if cs else None)
            if exact_pr is not None:
                par, mode = exact_pr, "exact"
            elif ck:
                par, mode = ck[-1][2], "pid_kernel"
            elif cs:
                par, mode = cs[-1][2], "pid_scan_only"
            else:
                par, mode = None, "none"
            if exact_pr is not None and ck:
                calib[(b, int(ck[-1][1] == (exact_pr.get("exec_id") or pe)))] += 1
            pbin = os.path.basename(par.get("binary") or "") if par else ""
            rel = relation(w, par) if par else "none"
            age = (wt - tsec(par.get("start_time"))) if (par and wt is not None and tsec(par.get("start_time")) is not None) else None
            ev_rows.append({"block": b, "run": run, "nonce": n, "event_type": e.get("event_type"),
                            "location": e.get("location"), "field": field, "ktime0": int(ktime == 0),
                            "ppid": ppid, "mode": mode, "n_cand_kernel": len(ck), "n_cand_scan": len(cs),
                            "parent_binary": pbin, "parent_flags": (par or {}).get("flags", ""),
                            "parent_age_s": "" if age is None else f"{age:.3f}", "relation": rel})
            mode_c[(b, e.get("event_type"), pbin, mode)] += 1
            if par is not None:
                share[b][(pbin, ppid)].append(n)
            pods_c[(e.get("event_type"), pbin, rel, "field" if field else "no_field")] += 1
    def wr(name, header, rows):
        with open(os.path.join(out, name), "w", newline="") as f:
            w = csv.writer(f); w.writerow(header); w.writerows(rows)
    wr("events.csv", list(ev_rows[0]) if ev_rows else ["block"], [list(r.values()) for r in ev_rows])
    wr("by_block_binary.csv", ["block", "event_type", "parent_binary", "mode", "n"],
       [list(k) + [v] for k, v in sorted(mode_c.items(), key=lambda kv: tuple(map(str, kv[0])))])
    sh = []
    for b in sorted(share):
        per = defaultdict(list)
        for (pbin, ppid), ns in share[b].items():
            per[pbin].append(len(ns))
        for pbin, cnts in sorted(per.items()):
            sh.append([b, pbin, sum(cnts), len(cnts), max(cnts), f"{sum(cnts) / len(cnts):.2f}"])
    wr("pid_sharing.csv", ["block", "parent_binary", "events", "distinct_parent_pids", "max_events_per_pid", "events_per_pid"], sh)
    wr("pods.csv", ["event_type", "parent_binary", "relation", "field", "n"],
       [list(k) + [v] for k, v in sorted(pods_c.items(), key=lambda kv: tuple(map(str, kv[0])))])
    cb = defaultdict(lambda: [0, 0])
    for (b, ok), n in calib.items():
        cb[b][ok] += n
    wr("pid_calibration.csv", ["block", "pid_lookup_differs", "pid_lookup_agrees"], [[b, v[0], v[1]] for b, v in sorted(cb.items())])
    print(f"{len(ev_rows)} scored witness records in {len(blk)} blocks (expected 7200 in 30 confirmatory blocks)")
    print("event types found:", sorted({r['event_type'] for r in ev_rows if r['event_type']}))
    print("\nparent binary by event type and field presence (all blocks):")
    t = Counter((r["event_type"], r["parent_binary"], r["field"]) for r in ev_rows)
    for k, v in sorted(t.items(), key=lambda kv: tuple(map(str, kv[0]))):
        print("  ", k, v)
    print("\npod relation (event type, parent binary, relation, field):")
    for k, v in sorted(pods_c.items(), key=lambda kv: tuple(map(str, kv[0]))):
        print("  ", k, v)
    print("\nPID lookup against exact lookup (blocks with the field):")
    tot = [sum(v[0] for v in cb.values()), sum(v[1] for v in cb.values())]
    print("   differs", tot[0], "agrees", tot[1])


if __name__ == "__main__":
    main()
