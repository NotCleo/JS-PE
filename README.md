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

## 5. Architecture and ISA

### 5.1 Block diagram and RTL files

![Cleo data paths: pins, engines, arbiter, memory, host link and Ethernet receiver](docs/images/architecture.svg)

Four identical engines share one 512 x 16 program memory. Each engine holds one armed `guard : operation` instruction and waits until the guard is true. The guard can be a pin edge, a timer event, a FIFO level or a condition. The whole operation then happens in that clock. Nothing protocol-specific is in hardware except the 10BASE-T receiver: the program decides what a bit, a frame or an acknowledge is. The numbered paths are explained in [ARCHITECTURE](docs/ARCHITECTURE.md#2-data-paths), and the inside of the chip in [transmit](diagrams/01_concepts/cleo_tx.light.svg) and [receive](diagrams/01_concepts/cleo_rx.light.svg) diagrams.

| Block | RTL file | What it does |
|---|---|---|
| Top | [tt_um_notcleo_jspe.v](src/tt_um_notcleo_jspe.v) | reset synchronizer, wiring, host leg of the arbiter |
| Pins | [jspe_pins.v](src/jspe_pins.v) | 2-flop input synchronizers and filter, pad ownership, output flip-flops |
| Engine (x4) | [jspe_engine.v](src/jspe_engine.v) | connects the five engine blocks below |
| Sequencer | [jspe_seq.v](src/jspe_seq.v) | fetch, decode, guards, watchers, jumps, run control |
| ALU | [jspe_alu.v](src/jspe_alu.v) | registers R0–R2, 16-bit arithmetic, memory addresses |
| Timer | [jspe_timer.v](src/jspe_timer.v) | bit timer with fraction, prescaler and sync to a pin edge |
| Shifter | [jspe_shift.v](src/jspe_shift.v) | shift register, bit counter, parity and run-length taps |
| Logical pins | [jspe_epins.v](src/jspe_epins.v) | four logical pins: source select, edge detect, pin state |
| Arbiter | [jspe_arb.v](src/jspe_arb.v) | four-slot time-division access to the memory port |
| Memory | [jspe_mem.v](src/jspe_mem.v) | 512 x 16 SRAM macro (or 128 x 16 flip-flops as a build option) |
| Host link | [jspe_link.v](src/jspe_link.v) | 3-pin serial link: framing, commands, registers, byte streams |
| FIFOs (x8) | [jspe_fifo.v](src/jspe_fifo.v) | 4-entry byte FIFO in each direction per engine |
| Signal flags | [jspe_sig.v](src/jspe_sig.v) | eight flags shared by engines and host |
| LFSR | [jspe_lfsr.v](src/jspe_lfsr.v) | one shared 32-bit LFSR for CRCs |
| Feeder | [jspe_feed.v](src/jspe_feed.v) | copies bytes from memory into one engine's FIFO |
| Ethernet sampler | [jspe_eth_smp.v](src/jspe_eth_smp.v) | samples the 10BASE-T input on the falling clock edge |
| Ethernet receiver | [jspe_eth_rx.v](src/jspe_eth_rx.v) | finds the frame, stores it in a ring in memory |
| Ethernet DPLL | [jspe_eth_dpll.v](src/jspe_eth_dpll.v) | recovers the bit clock, decodes Manchester |
| Ethernet CRC | [jspe_eth_crc.v](src/jspe_eth_crc.v) | CRC-32 check of the received frame |

Area, formal properties and tests per module: [ARCHITECTURE section 3](docs/ARCHITECTURE.md#3-modules).

### 5.2 ISA reference card

16-bit instructions, 6 formats, 67 entries, 15 configuration registers. One file, [isa.yaml](docs/spec/isa.yaml), generates the assembler tables, the ISS tables and `src/jspe_isa.vh`, and a formal check proves that the RTL decoder matches it. Full reference: [ISA_REFERENCE](docs/ISA_REFERENCE.md). Normative text: [spec/ISA.md](docs/spec/ISA.md).

**Instruction classes**

| Class (format) | Instructions | Waits on a guard | Clocks, fire to done |
|---|---|---|---|
| Pin and shift (E) | `pK <- 0 \| 1 \| z \| d \| out \| q \| f \| t`, `shin`, `nop`, `loop { … }` | yes | 1 |
| Jump on pin level (JP) | `jhi pK, l`, `jlo pK, l` (±64 words) | yes | 1 |
| Jump on flag (JF) | `jmp`, `jz/jnz`, `jc/jnc`, `jb/jnb`, `jpar`, `jrun`, `jw`, `jrx`, `jtx`, `jc0`, `jc1`, `jovr`, `jmis` (and negations) | no | 1 |
| Move, stream, timer, control (GM) | `mov`, `push`, `pushh`, `pull`, `pullh`, `evt`, `tsync`, `tset`, `tstop`, `smp`, `wrst`, `ret`, `halt`, `watch`, `ovclr`, `sset`, `sclr` | yes | 1 |
| Immediate (IM) | `li`, `lih`, `add rd, #s8`, `cmp rd, #u8` | no | 1 |
| ALU, memory, configuration (RX) | `add`, `adc`, `sub`, `cmp`, `and`, `or`, `xor`, `tst`, `shl`, `shr`, `rlc`, `rrc`; `jmp` absolute, `call`; `ld`, `st`; `wcfg`, `rcfg` | no | 1; `ld` 2–5, `st` 1–4 |

Every encoding not listed traps: the engine halts with the trap flag set and notifies the host.

**Guards** (latched events fire at once if they arrived before the guard was armed)

| Guard | True when | Guard | True when |
|---|---|---|---|
| (none), `@always` | every clock | `@c0`, `@c1` | condition cell output is 1 |
| `@tick` | timer reached 0 (latched) | `@never` | only a watcher or the host ends the wait |
| `@tock` | timer equals C (latched) | `@rise p0`…`p3` | rising edge of a logical pin (latched) |
| `@hrx`, `@htx` | RX FIFO not empty, TX FIFO not full | `@fall p0`…`p3` | falling edge of a logical pin (latched) |

**Registers and flags**

| Register | Bits | Use | Flags |
|---|---|---|---|
| R0, R1, R2 | 16 | general | Z, CY: ALU |
| S | 16 | shifter word | B: last bit; PAR: word parity; RUN: run-length condition |
| P, C, T | 16 | timer period, compare (tock), count (T read-only) | N ≠ 0 (`w`): word incomplete |
| L | 9 | link register for `call` | OVR: sticky overrun; MIS: input differs from the bit this engine drove |

**Configuration registers** (`wcfg`, `rcfg`)

| Register | Scope | Fields |
|---|---|---|
| SHCFG | engine | word length 1–16, LSB first, input pin, invert, differential, auto-push, auto-pull |
| TAPCFG | engine | alternate tap, odd parity, LFSR enable, run-length limit and mode |
| TCFG | engine | 8-bit fraction, prescaler ÷1/16/256, sync edge and pin, window mode |
| BIND01, BIND23 | engine | per logical pin: source (16 pads, 8 signal flags, constants) and invert |
| CC0, CC1; WV0, WV1 | engine | condition cells (2-input LUT; off, abort watcher or call watcher) and their vectors |
| LFSR_LO/HI, POLY_LO/HI, LFCFG | shared | 32-bit LFSR state, polynomial, left or right form |
| SIG | shared | eight signal flags, read-only for engines |

**Modes**

| Mode | Settings | Set by |
|---|---|---|
| Slot map | default `0xE4`: one slot per engine every 4 clk; `0x00`: solo, E0 every clock | `.slots`, host SLOTMAP |
| Memory addressing | `ld`/`st` `[rb]`, `[rb+1]!`, `[rb+S]`, `[rb+S]!` | instruction |
| Micro-loop | `rep` (repeat one instruction), `head`/`tail` (alternate two) until the shifter completes a word | E format loop field |
| Pads | push-pull, open-drain (`uio` only), invert; enable writable by the host only | `.pad`, host PAD registers |
| Input filter | 3-sample filter on any input (+2 clk, removes pulses < 40 ns) | `.filter`, host FILT |
| Host link | 8N1 at 16, 8 or 4 clk per bit, H_RDY flow control | host LINK register |
| Memory build | 512 x 16 SRAM (shipped) or 128 x 16 flip-flops (`-DJSPE_MEM_FLOP`, `--mem 128`) | build option |

**Assembler directives** that matter most: `.engine n`, `.init` (initialisation sent as host-injected instructions, using no memory), `.pad`, `.slots`, `.deadline n` (assembly fails if the next guard on that path can be armed later than n clocks) and `.assume armed m`. The complete default UART transmitter is 8 words: [uart_tx.s](docs/spec/programs/uart_tx.s), walked through in the [write-up](docs/WRITEUP.md#isa).

### 5.3 Design choices

| Choice | Why | Alternative rejected |
|---|---|---|
| Four reactive engines, every instruction `guard : operation` (D009, D017) | reaction is 3–4 clk whatever the protocol, and everything protocol-specific is a program | hardware bit lanes per family (serve only foreseen protocols); one event-driven CPU (runs out of reaction time with two protocols); an eFPGA fabric (did not fit) |
| Strict time-division memory access, 1-word prefetch with jump folding (D018, D025) | each engine's fetch time depends only on the slot counter and the map, so timing can be proven before a program runs | fixed priority between engines: E3's fetch time would depend on the others |
| Latched guard events, second event sets OVR (D019) | a busy engine answers late instead of silently missing an edge, and a real miss is visible | instantaneous events |
| Generic shifter taps and one shared LFSR (D013, D029) | parity, bit stuffing, differential coding and CRC serve any protocol; CAN was built from them | fixed NRZI, Manchester, stuffing and CRC pipelines, each a protocol designed in |
| One owner per output pad, enable writable by the host only (D014, D033) | two engines can never drive one pad; a monitor loaded with all enables at 0 cannot drive the bus (proven, `a_safe`) | engine-side output binding with OR or priority |
| 3-pin UART-style host link, push model (D001, D011, D031) | the host stays off the 8 bidirectional pins; the chip pushes stream data and events when it has them | SPI host link (pull model, needs large FIFOs or polling) |
| Configuration through the ISA, initialisation as injected instructions (D030) | no second access path into every register; initialisation costs no memory | a host configuration bus with read-back muxes |
| Static arming bound in the assembler (D054, D100) | a program that can miss a deadline it states does not assemble | trusting simulation alone |
| Pads load the registered pin state (D081) | closed slow-corner timing (failed by 1.17 ns) for +1 clk latency | a flow-side fix of the combinational path |

All reasons, with the alternatives: [DESIGN_RATIONALE](docs/DESIGN_RATIONALE.md). Candidate architectures and their scoring: [ARCH_CANDIDATES](docs/history/ARCH_CANDIDATES.md).

### 5.4 Strengths and limitations

Every limitation is listed with its reason in [LIMITS](docs/LIMITS.md) and per program in [CAPABILITY](docs/CAPABILITY.md#3-limits-per-protocol-stated-plainly).

**ISA**

| Strength | Limitation |
|---|---|
| waiting is the instruction: no polling loop, no jitter from polling | 512 words shared by all four engines; CAN (128 words) fits next to UART TX + RX, but every image must fit |
| micro-loop and follow pin: a whole SPI byte is one held instruction pair, no fetch between bits | one shared CRC/LFSR unit: two CRC protocols cannot run at once |
| 16-bit data path: 9-bit UART, 16-bit SPI words and timer constants in one register | FIFOs are 4 entries deep, so a stream tolerates only a short host delay |
| one source file (isa.yaml) for assembler, ISS, RTL and formal decoder | no 32-bit shifts for long fields |

**Firmware and toolchain**

| Strength | Limitation |
|---|---|
| the assembler proves each `.deadline` path from the slot map; the ISS sweep never measured a path above the bound | the trial programs carry no `.deadline`: their timing is shown by tests only |
| cycle-accurate ISS, written before the RTL; scenario files run on ISS, RTL and board | no assembler check yet for two CRC users in one image, or for code above the data map's limit |
| each image carries its clock; the loader refuses a mismatch | the RP2350 host code has run only against simulations; the 4-clk-per-bit PIO host link only on a PIO model |

**Verification**

| Strength | Limitation |
|---|---|
| RTL compared with the ISS on all 24 output pad bits in every clock, with bus models written from the standards | ISS and RTL follow one reading of the spec; independent models, formal properties and outside software are the counterweight |
| formal proofs for every block, and mutants show the proofs can fail | formal covers the hardware blocks, not the protocols |
| outside software as partner: OpenOCD, the Linux USB stack, Linux ARP | code coverage below 100 % (line 186/188, branch 568/570, expression 1 247/1 261, toggle 10 936/11 470, [COVERAGE](docs/COVERAGE.md)) |

**Architecture**

| Strength | Limitation |
|---|---|
| 3–4 clk from pad edge to pad change, with no fetch in that path | rated 50 MHz: links that need a new bit every clock (RMII) or 4 clk per bit (USB full speed) are out of reach |
| events are latched; a missed event sets OVR | 10BASE-T receive needs exactly 40 MHz |
| one owner per pad and a host-only enable: no contention, safe monitors | the chip keeps no state when deselected; the host reloads the image |
| one engine can be reloaded while the others run | I2C Hs-mode and Ultra-fast mode not supported; Fm+ only in part (controller 0.83 MHz) |

**ASIC implementation**

| Strength | Limitation |
|---|---|
| setup and hold met in all corners, 2.059 ns slow-corner setup slack at 50 MHz | no silicon: every result is simulation, formal proof or layout sign-off |
| 41.1 % of the core used, limit 60 % | no clock gating (project rule), so power hardly depends on the load |
| netlist proven equivalent to the RTL; SDF simulation and activity power added to the TT flow | IR drop is a hand estimate; the equivalence proof treats the SRAM macro as a black box |
| gate level passes from random power-up | from X start-up, 3 of 167 Gate 2 tests fail: the cell models keep X values that silicon does not have ([VERIFICATION section 8](docs/VERIFICATION.md#8-gate-level-run)) |

### 5.5 Flexibility after the RTL freeze

The first protocols ran on the RTL of the 18 Nov freeze. Since then the RTL has changed three times: a reset bug fix found by formal verification (D109), a generic memory feeder (D249) and the 10BASE-T receive block (8 Dec). Every other protocol added since is a program on that chip. UART, SPI and I2C were in the brief. WS2812 and Manchester were sketched while the ISA was written. CAN 2.0A/B, USB low speed, JTAG, SWD, bridges, monitors, measurement, fault injection and families 11 and 12 came later. [PROTOCOL_MATRIX](docs/PROTOCOL_MATRIX.md) checks every mode and option against what is built.

**Flexibility trial.** After the freeze, five protocols were drawn by a public random beacon. Each had 72 hours to run as a program on the unchanged chip, under pass rules published before the draw ([FLEXIBILITY_TRIAL](docs/FLEXIBILITY_TRIAL.md), [v22 diagram](diagrams/04_verification/v22_trial.light.svg)).

| Protocol | Words / engines | Verdict | Cause |
|---|---|---|---|
| TDM audio | 59 / 2 | PASS | |
| LPC bus | 144 / 2 | FAIL | sigrok's `lpc` decoder reads neither I/O writes nor wait states; ISS, RTL and gate level pass |
| EM4100 RFID | 66 / 2 | PASS | |
| Qi backchannel | 85 / 2 | PASS | |
| SEGA Maple bus | 138 / 1 | PASS | |

4 of 5 passed in about 3 h 50 min, review included, and no frozen file changed. LPC failed criterion 5, the sigrok decode check fixed before the draw. The 15 trial tests pass at RTL and at gate level in CI ([gds run 50439717436](https://github.com/NotCleo/JS-PE/actions/runs/50439717436)).

#### Adding or modifying a protocol post-silicon (4 steps)

A protocol is a program, so nothing here touches the RTL, the FPGA bitstream or the chip. The example is the 8-word UART transmitter; a new protocol goes the same way. The trial used these steps, without `.deadline`.

**1. Write it.** Write one `guard : operation` per instruction, and add a `.deadline` where the next event must not be missed. Start from the nearest program in [PROGRAMS](docs/PROGRAMS.md); the language is in [ISA_REFERENCE](docs/ISA_REFERENCE.md). [uart_tx.s](docs/spec/programs/uart_tx.s) holds `.deadline 10, tx`: the next start bit may not be late.

**2. Assemble: the timing is checked before anything runs.** A path that can miss its deadline is an error, and `build/uart_tx.lst` lists the bound of each path.

```sh
mkdir -p build && python3 sw/jspe_asm.py -D CLK_HZ=50000000 docs/spec/programs/uart_tx.s -o build/uart_tx   # 8 words, 1 engines, 1 deadlines ok
```

**3. Run it in the simulator, then on the RTL.** The first command checks the bits against an independent UART receiver (3 s). The second compares all 24 pads with the simulator in every clock (minutes). The same tests also run on the post-layout netlist (`make gl-local T=<test>`, [VERIFICATION](docs/VERIFICATION.md#6-how-to-rerun)).

```sh
python3 -m pytest -q sw/tests/test_uart.py -k tx_rates
make test-par M=test_uart J=4
```

**4. Load it into the running hardware.** On the Arty S7-25 with SW3 on (PC mode), this sends "Hello" at 1 Mbaud on `uo_out[0]`:

```console
$ python3 fpga/tools/cleo_pc.py --port /dev/ttyUSB1 load build/uart_tx.bin --send 0:48656c6c6f
```

On the Tiny Tapeout board, the RP2350 does the same with `link.load("uart_tx.bin")` and `link.send(0, b"Hello")` (not yet run on that board).

### 5.6 Cycle counts

**Per instruction class and path** ([ARCHITECTURE section 6](docs/ARCHITECTURE.md#6-cycle-timing), [ISA_REFERENCE section 10](docs/ISA_REFERENCE.md#10-worked-timing-example))

| Path | Clocks |
|---|---|
| pad edge → pin action on a pad | 3–4 clk + pad (70–90 ns at 50 MHz) |
| the same with the input filter | 5–6 clk + pad |
| pad edge → shift → pin in follow mode | 4–5 clk + pad |
| timer event → pad | cycle-exact, no jitter |
| any instruction, fire to done | 1 clk (`ld` 2–5, `st` 1–4) |
| next instruction after a fire: prefetched / fetch needed (default map) / solo map | 1 / 2–5 / 2 clk |
| unguarded straight-line code | 1 instruction per slot period: 4 clk default, 2 clk solo |
| unconditional `jmp` in the prefetch buffer | 0 clk (folded) |

**Per protocol**, at 50 MHz unless noted. Clocks per bit are given only where the program header or a decision states them ([PROGRAMS_BY_PROTOCOL](docs/PROGRAMS_BY_PROTOCOL.md), [CAPABILITY](docs/CAPABILITY.md)).

| Protocol (program) | Clocks per bit | Fastest rate | Note |
|---|---|---|---|
| UART TX ([uart_tx.s](docs/spec/programs/uart_tx.s)) | ≥ 11 | 4.5 Mbaud | 1 Mbaud tested at RTL and gate level |
| UART RX ([uart_rx.s](docs/spec/programs/uart_rx.s)) | — | 3.3 Mbaud 8N1 | 2.6 with parity or 9 bits |
| SPI controller ([spi_ctrl.s](docs/spec/programs/spi_ctrl.s)) | — | 6.25 MHz SCK | 8.3 MHz write-only |
| SPI target ([spi_tgt.s](docs/spec/programs/spi_tgt.s)) | — | 4 MHz | 4.44 MHz passes on the RTL |
| I2C controller ([i2c_ctrl.s](docs/spec/programs/i2c_ctrl.s)) | 60 (D096) | 0.83 MHz | Fm+ timing table met; 100 and 400 kHz to the standard |
| I2C target ([i2c_tgt.s](docs/spec/programs/i2c_tgt.s)) | — | 400 kHz | 1 MHz marginal |
| CAN 2.0A/B ([can2b.s](docs/spec/programs/can2b.s)) | — | 1 Mbit/s | 500 kbit/s with a transceiver's loop delay |
| USB 2.0 low speed ([usb_ls.s](docs/spec/programs/usb_ls.s)) | 32 at 48 MHz (D126) | 1.5 Mbit/s | rate fixed by USB LS |
| 10BASE-T ([eth_tx.s](docs/spec/programs/eth_tx.s), RX block) | 4 at 40 MHz | 10 Mbit/s | RX samples on both edges |
| Manchester ([manchester.s](docs/spec/programs/manchester.s)) | — | 2.27 TX / 2.78 RX Mbit/s | |
| SWO, Manchester ([swo_man.s](docs/spec/programs/swo_man.s)) | ≥ 12 | 4.17 Mbit/s | |
| JTAG probe / SWD probe | — | 6.25 / 8.3 MHz | targets 1.39 MHz / 781 kHz |
| SPI monitor ([spi_mon.s](docs/spec/programs/spi_mon.s)) | — | 12.5 MHz SCK | simulation only |
| Bridge UART → SPI ([bridge_uart_spi.s](docs/spec/programs/bridge_uart_spi.s)) | 14 (UBIT) | 3.57 Mbaud in | no host in the data path |

All rates come from simulation (ISS, RTL, gate level), except the FPGA board rows in section 4.3.

## 6. Verification and sign-off

The ISS was written from the spec before the RTL. Every program was proven on it against bus models that share no code with it. The RTL was then compared with the ISS on every output pad in every clock. Formal proofs, gate-level and timing simulation, an equivalence proof and outside software followed. The details are in [VERIFICATION](docs/VERIFICATION.md), [formal results](formal/RESULTS.md) and [LOG_INDEX](docs/LOG_INDEX.md).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/04_verification/v24_overview.dark.svg">
  <img alt="Every verification method, by the layer it checks" src="diagrams/04_verification/v24_overview.light.svg">
</picture>

*Diagram v24: every method, by the layer it checks. Diagrams v01–v23 show one method each and are linked below.*

### 6.1 Totals

| Method | Result |
|---|---|
| Assembler and simulator tests | 4 062 in `make swtest` and CI, all pass; 704 slow ones more in `make swtest-all`: 696 pass in the [full run 48608906344](https://github.com/NotCleo/JS-PE/actions/runs/48608906344), the other 8 pass locally (4 766 assembler/simulator tests in all) |
| RTL block tests | 65 | 
| System tests, RTL and simulator in lockstep | 191/191, the 15 trial tests included |
| Gate level | the 191/191 system tests at RTL pass again on the post-layout netlist, random power-up ([gds run 50610213595](https://github.com/NotCleo/JS-PE/actions/runs/50610213595)) |
| Formal proofs (SymbiYosys, 15 blocks) | 232 properties proven, 329 covers reached |
| Mutation testing of the proofs | 327 of 332 mutants caught, 5 equivalent |
| Coverage of the RTL by the tests (Verilator) | line 186/188, branch 568/570, expression 1 247/1 261, toggle 10 936/11 470 |

### 6.2 Methods

**Spec and ISS**

| Method | Tool | What it proves | Result, run |
|---|---|---|---|
| ISA from one source ([v02](diagrams/04_verification/v02_isa_source.light.svg)) | `sw/gen_isa.py --check`; formal decoder check | assembler, ISS, RTL and formal use the same encodings | clean |
| ISS and toolchain tests ([v03](diagrams/04_verification/v03_iss_tests.light.svg)) | pytest, bus models in [models.py](sw/tests/models.py) | every program meets its protocol timing in the ISS | 4 062 pass ([50590445578](https://github.com/NotCleo/JS-PE/actions/runs/50590445578)) |
| Static bound vs ISS sweep ([v04](diagrams/04_verification/v04_bounds.light.svg)) | [test_bounds.py](sw/tests/test_bounds.py), [test_sweep.py](sw/tests/test_sweep.py) | the assembler's arming bound is never below the measured time | 0 violations over 4 slot maps x 4 phases (D100) |
| Timing margin ([v17](diagrams/04_verification/v17_margin.light.svg)) | `make margin` on the ISS | receivers pass inside the predicted clock-error and timing boundary | UART RX and SPI target: no predicted point fails; CAN: within 0.30 % of theory at the default sample point ([MARGIN](docs/MARGIN.md)) |
| Scenario runner ([v21](diagrams/04_verification/v21_scenario.light.svg)) | [host/scenario.py](host/scenario.py) | one YAML bench runs unchanged on ISS and RTL, after a conflict check | 7 scenarios in [scenarios/](scenarios) |

**RTL**

| Method | Tool | What it proves | Result, run |
|---|---|---|---|
| Lint and structure ([v01](diagrams/04_verification/v01_lint.light.svg)) | Verilator `-Wall`, yosys `check -assert` | no warnings, combinational loops, latches, multiple drivers | clean (`make lint`, `make struct`) |
| Block tests ([v05](diagrams/04_verification/v05_block_tests.light.svg)) | cocotb + Icarus | each block against ARCH.md | 65 pass ([50590445576](https://github.com/NotCleo/JS-PE/actions/runs/50590445576)) |
| Engine lockstep ([v06](diagrams/04_verification/v06_engine_lockstep.light.svg)) | cocotb | one RTL engine equals the ISS engine, internal state every clock | 6.24 M clocks, 312 seeds ([48608906344](https://github.com/NotCleo/JS-PE/actions/runs/48608906344)) |
| System lockstep ([v07](diagrams/04_verification/v07_system_lockstep.light.svg)) | cocotb | the whole chip equals the ISS on all 24 pad bits every clock; bus models pass | 191/191 ([50590445576](https://github.com/NotCleo/JS-PE/actions/runs/50590445576)) |
| Random regression ([v08](diagrams/04_verification/v08_random.light.svg)) | random programs (RND1), random protocol traffic (RND2) | glue between blocks; programs under random traffic | 200 seeds, 27.9 M clocks, no divergence; 17 400 + 60 runs pass ([48608906344](https://github.com/NotCleo/JS-PE/actions/runs/48608906344)) |
| Coverage ([v09](diagrams/04_verification/v09_coverage.light.svg)) | Verilator `make cov` | what the tests exercise | 6.1 above, [COVERAGE](docs/COVERAGE.md) |
| Formal ([v10](diagrams/04_verification/v10_formal.light.svg)) | SymbiYosys, k-induction, PDR | spec properties for all reachable states, per block | 232 proven ([50590445578](https://github.com/NotCleo/JS-PE/actions/runs/50590445578)) |
| Mutation ([v11](diagrams/04_verification/v11_mutation.light.svg)) | `make mutate` | the proofs fail on planted RTL faults | 327 / 332, 5 equivalent ([50354262902](https://github.com/NotCleo/JS-PE/actions/runs/50354262902)) |
| sigrok cross-check ([v18](diagrams/04_verification/v18_sigrok.light.svg)) | sigrok-cli 0.7.2 decoders on the RTL pads | third-party decoders read what the tests assert | 361 of 373 cases pass; 12 failures root-caused ([SIGROK](docs/SIGROK.md)) |
| PIO host link ([v20](diagrams/04_verification/v20_pio_model.light.svg)) | PIO model + ISS and RTL | host/jspe.py's 4-clk-per-bit link, on a model two references agree with | pass; not on hardware |

**Netlist and layout**

| Method | Tool | What it proves | Result, run |
|---|---|---|---|
| Gate level ([v12](diagrams/04_verification/v12_gate_level.light.svg)) | Icarus with IHP cell models | system tests pass on the post-layout netlist | 191/191 ([50610213595](https://github.com/NotCleo/JS-PE/actions/runs/50610213595)) |
| SDF timing simulation ([v13](diagrams/04_verification/v13_sdf.light.svg)) | Icarus + slow-corner SDF, own timing checker | no setup, hold or width violation on toggled paths | 10/10 ([50610217136](https://github.com/NotCleo/JS-PE/actions/runs/50610217136)) |
| Netlist equivalence ([v14](diagrams/04_verification/v14_neteq.light.svg)) | yosys | routed netlist = RTL in every output and register | 2 691 + 18 functions ([50610219945](https://github.com/NotCleo/JS-PE/actions/runs/50610219945)) |
| Physical sign-off ([v15](diagrams/04_verification/v15_signoff.light.svg)) | LibreLane / OpenROAD, KLayout, Netgen, TT precheck | timing in 3 corners, DRC, LVS, antenna | section 4.1 ([50610213595](https://github.com/NotCleo/JS-PE/actions/runs/50610213595)) |
| Power and IR drop ([v16](diagrams/04_verification/v16_power.light.svg)) | OpenSTA with workload VCDs; hand estimate | power from real activity; grid drop | section 4.1 ([50610223642](https://github.com/NotCleo/JS-PE/actions/runs/50610223642)) |

**Outside partners and board**

| Method | Tool | What it proves | Result, run |
|---|---|---|---|
| OpenOCD over JTAG and SWD ([v19a](diagrams/04_verification/v19a_openocd.light.svg)) | OpenOCD 0.12.0+dev on the RTL | a real debugger drives Cleo's targets | IDCODE found, memory read and written ([49590575074](https://github.com/NotCleo/JS-PE/actions/runs/49590575074)) |
| Linux USB over USB/IP ([v19b](diagrams/04_verification/v19b_usbip.light.svg)) | Linux kernel, `lsusb`, on the ISS | the kernel enumerates the USB LS device | keyboard descriptors listed ([48482964318](https://github.com/NotCleo/JS-PE/actions/runs/48482964318)) |
| Linux ARP over a TAP device ([v19c](diagrams/04_verification/v19c_arp_tap.light.svg)) | Linux neighbour resolution, `arping`, on the RTL | 10BASE-T receive and transmit against Linux | REACHABLE, `arping` reply ([49590575074](https://github.com/NotCleo/JS-PE/actions/runs/49590575074)) |
| Flexibility trial ([v22](diagrams/04_verification/v22_trial.light.svg)) | ISS, RTL, gate level, sigrok | drawn protocols run on the frozen chip | 4 of 5 PASS (section 5.5) |
| FPGA board ([v23](diagrams/04_verification/v23_fpga.light.svg)) | Arty S7-25, logic analyser | the frozen RTL works on real pins | 11 functions confirmed (section 4.3) |

### 6.3 What each method catches that the others don't

| Method | Catches what the others miss | Blind spot |
|---|---|---|
| ISS + independent bus models | protocol timing against the standard, before any RTL exists | a misreading shared by the ISS and the RTL |
| RTL lockstep | any RTL difference from the ISS, on every pad in every clock | the same shared misreading; only the states the tests reach |
| Formal + mutation | bugs in states no test reaches (the reset bug D109); properties that prove nothing | protocols; whole-chip behaviour beyond the top-level properties |
| Gate level | synthesis, X and reset problems in the real netlist | timing (zero-delay); only the paths the tests toggle |
| Netlist equivalence | any logic difference between netlist and RTL, for all inputs | the SRAM macro (black box); timing |
| SDF simulation | timing problems with real layout delays on exercised paths | untoggled paths; one corner (STA covers all paths) |
| Interop (OpenOCD, Linux) | a misread spec: the partner is software nobody here wrote | only the features that partner uses; simulation speed limits |
| FPGA board | real pins, real clocks, a real logic analyser | the chip's own speed, power and pads |

What none of this proves (silicon, analog behaviour, Ethernet and USB on a real link): [VERIFICATION section 9](docs/VERIFICATION.md#9-what-this-does-not-prove).

## 7. Protocols

All rates are from simulation unless the FPGA board results in section 4.3 say otherwise. Every program, with its size, speed, demo, tests and sigrok decoder, is in [PROGRAMS_BY_PROTOCOL](docs/PROGRAMS_BY_PROTOCOL.md) (131 rows). The modes and options are checked against the standards in [PROTOCOL_MATRIX](docs/PROTOCOL_MATRIX.md), and the limits are in [CAPABILITY](docs/CAPABILITY.md).

### 7.1 How a protocol runs

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/03_protocols/how_a_protocol_runs.dark.svg">
  <img alt="How a protocol runs on Cleo (any program, any engine)" src="diagrams/03_protocols/how_a_protocol_runs.light.svg">
</picture>

*Any program, any engine. The PC assembles the program, and the RP2350 loads it over the host link. The engine then drives and reads the pads, and bytes and events go back to the host. Per protocol, three things change: the program, the pad settings and the external parts.*

Diagrams for single protocols: [UART](diagrams/03_protocols/uart.light.svg), [SPI controller](diagrams/03_protocols/spi_ctrl.light.svg), [SPI target](diagrams/03_protocols/spi_tgt.light.svg), [I2C controller](diagrams/03_protocols/i2c_ctrl.light.svg), [I2C target](diagrams/03_protocols/i2c_tgt.light.svg), [CAN](diagrams/03_protocols/can.light.svg), [USB LS](diagrams/03_protocols/usb_ls.light.svg), [10BASE-T TX](diagrams/03_protocols/eth_tx.light.svg), [10BASE-T RX](diagrams/03_protocols/eth_rx.light.svg), [JTAG](diagrams/03_protocols/jtag_ctrl.light.svg), [SWD](diagrams/03_protocols/swd_host.light.svg), [MDIO](diagrams/03_protocols/mdio_ctrl.light.svg), [WS2812](diagrams/03_protocols/ws2812.light.svg), [Manchester](diagrams/03_protocols/manchester.light.svg), [UART → SPI bridge](diagrams/03_protocols/bridge_uart_spi.light.svg), [I2C → UART bridge](diagrams/03_protocols/bridge_i2c_uart.light.svg), [SPI monitor](diagrams/03_protocols/monitor.light.svg), [fault injection](diagrams/03_protocols/fault_injection.light.svg), [data in program memory](diagrams/03_protocols/memory_data.light.svg). The [program index](diagrams/DIAGRAMS.md#program-index) maps all 131 programs to their pads, external parts and diagram.

### 7.2 Protocol families

**Brief: UART**

| Protocol | Roles | Modes and options | Program |
|---|---|---|---|
| UART | TX, RX | 5–9 data bits, parity, 1–2 stop bits, inverted, MSB first, RTS/CTS | [uart_tx.s](docs/spec/programs/uart_tx.s), [uart_rx.s](docs/spec/programs/uart_rx.s) |
| UART layers | controller, target | RS-485 (driver enable), LIN, DMX512, Modbus RTU, Profibus-DP presets; idle-gap timing; break by length | [uart_frm.s](docs/spec/programs/uart_frm.s), [uart_gap.s](docs/spec/programs/uart_gap.s), [uart_brk.s](docs/spec/programs/uart_brk.s), [lin_resp.s](docs/spec/programs/lin_resp.s) |
| UART variants | RX, TX + RX | autobaud on 0x55; 9-bit multidrop with address match; 3-sample majority; half duplex with collision detect (SDI-12, UPDI) | [autobaud.s](docs/spec/programs/autobaud.s), [uart_md.s](docs/spec/programs/uart_md.s), [uart_maj.s](docs/spec/programs/uart_maj.s), [uart_hd.s](docs/spec/programs/uart_hd.s) |
| IrDA SIR, ISO 7816-3 T=0, MIDI, S.BUS | TX, RX; terminal or card | 3/16 pulses; character layer; 31 250 baud; 100 kbaud | [irda_tx.s](docs/spec/programs/irda_tx.s), [irda_rx.s](docs/spec/programs/irda_rx.s), [iso7816.s](docs/spec/programs/iso7816.s); MIDI and S.BUS use uart_tx / uart_rx / uart_gap |
| UART monitor | monitor | both lines, optional timestamps, no pad driven | [uart_mon.s](docs/spec/programs/uart_mon.s) |

**Brief: SPI**

| Protocol | Roles | Modes and options | Program |
|---|---|---|---|
| SPI | controller, target | modes 0–3, MSB or LSB first, 1–16-bit words, several chip selects; target is a register device | [spi_ctrl.s](docs/spec/programs/spi_ctrl.s), [spi_tgt.s](docs/spec/programs/spi_tgt.s) |
| SPI variants | controller, target | 3-wire, dual read, Quad SPI flash read (`6Bh`), daisy chain, 24/32-bit words | [spi_hd.s](docs/spec/programs/spi_hd.s), [spi_dsmp.s](docs/spec/programs/spi_dsmp.s), [qspi_smp.s](docs/spec/programs/qspi_smp.s), [spi_3wt.s](docs/spec/programs/spi_3wt.s), [spi_chain.s](docs/spec/programs/spi_chain.s), [spi_wtgt.s](docs/spec/programs/spi_wtgt.s) |
| Microwire, TI SSI | controller, target | 93C46 EEPROM emulation, National frame; SSI receive-only | [spi_mw.s](docs/spec/programs/spi_mw.s), [spi_mwt.s](docs/spec/programs/spi_mwt.s), [spi_ssi.s](docs/spec/programs/spi_ssi.s), [spi_ssit.s](docs/spec/programs/spi_ssit.s) |
| Devices on SPI | target, controller | serial flash (JEDEC ID, read, program, erase); SD card; MAX7219 | [spi_flash.s](docs/spec/programs/spi_flash.s), [sd_spi.s](docs/spec/programs/sd_spi.s); MAX7219 uses spi_ctrl |
| SPI monitor | monitor | both data lines, 12.5 MHz SCK | [spi_mon.s](docs/spec/programs/spi_mon.s) |

**Brief: I2C, and bridges**

| Protocol | Roles | Modes and options | Program |
|---|---|---|---|
| I2C | controller, target | START, repeated START, STOP, ACK/NACK, clock stretching with timeout; 10-bit, general call, PEC; bus recovery | [i2c_ctrl.s](docs/spec/programs/i2c_ctrl.s), [i2c_tgt.s](docs/spec/programs/i2c_tgt.s) |
| Multi-controller I2C, SMBus | controller + bus watcher | arbitration, clock synchronisation, bus-busy and SMBus timeout; Packet Error Checking | [i2c_mc.s](docs/spec/programs/i2c_mc.s), [i2c_busw.s](docs/spec/programs/i2c_busw.s), [i2c_pec.s](docs/spec/programs/i2c_pec.s) |
| Device personalities, monitor | target, monitor | 24C01/24C02 EEPROM, register-map sensor; passive monitor | [i2c_eeprom.s](docs/spec/programs/i2c_eeprom.s), [i2c_regs.s](docs/spec/programs/i2c_regs.s), [i2c_mon.s](docs/spec/programs/i2c_mon.s) |
| Bridges, no host in the data path | bridge | UART RX → SPI TX through a ring in memory; I2C target writes → UART TX, SCL stretched while busy | [bridge_uart_spi.s](docs/spec/programs/bridge_uart_spi.s), [bridge_i2c_uart.s](docs/spec/programs/bridge_i2c_uart.s) |

**Stretch goals: USB low speed and 10BASE-T Ethernet**

| Protocol | Roles | Modes and options | Program |
|---|---|---|---|
| USB 2.0 low speed | device (HID keyboard), host for one device, sniffer | NRZI, bit stuffing, CRC5/16, ACK/NAK/STALL; the RP2350 answers SETUPs | [usb_ls.s](docs/spec/programs/usb_ls.s), [usb_hc.s](docs/spec/programs/usb_hc.s), [usb_sniff.s](docs/spec/programs/usb_sniff.s) |
| 10BASE-T | TX, RX | TX: Manchester fed from memory; RX: hardware block, frames into a ring in memory; link pulses NLP/FLP; ARP and UDP transmit | [eth_tx.s](docs/spec/programs/eth_tx.s), [jspe_eth_rx.v](src/jspe_eth_rx.v), [lp_tx.s](docs/spec/programs/lp_tx.s), [lp_rx.s](docs/spec/programs/lp_rx.s) |
| MII, MDIO, CRC-32 | MAC; station, PHY emulator | MII 10 Mb/s TX; MDIO clauses 22 and 45; CRC-32 on the shared LFSR | [mii_tx.s](docs/spec/programs/mii_tx.s), [mdio_ctrl.s](docs/spec/programs/mdio_ctrl.s), [mdio_phy.s](docs/spec/programs/mdio_phy.s), [crc32.s](docs/spec/programs/crc32.s) |

![10BASE-T on Cleo: MAC and digital PHY on the chip, analog parts on a Pmod](docs/images/ethernet.jpeg)

*10BASE-T on Cleo: MAC and digital PHY are on the chip, and only the analog parts are on the Pmod (simulation only). [ETHERNET_PMOD](docs/ETHERNET_PMOD.md) has the circuit; the Pmod has not been built.*

**Vehicle, debug and programming**

| Protocol | Roles | Modes and options | Program |
|---|---|---|---|
| CAN 2.0A/B | node, monitor | 11- and 29-bit IDs, overload frames, SJW resynchronisation, triple sampling; listen-only; CAN FD receive without bit-rate switching | [can2b.s](docs/spec/programs/can2b.s) (legacy [can.s](docs/spec/programs/can.s)) |
| SAE J1850, SENT, PSI5 | node; sensor and ECU sides | J1850 VPW and PWM; SENT (SAE J2716); PSI5 | [j1850_vpw.s](docs/spec/programs/j1850_vpw.s), [j1850_pwm.s](docs/spec/programs/j1850_pwm.s), [sent_tx.s](docs/spec/programs/sent_tx.s), [sent_rx.s](docs/spec/programs/sent_rx.s), [psi5_tx.s](docs/spec/programs/psi5_tx.s), [psi5_rx.s](docs/spec/programs/psi5_rx.s) |
| JTAG, SWD, SWO | probe and target | JTAG TAP emulator; SWD DP v1 and v2 multidrop; SWO Manchester or NRZ | [jtag_ctrl.s](docs/spec/programs/jtag_ctrl.s), [jtag_tap.s](docs/spec/programs/jtag_tap.s), [swd_host.s](docs/spec/programs/swd_host.s), [swd_dp.s](docs/spec/programs/swd_dp.s), [swo_man.s](docs/spec/programs/swo_man.s) |
| SWIM, UPDI, PS/2 | host, programmer, device | STM8 SWIM; UPDI (uart_hd preset); PS/2 keyboard or mouse side and host | [swim.s](docs/spec/programs/swim.s), [ps2_dev.s](docs/spec/programs/ps2_dev.s), [ps2_host.s](docs/spec/programs/ps2_host.s) |

**Line codes, LEDs, motors and measurement**

| Protocol | Roles | Modes and options | Program |
|---|---|---|---|
| Manchester, Differential Manchester | TX, RX | 802.3 or inverted, clock recovery, code-violation check | [manchester.s](docs/spec/programs/manchester.s), [dman_tx.s](docs/spec/programs/dman_tx.s), [dman_rx.s](docs/spec/programs/dman_rx.s) |
| LEDs | controller | WS2812, SK6812 (`QUAD=1`), APA102 / SK9822 | [ws2812.s](docs/spec/programs/ws2812.s), [apa102.s](docs/spec/programs/apa102.s) |
| Motors and RC | controller, decoder | PWM / servo, PPM, DShot150–600, quadrature decode and generate, step / direction | [pwm.s](docs/spec/programs/pwm.s), [ppm.s](docs/spec/programs/ppm.s), [dshot.s](docs/spec/programs/dshot.s), [quad.s](docs/spec/programs/quad.s), [quad_gen.s](docs/spec/programs/quad_gen.s), [stepdir.s](docs/spec/programs/stepdir.s) |
| Infrared, ultrasonic | TX, RX, emulator | IR with carrier, demodulated RX, NEC frames; HC-SR04 and its emulator | [ir_tx.s](docs/spec/programs/ir_tx.s), [ir_rx.s](docs/spec/programs/ir_rx.s), [nec.s](docs/spec/programs/nec.s), [hcsr04.s](docs/spec/programs/hcsr04.s), [hcsr04_dev.s](docs/spec/programs/hcsr04_dev.s) |
| Measurement | monitor | pulse widths ±1 clk, frequency per gate window (≤ 7.1 MHz) | [meter.s](docs/spec/programs/meter.s), [freq.s](docs/spec/programs/freq.s) |

**Sensors, audio, timing and other links**

| Protocol | Roles | Modes and options | Program |
|---|---|---|---|
| Sensor buses | controller and emulator | 1-Wire (standard, overdrive), DHT22, HX711, SSI / BiSS-C, Wiegand | [onewire.s](docs/spec/programs/onewire.s), [onewire_dev.s](docs/spec/programs/onewire_dev.s), [dht.s](docs/spec/programs/dht.s), [dht_dev.s](docs/spec/programs/dht_dev.s), [hx711.s](docs/spec/programs/hx711.s), [hx711_dev.s](docs/spec/programs/hx711_dev.s), [ssi.s](docs/spec/programs/ssi.s), [ssi_enc.s](docs/spec/programs/ssi_enc.s), [wiegand_tx.s](docs/spec/programs/wiegand_tx.s), [wiegand_rx.s](docs/spec/programs/wiegand_rx.s) |
| Building and display buses | controller and target | DALI, HDMI-CEC, TM1637 with key scan | [dali.s](docs/spec/programs/dali.s), [dali_gear.s](docs/spec/programs/dali_gear.s), [cec_init.s](docs/spec/programs/cec_init.s), [cec_fol.s](docs/spec/programs/cec_fol.s), [tm1637.s](docs/spec/programs/tm1637.s) |
| Audio and time code | TX, RX | I2S with optional receive, S/PDIF at 48 kHz, IRIG-B, SMPTE LTC | [i2s.s](docs/spec/programs/i2s.s), [spdif_tx.s](docs/spec/programs/spdif_tx.s), [spdif_rx.s](docs/spec/programs/spdif_rx.s), [irig_tx.s](docs/spec/programs/irig_tx.s), [irig_rx.s](docs/spec/programs/irig_rx.s), [ltc_tx.s](docs/spec/programs/ltc_tx.s), [ltc_rx.s](docs/spec/programs/ltc_rx.s) |
| SpaceWire | TX, RX | signal and character level, 25 Mbit/s with ideal edges | [spw_tx.s](docs/spec/programs/spw_tx.s), [spw_rx.s](docs/spec/programs/spw_rx.s) |
| Fault injection | as the base program | `-D FAULTS=1`: wrong parity, NACK, stuck SDA, flipped bits, bad CAN CRC, armed by one host write | builds of uart_tx, i2c_tgt, spi_tgt, can |
| Flexibility trial (drawn) | controller, target, peer | TDM audio, LPC I/O cycles, EM4100, Qi backchannel, SEGA Maple | [tdm.s](docs/spec/programs/tdm.s), [lpc.s](docs/spec/programs/lpc.s), [em4100.s](docs/spec/programs/em4100.s), [qi.s](docs/spec/programs/qi.s), [maple.s](docs/spec/programs/maple.s) |

### 7.3 Applications

| Diagram | What Cleo does there |
|---|---|
| [Driver and firmware test](diagrams/02_applications/driver_test.light.svg) | Cleo plays the device, so the firmware under test talks to a programmable partner |
| [Bus monitor](diagrams/02_applications/bus_monitor.light.svg) | Cleo listens with every pad disabled: by construction it cannot drive the bus |
| [Protocol bridge](diagrams/02_applications/protocol_bridge.light.svg) | two engines convert between buses; the data never passes through the host |
| [Fault testing](diagrams/02_applications/fault_testing.light.svg) | a `-D FAULTS=1` build injects one armed fault where the host asks |
| [Hardware-in-the-loop CI](diagrams/02_applications/hil_ci.light.svg) | one scenario file runs on the ISS and the RTL in CI; the board backend is written, not run on hardware |

When Cleo helps at all (hard IP and line parts present or missing): [four cases](diagrams/01_concepts/four_cases.light.svg).

### 7.4 IO usage per protocol

Only the three host-link pins are fixed; every other pad is assigned by the program at load time. These are the defaults of the shipped programs. Every program's pads are in [PROGRAMS](docs/PROGRAMS.md) section 2, the [program index](diagrams/DIAGRAMS.md#program-index) and [PINS](docs/spec/PINS.md).

| Pins | Use | Pins | Use |
|---|---|---|---|
| `ui_in[3]`, `uo_out[4]`, `uo_out[5]` | host link RX, TX, ready (fixed) | `uio[4]` | CAN (open-drain) |
| `uo_out[0]`, `ui_in[7]` (+ `uo_out[1]`, `ui_in[2]`) | UART TX, RX (+ RTS, CTS) | `uo_out[2]` | WS2812 data |
| `uio[0]`–`uio[3]` | SPI CS, MOSI, MISO, SCK | `uo_out[3]`, `ui_in[4]` | Manchester TX, RX |
| `uio[6]`, `uio[5]` | I2C SCL, SDA (open-drain) | `uio[0]`, `uio[1]`, `uio[2]` | 10BASE-T TXP, TXN, RXD (Pmod) |

### 7.5 Writing your own protocol

1. Start a work folder from the template: `python3 sw/trial/new_protocol.py --dry <name>` writes a program, a design note, an ISS test and an RTL test from [sw/trial/template](sw/trial/template) and adds the RTL test to `test/Makefile`. The flexibility trial started every drawn protocol this way.
2. Then follow the [4-step walkthrough](#adding-or-modifying-a-protocol-post-silicon-4-steps): write, assemble with the timing check, run on the ISS and the RTL, load into the hardware.
3. To check the result with a third-party decoder, add a sigrok case ([SIGROK](docs/SIGROK.md)).

### 7.6 Power, margins and decoder checks per protocol

| What | Protocols | Where |
|---|---|---|
| Power from a real workload | idle; UART TX + RX with SPI controller; 10BASE-T receive | section 4.1, [POWER](docs/POWER.md) |
| Timing margin plots (clock error, timing sweeps) | UART RX at 16 and 50 clk per bit, SPI target, CAN receiver | [MARGIN](docs/MARGIN.md) |
| sigrok decodes of the RTL pads | 373 cases over the families above: 361 pass, 12 fail with root causes | [SIGROK](docs/SIGROK.md) |

## 8. AI usage

Claude wrote the RTL, code, tests, proofs, programs and documents. The author set the requirements and rules, chose the architecture, made the 65 logged judgement calls, ran the pushes and CI, and checked the evidence through test results and review reports, not by reading every RTL line. Details: [AI_USAGE](docs/AI_USAGE.md), prompts in [docs/ai/](docs/ai/PROMPT-LIST/prompts.md).

### 8.1 Stage timeline

| Stage | Dates (2026) | Model | Outcome |
|---|---|---|---|
| 0 kit and plan | before 14 Nov | Claude in a claude.ai chat | CLAUDE.md, agents, phase commands, phase plan |
| 1–3 requirements, architecture, spec, review | 14–20 Nov | Opus 5.5 (1); Fable 5.2, max effort (2a, 2b, 3) | REQUIREMENTS; three candidates, Cleo chosen with changes; ARCH, ISA, isa.yaml, PINS, HOSTIF; ISA trimmed |
| 4–5 assembler, ISS, skeleton | 14–20 Nov | Opus 5.5 | assembler with static bound, cycle-accurate ISS, bus models; first GDS runs |
| 6 RTL | 14–20 Nov | Opus 5.5, Fable 5.2 | all blocks, engine lockstep with the ISS, full chip, first green layout |
| 7 protocols | 14–20 Nov | Opus 5.5 | UART, SPI, I2C, WS2812, Manchester, CAN in lockstep; 18 Nov RTL freeze |
| 8–10 sign-off, write-up, v1 | 14–20 Nov | Opus 5.5 | formal proofs (found reset bug D109), timing closure, gate level; v1 on 20 Nov |
| 11 v2, one terminal | 24–29 Nov | Opus 5.5 | SRAM retry (shipped), fault variants, JTAG, SWD, SWO, PS/2, MDIO, MII |
| 12 second terminal joins | 30 Nov – 5 Dec | Opus 5.5, Sonnet 5.5 | Ethernet design, formal and CI hardening, UART / SPI / I2C / USB families |
| 13 rtl-v2 and interop | 6–10 Dec | Opus 5.5, Sonnet 5.5 | Ethernet receive RTL, prefetcher (later removed), families 11 and 12, OpenOCD and USB/IP |
| 14 Gate 2 | 11–15 Dec | Opus 5.5, Sonnet 5.5 | sharded gate-level CI, tag `rtl-freeze`, ARP over TAP |
| 15 sign-off checks | 16 Dec | Opus 5.5, Sonnet 5.5 | netlist equivalence, SDF simulation, activity power, FPGA port |
| 16 trial and final review | 16–20 Dec | Opus 5.5, Sonnet 5.5 | flexibility trial, biphase-mark protocols, Arty S7-25 board results, review fixes |

Subagents: Haiku 5.5 ran tests and fetched web pages; reviewers used the calling model. From 20 Nov to 20 Dec, 372 of the 751 commits on main carry an Opus 5.5 co-author line and 283 a Sonnet 5.5 line. The history before 20 Nov was squashed. Token counts (self-reported, stages 1–9 only): 5.7 M output tokens, 503 M cache-read tokens ([AI_USAGE section 3](docs/AI_USAGE.md#3-tokens-method-and-totals-self-reported-local-logs)).

### 8.2 Where the AI went wrong

[LLM_FAILURES](docs/ai/LLM_FAILURES.md) lists 25 failures with evidence, 6 of them false claims. The five most costly, ranked by lost time and risk (a judgement):

1. **F01, SRAM misdiagnosis.** An LVS failure was blamed on supply pin names, and the macro was dropped. In fact the macro's supply pins had never been connected. The chip spent 9 days on a quarter of the memory, until the author asked for a retry.
2. **F02 / P04, prefetcher.** It was planned at about 6k µm², built at about 10.7k µm², and failed slow-corner setup on the default 50 MHz path. 20 commits were reverted.
3. **F03, unsharded gate-level CI.** One job held every test. More than 14 h of runner time was lost in the week of the merge gate.
4. **F05, unsound timing bound.** The assembler's static bound, the chip's main guarantee, was wrong three times before exhaustive sweeps checked it.
5. **F04, slew violations in a green run.** The sign-off run had 15 slew and 2 capacitance violations that no check read. A green flow is not sign-off.

### 8.3 Languages, tools, libraries and hardware

| Area | Used |
|---|---|
| Languages | Verilog-2005 (RTL), Python 3.11 (assembler, ISS, tests, scripts), MicroPython (RP2350 host), Cleo assembly (programs), OCaml with Hardcaml (translation), Tcl (flow and power scripts), YAML (ISA, scenarios, CI) |
| ASIC flow | Tiny Tapeout IHP template, LibreLane 3.1.0rc1 with OpenROAD and OpenSTA, KLayout, Netgen, IHP SG13 PDK e73adb4, IHP 512 x 16 SRAM macro |
| Verification | cocotb, Icarus Verilog, Verilator, Yosys, SymbiYosys, pytest, sigrok-cli 0.7.2, OpenOCD 0.12.0+dev, Linux USB/IP and TAP devices, rp2040-pio-emulator (reference only) |
| FPGA and hardware | Vivado, openFPGALoader; Digilent Arty S7-25 (run) and Arty A7-100T (built, untested); USB logic analyser |
| AI | Claude Code with Fable 5.2, Opus 5.5, Sonnet 5.5, Haiku 5.5; a claude.ai chat for the plan |

### 8.4 What we changed beyond the AI's first version

Taken from [DECISIONS](docs/DECISIONS.md) and [LLM_FAILURES](docs/ai/LLM_FAILURES.md):

| Change | What came first | Decision |
|---|---|---|
| strict time-division memory access | fixed priority E0 > E1 > E2 > E3 (D010) | D017, D018 |
| ISA trimmed: `stgl`, `sbc`, `swap`, `not`, `wcfg SIG` removed | the full Phase 2b ISA | D048 |
| SRAM macro retried, fixed and shipped | the macro given up for a 128-word flip-flop memory (F01) | D128, D131 |
| pads load the registered pin state (+1 clk) | a flow-side fix of the failing path | D081 |
| arming bound made sound: prefetch credited only with `.assume` | a bound that credited prefetch implicitly (F05) | D100 |
| gate-level sign-off runs every test | 26 of 45 tests skipped while 45/45 was reported (F10) | D123 |
| prefetcher time-boxed, then removed | a prefetcher that broke the 50 MHz rating (F02) | D431, D438 |
| CAN resynchronisation fix required to have a test | the finding treated as a nit (F13) | D521, D524 |

## 9. Reproduce, licence and credits

The simulation, assembler and tests run on a PC. The demo-board steps are written but have not yet run on a demo board.

### 9.1 Quick start

Needs Python 3.11+, Icarus Verilog, Verilator and Yosys; formal also needs the OSS CAD Suite.

```sh
git clone https://github.com/NotCleo/JS-PE && cd JS-PE
python3 -m venv .venv && . .venv/bin/activate
pip install -r test/requirements.txt
make check       # quick: freeze, lint, structure, ISA files, doc lint, checksums
make lint        # Verilator lint
make struct      # yosys structure check: no combinational loops, no latches
make swtest      # assembler and simulator tests
make test        # system tests, RTL against the simulator
make formal B=arb
```

One program end to end (the [4-step walkthrough](#adding-or-modifying-a-protocol-post-silicon-4-steps)):

```sh
mkdir -p build && python3 sw/jspe_asm.py -D CLK_HZ=50000000 docs/spec/programs/uart_tx.s -o build/uart_tx
python3 -m pytest -q sw/tests/test_uart.py -k tx_rates
make test-par M=test_uart J=4
```

Run a scenario: programs, pins, stimulus and expected traffic in one YAML file, with conflicts rejected before load.

```sh
make scenario S=scenarios/uart_echo.yaml               # ISS: PASS/FAIL per expectation
make scenario S=scenarios/uart_echo.yaml BACKEND=rtl   # same file on the RTL (cocotb, lockstep with the ISS)
make scenario S=scenarios/can_uart.yaml BACKEND=board  # build/can_uart.json + .bin for host/scenario_board.py
```

`make help` lists every target. `scripts/fresh_clone_check.sh` runs the quick checks on a fresh clone, plus the RTL freeze, checksums and CI status, in under a minute. Other targets: `make unit B=<module>` (block tests; `make unit-all` runs every block), `make area`, `make mutate B=<block>`, `make gl-all` (gate level). `MEM=flop` builds the 128 x 16 flip-flop fallback (assemble with `--mem 128`).

### 9.2 On the demo board

None of this has run on a demo board yet; the same sequence runs against the RTL in the tests. The full guide is [DEMO_BOARD](docs/DEMO_BOARD.md). The cold start is in [HOST_INTERFACE 10](docs/HOST_INTERFACE.md) and [host/coldstart.py](host/coldstart.py).

```sh
python3 sw/jspe_asm.py -D CLK_HZ=48000000 \
    docs/spec/programs/uart_tx.s docs/spec/programs/uart_rx.s -o uart
```

```console
$ mpremote cp uart.bin host/jspe.py :
$ mpremote run host/examples/uart.py
```

`sync()` checks the chip ID. `load("x.bin")` checks the image's clock, writes and reads back the program, sets up the pads and starts the engines. `send`, `recv` and `poll` exchange data, events and errors. To switch protocol, load another image; engines you don't replace keep running. Demos for every family are in [host/examples/](host/examples/README.md), whose table says which ones need outside hardware.

### 9.3 Licence and credits

- Licence: [Apache-2.0](LICENSE).
- Thanks to Jane Street for the competition and the shuttle, and to Tiny Tapeout and IHP for the template, the flow and the process. Thanks also to the open-source EDA tools (LibreLane/OpenROAD, Yosys, SymbiYosys, Icarus Verilog, Verilator, cocotb), to Ken Pettit's IHP SRAM macro walkthrough, and to Anthropic's Claude.
- Code identifiers use the prefix `jspe_` (the project's working name); the chip is Cleo.

### 9.4 Glossary

| Term | Meaning |
|---|---|
| engine | one of four identical units that hold and execute one instruction at a time (E0–E3) |
| guard | the event an instruction waits for: `@tick`, `@rise p0`, `@hrx`, …; written `guard : operation` |
| slot map | which engine owns each of the four memory slots; it fixes every engine's fetch time |
| arming bound | the assembler's worst-case clocks from one guard firing to the next being armed; `.deadline` turns it into an error |
| host link | the 3-pin UART-style link to the RP2350 that loads programs and carries data |
| ISS | instruction-set simulator, the cycle-accurate Python model of the chip ([sw/jspe_iss.py](sw/jspe_iss.py)) |
| lockstep | RTL and ISS run together, and every output pad is compared in every clock |
| GL | gate level: simulation of the post-layout netlist with the IHP cell models |
| X start-up | a gate-level run where every flip-flop starts unknown; the models keep X values that silicon would not have |
| Pmod | a small plug-in board on the demo board's connectors |
