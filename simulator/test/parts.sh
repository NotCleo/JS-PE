#!/usr/bin/env bash
# The parts of the page against the Python models, its examples on the chip, and the editor with every program of the library; needs the
# built page. Node comes from the Emscripten image.
set -euo pipefail
cd "$(dirname "$0")/../.."
image=$(sed -n 's/^EMSDK=//p' simulator/build.sh)
log=build/sim/parts.log
mkdir -p $log
python3 simulator/test/parts_ref.py build/sim/parts.json
node() { docker run --rm --user "$(id -u):$(id -g)" -v "$PWD:/w" -w /w "$image" node "simulator/test/$1" "${@:2}" 2>&1; }
pids=()
node parts.mjs build/sim/parts.json > $log/1 & pids+=($!)
node bench.mjs build/sim/www > $log/2 & pids+=($!)
node editor.mjs build/sim/www > $log/3 & pids+=($!)
for k in 0 1 2; do node editor.mjs build/sim/www $k/3 > $log/$((4 + k)) & pids+=($!); done
bad=0
for p in "${pids[@]}"; do wait "$p" || bad=1; done
cut -c1-400 $log/[1-6] | grep -v '^PASS$'
[ $bad = 0 ] && echo PASS
