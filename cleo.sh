#!/usr/bin/env bash
# One entry point for everything in this repository, from a new computer to the layout.
#   ./cleo.sh setup                          installs what is missing on this computer
#   ./cleo.sh <task> ... [NAME=value ...]    runs tasks, for example: ./cleo.sh run-protocol PROTOCOL=spi_ctrl
#   ./cleo.sh list                           every task with its time; ./cleo.sh help <task> shows its commands without running them
#   ./cleo.sh --help                         this text, every task and every setting
#   ./cleo.sh                                runs the tasks that are switched on below
#
# Flags, anywhere on the line:
#   --yes          no questions: installs packages too      --setup      set up what is missing without asking, then run the task
#   --dry-run      only print the commands                  --docker     run in the project's image, nothing else is needed
#   --jobs N       parallel jobs                            --log DIR    folder for the logs, default build/logs
#   --verbose      print every shell command as it runs     --quiet      one line per step, the rest goes to the log
#   --all          with setup: every part, also Docker and OCaml
#
# Exit status: 0 passed, or only explained; 1 a task failed; 2 not run: setup, a tool or a board is missing, or a wrong
# command line; 130 stopped with Ctrl-C, 143 stopped by a TERM signal

# ============================================ TASKS ============================================
# Remove the "#" at the start of a "run" line to switch the task on. After it: time | what it needs | what it does.
# Times are from a laptop with 4 to 12 jobs; "not timed" means that nobody has written one down.
tasks() { :
# == start here
# run setup             # 1-10 min  | -            | find out what this computer has and install the rest, 1 to 10 min, depending on the network (./cleo.sh setup --dry-run only tells)
# run check             # 1.5 min   | python suite | does the setup work: every tool runs once, documents and generated files agree
# run check-full        # 1-2.5 h   | python suite | the same with every simulator test
# run run-protocol      # 3 min     | python suite | assemble PROTOCOL with its timing result, then its simulator test and its RTL test
# run everything        # 8 h       | python suite | the full local set, one after the other, with a table at the end
# == protocols
# run assemble          # 1 s       | python       | assemble PROTOCOL, or your own file: ./cleo.sh assemble my.s (./cleo.sh assemble --help)
# run simulate          # 1 s       | python       | run a program on the simulator and draw its pads: ./cleo.sh simulate my.s --text Hi (./cleo.sh simulate --help)
# run new-protocol      # 30 s      | python suite | make the files of a new protocol called NEW, then assemble and test it
# run fit               # 2 s       | python       | do these programs fit on the chip together: ./cleo.sh fit uart_tx uart_rx spi_ctrl (docs/09_budgets.md)
# run budgets           # 30 s      | python       | write the tables of docs/09_budgets.md again after a change to a program
# run verify-existing   # 50 min    | python suite | everything that checks PROTOCOL: lint, simulator, RTL in lockstep, proofs, sigrok
# run verify-new        # 3 min     | python suite | the same for your protocol NEW
# run custom-verify     # 30 s      | python suite | tests, models, sigrok checks and properties you added, for NEW (or PROTOCOL)
# run scenario          # 10 s      | python suite | run the bench of the file SCENARIO
# run trial-draw        # 1 s       | python       | repeat the public draw of the five trial protocols
# == demos
# run application       # 1-12 min  | python suite | one use of the chip, APP: sensor, controller-reload, driver-test, monitor, bridge, fault
# run demo-joybus       # 3 min     | python suite | a protocol the chip was not made for, from its program to the RTL (docs/05_demo_new_protocol.md)
# run demo-hotswap      # 5 min     | python suite | programs loaded, started, stopped and replaced while other engines run (docs/08_demo_hotswap.md)
# run sim               # 1.5 min   | docker       | the chip in your browser: builds the page of simulator/ and serves it on PORT
# run fpga              # 25 min    | python suite | the prototype on an FPGA board, simulated: pins, lint, proof of its memory, every demo (fpga/README.md)
# run fpga-build        # 15 min    | python       | its Vivado project, bitstream and release files, needs Vivado 2023.2
# run fpga-board        # 2 min     | python       | at the board, needs Vivado: ./cleo.sh fpga-board record, or check <captures> (fpga/steps.md)
# run board             # 10 s      | python board | build the image of the example EXAMPLE, copy it to the demo board, run it (never run on a board yet)
# == verification
# run software          # 40 min    | python       | the tests of assembler, simulator and programs (SLOW=yes: the slow ones too, 2 h)
# run system-tests      # 20 min    | python suite | the whole chip, RTL against the simulator in every clock (MODULE=test_uart: only that file)
# run block-tests       # 15 s each | python suite | each RTL block alone, 15 s per block (MODULE=jspe_fifo: only that one)
# run lint              # 10 s      | python suite | Verilator warnings, and no latch and no loop in the structure
# run formal            # 5 s       | python suite | proofs of the RTL block BLOCK, or of every block with BLOCK=all
# run mutation          # 10 s      | python suite | plant errors in the RTL block BLOCK: the proofs must find each one
# run equiv             # 2 min     | python suite | prove that src/ equals the RTL before its last changes
# run sim-check         # 6 min     | python suite docker | the chip in the browser against the RTL in Icarus: every pad on every clock, then the page (simulator/README.md)
# run indep-model       # 5 min     | python       | a second model, written from the documents only, against the simulator, from seed SEED
# run indep-faults      # 20 min    | python       | plant errors in that second model: the comparison must find them
# run random            # not timed | python suite | random traffic, SEEDS seeds for each program on the simulator and for UART, SPI, I2C on the RTL
# run coverage          # 80 min    | python suite | which lines of the RTL and which instructions the tests reach
# run edge-delay        # 22 min    | python suite | the system tests with every input edge up to one clock late, from seed SEED
# run long-runs         # 25 min    | python suite | two slow protocols at their real rate, and 100 KB of echo on the RTL
# run micropython       # 2 min     | python micropython | the code of the board in MicroPython, with a simulated board
# run sigrok            # 12 min    | python suite sigrok | sigrok decodes the pads of the simulated chip, every recorded case
# run margin            # 15 min    | python       | how far a partner's timing may be off, measured on the simulator
# run hardcaml          # 5 min     | python suite hardcaml | prove that the Hardcaml port equals the Verilog
# run hardcaml-sim      # 2 min     | python suite hardcaml | the Hardcaml port in its own simulator, compared with the ISS on every pad and clock
# run interop           # 20 min    | python suite | outside software against the simulated chip: OpenOCD, USB/IP, ARP
# run driver-bench      # 5 min     | docker       | stock Linux drivers in a virtual machine against Cleo with faults, FAULTS
# run pio-check         # 3 min     | python       | our model of the RP2350's PIO against Raspberry Pi's examples and a second emulator
# == layout
# run change-rtl        # 1.5 h     | python suite | after a change in src/: lint, structure, block and system tests, proofs, Hardcaml
# run area              # 20 s      | python suite | cells per module before layout (MODULE=jspe_alu: only that one)
# run gate-level        # 2 h, CI   | -            | explains how to run every RTL test on the netlist of the layout, on your fork
# run layout            # 2 h, CI   | -            | explains how to build the chip layout, on your fork, and how to run its sign-off
# run netlist-test      # 11 min    | python suite github | one system test, TEST, on the netlist of the layout run RUN
# run netlist-proof     # 1 min     | python suite github | prove that the netlist of RUN equals the RTL
# run delay-test        # 50 min    | python suite github | TEST on that netlist with the delays of the layout, CORNER slow or fast
# run x-check           # 3 min     | python suite github | can an unknown bit after power-up reach a pad of the netlist of RUN
# run power             # not timed | python suite github docker | power of three workloads on the netlist of RUN
# run ir-drop           # 5 min     | python github docker | voltage drop on the supply wires of the layout run RUN
# == tools
# run shell             # -         | python suite | a shell with every tool on its path; with a command after it: runs that command
# run make              # -         | python suite | any target of the Makefile: ./cleo.sh make help
# run docs              # 1 min     | python suite | the checks of documents, tables, drawings and generated files
# run refresh-docs      # 1 min     | python suite | write every number, table, drawing and generated page again; run it after any change, then commit
# run diagrams          # 8 s       | python       | draw every diagram into build/diagrams
# run spice             # 1 min     | python spice | the external circuits in ngspice, each value against its limit
# run cycle-counts      # 1 min     | python suite | clocks per scenario on the RTL against the table of docs/15_timing.md
# run cycle-tables      # not timed | python       | record and measure every scenario again for docs/15_timing.md
# run fresh-clone       # 1 min     | python suite | clone this commit and run every quick command of the guide in the clone
# run clean             # 1 s       | -            | remove simulation output, logs and build/ (the setup stays)
}

