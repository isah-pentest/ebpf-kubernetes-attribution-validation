#!/usr/bin/env python3
"""Recompute the numbers of the post hoc process-table dumps (manuscript Section 4.6, last paragraph, and the
matching sentences of Section 5.1 and the Conclusions) from the decoder outputs of the probe kit.
Standard library only; reads text files only; writes nothing.

usage
  python3 -I check_probe_numbers.py --auto DIR
  python3 -I check_probe_numbers.py --wsl F --wsl F --wsl F --pid1 F --sham F --alive F [--extras-pid1 F]

DIR (--auto) holds the text outputs of the probe sessions (PROBE-*). A file is a decoder output if it contains the
lines written by decode_execve_map.py ("keys: N entries ...", "records: ...", "ktime0_parents: ..."). The session is
read from the file name (PID1, SHAM, WSL-1c, WSL-1e, WSL-1f). Each session must have exactly one such file with two
dumps (t0, t1); if several files qualify, the one whose name contains "decode" is used.
--alive : the output of alive_keys.py (PROBE-HV.alive.txt); --extras-pid1 : the output of extra_entries.py (PID+1).

Exit status 0 only if every claim below equals the value in the manuscript. The expected values are written out
in EXPECT so that a change of the manuscript text must be matched by a change here.
"""
import argparse, glob, os, re, sys

RE_KEYS = re.compile(r"^keys: (\d+) entries")
RE_REC = re.compile(r"^records: startup scan (\d+) distinct PIDs, (\d+) are keys; kernel programs (\d+) distinct PIDs, (\d+) are keys")
RE_K0 = re.compile(r"^ktime0_parents: (\d+) distinct parent PIDs, (\d+) are keys")
RE_CAN = re.compile(r"^canary \(new process\): .* in keys: (True|False)")
RE_ALIVE = re.compile(r"^(\S+): kernel-recorded PIDs (\d+); alive at the dump (\d+); of these keys (\d+), not keys (\d+)")
RE_XH = re.compile(r"^(\S+): (\d+) entries, (\d+) scan PIDs, (\d+) entries that are not scan PIDs")
RE_XK = re.compile(r"^\s+key (\d+): .*")
RE_SESSION = re.compile(r"(PID1|SHAM|WSL-1[a-z])")

# manuscript v70, Section 4.6, "Post hoc process-table dumps"
EXPECT = {
    "wsl_sessions": ["WSL-1c", "WSL-1e", "WSL-1f"],
    "wsl_entries": (72, 77),            # "72--77 entries"
    "wsl_nonscan": (0, 4),              # "0--4 per dump not startup-scan PIDs"
    "wsl_kernel_pids": (281, 906),      # "none of 281--906 distinct PIDs in kernel records"
    "wsl_ktime0_parents": (78, 227),    # "or of 78--227 parent PIDs with kernel time 0 was a key"
    "pid1_entries": (31, 36), "pid1_scan": (30, 30),   # "30 scan entries and 1 and 6 others"
    "pid1_kernel_pids": (244, 482),     # "none of the 244 and 482 distinct PIDs in kernel records"
    "pid1_alive": (23, 24),             # "all 23 and 24 kernel-recorded processes alive at the dump"
    "pid1_ktime0_parents": (58, 85),    # "PID+1: 58 and 85 distinct parent PIDs"
    "sham_entries": (228, 228),         # "In sham (228 entries)"
    "sham_alive": (17, 24),             # "all 17 and 24 such processes were keys"
}


def parse_decode(path):
    """path: one file, or a list of files (the t0 and t1 outputs of one session, read in the order given)."""
    paths = path if isinstance(path, list) else [path]
    dumps, cur = [], None
    for ph in paths:
        with open(ph, errors="replace") as fh:
            lines = fh.readlines()
        for ln in lines:
            m = RE_KEYS.match(ln)
            if m:
                cur = {"entries": int(m.group(1))}
                dumps.append(cur)
                continue
            if cur is None:
                continue
            m = RE_REC.match(ln)
            if m:
                cur.update(scan=int(m.group(1)), scan_keys=int(m.group(2)),
                           kern=int(m.group(3)), kern_keys=int(m.group(4)))
                continue
            m = RE_K0.match(ln)
            if m:
                cur.update(k0=int(m.group(1)), k0_keys=int(m.group(2)))
                continue
            m = RE_CAN.match(ln)
            if m:
                cur["canary_key"] = (m.group(1) == "True")
    return dumps


