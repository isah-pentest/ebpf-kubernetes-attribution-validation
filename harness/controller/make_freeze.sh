#!/usr/bin/env bash
# Stage D freeze (manual v2.4). Run once on the build laptop (WSL), from the study's OneDrive
# folder, after the author has drawn the master seed:
#   python3 -I harness/controller/make_schedule.py --draw-seed          -> N
#   bash harness/controller/make_freeze.sh N
# Writes freeze/ (never overwritten): schedule, 120 plans and their hashes, master seed, arm
# baselines, build and harness hash lists, and FREEZE.sha256 over all of it. The coded-label key
# goes to freeze/sealed/ and is not opened before the analysis is frozen; only its hash is listed.
set -eu
SEED=${1:?usage: make_freeze.sh <master seed>}
[ -d harness ] && [ -d build ] || { echo "run from the study folder (harness/ and build/ present)"; exit 1; }
[ -e freeze ] && { echo "freeze/ exists: a freeze is never overwritten"; exit 1; }
mkdir -p freeze/sealed
python3 -I harness/controller/make_schedule.py --master-seed "$SEED" --out freeze > freeze/make_schedule.out
mv freeze/label_key.json freeze/sealed/label_key.json
echo "$SEED" > freeze/master_seed.txt
printf '%s\n' \
  "NAT 7.0.0-38-generic bf138ecfc05b96bd85f62c2e861bc900ac34579afa26375525a11644ca9318e0" \
  "HV 7.0.0-38-generic 48e7425205c7a2491332813768060bf000411fd98793abcf514dc139d56ecb3c" \
  "WSL 6.18.58.1-microsoft-standard-WSL2 09894e9d0fc93fd08efb92f65dd35d904f9308e7af337590a3c2729ccea253a0" \
  > freeze/arm-baseline.txt
printf '%s\n' \
  "87f24c6c074e216424f2046b99e639e6c271ad1e14c311c4665eef36d501122d  images/attrib-images.tar" \
  "a829ee27263f8962d332c0d1691ebd388ea9bbc5f6140468e220e8309df2f685  images/kindest-node-v1.37.0.tar" \
  "01721bd151d72b280de7b769a10b90a5a0f421936dbfcba2e6a0ce1d068d5f18  cluster/kind-attrib.yaml" \
  "06666cfa04e728e7ffafb7ebaaff159c5b2cac48fe7291e6a52f4587dee6c7c9  cluster/attrib-workload.yaml" \
  "23cc72d122b0903a898fd30cff0104c7df7ce6d4f2f9d0dee92d8febb868a21e  tetragon/tetragon-1.8.0-attrib-rendered.yaml" \
  > freeze/build.sha256
find harness -type f ! -path '*__pycache__*' ! -name 'make-harness-src*.sh' -print0 | sort -z | xargs -0 sha256sum > freeze/harness.sha256
(cd freeze && find . -type f ! -name FREEZE.sha256 ! -path './plans/*' -print0 | sort -z | xargs -0 sha256sum > FREEZE.sha256)
cat freeze/make_schedule.out
echo "--- freeze record"
cat freeze/FREEZE.sha256
sha256sum freeze/FREEZE.sha256
