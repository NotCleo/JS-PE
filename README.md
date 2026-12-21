![](../../workflows/gds/badge.svg) ![](../../workflows/docs/badge.svg) ![](../../workflows/test/badge.svg) ![](../../workflows/verify/badge.svg) ![](../../workflows/fpga/badge.svg)

# Cleo: a programmable protocol emulator ASIC

## 1. Summary

- **A protocol is a program, not a block.** Cleo is a Tiny Tapeout chip (IHP SG13 130 nm, 8x4 tiles, rated 50 MHz). Four engines each hold one `guard : operation` instruction and act in the clock its event arrives, so a pin edge becomes a pin change 3–4 clocks later.
- **It runs protocols nobody designed in.** 131 program rows in 16 families, from UART, SPI and I2C to CAN, USB low speed and 10BASE-T. After the RTL was frozen, five protocols were drawn at random, and 4 of the 5 passed on the unchanged chip.
- **Signed off as a hand-off would be.** Setup and hold are met in all three corners, and DRC, LVS, antenna and the TT precheck are clean. All 191 system tests pass on the post-layout netlist, and the netlist is proven equivalent to the RTL. The frozen RTL has run on an Arty S7-25 FPGA board. There is no silicon yet.

![Cleo's layout in the Tiny Tapeout GDS viewer](docs/images/floorplan.jpeg)

*Cleo's layout in the Tiny Tapeout GDS viewer, in its colours: the 512 x 16 SRAM is at bottom left, logic in the middle and fill cells on the right. GDS of run [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) (`src/` = tag `rtl-freeze`). The final run [50610213595](https://github.com/NotCleo/JS-PE/actions/runs/50610213595) on 50c9b86 has the same `src/` and the same sign-off numbers.*

[Open the layout in 3D: Tiny Tapeout GDS viewer](https://gds-viewer.tinytapeout.com/?pdk=ihp-sg13cmos5l&model=https%3A%2F%2Fnotcleo.github.io%2FJS-PE%2Ftinytapeout.oas)

**Diagram gallery: https://notcleo.github.io/cleo-gallery/**: 60 numbered flow diagrams, plus a [highlights video](https://notcleo.github.io/cleo-gallery/video/cleo_diagrams.mp4) of 15 of them (150 s). The same diagrams are in [diagrams/](diagrams/DIAGRAMS.md), with the steps of each diagram as a table.

Counts as of `f3e8061` (main, 2026-12-20; `src/` is the same as in 7d1918a), all passing: 4 062 assembler and simulator tests, 232 formal properties and 329 covers in [verify run 50590445578](https://github.com/NotCleo/JS-PE/actions/runs/50590445578); 191 system tests at RTL (15 of them trial tests) and 65 block tests in [test run 50590445576](https://github.com/NotCleo/JS-PE/actions/runs/50590445576); gate level 191/191 ([gds run 50574104214](https://github.com/NotCleo/JS-PE/actions/runs/50574104214), 7d1918a). Any other count below belongs to the older run named with it.

The long version is the [write-up](docs/WRITEUP.md). Everything not claimed is listed in [LIMITS](docs/LIMITS.md).

## 2. The challenge

From the [Jane Street post](https://blog.janestreet.com/protocol-emulator-asic-competition/) and the [Tiny Tapeout competition page](https://tinytapeout.com/competitions/jane-street-tt-protocol-emulator/):

1. Build an open-source, reprogrammable protocol-emulator ASIC on IHP 130 nm through Tiny Tapeout, in at most 8x4 tiles. UART, SPI and I2C come first; low-speed USB and 10 Mbit Ethernet are stretch goals. AI tools are allowed if the write-up describes how they were used.
2. Deliver a public repository with RTL, tests, a passing GDS and precheck, architecture and ISA documents, an assembler with example programs for each protocol, and a verification write-up. Gate-level simulation is strongly recommended.
3. The judging has no fixed weights, but flexibility comes first: "can the chip be reprogrammed to support protocols it wasn't designed for?" Then come the protocols shown, unique capabilities, and the design and verification approach. The write-up is "weighed heavily", including how easy it is to read.

## 3. README map

| Section | What it covers |
|---|---|
| [4. Deliverables](#4-deliverables) | sign-off tables with run links, what is handed over and where, how to try it on the demo board or an FPGA, extra hardware, the Hardcaml copy, repository map |
| [5. Architecture and ISA](#5-architecture-and-isa) | block diagram, RTL files, ISA reference card, design choices, strengths and limits, flexibility after the freeze, cycle counts |
| [6. Verification and sign-off](#6-verification-and-sign-off) | every method with its tool, what it proves and its result; what each method catches that the others miss |
| [7. Protocols](#7-protocols) | how a protocol runs, every family with its programs, application diagrams, pins, writing your own protocol |
| [8. AI usage](#8-ai-usage) | stages and models, where the AI went wrong, tools used, what we changed after the AI's first version |
| [9. Reproduce, licence and credits](#9-reproduce-licence-and-credits) | commands for a fresh clone, demo-board steps, licence, credits, [glossary](#94-glossary) |

Terms used throughout (engine, guard, slot map, arming bound, host link, ISS, lockstep, GL) are explained in the [glossary](#94-glossary).

## 4. Deliverables

### 4.1 Sign-off results

Final runs on commit 50c9b86, all green: gds [50610213595](https://github.com/NotCleo/JS-PE/actions/runs/50610213595), sdf [50610217136](https://github.com/NotCleo/JS-PE/actions/runs/50610217136), neteq [50610219945](https://github.com/NotCleo/JS-PE/actions/runs/50610219945) and power [50610223642](https://github.com/NotCleo/JS-PE/actions/runs/50610223642). Their `src/` is tag `rtl-freeze` (2387fee), and their numbers equal the Gate 2 sign-off (run [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957)). The flow is the TT action `ttihp27a` (LibreLane 3.1.0rc1), with PDK e73adb4.

**Timing.** Static timing at 20 ns (50 MHz). Total negative slack is 0 in every corner ([gds run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595), `final/metrics.json`).

| Corner | Setup slack | Hold slack | Max slew / max cap violations |
|---|---|---|---|
| slow, 1.08 V, 125 °C | 2.059 ns | 0.601 ns | 0 / 0 |
| typical, 1.20 V, 25 °C | 6.194 ns | 0.283 ns | 0 / 0 |
| fast, 1.32 V, −40 °C | 6.045 ns | 0.104 ns | 0 / 0 |

- Rated clock: 50 MHz. From the slack, Fmax is about 55.7 MHz, but this is only an estimate: layout runs with a 55.6 MHz or 60 MHz target failed setup ([WRITEUP](docs/WRITEUP.md#what-was-tried-and-removed)).
- 10BASE-T images run at 40 MHz.

**Area.**

| Item | Value | Note |
|---|---|---|
| Tiles, core | 8x4 tiles, core 1 208 170 µm² | [info.yaml](info.yaml) |
| Placed area | 497 059 µm² = 41.1 % of the core, macro included | limit 60 % (D051, D063) |
| Standard cells | 33 473, of them 2 573 flip-flops, 8 096 timing-repair and 3 206 hold buffers; 38.8 % of the core | gds run |
| SRAM macro | IHP `RM_IHPSG13_1P_512x16`, 45 309 µm², 512 x 16 program memory | [ARCHITECTURE](docs/ARCHITECTURE.md#3-modules) |
| Synthesized, before layout | 20 698 cells, 314 383 µm² plus the macro | `make area`, per module in ARCHITECTURE |

**Power.** Activity from gate-level simulation of real workloads, read by OpenSTA. The numbers are from [POWER](docs/POWER.md) and power run [50610223642](https://github.com/NotCleo/JS-PE/actions/runs/50610223642).

| Workload | Slow corner | Typical corner | Clock |
|---|---|---|---|
| flow figure, default activity | 8.63 mW | 10.86 mW | 50 MHz |
| idle, link synchronised | 8.72 mW | 10.78 mW | 50 MHz |
| UART TX + RX at 1 Mbaud and SPI at 6.25 MHz | 9.11 mW | 11.32 mW | 50 MHz |
| 10BASE-T receive into the RX ring | 7.08 mW | 8.76 mW | 40 MHz |

Idle costs 95 % of busy, because there is no clock gating (a project rule). Glitches, pads and the board are not counted.

**Physical checks.**

| Check | Result | Source |
|---|---|---|
| DRC (KLayout, after routing) | 0 | gds run, metrics |
| LVS (Netgen) | 0 differences | same |
| Antenna | 0 violating nets | same |
| Tiny Tapeout precheck | pass | gds run, precheck job |
| IR drop | 0.38 mV from OpenROAD's power-grid analysis (PSM); hand estimate: 2.1 % worst per net, 4.2 % VDD + VSS | [IR_DROP](docs/IR_DROP.md) |

**Sign-off that the TT flow does not give.** These are our own CI jobs.

| Check | What it proves | Result | Run |
|---|---|---|---|
| Netlist equivalence (yosys) | the routed netlist computes the RTL | 2 691 output and next-state functions and 18 reset functions proven; 20 of 20 planted netlist errors caught | neteq [50610219945](https://github.com/NotCleo/JS-PE/actions/runs/50610219945), [NETLIST_EQUIV](docs/NETLIST_EQUIV.md) |
| SDF timing simulation | the netlist works with slow-corner layout delays | 10 of 10 tests pass, 0 setup, hold or width violations; least margins 8.492 ns setup, 0.810 ns hold | sdf [50610217136](https://github.com/NotCleo/JS-PE/actions/runs/50610217136), [SDF_SIM](docs/SDF_SIM.md) |
| Gate-level simulation | every system test on the post-layout netlist | 191/191 with random power-up, in 8 shards | gds [50610213595](https://github.com/NotCleo/JS-PE/actions/runs/50610213595) |
| Formal (SymbiYosys) | block properties from the spec, for all reachable states | 232 properties and 329 covers, 15 blocks; 327 of 332 mutants caught, 5 equivalent | [50590445578](https://github.com/NotCleo/JS-PE/actions/runs/50590445578), mutants [50354262902](https://github.com/NotCleo/JS-PE/actions/runs/50354262902) |

Tags: `rtl-freeze` (2387fee) is the RTL of every result here, and a CI job on main fails if `src/` differs from it. Older sign-off points (`signoff-v1`, `rtl-freeze-g1`) and the flip-flop memory option: [VERIFICATION](docs/VERIFICATION.md#4-timing-physical-and-power-sign-off-gds-run-49389605957-gate-2-sram-build-pdk-e73adb4) section 4.

### 4.2 What we hand over

| Deliverable | Where |
|---|---|
| RTL: 19 Verilog-2005 modules, one per file | [src/](src); encodings generated from [isa.yaml](docs/spec/isa.yaml) |
| Constraints | [src/config.json](src/config.json) (clock, die, macro, repair margins); resolved SDC (LibreLane's default, no hand-written SDC) in [files/05_CONSTRAINTS](files/05_CONSTRAINTS/README.md) |
| Gate-level netlist, GDS, LEF, OAS | artifacts `tt_submission` and `GDS_logs` of gds run [50610213595](https://github.com/NotCleo/JS-PE/actions/runs/50610213595) |
| Flow reports, every step | [files/](files/README.md): one folder per flow step, from the PDK to the TT precheck, each listing its files |
| Datasheet | [docs/info.md](docs/info.md), [info.yaml](info.yaml) |
| Spec | [docs/spec/](docs/spec): REQUIREMENTS, ARCH, ISA + isa.yaml, PINS, HOSTIF, VERIF_PLAN |
| Tests and proofs | [test/](test) (cocotb system and block tests), [sw/tests/](sw/tests) (ISS, assembler, bus models), [formal/](formal/RESULTS.md) |
| Toolchain | [sw/jspe_asm.py](sw/jspe_asm.py) assembler, [sw/jspe_iss.py](sw/jspe_iss.py) cycle-accurate simulator, [sw/gen_isa.py](sw/gen_isa.py), [host/jspe.py](host/jspe.py) MicroPython host library |
| Programs | [docs/spec/programs/](docs/spec/programs), indexed in [PROGRAMS_BY_PROTOCOL](docs/PROGRAMS_BY_PROTOCOL.md) (131 rows) |
| FPGA bitstreams | [fpga/handover/](fpga/handover/README.md): Arty A7-100T and Arty S7-25, with SHA-256 sums |
| Hardcaml translation | [src_hardcaml/](src_hardcaml/README.md) (section 4.5) |
| Documents | [WRITEUP](docs/WRITEUP.md), [VERIFICATION](docs/VERIFICATION.md), [LIMITS](docs/LIMITS.md), [DECISIONS](docs/DECISIONS.md), [LOG_INDEX](docs/LOG_INDEX.md) (every CI run behind a number) |
| Diagrams | [diagrams/](diagrams/DIAGRAMS.md) (60, light and dark SVG), [gallery](https://notcleo.github.io/cleo-gallery/) |

### 4.3 Try it

**FPGA: Digilent Arty S7-25. This build has run on a board.** The bitstream is the frozen RTL at 50 MHz, with block RAM in place of the SRAM macro. The full manual is [FPGA_MANUAL_ARTY_S7](docs/FPGA_MANUAL_ARTY_S7.md), with a [one-page quick start](fpga/handover/arty_s7_25/QUICKSTART_ARTY_S7.md). Diagram: [v23 FPGA board run](diagrams/04_verification/v23_fpga.light.svg).

1. Download [cleo_arty_s7_25.bit](fpga/handover/arty_s7_25/cleo_arty_s7_25.bit) and compare its SHA-256 with [SHA256SUMS](fpga/handover/arty_s7_25/SHA256SUMS).
2. Set all four switches off and connect USB to J10. Then run `openFPGALoader -b arty_s7_25 cleo_arty_s7_25.bit`. DONE, LD3 and LD5 should be on, with LD2 blinking.
3. Open the second USB serial port at 115200 8N1 and press BTN0. The board prints `Cleo FPGA echo`, then echoes what you type: the UART program, loaded by Cleo's own host link, is running.
4. Switches SW1 and SW0 select the SPI, I2C and PWM images. With SW3 on (PC mode), the PC loads any program: see [step 4 of the walkthrough](#adding-or-modifying-a-protocol-post-silicon-4-steps).

What ran on the board ([results](docs/FPGA_MANUAL_ARTY_S7.md#tested-on-a-board-arty-s7-25), one board, 2026-12-18):

| Test | Result | Test | Result |
|---|---|---|---|
| UART echo 115200 | echoes; analyser decodes both lines | UART 1 Mbaud | TX to RX loop works |
| SPI 1 MHz | MOSI "Cleo"; MISO with the jumper | SPI 4 MHz | reads the chip's own target registers |
| I2C 100 kHz | NACK without pull-ups, ACK with them | I2C ~300 kHz | write "Hi" ACKed, read returns 0x5A |
| PWM | period exactly 1 ms | Manchester 1 Mbit/s | TX to RX, end-of-frame event |
| Load from PC | ID 0x4A10, programs load and read back | WS2812 | two LED frames decoded |
| CAN 250 kbit/s | ID 0x123, correct CRC, no ACK (one node) | | |

**Tiny Tapeout demo board: written, not yet run (the chip is not made).** The script runs against the ISS in CI at 50, 48, 40 and 25 MHz ([sw/tests/test_demo_board.py](sw/tests/test_demo_board.py)). Step by step: [DEMO_BOARD](docs/DEMO_BOARD.md). Diagrams: [loading a program](diagrams/01_concepts/cleo_load.light.svg), [how a protocol runs](diagrams/03_protocols/how_a_protocol_runs.light.svg).

1. Select and clock the project: `tt.shuttle.tt_um_notcleo_jspe.enable()`, `tt.clock_project_PWM(50_000_000)` (40 MHz for Ethernet images). Then `machine.freq(f, f)` makes the link UART exact.
2. Build the image on the PC with the same clock: `python3 sw/jspe_asm.py -D CLK_HZ=50000000 docs/spec/programs/uart_tx.s docs/spec/programs/uart_rx.s -o uart`.
3. `mpremote cp uart.bin host/jspe.py :`, then `mpremote run host/examples/tt_demoboard/cleo_uart_echo.py`.
4. Expected output: `SYNC ok, ID 0x4A10`, then the echo lines in [DEMO_BOARD section 10](docs/DEMO_BOARD.md#10-what-you-should-see).

**Hardware required**

| Item | Needed for | Link |
|---|---|---|
| Tiny Tapeout demo board (RP2350) with the Cleo chip | everything on the ASIC | [TT demo board guide](https://tinytapeout.com/guides/get-started-demoboard-etr/) |
| Digilent Arty S7-25 and a micro-USB data cable | FPGA tests | no shop link in the repo; any distributor |
| USB logic analyser, 8 channels, 24 MHz, 3.3 V inputs, and 11 jumper wires | FPGA tests that look at the pins (manual sections 3 and 4) | generic part, any distributor |
| PC with Python 3.11+ | assembler, simulator, tests | — |

### 4.4 Extra hardware per protocol

UART, SPI, Manchester and the I2C 100 kHz demo need nothing: the RP2350 is the bus partner. All I/O is 3.3 V, with no on-chip pull-ups. Only `uio` pads can be open-drain. Sources: [PINS](docs/spec/PINS.md) section 5, [INTERFACING](docs/INTERFACING.md), [ETHERNET_PMOD](docs/ETHERNET_PMOD.md).

| Item | Needed for | Link |
|---|---|---|
| 2 x 4.7 kΩ pull-ups to 3.3 V (2.2 kΩ for long wires or 1 MHz) | I2C 400 kHz | generic part, any distributor |
| 74AHCT1G125 level shifter, 330 Ω series resistor, 5 V supply with ≥ 470 µF | WS2812 strip at 5 V | generic part, any distributor |
| one 2.2 kΩ pull-up on a `uio` pad | CAN bench bus (wired-AND, no transceiver) | generic part, any distributor |
| CAN, RS-485, LIN or RS-232 transceiver | CAN on a real bus, RS-485 / DMX512 / Modbus, LIN, RS-232 (programs verified in simulation, parts untested) | generic part, any distributor |
| 4.7 kΩ pull-up | 1-Wire, DHT22 | generic part, any distributor |
| IR LED with a transistor driver; 36–40 kHz demodulating receiver | infrared TX / RX, NEC | generic part, any distributor |
| 27 kΩ pull-up | HDMI-CEC | generic part, any distributor |
| opto-isolated DALI interface and bus supply | DALI (16 V bus, never on a pad) | generic part, any distributor |
| 2 x 27 Ω, 1.5 kΩ, micro-USB breakout | USB low speed ([INTERFACING](docs/INTERFACING.md#usb-ls-pmod)) | generic part, any distributor |
| RJ45 with magnetics LPJ0011FBNL | 10BASE-T Pmod (designed, not built) | [LCSC](https://www.lcsc.com/product-image/C49274774.html) |
| SN74LVC125A line driver | 10BASE-T Pmod, TX | [TI](https://www.ti.com/lit/gpn/SN74LVC125A), [LCSC](https://www.lcsc.com/product-detail/C7813.html) |
| TLV3501 comparator | 10BASE-T Pmod, RX | [TI](https://www.ti.com/lit/gpn/TLV3501), [LCSC](https://www.lcsc.com/product-detail/C193413.html) |
| TPD4E05U06 ESD array | 10BASE-T Pmod | [TI](https://www.ti.com/product/TPD4E05U06) |

### 4.5 Hardcaml translation

[src_hardcaml/](src_hardcaml/README.md) holds a hand translation of the frozen RTL into [Hardcaml](https://github.com/janestreet/hardcaml), one OCaml module per Verilog module, with the same ports, hierarchy and instance names. Its stated status: it builds (`dune build`) and prints Verilog for every module. It has **not been simulated** and **not been checked for equivalence** with `src/`. The chip is built from `src/`, not from this folder. The toolchain is OCaml 5.3.0 with Hardcaml v0.17.1, pinned in its `opam` file.

### 4.6 Repository map

```
src/            RTL (Verilog-2005), flat as Tiny Tapeout requires; config.json for the flow
src_hardcaml/   the same RTL in Hardcaml: builds, not simulated, not equivalence-checked
sw/             assembler, cycle-accurate simulator (ISS), ISA generator; tests/ = their tests and bus models; trial/ = trial draw and template
test/           cocotb system tests (RTL in lockstep with the ISS) and unit/ block tests
formal/         SymbiYosys proofs, mutants and RESULTS.md
host/           MicroPython host library and demos for the RP2350; scenario runner (PC)
scenarios/      one YAML per bench: programs, pins, stimulus, expected traffic
fpga/           FPGA port (Arty A7-100T, Arty S7-25); handover/ = ready bitstreams
files/          one folder per ASIC flow step, from PDK to precheck, naming its files
docs/           reader docs, decision log, write-up; spec/ = spec and every program; ai/, history/ = process records
diagrams/       60 numbered flow diagrams (SVG) and DIAGRAMS.md
scripts/        doc lint, sigrok check, gate-level, power and flow helpers
.github/        CI: test, verify, gds, sdf, neteq, power, docs, fpga, interop, hardcaml, freeze, full
.claude/        Claude Code rules, phase commands and subagents (with CLAUDE.md)
Makefile        every command; make help lists them
```

