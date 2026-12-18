![](../../workflows/gds/badge.svg) ![](../../workflows/docs/badge.svg) ![](../../workflows/test/badge.svg) ![](../../workflows/verify/badge.svg)

gds = layout build, Tiny Tapeout precheck and gate-level tests; docs = datasheet build; test = RTL tests; verify = simulator tests and formal proofs.

# Cleo: a programmable protocol emulator ASIC

Cleo is my entry to the [Jane Street protocol emulator ASIC competition](https://blog.janestreet.com/protocol-emulator-asic-competition/): a Tiny Tapeout chip on IHP 130 nm that runs serial protocols as small programs instead of fixed hardware.

![](../../workflows/fpga/badge.svg) ![](https://img.shields.io/badge/FPGA-bitstreams_for_Arty_A7--100T_%2B_Arty_S7--25%2C_not_yet_run_on_a_board-blue)

**FPGA status:** bitstreams of the unchanged RTL are ready for the Digilent Arty A7-100T and Arty S7-25; both meet timing at 50 MHz and pass simulation. The Arty S7-25 build has run on a board: UART, SPI, I2C, PWM, Manchester, WS2812, CAN and loading from a PC work ([Arty S7-25 board results](https://github.com/NotCleo/JS-PE/blob/main/docs/FPGA_MANUAL_ARTY_S7.md#tested-on-a-board-arty-s7-25)); the A7-100T is not yet tested. Manuals for beginners: [Arty A7-100T](https://github.com/NotCleo/JS-PE/blob/main/docs/FPGA_MANUAL_ARTY_A7.md), [Arty S7-25](https://github.com/NotCleo/JS-PE/blob/main/docs/FPGA_MANUAL_ARTY_S7.md). The first tests need only a USB cable.

- Four small engines each hold one instruction, `guard : operation`, and fire it in the clock its event arrives, so a pin edge becomes a pin change in 3–4 clocks.
- The only protocol hardware is one small 10BASE-T Ethernet receive block, added 8 Dec (Gate 2). Apart from it and a generic memory feeder, the RTL has had no new feature since the 18 Nov program freeze: every other protocol is a program. UART, SPI and I2C were the brief; WS2812, Manchester, CAN 2.0A/B, USB low speed, on-chip bridges, bus monitors, measurement programs and fault injection were added later as programs.
- Everything is verified in simulation, at RTL and at gate level. Nothing has run on silicon or a board yet.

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
| GDS, precheck, sign-off | [section 8](#8-verification-and-sign-off), [files/](https://github.com/NotCleo/JS-PE/tree/main/files) (the files of every flow step), [POWER.md](https://github.com/NotCleo/JS-PE/blob/main/docs/POWER.md), [IR_DROP.md](https://github.com/NotCleo/JS-PE/blob/main/docs/IR_DROP.md) |
| Architecture | [ARCHITECTURE.md](https://github.com/NotCleo/JS-PE/blob/main/docs/ARCHITECTURE.md), [spec/ARCH.md](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/ARCH.md) |
| Instruction set | [ISA_REFERENCE.md](https://github.com/NotCleo/JS-PE/blob/main/docs/ISA_REFERENCE.md), [spec/ISA.md](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/ISA.md), [isa.yaml](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/isa.yaml) |
| Assembler and programs | [jspe_asm.py](https://github.com/NotCleo/JS-PE/blob/main/sw/jspe_asm.py), [PROGRAMS.md](https://github.com/NotCleo/JS-PE/blob/main/docs/PROGRAMS.md), [programs](https://github.com/NotCleo/JS-PE/tree/main/docs/spec/programs), [scenarios/](https://github.com/NotCleo/JS-PE/tree/main/scenarios) |
| Software we did not write | [INTEROP.md](https://github.com/NotCleo/JS-PE/blob/main/docs/INTEROP.md) |
| AI tool use | [section 10](#10-how-it-was-built), [AI_USAGE.md](https://github.com/NotCleo/JS-PE/blob/main/docs/AI_USAGE.md), [docs/ai/](https://github.com/NotCleo/JS-PE/tree/main/docs/ai) |
| What is not claimed | [LIMITS.md](https://github.com/NotCleo/JS-PE/blob/main/docs/LIMITS.md) |
| Tiny Tapeout datasheet | [info.md](https://github.com/NotCleo/JS-PE/blob/main/docs/info.md) |
| How to run it on the demo board | [DEMO_BOARD.md](https://github.com/NotCleo/JS-PE/blob/main/docs/DEMO_BOARD.md) (simulated, not yet run on a board) |
| Demo video or board run | none: nothing has run on a board yet |

**Contents:** [At a glance](#1-at-a-glance) · [The challenge](#2-the-challenge) · [How it works](#3-how-it-works) · [Quick start](#4-quick-start) · [Protocols](#5-protocols) · [On the demo board](#6-on-the-demo-board) · [Pins and wiring](#7-pins-and-wiring) · [Verification and sign-off](#8-verification-and-sign-off) · [Limits](#9-limits) · [How it was built](#10-how-it-was-built) · [Repository map](#11-repository-map) · [Future work](#12-future-work) · [Glossary](#13-glossary) · [Acknowledgements and licence](#14-acknowledgements-and-licence)

----

## 1. At a glance

| Item | Value |
|---|---|
| Process | IHP SG13 130 nm through the Tiny Tapeout IHP template, 8x4 tiles |
| Architecture | 4 engines, 512 x 16 shared program memory (SRAM macro), 67 instructions, 3-pin host link |
| Protocols | UART, SPI controller and target, I2C controller and target; not designed in: WS2812, Manchester, CAN 2.0A/B, USB low speed, UART→SPI and I2C→UART bridges, SPI/I2C/UART monitors, pulse meter, frequency counter, NEC IR, autobaud UART, fault-injection builds (all simulation) |
| Clock | 50 MHz rated (≈55.7 MHz estimate from slack; a 55.6 MHz layout run failed); host demos run at 48 MHz; 10BASE-T Ethernet runs at 40 MHz |
| Area | 41.1 % of the core including the SRAM macro (my limit: 60 %) |
| Sign-off | Tiny Tapeout precheck, DRC, LVS and antenna pass; setup and hold met in all corners |
| Tests at RTL | 172/172 system tests at RTL, in lockstep with the simulator (169 in CI, the 3 random-traffic ones in the full run) |
| Tests at gate level | 167/167 on the post-layout netlist with random power-up, on each of 3 seeds |
| Gate level from X start-up | 164 pass, 3 fail when every flip-flop starts as unknown: an effect of the simulation models ([VERIFICATION](https://github.com/NotCleo/JS-PE/blob/main/docs/VERIFICATION.md) section 8) |
| Toolchain and proofs | 4 217 assembler/simulator tests, all passing (CI, weekly full run; the 2 slow ones added on 2026-12-18 locally); 225 formal properties proven |
| Hardware | not tested on a board or silicon yet |

----

## 2. The challenge

Jane Street asked for an open-source, general-purpose protocol emulator, "reprogrammable enough to support new protocols *after* fabrication". UART, SPI and I2C come first; low-speed USB and 10 Mbit Ethernet are stretch goals. The post points at RP2040 PIO and TI PRU and asks what you would do differently; Cleo is not modelled on either.

The constraints: 8x4 Tiny Tapeout tiles, 24 I/O pins (only the 8 bidirectional ones can be open-drain), about 10 ns pad round trip, a clock from the RP2350 on the demo board, and a chip that loses its program when deselected, so the host must be able to reload it at any time.

I optimised for one thing: running protocols that were not designed in.

----

## 3. How it works

![](https://github.com/NotCleo/JS-PE/blob/main/docs/images/floorplan.jpeg?raw=true)

*Layout of the Gate 2 chip, rendered from the GDS of CI run [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957); title and labels added. Block diagram: [ARCHITECTURE](https://github.com/NotCleo/JS-PE/blob/main/docs/ARCHITECTURE.md).*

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

- A fixed hardware lane per protocol family only serves the protocols I anticipated, and a single CPU runs out of reaction time once two protocols run together.
- Events are latched, so a busy engine answers late instead of silently missing an edge.
- Line coding, bit stuffing and CRC come from generic shifter taps, not dedicated blocks. CAN was built from them.
- The assembler refuses to build a program that can miss a timing deadline it was given.

More: [architecture](https://github.com/NotCleo/JS-PE/blob/main/docs/ARCHITECTURE.md), [instruction set](https://github.com/NotCleo/JS-PE/blob/main/docs/ISA_REFERENCE.md), [design rationale](https://github.com/NotCleo/JS-PE/blob/main/docs/DESIGN_RATIONALE.md).

----

## 4. Quick start

Needs Python 3.12, Icarus Verilog, Verilator and Yosys; formal also needs the OSS CAD Suite.

```sh
git clone https://github.com/NotCleo/JS-PE && cd JS-PE
python3 -m venv .venv && . .venv/bin/activate
pip install -r test/requirements.txt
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

Assemble a program:

```sh
python sw/jspe_asm.py -D CLK_HZ=48000000 \
    docs/spec/programs/uart_tx.s docs/spec/programs/uart_rx.s -o uart
```

`make help` lists every target. `scripts/fresh_clone_check.sh` runs the quick checks above on a fresh clone, plus the RTL freeze, checksums and CI status, in under a minute. Other targets: `make unit B=<module>` (block tests; `make unit-all`: every block), `make area` (synthesis area), `make mutate B=<block>`, `make gl-all` (gate-level tests). `MEM=flop` on `make lint`, `make test` or `make area` builds the 128 x 16 flip-flop fallback instead of the SRAM macro (assemble with `--mem 128`).

----

## 5. Protocols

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

\* Not designed in: run on the frozen RTL with no RTL change. \*\* Added after the 18 Nov freeze, also programs only (simulation: ISS, most also in RTL lockstep). WS2812 and Manchester were sketched while the ISA was being written, so they may have shaped it; CAN was written entirely afterwards. Since the 18 Nov freeze the RTL changed in three ways: a reset bug fix found by formal verification (D109), the memory feeder (D249, 30 Nov) and the 10BASE-T receive block (8 Dec). No row in this table uses the receive block.

Unique capabilities:

- Scenario runner: one YAML file (programs, pins, stimulus, expected traffic) runs on the simulator, the RTL and the board, after a conflict check of engines, pads, memory, slot map and LFSR ([host/scenario.py](https://github.com/NotCleo/JS-PE/blob/main/host/scenario.py), [scenarios/](https://github.com/NotCleo/JS-PE/tree/main/scenarios), [HOST_INTERFACE 10](https://github.com/NotCleo/JS-PE/blob/main/docs/HOST_INTERFACE.md)); the board backend is not run on hardware yet.
- PIO host link: the RP2350's PIO runs the host link at 4 clk per bit, 4x the hardware UART ([design](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/pio_link_design.md), [host/jspe.py](https://github.com/NotCleo/JS-PE/blob/main/host/jspe.py)); validated against a PIO model and two independent references, not on hardware.

- Fault injection: `-D FAULTS=1` builds of the UART TX, I2C target, SPI target and CAN programs inject one armed fault each (wrong parity, low stop bit, break; NACK, extra stretch, ignored address, stuck SDA; flipped bits, short/long SPI words; a bad CAN CRC) at a chosen position, armed by one memory write from the host; seeded random campaigns are reproducible, and every fault is shown to reach the partner's receiver (test EI1). The fault builds trade speed: UART TX ≤ 1.08 Mbaud, SPI target ≤ 1 MHz.

Programs: [docs/spec/programs/](https://github.com/NotCleo/JS-PE/tree/main/docs/spec/programs). Details per protocol: [capability](https://github.com/NotCleo/JS-PE/blob/main/docs/CAPABILITY.md), [programs](https://github.com/NotCleo/JS-PE/blob/main/docs/PROGRAMS.md), and every mode and option against what is built, with the work list: [protocol matrix](https://github.com/NotCleo/JS-PE/blob/main/docs/PROTOCOL_MATRIX.md).

----

## 6. On the demo board

None of this has run on a board yet; the same sequence runs against the RTL in the tests. Step by step, with a script that needs no other file than its image: [DEMO_BOARD.md](https://github.com/NotCleo/JS-PE/blob/main/docs/DEMO_BOARD.md).

1. Select the project, clock it from the RP2350 at 48 MHz and reset it (`tt.shuttle.tt_um_notcleo_jspe.enable()`, `tt.clock_project_PWM(48_000_000)`). Put `mode = ASIC_MANUAL_INPUTS` in the firmware's config.ini so the RP2350 drives only the `ui_in` pins a scenario names, not all eight (cold start: [HOST_INTERFACE 10](https://github.com/NotCleo/JS-PE/blob/main/docs/HOST_INTERFACE.md), [host/coldstart.py](https://github.com/NotCleo/JS-PE/blob/main/host/coldstart.py)).
2. Connect with the host library: `sync()` checks the chip ID.
3. `load("x.bin")` checks the image was built for the same clock, writes the program, reads it back, sets up the pads and starts the engines.
4. Exchange data with `send` and `recv`; program events and errors arrive through `poll`.
5. To switch protocol, load another image; engines you don't replace keep running. After a deselect or reset, load again.

```sh
mpremote cp uart.bin host/jspe.py :
mpremote run host/examples/uart.py
```

Demos for UART, SPI, I2C, CAN, WS2812, Manchester, the bridges, USB and Ethernet are in [host/examples/](https://github.com/NotCleo/JS-PE/tree/main/host/examples); its table says which need outside hardware. Details: [host interface](https://github.com/NotCleo/JS-PE/blob/main/docs/HOST_INTERFACE.md).

Optional faster link: `host/jspe.py` can run the host link on the RP2350's PIO at 4 clk per bit (12 Mbaud, about 1.2 MB/s each way, 4x the UART), with a DMA ring and a pass-through mode that forwards raw bytes to the PC over USB. **Emulated, not run on hardware:** the host code runs on a PIO model with the ISS and the RTL, and the model is cross-checked against the pico-examples UART programs and an independent PIO emulator ([design](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/pio_link_design.md)).

----

## 7. Pins and wiring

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

## 8. Verification and sign-off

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
| Assembler and simulator tests | 3 519 in `make swtest` and CI, all pass ([verify run 50236313060](https://github.com/NotCleo/JS-PE/actions/runs/50236313060)); 698 slow ones more in `make swtest-all`, all pass ([full run 48608906344](https://github.com/NotCleo/JS-PE/actions/runs/48608906344), weekly; the 2 added on 2026-12-18 locally) |
| RTL block tests | 65 |
| System tests, RTL and simulator in lockstep | 172/172 (169 in [CI run 50236313048](https://github.com/NotCleo/JS-PE/actions/runs/50236313048), the 3 RND2 tests in the [full run 48608906344](https://github.com/NotCleo/JS-PE/actions/runs/48608906344)) |
| Random protocol traffic, every program (RND2) | 17 400/17 400 runs in the simulator (200 seeds x 87 generators), 60/60 on the RTL (20 seeds x UART, SPI, I2C) ([full run 48608906344](https://github.com/NotCleo/JS-PE/actions/runs/48608906344)) |
| Coverage of the RTL by the tests (Verilator) | line 186/188, branch 568/570, expression 1 247/1 261, toggle 10 936/11 470 ([coverage](https://github.com/NotCleo/JS-PE/blob/main/docs/COVERAGE.md)) |
| Random programs on the full chip against the simulator | 200 seeds, 27.9 M clocks without a divergence ([full run 48608906344](https://github.com/NotCleo/JS-PE/actions/runs/48608906344)) |
| Formal proofs (SymbiYosys, 15 blocks) | 225 properties proven |
| Mutation testing of the proofs | 311 of 316 mutants caught, 5 equivalent |

Counts as of `b3cea74`, checked against their sources by `scripts/doc_lint.py` (CI job docs).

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

## 9. Limits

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

## 10. How it was built

I built Cleo with Claude Code. The first tape-out-ready version took seven days (2026-11-14 to 2026-11-20); work was then extended to 16 December. The history before 20 Nov was squashed; older commit hashes in these documents refer to the local repository. The working rules, the phase commands and the plan were drafted with Claude in a chat before the repo existed. The spec came before the code; when something was unclear, Claude stopped and asked, and every decision went into [docs/DECISIONS.md](https://github.com/NotCleo/JS-PE/blob/main/docs/DECISIONS.md). Sessions were short, so all state lived in files and commits.

Before writing the spec I reviewed existing programmable-I/O approaches (RP2040 PIO, TI PRU) and an earlier public entry in this competition. The architecture candidates were drafted first, without that review, and compared against it afterwards. Cleo differs deliberately: `guard : operation` instructions, latched events, time-division fetch with proven latency bounds, four engines sharing one program memory, and formal sign-off.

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

| Work | Me | Claude |
|---|---|---|
| Scope and architecture | answered the open questions, chose the architecture and changed it | proposed the questions, wrote three candidates and the spec |
| Decisions | the scope and architecture calls, marked "user decision" or "user request" in [DECISIONS](https://github.com/NotCleo/JS-PE/blob/main/docs/DECISIONS.md) | proposed the rest; I accepted or rejected each |
| Code, tests, proofs, programs | reviewed through test results and review reports | wrote them |
| Flow and docs | ran and watched the GDS runs, set the rules for the write-up | changed configs, diagnosed failures, wrote the text |
| Images | — | made both: the layout render with its labels, and the Ethernet figure (ImageMagick) |

More: [AI usage](https://github.com/NotCleo/JS-PE/blob/main/docs/AI_USAGE.md).

----

## 11. Repository map

| Path | What |
|---|---|
| [src/](https://github.com/NotCleo/JS-PE/tree/main/src) | RTL (Verilog-2005) |
| [test/](https://github.com/NotCleo/JS-PE/tree/main/test) | cocotb system tests and block tests |
| [sw/](https://github.com/NotCleo/JS-PE/tree/main/sw) | assembler, simulator, ISA generator and their tests |
| [formal/](https://github.com/NotCleo/JS-PE/tree/main/formal) | formal proofs and results |
| [host/](https://github.com/NotCleo/JS-PE/tree/main/host) | MicroPython host library and demos, scenario runner (PC) |
| [scenarios/](https://github.com/NotCleo/JS-PE/tree/main/scenarios) | scenario files for host/scenario.py (ISS, RTL, board) |
| [docs/spec/](https://github.com/NotCleo/JS-PE/tree/main/docs/spec) | the spec and the example programs |
| [docs/](https://github.com/NotCleo/JS-PE/tree/main/docs) | reader docs and the decision log |
| [docs/history/](https://github.com/NotCleo/JS-PE/tree/main/docs/history), [docs/ai/](https://github.com/NotCleo/JS-PE/tree/main/docs/ai) | design-process records and the prompt list |
| [.claude/](https://github.com/NotCleo/JS-PE/tree/main/.claude), [CLAUDE.md](https://github.com/NotCleo/JS-PE/blob/main/CLAUDE.md) | Claude Code rules, phase commands and subagents |

----

## 12. Future work

- One CRC unit per engine, so two CRC protocols can run at once.
- Deeper FIFOs, so running streams tolerate a busy host link for longer.
- Capture and replay of pin traffic, for protocols nobody has written a program for yet.
- USB low speed on hardware (the HID demo in host/examples/usb_hid.py has not run on a board).
- 32-bit shifts for long fields.

----

## 13. Glossary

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

## 14. Acknowledgements and licence

- Jane Street for the competition and the shuttle; Tiny Tapeout and IHP for the template, the flow and the process; the open-source EDA tools (LibreLane/OpenROAD, Yosys, SymbiYosys, Icarus Verilog, Verilator, cocotb); Ken Pettit's IHP SRAM macro walkthrough; Anthropic's Claude.
- Licence: [Apache-2.0](https://github.com/NotCleo/JS-PE/blob/main/LICENSE).