# =========================================== SETTINGS ==========================================
PROTOCOL=uart_tx                    # a program of docs/spec/programs/, without .s
NEW=demo                            # the name of your own protocol: letters, digits and _
PROGRAMS="uart_tx uart_rx"          # what the task fit puts together: names of programs or paths of .s files
SLOTS=                              # slot map for the task fit, such as 0,1,0,1; empty: the one the programs ask for
SCENARIO=scenarios/uart_echo.yaml   # a file of scenarios/, or your own
VCD=                                # task scenario on the RTL: record the pads in this file
APP=sensor                          # the use that the task application runs
EXAMPLE=tt_demoboard/cleo_uart_echo # task board: a file of host/examples/, without .py
BACKEND=rtl                         # iss: the simulator only; rtl: the simulator, then the RTL
FAULTS=subset                       # driver bench: subset, all, a bus (i2c, spi, usb), a driver (lm75), a row (lm75/nack-once), openocd,
                                    # repro: its three findings without Cleo, or remove: deletes its image and downloads
BLOCK=arb                           # an RTL block of formal/, or all
MODULE=                             # one test file (system-tests, edge-delay) or RTL module (block-tests, area); empty: all
SLOW=                               # yes: the task software runs the slow tests too, power every workload
SEED=1                              # first random seed of indep-model, edge-delay
SEEDS=20                            # number of seeds of the task random
RUN=                                # a layout run on GitHub less than 90 days old; empty: the newest that passed
TEST=test_uart.test_u3_u7_duplex    # a system test for netlist-test and delay-test: file.test; netlist-test also takes all
CORNER=slow                         # task delay-test: slow or fast
PORT=8000                           # task sim: the page is at http://localhost:PORT/
CLK_HZ=                             # clock of the image in Hz; empty: the one written in the program
J=                                  # parallel jobs; empty: one per CPU, as the memory allows, at most JOBS_MAX
JOBS_MAX=12                         # the most jobs that are chosen without --jobs
LOCK=                               # a file name: long steps of several shells wait for each other, at low priority
# ======================================= end of the settings ===================================

set -uo pipefail
CALLER=$PWD SELF=${BASH_SOURCE[0]}
while [ -L "$SELF" ]; do  # started through a link
  link=$(readlink "$SELF"); case $link in /*) SELF=$link ;; *) SELF=$(dirname "$SELF")/$link ;; esac
done
cd "$(dirname "$SELF")" || exit 1
ROOT=$PWD SELF=$PWD/$(basename "$SELF")
GUIDE="template/README.md section 11, https://github.com/NotCleo/JS-PE/blob/main/template/README.md#11-troubleshooting"
NAMES="PROTOCOL NEW PROGRAMS SLOTS SCENARIO VCD APP EXAMPLE BACKEND FAULTS BLOCK MODULE SLOW SEED SEEDS RUN TEST CORNER PORT CLK_HZ J LOCK"
unset PYTHONPATH                    # another toolchain's packages break pytest
DRY='' YES='' QUIET='' VERBOSE='' DOCKER='' SETUP='' ALL='' LOGDIR=$ROOT/build/logs ARGS=$*
GIVEN='' HINT='' TASK_PID='' SIG='' REST=() FIT=()
in_list() { [[ " $2 " == *" $1 "* ]]; }
# shellcheck source=scripts/cleo_lib.sh
. scripts/cleo_lib.sh
# shellcheck source=scripts/cleo_setup.sh
. scripts/cleo_setup.sh
PYT='JSPE_LINT=error PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q -p xdist.plugin'

# ---- a step shows its command, what to expect and its time; a task ends with PASS, FAIL or NOT RUN
step() {  # expected result, command as one string; a failing step ends the task
  local t=$SECONDS rc
  printf '\n%s$ %s%s\n  expected: %s\n' "$BOLD" "$2" "$PLAIN" "$1"
  [ -z "$DRY" ] || return 0
  if [ -n "$QUIET" ]; then printf '  %s ... ' "$(cut -c1-90 <<< "$2")" >&3; fi
  command_line "$2"; rc=$?
  if [ -n "$QUIET" ]; then if [ $rc = 0 ]; then echo "done, $(took $t)" >&3; else echo "failed" >&3; fi; fi
  if [ $rc = 0 ]; then echo "  done, $(took $t)"; return 0; fi
  echo "$2" > "$STATE/failed"; echo "$HINT" > "$STATE/hint"
  exit 1
}

long() {  # a step that uses every job: waits for its turn if LOCK is set
  if [ -n "$LOCK" ]; then step "$1" "flock $(printf %q "$LOCK") nice -n 10 bash -c $(printf %q "$2")"; else step "$1" "$2"; fi
}

say() { printf '\n%s\n' "$*"; }
skip() { echo; echo "SKIPPED: $*"; echo "$*" >> "$STATE/skipped"; }
fail() { echo "$1" > "$STATE/failed"; echo "$2" > "$STATE/hint"; exit 1; }
not_run() { echo "$*" > "$STATE/why"; [ -z "$DRY" ] || exit 0; exit 2; }
explained() { echo "$*" > "$STATE/why"; [ -z "$DRY" ] || exit 0; exit 3; }

keep() {  # a check may rewrite these reports: those without changes before the task are put back at its end
  local f list=''
  [ -z "$DRY" ] && [ -e .git ] || return 0
  for f in "$@"; do ! git diff --quiet HEAD -- "$f" || list="$list $f"; done
  [ -z "$list" ] || trap 'put_back '"$list" EXIT
}
put_back() {
  local f
  for f in "$@"; do
    git diff --quiet HEAD -- "$f" || { mkdir -p build; cp "$f" build/; git checkout -q HEAD -- "$f"; echo "  $f put back, the new one is build/$(basename "$f")"; }
  done
}

field() {  # task, 1 time | 2 needs | 3 explanation: from its TASKS line
  awk -v t="$1" -v n="$2" '/^tasks\(\)/ {on = 1} /^}/ {on = 0}
    on && /^#? *run / {l = $0; sub(/^#? *run +/, "", l); split(l, w, " "); if (w[1] != t) next; sub(/^[^#]*# */, "", l)
      split(l, f, " *[|] *"); s = f[n]; if (n == 3) {s = l; sub(/^[^|]*[|][^|]*[|] */, "", s)} sub(/ +$/, "", s); print s; exit}' "$SELF"
}
all_tasks() { awk '/^tasks\(\)/ {on = 1} /^}/ {on = 0} on && /^#? *run / {sub(/^#? *run +/, ""); print $1}' "$SELF"; }
is_task() { in_list "$1" "$(all_tasks | tr '\n' ' ')"; }

one() {  # one task from start to end; sets WHY
  local task=$1 t=$SECONDS rc n needs
  rm -f "$STATE"/failed "$STATE"/hint "$STATE"/why "$STATE"/skipped
  WHY=''
  printf '\n%s=== %s%s: %s\n    about %s; settings:' "$BOLD" "$task" "$PLAIN" "$(field "$task" 3)" "$(field "$task" 1)"
  for n in $(settings "$task"); do printf ' %s=%s' "$n" "${!n}"; done; echo
  activate
  if [ "$task" = setup ]; then
    machine
    # shellcheck disable=SC2046
    setup $(setup_parts); rc=$?
    [ $rc = 0 ] || WHY="setup is not complete"
    return $rc
  fi
  if [ -n "$DRY" ]; then ("task_${task//-/_}"); echo; return 0; fi
  needs=$(field "$task" 2)
  # shellcheck disable=SC2086
  [ "$needs" = - ] || require "$task" $needs
  if in_list hardcaml "$needs"; then hardcaml_ready; fi  # its path, which the check in a subshell does not leave behind
  activate
  [ -z "$VERBOSE" ] || { machine; echo "  PATH             $PATH"; }
  (TASK_PID=''; trap 'stop_child; exit 143' TERM HUP; "task_${task//-/_}") <&5 &
  TASK_PID=$!
  await $TASK_PID; rc=$?
  TASK_PID=''
  if [ -n "$SIG" ]; then note ""; note "STOPPED  $task after $(took "$t")"; finish "$SIG"; fi
  WHY=$(cat "$STATE/why" 2> /dev/null)
  n=0; [ ! -f "$STATE/skipped" ] || n=$(($(wc -l < "$STATE/skipped")))
  note ""
  case $rc in
    0) note "${GREEN}PASS${PLAIN}  $task, $(took "$t")$([ "$n" = 0 ] || echo ", without what is marked SKIPPED above ($n)")"
       [ "$n" = 0 ] || WHY="$n parts skipped" ;;
    2 | 3) note "${YELLOW}NOT RUN${PLAIN}  $task: $WHY"; if [ $rc = 3 ]; then return 0; fi; return 2 ;;
    *) WHY=$(cat "$STATE/failed" 2> /dev/null || echo "ended with status $rc")
       if [ -n "$QUIET" ]; then sleep 0.3; echo "      last lines of the log:" >&3; tail -n 15 "$LOG" | sed 's/^/      | /' >&3; fi
       note "${RED}FAIL${PLAIN}  $task, $(took "$t"), at: $WHY"
       note "      check: $(cat "$STATE/hint" 2> /dev/null)"
       note "      log:   $LOG"
       note "      more:  $GUIDE"; return 1 ;;
  esac
}

