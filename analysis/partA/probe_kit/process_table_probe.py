#!/usr/bin/env python3
"""Post hoc probe of the sensor's kernel process table (map execve_map) in one hosting environment.  NOT part of
the frozen protocol and NOT an experimental run: it changes nothing but starts one `sleep` canary and writes files.
Run with sudo while a block's cluster and sensor are up.   Standard library only.

usage:  sudo python3 -I process_table_probe.py --out DIR [--docker docker] [--node attrib-control-plane]
                                              [--kubectl "kubectl --context kind-attrib"] [--label t0]

Writes into DIR (outside the sealed staging directory):
  probe.json         environment, NSpid chains of containerd, dockerd, the node init and the canary
  export.jsonl       the sensor export (same command as the harness: cat /var/log/tetragon/tetragon.log*)
  maps.txt           bpftool map show
  execve_map.json    bpftool -j map dump id <id of execve_map>          (raw; decoded by decode_execve_map.py)
  (pre-canary)       if /tmp/pre_canary.json exists (made by pre_canary.sh before the sensor started), the probe makes that
                     process replace its program now, so one task has a startup-scan record and a kernel exec record
  proc_list.json     every process visible in /proc at the time of the dump: PID, name, NSpid, start time
  metrics.txt        sensor metrics (same route as the harness)
  SHA256SUMS         hashes of all of the above
Needs bpftool.  bpftool is not in the frozen software list: install it only for this probe and record its version
(probe.json holds `bpftool --version`).  The probe reads maps; it does not modify them.
"""
import argparse, hashlib, json, os, random, shlex, subprocess, sys, time


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=kw.pop("timeout", 120), **kw)


def nsinfo(pid):
    info = {"pid": int(pid)}
    try:
        st = open(f"/proc/{pid}/status").read()
        info["nspid"] = [int(x) for x in next((l.split()[1:] for l in st.splitlines() if l.startswith("NSpid:")), [])]
        info["comm"] = next((l.split()[1] for l in st.splitlines() if l.startswith("Name:")), "")
        info["pid_ns"] = os.readlink(f"/proc/{pid}/ns/pid")
        info["mnt_ns"] = os.readlink(f"/proc/{pid}/ns/mnt")
        info["start_ticks"] = int(open(f"/proc/{pid}/stat").read().rsplit(")", 1)[1].split()[19])
    except OSError as e:
        info["error"] = type(e).__name__
    return info


