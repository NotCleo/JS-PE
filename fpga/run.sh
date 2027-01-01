#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Steps of fpga/steps.md on Linux. Needs vivado or vivado_lab on PATH, or VIVADO=<folder with settings64.sh>.
#   run.sh list                         cables, boards and their consoles
#   run.sh program [SERIAL_A SERIAL_B]  both boards; stops if board A fails
#   run.sh record [SERIAL_A SERIAL_B]   captures of both boards until Ctrl-C, in captures/; nothing is overwritten
#   run.sh pack                         one archive to send back, without names, serial numbers and photo data
set -e -o pipefail
cd "$(dirname "$0")"
BITS=${BITS:-$PWD/bits}; OUT=${OUT:-$PWD/captures}; export HW_PORT=${HW_PORT:-3121}
SERIAL_DIR=${SERIAL_DIR:-/dev/serial/by-id}; LIMIT=100000000

stop() { echo; echo "STOPPED: $*"; exit 1; }
tools() {
  if ! command -v vivado_lab vivado >/dev/null && [ -f "$VIVADO/settings64.sh" ]; then set +e; . "$VIVADO/settings64.sh"; set -e; fi
  T=$(command -v vivado_lab || command -v vivado) ||
    stop "vivado or vivado_lab not found. Set VIVADO to the folder that holds settings64.sh: export VIVADO=/tools/Xilinx/Vivado/2023.2"
  up || { hw_server -d -s "tcp::$HW_PORT" >/dev/null || stop "hw_server does not start"; for _ in $(seq 20); do up && break; sleep 0.5; done; }
}
up() { (exec 3<>"/dev/tcp/localhost/$HW_PORT") 2>/dev/null; }   # one server for both boards

# Vivado prints the script itself with '# ' in front; of the rest, results and everything that looks like an error
show() {
  grep --line-buffered -v '^#' |
    grep --line-buffered -E '^(CABLE|BOARD|PROGRAMMED|READY|SAVED|NOTE)|ERROR|CRITICAL WARNING|FATAL|[Ee]rror:|[Aa]bnormal' || true
}
aside() {   # keeps the log of an earlier run under its time
  local log=$OUT/$1.log; mkdir -p "$OUT"
  [ ! -f "$log" ] || mv -f "$log" "${log%.log}_$(date -r "$log" +%H%M%S).log"
}
try() {   # <log name> <arguments of board.tcl>; returns Vivado's result
  local log=$OUT/$1.log; aside "$1"; shift
  "$T" -mode batch -nojournal -log "$log" -source "$PWD/vivado/board.tcl" -tclargs "$@" 2>&1 | show && return 0
  echo "       all messages: $log"; return 1
}
consoles() {   # serial ports that belong to the cables of the last list
  local a p n=0
  a=$(sed -n 's/^CABLE \([^ ]*\) *xc7a100t.*/\1/p' "$OUT/list.log" | head -1)
  for p in "$SERIAL_DIR"/*Digilent*-if01-port0; do     # Vivado may add a letter to the serial number
    [ -e "$p" ] && [ -n "$a" ] && [[ $p == *"${a:0:12}"* ]] && { echo "CONSOLE A  $p"; n=1; }
  done
  [ $n = 1 ] || echo "CONSOLE A  not found in $SERIAL_DIR"
  n=0; for p in "$SERIAL_DIR"/*FT232R*; do [ -e "$p" ] && { echo "CONSOLE B  $p"; n=$((n + 1)); }; done
  [ $n != 0 ] || echo "CONSOLE B  not found in $SERIAL_DIR: USB cable in J13 UART?"
  [ $n -le 1 ] || echo "NOTE more than one FT232R: pull the cable out of J13 and run this again to see which one is board B"
}

case "$1" in
  list) tools; try list list || stop "see the error above"; consoles ;;
  program)
    [ -d "$BITS" ] || stop "no folder $BITS: download the files first (step 2)"
    sums=$PWD/SHA256SUMS; (cd "$BITS" && sha256sum -c "$sums") || stop "a file is missing or damaged: download it again (step 2). Nothing was programmed"
    tools
    try program_a program a "$BITS" "$2" || stop "board A was not programmed, board B was left alone"
    try program_b program b "$BITS" "$3" || stop "board B was not programmed. Board A is, and waits for it"
    echo "Both boards are programmed" ;;
  record)
    tools; trap 'trap - INT TERM; kill 0' INT TERM; aside record_a
    try record_a record a "$BITS" "$OUT" "$2" & a=$!
    # board B only after board A holds its own cable: two searches at the same time find each other's cable busy
    for i in $(seq 240); do
      grep -q '^READY' "$OUT/record_a.log" 2>/dev/null && break
      kill -0 $a 2>/dev/null || { wait $a || stop "board A does not record"; }
      [ $i != 120 ] || echo "NOTE board A is not READY after a minute"
      sleep 0.5
    done
    (try record_b record b "$BITS" "$OUT" "$3" || echo "STOPPED: board B does not record. Ctrl-C ends board A too") &
    wait ;;
  pack)
    [ -d "$OUT" ] || stop "no folder $OUT"
    for n in 00 01 02 03 04 05 06 07 08 09 10 11; do for x in a b; do
      ls "$OUT"/d${n}_$x*.csv >/dev/null 2>&1 || echo "NOTE no capture d${n}_$x.csv"; done; done
    [ -s "$OUT/notes.txt" ] || echo "NOTE no captures/notes.txt"
    mapfile -d '' pics < <(find "$OUT" -type f \( -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.png' -o -iname '*.heic' \) -print0)
    if [ ${#pics[@]} != 0 ]; then    # place, time and phone are in every photo
      command -v exiftool >/dev/null || stop "exiftool is missing, and photos hold the place where they were taken. Install it (step 10) and run this again"
      exiftool -q -all= -tagsfromfile @ -Orientation -overwrite_original "${pics[@]}" || stop "exiftool failed: take the photo it names out of $OUT"
      echo "photo data removed from ${#pics[@]} photos"
    fi
    python3 tools/redact.py "$OUT"
    vid=$(find "$OUT" -type f \( -iname '*.mp4' -o -iname '*.mov' -o -iname '*.mkv' -o -iname '*.webm' -o -iname '*.avi' -o -iname '*.3gp' \))
    [ -z "$vid" ] || { echo "NOTE left out, send a link instead:"; echo "$vid"; }
    tar -czf cleo_fpga_results.tgz --owner=0 --group=0 --numeric-owner --exclude='*.[mM][pP]4' --exclude='*.[mM][oO][vV]' --exclude='*.[mM][kK][vV]' \
      --exclude='*.[wW][eE][bB][mM]' --exclude='*.[aA][vV][iI]' --exclude='*.3[gG][pP]' -C "$(dirname "$OUT")" "$(basename "$OUT")"
    size=$(stat -c %s cleo_fpga_results.tgz)
    [ "$size" -lt $LIMIT ] || { echo "largest files:"; find "$OUT" -type f -printf '%s %p\n' | sort -rn | head -5; stop "the archive has $((size / 1000000)) MB, the limit is 100 MB: make the photos smaller and run this again"; }
    echo "send: $PWD/cleo_fpga_results.tgz ($((size / 1000000 + 1)) MB)" ;;
  *) sed -n '3,8p' "$0" ;;
esac
