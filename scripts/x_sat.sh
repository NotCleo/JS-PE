#!/usr/bin/env bash
# usage: x_sat.sh [test module.name ...]   (make x-sat, D642); needs test/gate_level_netlist.v (make gl-fetch) and the PDK
# The gate-level tests that fail from an X power-up: each runs from X with a recorder beside it (scripts/x_rec.py), then
# scripts/x_sat.py decides whether a pad depends on an unknown bit. Default: the three tests of docs/10_verification.md 8.
set -eu
R=$PWD; B=$R/build/xsat; mkdir -p "$B"
export PDK_ROOT=${PDK_ROOT:-$HOME/.ciel} GL_ALL=1
LIB=$PDK_ROOT/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lib/sg13cmos5l_stdcell_typ_1p20V_25C.lib
[ $# -gt 0 ] || set -- test_eth.test_eth_r3_mii_tx:64120 test_f12.test_z6_arp_udp_mii:64120 test_i2c.test_ctrl_tgt_two_engines:70080
make -s "$R/build/ivl/vvp"
python3 scripts/x_rec.py test/gate_level_netlist.v "$B/x_rec.v"
A="GATES=yes JSPE_MEM= ICARUS_BIN_DIR=$R/build/ivl SIM_BUILD=sim_build/gl_xsat FST=-none GL_RAND=0 JSPE_SEED=1 X_REC_V=$B/x_rec.v"
(cd test && PWD=$R/test make -s $A sim_build/gl_xsat/sim.vvp) > "$B/compile.log" 2>&1 || { tail -5 "$B/compile.log"; exit 1; }
recs=()
for a; do                                                    # module.test:first clock of the register dump
  m=${a%%.*} t=${a#*.}; f=${t#*:} t=${t%:*}
  recs+=("$B/$t.rec")
  PWD=$R/test COCOTB_TEST_FILTER="\.$t\$" COCOTB_RESULTS_FILE=$B/$t.xml X_REC=$B/$t.rec X_FROM=$f \
    make -s -C test $A COCOTB_TEST_MODULES=$m > "$B/$t.log" 2>&1 &
done
wait                                                         # the tests fail (that is the point), the recordings count
for r in "${recs[@]}"; do [ -s "$r" ] || { echo "no recording $r"; exit 1; }; done
python3 scripts/x_sat.py test/gate_level_netlist.v "$LIB" "${recs[@]}"