several() {  # tasks, one after the other: worst status, and a table if there is more than one
  local task t rc r table='' worst=0
  for task in "$@"; do
    t=$SECONDS
    one "$task"; rc=$?
    case $rc in 0) r=PASS; [ -z "$WHY" ] || [ "$(field "$task" 2)" != - ] || r="NOT RUN" ;; 2) r="NOT RUN"; [ $worst = 1 ] || worst=2 ;; *) r=FAIL; worst=1 ;; esac
    table="$table$(printf '%-8s  %-16s  %11s  %s' "$r" "$task" "$(took "$t")" "$(cut -c1-70 <<< "$WHY")")"$'\n'
  done
  if [ $# -gt 1 ] && [ -z "$DRY" ]; then note ""; note "$(printf '%-8s  %-16s  %11s  %s' Result Task Time Note)"; note "$table"; fi
  return $worst
}

finish() {  # exit status, from the main shell
  if [ -n "$LOG" ] && [ -n "$TEE" ]; then note "log: ${LOG#"$ROOT"/}"; fi
  exit "$1"
}

on_signal() {  # exit status
  SIG=$1
  if [ -n "$TASK_PID" ]; then kill -TERM "$TASK_PID" 2> /dev/null; return; fi
  stop_child
  finish "$1"
}

setup_parts() {
  if [ -n "$ALL" ]; then echo "$ALL_PARTS"; elif [ ${#REST[@]} -gt 0 ]; then echo "${REST[*]}"; else echo "$STANDARD"; fi
}

settings() {  # the settings a task reads
  case $1 in
    assemble | simulate) echo PROTOCOL CLK_HZ ;;
    run-protocol | verify-existing) echo PROTOCOL BACKEND CLK_HZ J LOCK ;;
    new-protocol | verify-new) echo NEW BACKEND CLK_HZ J LOCK ;;
    fit) echo PROGRAMS SLOTS CLK_HZ ;;
    budgets) echo J ;;
    custom-verify) echo NEW PROTOCOL BACKEND J LOCK ;;
    scenario) echo SCENARIO BACKEND VCD ;;
    application) echo APP BACKEND J LOCK ;;
    formal | mutation) echo BLOCK J LOCK ;;
    indep-model | indep-faults) echo SEED J LOCK ;;
    software) echo SLOW J LOCK ;;
    system-tests | block-tests) echo MODULE J LOCK ;;
    edge-delay) echo SEED MODULE J LOCK ;;
    random) echo SEEDS J LOCK ;;
    area) echo MODULE ;;
    netlist-test) echo RUN TEST J ;;
    delay-test) echo RUN TEST CORNER ;;
    power) echo RUN SLOW J ;;
    netlist-proof | x-check | ir-drop) echo RUN ;;
    demo-joybus | demo-hotswap | sim-check | hardcaml | hardcaml-sim | change-rtl | everything | equiv | coverage | long-runs | micropython | sigrok | margin | cycle-tables) echo J LOCK ;;
    interop) echo LOCK ;;
    fpga) echo J LOCK ;;
    driver-bench) echo FAULTS J ;;
    sim) echo PORT ;;
    board) echo EXAMPLE CLK_HZ ;;
  esac
}

# ---- parts that several tasks use
tests_of() {  # program, iss | rtl | sigrok | formal: names on one line
  if [ -n "$DRY" ] && ! have python3; then echo "<$2 tests of $1>"; return 0; fi
  python3 scripts/program_tests.py "$1" "$2" 2> "$STATE/err" | tr '\n' ' ' | sed 's/ $//' || fail "$(cat "$STATE/err")" "$3"
}

program() {  # stop early if there is no such program; a dry run of a new one goes on
  [ -f "docs/spec/programs/$1.s" ] || [ -n "$DRY" ] || fail "no docs/spec/programs/$1.s" "$2"
}

assemble() {
  local d='' f=docs/spec/programs/$1.s
  if [ -n "$CLK_HZ" ]; then
    if grep -q '^\.equ CLK_HZ' "$f" 2> /dev/null; then d=" --clk $CLK_HZ"; else say "$1.s has its times written in clocks: CLK_HZ is not used."; fi
  fi
  HINT="a missed deadline names the path that is too long: fewer instructions, a lower rate or more memory slots"
  step "words, engines, and every deadline ok: the clocks needed are not more than the clocks allowed" "python3 scripts/program.py assemble $f$d"
}

simulator() {  # test files, slow: with the tests that take over 20 s
  HINT="the assertion shows the first wrong value; compare the program with its design note"
  long "all passed; a read of something never written also fails" "$PYT -n $J$([ "${2:-}" = slow ] || echo " -m 'not slow'") $1"
}

on_rtl() {  # test modules
  local m
  if [ "$BACKEND" = iss ]; then skip "the RTL tests, because BACKEND=iss"; return; fi
  if [ -z "$1" ]; then skip "the RTL tests: this program has simulator tests only, see its row in docs/07_protocols.md"; return; fi
  HINT="the log folder in the last line shows the clock and the pad where RTL and simulator differ"
  for m in $1; do long "PASS, FAIL 0; every output pad equals the simulator in every clock" "make test-par M=$m J=$J"; done
}

sigrok() {  # test modules
  [ "$BACKEND" != iss ] || return 0
  if [ -z "$1" ]; then skip "sigrok: no recorded case for this program, reasons in docs/10_verification.md section 14"; return; fi
  if [ -z "$DRY" ] && ! command -v sigrok-cli > /dev/null; then skip "sigrok: no sigrok-cli here, install it with: ./cleo.sh setup sigrok"; return; fi
  HINT="other data than expected: the decoder's options, or a real difference"
  long "0 unexplained failures" "make sigrok M='$1'"
}

proofs() {  # blocks, or all
  keep formal/RESULTS.md
  HINT="the counterexample is a waveform below build/formal/; a missing tool: ./cleo.sh setup"
  if [ "$1" = all ]; then long "every property PASS" "make formal-all J=$J"
  else long "every property PASS" "make formal-all J=$J FORMAL_ALL='$1'"; fi
}

verify() {  # program, hint if it does not exist
  local iss rtl sig blk
  program "$1" "$2"
  if [ -f "docs/spec/programs/$1.s" ]; then
    iss=$(tests_of "$1" iss "$2") && rtl=$(tests_of "$1" rtl "$2") && sig=$(tests_of "$1" sigrok "$2") && blk=$(tests_of "$1" formal "$2") || exit 1
  else iss=sw/tests/test_trial_$1.py rtl=test_trial_$1 sig=$rtl blk="arb fifo ..."; fi
  assemble "$1"
  HINT="the first message names the file and the line in src/"
  step "lint done" "make lint"
  simulator "$iss" slow
  on_rtl "$rtl"
  proofs "$blk"
  sigrok "$sig"
}

port_equals_rtl() {
  HINT="after a change in src/ the same change is needed in src_hardcaml/src/"
  long "every module equivalent" "PATH=\"$OSS:\$PATH\" scripts/hardcaml_equiv.sh -j $J"
}

on_a_fork() {
  cat <<'T'

These steps need the process files and hours of computing, so they run in GitHub Actions, on your own fork:

  gh auth login
  gh repo fork NotCleo/JS-PE --remote --remote-name fork
  git switch -c mychange && git add -A && git commit -m "my change" && git push fork mychange
  gh workflow run gds.yaml -R <you>/JS-PE --ref mychange
  gh run list -R <you>/JS-PE --workflow gds.yaml

Before the first run, switch on Actions in the settings of the fork.
T
}

# ---- the tasks
task_check() {
  keep formal/RESULTS.md
  HINT="the lines below the first FAIL give the reason, its whole output is in build/workspace/"
  step "all checks passed" "scripts/workspace_check.sh --quick"
  [ -n "$DRY" ] || [ -e .git ] || skip "src/ against the tag rtl-freeze, the files/ index and doc_lint: they need a git clone, this folder has no .git"
}

task_run_protocol() {
  local h="PROTOCOL is a file name in docs/spec/programs/ without .s" iss rtl
  program "$PROTOCOL" "$h"
  iss=$(tests_of "$PROTOCOL" iss "$h") && rtl=$(tests_of "$PROTOCOL" rtl "$h") || exit 1
  assemble "$PROTOCOL"
  simulator "${iss%% *}"
  on_rtl "${rtl%% *}"
}

task_new_protocol() {
  local new=1
  if [ -f "docs/spec/programs/$NEW.s" ] && [ -f "sw/tests/test_trial_$NEW.py" ]; then new='' && say "The files of $NEW exist and stay as they are."
  else
    HINT="exists: the name is taken, choose another NEW"
    step "wrote a program, a design note and two tests" "python3 sw/trial/new_protocol.py --dry $NEW"
  fi
  assemble "$NEW"
  simulator "sw/tests/test_trial_$NEW.py"
  on_rtl "test_trial_$NEW"
  [ -z "$new" ] || say "The template is a working UART sender. Now change docs/spec/programs/${NEW}_design.md, then $NEW.s, then the tests: template/README.md section 6."
  return 0
}

