#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Steps of fpga/steps.md on Linux. Needs vivado or vivado_lab on PATH.
#   run.sh list                       cables and boards found
#   run.sh program [serial A serial B]  both boards
#   run.sh record                     captures of both boards until Ctrl-C, in captures/
#   run.sh pack                       one archive to send back, with user and machine names taken out
set -e
cd "$(dirname "$0")"
BITS=${BITS:-$PWD/bits}; OUT=${OUT:-$PWD/captures}
T=$(command -v vivado_lab || command -v vivado) || { echo "vivado or vivado_lab is not on PATH: source settings64.sh first"; exit 1; }
tcl() { l=$1; shift; mkdir -p "$OUT"; "$T" -mode batch -nojournal -log "$OUT/$l.log" -source "$PWD/vivado/board.tcl" -tclargs "$@"; }
show() { grep --line-buffered -E '^(CABLE|BOARD|PROGRAMMED|READY|SAVED|ERROR)' || true; }
server() {   # one server for both boards
  (exec 3<>/dev/tcp/localhost/3121) 2>/dev/null || { hw_server -d -s tcp::3121 >/dev/null; sleep 2; }
}
case "$1" in
  list) server; tcl list list | show ;;
  program)
    sums=$PWD/SHA256SUMS; (cd "$BITS" && sha256sum -c "$sums")
    server; tcl program_a program a "$BITS" "$2" | show; tcl program_b program b "$BITS" "$3" | show ;;
  record)
    server; trap 'kill 0' INT TERM
    tcl record_a record a "$BITS" "$OUT" "$2" | show & sleep 1
    tcl record_b record b "$BITS" "$OUT" "$3" | show & wait ;;
  pack)
    python3 tools/redact.py "$OUT"
    tar -czf cleo_fpga_results.tgz -C "$(dirname "$OUT")" "$(basename "$OUT")"; echo "send back: $PWD/cleo_fpga_results.tgz" ;;
  *) sed -n '3,8p' "$0" ;;
esac
