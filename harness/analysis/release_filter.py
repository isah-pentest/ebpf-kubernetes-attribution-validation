#!/usr/bin/env python3
"""Release filter for evidence packages (manual v2.4, Section 11.7). Standard library only.

  release_filter.py --out DIR PKG.tar [PKG.tar ...]

The sealed packages stay private and unchanged. For each package this writes a filtered copy
<attempt>.release.tar (deterministic tar) and appends one line to DIR/release_manifest.jsonl
with the source and release SHA-256 and the per-event classes before and after filtering;
it refuses to write a copy whose scoring differs from the original.

What the copy holds
  export_window.jsonl / export_final.jsonl / export_arrivals.jsonl:
      only records of the contracted or lifecycle type whose binary is the witness and that
      carry a nonce of the plan, reduced to the fields in KEEP (identity, PIDs, namespaces,
      times, exec ids, flags, a parent-present marker); every other record is dropped and
      only counted (controller and other host processes) in release_note.json
  pods_before.json / pods_after.json: name, namespace, uid, container names and IDs, image
      IDs, phase, restart counts; host and node addresses removed
  metrics_*.txt: tetragon_* sample lines only, IPv4 addresses replaced by <ip>
  everything else in the package (plan, truth, events, witness files, run summary, verdicts,
      preflight, error): copied unchanged, after a check that it holds no flagged item
"""
import argparse
import hashlib
import io
import json
import os
import re
import sys
import tarfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scorer"))
sys.path.insert(0, HERE)
import attrib_scorer as S  # noqa: E402

CONTRACT = json.load(open(os.path.join(ROOT, "contract", "field_contract.v1.0.json")))
KEY = CONTRACT["contracted_record_key"]
LIFECYCLE = set(CONTRACT.get("lifecycle_record_keys", []))
KEEP = ("binary", "arguments", "pid", "exec_id", "parent_exec_id", "flags", "start_time", "ns",
        "pod.namespace", "pod.name", "pod.uid", "pod.container.id", "pod.container.name",
        "pod.container.pid", "pod.container.image.id", "pod.container.start_time", "docker")
IPV4 = re.compile(r"(?<![\d.])\d{1,3}(?:\.\d{1,3}){3}(?![\d.])")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def pick(obj, dotted):
    cur = obj
    for p in dotted.split("."):
        if not isinstance(cur, dict) or p not in cur:
            return None
        cur = cur[p]
    return cur


def put(obj, dotted, v):
    parts = dotted.split(".")
    for p in parts[:-1]:
        obj = obj.setdefault(p, {})
    obj[parts[-1]] = v


def filter_export(text, nonces):
    out, dropped = [], 0
    for line in text.splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        rkey = next((k for k in r if k == KEY or k in LIFECYCLE), None)
        body = r.get(rkey) if rkey else None
        proc = (body or {}).get("process", {})
        args = proc.get("arguments") or ""
        if (not body or proc.get("binary") != CONTRACT["witness_binary"]
                or not any(n in args for n in nonces)):
            dropped += 1
            continue
        p2 = {}
        for f in KEEP:
            v = pick(proc, f)
            if v is not None:
                put(p2, f, v)
        new = {rkey: {"process": p2, "parent_present": "parent" in body}, "time": r.get("time"),
               "node_name": r.get("node_name")}
        out.append(json.dumps(new, sort_keys=True))
    return ("\n".join(out) + ("\n" if out else "")), len(out), dropped


def filter_arrivals(text, nonces):
    rows = [l for l in text.splitlines() if l.strip() and json.loads(l).get("nonce") in nonces]
    return "\n".join(rows) + ("\n" if rows else "")


def filter_pods(text):
    pods = json.loads(text)
    items = []
    for p in pods.get("items", []):
        md, st = p.get("metadata", {}), p.get("status", {})
        items.append({"metadata": {k: md.get(k) for k in ("name", "namespace", "uid")},
                      "status": {"phase": st.get("phase"),
                                 "containerStatuses": [{k: c.get(k) for k in
                                                        ("name", "containerID", "imageID", "restartCount", "ready")}
                                                       for c in st.get("containerStatuses", [])]}})
    return json.dumps({"items": items}, indent=1, sort_keys=True) + "\n"


BINARY_LABEL = re.compile(r'binary="([^"]*)"')
SAMPLE = re.compile(r'^(\S+?)(\{.*\})?\s+(\S+)$')


def filter_metrics(text):
    """tetragon_* samples only; the per-binary label is kept for the workload binaries and
    folded into binary="other" for every other process (host paths); IPv4 replaced; samples
    that become identical after folding are summed."""
    sums, order = {}, []
    for l in text.splitlines():
        if not l.startswith("tetragon_"):
            continue
        l = BINARY_LABEL.sub(lambda m: m.group(0) if m.group(1) in ("/witness", "/trigger")
                             else 'binary="other"', IPV4.sub("<ip>", l))
        m = SAMPLE.match(l)
        if not m:
            continue
        key = m.group(1) + (m.group(2) or "")
        try:
            v = float(m.group(3))
        except ValueError:
            continue
        if key not in sums:
            order.append(key)
            sums[key] = 0.0
        sums[key] += v
    return "".join(f"{k} {sums[k]:g}\n" for k in order)


