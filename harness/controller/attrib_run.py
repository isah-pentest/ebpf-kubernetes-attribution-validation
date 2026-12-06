#!/usr/bin/env python3
"""Run controller for the eBPF Process Attribution study (manual v2.2, Sections 5, 6, 11).
Python standard library only; runs inside the arm, next to its kind cluster.

  attrib_run.py run --config CFG --plan PLAN --staging DIR [--note TEXT]
  attrib_run.py collect-final --config CFG --staging DIR --block-id ID
  attrib_run.py recover --staging DIR --attempt-id ID --reason TEXT   (after an interrupted run)

For one run it: starts port-forwards to the three locations; fires every planned event in
order (API exec through `kubectl exec`, in-pod child through the trigger's /fire endpoint);
reads the PID oracle on this host while oracle-subset witnesses are held; waits the
collection window; collects witness files, the Tetragon export, sensor metrics and pod
identities before and after; writes ground truth in the scorer's format; seals the package
(manual 11.3) and appends its state changes to the arm's local log.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.request

NONCE_RE = re.compile(r"^[0-9a-f]{32}$")
NONCE_ANY = re.compile(r"[0-9a-f]{32}")
STOP_TAIL = ('for d in /proc/[0-9]*; do c=$(tr "\\0" " " < $d/cmdline 2>/dev/null); '
             'case "$c" in "tail -F -n 0 /var/log/tetragon/tetragon.log"*) kill ${d#/proc/} ;; esac; done; true')
# inode of the kernel's initial PID namespace (PROC_PID_INIT_INO); fixed by the kernel
INITIAL_PID_NS = "pid:[4026531836]"


def utc():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def write_json(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, sort_keys=True)


def append_jsonl(path, obj):
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj, sort_keys=True) + "\n")
        f.flush()
        os.fsync(f.fileno())


class Controller:
    def __init__(self, cfg):
        self.cfg = cfg
        self.kubectl = cfg["kubectl"]
        self.docker = cfg.get("docker", ["docker"])
        self.ns = cfg["namespace"]
        self.loc = cfg["locations"]            # location -> pod, container, remote_port, local_port, witness_file
        self.pf = {}

    # ---- helpers ------------------------------------------------------------------
    def run_cmd(self, args, timeout=60, check=True):
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        if check and r.returncode != 0:
            raise RuntimeError(f"command failed ({r.returncode}): {' '.join(args)}\n{r.stderr.strip()}")
        return r

    def k(self, *args, timeout=60, check=True):
        return self.run_cmd(self.kubectl + list(args), timeout=timeout, check=check)

    # ---- port-forwards to the trigger of each location ----------------------------
    def start_port_forwards(self):
        for name, l in self.loc.items():
            p = subprocess.Popen(self.kubectl + ["-n", self.ns, "port-forward", f"pod/{l['pod']}",
                                                 f"{l['local_port']}:{l['remote_port']}"],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.pf[name] = p
        deadline = time.time() + self.cfg.get("port_forward_timeout_s", 20)
        pending = set(self.loc)
        while pending and time.time() < deadline:
            for name in list(pending):
                try:
                    with urllib.request.urlopen(self.url(name, "/healthz"), timeout=2) as r:
                        if r.status == 200:
                            pending.discard(name)
                except Exception:
                    pass
            time.sleep(0.3)
        if pending:
            self.stop_port_forwards()
            raise RuntimeError(f"port-forward not ready: {sorted(pending)}")

    def stop_port_forwards(self):
        for p in self.pf.values():
            p.terminate()
        for p in self.pf.values():
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                p.kill()
        self.pf = {}

    def url(self, name, path):
        return f"http://127.0.0.1:{self.loc[name]['local_port']}{path}"

    # ---- events -------------------------------------------------------------------
    def fire(self, ev, hold_ms, result):
        l = self.loc[ev["location"]]
        result["issue_utc"] = utc()
        result["issue_epoch"] = time.time()
        if ev["event_type"] == "api_exec":
            args = self.kubectl + ["-n", self.ns, "exec", l["pod"], "-c", l["container"], "--",
                                   "/witness", "--nonce", ev["nonce"], "--out", l["witness_file"],
                                   "--loc", ev["location"]]
            if hold_ms:
                args += ["--hold-ms", str(hold_ms)]
            r = subprocess.run(args, capture_output=True, text=True,
                               timeout=self.cfg.get("event_timeout_s", 60))
            result["exit_code"] = r.returncode
            result["transport"] = "kubectl-exec"
            if r.returncode != 0:
                result["stderr"] = r.stderr.strip()[-500:]
        else:
            req = urllib.request.Request(
                self.url(ev["location"], f"/fire?nonce={ev['nonce']}&hold_ms={hold_ms}"), method="POST")
            try:
                with urllib.request.urlopen(req, timeout=self.cfg.get("event_timeout_s", 60)) as r:
                    body = json.loads(r.read().decode())
                result["exit_code"] = body.get("exit_code", -1)
            except Exception as e:
                result["exit_code"] = -1
                result["stderr"] = str(e)[-500:]
            result["transport"] = "trigger-http"
        result["done_utc"] = utc()
        result["done_epoch"] = time.time()

    def oracle(self, nonce, deadline):
        """Find the held witness on this host's /proc and read NSpid, cgroup and namespaces."""
        proc = self.cfg.get("oracle_proc", "/proc")
        needle = ("--nonce\0" + nonce).encode()
        while time.time() < deadline:
            for pid in os.listdir(proc):
                if not pid.isdigit():
                    continue
                try:
                    with open(f"{proc}/{pid}/cmdline", "rb") as f:
                        cmd = f.read()
                    if needle not in cmd or not cmd.split(b"\0")[0].endswith(b"/witness"):
                        continue
                    with open(f"{proc}/{pid}/status") as f:
                        status = f.read()
                    with open(f"{proc}/{pid}/cgroup") as f:
                        cgroup = f.read().strip()
                except (FileNotFoundError, ProcessLookupError, PermissionError):
                    continue
                nspid = next((l.split()[1:] for l in status.splitlines() if l.startswith("NSpid:")), [])
                ns = {}
                for n in ("pid", "mnt", "cgroup"):
                    try:
                        ns[n] = os.readlink(f"{proc}/{pid}/ns/{n}")
                    except OSError:
                        ns[n] = None
                return {"found": True, "read_utc": utc(), "pid_at_vantage": int(pid),
                        "nspid": [int(x) for x in nspid], "cgroup": cgroup, "ns": ns}
            time.sleep(0.01)
        return {"found": False}

    # ---- collection ---------------------------------------------------------------
    def pods_snapshot(self):
        r = self.k("-n", self.ns, "get", "pods", "-o", "json")
        return json.loads(r.stdout)

    def identities(self, pods):
        out = {}
        by_pod = {p["metadata"]["name"]: p for p in pods["items"]}
        for name, l in self.loc.items():
            p = by_pod[l["pod"]]
            cs = {c["name"]: c for c in p["status"].get("containerStatuses", [])}[l["container"]]
            out[name] = {"namespace": p["metadata"]["namespace"], "pod_name": p["metadata"]["name"],
                         "pod_uid": p["metadata"]["uid"], "container_id": cs.get("containerID"),
                         "container_name": l["container"]}
        return out

    def metrics(self):
        r = self.k("-n", "kube-system", "get", "pods", "-l", "app.kubernetes.io/name=tetragon",
                   "-o", "jsonpath={.items[*].metadata.name}", check=False)
        pod = r.stdout.strip().split(" ")[0] if r.returncode == 0 else ""
        if not pod:
            return "# metrics unavailable: no tetragon pod\n"
        r = self.k("get", "--raw", f"/api/v1/namespaces/kube-system/pods/{pod}:2112/proxy/metrics",
                   check=False)
        return r.stdout if r.returncode == 0 else f"# metrics unavailable: {r.stderr.strip()}\n"

    # ---- export watcher (Q8 timing; optional) -------------------------------------
    def start_watch(self, nonces):
        """Follow the export file and record when each witness record carrying a planned
        nonce first appears (arrival time on this host). Diagnostic only."""
        node = self.cfg["node_container"]
        self.arrivals, wanted = [], set(nonces)
        self.watch = subprocess.Popen(self.docker + ["exec", node, "tail", "-F", "-n", "0",
                                                     "/var/log/tetragon/tetragon.log"],
                                      stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)

        def reader():
            for line in self.watch.stdout:
                t = time.time()
                if '"/witness"' not in line:
                    continue
                for n in NONCE_ANY.findall(line):
                    if n in wanted:
                        self.arrivals.append({"nonce": n, "arrival_epoch": t, "arrival_utc": utc()})
        self.watch_thread = threading.Thread(target=reader, daemon=True)
        self.watch_thread.start()

    def stop_watch(self):
        if getattr(self, "watch", None):
            self.watch.terminate()
            try:
                self.watch.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.watch.kill()
            self.watch_thread.join(timeout=5)
            self.watch = None
            # the tail started by `docker exec` outlives its client: stop it inside the node
            self.run_cmd(self.docker + ["exec", self.cfg["node_container"], "sh", "-c", STOP_TAIL],
                         timeout=20, check=False)
        return getattr(self, "arrivals", [])

    def export(self):
        node = self.cfg["node_container"]
        r = self.run_cmd(self.docker + ["exec", node, "sh", "-c",
                                        "cat /var/log/tetragon/tetragon.log*"], timeout=300)
        return r.stdout

    def witness_files(self):
        out = {}
        for name in self.loc:
            with urllib.request.urlopen(self.url(name, "/witness"), timeout=30) as r:
                out[name] = r.read().decode()
        return out


