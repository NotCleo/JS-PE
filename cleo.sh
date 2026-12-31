#!/usr/bin/env bash
# One entry point for everything in this repository. Works in the Docker image, in GitHub Codespaces and on Ubuntu 24.04.
#   ./cleo.sh                          runs the tasks that are switched on below
#   ./cleo.sh <task> [NAME=value ...]  runs one task, for example: ./cleo.sh run-protocol PROTOCOL=spi_ctrl
#   ./cleo.sh list                     every task with its time; ./cleo.sh help <task> shows its commands without running them

# ============================================ TASKS ============================================
# Remove the "#" at the start of a line to switch the task on. Times: measured with J=4 on a laptop, everything and the two CI tasks are estimates.
tasks() { :
# run check             # 1.5 min  | setup check: every tool runs once, documents and generated files agree
# run run-protocol      # 3 min    | assemble PROTOCOL with its timing result, then its simulator test and its RTL test
# run new-protocol      # 30 s     | make the files of a new protocol called NEW, then assemble and test it
# run fit               # 2 s      | do these programs fit on the chip together: ./cleo.sh fit uart_tx uart_rx spi_ctrl (docs/budgets.md)
# run budgets           # 30 s     | write the tables of docs/budgets.md again after a change to a program
# run demo-joybus       # 3 min    | a protocol the chip was not made for, from its program to the RTL (docs/demo_new_protocol.md)
# run demo-hotswap      # 5 min    | programs loaded, started, stopped and replaced while other engines run (docs/demo_hotswap.md)
# run verify-existing   # 50 min   | everything that checks PROTOCOL: lint, simulator, RTL in lockstep, proofs, sigrok
# run verify-new        # 3 min    | the same for your protocol NEW
# run custom-verify     # 30 s     | tests, models, sigrok checks and properties you added, for NEW (or PROTOCOL)
# run scenario          # 10 s     | run the bench of the file SCENARIO
# run application       # 1-12 min | one use of the chip, APP: sensor, controller-reload, driver-test, monitor, bridge, fault
# run formal            # 5 s      | proofs of the RTL block BLOCK, or of every block with BLOCK=all
# run mutation          # 10 s     | plant errors in the RTL block BLOCK: the proofs must find each one
# run indep-model       # 5 min    | a second model, written from the documents only, against the simulator, from seed SEED
# run hardcaml          # 5 min    | prove that the Hardcaml port equals the Verilog (needs OCaml, see src_hardcaml/)
# run hardcaml-sim      # 2 min    | the Hardcaml port in its own simulator, compared with the ISS on every pad and clock
# run interop           # 20 min   | outside software against the simulated chip: OpenOCD, USB/IP, ARP
# run driver-bench      # 5 min    | stock Linux drivers in a virtual machine against Cleo with faults, FAULTS (needs Docker)
# run change-rtl        # 1.5 h    | after a change in src/: lint, structure, block and system tests, proofs, Hardcaml
# run board             # 10 s     | build an image for the demo board, copy it and run it (never run on a board yet)
# run gate-level        # 2 h, CI  | explains how to run every RTL test on the netlist of the layout, on your fork
# run layout            # 2 h, CI  | explains how to build the chip layout, on your fork
# run everything        # 8 h      | the full local set, one after the other, with a table at the end
}

# =========================================== SETTINGS ==========================================
PROTOCOL=uart_tx                    # a program of docs/spec/programs/, without .s
NEW=myproto                         # the name of your own protocol: letters, digits and _
PROGRAMS="uart_tx uart_rx"          # what the task fit puts together: names of programs or paths of .s files
SLOTS=                              # slot map for the task fit, such as 0,1,0,1; empty: the one the programs ask for
SCENARIO=scenarios/uart_echo.yaml   # a file of scenarios/, or your own
APP=sensor                          # the use that the task application runs
BACKEND=rtl                         # iss: the simulator only; rtl: the simulator, then the RTL
FAULTS=subset                       # driver bench: subset, all, a bus (i2c, spi, usb), a driver (lm75) or a row (lm75/nack-once)
BLOCK=arb                           # an RTL block of formal/, or all
SEED=1                              # first random seed of the task indep-model
CLK_HZ=                             # clock of the image in Hz; empty: the one written in the program
J=$(nproc)                          # parallel jobs
LOCK=                               # a file name: long steps of several shells wait for each other, at low priority
# ======================================= end of the settings ===================================

