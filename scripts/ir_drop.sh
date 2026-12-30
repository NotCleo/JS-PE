#!/usr/bin/env bash
# usage: ir_drop.sh <gds run id> [dir]: IR drop of that run's layout with OpenROAD, both nets at once, table at the end
# Needs gh, Docker, about 3 GB of memory and the run's PDK in PDK_ROOT (make gl-fetch RUN=<id>); 5 minutes on 2 cores
set -e -o pipefail
RUN=$1 D=${2:-build/ir} IMAGE=${IMAGE:-ghcr.io/librelane/librelane:3.1.0.dev8}
PDK=$(readlink -f "${PDK_ROOT:-$HOME/.ciel}")
L=$(readlink -f "$PDK/ihp-sg13cmos5l")/libs.ref
mkdir -p "$D"
w=runs/wokwi
[ -s "$D/final.odb" ] && [ "$(cat "$D/run" 2> /dev/null)" = "$RUN" ] || {
  python3 scripts/gds_file.py "$RUN" GDS_logs $w/final/odb/tt_um_notcleo_jspe.odb="$D/final.odb" \
    $w/final/spef/nom/tt_um_notcleo_jspe.nom.spef="$D/nom.spef" $w/58-openroad-irdropreport/resolved.sdc="$D/typ.sdc" \
    $w/58-openroad-irdropreport/irdrop.rpt="$D/flow_irdrop.rpt"
  echo "$RUN" > "$D/run"
}
pids=()
for n in VPWR VGND; do
  docker run --rm --user "$(id -u):$(id -g)" -v "$PWD:/w" -v "$PDK:$PDK:ro" -w /w -e IR_DIR="$D" -e NET=$n \
    -e STD_LIB="$L/sg13cmos5l_stdcell/lib/sg13cmos5l_stdcell_typ_1p20V_25C.lib" \
    -e SRAM_LIB="$L/sg13cmos5l_sram/lib/RM_IHPSG13_1P_512x16_c2_bm_bist_typ_1p20V_25C.lib" \
    "$IMAGE" openroad -exit scripts/ir_drop.tcl > "$D/$n.log" 2>&1 & pids+=($!)
done
for p in "${pids[@]}"; do wait "$p" || { tail -20 "$D"/V*.log; exit 1; }; done
python3 scripts/ir_table.py "$D"