def complete(dumps, name):
    need = ("entries", "scan", "scan_keys", "kern", "kern_keys", "k0", "k0_keys")
    if len(dumps) != 2:
        raise SystemExit(f"{name}: expected 2 dumps (t0, t1), found {len(dumps)}")
    for i, d in enumerate(dumps):
        miss = [k for k in need if k not in d]
        if miss:
            raise SystemExit(f"{name}: dump {i} lacks {miss}")
    return dumps


def find_sessions(directory):
    cands = {}
    for p in sorted(glob.glob(os.path.join(directory, "PROBE-*"))):
        if p.endswith(".tar") or os.path.isdir(p):
            continue
        m = RE_SESSION.search(os.path.basename(p))
        if not m:
            continue
        try:
            n = len(parse_decode(p))
        except OSError:
            continue
        if n:
            cands.setdefault(m.group(1), []).append(p)
    out = {}
    for s, files in cands.items():
        if len(files) > 1:
            dec = [f for f in files if "decode" in os.path.basename(f).lower()]
            tt = sorted(f for f in files if re.search(r"-t[01]\.txt$", os.path.basename(f)))
            files = dec or (tt if len(tt) == 2 else files)   # one combined file, or the t0 and t1 files of the session
        if len(files) == 2 and all(re.search(r"-t[01]\.txt$", os.path.basename(f)) for f in files):
            out[s] = files
        elif len(files) == 1:
            out[s] = files[0]
        else:
            raise SystemExit(f"session {s}: several files hold decoder output {[os.path.basename(f) for f in files]}; "
                             "name the files explicitly (--wsl/--pid1/--sham)")
    return out


def parse_alive(path):
    res = {}
    for ln in open(path, errors="replace"):
        m = RE_ALIVE.match(ln)
        if m:
            res[m.group(1)] = dict(kern=int(m.group(2)), alive=int(m.group(3)), yes=int(m.group(4)), no=int(m.group(5)))
    return res