task_fit() {
  local c
  [ ${#FIT[@]} -gt 0 ] || read -ra FIT <<< "$PROGRAMS"
  c="python3 scripts/fit.py$(printf ' %q' "${FIT[@]}")${SLOTS:+ --slots $SLOTS}${CLK_HZ:+ --clk $CLK_HZ}"
  HINT="each line above is one reason, with the option that helps if there is one; docs/09_budgets.md section 1"
  step "FITS, with the options to assemble them; or DOES NOT FIT, with every reason" "$c"
}

task_budgets() {
  HINT="the message names the program that does not assemble"
  step "every program and every pair counted; commit docs/09_budgets.md and docs/budget_pairs.csv" "python3 scripts/budgets.py -j $J"
}

task_demo_joybus() {  # the steps of docs/05_demo_new_protocol.md, in its order
  local s=scenarios/joybus_pad.yaml ref=sw/tests/trial_joybus_ref.py BACKEND=rtl CLK_HZ=''
  say "Joybus, the controller bus of the N64 and GameCube: Cleo is the controller, the host supplies buttons and stick."
  assemble joybus_dev
  simulator sw/tests/test_trial_joybus.py
  on_rtl test_trial_joybus
  HINT="the line that fails shows what the console received"
  step "PASS joybus_pad: two state replies, one identify, no answer to command 02" "make scenario S=$s"
  step "PASS 1, FAIL 0; the pads are recorded in build/joybus.vcd" "make scenario S=$s BACKEND=rtl VCD=build/joybus.vcd"
  HINT="the message gives the time in the recording at which a pulse is outside the limits"
  step "four commands read from the recording by a decoder that shares no code with the project, then PASS" \
    "python3 $ref build/joybus.vcd --svg build/joybus.svg --expect 00:050002,01:A00150B0,02:,01:A00150B0"
  say "The waveform is in build/joybus.svg. Nothing here has run on a board or with a console."
}

task_demo_hotswap() {  # docs/08_demo_hotswap.md
  local BACKEND=rtl logs=test/sim_build/rtl_par/log/test_hotswap
  say "UART, SPI, I2C and Joybus on one chip: each program is loaded, started, stopped or replaced while the others run."
  simulator sw/tests/test_hotswap.py slow
  on_rtl test_hotswap
  HINT="the first clock with other pads counts from the start of that program"
  step "the partners after each step on the RTL, then four programs with the pads they have alone" \
    "grep -ho 'step [1-5]:.*' $logs.test_uart_and_spi_as_alone.log && grep -ho 'HOTSWAP.*' $logs.*_as_alone.log"
  step "the planted write changes the pads of I2C only" "grep -ho 'HOTSWAP.*' $logs.test_planted_write_is_found.log"
  mkdir -p build
  step "build/hotswap.light.svg and build/hotswap.dark.svg, drawn from a new run" "python3 scripts/diagrams/hotswap.py build"
  say "Nothing here has run on a board."
}

task_verify_existing() { verify "$PROTOCOL" "PROTOCOL is a file name in docs/spec/programs/ without .s"; }
task_verify_new() { verify "$NEW" "make it first: ./cleo.sh new-protocol NEW=$NEW"; }

task_custom_verify() {
  # your files: new or changed ones in git, and the tests of NEW, or of PROTOCOL if NEW does not exist or PROTOCOL was given
  local name=$PROTOCOL iss rtl sig='' m f changed blk
  if [ -f "docs/spec/programs/$NEW.s" ] && ! in_list PROTOCOL "$GIVEN"; then name=$NEW; fi
  program "$name" "PROTOCOL or NEW is a file name in docs/spec/programs/ without .s"
  iss=$(tests_of "$name" iss "") && rtl=$(tests_of "$name" rtl "") || exit 1
  iss=${iss%% *} rtl=${rtl%% *}
  changed=$(git status --porcelain -uall -- sw/tests test formal | cut -c4-)
  for f in $(grep -oE '^sw/tests/[a-z]\w*\.py$' <<< "$changed"); do
    case $(basename "$f") in test_*) iss="$iss $f" ;;
      *) iss="$iss $(grep -lE "^(from|import) $(basename "$f" .py)\b" sw/tests/test_*.py | tr '\n' ' ')" ;; esac
  done
  for f in $(grep -oE '^test/test_\w+\.py$' <<< "$changed"); do rtl="$rtl $(basename "$f" .py)"; done
  iss=$(tr ' ' '\n' <<< "$iss" | sort -u | xargs) rtl=$(tr ' ' '\n' <<< "$rtl" | sort -u | xargs)
  for m in $rtl; do ! grep -q sigrok_hook "test/$m.py" || sig="$sig $m"; done
  blk=$(grep -oE '^formal/(fv_)?[a-z_]+\.(v|sby)$' <<< "$changed" | sed -E 's#formal/(fv_)?##; s#\..*##; s#^seq_.*#seq#' | sort -u | xargs)
  say "Checks of $name, and every test, model or property file that is new or changed in git. How to write them: template/verification/README.md"
  simulator "$iss"
  on_rtl "$rtl"
  sigrok "${sig# }"
  [ -z "$blk" ] || proofs "$blk"
}

task_scenario() {
  local s v=''; s=$(printf %q "$SCENARIO")
  [ -f "$SCENARIO" ] || fail "no file $SCENARIO" "SCENARIO is the path of a YAML file, see scenarios/README.md"
  HINT="rejected: the message names both owners of the pad, engine or memory word; FAIL: the line shows what was measured"
  if [ "$BACKEND" = board ]; then
    step "board files build/<name>.json and .bin; nothing has run on a board" "make scenario S=$s BACKEND=board"; return
  fi
  step "one PASS line per expectation, then PASS and its name" "make scenario S=$s"
  [ "$BACKEND" = rtl ] || return 0
  if ! grep -q '^backends:' "$SCENARIO" || grep -qE '^backends:.*\brtl\b' "$SCENARIO"; then
    [ -z "$VCD" ] || v=" VCD=$(printf %q "$VCD")"
    step "PASS 1, FAIL 0${v:+; the pads are in $VCD}" "make scenario S=$s BACKEND=rtl$v"
  else skip "the RTL run: the line backends of $SCENARIO does not list rtl"; fi
}

task_application() {
  say "What it shows, and its wiring: docs/13_applications.md"
  case $APP in
    sensor) SCENARIO=scenarios/i2c_sensor_stretch.yaml; task_scenario
      simulator "sw/tests/test_usecases.py -k sensor"; on_rtl test_usecases ;;
    controller-reload) simulator "sw/tests/test_usecases.py -k 'reload or keep'"; on_rtl test_usecases ;;
    driver-test) SCENARIO=scenarios/usb_enum.yaml; task_scenario
      simulator "sw/tests/test_usb_enum.py sw/tests/test_i2c_family.py"; on_rtl test_i2c_family ;;
    monitor) SCENARIO=scenarios/uart_monitor.yaml; task_scenario
      simulator "sw/tests/test_i2c_mon.py sw/tests/test_spi_mon.py sw/tests/test_uart_mon.py sw/tests/test_usb_sniff.py"; on_rtl test_monitor ;;
    bridge) SCENARIO=scenarios/bridge_uart_spi.yaml; task_scenario
      simulator sw/tests/test_bridge.py; on_rtl test_bridge ;;
    fault) SCENARIO=scenarios/fault_campaign_uart.yaml; task_scenario
      simulator sw/tests/test_faults.py; on_rtl test_fault ;;
    *) fail "no application '$APP'" "APP is sensor, controller-reload, driver-test, monitor, bridge or fault" ;;
  esac
}

