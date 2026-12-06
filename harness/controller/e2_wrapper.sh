#!/usr/bin/env bash
# E2 conditions on frx-hv (manual v2.4, Sections 3 and 10/Q7; amendment D39). Run with sudo.
#   e2_wrapper.sh sham     container runtime (containerd and dockerd) in a new mount namespace with its own /proc
#   e2_wrapper.sh pid1     the same plus one new PID namespace (one added PID level around the runtime)
#   e2_wrapper.sh off      both drop-ins and the helper removed (unwrapped, as in E1)
#   e2_wrapper.sh status   active condition, namespaces of containerd and dockerd, cgroup driver
#
# containerd: started inside `unshare --mount --fork --kill-child --mount-proc --propagation slave [--pid]`.
# dockerd: joins containerd's PID and mount namespaces (nsenter), so both see the same PIDs
#   (required: dockerd attaches container networking by the PID containerd reports), keeps
#   systemd socket activation (LISTEN_PID set to its own PID inside the namespace), and uses
#   the cgroupfs driver (with the systemd driver runc would hand host systemd a PID from its
#   own namespace). Both conditions are identical except --pid. No kind cluster may exist.
set -u
CD=/etc/systemd/system/containerd.service.d
DD=/etc/systemd/system/docker.service.d
CF=$CD/attrib-e2.conf
DF=$DD/attrib-e2.conf
HELPER=/usr/local/lib/attrib-e2/dockerd-in-ns
BASE="/usr/bin/unshare --mount --fork --kill-child --mount-proc --propagation slave"
mode=${1:-status}
[ "$(id -u)" -eq 0 ] || { echo "run with sudo"; exit 2; }

runtime_pid() {   # containerd's host PID (child of unshare when wrapped)
  local p; p=$(systemctl show -p MainPID --value containerd)
  pgrep -P "$p" -x containerd || echo "$p"
}
show() {
  echo "drop-in: $( [ -f $CF ] && sed -n 's/^# condition: //p' $CF || echo none )"
  local c d; c=$(runtime_pid); d=$(pgrep -x dockerd | head -1)
  echo "containerd pid $c  $(grep NSpid /proc/$c/status 2>/dev/null)  $(readlink /proc/$c/ns/pid) $(readlink /proc/$c/ns/mnt)"
  echo "dockerd    pid $d  $(grep NSpid /proc/$d/status 2>/dev/null)  $(readlink /proc/$d/ns/pid) $(readlink /proc/$d/ns/mnt)"
  echo "host                                   $(readlink /proc/1/ns/pid) $(readlink /proc/1/ns/mnt)"
  echo "cgroup driver: $(docker info --format '{{.CgroupDriver}}' 2>/dev/null)"
  systemctl is-active containerd docker | tr '\n' ' '; echo
}
case "$mode" in
  status) show; exit 0 ;;
  sham|pid1|off) ;;
  *) echo "usage: e2_wrapper.sh sham|pid1|off|status"; exit 2 ;;
esac
[ -n "$(sudo -u "${SUDO_USER:-root}" kind get clusters 2>/dev/null)" ] && { echo "STOPPED: delete the kind cluster first"; exit 1; }
# stop with the unit settings that started the running daemons, then clear dockerd's pid file
# (under pid1 it holds a namespace-local PID that the host dockerd would read as a live process)
systemctl stop docker docker.socket containerd
rm -f /var/run/docker.pid
if [ "$mode" = off ]; then
  rm -f $CF $DF $HELPER
else
  ARGS="$BASE"; [ "$mode" = pid1 ] && ARGS="$BASE --pid"
  mkdir -p $CD $DD "$(dirname $HELPER)"
  cat > $CF <<CONF
# condition: $mode
[Service]
NotifyAccess=all
ExecStart=
ExecStart=$ARGS /usr/bin/containerd
CONF
  cat > $HELPER <<'HELP'
#!/bin/sh
# dockerd inside containerd's PID and mount namespaces (attrib E2); keeps socket activation.
P=$(systemctl show -p MainPID --value containerd)
C=$(pgrep -P "$P" -x containerd || echo "$P")
[ -n "$C" ] && [ "$C" != 0 ] || { echo "containerd not running" >&2; exit 1; }
exec /usr/bin/nsenter --target "$C" --pid --mount -- /bin/sh -c 'LISTEN_PID=$$ exec /usr/bin/dockerd -H fd:// --containerd=/run/containerd/containerd.sock --exec-opt native.cgroupdriver=cgroupfs'
HELP
  chmod 755 $HELPER
  cat > $DF <<CONF
# condition: $mode
[Service]
NotifyAccess=all
KillMode=control-group
TimeoutStopSec=60
ExecStart=
ExecStart=$HELPER
CONF
fi
systemctl daemon-reload
systemctl reset-failed docker containerd 2>/dev/null
systemctl start containerd && systemctl start docker
sleep 3
show
