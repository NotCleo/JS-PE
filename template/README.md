# Start here

A guide from a fresh clone to your own protocol on Cleo, in the simulator, on the RTL and on the demo board.

- **New here? Do [the first program in 15 minutes](#first-program-in-15-minutes).** The sections after it are for looking things up.
- Each step gives the command, what you should see, how long it takes, and what to do if it fails.
- Sections 1 to 8 need only a computer with Linux, macOS or Windows, or a browser.
- Section 9 needs the chip on its demo board. Everything before it runs on your computer.
- [Demo video (2.5 min)](https://notcleo.github.io/cleo/gallery/#video)

Outputs are copied from real runs, times are from a 16-thread laptop. CI compares the outputs of the first section ([tutorial_check.py](../scripts/tutorial_check.py)). The quick commands on this page are run by [fresh_clone_check.sh](../scripts/fresh_clone_check.sh).

- [First program in 15 minutes](#first-program-in-15-minutes): start here
- [Run anything](#run-anything)
- [0. Who this is for, and what is here](#0-who-this-is-for-and-what-is-here)
- [1. Install](#1-install)
- [2. First check](#2-first-check)
- [3. Run an existing protocol](#3-run-an-existing-protocol)
- [4. Pins and wiring](#4-pins-and-wiring)
- [5. The instruction set in short](#5-the-instruction-set-in-short)
- [6. Write your own protocol](#6-write-your-own-protocol)
- [7. Verify it](#7-verify-it)
- [8. If you change the RTL](#8-if-you-change-the-rtl)
- [9. The board](#9-the-board)
- [10. End-to-end demos](#10-end-to-end-demos)
- [11. Troubleshooting](#11-troubleshooting)
- [12. Where everything is](#12-where-everything-is)
- [13. Other ways to install](#13-other-ways-to-install)

## First program in 15 minutes

From nothing to a program that runs in the simulator, on the RTL and in your browser. Type each command in the top folder of the repository.

| Step | You do | Time |
|---|---|---|
| [0](#step-0-get-it) | download, install | 1 to 10 min, once |
| [1](#step-1-take-the-example) | copy the example | 10 s |
| [2](#step-2-read-the-program) | read its 20 lines | 3 min |
| [3](#step-3-assemble-it) | assemble it: the timing is checked here | 1 s |
| [4](#step-4-watch-it-run) | run it, see the pin move | 1 s |
| [5](#step-5-test-it-also-on-the-rtl) | test it on the simulator and on the RTL | 5 s |
| [6](#step-6-does-it-fit-next-to-another-program) | see if it fits next to a second program | 1 s |
| [7](#step-7-run-it-in-your-browser) | load it into the chip in your browser | 1 min |
| [8](#step-8-make-it-a-protocol-with-tests) | start your own protocol, with tests | 20 s |
| [Try this](#three-things-to-try) | three small changes | 3 min |

### Step 0. Get it

```bash
git clone https://github.com/NotCleo/JS-PE && cd JS-PE
./cleo.sh setup
```

- `setup` asks before it installs anything. On Windows, or in a browser: [section 13](#13-other-ways-to-install).
- Steps 1 to 4 and 6 need only Python 3.10 or newer and PyYAML (`python3 -m pip install pyyaml`). The RTL of step 5 needs `setup`.

### Step 1. Take the example

```sh
mkdir -p build/tutorial && cp template/first/* build/tutorial/
```

| File | What it is |
|---|---|
| [hello.s](first/hello.s), [hello.yaml](first/hello.yaml) | a UART transmitter and its test: this page |
| [listen.s](first/listen.s), [listen.yaml](first/listen.yaml) | a UART receiver: [instruction set 14.2](../docs/03_isa.md#142-intermediate-a-receiver) |
| [sensor.s](first/sensor.s), [sensor.yaml](first/sensor.yaml) | an I2C sensor on two engines: [instruction set 14.3](../docs/03_isa.md#143-advanced-open-drain-clock-stretching-and-two-engines) |
| [general.s](first/general.s), [general.yaml](first/general.yaml) | every part that most programs use, numbered: [the template explained](#the-general-template) |

### Step 2. Read the program

`build/tutorial/hello.s` takes bytes from the host and sends each one as a UART frame: a 0, 8 data bits, a 1.

```asm
.equ  BIT,    50                  ; 50 clocks per bit: 1 Mbit/s at 50 MHz
.pad  uo0, p0                     ; the program's pin p0 is the chip's pin uo_out[0]
...
idle:   @hrx  : nop               ; wait for a byte from the host
        tsync                     ; start the bit timer
send:   pull  S                   ; the byte goes into the shifter
        @tick : p0 <- 0           ; at the next tick: start bit
        loop { @tick : p0 <- out } ; at every tick: next bit, until the byte is out
        @tick : p0 <- 1           ; stop bit
```

- Every line has the form `guard : operation`. The engine waits for the guard, here the bit timer, and does the operation in that clock.
- Every line of the file explained: [instruction set 14.1](../docs/03_isa.md#141-beginner-a-transmitter). All instructions on two pages: [card](../docs/03_isa_card.pdf).

### Step 3. Assemble it

```sh
./cleo.sh assemble build/tutorial/hello.s
```

```text
hello.s: 8 words of 512, 1 engine, 1 deadline ok
  timing, hello.s:20: 10 clocks allowed, 10 needed at most
```

- It uses 8 of the 512 words of the program memory.
- The line `.deadline 10, send` allows 10 clocks from the stop bit to the next start bit. The assembler proved that 10 are enough in the worst case.
- A typing error gives the line and a suggestion. All options: `./cleo.sh assemble --help`.

### Step 4. Watch it run

```sh
./cleo.sh simulate build/tutorial/hello.s --text Hi
```

```text
  2 bytes to the chip: 48 69
  pads: 15 changes. One character is 50 clocks = 1 us at 50 MHz, _ is 0, ‾ is 1
    uo_out[0] _‾____‾__‾_‾_‾__‾_‾‾_‾‾
  engine 0: nothing to the host; no error; ended at address 000
```

- This simulator is exact to the clock. The RTL is compared with it in every test.
- Read the picture after the first `‾`: `_` start bit, `___‾__‾_` the bits of 0x48, lowest first, `‾` stop bit. Then the same for 0x69.
- `--edges` lists every change with its clock. All options: `./cleo.sh simulate --help`.

### Step 5. Test it, also on the RTL

[hello.yaml](first/hello.yaml) says what goes in and what must come out. A UART receiver that knows nothing of the program reads the pin.

```sh
./cleo.sh scenario SCENARIO=build/tutorial/hello.yaml
```

```text
PASS pad uo_out[0] uart: 2 chars, drift 0.000 (<= 0.020)
PASS clean ovr/late/trap: none
PASS hello
PASS: PASS 1, FAIL 0, SKIP 0 of 1
```

- The first three lines are the simulator, the last one is the Verilog of the chip: every output pin equal to the simulator in every clock.
- Without `setup`, add `BACKEND=iss`: only the simulator runs.
- The YAML format: [software 6](../docs/04_software.md#6-cold-start-and-scenario-runner). More benches: [scenarios/](../scenarios/README.md).

### Step 6. Does it fit next to another program?

```sh
./cleo.sh fit build/tutorial/hello.s build/tutorial/listen.s
```

```text
FITS
  hello.s            E0  words 0-7  pads uo0  memory every 4 clk  deadline margin 0 clk
  listen.s           E1  words 16-23  pads ui7 in  memory every 4 clk  deadline margin 0 clk
  in all: 2 of 4 engines, 16 of 512 words, slot map 0,1,2,3, clock 50 MHz
```

- If they do not fit, each line names what both want, such as a pin or a memory word, and the option that helps.
- What all shipped programs use, and which pairs fit: [budgets](../docs/09_budgets.md).

### Step 7. Run it in your browser

The chip's own Verilog, compiled to WebAssembly. No installation.

1. Open [notcleo.github.io/cleo/sim](https://notcleo.github.io/cleo/sim/).
2. Click "Add a program", then "Open a file", and choose `build/tutorial/hello.s`.
3. Click "Load and start".
4. Under "Engines", type `Hi`, set "as" to "text", and click "Send".
5. Look at `uo_out[0]` in the waveforms: it is the picture of step 4. Under "Lines and decoders", add a UART decoder to read the bytes.

The page on your own computer: `./cleo.sh sim`. What it is checked against: [simulator](../simulator/README.md#what-is-compared-with-what).

### Step 8. Make it a protocol with tests

```bash
./cleo.sh new-protocol NEW=demo
```

```text
wrote docs/spec/programs/demo.s
wrote docs/spec/programs/demo_design.md
wrote sw/tests/test_trial_demo.py
wrote test/test_trial_demo.py
```

- It writes a program, a design note and two tests, and runs them: `PASS  new-protocol`. The files are a working transmitter; change them one by one.
- `./cleo.sh verify-new NEW=demo` runs every check on it: lint, simulator, RTL, proofs of the blocks it uses, sigrok.
- How to change each file: [section 6](#6-write-your-own-protocol). A whole example with its times: [Joybus](../docs/05_demo_new_protocol.md).
- Pins, parts and drawings to connect something real: [section 4](#4-pins-and-wiring), [wiring](../docs/18_wiring.md#9-schematics-and-wiring-guides).

### Three things to try

**Half the speed.** `-D` replaces a constant without an edit.

```sh
./cleo.sh simulate build/tutorial/hello.s -D BIT=100 --text Hi
```

```text
  pads: 15 changes. One character is 100 clocks = 2 us at 50 MHz, _ is 0, ‾ is 1
```

**Sender and receiver on one chip.** `--wire` connects the output of the first to the input of the second.

```sh
./cleo.sh simulate build/tutorial/hello.s build/tutorial/listen.s --text Cleo --wire uo0:ui7
```

```text
  engine 0: nothing to the host; no error; ended at address 000
  engine 1: 43 6c 65 6f to the host; no error; ended at address 010
```

**Three engines that work together**, with a table, a shared word and a signal flag.

```sh
./cleo.sh simulate build/tutorial/general.s --text Cleo --wire uo0:ui7
```

```text
general.s: 30 words of 512, 3 engines, 1 deadline ok
  engine 1: 48 69 21 43 6c 65 6f to the host; no error; ended at address 028
  engine 2: 01 02 03 04 05 06 07 to the host; no error; ended at address 03c
```

Engine 0 sends "Hi!" and then "Cleo", engine 1 receives all of it, engine 2 counts the bytes.

### The general template

[general.s](first/general.s) has the parts that most programs use. The numbers are in its comments.

| No. | Part | Say it like this | More |
|---|---|---|---|
| 1 | constants | `.equ BAUD, 1000000`; `-D BAUD=500000` replaces it | [assembler](../docs/03_isa.md#7-assembler) |
| 2 | memory slots | `.slots 0, 1, 2, 1`: who may read in each of 4 clocks; without it every engine gets one | [budgets](../docs/09_budgets.md) |
| 3 | engine and output | `.engine 0`, `.pad uo0, p0` | [pins](#43-choose-pads-for-your-own-program) |
| 4 | set-up | `.init` ... `.code`: sent once by the host, costs no program memory | [configuration](../docs/03_isa.md#6-configuration-registers) |
| 5 | bit timer | `P` holds the clocks per bit minus 1; `tsync` starts it; `@tick` is its event | [guards](../docs/03_isa.md#4-guards) |
| 6, 18 | data words | `.word 0x48, 0x69`; `ld S, [R1+1]!` reads the next one | [memory](../docs/03_isa.md#5-instructions-by-group) |
| 7, 8 | from the host | `@hrx : nop` waits for a byte, `pull S` takes it | [host FIFOs](../docs/03_isa.md#5-instructions-by-group) |
| 9 | guard and operation | `@tick : p0 <- 0` waits for the tick and drives the pin in that clock | [execution](../docs/03_isa.md#1-execution-model) |
| 10 | shifter and loop | `loop { @tick : p0 <- out }` sends a whole word | [idioms](../docs/03_isa.md#13-idioms-reasons-and-rejected-alternatives) |
| 11 | deadline | `.deadline 26, table`: assembly fails if that way can take longer | [arming bound](../docs/03_isa.md#8-static-arming-bound) |
| 12 | jumps | `jnz`, `jrx` (a host byte waits), `jhi p0` (the pin is 1) | [table 1](../docs/03_isa.md#table-1-instructions-by-opcode) |
| 13, 14 | input and edge | `BIND01` connects p0 to a pad; `@fall p0 : tsync` starts the timer at the edge | [configuration](../docs/03_isa.md#6-configuration-registers) |
| 15 | to the host | `push S` | [host FIFOs](../docs/03_isa.md#5-instructions-by-group) |
| 16 | shared word | `st R2, [R1]`; any engine reads it with `ld` | [memory](../docs/03_isa.md#5-instructions-by-group) |
| 17 | signal flag | `sset #0`; another engine waits for it as for a pin edge | [configuration](../docs/03_isa.md#6-configuration-registers) |

- Programs that use only some of it: [uart_tx.s](../docs/spec/programs/uart_tx.s) (1 to 12), [uart_rx.s](../docs/spec/programs/uart_rx.s) (13 to 15), [i2c_tgt.s](../docs/spec/programs/i2c_tgt.s) (open drain, watchers), [bridge_uart_spi.s](../docs/spec/programs/bridge_uart_spi.s) (two engines, shared memory).
- One program per protocol and role, with options, tests and wiring: [protocols](../docs/07_protocols.md#2-every-protocol).

## Run anything

One script, [cleo.sh](../cleo.sh), installs the tools and runs every task of this guide. Start with these two lines:

```sh
./cleo.sh setup
./cleo.sh check
```

- `setup` shows what your computer has and installs the rest: Python packages into `.venv`, the tools into `.tools`, both inside this folder.
- It prints each command that needs `sudo` and asks first. `--yes` answers the questions, `--dry-run` only prints, `--docker` uses the project's image. A second run changes nothing.
- If a task needs something that is missing, it says so and offers to set it up.

```sh
./cleo.sh list
./cleo.sh help run-protocol
```

- `list` prints every task with its time and what it needs. `help` prints the commands of one task without running them.
- From the command line: `./cleo.sh run-protocol PROTOCOL=spi_ctrl`. Several settings go one after the other: `./cleo.sh scenario SCENARIO=scenarios/meter.yaml BACKEND=iss`. So do several tasks.
- Or open the file, remove the `#` in front of the tasks you want, change the settings below them and run `./cleo.sh`.
- Each task shows its commands and what to expect. The last lines say `PASS`, `FAIL` with a hint, or `NOT RUN` with the reason, and name the log in `build/logs/`.
- `--jobs N` sets the number of parallel jobs, `--quiet` prints one line per step. `./cleo.sh --help` lists every flag and exit status.

| You want to | Task |
|---|---|
| install the tools, see that they work | `setup`, `check` |
| replay how a new protocol was added | `demo-joybus` |
| see programs change while others run | `demo-hotswap` |
| run a protocol, or everything that checks it | `run-protocol`, `verify-existing` |
| write your own and check it | `new-protocol`, `verify-new`, `custom-verify` |
| see a use of the chip | `scenario`, `application` |
| look at the proofs and the comparisons with outside software | `formal`, `mutation`, `hardcaml`, `hardcaml-sim`, `interop` |
| change the RTL, build the layout | `change-rtl`, `gate-level`, `layout` |
| go to the board | `board` |
| run all of it | `everything` |

The sections below explain each step.

## 0. Who this is for, and what is here

| You want to | Read |
|---|---|
| see the design work | sections 1 to 3, about ten minutes, then demos (b) and (c) of section 10 |
| run one of the existing protocols | sections 1 to 3, then 4 and 9 for the wiring |
| write your own protocol | sections 1, 2, 4, 5, 6 and 7 |
| change the RTL | sections 1, 2 and 8 |

| Deliverable | Path | Used in |
|---|---|---|
| Protocol programs, 112 files | [docs/spec/programs/](../docs/spec/programs) | sections 3, 6 |
| Assembler, simulator | [sw/jspe_asm.py](../sw/jspe_asm.py), [sw/jspe_iss.py](../sw/jspe_iss.py) | sections 3, 6, 7 |
| Template for a new protocol | [new_protocol.py](../sw/trial/new_protocol.py), [template files](../sw/trial/template) | section 6, [walk-through](protocol/README.md) |
| Skeletons for new checks | [verification/README.md](verification/README.md) | section 7 |
| Test benches in YAML | [scenarios/](../scenarios) | sections 3, 10 |
| RTL, Verilog | [src/](../src) | section 8 |
| RTL, Hardcaml | [src_hardcaml/](../src_hardcaml/README.md) | sections 1, 8 |
| Tests and proofs | [sw/tests/](../sw/tests), [test/](../test/README.md), [formal/](../formal) | sections 3, 7 |
| Host library and demos | [host/jspe.py](../host/jspe.py), [host/examples/](../host/examples/README.md) | sections 9, 10 |
| Wiring, schematics, SPICE | [docs/18_wiring.md](../docs/18_wiring.md), [diagrams/](../diagrams/README.md) | sections 4, 9 |
| Layout and sign-off files | [files/](../files/README.md) | section 8 |

## 1. Install

**First try `./cleo.sh setup`** ([above](#run-anything)). It does the native route by itself, or fetches the image where there is no native route:

| System | `./cleo.sh setup` | Status |
|---|---|---|
| Ubuntu 22.04 and 24.04, Debian 12, Fedora, x86-64 | native | tested in a clean container of each; CI repeats Ubuntu 24.04 on every push |
| the same on ARM64 | native | expected, no run recorded |
| macOS with [Homebrew](https://brew.sh) | native | expected, no run recorded |
| any other Linux, or with `--docker` | the image, needs Docker | tested on Ubuntu 24.04 |

Nothing on your computer, Windows, or every step by hand: [section 13](#13-other-ways-to-install) has a browser, Docker, VS Code and a native installation.

## 2. First check

```sh
make check
```

- Expected: `src/ and info.yaml equal rtl-freeze` near the top, `0 findings` in the last line, exit status 0. Time: 10 s.
- If it fails: the message names the missing tool or the file that differs.
- `.venv is not active`: activate the environment of this clone (only on the native route). `no tag rtl-freeze`: run `git fetch --tags`; `./cleo.sh setup` does it too.
- In a clone with `--depth 1`, `doc_lint` does not look up older commits, and says so.
- In the source ZIP there is no `.git`: the comparison with `rtl-freeze`, the index of files/ and `doc_lint` are skipped, with a note. The full check needs a git clone.

## 3. Run an existing protocol

The steps use the UART transmitter. Each step says what to change for another protocol.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/05_software/s01_toolchain.dark.svg">
  <img alt="Toolchain: a program and its options go through the assembler and its bound check into an image, used by the simulator, the RTL tests and the host" src="../diagrams/05_software/s01_toolchain.light.svg">
</picture>

### 3.1 Pick a program

Look in the [table of every protocol](../docs/07_protocols.md#2-every-protocol). One row is one protocol in one role, such as controller or target.

| Column | What to take from it |
|---|---|
| Program | the `.s` file in [docs/spec/programs/](../docs/spec/programs/README.md) |
| Options (`-D`) | the names you can set when you assemble |
| Demo | a script for the board or a scenario file, if there is one |
| Wiring | the drawing of its circuit, or "direct" if it needs no parts |
| Waveform | the picture you should get |

The family parts below that table, for example [SPI](../docs/07_protocols.md#fam-spi), name the test files of each program.

### 3.2 Assemble it

```sh
mkdir -p build && python3 sw/jspe_asm.py -D CLK_HZ=50000000 docs/spec/programs/uart_tx.s -o build/uart_tx
```

Expected: 8 words, one engine, and its deadline ok, in under 1 s.

- `CLK_HZ` is the clock the chip will get. It must be right, because the program computes its bit time from it and the loader refuses an image made for another clock.
- See if a program has the option, and which clock it assumes:

```sh
grep -n "^.equ" docs/spec/programs/uart_tx.s
```

- 72 of the 112 programs have `CLK_HZ`. Use 50000000, except 48000000 for USB low speed and 40000000 for 10BASE-T.
- The other 40, for example [i2c_ctrl.s](../docs/spec/programs/i2c_ctrl.s) and [ws2812.s](../docs/spec/programs/ws2812.s), have their times written in clocks. Leave `-D CLK_HZ` out for them; the header of the file says which clock the numbers are for.
- `matches no .equ` means that the program does not have the option you gave.
- Two programs fit into one image if they use different engines, pads and addresses: name both files, and set an option for one of them with `-D uart_rx.s:RXPIN=1`.

### 3.3 Run it on the simulator

```sh
python3 -m pytest -q sw/tests/test_uart.py -k tx_rates
```

Expected: `4 passed, 17 deselected`, in 3 s.

- For another protocol, run its file from the ISS list of the family table, for example `sw/tests/test_spi.py`. Leave out `-k` to run all its tests.
- An error about a foreign module comes from another toolchain that sets `PYTHONPATH`, such as ROS. Run `unset PYTHONPATH`.

### 3.4 Run it on the RTL

The test compares the RTL with the simulator on every output pad in every clock.

```sh
make test-par M=test_uart J=4
```

Expected: `PASS: PASS 10, FAIL 0, SKIP 0 of 10`, in 2 min.

- For another protocol, set `M` to its file from the RTL list, without `.py`. A few programs have a simulator test only; the list then says "none".
- If a test fails, the log folder in the last line shows the clock and the pad that differ.

### 3.5 Run a scenario

A scenario is one [YAML file](../scenarios/uart_echo.yaml) with the programs, their options, the pins, the stimulus and the expected traffic.

```sh
make scenario S=scenarios/uart_echo.yaml
make scenario S=scenarios/uart_echo.yaml BACKEND=rtl
```

Expected: on the simulator one PASS line per expectation and then `PASS uart_echo`, in under 1 s. On the RTL `PASS: PASS 1, FAIL 0, SKIP 0 of 1`, in 6 s.

- There are 8 files in [scenarios/](../scenarios). For another protocol, copy the nearest one and change the program, its options and its pads. The format is in [software 6](../docs/04_software.md#6-cold-start-and-scenario-runner).
- `rejected` means that the file contradicts itself, for example two engines on one pad.

### 3.6 Look at the waveform

The RTL run of a scenario leaves its waveform, `tb.fst`, in the folder [test/](../test).

```sh
surfer test/tb.fst    # or: gtkwave test/tb.fst
```

Expected: the pads of the chip and every register, below `tb`. With a container, open the file on your own computer: [13.7](#137-what-stays-on-your-own-machine).

- To record the tests of another protocol, run `make -C test COCOTB_TEST_MODULES=test_spi`. `make test-par` writes no waveform.
- Compare it with the picture on the [website](https://notcleo.github.io/cleo/gallery/#waveforms). What each signal means: [waveforms](../docs/19_waveforms.md).

### 3.7 Every way to run a program

| Where | Command | What it shows | Time |
|---|---|---|---|
| Simulator | `python3 -m pytest -q sw/tests/test_<name>.py` | the protocol, against a partner model | seconds |
| RTL, Icarus | `make test-par M=test_<name> J=4` | the same traffic on the Verilog, in lockstep with the simulator | minutes |
| Scenario, simulator | `make scenario S=<file>` | one bench from a YAML file | seconds |
| Scenario, RTL | `make scenario S=<file> BACKEND=rtl` | the same, in lockstep | seconds |
| Gate level | the [gds workflow](../.github/workflows/gds.yaml) on a fork | the finished layout's netlist | about 2 h |
| Board | section 9 | the chip | not run yet |

## 4. Pins and wiring

### 4.1 The three Pmod headers

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/09_layout/pmod_pins.dark.svg">
  <img alt="The INPUT, BIDIR and OUTPUT Pmod headers of the demo board with the bit on every pin" src="../diagrams/09_layout/pmod_pins.light.svg">
</picture>

| Header | Pads | Direction | Taken by the host link |
|---|---|---|---|
| INPUT | `ui_in[7:0]` | input only | `ui_in[3]` = H_RX |
| OUTPUT | `uo_out[7:0]` | always driven | `uo_out[4]` = H_TX, `uo_out[5]` = H_RDY (0 = ready) |
| BIDIR | `uio[7:0]` | input, output or open drain | none |

In the drawing, pins 1 to 4 of a header carry bits 0 to 3, pins 7 to 10 carry bits 4 to 7, pins 5 and 11 are ground and pins 6 and 12 are 3.3 V.

After reset every `uio` pad is released and every output is 0, except H_TX, which is 1.

### 4.2 Wire a protocol

None of these circuits has been built. The drawings follow the pins that the programs use in simulation.

1. Find the pads of the program. They are in its `.pad` lines and in the [IO table](../docs/18_wiring.md#6-io-usage-per-protocol); the table above turns a pad into a header and a pin. To list them:

   ```sh
   grep -n "^.pad" docs/spec/programs/i2c_ctrl.s
   ```

   For I2C this prints SDA on `uio[5]` and SCL on `uio[6]`, both `od` (open drain). They are pins 8 and 9 of the BIDIR header.
2. Look up the parts in [external parts per protocol](../docs/18_wiring.md#5-external-parts-per-protocol). A protocol that is not in that table connects directly.
3. Open its schematic and its wiring guide in [wiring 9](../docs/18_wiring.md#9-schematics-and-wiring-guides), for example [I2C](../docs/18_wiring.md#wire-i2c), [RS-485](../docs/18_wiring.md#wire-rs485) or [WS2812](../docs/18_wiring.md#wire-ws2812). The Wiring column of the protocol table has the same links.
4. Add the pull-up resistors. The chip has none, so every open-drain line needs one to 3.3 V. For I2C use 4.7 kΩ on SDA and on SCL at 400 kHz.
5. Check the levels. The pads take 3.3 V and are not 5 V tolerant.
   - A 5 V part needs the buffer or divider shown in its schematic.
6. Set all DIP switches of the demo board to off. A switch that is on drives an `ui_in` pin against the RP2350, and `ui_in[3]` is the host link.
7. Connect the ground of your device to a GND pin of the header before the signals.

### 4.3 Choose pads for your own program

- A program names its pads p0 to p3, and a `.pad` line ties each one to a real pad: `.pad uo0, p0`.
- An open-drain signal must be on `uio`. `.pad uio5, p1, od` makes a pad that pulls low or releases the line and never drives it high.
- A signal in both directions must also be on `uio`, because only these pads have an output enable.
- An output pad has one owner. The assembler refuses a second one, and only the host can enable the pad.
- These pads are free in every default pin map: `ui_in[0,1,5,6]`, `uo_out[6,7]`, `uio[4,7]`.

## 5. The instruction set in short

An engine holds one instruction, `guard : operation`. When the guard comes true it carries out the operation in that clock and takes the next one.

| Topic | What to know |
|---|---|
| Engines | four, E0 to E3, each with its own program counter, timer, shifter, pins and FIFOs to the host |
| Guards | timer `@tick`, `@tock`; edges `@rise pK`, `@fall pK`; host `@hrx`, `@htx`; conditions `@c0`, `@c1` |
| Late events | timer events and edges are latched: a guard that is armed late still fires |
| Registers | R0, R1, R2 general; S shifter; P timer period; C compare value; T timer count, read only; L return address |
| Timer | `tsync` starts it from P; `@tick` each time it reaches 0, `@tock` when it equals C (often the middle of a bit) |
| Shifter | `out` drives the next bit, `shin` samples one. `q` drives a tap instead of the bit: inverted, parity, stuffing or the LFSR |
| LFSR | one for the whole chip, for CRCs and scramblers: only one program at a time may use it |
| Memory | 512 words of 16 bits, shared: every 4th clock per engine; `.slots 0, 0, 0, 0` gives all to E0 |

- `@hrx`: a host byte is waiting. `@htx`: there is room to send. Without a guard, the operation runs at once.

| Directive | Meaning |
|---|---|
| `.equ NAME, value` | a constant; `-D NAME=value` on the command line replaces it |
| `.engine`, `.org`, `.entry`, `.pad` | which engine, where in memory, where to start, which pads |
| `.init` ... `.code` | set-up that the host sends; it takes no program memory |
| `.deadline n` | after a guarded instruction: the next guard on the straight path is ready at most n clocks later; else assembly fails |
| `.deadline n, label` | the same on the path that takes the first conditional jump to `label` |
| `.assume armed n` | the protocol guarantees at least n clocks of waiting here |
| `-D CLK_HZ=50000000` | the clock the image is made for; the loader refuses another |

Everything else, with a program explained clock by clock: [instruction set](../docs/03_isa.md). A step-by-step tutorial for writing programs: [instruction set section 14](../docs/03_isa.md#14-write-your-own-program).

## 6. Write your own protocol

The RTL does not change. The example is called `demo`; use the name of your protocol.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/05_software/s03_new_protocol.dark.svg">
  <img alt="New protocol: template, your files, assembler, simulator test, RTL test, make check, gate level, demo board, with the way back after a failure" src="../diagrams/05_software/s03_new_protocol.light.svg">
</picture>

- All at once: `./cleo.sh new-protocol NEW=demo` makes the files, assembles the program and runs both tests. This section does the same step by step.
- Before the first `make` command, activate the environment: `. .venv/bin/activate`.

### 6.1 Create the files

```sh
python3 sw/trial/new_protocol.py --dry demo
```

Expected output, in under 1 s:

```text
wrote docs/spec/programs/demo.s
wrote docs/spec/programs/demo_design.md
wrote sw/tests/test_trial_demo.py
wrote test/test_trial_demo.py
added test_trial_demo to COCOTB_TEST_MODULES
next, from the repo root (checklist order):
  JSPE_LINT=error python3 -m pytest sw/tests/test_trial_demo.py
  make -C test COCOTB_TEST_MODULES=test_trial_demo && python3 -m cocotb_tools.check_results test/results.xml
  make gl-all M=test_trial_demo        (netlist first: make gl-fetch RUN=<GDS run of this src/>)
  make sigrok M=test_trial_demo
```

- Sections 6.3, 7.1 and 7.2 run the first two checks in short steps. The last two are for a trial row: gate level is [section 7.5](#75-at-gate-level-on-a-fork), sigrok is [section 7.4](#74-with-sigrok).
- If it fails: `exists:` means that the name is taken.

| File | What you put in |
|---|---|
| `docs/spec/programs/demo_design.md` | first: signals, bit times, frames, and how it will be checked |
| `docs/spec/programs/demo.s` | the program. It starts as a working UART transmitter |
| `sw/tests/test_trial_demo.py` | a partner model written from the specification, and the checks |
| `test/test_trial_demo.py` | the same traffic on the RTL |

- If sigrok has no decoder for your protocol (`sigrok-cli -L` lists them), add `--ref`: you also get `sw/tests/trial_demo_ref.py`, a reference decoder to write yourself, and no sigrok case.
- If the program is one side of a bus, you may rename it to `demo_dev.s`: change the name in `prog("...")` and `img_of(["..."])` of the two tests as well. `make check` accepts `demo.s` and `demo_<role>.s`.
- A complete example, from the description of a bus to a pass on the RTL, with every command and its time: [Joybus, a game controller](../docs/05_demo_new_protocol.md). Replay it with `./cleo.sh demo-joybus`.

The untouched files already pass their tests: they send bytes as a UART at 1 Mbit/s. Change one file at a time and run its test after each change.

### 6.2 Write the program

1. Fill in the design note: signals, idle levels, bit time in clocks at 50 MHz, one frame, and what the partner answers.
2. Set the constants (`.equ`) and the pads (`.pad`) in the program.
3. Write the idle state and the start of a frame first, and run the test in 7.1. Then add the data bits, then the end of the frame.
4. Put `.deadline` after each instruction whose follow-up must be ready in time. For the path of a guarded jump that is taken, such as `@c0 : jlo p0, rx`, put it after the first instruction at the target.
5. Update the word count in the header line; a test checks it.

What each line of these files does: [protocol/README.md](protocol/README.md). To start from a program close to yours, look in [protocols](../docs/07_protocols.md).

**Before you run it next to another program**, check that both fit:

```sh
./cleo.sh fit uart_tx uart_rx spi_ctrl
```

- It names every clash of pads, memory, slots, clock, signal flags and the CRC unit, and checks each `.deadline` in the combined image.
- Fill in the `budget` line of the header. [What every program uses](../docs/09_budgets.md) also lists the heavy ones: 10BASE-T, USB, MII, LPC and S/PDIF transmit.
- The slot map can change only while all engines are stopped, and an engine with fewer slots waits longer for memory.
- Give every guard with a time limit a `.deadline`. Without one the checker cannot tell whether your program is still fast enough.

### 6.3 Assemble it

```sh
python3 sw/jspe_asm.py docs/spec/programs/demo.s -o build/demo
```

- Expected for the untouched template: 8 words, one engine, and its deadline ok. Time: under 1 s.
- If it fails: a missed deadline names the path and its clocks. Use fewer instructions between the two guards, lower the rate, or give the engine more memory slots.

### 6.4 Read the timing result

```sh
grep -E "deadline|assume" build/demo.lst
```

- Expected: `deadline demo.s:33  n=10 bound=10 path=tx`: you allowed 10 clocks and the longest path needs 10. Time: under 1 s.
- `build/demo.lst` also lists every word with its address and source line.

## 7. Verify it

### 7.1 On the simulator

```sh
JSPE_LINT=error python3 -m pytest -q sw/tests/test_trial_demo.py
```

- Expected: `1 passed`. Time: 1 s.
- If it fails: the assertion shows the first wrong byte. `JSPE_LINT=error` also fails when the program reads something it never wrote; set it in `.init`.

### 7.2 On the RTL

```sh
make test-par M=test_trial_demo J=1
```

- Expected: `PASS: PASS 1, FAIL 0, SKIP 0 of 1`. Time: 14 s.
- If it fails but the simulator passes, look at the test's set-up first: both run the same program.

### 7.3 As a scenario

Copy [uart_echo.yaml](../scenarios/uart_echo.yaml), name your program and pads, and run it as in 3.5.

- The runner has partners for UART, CAN, I2C, USB, Joybus, a square wave and a jumper. For another protocol, add a class with `levels()` and `verdict()` to [host/scenario.py](../host/scenario.py) and its name to `PARTNERS`; `JoybusPartner` is a short example around a model of `sw/tests/`.
- To record the pads for a decoder of your own: `make scenario S=<file> BACKEND=rtl VCD=build/demo.vcd`.

### 7.4 With sigrok

A decoder from another project checks your signals. The template's RTL test already records a case for sigrok's UART decoder.

```sh
make sigrok M=test_trial_demo
```

- Expected: `1 of 1 cases PASS`. Time: 15 s. Needs sigrok-cli.
- If it fails: compare the decoder's options with your protocol; the list of decoders is in `sigrok-cli -L`.

### 7.5 At gate level, on a fork

The workflow builds the layout and runs every RTL test on its netlist, yours included.

```sh
gh repo fork NotCleo/JS-PE --remote --remote-name fork
git switch -c demo && git add -A && git commit -m "demo protocol" && git push fork demo
gh workflow run gds.yaml -R <you>/JS-PE --ref demo
```

- Expected: the job `gl_summary` is green. Time: about 2 h.
- If it fails: switch on Actions in the fork's settings first. The job `viewer` needs GitHub Pages; the others do not depend on it.

### 7.6 Add another kind of check

Skeletons that run as they are: [verification/README.md](verification/README.md).

| New check | Copy | Put it in |
|---|---|---|
| bus model | a class of [models.py](../sw/tests/models.py) | `sw/tests/<name>_model.py` |
| RTL test | [test_trial_tdm.py](../test/test_trial_tdm.py) | `test/test_trial_<name>.py` |
| sigrok check | `sigrok_case` in the same file, helpers in [sigrok_hook.py](../test/sigrok_hook.py) | the RTL test |
| formal property | [fv_fifo.v](../formal/fv_fifo.v), [fifo.sby](../formal/fifo.sby) | `formal/fv_<block>.v` |

### 7.7 Remove the example

```sh
rm docs/spec/programs/demo.s docs/spec/programs/demo_design.md sw/tests/test_trial_demo.py test/test_trial_demo.py && git checkout -q test/Makefile
```

## 8. If you change the RTL

A new protocol does not need this. When a file in `src/` changes:

- `make check` and the [freeze workflow](../.github/workflows/freeze.yaml) fail: they compare `src/` with the tag `rtl-freeze`.
- The [flexibility trial](../docs/06_flexibility_trial.md) ran on the frozen chip; its result does not carry over to another one.
- Every layout, timing and power number belongs to the old netlist.

Run again, cheapest first:

| Step | Command | Time |
|---|---|---|
| Lint, structure | `make lint`, `make struct` | seconds |
| Block tests, one or all | `make unit B=jspe_fifo`, `make unit-all` | seconds, minutes |
| Proofs, one block or all | `make formal B=arb T="prove cover"`, `make formal-all` | seconds, longer for all |
| System tests | `make test-par J=8` | 14 min in CI |
| Hardcaml port | change it the same way, then the [hardcaml workflow](../.github/workflows/hardcaml.yaml) | 9 min |
| Layout and gate level | the [gds workflow](../.github/workflows/gds.yaml) on a fork | about 2 h |
| Netlist against RTL, real delays | the [neteq](../.github/workflows/neteq.yaml) and [sdf](../.github/workflows/sdf.yaml) workflows, with your gds run as `GDS_RUN` in the file | 5 min, 3.5 h |

```sh
make lint
make struct
```

- Expected: `lint done` and `struct done`. Time: 5 s. If it fails: the first message names the file and line.
- Encodings change only in [isa.yaml](../docs/spec/isa.yaml), followed by `python3 sw/gen_isa.py`.

## 9. The board

The echo script below runs in CI against the simulator with a model of the board. It has not run on the board itself.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/01_concepts/demo_board_echo.dark.svg">
  <img alt="UART echo on the demo board: clock and reset, the host link on UART1 and the echo partner on UART0, with 8 numbered steps" src="../diagrams/01_concepts/demo_board_echo.light.svg">
</picture>

| Part | Value | Connects to |
|---|---|---|
| Tiny Tapeout demo board | RP2350, 3.3 V, with the Cleo chip | USB to the PC |
| PC | Python 3.11 or newer, `mpremote` (`pip install mpremote`) | USB |
| Your device | 3.3 V levels, common ground | the Pmod header of its pads |
| External parts | per protocol: [wiring 5](../docs/18_wiring.md#5-external-parts-per-protocol) | between the header and the device |

1. Hold BOOT, plug in the board, and copy the [Tiny Tapeout MicroPython file](https://github.com/TinyTapeout/tt-micropython-firmware/releases) to the drive that appears. This erases the files on the board.
   - If it fails: use a USB cable that carries data.
2. Set all DIP switches to off. The echo needs no Pmod.
3. The echo needs no wires. For a device, follow [4.2](#42-wire-a-protocol) and its [schematic and wiring guide](../docs/18_wiring.md#9-schematics-and-wiring-guides).
   - Three [SPICE plots](../docs/18_wiring.md#10-spice-plots) show whether the levels work out: I2C rise time, LED data at 5 V, Ethernet amplitude.
4. Assemble for the clock you will drive.

   ```sh
   python3 sw/jspe_asm.py -D CLK_HZ=50000000 -D BAUD=500000 -D uart_rx.s:RXPIN=1 docs/spec/programs/uart_tx.s docs/spec/programs/uart_rx.s -o build/uart
   ```

   Expected: `16 words, 2 engines, 2 deadlines ok`.
5. Copy the files to the board and run the script.

   ```sh
   mpremote cp build/uart.bin host/jspe.py :
   mpremote run host/examples/tt_demoboard/cleo_uart_echo.py
   ```

   Expected, as printed in simulation:

   ```text
   SYNC ok, ID 0x4A10
   loaded uart.bin - engines 0 and 1 running
   partner got: b'hello Cleo\n' ok
   host got:    b'echo me \x1b back\n' ok
   echo back:   b'echo me \x1b back\n' ok
   events [] notices []
   ```

   Takes a few seconds. If it fails: section 11.

What the [script](../host/examples/tt_demoboard/cleo_uart_echo.py) does, in the order any script must follow:

| Step | Call |
|---|---|
| Leave `ui_in` to the script | `tt.mode = RPMode.ASIC_MANUAL_INPUTS`: the firmware's default mode drives every `ui_in` pin |
| Select Cleo | `tt.shuttle.tt_um_notcleo_jspe.enable()` |
| Hold reset | `tt.reset_project(True)` |
| Drive no `uio` pin | `tt.uio_oe_pico.value = 0` |
| Clock | `tt.clock_project_PWM(50_000_000)` |
| Exact link rate | `f = machine.freq()`, then `machine.freq(f, f)`: without it the UART is 4 % off at 50 MHz |
| Open the link | `link = jspe.Link(1, CLK, baudrate=CLK // 16, tx=Pin(20), rx=Pin(37), cts=Pin(38), flow=UART.CTS, rxbuf=4096)` |
| Release reset | `tt.reset_project(False)` |
| Load and start | `link.sync()`, `link.load("uart.bin")`: every word is read back |
| Talk | `link.send(engine, data)`, `link.recv(engine)`, `link.poll()` |

| Clock | Use for |
|---|---|
| 50 MHz | default |
| 48 MHz | most scripts in `host/examples`, USB low speed |
| 40 MHz | Ethernet |

Clock, reset, pin map, link operations and the points nobody has confirmed yet: [wiring 7](../docs/18_wiring.md#7-the-demo-board).

### Without a board

The [GDS Explorer](https://gds-explorer.tinytapeout.com/viewer?file=https%3A%2F%2Fnotcleo.github.io%2FJS-PE%2Ftinytapeout.oas&pdk=ihp-sg13cmos5l) simulates the drawn transistors in the browser.

- In *Circuit Monitor* set `ena` to 1, leave *Auto Clock* on and press play. Hold `rst_n` at 0 for a few clocks, then set it to 1.
- `uo_out` then shows 0x10: H_TX idles high, H_RDY is 0. No program is loaded, so the other pins stay quiet.
- It is slow, with 33 473 cells down to the transistor. Lower *Speed* if the page stops responding.

## 10. End-to-end demos

### (a) UART echo on the simulator, the RTL and the board

```sh
make scenario S=scenarios/uart_echo.yaml
make scenario S=scenarios/uart_echo.yaml BACKEND=rtl
python3 sw/jspe_asm.py -D CLK_HZ=50000000 -D BAUD=500000 -D uart_rx.s:RXPIN=1 docs/spec/programs/uart_tx.s docs/spec/programs/uart_rx.s -o build/uart
mpremote cp build/uart.bin host/jspe.py :
mpremote run host/examples/tt_demoboard/cleo_uart_echo.py
```

- Expected: `PASS uart_echo`, `PASS: PASS 1, ...`, `16 words, ...`, then the six lines of section 9. Time: 10 s without the board.

### (b) An I2C sensor that stretches one chosen read

The [scenario](../scenarios/i2c_sensor_stretch.yaml) reads the sensor four times; only read 3 sees the long clock.

```sh
make scenario S=scenarios/i2c_sensor_stretch.yaml
make scenario S=scenarios/i2c_sensor_stretch.yaml BACKEND=rtl
make scenario S=scenarios/i2c_sensor_stretch.yaml BACKEND=board
mpremote cp build/i2c_sensor_stretch.json build/i2c_sensor_stretch.bin host/jspe.py host/coldstart.py host/monitor.py host/measure.py host/scenario_board.py :
mpremote exec "import scenario_board; scenario_board.run('i2c_sensor_stretch.json')"
```

- Expected: `PASS i2c controller: 4 reads, SCL held low [0, 0, 3897, 0] clk longer`, then `PASS: PASS 1, ...`, then `board files build/i2c_sensor_stretch.json, ...`. Time: 6 s, 30 s, under 1 s.
- On the board: connect the driver under test to SCL `uio[6]` and SDA `uio[5]` with a 4.7 kΩ pull-up on each ([wiring](../docs/18_wiring.md#sensor-driver-bench-cleo-as-the-i2c-sensor)). The run ends INCOMPLETE, not PASS: the board cannot see the driver's side.
- Another read or length: the fault word in the file. Bits 11 to 8 are 3k - 1 for read k (up to 5), bits 7 to 0 the time in steps of 16 clocks ([fault_design.md](../docs/spec/programs/fault_design.md)).

### (c) One chip, reloaded from UART to SPI to I2C

The chip is not reset between the loads. The test uses the same `load()` as the board.

```sh
python3 -m pytest -q sw/tests/test_usecases.py -k "controller_reload and order0"
make test-par M=test_usecases J=2
python3 sw/jspe_asm.py -D CLK_HZ=50000000 docs/spec/programs/spi_ctrl.s -o build/spi
python3 sw/jspe_asm.py docs/spec/programs/i2c_ctrl.s -o build/i2c
mpremote cp build/uart.bin build/spi.bin build/i2c.bin host/jspe.py :
```

- Expected: `1 passed`, `PASS: PASS 2, ...` (the RTL file also holds demo b), `18 words, ...`, `42 words, ...`. Time: 5 s, 31 s, under 1 s.
- On the board: open the link as in section 9, then call `link.load("uart.bin")`, `link.load("spi.bin")`, `link.load("i2c.bin")` when you need each one ([wiring](../docs/18_wiring.md#controller-in-a-system-uart-spi-and-i2c-devices)).

What these two show, and more uses: [applications](../docs/13_applications.md).

## 11. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `Setup is missing` | a tool or package of this task is not installed | `./cleo.sh setup`, or answer the question with Enter |
| `.venv is not active` | you called `make` yourself in a new shell | `. .venv/bin/activate` in this clone |
| pytest stops at start-up on a foreign module | `PYTHONPATH` set by another toolchain | `unset PYTHONPATH` |
| `make check`: `no tag rtl-freeze` | a clone without tags, such as one with `--depth 1` | `git fetch --tags`, or `./cleo.sh setup` |
| `matches no .equ` | the program has no such option | read the `.equ` lines at its top |
| deadline error from the assembler | the path is too long | fewer instructions, a lower rate, or more memory slots |
| `rejected` from a scenario | two owners for a pad, engine or memory word | the message names both |
| simulator passes, RTL test fails | the RTL test sets something up differently | compare the two test files |
| `no reply c4` | wrong project, no clock, UART rate off, or switch 3 on | section 9, in order; `machine.freq(f, f)` |
| `image assembled for clk ... Hz` | the image was made for another clock | assemble with your `CLK_HZ` |
| `load read-back` | bytes damaged on H_RX | link rate; something else drives `ui_in[3]` |
| `notices [140]` | break or framing error on the link | open the UART before releasing reset |
| `notices [128]` or `[129]` | input FIFO of engine 0 or 1 ran over | send more slowly, use CTS |
| `partner got: b''` | switch or Pmod on `ui_in[1]`, or the load stopped early | all switches off; look at the line before |
| `AttributeError` at `tt.shuttle` | the firmware's project index does not list Cleo | newer firmware, once it does |
| an open-drain bus stays low | no pull-up | 4.7 kΩ to 3.3 V on each line |

## 12. Where everything is

| Looking for | Page |
|---|---|
| Every protocol: modes, rates, tests | [protocols](../docs/07_protocols.md) |
| Pins, parts, schematics, the board | [wiring](../docs/18_wiring.md) |
| How to read a waveform | [waveforms](../docs/19_waveforms.md), [website](https://notcleo.github.io/cleo/gallery/#waveforms) |
| How the chip works | [architecture](../docs/02_architecture.md), [instruction set](../docs/03_isa.md) |
| Tools and host library | [software](../docs/04_software.md) |
| How it was checked | [verification](../docs/10_verification.md) |
| Uses | [applications](../docs/13_applications.md) |
| Layout flow, area, timing, power | [implementation](../docs/14_implementation.md), [area](../docs/16_area.md), [timing](../docs/15_timing.md), [power](../docs/17_power.md) |
| What it cannot do | [limits](../docs/12_limits.md) |
| Why it is built this way | [decisions](../docs/22_decisions.md) |
| All drawings | [diagrams/](../diagrams/README.md), [your own](../diagrams/template/README.md), [website](https://notcleo.github.io/cleo/gallery/) |

## 13. Other ways to install

For a browser, for Windows, and for doing the steps by hand.

- Pick one route. All of them use the same release of the proof tools and the same Python packages.
- The routes with a container need no other installation: the image has the tools, and the repository stays in a folder that you mount into it.

| Route | Platforms | Status |
|---|---|---|
| [13.1 GitHub Codespaces](#131-github-codespaces) | any browser | expected, no run recorded |
| [13.2 Docker on Linux](#132-docker-on-linux) | x86-64 | tested, job `docker (amd64)` of the [workspace workflow](https://github.com/NotCleo/JS-PE/actions/workflows/workspace.yaml) |
| [13.2 Docker on Linux](#132-docker-on-linux) | ARM64 server | tested, job `docker (arm64)` of the same workflow |
| [13.2 Docker on Linux](#132-docker-on-linux) | Raspberry Pi 4 or 5, 64-bit OS | expected, no run recorded |
| [13.3 Docker Desktop on macOS](#133-docker-desktop-on-macos) | Apple Silicon, Intel | expected, no run recorded |
| [13.4 Docker Desktop on Windows](#134-docker-desktop-on-windows) | Windows 10 and 11, x86-64 and ARM64 | expected, no run recorded |
| [13.5 VS Code Dev Container](#135-vs-code-dev-container) | Linux x86-64 | tested without the VS Code window, job `devcontainer` of the same workflow |
| [13.5 VS Code Dev Container](#135-vs-code-dev-container) | Linux ARM64, macOS, Windows | expected, no run recorded |
| [13.6 Native Ubuntu 24.04](#136-native-ubuntu-2404) | x86-64 | tested, job `native` of the same workflow |
| [13.6 Native Ubuntu 24.04](#136-native-ubuntu-2404) | ARM64 | expected, no run recorded |

- "Tested" means that the job runs the commands of that part, copied from this page, and that all checks pass.
- "Expected" means that nobody has recorded a run yet. If you try such a route, please report it with [TESTER.md](TESTER.md).

What you need: 4 processors, 8 GB of memory, 10 GB of free disk and a network connection. The image is a download of about 1 GB.

- Every route ends with the same script, [scripts/workspace_check.sh](../scripts/workspace_check.sh). It runs each tool once, prints a table and takes one to two and a half hours on 4 processors, depending on their speed.
- Most of that is one row, `make swtest`, the tests on the simulator.
- `--quick` leaves that row out and takes about a minute; run it first. `--full` is the whole check, for which the table and the times on this page stand.
- The script names each row when it starts and prints a line every minute; more than a hundred such lines for `make swtest` are normal. The table comes once, at the end.

### 13.1 GitHub Codespaces

You need a GitHub account and a browser. Personal accounts have free hours every month; [GitHub's page](https://docs.github.com/en/billing/concepts/product-billing/github-codespaces) says how many.

1. Open [codespaces.new/NotCleo/JS-PE](https://codespaces.new/NotCleo/JS-PE). Keep the 4-core machine and click "Create codespace".
2. Wait until the editor is there and the first start has ended. It runs `make check` by itself; its last line contains `0 findings`.
3. In the TERMINAL panel at the bottom, run:

   ```sh
   scripts/workspace_check.sh --quick
   scripts/workspace_check.sh --full
   ```

   Expected last lines:

   ```text
   PASS  make swtest
   
   all 14 checks passed, ...
   ```

4. When you are done, stop the codespace on [github.com/codespaces](https://github.com/codespaces): a running one uses up your free hours.

| Symptom | Fix |
|---|---|
| no machine with 4 cores in the list | your account or organisation limits the size; use another route |
| the editor opens with a "recovery container" | the image was not fetched: press F1, "Codespaces: Rebuild Container" |
| the check stops because the codespace went to sleep | start the script again; set a longer idle timeout in the [settings](https://github.com/settings/codespaces) |

### 13.2 Docker on Linux

For x86-64 and ARM64, including a Raspberry Pi 4 or 5 with 4 GB of memory or more. `uname -m` must print `x86_64` or `aarch64`.

1. Install Docker Engine. Skip this step if `docker version` prints a "Server" part.

   ```sh
   curl -fsSL https://get.docker.com | sudo sh
   sudo usermod -aG docker "$USER"
   ```

   Log out and in again, so that the group takes effect. Then `docker version` prints a "Server" part without `sudo`.
2. Fetch the repository and run the check. The first run downloads the image.

   ```sh
   git clone https://github.com/NotCleo/JS-PE && cd JS-PE
   docker run --rm --init --user "$(id -u):$(id -g)" -v "$PWD:/work" ghcr.io/notcleo/cleo:latest scripts/workspace_check.sh --quick
   docker run --rm --init --user "$(id -u):$(id -g)" -v "$PWD:/work" ghcr.io/notcleo/cleo:latest scripts/workspace_check.sh --full
   ```

   Expected last lines:

   ```text
   PASS  make swtest
   
   all 14 checks passed, ...
   ```

3. Open a shell in the image. Type the commands of the other sections there. `exit` leaves it; the files stay in your folder.

   ```sh
   docker run --rm -it --init --user "$(id -u):$(id -g)" -v "$PWD:/work" ghcr.io/notcleo/cleo:latest
   ```

   Expected: the prompt `cleo:/work$`.

| Symptom | Fix |
|---|---|
| `permission denied` for `docker.sock` | log out and in after step 1, or restart the computer |
| `git: command not found` | `sudo apt-get install -y git` |
| `cannot write to /work/build` | keep `--user "$(id -u):$(id -g)"`; if `build/` belongs to root, `sudo rm -rf build` |
| `Permission denied` on every file, on Fedora or RHEL | write `-v "$PWD:/work:z"` (SELinux) |
| `no matching manifest` | the system is 32-bit: `uname -m` must print `x86_64` or `aarch64` |
| rows "Python packages" or versions FAIL | the image is older than your clone: `docker pull ghcr.io/notcleo/cleo:latest` |

### 13.3 Docker Desktop on macOS

For Apple Silicon and Intel. Docker picks the image for your processor.

1. Install [Docker Desktop for Mac](https://docs.docker.com/desktop/setup/install/mac-install/) and start it.
2. In Docker Desktop open Settings, Resources. Set at least 4 CPUs and 6 GB of memory, then "Apply & restart".
3. In the Terminal app, fetch the repository and run the check. If macOS offers to install the command line developer tools, accept: `git` is part of them.

   ```sh
   git clone https://github.com/NotCleo/JS-PE && cd JS-PE
   docker run --rm --init --user "$(id -u):$(id -g)" -v "$PWD:/work" ghcr.io/notcleo/cleo:latest scripts/workspace_check.sh --quick
   docker run --rm --init --user "$(id -u):$(id -g)" -v "$PWD:/work" ghcr.io/notcleo/cleo:latest scripts/workspace_check.sh --full
   ```

   Expected last lines:

   ```text
   PASS  make swtest
   
   all 14 checks passed, ...
   ```

4. Open a shell in the image for the other sections:

   ```sh
   docker run --rm -it --init --user "$(id -u):$(id -g)" -v "$PWD:/work" ghcr.io/notcleo/cleo:latest
   ```

Mounted folders are slower on macOS than on Linux. For faster runs keep the repository in a container volume, without a copy in your own folders:

```sh
docker run --rm -it --init -v cleo:/work ghcr.io/notcleo/cleo:latest
```

In that shell, once:

```sh
git clone https://github.com/NotCleo/JS-PE && cd JS-PE
scripts/workspace_check.sh --quick
scripts/workspace_check.sh --full
```

The volume `cleo` keeps the files after `exit`. To copy the waveform to your current folder, on the Mac:

```sh
docker run --rm -v cleo:/work -v "$PWD:/out" ghcr.io/notcleo/cleo:latest cp JS-PE/build/uart_echo.vcd /out/
```

| Symptom | Fix |
|---|---|
| `Cannot connect to the Docker daemon` | start Docker Desktop and wait until it says that the engine is running |
| a row fails with `Killed` | give Docker more memory in step 2 |
| much slower than the time above | use the container volume |

### 13.4 Docker Desktop on Windows

For Windows 10 and 11 on x86-64 and ARM64, with the WSL 2 backend. Clone inside WSL as shown, not on a Windows drive such as `C:`; there it is slow and file modes get lost.

1. Open PowerShell as administrator and install Ubuntu in WSL. Restart Windows if it asks for it, then open "Ubuntu-24.04" from the Start menu and choose a user name and a password.

   ```powershell
   wsl --install -d Ubuntu-24.04
   ```

2. Install [Docker Desktop for Windows](https://docs.docker.com/desktop/setup/install/windows-install/) with the WSL 2 option and start it. In Settings, Resources, WSL integration switch on "Ubuntu-24.04", then "Apply & restart".
3. In the Ubuntu window, check the place, fetch the repository and run the check. `pwd` must print a path below `/home`, not `/mnt/c`.

   ```sh
   cd ~ && pwd
   git clone https://github.com/NotCleo/JS-PE && cd JS-PE
   docker run --rm --init --user "$(id -u):$(id -g)" -v "$PWD:/work" ghcr.io/notcleo/cleo:latest scripts/workspace_check.sh --quick
   docker run --rm --init --user "$(id -u):$(id -g)" -v "$PWD:/work" ghcr.io/notcleo/cleo:latest scripts/workspace_check.sh --full
   ```

   Expected last lines:

   ```text
   PASS  make swtest
   
   all 14 checks passed, ...
   ```

4. Open a shell in the image for the other sections:

   ```sh
   docker run --rm -it --init --user "$(id -u):$(id -g)" -v "$PWD:/work" ghcr.io/notcleo/cleo:latest
   ```

In the Windows Explorer the files are under `\\wsl$\Ubuntu-24.04\home\`.

| Symptom | Fix |
|---|---|
| `wsl --install` prints a help text only | WSL is there already: `wsl --update`, then `wsl --install -d Ubuntu-24.04` |
| `docker: command not found` in Ubuntu | the WSL integration of step 2 is off, or Docker Desktop is not running |
| a row fails with `Killed` | WSL has too little memory: see the lines below this table |
| `bad interpreter` or `$'\r': command not found` | the clone was made by Git for Windows: clone again inside Ubuntu |

More memory for WSL:

- Write `[wsl2]` and, on the next line, `memory=8GB` into the file `.wslconfig` in your Windows user folder.
- Run `wsl --shutdown` in PowerShell, then open Ubuntu again.

### 13.5 VS Code Dev Container

The same image, with the editor connected to it. Do step 1 of your system's part first, so that Docker runs, and clone the repository as shown there.

1. Install [VS Code](https://code.visualstudio.com/) and its extension [Dev Containers](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-containers).
2. Open the folder `JS-PE`. On Windows type `code .` in the Ubuntu window, inside `JS-PE`.
3. Press F1 and choose "Dev Containers: Reopen in Container". VS Code also offers it in a message at the lower right.
4. Wait for the first start. It installs what [requirements.lock](../requirements.lock) asks for and runs `make check`; its last line contains `0 findings`.
5. In a new terminal of VS Code:

   ```sh
   scripts/workspace_check.sh --quick
   scripts/workspace_check.sh --full
   ```

   Expected last lines:

   ```text
   PASS  make swtest
   
   all 14 checks passed, ...
   ```

| Symptom | Fix |
|---|---|
| the image cannot be fetched | in [devcontainer.json](../.devcontainer/devcontainer.json) use the `build` line, then "Dev Containers: Rebuild Container" |
| "Reopen in Container" is missing | the extension of step 1 is missing, or the folder you opened is not `JS-PE` itself |
| slow on macOS | F1, "Dev Containers: Clone Repository in Container Volume...", then `NotCleo/JS-PE` |

### 13.6 Native Ubuntu 24.04

These are the manual steps. `./cleo.sh setup` does the same with its own Python and Icarus, into the folder of the repository.

- Without Docker. The four tools with a version behind them are the ones that decide results; Ubuntu keeps these versions for the life of the release.
- The others get security updates, so take what your system offers.
- CI ran with git 2.43.0, Python 3.12.3 and build-essential 12.10ubuntu1.

1. Install the packages.

   ```sh
   sudo apt-get update
   sudo apt-get install -y iverilog=12.0-2build2 verilator=5.020-1 yosys=0.33-5build2 make=4.3-4.1build2 git curl build-essential python3-venv python3-dev libpython3.12t64 sigrok-cli
   ```

2. Fetch the repository, and the OSS CAD Suite with the proof tools. The script checks its SHA-256 against [tools/oss-cad-suite.lock](../tools/oss-cad-suite.lock) and unpacks 2.5 GB into `~/tools`.

   ```sh
   git clone https://github.com/NotCleo/JS-PE && cd JS-PE
   tools/install_oss_cad.sh
   ```

   Expected last line: `OSS CAD Suite 20261130 in`, followed by the folder.
3. Install the Python packages into a virtual environment inside the clone: first the build tools, then the packages, as the image does.

   ```sh
   python3 -m venv .venv && . .venv/bin/activate
   pip install --require-hashes -r tools/build.lock
   pip install --require-hashes --no-build-isolation -r requirements.lock
   ```

   Expected: the last line starts with `Successfully installed`.
4. Run the check. In every new shell, activate the environment first with `. .venv/bin/activate`.

   ```sh
   scripts/workspace_check.sh --quick
   scripts/workspace_check.sh --full
   ```

   Expected last lines:

   ```text
   PASS  make swtest
   
   all 14 checks passed, ...
   ```

| Symptom | Fix |
|---|---|
| `Version ... was not found` | the release is not 24.04: use 1.2 |
| `ensurepip is not available` | `python3-venv` of step 1 is missing |
| `.venv is not active` | `. .venv/bin/activate` in this clone |
| pytest stops at an unknown module | another toolchain sets `PYTHONPATH`: `unset PYTHONPATH` |
| row "OSS CAD Suite" FAIL | an older suite is in `~/tools/oss-cad-suite`: move it away and repeat step 2 |

### 13.7 What stays on your own machine

- Waveforms: the image has no window system. Open the files on your computer with [Surfer](https://surfer-project.org/) or [GTKWave](https://gtkwave.sourceforge.net/), or drop them on the [Surfer web app](https://app.surfer-project.org/).
- `scripts/workspace_check.sh` leaves one in `build/uart_echo.vcd`; the RTL runs of section 3 write `tb.fst` in the folder `test`, which Surfer and GTKWave also read.
- In a codespace, right-click the file and choose "Download".
- The demo board: install Python 3 and `mpremote` (`pip install mpremote`) on the computer with the USB cable, and run the `mpremote` commands of section 9 there, in the folder `JS-PE`.
- Docker Desktop on macOS and Windows does not pass USB into a container.
- Assemble in the image; the result is in `build/` on both sides.
- OCaml with Hardcaml is not in the image. `./cleo.sh setup hardcaml` installs it on a native system; by hand: [src_hardcaml](../src_hardcaml/README.md#install-build-generate).

### 13.8 Gate-level tests

They need the netlist of a layout run and the process files, which are not in the repository.

- In CI, without a local installation: run the layout workflow on your fork, as in [7.5](#75-at-gate-level-on-a-fork).
- On your machine: `gh auth login`, then `./cleo.sh netlist-test RUN=<number of a gds run> TEST=<file.test>`. The run must be less than 90 days old, because GitHub deletes its files after that.
