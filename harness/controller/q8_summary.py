#!/usr/bin/env python3
"""Q8 timing summary (manual v2.3, Section 10). Standard library only.

  q8_summary.py PACKAGE.tar [PACKAGE.tar ...]

Reads run_summary.json (written with "watch_export": true) from each sealed package and
prints per-run latencies and the values Q8 derives from the largest ones:
  spacing = 2 x largest execution latency (issue -> completion; non-held events),
  window  = 3 x largest end-of-run export latency,
both rounded up to whole seconds. Packages from all arms go into one call, because the
values must be identical everywhere.
"""
import json
import math
import sys
import tarfile


def main(paths):
    rows, lat_max, end_max, exe_max = [], 0.0, 0.0, 0.0
    for p in paths:
        with tarfile.open(p) as t:
            s = json.loads(t.extractfile("./run_summary.json").read().decode())
        tm = s.get("timing")
        if not tm or "latency_max_s" not in tm:
            rows.append((s["attempt_id"], "no timing (watch_export off or nothing arrived)"))
            continue
        lat_max = max(lat_max, tm["latency_max_s"])
        exe_max = max(exe_max, tm.get("exec_latency_max_s", 0.0))
        end_max = max(end_max, tm["end_of_run_latency_s"])
        rows.append((s["attempt_id"], f"events {tm['events']} arrived {tm['arrived']} missing {tm['missing']} "
                     f"latency min/median/max {tm['latency_min_s']:.3f}/{tm['latency_median_s']:.3f}/"
                     f"{tm['latency_max_s']:.3f} s; execution max {tm.get('exec_latency_max_s', float('nan')):.3f} s; end-of-run {tm['end_of_run_latency_s']:.3f} s"))
    for r in rows:
        print(*r)
    print(json.dumps({"largest_execution_latency_s": round(exe_max, 3),
                      "largest_export_latency_s": round(lat_max, 3),
                      "largest_end_of_run_latency_s": round(end_max, 3),
                      "spacing_s": max(1, math.ceil(2 * exe_max)),
                      "window_s": max(1, math.ceil(3 * end_max))}))


if __name__ == "__main__":
    main(sys.argv[1:])
