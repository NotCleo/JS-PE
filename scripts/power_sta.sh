#!/usr/bin/env bash
# usage: power_sta.sh <name> <vcd or ""> <clock period ns> <report dir>: OpenSTA power at 3 corners from one activity file
# (power.yaml; needs IMAGE, build/power from .github/actions/power-setup and the PDK in PDK_ROOT, default ~/.ciel;
# the report dir is inside this repository, which the container sees as /w)
PDK=$(readlink -f "${PDK_ROOT:-$HOME/.ciel}")
L=$(readlink -f "$PDK/ihp-sg13cmos5l")/libs.ref
for c in slow:slow_1p08V_125C:slow_1p08V_125C typ:typ_1p20V_25C:typ_1p20V_25C fast:fast_1p32V_m40C:fast_1p32V_m55C; do
  IFS=: read -r corner std sram <<< "$c"
  docker run --rm -v "$PWD:/w" -v "$PDK:$PDK" -w /w \
    -e STD_LIB=$L/sg13cmos5l_stdcell/lib/sg13cmos5l_stdcell_$std.lib \
    -e SRAM_LIB=$L/sg13cmos5l_sram/lib/RM_IHPSG13_1P_512x16_c2_bm_bist_$sram.lib \
    -e NETLIST=test/gate_level_netlist.v -e SPEF=build/power/top.spef -e SDC=build/power/$corner.sdc \
    -e SDC_OUT="$4/$1_$corner.sdc" -e VCD="$2" -e PERIOD=$3 "$IMAGE" sta -no_splash -exit scripts/power.tcl > "$4/$1_$corner.rpt" 2>&1 \
    || { tail -30 "$4/$1_$corner.rpt"; exit 1; }
done
