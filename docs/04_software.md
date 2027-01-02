# Software

The tools around the chip: an assembler that checks timing, a simulator that is exact to the clock, a host library for the RP2350, and scripts for everything else.

- All of it is plain Python (MicroPython on the board) without a framework, so a protocol can be written and tested on a PC without the chip.
- Setup and a first run are in [template/](../template/README.md).

- [1. Overview](#1-overview)
- [2. Assembler](#2-assembler)
- [3. Simulator and lint](#3-simulator-and-lint)
- [4. ISA generator](#4-isa-generator)
- [5. Host library (`host/jspe.py`)](#5-host-library-hostjspepy)
- [6. Cold start and scenario runner](#6-cold-start-and-scenario-runner)
- [7. PIO model](#7-pio-model)
- [8. Trial kit](#8-trial-kit)
- [9. Hardcaml generator](#9-hardcaml-generator)
- [10. Every script](#10-every-script)
- [11. The chip in the browser](#11-the-chip-in-the-browser)

## 1. Overview

| Tool | Input | Output | Command |
|---|---|---|---|
| [Assembler](../sw/jspe_asm.py) | `.s` programs, `-D` options | `.bin` image, `.hex`, `.lst` with timing bounds | `python3 sw/jspe_asm.py <program>.s -o build/<name>` |
| [Task runner](../cleo.sh) | a task name and settings | the commands, their results, PASS or FAIL | `./cleo.sh list` |
| [Simulator (ISS)](../sw/jspe_iss.py) | an image and pad levels | pads, streams and events, clock by clock | used by `make swtest` and the scenarios |
| [Read-before-write lint](../sw/jspe_lint.py) | a running simulation | a warning or an error | `JSPE_LINT=error python3 -m pytest ...` |
| [ISA generator](../sw/gen_isa.py) | [isa.yaml](spec/isa.yaml) | encodings for assembler, simulator, RTL and proofs | `python3 sw/gen_isa.py --check` |
| [Host library](../host/jspe.py) | a `.bin` image, bytes to send | received bytes, events, errors | `Link.load()`, `send()`, `recv()` |
| [Scenario runner](../host/scenario.py) | one YAML file | PASS or FAIL per expectation | `make scenario S=scenarios/uart_echo.yaml` |
| [PIO model](../sw/pio_emu.py) | RP2350 PIO programs | pins, clock by clock | used by the PIO link tests |
| [Trial kit](../sw/trial/new_protocol.py) | a protocol name | program, design note and two tests to fill in | `python3 sw/trial/new_protocol.py --dry <name>` |
| [The chip in the browser](../simulator/README.md) | the RTL of `src/` | a static web page | `./cleo.sh sim` |
| [Hardcaml generator](../src_hardcaml/README.md) | the OCaml port | Verilog, one file per module | `dune exec bin/generate.exe -- -o build all` |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/05_software/s01_toolchain.dark.svg">
  <img alt="Toolchain: a program and its options go through the assembler and its bound check into an image, used by the simulator, the RTL test and the loader" src="../diagrams/05_software/s01_toolchain.light.svg">
</picture>

*The toolchain. A path that can miss its deadline stops the build; the lint runs inside the simulator (sections 2 and 3).*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/05_software/s02_host_stack.dark.svg">
  <img alt="Host stack: PC tools, the RP2350 with script, layer module and jspe.py, the 3-pin host link, Cleo's engines and pins, and the device" src="../diagrams/05_software/s02_host_stack.light.svg">
</picture>

*The host stack. The RP2350 loads the image and moves bytes; the engines run the protocol (section 5).*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/05_software/s03_new_protocol.dark.svg">
  <img alt="New protocol: template, your files, assembler, simulator test, RTL test, make check, gate level, demo board, with the way back after a failure" src="../diagrams/05_software/s03_new_protocol.light.svg">
</picture>

*A new protocol, from the template to the board (section 8).*

The steps as tables: [diagrams/README.md](../diagrams/README.md#steps-of-the-numbered-diagrams).

## 2. Assembler

- Purpose: turns programs into a load image and proves that each `.deadline` is met.
- It walks every path from one guard to the next with the slowest memory timing of the chosen slot map; a path that can be late is an error, not a warning.
- Input: one or more `.s` files. `-D NAME=value` changes an `.equ` in every file, `-D file.s:NAME=value` in one file; `--mem 128` checks against the flip-flop memory.
- Output: `<name>.bin` for the loader, `<name>.hex` for simulation, `<name>.lst` with the bound of each guarded instruction.
- Language: [instruction set](03_isa.md#7-assembler). Building an image from several programs: [protocols](07_protocols.md#5-building-an-image).

```sh
mkdir -p build && python3 sw/jspe_asm.py -D CLK_HZ=50000000 docs/spec/programs/uart_tx.s -o build/uart_tx   # 8 words, one engine, its deadline ok
```

## 3. Simulator and lint

- The ISS models the whole chip: four engines, memory slots, FIFOs, pins, host link and the Ethernet receiver. One `step()` is one clock.
- It was written from the specification before the RTL; every RTL test compares all 24 output pad bits with it in every clock.
- The lint reports a program that reads a register, the shifter or the LFSR before anything wrote it: the chip does not reset those, so such a program could work in simulation only. `JSPE_LINT=error` turns the report into a failure.

```sh
make swtest        # assembler and simulator tests, without the slow ones
make swtest-all    # all of them
```

## 4. ISA generator

- `isa.yaml` is the only place where an encoding is written down.
- `gen_isa.py` makes [sw/isa_def.py](../sw/isa_def.py) (assembler and ISS), [src/jspe_isa.vh](../src/jspe_isa.vh) (RTL) and the header of the proofs.
- `--check` fails in CI when one of them is stale, or when two instructions overlap.
- [scripts/isa_card.py](../scripts/isa_card.py) makes the tables of [instruction set section 12](03_isa.md#12-every-encoding) and the [reference card](03_isa_card.pdf) from the same file.

## 5. Host library (`host/jspe.py`)

| Call | Does |
|---|---|
| `Link(uart_id, clk_hz, B=16, **uart_kw)` | open the link UART (pass `flow=UART.CTS`, `cts=Pin(38)`, a large `rxbuf`) |
| `Link(None, clk_hz, 16, pio=dict(sm=0))` | PIO link instead of the UART |
| `set_rate(B)` | `LINK` register, host baud change, `SYNC` (3 tries) |
| `connect(clk_hz, uart_kw, pio, reset)` | PIO link at B = 4, else `reset()` and the hardware UART at B = 16 |
| `forward(out, ms)` | pass raw chip bytes to `out` (USB CDC); the PC decodes them with `jspe.Parser` |
| `sync()` | `SYNC`, check ID 0x4A10 |
| `rdreg(r)`, `wrreg(r, v)` | host registers |
| `rdmem(a, n)`, `wrmem(a, words)` | memory, 1 to 256 words from address 0 to 511; anything else is a `ValueError` |
| `load(path, keep=False, run=True)` | load an image with read-back and start its engines; `run=False` leaves them stopped |
| `start(e, ...)`, `stop(e, ...)` | run or stop engines; a stopped program goes on where it was |
| `remove(e, ...)` | take programs off the pins and reset their engines, the others run on |
| `send(e, data)` | select stream e and send data |
| `recv(e)` | stream bytes received from engine e so far |
| `poll()` | parse incoming bytes into per-engine streams, `events` (engine, code, position) and `notes` (0x100 = PIO ring overrun: resync) |

- `Link`: set the UART clock first when clk is not 48 MHz ([architecture 10.1](02_architecture.md#101-physical-layer)).
- `Link(None, ...)` uses state machines sm and sm + 1, one DMA channel and GPIO base 16. Command bytes never wait for H_RDY, data bytes do.
- `load()` checks the whole `.bin` and its CLK, stops all engines and takes the program before it off the pins.
- Its `uio` pads are released, and its `uo_out` pads are held at their idle level. Then the file is replayed: RST, REG, MEM and read-back, EXEC, RUN.
- The UART's CTS is off during `load()`, so a reload works while a stream is full. Data queued before it must drain within 200 ms, else it is an error.
- With `keep=True`, engines that the image does not name run on with their pads: [what is safe then and what is not](08_demo_hotswap.md#2-what-is-safe-while-other-engines-run).
- `send()` sends `SEL e` twice, so that H_RDY shows stream e. Bytes 0x1B are escaped.
- On the hardware UART, CTS also holds the `SEL` back while the stream selected before is full: call `op_noflow(e)` first.

- The PIO link was checked without hardware only.
- `host/jspe.py` itself runs on a PIO model (`sw/pio_emu.py`) clocked with the ISS ([sw/tests/test_pio_link.py](../sw/tests/test_pio_link.py)), and one case runs on the RTL (`test_pio_link_b4`).
- The model is checked against two independent references (scripts, not CI): the pico-examples `uart_tx`/`uart_rx` programs reproduce their documented timing on it, and our TX (forced bytes) equals the pico TX waveform cycle for cycle (`scripts/pio_check_pico.py`).
- Our programs give the same waveform, instruction trace and RX FIFO on rp2040-pio-emulator, cycle for cycle (`scripts/pio_check_xemu.py`).
- Bench checks still open: link pins above GPIO31 (`gpio_base`) in MicroPython, USB CDC rate, on-board parse rate.

- Each example in [host/examples/](../host/examples) enables the project with the TT SDK (`tt.shuttle.tt_um_notcleo_jspe.enable()`) and drives `clk` with `tt.clock_project_PWM()`.
- The clock is 48 MHz, 40 MHz for Ethernet, and 50 MHz in `tt_demoboard/cleo_uart_echo.py`.
- It holds reset while the link UART comes up, then calls `sync()` and `load()` and streams data.
- The RP2350 itself is the bus partner (PIO UART/SPI, `SoftI2C`, GPIO capture), so no external device is needed (D008).

Each protocol family has a module next to `host/jspe.py` with its command streams and reply parsers:

| Script | Does |
|---|---|
| [canfd.py](../host/canfd.py) | decodes CAN FD frames received by the listen-only CAN program |
| [coldstart.py](../host/coldstart.py) | board cold start in a safe pin order |
| [debug.py](../host/debug.py) | JTAG and SWD command streams, TAP walks, memory access |
| [eth.py](../host/eth.py) | Ethernet: link codes, autonegotiation words, frames, MDIO, receive ring |
| [bridge.py](../host/examples/bridge.py) | UART to SPI and I2C to UART bridge demo |
| [can.py](../host/examples/can.py) | CAN demo, one frame each way |
| [eth_arp.py](../host/examples/eth_arp.py) | 10BASE-T demo: sends an ARP request, reads a frame back |
| [i2c.py](../host/examples/i2c.py) | I2C target demo with the RP2350 as controller |
| [manchester.py](../host/examples/manchester.py) | Manchester demo, TX to RX |
| [spi.py](../host/examples/spi.py) | SPI demo, controller to target |
| [cleo_uart_echo.py](../host/examples/tt_demoboard/cleo_uart_echo.py) | UART echo on the demo board, the first script to try |
| [uart.py](../host/examples/uart.py) | UART demo at 1 Mbaud with a PIO partner |
| [usb_hid.py](../host/examples/usb_hid.py) | USB low-speed HID keyboard demo |
| [ws2812.py](../host/examples/ws2812.py) | WS2812 LED demo |
| [extras_layers.py](../host/extras_layers.py) | 1-Wire, DHT22, LEDs, IR, servo, DALI, CEC, SENT, Wiegand, I2S command streams and parsers |
| [f11_layers.py](../host/f11_layers.py) | HX711, TM1637, S/PDIF, SSI, BiSS-C, PROFIBUS, SWIM, SD card, J1850 and more |
| [f12_layers.py](../host/f12_layers.py) | IRIG-B, PSI5, S.BUS, SpaceWire, quad SPI, ARP and UDP, Differential Manchester, LTC |
| [fault.py](../host/fault.py) | arms faults and runs seeded fault campaigns |
| [i2c_layers.py](../host/i2c_layers.py) | I2C step streams, PEC, EEPROM and register-map helpers |
| [jspe.py](../host/jspe.py) | the host library: link, loader with read-back, streams, events |
| [measure.py](../host/measure.py) | decoders for the pulse meter and the frequency counter |
| [monitor.py](../host/monitor.py) | decoders for the bus monitor programs |
| [ps2.py](../host/ps2.py) | PS/2 keyboard and mouse personalities |
| [scenario.py](../host/scenario.py) | scenario runner: YAML to conflict check to backend to PASS / FAIL |
| [scenario_board.py](../host/scenario_board.py) | scenario runner on the board, MicroPython; not run on hardware |
| [spi_layers.py](../host/spi_layers.py) | SPI transfer streams, flash, Microwire, daisy chain |
| [trial_layers.py](../host/trial_layers.py) | the five trial protocols |
| [uart_layers.py](../host/uart_layers.py) | RS-485, LIN, DMX512, Modbus, SDI-12, MIDI, ISO 7816 streams |

## 6. Cold start and scenario runner

Cold start (board power-up to RUN; [scenario_design.md](spec/scenario_design.md), D226; calls from tt-micropython-firmware @15ba5ce, [host/coldstart.py](../host/coldstart.py), not run on hardware):

1. config.ini `[DEFAULT] mode = ASIC_MANUAL_INPUTS` and a `[tt_um_notcleo_jspe]` section with the same mode and `start_in_reset = yes`.
   - The firmware's default `ASIC_RP_CONTROL` turns every `ui_in` into an RP2350 output at boot (`begin_asiconboard`), which fights any Pmod that drives `ui_in`.
   - All `ui_in` DIP switches off.
2. `tt.shuttle.tt_um_notcleo_jspe.enable()`, `tt.reset_project(True)`, `tt.pins.project_clk_driven_by_RP2(True)`, `tt.clock_project_PWM(clk_hz)`, then `machine.freq(f, f)` with `f = machine.freq()`, so that the link UART is exact at every clk ([architecture 10.1](02_architecture.md#101-physical-layer)).
3. Every chip-facing pin: `.pull = None` (the firmware default is `PULL_DOWN`), `tt.uio_oe_pico.value = 0`.
4. Still in reset, only `ui_in3` (H_RX, driven high) and the scenario's `gpio.rp` pins become push-pull outputs.
   - Each is read first and must be low. High means that a DIP switch or a Pmod drives it, and the runner aborts.
   - On an RP2350 A2 a floating input can read high (erratum E9), and the internal pull-down does not help.
   - With such a chip each of these pins needs an external pull-down of at most 8.2 kΩ. This has not been tried on a board.
   - `gpio.pmod` pins and everything else stay inputs without pulls. Then `tt.reset_project(False)`: `uio` high-Z, `uo_out` 0, engines stopped, and no break on H_RX.
5. `SYNC`, check the ID, `load()` the `.bin` ([architecture 10.6](02_architecture.md#106-load-image-and-procedure)), stimulus; at the end `STOP`, `RST`, `tt.reset_project(True)`, and the `gpio.rp` pins back to inputs.

While engines run: `RDMEM` of at most 4 / 11 / 23 words at B = 16 / 8 / 4 (D088), one reply operation at a time (a new one replaces the old, D085), and none at all while a bus with a turnaround deadline is active (USB, usb_ls_design.md §4).

Scenario runner ([host/scenario.py](../host/scenario.py), [scenarios/](../scenarios/README.md)):

- One YAML file names the programs and their `-D` options, the engines, and the pins that the RP2350 or a Pmod drives.
- It also has the stimulus: host writes, faults or partner devices.
- It lists the expected streams, events, pad waveforms and partner verdicts, with tolerances.
- The runner rejects conflicts before it loads anything: an engine, pad or memory region claimed twice, or a chip-driven pad also driven from outside.
- It also rejects link pads, slot maps that disagree, a second LFSR user without `lfsr_share`, and a different `CLK_HZ`.
- `make scenario S=scenarios/uart_echo.yaml` runs it on the ISS. `BACKEND=rtl` runs it on the RTL, in lockstep with the ISS.
- `BACKEND=board` writes a JSON plan and the `.bin` for [host/scenario_board.py](../host/scenario_board.py), which has not run on hardware.
- On the board, pad and partner-model checks are reported as SKIP, and other partners become steps for the operator. Such a run ends as INCOMPLETE.
- Output: one PASS/FAIL line per expectation, then the verdict; exit code 0 / 1, 2 = rejected.

## 7. PIO model

- `sw/pio_emu.py` steps one RP2350 PIO state machine clock by clock. It runs the fast host link (4 clocks per bit) against the simulator, because the board's hardware UART cannot reach that rate.
- It was checked against the pico-examples UART programs and against an independent emulator.
- The link itself has not run on hardware ([design](spec/pio_link_design.md)).

## 8. Trial kit

- `new_protocol.py --dry <name>` copies [sw/trial/template](../sw/trial/template) into place: a working 8N1 transmitter as the program, a design note, an ISS test and an RTL test.
- The flexibility trial started every drawn protocol this way ([rules and results](06_flexibility_trial.md)). [The guide](../template/README.md#6-write-your-own-protocol) goes through it step by step.

## 9. Hardcaml generator

[src_hardcaml/](../src_hardcaml/README.md) prints the Verilog of the port, for the SRAM or the flip-flop memory. It is a second description of the same chip, proven equal to `src/`.

```sh
cd src_hardcaml && dune build
dune exec bin/generate.exe -- -o build all
```

## 10. Every script

| Script | Does |
|---|---|
| [cleo.sh](../cleo.sh) | one entry point for every task: runs the make targets and scripts, shows what to expect and a result |
| [ai_tokens.py](../scripts/ai_tokens.py) | tokens and sessions per model from the local session logs, totals only; writes the token table in 20_ai_usage.md |
| [ai_usage.py](../scripts/ai_usage.py) | tokens per project stage from the local session logs (source of the early days in ai_tokens.py) |
| [area.py](../scripts/area.py) | cell count and area per module with yosys (`make area`) |
| [claude_logs.py](../scripts/claude_logs.py) | finds the session logs of this project from its git worktrees, for ai_tokens.py and prompt_list.py |
| [cov_summary.py](../scripts/cov_summary.py) | merges Verilator coverage files into points hit per RTL module (`make cov`) |
| [cyc_doc.py](../scripts/cyc_doc.py) | writes the cycle tables of 15_timing.md from the CSV files in docs/scenarios (`cycles.py doc`) |
| [cyc_measures.py](../scripts/cyc_measures.py) | what is measured in each scenario: functions over a recording |
| [cycles.py](../scripts/cycles.py) | cycle counts per scenario on the ISS: record, measure, doc |
| [doc_lint.py](../scripts/doc_lint.py) | checks the docs: every relative link, cited paths and runs, counts against their sources, punctuation, the file tree; no merge conflict marker in any tracked text file |
| [equiv.py](../scripts/equiv.py) | sequential equivalence of `src/` at a tag against the working tree (`make equiv`) |
| [files_index.py](../scripts/files_index.py) | writes and checks the file index in files/README.md and the sizes in the folder guides |
| [formal_prog.py](../scripts/formal_prog.py) | program words of the proof of uart_tx.s, from the assembler |
| [formal_summary.py](../scripts/formal_summary.py) | per-property result of a SymbiYosys run, into formal/RESULTS.md (`make formal`) |
| [fresh_clone_check.sh](../scripts/fresh_clone_check.sh) | clones the repository, runs `make check` and the quick commands of the guide; `--remote [branch]` also reads the state of every workflow |
| [full_summary.py](../scripts/full_summary.py) | test counts for the full.yaml workflow |
| [gds_file.py](../scripts/gds_file.py) | reads single files out of a GDS run artifact by HTTP range request |
| [gl_all.py](../scripts/gl_all.py) | runs every system test at gate level, several at a time (`make gl-all`) |
| [gl_netlist.py](../scripts/gl_netlist.py) | fetches the netlist of a GDS run by range request (`make gl-fetch`) |
| [diagrams/hotswap.py](../scripts/diagrams/hotswap.py) | draws the timeline of the hot-swap demo from a run on the simulator |
| [hardcaml_equiv.sh](../scripts/hardcaml_equiv.sh) | proves the Hardcaml port equal to `src/`, module by module, for both memory builds |
| [hardcaml_sim.sh](../scripts/hardcaml_sim.sh) | runs the Hardcaml port in Cyclesim on recorded system tests and compares its pads with the ISS |
| [ir_drop.sh](../scripts/ir_drop.sh), [ir_drop.tcl](../scripts/ir_drop.tcl) | IR drop of a layout run with OpenROAD, three ways to feed the tile (`make ir-drop`) |
| [ir_table.py](../scripts/ir_table.py) | table of the IR drop; fails if the flow's own figures do not come back or a net drops over 5 % |
| [isa_card.py](../scripts/isa_card.py) | writes the encoding tables of 03_isa.md, docs/03_isa_card.pdf and the formats figure from isa.yaml |
| [fit.py](../scripts/fit.py) | says whether a list of programs fits on the chip together, and why not (`./cleo.sh fit`, [budgets](09_budgets.md)) |
| [layout_map.py](../scripts/layout_map.py) | draws the labelled layout from the final DEF |
| [margin.py](../scripts/margin.py) | timing margin sweeps on the ISS; writes the margin section of 10_verification.md and its plots (`make margin`) |
| [mdblock.py](../scripts/mdblock.py) | helper of the generators: replaces the text between two markers in a document; breaks long table cells |
| [mutate.py](../scripts/mutate.py) | plants the RTL mutants of a block and checks that its proofs fail (`make mutate`) |
| [x_sat.sh](../scripts/x_sat.sh), [x_rec.py](../scripts/x_rec.py), [x_sat.py](../scripts/x_sat.py) | whether a pad of the netlist depends on the unknown power-up bits (`make x-sat`) |
| [neteq.py](../scripts/neteq.py) | proves the post-route netlist equal to the RTL (neteq.yaml) |
| [pio_check_pico.py](../scripts/pio_check_pico.py) | checks the PIO model against the pico-examples UART programs; needs network once, not in CI |
| [pio_check_xemu.py](../scripts/pio_check_xemu.py) | checks the PIO model against rp2040-pio-emulator; not in CI |
| [power.tcl](../scripts/power.tcl) | OpenSTA power report of one corner |
| [power_scn.py](../scripts/power_scn.py) | power per scenario: records the stimulus, groups the scenarios, replays them, makes the table |
| [power_sta.sh](../scripts/power_sta.sh) | OpenSTA power at three corners from one activity file |
| [power_table.py](../scripts/power_table.py) | table of the power reports; fails if the run without activity differs from the flow's own figure |
| [budgets.py](../scripts/budgets.py) | writes and checks the tables of [09_budgets.md](09_budgets.md) and the pair file (`./cleo.sh budgets`) |
| [page_numbers.py](../scripts/page_numbers.py) | writes [numbers.json](numbers.json) and every count and figure on the pages (`./cleo.sh refresh-docs`) |
| [program_tests.py](../scripts/program_tests.py) | finds the tests and the proof blocks of a program in the tables of 07_protocols.md, for cleo.sh |
| [program_sizes.py](../scripts/program_sizes.py) | writes and checks the table of program sizes and load times in [docs/spec/programs/](spec/programs/README.md) |
| [pwr_calls.py](../scripts/pwr_calls.py) | traffic for the power workloads that needs longer streams than the tests have |
| [pwr_doc.py](../scripts/pwr_doc.py) | writes the "Per scenario" part of 17_power.md |
| [pwr_rec.py](../scripts/pwr_rec.py) | pytest plugin: records the stimulus of the power workloads through the host link |
| [rename_docs.py](../scripts/rename_docs.py) | renames pages of docs/ and rewrites every link, path and mention of them |
| [repo_tree.py](../scripts/repo_tree.py) | writes the folder tree of README.md and checks that every top-level folder is in it |
| [scn_calls.py](../scripts/scn_calls.py) | scenario runs that no ready-made test covers |
| [scn_load.py](../scripts/scn_load.py) | loads every scenario image through the host-link model and counts the clocks; `check` finds two CRC users, code in the data region, open drain on `uo_out` and mixed clocks |
| [scn_rec.py](../scripts/scn_rec.py) | pytest plugin: records the ISS of every test chip that boots a wanted image |
| [scn_wave.py](../scripts/scn_wave.py) | measures times between edges in one recording |
| [sdf_log.py](../scripts/sdf_log.py) | shortens the log of an SDF run and fails on timing violations (`make sdf`) |
| [sdf_prep.py](../scripts/sdf_prep.py) | splits the SDF file for Icarus and generates the setup, hold and width checks |
| [sigrok_run.py](../scripts/sigrok_run.py) | decodes recorded pads with sigrok-cli; writes the sigrok section of 10_verification.md (`make sigrok`) |
| [test_summary.py](../scripts/test_summary.py) | short pass / fail summary of a cocotb run |
| [tutorial_check.py](../scripts/tutorial_check.py) | runs the [ISA tutorial](03_isa.md#14-write-your-own-program) and the [first program](../template/README.md#first-program-in-15-minutes) as printed and compares the output |
| [usbip_cleo.py](../scripts/usbip_cleo.py) | USB/IP server that exports the USB device program running in the simulator |
| [vcd_window.py](../scripts/vcd_window.py) | cuts a time window out of a VCD file |

### Simulator, assembler and trial kit

| Script | Does |
|---|---|
| [gen_isa.py](../sw/gen_isa.py) | turns isa.yaml into the assembler tables, the RTL header and the formal header; `--check` fails if one is stale |
| [isa_def.py](../sw/isa_def.py) | generated encoding tables for the assembler and the ISS |
| [jspe_asm.py](../sw/jspe_asm.py) | assembler with the static arming bound |
| [jspe_iss.py](../sw/jspe_iss.py) | cycle-accurate instruction-set simulator, one step per clock |
| [jspe_lint.py](../sw/jspe_lint.py) | read-before-write lint, run inside the ISS |
| [pio_emu.py](../sw/pio_emu.py) | cycle-stepped model of one RP2350 PIO state machine |
| [draw.py](../sw/trial/draw.py) | turns the public beacon value into the five drawn trial protocols |
| [new_protocol.py](../sw/trial/new_protocol.py) | makes the work folder of a new protocol from the template |

### Test helpers

The test files themselves are listed in [test/README.md](../test/README.md).

| Script | Does |
|---|---|
| [real_rate_rtl.py](../test/real_rate_rtl.py) | EM4100 and Qi once each at their real bit rate on the RTL (`make real-rate`) |
| [cyclesim_rec.py](../test/cyclesim_rec.py) | records the inputs of a system test and the pads of the ISS for the Hardcaml simulation |
| [cycles_rtl.py](../test/cycles_rtl.py) | cycle counts of five scenarios on the RTL, compared with the ISS (`make cycles-rtl`) |
| [interop_arp_rtl.py](../test/interop_arp_rtl.py) | Linux ARP and `ping` over a TAP device against the 10BASE-T RTL |
| [long_echo_rtl.py](../test/long_echo_rtl.py) | 100 KB through an echo program at each link rate, in Verilator (`make long-echo`) |
| [edge_delay.py](../test/edge_delay.py) | delays input edges at random by one clock (`make edge-delay`) |
| [interop_openocd.py](../test/interop_openocd.py) | OpenOCD against the JTAG and SWD RTL |
| [interop_usbip.py](../test/interop_usbip.py) | Linux USB/IP against the USB device program on the ISS |
| [interop_usbip_rtl.py](../test/interop_usbip_rtl.py) | the same against the RTL |
| [power_gl.py](../test/power_gl.py) | gate-level workloads of the power run |
| [power_replay.py](../test/power_replay.py) | replays recorded stimulus on the netlist for the power table |
| [sigrok_hook.py](../test/sigrok_hook.py) | records pads during RTL tests for sigrok |

| [run_micropython.py](../sw/tests/run_micropython.py) | runs the board's files under MicroPython against the simulator (`make micropython`) |

### Drawing the diagrams

`python3 diagrams/gen/run.py` draws all of them again and writes [diagrams/README.md](../diagrams/README.md). To make your own, start from [diagrams/template/](../diagrams/template/README.md).

| Script | Does |
|---|---|
| [apps.py](../diagrams/gen/apps.py) | application diagrams |
| [arch.py](../diagrams/gen/arch.py) | architecture diagram |
| [boards.py](../diagrams/gen/boards.py) | demo board echo and Ethernet Pmod |
| [build.py](../diagrams/gen/build.py) | saves one drawing in both themes and records its steps for the README |
| [check.py](../diagrams/gen/check.py) | checks badges, steps, pins and folder tables; `--regen` compares with a fresh build |
| [concepts.py](../diagrams/gen/concepts.py) | concept diagrams |
| [dg.py](../diagrams/gen/dg.py) | drawing library: blocks, arrows, badges, themes |
| [ethernet.py](../diagrams/gen/ethernet.py) | 10BASE-T diagram |
| [external.py](../diagrams/gen/external.py) | writes the schematics, wiring guides and their list; checks pins against 18_wiring.md |
| [frame.py](../diagrams/gen/frame.py) | page frame, legend and step list |
| [package.py](../diagrams/gen/package.py) | makes PNG copies for the website |
| [parts.py](../diagrams/gen/parts.py) | external parts per protocol, the one source of the parts table, schematics and wiring guides |
| [pinout.py](../diagrams/gen/pinout.py) | Pmod header pin picture |
| [protocols.py](../diagrams/gen/protocols.py) | protocol diagrams |
| [readme.py](../diagrams/gen/readme.py) | writes diagrams/README.md: folder tables, program index, steps |
| [run.py](../diagrams/gen/run.py) | builds every diagram |
| [runs.py](../diagrams/gen/runs.py) | CI run ids the diagrams cite |
| [schematics.py](../diagrams/gen/schematics.py) | external circuits |
| [software.py](../diagrams/gen/software.py) | software diagrams |
| [spice.py](../diagrams/gen/spice.py) | writes the LTspice and ngspice files of the external circuits, runs and checks them |
| [spice_circuits.py](../diagrams/gen/spice_circuits.py) | the circuits: parts, calculated values, limits, reasons |
| [spice_plot.py](../diagrams/gen/spice_plot.py) | their plots |
| [spice_text.py](../diagrams/gen/spice_text.py) | their tables in docs/18_wiring.md |
| [verif.py](../diagrams/gen/verif.py) | verification diagrams |
| [wiring.py](../diagrams/gen/wiring.py) | wiring guides on the demo board |

## 11. The chip in the browser

[notcleo.github.io/cleo/sim](https://notcleo.github.io/cleo/sim/) runs the chip's own Verilog in the reader's browser. Nothing has to be installed.

- `src/` is compiled unchanged with Verilator and Emscripten to WebAssembly. Only the SRAM macro is replaced, by a RAM model with the same ports.
- The page shows the simulated time and its speed against real time, because a simulation is much slower than the chip.
- Programs are loaded as on the real board: [host/jspe.py](../host/jspe.py) itself runs in the page, and its bytes go over the chip's host link.
- The first use of the editor loads Python for the browser ([Pyodide](https://pyodide.org/), about 7 MB) from the same site. Nothing leaves the browser.
- It is a simulation of the RTL: no gate delays, no analogue levels, no unknown values after power-up.
- Needs Chrome 85, Firefox 114 or Safari 15, or later. An older browser gets a message that says so.

| What works | How |
|---|---|
| Board: 8 switches, 8 LEDs with a 7-segment display, level and direction of the 8 `uio` pins | click a switch, or Tab and Space; point at a pin to read its level and its wire |
| Run, pause, one clock, 1 000 clocks, to the next pin change | the buttons above the board; `Clock step` and `Reset` are on the board |
| Clock from 10 kHz to 50 MHz | `Clock`; a program keeps its clock counts, so its times change, and the page says so |
| UART terminal on `ui7` and `uo0` | example `UART echo`; type a line |
| I2C temperature sensor (LM75) on `uio5` and `uio6` | example `I2C temperature sensor`; move the slider, or disconnect the sensor |
| SPI flash, 64 KB, on `uio0` to `uio3` | example `SPI flash`; each line from the terminal is written to a page and read back |
| PS/2 keyboard on `uio5` and `uio6` | example `PS/2 keyboard`; click keys, or Tab to it and type; Caps Lock sends bytes to the keyboard |
| A second Cleo on the same `uio` wires | example `Two Cleos on one I2C bus`: it plays the temperature sensor with [i2c_regs.s](spec/programs/i2c_regs.s); two chips run at about half the speed |
| Put any of these parts beside your own program, and pull-ups on any `uio` pin | `Add` under the parts; `Pull-up resistors` under the board |
| Editor: every program of [docs/spec/programs/](spec/programs/README.md), the template, or a file of your own | `Add a program`; the text is checked while you write |
| See whether it fits beside the programs that run: engine, words, pins, each `.deadline` with its worst case | the right side of the editor, made by the assembler and [fit.py](09_budgets.md) |
| Load, start, stop, replace and remove one program while the others run ([hot swap](08_demo_hotswap.md)) | the buttons of each engine; example `Swap a program while others run` |
| Talk to a program as its host | `Bytes between the host and a program`, as hex or text |
| Live waveforms of any pins: zoom, two cursors with time, clocks and frequency between them, jump to the next change | the buttons, the mouse, or the keys: arrows, `+`, `-`, `A`, `B`, `N`, `P`, `Home` |
| Decoders for UART, I2C, SPI, PS/2 and WS2812 | `Lines and decoders` under the waveforms |
| Save the recording as VCD, all of it or the part between the cursors | `Save VCD`; GTKWave, Surfer and PulseView open it |
| A faster mode | `faster, without waveforms`: no recording, and the board is drawn 5 times a second |
| Replay a test that was recorded in Icarus, compare every pad | the link `Compare it with Icarus`; choose the test, or a planted error, then Run |

Evidence: [verification, section 2](10_verification.md#2-methods). Source, build and tests: [simulator/](../simulator/README.md).