def pids_by_comm(name):
    out = []
    for p in os.listdir("/proc"):
        if p.isdigit():
            try:
                if open(f"/proc/{p}/comm").read().strip() == name:
                    out.append(int(p))
            except OSError:
                pass
    return sorted(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--docker", default="docker")
    ap.add_argument("--node", default="attrib-control-plane")
    ap.add_argument("--kubectl", default="kubectl --context kind-attrib")
    ap.add_argument("--label", default="t0")
    a = ap.parse_args()
    if os.geteuid() != 0:
        sys.exit("run with sudo (reads /proc of other users and BPF maps)")
    os.makedirs(a.out, exist_ok=True)
    P = {"label": a.label, "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
         "kernel": os.uname().release, "uptime_s": open("/proc/uptime").read().split()[0],
         "ns_last_pid": open("/proc/sys/kernel/ns_last_pid").read().strip(),
         "pid_max": open("/proc/sys/kernel/pid_max").read().strip(),
         "n_proc_entries": sum(1 for p in os.listdir("/proc") if p.isdigit()),
         "self": nsinfo(os.getpid())}
    import shutil
    if not shutil.which("bpftool") or not shutil.which(a.docker):
        sys.exit("bpftool and docker must be on PATH (install bpftool for this probe only and record its version)")
    bt = run(["bpftool", "--version"])
    if bt.returncode != 0:
        sys.exit("bpftool not runnable: " + bt.stderr.strip()[:200])
    P["bpftool"] = bt.stdout.strip().splitlines()[0] if bt.stdout.strip() else ""
    P["procs"] = {n: [nsinfo(p) for p in pids_by_comm(n)[:6]] for n in ("containerd", "dockerd", "tetragon")}
    node = run([a.docker, "inspect", "--format", "{{.State.Pid}}", a.node])
    if node.returncode == 0 and node.stdout.strip().isdigit():
        P["node_init"] = nsinfo(node.stdout.strip())
    pre = None
    pcj = "/tmp/pre_canary.json"
    if os.path.exists(pcj):
        try:
            pre = json.load(open(pcj))
            P["pre_canary"] = {"file": pre, "before": nsinfo(pre["pid"])}
            fd = os.open(pre["fifo"], os.O_WRONLY | os.O_NONBLOCK)
            os.write(fd, b"go\n"); os.close(fd)
            for _ in range(50):
                time.sleep(0.1)
                if nsinfo(pre["pid"]).get("comm") == "sleep":
                    break
            P["pre_canary"]["after"] = nsinfo(pre["pid"])
            P["pre_canary"]["triggered_uptime_s"] = open("/proc/uptime").read().split()[0]
            os.rename(pcj, "/tmp/pre_canary.done.json")
        except (OSError, ValueError, KeyError) as ex:
            P["pre_canary_error"] = type(ex).__name__ + ": " + str(ex)
            pre = None
    arg = "600.%06d" % random.randint(0, 999999)   # unique argument: the canary is the only record that carries it
    canary = subprocess.Popen(["/bin/sleep", arg])
    P["canary"] = nsinfo(canary.pid)
    P["canary"]["arg"] = arg
    t_start = time.time()
    P["canary_seen_after_s"] = None
    try:
        # a record whose parent is unknown is held in the sensor's event cache for up to about 30 s: poll for 50 s
        while time.time() - t_start < 50:
            time.sleep(2)
            e = run([a.docker, "exec", a.node, "sh", "-c", "cat /var/log/tetragon/tetragon.log*"], timeout=300)
            txt = e.stdout.replace('": "', '":"')
            need = [arg] + ([pre["arg"]] if pre and "after" in P.get("pre_canary", {}) else [])
            if all('"arguments":"%s"' % a in txt for a in need):
                P["canary_seen_after_s"] = round(time.time() - t_start, 1)
                break
        open(os.path.join(a.out, "export.jsonl"), "w").write(e.stdout)
        m = run(shlex.split(a.kubectl) + ["-n", "kube-system", "get", "pods", "-l", "app.kubernetes.io/name=tetragon",
                                          "-o", "jsonpath={.items[*].metadata.name}"])
        pod = m.stdout.strip().split(" ")[0]
        if pod:
            r = run(shlex.split(a.kubectl) + ["get", "--raw", f"/api/v1/namespaces/kube-system/pods/{pod}:2112/proxy/metrics"])
            open(os.path.join(a.out, "metrics.txt"), "w").write(r.stdout)
        ms = run(["bpftool", "map", "show"])
        open(os.path.join(a.out, "maps.txt"), "w").write(ms.stdout)
        js = run(["bpftool", "-j", "map", "show"])
        mid = None
        try:
            for m_ in json.loads(js.stdout):
                if m_.get("name") == "execve_map":
                    mid = m_.get("id"); P["execve_map"] = {k: m_.get(k) for k in ("id", "type", "key_size", "bytes_key", "value_size", "bytes_value", "max_entries", "btf_id")}
        except ValueError:
            pass
        if mid is None:
            P["execve_map"] = None
        else:
            d = run(["bpftool", "-j", "map", "dump", "id", str(mid)], timeout=300)
            open(os.path.join(a.out, "execve_map.json"), "w").write(d.stdout)
            P["execve_map_dump_rc"] = d.returncode
            pl = []
            for p in sorted(int(x) for x in os.listdir("/proc") if x.isdigit()):
                i = nsinfo(p)
                try:
                    i["start_ticks"] = int(open(f"/proc/{p}/stat").read().rsplit(")", 1)[1].split()[19])
                except (OSError, ValueError, IndexError):
                    pass
                pl.append(i)
            json.dump(pl, open(os.path.join(a.out, "proc_list.json"), "w"))
    finally:
        canary.terminate()
        canary.wait()
    json.dump(P, open(os.path.join(a.out, "probe.json"), "w"), indent=1, sort_keys=True)
    with open(os.path.join(a.out, "SHA256SUMS"), "w") as f:
        for n in sorted(os.listdir(a.out)):
            if n != "SHA256SUMS":
                f.write(hashlib.sha256(open(os.path.join(a.out, n), "rb").read()).hexdigest() + "  " + n + "\n")
    print("probe written to", a.out, "| execve_map:", P.get("execve_map"))


if __name__ == "__main__":
    main()
