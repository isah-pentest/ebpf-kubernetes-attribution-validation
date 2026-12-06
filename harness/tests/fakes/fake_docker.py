#!/usr/bin/env python3
"""Stand-in for `docker exec <node> sh -c 'cat /var/log/tetragon/tetragon.log*'` in the
controller dry-run test. Turns witness lines into Tetragon-shaped process_exec records with
correct identities, plus one controller-style record per API exec (as Tetragon really does)."""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from fake_kubectl import PODS, STATE  # noqa: E402


def records():
    out = []
    for path in sorted(glob.glob(os.path.join(STATE, "*", "witness-*.jsonl"))):
        pod = os.path.basename(os.path.dirname(path))
        c = os.path.basename(path)[len("witness-"):-len(".jsonl")]
        cid = PODS[pod]["containers"][c][0]
        for line in open(path):
            w = json.loads(line)
            out.append({"process_exec": {"process": {
                "binary": "/witness", "arguments": f"--nonce {w['nonce']} --loc {w['location']}",
                "pid": w["pid_in_container"],  # one PID namespace in the test sandbox
                "pod": {"namespace": "attrib", "name": pod, "uid": PODS[pod]["uid"],
                        "container": {"id": "containerd://" + cid, "name": c, "pid": w["pid_in_container"]}}}},
                "node_name": "fake-node", "time": w["time_utc"]})
            out.append({"process_exec": {"process": {"binary": "/usr/local/bin/kubectl",
                                                     "arguments": f"exec {pod} -c {c} -- /witness --nonce {w['nonce']}",
                                                     "pid": 1}}, "node_name": "fake-node"})
    return out


if "tail" in sys.argv:            # follow mode: print new records as they appear
    import time
    seen = set()
    while True:
        for o in records():
            line = json.dumps(o, sort_keys=True)
            if line not in seen:
                seen.add(line)
                print(line, flush=True)
        time.sleep(0.05)
for o in records():
    print(json.dumps(o))
