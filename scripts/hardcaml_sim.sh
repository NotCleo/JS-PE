#!/usr/bin/env bash
# Hardcaml's own simulator against the ISS (src_hardcaml/README.md): records a few system tests, plays the inputs to the
# port in Cyclesim and compares the 24 output pad bits in every clock. Then two planted errors, which must be found.
#   scripts/hardcaml_sim.sh [-j N] [record | replay]     both by default
# record needs iverilog and cocotb (as make test), replay needs dune and Hardcaml (src_hardcaml/README.md), or the built
# program in LOCKSTEP=<file>
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
REC=$PWD/build/cyclesim
# <module>.<test>
TESTS="test_scenario.test_scenario_rtl
test_spi.test_sc1_ctrl_formats
test_usecases.test_a1_sensor_stretches_one_read
test_trial_joybus.test_joybus_console_session
test_trial_joybus.test_joybus_bad_frames"

J=4
while getopts j: o; do case $o in j) J=$OPTARG ;; *) exit 2 ;; esac; done
shift $((OPTIND - 1))
what=${1:-both}
case $what in both | record | replay) ;; *) sed -n '2,7p' "$0"; exit 2 ;; esac

record() {  # <module>.<test>: the unchanged test on src/, with the recorder in front
  local m=${1%%.*} t=${1#*.}
  JSPE_REC=$REC/$t.rec SCENARIO='' COCOTB_RESULTS_FILE=$REC/$1.xml bash -c 'cd test && make -s SIM_BUILD=sim_build/cyclesim FST=-none "$@"' - \
    COCOTB_TEST_MODULES=cyclesim_rec,"$m" COCOTB_TEST_FILTER="\\.$t\$\$" > "$REC/$t.log" 2>&1
  if grep -q 'TESTS=1 PASS=1 FAIL=0 SKIP=0' "$REC/$t.log"; then mv "$REC/$t.rec" "$REC/$t.bin"; echo "recorded $1"
  else tail -30 "$REC/$t.log"; echo "FAIL: $1 did not pass on src/, log $REC/$t.log"; return 1; fi
}

if [ "$what" != replay ]; then
  rm -rf "$REC" test/sim_build/cyclesim; mkdir -p "$REC"      # built anew: another iverilog cannot run an old build
  (cd test && make -s SIM_BUILD=sim_build/cyclesim FST=-none sim_build/cyclesim/sim.vvp) > "$REC/build.log" 2>&1 || { tail -20 "$REC/build.log"; exit 1; }
  export -f record; export REC
  printf '%s\n' "$TESTS" | xargs -P "$J" -I{} bash -c 'record {}' || exit 1
fi
[ "$what" != record ] || exit 0

files=()
for t in $TESTS; do
  f=$REC/${t#*.}.bin
  [ -f "$f" ] || { echo "FAIL: no recording $f, run scripts/hardcaml_sim.sh record"; exit 1; }
  files+=("$f")
done
run=${LOCKSTEP:-src_hardcaml/_build/default/sim/lockstep.exe}
[ -n "${LOCKSTEP:-}" ] || (cd src_hardcaml && dune build ./sim/lockstep.exe) || exit 1
printf '%s\n' "${files[@]}" | xargs -P "$J" -I{} sh -c "$run {} > {}.txt 2>&1"
rc=$?
for f in "${files[@]}"; do cat "$f.txt"; done
[ $rc = 0 ] || { echo "FAIL: the Hardcaml port differs from the ISS"; exit 1; }
for p in ram pad; do
  $run --plant $p "${files[@]: -1}" > "$REC/plant_$p.log"
  [ $? = 1 ] && grep -q 'first at clock' "$REC/plant_$p.log" || { cat "$REC/plant_$p.log"; echo "FAIL: planted error '$p' not found"; exit 1; }
  echo "planted error '$p': found,$(sed -n 's/.*changes,\(.* mismatches\).*/\1/p' "$REC/plant_$p.log")"
done
echo "PASS: ${#files[@]} recordings, 0 mismatches"