set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")" || exit 1
SELF=$PWD/$(basename "${BASH_SOURCE[0]}")
GUIDE="template/README.md section 11, https://github.com/NotCleo/JS-PE/blob/main/template/README.md#11-troubleshooting"
NAMES="PROTOCOL NEW PROGRAMS SLOTS SCENARIO APP BACKEND FAULTS BLOCK SEED CLK_HZ J LOCK"
export OSS=${OSS:-$HOME/tools/oss-cad-suite/bin}
unset PYTHONPATH                    # another toolchain's packages break pytest
FIT=()
DRY='' GIVEN='' HINT='' STATE=$(mktemp -d) || exit 1
trap 'rm -rf "$STATE"' EXIT
PYT='JSPE_LINT=error PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q -p xdist.plugin'

# ---- output: a step shows its command, what to expect and its time; a task ends with PASS, FAIL or NOT RUN
took() { local s=$((SECONDS - $1)); if [ $s -ge 60 ]; then echo "$((s / 60)) min $((s % 60)) s"; else echo "$s s"; fi; }

step() {  # expected result, command as one string; a failing step ends the task
  local t=$SECONDS rc
  printf '\n$ %s\n  expected: %s\n' "$2" "$1"
  [ -z "$DRY" ] || return 0
  bash -o pipefail -c "$2"; rc=$?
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

keep() {  # a check may rewrite its report in the repository: without changes before the task, put it back at the end of the task
  local f=$1
  [ -z "$DRY" ] && git diff --quiet HEAD -- "$f" || return 0
  trap 'git diff --quiet HEAD -- '"$f"' || { mkdir -p build; cp '"$f"' build/; git checkout -q HEAD -- '"$f"'; echo "  '"$f"' put back, the new one is build/'"$(basename "$f")"'"; }' EXIT
}

line() { sed -nE "s/^#? *run +$1 +# *([^|]*[^| ]) *\| *(.*)/\\$2/p" "$SELF"; }  # field 1 time, 2 explanation, of a TASKS line
all_tasks() { sed -nE '/^tasks\(\)/,/^\}/s/^#? *run +([a-z-]+) .*/\1/p' "$SELF"; }
in_list() { [[ " $2 " == *" $1 "* ]]; }

environment() {  # the image brings its own; on Ubuntu switch on the clone's .venv
  [ -z "${CLEO_VENV:-}" ] || return 0
  if [ -f .venv/bin/activate ]; then . .venv/bin/activate; return 0; fi
  echo "FAIL  no .venv in this folder. Install it with section 1.6 of template/README.md, or use the image of section 1.2"
  exit 1
}

one() {  # one task from start to end
  local task=$1 t=$SECONDS rc n why
  in_list "$task" "$(all_tasks | tr '\n' ' ')" || { echo "no task '$task'; ./cleo.sh list shows them all"; return 2; }
  rm -f "$STATE"/*
  printf '\n=== %s: %s\n    about %s; settings:' "$task" "$(line "$task" 2)" "$(line "$task" 1)"
  for n in $(settings "$task"); do printf ' %s=%s' "$n" "${!n}"; done; echo
  if [ -n "$DRY" ]; then ("task_${task//-/_}"); echo; return 0; fi
  ("task_${task//-/_}"); rc=$?
  why=$(cat "$STATE/why" 2> /dev/null)
  n=$(cat "$STATE/skipped" 2> /dev/null | wc -l)
  echo
  case $rc in
    0) echo "PASS  $task, $(took $t)$([ "$n" = 0 ] || echo ", without what is marked SKIPPED above ($n)")" ;;
    2) echo "NOT RUN  $task: $why"; return 2 ;;
    3) echo "NOT RUN  $task: $why"; return 0 ;;
    *) echo "FAIL  $task, $(took $t), at: $(cat "$STATE/failed" 2> /dev/null || echo "stopped")"
       echo "      check: $(cat "$STATE/hint" 2> /dev/null)"
       echo "      more: $GUIDE"; return 1 ;;
  esac
}

run() {  # a line of TASKS that is switched on
  one "$1"
  case $? in 0) table+="PASS     $1"$'\n' ;; 2) table+="NOT RUN  $1"$'\n'; [ $worst = 1 ] || worst=2 ;; *) table+="FAIL     $1"$'\n'; worst=1 ;; esac
}

settings() {  # the settings a task reads
  case $1 in
    run-protocol | verify-existing) echo PROTOCOL BACKEND CLK_HZ J LOCK ;;
    new-protocol | verify-new) echo NEW BACKEND CLK_HZ J LOCK ;;
    fit) echo PROGRAMS SLOTS CLK_HZ ;;
    budgets) echo J ;;
    custom-verify) echo NEW PROTOCOL BACKEND J LOCK ;;
    scenario) echo SCENARIO BACKEND ;;
    application) echo APP BACKEND J LOCK ;;
    formal | mutation) echo BLOCK J LOCK ;;
    indep-model) echo SEED J LOCK ;;
    demo-joybus | demo-hotswap | hardcaml | hardcaml-sim | change-rtl | everything) echo J LOCK ;;
    interop) echo LOCK ;;
    driver-bench) echo FAULTS ;;
    board) echo CLK_HZ ;;
  esac
}

# ---- parts that several tasks use
tests_of() {  # program, iss | rtl | sigrok | formal: names on one line
  python3 scripts/program_tests.py "$1" "$2" 2> "$STATE/err" | tr '\n' ' ' | sed 's/ $//' || fail "$(cat "$STATE/err")" "$3"
}

program() {  # stop early if there is no such program; a dry run of a new one goes on
  [ -f "docs/spec/programs/$1.s" ] || [ -n "$DRY" ] || fail "no docs/spec/programs/$1.s" "$2"
}

assemble() {
  local d='' f=docs/spec/programs/$1.s
  if [ -n "$CLK_HZ" ]; then
    if grep -q '^\.equ CLK_HZ' "$f" 2> /dev/null; then d="-D CLK_HZ=$CLK_HZ "; else say "$1.s has its times written in clocks: CLK_HZ is not used."; fi
  fi
  HINT="a missed deadline names the path that is too long: fewer instructions, a lower rate or more memory slots"
  step "words, engines, and every deadline ok" "mkdir -p build && python3 sw/jspe_asm.py $d$f -o build/$1"
  step "for each deadline n (allowed) and bound (worst case) in clocks, bound <= n" \
    "grep -E '^(deadline|assume)' build/$1.lst || echo 'this program states no deadline'"
}

simulator() {  # test files, slow: with the tests that take over 20 s
  HINT="the assertion shows the first wrong value; compare the program with its design note"
  long "all passed; a read of something never written also fails" "$PYT -n $J$([ "${2:-}" = slow ] || echo " -m 'not slow'") $1"
}

on_rtl() {  # test modules
  local m
  if [ "$BACKEND" = iss ]; then skip "the RTL tests, because BACKEND=iss"; return; fi
  if [ -z "$1" ]; then skip "the RTL tests: this program has simulator tests only, see its row in docs/protocols.md"; return; fi
  HINT="the log folder in the last line shows the clock and the pad where RTL and simulator differ"
  for m in $1; do long "PASS, FAIL 0; every output pad equals the simulator in every clock" "make test-par M=$m J=$J"; done
}

sigrok() {  # test modules
  [ "$BACKEND" != iss ] || return 0
  if [ -z "$1" ]; then skip "sigrok: no recorded case for this program, reasons in docs/verification.md section 14"; return; fi
  if [ -z "$DRY" ] && ! command -v sigrok-cli > /dev/null; then skip "sigrok: no sigrok-cli here, install it with: sudo apt-get install sigrok-cli"; return; fi
  HINT="other data than expected: the decoder's options, or a real difference"
  long "0 unexplained failures" "make sigrok M='$1'"
}

proofs() {  # blocks, or all
  keep formal/RESULTS.md
  HINT="the counterexample is a waveform below build/formal/; a missing tool: tools/install_oss_cad.sh"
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

hardcaml_ready() {  # the switch of src_hardcaml/README.md if it is there, else the one in use; it must have the packages
  command -v opam > /dev/null || return 1
  if opam switch list --short 2> /dev/null | grep -qx jspe-hardcaml; then eval "$(opam env --switch=jspe-hardcaml --set-switch)"; fi
  [ -n "$(opam list --installed --short ppx_hardcaml 2> /dev/null)" ] && command -v dune > /dev/null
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
  HINT="the first FAIL row; its output is in build/workspace/. Wrong versions: install again, section 1 of the guide. After a change in src/ make check fails: use change-rtl"
  step "all checks passed" "scripts/workspace_check.sh --quick"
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
  HINT="each line above is one reason, with the option that helps if there is one; docs/budgets.md section 1"
  step "FITS, with the options to assemble them; or DOES NOT FIT, with every reason" "$c"
}

task_budgets() {
  HINT="the message names the program that does not assemble"
  step "every program and every pair counted; commit docs/budgets.md and docs/budget_pairs.csv" "python3 scripts/budgets.py -j $J"
}

task_demo_joybus() {  # the steps of docs/demo_new_protocol.md, in its order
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

task_demo_hotswap() {  # docs/demo_hotswap.md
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
  local s; s=$(printf %q "$SCENARIO")
  [ -f "$SCENARIO" ] || fail "no file $SCENARIO" "SCENARIO is the path of a YAML file, see scenarios/README.md"
  HINT="rejected: the message names both owners of the pad, engine or memory word; FAIL: the line shows what was measured"
  if [ "$BACKEND" = board ]; then
    step "board files build/<name>.json and .bin; nothing has run on a board" "make scenario S=$s BACKEND=board"; return
  fi
  step "one PASS line per expectation, then PASS and its name" "make scenario S=$s"
  [ "$BACKEND" = rtl ] || return 0
  if grep -qE '^backends:.*\brtl\b' "$SCENARIO"; then step "PASS 1, FAIL 0" "make scenario S=$s BACKEND=rtl"
  else skip "the RTL run: the line backends of $SCENARIO does not list rtl"; fi
}

task_application() {
  say "What it shows, and its wiring: docs/applications.md"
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
  HINT="the counterexample is a waveform below build/formal/; a missing tool: tools/install_oss_cad.sh"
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

need_hardcaml() {
  if [ -z "$DRY" ] && ! hardcaml_ready; then
    cat <<'T'

The port needs OCaml 5.3.0 and Hardcaml v0.17.1. The image does not have them. On Ubuntu, once, about 15 minutes:

  sudo apt-get install -y opam && opam init -y
  opam switch create jspe-hardcaml ocaml-base-compiler.5.3.0 --no-switch
  eval $(opam env --switch=jspe-hardcaml --set-switch)
  opam install ./src_hardcaml --deps-only

Without an installation: the hardcaml workflow does the same on your fork, gh workflow run hardcaml.yaml -R <you>/JS-PE
T
    not_run "no opam switch with ppx_hardcaml and dune, see the steps above"
  fi
}

task_hardcaml() {
  need_hardcaml
  port_equals_rtl
}

task_hardcaml_sim() {
  need_hardcaml
  HINT="the first line of a mismatch names the clock and the pad; the recordings and logs are in build/cyclesim"
  long "five system tests recorded, 0 mismatches in each, both planted errors found" "scripts/hardcaml_sim.sh -j $J"
}

task_interop() {
  HINT="the log is test/last_interop.log"
  if [ -n "$DRY" ] || [ -x "$OSS/openocd" ] || command -v openocd > /dev/null; then
    long "PASS: OpenOCD finds the chip over JTAG and SWD, reads and writes memory" "make interop"
  else skip "OpenOCD: not found; it is part of the OSS CAD Suite, tools/install_oss_cad.sh"; fi
  step "passed: a USB/IP client reads every descriptor from the simulator" "make interop-usbip"
  long "PASS: the same against the RTL" "make interop-usbip-rtl"
  long "PASS: ARP and ping, request and answer, against the RTL$([ -z "${CLEO_TAP:-}" ] && echo ", from a test client")" "make interop-arp-rtl"
  skip "attaching the USB device to the Linux kernel: needs root and the module vhci-hcd. Steps: docs/verification.md section 15; CI does it in the interop workflow"
  [ -n "${CLEO_TAP:-}" ] || skip "ARP and ping from the Linux kernel: needs a TAP device, which root makes. Steps: .github/workflows/interop.yaml, job arp; then CLEO_TAP=tap0 ./cleo.sh interop"
}

task_driver_bench() {
  local b=tools/driver_bench/run.sh cache=${CLEO_BENCH_CACHE:-../driver-bench-cache}
  HINT="the log above shows the row and the kernel's messages; tools/driver_bench/README.md"
  [ -n "$DRY" ] || docker info > /dev/null 2>&1 || not_run "Docker is needed: the virtual machine and QEMU run in a container"
  step "the container is built" "$b build"
  [ -z "$DRY" ] && [ -f "$cache/guest.qcow2" ] || step "image checked, all modules found (once, about 1 GB to download)" "$b fetch && $b provision"
  case $FAULTS in
    subset) step "four rows, each 'as recorded'" "$b subset" ;;
    all) step "every row twice, then the tables of docs/driver_bench.md" "$b all" ;;
    *) step "one line per run: value or error, then the wires" "$b vm $(printf %q "$FAULTS")" ;;
  esac
}

task_change_rtl() {
  if git diff --quiet refs/tags/rtl-freeze -- src 2> /dev/null; then say "src/ equals the tag rtl-freeze: this checks the RTL as it was submitted."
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

task_board() {
  local clk=${CLK_HZ:-50000000}
  say "NOTE: this has never run on a board, because the chip has not been made. In CI the script runs against a model of the board."
  [ "$clk" = 50000000 ] || say "Set CLK = $clk in host/examples/tt_demoboard/cleo_uart_echo.py too: the loader refuses an image for another clock."
  HINT="the message names the option that the program does not have"
  step "16 words, 2 engines, 2 deadlines ok" "mkdir -p build && python3 sw/jspe_asm.py -D CLK_HZ=$clk -D BAUD=500000 -D uart_rx.s:RXPIN=1 docs/spec/programs/uart_tx.s docs/spec/programs/uart_rx.s -o build/uart"
  if [ -z "$DRY" ]; then
    command -v mpremote > /dev/null || not_run "the image build/uart.bin is ready; mpremote is missing. On the computer with the USB cable: pip install mpremote, then section 9 of template/README.md"
    mpremote connect list 2> /dev/null | grep -qi ' 2e8a:' || not_run "the image build/uart.bin is ready; mpremote finds no RP2350 board. Steps: section 9 of template/README.md"
  fi
  HINT="section 9 of the guide, in order: firmware, all switches off, clock"
  step "the two files are on the board" "mpremote cp build/uart.bin host/jspe.py :"
  step "SYNC ok, ID 0x4A10, then three lines that end with ok" "mpremote run host/examples/tt_demoboard/cleo_uart_echo.py"
}

task_gate_level() {
  on_a_fork
  cat <<'T'
Expected: the job gl_summary is green. It ran every RTL test on the netlist, your tests included.

On your own computer, with the netlist of a run that is less than 90 days old:

  pip install ciel
  make gl-fetch RUN=<number of the gds run>
  make gl-local T=<name of a test>
T
  explained "it runs in CI on your fork, with the steps above"
}

task_layout() {
  on_a_fork
  cat <<'T'
Expected: the jobs gds and precheck are green. The page of the run shows the area, and its files hold the layout and the reports.

- Timing at three corners, design rules and layout against netlist are part of the job gds: what each report says is in docs/implementation.md.
- The netlist against the RTL, and a simulation with real delays: put the number of your run as GDS_RUN into .github/workflows/neteq.yaml
  and sdf.yaml, push, and start them in the same way.
- The job viewer needs GitHub Pages; the others do not depend on it.
T
  explained "it runs in CI on your fork, with the steps above"
}

# the parts of everything that are no task of their own
part_software() { HINT="run the failed file alone: python3 -m pytest -q <file>"; long "all passed" "PYTEST_XDIST_AUTO_NUM_WORKERS=$J make swtest-all"; }
part_scenarios() { for SCENARIO in scenarios/*.yaml; do task_scenario; done; }
part_sigrok() { keep docs/verification.md; HINT="the FAIL lines name the case"; long "0 unexplained failures" "make sigrok"; }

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
usage() { sed -n '3,5s/^# *//p' "$SELF"; }

list() {
  local t bad=0
  printf '%-16s %-9s %s\n' TASK TIME "WHAT IT DOES"
  for t in $(all_tasks); do
    printf '%-16s %-9s %s\n' "$t" "$(line "$t" 1)" "$(line "$t" 2)"
    declare -F "task_${t//-/_}" > /dev/null || { echo "cleo.sh: no function for $t"; bad=1; }
  done
  echo; usage
  return $bad
}

valid() {  # settings go into commands, so only plain values are allowed
  local n
  for n in PROTOCOL NEW BLOCK; do [[ ${!n} =~ ^[A-Za-z0-9_]+$ ]] || { echo "$n=${!n}: letters, digits and _ only"; exit 2; }; done
  [[ $J =~ ^[1-9][0-9]*$ ]] || { echo "J=$J: a number of 1 or more"; exit 2; }
  [[ $SLOTS =~ ^([0-3](,[0-3]){3})?$ ]] || { echo "SLOTS=$SLOTS: the engines of the four slots, such as 0,1,0,1, or empty"; exit 2; }
  [[ $CLK_HZ =~ ^[0-9]*$ ]] || { echo "CLK_HZ=$CLK_HZ: a number in Hz, or empty"; exit 2; }
  [[ $BACKEND =~ ^(iss|rtl)$ || $BACKEND = board && $1 = scenario ]] || { echo "BACKEND=$BACKEND: iss or rtl (board for the task scenario)"; exit 2; }
}

case "${1:-}" in
  list) list; exit ;;
  -h | --help) usage; exit ;;
  help)
    [ -n "${2:-}" ] || { usage; exit; }
    DRY=1; valid "$2"; one "$2"; exit ;;
  '')
    if ! declare -f tasks | grep -q '^ *run '; then usage; echo; echo "No task is switched on in cleo.sh yet."; echo; list; exit; fi
    valid ''; environment; worst=0 table=''
    tasks
    printf '\n%s' "$table"
    exit $worst ;;
esac

task=$1; shift
if [ "$task" = fit ]; then  # its programs and options go to scripts/fit.py as they are
  rest=()
  while [ $# -gt 0 ]; do
    case $1 in
      SLOTS=* | CLK_HZ=* | PROGRAMS=*) rest+=("$1") ;;
      -D | -o | --wired | --slots | --clk) FIT+=("$1" "${@:2:1}"); [ $# = 1 ] || shift ;;
      *) FIT+=("$1") ;;
    esac
    shift
  done
  set -- "${rest[@]}"
  [ ${#FIT[@]} = 0 ] || PROGRAMS=${FIT[*]}
fi
for a; do
  n=${a%%=*}
  [[ $a == *=* ]] && in_list "$n" "$NAMES" || { echo "'$a' is no setting; write NAME=value with one of: $NAMES"; exit 2; }
  printf -v "$n" %s "${a#*=}"; GIVEN="$GIVEN $n"
done
valid "$task"
case $task in gate-level | layout | driver-bench) ;; *) environment ;; esac
one "$task"
