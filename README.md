![](../../workflows/gds/badge.svg) ![](../../workflows/docs/badge.svg) ![](../../workflows/test/badge.svg) ![](../../workflows/verify/badge.svg)

gds = layout build, Tiny Tapeout precheck and gate-level tests; docs = datasheet build; test = RTL tests; verify = simulator tests and formal proofs.

# Cleo: a programmable protocol emulator ASIC

Cleo is an entry to the [Jane Street protocol emulator ASIC competition](https://blog.janestreet.com/protocol-emulator-asic-competition/): a Tiny Tapeout chip on IHP 130 nm that runs serial protocols as small programs instead of fixed hardware.

![](../../workflows/fpga/badge.svg) ![](https://img.shields.io/badge/FPGA-run_on_an_Arty_S7--25_board-blue)

**FPGA status:** bitstreams of the unchanged RTL are ready for the Digilent Arty A7-100T and Arty S7-25; both meet timing at 50 MHz and pass simulation. The Arty S7-25 build has run on a board: UART, SPI, I2C, PWM, Manchester, WS2812, CAN and loading from a PC work ([Arty S7-25 board results](https://github.com/NotCleo/JS-PE/blob/main/docs/FPGA_MANUAL_ARTY_S7.md#tested-on-a-board-arty-s7-25)); the A7-100T is not yet tested. Manuals for beginners: [Arty A7-100T](https://github.com/NotCleo/JS-PE/blob/main/docs/FPGA_MANUAL_ARTY_A7.md), [Arty S7-25](https://github.com/NotCleo/JS-PE/blob/main/docs/FPGA_MANUAL_ARTY_S7.md). The first tests need only a USB cable.

- Four small engines each hold one instruction, `guard : operation`, and fire it in the clock its event arrives, so a pin edge becomes a pin change in 3–4 clocks.
- The only protocol hardware is one small 10BASE-T Ethernet receive block, added 8 Dec (Gate 2). Apart from it and a generic memory feeder, the RTL has had no new feature since the 18 Nov program freeze: every other protocol is a program. UART, SPI and I2C were the brief; WS2812, Manchester, CAN 2.0A/B, USB low speed, on-chip bridges, bus monitors, measurement programs and fault injection were added later as programs.
- Everything is verified in simulation, at RTL and at gate level. No silicon yet; the FPGA build of the frozen RTL has run on an Arty S7-25 board ([results](https://github.com/NotCleo/JS-PE/blob/main/docs/FPGA_MANUAL_ARTY_S7.md#tested-on-a-board-arty-s7-25)).

Counts as of `5e1d798` (main, 2026-12-19; the same sources as 7d1918a), all passing: 4 048 assembler and simulator tests, 232 formal properties and 329 covers in [verify run 50519855939](https://github.com/NotCleo/JS-PE/actions/runs/50519855939); 191 system tests at RTL (15 of them trial tests) and 65 block tests in [test run 50519855942](https://github.com/NotCleo/JS-PE/actions/runs/50519855942); gate level 191/191 ([gds run 50574104214](https://github.com/NotCleo/JS-PE/actions/runs/50574104214), 7d1918a); +6 host-check tests added in PR #86 ([branch run 50575049506](https://github.com/NotCleo/JS-PE/actions/runs/50575049506)). Any other count below belongs to the older run named with it.

**Read first: the [write-up](https://github.com/NotCleo/JS-PE/blob/main/docs/WRITEUP.md).**

### For judges: where each deliverable is

| Deliverable | Where |
|---|---|
| Write-up | [WRITEUP.md](https://github.com/NotCleo/JS-PE/blob/main/docs/WRITEUP.md) |
| Protocol coverage | [headline protocols](#headline-protocols), [PROGRAMS_BY_PROTOCOL.md](https://github.com/NotCleo/JS-PE/blob/main/docs/PROGRAMS_BY_PROTOCOL.md) (every program by family, with its demo and tests), [CAPABILITY.md](https://github.com/NotCleo/JS-PE/blob/main/docs/CAPABILITY.md), [PROTOCOL_MATRIX.md](https://github.com/NotCleo/JS-PE/blob/main/docs/PROTOCOL_MATRIX.md) |
| Flexibility: protocols not designed in | [DESIGN_RATIONALE.md](https://github.com/NotCleo/JS-PE/blob/main/docs/DESIGN_RATIONALE.md); [FLEXIBILITY_TRIAL.md](https://github.com/NotCleo/JS-PE/blob/main/docs/FLEXIBILITY_TRIAL.md) (rules fixed before the draw, results whatever they are) |
| RTL | [src/](https://github.com/NotCleo/JS-PE/tree/main/src), [ARCHITECTURE.md](https://github.com/NotCleo/JS-PE/blob/main/docs/ARCHITECTURE.md) |
| Tests | [test/](https://github.com/NotCleo/JS-PE/tree/main/test), [sw/tests/](https://github.com/NotCleo/JS-PE/tree/main/sw/tests) |
| Verification | [VERIFICATION.md](https://github.com/NotCleo/JS-PE/blob/main/docs/VERIFICATION.md), [formal results](https://github.com/NotCleo/JS-PE/blob/main/formal/RESULTS.md), [LOG_INDEX.md](https://github.com/NotCleo/JS-PE/blob/main/docs/LOG_INDEX.md) (every CI run behind a number) |
| Gate level, timing simulation, equivalence | [VERIFICATION.md](https://github.com/NotCleo/JS-PE/blob/main/docs/VERIFICATION.md) section 8, [SDF_SIM.md](https://github.com/NotCleo/JS-PE/blob/main/docs/SDF_SIM.md), [NETLIST_EQUIV.md](https://github.com/NotCleo/JS-PE/blob/main/docs/NETLIST_EQUIV.md) |
| GDS, precheck, sign-off | [section 4](#4-verification-and-sign-off), [files/](https://github.com/NotCleo/JS-PE/tree/main/files) (the files of every flow step), [3D layout viewer](https://gds-viewer.tinytapeout.com/?pdk=ihp-sg13cmos5l&model=https%3A%2F%2Fnotcleo.github.io%2FJS-PE%2Ftinytapeout.oas), [POWER.md](https://github.com/NotCleo/JS-PE/blob/main/docs/POWER.md), [IR_DROP.md](https://github.com/NotCleo/JS-PE/blob/main/docs/IR_DROP.md) |
| Architecture | [ARCHITECTURE.md](https://github.com/NotCleo/JS-PE/blob/main/docs/ARCHITECTURE.md), [spec/ARCH.md](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/ARCH.md) |
| Instruction set | [ISA_REFERENCE.md](https://github.com/NotCleo/JS-PE/blob/main/docs/ISA_REFERENCE.md), [spec/ISA.md](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/ISA.md), [isa.yaml](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/isa.yaml) |
| Assembler and programs | [jspe_asm.py](https://github.com/NotCleo/JS-PE/blob/main/sw/jspe_asm.py), [PROGRAMS.md](https://github.com/NotCleo/JS-PE/blob/main/docs/PROGRAMS.md), [programs](https://github.com/NotCleo/JS-PE/tree/main/docs/spec/programs), [scenarios/](https://github.com/NotCleo/JS-PE/tree/main/scenarios) |
| Software we did not write | [INTEROP.md](https://github.com/NotCleo/JS-PE/blob/main/docs/INTEROP.md) |
| AI tool use | [section 8](#8-how-it-was-built), [AI_USAGE.md](https://github.com/NotCleo/JS-PE/blob/main/docs/AI_USAGE.md), [docs/ai/](https://github.com/NotCleo/JS-PE/tree/main/docs/ai) |
| What is not claimed | [LIMITS.md](https://github.com/NotCleo/JS-PE/blob/main/docs/LIMITS.md) |
| Tiny Tapeout datasheet | [info.md](https://github.com/NotCleo/JS-PE/blob/main/docs/info.md) |
| How to run it on the demo board | [DEMO_BOARD.md](https://github.com/NotCleo/JS-PE/blob/main/docs/DEMO_BOARD.md) (simulated, not yet run on a board) |
| Board run | the FPGA build on an Arty S7-25 ([results](https://github.com/NotCleo/JS-PE/blob/main/docs/FPGA_MANUAL_ARTY_S7.md#tested-on-a-board-arty-s7-25)); no video |

**Contents:** [At a glance](#1-at-a-glance) · [How it works](#2-how-it-works) · [Protocols](#3-protocols) · [Verification and sign-off](#4-verification-and-sign-off) · [Limits](#5-limits) · [Reproduce](#6-reproduce) · [Repository map](#7-repository-map) · [How it was built](#8-how-it-was-built) · [Future work](#9-future-work) · [Glossary](#10-glossary) · [Acknowledgements and licence](#11-acknowledgements-and-licence)

----

## 1. At a glance

| Item | Value |
|---|---|
| Process | IHP SG13 130 nm through the Tiny Tapeout IHP template, 8x4 tiles |
| Architecture | 4 engines, 512 x 16 shared program memory (SRAM macro), 67 instructions, 3-pin host link |
| Protocols | UART, SPI controller and target, I2C controller and target; not designed in: WS2812, Manchester, CAN 2.0A/B, USB low speed, UART→SPI and I2C→UART bridges, SPI/I2C/UART monitors, pulse meter, frequency counter, NEC IR, autobaud UART, fault-injection builds (all simulation) |
| Clock | 50 MHz rated (≈55.7 MHz estimate from slack; a 55.6 MHz layout run failed); host demos run at 48 MHz; 10BASE-T Ethernet runs at 40 MHz |
| Area | 41.1 % of the core including the SRAM macro (limit: 60 %) |
| Sign-off | Tiny Tapeout precheck, DRC, LVS and antenna pass; setup and hold met in all corners |
| Tests at RTL | 191/191 system tests at RTL, in lockstep with the simulator, all of them in CI |
| Tests at gate level | 191/191 on the post-layout netlist with random power-up, in CI ([gds run 50574104214](https://github.com/NotCleo/JS-PE/actions/runs/50574104214)); at the Gate 2 sign-off 167/167 (every test of that day) on each of 3 seeds |
| Gate level from X start-up | Gate 2 sign-off: 164 of 167 pass, 3 fail when every flip-flop starts as unknown: an effect of the simulation models ([VERIFICATION](https://github.com/NotCleo/JS-PE/blob/main/docs/VERIFICATION.md) section 8) |
| Toolchain and proofs | 4 752 assembler/simulator tests: 4 744 pass in CI (4 048 on every push, 696 slow ones in the full run), 8 slow tests pass locally; 232 formal properties proven |
| Flexibility trial | Trial: 4 of 5 randomly drawn protocols PASS on the frozen chip; lpc failed criterion 5: the sigrok decode check that was fixed before the draw. Gate level for the 15 trial tests is in CI ([gds run 50439717436](https://github.com/NotCleo/JS-PE/actions/runs/50439717436)) ([trial](https://github.com/NotCleo/JS-PE/blob/main/docs/FLEXIBILITY_TRIAL.md)) |
| Hardware | FPGA build run on an Arty S7-25 board: 11 functions confirmed ([results](https://github.com/NotCleo/JS-PE/blob/main/docs/FPGA_MANUAL_ARTY_S7.md#tested-on-a-board-arty-s7-25)); no silicon yet, Arty A7-100T untested |

----

## 2. How it works

Jane Street asked for an open-source, general-purpose protocol emulator, "reprogrammable enough to support new protocols *after* fabrication". UART, SPI and I2C come first; low-speed USB and 10 Mbit Ethernet are stretch goals. The post points at RP2040 PIO and TI PRU and asks what you would do differently; Cleo is not modelled on either.

The constraints: 8x4 Tiny Tapeout tiles, 24 I/O pins (only the 8 bidirectional ones can be open-drain), about 10 ns pad round trip, a clock from the RP2350 on the demo board, and a chip that loses its program when deselected, so the host must be able to reload it at any time.

Design goal: running protocols that were not designed in.


![](https://github.com/NotCleo/JS-PE/blob/main/docs/images/floorplan.jpeg?raw=true)

*Cleo's layout in the Tiny Tapeout GDS viewer (GDS of CI run [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957); `src/` = tag rtl-freeze): SRAM 512 x 16 at bottom left, logic in the middle, fill cells on the right.*

[Open the layout in 3D: Tiny Tapeout GDS viewer](https://gds-viewer.tinytapeout.com/?pdk=ihp-sg13cmos5l&model=https%3A%2F%2Fnotcleo.github.io%2FJS-PE%2Ftinytapeout.oas). Block diagram: [ARCHITECTURE](https://github.com/NotCleo/JS-PE/blob/main/docs/ARCHITECTURE.md).

![](https://github.com/NotCleo/JS-PE/blob/main/docs/images/art_preview.jpeg?raw=true)

*Artwork preview only: not in the GDS submitted for judging; planned for the Tiny Tapeout shuttle if Tiny Tapeout accepts it.*

| Part | What it does |
|---|---|
| Engines (4) | each waits on one instruction and acts in the clock its event (timer, pin edge, host FIFO) arrives; each has a 16-bit timer, a shifter with taps for parity and CRC, three registers, an ALU and four logical pins that can be bound to any input |
| Program memory | 512 x 16 words (one IHP SRAM macro) shared by time slots: each engine owns a fixed slot, so fetch time never depends on the other engines and timing can be checked before the program runs |
| Pads | every output pad has exactly one owner and only the host can enable it, so engines cannot fight over a pin |
| Host link | 3 pins to the RP2350: loads programs, starts and stops engines, and streams bytes and events both ways |
| Toolchain | assembler with a static timing check, cycle-accurate simulator, MicroPython host library; one ISA file generates the tables for all of them and for the RTL |

Instructions are 16 bits wide: 67 of them in 6 formats, covering pin actions, branches, arithmetic, host streams, and timer and shifter control.

Code identifiers use the prefix jspe_ (the project's working name); the chip is Cleo.

Why this shape:

- A fixed hardware lane per protocol family only serves the protocols foreseen at design time, and a single CPU runs out of reaction time once two protocols run together.
- Events are latched, so a busy engine answers late instead of silently missing an edge.
- Line coding, bit stuffing and CRC come from generic shifter taps, not dedicated blocks. CAN was built from them.
- The assembler refuses to build a program that can miss a timing deadline it was given.

More: [architecture](https://github.com/NotCleo/JS-PE/blob/main/docs/ARCHITECTURE.md), [instruction set](https://github.com/NotCleo/JS-PE/blob/main/docs/ISA_REFERENCE.md), [design rationale](https://github.com/NotCleo/JS-PE/blob/main/docs/DESIGN_RATIONALE.md).

----

## 3. Protocols

All rates are from simulation.

### Headline protocols

| Protocol | Class | Rate | Checked against |
|---|---|---|---|
| UART, TX and RX | brief | 1 Mbaud tested | independent models; RTL lockstep; gate level |
| SPI, controller and target | brief | 6.25 MHz controller, 4.44 MHz target | independent models; RTL lockstep; gate level |
| I2C, controller and target | brief | 400 kHz; controller 0.83 MHz (Fm+) | independent models with rise times; RTL lockstep; gate level |
| USB 2.0 low speed, HID device | stretch goal | 1.5 Mbit/s at a 48 MHz clock | Linux enumerates it over USB/IP (simulator); RTL lockstep ([interop](https://github.com/NotCleo/JS-PE/blob/main/docs/INTEROP.md)) |
| 10BASE-T Ethernet: [TX program](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/programs/eth_tx.s), RX hardware block | stretch goal | 10 Mbit/s line at a 40 MHz clock | Linux ARP and `arping` over a TAP device against the RTL |
| JTAG, probe and target | debug | probe 6.25 MHz; target 1.39 MHz | OpenOCD drives the target on the RTL; TAP models |
| SWD, probe and target | debug | probe 8.3 MHz; target 781 kHz | OpenOCD drives the target on the RTL; wire-protocol models |
| CAN 2.0A/B | not designed in | 1 Mbit/s on a bench bus; 500 kbit/s with a transceiver's delay | ISO 11898-1 node model; RTL lockstep |
| WS2812 LED strip | not designed in | 794 kbit/s, the LED's own rate | independent decoder; RTL lockstep |
| Bridges and monitors, no host in the data path | not designed in | UART to SPI 3.57 Mbaud; SPI monitor 12.5 MHz SCK | bus models; scenario files |

### All protocols

| Protocol | What it does | Fastest rate |
|---|---|---|
| UART | TX and RX; 5–9 data bits, parity, 1–2 stop bits, RTS/CTS | 1 Mbaud tested (TX up to 4.5 Mbaud by analysis) |
| [UART layers](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/programs/uart_options_design.md) \*\* | RS-485, Modbus RTU, DMX512, LIN controller and responder, MIDI, SDI-12, ISO 7816 T=0, IrDA SIR, 9-bit multidrop, half duplex, 3-sample majority | 1 to 1.8 Mbaud (majority 555 kbaud, LIN responder 277 kbaud) |
| SPI controller | modes 0–3, MSB or LSB first, 1–16-bit words | 6.25 MHz |
| SPI target | register device, modes 0–3 | 4.44 MHz |
| [SPI options](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/programs/spi_options_design.md) \*\* | 3-wire, Microwire (controller, 93C46 / 93C66 emulation, National frame), TI SSI, 2 or 4 chip selects, active-high CS, daisy chain, 24/32-bit words, dual SPI, serial-flash personality (JEDEC ID, read, program, erase) | controllers 6.25 MHz SCK; targets 1.06 to 5 MHz |
| I2C controller | START, repeated START, STOP, ACK/NACK, clock stretching | 100 and 400 kHz to the standard's timing; 0.83 MHz (Fm+) |
| I2C target | 7-bit address, read and write, clock stretching | 400 kHz |
| [I2C options](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/programs/i2c_options_design.md) \*\* | 10-bit addressing, general call, START byte, multi-controller arbitration and clock synchronisation, bus recovery, bus-busy / stuck-low watcher with the SMBus timeout, SMBus PEC, EEPROM and register-map sensor personalities | 400 kHz |
| WS2812 \* | LED strip driver | the LED's own rate (794 kbit/s) |
| Manchester \* | TX, and RX with clock recovery | 2.27 Mbit/s TX, 2.78 Mbit/s RX |
| CAN 2.0A \* | 11-bit IDs, arbitration, bit stuffing, CRC-15, ACK, error flags | 500 kbit/s |
| [CAN 2.0A/B, listen-only, FD monitor](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/programs/can2b.s) \*\* | 11- and 29-bit IDs, EOF checks, overload frames, optional SJW resynchronisation and triple sampling; listen-only; CAN FD receive without bit-rate switching, CRC on the RP2350 | 1 Mbit/s on a bench bus; 500 kbit/s with a transceiver's loop delay |
| [USB 2.0 low speed](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/programs/usb_ls.s) \*\* | HID keyboard device: NRZI, stuffing, CRC5/16, ACK/NAK/STALL; RP2350 answers SETUPs. Further programs: on-chip CRC-5, bus reset and suspend options, a passive sniffer, a host for one device | 1.5 Mbit/s (fixed by USB LS), 48 MHz clock |
| [Bridge UART → SPI](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/programs/bridge_uart_spi.s) \*\* | UART RX to SPI controller TX through a ring in memory, no host in the data path | 3.57 Mbaud in |
| [Bridge I2C → UART](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/programs/bridge_i2c_uart.s) \*\* | I2C target writes forwarded to UART TX, SCL stretched while the UART is busy | 400 kHz I2C |
| Monitors \*\* ([SPI](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/programs/spi_mon.s), [I2C](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/programs/i2c_mon.s), [UART](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/programs/uart_mon.s)) | passive: every pad stays released; optional timestamps; decoders in [host/monitor.py](https://github.com/NotCleo/JS-PE/blob/main/host/monitor.py) | SPI 12.5 MHz SCK, I2C 1 MHz, UART 2.63 Mbaud both lines |
| Measurement \*\* ([meter](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/programs/meter.s), [freq](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/programs/freq.s), [NEC](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/programs/nec.s), [autobaud](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/programs/autobaud.s)) | pulse widths ±1 clk, frequency per gate window, NEC IR frames, UART rate lock on 0x55; decoders in [host/measure.py](https://github.com/NotCleo/JS-PE/blob/main/host/measure.py) | input ≤ 7.1 MHz; autobaud 300 baud–1 Mbaud |
| [Buses, sensors, drivers](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/programs/f11_design.md) \*\* | UPDI, SWIM, SSI / BiSS-C (master and encoder), HX711, SAE J1850 VPW and PWM, Profibus-DP UART layer, S/PDIF transmit (link-rate and jitter limits), SD card in SPI mode, MAX7219, TM1637, step / direction | each its own rate: Profibus 1.5 Mbit/s, SD and MAX7219 6.25 MHz SCK, J1850 10.4 / 41.6 kbit/s ([matrix](https://github.com/NotCleo/JS-PE/blob/main/docs/PROTOCOL_MATRIX.md) rows 11.x) |
| [Timing, audio, vehicle and space links](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/programs/f12_design.md) \*\* | IRIG-B time code, PSI5 sensor and ECU, Futaba S.BUS, SpaceWire signal and character level, Quad SPI flash read (`6Bh`), Differential Manchester, SMPTE LTC, S/PDIF receive, ARP and UDP transmit over MII or 10BASE-T | each its own rate: Quad SPI 8.3 MHz SCK, SpaceWire 25 Mbit/s with ideal edges (10 in RTL), Differential Manchester 3.5 Mbit/s TX and 1.85 RX, S/PDIF 48 kHz ([matrix](https://github.com/NotCleo/JS-PE/blob/main/docs/PROTOCOL_MATRIX.md) rows 12.x) |

\* Not designed in: run on the frozen RTL with no RTL change. \*\* Added after the 18 Nov freeze, also programs only (simulation: ISS, most also in RTL lockstep). WS2812 and Manchester were sketched while the ISA was being written, so they may have shaped it; CAN was written entirely afterwards. Since the 18 Nov freeze the RTL changed in three ways: a reset bug fix found by formal verification (D109), the memory feeder (D249, 30 Nov) and the 10BASE-T receive block (8 Dec). No row in this table uses the receive block.


### Flexibility trial

Five protocols drawn by a public random beacon after the chip was frozen, each written as a program for the unchanged chip within a 72 h box; the pass rules were published before the draw ([FLEXIBILITY_TRIAL](https://github.com/NotCleo/JS-PE/blob/main/docs/FLEXIBILITY_TRIAL.md)).

| Protocol | Words / engines | Verdict | Cause |
|---|---|---|---|
| TDM audio | 59 / 2 | PASS | |
| LPC bus | 144 / 2 | FAIL | sigrok's `lpc` decoder reads neither I/O writes nor wait states; ISS, RTL and gate level pass |
| EM4100 RFID | 66 / 2 | PASS | |
| Qi backchannel | 85 / 2 | PASS | |
| SEGA Maple bus | 138 / 1 | PASS | |

Unique capabilities:

- Scenario runner: one YAML file (programs, pins, stimulus, expected traffic) runs on the simulator, the RTL and the board, after a conflict check of engines, pads, memory, slot map and LFSR ([host/scenario.py](https://github.com/NotCleo/JS-PE/blob/main/host/scenario.py), [scenarios/](https://github.com/NotCleo/JS-PE/tree/main/scenarios), [HOST_INTERFACE 10](https://github.com/NotCleo/JS-PE/blob/main/docs/HOST_INTERFACE.md)); the board backend is not run on hardware yet.
- PIO host link: the RP2350's PIO runs the host link at 4 clk per bit, 4x the hardware UART ([design](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/pio_link_design.md), [host/jspe.py](https://github.com/NotCleo/JS-PE/blob/main/host/jspe.py)); validated against a PIO model and two independent references, not on hardware.

- Fault injection: `-D FAULTS=1` builds of the UART TX, I2C target, SPI target and CAN programs inject one armed fault each (wrong parity, low stop bit, break; NACK, extra stretch, ignored address, stuck SDA; flipped bits, short/long SPI words; a bad CAN CRC) at a chosen position, armed by one memory write from the host; seeded random campaigns are reproducible, and every fault is shown to reach the partner's receiver (test EI1). The fault builds trade speed: UART TX ≤ 1.08 Mbaud, SPI target ≤ 1 MHz.

Programs: [docs/spec/programs/](https://github.com/NotCleo/JS-PE/tree/main/docs/spec/programs). Details per protocol: [capability](https://github.com/NotCleo/JS-PE/blob/main/docs/CAPABILITY.md), [programs](https://github.com/NotCleo/JS-PE/blob/main/docs/PROGRAMS.md), and every mode and option against what is built, with the work list: [protocol matrix](https://github.com/NotCleo/JS-PE/blob/main/docs/PROTOCOL_MATRIX.md).

----

## 4. Verification and sign-off

Names used in this repository (`D123` is a decision number in [DECISIONS](https://github.com/NotCleo/JS-PE/blob/main/docs/DECISIONS.md)):

| Name | Meaning |
|---|---|
| 18 Nov program freeze | the RTL on which the first protocols were brought up; it predates the public history. Older records call it `rtl-freeze-v1`, which is not a tag here |
| tag `signoff-v1` (27 Nov) | first public sign-off point: that RTL plus the reset fix D109, built with the 512-word SRAM |
| tag `rtl-freeze-g1` (dc6012e, 7 Dec) | the first freeze tag: adds the memory feeder |
| tag `rtl-freeze` (2387fee) | the Gate 2 final RTL: adds the 10BASE-T receive block; `src/` on main must equal it |
| Gate 2 | the second sign-off, of the RTL with the receive block ([GDS run 49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957)) |
| rtl-v2 | the working name of that RTL, now tag `rtl-freeze` |

The simulator was written from the spec before the RTL. Every program was proven on it against independent protocol models, and the RTL was then compared with it on every output pad in every clock.

| Method | Result |
|---|---|
| Assembler and simulator tests | 4 048 in `make swtest` and CI, all pass; 704 slow ones more in `make swtest-all`: 696 pass in the [full run 48608906344](https://github.com/NotCleo/JS-PE/actions/runs/48608906344), the other 8 pass locally |
| RTL block tests | 65 |
| System tests, RTL and simulator in lockstep | 191/191, the 15 trial tests included |
| Random protocol traffic, every program (RND2) | 17 400/17 400 runs in the simulator (200 seeds x 87 generators), 60/60 on the RTL (20 seeds x UART, SPI, I2C) ([full run 48608906344](https://github.com/NotCleo/JS-PE/actions/runs/48608906344)) |
| Coverage of the RTL by the tests (Verilator) | line 186/188, branch 568/570, expression 1 247/1 261, toggle 10 936/11 470 ([coverage](https://github.com/NotCleo/JS-PE/blob/main/docs/COVERAGE.md)) |
| Random programs on the full chip against the simulator | 200 seeds, 27.9 M clocks without a divergence ([full run 48608906344](https://github.com/NotCleo/JS-PE/actions/runs/48608906344)) |
| Formal proofs (SymbiYosys, 15 blocks) | 232 properties proven |
| Mutation testing of the proofs | 327 of 332 mutants caught, 5 equivalent |

Sign-off of main since Gate 2 ([GDS run 49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957), commit 451bfdc, `src/` = tag rtl-freeze (2387fee), all jobs green; TT action `ttihp27a` = LibreLane 3.1.0rc1 (D434), PDK e73adb4; D438-D441, D444):

| Check | Result |
|---|---|
| Tiny Tapeout precheck | pass |
| DRC (route), LVS, antenna | clean |
| Setup slack at 50 MHz, slow / typ / fast | 2.059 / 6.194 / 6.045 ns |
| Hold slack, slow / typ / fast | 0.601 / 0.283 / 0.104 ns |
| Max slew / max cap | 0 / 0, every corner |
| Placed area | 41.1 % of the core, macro included |
| Power (typ) | 10.86 mW |
| IR drop | PSM 0.38 mV; hand estimate 2.1 % worst per net, 4.2 % VDD+VSS ([IR_DROP](https://github.com/NotCleo/JS-PE/blob/main/docs/IR_DROP.md)) |
| Gate-level tests | CI `gl_test` on this run's netlist, 6 shards, every test: 167 pass, 0 fail, 0 skipped; the same with 3 random power-up seeds and with X start-up ([full run 48608906344](https://github.com/NotCleo/JS-PE/actions/runs/48608906344), same `src/`): random power-up 167/167 on each of 3 seeds; X start-up 164 pass, 3 fail (X pessimism of the models, [VERIFICATION](https://github.com/NotCleo/JS-PE/blob/main/docs/VERIFICATION.md) section 8) |

Before Gate 2 (tag rtl-freeze-g1, commit dc6012e): [GDS run 47765044466](https://github.com/NotCleo/JS-PE/actions/runs/47765044466), setup slack 1.752 ns slow, hold 0.591 / 0.278 / 0.102 ns, 38.7 % placed, 10.24 mW; gate level 165/165 random power-up x 3 seeds ([full run 48577990493](https://github.com/NotCleo/JS-PE/actions/runs/48577990493)).

The 128 x 16 flip-flop fallback (`-DJSPE_MEM_FLOP`) was signed off before on [run 44625407065](https://github.com/NotCleo/JS-PE/actions/runs/44625407065): 57.3 % placed, setup slack 1.18 ns slow, gate level in CI 19 pass, 26 skipped.

Details: [verification](https://github.com/NotCleo/JS-PE/blob/main/docs/VERIFICATION.md), [formal results](https://github.com/NotCleo/JS-PE/blob/main/formal/RESULTS.md).

----

## 5. Limits

Everything that is not claimed, one line each: [LIMITS](https://github.com/NotCleo/JS-PE/blob/main/docs/LIMITS.md). The main points:

- No hardware results: every rate is from simulation, and the host code has never run on an RP2350. The [FPGA version](https://github.com/NotCleo/JS-PE/blob/main/docs/FPGA_MANUAL.md) has run on one Arty S7-25 board ([Arty S7-25 board results](https://github.com/NotCleo/JS-PE/blob/main/docs/FPGA_MANUAL_ARTY_S7.md#tested-on-a-board-arty-s7-25)); that shows the RTL on real pins, not the chip's speed, power or pads.
- 512-word program memory shared by all four engines: CAN (128 words) fits next to UART TX + RX, but every image still has to fit in 512 words.
- Rated 50 MHz. A prefetcher was tried and removed ([D438](https://github.com/NotCleo/JS-PE/blob/main/docs/DECISIONS.md)).
- Flow: no max-slew or max-capacitance violation at any corner (GDS run [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957)); precheck passes.
- I2C multi-controller operation takes two engines (i2c_mc.s + i2c_busw.s); i2c_ctrl.s assumes a single controller. CAN leaves fault confinement to the host; CAN FD is receive-only (no ACK) with the CRC checked on the RP2350.
- Ethernet 10BASE-T receive and transmit is claimed in simulation: Linux's neighbour resolution and `arping` got ARP replies from a Cleo address through a TAP device on the RTL simulation (`ip neigh`: `198.18.7.2 lladdr 02:c1:e0:00:00:02 REACHABLE`; `arping`: unicast reply), RTL equal to the simulator every clock ([INTEROP](https://github.com/NotCleo/JS-PE/blob/main/docs/INTEROP.md#arp-over-a-tap-device-10base-t-rx-and-tx), [CI run 49590575074](https://github.com/NotCleo/JS-PE/actions/runs/49590575074/job/152706517560), arp job). The chip does the Manchester coding, framing and CRC; the analog Pmod (RJ45 with magnetics, TX resistors, RX comparator) is designed in [ETHERNET_PMOD](https://github.com/NotCleo/JS-PE/blob/main/docs/ETHERNET_PMOD.md) and has not been built.
- Not claimed: USB full speed, RMII (needs a new bit every clock at 50 MHz), Ethernet collisions, autonegotiation (FLP send/decode in simulation; arbitration only on the host, never against a real PHY), any Ethernet on a real cable, I2C Hs-mode or Ultra-fast mode, CAN FD transmit, acknowledge or bit-rate switching, any rate measured on hardware.
- The simulator and the RTL come from the same spec, so a misreading could be shared; the independent protocol models, formal proofs and reviews are the check against that.
- USB low speed runs only in simulation (ISS and RTL lockstep, 48 MHz, [usb_ls.s](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/programs/usb_ls.s)); the RP2350 handles descriptors and, in the default build, token keys (`-D CRC5=1` checks the CRC-5 on chip). The host program serves one directly attached device (no hub).

![](https://github.com/NotCleo/JS-PE/blob/main/docs/images/ethernet.jpeg?raw=true)

*10BASE-T on Cleo: MAC and digital PHY on the chip, analog parts only on the Pmod (simulation only; RMII is not supported). Drawn for this README with ImageMagick.*

----

## 6. Reproduce

Simulation, assembler and tests run on a PC. The demo-board steps are written but not yet run on a demo board.

### Quick start

Needs Python 3.11+, Icarus Verilog, Verilator and Yosys; formal also needs the OSS CAD Suite.

```sh
git clone https://github.com/NotCleo/JS-PE && cd JS-PE
python3 -m venv .venv && . .venv/bin/activate
pip install -r test/requirements.txt
make check       # quick: freeze, lint, ISA files, doc lint, checksums
make lint        # Verilator lint
make swtest      # assembler and simulator tests
make test        # system tests, RTL against the simulator
make formal B=arb
```

Run a scenario (programs, pins, stimulus and expected traffic in one YAML file; conflicts are rejected before load):

```sh
make scenario S=scenarios/uart_echo.yaml               # ISS: PASS/FAIL per expectation
make scenario S=scenarios/uart_echo.yaml BACKEND=rtl   # same file on the RTL (cocotb, lockstep with the ISS)
make scenario S=scenarios/can_uart.yaml BACKEND=board  # build/can_uart.json + .bin for host/scenario_board.py
```

Seven examples in [scenarios/](https://github.com/NotCleo/JS-PE/tree/main/scenarios): UART echo, UART → SPI bridge, seeded fault campaign, UART monitor, pulse meter, USB enumeration, CAN + UART on all four engines. The board backend and the cold start ([HOST_INTERFACE 10](https://github.com/NotCleo/JS-PE/blob/main/docs/HOST_INTERFACE.md)) are written but not run on hardware.

`make help` lists every target. `scripts/fresh_clone_check.sh` runs the quick checks above on a fresh clone, plus the RTL freeze, checksums and CI status, in under a minute. Other targets: `make unit B=<module>` (block tests; `make unit-all`: every block), `make area` (synthesis area), `make mutate B=<block>`, `make gl-all` (gate-level tests). `MEM=flop` on `make lint`, `make test` or `make area` builds the 128 x 16 flip-flop fallback instead of the SRAM macro (assemble with `--mem 128`).

### Adding or modifying a protocol post-silicon (4 steps)

A protocol is a program, so nothing here touches the RTL, the FPGA bitstream or the chip. The example is the 8-word UART transmitter; a new protocol goes the same way.

**1. Write it.** One `guard : operation` per instruction, and a `.deadline` where the next event must not be missed. Start from the nearest program in [PROGRAMS](https://github.com/NotCleo/JS-PE/blob/main/docs/PROGRAMS.md); language: [ISA_REFERENCE](https://github.com/NotCleo/JS-PE/blob/main/docs/ISA_REFERENCE.md). [uart_tx.s](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/programs/uart_tx.s) holds `.deadline 10, tx`: the next start bit may not be late.

**2. Assemble; the timing is checked before anything runs.** A path that can miss its deadline is an error. `build/uart_tx.lst` lists the bound of each path.

```sh
mkdir -p build && python3 sw/jspe_asm.py -D CLK_HZ=50000000 docs/spec/programs/uart_tx.s -o build/uart_tx   # 8 words, 1 engines, 1 deadlines ok
```

**3. Run it in the simulator, then on the RTL.** The first command checks the bits against an independent UART receiver (3 s); the second compares all 24 pads with the simulator in every clock (minutes).

```sh
python3 -m pytest -q sw/tests/test_uart.py -k tx_rates
make test-par M=test_uart J=4
```

The same tests run on the post-layout netlist: `make gl-fetch RUN=49389605957`, then `make gl-local T=test_u1_u4_rates` (needs `gh` and the OSS CAD Suite).

**4. Load it into the running hardware.** On the Arty S7-25, SW3 on (PC mode); this sends "Hello" at 1 Mbaud on `uo_out[0]`:

```console
$ python3 fpga/tools/cleo_pc.py --port /dev/ttyUSB1 load build/uart_tx.bin --send 0:48656c6c6f
```

On the Tiny Tapeout board the RP2350 does the same with `link.load("uart_tx.bin")` and `link.send(0, b"Hello")`, from an image built with `-D CLK_HZ=48000000` (not yet run on that board).

The [flexibility trial](https://github.com/NotCleo/JS-PE/blob/main/docs/FLEXIBILITY_TRIAL.md) used these steps, without `.deadline`, for five protocols drawn at random.

### On the demo board

None of this has run on the Tiny Tapeout demo board yet; the same sequence runs against the RTL in the tests. Step by step, with a script that needs no other file than its image: [DEMO_BOARD.md](https://github.com/NotCleo/JS-PE/blob/main/docs/DEMO_BOARD.md).

1. Select the project, clock it from the RP2350 at 48 MHz and reset it (`tt.shuttle.tt_um_notcleo_jspe.enable()`, `tt.clock_project_PWM(48_000_000)`). Put `mode = ASIC_MANUAL_INPUTS` in the firmware's config.ini so the RP2350 drives only the `ui_in` pins a scenario names, not all eight (cold start: [HOST_INTERFACE 10](https://github.com/NotCleo/JS-PE/blob/main/docs/HOST_INTERFACE.md), [host/coldstart.py](https://github.com/NotCleo/JS-PE/blob/main/host/coldstart.py)).
2. Connect with the host library: `sync()` checks the chip ID.
3. `load("x.bin")` checks the image was built for the same clock, writes the program, reads it back, sets up the pads and starts the engines.
4. Exchange data with `send` and `recv`; program events and errors arrive through `poll`.
5. To switch protocol, load another image; engines you don't replace keep running. After a deselect or reset, load again.

Build the image for the UART demo on the PC:

```sh
python3 sw/jspe_asm.py -D CLK_HZ=48000000 \
    docs/spec/programs/uart_tx.s docs/spec/programs/uart_rx.s -o uart
```

Then, with the board connected:

```console
$ mpremote cp uart.bin host/jspe.py :
$ mpremote run host/examples/uart.py
```

Demos for UART, SPI, I2C, CAN, WS2812, Manchester, the bridges, USB and Ethernet are in [host/examples/](https://github.com/NotCleo/JS-PE/tree/main/host/examples); its table says which need outside hardware. Details: [host interface](https://github.com/NotCleo/JS-PE/blob/main/docs/HOST_INTERFACE.md).

Optional faster link: `host/jspe.py` can run the host link on the RP2350's PIO at 4 clk per bit (12 Mbaud, about 1.2 MB/s each way, 4x the UART), with a DMA ring and a pass-through mode that forwards raw bytes to the PC over USB. **Emulated, not run on hardware:** the host code runs on a PIO model with the ISS and the RTL, and the model is cross-checked against the pico-examples UART programs and an independent PIO emulator ([design](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/pio_link_design.md)).

### Pins and wiring

Only the three host-link pins are fixed; every other pad is assigned by the program. Defaults of the shipped programs:

| Pins | Use |
|---|---|
| `ui_in[3]`, `uo_out[4]`, `uo_out[5]` | host link RX, TX, ready (fixed) |
| `uo_out[0]`, `ui_in[7]` (+ `uo_out[1]`, `ui_in[2]`) | UART TX, RX (+ RTS, CTS) |
| `uio[0]`–`uio[3]` | SPI CS, MOSI, MISO, SCK |
| `uio[6]`, `uio[5]` | I2C SCL, SDA (open-drain) |
| `uio[4]` | CAN (open-drain) |
| `uo_out[2]` | WS2812 data |
| `uo_out[3]`, `ui_in[4]` | Manchester TX, RX |
| `uio[0]`, `uio[1]`, `uio[2]` | 10BASE-T TXP, TXN, RXD (through the Pmod of [ETHERNET_PMOD](https://github.com/NotCleo/JS-PE/blob/main/docs/ETHERNET_PMOD.md), not built; shares pads with the SPI defaults) |

All I/O is 3.3 V with no on-chip pull-ups, and only `uio` pads can be open-drain or tri-state.

| Device | Extra parts |
|---|---|
| UART, SPI, Manchester at 3.3 V | none |
| I2C | two 4.7 kΩ pull-ups to 3.3 V |
| WS2812 strip at 5 V | 74AHCT1G125 level shifter, 330 Ω resistor, 5 V supply with ≥ 470 µF |
| CAN bench (wired-AND, no transceiver) | one pull-up on `uio[4]` |
| RS-232, RS-485, CAN with a transceiver, 5 V logic | a transceiver or level shifter (feasible, not tested) |

Full pin table and wiring diagrams: [PINS.md](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/PINS.md), [interfacing](https://github.com/NotCleo/JS-PE/blob/main/docs/INTERFACING.md).

----

## 7. Repository map

| Path | What |
|---|---|
| [src/](https://github.com/NotCleo/JS-PE/tree/main/src) | RTL (Verilog-2005), flat as Tiny Tapeout requires |
| [src_hardcaml/](https://github.com/NotCleo/JS-PE/tree/main/src_hardcaml) | the same RTL translated by hand into Hardcaml: builds and prints Verilog, not simulated, not checked against `src/`; the chip is built from `src/` |
| [test/](https://github.com/NotCleo/JS-PE/tree/main/test) | cocotb system tests (RTL in lockstep with the simulator) and block tests |
| [sw/](https://github.com/NotCleo/JS-PE/tree/main/sw) | assembler, simulator, ISA generator; [sw/tests/](https://github.com/NotCleo/JS-PE/tree/main/sw/tests) their tests and the protocol models; [sw/trial/](https://github.com/NotCleo/JS-PE/tree/main/sw/trial) the trial draw |
| [formal/](https://github.com/NotCleo/JS-PE/tree/main/formal) | SymbiYosys proofs and their results |
| [host/](https://github.com/NotCleo/JS-PE/tree/main/host) | MicroPython host library and demos for the RP2350; scenario runner (PC) |
| [scenarios/](https://github.com/NotCleo/JS-PE/tree/main/scenarios) | scenario files: programs, pins, stimulus and expected traffic (ISS, RTL, board) |
| [fpga/](https://github.com/NotCleo/JS-PE/tree/main/fpga) | FPGA port for the Arty A7-100T and S7-25; ready bitstreams in fpga/handover/ |
| [files/](https://github.com/NotCleo/JS-PE/tree/main/files) | one folder per ASIC flow step, from the PDK to the precheck, each naming its files |
| [docs/](https://github.com/NotCleo/JS-PE/tree/main/docs) | reader docs, decision log, write-up; [docs/spec/](https://github.com/NotCleo/JS-PE/tree/main/docs/spec) the spec and every program; [docs/history/](https://github.com/NotCleo/JS-PE/tree/main/docs/history), [docs/ai/](https://github.com/NotCleo/JS-PE/tree/main/docs/ai) process records and prompts |
| [scripts/](https://github.com/NotCleo/JS-PE/tree/main/scripts) | doc lint, sigrok cross-check, test summaries, gate-level and flow helpers |
| [.github/](https://github.com/NotCleo/JS-PE/tree/main/.github) | CI workflows: test, verify, gds, docs, interop, fpga, full |
| [.claude/](https://github.com/NotCleo/JS-PE/tree/main/.claude), [CLAUDE.md](https://github.com/NotCleo/JS-PE/blob/main/CLAUDE.md) | Claude Code rules, phase commands and subagents |
| [Makefile](https://github.com/NotCleo/JS-PE/blob/main/Makefile) | every command; `make help` lists them |

----

## 8. How it was built

Cleo was built with Claude Code. The first tape-out-ready version took seven days (2026-11-14 to 2026-11-20); work continued after that. The history before 20 Nov was squashed; older commit hashes in these documents refer to the local repository. The working rules, the phase commands and the plan were drafted with Claude in a chat before the repo existed. The spec came before the code; when something was unclear, Claude stopped and asked, and every decision went into [docs/DECISIONS.md](https://github.com/NotCleo/JS-PE/blob/main/docs/DECISIONS.md). Sessions were short, so all state lived in files and commits.

Before the spec was written, a review covered existing programmable-I/O approaches (RP2040 PIO, TI PRU) and an earlier public entry in this competition. The architecture candidates were drafted first, without that review, and compared against it afterwards. Cleo differs deliberately: `guard : operation` instructions, latched events, time-division fetch with proven latency bounds, four engines sharing one program memory, and formal sign-off.

| Stage | Model | Mode | Result |
|---|---|---|---|
| 0 plan | Claude (chat) | — | rules, phase commands, plan |
| 1 requirements | Opus 5.5 | accept edits | requirements and scope |
| 2 architecture + spec | Fable 5.2 | accept edits | three candidate designs, one chosen; full spec |
| 3 spec review | Fable 5.2 | accept edits | adversarial review, ISA trimmed |
| 4 assembler + simulator | Opus 5.5 | auto | assembler, simulator, protocol models |
| 5 skeleton | Opus 5.5 | auto | first GDS runs |
| 6 RTL | Opus 5.5, Fable 5.2 | plan, auto | all blocks, integrated |
| 7 protocols | Opus 5.5 | auto | 9 programs running |
| 8 sign-off | Opus 5.5 | auto | formal proofs, timing closure, gate-level tests |
| 9 write-up | Opus 5.5 | auto | docs |

| Work | Author | Claude |
|---|---|---|
| Scope and architecture | answered the open questions, chose the architecture and changed it | proposed the questions, wrote three candidates and the spec |
| Decisions | the scope and architecture calls, marked "user decision" or "user request" in [DECISIONS](https://github.com/NotCleo/JS-PE/blob/main/docs/DECISIONS.md) | proposed the rest; the author accepted or rejected each |
| Code, tests, proofs, programs | reviewed through test results and review reports | wrote them |
| Flow and docs | ran and watched the GDS runs, set the rules for the write-up | changed configs, diagnosed failures, wrote the text |
| Images | captured the layout picture in the Tiny Tapeout GDS viewer; asked for the artwork preview ([D479](https://github.com/NotCleo/JS-PE/blob/main/docs/DECISIONS.md)) | trimmed and compressed the layout capture (ImageMagick); made the other three: the Ethernet figure (ImageMagick), the block diagram in ARCHITECTURE (SVG), the artwork preview (script over the GDS) |

More: [AI usage](https://github.com/NotCleo/JS-PE/blob/main/docs/AI_USAGE.md).

----

## 9. Future work

- One CRC unit per engine, so two CRC protocols can run at once.
- Deeper FIFOs, so running streams tolerate a busy host link for longer.
- Capture and replay of pin traffic, for protocols nobody has written a program for yet.
- USB low speed on hardware (the HID demo in host/examples/usb_hid.py has not run on a board).
- 32-bit shifts for long fields.

----

## 10. Glossary

| Term | Meaning |
|---|---|
| `guard : operation` | one instruction: wait for this event, then do this |
| ISS | instruction-set simulator, the Python model of the chip (`sw/jspe_iss.py`) |
| lockstep | RTL and simulator run together and every output pad is compared in every clock |
| RND2 | the random protocol traffic tests |
| X start-up, X pessimism | a gate-level run where every flip-flop starts as "unknown"; the models then keep unknowns that silicon would not have |
| precheck, DRC, LVS, antenna | Tiny Tapeout's submission checks; layout design rules; layout matches netlist; no wire collects damaging charge in manufacture |
| PSM | OpenROAD's power-grid (IR drop) analysis |
| slot, slot map | the engines' fixed turns at the shared memory |
| taps | per-bit helpers of the shifter: parity, run length, CRC |
| TAP device | a Linux virtual network card (not the JTAG TAP) |
| Fm+ | I2C Fast-mode Plus, 1 MHz |
| SJW | CAN resynchronisation jump width |
| NRZI | a line code where a 0 toggles the line |
| Pmod | a small plug-in board on the demo board's connectors |

----

## 11. Acknowledgements and licence

- Jane Street for the competition and the shuttle; Tiny Tapeout and IHP for the template, the flow and the process; the open-source EDA tools (LibreLane/OpenROAD, Yosys, SymbiYosys, Icarus Verilog, Verilator, cocotb); Ken Pettit's IHP SRAM macro walkthrough; Anthropic's Claude.
- Licence: [Apache-2.0](https://github.com/NotCleo/JS-PE/blob/main/LICENSE).