blocks() { ls formal/mutants/*.yaml | sed 's#.*/##; s#\.yaml##' | xargs; }

task_formal() {
  [ "$BLOCK" = all ] || in_list "$BLOCK" "$(blocks)" || fail "no block '$BLOCK'" "BLOCK is all or one of: $(blocks)"
  if [ "$BLOCK" = all ]; then proofs all; return; fi
  keep formal/RESULTS.md
  HINT="the counterexample is a waveform below build/formal/; a missing tool: ./cleo.sh setup"
  long "every property PASS, every cover with the clock it was reached" "make formal B=$BLOCK"
}

task_mutation() {
  local b list=$BLOCK
  [ "$BLOCK" != all ] || list=$(blocks)
  keep formal/RESULTS.md
  HINT="a new survivor is an error that no property sees: add a property in formal/fv_<block>.v"
  for b in $list; do
    in_list "$b" "$(blocks)" || fail "no block '$b'" "BLOCK is all or one of: $(blocks)"
    long "every mutant caught, except those the list calls equivalent" "MUT_J=$J make mutate B=$b"
  done
}

task_indep_model() {
  HINT="a difference: level and seed are in the line above; sw/indep/README.md says how to decide which side is wrong"
  long "0 mismatches in every line" "python3 sw/indep/diff_test.py single short long chip link --n 40 --seed $SEED --jobs $J"
  long "0 mismatches" "python3 sw/indep/diff_test.py programs --n 1 --seed $SEED --jobs $J"
}

task_hardcaml() {
  port_equals_rtl
}

task_hardcaml_sim() {
  HINT="the first line of a mismatch names the clock and the pad; the recordings and logs are in build/cyclesim"
  long "five system tests recorded, 0 mismatches in each, both planted errors found" "scripts/hardcaml_sim.sh -j $J"
}

task_interop() {
  HINT="the log is test/last_interop.log"
  if [ -n "$DRY" ] || [ -x "$OSS/openocd" ] || command -v openocd > /dev/null; then
    long "PASS: OpenOCD finds the chip over JTAG and SWD, reads and writes memory" "make interop"
  else skip "OpenOCD: not found; it is part of the OSS CAD Suite: ./cleo.sh setup suite"; fi
  step "passed: a USB/IP client reads every descriptor from the simulator" "make interop-usbip"
  long "PASS: the same against the RTL" "make interop-usbip-rtl"
  long "PASS: ARP and ping, request and answer, against the RTL$([ -z "${CLEO_TAP:-}" ] && echo ", from a test client")" "make interop-arp-rtl"
  skip "attaching the USB device to the Linux kernel: needs root and the module vhci-hcd. Steps: docs/10_verification.md section 15; CI does it in the interop workflow"
  [ -n "${CLEO_TAP:-}" ] || skip "ARP and ping from the Linux kernel: needs a TAP device, which root makes. Steps: .github/workflows/interop.yaml, job arp; then CLEO_TAP=tap0 ./cleo.sh interop"
}

task_driver_bench() {
  local b=tools/driver_bench/run.sh cache=${CLEO_BENCH_CACHE:-../driver-bench-cache}
  [ -d "$cache" ] || cache=$TOOLS/driver-bench
  export CLEO_BENCH_CACHE=$cache
  HINT="the log above shows the row and the kernel's messages; tools/driver_bench/README.md"
  export J
  if [ "$FAULTS" = remove ]; then step "its containers, image and downloads are gone" "tools/driver_bench/clean.sh"; return; fi
  step "the container is built" "$b build"
  [ -z "$DRY" ] && [ -f "$cache/guest.qcow2" ] || step "image checked, all modules found (once, about 1 GB to download)" "$b fetch && $b provision"
  case $FAULTS in
    subset) step "four rows, each 'as recorded'" "$b subset" ;;
    openocd | repro) step "one line per run, then what was seen" "$b $FAULTS" ;;
    all) step "every row twice, then the tables of docs/11_driver_bench.md" "$b all" ;;
    *) step "one line per run: value or error, then the wires" "$b vm $(printf %q "$FAULTS")" ;;
  esac
}

task_sim() {
  HINT="simulator/README.md names the two images it needs; another program may use port $PORT: PORT=8001"
  step "the page is in build/sim/www" "simulator/build.sh -r"
  step "an address to open in Chrome or Firefox; Ctrl-C ends it" "python3 simulator/serve.py $PORT"
}

task_sim_check() {
  local v=build/sim/venv
  HINT="the log of a recording is in build/sim/rec/log/"
  long "ok for each of the recorded tests" "simulator/test/record.sh -j $J"
  step "the RAM of the page equals IHP's model; a planted error is found" "simulator/test/ram.sh"
  step "the page is in build/sim/www" "simulator/build.sh"
  HINT="the line that fails names the recording and its first clock"
  step "PASS: every pad equal on every clock, three planted errors found" "simulator/test/replay.sh"
  HINT="a part of the page differs from its Python model, or an example or a program of the library does not run"
  step "PASS: the parts as in Python, the examples run, every library program loads" "simulator/test/parts.sh"
  if [ -z "$DRY" ] && ! have google-chrome && ! have firefox; then skip "the page itself: no Chrome or Firefox here"; return; fi
  HINT="pictures of the page are in build/sim/shots/; the log names the step"
  step "PASS for each browser" "{ [ -d $v ] || python3 -m venv $v; } && $v/bin/pip install -q -r simulator/test/requirements.txt && $v/bin/python simulator/test/pages.py"
}

task_change_rtl() {
  if ! git rev-parse -q --verify refs/tags/rtl-freeze > /dev/null 2>&1; then say "No tag rtl-freeze here, so src/ is not compared with the submitted RTL: git fetch --tags"
  elif git diff --quiet refs/tags/rtl-freeze -- src; then say "src/ equals the tag rtl-freeze: this checks the RTL as it was submitted."
  else say "src/ differs from the tag rtl-freeze, so make check and the freeze workflow fail from now on. That is expected on a fork."; fi
  HINT="the first message names the file and the line in src/"
  step "no difference between isa.yaml and the generated files" "python3 sw/gen_isa.py --check"
  step "lint done, for both memories" "make lint && make lint MEM=flop"
  step "struct done, for both memories: no latch, no loop" "make struct && make struct MEM=flop"
  HINT="run one block again with make unit B=<module>; its log is test/unit/last_<module>.log"
  long "a PASS line per block" "make unit-all UJ=$J"
  HINT="the log folder in the last line shows the clock and the pad where RTL and simulator differ"
  long "PASS, FAIL 0" "make test-par J=$J"
  proofs all
  if [ -n "$DRY" ] || hardcaml_ready; then port_equals_rtl; else skip "the Hardcaml port: ./cleo.sh hardcaml says how to set it up"; fi
  say "Next: the layout, and every RTL test on its netlist."
  on_a_fork
}

task_fpga() {
  HINT="the message names the demo and the first difference; more in fpga/README.md"
  step "every pin, the ROMs, lint, and the memory stand-in proven" "make fpga-check"
  step "the scripts at the board, against a stand-in for Vivado" "make fpga-tools"
  long "every case PASS: both Cleos agree, and the simulator gives the same pads" "make fpga-sim J=$J"
  say "The board itself: fpga/steps.md."
}

task_fpga_build() {
  local id
  [ -n "$DRY" ] || have "${VIVADO:-vivado}" || not_run "no Vivado on the path; the finished bitstream is on the release page"
  id=$(git rev-parse --short=7 HEAD)
  HINT="the log is build/fpga/vivado.log; an old build/fpga/cleo_nexys must be moved away first"
  long "RESULT lines with the slack, then the release files" "make fpga-build ID=$id"
}

task_fpga_board() {  # fpga/vivado/run.tcl, or with check: the replay of captures
  local c a
  c=''; for a in ${REST[@]+"${REST[@]:1}"}; do [ ! -f "$CALLER/$a" ] || a=$CALLER/$a; c="$c $(printf %q "$a")"; done
  HINT="fpga/steps.md, the tables on what can go wrong"
  case ${REST[0]:-} in
    check) step "every capture equals the simulator" "python3 fpga/tools/check_ila.py$c" ;;
    record)
      [ -n "$DRY" ] || have "${VIVADO:-vivado}" || not_run "no Vivado on the path"
      [ -n "$DRY" ] || [ -f build/fpga/release/cleo-nexys-remote.zip ] || not_run "no build/fpga/release/cleo-nexys-remote.zip: ./cleo.sh fpga-build, or download it (fpga/steps.md)"
      long "a table of results, and results.zip with the recordings" "cd build/fpga/release && unzip -oq cleo-nexys-remote.zip && cd cleo-nexys-remote && ${VIVADO:-vivado} -mode batch -nojournal -source run.tcl" ;;
    *) not_run "say which step: ./cleo.sh fpga-board record, or check <captures>; fpga/steps.md has every step" ;;
  esac
}