def parse_extras(path):
    blocks, cur = [], None
    for ln in open(path, errors="replace"):
        m = RE_XH.match(ln)
        if m:
            cur = {"name": m.group(1), "entries": int(m.group(2)), "scan": int(m.group(3)),
                   "extra": int(m.group(4)), "lines": []}
            blocks.append(cur)
        elif cur is not None and RE_XK.match(ln):
            cur["lines"].append(ln)
    return blocks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--auto")
    ap.add_argument("--wsl", action="append", default=[])
    ap.add_argument("--pid1")
    ap.add_argument("--sham")
    ap.add_argument("--alive")
    ap.add_argument("--extras-pid1")
    a = ap.parse_args()
    files = {}
    alive_path, extras_path = a.alive, a.extras_pid1
    if a.auto:
        files = find_sessions(a.auto)
        alive_path = alive_path or next(iter(glob.glob(os.path.join(a.auto, "PROBE-HV*alive*"))), None)
        extras_path = extras_path or next(iter(glob.glob(os.path.join(a.auto, "PROBE-PID1*extras*"))), None)
    else:
        for p in a.wsl:
            m = RE_SESSION.search(os.path.basename(p))
            files[m.group(1) if m else p] = p
        if a.pid1:
            files["PID1"] = a.pid1
        if a.sham:
            files["SHAM"] = a.sham
    results, bad = [], 0

    def claim(text, got, want):
        nonlocal bad
        ok = got == want
        bad += (not ok)
        results.append((("OK  " if ok else "FAIL"), text, got, want))

    need = EXPECT["wsl_sessions"] + ["PID1", "SHAM"]
    missing = [s for s in need if s not in files]
    if missing:
        raise SystemExit(f"decoder output not found for {missing}")
    if not alive_path or not os.path.isfile(alive_path):
        raise SystemExit("output of alive_keys.py not found (--alive)")
    dump = {s: complete(parse_decode(files[s]), s) for s in need}

    # WSL2: six dumps from three sessions
    w = [d for s in EXPECT["wsl_sessions"] for d in dump[s]]
    rng = lambda v: (min(v), max(v))
    claim("WSL2 dumps read", len(w), 6)
    claim("WSL2 table entries (min, max)", rng([d["entries"] for d in w]), EXPECT["wsl_entries"])
    claim("WSL2 entries that are not startup-scan PIDs per dump (min, max)",
          rng([d["entries"] - d["scan"] for d in w]), EXPECT["wsl_nonscan"])
    claim("WSL2 startup-scan PIDs that are keys, all dumps", all(d["scan"] == d["scan_keys"] for d in w), True)
    claim("WSL2 distinct kernel-recorded PIDs (min, max)", rng([d["kern"] for d in w]), EXPECT["wsl_kernel_pids"])
    claim("WSL2 kernel-recorded PIDs that are keys (sum)", sum(d["kern_keys"] for d in w), 0)
    claim("WSL2 parent PIDs with kernel time 0 (min, max)", rng([d["k0"] for d in w]), EXPECT["wsl_ktime0_parents"])
    claim("WSL2 time-0 parent PIDs that are keys (sum)", sum(d["k0_keys"] for d in w), 0)

    # PID+1 and sham
    p, s = dump["PID1"], dump["SHAM"]
    claim("PID+1 table entries (t0, t1)", tuple(d["entries"] for d in p), EXPECT["pid1_entries"])
    claim("PID+1 startup-scan PIDs (t0, t1)", tuple(d["scan"] for d in p), EXPECT["pid1_scan"])
    claim("PID+1 non-scan entries (t0, t1)", tuple(d["entries"] - d["scan"] for d in p), (1, 6))
    claim("PID+1 distinct kernel-recorded PIDs (t0, t1)", tuple(d["kern"] for d in p), EXPECT["pid1_kernel_pids"])
    claim("PID+1 kernel-recorded PIDs that are keys (t0, t1)", tuple(d["kern_keys"] for d in p), (0, 0))
    claim("PID+1 probe process (canary) is a key (t0, t1)", tuple(d.get("canary_key") for d in p), (False, False))
    claim("PID+1 distinct time-0 parent PIDs (t0, t1)", tuple(d["k0"] for d in p), EXPECT["pid1_ktime0_parents"])
    claim("PID+1 time-0 parent PIDs that are keys (t0, t1)", tuple(d["k0_keys"] for d in p), (0, 0))
    claim("sham table entries (t0, t1)", tuple(d["entries"] for d in s), EXPECT["sham_entries"])
    claim("sham probe process (canary) is a key (t0, t1)", tuple(d.get("canary_key") for d in s), (True, True))
    claim("sham distinct time-0 parent PIDs (t0, t1)", tuple(d["k0"] for d in s), (0, 0))
    claim("sham kernel-recorded PIDs that are keys (t0, t1)", tuple(d["kern_keys"] for d in s), EXPECT["sham_alive"])

    al = parse_alive(alive_path)
    def pick(tag, t):
        for k, v in al.items():
            if tag in k and k.endswith(f"t{t}"):
                return v
        return None
    for tag, label, want in (("PID1", "PID+1", EXPECT["pid1_alive"]), ("SHAM", "sham", EXPECT["sham_alive"])):
        v = [pick(tag, 0), pick(tag, 1)]
        if None in v:
            raise SystemExit(f"alive_keys output lacks {tag} t0/t1")
        claim(f"{label} kernel-recorded processes alive at the dump (t0, t1)", tuple(x["alive"] for x in v), want)
        claim(f"{label} of these, keys (t0, t1)", tuple(x["yes"] for x in v), want if tag == "SHAM" else (0, 0))

    if extras_path and os.path.isfile(extras_path):
        ex = parse_extras(extras_path)
        claim("PID+1 extra-entry listing: blocks (t0, t1)", len(ex), 2)
        if len(ex) == 2:
            claim("PID+1 extra entries listed (t0, t1)", tuple(len(b["lines"]) for b in ex), (1, 6))
            claim("PID+1 each extra entry is a live host PID",
                  all(" live host PID " in l for b in ex for l in b["lines"]), True)
    else:
        results.append(("SKIP", "PID+1 extra-entry listing (extra_entries.py output not given)", "", ""))

    w1 = max(len(r[1]) for r in results)
    for st, text, got, want in results:
        print(f"{st}  {text:<{w1}}  got {got}" + ("" if st == "OK  " or st == "SKIP" else f"  expected {want}"))
    print(f"{len(results) - bad} of {len(results)} lines OK" + ("" if not bad else f"; {bad} FAIL"))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
