#!/usr/bin/env bash
# Writes probe_session.sh next to this file: a copy of harness/controller/qual_session.sh with one extra step type,
#   probe:<label>     runs process_table_probe.py (sudo) while the block's cluster and sensor are up
# The repository file is not modified.   usage: bash make_probe_session.sh REPO_DIR
set -eu
R=${1:?repo dir}; H=$(cd "$(dirname "$0")" && pwd)
grep -q '^    selftest:\*) ' "$R/harness/controller/qual_session.sh" || { echo "anchor line not found"; exit 1; }
sed -e 's#^\(    \)selftest:\*) #\1probe:*) sudo -n python3 -I '"$H"'/process_table_probe.py --out "$STG/$BLOCK-${p\#probe:}" --label "${p\#probe:}" ;;\n&#' \
    "$R/harness/controller/qual_session.sh" > "$H/probe_session.sh"
bash -n "$H/probe_session.sh" && echo "written $H/probe_session.sh (syntax ok); run it from ~/attrib"