task_board() {
  local f=host/examples/$EXAMPLE.py c img files=host/jspe.py
  say "NOTE: this has never run on a board, because the chip has not been made. In CI the scripts run against a model of the board."
  [ -f "$f" ] || fail "no file $f" "EXAMPLE is one of: $(cd host/examples && ls ./*.py ./*/*.py | sed 's#^\./##; s#\.py$##' | xargs)"
  HINT="the message names the option that the program does not have"
  if [ "$EXAMPLE" = tt_demoboard/cleo_uart_echo ]; then
    [ -z "$CLK_HZ" ] || say "Set CLK = $CLK_HZ in $f too: the loader refuses an image for another clock."
    c="python3 sw/jspe_asm.py -D CLK_HZ=${CLK_HZ:-50000000} -D BAUD=500000 -D uart_rx.s:RXPIN=1 docs/spec/programs/uart_tx.s docs/spec/programs/uart_rx.s -o uart"
  else  # the command in the header of the example, which may go on in a second line
    c=$(awk '/sw\/jspe_asm.py/ {on = 1} on {sub(/^# */, ""); sub(/.*python3? sw/, "python3 sw"); if (sub(/ *\\$/, " ")) printf "%s", $0; else {print; exit}}' "$f" | sed -E 's/(-o [a-z0-9_]+).*/\1/')
    [ -n "$c" ] || fail "no assembler command in the header of $f" "the header of $f"
  fi
  img=build/${c##*-o }.bin
  ! grep -q '^import eth\|^from eth' "$f" || files="$files host/eth.py"
  step "words, engines, and every deadline ok" "mkdir -p build && ${c% -o *} -o ${img%.bin}"
  if [ -z "$DRY" ]; then
    grep -qi ' 2e8a:' <<< "$(mpremote connect list 2> /dev/null)" || not_run "the image $img is ready; mpremote finds no RP2350 board. Steps: section 9 of template/README.md"
  fi
  HINT="section 9 of the guide, in order: firmware, all switches off, clock; wiring: the header of $f"
  step "the files are on the board" "mpremote cp $img $files :"
  step "SYNC ok, ID 0x4A10, then the lines that the header of the example names" "mpremote run $f"
}

task_gate_level() {
  on_a_fork
  cat <<'T'
Expected: the job gl_summary is green. It ran every RTL test on the netlist, your tests included.

On your own computer, with the netlist of a run that is less than 90 days old:

  ./cleo.sh netlist-test RUN=<number of the gds run> TEST=<file.test>
T
  explained "it runs in CI on your fork, with the steps above"
}

task_layout() {
  on_a_fork
  cat <<'T'
Expected: the jobs gds and precheck are green. The page of the run shows the area, and its files hold the layout and the reports.

- Timing at three corners, design rules and layout against netlist are part of the job gds: what each report says is in docs/14_implementation.md.
- The netlist against the RTL, a simulation with real delays, power: ./cleo.sh netlist-proof, delay-test, power and ir-drop with
  RUN=<number of your run>. In CI: put the number as GDS_RUN into neteq.yaml, sdf.yaml, power.yaml in .github/workflows/, push, and
  start them in the same way.
- The long regression with random power-up: gh workflow run full.yaml -R <you>/JS-PE --ref mychange
- The job viewer needs GitHub Pages; the others do not depend on it.
T
  explained "it runs in CI on your fork, with the steps above"
}

task_check_full() {
  keep formal/RESULTS.md
  HINT="the lines below the first FAIL give the reason, its whole output is in build/workspace/"
  long "all checks passed" "scripts/workspace_check.sh --full"
  [ -n "$DRY" ] || [ -e .git ] || skip "src/ against the tag rtl-freeze, the files/ index and doc_lint: they need a git clone, this folder has no .git"
}

task_assemble() {
  program "$PROTOCOL" "PROTOCOL is a file name in docs/spec/programs/ without .s"
  assemble "$PROTOCOL"
  say "The image is build/$PROTOCOL.bin, the listing build/$PROTOCOL.lst."
}

task_simulate() {
  program "$PROTOCOL" "PROTOCOL is a file name in docs/spec/programs/ without .s"
  HINT="./cleo.sh simulate --help lists what the command can do"
  step "the pads that change, and what the host receives" "python3 scripts/program.py simulate $PROTOCOL --text Cleo${CLK_HZ:+ --clk $CLK_HZ}"
}

task_trial_draw() {
  local page=docs/06_flexibility_trial.md r s
  r=$(sed -nE 's/^- randomness `([0-9a-f]+)`$/\1/p' $page) s=$(sed -nE 's/^- signature `([0-9a-f]+)`$/\1/p' $page)
  say "The value of the public random beacon, as published at the time of the draw: docs/06_flexibility_trial.md"
  HINT="the two values in docs/06_flexibility_trial.md belong together: randomness is the SHA-256 of the signature"
  step "tdm, lpc, em4100, qi, maple" "python3 sw/trial/draw.py $r $s"
}

task_software() {
  HINT="run the failed file alone: ./cleo.sh shell python3 -m pytest -q <file>"
  if [ -n "$SLOW" ]; then long "all passed" "make swtest-all"; else long "all passed" "make swtest"; fi
}

task_system_tests() { on_rtl_all; }
on_rtl_all() {
  HINT="the log folder in the last line shows the clock and the pad where RTL and simulator differ"
  long "PASS, FAIL 0; every output pad equals the simulator in every clock" "make test-par J=$J${MODULE:+ M=$MODULE}"
}

task_block_tests() {
  HINT="the log is test/unit/last_<module>.log"
  if [ -n "$MODULE" ]; then step "PASS" "make unit B=$MODULE"; else long "a PASS line per block" "make unit-all UJ=$J"; fi
}

task_lint() {
  HINT="the first message names the file and the line in src/"
  step "lint done, for both memories" "make lint && make lint MEM=flop"
  step "struct done, for both memories: no latch, no loop" "make struct && make struct MEM=flop"
}

task_equiv() {
  HINT="unknown revision: the clone is shallow, run git fetch --unshallow"
  long "PROVEN" "make equiv"
}

task_indep_faults() {
  HINT="a fault that is not found: sw/indep/README.md lists those that cannot be seen"
  long "every planted fault found, except those the list explains" "python3 sw/indep/plant.py --seed $SEED --jobs $J"
}

task_random() {
  HINT="the seed is in the name of the failed test; JSPE_RND_SEED0=<seed> repeats it"
  long "all passed" "make rnd N=$SEEDS"
  long "PASS, FAIL 0" "make rnd-rtl N=$SEEDS J=$J"
}

task_coverage() {
  HINT="the logs are in build/cov/log/"
  long "a table per RTL module, also in build/cov/summary.txt" "make cov J=$J"
  long "every instruction case reached, or listed with its reason" "make cover-iss"
}

task_edge_delay() {
  HINT="docs/10_verification.md section 22 lists the tests that need exact edges, with the reason"
  long "PASS, FAIL 0" "make edge-delay SEED=$SEED J=$J${MODULE:+ M=$MODULE}"
}

task_long_runs() {
  HINT="the logs are in test/sim_build/rtl_par/log/ and build/echo/log/"
  long "PASS 2, FAIL 0: EM4100 and Qi at their real bit rate" "make real-rate"
  long "PASS, FAIL 0: 100 KB came back at each link rate" "make long-echo"
}

task_micropython() {
  HINT="the message names the file of host/ and the line"
  long "every case passed" "make micropython J=$J"
}

task_sigrok() { part_sigrok; }

task_margin() {
  keep docs/10_verification.md docs/images/margin_*.svg
  HINT="a sweep that ends early names the program"
  long "tables with the first and last value that works" "make margin"
}

task_pio_check() {
  local v=build/pioemu-venv
  HINT="the network: the first step reads Raspberry Pi's examples from GitHub"
  step "every comparison equal" "python3 scripts/pio_check_pico.py"
  step "a separate environment, because this emulator needs a newer pytest" \
    "[ -x $v/bin/python ] || { python3 -m venv $v && $v/bin/pip --isolated install -q --disable-pip-version-check \$(sed -nE 's/.*pip install (rp2040-pio-emulator==[0-9.]+).*/\\1/p' scripts/pio_check_xemu.py); }"
  step "pins, instructions and FIFO equal in every cycle" "$v/bin/python scripts/pio_check_xemu.py"
}

task_area() {
  HINT="the first message of yosys names the file"
  step "cells per module" "make area${MODULE:+ B=$MODULE}"
}

# ---- tasks on the netlist of a layout run: fetched with the GitHub CLI, into files that git ignores
CELLS=ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell
fetch_netlist() {
  local d
  export GL_ALL=1
  if [ -n "$DRY" ]; then RUN=${RUN:-<newest layout run>}
  else
    gh auth status > /dev/null 2>&1 || not_run "the GitHub CLI has no account yet: gh auth login, then start this again"
    d=$(git config --get remote.origin.url | sed -nE 's#/$##; s#\.git$##; s#^.*github\.com[:/]([^/]+/[^/]+)$#\1#p')
    export GITHUB_REPOSITORY=${GITHUB_REPOSITORY:-${d:-NotCleo/JS-PE}}
    [ -n "$RUN" ] || RUN=$(gh run list -R "$GITHUB_REPOSITORY" --workflow gds.yaml --branch main --status success --limit 1 --json databaseId -q '.[0].databaseId')
    [ -n "$RUN" ] || not_run "no layout run found in $GITHUB_REPOSITORY; give one with RUN=<number>"
  fi
  HINT="GitHub deletes the files of a run after 90 days: take a newer RUN"
  step "the netlist and the version of the process files" "make gl-fetch RUN='$RUN' PDK_ROOT='$PDK_ROOT'"
}

task_netlist_test() {
  fetch_netlist
  HINT="the log is test/last_gl.log"
  if [ "$TEST" = all ]; then long "PASS, FAIL 0" "make gl-all J=$J PDK_ROOT='$PDK_ROOT'"; return; fi
  long "PASS 1, FAIL 0" "make gl-local T=${TEST##*.} PDK_ROOT='$PDK_ROOT'"
}

task_netlist_proof() {
  fetch_netlist
  local c=$PDK_ROOT/$CELLS
  HINT="the logs are in build/neteq/"
  long "every function proven" "PATH=\"$OSS:\$PATH\" python3 scripts/neteq.py test/gate_level_netlist.v '$c/lib/sg13cmos5l_stdcell_typ_1p20V_25C.lib' '$c/verilog/sg13cmos5l_udp.v' '$c/verilog/sg13cmos5l_stdcell.v'"
}

task_delay_test() {
  local c col
  case $CORNER in slow) c=nom_slow_1p08V_125C col=max ;; fast) c=nom_fast_1p32V_m40C col=min ;; *) fail "no corner '$CORNER'" "CORNER is slow or fast" ;; esac
  fetch_netlist
  step "the delays of the layout" "mkdir -p build/sdf && python3 scripts/gds_file.py '$RUN' GDS_logs 'runs/wokwi/*-openroad-stapostpnr/$c/tt_um_notcleo_jspe__$c.sdf=build/sdf/flow.sdf'"
  HINT="the log is build/sdf/$TEST.log"
  step "SDF cases: ok" "make sdf-cases PDK_ROOT='$PDK_ROOT'"
  long "PASS 1, FAIL 0, no setup, hold or width violation" "JSPE_SEED=1 make sdf T=$TEST SDF_COL=$col PDK_ROOT='$PDK_ROOT'"
}