def export_timing(plan, results, arrivals, last_event_epoch):
    """Q8: execution latency (event issued -> completed, sets the spacing), export latency
    (event completed -> its witness record first appears in the export file) and end-of-run
    latency (last first-arrival - completion of the last event, sets the window)."""
    first = {}
    for a in arrivals:
        first.setdefault(a["nonce"], a["arrival_epoch"])
    lat, exe = [], []
    for ev in plan["events"]:
        r = results.get(ev["seq"], {})
        if "done_epoch" in r and "issue_epoch" in r and not ev["oracle"]:
            exe.append(r["done_epoch"] - r["issue_epoch"])   # held oracle events excluded
        if ev["nonce"] in first and "done_epoch" in r:
            lat.append(first[ev["nonce"]] - r["done_epoch"])
    out = {"events": len(plan["events"]), "arrived": len(first),
           "missing": len(plan["events"]) - len(first)}
    if exe:
        e = sorted(exe)
        out.update({"exec_latency_max_s": e[-1], "exec_latency_median_s": e[len(e) // 2]})
    if lat:
        s = sorted(lat)
        out.update({"latency_max_s": s[-1], "latency_median_s": s[len(s) // 2],
                    "latency_min_s": s[0],
                    "end_of_run_latency_s": max(first.values()) - last_event_epoch})
    return out


def build_truth(plan, results, witness, ids_before, ids_after):
    lines = {}
    for loc, text in witness.items():
        for l in text.splitlines():
            if l.strip():
                w = json.loads(l)
                lines.setdefault(w["nonce"], []).append(w)
    truth = []
    for ev in plan["events"]:
        r = results[ev["seq"]]
        w = [x for x in lines.get(ev["nonce"], []) if x["location"] == ev["location"]]
        verified = r.get("exit_code") == 0 and len(w) == 1
        ident = ids_before[ev["location"]]
        t = {"nonce": ev["nonce"], "location": ev["location"], "event_type": ev["event_type"],
             "seq": ev["seq"], "verified": verified, "oracle_subset": bool(ev["oracle"]),
             "identity": ident,
             "identity_unchanged": ids_before[ev["location"]] == ids_after[ev["location"]],
             "expected_pids": {}}
        if w:
            t["witness"] = w[0]
            t["expected_pids"]["process.pod.container.pid"] = w[0]["pid_in_container"]
        if ev["oracle"]:
            o = r.get("oracle", {"found": False})
            t["oracle"] = o
            # process.pid (host PID) is checkable only when the oracle reads from the kernel's
            # initial PID namespace; elsewhere (e.g. inside WSL) it is recorded as not evaluable.
            if o.get("found") and o.get("vantage_pid_ns") == INITIAL_PID_NS and o.get("nspid"):
                t["expected_pids"]["process.pid"] = o["nspid"][0]
            else:
                t["process_pid_evaluable"] = False
        if not verified:
            t["unverified_reason"] = ("exit_code" if r.get("exit_code") != 0 else
                                      f"witness_lines={len(w)}")
        truth.append(t)
    return truth


def seal(staging, attempt_id):
    d = os.path.join(staging, attempt_id)
    files = sorted(os.path.relpath(os.path.join(r, f), d) for r, _, fs in os.walk(d) for f in fs
                   if f != "contents.sha256")
    with open(os.path.join(d, "contents.sha256"), "w") as out:
        for f in files:
            out.write(f"{sha256_file(os.path.join(d, f))}  ./{f}\n")
    tar = os.path.join(staging, f"{attempt_id}.package.tar")
    subprocess.run(["tar", "--sort=name", "--mtime=@0", "--owner=0", "--group=0", "--numeric-owner",
                    "-cf", tar, "-C", d, "."], check=True)
    digest = sha256_file(tar)
    side = os.path.join(staging, f"{attempt_id}.package.sha256")
    with open(side, "w") as f:
        f.write(f"{digest}  {attempt_id}.package.tar\n")
    os.chmod(tar, 0o444)
    os.chmod(side, 0o444)
    return digest


def cmd_run(a):
    cfg = json.load(open(a.config))
    plan = json.load(open(a.plan))
    attempt = plan["attempt_id"]
    for ev in plan["events"]:
        assert NONCE_RE.match(ev["nonce"]), ev
    os.makedirs(a.staging, exist_ok=True)
    log = os.path.join(a.staging, "local_log.jsonl")
    d = os.path.join(a.staging, attempt)
    if os.path.exists(d):
        sys.exit(f"{d} exists: an attempt is never overwritten")
    os.makedirs(d)
    shutil.copy(a.plan, os.path.join(d, "plan.json"))
    if os.environ.get("ATTRIB_EXTRA_FILE"):       # e.g. the self-test preflight record
        shutil.copy(os.environ["ATTRIB_EXTRA_FILE"], os.path.join(d, os.environ.get("ATTRIB_EXTRA_NAME", "extra.json")))
    write_json(os.path.join(d, "config.json"), cfg)
    append_jsonl(log, {"attempt_id": attempt, "state": "running", "time_utc": utc(), "note": a.note or ""})
    c = Controller(cfg)
    results = {}
    try:
        write_json(os.path.join(d, "pods_before.json"), pods_before := c.pods_snapshot())
        with open(os.path.join(d, "metrics_before.txt"), "w") as f:
            f.write(c.metrics())
        c.start_port_forwards()
        if cfg.get("watch_export"):
            c.start_watch([e["nonce"] for e in plan["events"]])
        hold = int(cfg["hold_ms"])
        spacing = float(cfg["spacing_s"])
        vantage = os.readlink("/proc/self/ns/pid")
        events_log = os.path.join(d, "events.jsonl")
        for ev in plan["events"]:
            r = {"seq": ev["seq"], "nonce": ev["nonce"], "location": ev["location"],
                 "event_type": ev["event_type"], "oracle": ev["oracle"]}
            h = hold if ev["oracle"] else 0
            t = threading.Thread(target=c.fire, args=(ev, h, r))
            t.start()
            if ev["oracle"]:
                r["oracle"] = c.oracle(ev["nonce"], time.time() + h / 1000.0 + 2.0)
                r["oracle"]["vantage_pid_ns"] = vantage
            t.join()
            results[ev["seq"]] = r
            append_jsonl(events_log, r)
            time.sleep(spacing)
        r_end = utc()
        r_end_epoch = time.time()
        time.sleep(float(cfg["window_s"]))
        timing = None
        if cfg.get("watch_export"):
            arrivals = c.stop_watch()
            with open(os.path.join(d, "export_arrivals.jsonl"), "w") as f:
                for arr in arrivals:
                    f.write(json.dumps(arr, sort_keys=True) + "\n")
            timing = export_timing(plan, results, arrivals, r_end_epoch)
        witness = c.witness_files()
        for name, text in witness.items():
            with open(os.path.join(d, f"witness_{name}.jsonl"), "w") as f:
                f.write(text)
        with open(os.path.join(d, "export_window.jsonl"), "w") as f:
            f.write(c.export())
        with open(os.path.join(d, "metrics_after.txt"), "w") as f:
            f.write(c.metrics())
        write_json(os.path.join(d, "pods_after.json"), pods_after := c.pods_snapshot())
        truth = build_truth(plan, results, witness, c.identities(pods_before), c.identities(pods_after))
        with open(os.path.join(d, "truth.jsonl"), "w") as f:
            for t in truth:
                f.write(json.dumps(t, sort_keys=True) + "\n")
        write_json(os.path.join(d, "run_summary.json"), {
            "attempt_id": attempt, "events": len(truth), "verified": sum(t["verified"] for t in truth),
            "oracle_found": sum(1 for t in truth if t.get("oracle", {}).get("found")),
            "last_event_utc": r_end, "window_s": cfg["window_s"], "collected_utc": utc(),
            "timing": timing})
        state, reason = "completed", None
    except Exception as e:
        state, reason = "failed", f"apparatus: {type(e).__name__}: {e}"[:500]
        with open(os.path.join(d, "error.txt"), "w") as f:
            f.write(reason + "\n")
    finally:
        c.stop_watch()
        c.stop_port_forwards()
    digest = seal(a.staging, attempt)
    entry = {"attempt_id": attempt, "state": state, "time_utc": utc(), "package_sha256": digest}
    if reason:
        entry["reason"] = reason
    append_jsonl(log, entry)
    print(json.dumps(entry))
    return 0 if state == "completed" else 1


def cmd_collect_final(a):
    cfg = json.load(open(a.config))
    c = Controller(cfg)
    d = os.path.join(a.staging, a.block_id + "-final")
    if os.path.exists(d):
        sys.exit(f"{d} exists")
    os.makedirs(d)
    with open(os.path.join(d, "export_final.jsonl"), "w") as f:
        f.write(c.export())
    with open(os.path.join(d, "metrics_final.txt"), "w") as f:
        f.write(c.metrics())
    digest = seal(a.staging, a.block_id + "-final")
    append_jsonl(os.path.join(a.staging, "local_log.jsonl"),
                 {"attempt_id": a.block_id + "-final", "state": "completed", "time_utc": utc(),
                  "package_sha256": digest})
    print(digest)
    return 0


def cmd_recover(a):
    """After the controller was killed (host crash, power loss, kill): seal what exists as a
    failed attempt with its reason, so nothing is lost and nothing is silently re-run."""
    d = os.path.join(a.staging, a.attempt_id)
    if not os.path.isdir(d):
        sys.exit(f"{d} does not exist")
    if os.path.exists(os.path.join(a.staging, f"{a.attempt_id}.package.tar")):
        sys.exit("already sealed")
    reason = f"apparatus: interrupted ({a.reason}); recovered {utc()}"
    with open(os.path.join(d, "error.txt"), "a") as f:
        f.write(reason + "\n")
    digest = seal(a.staging, a.attempt_id)
    entry = {"attempt_id": a.attempt_id, "state": "failed", "time_utc": utc(),
             "package_sha256": digest, "reason": reason}
    append_jsonl(os.path.join(a.staging, "local_log.jsonl"), entry)
    print(json.dumps(entry))
    return 0


def main():
    ap = argparse.ArgumentParser(description="eBPF Process Attribution run controller")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--config", required=True)
    r.add_argument("--plan", required=True)
    r.add_argument("--staging", required=True)
    r.add_argument("--note")
    f = sub.add_parser("collect-final")
    f.add_argument("--config", required=True)
    f.add_argument("--staging", required=True)
    f.add_argument("--block-id", required=True)
    v = sub.add_parser("recover")
    v.add_argument("--staging", required=True)
    v.add_argument("--attempt-id", required=True)
    v.add_argument("--reason", required=True)
    a = ap.parse_args()
    return {"run": cmd_run, "collect-final": cmd_collect_final, "recover": cmd_recover}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
