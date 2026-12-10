#!/usr/bin/env bash
# Start (or stop) the "pre-canary": a process that exists BEFORE the sensor starts and replaces its own program later,
# when process_table_probe.py makes it do so.  The sensor's startup scan then records it under one PID, and the kernel
# programs record its new program under another PID if the numbering differs; the probe reads both.
#   bash pre_canary.sh start     run right after a fresh WSL start, BEFORE the session block; writes /tmp/pre_canary.json
#   bash pre_canary.sh stop      run after the session block; ends the process and removes the files
# It changes nothing else: one `bash` waiting on a named pipe, later one `sleep`.
set -eu
case "${1:-}" in
  start)
    [ -e /tmp/pre_canary.json ] && { echo "already started: /tmp/pre_canary.json exists (run stop first)"; exit 1; }
    ARG="601.$(shuf -i 100000-999999 -n 1)"
    FIFO="/tmp/pre_canary.$$.fifo"; mkfifo "$FIFO"
    nohup bash -c 'read -r _ < "$0"; exec /bin/sleep "$1"' "$FIFO" "$ARG" >/dev/null 2>&1 &
    PID=$!
    sleep 0.5
    printf '{"pid": %s, "fifo": "%s", "arg": "%s", "started_utc": "%s", "uptime_s": "%s"}\n' \
      "$PID" "$FIFO" "$ARG" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$(cut -d' ' -f1 /proc/uptime)" > /tmp/pre_canary.json
    echo "pre-canary started: PID $PID, tag $ARG ($(tr '\0' ' ' < /proc/$PID/cmdline | cut -c1-60))"
    ;;
  stop)
    for f in /tmp/pre_canary.json /tmp/pre_canary.done.json; do
      [ -e "$f" ] && { P=$(sed -n 's/.*"pid": \([0-9]*\).*/\1/p' "$f"); [ -n "$P" ] && kill "$P" 2>/dev/null || true; }
    done
    rm -f /tmp/pre_canary.json /tmp/pre_canary.done.json /tmp/pre_canary.*.fifo
    echo "pre-canary stopped"
    ;;
  *) echo "usage: bash pre_canary.sh start|stop"; exit 1;;
esac