task_x_check() {
  fetch_netlist
  HINT="the logs are in build/xsat/"
  long "no pad depends on an unknown bit" "PDK_ROOT='$PDK_ROOT' make x-sat"
}

task_power() {
  local d='runs/wokwi/*-openroad-stapostpnr' img
  img=$(sed -nE 's/^ *IMAGE: *//p' .github/workflows/power.yaml | head -1)
  fetch_netlist
  step "wires, constraints and the power figures of the flow" "mkdir -p build/power/out && python3 scripts/gds_file.py '$RUN' tt_submission tt_submission/tt_um_notcleo_jspe.nom.spef=build/power/top.spef && python3 scripts/gds_file.py '$RUN' GDS_logs$(for c in slow=nom_slow_1p08V_125C typ=nom_typ_1p20V_25C fast=nom_fast_1p32V_m40C; do printf " '%s'" "$d/${c#*=}/resolved.sdc=build/power/${c%=*}.sdc" "$d/${c#*=}/power.rpt=build/power/out/flow_${c%=*}.rpt"; done)"
  HINT="the logs are in build/power/"
  long "PASS for idle, UART with SPI, and Ethernet receive" "make power-vcd PDK_ROOT='$PDK_ROOT'"
  long "OpenSTA at three corners" "export IMAGE=$img PDK_ROOT='$PDK_ROOT'; s=scripts/power_sta.sh p=build/power; \$s default '' 20 \$p/out && \$s idle \$p/power_idle.vcd 20 \$p/out && \$s uart_spi \$p/power_uart_spi.vcd 20 \$p/out && \$s eth_rx \$p/power_eth_rx.vcd 25 \$p/out"
  step "a table in mW, and the figure of the flow comes back" "python3 scripts/power_table.py build/power/out"
  [ -z "$SLOW" ] || long "every workload of docs/scenarios/workloads.yaml: the netlist equals the simulator in every clock" "make power-replay J=$J PDK_ROOT='$PDK_ROOT'"
}

task_ir_drop() {
  fetch_netlist
  HINT="the logs are in build/ir/"
  long "the worst drop per net, below 5 %" "make ir-drop RUN='$RUN' PDK_ROOT='$PDK_ROOT'"
}

# ---- tools
task_shell() {
  local c
  if [ ${#REST[@]} = 1 ]; then c=${REST[0]}; elif [ ${#REST[@]} -gt 1 ]; then c=$(printf '%q ' "${REST[@]}"); fi  # one argument: a command line
  if [ ${#REST[@]} -gt 0 ]; then HINT="the message of the command above"; step "its own output" "$c"; return; fi
  if [ -n "$DRY" ]; then echo "  opens $(basename "${SHELL:-bash}") with this PATH: $PATH"; return; fi
  [ -n "$TERMINAL" ] || not_run "a shell needs a terminal; with a command it does not: ./cleo.sh shell make help"
  echo "Every tool is on the path here. Leave with exit."
  "${BASH:-bash}" --noprofile --norc -i <&5 >&3 2>&4
  return 0
}

task_make() {
  local c='help'
  if [ ${#REST[@]} -gt 0 ]; then c=$(printf '%q ' "${REST[@]}"); fi
  HINT="./cleo.sh make help lists the targets"
  step "its own output" "make $c"
}

task_docs() {
  HINT="the message names the page and what it differs from; ./cleo.sh refresh-docs writes them again"
  step "each generated part equals its source" "python3 sw/gen_isa.py --check && python3 scripts/formal_prog.py --check && python3 scripts/isa_card.py --check && python3 scripts/tutorial_check.py && python3 scripts/files_index.py --check && python3 scripts/test_index.py --check && python3 scripts/program_sizes.py --check && python3 scripts/ci_stats.py --check && python3 scripts/page_numbers.py --check"
  step "every program and scenario builds" "python3 scripts/scn_load.py check"
  step "drawings and their templates" "python3 diagrams/gen/check.py && python3 diagrams/gen/check.py --templates"
  step "0 findings" "python3 scripts/doc_lint.py"
}

task_refresh_docs() {
  HINT="the message names the program, file or number"
  step "words of the proof of uart_tx.s" "python3 scripts/formal_prog.py"
  step "the instruction card" "python3 scripts/isa_card.py"
  step "sizes, load times and budgets" "python3 scripts/program_sizes.py && python3 scripts/budgets.py -j $J"
  step "tables of the CI log, the folder tree, the indexes of files/ and of the tests" "python3 scripts/ci_stats.py --write && python3 scripts/repo_tree.py --write && python3 scripts/files_index.py --write && python3 scripts/test_index.py --write"
  step "every number on the pages and in the drawings" "python3 scripts/page_numbers.py"
  step "the drawings" "python3 diagrams/gen/run.py && python3 scripts/mdblock.py --write diagrams/README.md"
  step "every number is current" "python3 scripts/page_numbers.py --check"
  step "what changed" "git status --short"
  say "Look at the changes with git diff, commit them, then run ./cleo.sh docs."
}

task_diagrams() {
  HINT="diagrams/gen/README.md lists the fonts"
  step "every drawing, light and dark" "mkdir -p build/diagrams && python3 diagrams/gen/run.py build/diagrams"
  step "the two drawings of the driver bench" "python3 scripts/diagrams/lm75_read.py build/diagrams && python3 scripts/diagrams/bench.py build/diagrams"
}

task_spice() {
  HINT="the message names the circuit and the value"
  step "every value within its tolerance and its limit" "python3 diagrams/gen/spice.py --check"
}

task_cycle_counts() {
  HINT="the log is test/last_cycles.log"
  long "PASS, FAIL 0" "make cycles-rtl"
}

task_cycle_tables() {
  HINT="the message names the scenario"
  long "every scenario recorded in build/scn/rec" "python3 scripts/cycles.py record -j $J"
  long "docs/scenarios/cycles.csv and loading.csv" "python3 scripts/cycles.py measure -j $J"
  step "the tables of docs/15_timing.md" "python3 scripts/cycles.py doc"
}

task_fresh_clone() {
  HINT="the output of the failed command is below its FAIL line"
  step "all checks passed" "scripts/fresh_clone_check.sh --local"
}

task_clean() { step "simulation output, logs and build/ are gone; .venv and .tools stay" "make clean"; }

# the parts of everything that are no task of their own
part_software() { HINT="run the failed file alone: python3 -m pytest -q <file>"; long "all passed" "make swtest-all"; }
part_scenarios() { for SCENARIO in scenarios/*.yaml; do task_scenario; done; }
part_sigrok() { keep docs/10_verification.md; HINT="the FAIL lines name the case"; long "0 unexplained failures" "make sigrok"; }

task_everything() {
  local p t rc bad=0 table=$STATE/table
  : > "$table"
  for p in task_check part_software part_scenarios task_change_rtl part_sigrok task_interop "task_mutation all"; do
    t=$SECONDS
    say "--- ${p#*_}"
    ([[ $p != *all ]] || BLOCK=all; ${p% all}); rc=$?
    [ -z "$DRY" ] || continue
    case $rc in 0) rc=PASS ;; 2) rc="NOT RUN" ;; *) rc=FAIL bad=1; echo "failed at: $(cat "$STATE/failed" 2> /dev/null); check: $(cat "$STATE/hint" 2> /dev/null)" ;; esac
    printf '%-8s %-12s %s\n' "$rc" "$(sed 's/^[a-z]*_//; s/ all//; s/_/-/g' <<< "$p")" "$(took $t)" >> "$table"
  done
  [ -n "$DRY" ] || { echo; cat "$table"; }
  [ $bad = 0 ] || fail "$(grep -c ^FAIL "$table") parts, see the table" "the lines 'failed at' above, one per part"
}

# ---- command line
usage() { sed -n '3,18s/^# \{0,1\}//p' "$SELF"; }

everything_known() {  # --help: flags, tasks, settings
  usage
  list
  printf '%sSETTINGS%s, NAME=value anywhere on the line, or changed in cleo.sh\n' "$BOLD" "$PLAIN"
  sed -n '/^# =* SETTINGS =*$/,/^# =* end of the settings/p' "$SELF" | sed '1d;$d;s/ #/  /;s/^#  */  /'
}

tool() {  # assemble or simulate with its own arguments: scripts/program.py at once, without a log
  colours; detect
  [ "$ROUTE" != docker ] || in_image "${ORIG[@]}"
  activate
  cd "$CALLER" && exec python3 "$ROOT/scripts/program.py" "$@"
}

list() {
  local t bad=0
  colours
  printf '%s%-16s %-10s %-26s %s%s\n' "$BOLD" TASK TIME NEEDS "WHAT IT DOES" "$PLAIN"
  awk -v b="$BOLD" -v p="$PLAIN" '/^tasks\(\)/ {on = 1} /^}/ {on = 0}
    on && /^# == / {sub(/^# == /, ""); printf "\n%s%s%s\n", b, $0, p}
    on && /^#? *run / {sub(/^#? *run +/, ""); n = $1; sub(/^[^#]*# */, ""); i = index($0, "|"); a = substr($0, 1, i - 1); r = substr($0, i + 1)
      i = index(r, "|"); c = substr(r, 1, i - 1); r = substr(r, i + 1); gsub(/^ +| +$/, "", a); gsub(/^ +| +$/, "", c); sub(/^ +/, "", r)
      printf "%-16s %-10s %-26s %s\n", n, a, c, r}' "$SELF"
  for t in $(all_tasks); do
    [ "$t" = setup ] || declare -F "task_${t//-/_}" > /dev/null || { echo "cleo.sh: no function for $t"; bad=1; }
  done
  echo
  echo "python, suite, sigrok ... are parts of ./cleo.sh setup; a task offers to install what it needs."
  echo
  return $bad
}

wrong() { echo "$*"; exit 2; }

valid() {  # settings go into commands, so only plain values are allowed
  local n
  for n in PROTOCOL NEW BLOCK; do [[ ${!n} =~ ^[A-Za-z0-9_]+$ ]] || wrong "$n=${!n}: letters, digits and _ only"; done
  [[ $MODULE =~ ^[A-Za-z0-9_]*$ ]] || wrong "MODULE=$MODULE: letters, digits and _ only"
  [[ $EXAMPLE =~ ^[A-Za-z0-9_/]+$ ]] || wrong "EXAMPLE=$EXAMPLE: a file of host/examples/ without .py"
  [[ $TEST =~ ^[A-Za-z0-9_]+\.[A-Za-z0-9_]+$ ]] || [[ $TEST = all && " $* " != *" delay-test "* ]] || wrong "TEST=$TEST: file.test, such as test_uart.test_u3_u7_duplex"
  [[ $J =~ ^[1-9][0-9]*$ ]] || wrong "J=$J: a number of 1 or more"
  [[ $PORT =~ ^[0-9]+$ ]] || wrong "PORT=$PORT: a number"
  [[ $SEED =~ ^[0-9]+$ && $SEEDS =~ ^[1-9][0-9]*$ ]] || wrong "SEED=$SEED SEEDS=$SEEDS: numbers"
  [[ $RUN =~ ^[0-9]*$ ]] || wrong "RUN=$RUN: the number of a layout run, or empty"
  [[ $SLOTS =~ ^([0-3](,[0-3]){3})?$ ]] || wrong "SLOTS=$SLOTS: the engines of the four slots, such as 0,1,0,1, or empty"
  [[ $CLK_HZ =~ ^[0-9]*$ ]] || wrong "CLK_HZ=$CLK_HZ: a number in Hz, or empty"
  [[ $BACKEND =~ ^(iss|rtl)$ ]] || [[ $BACKEND = board && " $* " == *" scenario "* ]] || wrong "BACKEND=$BACKEND: iss or rtl (board for the task scenario)"
  if [ -n "$VCD" ]; then case $VCD in /*) ;; *) VCD=$CALLER/$VCD ;; esac; fi
}

ORIG=()
for a; do [ "$a" = --docker ] || ORIG+=("$a"); done
QUEUE=() HELP='' LIST=''
while [ $# -gt 0 ]; do
  a=$1; shift
  case $a in
    --yes | -y) YES=1 ;;
    --dry-run | -n) DRY=1 ;;
    --docker) DOCKER=1 ;;
    --setup) SETUP=1 YES=1 ;;
    --all) ALL=1 ;;
    --verbose | -v) VERBOSE=1 ;;
    --quiet | -q) QUIET=1 ;;
    --jobs | -j | --log)
      [ $# -gt 0 ] || wrong "$a needs a value"
      if [ "$a" = --log ]; then case $1 in /*) LOGDIR=$1 ;; *) LOGDIR=$CALLER/$1 ;; esac; else J=$1; fi; shift ;;
    --jobs=*) J=${a#*=} ;;
    --log=*) case ${a#*=} in /*) LOGDIR=${a#*=} ;; *) LOGDIR=$CALLER/${a#*=} ;; esac ;;
    -h | --help) HELP=1 ;;
    list) LIST=1 ;;
    help) HELP=1 DRY=1 ;;
    -*) wrong "no flag '$a'; ./cleo.sh --help lists them" ;;
    [A-Z]*=*)
      n=${a%%=*}
      in_list "$n" "$NAMES" || wrong "'$a' is no setting; write NAME=value with one of: $NAMES"
      printf -v "$n" %s "${a#*=}"; GIVEN="$GIVEN $n" ;;
    *)
      if ! is_task "$a"; then wrong "no task '$a'; ./cleo.sh list shows them all"; fi
      QUEUE+=("$a")
      case $a in
        fit) rest=()  # programs and options of scripts/fit.py; flags and settings of this script stay
          while [ $# -gt 0 ]; do
            case $1 in
              SLOTS=* | CLK_HZ=* | PROGRAMS=* | --yes | -y | --dry-run | -n | --docker | --setup | --verbose | -v | --quiet | -q | --log=*) rest+=("$1") ;;
              --log) rest+=("$1" "${2:-}"); [ $# = 1 ] || shift ;;
              -D | -o | --wired | --slots | --clk) FIT+=("$1" "${2:-}"); [ $# = 1 ] || shift ;;
              /*) FIT+=("$1") ;;
              *) if [ ! -e "$1" ] && [ -f "$CALLER/$1" ]; then FIT+=("$CALLER/$1"); else FIT+=("$1"); fi ;;
            esac
            shift
          done
          set -- ${rest[@]+"${rest[@]}"}
          [ ${#FIT[@]} = 0 ] || PROGRAMS=${FIT[*]} ;;
        assemble | simulate)  # a program or a flag of the tool comes next
          if [ ${#QUEUE[@]} = 1 ] && [ $# -gt 0 ] && [ -z "$HELP" ] && ! is_task "$1" && [[ $1 != [A-Z]*=* ]] &&
            ! in_list "$1" "--yes -y --dry-run -n --docker --setup --verbose -v --quiet -q --log --jobs -j" && [[ $1 != --log=* && $1 != --jobs=* ]]; then tool "$a" "$@"; fi ;;
        shell | make | fpga-board) REST=("$@"); set -- ;;  # the rest is the command
        setup) while [ $# -gt 0 ] && in_list "$1" "$ALL_PARTS"; do REST+=("$1"); shift; done ;; esac ;;
  esac
done
if [ -n "$LIST" ]; then list && usage; exit; fi
if [ -n "$HELP" ] && [ ${#QUEUE[@]} = 0 ]; then everything_known; exit; fi

run() { QUEUE+=("$1"); }
if [ ${#QUEUE[@]} = 0 ]; then tasks; fi
if [ ${#QUEUE[@]} = 0 ]; then usage; echo; echo "Start with ./cleo.sh setup, then ./cleo.sh check. No task is switched on in cleo.sh yet."; echo; list; exit; fi

if [ -n "$J" ]; then GIVEN="$GIVEN J"; else J=$(default_jobs); fi
valid "${QUEUE[*]}"
if in_list SCENARIO "$GIVEN" && [ ! -f "$SCENARIO" ] && [ -f "$CALLER/$SCENARIO" ]; then SCENARIO=$CALLER/$SCENARIO; fi
export PYTEST_XDIST_AUTO_NUM_WORKERS=$J
if [ -z "${PDK_ROOT:-}" ]; then if [ -d "$HOME/.ciel" ]; then PDK_ROOT=$HOME/.ciel; else PDK_ROOT=$TOOLS/pdk; fi; fi
if [ -t 0 ] && [ -t 1 ]; then TERMINAL=1; else TERMINAL=''; fi
colours
detect


# these need the computer itself: its package manager, its Docker, its USB port
own() { in_list "$1" "setup clean sim sim-check driver-bench ir-drop power board fpga-build fpga-board"; }
to_image() {  # everything else runs in the image, if that is how this computer is set up
  local t
  [ "$ROUTE" = docker ] && [ -z "$DRY" ] || return 0
  for t in "${QUEUE[@]}"; do if ! own "$t"; then in_image "${ORIG[@]}"; fi; done
}
to_image

{  # bash reads the rest before it starts, so this file may be edited during a run
t=${TMPDIR:-$ROOT/build/tmp}
mkdir -p "$t" 2> /dev/null && STATE=$(mktemp -d "$t/cleo.XXXXXX") && mkdir "$STATE/tmp" || { echo "cannot write to $t"; exit 1; }
export TMPDIR=$STATE/tmp            # temporary files of every tool, removed at the end
trap 'stop_log; rm -rf "$STATE"' EXIT
exec 3>&1 4>&2 5<&0
trap 'on_signal 130' INT
trap 'on_signal 143' TERM HUP
if [ -z "$DRY" ] && [ "${QUEUE[*]}" != clean ]; then start_log "${QUEUE[0]}"; fi
several "${QUEUE[@]}"
finish $?
}
