#!/usr/bin/env bash
# OpenOCD part, inside the container: a copy of the sources in /tmp, one simulation per fault. Usage: openocd.sh [test ...]
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); jobs=${J:-6} runs=${RUNS:-2}
. /opt/venv/bin/activate
rm -rf /tmp/work; mkdir -p /tmp/work/docs/spec; cd /repo
cp -r src sw host test scripts Makefile /tmp/work/; cp -r docs/spec/programs docs/spec/isa.yaml /tmp/work/docs/spec/
cp "$here"/openocd_faults.py "$here"/wires.py /tmp/work/test/
cd /tmp/work/test                                      # the Makefile finds src/ from the current folder
export CLEO_OUT=/cache/out OPENOCD=openocd PYTHONPATH=/tmp/work/test
rm -f "$CLEO_OUT"/ocd_*.json
make -s SIM_BUILD=sim_build/ocd FST=-none sim_build/ocd/sim.vvp > /tmp/build.log 2>&1 || { tail -30 /tmp/build.log; exit 1; }
tests=${*:-$(sed -nE 's/^async def ((swd|jtag)_[a-z0-9]+)\(dut\).*/\1/p' openocd_faults.py)}
one() {
  local t0=$SECONDS
  CLEO_RUN=$2 COCOTB_TEST_FILTER="\\.$1\$" COCOTB_RESULTS_FILE=/tmp/work/$1.$2.xml timeout 1500 \
    make -s SIM_BUILD=sim_build/ocd FST=-none COCOTB_TEST_MODULES=openocd_faults > "/tmp/work/$1.$2.log" 2>&1 \
    && ls "$CLEO_OUT"/ocd_*"_${1#*_}_$2.json" > /dev/null \
    && echo "$1 run $2: done, $((SECONDS - t0)) s" || { echo "$1 run $2: BENCH ERROR"; tail -25 "/tmp/work/$1.$2.log"; return 1; }
}
export -f one
for r in $(seq "$runs"); do for t in $tests; do echo "$t $r"; done; done | xargs -P "$jobs" -L 1 bash -c 'one "$0" "$1"'
