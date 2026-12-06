#!/usr/bin/env python3
"""Stand-in for kubectl in the controller dry-run test. Runs the real witness and trigger
binaries locally; state (witness files, pod identities) lives under FAKE_STATE."""
import json
import os
import sys

STATE = os.environ["FAKE_STATE"]
PODS = {
    "target": {"uid": "uid-target-0001", "containers": {"a": ("c" * 64, 8080, "T-a"), "b": ("d" * 64, 8081, "T-b")}},
    "decoy": {"uid": "uid-decoy-0001", "containers": {"a": ("e" * 64, 8080, "D")}},
}


def wfile(pod, container):
    os.makedirs(os.path.join(STATE, pod), exist_ok=True)
    return os.path.join(STATE, pod, f"witness-{container}.jsonl")


def main(argv):
    if "-n" in argv:
        i = argv.index("-n"); ns = argv[i + 1]; argv = argv[:i] + argv[i + 2:]
    else:
        ns = "default"
    if argv[:2] == ["get", "pods"] and "-l" in argv and "json" in argv:   # sensor status
        off = os.environ.get("FAKE_SENSOR_OFF") == "1"
        print(json.dumps({"items": [] if off else [{"metadata": {"name": "tetragon-fake"},
                          "status": {"phase": "Running", "containerStatuses": [{"ready": True}]}}]}))
        return 0
    if argv[:2] == ["get", "pods"] and "json" in argv:
        items = []
        for name, p in PODS.items():
            items.append({"metadata": {"name": name, "namespace": ns, "uid": p["uid"]},
                          "status": {"containerStatuses": [
                              {"name": c, "containerID": "containerd://" + cid}
                              for c, (cid, _, _) in p["containers"].items()]}})
        print(json.dumps({"items": items}))
        return 0
    if argv[:2] == ["get", "pods"] and "-l" in argv:
        print("tetragon-fake", end="")
        return 0
    if argv[:2] == ["get", "--raw"]:
        print("tetragon_events_total 1")
        return 0
    if argv[0] == "port-forward":
        pod = argv[1].split("/", 1)[1]
        local, remote = argv[2].split(":")
        for c, (_, port, loc) in PODS[pod]["containers"].items():
            if str(port) == remote:
                env = dict(os.environ, ATTRIB_LOCATION=loc, ATTRIB_WITNESS_FILE=wfile(pod, c),
                           ATTRIB_LISTEN=f"127.0.0.1:{local}")
                os.execve(os.environ["FAKE_TRIGGER"], [os.environ["FAKE_TRIGGER"]], env)
        return 1
    if argv[0] == "exec":
        pod = argv[1]; c = argv[argv.index("-c") + 1]
        cmd = argv[argv.index("--") + 1:]
        cmd[cmd.index("--out") + 1] = wfile(pod, c)
        os.execv("/witness", ["/witness"] + cmd[1:])
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
