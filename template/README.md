# Start here

A guide from a fresh clone to your own protocol on Cleo, in the simulator, on the RTL and on the demo board.
Each step gives the command, what you should see, how long it takes, and what to do if it fails.
Sections 1 to 8 need only a PC. Section 9 needs the chip, which has not been made: nothing here has run on hardware.

Outputs are copied from real runs, times are from a 16-thread laptop. The quick commands on this page are run by [fresh_clone_check.sh](../scripts/fresh_clone_check.sh).

- [0. Who this is for, and what is here](#0-who-this-is-for-and-what-is-here)
- [1. Install](#1-install)
- [2. First check](#2-first-check)
- [3. Run what exists](#3-run-what-exists)
- [4. Pins and Pmods](#4-pins-and-pmods)
- [5. The instruction set in short](#5-the-instruction-set-in-short)
- [6. Write your own protocol](#6-write-your-own-protocol)
- [7. Verify it](#7-verify-it)
- [8. If you change the RTL](#8-if-you-change-the-rtl)
- [9. The board](#9-the-board)
- [10. End-to-end demos](#10-end-to-end-demos)
- [11. Troubleshooting](#11-troubleshooting)
- [12. Where everything is](#12-where-everything-is)

## 0. Who this is for, and what is here

- **Judges:** sections 1 to 3 (ten minutes), then demo (b) and (c) of section 10.
- **Users with a protocol in mind:** sections 1, 2, 4, 5, 6 and 7.
- **RTL readers:** sections 1, 2 and 8.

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
| Wiring, schematics, SPICE | [docs/wiring.md](../docs/wiring.md), [diagrams/](../diagrams/DIAGRAMS.md) | sections 4, 9 |
| Layout and sign-off files | [files/](../files/README.md) | section 8 |

## 1. Install

Linux. The Python packages go into a virtual environment inside the clone.

| Needed | For |
|---|---|
| Python 3.11 or newer | everything |
| Icarus Verilog, Verilator, Yosys, make | RTL tests, lint, structure check |
| [OSS CAD Suite](https://github.com/YosysHQ/oss-cad-suite-build), optional | proofs and local gate level; unpack to `~/tools/oss-cad-suite`, or set `OSS=<its bin folder>` |
| OCaml 5.3.0 with Hardcaml, optional | the Hardcaml port ([how](../src_hardcaml/README.md#install-build-generate)) |
| sigrok-cli, Surfer or GTKWave, optional | section 7, looking at waveforms |

```sh
sudo apt install -y python3-venv iverilog verilator yosys make    # Debian, Ubuntu
git clone https://github.com/NotCleo/JS-PE && cd JS-PE
python3 -m venv .venv && . .venv/bin/activate
pip install -r test/requirements.txt
```

- **Expected:** `pip` ends with `Successfully installed`. **Time:** a few minutes, most of it download.
- **If it fails:** `ensurepip is not available` means that `python3-venv` is missing. In a new terminal run `. .venv/bin/activate` again.
- Without installing anything: open the folder in the [dev container](../.devcontainer).

## 2. First check

```sh
make check
```

- **Expected:** `src/ and info.yaml equal rtl-freeze` near the top, `0 findings` in the last line, exit status 0. **Time:** 10 s.
- **If it fails:** the message names the missing tool or the file that differs. `.venv is not active`: activate the environment of this clone. An unknown `rtl-freeze`: run `git fetch --tags`.

## 3. Run what exists

**Step 1. Assemble a program.** The UART transmitter is 8 words.

```sh
mkdir -p build && python3 sw/jspe_asm.py -D CLK_HZ=50000000 docs/spec/programs/uart_tx.s -o build/uart_tx
```

- **Expected:** `8 words, 1 engines, 1 deadlines ok`. **Time:** under 1 s.
- **If it fails:** a wrong option name is an error, not ignored; the message names it.

**Step 2. Run it on the simulator (ISS).**

```sh
python3 -m pytest -q sw/tests/test_uart.py -k tx_rates
```

- **Expected:** `4 passed, 17 deselected`. **Time:** 3 s.
- **If it fails:** a missing module of another toolchain (ROS sets `PYTHONPATH`): run `unset PYTHONPATH`.

**Step 3. Run it on the RTL,** compared with the simulator on every output pad in every clock.

```sh
make test-par M=test_uart J=4
```

- **Expected:** `PASS: PASS 10, FAIL 0, SKIP 0 of 10`. **Time:** 2 min.
- **If it fails:** the log folder in the last line shows the clock and the pad that differ.

**Step 4. Run a scenario:** programs, pins, stimulus and expected traffic in one [YAML file](../scenarios/uart_echo.yaml).

```sh
make scenario S=scenarios/uart_echo.yaml
make scenario S=scenarios/uart_echo.yaml BACKEND=rtl
```

- **Expected:** on the simulator one PASS line per expectation and `PASS uart_echo`; on the RTL `PASS: PASS 1, FAIL 0, SKIP 0 of 1`. **Time:** under 1 s, then 6 s.
- **If it fails:** `rejected` means that the file contradicts itself, for example two engines on one pad. The format: [SOFTWARE 6](../docs/software.md#6-cold-start-and-scenario-runner).

**Step 5. Open the waveform** the RTL run left behind.

```sh
surfer test/tb.fst    # or: gtkwave test/tb.fst
```

- **Expected:** the chip's pads and every register below `tb`. How to read one: [WAVEFORMS](../docs/waveforms.md).
- **If it fails:** no file: `make test-par` writes none; use `make scenario ... BACKEND=rtl` or `make test`.

Every way to run a program:

| Where | Command | What it shows | Time |
|---|---|---|---|
| Simulator | `python3 -m pytest -q sw/tests/test_<name>.py` | the protocol, against a partner model | seconds |
| RTL, Icarus | `make test-par M=test_<name> J=4` | the same traffic on the Verilog, in lockstep with the simulator | minutes |
| Scenario, simulator | `make scenario S=<file>` | one bench from a YAML file | seconds |
| Scenario, RTL | `make scenario S=<file> BACKEND=rtl` | the same, in lockstep | seconds |
| Gate level | the [gds workflow](../.github/workflows/gds.yaml) on a fork | the finished layout's netlist | about 2 h |
| Board | section 9 | the chip | not run yet |

## 4. Pins and Pmods

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/layout/pmod_pins.dark.svg">
  <img alt="The INPUT, BIDIR and OUTPUT Pmod headers of the demo board with the bit on every pin" src="../diagrams/layout/pmod_pins.light.svg">
</picture>

| Header | Pads | Direction | Taken by the host link |
|---|---|---|---|
| INPUT | `ui_in[7:0]` | input only | `ui_in[3]` = H_RX |
| OUTPUT | `uo_out[7:0]` | always driven | `uo_out[4]` = H_TX, `uo_out[5]` = H_RDY (0 = ready) |
| BIDIR | `uio[7:0]` | input, output or open drain | none |

- **Output enable and open drain:** only `uio` pads have an output enable. `.pad uio5, p1, od` makes an open-drain pad: it drives low or lets go, never high.
- **Ownership:** a program names pads p0 to p3 and `.pad` ties them to real ones. One pad has one owner; the assembler refuses two. Only the host can enable a pad.
- **Levels:** 3.3 V only, not 5 V tolerant, and no pull-ups on the chip. An open-drain bus needs its own resistors.
- **DIP switches of the demo board:** all off. A switch that is on fights the RP2350, which drives `ui_in[3]`.
- After reset every `uio` pad is released and every output is 0, except H_TX, which is 1.

Pads and external parts of every protocol: [WIRING](../docs/wiring.md#6-io-usage-per-protocol).

## 5. The instruction set in short

An engine holds one instruction, `guard : operation`. When the guard comes true it carries out the operation in that clock and takes the next one.

| Topic | What to know |
|---|---|
| Engines | four, E0 to E3, each with its own program counter, timer, shifter, pins and FIFOs to the host |
| Guards | `@tick`, `@tock` (timer), `@rise pK`, `@fall pK` (edges), `@hrx` (host byte waiting), `@htx` (room to send), `@c0`, `@c1` (condition cells). None: at once |
| Late is not lost | timer events and edges are latched: a guard that is armed late still fires |
| Registers | R0, R1, R2 general; S shifter; P timer period; C compare value; T timer count, read only; L return address |
| Timer | `tsync` starts it from P; `@tick` each time it reaches 0, `@tock` when it equals C (often the middle of a bit) |
| Shifter | `out` drives the next bit, `shin` samples one. `q` drives a tap instead of the bit: inverted, parity, stuffing or the LFSR |
| LFSR | one for the whole chip, for CRCs and scramblers: only one program at a time may use it |
| Memory | 512 words of 16 bits, shared. The slot map gives each engine every 4th clock by default; `.slots 0, 0, 0, 0` gives all to E0 |

| Directive | Meaning |
|---|---|
| `.equ NAME, value` | a constant; `-D NAME=value` on the command line replaces it |
| `.engine`, `.org`, `.entry`, `.pad` | which engine, where in memory, where to start, which pads |
| `.init` ... `.code` | set-up that the host sends; it takes no program memory |
| `.deadline n, label` | the instruction at `label` must be armed at most n clocks after the event before; else assembly fails |
| `.assume armed n` | the protocol guarantees at least n clocks of waiting here |
| `-D CLK_HZ=50000000` | the clock the image is made for; the loader refuses another. Programs written in clocks have no such option |

Everything else, with a program explained clock by clock: [ISA](../docs/isa.md).

## 6. Write your own protocol

The RTL does not change. The example is called `demo`; use your protocol's name.

**Step 1. Create the files.**

```sh
python3 sw/trial/new_protocol.py --dry demo
```

- **Expected:** four lines `wrote ...` and `added test_trial_demo to COCOTB_TEST_MODULES`. **Time:** under 1 s.
- **If it fails:** `exists:` means that the name is taken.

| File | What you put in |
|---|---|
| `docs/spec/programs/demo_design.md` | first: signals, bit times, frames, and how it will be checked |
| `docs/spec/programs/demo.s` | the program. It starts as a working UART transmitter |
| `sw/tests/test_trial_demo.py` | a partner model written from the specification, and the checks |
| `test/test_trial_demo.py` | the same traffic on the RTL |

What each line of these files does: [protocol/README.md](protocol/README.md). The nearest program to copy from: [PROTOCOLS](../docs/protocols.md).

**Step 2. Assemble.**

```sh
python3 sw/jspe_asm.py docs/spec/programs/demo.s -o build/demo
```

- **Expected:** `8 words, 1 engines, 1 deadlines ok` for the untouched template. **Time:** under 1 s.
- **If it fails:** a missed deadline names the path and its clocks. Use fewer instructions between the two guards, lower the rate, or give the engine more memory slots.

**Step 3. Read the result.**

```sh
grep -E "deadline|assume" build/demo.lst
```

- **Expected:** `deadline demo.s:29  n=10 bound=10 path=tx`: you allowed 10 clocks and the longest path needs 10. **Time:** under 1 s.
- `build/demo.lst` also lists every word with its address and source line.

## 7. Verify it

**Step 1. On the simulator.**

```sh
JSPE_LINT=error python3 -m pytest -q sw/tests/test_trial_demo.py
```

- **Expected:** `1 passed`. **Time:** 1 s.
- **If it fails:** the assertion shows the first wrong byte. `JSPE_LINT=error` also fails when the program reads something it never wrote; set it in `.init`.

**Step 2. On the RTL, in lockstep.**

```sh
make test-par M=test_trial_demo J=1
```

- **Expected:** `PASS: PASS 1, FAIL 0, SKIP 0 of 1`. **Time:** 14 s.
- **If it fails** but the simulator passes, look at the test's set-up first: both run the same program.

**Step 3. As a scenario.** Copy [uart_echo.yaml](../scenarios/uart_echo.yaml), name your program and pads, and run it as in section 3.

**Step 4. With a decoder you did not write.** The template's RTL test already records a case for sigrok's UART decoder.

```sh
make sigrok M=test_trial_demo
```

- **Expected:** `1 of 1 cases PASS`. **Time:** 15 s. Needs sigrok-cli.
- **If it fails:** compare the decoder's options with your protocol; the list of decoders is in `sigrok-cli -L`.

**Step 5. At gate level, on a fork.** The workflow builds the layout and runs every RTL test on its netlist, yours included.

```sh
gh repo fork NotCleo/JS-PE --remote --remote-name fork
git switch -c demo && git add -A && git commit -m "demo protocol" && git push fork demo
gh workflow run gds.yaml -R <you>/JS-PE --ref demo
```

- **Expected:** the job `gl_summary` is green. **Time:** about 2 h.
- **If it fails:** switch on Actions in the fork's settings first. The job `viewer` needs GitHub Pages; the others do not depend on it.

**Add your own kind of check.** Skeletons that run as they are: [verification/README.md](verification/README.md).

| New check | Copy | Put it in |
|---|---|---|
| bus model | a class of [models.py](../sw/tests/models.py) | `sw/tests/<name>_model.py` |
| RTL test | [test_trial_tdm.py](../test/test_trial_tdm.py) | `test/test_trial_<name>.py` |
| sigrok check | `sigrok_case` in the same file, helpers in [sigrok_hook.py](../test/sigrok_hook.py) | the RTL test |
| formal property | [fv_fifo.v](../formal/fv_fifo.v), [fifo.sby](../formal/fifo.sby) | `formal/fv_<block>.v` |

**Remove the example again:**

```sh
rm docs/spec/programs/demo.s docs/spec/programs/demo_design.md sw/tests/test_trial_demo.py test/test_trial_demo.py && git checkout -q test/Makefile
```

## 8. If you change the RTL

A new protocol does not need this. What stops being true when a file in `src/` changes:

- `make check` and the [freeze workflow](../.github/workflows/freeze.yaml) fail: they compare `src/` with the tag `rtl-freeze`.
- The [flexibility trial](../docs/protocols.md#8-flexibility-trial) ran on the frozen chip; its result does not carry over to another one.
- Every layout, timing and power number belongs to the old netlist.

Run again, cheapest first:

| Step | Command | Time |
|---|---|---|
| Lint, structure | `make lint`, `make struct` | seconds |
| Block tests, one or all | `make unit B=jspe_fifo`, `make unit-all` | seconds, minutes |
| Proofs, one block or all | `make formal B=arb T="prove cover"`, `make formal-all` | seconds, longer for all |
| System tests | `make test-par J=8` | 14 min in CI |
| Hardcaml port | change it the same way, then the [hardcaml workflow](../.github/workflows/hardcaml.yaml) | 9 min |
| Layout and gate level | the [gds workflow](../.github/workflows/gds.yaml) on a fork | about 2 h |
| Netlist against RTL, real delays | the [neteq](../.github/workflows/neteq.yaml) and [sdf](../.github/workflows/sdf.yaml) workflows, with your gds run as `GDS_RUN` in the file | 5 min, 3.5 h |

```sh
make lint
make struct
```

- **Expected:** `lint done` and `struct done`. **Time:** 5 s. **If it fails:** the first message names the file and line. Encodings change only in [isa.yaml](../docs/spec/isa.yaml), followed by `python3 sw/gen_isa.py`.

## 9. The board

**Not run on hardware: the chip has not been made.** The echo script below runs in CI against the simulator with a model of the board.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/01_concepts/demo_board_echo.dark.svg">
  <img alt="UART echo on the demo board: clock and reset, the host link on UART1 and the echo partner on UART0, with 8 numbered steps" src="../diagrams/01_concepts/demo_board_echo.light.svg">
</picture>

| Part | Value | Connects to |
|---|---|---|
| Tiny Tapeout demo board | RP2350, 3.3 V, with the Cleo chip | USB to the PC |
| PC | Python 3.11 or newer, `mpremote` (`pip install mpremote`) | USB |
| Your device | 3.3 V levels, common ground | the Pmod header of its pads |
| External parts | per protocol: [WIRING 5](../docs/wiring.md#5-external-parts-per-protocol) | between the header and the device |

1. **Firmware.** Hold BOOT, plug in the board, and copy the [Tiny Tapeout MicroPython file](https://github.com/TinyTapeout/tt-micropython-firmware/releases) to the drive that appears. This erases the files on the board. If it fails: use a USB cable that carries data.
2. **Switches.** All DIP switches off, no Pmod for the echo.
3. **Wiring.** None for the echo. For a device, follow its [schematic and wiring guide](../docs/wiring.md#9-schematics-and-wiring-guides). Three [SPICE plots](../docs/wiring.md#10-spice-plots) show whether the levels work out: I2C rise time, LED data at 5 V, Ethernet amplitude.
4. **Image.** Assemble for the clock you will drive.

   ```sh
   python3 sw/jspe_asm.py -D CLK_HZ=50000000 -D BAUD=500000 -D uart_rx.s:RXPIN=1 docs/spec/programs/uart_tx.s docs/spec/programs/uart_rx.s -o build/uart
   ```

   Expected: `16 words, 2 engines, 2 deadlines ok`.
5. **Copy and run.**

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
| Select Cleo | `tt.shuttle.tt_um_notcleo_jspe.enable()` |
| Hold reset | `tt.reset_project(True)` |
| Clock | `tt.clock_project_PWM(50_000_000)` |
| Exact link rate | `f = machine.freq()`, then `machine.freq(f, f)`: without it the UART is 4 % off at 50 MHz |
| Open the link | `link = jspe.Link(1, CLK, baudrate=CLK // 16, tx=Pin(20), rx=Pin(37), cts=Pin(38), flow=UART.CTS, rxbuf=4096)` |
| Release reset | `tt.reset_project(False)` |
| Load and start | `link.sync()`, `link.load("uart.bin")`: every word is read back |
| Talk | `link.send(engine, data)`, `link.recv(engine)`, `link.poll()` |

| Clock | Use for |
|---|---|
| 50 MHz | default |
| 48 MHz | most scripts in `host/examples`, USB low speed |
| 40 MHz | Ethernet |

Clock, reset, pin map, link operations and the points nobody has confirmed yet: [WIRING 7](../docs/wiring.md#7-the-demo-board).

**Without a board:** the [GDS Explorer](https://gds-explorer.tinytapeout.com/viewer?file=https%3A%2F%2Fnotcleo.github.io%2FJS-PE%2Ftinytapeout.oas&pdk=ihp-sg13cmos5l) simulates the drawn transistors in the browser.

- In *Circuit Monitor* set `ena` to 1, leave *Auto Clock* on and press play. Hold `rst_n` at 0 for a few clocks, then set it to 1.
- `uo_out` then shows 0x10: H_TX idles high, H_RDY is 0. No program is loaded, so the other pins stay quiet.
- It is slow, with 33 473 cells down to the transistor. Lower *Speed* if the page stops responding.

## 10. End-to-end demos

**(a) UART echo: simulator, RTL, board**

```sh
make scenario S=scenarios/uart_echo.yaml
make scenario S=scenarios/uart_echo.yaml BACKEND=rtl
python3 sw/jspe_asm.py -D CLK_HZ=50000000 -D BAUD=500000 -D uart_rx.s:RXPIN=1 docs/spec/programs/uart_tx.s docs/spec/programs/uart_rx.s -o build/uart
mpremote cp build/uart.bin host/jspe.py :
mpremote run host/examples/tt_demoboard/cleo_uart_echo.py
```

- **Expected:** `PASS uart_echo`, `PASS: PASS 1, ...`, `16 words, ...`, then the six lines of section 9. **Time:** 10 s without the board.

**(b) Cleo as an I2C sensor that stretches one chosen read.** The [scenario](../scenarios/i2c_sensor_stretch.yaml) reads the sensor four times; only read 3 sees the long clock.

```sh
make scenario S=scenarios/i2c_sensor_stretch.yaml
make scenario S=scenarios/i2c_sensor_stretch.yaml BACKEND=rtl
make scenario S=scenarios/i2c_sensor_stretch.yaml BACKEND=board
mpremote cp build/i2c_sensor_stretch.json build/i2c_sensor_stretch.bin host/jspe.py host/coldstart.py host/monitor.py host/measure.py host/scenario_board.py :
mpremote exec "import scenario_board; scenario_board.run('i2c_sensor_stretch.json')"
```

- **Expected:** `PASS i2c controller: 4 reads, SCL held low [0, 0, 3897, 0] clk longer`, then `PASS: PASS 1, ...`, then `board files build/i2c_sensor_stretch.json, ...`. **Time:** 6 s, 30 s, under 1 s.
- **On the board:** connect the driver under test to SCL `uio[6]` and SDA `uio[5]` with a 4.7 kΩ pull-up on each ([wiring](../docs/wiring.md#sensor-driver-bench-cleo-as-the-i2c-sensor)). The run ends INCOMPLETE, not PASS: the board cannot see the driver's side.
- **Another read or length:** the fault word in the file. Bits 11 to 8 are 3k - 1 for read k (up to 5), bits 7 to 0 the time in steps of 16 clocks ([fault_design.md](../docs/spec/programs/fault_design.md)).

**(c) One chip, reloaded from UART to SPI to I2C** without a reset or a power cycle, by the same `load()` the board uses.

```sh
python3 -m pytest -q sw/tests/test_usecases.py -k "controller_reload and order0"
make test-par M=test_usecases J=2
python3 sw/jspe_asm.py -D CLK_HZ=50000000 docs/spec/programs/spi_ctrl.s -o build/spi
python3 sw/jspe_asm.py docs/spec/programs/i2c_ctrl.s -o build/i2c
mpremote cp build/uart.bin build/spi.bin build/i2c.bin host/jspe.py :
```

- **Expected:** `1 passed`, `PASS: PASS 2, ...` (the RTL file also holds demo b), `18 words, ...`, `42 words, ...`. **Time:** 5 s, 31 s, under 1 s.
- **On the board:** open the link as in section 9, then call `link.load("uart.bin")`, `link.load("spi.bin")`, `link.load("i2c.bin")` when you need each one ([wiring](../docs/wiring.md#controller-in-a-system-uart-spi-and-i2c-devices)).

What these two show, and more uses: [APPLICATIONS](../docs/applications.md).

## 11. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `.venv is not active` | another environment, or a new terminal | `. .venv/bin/activate` in this clone |
| pytest stops at start-up on a foreign module | `PYTHONPATH` set by another toolchain | `unset PYTHONPATH` |
| `make check`: unknown revision `rtl-freeze` | tags not fetched | `git fetch --tags` |
| `matches no .equ` | the program has no such option | read the `.equ` lines at its top |
| deadline error from the assembler | the path is too long for the time you allow | fewer instructions, lower rate, or more memory slots |
| `rejected` from a scenario | two owners for a pad, engine or memory word | the message names both |
| simulator passes, RTL test fails | the RTL test sets something up differently | compare the two test files |
| `no reply c4` | wrong project, no clock, UART rate off, or switch 3 on | section 9, in order; `machine.freq(f, f)` |
| `image assembled for clk ... Hz` | the image was made for another clock | assemble with your `CLK_HZ` |
| `load read-back` | bytes damaged on H_RX | link rate; something else drives `ui_in[3]` |
| `notices [140]` | break or framing error on the link | open the UART before releasing reset |
| `notices [128]` or `[129]` | input FIFO of engine 0 or 1 ran over | send more slowly, use CTS |
| `partner got: b''` | switch or Pmod on `ui_in[1]`, or the load stopped early | all switches off; look at the line before |
| `AttributeError` at `tt.shuttle` | the firmware's project index does not list Cleo | newer firmware, once it does |
| an open-drain bus stays low | no pull-up | 4.7 kΩ to 3.3 V on each line |

## 12. Where everything is

| Looking for | Page |
|---|---|
| Every protocol: modes, rates, tests | [PROTOCOLS](../docs/protocols.md) |
| Pins, parts, schematics, the board | [WIRING](../docs/wiring.md) |
| How to read a waveform | [WAVEFORMS](../docs/waveforms.md), [gallery](https://notcleo.github.io/cleo-gallery/#waveforms) |
| How the chip works | [ARCHITECTURE](../docs/architecture.md), [ISA](../docs/isa.md) |
| Tools and host library | [SOFTWARE](../docs/software.md) |
| How it was checked | [VERIFICATION](../docs/verification.md) |
| Uses | [APPLICATIONS](../docs/applications.md) |
| Layout flow, area, timing, power | [IMPLEMENTATION](../docs/implementation.md), [AREA](../docs/area.md), [TIMING](../docs/timing.md), [POWER](../docs/power.md) |
| What it cannot do | [LIMITS](../docs/limits.md) |
| Why it is built this way | [DECISIONS](../docs/decisions.md) |
| All drawings | [DIAGRAMS](../diagrams/DIAGRAMS.md), [gallery](https://notcleo.github.io/cleo-gallery/) |
