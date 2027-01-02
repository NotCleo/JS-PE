#!/usr/bin/env bash
# model/ram.v against IHP's simulation model in test/ihp_sram; then with a planted error (the bit mask ignored), which must be found
set -euo pipefail
cd "$(dirname "$0")/../.."
d=build/sim/ram; mkdir -p $d
run() {  # name, sed script
  sed "s/^module RM_[A-Za-z0-9_]*/module ram_ours/; $2" simulator/model/ram.v > "$d/$1.v"
  iverilog -g2012 -DFUNCTIONAL -o "$d/$1.vvp" simulator/test/ram_tb.v "$d/$1.v" test/ihp_sram/*.v
  vvp -n "$d/$1.vvp" | grep RAM > "$d/$1.log"
}
run ours '' & run wrong 's/A_DIN & A_BM/A_DIN/' & wait
cat $d/ours.log
grep -q '^ok' $d/ours.log
grep -q '^FAIL' $d/wrong.log && echo "planted: bit mask ignored: found in $(sed 's/.*, //' $d/wrong.log) clocks"
