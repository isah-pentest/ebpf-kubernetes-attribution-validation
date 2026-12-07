#!/usr/bin/env python3
"""Attribution scorer (manual v2.0, Section 6). Python standard library only.

Inputs
  --contract     field contract JSON (Q4)
  --truth        ground truth JSONL, one line per intended event:
                 {"nonce", "location", "event_type", "verified", "oracle_subset",
                  "identity": {namespace, pod_name, pod_uid, container_id, container_name},
                  "expected_pids": {<pid field path>: int or null}}
  --records      sensor records collected inside the window (JSONL, raw export lines)
  --late         optional: sensor records that arrived after the window (JSONL)
Outputs
  --out-events   one JSON line per intended event with class, flags and details
  --out-summary  counts, metrics and input hashes (JSON)

Classes: C, M, U, L for verified events; X for unverified events.
Only records of the contracted type whose binary is the witness count as observations;
other records carrying a nonce (for example the controller's own kubectl or curl
commands, which Tetragon also sees) are counted as controller_records, never scored.
Event rule: any M record -> M; else any U record and no C record -> U; else C.
Flags: contradiction (C and M), duplicate (>1 contracted record), incomplete_duplicate
(C and U), late_only (no record in window, at least one late), multi_nonce_record.

v1.1 refactor (behaviour-preserving): the two assumptions about the sensor's record
format, namely where the event-type key sits in a raw record and how a dotted field path
is resolved, are isolated in an adapter object (see JsonEnvelopeAdapter and
framework/FRAMEWORK.md). The classes, the event rule, the flags and every output byte are
unchanged for the Tetragon 1.8.0 contract; the unchanged v1.0.0 test file passes against
this module.
"""
import argparse
import hashlib
import json
import sys

IDENTITY_KEYS = ("namespace", "pod_name", "pod_uid", "container_id", "container_name")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_jsonl(path):
    out = []
    if path is None:
        return out
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise SystemExit(f"{path}: line {n}: invalid JSON: {e}")
    return out


def get_path(obj, dotted):
    cur = obj
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def normalise_cid(value, rules):
    if value is None:
        return None
    v = str(value)
    if rules.get("strip_runtime_prefix") and "://" in v:
        v = v.split("://", 1)[1]
    if rules.get("lowercase"):
        v = v.lower()
    return v


class JsonEnvelopeAdapter:
    """Default adapter, the format of Tetragon 1.8.0 JSON export lines.

    Each raw record is a JSON object whose top-level key names the event type
    (contracted_record_key or one of lifecycle_record_keys); the value is the event body.
    Fields inside the body are addressed by dotted paths from the contract.

    An adapter provides:
      split(rec) -> (record_key, body) or None   # None: not an event of interest
      get(body, dotted_path) -> value or None
    """
    name = "json-envelope"

    def __init__(self, contract):
        self.key = contract["contracted_record_key"]
        self.lifecycle = set(contract.get("lifecycle_record_keys", []))

    def split(self, rec):
        if not isinstance(rec, dict):
            return None
        rkey = next((k for k in rec if k == self.key or k in self.lifecycle), None)
        if rkey is None:
            return None
        return rkey, rec[rkey]

    def get(self, body, dotted):
        return get_path(body, dotted)


ADAPTERS = {JsonEnvelopeAdapter.name: JsonEnvelopeAdapter}


