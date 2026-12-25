#!/usr/bin/env bash
# Runs every tool of the workspace once and prints a PASS / FAIL table: in the container, or on Ubuntu with .venv active.
# Guide: template/README.md section 1. Table: build/workspace_check.txt, full output of each step: build/workspace/.
# exit 0 = every row passed
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
export OSS=${OSS:-$HOME/tools/oss-cad-suite/bin}
L=build/workspace T=build/workspace_check.txt bad=0 n=0 t0=$SECONDS
rm -rf $L && mkdir -p $L || { echo "cannot write to $PWD/build: see the troubleshooting table of the guide"; exit 1; }
unset PYTHONPATH

row() { printf '%-4s  %-52s  %7s  %s\n' "$@" >> $T; tail -1 $T; }
printf '%-4s  %-52s  %7s  %s\n' "" "Check" "Time" "Last line of its output" > $T

check() {  # name, command...: one row; a line every minute while it runs, so that nobody takes it for stuck
  local name=$1 s=$SECONDS log pid rc last; shift; n=$((n + 1)); log=$L/$n.log
  "$@" > $log 2>&1 < /dev/null &
  pid=$!
  while kill -0 $pid 2> /dev/null; do
    sleep 1
    [ $(((SECONDS - s) % 60)) != 59 ] || { echo "      $name: running for $(((SECONDS - s + 1) / 60)) min"; sleep 1; }
  done
  wait $pid; rc=$?
  last=$(grep -v '^ *$' $log | tail -1 | cut -c1-90)
  if [ $rc = 0 ]; then row PASS "$name" "$((SECONDS - s)) s" "$last"
  else row FAIL "$name" "$((SECONDS - s)) s" "$last"; tail -15 $log | sed 's/^/      /'; bad=1; fi
}

version() {  # name, expected, command...: the first line of the output has the expected version
  local want=$1 out; shift
  out=$("$@" 2>&1 | head -1); echo "$out"
  [[ "$out" == *"$want"* ]] || { echo "expected $want, found: ${out:-nothing}"; return 1; }
}

packages() {  # every package of requirements.lock that belongs on this platform is installed in that version
  python3 - <<'P'
import re, sys
from importlib.metadata import version, PackageNotFoundError
bad, n = [], 0
for line in open("requirements.lock"):
    m = re.match(r"([\w.-]+)==([\w.]+)(.*)", line)
    if not m or "win32" in m.group(3):
        continue
    n += 1
    try:
        have = version(m.group(1))
    except PackageNotFoundError:
        have = "nothing"
    if have != m.group(2):
        bad.append("%s: %s expected, %s installed" % (m.group(1), m.group(2), have))
print("\n".join(bad) or "%d packages as in requirements.lock" % n)
sys.exit(bool(bad))
P
}

waveform() {  # the RTL run above left test/tb.fst; VCD opens in every viewer
  [ test/tb.fst -nt $L/start ] || { echo "test/tb.fst was not written by the RTL scenario"; return 1; }
  "$OSS/fst2vcd" -f test/tb.fst -o build/uart_echo.vcd > /dev/null && grep -q '^\$enddefinitions' build/uart_echo.vcd \
    && echo "$PWD/build/uart_echo.vcd ($(du -h build/uart_echo.vcd | cut -f1))"
}

formal() {  # make formal writes its result into formal/RESULTS.md, a tracked file: put back what was there
  local rc; cp formal/RESULTS.md $L/RESULTS.md
  make formal B=arb T="prove cover"; rc=$?
  cp $L/RESULTS.md formal/RESULTS.md; return $rc
}

echo "$(uname -sm), $(nproc) CPUs, $(awk '/MemTotal/{printf "%.0f", $2 / 1048576}' /proc/meminfo) GB of memory. The simulator tests take most of the time."
touch $L/start
suite=$(sed -n 's/.*linux-x64-\([0-9]*\)\.tgz/\1/p' tools/oss-cad-suite.lock)
check "Icarus Verilog" version "version 12.0" iverilog -V
check "Verilator" version "Verilator 5.020" verilator --version
check "Yosys" version "Yosys 0.33" yosys -V
check "OSS CAD Suite" version "$suite" cat "$OSS/../VERSION"
check "SymbiYosys" version "SBY" "$OSS/sby" --version
check "Python" version "Python 3.12" python3 --version
check "Python packages" packages
check "make check" make check
check "make scenario S=scenarios/uart_echo.yaml" make scenario S=scenarios/uart_echo.yaml
check "make scenario S=scenarios/uart_echo.yaml BACKEND=rtl" make scenario S=scenarios/uart_echo.yaml BACKEND=rtl
check "waveform of that run as VCD" waveform
check 'make formal B=arb T="prove cover"' formal
check "make test-par M=test_uart J=2" make test-par M=test_uart J=2
check "make swtest" make swtest

[ $bad = 0 ] && end="all $n checks passed" || end="$(grep -c '^FAIL' $T) of $n checks FAILED"
printf '\n%s, %d min %d s, %s, %s CPUs\n' "$end" $(((SECONDS - t0) / 60)) $(((SECONDS - t0) % 60)) "$(uname -m)" "$(nproc)" >> $T
echo; cat $T
exit $bad