def score(truth, export):
    ev = S.Scorer(CONTRACT).score(truth, export, [])
    return [(e["nonce"], e["class"], tuple(sorted(e["flags"])), e.get("lifecycle_records", 0),
             tuple(sorted((e.get("pid_check") or {}).items()))) for e in ev]


def plan_nonces(path):
    with tarfile.open(path) as t:
        if "./plan.json" not in t.getnames():
            return None
        return {e["nonce"] for e in json.loads(t.extractfile("./plan.json").read())["events"]}


def release(path, outdir, terms, all_nonces=None):
    """all_nonces: nonces of every plan in the batch; used for block-final packages, which have
    no plan of their own (their export spans all runs of the block)."""
    import privacy_scan as P
    src = open(path, "rb").read()
    with tarfile.open(fileobj=io.BytesIO(src)) as t:
        members = {m.name: t.extractfile(m).read() for m in t.getmembers() if m.isfile()}
    plan = json.loads(members["./plan.json"]) if "./plan.json" in members else None
    nonces = {e["nonce"] for e in plan["events"]} if plan else set(all_nonces or ())
    if not nonces:
        raise SystemExit(f"{path}: no plan in the package and no batch nonces given")
    out, note = {}, {"source_package_sha256": sha(src), "dropped_records": {}, "kept_records": {}}
    for name, data in sorted(members.items()):
        text = data.decode(errors="replace")
        base = name[2:]
        if base in ("export_window.jsonl", "export_final.jsonl"):
            text, kept, dropped = filter_export(text, nonces)
            note["kept_records"][base], note["dropped_records"][base] = kept, dropped
        elif base == "export_arrivals.jsonl":
            text = filter_arrivals(text, nonces)
        elif base in ("pods_before.json", "pods_after.json"):
            text = filter_pods(text)
        elif base.startswith("metrics_"):
            text = filter_metrics(text)
        elif base in ("contents.sha256", "config.json"):
            continue          # contents.sha256 is rebuilt; config holds local command paths only
        out[base] = text.encode()
    flagged = {n: P.scan(b, terms) for n, b in out.items()}
    flagged = {n: h for n, h in flagged.items() if h}
    if flagged:
        raise SystemExit(f"{path}: identifying items remain after filtering: {flagged}")
    if "truth.jsonl" in out:          # scoring must not change
        truth = [json.loads(l) for l in members["./truth.jsonl"].decode().splitlines()]
        orig = [json.loads(l) for l in members.get("./export_window.jsonl", b"").decode().splitlines() if l.strip()]
        filt = [json.loads(l) for l in out.get("export_window.jsonl", b"").decode().splitlines() if l.strip()]
        before, after = score(truth, orig), score(truth, filt)
        if before != after:
            raise SystemExit(f"{path}: scoring differs after filtering")
        note["events_scored_identically"] = len(before)
    out["release_note.json"] = (json.dumps(note, indent=1, sort_keys=True) + "\n").encode()
    out["contents.sha256"] = "".join(f"{sha(b)}  ./{n}\n" for n, b in sorted(out.items())).encode()
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.GNU_FORMAT) as t:
        for n in sorted(out):
            ti = tarfile.TarInfo("./" + n)
            ti.size, ti.mtime, ti.uid, ti.gid, ti.mode = len(out[n]), 0, 0, 0, 0o444
            t.addfile(ti, io.BytesIO(out[n]))
    rel = buf.getvalue()
    attempt = plan["attempt_id"] if plan else os.path.basename(path)[:-len(".package.tar")]
    dst = os.path.join(outdir, f"{attempt}.release.tar")
    with open(dst, "wb") as f:
        f.write(rel)
    entry = {"attempt": attempt, "source_sha256": sha(src), "release_sha256": sha(rel),
             "kept_records": note["kept_records"], "dropped_records": note["dropped_records"],
             "events_scored_identically": note.get("events_scored_identically")}
    with open(os.path.join(outdir, "release_manifest.jsonl"), "a") as f:
        f.write(json.dumps(entry, sort_keys=True) + "\n")
    return entry


def main():
    ap = argparse.ArgumentParser(description="release filter")
    ap.add_argument("--out", required=True)
    ap.add_argument("--terms", required=True, help="private terms file (as for privacy_scan.py)")
    ap.add_argument("packages", nargs="+")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    terms = [l.strip() for l in open(a.terms) if l.strip()]
    batch = set()
    for p in a.packages:
        batch |= plan_nonces(p) or set()
    for p in a.packages:
        e = release(p, a.out, terms, batch)
        print(e["attempt"], "kept", e["kept_records"], "dropped", e["dropped_records"],
              "scored identically", e["events_scored_identically"], e["release_sha256"][:12])


if __name__ == "__main__":
    main()
