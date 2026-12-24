![](../../workflows/gds/badge.svg) ![](../../workflows/docs/badge.svg) ![](../../workflows/test/badge.svg) ![](../../workflows/verify/badge.svg)

# Cleo

<!-- the date is the day the form is sent; the tag, not main, is the judged version -->
> **Submitted to the Jane Street Protocol Emulator ASIC competition on 24 Dec 2026, judged version: tag [submission-v1](https://github.com/NotCleo/JS-PE/releases/tag/submission-v1).** Cleo is NotCleo's entry, developed in this repository since 20 Nov 2026; full commit and CI history public. Licensed under Apache-2.0: copies must keep this notice and the [LICENSE](https://github.com/NotCleo/JS-PE/blob/main/LICENSE) file.

<a id="1-summary"></a>

## 1. Cleo: a programmable protocol emulator ASIC

- **A protocol is a program, not a block.** Cleo is a Tiny Tapeout chip (IHP SG13 130 nm, 8x4 tiles, rated 50 MHz). Four engines each hold one `guard : operation` instruction and act in the clock its event arrives, so a pin edge becomes a pin change 3–4 clocks later.
- **It runs protocols nobody designed in.** Beyond the brief's UART, SPI and I2C, the same frozen RTL runs CAN, USB low speed, 10BASE-T, JTAG, SWD and more as programs: 130 program rows in 16 families. After the freeze, five protocols were drawn at random for a [flexibility trial](docs/FLEXIBILITY_TRIAL.md): 4 of 5 passed; LPC failed only the sigrok decoder check. A new protocol takes [4 steps](#adding-or-changing-a-protocol-after-tape-out).
- **Signed off as a hand-off would be.** Setup and hold are met in all three corners, and DRC, LVS, antenna and the TT precheck are clean. 191 system tests pass on the post-layout netlist, and the netlist is proven equivalent to the RTL. There is no silicon yet, and no hardware result is claimed.

*Results on the frozen design (tag `rtl-freeze`), 20 December 2026:*

| Item | Result | Source |
|---|---|---|
| Process, size, clock | IHP SG13 CMOS5L 130 nm, 8x4 tiles, rated 50 MHz | [info.yaml](info.yaml), [gds.yaml](.github/workflows/gds.yaml) (`ihp-sg13cmos5l`) |
| Timing, 3 corners | least setup slack 2.059 ns (slow), least hold slack 0.104 ns (fast), total negative slack 0 | [final sign-off run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595), [4.1](#41-sign-off-results) |
| Area | 41.1 % of the core, SRAM macro included (limit 60 %) | [final sign-off run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595) |
| Physical checks | DRC 0, LVS 0 differences, antenna 0, TT precheck pass | [final sign-off run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595) |
| Power, typical corner, 50 MHz (Gate 2 netlist, same `src/`) | 10.78 mW idle, 11.32 mW UART + SPI | [power run](https://github.com/NotCleo/JS-PE/actions/runs/50610223642), [POWER](docs/POWER.md) |
| Assembler and simulator tests | 4 085 pass | [verification run](https://github.com/NotCleo/JS-PE/actions/runs/51518109734) |
| System and block tests | RTL 193/193; gate level 191/191 (the 2 use-case tests run at gate level in the final gds run); 65 block tests | [system-test run](https://github.com/NotCleo/JS-PE/actions/runs/51518109739), [gate-level run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595) |
| Formal | 232 properties proven, 329 covers reached | [verification run](https://github.com/NotCleo/JS-PE/actions/runs/50610209062) |
| Netlist equivalence (Gate 2 netlist, same `src/`) | 2 691 + 18 functions proven equal to the RTL | [netlist-equivalence run](https://github.com/NotCleo/JS-PE/actions/runs/50610219945), [NETLIST_EQUIV](docs/NETLIST_EQUIV.md) |
| Flexibility trial | 4 of 5 drawn protocols passed (LPC: sigrok check) | [FLEXIBILITY_TRIAL](docs/FLEXIBILITY_TRIAL.md) |

| Resource | What's in it | Link |
| :--- | :--- | :--- |
| Diagram gallery | numbered diagrams of the architecture, the protocols, applications and verification, the labelled chip layout, a highlights video and an animation of the project history | https://notcleo.github.io/cleo-gallery/ |
| GDS viewer | Cleo's layout in 3D in the browser, all layers | [Tiny Tapeout GDS viewer](https://gds-viewer.tinytapeout.com/?pdk=ihp-sg13cmos5l&model=https%3A%2F%2Fnotcleo.github.io%2FJS-PE%2Ftinytapeout.oas) |
| GDS Explorer | Cleo's layout extracted and simulated in the browser: highlight nets (clk, power), drive clk/rst_n/ena and the inputs, watch the outputs | [Tiny Tapeout GDS Explorer](https://gds-explorer.tinytapeout.com/viewer?file=https%3A%2F%2Fnotcleo.github.io%2FJS-PE%2Ftinytapeout.oas&pdk=ihp-sg13cmos5l) |
| Challenge | the Jane Street protocol emulator ASIC competition: rules and judging | https://blog.janestreet.com/protocol-emulator-asic-competition/ |
| Slides | walkthrough of the whole project (PDF) | [docs/slides/cleo.pdf](docs/slides/cleo.pdf) |

Using Cleo in the GDS Explorer (a transistor-level simulation of the layout in your browser, not the chip):

- In *Circuit Monitor*, click `ena` to 1, leave *Auto Clock* on and press play.
- Reset: with the clock running, hold `rst_n` at 0 for a few clocks, then click it to 1.
- After reset `uo_out[4]` (H_TX, the host link's output) idles high and `uo_out[5]` (H_RDY) is 0, so `uo_out` shows 0x10. No program is loaded yet, so the protocol pins stay quiet.
- It is slow: Cleo has 33 473 standard cells, and the page simulates every transistor. Lower *Speed* if the page stops responding.

![Cleo's layout in the Tiny Tapeout GDS viewer](docs/images/floorplan.jpeg)

*Cleo's layout in the Tiny Tapeout GDS viewer, in its colours: the 512 x 16 SRAM is at bottom left, logic in the middle and fill cells on the right (`src/` = tag `rtl-freeze`).*

![Labelled layout of Cleo: the GDS picture with the area of each block outlined and the pins on the top edge](diagrams/layout/layout_map.png)

Regions: cells of each block in the placed design ([final sign-off run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595)), drawn by [scripts/layout_map.py](scripts/layout_map.py) over the picture above. Each 20 µm square belongs to the block with the most cells in it; a label counts all cells of its block, also the few outside its area.

| Engine | Cells | FFs | Share of logic cells |
|---|---|---|---|
| E0 | 5 671 | 378 | 16.9 % |
| E1 | 5 644 | 378 | 16.9 % |
| E2 | 5 809 | 378 | 17.4 % |
| E3 | 5 627 | 378 | 16.8 % |

each: sequencer, timer, shifter, ALU, four logical pins

| Block | What it does | Cells (FFs) | Share |
|---|---|---|---|
| Host link | serial framing, commands, registers, byte streams | 2 452 (242) | 7.3 % |
| FIFOs x8 | 4-entry byte FIFO, one in and one out per engine | 2 413 (304) | 7.2 % |
| Pins | input synchronizers and filter, pad ownership, output flip-flops | 1 450 (196) | 4.3 % |
| Ethernet RX | 10BASE-T receiver: finds the frame, stores it in the memory ring | 2 155 (196) | 6.4 % |
| LFSR | shared 32-bit shift register for CRCs | 830 (65) | 2.5 % |
| Feeder | copies bytes from memory into one engine's FIFO | 423 (46) | 1.3 % |
| Arbiter | four time slots for the memory port | 266 (2) | 0.8 % |
| Flags | eight flags shared by engines and host | 142 (8) | 0.4 % |
| SRAM macro + pin cells | program and table memory, 512 x 16 | 1 macro + 126 (0) | 0.4 % |
| Clock tree and reset | clock buffers and reset flip-flops, spread over the whole chip | 455 (2) | 1.4 % |

100 % = 33 463 assigned logic cells with 2 573 flip-flops, without the SRAM macro; 10 antenna diodes make up the 33 473 standard cells of the design. Flip-flops are assigned to a block by register name, the other cells by the flip-flops they connect to, so counts at the borders between blocks are close, not exact.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/01_concepts/architecture.dark.svg">
  <img alt="Cleo architecture: pin plane, host link, FIFOs, arbiter, SRAM, feeder, four engines, shared flags and LFSR, Ethernet receiver, with 27 numbered connections" src="diagrams/01_concepts/architecture.light.svg">
</picture>

*Every block and connection above is an instance or a port in [src/](src/tt_um_notcleo_jspe.v); the steps are also [a table](diagrams/DIAGRAMS.md#cleo-architecture-blocks-and-connections-of-the-rtl).*

Counts as of 2026-12-24 (`src/` = tag `rtl-freeze`), all passing: 4 085 assembler and simulator tests, 232 formal properties and 329 covers in [verification run](https://github.com/NotCleo/JS-PE/actions/runs/51518109734); 193 system tests at RTL (15 of them trial tests) and 65 block tests in [system-test run](https://github.com/NotCleo/JS-PE/actions/runs/51518109739); gate level 191/191 (the 2 use-case tests run at gate level in the final gds run) in [gate-level run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595); SDF, netlist equivalence and power in [SDF timing run](https://github.com/NotCleo/JS-PE/actions/runs/50610217136), [netlist-equivalence run](https://github.com/NotCleo/JS-PE/actions/runs/50610219945) and [power run](https://github.com/NotCleo/JS-PE/actions/runs/50610223642). Any other count below belongs to the older run named with it.

The long version is the [write-up](docs/WRITEUP.md). Everything not claimed is listed in [LIMITS](docs/LIMITS.md).

## 2. The challenge

From the Jane Street post (linked at the top) and the [Tiny Tapeout competition page](https://tinytapeout.com/competitions/jane-street-tt-protocol-emulator/):

1. Build an open-source, reprogrammable protocol-emulator ASIC on IHP 130 nm through Tiny Tapeout, in at most 8x4 tiles. UART, SPI and I2C come first; low-speed USB and 10 Mbit Ethernet are stretch goals. AI tools are allowed if the write-up describes how they were used.
2. Deliver a public repository with RTL, tests, a passing GDS and precheck, architecture and ISA documents, an assembler with example programs for each protocol, and a verification write-up. Gate-level simulation is strongly recommended.
3. The judging has no fixed weights, but flexibility comes first: "can the chip be reprogrammed to support protocols it wasn't designed for?" Then come the protocols shown, unique capabilities, and the design and verification approach. The write-up is "weighed heavily", including how easy it is to read.

## 3. README map

| Section | What it covers |
|---|---|
| [4. Deliverables](#4-deliverables) | sign-off tables with run links, what is handed over and where, how to try it on the demo board, extra hardware, the Hardcaml copy, repository map |
| [5. Architecture and ISA](#5-architecture-and-isa) | block diagram, RTL files, ISA reference card, design choices, strengths and limits, flexibility after the freeze and the flexibility trial, adding a protocol in 4 steps, cycle counts |
| [6. Verification and sign-off](#6-verification-and-sign-off) | every method with its tool, what it proves and its result; what each method catches that the others miss |
| [7. Protocols](#7-protocols) | how a protocol runs, every family with its programs, application diagrams, pins, writing your own protocol |
| [8. AI usage](#8-ai-usage) | stages and models, where the AI went wrong, tools used, what we changed after the AI's first version |
| [9. Reproduce, licence and credits](#9-reproduce-licence-and-credits) | commands for a fresh clone, demo-board steps, licence, credits, [glossary](#94-glossary) |

## 4. Deliverables

### 4.1 Sign-off results

Final runs, all green: [final sign-off run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595), [SDF timing run](https://github.com/NotCleo/JS-PE/actions/runs/50610217136), [netlist-equivalence run](https://github.com/NotCleo/JS-PE/actions/runs/50610219945) and [power run](https://github.com/NotCleo/JS-PE/actions/runs/50610223642). Their `src/` is tag `rtl-freeze`, and their numbers equal the Gate 2 sign-off ([that run](https://github.com/NotCleo/JS-PE/actions/runs/49389605957)); sdf, neteq and power check the netlist of that Gate 2 run. The flow is the TT action `ttihp27a` (LibreLane 3.1.0rc1), with the IHP SG13 PDK.

**Timing.** Static timing at 20 ns (50 MHz). Total negative slack is 0 in every corner ([final sign-off run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595), `final/metrics.json`).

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

**Power.** Activity from gate-level simulation of real workloads, read by OpenSTA. The numbers are from [POWER](docs/POWER.md), which also has the fast corner and every scenario: [power run](https://github.com/NotCleo/JS-PE/actions/runs/50610223642) for the first four rows, [power run](https://github.com/NotCleo/JS-PE/actions/runs/51510109902) for the others.

| Workload | Slow corner | Typical corner | Clock |
|---|---|---|---|
| flow figure, default activity | 8.63 mW | 10.86 mW | 50 MHz |
| idle, link synchronised | 8.72 mW | 10.78 mW | 50 MHz |
| UART TX + RX at 1 Mbaud and SPI at 6.25 MHz | 9.11 mW | 11.32 mW | 50 MHz |
| 10BASE-T receive into the RX ring | 7.08 mW | 8.76 mW | 40 MHz |
| program load over the host link | 8.74 mW | 10.83 mW | 50 MHz |
| UART transmitter, 1 Mbaud | 8.71 mW | 10.80 mW | 50 MHz |
| UART receiver, 1 Mbaud | 8.73 mW | 10.82 mW | 50 MHz |
| SPI controller, 6.25 MHz | 9.00 mW | 11.17 mW | 50 MHz |
| SPI target, 1 MHz | 8.71 mW | 10.80 mW | 50 MHz |
| I2C controller, 400 kHz | 8.86 mW | 10.98 mW | 50 MHz |
| I2C target, 400 kHz | 8.71 mW | 10.79 mW | 50 MHz |
| CAN 2.0A, 500 kbit/s | 8.88 mW | 11.02 mW | 50 MHz |
| USB low speed device | 8.66 mW | 10.74 mW | 48 MHz |
| 10BASE-T transmit | 7.14 mW | 8.86 mW | 40 MHz |

Idle costs 95 % of busy, because there is no clock gating (a project rule). Glitches, pads and the board are not counted.

**Physical checks.**

| Check | Result | Source |
|---|---|---|
| DRC (KLayout, after routing) | 0 | gds run, metrics |
| LVS (Netgen) | 0 differences | same |
| Antenna | 0 violating nets | same |
| Tiny Tapeout precheck | pass | gds run, precheck job |
| IR drop | hand estimate: 4.2 % VDD + VSS worst (2.1 % per net; limit 5 %); OpenROAD's PSM: 0.38 mV, rails and vias only, optimistic | [IR_DROP](docs/IR_DROP.md) |

**Sign-off that the TT flow does not give.** These are our own CI jobs.

| Check | What it proves | Result | Run |
|---|---|---|---|
| Netlist equivalence (yosys) | the routed netlist computes the RTL | 2 691 output and next-state functions and 18 reset functions proven; 20 of 20 planted netlist errors caught | [netlist-equivalence run](https://github.com/NotCleo/JS-PE/actions/runs/50610219945), [NETLIST_EQUIV](docs/NETLIST_EQUIV.md) |
| SDF timing simulation | the netlist works with slow-corner layout delays | 10 of 10 tests pass, 0 setup, hold or width violations; least margins 8.492 ns setup, 0.810 ns hold | [SDF timing run](https://github.com/NotCleo/JS-PE/actions/runs/50610217136), [SDF_SIM](docs/SDF_SIM.md) |
| Gate-level simulation | the system tests on the post-layout netlist | 191/191 with random power-up, in 8 shards (the 2 use-case tests run in the final gds run) | [gate-level run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595) |
| Formal (SymbiYosys) | block properties from the spec, for all reachable states | 232 formal properties proven, 329 covers reached, 15 blocks; 327 of 332 mutants caught, 5 equivalent | [verification run](https://github.com/NotCleo/JS-PE/actions/runs/50610209062), [mutation run](https://github.com/NotCleo/JS-PE/actions/runs/50354262902) |

Tags: `rtl-freeze` is the RTL of every result here, and a CI job on main fails if `src/` differs from it. The final run against the Gate 2 sign-off, older sign-off points (`signoff-v1`, `rtl-freeze-g1`) and the flip-flop memory option: [VERIFICATION section 4](docs/VERIFICATION.md#4-timing-physical-and-power-sign-off).

### 4.2 What we hand over

| Deliverable | Where |
|---|---|
| RTL: 19 Verilog-2005 modules, one per file | [src/](src); encodings generated from [isa.yaml](docs/spec/isa.yaml) |
| Constraints | [src/config.json](src/config.json) (clock, die, macro, repair margins); resolved SDC (LibreLane's default, no hand-written SDC) in [files/05_CONSTRAINTS](files/05_CONSTRAINTS/README.md) |
| Gate-level netlist, GDS, LEF, OAS | artifacts `tt_submission` and `GDS_logs` of [final sign-off run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595) |
| Flow reports, every step | [files/](files/README.md): one folder per flow step, from the PDK to the TT precheck, each listing its files |
| Datasheet | [docs/info.md](docs/info.md), [info.yaml](info.yaml) |
| Spec | [docs/spec/](docs/spec): REQUIREMENTS, ARCH, ISA + isa.yaml, PINS, HOSTIF, VERIF_PLAN |
| Tests and proofs | [test/](test) (cocotb system and block tests), [sw/tests/](sw/tests) (ISS, assembler, bus models), [formal/](formal/RESULTS.md) |
| Toolchain | [sw/jspe_asm.py](sw/jspe_asm.py) assembler, [sw/jspe_iss.py](sw/jspe_iss.py) cycle-accurate simulator, [sw/gen_isa.py](sw/gen_isa.py), [host/jspe.py](host/jspe.py) MicroPython host library |
| Programs | [docs/spec/programs/](docs/spec/programs), indexed in [PROGRAMS_BY_PROTOCOL](docs/PROGRAMS_BY_PROTOCOL.md) (130 rows) |
| Hardcaml translation | [src_hardcaml/](src_hardcaml/README.md) (section 4.5) |
| Documents | [WRITEUP](docs/WRITEUP.md), [VERIFICATION](docs/VERIFICATION.md), [LIMITS](docs/LIMITS.md), [DECISIONS](docs/DECISIONS.md), [LOG_INDEX](docs/LOG_INDEX.md) (every CI run behind a number) |
| Diagrams | [diagrams/](diagrams/DIAGRAMS.md) (63, light and dark SVG, each with its steps as a table; plus schematics and wiring guides), [labelled layout](diagrams/layout/layout_map.png) |

### 4.3 Try it

**Tiny Tapeout demo board: written, not yet run (the chip is not made).** The script runs against the ISS in CI at 50, 48, 40 and 25 MHz ([sw/tests/test_demo_board.py](sw/tests/test_demo_board.py)). The echo script runs at 50 MHz, while the demos in [host/examples/](host/examples/README.md) run at 48 MHz (eth_arp.py at 40 MHz), so build each image at its demo's clock. Step by step: [DEMO_BOARD](docs/DEMO_BOARD.md). Diagrams: [loading a program](diagrams/01_concepts/cleo_load.light.svg), [how a protocol runs](diagrams/03_protocols/how_a_protocol_runs.light.svg).

1. Select and clock the project: `tt.shuttle.tt_um_notcleo_jspe.enable()`, `tt.clock_project_PWM(50_000_000)` (40 MHz for Ethernet images). Then `machine.freq(f, f)` makes the link UART exact.
2. Build the image on the PC with the same clock, then copy and run the echo script: the commands are in [section 9.2](#92-on-the-demo-board).
3. Expected output: `SYNC ok, ID 0x4A10`, then the echo lines in [DEMO_BOARD section 10](docs/DEMO_BOARD.md#10-what-you-should-see).

**Hardware required**

| Item | Needed for | Link |
|---|---|---|
| Tiny Tapeout demo board (RP2350) with the Cleo chip | everything on the ASIC | [TT demo board guide](https://tinytapeout.com/guides/get-started-demoboard-etr/) |
| PC with Python 3.11+ | assembler, simulator, tests | — |

### 4.4 External parts per protocol

A protocol that is not in the table needs no part: UART, SPI with one chip select, Manchester, JTAG and quadrature connect directly at 3.3 V. All I/O is 3.3 V, there are no on-chip pull-ups, and only `uio` pads can be open drain. None of these circuits has been built.

| Protocol | External parts needed |
|---|---|
| I2C, SMBus | 2 pull-ups to 3.3 V: 4.7 kΩ (400 kHz), 2.2 kΩ for long wires or 1 MHz |
| SPI with four chip selects (`NCS=4`) | 4.7 kΩ pull-up on each CS line |
| Quad SPI flash | Pull-ups on IO2 and IO3 |
| SD card (SPI mode) | 3.3 V card socket, pull-up on MISO |
| RS-485, Modbus RTU, DMX512, PROFIBUS | 3.3 V RS-485 transceiver, DE and /RE both on `uo_out[1]` |
| RS-232 | RS-232 level transceiver |
| LIN | LIN transceiver with 3.3 V logic, 12 V bus supply |
| MIDI | Current-loop driver (OUT), opto-isolator (IN) |
| IrDA SIR | SIR transceiver (LED driver and receiver) |
| Single-wire UART, UPDI, SDI-12 | Pull-up on the wire; SDI-12: 5 V translator that follows the pad direction |
| ISO 7816 smart card | Card socket, pull-up on I/O, 3 V card supply |
| CAN with a transceiver (`XCVR=1`) | 3.3 V CAN transceiver (not a 5 V-only part), 10 kΩ pull-up on TXD, 120 Ω termination at each end of the bus |
| CAN bench bus, no transceiver | 1 pull-up, 2.2 kΩ to 3.3 V |
| SAE J1850 (VPW, PWM) | J1850 bus transceiver |
| WS2812, SK6812 strip at 5 V | 74AHCT1G125 buffer (OE to GND), 330 Ω series resistor, 5 V supply with ≥ 470 µF |
| APA102, servo, PPM, DShot, SENT output at 5 V | 74AHCT buffer, 5 V supply |
| 1-Wire, DHT22 | 4.7 kΩ pull-up to 3.3 V |
| HDMI-CEC | 27 kΩ pull-up to 3.3 V, series protection, HDMI connector |
| PS/2 | A pull-up on CLK and on DATA |
| TM1637 display, SWIM | Pull-up to 3.3 V on the data wire (DIO, SWIM) |
| SWD | Pull-up on SWDIO |
| MDIO | 1.5 kΩ pull-up on MDIO |
| MII transmit, 10 Mbit/s | MII PHY chip, pull-down on TX_EN |
| LPC bus, SEGA Maple | Pull-ups on LAD[3:0]; Maple: on both lines |
| Infrared remote control | Transmit: IR LED with a transistor driver; receive: 3.3 V demodulating receiver module (36 to 40 kHz) |
| HC-SR04, HX711, SENT, Wiegand input from 5 V parts | Divider or level shifter on every 5 V input |
| Wiegand output to a 5 V panel | Open-collector buffer on D0 and D1 |
| DALI | Opto-isolated DALI interface, bus power supply (16 V: never on a pad) |
| PSI5 | Sensor side: current-loop transmitter and sync-pulse comparator; ECU side: current comparator |
| I2S | 3.3 V I2S DAC or ADC module |
| S/PDIF, SMPTE LTC, Differential Manchester | Line driver and line receiver (coax, optical or transformer; LTC: level shifter and comparator) |
| SSI and BiSS-C encoders, IRIG-B | RS-422 driver and receiver |
| SpaceWire | LVDS drivers and receivers |
| EM4100 RFID, Qi backchannel | Sender: load-modulation switch and coil; receiver: coil, envelope detector and comparator |
| USB low speed, device | 2 series resistors 27 Ω, 1.5 kΩ from `uio[6]` to D−, micro-USB connector |
| USB low speed, host | 2 pull-downs 15 kΩ, 5 V on VBUS, USB connector |
| 10BASE-T Ethernet | Pmod with line driver, 1 kΩ pull-downs, comparator with hysteresis, RJ45 with magnetics; designed, not built |

Schematics and wiring pictures for each: [diagram gallery](https://notcleo.github.io/cleo-gallery/#parts).

### 4.5 Hardcaml translation

[src_hardcaml/](src_hardcaml/README.md) holds a hand translation of the frozen RTL into [Hardcaml](https://github.com/janestreet/hardcaml), one OCaml module per Verilog module, with the same ports, hierarchy and instance names. Its stated status: it builds (`dune build`) and prints Verilog for every module. It has **not been simulated** and **not been checked for equivalence** with `src/`. The chip is built from `src/`, not from this folder. The toolchain is OCaml 5.3.0 with Hardcaml v0.17.1, pinned in its `opam` file.

### 4.6 Repository map

```
.
├── src/                          RTL (Verilog-2005), flat as Tiny Tapeout requires
│   ├── tt_um_notcleo_jspe.v      top module
│   ├── jspe_*.v                  the 18 blocks: engine, sequencer, shifter, timer, pins, link, memory, Ethernet RX, ...
│   ├── jspe_isa.vh               instruction encodings, generated from docs/spec/isa.yaml
│   ├── RM_IHPSG13_*.v            empty shell of the IHP SRAM macro, for synthesis
│   └── config.json, pdn_cfg.tcl  flow settings and power grid
├── sw/                           PC tools in Python
│   ├── jspe_asm.py               assembler
│   ├── jspe_iss.py               cycle-accurate simulator (ISS)
│   ├── jspe_lint.py              read-before-write check for programs
│   ├── gen_isa.py, isa_def.py    encodings from isa.yaml
│   ├── pio_emu.py                RP2350 PIO model for the host link
│   ├── tests/                    ISS and assembler tests, independent bus models
│   └── trial/                    flexibility-trial draw and the new-protocol template
├── test/                         simulation of the chip (cocotb)
│   ├── test*.py                  system tests, RTL in lockstep with the ISS
│   ├── unit/                     block tests, one folder per block
│   ├── interop_*.py              Linux and OpenOCD talk to the simulated chip
│   ├── power_gl.py               workloads for the power runs
│   ├── cycles_rtl.py             cycle counts on the RTL against the ISS
│   ├── power_replay.py           recorded host and pad inputs replayed on the netlist, for the power figures
│   ├── sdf_*, gl_rand.v          helpers for the timing and gate-level simulation
│   ├── ihp_sram/                 IHP's simulation model of the SRAM
│   ├── tb.v, Makefile            testbench and make targets
│   ├── sigrok_hook.py            records pads for the sigrok check
│   └── requirements.txt, README.md Python packages; how to run
├── formal/                       SymbiYosys proofs
│   ├── *.sby                     one proof job per block
│   ├── fv_*                      the properties and their environments
│   ├── jspe_fv_isa.vh, equiv_ties.txt encodings and nets the proofs use
│   ├── mutants/                  errors planted to test the proofs
│   └── RESULTS.md, PLAN.md       result per property; plan
├── host/                         code for the RP2350 on the demo board (MicroPython)
│   ├── jspe.py                   loader and streams over the host link
│   ├── scenario*.py              runs the benches in scenarios/, on the PC or the board
│   ├── *.py                      protocol layers on top of the programs
│   └── examples/                 demos, with the demo-board echo script
├── scenarios/                    one YAML per bench: programs, pins, stimulus, expected traffic
├── docs/                         reader documents, one topic per file
│   ├── spec/                     the spec; programs/ = every protocol program and its design note
│   ├── *.md, *.pdf               datasheet, write-up, verification, interfaces, decisions, limits
│   ├── images/                   pictures for the README and the datasheet
│   ├── slides/                   walkthrough slides
│   ├── ai/, history/             process records
│   ├── scenarios/                every program and mode as a list, with the measured cycle counts
│   └── trial_logs/               logs of the flexibility trial
├── diagrams/                     63 numbered flow diagrams, schematics and wiring guides (SVG), indexed in DIAGRAMS.md
│   ├── 0*/, isa/                 the diagrams, by topic
│   ├── layout/                   labelled chip layout and pin headers
│   ├── schematics/, schematics/spice/ external circuit per protocol; three extra SPICE plots with netlists
│   ├── wiring/                   wiring guides with the demo board, not built
│   ├── gen/                      the scripts that draw them
│   └── *.md                      index and plan
├── files/                        one folder per ASIC flow step, from PDK to precheck, naming its files
├── src_hardcaml/                 the same RTL in Hardcaml: builds, not simulated, not equivalence-checked
├── scripts/                      doc lint, cycle counts, sigrok check, gate-level, power, layout and flow helpers
├── .github/                      CI
│   ├── workflows/                test, verify, gds, sdf, neteq, power, docs, interop, hardcaml, freeze, full
│   └── actions/                  shared install steps
├── .claude/                      Claude Code rules, phase commands and subagents
├── .devcontainer/                the toolchain as a container
├── Makefile                      every command; make help lists them
├── info.yaml                     Tiny Tapeout project file: pins, sources, tiles
├── CLAUDE.md, PROGRESS.md        rules and progress log of the AI-assisted work
└── README.md, LICENSE, .gitignore
```

## 5. Architecture and ISA

### 5.1 Block diagram and RTL files

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/01_concepts/architecture.dark.svg">
  <img alt="Cleo architecture: pin plane, host link, FIFOs, arbiter, SRAM, feeder, four engines, shared flags and LFSR, Ethernet receiver, with 27 numbered connections" src="diagrams/01_concepts/architecture.light.svg">
</picture>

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

<!-- isa_card.py: begin (generated, edit scripts/isa_card.py) -->

16-bit instructions, 6 formats, 67 instructions, 15 configuration registers. One file, [isa.yaml](docs/spec/isa.yaml), generates the assembler tables, the ISS tables and `src/jspe_isa.vh`, and a formal check proves that the RTL decoder matches it. These tables, the figure and the [one-page card](docs/ISA_CARD.md) ([PDF](docs/ISA_CARD.pdf)) are generated from it by [isa_card.py](scripts/isa_card.py), and `--check` fails on any difference. Full reference: [ISA_REFERENCE](docs/ISA_REFERENCE.md). Normative text: [spec/ISA.md](docs/spec/ISA.md).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/isa/formats.dark.svg">
  <img alt="Cleo instruction formats: bit fields of every encoding" src="diagrams/isa/formats.light.svg">
</picture>

**Pin and shift unit**

| instruction | encoding | operation | description |
|---|---|---|---|
| `pK <- a, pJ <- b, shin` | `0ppa aaqb bsrr gggg` | `pK <- a; pJ <- b; s: S <- shift(S, bin)` | pin actions, shift-in, micro-loop (rr) |
| `smp` | `1101 1000 0010 gggg` | `B, PAR, RUN <- tap(bin)` | sample the input pin, no shift |
| `wrst` | `1101 1000 0011 gggg` | `N <- 0; PAR <- podd; RUN <- 0` | restart the shifter word |

**Control flow**

| instruction | encoding | operation | description |
|---|---|---|---|
| `jlo pK, label` | `100p prrr rrrr gggg` | `if pK == 0: PC <- PC + 1 + sext(rel7)` | jump if logical pin pK is 0 |
| `jhi pK, label` | `101p prrr rrrr gggg` | `if pK == 1: PC <- PC + 1 + sext(rel7)` | jump if logical pin pK is 1 |
| `jmp label` | `1100 0000 0rrr rrrr` | `PC <- PC + 1 + sext(rel7)` | jump (relative, folded by the prefetcher) |
| `jz / jnz label` | `1100 0001 nrrr rrrr` | `if Z: PC <- PC + 1 + sext(rel7)`; n = 1 tests `!Z` | jump if Z (n = 1: if not) |
| `jc / jnc label` | `1100 0010 nrrr rrrr` | `if CY: PC <- PC + 1 + sext(rel7)`; n = 1 tests `!CY` | jump if CY (n = 1: if not) |
| `jb / jnb label` | `1100 0011 nrrr rrrr` | `if B: PC <- PC + 1 + sext(rel7)`; n = 1 tests `!B` | jump if the last bit B is 1 (n = 1: if not) |
| `jpar / jnpar label` | `1100 0100 nrrr rrrr` | `if PAR: PC <- PC + 1 + sext(rel7)`; n = 1 tests `!PAR` | jump if parity PAR is 1 (n = 1: if not) |
| `jrun / jnrun label` | `1100 0101 nrrr rrrr` | `if RUN: PC <- PC + 1 + sext(rel7)`; n = 1 tests `!RUN` | jump if the run limit is reached (n = 1: if not) |
| `jw / jnw label` | `1100 0110 nrrr rrrr` | `if N != 0: PC <- PC + 1 + sext(rel7)`; n = 1 tests `N == 0` | jump if inside a word (N != 0) (n = 1: if not) |
| `jrx / jnrx label` | `1100 0111 nrrr rrrr` | `if hrx: PC <- PC + 1 + sext(rel7)`; n = 1 tests `!hrx` | jump if a host byte is waiting (n = 1: if not) |
| `jtx / jntx label` | `1100 1000 nrrr rrrr` | `if htx: PC <- PC + 1 + sext(rel7)`; n = 1 tests `!htx` | jump if the TX FIFO has room (n = 1: if not) |
| `jc0 / jnc0 label` | `1100 1001 nrrr rrrr` | `if cc0: PC <- PC + 1 + sext(rel7)`; n = 1 tests `!cc0` | jump if condition cell 0 (n = 1: if not) |
| `jc1 / jnc1 label` | `1100 1010 nrrr rrrr` | `if cc1: PC <- PC + 1 + sext(rel7)`; n = 1 tests `!cc1` | jump if condition cell 1 (n = 1: if not) |
| `jovr / jnovr label` | `1100 1011 nrrr rrrr` | `if OVR: PC <- PC + 1 + sext(rel7)`; n = 1 tests `!OVR` | jump if OVR (n = 1: if not) |
| `jmis / jnmis label` | `1100 1100 nrrr rrrr` | `if MIS: PC <- PC + 1 + sext(rel7)`; n = 1 tests `!MIS` | jump if MIS (input != driven bit) (n = 1: if not) |
| `jmp label` | `1111 010a aaaa aaaa` | `PC <- addr9` | absolute jump, folded (isa.yaml: jmpa) |
| `call label` | `1111 011a aaaa aaaa` | `L <- PC + 1; PC <- addr9` | call a subroutine |
| `ret` | `1101 1000 0101 gggg` | `PC <- L` | return from call or call watcher |

**ALU**

| instruction | encoding | operation | description |
|---|---|---|---|
| `add rd, rs` | `1111 0000 00dd dsss` | `rd <- rd + rs` | add |
| `adc rd, rs` | `1111 0000 01dd dsss` | `rd <- rd + rs + CY` | add with carry |
| `sub rd, rs` | `1111 0000 10dd dsss` | `rd <- rd - rs` | subtract (CY = no borrow) |
| `cmp rd, rs` | `1111 0001 00dd dsss` | `flags(rd - rs)` | compare (CY = rd >= rs) |
| `and rd, rs` | `1111 0001 01dd dsss` | `rd <- rd & rs` | bitwise and |
| `or rd, rs` | `1111 0001 10dd dsss` | `rd <- rd \| rs` | bitwise or |
| `xor rd, rs` | `1111 0001 11dd dsss` | `rd <- rd ^ rs` | bitwise exclusive or |
| `tst rd, rs` | `1111 0010 00dd dsss` | `flags(rd & rs)` | test bits |

**Shift and rotate**

| instruction | encoding | operation | description |
|---|---|---|---|
| `shl rd, rs` | `1111 0010 01dd dsss` | `rd <- rs << 1; CY <- rs[15]` | shift left by one |
| `shr rd, rs` | `1111 0010 10dd dsss` | `rd <- rs >> 1; CY <- rs[0]` | shift right by one (logical) |
| `rlc rd, rs` | `1111 0010 11dd dsss` | `rd <- {rs[14:0], CY}; CY <- rs[15]` | rotate left through CY |
| `rrc rd, rs` | `1111 0011 00dd dsss` | `rd <- {CY, rs[15:1]}; CY <- rs[0]` | rotate right through CY |

**Immediate**

| instruction | encoding | operation | description |
|---|---|---|---|
| `li rd, #imm8` | `1110 00dd iiii iiii` | `rd <- zext(imm8)` | load low byte |
| `lih rd, #imm8` | `1110 01dd iiii iiii` | `rd[15:8] <- imm8` | load high byte |
| `add rd, #simm8` | `1110 10dd iiii iiii` | `rd <- rd + sext(imm8)` | add signed immediate (isa.yaml: addi) |
| `cmp rd, #imm8` | `1110 11dd iiii iiii` | `flags(rd - zext(imm8))` | compare with immediate (isa.yaml: cmpi) |

**Move and memory**

| instruction | encoding | operation | description |
|---|---|---|---|
| `mov rd, rs` | `1101 00dd dsss gggg` | `rd <- rs` | copy a register; mov rd, T captures the timer |
| `ld rd, [rb]` | `1111 1000 dddb bmm0` | `rd <- mem[ea]; wb: rb <- ea` | load a word |
| `st rs, [rb]` | `1111 1001 sssb bmm0` | `mem[ea] <- rs; wb: rb <- ea` | store a word |

**Host stream**

| instruction | encoding | operation | description |
|---|---|---|---|
| `push rs` | `1101 0100 0sss gggg` | `TXF <- rs[7:0]` | send the low byte to the host |
| `pushh rs` | `1101 0100 1sss gggg` | `TXF <- rs[15:8]` | send the high byte to the host |
| `pull rd` | `1101 0101 0ddd gggg` | `rd <- zext(RXF)` | take a host byte, zero-extended |
| `pullh rd` | `1101 0101 1ddd gggg` | `rd[15:8] <- RXF` | take a host byte into the high half |
| `evt #c` | `1101 11cc cccc gggg` | `TXF <- {1, c}` | send event code c in stream order |

**Timer**

| instruction | encoding | operation | description |
|---|---|---|---|
| `tsync` | `1101 1000 0000 gggg` | `T <- P; periodic` | start the timer, periodic |
| `tset rs` | `1101 1000 1sss gggg` | `T <- rs; one-shot` | start the timer, one-shot |
| `tstop` | `1101 1000 0001 gggg` | `T holds` | stop the timer |

**System and configuration**

| instruction | encoding | operation | description |
|---|---|---|---|
| `halt` | `1101 1000 0110 gggg` | `halted <- 1` | stop the engine, notify the host |
| `ovclr` | `1101 1000 0100 gggg` | `OVR <- 0` | clear the sticky overrun flag |
| `watch #m` | `1101 1010 10mm gggg` | `wen <- m` | enable watchers (bit k = watcher k) |
| `sset #n` | `1101 1001 0nnn gggg` | `G[n] <- 1` | set signal flag G n |
| `sclr #n` | `1101 1001 1nnn gggg` | `G[n] <- 0` | clear signal flag G n |
| `wcfg creg, rs` | `1111 1010 cccc csss` | `creg <- rs` | write a configuration register |
| `rcfg rd, creg` | `1111 1011 cccc cddd` | `rd <- creg` | read a configuration register |

Notation:

- `<-` = update at the end of the clock in which the instruction fires; `sext`/`zext` = sign/zero extension to 16 bits; `{a, b}` = concatenation; `flags(x)` = Z and CY from x, result dropped.
- `rd`, `rs` = registers R0..L (3 bits; 2 bits = R0, R1, R2, S in IM and `rb`); a write to T is dropped, L keeps 9 bits. Encoding letters, by isa.yaml field: a aa, addr; b ab, rb; c c, creg; d rd; g g; i imm; m m, mode; n n; p pa, pin; q pb; r rr, rel; s s, rs.
- `imm8` = 8-bit immediate (zero-extended); `simm8` = signed; `rel7` = label - (PC + 1), -64..+63; `addr9` = absolute word address 0..511; `#n`, `#m`, `#c` = small immediates from their field width.
- `T` = timer count, `P` = period, `C` = compare; `@tick` when T reaches 0, `@tock` when T equals C.
- `Z` = 16-bit result is 0; `CY` = carry out, or for `sub`/`cmp` 1 if there is no borrow (rd >= rs, unsigned). Flags column: stored flags the instruction can change (N = bit counter of the word, `w` = N != 0).
- Guard = bits [3:0] of E, JP, GM: `@guard : op` waits until it is true, then the whole operation runs in one clock; JF, IM and RX never wait. Guards: `@always`, `@tick`, `@tock`, `@hrx`, `@htx`, `@c0`, `@c1`, `@never`, `@rise pK`, `@fall pK`.

Guards, registers, configuration registers, modes, the rest of the notation and the aliases: [ISA_CARD](docs/ISA_CARD.md) (one landscape page: [PDF](docs/ISA_CARD.pdf)).

**Assembler directives** that matter most: `.engine n`, `.init` (initialisation sent as host-injected instructions, using no memory), `.pad`, `.slots`, `.deadline n` (assembly fails if the next guard on that path can be armed later than n clocks) and `.assume armed m`. The complete default UART transmitter is 8 words: [uart_tx.s](docs/spec/programs/uart_tx.s), walked through in the [write-up](docs/WRITEUP.md#isa).

<!-- isa_card.py: end -->

### 5.3 Design choices

| Choice | Why | Alternative rejected |
|---|---|---|
| Four reactive engines, every instruction `guard : operation` (D009, D017) | reaction is 3–4 clk whatever the protocol, and everything protocol-specific is a program | bit lanes per family; one CPU; eFPGA |
| Strict time-division memory access, 1-word prefetch with jump folding (D018, D025) | each engine's fetch time depends only on the slot counter and the map, so timing can be proven before a program runs | fixed engine priority |
| Latched guard events, second event sets OVR (D019) | a busy engine answers late instead of silently missing an edge, and a real miss is visible | unlatched events |
| Generic shifter taps and one shared LFSR (D013, D029) | parity, bit stuffing, differential coding and CRC serve any protocol; CAN was built from them | fixed per-protocol coders |
| One owner per output pad, enable writable by the host only (D014, D033) | two engines can never drive one pad; a monitor loaded with all enables at 0 cannot drive the bus (proven, `a_safe`) | OR / priority output binding |
| 3-pin UART-style host link, push model (D001, D011, D031) | the host stays off the 8 bidirectional pins; the chip pushes stream data and events when it has them | SPI host link |
| Configuration through the ISA, initialisation as injected instructions (D030) | no second access path into every register; initialisation costs no memory | host configuration bus |
| Static arming bound in the assembler (D054, D100) | a program that can miss a deadline it states does not assemble | simulation only |
| Pads load the registered pin state (D081) | closed slow-corner timing (failed by 1.17 ns) for +1 clk latency | flow-side fix |

All reasons, with each alternative and why it lost: [DESIGN_RATIONALE](docs/DESIGN_RATIONALE.md). Candidate architectures and their scoring: [ARCH_CANDIDATES](docs/history/ARCH_CANDIDATES.md).

### 5.4 Strengths and limitations

Every limitation is listed with its reason in [LIMITS](docs/LIMITS.md) and per program in [CAPABILITY](docs/CAPABILITY.md#3-limits-per-protocol-stated-plainly).

**ISA**

| Strength | Limitation |
|---|---|
| waiting is the instruction: no polling loop, no jitter from polling | 512 words shared by all four engines; CAN (128 words) fits next to UART TX + RX, but every image must fit |
| micro-loop and follow pin: a whole SPI byte is one held instruction pair, no fetch between bits | one shared CRC/LFSR unit: one CRC/LFSR user per chip at a time; the assembler does not check this yet |
| 16-bit data path: 9-bit UART, 16-bit SPI words and timer constants in one register | FIFOs are 4 entries deep, so a stream tolerates only a short host delay |
| one source file (isa.yaml) for assembler, ISS, RTL and formal decoder | no 32-bit shifts for long fields |

**Firmware and toolchain**

| Strength | Limitation |
|---|---|
| the assembler proves each `.deadline` path from the slot map: 44 of 112 programs carry 118 `.deadline` checks; the ISS sweep never measured a path above the bound | the other 68, the 5 trial programs included, have no `.deadline`: 60 rely on the arming sweep of [test_sweep.py](sw/tests/test_sweep.py) and lockstep tests, 8 on their own ISS and lockstep tests only |
| cycle-accurate ISS, written before the RTL; scenario files run on ISS, RTL and board | no assembler check yet for two CRC users in one image, or for code above the data map's limit |
| each image carries its clock; the loader refuses a mismatch | the RP2350 host code has run only against simulations; the 4-clk-per-bit PIO host link only on a PIO model |

**Verification**

| Strength | Limitation |
|---|---|
| RTL compared with the ISS on all 24 output pad bits in every clock, with bus models written from the standards | ISS and RTL follow one reading of the spec; independent models, formal properties and outside software are the counterweight |
| formal proofs for every block, and mutants show the proofs can fail | formal covers the hardware blocks, not the protocols |
| outside software as partner: OpenOCD, the Linux USB stack, Linux ARP | code coverage below 100 % (line 186/188, branch 568/570, expression 1 247/1 261, toggle 10 936/11 470; local `make cov`, 167 system + 65 block tests, [COVERAGE](docs/COVERAGE.md)) |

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

4 of 5 passed in about 3 h 50 min, review included, and no frozen file changed. LPC failed criterion 5, the sigrok decode check fixed before the draw. The 15 trial tests pass at RTL and at gate level in CI ([system-test run](https://github.com/NotCleo/JS-PE/actions/runs/50610226424), [gate-level run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595)).

<a id="adding-or-modifying-a-protocol-post-silicon-4-steps"></a>

#### Adding or changing a protocol after tape-out

A protocol is a program, so nothing here touches the RTL or the chip. The example is the 8-word UART transmitter; a new protocol goes the same way. The trial used these steps, without `.deadline`.

**1. Write it.** Write one `guard : operation` per instruction, and add a `.deadline` where the next event must not be missed. Start from the nearest program in [PROGRAMS](docs/PROGRAMS.md); the language is in [ISA_REFERENCE](docs/ISA_REFERENCE.md). [uart_tx.s](docs/spec/programs/uart_tx.s) holds `.deadline 10, tx`: the next start bit may not be late. Its default build (8N1, no CTS, no faults) is these 8 words; the `.init` block before them sets the bit timer and is sent over the host link, so it takes no program memory:

```asm
idle:   @hrx  : nop                     ; line idle: wait for the host
        tsync                           ; fresh bit grid
tx:     pull  S                         ; next character (present: checked by @hrx or jrx)
        @tick : p0 <- 0                 ; start bit
        loop { @tick : p0 <- out }      ; data bits, LSB first
stop:   @tick : p0 <- 1                 ; stop bit
        .assume armed (BIT * DIV - 5) * (1 - STOP15) + ((BIT / 2) * DIV - 1) * STOP15  ; one bit (STOP15: half a bit) after the previous tick
        .deadline 10, tx
        jrx   tx                        ; another character is waiting: back to back
        jmp   idle
```

**2. Assemble: the timing is checked before anything runs.** A path that can miss its deadline is an error, and `build/uart_tx.lst` lists the bound of each path. Here it prints `8 words, 1 engines, 1 deadlines ok`.

```sh
mkdir -p build && python3 sw/jspe_asm.py -D CLK_HZ=50000000 \
    docs/spec/programs/uart_tx.s -o build/uart_tx
```

**3. Run it in the simulator, then on the RTL.** The first command checks the bits against an independent UART receiver (3 s). The second compares all 24 pads with the simulator in every clock (minutes). The same tests also run on the post-layout netlist (`make gl-local T=<test>`, [VERIFICATION](docs/VERIFICATION.md#6-how-to-rerun)).

```sh
python3 -m pytest -q sw/tests/test_uart.py -k tx_rates
make test-par M=test_uart J=4
```

**4. Load it into the chip.** On the Tiny Tapeout board, the RP2350 does this with `link.load("uart_tx.bin")` and `link.send(0, b"Hello")` (not yet run on a board).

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

All rates come from simulation (ISS, RTL, gate level).

**Measured per scenario** (303 programs and modes, [CYCLES](docs/CYCLES.md)): exact clocks on the ISS; five scenarios give the same counts on the RTL. Start-up and loading, link model without gaps between commands (RP2350 boot, MicroPython and the demo board's set-up are outside the chip and not counted):

| Stage | Clocks | Time at 50 MHz |
|---|---|---|
| Reset release to a link that accepts the first start bit (RTL) | 0 | 0 |
| `SYNC` and ID reply, 16 clocks per bit | 948 | 18.96 µs |
| Change to 4 clocks per bit, `SYNC` again | 1 060 | 21.2 µs |
| UART TX + RX image: write, read back, set up, run at 4 clocks per bit | 7 800 | 156 µs |
| Total for that image | 9 808 | 196.2 µs |
| Total for the longest load (USB low speed, 278 words, 48 MHz) | 60 728 | 1.265 ms |

One line per core protocol, in clocks, 50 MHz unless noted ("to" = least and most in the run; SPI target and I2C target rates are the partner's):

| Protocol, mode | Unit on the wire | Latency in the chip |
|---|---|---|
| UART TX, 8N1, 1 Mbaud ([uart_tx.s](docs/spec/programs/uart_tx.s)) | bit 50, frame 500 | host byte to start bit 50 |
| UART RX, 8N1, 1 Mbaud ([uart_rx.s](docs/spec/programs/uart_rx.s)) | bit 50, frame 500 | start bit to host byte 429 |
| SPI controller, mode 0, 6.25 MHz ([spi_ctrl.s](docs/spec/programs/spi_ctrl.s)) | SCK 8, word to word 94 to 96 | host byte to CS 20, CS to first SCK edge 32 |
| SPI target, mode 0, 1 MHz ([spi_tgt.s](docs/spec/programs/spi_tgt.s)) | SCK 50 | SCK edge to MISO 4 to 7, CS to MISO driven 3 |
| I2C controller, 400 kHz ([i2c_ctrl.s](docs/spec/programs/i2c_ctrl.s)) | byte with ACK 1 168 to 1 212 | last SCL edge to host byte 8 to 12 |
| I2C target, 400 kHz ([i2c_tgt.s](docs/spec/programs/i2c_tgt.s)) | SCL 93 to 126 | SCL fall to SDA 16 to 21, stretch 37 to 42 |
| CAN 2.0A, 500 kbit/s ([can2b.s](docs/spec/programs/can2b.s)) | bit 99 to 101 | host byte to start of frame 14 |
| USB low-speed device, 48 MHz ([usb_ls.s](docs/spec/programs/usb_ls.s)) | bit 32 | end of the host's packet to the reply 87 to 105 |
| 10BASE-T transmit, 40 MHz ([eth_tx.s](docs/spec/programs/eth_tx.s)) | bit 4 (half bit 2) | end pulse (TP_IDL) 32 to 36 |
| 10BASE-T receive, 40 MHz (hardwired block) | bit 4 | start delimiter to 2 bytes in memory 64 to 65, last bit to status 5 to 6 |

## 6. Verification and sign-off

The ISS was written from the spec before the RTL. Every program was proven on it against bus models that share no code with it. The RTL was then compared with the ISS on every output pad in every clock. Formal proofs, gate-level and timing simulation, an equivalence proof and outside software followed. The details are in [VERIFICATION](docs/VERIFICATION.md), [formal results](formal/RESULTS.md) and [LOG_INDEX](docs/LOG_INDEX.md).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/04_verification/v24_overview.dark.svg">
  <img alt="Every verification method, by the layer it checks" src="diagrams/04_verification/v24_overview.light.svg">
</picture>

*Diagram v24: every method, by the layer it checks. Diagrams v01–v22 show one method each and are linked below.*

### 6.1 Totals

| Method | Result |
|---|---|
| Assembler and simulator tests | 4 085 in `make swtest` and CI, all pass; 704 slow ones more in `make swtest-all`: 696 pass in the [full run](https://github.com/NotCleo/JS-PE/actions/runs/48608906344), the other 8 pass locally (4 789 assembler/simulator tests in all) |
| RTL block tests | 65 | 
| System tests, RTL and simulator in lockstep | 193/193, the 15 trial tests included |
| Gate level | 193/193 system tests at RTL; 191/191 pass again on the post-layout netlist, random power-up; the 2 use-case tests run at gate level in the final gds run ([gate-level run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595)) |
| Formal proofs (SymbiYosys, 15 blocks) | 232 properties proven, 329 covers reached |
| Mutation testing of the proofs | 327 of 332 mutants caught, 5 equivalent |
| Coverage of the RTL by the tests (Verilator) | line 186/188, branch 568/570, expression 1 247/1 261, toggle 10 936/11 470 (local `make cov`, 167 system + 65 block tests) |

### 6.2 Methods

**Spec and ISS**

| Method | Tool | What it proves | Result, run |
|---|---|---|---|
| ISA from one source ([v02](diagrams/04_verification/v02_isa_source.light.svg)) | `sw/gen_isa.py --check`; formal decoder check | assembler, ISS, RTL and formal use the same encodings | clean |
| ISS and toolchain tests ([v03](diagrams/04_verification/v03_iss_tests.light.svg)) | pytest, bus models in [models.py](sw/tests/models.py) | every program meets its protocol timing in the ISS | 4 085 pass ([verification run](https://github.com/NotCleo/JS-PE/actions/runs/51518109734)) |
| Static bound vs ISS sweep ([v04](diagrams/04_verification/v04_bounds.light.svg)) | [test_bounds.py](sw/tests/test_bounds.py), [test_sweep.py](sw/tests/test_sweep.py) | the assembler's arming bound is never below the measured time | 0 violations over 4 slot maps x 4 phases (D100) |
| Timing margin ([v17](diagrams/04_verification/v17_margin.light.svg)) | `make margin` on the ISS | receivers pass inside the predicted clock-error and timing boundary | UART RX and SPI target: no predicted point fails; CAN: within 0.30 % of theory at the default sample point ([MARGIN](docs/MARGIN.md)) |
| Scenario runner ([v21](diagrams/04_verification/v21_scenario.light.svg)) | [host/scenario.py](host/scenario.py) | one YAML bench runs unchanged on ISS and RTL, after a conflict check | 8 scenarios in [scenarios/](scenarios) |

**RTL**

| Method | Tool | What it proves | Result, run |
|---|---|---|---|
| Lint and structure ([v01](diagrams/04_verification/v01_lint.light.svg)) | Verilator `-Wall`, yosys `check -assert` | no warnings, combinational loops, latches, multiple drivers | clean (`make lint`, `make struct`) |
| Block tests ([v05](diagrams/04_verification/v05_block_tests.light.svg)) | cocotb + Icarus | each block against ARCH.md | 65 pass ([system-test run](https://github.com/NotCleo/JS-PE/actions/runs/51518109739)) |
| Engine lockstep ([v06](diagrams/04_verification/v06_engine_lockstep.light.svg)) | cocotb | one RTL engine equals the ISS engine, internal state every clock | 6.24 M clocks, 312 seeds ([full run](https://github.com/NotCleo/JS-PE/actions/runs/48608906344)) |
| System lockstep ([v07](diagrams/04_verification/v07_system_lockstep.light.svg)) | cocotb | the whole chip equals the ISS on all 24 pad bits every clock; bus models pass | 193/193 ([system-test run](https://github.com/NotCleo/JS-PE/actions/runs/51518109739)) |
| Random regression ([v08](diagrams/04_verification/v08_random.light.svg)) | random programs (RND1), random protocol traffic (RND2) | glue between blocks; programs under random traffic | 200 seeds, 27.9 M clocks, no divergence; 17 400 + 60 runs pass ([full run](https://github.com/NotCleo/JS-PE/actions/runs/48608906344)) |
| Coverage ([v09](diagrams/04_verification/v09_coverage.light.svg)) | Verilator `make cov` | what the tests exercise | 6.1 above, [COVERAGE](docs/COVERAGE.md) |
| Formal ([v10](diagrams/04_verification/v10_formal.light.svg)) | SymbiYosys, k-induction, PDR | spec properties for all reachable states, per block | 232 proven ([verification run](https://github.com/NotCleo/JS-PE/actions/runs/50610209062)) |
| Mutation ([v11](diagrams/04_verification/v11_mutation.light.svg)) | `make mutate` | the proofs fail on planted RTL faults | 327 / 332, 5 equivalent ([mutation run](https://github.com/NotCleo/JS-PE/actions/runs/50354262902)) |
| sigrok cross-check ([v18](diagrams/04_verification/v18_sigrok.light.svg)) | sigrok-cli 0.7.2 decoders on the RTL pads | third-party decoders read what the tests assert | 361 of 373 cases pass; 12 failures root-caused ([SIGROK](docs/SIGROK.md)) |
| PIO host link ([v20](diagrams/04_verification/v20_pio_model.light.svg)) | PIO model + ISS and RTL | host/jspe.py's 4-clk-per-bit link, on a model two references agree with | pass; not on hardware |

**Netlist and layout**

| Method | Tool | What it proves | Result, run |
|---|---|---|---|
| Gate level ([v12](diagrams/04_verification/v12_gate_level.light.svg)) | Icarus with IHP cell models | system tests pass on the post-layout netlist | 191/191 ([gate-level run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595)) |
| SDF timing simulation ([v13](diagrams/04_verification/v13_sdf.light.svg)) | Icarus + slow-corner SDF, own timing checker | no setup, hold or width violation on toggled paths | 10/10 ([SDF timing run](https://github.com/NotCleo/JS-PE/actions/runs/50610217136)) |
| Netlist equivalence ([v14](diagrams/04_verification/v14_neteq.light.svg)) | yosys | routed netlist = RTL in every output and register | 2 691 + 18 functions ([netlist-equivalence run](https://github.com/NotCleo/JS-PE/actions/runs/50610219945)) |
| Physical sign-off ([v15](diagrams/04_verification/v15_signoff.light.svg)) | LibreLane / OpenROAD, KLayout, Netgen, TT precheck | timing in 3 corners, DRC, LVS, antenna | section 4.1 ([final sign-off run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595)) |
| Power and IR drop ([v16](diagrams/04_verification/v16_power.light.svg)) | OpenSTA with workload VCDs; hand estimate | power from real activity; grid drop | section 4.1 ([power run](https://github.com/NotCleo/JS-PE/actions/runs/50610223642)) |

**Outside partners**

| Method | Tool | What it proves | Result, run |
|---|---|---|---|
| OpenOCD over JTAG and SWD ([v19a](diagrams/04_verification/v19a_openocd.light.svg)) | OpenOCD 0.12.0+dev on the RTL | a real debugger drives Cleo's targets | IDCODE found, memory read and written ([interop run](https://github.com/NotCleo/JS-PE/actions/runs/49590575074)) |
| Linux USB over USB/IP ([v19b](diagrams/04_verification/v19b_usbip.light.svg)) | Linux kernel, `lsusb`, on the ISS | the kernel enumerates the USB LS device | keyboard descriptors listed ([interop run](https://github.com/NotCleo/JS-PE/actions/runs/48482964318)) |
| Linux ARP over a TAP device ([v19c](diagrams/04_verification/v19c_arp_tap.light.svg)) | Linux neighbour resolution, `arping`, on the RTL | 10BASE-T receive and transmit against Linux | REACHABLE, `arping` reply ([interop run](https://github.com/NotCleo/JS-PE/actions/runs/49995903953)) |
| Flexibility trial ([v22](diagrams/04_verification/v22_trial.light.svg)) | ISS, RTL, gate level, sigrok | drawn protocols run on the frozen chip | 4 of 5 PASS (section 5.5) |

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

What none of this proves (silicon, analog behaviour, Ethernet and USB on a real link): [VERIFICATION section 9](docs/VERIFICATION.md#9-what-this-does-not-prove).

## 7. Protocols

All rates are from simulation. Every program, with its size, speed, demo, tests and sigrok decoder, is in [PROGRAMS_BY_PROTOCOL](docs/PROGRAMS_BY_PROTOCOL.md) (130 rows). The modes and options are checked against the standards in [PROTOCOL_MATRIX](docs/PROTOCOL_MATRIX.md), and the limits are in [CAPABILITY](docs/CAPABILITY.md).

### 7.1 How a protocol runs

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/03_protocols/how_a_protocol_runs.dark.svg">
  <img alt="How a protocol runs on Cleo (any program, any engine)" src="diagrams/03_protocols/how_a_protocol_runs.light.svg">
</picture>

*Any program, any engine. The PC assembles the program, and the RP2350 loads it over the host link. The engine then drives and reads the pads, and bytes and events go back to the host. Per protocol, three things change: the program, the pad settings and the external parts.*

Diagrams for single protocols: [UART](diagrams/03_protocols/uart.light.svg), [SPI controller](diagrams/03_protocols/spi_ctrl.light.svg), [SPI target](diagrams/03_protocols/spi_tgt.light.svg), [I2C controller](diagrams/03_protocols/i2c_ctrl.light.svg), [I2C target](diagrams/03_protocols/i2c_tgt.light.svg), [CAN](diagrams/03_protocols/can.light.svg), [USB LS](diagrams/03_protocols/usb_ls.light.svg), [10BASE-T TX](diagrams/03_protocols/eth_tx.light.svg), [10BASE-T RX](diagrams/03_protocols/eth_rx.light.svg), [JTAG](diagrams/03_protocols/jtag_ctrl.light.svg), [SWD](diagrams/03_protocols/swd_host.light.svg), [MDIO](diagrams/03_protocols/mdio_ctrl.light.svg), [WS2812](diagrams/03_protocols/ws2812.light.svg), [Manchester](diagrams/03_protocols/manchester.light.svg), [UART → SPI bridge](diagrams/03_protocols/bridge_uart_spi.light.svg), [I2C → UART bridge](diagrams/03_protocols/bridge_i2c_uart.light.svg), [SPI monitor](diagrams/03_protocols/monitor.light.svg), [fault injection](diagrams/03_protocols/fault_injection.light.svg), [data in program memory](diagrams/03_protocols/memory_data.light.svg). The [program index](diagrams/DIAGRAMS.md#program-index) maps all 130 programs to their pads, external parts and diagram.

### 7.2 Protocol families

**Brief: UART** ([programs](docs/PROGRAMS_BY_PROTOCOL.md#fam-uart))

| Protocol | Roles | Modes and options |
|---|---|---|
| UART | TX, RX | 5–9 data bits, parity, 1–2 stop bits, inverted, MSB first, RTS/CTS |
| UART layers | controller, target | RS-485 (driver enable), LIN, DMX512, Modbus RTU, Profibus-DP presets; idle-gap timing; break by length |
| UART variants | RX, TX + RX | autobaud on 0x55; 9-bit multidrop with address match; 3-sample majority; half duplex with collision detect (SDI-12, UPDI) |
| IrDA SIR, ISO 7816-3 T=0, MIDI, S.BUS | TX, RX; terminal or card | 3/16 pulses; character layer; 31 250 baud; 100 kbaud |
| UART monitor | monitor | both lines, optional timestamps, no pad driven |

**Brief: SPI** ([programs](docs/PROGRAMS_BY_PROTOCOL.md#fam-spi))

| Protocol | Roles | Modes and options |
|---|---|---|
| SPI | controller, target | modes 0–3, MSB or LSB first, 1–16-bit words, several chip selects; target is a register device |
| SPI variants | controller, target | 3-wire, dual read, Quad SPI flash read (`6Bh`), daisy chain, 24/32-bit words |
| Microwire, TI SSI | controller, target | 93C46 EEPROM emulation, National frame; SSI receive-only |
| Devices on SPI | target, controller | serial flash (JEDEC ID, read, program, erase); SD card; MAX7219 |
| SPI monitor | monitor | both data lines, 12.5 MHz SCK |

**Brief: I2C, and bridges** ([programs](docs/PROGRAMS_BY_PROTOCOL.md#fam-i2c))

| Protocol | Roles | Modes and options |
|---|---|---|
| I2C | controller, target | START, repeated START, STOP, ACK/NACK, clock stretching with timeout; 10-bit, general call, PEC; bus recovery |
| Multi-controller I2C, SMBus | controller + bus watcher | arbitration, clock synchronisation, bus-busy and SMBus timeout; Packet Error Checking |
| Device personalities, monitor | target, monitor | 24C01/24C02 EEPROM, register-map sensor; passive monitor |
| Bridges, no host in the data path | bridge | UART RX → SPI TX through a ring in memory; I2C target writes → UART TX, SCL stretched while busy |

**Stretch goals: USB low speed and 10BASE-T Ethernet** ([programs](docs/PROGRAMS_BY_PROTOCOL.md#fam-usb))

| Protocol | Roles | Modes and options |
|---|---|---|
| USB 2.0 low speed | device (HID keyboard), host for one device, sniffer | NRZI, bit stuffing, CRC5/16, ACK/NAK/STALL; the RP2350 answers SETUPs |
| 10BASE-T | TX, RX | TX: Manchester fed from memory; RX: hardware block, frames into a ring in memory; link pulses NLP/FLP; ARP and UDP transmit |
| MII, MDIO, CRC-32 | MAC; station, PHY emulator | MII 10 Mb/s TX; MDIO clauses 22 and 45; CRC-32 on the shared LFSR |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/03_protocols/ethernet_10baset.dark.svg">
  <img alt="10BASE-T on Cleo: host, memory, feeder and one engine for transmit, dedicated receive blocks, and the analog Pmod, with 26 numbered steps" src="diagrams/03_protocols/ethernet_10baset.light.svg">
</picture>

Only 10BASE-T needed dedicated RTL, all of it for receive: sampling at the falling clock edge (`jspe_eth_smp`), squelch, clock recovery and SFD detection (`jspe_eth_dpll`), the CRC-32 check (`jspe_eth_crc`), and writing frame and status into the memory ring (`jspe_eth_rx`). TX is an ordinary program on one engine, fed by the generic memory feeder; every other protocol uses no protocol-specific hardware.

*Simulation only, at 40 MHz. The Pmod has not been built; [ETHERNET_PMOD](docs/ETHERNET_PMOD.md) has its circuit.*

**Vehicle, debug and programming** ([programs](docs/PROGRAMS_BY_PROTOCOL.md#fam-can))

| Protocol | Roles | Modes and options |
|---|---|---|
| CAN 2.0A/B | node, monitor | 11- and 29-bit IDs, overload frames, SJW resynchronisation, triple sampling; listen-only; CAN FD receive without bit-rate switching |
| SAE J1850, SENT, PSI5 | node; sensor and ECU sides | J1850 VPW and PWM; SENT (SAE J2716); PSI5 |
| JTAG, SWD, SWO | probe and target | JTAG TAP emulator; SWD DP v1 and v2 multidrop; SWO Manchester or NRZ |
| SWIM, UPDI, PS/2 | host, programmer, device | STM8 SWIM; UPDI (uart_hd preset); PS/2 keyboard or mouse side and host |

**Line codes, LEDs, motors and measurement** ([programs](docs/PROGRAMS_BY_PROTOCOL.md#fam-manchester))

| Protocol | Roles | Modes and options |
|---|---|---|
| Manchester, Differential Manchester | TX, RX | 802.3 or inverted, clock recovery, code-violation check |
| LEDs | controller | WS2812, SK6812 (`QUAD=1`), APA102 / SK9822 |
| Motors and RC | controller, decoder | PWM / servo, PPM, DShot150–600, quadrature decode and generate, step / direction |
| Infrared, ultrasonic | TX, RX, emulator | IR with carrier, demodulated RX, NEC frames; HC-SR04 and its emulator |
| Measurement | monitor | pulse widths ±1 clk, frequency per gate window (≤ 7.1 MHz) |

**Sensors, audio, timing and other links** ([programs](docs/PROGRAMS_BY_PROTOCOL.md#fam-sensors))

| Protocol | Roles | Modes and options |
|---|---|---|
| Sensor buses | controller and emulator | 1-Wire (standard, overdrive), DHT22, HX711, SSI / BiSS-C, Wiegand |
| Building and display buses | controller and target | DALI, HDMI-CEC, TM1637 with key scan |
| Audio and time code | TX, RX | I2S with optional receive, S/PDIF at 48 kHz, IRIG-B, SMPTE LTC |
| SpaceWire | TX, RX | signal and character level, 25 Mbit/s with ideal edges |
| Fault injection | as the base program | `-D FAULTS=1` builds of uart_tx, i2c_tgt, spi_tgt and can: wrong parity, NACK, stuck SDA, flipped bits, bad CAN CRC, armed by one host write |
| Flexibility trial (drawn) | controller, target, peer | TDM audio, LPC I/O cycles, EM4100, Qi backchannel, SEGA Maple |

### 7.3 Applications

The competition describes two uses for the chip:

1. **Sensor emulation.** Cleo stands in for an I2C sensor and stretches the clock on one chosen read, to see how the driver under test copes ([diagram](diagrams/02_applications/sensor_emulation.light.svg)).
2. **Talking to real devices.** Cleo is the UART, SPI or I2C controller of a system. When another protocol is needed, `load()` puts in the next program without a reset ([diagram](diagrams/02_applications/controller_reload.light.svg)).

[test/test_usecases.py](test/test_usecases.py) runs both on the RTL and [sw/tests/test_usecases.py](sw/tests/test_usecases.py) on the ISS. To simulate a protocol of your own, see [section 7.5](#75-writing-your-own-protocol).

| Also possible | What Cleo does there |
|---|---|
| [Driver and firmware test](diagrams/02_applications/driver_test.light.svg) | plays the device (SPI flash, CAN node, USB keyboard, modem), so the firmware under test talks to a programmable partner |
| [Bus monitor](diagrams/02_applications/bus_monitor.light.svg) | listens with every pad disabled: by construction it cannot drive the bus |
| [Protocol bridge](diagrams/02_applications/protocol_bridge.light.svg) | two engines convert between buses; the data never passes through the host |
| [Fault and robustness testing](diagrams/02_applications/fault_testing.light.svg) | a `-D FAULTS=1` build injects one armed fault where the host asks |
| [Scenario files in CI](diagrams/02_applications/hil_ci.light.svg) | one scenario file runs on the ISS and the RTL; the board backend is written, not run on hardware |

How to do each one, with its programs and tests: [CAPABILITY section 5](docs/CAPABILITY.md#5-applications).

When Cleo helps at all (hard IP and line parts present or missing): [four cases](diagrams/01_concepts/four_cases.light.svg).

### 7.4 IO usage per protocol

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/layout/pmod_pins.dark.svg">
  <img alt="The INPUT, BIDIR and OUTPUT Pmod headers of the Tiny Tapeout demo board: pins 1 to 4 carry bits 0 to 3, pins 7 to 10 bits 4 to 7, pins 5 and 11 GND, pins 6 and 12 VCC" src="diagrams/layout/pmod_pins.light.svg">
</picture>

*Pin numbers from Tiny Tapeout's [demo-board layout](https://github.com/TinyTapeout/tt-demo-pcb/blob/babd08059a396bb3377964a8e3c0ede340119516/tinytapeout-demo.kicad_pcb), headers J14, J15 and J16.*

A cell lists bit numbers and signals: ✓ (7: RXD) in the first column is `ui_in[7]`.

| Protocol | INPUT `ui_in` | BIDIR `uio` | OUTPUT `uo_out` |
|---|---|---|---|
| Host link (fixed) | ✓ (3: H_RX) | — | ✓ (4: H_TX, 5: H_RDY) |
| UART (+ RTS/CTS) | ✓ (7: RXD, 2: CTS) | — | ✓ (0: TXD, 1: RTS) |
| RS-485, Modbus RTU, DMX512 | ✓ (7: RXD) | — | ✓ (0: TXD, 1: DE) |
| LIN, MIDI, IrDA SIR | ✓ (7: RXD) | — | ✓ (0: TXD) |
| Single-wire UART, ISO 7816 | — | ✓ (4: line, open drain) | — |
| SPI | — | ✓ (0: CS, 1: MOSI, 2: MISO, 3: SCK; with four CS also 4: CS1, 5: CS2, 6: CS3) | — |
| Quad SPI flash | — | ✓ (0: CS, 1: IO0, 2: IO1, 3: SCK, 4: IO2, 5: IO3) | — |
| I2C, SMBus | — | ✓ (5: SDA, 6: SCL, open drain) | — |
| PS/2 | — | ✓ (5: DATA, 6: CLK, open drain) | — |
| CAN, no transceiver | — | ✓ (4: bus, open drain) | — |
| CAN with a transceiver (`XCVR=1`) | ✓ (6: RXD) | ✓ (4: TXD) | — |
| SAE J1850 | ✓ (6: RXD) | — | ✓ (6: TXD) |
| WS2812 | — | — | ✓ (2: DOUT) |
| Manchester | ✓ (4: RX) | — | ✓ (3: TX) |
| 10BASE-T (Pmod, not built) | — | ✓ (0: TXP, 1: TXN, 2: RXD) | — |
| MII transmit | — | ✓ (0: TXD0, 1: TXD1, 2: TXD2, 3: TXD3, 6: TX_EN, 7: TX_CLK) | — |
| MDIO | — | ✓ (4: MDC, 5: MDIO) | — |
| USB low speed | — | ✓ (4: D+, 5: D−, 6: pull-up on D−, device only) | — |
| JTAG | — | ✓ (0: TMS, 1: TDI, 2: TDO, 3: TCK; TAP emulator also 4: TRST) | — |
| SWD | — | ✓ (1: SWDIO, 3: SWCLK) | — |
| LPC | — | ✓ (0: LAD0, 1: LAD1, 2: LAD2, 3: LAD3, 4: LCLK, 5: LFRAME#) | — |
| 1-Wire, DHT22, HDMI-CEC | — | ✓ (4: controller side, 7: device side, open drain) | — |
| TM1637, SWIM | — | ✓ (4: DIO or SWIM, open drain) | ✓ (6: CLK, TM1637 only) |
| Infrared, SENT | ✓ (6: RX) | — | ✓ (6: TX) |
| PWM, PPM, DShot | — | — | ✓ (6: output) |
| APA102 | — | — | ✓ (6: CKI, 7: DI) |
| Quadrature | ✓ (5: A, 6: B) | — | ✓ (6: A, 7: B) |
| Wiegand | ✓ (5: D0, 6: D1) | — | ✓ (6: D0, 7: D1) |
| HC-SR04 | ✓ (6: ECHO; emulator 5: TRIG) | — | ✓ (6: TRIG; emulator 7: ECHO) |
| DALI | ✓ (6: RX; gear 5: RX) | — | ✓ (6: TX; gear 7: TX) |
| PSI5 | ✓ (6: sync or data) | — | ✓ (6: data) |
| S/PDIF, SMPTE LTC, Differential Manchester | ✓ (6: RX) | — | ✓ (6: TX) |
| SSI, BiSS-C | ✓ (6: SLO; encoder 5: MA) | — | ✓ (6: MA; encoder 7: SLO) |
| SpaceWire | ✓ (6: D, 5: S) | — | ✓ (6: D, 7: S) |
| EM4100, Qi | ✓ (5: RX) | — | ✓ (6: TX) |
| I2S | ✓ (6: SDIN) | — | ✓ (6: BCLK, 7: WS, 3: SD) |

Default pins; a program can bind its logical pins to other pads (only the host link is fixed). Only `uio` pads can be open drain. All I/O is 3.3 V, with no on-chip pull-ups. Every program's pads are in [PROGRAMS](docs/PROGRAMS.md) section 2, the [program index](diagrams/DIAGRAMS.md#program-index) and [PINS](docs/spec/PINS.md).

### 7.5 Writing your own protocol

1. Start a work folder from the template: `python3 sw/trial/new_protocol.py --dry <name>` writes a program, a design note, an ISS test and an RTL test from [sw/trial/template](sw/trial/template) and adds the RTL test to `test/Makefile`. The flexibility trial started every drawn protocol this way.
2. Write the program and replace the partner model and the checks in the two tests; the [4-step walkthrough](#adding-or-changing-a-protocol-after-tape-out) explains each step. Then assemble it and run it on the ISS and on the RTL (no `-D CLK_HZ` here: the template does not define it):

   ```sh
   mkdir -p build && python3 sw/jspe_asm.py docs/spec/programs/<name>.s -o build/<name>
   JSPE_LINT=error python3 -m pytest -q sw/tests/test_trial_<name>.py
   make test-par M=test_trial_<name> J=1
   ```

   `make check` leaves your own protocol out of the test counts it compares with the docs. If `pytest` stops at start-up on a missing module of another toolchain (ROS sets `PYTHONPATH`), run `unset PYTHONPATH` first.
3. To check the result with a third-party decoder, add a sigrok case ([SIGROK](docs/SIGROK.md)).

### 7.6 Power, margins and decoder checks per protocol

| What | Protocols | Where |
|---|---|---|
| Power from a real workload | idle; UART TX + RX with SPI controller; 10BASE-T receive | section 4.1, [POWER](docs/POWER.md) |
| Timing margin plots (clock error, timing sweeps) | UART RX at 16 and 50 clk per bit, SPI target, CAN receiver | [MARGIN](docs/MARGIN.md) |
| sigrok decodes of the RTL pads | 373 cases over the families above: 361 pass, 12 fail with root causes | [SIGROK](docs/SIGROK.md) |

## 8. AI usage

Claude wrote the RTL, code, tests, proofs, programs and documents. The author set the requirements and rules, chose the architecture, made the 65 decisions logged as the author's in DECISIONS.md (rows saying "user decision", "user request" or "approved", 3 false matches removed; [AI_USAGE 2](docs/AI_USAGE.md#my-decisions)), ran the pushes and CI, and checked the evidence through test results and review reports, not by reading every RTL line. Details: [AI_USAGE](docs/AI_USAGE.md), prompts in [docs/ai/](docs/ai/PROMPT-LIST/prompts.md).

### 8.1 Stage timeline

| Stage | Dates (2026) | Model | Outcome |
|---|---|---|---|
| 0 kit and plan | before 14 Nov | Claude in a claude.ai chat | CLAUDE.md, agents, phase commands, phase plan |
| 1–3 requirements, architecture, spec, review | 14–20 Nov | Opus 5.5 (1); Fable 5.2, max effort (2a, 2b, 3) | REQUIREMENTS; three candidates, Cleo chosen with changes; ARCH, ISA, isa.yaml, PINS, HOSTIF; ISA trimmed |
| 4–6 assembler, ISS, RTL | 14–20 Nov | Opus 5.5; Fable 5.2 for some RTL blocks | assembler with static bound, cycle-accurate ISS, bus models; all RTL blocks in lockstep with the ISS; first green layout |
| 7 protocols | 14–20 Nov | Opus 5.5 | UART, SPI, I2C, WS2812, Manchester, CAN in lockstep; 18 Nov RTL freeze |
| 8–10 sign-off, write-up, v1 | 14–20 Nov | Opus 5.5 | formal proofs (found reset bug D109), timing closure, gate level; v1 on 20 Nov |
| 11 v2, one terminal | 24–29 Nov | Opus 5.5 | SRAM retry (shipped), fault variants, JTAG, SWD, SWO, PS/2, MDIO, MII |
| 12 second terminal joins | 30 Nov – 5 Dec | Opus 5.5, Sonnet 5.5 | Ethernet design, formal and CI hardening, UART / SPI / I2C / USB families |
| 13 rtl-v2 and interop | 6–10 Dec | Opus 5.5, Sonnet 5.5 | Ethernet receive RTL, prefetch mode pfm (later removed); the 1-word prefetch stays (D018/D025), families 11 and 12, OpenOCD and USB/IP |
| 14 Gate 2 | 11–15 Dec | Opus 5.5, Sonnet 5.5 | sharded gate-level CI, tag `rtl-freeze`, ARP over TAP |
| 15 sign-off checks | 16 Dec | Opus 5.5, Sonnet 5.5 | netlist equivalence, SDF simulation, activity power |
| 16 trial and final review | 16–20 Dec | Opus 5.5, Sonnet 5.5 | flexibility trial, biphase-mark protocols, review fixes |

Subagents: Haiku 5.5 ran tests and fetched web pages; reviewers used the calling model. From 20 Nov to 20 Dec, 372 of the 751 commits on main carry an Opus 5.5 co-author line and 283 a Sonnet 5.5 line. The history before 20 Nov was squashed. Token counts (self-reported, stages 1–9 only): 5.7 M output tokens, 503 M cache-read tokens ([AI_USAGE section 3](docs/AI_USAGE.md#3-tokens-method-and-totals-self-reported-local-logs)).

### 8.2 Where the AI went wrong

[LLM_FAILURES](docs/ai/LLM_FAILURES.md) lists 25 failures with evidence, 6 of them false claims. The five most costly, ranked by lost time and risk (a judgement):

1. **F01, SRAM misdiagnosis.** An LVS failure was blamed on supply pin names, and the macro was dropped. In fact the macro's supply pins had never been connected. The chip spent 9 days on a quarter of the memory, until the author asked for a retry.
2. **F02 / P04, prefetcher.** It was planned at about 6k µm², built at about 10.7k µm², and failed slow-corner setup on the default 50 MHz path. 20 commits were reverted.
3. **F03, unsharded gate-level CI.** One job held every test. More than 14 h of runner time was lost in the week of the merge gate.
4. **F05, unsound timing bound.** The assembler's static bound, the chip's main guarantee, was wrong three times before exhaustive sweeps checked it.
5. **F04, slew violations in a green run.** The sign-off run had 15 slew and 2 capacitance violations that no check read. A green flow is not sign-off.

### 8.3 Languages, tools and libraries

| Area | Used |
|---|---|
| Languages | Verilog-2005 (RTL), Python 3.11 (assembler, ISS, tests, scripts), MicroPython (RP2350 host), Cleo assembly (programs), OCaml with Hardcaml (translation), Tcl (flow and power scripts), YAML (ISA, scenarios, CI) |
| ASIC flow | Tiny Tapeout IHP template, LibreLane 3.1.0rc1 with OpenROAD and OpenSTA, KLayout, Netgen, IHP SG13 PDK, IHP 512 x 16 SRAM macro |
| Verification | cocotb, Icarus Verilog, Verilator, Yosys, SymbiYosys, pytest, sigrok-cli 0.7.2, OpenOCD 0.12.0+dev, Linux USB/IP and TAP devices, rp2040-pio-emulator (reference only) |
| AI | Claude Code with Fable 5.2, Opus 5.5, Sonnet 5.5, Haiku 5.5; a claude.ai chat for the plan |

### 8.4 What we changed beyond the AI's first version

Eight changes replaced the AI's first version: strict time-division memory access instead of fixed priority (D017, D018), a trimmed ISA (D048), the SRAM macro retried and shipped after F01 (D128, D131), pads loading the registered pin state (D081), a sound arming bound (D100), gate-level sign-off on every test (D123), the prefetcher removed (D431, D438) and a test required for the CAN resynchronisation fix (D521, D524). What came first for each: [AI_USAGE section 5](docs/AI_USAGE.md#5-what-we-changed-beyond-the-ais-first-version).

## 9. Reproduce, licence and credits

The simulation, assembler and tests run on a PC. The demo-board steps are written but have not yet run on a demo board.

### 9.1 Quick start

Needs Python 3.11+, Icarus Verilog, Verilator and Yosys; formal also needs the OSS CAD Suite.

```sh
git clone https://github.com/NotCleo/JS-PE && cd JS-PE
python3 -m venv .venv && . .venv/bin/activate
pip install -r test/requirements.txt
make check       # quick: freeze, lint, structure, ISA files, doc lint
make lint        # Verilator lint
make struct      # yosys structure check: no combinational loops, no latches
make swtest      # assembler and simulator tests
make test        # system tests, RTL against the simulator, one at a time (hours)
                 # the same in parallel: make test-par J=8
make formal B=arb T="prove cover"   # one block's proofs into build/formal/, RESULTS.md untouched
```

One program end to end (the [4-step walkthrough](#adding-or-changing-a-protocol-after-tape-out)):

```sh
mkdir -p build && python3 sw/jspe_asm.py -D CLK_HZ=50000000 \
    docs/spec/programs/uart_tx.s -o build/uart_tx
python3 -m pytest -q sw/tests/test_uart.py -k tx_rates
make test-par M=test_uart J=4
```

Run a scenario: programs, pins, stimulus and expected traffic in one YAML file, with conflicts rejected before load.

```sh
make scenario S=scenarios/uart_echo.yaml               # ISS: PASS/FAIL per expectation
make scenario S=scenarios/uart_echo.yaml BACKEND=rtl   # the same file on the RTL, in lockstep
make scenario S=scenarios/can_uart.yaml BACKEND=board  # files for host/scenario_board.py
```

`make help` lists every target. `scripts/fresh_clone_check.sh` runs the quick checks on a fresh clone, plus the RTL freeze and CI status, in under a minute. Other targets: `make unit B=<module>` (block tests; `make unit-all` runs every block), `make area`, `make mutate B=<block>`, `make formal B=<block>` without `T` (all tasks; updates formal/RESULTS.md), `make gl-all` (gate level). `MEM=flop` builds the 128 x 16 flip-flop fallback (assemble with `--mem 128`).

### 9.2 On the demo board

None of this has run on a demo board yet; the same sequence runs against the RTL in the tests. The full guide is [DEMO_BOARD](docs/DEMO_BOARD.md). The cold start is in [HOST_INTERFACE 10](docs/HOST_INTERFACE.md) and [host/coldstart.py](host/coldstart.py).

```sh
mkdir -p build && python3 sw/jspe_asm.py -D CLK_HZ=50000000 -D BAUD=500000 -D uart_rx.s:RXPIN=1 \
    docs/spec/programs/uart_tx.s docs/spec/programs/uart_rx.s -o build/uart
```

```console
$ mpremote cp build/uart.bin host/jspe.py :
$ mpremote run host/examples/tt_demoboard/cleo_uart_echo.py
```

`sync()` checks the chip ID. `load("x.bin")` checks the image's clock, writes and reads back the program, sets up the pads and starts the engines. `send`, `recv` and `poll` exchange data, events and errors. To switch protocol, load another image: `load` first stops the old program and takes it off the pins (`keep=True` leaves the engines the new image does not use running). Demos for every family are in [host/examples/](host/examples/README.md), whose table says which ones need outside hardware.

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