class Scorer:
    def __init__(self, contract, adapter=None):
        self.c = contract
        self.adapter = adapter if adapter is not None else JsonEnvelopeAdapter(contract)
        self.key = contract["contracted_record_key"]
        self.lifecycle = set(contract.get("lifecycle_record_keys", []))
        self.nonce_field = contract["nonce_field"]
        self.pod_object = contract["pod_object"]
        self.binary_field = contract["binary_field"]
        self.witness_binary = contract["witness_binary"]
        self.fields = contract["identity_fields"]
        self.cid_rules = contract.get("container_id_normalisation", {})

    # --- record-level -------------------------------------------------
    def record_identity(self, body):
        return {k: self.adapter.get(body, self.fields[k]) for k in IDENTITY_KEYS}

    def ids_equal(self, key, observed, expected):
        if key == "container_id":
            o = normalise_cid(observed, self.cid_rules)
            e = normalise_cid(expected, self.cid_rules)
            m = self.cid_rules.get("min_prefix_match_length")
            if m and o is not None and e is not None and len(o) >= m and len(o) < len(e):
                return e.startswith(o)
            return o == e
        return observed == expected

    def compared_keys(self):
        return IDENTITY_KEYS

    def classify_record(self, body, truth_identity):
        ident = self.record_identity(body)
        if self.adapter.get(body, self.pod_object) is None:
            return "U", ident, "host_level"
        keys = self.compared_keys()
        if any(ident[k] in (None, "") for k in keys):
            return "U", ident, "missing_field"
        if all(self.ids_equal(k, ident[k], truth_identity[k]) for k in keys):
            return "C", ident, None
        return "M", ident, None

    def combine(self, classes):
        if "M" in classes:
            return "M"
        if "U" in classes and "C" not in classes:
            return "U"
        return "C"

    # --- event-level --------------------------------------------------
    def score(self, truth, records, late):
        nonces = [t["nonce"] for t in truth]
        if len(set(nonces)) != len(nonces):
            raise SystemExit("nonce collision in ground truth")
        locations = {}
        for t in truth:
            locations.setdefault(t["location"], t["identity"])

        index, late_index, lifecycle_count, multi = {}, {}, {}, set()
        controller_count = {}
        for target, src in ((index, records), (late_index, late)):
            for rec in src:
                # the event-type key; Tetragon lines also carry node_name, time, node_labels
                parts = self.adapter.split(rec)
                if parts is None:
                    continue
                rkey, body = parts
                args = self.adapter.get(body, self.nonce_field) or ""
                hits = [n for n in nonces if n in args]
                is_witness = self.adapter.get(body, self.binary_field) == self.witness_binary
                if is_witness and len(hits) > 1:
                    multi.update(hits)
                for n in hits:
                    if rkey == self.key and not is_witness:
                        if target is index:
                            controller_count[n] = controller_count.get(n, 0) + 1
                        continue
                    if rkey == self.key:
                        target.setdefault(n, []).append(body)
                    elif rkey in self.lifecycle and is_witness and target is index:
                        lifecycle_count[n] = lifecycle_count.get(n, 0) + 1

        events = []
        for t in truth:
            n = t["nonce"]
            ev = {"nonce": n, "location": t["location"], "event_type": t["event_type"],
                  "flags": [], "lifecycle_records": lifecycle_count.get(n, 0),
                  "controller_records": controller_count.get(n, 0)}
            if n in multi:
                ev["flags"].append("multi_nonce_record")
            if not t.get("verified", False):
                ev["class"] = "X"
                events.append(ev)
                continue
            bodies = index.get(n, [])
            if not bodies:
                ev["class"] = "L"
                if late_index.get(n):
                    ev["flags"].append("late_only")
                events.append(ev)
                continue
            rec_classes, details = [], []
            for b in bodies:
                cls, ident, why = self.classify_record(b, t["identity"])
                rec_classes.append(cls)
                d = {"class": cls}
                if why:
                    d["reason"] = why
                if cls == "M":
                    d["matches_location"] = self.match_location(ident, locations)
                details.append(d)
            ev["class"] = self.combine(rec_classes)
            ev["records"] = details
            if len(bodies) > 1:
                ev["flags"].append("duplicate")
            if "C" in rec_classes and "M" in rec_classes:
                ev["flags"].append("contradiction")
            if "C" in rec_classes and "U" in rec_classes:
                ev["flags"].append("incomplete_duplicate")
            if t.get("oracle_subset"):
                ev["pid_check"] = self.pid_check(bodies, t.get("expected_pids", {}))
            events.append(ev)
        return events

    def match_location(self, ident, locations):
        for loc, lid in locations.items():
            if all(self.ids_equal(k, ident[k], lid[k]) for k in IDENTITY_KEYS):
                return loc
        return "unknown"

    def pid_check(self, bodies, expected):
        out = {}
        for path, value in expected.items():
            if value is None:
                continue
            seen = [self.adapter.get(b, path) for b in bodies]
            out[path] = all(s == value for s in seen)
        return out


def summarise(events):
    counts = {k: 0 for k in ("C", "U", "M", "L", "X")}
    flags = {}
    pid_eval = pid_ok = 0
    for e in events:
        counts[e["class"]] += 1
        for f in e["flags"]:
            flags[f] = flags.get(f, 0) + 1
        for ok in e.get("pid_check", {}).values():
            pid_eval += 1
            pid_ok += int(ok)
    n = counts["C"] + counts["U"] + counts["M"] + counts["L"]
    observed = counts["C"] + counts["U"] + counts["M"]

    def r(a, b):
        return None if b == 0 else a / b

    return {
        "counts": counts, "flags": flags, "N_verified": n,
        "intended": n + counts["X"],
        "metrics": {
            "fidelity_F": r(counts["C"], n),
            "recovery": r(observed, n),
            "conditional_accuracy": r(counts["C"], observed),
            "M_rate": r(counts["M"], n), "U_rate": r(counts["U"], n),
            "L_rate": r(counts["L"], n),
            "contradiction_rate": r(flags.get("contradiction", 0), n),
            "pid_consistency": r(pid_ok, pid_eval),
            "verification_rate": r(n, n + counts["X"]),
            "F_prime_S6": r(counts["C"], n + counts["X"]),
        },
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--contract", required=True)
    ap.add_argument("--truth", required=True)
    ap.add_argument("--records", required=True)
    ap.add_argument("--late")
    ap.add_argument("--adapter", default=JsonEnvelopeAdapter.name, choices=sorted(ADAPTERS))
    ap.add_argument("--out-events", required=True)
    ap.add_argument("--out-summary", required=True)
    a = ap.parse_args(argv)
    with open(a.contract, encoding="utf-8") as f:
        contract = json.load(f)
    events = Scorer(contract, ADAPTERS[a.adapter](contract)).score(read_jsonl(a.truth), read_jsonl(a.records), read_jsonl(a.late))
    with open(a.out_events, "w", encoding="utf-8") as f:
        for e in events:
            f.write(json.dumps(e, sort_keys=True) + "\n")
    summary = summarise(events)
    summary["inputs_sha256"] = {k: sha256_file(p) for k, p in
                                (("contract", a.contract), ("truth", a.truth),
                                 ("records", a.records), ("late", a.late)) if p}
    summary["scorer_sha256"] = sha256_file(__file__)
    with open(a.out_summary, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, sort_keys=True)
    print(json.dumps(summary["counts"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
