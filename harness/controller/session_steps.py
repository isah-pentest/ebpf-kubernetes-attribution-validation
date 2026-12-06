#!/usr/bin/env python3
"""Steps of one confirmatory session from the frozen schedule (manual v2.4; Stage E).

  session_steps.py SCHEDULE.json PLANDIR SESSION-ID

Prints one line per step: `WRAP <sham|pid1|off>` (E2 condition switch on frx-hv) or
`BLOCK <block-id> <step> ...`, where a step is a plan path, selftest:<plan path> or
fault:<meta-off|sensor-off>, in the order fixed by the schedule. Exits 1 for an unknown session.
"""
import json
import os
import sys


def steps(schedule, plandir, sid):
    for s in schedule["e1_e3_sessions"] + schedule["e2_sessions"]:
        if s["session"] != sid:
            continue
        out = []
        for b in s["blocks"]:
            if b["experiment"] == "E2":
                out.append(f"WRAP {b['condition'].lower()}")
            runs = {r.rsplit("-", 1)[1]: os.path.join(plandir, f"{r}.plan.json") for r in b["runs"]}
            parts = []
            if b["experiment"] == "E2":
                parts.append(f"chain:{b['condition'].lower()}")
            elif b["experiment"] == "E1":
                parts.append("chain:record" if b["arm"] == "WSL" else "chain:unwrapped")
            for st in b["steps"]:
                kind, arg = st.split(" ", 1)
                parts.append({"run": runs.get(arg), "selftest": f"selftest:{runs.get(arg)}",
                              "fault": f"fault:{arg}"}[kind])
            out.append("BLOCK " + b["block"] + " " + " ".join(parts))
        if any(l.startswith("WRAP") for l in out):
            out.append("WRAP off")
        return out
    return None


def main():
    sch = json.load(open(sys.argv[1]))
    out = steps(sch, sys.argv[2], sys.argv[3])
    if out is None:
        print(f"unknown session {sys.argv[3]}", file=sys.stderr)
        return 1
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
