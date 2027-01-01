#!/usr/bin/env bash
# Records the tests of recordings.txt with Icarus: build/sim/rec/<test>.rec. usage: record.sh [-j N] [--page]: only those of the page
set -euo pipefail
cd "$(dirname "$0")/../../.."
jobs=4 which='^test_'
while [ $# -gt 0 ]; do case $1 in -j) jobs=$2; shift 2 ;; --page) which='^test_[^ ]* \*'; shift ;; *) echo "record.sh [-j N] [--page]"; exit 2 ;; esac; done
out=$PWD/build/sim/rec here=$PWD/web/sim/test
rm -rf "$out"; mkdir -p "$out/log"
one() {  # file.test, its own build folder: the recorder is part of the compiled bench
  local m=${1%%.*} t=${1#*.} d=$out/log/${1#*.}
  if ! COCOTB_RESULTS_FILE=$d.xml SCENARIO='' make -s -C test SIM_BUILD="$d.sim" FST=-none X_REC_V="$here/record.v" X_REC="$d.txt" X_FROM=0 \
      COCOTB_TEST_MODULES="$m" COCOTB_TEST_FILTER="\\.$t\$\$" > "$d.log" 2>&1 || ! grep -q 'TESTS=1 PASS=1 FAIL=0 SKIP=0' "$d.log"; then
    echo "FAIL  $1: $d.log"; tail -n 15 "$d.log"; return 1
  fi
  echo "ok    $1: $(python3 "$here/pack.py" "$d.txt" "$out/$t.rec")"
  rm -rf "$d.sim" "$d.txt"
}
export -f one; export out here
grep "$which" "$here/recordings.txt" | cut -d' ' -f1 | xargs -P "$jobs" -I{} bash -c 'one {}'
