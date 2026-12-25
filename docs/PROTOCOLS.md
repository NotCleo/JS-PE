# Protocols

Every protocol Cleo runs: 130 rows of program and role, with size, rate, options, tests, demo, wiring and waveform.
Section 2 is the one table to search; section 3 has one part per family with modes, rates, limits and a check against the standard.
A protocol is a program; only 10BASE-T receive has its own hardware. Every result is a simulation, nothing has run on a chip.

- [1. How to read this page](#1-how-to-read-this-page)
  - [1.1 Status codes](#11-status-codes)
  - [1.2 Sources of a rate](#12-sources-of-a-rate)
- [2. Every protocol](#2-every-protocol)
- [3. Families](#3-families)
  - [3.1 UART](#31-uart)
  - [3.2 SPI](#32-spi)
  - [3.3 I2C](#33-i2c)
  - [3.4 Bridges (UART, SPI, I2C)](#34-bridges-uart-spi-i2c)
  - [3.5 USB low speed](#35-usb-low-speed)
  - [3.6 10BASE-T Ethernet, MDIO, MII](#36-10base-t-ethernet-mdio-mii)
  - [3.7 CAN](#37-can)
  - [3.8 Debug and programming (JTAG, SWD, SWO, SWIM)](#38-debug-and-programming-jtag-swd-swo-swim)
  - [3.9 PS/2](#39-ps2)
  - [3.10 Manchester and Differential Manchester](#310-manchester-and-differential-manchester)
  - [3.11 Measurement](#311-measurement)
  - [3.12 Pulse, LED and motor](#312-pulse-led-and-motor)
  - [3.13 Sensors and encoders](#313-sensors-and-encoders)
  - [3.14 Other buses and links](#314-other-buses-and-links)
  - [3.15 Fault injection](#315-fault-injection)
  - [3.16 Flexibility trial (drawn 17 Dec 2026)](#316-flexibility-trial-drawn-17-dec-2026)
  - [3.17 Limits that hold for every protocol](#317-limits-that-hold-for-every-protocol)
- [4. Combinations that have been run together](#4-combinations-that-have-been-run-together)
- [5. Building an image](#5-building-an-image)
- [6. Adding a program](#6-adding-a-program)
- [7. Row counts, programs without a demo, notes](#7-row-counts-programs-without-a-demo-notes)
  - [7.1 Rows per family](#71-rows-per-family)
  - [7.2 Programs with no host example](#72-programs-with-no-host-example)
  - [7.3 Notes](#73-notes)
- [8. Flexibility trial](#8-flexibility-trial)
  - [Draw](#draw)
  - [Pool](#pool)
  - [Pass criteria](#pass-criteria)
  - [Rules of conduct](#rules-of-conduct)
  - [Run checklist](#run-checklist)
  - [Results](#results)
- [9. Flexibility trial pool: status of all 25](#9-flexibility-trial-pool-status-of-all-25)
- [10. History](#10-history)
  - [10.1 Corrections made while checking (2026-11-27)](#101-corrections-made-while-checking-2026-11-27)
  - [10.2 Change log](#102-change-log)

## 1. How to read this page

Checked against commit `50e3746` (16 Dec 2026), the flexibility trial rows against `37c9c72` (20 Dec 2026). Links point to `main`; line anchors are from that commit and drift when a file changes. Nothing in this table has run on a chip.

How to read the columns:

- **Role:** controller, target, monitor or bridge where the protocol has those roles. Links where both ends are equal (UART, CAN, IR and similar) say **peer** with the direction (TX or RX). A **helper engine** runs beside another program and has no role on the wire by itself.
- **Words:** words in the memory image printed by `python3 sw/jspe_asm.py <file>`, default build of that program alone. The image counts instructions and tables stored in it; a data area that is only reserved and written by the host at run time is not in it and is given as "+ data". Figures marked "(header)" or "(cap)" belong to a preset or option and come from the program header or the "Modes and rates" table.
- **Engines:** from the same assembler run.
- **Max rate:** the "max" line of the program header unless a link says otherwise ("cap" = the "Modes and rates" table of the family). Speeds assume clk 50 MHz unless stated. "As preset" and "as written" are the constants in the file, not a limit.
- **Host example:** a runnable demo: a script in [host/examples](../host/examples), a scenario in [scenarios](../scenarios) run by [host/scenario.py](../host/scenario.py), or [scripts/usbip_cleo.py](../scripts/usbip_cleo.py). "none (library only: x.py)" means a host library drives the program but no demo runs it. "(ISS only)": the demo script has run against the simulator, not on a board.
- **Tests:** ISS = pytest files in [sw/tests](../sw/tests); RTL = cocotb files in [test](../test). Up to three files per level, each linked to a test that loads the program; "+N more" counts the other files. GL = the same cocotb tests on the gate-level netlist, counted from [gls_func_pass_fail.rpt](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt) (GDS run 49389605957: 167 pass, 0 fail, 3 not run). A test that loads several programs counts for each of them.
- **Sigrok decoder:** the libsigrokdecode decoder that [VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check) reports for the RTL tests of that program. "none" links to the "Not covered" reason where that report gives one.

In the master table: "Options" are the `.equ` names that `-D NAME=value` changes; "ISS ✓ 16" means that 16 test files run the program on the simulator, "RTL ✓ 8" the same on the RTL, "GL 27" that 27 gate-level tests of it pass; "direct" wiring needs no part at 3.3 V. "Trial" is the result of the flexibility trial (section 8), for the protocols drawn in it.

### 1.1 Status codes

Every Cleo cell was checked against the "Modes and rates" tables, the program headers in [docs/spec/programs](spec/programs) and the tests (2026-11-27). Rates assume the 50 MHz sign-off clock unless stated; source tags as below (R = RTL lockstep, I = ISS, B = static bound or header derivation).

| Code | Meaning |
|---|---|
| **DONE** | Implemented and verified in simulation (ISS tests; RTL lockstep for at least one representative configuration of the family) |
| **PART** | Partly implemented (see note) |
| **PROG** | Possible as a program on the current chip, not written yet |
| **HOST** | Belongs in host software (RP2350/PC), not on the chip |
| **RTL** | Needs new hardware (RTL change) |
| **NO** | Not possible on this chip (pads, clock, analog or pin count) |
| **VERIFY** | Feasibility not yet measured |

### 1.2 Sources of a rate

All figures are from simulation: there is no silicon yet, and no hardware result is claimed. Each rate carries its source:

| Tag | Source |
|---|---|
| R | measured on the RTL in a cocotb lockstep test (the ISS agrees clock for clock) |
| G | the same test passed on the post-layout netlist: shipped SRAM build, Gate 2 GDS run 49389605957 (CI `gl_test`, 167/167; the [full run 48608906344](https://github.com/NotCleo/JS-PE/actions/runs/48608906344) with random power-up on 3 seeds, 167/167 each) and the flop fallback run 44625407065 (`make gl-all`, before Gate 2); most tests shorten their configuration list at gate level (e.g. UART rates: 1 Mbaud only) |
| I | measured on the ISS in a pytest test |
| B | limit from the assembler's static arming bound (checked against the ISS by T5/T6, D100) or from the program header's timing derivation, not run at that rate |

"Freeze" says whether the program existed at the 18 Nov program freeze (commit `42457db`, before the public history). Since then the RTL changed by one bug fix (D109, engine reset FP = 1), the memory feeder (D249) and the 10BASE-T receive block; no protocol in these tables has its own hardware. Tags: [README section 5](../README.md#5-verification-and-sign-off).

## 2. Every protocol

Programs live in [docs/spec/programs/](spec/programs). Each file starts with a header that states its words, clocks per bit, maximum rate, engines, pins, host stream format, events and timing assumptions; the `.deadline` and `.assume` lines inside make the assembler check the timing claims.

| Protocol | Role | Program | Words | Engines | Max rate | Options (`-D`) | Tests | Demo | Wiring | Waveform | Trial |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **[UART](#fam-uart)** | | | | | | | | | | | |
| UART (8N1, parity, 9-bit) | peer (TX) | [uart_tx.s](spec/programs/uart_tx.s#L2) | 8 | 1 | 4.5 Mbaud (BIT ≥ 11) | `BAUD`, `CLK_HZ`, `DBITS`, `PARITY`, `STOP2`, `STOP15`, `INV`, `MSB`, `CTS` | ISS ✓ 16, RTL ✓ 8, GL 27, sigrok `uart` | [uart.py](../host/examples/uart.py) | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-uart-tx) | - |
| UART (8N1, parity, 9-bit) | peer (RX) | [uart_rx.s](spec/programs/uart_rx.s#L2) | 8 | 1 | 3.3 Mbaud 8N1; 2.6 with parity or 9 bits; 2.1 with both | `RXPIN`, `RTS` | ISS ✓ 13, RTL ✓ 7, GL 25, sigrok `uart` | [uart.py](../host/examples/uart.py) | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-uart-rx) | - |
| UART with autobaud (0x55 sync) | peer (RX) | [autobaud.s](spec/programs/autobaud.s#L2) | 75 | 1 | 300 baud to 1 Mbaud | `RXPIN` | ISS ✓ 1, RTL -, GL -, sigrok - | - | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-autobaud) | - |
| UART, both directions | monitor | [uart_mon.s](spec/programs/uart_mon.s#L2) | 12 | 2 | 2.63 Mbaud with TS=0 (TS=2: 1 Mbaud; TS=1: 156 kbaud), simulation only | `BAUD`, `TS`, `IDLE`, `INV`, `PIN_A`, `PIN_B`, `ENG_A`, `ENG_B` | ISS ✓ 2, RTL -, GL -, sigrok - | [uart_monitor.yaml](../scenarios/uart_monitor.yaml) | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-uart-mon) | - |
| Framed UART TX: RS-485, LIN controller, DMX512, Modbus RTU presets | controller (TX) | [uart_frm.s](spec/programs/uart_frm.s#L3) | 29 | 1 | 1.6 Mbaud (BIT ≥ 31) | `BAUD`, `DBITS`, `PARITY`, `STOP2`, `INV`, `LEAD`, `MAB`, `TAIL`, `GAP`, `CRC` | ISS ✓ 2, RTL ✓ 2, GL 4, sigrok ✓ | - | [rs485](WIRING.md#wire-rs485) | [view](https://notcleo.github.io/cleo-gallery/#wave-uart-frm) | - |
| UART RX with gap timing (idle timeout, Modbus RTU framing) | peer (RX) | [uart_gap.s](spec/programs/uart_gap.s#L3) | 21 | 1 | 1.72 Mbaud (BIT ≥ 29; Modbus BIT ≥ 32) | `BAUD`, `IDLEB`, `MODBUS`, `STOP2`, `PARITY`, `DBITS`, `INV`, `RXPIN` | ISS ✓ 3, RTL ✓ 3, GL 4, sigrok `uart; uart + modbus` | - | [rs485](WIRING.md#wire-rs485) | [view](https://notcleo.github.io/cleo-gallery/#wave-uart-gap) | - |
| UART RX with break by length (DMX512 RX, LIN) | peer (RX) | [uart_brk.s](spec/programs/uart_brk.s#L3) | 21 | 1 | 1.72 Mbaud; 1.28 with parity | `BAUD`, `BRKB`, `DBITS`, `PARITY`, `INV` | ISS ✓ 1, RTL ✓ 1, GL 2, sigrok `dmx512 + uart; uart + lin` | - | [rs485](WIRING.md#wire-rs485) | [view](https://notcleo.github.io/cleo-gallery/#wave-uart-brk) | - |
| 9-bit multidrop RX, own-address match | target | [uart_md.s](spec/programs/uart_md.s#L2) | 24 | 1 | 1.06 Mbaud (BIT ≥ 47) | `ADDR`, `BCAST`, `BAUD`, `INV` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `uart` | - | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-uart-md) | - |
| UART RX, 3-sample majority + noise flag | peer (RX) | [uart_maj.s](spec/programs/uart_maj.s#L2) | 34 | 1 | 555 kbaud; 520 with parity | `BAUD`, `DBITS`, `PARITY`, `INV`, `DELTA` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `uart` | - | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-uart-maj) | - |
| Half-duplex single-wire UART, collision detect (SDI-12, UPDI presets) | peer (TX + RX) | [uart_hd.s](spec/programs/uart_hd.s#L3) | 55 | 1 | 1.25 Mbaud (BIT ≥ 40) | `BAUD`, `DBITS`, `PARITY`, `INV`, `OD`, `MARKB`, `PIN2` | ISS ✓ 2, RTL ✓ 2, GL 3, sigrok `uart` | - | [hd](WIRING.md#wire-hd) | [view](https://notcleo.github.io/cleo-gallery/#wave-uart-hd) | - |
| IrDA SIR | peer (TX) | [irda_tx.s](spec/programs/irda_tx.s#L2) | 10 | 1 | 115200 baud as written; 1.78 Mbaud max | `BAUD`, `PULSE`, `INV` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok - | - | [irda](WIRING.md#wire-irda) | [view](https://notcleo.github.io/cleo-gallery/#wave-irda-tx) | - |
| IrDA SIR | peer (RX) | [irda_rx.s](spec/programs/irda_rx.s#L2) | 19 | 1 | 115200 baud as written; 1 Mbaud max | `BAUD`, `INV`, `RXPIN`, `SIGN` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok - | - | [irda](WIRING.md#wire-irda) | [view](https://notcleo.github.io/cleo-gallery/#wave-irda-rx) | - |
| LIN responder (controller: uart_frm preset + host) | target | [lin_resp.s](spec/programs/lin_resp.s#L3) | 78 + 44 record words | 1 | 20 kbaud as written; 277 kbaud max | `BAUD`, `NREC`, `RSP`, `REC` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok - | - | [lin](WIRING.md#wire-lin) | [view](https://notcleo.github.io/cleo-gallery/#wave-lin-resp) | - |
| ISO 7816-3 T=0 character layer | controller (terminal) or target (card) | [iso7816.s](spec/programs/iso7816.s#L3) | 64 | 1 | 1.08 Mbit/s (BIT ≥ 46) | `BAUD`, `INVC`, `NRETRY`, `GUARD`, `TURN` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `uart` | - | [iso7816](WIRING.md#wire-iso7816) | [view](https://notcleo.github.io/cleo-gallery/#wave-iso7816) | - |
| DMX512 (preset: uart_frm DMX + uart_brk) | controller (TX) and target (RX) | preset of [uart_frm.s](spec/programs/uart_frm.s) + [uart_brk.s](spec/programs/uart_brk.s) | 34 + 21 (header) | 2 | 250 kbaud as preset; tested at 250 kbaud (ISS) and 1 Mbaud (RTL) | `BAUD`, `DBITS`, `PARITY`, `STOP2`, `INV`, `LEAD`, `MAB`, `TAIL`, `GAP`, `CRC`, `BRKB` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `dmx512 + uart` | - | [rs485](WIRING.md#wire-rs485) | [view](https://notcleo.github.io/cleo-gallery/#wave-uart-frm) | - |
| Modbus RTU (preset: uart_frm + uart_gap MODBUS=1) | controller or target | preset of [uart_frm.s](spec/programs/uart_frm.s) + [uart_gap.s](spec/programs/uart_gap.s) | 43 + 46 (header) | 2 | 1.6 / 1.72 Mbaud program limits | `BAUD`, `DBITS`, `PARITY`, `STOP2`, `INV`, `LEAD`, `MAB`, `TAIL`, `GAP`, `CRC`, `IDLEB`, `MODBUS`, `RXPIN` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `uart + modbus` | - | [rs485](WIRING.md#wire-rs485) | [view](https://notcleo.github.io/cleo-gallery/#wave-uart-frm) | - |
| LIN controller (preset: uart_frm + host) | controller | preset of [uart_frm.s](spec/programs/uart_frm.s) | see uart_frm | 1 | 19200 baud as preset | `BAUD`, `DBITS`, `PARITY`, `STOP2`, `INV`, `LEAD`, `MAB`, `TAIL`, `GAP`, `CRC` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `uart + lin` | - | [lin](WIRING.md#wire-lin) | [view](https://notcleo.github.io/cleo-gallery/#wave-uart-frm) | - |
| SDI-12 (preset: uart_hd) | controller (data recorder) or target (sensor) | preset of [uart_hd.s](spec/programs/uart_hd.s#L3) | 66 (header) | 1 | 1200 baud as preset | `BAUD`, `DBITS`, `PARITY`, `INV`, `OD`, `MARKB`, `PIN2` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `uart` | - | [hd](WIRING.md#wire-hd) | [view](https://notcleo.github.io/cleo-gallery/#wave-uart-hd) | - |
| MIDI (uart_tx / uart_rx at 31250 baud) | peer (TX / RX) | uses [uart_tx.s](spec/programs/uart_tx.s) + [uart_rx.s](spec/programs/uart_rx.s) | 8 + 8 | 2 | 31.25 kbaud protocol rate | `BAUD`, `CLK_HZ`, `DBITS`, `PARITY`, `STOP2`, `STOP15`, `INV`, `MSB`, `CTS`, `RXPIN`, `RTS` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `uart + midi` | - | [midi](WIRING.md#wire-midi) | [view](https://notcleo.github.io/cleo-gallery/#wave-uart-tx) | - |
| Profibus-DP UART layer (uart_frm + uart_gap) | controller or target | preset of [uart_frm.s](spec/programs/uart_frm.s) + [uart_gap.s](spec/programs/uart_gap.s) | 34 + 51 (cap) | 2 | 1.5 Mbit/s [cap](#cap-84) | `BAUD`, `DBITS`, `PARITY`, `STOP2`, `INV`, `LEAD`, `MAB`, `TAIL`, `GAP`, `CRC`, `IDLEB`, `MODBUS`, `RXPIN` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `uart` | - | [rs485](WIRING.md#wire-rs485) | [view](https://notcleo.github.io/cleo-gallery/#wave-uart-frm) | - |
| UPDI programmer and target emulator (uart_hd preset) | controller (programmer) / target | preset of [uart_hd.s](spec/programs/uart_hd.s#L3) | 66 (header) | 1 | 900 kbit/s [cap](#cap-85) | `BAUD`, `DBITS`, `PARITY`, `INV`, `OD`, `MARKB`, `PIN2` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `uart` | - | [hd](WIRING.md#wire-hd) | [view](https://notcleo.github.io/cleo-gallery/#wave-uart-hd) | - |
| Futaba S.BUS (uart_tx + uart_gap) | peer (TX / RX) | uses [uart_tx.s](spec/programs/uart_tx.s) + [uart_gap.s](spec/programs/uart_gap.s) | 10 + 25 (cap) | 2 | 100 kbaud protocol rate [cap](#cap-94) | `BAUD`, `CLK_HZ`, `DBITS`, `PARITY`, `STOP2`, `STOP15`, `INV`, `MSB`, `CTS`, `IDLEB`, `MODBUS`, `RXPIN` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `uart` | - | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-uart-tx) | - |
| **[SPI](#fam-spi)** | | | | | | | | | | | |
| SPI (modes 0-3, 1-16 bit, n chip selects) | controller | [spi_ctrl.s](spec/programs/spi_ctrl.s#L1) | 18 | 1 | 6.25 MHz read/write; 8.3 write-only; 12.5 solo slot map | `BIT`, `SMP`, `CPHA`, `CPOL`, `LSB`, `WL`, `CSHI`, `NCS`, `CLK_HZ` | ISS ✓ 9, RTL ✓ 3, GL 11, sigrok `spi` | [spi.py](../host/examples/spi.py) | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-spi-ctrl) | - |
| SPI register device | target | [spi_tgt.s](spec/programs/spi_tgt.s#L2) | 20 (12 + table) | 1 | 4 MHz; 4.44 MHz passes on RTL [cap](#cap-4); about 6 MHz solo | `CSHI`, `MODE12` | ISS ✓ 9, RTL ✓ 3, GL 7, sigrok `spi` | [spi.py](../host/examples/spi.py) | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-spi-tgt) | - |
| SPI, both data lines | monitor | [spi_mon.s](spec/programs/spi_mon.s#L2) | 14 | 2 | 12.5 MHz SCK in simulation; bench ≤ 8 MHz until measured | `MODE12`, `TS`, `TSPRE`, `ENG_MOSI`, `ENG_MISO` | ISS ✓ 3, RTL ✓ 1, GL 2, sigrok - | - | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-spi-mon) | - |
| SPI 3-wire (half duplex); dual read with spi_dsmp | controller | [spi_hd.s](spec/programs/spi_hd.s#L1) | 30 | 1 | 6.25 MHz SCK | `BIT`, `SMP`, `DBIT`, `DSMP`, `CPHA`, `CPOL`, `LSB`, `WL`, `CSDLY`, `CSHI`, `DUAL`, `TA` | ISS ✓ 2, RTL ✓ 2, GL 3, sigrok `spi` | - | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-spi-hd) | - |
| SPI dual read, second data line (with spi_hd DUAL=1) | controller (helper engine) | [spi_dsmp.s](spec/programs/spi_dsmp.s#L1) | 5 | 1 | reads: SCK 6.25 MHz, 8.7 Mbit/s streamed [cap](#cap-62) | `MODE12`, `CSHI` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok - | - | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-spi-dsmp) | - |
| SPI 3-wire target; National Microwire device (NSM=1) | target | [spi_3wt.s](spec/programs/spi_3wt.s#L5) | 44 (28 + NREG data) | 1 | 1.85 MHz; NSM=1 1.92 MHz | `NREG`, `NSM`, `DW`, `MODE12`, `CSHI` | ISS ✓ 1, RTL ✓ 1, GL 2, sigrok `spi` | - | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-spi-3wt) | - |
| Microwire: 93C46 EEPROM and National frame | controller | [spi_mw.s](spec/programs/spi_mw.s#L4) | 58 | 1 | 6.25 MHz max; 1 MHz as written | `NSM`, `BIT`, `HI`, `ABITS`, `DW`, `CSDLY`, `TSV`, `CSHI`, `POLLN` | ISS ✓ 1, RTL ✓ 1, GL 3, sigrok `microwire + eeprom93xx` | - | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-spi-mw) | - |
| Microwire 93C46 EEPROM emulation | target | [spi_mwt.s](spec/programs/spi_mwt.s#L3) | 104 + NW data | 1 | SK 1.92 MHz | `ABITS`, `DW`, `TWR_US`, `TOP`, `CSHI`, `WENG` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `microwire + eeprom93xx` | - | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-spi-mwt) | - |
| TI SSI | controller | [spi_ssi.s](spec/programs/spi_ssi.s#L4) | 34 | 1 | 6.25 MHz | `BIT`, `SMP`, `WL` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok - | - | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-spi-ssi) | - |
| TI SSI | target (or receive-only) | [spi_ssit.s](spec/programs/spi_ssit.s#L4) | 18 | 1 | full duplex 1.85 MHz; receive-only 5 MHz | `WL`, `TX` | ISS ✓ 1, RTL ✓ 1, GL 2, sigrok - | - | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-spi-ssit) | - |
| SPI daisy-chain device | target | [spi_chain.s](spec/programs/spi_chain.s#L2) | 22 | 1 | 5 MHz | `WL`, `MODE12`, `CSHI` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `spi` | - | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-spi-chain) | - |
| SPI 24 / 32-bit word | target | [spi_wtgt.s](spec/programs/spi_wtgt.s#L1) | 29 | 1 | 4.16 MHz | `BITS`, `MODE12`, `CSHI` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `spi` | - | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-spi-wtgt) | - |
| SPI serial flash personality | target | [spi_flash.s](spec/programs/spi_flash.s#L4) | 192 + SIZE + PAGE + 1 data (header) | 2 | 1.61 MHz (reads wrapping past the end); 2.08 MHz otherwise | `SIZE`, `PAGE`, `SECT`, `TPP_US`, `TSE_US`, `MFR`, `MTYPE`, `CAP`, `DUAL`, `MODE12`, `CSHI`, `TOP`, `ENG_W` | ISS ✓ 1, RTL ✓ 1, GL 2, sigrok `spi + spiflash` | - | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-spi-flash) | - |
| Quad SPI flash read 6Bh (qspi_smp + spi_hd DUAL=1) | controller | [qspi_smp.s](spec/programs/qspi_smp.s#L2) | 24 (+ 62 spi_hd) | 3 (4 with spi_hd) | SCK 8.3 MHz | `BIT`, `SMP`, `QSPI_HD` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `spi` | - | [qspi](WIRING.md#wire-qspi) | [view](https://notcleo.github.io/cleo-gallery/#wave-qspi-smp) | - |
| SD card in SPI mode | controller | [sd_spi.s](spec/programs/sd_spi.s#L3) | 143 | 1 | SCK up to 6.25 MHz; about 300 kB/s block read / write [cap](#cap-87) | `BIT`, `SMP`, `NCR`, `WAITN`, `BUSYN` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `spi + sdcard_spi` | - | [sd](WIRING.md#wire-sd) | [view](https://notcleo.github.io/cleo-gallery/#wave-sd-spi) | - |
| MAX7219 LED driver chain (spi_ctrl unchanged) | controller | uses [spi_ctrl.s](spec/programs/spi_ctrl.s) | 21 (cap) | 1 | 6.25 MHz; 7.14 MHz at BIT=7 SMP=4 [cap](#cap-79) | `BIT`, `SMP`, `CPHA`, `CPOL`, `LSB`, `WL`, `CSHI`, `NCS`, `CLK_HZ` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `spi + max7219` | - | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-spi-ctrl) | - |
| **[I2C](#fam-i2c)** | | | | | | | | | | | |
| I2C (START / Sr / STOP, stretching with timeout) | controller | [i2c_ctrl.s](spec/programs/i2c_ctrl.s#L2) | 42 | 1 | 0.83 MHz measured (Fm+ table met); 400 kHz constants as written | `TLOW`, `THIGH`, `THD`, `DEADLINE`, `RECOV` | ISS ✓ 6, RTL ✓ 2, GL 13, sigrok `i2c` | - | [i2c](WIRING.md#wire-i2c) | [view](https://notcleo.github.io/cleo-gallery/#wave-i2c-ctrl) | - |
| I2C (7-bit; GC, 10-bit, PEC options) | target | [i2c_tgt.s](spec/programs/i2c_tgt.s#L2) | 32 | 1 | 400 kHz; 1 MHz marginal [cap](#cap-6) | `ADDR`, `THD`, `TSU`, `GC`, `TEN`, `PEC`, `GSEL` | ISS ✓ 9, RTL ✓ 4, GL 16, sigrok `i2c` | [i2c.py](../host/examples/i2c.py) | [i2c](WIRING.md#wire-i2c) | [view](https://notcleo.github.io/cleo-gallery/#wave-i2c-tgt) | - |
| I2C | monitor | [i2c_mon.s](spec/programs/i2c_mon.s#L2) | 39 | 1 | 400 kHz and 1 MHz, simulation only | `RATE` | ISS ✓ 2, RTL -, GL -, sigrok - | - | [i2c](WIRING.md#wire-i2c) | [view](https://notcleo.github.io/cleo-gallery/#wave-i2c-mon) | - |
| Multi-controller I2C (with bus watcher i2c_busw) | controller | [i2c_mc.s](spec/programs/i2c_mc.s#L3) | 87 | 1 | 400 kHz and 100 kHz | `TLOW`, `THIGH`, `THD`, `DEADLINE`, `SMB` | ISS ✓ 1, RTL ✓ 1, GL 2, sigrok `i2c` | - | [i2c](WIRING.md#wire-i2c) | [view](https://notcleo.github.io/cleo-gallery/#wave-i2c-mc) | - |
| I2C bus watcher (busy / arbitration flags for i2c_mc) | monitor (helper engine) | [i2c_busw.s](spec/programs/i2c_busw.s#L3) | 25 | 1 | 400 kHz | `TTO_US`, `IDLE_US` | ISS ✓ 1, RTL ✓ 1, GL 3, sigrok `i2c` | - | [i2c](WIRING.md#wire-i2c) | [view](https://notcleo.github.io/cleo-gallery/#wave-i2c-busw) | - |
| SMBus with Packet Error Checking | controller | [i2c_pec.s](spec/programs/i2c_pec.s#L2) | 76 | 1 | 400 kHz | `TLOW`, `THIGH`, `THD`, `DEADLINE`, `SMBT` | ISS ✓ 1, RTL ✓ 1, GL 3, sigrok `i2c` | - | [i2c](WIRING.md#wire-i2c) | [view](https://notcleo.github.io/cleo-gallery/#wave-i2c-pec) | - |
| 24C01 / 24C02 EEPROM personality | target | [i2c_eeprom.s](spec/programs/i2c_eeprom.s#L1) | 98 + SIZE + PAGE data (header) | 1 | 400 kHz; SCL stretched ≤ 1.9 µs after a written byte | `ADDR`, `SIZE`, `PAGE`, `TWR_US`, `THD`, `TSU`, `TOP` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `i2c + eeprom24xx` | - | [i2c](WIRING.md#wire-i2c) | [view](https://notcleo.github.io/cleo-gallery/#wave-i2c-eeprom) | - |
| Register-map sensor personality | target | [i2c_regs.s](spec/programs/i2c_regs.s#L3) | 56 + NREG data (header) | 1 | 400 kHz | `ADDR`, `NREG`, `RO`, `NOTIFY`, `THD`, `TSU`, `TOP` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `i2c` | - | [i2c](WIRING.md#wire-i2c) | [view](https://notcleo.github.io/cleo-gallery/#wave-i2c-regs) | - |
| **[Bridges (UART, SPI, I2C)](#fam-bridges)** | | | | | | | | | | | |
| UART RX to SPI controller TX | bridge | [bridge_uart_spi.s](spec/programs/bridge_uart_spi.s#L2) | 79 (47 + 32 ring) | 2 | 3.57 Mbaud UART in (UBIT 14) | `UBIT`, `BIT`, `SMP`, `CSDLY`, `RXPIN` | ISS ✓ 2, RTL ✓ 1, GL 1, sigrok - | [bridge.py](../host/examples/bridge.py) | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-bridge-uart-spi) | - |
| I2C target write to UART TX | bridge | [bridge_i2c_uart.s](spec/programs/bridge_i2c_uart.s#L2) | 31 (30 + 1 mailbox) | 2 | 38.8 kB/s at I2C 400 kHz | `ADDR`, `THD`, `TSU`, `UBIT` | ISS ✓ 2, RTL ✓ 1, GL 1, sigrok - | [bridge.py](../host/examples/bridge.py) | [i2c](WIRING.md#wire-i2c) | [view](https://notcleo.github.io/cleo-gallery/#wave-bridge-i2c-uart) | - |
| **[USB low speed](#fam-usb)** | | | | | | | | | | | |
| USB 2.0 low speed (HID keyboard demo) | target (device) | [usb_ls.s](spec/programs/usb_ls.s#L12) | 147 | 2 | 1.5 Mbit/s (clk 48 MHz) | `MEMWORDS`, `OWNCHK`, `PIDCHK`, `EOPCHK`, `TXJK`, `SAMPLE`, `TOCK`, `CRC5`, `RSTDET`, `RSTT`, `PWR`, `SUSPT`, `WAKEG`, `WAKET`, `SLOTS` | ISS ✓ 7, RTL ✓ 2, GL 5, sigrok `usb_signalling + usb_packet` | [usb_hid.py](../host/examples/usb_hid.py) | [usb_dev](WIRING.md#wire-usb_dev) | [view](https://notcleo.github.io/cleo-gallery/#wave-usb-ls) | - |
| USB low speed, one directly attached device | controller (host) | [usb_hc.s](spec/programs/usb_hc.s#L2) | 158 (+ 10 buffer per header) | 2 | 1.5 Mbit/s | `KAT`, `RSTLEN`, `RSMLEN`, `TMO`, `SLOTS` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `usb_signalling + usb_packet` | - | [usb_host](WIRING.md#wire-usb_host) | [view](https://notcleo.github.io/cleo-gallery/#wave-usb-hc) | - |
| USB low speed sniffer (no pad driven) | monitor | [usb_sniff.s](spec/programs/usb_sniff.s#L3) | 74 | 1 | 1.5 Mbit/s | `CLK_HZ`, `RSTT`, `SLOTS` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `usb_signalling + usb_packet` | - | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-usb-sniff) | - |
| **[10BASE-T Ethernet, MDIO, MII](#fam-eth)** | | | | | | | | | | | |
| 10BASE-T TX (Manchester from the hardware feeder) | peer (TX) | [eth_tx.s](spec/programs/eth_tx.s#L3) | 18 (31 at 40 MHz, header) | 1 | 10 Mb/s at clk 20 or 40 MHz | - | ISS ✓ 4, RTL ✓ 2, GL 2, sigrok - | [eth_arp.py](../host/examples/eth_arp.py) | [eth](WIRING.md#wire-eth) | [view](https://notcleo.github.io/cleo-gallery/#wave-eth-tx) | - |
| 10BASE-T RX (hardware block, not a program) | peer (RX) | none: RTL block [jspe_eth_rx.v](../src/jspe_eth_rx.v) | n/a | n/a | 10 Mb/s, needs clk 40 MHz [spec](spec/eth_rx.md#L7) | - | ISS ✓ 3, RTL ✓ 1, GL 5, sigrok - | [eth_arp.py](../host/examples/eth_arp.py) | [eth](WIRING.md#wire-eth) | [view](https://notcleo.github.io/cleo-gallery/#wave-ethernet) | - |
| 10BASE-T link pulses NLP / FLP | peer (TX) | [lp_tx.s](spec/programs/lp_tx.s#L1) | 28 | 1 | TP ≥ 100 clk, pulse width 2 to TP/2 [cap](#cap-29) | `CLK_HZ`, `TP`, `PW`, `NTICK` | ISS ✓ 2, RTL ✓ 1, GL 1, sigrok - | - | [eth](WIRING.md#wire-eth) | [view](https://notcleo.github.io/cleo-gallery/#wave-lp-tx) | - |
| 10BASE-T link integrity, FLP decode | peer (RX) | [lp_rx.s](spec/programs/lp_rx.s#L2) | 57 | 1 | pulses ≥ 0.6 TP apart in a burst [cap](#cap-30) | `CLK_HZ`, `PRE`, `LOSS`, `TMIN`, `TH`, `TEND`, `LC` | ISS ✓ 2, RTL ✓ 2, GL 2, sigrok - | - | [eth](WIRING.md#wire-eth) | [view](https://notcleo.github.io/cleo-gallery/#wave-lp-rx) | - |
| MII 10 Mb/s TX to a PHY chip | controller (MAC) | [mii_tx.s](spec/programs/mii_tx.s#L4) | 80 (44 + 2 × NW) | 2 | TX_CLK 2.5 MHz | `NW`, `ENGA`, `ENGB` | ISS ✓ 2, RTL ✓ 2, GL 2, sigrok - | - | [mii](WIRING.md#wire-mii) | [view](https://notcleo.github.io/cleo-gallery/#wave-mii-tx) | - |
| CRC-32 (IEEE 802.3 FCS) on the shared LFSR | helper (no wire) | [crc32.s](spec/programs/crc32.s#L2) | 19 | 1 | 20 clk/byte = 2.5 MB/s; 14 solo | - | ISS ✓ 2, RTL ✓ 1, GL 2, sigrok - | - | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-crc32) | - |
| MDIO clause 22 + 45 | controller (station) | [mdio_ctrl.s](spec/programs/mdio_ctrl.s#L2) | 48 | 1 | MDC 2.5 MHz as written; 8.3 MHz max | `BIT`, `SMP` | ISS ✓ 2, RTL ✓ 1, GL 1, sigrok `mdio` | - | [mdio](WIRING.md#wire-mdio) | [view](https://notcleo.github.io/cleo-gallery/#wave-mdio-ctrl) | - |
| MDIO PHY / MMD emulator | target (PHY) | [mdio_phy.s](spec/programs/mdio_phy.s#L3) | 45 + 33 box (header) | 1 | MDC ≤ 2.5 MHz with C45=1; ≤ 3.1 MHz C22 | `ADDR`, `C45`, `NPRE`, `PINS2` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `mdio` | - | [mdio](WIRING.md#wire-mdio) | [view](https://notcleo.github.io/cleo-gallery/#wave-mdio-phy) | - |
| Gratuitous ARP and UDP TX (eth_tx or mii_tx + host) | peer (TX) | uses [eth_tx.s](spec/programs/eth_tx.s) or [mii_tx.s](spec/programs/mii_tx.s) | as the TX program | as the TX program | rate of the TX path used | `NW`, `ENGA`, `ENGB` | ISS ✓ 2, RTL ✓ 1, GL 1, sigrok - | [eth_arp.py](../host/examples/eth_arp.py) | [eth](WIRING.md#wire-eth) | [view](https://notcleo.github.io/cleo-gallery/#wave-eth-tx) | - |
| **[CAN](#fam-can)** | | | | | | | | | | | |
| CAN 2.0A (legacy bench demo, superseded by can2b) | peer (node) | [can.s](spec/programs/can.s#L2) | 128 | 2 | 500 kbit/s; limit 625 kbit/s | `BIT`, `ORG_TX`, `ORG_RX` | ISS ✓ 5, RTL ✓ 2, GL 5, sigrok `can` | [can.py](../host/examples/can.py) | [can_bench](WIRING.md#wire-can_bench) | [view](https://notcleo.github.io/cleo-gallery/#wave-can) | - |
| CAN 2.0A/B (29-bit, overload frames, SJW / triple sampling) | peer (node) | [can2b.s](spec/programs/can2b.s#L3) | 215 | 2 | 1 Mbit/s without transceiver; 500 kbit/s with up to 18 clk loop delay | `BIT`, `SPP`, `SJW`, `TRIPLE`, `LISTEN`, `FD`, `SLOTS`, `NOMAP`, `ENG_TX`, `ENG_RX`, `ORG_TX`, `ORG_RX`, `XCVR`, `TXPAD`, `RXPIN` | ISS ✓ 2, RTL ✓ 1, GL 11, sigrok `can` | [can.py](../host/examples/can.py) | [can](WIRING.md#wire-can) | [view](https://notcleo.github.io/cleo-gallery/#wave-can2b) | - |
| CAN listen-only and CAN FD monitor (can2b LISTEN=1, FD=1) | monitor | option of [can2b.s](spec/programs/can2b.s#L8) | 106 to 226 (header) | 1 | 1 Mbit/s; FD tested at 500 kbit/s on RTL [cap](#cap-39) | `BIT`, `SPP`, `SJW`, `TRIPLE`, `LISTEN`, `FD`, `SLOTS`, `NOMAP`, `ENG_TX`, `ENG_RX`, `ORG_TX`, `ORG_RX`, `XCVR`, `TXPAD`, `RXPIN` | ISS ✓ 1, RTL ✓ 1, GL 3, sigrok `can` | - | [can](WIRING.md#wire-can) | [view](https://notcleo.github.io/cleo-gallery/#wave-can2b) | - |
| **[Debug and programming (JTAG, SWD, SWO, SWIM)](#fam-debug)** | | | | | | | | | | | |
| JTAG | controller (probe) | [jtag_ctrl.s](spec/programs/jtag_ctrl.s#L2) | 23 | 1 | 6.25 MHz (4.17 MHz symmetric) | `BIT`, `SMP` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `jtag` | - | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-jtag-ctrl) | - |
| JTAG TAP emulator | target | [jtag_tap.s](spec/programs/jtag_tap.s#L2) | 94 | 1 | TCK ≤ 1.39 MHz; 2.78 MHz solo | `IRLEN`, `IDC`, `USR`, `ULEN`, `UINIT`, `IDCODE`, `TRST`, `TDIPIN`, `TDOPAD` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `jtag` | - | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-jtag-tap) | - |
| SWD | controller (probe) | [swd_host.s](spec/programs/swd_host.s#L2) | 68 | 1 | 8.3 MHz | `BIT`, `SMP` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `swd` | - | [swd](WIRING.md#wire-swd) | [view](https://notcleo.github.io/cleo-gallery/#wave-swd-host) | - |
| SWD DP emulator, v1 and v2 multidrop | target | [swd_dp.s](spec/programs/swd_dp.s#L3) | 227 (222 + 5 box) | 1 | SWCLK ≤ 781 kHz; 1.04 MHz with idle cycles | `DPIDR`, `MDROP`, `TSEL`, `DIO` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `swd` | - | [swd](WIRING.md#wire-swd) | [view](https://notcleo.github.io/cleo-gallery/#wave-swd-dp) | - |
| SWO trace, Manchester | peer (RX) | [swo_man.s](spec/programs/swo_man.s#L3) | 6 | 1 | 4.17 Mbit/s (BIT ≥ 12) | `BIT`, `POL`, `RXPIN` | ISS ✓ 1, RTL -, GL -, sigrok - | - | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-swo-man) | - |
| SWO trace, NRZ (uart_rx unchanged) | peer (RX) | uses [uart_rx.s](spec/programs/uart_rx.s) | 8 | 1 | 3.125 Mbaud tested; 3.3 Mbaud limit [cap](#cap-25) | `RXPIN`, `RTS` | ISS ✓ 1, RTL -, GL -, sigrok - | - | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-uart-rx) | - |
| SWIM (STM8) | controller (host) | [swim.s](spec/programs/swim.s#L3) | 151 | 1 | 364 kbit/s; 800 kbit/s with HS=1 | `HS`, `NRETRY`, `TOUS`, `ACTUS`, `H1US` | ISS ✓ 1, RTL ✓ 1, GL 2, sigrok - | - | [od_one](WIRING.md#wire-od_one) | [view](https://notcleo.github.io/cleo-gallery/#wave-swim) | - |
| **[PS/2](#fam-ps2)** | | | | | | | | | | | |
| PS/2 keyboard / mouse side | target (device) | [ps2_dev.s](spec/programs/ps2_dev.s#L3) | 70 | 1 | 12.5 kHz as written; 893 kHz max (PS/2 needs 10 to 16.7 kHz) | `HALF`, `IDLE`, `PINS2` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `ps2` | - | [ps2](WIRING.md#wire-ps2) | [view](https://notcleo.github.io/cleo-gallery/#wave-ps2-dev) | - |
| PS/2 | controller (host) | [ps2_host.s](spec/programs/ps2_host.s#L4) | 57 | 1 | device clock phases ≥ 14 clk (1.79 MHz) | `TBIT`, `TDSU`, `TFIRST`, `PINS2` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `ps2` | - | [ps2](WIRING.md#wire-ps2) | [view](https://notcleo.github.io/cleo-gallery/#wave-ps2-host) | - |
| **[Manchester and Differential Manchester](#fam-manchester)** | | | | | | | | | | | |
| Manchester (802.3 convention or inverted) | peer (TX + RX) | [manchester.s](spec/programs/manchester.s#L2) | 23 (TX 9 + RX 14) | 2 | TX 2.2 Mbit/s, RX 2.7 Mbit/s (header); 2.27 / 2.78 [cap](#cap-8); 1 Mbit/s as written | `BIT`, `CVCHK` | ISS ✓ 4, RTL ✓ 2, GL 4, sigrok - | [manchester.py](../host/examples/manchester.py) | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-manchester) | - |
| Differential Manchester | peer (TX) | [dman_tx.s](spec/programs/dman_tx.s#L4) | 15 | 1 | 3.5 Mbit/s max | `BAUD`, `ONE` | ISS ✓ 1, RTL ✓ 1, GL 7, sigrok - | - | [spdif](WIRING.md#wire-spdif) | [view](https://notcleo.github.io/cleo-gallery/#wave-dman-tx) | - |
| Differential Manchester | peer (RX) | [dman_rx.s](spec/programs/dman_rx.s#L4) | 28 | 1 | 1.85 Mbit/s max | `BAUD`, `ONE` | ISS ✓ 1, RTL ✓ 1, GL 8, sigrok - | - | [spdif](WIRING.md#wire-spdif) | [view](https://notcleo.github.io/cleo-gallery/#wave-dman-rx) | - |
| **[Measurement](#fam-measurement)** | | | | | | | | | | | |
| Pulse meter (high and low time per period) | monitor | [meter.s](spec/programs/meter.s#L2) | 7 | 1 | ±1 clk per phase; phases ≥ 1 clk high, 22 clk low | `PRE`, `EXT`, `INV`, `MPIN` | ISS ✓ 3, RTL ✓ 2, GL 3, sigrok `pwm` | [meter.yaml](../scenarios/meter.yaml) | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-meter) | - |
| Frequency counter | monitor | [freq.s](spec/programs/freq.s#L2) | 17 | 1 | input ≤ 7.1 MHz | `PRE`, `GATE`, `FPIN` | ISS ✓ 3, RTL ✓ 2, GL 2, sigrok - | - | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-freq) | - |
| NEC IR receiver (from an IR receiver module) | peer (RX) | [nec.s](spec/programs/nec.s#L2) | 30 | 1 | NEC timing ±20 % | `NPIN`, `CLK_HZ`, `PRE` | ISS ✓ 2, RTL -, GL -, sigrok - | - | [ir](WIRING.md#wire-ir) | [view](https://notcleo.github.io/cleo-gallery/#wave-nec) | - |
| **[Pulse, LED and motor](#fam-pulse)** | | | | | | | | | | | |
| WS2812 LED stream | controller (TX) | [ws2812.s](spec/programs/ws2812.s#L2) | 9 | 1 | 794 kbit/s (set by the LED) | - | ISS ✓ 5, RTL ✓ 3, GL 4, sigrok `rgb_led_ws281x` | [ws2812.py](../host/examples/ws2812.py) | [ws2812](WIRING.md#wire-ws2812) | [view](https://notcleo.github.io/cleo-gallery/#wave-ws2812) | - |
| SK6812 LED stream (ws2812 QUAD=1) | controller (TX) | option of [ws2812.s](spec/programs/ws2812.s) | 10 (cap) | 1 | 833 kbit/s [cap](#cap-67) | - | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `rgb_led_ws281x` | - | [ws2812](WIRING.md#wire-ws2812) | [view](https://notcleo.github.io/cleo-gallery/#wave-ws2812) | - |
| APA102 / SK9822 LED chain | controller (TX) | [apa102.s](spec/programs/apa102.s#L2) | 34 | 1 | SCK 4.17 MHz (5 MHz with HALF=5) | `HALF` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `spi` | - | [buf5](WIRING.md#wire-buf5) | [view](https://notcleo.github.io/cleo-gallery/#wave-apa102) | - |
| DShot150 / 300 / 600 | controller (TX) | [dshot.s](spec/programs/dshot.s#L2) | 22 | 1 | DShot600 | `RATE`, `CLK_HZ`, `DPIN` | ISS ✓ 1, RTL ✓ 1, GL 3, sigrok - | - | [buf5](WIRING.md#wire-buf5) | [view](https://notcleo.github.io/cleo-gallery/#wave-dshot) | - |
| PWM / servo | controller (TX) | [pwm.s](spec/programs/pwm.s#L3) | 19 | 1 | 50 kHz as written (PERIOD 1000); servo preset 20 ms frame; PERIOD ≥ 64 clk | `PERIOD`, `PRE`, `OPIN`, `PW_US`, `APIN`, `BPIN`, `STEP` | ISS ✓ 1, RTL ✓ 1, GL 2, sigrok `pwm` | - | [buf5](WIRING.md#wire-buf5) | [view](https://notcleo.github.io/cleo-gallery/#wave-pwm) | - |
| PPM (RC) generate | controller (TX) | [ppm.s](spec/programs/ppm.s#L3) | 8 | 1 | 320 ns steps | - | ISS ✓ 1, RTL ✓ 1, GL 2, sigrok - | - | [buf5](WIRING.md#wire-buf5) | [view](https://notcleo.github.io/cleo-gallery/#wave-ppm) | - |
| Quadrature encoder decode | peer (RX) | [quad.s](spec/programs/quad.s#L2) | 39 | 1 | edges ≥ 24 clk (about 2 M steps/s) | - | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `graycode` | - | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-quad) | - |
| Quadrature encoder generate | peer (TX) | [quad_gen.s](spec/programs/quad_gen.s#L2) | 21 | 1 | 500 k edges/s as written; STEP ≥ 20 clk (2.5 M edges/s) | - | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `graycode` | - | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-quad-gen) | - |
| Step / direction pulses | controller (TX) | [stepdir.s](spec/programs/stepdir.s#L2) | 35 | 1 | 781 kHz at 1 µs pulses | `PRE`, `PULSE_NS`, `DIR_NS` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `stepper_motor` | - | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-stepdir) | - |
| Infrared TX with carrier | peer (TX) | [ir_tx.s](spec/programs/ir_tx.s#L3) | 15 | 1 | carrier 36 to 40 kHz, ±1 clk | `CARRIER`, `CLK_HZ`, `IPIN` | ISS ✓ 1, RTL ✓ 1, GL 2, sigrok `ir_nec, ir_rc5, ir_rc6` | - | [ir](WIRING.md#wire-ir) | [view](https://notcleo.github.io/cleo-gallery/#wave-ir-tx) | - |
| Infrared RX (demodulated) | peer (RX) | [ir_rx.s](spec/programs/ir_rx.s#L3) | 15 | 1 | segments ≥ 0.1 ms (5.12 µs steps) | `CLK_HZ`, `PRE`, `IPIN`, `INV` | ISS ✓ 1, RTL ✓ 1, GL 2, sigrok `ir_nec, ir_rc5, ir_rc6` | - | [ir](WIRING.md#wire-ir) | [view](https://notcleo.github.io/cleo-gallery/#wave-ir-rx) | - |
| HC-SR04 ultrasonic | controller (measuring side) | [hcsr04.s](spec/programs/hcsr04.s#L2) | 22 | 1 | 5.12 µs steps | `CLK_HZ`, `PRE`, `EPIN`, `TPIN` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok - | - | [div5](WIRING.md#wire-div5) | [view](https://notcleo.github.io/cleo-gallery/#wave-hcsr04) | - |
| HC-SR04 sensor emulator | target | [hcsr04_dev.s](spec/programs/hcsr04_dev.s#L3) | 14 | 1 | 5.12 µs steps | - | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok - | - | [div5](WIRING.md#wire-div5) | [view](https://notcleo.github.io/cleo-gallery/#wave-hcsr04-dev) | - |
| **[Sensors and encoders](#fam-sensors)** | | | | | | | | | | | |
| 1-Wire (standard and overdrive) | controller | [onewire.s](spec/programs/onewire.s#L3) | 56 | 1 | 14.2 kbit/s; 116 kbit/s overdrive | `DQPAD`, `OD` | ISS ✓ 1, RTL ✓ 1, GL 2, sigrok `onewire_link` | - | [onewire](WIRING.md#wire-onewire) | [view](https://notcleo.github.io/cleo-gallery/#wave-onewire) | - |
| 1-Wire scripted device | target | [onewire_dev.s](spec/programs/onewire_dev.s#L3) | 30 | 1 | standard timing; overdrive by -D constants | - | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `onewire_link` | - | [onewire](WIRING.md#wire-onewire) | [view](https://notcleo.github.io/cleo-gallery/#wave-onewire-dev) | - |
| DHT22 reader | controller | [dht.s](spec/programs/dht.s#L2) | 45 | 1 | one read per 2 s (sensor limit) | `CLK_HZ`, `DPAD` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `am230x` | - | [onewire](WIRING.md#wire-onewire) | [view](https://notcleo.github.io/cleo-gallery/#wave-dht) | - |
| DHT22 sensor emulator | target | [dht_dev.s](spec/programs/dht_dev.s#L2) | 43 | 1 | DHT22 bit timing: low 50 µs, high 27 or 70 µs | - | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `am230x` | - | [onewire](WIRING.md#wire-onewire) | [view](https://notcleo.github.io/cleo-gallery/#wave-dht-dev) | - |
| HX711 24-bit ADC reader | controller | [hx711.s](spec/programs/hx711.s#L2) | 46 | 1 | SCK 500 kHz as written; 2.5 MHz max | `HALF`, `PRE`, `TO_US`, `PD_US`, `QUIET_US` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok - | - | [div5](WIRING.md#wire-div5) | [view](https://notcleo.github.io/cleo-gallery/#wave-hx711) | - |
| HX711 emulator | target | [hx711_dev.s](spec/programs/hx711_dev.s#L2) | 38 | 1 | follows SCK phases ≥ 8 clk (3.1 MHz) | - | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok - | - | [div5](WIRING.md#wire-div5) | [view](https://notcleo.github.io/cleo-gallery/#wave-hx711-dev) | - |
| SSI and BiSS-C encoder | controller (master) | [ssi.s](spec/programs/ssi.s#L2) | 69 | 1 | MA 1 MHz as written; 1.38 MHz max | `HALF`, `TO_US`, `NACK`, `NSTART`, `TM_US` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok - | - | [rs422](WIRING.md#wire-rs422) | [view](https://notcleo.github.io/cleo-gallery/#wave-ssi) | - |
| SSI / BiSS-C encoder emulator | target | [ssi_enc.s](spec/programs/ssi_enc.s#L2) | 18 | 1 | MA half period ≥ 10 clk | - | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok - | - | [rs422](WIRING.md#wire-rs422) | [view](https://notcleo.github.io/cleo-gallery/#wave-ssi-enc) | - |
| SENT (SAE J2716) | peer (RX, ECU side) | [sent_rx.s](spec/programs/sent_rx.s#L2) | 77 | 1 | tick 3 to 90 µs | `TICK_NS`, `NIB`, `PAUSE`, `CLK_HZ` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok - | - | [div5](WIRING.md#wire-div5) | [view](https://notcleo.github.io/cleo-gallery/#wave-sent-rx) | - |
| SENT (SAE J2716) | peer (TX, sensor side) | [sent_tx.s](spec/programs/sent_tx.s#L3) | 58 | 1 | tick 3 to 90 µs | - | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok - | - | [buf5](WIRING.md#wire-buf5) | [view](https://notcleo.github.io/cleo-gallery/#wave-sent-tx) | - |
| PSI5 | peer (TX, sensor side) | [psi5_tx.s](spec/programs/psi5_tx.s#L4) | 25 | 1 | 1.67 Mbit/s max (125 / 189 kbit/s protocol rates) | `BAUD`, `NBITS`, `SYNC`, `SLOT_US` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok - | - | [psi5](WIRING.md#wire-psi5) | [view](https://notcleo.github.io/cleo-gallery/#wave-psi5-tx) | - |
| PSI5 | peer (RX, ECU side) | [psi5_rx.s](spec/programs/psi5_rx.s#L3) | 37 | 1 | 1.85 Mbit/s max | `BAUD`, `NBITS` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok - | - | [psi5](WIRING.md#wire-psi5) | [view](https://notcleo.github.io/cleo-gallery/#wave-psi5-rx) | - |
| Wiegand | peer (TX) | [wiegand_tx.s](spec/programs/wiegand_tx.s#L2) | 19 | 1 | 500 bit/s | `INTERVAL_US`, `PULSE_US`, `END_US`, `APIN`, `BPIN` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `wiegand` | - | [wiegand](WIRING.md#wire-wiegand) | [view](https://notcleo.github.io/cleo-gallery/#wave-wiegand-tx) | - |
| Wiegand | peer (RX) | [wiegand_rx.s](spec/programs/wiegand_rx.s#L2) | 45 | 1 | pulses ≥ 1 µs, bit spacing ≥ 4 µs | - | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `wiegand` | - | [div5](WIRING.md#wire-div5) | [view](https://notcleo.github.io/cleo-gallery/#wave-wiegand-rx) | - |
| **[Other buses and links](#fam-other)** | | | | | | | | | | | |
| DALI | controller (master) | [dali.s](spec/programs/dali.s#L2) | 54 | 1 | 1200 bit/s | `CLK_HZ`, `PRE`, `RPIN` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `dali` | - | [dali](WIRING.md#wire-dali) | [view](https://notcleo.github.io/cleo-gallery/#wave-dali) | - |
| DALI control gear | target | [dali_gear.s](spec/programs/dali_gear.s#L2) | 58 | 1 | 1200 bit/s | - | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `dali` | - | [dali](WIRING.md#wire-dali) | [view](https://notcleo.github.io/cleo-gallery/#wave-dali-gear) | - |
| HDMI-CEC | controller (initiator) | [cec_init.s](spec/programs/cec_init.s#L3) | 73 | 1 | 417 bit/s | `CLK_HZ`, `PRE`, `CPAD`, `ADDR` | ISS ✓ 1, RTL ✓ 1, GL 2, sigrok `cec` | - | [cec](WIRING.md#wire-cec) | [view](https://notcleo.github.io/cleo-gallery/#wave-cec-init) | - |
| HDMI-CEC | target (follower) | [cec_fol.s](spec/programs/cec_fol.s#L3) | 50 | 1 | 417 bit/s | - | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `cec` | - | [cec](WIRING.md#wire-cec) | [view](https://notcleo.github.io/cleo-gallery/#wave-cec-fol) | - |
| SAE J1850 VPW | peer (node) | [j1850_vpw.s](spec/programs/j1850_vpw.s#L2) | 171 | 2 | 10.4 kbit/s | `CLK_HZ`, `PRE`, `TDEL`, `RPIN`, `ENG_TX`, `ENG_RX`, `ORG_TX`, `ORG_RX` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok - | - | [j1850](WIRING.md#wire-j1850) | [view](https://notcleo.github.io/cleo-gallery/#wave-j1850-vpw) | - |
| SAE J1850 PWM | peer (node) | [j1850_pwm.s](spec/programs/j1850_pwm.s#L2) | 150 | 2 | 41.6 kbit/s | `CLK_HZ`, `RPIN`, `ENG_TX`, `ENG_RX`, `ORG_TX`, `ORG_RX` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok - | - | [j1850](WIRING.md#wire-j1850) | [view](https://notcleo.github.io/cleo-gallery/#wave-j1850-pwm) | - |
| I2S 16-bit stereo, optional receive | controller | [i2s.s](spec/programs/i2s.s#L2) | 27 | 1 | 48 kHz as written; 65 kHz frames default slot map | `HALF`, `FRAC`, `DUPLEX` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `i2s` | - | [i2s](WIRING.md#wire-i2s) | [view](https://notcleo.github.io/cleo-gallery/#wave-i2s) | - |
| S/PDIF (IEC 60958) | peer (TX) | [spdif_tx.s](spec/programs/spdif_tx.s#L2) | 34 | 1 (solo slot map) | 48 kHz stereo (3.072 Mbit/s) | `CLK_HZ`, `FS`, `QUIET` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok `spdif` | - | [spdif](WIRING.md#wire-spdif) | [view](https://notcleo.github.io/cleo-gallery/#wave-spdif-tx) | - |
| S/PDIF (IEC 60958) | peer (RX) | [spdif_rx.s](spec/programs/spdif_rx.s#L1) | 38 | 1 | 48 kHz stereo at 50 MHz (UI >= 8 clk) | `FS` | ISS ✓ 1, RTL ✓ 2, GL 12, sigrok `spdif` | - | [spdif](WIRING.md#wire-spdif) | [view](https://notcleo.github.io/cleo-gallery/#wave-spdif-rx) | - |
| TM1637 display driver with keyscan | controller | [tm1637.s](spec/programs/tm1637.s#L2) | 62 | 1 | 100 kHz as written; 500 kHz at Q=25 | - | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok - | - | [od_one](WIRING.md#wire-od_one) | [view](https://notcleo.github.io/cleo-gallery/#wave-tm1637) | - |
| IRIG-B DC level shift | peer (TX) | [irig_tx.s](spec/programs/irig_tx.s#L4) | 28 | 1 | IRIG-B; element ≥ 36 µs | `ELEM_US`, `PPS`, `CLK_HZ` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok - | - | [rs422](WIRING.md#wire-rs422) | [view](https://notcleo.github.io/cleo-gallery/#wave-irig-tx) | - |
| IRIG-B DC level shift | peer (RX) | [irig_rx.s](spec/programs/irig_rx.s#L3) | 74 | 1 | IRIG-B; element ≥ 8 µs | `ELEM_US`, `CLK_HZ` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok - | - | [rs422](WIRING.md#wire-rs422) | [view](https://notcleo.github.io/cleo-gallery/#wave-irig-rx) | - |
| SMPTE LTC | peer (TX) | [ltc_tx.s](spec/programs/ltc_tx.s#L3) | 6 | 1 | 24 - 30 fps (2400 bit/s at 30); biphase mark up to 3.5 Mbit/s | `FPS`, `NTSC` | ISS ✓ 1, RTL ✓ 1, GL 9, sigrok - | - | [spdif](WIRING.md#wire-spdif) | [view](https://notcleo.github.io/cleo-gallery/#wave-ltc-tx) | - |
| SMPTE LTC | peer (RX) | [ltc_rx.s](spec/programs/ltc_rx.s#L3) | 21 | 1 | 24 - 30 fps, 0.8 .. 1.33 x speed; biphase mark up to 1 Mbit/s | `FPS`, `NTSC` | ISS ✓ 1, RTL ✓ 2, GL 10, sigrok - | - | [spdif](WIRING.md#wire-spdif) | [view](https://notcleo.github.io/cleo-gallery/#wave-ltc-rx) | - |
| SpaceWire burst | peer (TX) | [spw_tx.s](spec/programs/spw_tx.s#L2) | 8 | 1 | 10 Mbit/s default; 25 Mbit/s max | `BIT` | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok - | - | [spw](WIRING.md#wire-spw) | [view](https://notcleo.github.io/cleo-gallery/#wave-spw-tx) | - |
| SpaceWire bit receiver | peer (RX) | [spw_rx.s](spec/programs/spw_rx.s#L2) | 4 | 1 | 25 Mbit/s (ideal edges, no margin) | - | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok - | - | [spw](WIRING.md#wire-spw) | [view](https://notcleo.github.io/cleo-gallery/#wave-spw-rx) | - |
| **[Fault injection](#fam-fault)** | | | | | | | | | | | |
| Fault injection (FAULTS=1 builds of uart_tx, spi_tgt, i2c_tgt, can) | as the base program | -D FAULTS=1 of the base programs | uart_tx 29, i2c_tgt 111, spi_tgt 69 + 8 (cap) | as the base program | UART ≤ 1.08 Mbaud, SPI ≤ 1 MHz, I2C 400 kHz, CAN 125 to 625 kbit/s [cap](#cap-13) | - | ISS ✓ 1, RTL ✓ 1, GL 1, sigrok - | [fault_campaign_uart.yaml](../scenarios/fault_campaign_uart.yaml) | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-ethernet) | - |
| **[Flexibility trial (drawn 17 Dec 2026)](#fam-trial)** | | | | | | | | | | | |
| TDM audio, 8 slots of 16 bits | controller (TX, bus master) | [tdm.s](spec/programs/tdm.s#L1) | 46 of 59 | 1 of 2 | 1.024 MHz BCLK as written; every half period exact to 1.67 MHz | `HALF`, `FRAC`, `ENG_TX`, `ORG_TX`, `ENG_RX`, `ORG_RX` | ISS ✓ 1, RTL ✓ 1, GL 3, sigrok `tdm_audio` | - | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-tdm) | PASS |
| TDM audio, 8 slots of 16 bits | target (RX, bus slave) | [tdm.s](spec/programs/tdm.s#L1) | 13 of 59 | 1 of 2 | 2.5 MHz BCLK, the fastest tried | `HALF`, `FRAC`, `ENG_TX`, `ORG_TX`, `ENG_RX`, `ORG_RX` | ISS ✓ 1, RTL ✓ 1, GL 3, sigrok `tdm_audio` | - | direct | [view](https://notcleo.github.io/cleo-gallery/#wave-tdm) | PASS |
| Low Pin Count (LPC), I/O cycles | controller (host) | [lpc.s](spec/programs/lpc.s#L1) | 144 | 2 (E2, E3 stopped) | 781 kHz LCLK as written; 1.14 MHz, the fastest tried | `PER`, `LIMIT`, `ENG_CK`, `ORG_CK` | ISS ✓ 1, RTL ✓ 1, GL 3, sigrok - | - | [lpc](WIRING.md#wire-lpc) | [view](https://notcleo.github.io/cleo-gallery/#wave-lpc) | FAIL (sigrok) |
| EM4100 RFID, digital data line | peer (tag, TX) | [em4100.s](spec/programs/em4100.s#L1) | 19 of 66 + buffer | 1 of 2 | RF/64 at 125 kHz (1.95 kbit/s); tested to 400 clk per bit | `BIT`, `INV`, `ENG_TAG`, `ORG_TAG`, `BUF`, `ENG_RD`, `ORG_RD` | ISS ✓ 1, RTL ✓ 1, GL 3, sigrok `em4100` | - | [rfid](WIRING.md#wire-rfid) | [view](https://notcleo.github.io/cleo-gallery/#wave-em4100) | PASS |
| EM4100 RFID, digital data line | peer (reader, RX) | [em4100.s](spec/programs/em4100.s#L1) | 47 of 66 + buffer | 1 of 2 | RF/64 at 125 kHz (1.95 kbit/s); tested to 400 clk per bit | `BIT`, `INV`, `ENG_TAG`, `ORG_TAG`, `BUF`, `ENG_RD`, `ORG_RD` | ISS ✓ 1, RTL ✓ 1, GL 3, sigrok `em4100` | - | [rfid](WIRING.md#wire-rfid) | [view](https://notcleo.github.io/cleo-gallery/#wave-em4100) | PASS |
| Qi power receiver backchannel | peer (TX) | [qi.s](spec/programs/qi.s#L1) | 26 of 85 | 1 of 2 | 2 kbit/s; tested to 400 clk per bit | `BIT`, `PRE`, `GAP`, `ENG_TX`, `ORG_TX`, `ENG_RX`, `ORG_RX` | ISS ✓ 1, RTL ✓ 1, GL 3, sigrok `qi` | - | [rfid](WIRING.md#wire-rfid) | [view](https://notcleo.github.io/cleo-gallery/#wave-qi) | PASS |
| Qi power receiver backchannel | peer (RX) | [qi.s](spec/programs/qi.s#L1) | 59 of 85 | 1 of 2 | 2 kbit/s; tested to 400 clk per bit | `BIT`, `PRE`, `GAP`, `ENG_TX`, `ORG_TX`, `ENG_RX`, `ORG_RX` | ISS ✓ 1, RTL ✓ 1, GL 3, sigrok `qi` | - | [rfid](WIRING.md#wire-rfid) | [view](https://notcleo.github.io/cleo-gallery/#wave-qi) | PASS |
| SEGA Maple bus | controller (host) | [maple.s](spec/programs/maple.s#L1) | 138 | 1 | 1 Mbit/s as written; 2.08 Mbit/s sending, 2.3 receiving, the fastest tried | `HALF`, `TMO`, `PINA`, `PINB` | ISS ✓ 1, RTL ✓ 1, GL 3, sigrok `maple_bus` | - | [lpc](WIRING.md#wire-lpc) | [view](https://notcleo.github.io/cleo-gallery/#wave-maple) | PASS |

## 3. Families

One section per family. The tables in each: *Programs, demos and tests* (every test file by name), *Using the programs* (pads, options, host stream), *Modes and rates*, *Limits*, and *Checked against the standard* or *Work list* (each option of the protocol with its status). Column texts are explained in [section 1](#1-how-to-read-this-page).

<a id="fam-uart"></a>

### 3.1 UART

In the brief: yes. Diagram: [uart](../diagrams/03_protocols/uart.light.svg). Wiring: [rs485](WIRING.md#wire-rs485), [hd](WIRING.md#wire-hd), [irda](WIRING.md#wire-irda), [lin](WIRING.md#wire-lin), [iso7816](WIRING.md#wire-iso7816). Signals and waveforms: [WAVEFORMS](WAVEFORMS.md#3-signals-per-protocol).

**Programs, demos and tests**

| Protocol | Role | Program | Host example | Tests (ISS / RTL / GL) | Sigrok decoder |
|---|---|---|---|---|---|
| UART (8N1, parity, 9-bit) | peer (TX) | [uart_tx.s](spec/programs/uart_tx.s#L2) | [uart.py](../host/examples/uart.py); scenarios [uart_echo.yaml](../scenarios/uart_echo.yaml), [can_uart.yaml](../scenarios/can_uart.yaml), [fault_campaign_uart.yaml](../scenarios/fault_campaign_uart.yaml) | ISS: [test_uart.py](../sw/tests/test_uart.py#L16), [test_uart_family.py](../sw/tests/test_uart_family.py#L34), [test_can2b.py](../sw/tests/test_can2b.py#L811), +13 more<br>RTL: [test_uart.py](../test/test_uart.py#L402), [test_uart_family.py](../test/test_uart_family.py#L257), [test_can_family.py](../test/test_can_family.py#L150), +5 more<br>GL: 27 pass, 1 not run ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L12)) | uart ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check), 47/48 cases pass, 1 fail F5 belongs to uart_maj) |
| UART (8N1, parity, 9-bit) | peer (RX) | [uart_rx.s](spec/programs/uart_rx.s#L2) | [uart.py](../host/examples/uart.py); scenarios [uart_echo.yaml](../scenarios/uart_echo.yaml), [can_uart.yaml](../scenarios/can_uart.yaml), [fault_campaign_uart.yaml](../scenarios/fault_campaign_uart.yaml) | ISS: [test_uart.py](../sw/tests/test_uart.py#L68), [test_uart_family.py](../sw/tests/test_uart_family.py#L49), [test_can2b.py](../sw/tests/test_can2b.py#L811), +10 more<br>RTL: [test_uart.py](../test/test_uart.py#L402), [test_uart_family.py](../test/test_uart_family.py#L257), [test_can_family.py](../test/test_can_family.py#L150), +4 more<br>GL: 25 pass, 1 not run ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L12)) | uart ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| UART with autobaud (0x55 sync) | peer (RX) | [autobaud.s](spec/programs/autobaud.s#L2) | none (library only: [measure.py](../host/measure.py)) | ISS: [test_measure.py](../sw/tests/test_measure.py#L365)<br>RTL: none<br>GL: none (no RTL test) | none (no RTL test) |
| UART, both directions | monitor | [uart_mon.s](spec/programs/uart_mon.s#L2) | [uart_monitor.yaml](../scenarios/uart_monitor.yaml) (via [scenario.py](../host/scenario.py)) | ISS: [test_uart_mon.py](../sw/tests/test_uart_mon.py#L107), [test_mon1.py](../sw/tests/test_mon1.py#L80)<br>RTL: none<br>GL: none (no RTL test) | none (no RTL test) |
| Framed UART TX: RS-485, LIN controller, DMX512, Modbus RTU presets | controller (TX) | [uart_frm.s](spec/programs/uart_frm.s#L3) | none (library only: [uart_layers.py](../host/uart_layers.py)) | ISS: [test_uart_family.py](../sw/tests/test_uart_family.py#L558), [test_f11_profibus.py](../sw/tests/test_f11_profibus.py#L117)<br>RTL: [test_uart_family.py](../test/test_uart_family.py#L85), [test_f11.py](../test/test_f11.py#L183)<br>GL: 4 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L69)) | dmx512 + uart; uart + lin; uart + modbus; uart (Profibus) ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check), dmx512 2 fail F2, modbus 1 fail F3) |
| UART RX with gap timing (idle timeout, Modbus RTU framing) | peer (RX) | [uart_gap.s](spec/programs/uart_gap.s#L3) | none (library only: [uart_layers.py](../host/uart_layers.py)) | ISS: [test_uart_family.py](../sw/tests/test_uart_family.py#L594), [test_f11_profibus.py](../sw/tests/test_f11_profibus.py#L71), [test_f12_sbus.py](../sw/tests/test_f12_sbus.py#L19)<br>RTL: [test_uart_family.py](../test/test_uart_family.py#L109), [test_f11.py](../test/test_f11.py#L183), [test_f12.py](../test/test_f12.py#L51)<br>GL: 4 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L69)) | uart; uart + modbus ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check), modbus 1 fail F3) |
| UART RX with break by length (DMX512 RX, LIN) | peer (RX) | [uart_brk.s](spec/programs/uart_brk.s#L3) | none (library only: [uart_layers.py](../host/uart_layers.py)) | ISS: [test_uart_family.py](../sw/tests/test_uart_family.py#L848)<br>RTL: [test_uart_family.py](../test/test_uart_family.py#L85)<br>GL: 2 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L155)) | dmx512 + uart; uart + lin ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check), dmx512 2 fail F2) |
| 9-bit multidrop RX, own-address match | target | [uart_md.s](spec/programs/uart_md.s#L2) | none | ISS: [test_uart_family.py](../sw/tests/test_uart_family.py#L919)<br>RTL: [test_uart_family.py](../test/test_uart_family.py#L142)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L158)) | uart ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| UART RX, 3-sample majority + noise flag | peer (RX) | [uart_maj.s](spec/programs/uart_maj.s#L2) | none | ISS: [test_uart_family.py](../sw/tests/test_uart_family.py#L409)<br>RTL: [test_uart_family.py](../test/test_uart_family.py#L291)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L162)) | uart ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check), 1 fail F5: decoder samples once) |
| Half-duplex single-wire UART, collision detect (SDI-12, UPDI presets) | peer (TX + RX) | [uart_hd.s](spec/programs/uart_hd.s#L3) | none (library only: [uart_layers.py](../host/uart_layers.py)) | ISS: [test_uart_family.py](../sw/tests/test_uart_family.py#L1053), [test_f11_updi.py](../sw/tests/test_f11_updi.py#L33)<br>RTL: [test_uart_family.py](../test/test_uart_family.py#L142), [test_f11.py](../test/test_f11.py#L226)<br>GL: 3 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L70)) | uart ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| IrDA SIR | peer (TX) | [irda_tx.s](spec/programs/irda_tx.s#L2) | none | ISS: [test_uart_family.py](../sw/tests/test_uart_family.py#L1182)<br>RTL: [test_uart_family.py](../test/test_uart_family.py#L182)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L159)) | none ([not covered](VERIFICATION.md#not-covered)) |
| IrDA SIR | peer (RX) | [irda_rx.s](spec/programs/irda_rx.s#L2) | none | ISS: [test_uart_family.py](../sw/tests/test_uart_family.py#L1200)<br>RTL: [test_uart_family.py](../test/test_uart_family.py#L182)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L159)) | none ([not covered](VERIFICATION.md#not-covered)) |
| LIN responder (controller: uart_frm preset + host) | target | [lin_resp.s](spec/programs/lin_resp.s#L3) | none (library only: [uart_layers.py](../host/uart_layers.py)) | ISS: [test_uart_family.py](../sw/tests/test_uart_family.py#L1304)<br>RTL: [test_uart_family.py](../test/test_uart_family.py#L205)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L160)) | none (the shared ISO 7816 test decodes only the card line; LIN is decoded in the LIN controller test, [VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| ISO 7816-3 T=0 character layer | controller (terminal) or target (card) | [iso7816.s](spec/programs/iso7816.s#L3) | none (library only: [uart_layers.py](../host/uart_layers.py)) | ISS: [test_uart_family.py](../sw/tests/test_uart_family.py#L1518)<br>RTL: [test_uart_family.py](../test/test_uart_family.py#L205)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L160)) | uart ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check), 1 fail F4: error signal) |
| DMX512 (preset: uart_frm DMX + uart_brk) | controller (TX) and target (RX) | preset of [uart_frm.s](spec/programs/uart_frm.s) + [uart_brk.s](spec/programs/uart_brk.s) | none (library only: [uart_layers.py](../host/uart_layers.py)) | ISS: [test_uart_family.py](../sw/tests/test_uart_family.py#L649)<br>RTL: [test_uart_family.py](../test/test_uart_family.py#L85)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L156)) | dmx512 + uart ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check), dmx512 2 fail F2) |
| Modbus RTU (preset: uart_frm + uart_gap MODBUS=1) | controller or target | preset of [uart_frm.s](spec/programs/uart_frm.s) + [uart_gap.s](spec/programs/uart_gap.s) | none (library only: [uart_layers.py](../host/uart_layers.py)) | ISS: [test_uart_family.py](../sw/tests/test_uart_family.py#L759)<br>RTL: [test_uart_family.py](../test/test_uart_family.py#L109)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L157)) | uart + modbus ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check), 1 fail F3) |
| LIN controller (preset: uart_frm + host) | controller | preset of [uart_frm.s](spec/programs/uart_frm.s) | none (library only: [uart_layers.py](../host/uart_layers.py)) | ISS: [test_uart_family.py](../sw/tests/test_uart_family.py#L635)<br>RTL: [test_uart_family.py](../test/test_uart_family.py#L377)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L155)) | uart + lin ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| SDI-12 (preset: uart_hd) | controller (data recorder) or target (sensor) | preset of [uart_hd.s](spec/programs/uart_hd.s#L3) | none (library only: [uart_layers.py](../host/uart_layers.py)) | ISS: [test_uart_family.py](../sw/tests/test_uart_family.py#L1117)<br>RTL: [test_uart_family.py](../test/test_uart_family.py#L336)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L164)) | uart ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| MIDI (uart_tx / uart_rx at 31250 baud) | peer (TX / RX) | uses [uart_tx.s](spec/programs/uart_tx.s) + [uart_rx.s](spec/programs/uart_rx.s) | none (library only: [uart_layers.py](../host/uart_layers.py)) | ISS: [test_uart_family.py](../sw/tests/test_uart_family.py#L1614)<br>RTL: [test_uart_family.py](../test/test_uart_family.py#L358)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L154)) | uart + midi ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| Profibus-DP UART layer (uart_frm + uart_gap) | controller or target | preset of [uart_frm.s](spec/programs/uart_frm.s) + [uart_gap.s](spec/programs/uart_gap.s) | none (library only: [f11_layers.py](../host/f11_layers.py)) | ISS: [test_f11_profibus.py](../sw/tests/test_f11_profibus.py#L32)<br>RTL: [test_f11.py](../test/test_f11.py#L183)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L69)) | uart ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| UPDI programmer and target emulator (uart_hd preset) | controller (programmer) / target | preset of [uart_hd.s](spec/programs/uart_hd.s#L3) | none (library only: [f11_layers.py](../host/f11_layers.py)) | ISS: [test_f11_updi.py](../sw/tests/test_f11_updi.py#L33)<br>RTL: [test_f11.py](../test/test_f11.py#L226)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L70)) | uart ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| Futaba S.BUS (uart_tx + uart_gap) | peer (TX / RX) | uses [uart_tx.s](spec/programs/uart_tx.s) + [uart_gap.s](spec/programs/uart_gap.s) | none (library only: [f12_layers.py](../host/f12_layers.py)) | ISS: [test_f12_sbus.py](../sw/tests/test_f12_sbus.py#L30)<br>RTL: [test_f12.py](../test/test_f12.py#L51)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L81)) | uart ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |

**Using the programs**

| # | File | Protocol, role | Batch | Words | Engines (default) | Pads (default) | `-D` options | Host → chip | Chip → host, events | Host example |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | [uart_tx.s](spec/programs/uart_tx.s) | UART TX | 1 | 8–12 | 1 (E0) | TXD `uo_out[0]` | `BAUD`, `CLK_HZ`, `DBITS` 5–9, `PARITY` 0–4 (3 mark, 4 space), `STOP2`, `STOP15`, `INV`, `MSB`, `CTS` (nCTS `ui_in[2]`), `ENG`, `ORG` | one byte per character (two for 9 bits) | - | [uart.py](../host/examples/uart.py) |
| 2 | [uart_rx.s](spec/programs/uart_rx.s) | UART RX | 1 | 8–12 | 1 (E1) | RXD `ui_in[7]` (`RXPIN`) | as TX + `RXPIN`, `RTS` (nRTS `uo_out[1]`) | - | bytes; event 1 framing error, 2 parity error (after the character); break = 0x00 + event 1 | [uart.py](../host/examples/uart.py) |
| 16 | [uart_mon.s](spec/programs/uart_mon.s) | UART monitor, both directions | added after 18 Nov; ISS | 12 / 31 / 50 (`TS` 0/1/2) | 2 (E0 line A, E1 line B) | inputs only: `ui_in[7]` (`PIN_A`), `ui_in[6]` (`PIN_B`) | `BAUD`, `TS`, `IDLE`, `INV`, `PIN_A`, `PIN_B`, `ENG_A`, `ENG_B`, `ORG` | - | TS=0: byte [evt 63] [evt 1]; TS=1: [evt 63] [evt 60] lo, hi, byte [evt 1]; TS=2: [evt 63] [evt 58/60 lo, hi] byte [evt 1]; evt 62 wrap | `uart()` |
| 20 | [autobaud.s](spec/programs/autobaud.s) ([design note](spec/programs/measure_design.md)) | UART receiver locking onto a 0x55 sync character | added after 18 Nov; ISS | 75 | 1 (E1) | input only: `ui_in[7]` (`RXPIN`) | `RXPIN`, `ENG`, `ORG` | - | lock record BIT lo, hi, FRAC, PRE (first 4 bytes after start / evt 3), then bytes as uart_rx (evt 1 framing); evt 3 = refused, re-measures | [host/measure.py](../host/measure.py) `autobaud()` |
| 40 | [uart_frm.s](spec/programs/uart_frm.s) ([design note](spec/programs/uart_options_design.md)) | Framed UART TX: break, RS-485 DE, CRC-16, gap | added after 18 Nov; ISS + RTL lockstep; not on hardware | 29–44 | 1 (E0) | TXD `uo_out[0]`, DE `uo_out[1]` | `BAUD`, `DBITS`, `PARITY` 0–4, `STOP2`, `INV`, `LEAD`, `MAB`, `TAIL`, `GAP`, `CRC` | per frame: break bits, n (16 bit), n bytes | event 1 frame sent | [host/uart_layers.py](../host/uart_layers.py) |
| 41 | [uart_gap.s](spec/programs/uart_gap.s) ([design note](spec/programs/uart_options_design.md)) | UART RX with idle timeout / Modbus RTU | added after 18 Nov; ISS + RTL lockstep; not on hardware | 21–51 | 1 (E1) | RXD `ui_in[7]` | `BAUD`, `IDLEB`, `MODBUS`, `STOP2`, `PARITY` 0–4, `DBITS`, `INV`, `RXPIN` | - | bytes; events 1, 2; 3 idle; Modbus 6 t1.5, 4 good, 5 bad | [host/uart_layers.py](../host/uart_layers.py) |
| 42 | [uart_brk.s](spec/programs/uart_brk.s) ([design note](spec/programs/uart_options_design.md)) | UART RX, break by length (DMX512, LIN listener) | added after 18 Nov; ISS + RTL lockstep; not on hardware | 21–25 | 1 (E1) | RXD `ui_in[7]` | `BAUD`, `BRKB`, `DBITS`, `PARITY` 0–2, `INV` | - | event 3 break; bytes; events 1, 2 | [host/uart_layers.py](../host/uart_layers.py) |
| 43 | [uart_md.s](spec/programs/uart_md.s) ([design note](spec/programs/uart_options_design.md)) | 9-bit multidrop RX with address match | added after 18 Nov; ISS + RTL lockstep; not on hardware | 23–24 | 1 (E1) | RXD `ui_in[7]` | `ADDR`, `BCAST`, `BAUD`, `INV` | - | event 4 + address, data bytes; event 1 | [host/uart_layers.py](../host/uart_layers.py) |
| 44 | [uart_maj.s](spec/programs/uart_maj.s) ([design note](spec/programs/uart_options_design.md)) | UART RX, 3-sample majority | added after 18 Nov; ISS + RTL lockstep; not on hardware | 34–39 | 1 (E1) + G6 | RXD `ui_in[7]` | `BAUD`, `DBITS` 5–8, `PARITY` 0–2, `INV`, `DELTA` | - | bytes; events 5 noise, 2, 1 | [host/uart_layers.py](../host/uart_layers.py) |
| 45 | [uart_hd.s](spec/programs/uart_hd.s) ([design note](spec/programs/uart_options_design.md)) | Half-duplex single wire; SDI-12 | added after 18 Nov; ISS + RTL lockstep; not on hardware | 55–66 | 1 (E0) | `uio[4]` (`PIN2`: `uio[7]`) | `BAUD`, `DBITS`, `PARITY`, `INV`, `OD`, `MARKB`, `PIN2` | per frame: break bits, n, n bytes | bytes; events 6 sent, 5 collision, 1, 2 | [host/uart_layers.py](../host/uart_layers.py) |
| 46 | [irda_tx.s](spec/programs/irda_tx.s) ([design note](spec/programs/uart_options_design.md)) | IrDA SIR TX | added after 18 Nov; ISS + RTL lockstep; not on hardware | 10 | 1 (E0) | `uo_out[0]` | `BAUD`, `PULSE`, `INV` | one byte per character | - | [host/uart_layers.py](../host/uart_layers.py) |
| 46 | [irda_rx.s](spec/programs/irda_rx.s) ([design note](spec/programs/uart_options_design.md)) | IrDA SIR RX | added after 18 Nov; ISS + RTL lockstep; not on hardware | 19 | 1 (E1) + G7 | `ui_in[7]` | `BAUD`, `INV`, `RXPIN`, `SIGN` | - | bytes; event 1 | [host/uart_layers.py](../host/uart_layers.py) |
| 47 | [lin_resp.s](spec/programs/lin_resp.s) ([design note](spec/programs/uart_options_design.md)) | LIN responder | added after 18 Nov; ISS + RTL lockstep; not on hardware | 78 + 44 | 1 (E1) | TXD `uo_out[0]`, RXD `ui_in[7]` | `BAUD`, `NREC`, `RSP`, `REC` | records by WRMEM | events 3 published, 5 released (bit error), 2 + bytes, 4 sync, 1 | [host/uart_layers.py](../host/uart_layers.py) |
| 48 | [iso7816.s](spec/programs/iso7816.s) ([design note](spec/programs/uart_options_design.md)) | ISO 7816-3 T=0 | added after 18 Nov; ISS + RTL lockstep; not on hardware | 64–68 | 1 (E0) | I/O `uio[4]` od | `BAUD`, `INVC`, `NRETRY`, `GUARD`, `TURN` | per block: n, n bytes | bytes; events 6 sent, 7 failed, 8 gave up | [host/uart_layers.py](../host/uart_layers.py) |
| 84 | uart_frm.s + uart_gap.s presets ([design note](spec/programs/f11_design.md)) | Profibus-DP UART layer (FDL characters and telegrams) | added after 18 Nov; ISS + RTL lockstep; not on hardware | 34 + 51 | 2 (E0 TX, E1 RX) | TXD `uo_out[0]`, DE `uo_out[1]`, RXD `ui_in[7]` | `BAUD` and the presets of `pb_tx_defs` / `pb_rx_defs` | per telegram: 0, n low, n high, bytes | bytes; evt 6 start after a short idle, 4 / 5 SYN time passed, 1 framing, 2 parity; TX evt 1 | [f11_layers.py](../host/f11_layers.py) |
| 85 | [uart_hd.s](spec/programs/uart_hd.s) preset ([design note](spec/programs/f11_design.md)) | UPDI programmer; UPDI target emulator | added after 18 Nov; ISS + RTL lockstep; not on hardware | 66 (each) | 1 each | one wire `uio[4]` od (second instance `uio[7]`) | `BAUD`, `PARITY=1`, `STOP2=1`, `BRKU` (`updi_defs`) | per record: BRK units, n, n bytes | received bytes (evt 1, 2); evt 6 sent, 5 collision | [f11_layers.py](../host/f11_layers.py) |
| 94 | uart_tx.s + uart_gap.s presets ([design note](spec/programs/f12_design.md)) | Futaba S.BUS TX and RX | added after 18 Nov; ISS + RTL lockstep; not on hardware | 10 + 25 | 2 (E0 TX, E1 RX) | TXD `uo_out[0]`, RXD `ui_in[7]` | `SBUS_TX`, `SBUS_RX` | 25 bytes (`sbus_frame`) | bytes, evt 3 end of frame (`sbus_parse`) | [f12_layers.py](../host/f12_layers.py) |

**Modes and rates**

| # | Protocol, role | Batch | Modes and options | Tested configurations | Max rate (source) | Words | Engines | Program | Tests | Freeze |
|---|---|---|---|---|---|---|---|---|---|---|
| <a id="cap-1"></a>1 | UART transmitter | 1 designed in | 5–9 data bits, none/even/odd/mark/space parity, 1/1.5/2 stop, inverted line, MSB first, low baud via prescaler, CTS flow control; MIDI at 31 250 baud | 1 Mbaud, 921 600, 115 200 (R); 1 Mbaud (G); 5–9 data bits x parity x stop, pairwise at 1 M and 115 200 (full cross with `FULL=1`) (R); 300 baud (I) | 4.5 Mbaud, BIT ≥ 11 clk (B) | 8 (8N1), max 12 | 1 | [uart_tx.s](spec/programs/uart_tx.s) | [sw](../sw/tests/test_uart.py), [rtl](../test/test_uart.py) | before |
| <a id="cap-2"></a>2 | UART receiver | 1 designed in | as TX; framing error, parity error, break as events; RTS flow control; MIDI at 31 250 baud | senders at −2 %, 0, +2 % with narrowed stop bits at 1 M, 921 600, 115 200 (R); 3 Mbaud stop-sample drift 4.55 clk of 6.33 allowed (I) | 3.3 Mbaud 8N1; 2.6 with parity or 9 bits; 2.1 with both (B, D100) | 8 (8N1), 12 with parity | 1 | [uart_rx.s](spec/programs/uart_rx.s) | same | before |
| <a id="cap-16"></a>16 | Monitor: UART, both directions (passive, every pad `en` = 0) | added after 18 Nov | 8N1 on two engines sharing one code copy; `TS=0` uart_rx timing (default), `TS=1` timestamp per character, `TS=2` timestamp on the first character of each burst; framing / break, LOST in band; exact wrap handling (evt 58/60/62) | ±2 % senders, back to back, 4 slot phases; TS=1 / TS=2 at every wrap offset (T preset), long idle with real wraps, host stall + resync (I); MON1: live uart_tx → uart_rx line + a second direction decoded exactly, bus unchanged (I) | back to back on both lines: TS=0 2.63 Mbaud, TS=2 1 Mbaud, TS=1 156 kbaud (1 Mbaud with ≥ 2.7 idle bits), simulation (I); sustained at B = 16: both lines 1 Mbaud, TS=1 ≤ 340 kbaud; with PIO link: engine-bound in every mode (link emulated, not on hardware) | 12 / 31 / 50 | 2 | [uart_mon.s](spec/programs/uart_mon.s) | [sw](../sw/tests/test_uart_mon.py), [MON1](../sw/tests/test_mon1.py) | **after**; ISS; not on hardware |
| <a id="cap-20"></a>20 | UART receiver with autobaud (locks onto a 0x55 sync character, then 8N1) | added after 18 Nov | 4 fall-to-fall intervals of the 0x55 measured with the timer restarted on every fall, wraps counted; BIT + FRAC + PRE self-configured; refuses BIT < 15 (evt 3) and measures again; lock record to the host | 9.6 k–1 Mbaud at −2 / 0 / +2 % senders, 4 slot phases; 1200 (wraps), 700 and 300 baud (PRE 1); refuse + relock; next-character gap (I) | 300 baud–1 Mbaud, rate error ≤ 1 step / 8 (I) | 75 | 1 | [autobaud.s](spec/programs/autobaud.s) ([design note](spec/programs/measure_design.md)) | [sw](../sw/tests/test_measure.py), [host](../sw/tests/test_measure_host.py) | **after**; ISS; not on hardware |
| <a id="cap-40"></a>40 | Framed UART transmitter: RS-485, LIN controller, DMX512 and Modbus RTU transmit (uart_frm.s) | added after 18 Nov | break of 1–255 bits, mark after break, driver enable with lead / tail, frame gap up to 65 535 bits, CRC-16/MODBUS on chip, 5–8 data bits, none/even/odd/mark/space parity | DMX packets 1 Mbaud and Modbus request 1 Mbaud (R); LIN 19 200, DMX 250 kbaud with 512 slots, RS-485 timing, late host bytes (I) | 1.6 Mbaud, BIT ≥ 31; CRC 32 (I) | 29 (8N1) – 44 (Modbus above 145 kbaud) | 1 | [uart_frm.s](spec/programs/uart_frm.s) | [sw](../sw/tests/test_uart_family.py), [rtl](../test/test_uart_family.py), [host/uart_layers.py](../host/uart_layers.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-41"></a>41 | UART receiver with gap timing: idle timeout, or Modbus RTU framing (uart_gap.s) | added after 18 Nov | timeout after N idle bits; Modbus: t1.5 violation, t3.5 end of frame, CRC-16 checked on chip | idle and Modbus frames with CRC, parity and gap errors at 1 Mbaud (R); 9600–1.6 Mbaud, ±2 % (I) | 1.72 Mbaud, BIT ≥ 29; Modbus BIT ≥ 32 (I) | 21 (idle) – 51 (Modbus 8E1) | 1 | [uart_gap.s](spec/programs/uart_gap.s) | [sw](../sw/tests/test_uart_family.py), [rtl](../test/test_uart_family.py), [host/uart_layers.py](../host/uart_layers.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-42"></a>42 | UART receiver with break detected by length: DMX512 receiver, LIN listener (uart_brk.s) | added after 18 Nov | break threshold in bit times; shorter all-low characters stay 0x00 + framing event | DMX at 1 Mbaud from uart_frm.s (R); thresholds, 250 kbaud, 512 slots (I) | 1.72 Mbaud; parity 1.28 Mbaud (I, B) | 21–25 | 1 | [uart_brk.s](spec/programs/uart_brk.s) | [sw](../sw/tests/test_uart_family.py), [rtl](../test/test_uart_family.py), [host/uart_layers.py](../host/uart_layers.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-43"></a>43 | 9-bit multidrop receiver with own-address match (uart_md.s) | added after 18 Nov | address mark in bit 8; own address and broadcast 0x00; silent while others are addressed | 1 Mbaud, mixed traffic (R, I) | 1.06 Mbaud, BIT ≥ 47 (I, B) | 23–24 | 1 | [uart_md.s](spec/programs/uart_md.s) | [sw](../sw/tests/test_uart_family.py), [rtl](../test/test_uart_family.py), [host/uart_layers.py](../host/uart_layers.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-44"></a>44 | UART receiver with 3-sample majority and noise flag (uart_maj.s) | added after 18 Nov | 5–8 data bits, parity; event 5 when the three samples of a bit differ | 500 kbaud with disturbed samples (R); 115 200–500 kbaud (I) | 555 kbaud; parity 520 kbaud (I, B) | 34–39 | 1 + flag G6 | [uart_maj.s](spec/programs/uart_maj.s) | [sw](../sw/tests/test_uart_family.py), [rtl](../test/test_uart_family.py), [host/uart_layers.py](../host/uart_layers.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-45"></a>45 | Half-duplex single-wire UART with collision detect; SDI-12 (uart_hd.s) | added after 18 Nov | open drain or released push-pull, inverted option, break and marking, echo compare | 8E1 1 Mbaud with a collision, SDI-12 build at 1 Mbaud (R); SDI-12 at 1200 and 19 200 baud (I) | 1.25 Mbaud, BIT ≥ 40 (I) | 55 (8N1) – 66 (SDI-12) | 1 | [uart_hd.s](spec/programs/uart_hd.s) | [sw](../sw/tests/test_uart_family.py), [rtl](../test/test_uart_family.py), [host/uart_layers.py](../host/uart_layers.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-46"></a>46 | IrDA SIR transmitter and receiver (irda_tx.s, irda_rx.s) | added after 18 Nov | 3/16 bit pulses (or a fixed width), 8N1 | loop-back 1 Mbaud (R); 9600–115 200 with jitter, 1.6 µs pulses, ±2 % (I) | TX 1.78 Mbaud, RX 1 Mbaud (I) | 10 + 19 | 2 + flag G7 | [irda_tx.s](spec/programs/irda_tx.s), [irda_rx.s](spec/programs/irda_rx.s) | [sw](../sw/tests/test_uart_family.py), [rtl](../test/test_uart_family.py), [host/uart_layers.py](../host/uart_layers.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-47"></a>47 | LIN responder (lin_resp.s); controller: row 40 + host | added after 18 Nov | break, sync 0x55, protected identifier; 4 on-chip response records (classic or enhanced checksum from the host), other frames forwarded; releases the response on a bus conflict at a stop bit | 125 kbaud publish and forward (R); 19 200–125 000 baud, bad sync / parity / framing (I) | 277 kbaud, BIT ≥ 180 (I) | 78 + 44 record words | 1 | [lin_resp.s](spec/programs/lin_resp.s) | [sw](../sw/tests/test_uart_family.py), [rtl](../test/test_uart_family.py), [host/uart_layers.py](../host/uart_layers.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-48"></a>48 | ISO 7816-3 T=0 character layer (iso7816.s) | added after 18 Nov | half-duplex I/O, error signal and repetition, bounded retries, guard time, direct or inverse convention by build | 500 kbit/s direct: receive with a bad character, send with a refused one (R); 9600–806 k, both conventions, retry limits (I) | 1.08 Mbit/s, BIT ≥ 46 (I) | 64–68 | 1 | [iso7816.s](spec/programs/iso7816.s) | [sw](../sw/tests/test_uart_family.py), [rtl](../test/test_uart_family.py), [host/uart_layers.py](../host/uart_layers.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-84"></a>84 | Profibus-DP UART layer, master or slave side (uart_frm.s + uart_gap.s presets) | added after 18 Nov | 8E1, SYN time and minimum station delay on the chip, RS-485 DE, receive delimiting by idle marks and length; telegram types, FCS and FC on the host | responder at 1.5 Mbit/s with a 60-character reply, gap error (R); master frames, all telegram types, errors, 187.5 k / 500 k / 1.5 M (I) | 1.5 Mbit/s (R) | 34 + 51 | 2 | [uart_frm.s](spec/programs/uart_frm.s), [uart_gap.s](spec/programs/uart_gap.s) | [test_f11.py](../test/test_f11.py) Y13; [test_f11_profibus.py](../sw/tests/test_f11_profibus.py), [f11_layers.py](../host/f11_layers.py) | no RTL change |
| <a id="cap-85"></a>85 | UPDI programmer and target emulator (uart_hd.s preset) | added after 18 Nov | 8E2, break, long break, echo collision check; instructions, ACK, keys on the host; emulator answers LDCS / STCS / LDS / STS / LD / ST / REPEAT / KEY / SIB from the host | programmer <-> emulator at 225 kbit/s (R); guard 2..128 bit, 115.2 k / 225 k / 900 k, rate error +-1.5 %, one-stop-bit negative, collision (I) | 900 kbit/s (I) | 66 | 1 | [uart_hd.s](spec/programs/uart_hd.s) | [test_f11.py](../test/test_f11.py) Y14; [test_f11_updi.py](../sw/tests/test_f11_updi.py), [f11_layers.py](../host/f11_layers.py) | no RTL change |
| <a id="cap-94"></a>94 | Futaba S.BUS transmitter and receiver (uart_tx.s / uart_gap.s presets) | added after 18 Nov | 100 kbaud 8E2 inverted, 25-byte frames, 16 channels + flags on the host | one frame looped back (R); rate +-2 %, parity / framing / length / header errors (I) | 100 kbaud (the protocol's) | 10 + 25 | 2 | [uart_tx.s](spec/programs/uart_tx.s), [uart_gap.s](spec/programs/uart_gap.s) | [test_f12.py](../test/test_f12.py) Z3; [test_f12_sbus.py](../sw/tests/test_f12_sbus.py), [f12_layers.py](../host/f12_layers.py) | no RTL change |

**Limits**

| # | Limit | Source |
|---|---|---|
| 2 | a 1-clk stop→start gap needs BIT ≥ 15 / 19 / 23 clk (3.3 / 2.6 / 2.1 Mbaud) | uart_rx.s header, D100 |
| 1, 2 | above 3.1 Mbaud the host link must run at 8 clk per bit to keep characters back to back | uart_tx.s header |
| 1 | `FAULTS = 1` (fault injection): BIT ≥ 46 clk, ≤ 1.08 Mbaud at 50 MHz (the fault check sits in the start bit); 29 + 1 words | uart_tx.s header, D210 |
| 1, 2 | RTS/CTS: `CTS=1` BIT ≥ 27 (1.85 Mbaud), `RTS=1` BIT ≥ 23 (2.1 Mbaud, 8 data bits, no parity); the sender must look at RTS no later than mid stop bit; one more character is taken from a late sender | uart_tx.s / uart_rx.s headers |
| 40 | per frame ≤ 65 535 bytes, break counts ≤ 255 and gap ≤ 65 535 bit times; Modbus above 19 200 baud needs `GAP` from `modbus_gap` (1.75 ms); CRC = 1 uses the shared LFSR | uart_frm.s header |
| 41 | Modbus gaps are measured from the middle of the stop bit (a 16.5-bit gap passes, 17.5 is flagged, 37.5 ends the frame at ≤ 19 200 baud; 8N2 needs `STOP2=1`); after a framing error the gap is timed from the line going high; uses the shared LFSR | uart_gap.s header |
| 42 | a break that finds the reply FIFO full sets OVR; the next character is kept only if the host drains before its start edge | uart_brk.s header |
| 44 | one sample on start and stop bits; a disturbance shorter than DELTA − 3 clk cannot flip a data bit | uart_maj.s header |
| 45 | one frame ≤ 255 bytes; collisions are seen once per character (the rest of that character is already on the wire) | uart_hd.s header |
| 46 | external SIR transceiver, untested on hardware | irda_tx.s / irda_rx.s headers |
| 47 | no autobaud (±2 %); 4 records of ≤ 8 data bytes; a data bit overridden alone while responding is not seen; a break starting inside a forwarded byte that is not all zero from its start edge is not found; needs a LIN transceiver (untested) | lin_resp.s header |
| 48 | card clock, reset, supply and PPS on the RP2350; ATR / T=0 procedure bytes on the host; card side, inverse convention and rates other than 500 kbit/s ISS only | iso7816.s header |
| 16 | TS=1: the next start edge ≥ 160 clk after the stop sample (back to back ≤ 156 kbaud); TS=2: BIT ≥ 50 (≤ 1 Mbaud); a timestamp is up to 14 clk late when the edge comes during the wrap call; after LOST the time base restarts (wrap events may be among the lost entries); 8N1 only; the TS variants use an integer BIT (≤ 0.5 clk error per bit) | uart_mon.s header, D216, D217 |
| 20 | two departures from the first design (D223): (1) the sync character is **not validated** (no bit-8-low / stop-high check: at 1 Mbaud the rate is still being computed while those bits pass); only 5 falls with rises between them and BIT ≥ 15 are checked, so a wrong sync character gives a wrong rate, seen as framing errors or wrong bytes, and the host must RUN `ab` again; (2) the character after the 0x55 must start **≥ 140 clk after the sync character's last fall** (idle ≥ 140 − 2·BIT after its stop bit: back to back only up to 714 kbaud, 0.8 bit idle at 1 Mbaud). The 0x55 is not delivered; 8N1 only | autobaud.s header, D223 |
| 84 | Profibus: the host must supply every byte of a telegram within one character time (7.3 us at 1.5 Mbit/s), else the telegram has a gap; the host builds a reply within max T_SDR (at 1.5 Mbit/s 100 us, of which the link takes about 26 us at B = 16; MicroPython's share not measured); an idle of up to 2 bit inside a received telegram is not reported; a start 30.5..32 bit after a stop at 1.5 Mbit/s can corrupt that character (compliant masters wait 33); `PbRx` returns SD1..SD3 before a parity / framing event on their ED can have arrived (waiting for the SYN mark would cost 30 bit of T_SDR) | f11 tests, ISS probe |
| 85 | UPDI: the host handles each instruction and ACK (a block write is one host round trip per byte unless the response is disabled in the target); the emulator replies in host time and uses a fixed baud rate; no 12 V entry pulse; not connected to a real target | f11 tests |
| 94 | no vendor specification: layout from an open-source receiver library; no SBUS2 telemetry | f12_design.md |

#### Checked against the standard: UART

<!-- matrix:1 -->

| Parameter | Options in practice | Cleo |
|---|---|---|
| Baud rate | Any; common 300 … 115 200, 230 400, 460 800, 921 600, 1–3 Mbaud | DONE: tested 300 baud (I) to 1 Mbaud (R); limits TX 4.5 Mbaud, RX 3.3 Mbaud 8N1 (B) |
| Data bits | 5, 6, 7, 8, 9 | DONE 5–9 |
| Parity | None, even, odd, mark (always 1), space (always 0) | DONE none/even/odd · DONE mark/space (`PARITY` 3 / 4: uart_tx.s, uart_rx.s, uart_gap.s) · VERIFY (ISS only): the same in uart_frm.s |
| Stop bits | 1, 1.5, 2 | DONE (TX all three; RX checks the first stop bit) |
| Bit order | LSB first (standard), MSB first (some devices) | DONE both |
| Polarity | Idle-high (TTL), inverted (RS-232 after the level shifter) | DONE TX and RX inverted |
| Sampling | 16× or 8× oversampling, majority of 3 samples, mid-bit sample | DONE timer mid-bit sample (start edge re-timed) · DONE 3-sample majority (uart_maj.s, ≤ 555 kbaud) |
| Baud generation | Integer and fractional divider | DONE (fraction in 1/256 bit steps, prescale 16/256 below 763 baud) |
| Flow control | None, RTS/CTS (hardware), XON/XOFF (0x11/0x13), DTR/DSR | DONE RTS/CTS (uart_tx.s `CTS=1`, uart_rx.s `RTS=1`) · HOST XON/XOFF · PROG DTR/DSR (the same wires as RTS/CTS; levels from the host) |
| Duplex | Full, half (single wire, open drain), simplex | DONE full and simplex · DONE half-duplex single wire with collision detect (uart_hd.s) |
| Start-bit detection, glitch reject | Mid-start-bit re-check | DONE |
| Errors detected | Framing, parity, overrun, break, noise | DONE framing/parity/break/overrun (OVR) · DONE noise flag (uart_maj.s) |
| Break | TX: line low ≥ 1 frame (LIN: ≥ 13 bits); RX: detect | DONE detect (0x00 + framing event) · DONE detect by length (uart_brk.s) · DONE generate 1–255 bit times (uart_frm.s, uart_hd.s) and in the `FAULTS = 1` build |
| Inter-frame gap / RX idle timeout | Programmable delay; timeout after N idle bits | DONE gap after a frame (uart_frm.s `GAP`) · DONE RX idle timeout after N bit times (uart_gap.s) |
| Autobaud | Measure start bit, or sync on 0x55 / 0x7F | DONE (0x55, 300 baud–1 Mbaud, I) |
| 9-bit multiprocessor | Address mark bit, own-address match, wake on address | DONE 9-bit frames · DONE own-address / broadcast match, silent until addressed (uart_md.s) |
| FIFOs | RX/TX FIFOs, thresholds | DONE (4-entry link FIFOs per engine, host link back-pressure) |
| Physical layers | TTL, RS-232 (external levels), RS-485/422 with driver-enable (DE) pin timing, IrDA SIR (3/16 pulse) | DONE TTL · DONE RS-485 DE control (uart_frm.s `LEAD` / `TAIL`) · DONE IrDA SIR (irda_tx.s, irda_rx.s) · external transceivers, untested on hardware |
| Roles | TX, RX, loopback, monitor/sniffer, fault injection | DONE TX, RX, monitor (both directions), fault injection, TX → RX loop-back |
| Built on UART | LIN, Modbus RTU, DMX512, MIDI, ISO 7816 (smartcard), SDI-12 | DONE LIN, Modbus RTU, DMX512, MIDI, SDI-12, ISO 7816 T=0 character layer (section 3, family 6) · VERIFY (ISS only): ISO 7816 card side and inverse convention, SDI-12 at 1200 baud, 512-slot DMX |

#### Work list: UART

| # | Family | Item | Status |
|---|---|---|---|
| 6.1 | UART | RTS/CTS | DONE: uart_tx.s `CTS=1` 10 words (8N1), BIT ≥ 27 (≤ 1.85 Mbaud); uart_rx.s `RTS=1` 29 words, BIT ≥ 23 (≤ 2.1 Mbaud); default builds unchanged (D286) |
| 6.2 | UART | 9-bit multidrop address match | DONE: uart_md.s 24 words, ≤ 1.06 Mbaud, own address + broadcast, silent until addressed (D288) |
| 6.3 | UART | Half-duplex single wire | DONE: uart_hd.s 55 words, ≤ 1.25 Mbaud, open drain or released push-pull, echo compare / collision event (D289) |
| 6.4 | UART | Mark/space parity | DONE: `PARITY` 3 / 4 in uart_tx.s and uart_rx.s (also uart_gap.s; uart_frm.s ISS only); default builds unchanged (D286) |
| 6.5 | UART | RX idle timeout | DONE: uart_gap.s 21 words, event after `IDLEB` idle bit times, ≤ 1.72 Mbaud (D288) |
| 6.6 | UART | Break generation in the normal build | DONE: uart_frm.s break 1–255 bit times + mark after break, 29 words (8N1), ≤ 1.6 Mbaud (LIN 13, DMX 25); uart_hd.s also (D287) |
| 6.7 | UART | 3-sample noise flag | DONE: uart_maj.s 34–39 words, ≤ 555 kbaud (parity 520 kbaud), samples at mid and ± BIT / 16 (≥ 12 clk), event 5 (D288) |
| 6.8 | UART | RS-485 DE timing | DONE: uart_frm.s DE on `LEAD` bit times before the first low edge, off `TAIL` bit times after the last stop bit (D287) |
| 6.9 | UART | IrDA SIR | DONE: irda_tx.s 10 words (≤ 1.78 Mbaud), irda_rx.s 19 words (≤ 1 Mbaud), 3/16 or fixed-width pulses, a bouncing pulse does not stop it; SIR transceiver external (D290) |
| 6.10 | UART | LIN | DONE: controller = uart_frm.s (13-bit break) + host PID / classic / enhanced checksum; listener uart_brk.s `BRKB=11`; responder lin_resp.s 78 words + 4 records of 11, ≤ 277 kbaud, no autobaud: break found in every header state; a bus dominant at a stop bit it sends releases the response (evt 5). Limits: a data bit overridden alone is not seen; a break starting inside a forwarded byte that is not all zero from its start edge is not found (D291, D296) |
| 6.11 | UART | Modbus RTU | DONE: TX uart_frm.s `CRC=1` 39–44 words (BIT ≥ 32); RX uart_gap.s `MODBUS=1` 46–51 words (BIT ≥ 32): t1.5 and t3.5 rules, CRC-16 on the shared LFSR, so one LFSR user at a time (half duplex). Above 19 200 baud the TX gap is `modbus_gap` (1.75 ms); that preset and `STOP2` (8N2 times) VERIFY (ISS only) (D287, D288, D295) |
| 6.12 | UART | DMX512 | DONE: TX uart_frm.s 34 words (250 kbaud, break 100 µs, MAB 12 µs), RX uart_brk.s 21 words (`BRKB=22`; a break that finds the reply FIFO full sets OVR and keeps the start code if the host drains before it: VERIFY (ISS only)); lockstep at 1 Mbaud with 6 slots; 512 slots VERIFY (ISS only) (D287, D288) |
| 6.13 | UART | MIDI | DONE: uart_tx.s / uart_rx.s `BAUD=31250` unchanged; running status and system exclusive in host/uart_layers.py (D293) |
| 6.14 | UART | SDI-12 | DONE: uart_hd.s preset 66 words (7E1 inverted, break 15 bits, marking, released after the command); lockstep with the rate raised; 1200 baud timing VERIFY (ISS only) (D289) |
| 6.15 | UART | ISO 7816 T=0 | DONE (terminal side): iso7816.s 64 words (`GUARD` 68), ≤ 1.08 Mbit/s, error signal and repetition bounded by `NRETRY` both directions, guard time; card clock / RST / ATR / procedure bytes on the RP2350; card side, inverse convention (build `INVC=1`) and the retry limits VERIFY (ISS only) (D292) |
| 11.1 | Debug | UPDI programmer (single wire, 8E2, break, SYNCH 0x55, ACK) and target emulator if it fits | DONE: uart_hd.s with two new options (`STOP2`, `BRKU`; default builds unchanged), preset `PARITY=1 STOP2=1 BRKU` = 66 words: 8E2, break up to 24.6 ms in one record, echo / collision check; SYNCH, instructions, ACK 0x40, keys, SIB in the host layer; target emulator = the same program + `UpdiTarget` on the host (it answers after the host's turnaround, longer than any guard time, and does not measure the baud rate from SYNCH); up to 900 kbit/s (I), program limit 1.25 Mbaud; lockstep Y14 (programmer <-> emulator, 225 kbit/s). VERIFY (ISS only): 115.2 / 900 kbit/s, repeat load / store, SIB, collision, long break by calculation. Not built: HV / pulse UPDI entry |
| 11.7 | UART | Profibus-DP UART layer (8E1, SYN idle, telegram delimiting, FCS, RS-485 DE) | DONE: no new program, presets of uart_frm.s (34 words, `PARITY=1`, `LEAD=34` master / 13 responder) and uart_gap.s (51 words, `MODBUS=1`, `C15=3` / `C35=30` bit) + host layer (SD1 / SD2 / SD3 / SD4 / SC, FCS, DE); 9.6 kbit/s .. 1.5 Mbit/s (3 Mbit/s fails in the ISS, 12 Mbit/s out); SYN >= 33 bit and T_SDR >= 11 bit hold by LEAD; T_SDR 53.5 bit at 1.5 Mbit/s with the link at B = 16 and a host with no think time (max 150); lockstep Y13. VERIFY (ISS only): master preset, 500 / 187.5 kbit/s, rate error +-1.5 %. Not built: master / slave state machines (host), a gap of up to 2 bit is not reported; a token / SC is returned only with the next item (its SYN mark), SD1..SD3 at once, so a character error on their ED read later follows the telegram |
| 12.3 | UART | Futaba S.BUS transmit and receive | DONE: no new program, presets of uart_tx.s (10 words) and uart_gap.s (25 words) (`SBUS_TX` / `SBUS_RX`: 100 kbaud 8E2 inverted, idle event ends a frame), channel packing and flags on the host; lockstep Z3. Source: secondary only (open-source receiver library; no vendor specification found). VERIFY (ISS only): rate +-2 %, parity / framing / length errors. SBUS2 telemetry slots not built |

<a id="fam-spi"></a>

### 3.2 SPI

In the brief: yes. Diagram: [spi_ctrl](../diagrams/03_protocols/spi_ctrl.light.svg) · [spi_tgt](../diagrams/03_protocols/spi_tgt.light.svg). Wiring: [qspi](WIRING.md#wire-qspi), [sd](WIRING.md#wire-sd). Signals and waveforms: [WAVEFORMS](WAVEFORMS.md#3-signals-per-protocol).

**Programs, demos and tests**

| Protocol | Role | Program | Host example | Tests (ISS / RTL / GL) | Sigrok decoder |
|---|---|---|---|---|---|
| SPI (modes 0-3, 1-16 bit, n chip selects) | controller | [spi_ctrl.s](spec/programs/spi_ctrl.s#L1) | [spi.py](../host/examples/spi.py) | ISS: [test_spi.py](../sw/tests/test_spi.py#L56), [test_spi_family.py](../sw/tests/test_spi_family.py#L82), [test_f11_display.py](../sw/tests/test_f11_display.py#L100), +6 more<br>RTL: [test_spi.py](../test/test_spi.py#L232), [test_spi_family.py](../test/test_spi_family.py#L185), [test_f11.py](../test/test_f11.py#L62)<br>GL: 11 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L66)) | spi ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check), 2 fail F1, bench model) |
| SPI register device | target | [spi_tgt.s](spec/programs/spi_tgt.s#L2) | [spi.py](../host/examples/spi.py) | ISS: [test_spi.py](../sw/tests/test_spi.py#L179), [test_spi_family.py](../sw/tests/test_spi_family.py#L159), [test_ei1.py](../sw/tests/test_ei1.py#L23), +6 more<br>RTL: [test_spi.py](../test/test_spi.py#L419), [test_spi_family.py](../test/test_spi_family.py#L197), [test_uart.py](../test/test_uart.py#L622)<br>GL: 7 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L121)) | spi ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| SPI, both data lines | monitor | [spi_mon.s](spec/programs/spi_mon.s#L2) | none (library only: [monitor.py](../host/monitor.py)) | ISS: [test_spi_mon.py](../sw/tests/test_spi_mon.py#L94), [test_spi_family.py](../sw/tests/test_spi_family.py#L1661), [test_mon1.py](../sw/tests/test_mon1.py#L50)<br>RTL: [test_monitor.py](../test/test_monitor.py#L53)<br>GL: 2 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L114)) | none ([test_monitor not decoded](VERIFICATION.md#not-covered)) |
| SPI 3-wire (half duplex); dual read with spi_dsmp | controller | [spi_hd.s](spec/programs/spi_hd.s#L1) | none (library only: [spi_layers.py](../host/spi_layers.py)) | ISS: [test_f12_qspi.py](../sw/tests/test_f12_qspi.py#L46), [test_spi_family.py](../sw/tests/test_spi_family.py#L557)<br>RTL: [test_spi_family.py](../test/test_spi_family.py#L91), [test_f12.py](../test/test_f12.py#L86)<br>GL: 3 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L83)) | spi ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check), 3-wire case; dual not decoded) |
| SPI dual read, second data line (with spi_hd DUAL=1) | controller (helper engine) | [spi_dsmp.s](spec/programs/spi_dsmp.s#L1) | none (library only: [spi_layers.py](../host/spi_layers.py)) | ISS: [test_spi_family.py](../sw/tests/test_spi_family.py#L639)<br>RTL: [test_spi_family.py](../test/test_spi_family.py#L236)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L141)) | none ([dual SPI not decoded](VERIFICATION.md#not-covered)) |
| SPI 3-wire target; National Microwire device (NSM=1) | target | [spi_3wt.s](spec/programs/spi_3wt.s#L5) | none | ISS: [test_spi_family.py](../sw/tests/test_spi_family.py#L750)<br>RTL: [test_spi_family.py](../test/test_spi_family.py#L102)<br>GL: 2 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L131)) | spi ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| Microwire: 93C46 EEPROM and National frame | controller | [spi_mw.s](spec/programs/spi_mw.s#L4) | none (library only: [spi_layers.py](../host/spi_layers.py)) | ISS: [test_spi_family.py](../sw/tests/test_spi_family.py#L849)<br>RTL: [test_spi_family.py](../test/test_spi_family.py#L125)<br>GL: 3 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L132)) | microwire + eeprom93xx ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| Microwire 93C46 EEPROM emulation | target | [spi_mwt.s](spec/programs/spi_mwt.s#L3) | none (library only: [spi_layers.py](../host/spi_layers.py)) | ISS: [test_spi_family.py](../sw/tests/test_spi_family.py#L1403)<br>RTL: [test_spi_family.py](../test/test_spi_family.py#L125)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L132)) | microwire + eeprom93xx ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| TI SSI | controller | [spi_ssi.s](spec/programs/spi_ssi.s#L4) | none (library only: [spi_layers.py](../host/spi_layers.py)) | ISS: [test_spi_family.py](../sw/tests/test_spi_family.py#L938)<br>RTL: [test_spi_family.py](../test/test_spi_family.py#L163)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L135)) | none ([TI SSI not decoded](VERIFICATION.md#not-covered)) |
| TI SSI | target (or receive-only) | [spi_ssit.s](spec/programs/spi_ssit.s#L4) | none (library only: [spi_layers.py](../host/spi_layers.py)) | ISS: [test_spi_family.py](../sw/tests/test_spi_family.py#L993)<br>RTL: [test_spi_family.py](../test/test_spi_family.py#L163)<br>GL: 2 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L135)) | none ([TI SSI not decoded](VERIFICATION.md#not-covered)) |
| SPI daisy-chain device | target | [spi_chain.s](spec/programs/spi_chain.s#L2) | none | ISS: [test_spi_family.py](../sw/tests/test_spi_family.py#L259)<br>RTL: [test_spi_family.py](../test/test_spi_family.py#L209)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L138)) | spi ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| SPI 24 / 32-bit word | target | [spi_wtgt.s](spec/programs/spi_wtgt.s#L1) | none (library only: [spi_layers.py](../host/spi_layers.py)) | ISS: [test_spi_family.py](../sw/tests/test_spi_family.py#L372)<br>RTL: [test_spi_family.py](../test/test_spi_family.py#L222)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L139)) | spi ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| SPI serial flash personality | target | [spi_flash.s](spec/programs/spi_flash.s#L4) | none (library only: [spi_layers.py](../host/spi_layers.py)) | ISS: [test_spi_family.py](../sw/tests/test_spi_family.py#L1550)<br>RTL: [test_spi_family.py](../test/test_spi_family.py#L249)<br>GL: 2 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L142)) | spi + spiflash ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| Quad SPI flash read 6Bh (qspi_smp + spi_hd DUAL=1) | controller | [qspi_smp.s](spec/programs/qspi_smp.s#L2) | none (library only: [f12_layers.py](../host/f12_layers.py)) | ISS: [test_f12_qspi.py](../sw/tests/test_f12_qspi.py#L46)<br>RTL: [test_f12.py](../test/test_f12.py#L86)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L83)) | spi ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check), each line decoded on its own) |
| SD card in SPI mode | controller | [sd_spi.s](spec/programs/sd_spi.s#L3) | none (library only: [f11_layers.py](../host/f11_layers.py)) | ISS: [test_f11_sd.py](../sw/tests/test_f11_sd.py#L57)<br>RTL: [test_f11.py](../test/test_f11.py#L328)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L73)) | spi + sdcard_spi ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check), commands and R1 only) |
| MAX7219 LED driver chain (spi_ctrl unchanged) | controller | uses [spi_ctrl.s](spec/programs/spi_ctrl.s) | none (library only: [f11_layers.py](../host/f11_layers.py)) | ISS: [test_f11_display.py](../sw/tests/test_f11_display.py)<br>RTL: [test_f11.py](../test/test_f11.py#L62)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L66)) | spi + max7219 ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |

**Using the programs**

| # | File | Protocol, role | Batch | Words | Engines (default) | Pads (default) | `-D` options | Host → chip | Chip → host, events | Host example |
|---|---|---|---|---|---|---|---|---|---|---|
| 3 | [spi_ctrl.s](spec/programs/spi_ctrl.s) | SPI controller | 1 | 17–21 (`NCS` 2 / 4: 25 / 33) | 1 (E0) | SCK `uio[3]`, CS `uio[0]`, MOSI `uio[1]`, MISO `uio[2]` | `BIT`, `SMP`, `CPHA`, `CPOL`, `LSB`, `WL` 1–16, `CSHI`, `NCS` 1 / 2 / 4, `CLK_HZ`, `ENG`, `ORG`; CSDLY in R2 by EXEC | `[n]` then n words (1–255); `NCS` > 1: CS number first | n words read back | [spi.py](../host/examples/spi.py) (E0 controller reads E1 target) |
| 4 | [spi_tgt.s](spec/programs/spi_tgt.s) | SPI target, register table | 1 | 12 + table | 1 (E0) | same pads, MISO released while CS high | `CSHI`, `MODE12`, `ENG`, `ORG`; modes 1/2 by the BIND invert bit | none (table in memory) | - | [spi.py](../host/examples/spi.py) (as E1) |
| 14 | [spi_mon.s](spec/programs/spi_mon.s) ([design note](spec/programs/monitor_design.md)) | SPI monitor (MOSI + MISO) | added after 18 Nov; ISS + RTL lockstep | 14 (TS 48) | 2 (E0 MOSI, E1 MISO) | inputs only: SCK `uio[3]`, CS `uio[0]`, MOSI `uio[1]`, MISO `uio[2]` | `MODE12`, `TS`, `TSPRE`, `ENG_MOSI`, `ENG_MISO`, `ORG` | - | per engine: evt 1 CS fall, bytes, evt 3 partial, evt 63 LOST, evt 2 CS rise; TS: + lo, hi after evt 1/2, evt 61/62 | [host/monitor.py](../host/monitor.py) `spi()` |
| 53 | [spi_hd.s](spec/programs/spi_hd.s) ([design note](spec/programs/spi_options_design.md)) | Half-duplex SPI controller (3-wire, dual) | added after 18 Nov; ISS + RTL lockstep; not on hardware | 30 (`DUAL=1` 62) | 1 (E0) + spi_dsmp for dual reads | SCK `uio[3]`, CS `uio[0]`, IO0 / SDIO `uio[1]`, IO1 `uio[2]` | `BIT`, `SMP`, `DBIT`, `DSMP`, `CPHA`, `CPOL`, `LSB`, `WL`, `CSDLY`, `CSHI`, `DUAL`, `TA`, `ENG`, `ORG` | per CS frame: [ns] words, (`DUAL=1`: [nw] bytes), [nr] | nr words (`DUAL=1`: the IO1 half) | [host/spi_layers.py](../host/spi_layers.py) |
| 54 | [spi_3wt.s](spec/programs/spi_3wt.s) ([design note](spec/programs/spi_options_design.md)) | 3-wire SPI target / National Microwire device (`NSM=1`), register device | added after 18 Nov; ISS + RTL lockstep; not on hardware | 28 (`NSM=1` 17, DW ≠ 8: 21) + NREG data | 1 (E0) | SCK `uio[3]`, CS `uio[0]`, SDIO `uio[1]` (`NSM=1`: DI `uio[1]` in, DO `uio[2]`) | `NREG`, `NSM`, `DW`, `MODE12`, `CSHI`, `ENG`, `ORG` (≥ 128) | none (registers by WRMEM) | none (RDMEM) | [host/spi_layers.py](../host/spi_layers.py) |
| 55 | [spi_mw.s](spec/programs/spi_mw.s) ([design note](spec/programs/spi_options_design.md)) | Microwire controller (93C46 class; National frame) | added after 18 Nov; ISS + RTL lockstep; not on hardware | 58 (`NSM=1` 42) | 1 (E0) | SK `uio[3]`, CS `uio[0]`, DI `uio[1]`, DO `uio[2]` in | `NSM`, `BIT`, `HI`, `ABITS`, `DW`, `CSDLY`, `TSV`, `CSHI`, `POLLN`, `ENG`, `ORG` | [cmd low][cmd high][nw] data [nr] [flags] | one byte of DO during the command, nr words; evt 2 ready, 3 busy | [host/spi_layers.py](../host/spi_layers.py) |
| 56 | [spi_mwt.s](spec/programs/spi_mwt.s) ([design note](spec/programs/spi_options_design.md)) | 93C46-class EEPROM emulation | added after 18 Nov; ISS + RTL lockstep; not on hardware | 104 (`DW=8` 102) + NW data | 1 (E0) + G4 | SK `uio[3]`, CS `uio[0]`, DO `uio[2]`, DI `uio[1]` | `ABITS`, `DW`, `TWR_US`, `TOP`, `CSHI`, `WENG`, `ENG`, `ORG` | none (contents by WRMEM) | none (RDMEM) | [host/spi_layers.py](../host/spi_layers.py) |
| 57 | [spi_ssi.s](spec/programs/spi_ssi.s) ([design note](spec/programs/spi_options_design.md)) | TI SSI controller | added after 18 Nov; ISS + RTL lockstep; not on hardware | 34 (WL > 8: 38) | 1 (E0) | SCK `uio[3]`, FS `uio[0]`, TXD `uio[1]`, RXD `uio[2]` in | `BIT`, `SMP`, `WL` 4–16, `ENG`, `ORG` | [n] then n words | n words | [host/spi_layers.py](../host/spi_layers.py) |
| 58 | [spi_ssit.s](spec/programs/spi_ssit.s) ([design note](spec/programs/spi_options_design.md)) | TI SSI slave / receiver | added after 18 Nov; ISS + RTL lockstep; not on hardware | 18 (`TX=0` 9; WL > 8: 34 / 16) | 1 (E0) | SCK `uio[3]`, FS `uio[0]`, RXD `uio[1]`, TXD `uio[2]` | `WL` 4–16, `TX`, `ENG`, `ORG` | words for the master (`TX=1`) | one word per frame | [host/spi_layers.py](../host/spi_layers.py) |
| 60 | [spi_chain.s](spec/programs/spi_chain.s) ([design note](spec/programs/spi_options_design.md)) | SPI daisy-chain device | added after 18 Nov; ISS + RTL lockstep; not on hardware | 22 (WL > 8: 24) | 1 (E0) | SCK `uio[3]`, CS `uio[0]`, DIN `uio[1]`, DOUT `uio[2]` | `WL`, `MODE12`, `CSHI`, `ENG`, `ORG` | status word | latched word per CS frame; evt 1 partial word | [host/spi_layers.py](../host/spi_layers.py) |
| 61 | [spi_wtgt.s](spec/programs/spi_wtgt.s) ([design note](spec/programs/spi_options_design.md)) | SPI target, 24 / 32-bit word | added after 18 Nov; ISS + RTL lockstep; not on hardware | 29 | 1 (E0) | SCK `uio[3]`, CS `uio[0]`, MISO `uio[2]`, MOSI `uio[1]` | `BITS` 32 / 24, `MODE12`, `CSHI`, `ENG`, `ORG` | response, 4 bytes | received word, 4 bytes; evt 1 short frame | [host/spi_layers.py](../host/spi_layers.py) |
| 62 | [spi_dsmp.s](spec/programs/spi_dsmp.s) ([design note](spec/programs/spi_options_design.md)) | Second-line sampler of a dual read | added after 18 Nov; ISS + RTL lockstep; not on hardware | 5 | 1 (E1) + G2, G3 | inputs only: SCK `uio[3]`, CS `uio[0]`, IO0 `uio[1]` | `MODE12`, `CSHI`, `ENG`, `ORG` | - | one byte per read word (IO0 half) | [host/spi_layers.py](../host/spi_layers.py) |
| 63 | [spi_flash.s](spec/programs/spi_flash.s) ([design note](spec/programs/spi_options_design.md)) | SPI serial-flash personality | added after 18 Nov; ISS + RTL lockstep; not on hardware | 192 (`DUAL=1` 208) + SIZE + PAGE + 1 data | 2 (E0 bus, E1 writer) + G0–G3 | SCK `uio[3]`, CS `uio[0]`, MOSI / IO0 `uio[1]`, MISO / IO1 `uio[2]` | `SIZE`, `PAGE`, `SECT`, `TPP_US`, `TSE_US`, `MFR`, `MTYPE`, `CAP`, `DUAL`, `MODE12`, `CSHI`, `TOP`, `ENG`, `ENG_W`, `ORG` | none (contents by WRMEM) | none (RDMEM) | [host/spi_layers.py](../host/spi_layers.py) |
| 87 | [sd_spi.s](spec/programs/sd_spi.s) ([design note](spec/programs/f11_design.md)) | SD card in SPI mode, host side | added after 18 Nov; ISS + RTL lockstep; not on hardware | 143 | 1 (E0) | SCK `uio[3]`, CS `uio[0]`, MOSI `uio[1]`, MISO `uio[2]` | `BIT`, `SMP`, `NCR`, `WAITN`, `BUSYN` | one record per operation (`sd_speed` / `sd_clocks` / `sd_cmd` / `sd_read` / `sd_write`) | R1 and extra bytes, block data; evt 1 ok, 2 no response, 3 timeout, 4 CRC, 5 error token, 6 rejected | [f11_layers.py](../host/f11_layers.py) |
| 97 | [qspi_smp.s](spec/programs/qspi_smp.s) with spi_hd.s `DUAL=1` ([design note](spec/programs/f12_design.md)) | Quad SPI flash read | added after 18 Nov; ISS + RTL lockstep; not on hardware | 62 + 24 | 4 (E0 spi_hd, E1–E3) | SCK `uio[3]`, CS `uio[0]`, IO0..3 `uio[1]`, `uio[2]`, `uio[4]`, `uio[5]` | `BIT`, `SMP` of spi_hd.s; `QSPI_HD` | spi_hd.s records (`QSPI_QE_ON`, `qspi_cmd`) | one stream per line (`qspi_join`) | [f12_layers.py](../host/f12_layers.py) |

**Modes and rates**

| # | Protocol, role | Batch | Modes and options | Tested configurations | Max rate (source) | Words | Engines | Program | Tests | Freeze |
|---|---|---|---|---|---|---|---|---|---|---|
| <a id="cap-3"></a>3 | SPI controller | 1 designed in | modes 0–3, MSB/LSB first, 1–16-bit words, 1–255 words per CS, programmable CS setup/hold | SCK 6.25 / 5 / 1 MHz (BIT 8/10/50) x modes x bit order x word length (R, G); CS delays 1–1000 clk (R); MISO answer window 0–49 ns correct (R) | 6.25 MHz read/write (R); write-only 8.3 MHz, 12.5 MHz in solo slot map (B) | 18 (CPHA 0), 17 (CPHA 1), +3 for WL > 8 | 1 | [spi_ctrl.s](spec/programs/spi_ctrl.s) | [sw](../sw/tests/test_spi.py), [rtl](../test/test_spi.py) | before |
| <a id="cap-4"></a>4 | SPI target (register device) | 1 designed in | modes 0–3; byte 1 = register, then table[reg], table[reg+1], … ; CS abort at any bit | modes 0–3 at 4.44, 4 and 2 MHz, random partner phase; mode 0 at 1 and 0.1 MHz; CS aborts after 1–7 bits; shared-bus traffic (R, G) | 4.44 MHz, T = 11.25 clk (R; the header states 4 MHz); 2 MHz is the MUST; ≈ 6 MHz solo (B). Rule: CS high ≥ 25 clk, first edge ≥ 7 clk after CS falls (D101) | 12 + table | 1 | [spi_tgt.s](spec/programs/spi_tgt.s) | same | before |
| <a id="cap-14"></a>14 | Monitor: SPI, both data lines (passive, every pad `en` = 0) | added after 18 Nov | modes 0–3 (`MODE12`), MOSI and MISO on two engines sharing one 14-word code copy; CS fall/rise events, partial byte (evt 3), LOST in band (evt 63); optional timestamps `TS=1` (CS edges, exact wrap handling, evt 61/62) | all modes x 4 slot phases, CS cut after 1–23 bits, SCK toggling while CS high, host stall (LOST, next frame clean), no pad driven (I); timestamps at every wrap offset (I); MON1: live spi_ctrl ↔ spi_tgt bus decoded exactly, bus unchanged (I); 12.5 MHz lockstep (R) | 12.5 MHz SCK, simulation (I, R: MON-R lockstep modes 0 and 3); bench ≤ 8 MHz until measured on hardware (pad hold margin, see limits); TS: 1.78 MHz; sustained (both lines): SCK ≤ 830 kHz at B = 16; with PIO link: ≤ 3.3 MHz at 50 MHz (3.2 MHz at 48 MHz), ≈ 2.1 MHz via USB CDC pass-through at the assumed 0.8 MB/s (link emulated, not on hardware; CDC rate unmeasured) | 14 (TS 48) | 2 | [spi_mon.s](spec/programs/spi_mon.s) | [sw](../sw/tests/test_spi_mon.py), [MON1](../sw/tests/test_mon1.py), [rtl](../test/test_monitor.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-53"></a>53 | SPI 3-wire controller (spi_hd.s) | added after 18 Nov | write words, release the shared line, read words; modes 0–3, WL 1–16, LSB first, `TA` turnaround clocks, `CSHI=1` | register device, mode 0, 8 bit (R); modes 0–3, WL 8 / 9 / 16, TA 0–3, LSB, active-high CS, slow-device window (I) | 6.25 MHz SCK (I) | 30 (33 for WL > 8; CPHA 1: 26) | 1 | [spi_hd.s](spec/programs/spi_hd.s) | [sw](../sw/tests/test_spi_family.py), [rtl](../test/test_spi_family.py), [host/spi_layers.py](../host/spi_layers.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-54"></a>54 | SPI 3-wire target and National Microwire device, register devices (spi_3wt.s) | added after 18 Nov | command bit 7 = read, auto-increment with wrap (the start register of a read modulo NREG, a power of two), writes bounded to the table; modes 0–3, `CSHI=1`; `NSM=1`: 8-bit control, wait clock, 4–16-bit registers read out sequentially; registers loaded and read by WRMEM / RDMEM | write and read back at T = 40 clk, `NSM=1` against row 55 (R); modes, 8–64 registers, reads starting past the table, DW 4–16, rate and spacing limits (I) | 3-wire 1.85 MHz, T ≥ 27 clk; `NSM=1` 1.92 MHz, T ≥ 26 clk (I) | 28 + NREG data words (`NSM=1`: 17, DW ≠ 8: 21, + NREG) | 1 | [spi_3wt.s](spec/programs/spi_3wt.s) | [sw](../sw/tests/test_spi_family.py), [rtl](../test/test_spi_family.py), [host/spi_layers.py](../host/spi_layers.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-55"></a>55 | Microwire controller: 93C46-class EEPROM and National frame (spi_mw.s) | added after 18 Nov | x16 / x8 and larger address widths, start bit and opcode in the command, dummy bit returned, sequential read, bounded ready / busy poll; `NSM=1`: 8-bit control, wait clock, 4–16-bit data | against row 56 and National frames (R); 93C46-class model with 3.3 V timing limits, poll timeout, absent device (I) | BIT 8 = 6.25 MHz (I); 1 MHz as written | 58 (`NSM=1`: 42) | 1 | [spi_mw.s](spec/programs/spi_mw.s) | [sw](../sw/tests/test_spi_family.py), [rtl](../test/test_spi_family.py), [host/spi_layers.py](../host/spi_layers.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-56"></a>56 | 93C46-class Microwire EEPROM emulation (spi_mwt.s) | added after 18 Nov | READ (dummy bit, sequential), WRITE, ERASE, WRAL, ERAL, EWEN, EWDS, ready / busy status on DO; x16 64 words (93C46) or 256 words (93C66, array at word 0, code at 256), x8 128 bytes (93C46) | with row 55: 93C46 x16 read, EWEN, write with poll, read back, 100 µs write cycle (R); every instruction, x8 and 93C66, write protect, instructions while busy, rate and spacing limits, the 3 ms cycle of the default image (I) | SK 1.92 MHz, T ≥ 26 clk (I) | 104 (x8: 102) + NW data words | 1 | [spi_mwt.s](spec/programs/spi_mwt.s) | [sw](../sw/tests/test_spi_family.py), [rtl](../test/test_spi_family.py), [host/spi_layers.py](../host/spi_layers.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-57"></a>57 | TI SSI controller (spi_ssi.s) | added after 18 Nov | frame-sync pulse one clock before the MSB, back-to-back frames without extra clocks, WL 4–16; LSB-first peers by host word reversal | 16-bit frames into row 58 receiver (R); WL 4–16, rates, answer window, late host, LSB first (I) | 6.25 MHz (I) | 34 (WL > 8: 38) | 1 | [spi_ssi.s](spec/programs/spi_ssi.s) | [sw](../sw/tests/test_spi_family.py), [rtl](../test/test_spi_family.py), [host/spi_layers.py](../host/spi_layers.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-58"></a>58 | TI SSI slave / receiver (spi_ssit.s) | added after 18 Nov | full duplex or `TX=0` receive only, back-to-back and single frames, WL 4–16, frame-sync pulses up to the word long; a full host FIFO loses whole words only and delivers none misaligned; LSB-first peers by host word reversal | receive-only with row 57 and full duplex at T = 60 clk (R); WL 4–16, clock stopped or running between frames, host stopping mid-stream, long frame sync, LSB first, rate limits (I) | full duplex 1.85 MHz (WL > 8: 1.06 MHz); receive 5 MHz (2.77 MHz) (I) | 18 (`TX=0`: 9; WL > 8: 34 / 16) | 1 | [spi_ssit.s](spec/programs/spi_ssit.s) | [sw](../sw/tests/test_spi_family.py), [rtl](../test/test_spi_family.py), [host/spi_layers.py](../host/spi_layers.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-59"></a>59 | SPI controller / target options: several chip selects, active-high CS (spi_ctrl.s, spi_tgt.s) | added after 18 Nov | `NCS=2` (push-pull) or `NCS=4` (open-drain pairs, pull-ups), CS number in front of each transfer; `CSHI=1` in both programs (same words); default builds unchanged | NCS 4 with four devices, CSHI controller with CSHI target (R); NCS 2 / 4, all modes, unused numbers (select nothing), CS activity of the wrong polarity; NCS 2 in the ISS only (I) | as row 3 (I); NCS 4 CS edges rise through the pull-ups (ideal pads in simulation) | `NCS=2` 25, `NCS=4` 33, `CSHI` + 0 | 1 | [spi_ctrl.s](spec/programs/spi_ctrl.s), [spi_tgt.s](spec/programs/spi_tgt.s) | [sw](../sw/tests/test_spi_family.py), [rtl](../test/test_spi_family.py), [host/spi_layers.py](../host/spi_layers.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-60"></a>60 | SPI daisy chain: controller (spi_ctrl.s + host) and chain device (spi_chain.s) | added after 18 Nov | controller: n device words per frame, device order handled on the host; device: status word out first, input passed on delayed by WL clocks, word latched at CS rise, event on a partial word, never joins a frame already running after waiting for the host; WL 2–16, modes 0–3, `CSHI=1` | controller into the device (R); controller against 2–4 chained model devices; device modes, WL, CS cut mid-word, rate (I) | controller 6.25 MHz (I); device 5 MHz, T ≥ 10 clk (I) | device 22 (WL > 8: 24) | 1 | [spi_chain.s](spec/programs/spi_chain.s), [spi_ctrl.s](spec/programs/spi_ctrl.s) | [sw](../sw/tests/test_spi_family.py), [rtl](../test/test_spi_family.py), [host/spi_layers.py](../host/spi_layers.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-61"></a>61 | SPI 24 / 32-bit words: controller (spi_ctrl.s + host) and target (spi_wtgt.s) | added after 18 Nov | controller: 2 or 3 shifter words under one CS; target: `BITS` 32 / 24, one word per frame, response from the host, event on a short frame, never joins a frame already running after waiting for the host; modes 0–3, `CSHI=1` | 32-bit both ends (R); 24 bit (ISS only), modes, short and long frames, rate and spacing limits (I) | controller 6.25 MHz (I); target 4.16 MHz, T ≥ 12 clk (I) | target 29 | 1 | [spi_wtgt.s](spec/programs/spi_wtgt.s), [spi_ctrl.s](spec/programs/spi_ctrl.s) | [sw](../sw/tests/test_spi_family.py), [rtl](../test/test_spi_family.py), [host/spi_layers.py](../host/spi_layers.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-62"></a>62 | Dual SPI controller (spi_hd.s `DUAL=1` + spi_dsmp.s) | added after 18 Nov | dual output read (3B), dual I/O read (BB), dual input program (A2); the second line is sampled on a second engine, the host merges; SCK waits for a late host. Receiving end of dual input: spi_mon.s (row 14) on the two lines, host merge | 3B and A2 against a model flash (R); 3B / BB / A2, modes, late host, rates, against row 63 `DUAL=1`, A2 into spi_mon.s (I) | reads: SCK 6.25 MHz, 12.5 Mbit/s inside a word, 8.7 Mbit/s streamed; writes: SCK 3.1 MHz, 4.8 Mbit/s streamed (I) | 62 + 5 | 2 + flags G2, G3 | [spi_hd.s](spec/programs/spi_hd.s), [spi_dsmp.s](spec/programs/spi_dsmp.s) | [sw](../sw/tests/test_spi_family.py), [rtl](../test/test_spi_family.py), [host/spi_layers.py](../host/spi_layers.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-63"></a>63 | SPI serial-flash personality (spi_flash.s) | added after 18 Nov | 9F, 03, 0B, 05, 06 / 04, 02 (page wrap, AND only), 20, status WIP / WEL, commands received while busy stay ignored; `DUAL=1`: 3B; 64 / 128 bytes in chip memory, loaded and read back by the host | with row 3 as controller: ID, read, program, status, fast read, erase (R); 3B read (R); modes 0–3, refused and cut commands, busy behaviour, rate and spacing limits (I); the 0.7 ms / 45 ms times of the default image (I) | SCK 1.61 MHz, T ≥ 31 clk, for reads wrapping past the last byte; 2.08 MHz, T ≥ 24, otherwise; `DUAL=1` 3B 1.72 MHz, T ≥ 29 (I) | 192 (`DUAL=1` 208) + SIZE + PAGE + 1 data words | 2 + flags G0–G3 | [spi_flash.s](spec/programs/spi_flash.s) | [sw](../sw/tests/test_spi_family.py), [rtl](../test/test_spi_family.py), [host/spi_layers.py](../host/spi_layers.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-79"></a>79 | MAX7219 LED matrix / 7-segment chain (spi_ctrl.s, unchanged) | added after 18 Nov | 16-bit words, one LOAD per chain; register and cascade order on the host | 2-device chain (R); 1 / 4 / 8 devices, datasheet pulse minima (I) | 6.25 MHz (R), 7.14 MHz `BIT=7 SMP=4` (I) | 21 | 1 | [spi_ctrl.s](spec/programs/spi_ctrl.s) | [test_f11.py](../test/test_f11.py) Y10, Y11; [test_f11_display.py](../sw/tests/test_f11_display.py), [f11_layers.py](../host/f11_layers.py) | no RTL change |
| <a id="cap-87"></a>87 | SD card in SPI mode (sd_spi.s) | added after 18 Nov | init (CMD0 / 8 / 55 / ACMD41 / 58, CMD16 on byte-addressed cards), any command, CSD / CID and 512-byte block read, block write, CRC-16 on the chip | init, read, write, CRC error at 400 kHz then 6.25 MHz, link B = 16 (R); R1 delay 0..7 bytes, error token, no token, rejected write, busy timeout, no card, slow host, byte-addressed card (I) | SCK 6.25 MHz (R); 304 / 290 kB/s block read / write (R) | 143 | 1 | [sd_spi.s](spec/programs/sd_spi.s) | [test_f11.py](../test/test_f11.py) Y17; [test_f11_sd.py](../sw/tests/test_f11_sd.py), [f11_layers.py](../host/f11_layers.py) | no RTL change |
| <a id="cap-97"></a>97 | Quad SPI flash read, 6Bh (spi_hd.s `DUAL=1` + qspi_smp.s) | added after 18 Nov | command, address and dummy on IO0, data on IO0..IO3; QE set through spi_hd.s | SCK 6.25 MHz (R); SCK 2.5 / 6.25 / 8.3 MHz, output delay, slow host on each stream, 1020 bytes (I) | SCK 8.3 MHz (I) | 62 + 24 | 4 | [spi_hd.s](spec/programs/spi_hd.s), [qspi_smp.s](spec/programs/qspi_smp.s) | [test_f12.py](../test/test_f12.py) Z5; [test_f12_qspi.py](../sw/tests/test_f12_qspi.py), [f12_layers.py](../host/f12_layers.py) | no RTL change |

**Limits**

| # | Limit | Source |
|---|---|---|
| 53 | words ≤ 255 per direction and frame; one data line sampled | spi_hd.s header, D312 |
| 54 | ≤ 128 registers (a power of two) in the program image (table at word 128 or above); 3-wire: the controller must release SDIO by the first launch edge after the command; `NSM=1`: read only, no host bytes | spi_3wt.s header, D314, D325, D327 |
| 55 | command ≤ 16 bits; one CS frame per record | spi_mw.s header, D316 |
| 56 | 93C66 x8 does not fit (its 512-byte array is the whole memory); 93C56 x16 is not matched (8 address bits, 128 words); CS low ≥ 30 clk between instructions; ready is shown in the first selection after programming; status ≤ 40 clk late during the WRAL / ERAL fill; 512-word build | spi_mwt.s header, D317, D324 |
| 57 | SCK is stretched low before the LSB and the next MSB; MSB first on the chip; frame sync one clock long (D328) | spi_ssi.s header, D315, D322, D328 |
| 58 | MSB first on the chip; FS high ≥ 5 clk after the latching edge and low again by the LSB unless a frame follows; TX word taken when its frame begins; a word with no FIFO room inside a back-to-back run is dropped | spi_ssit.s header, D315, D320, D328 |
| 59 | `NCS=4` needs external pull-ups, active low only; one device per CS line | spi_ctrl.s header, D309, D326 |
| 60 | device status word is the one the host queued; CS high ≥ 40 clk between frames | spi_chain.s header, D310, D321 |
| 61 | one word per CS frame; CS high ≥ 60 clk (the response is loaded) | spi_wtgt.s header, D311, D321 |
| 62 | reads in even byte counts, ≤ 255 words per frame; two engines for reads; no dual-I/O (BB) target: row 63 serves 3B only (probe in D329); quad read: row 97 | spi_hd.s header, D313, D329 |
| 63 | ≤ 128 bytes, one address byte used, 512-word build; contents are not host-backed; CS high ≥ 100 clk; first command ≥ 10 µs after RUN; no BB (D329) / A2 / 32-bit addressing, no block or chip erase | spi_flash.s header, D318, D323 |
| 4 | outside the D101 timing rule (shared bus), the first sampling edge must come ≥ 32 clk after the CS rise | spi_tgt.s header, D093 |
| 4 | `FAULTS = 1`: first sampling edge ≥ 160 clk (3.2 µs) after CS falls (fault word decoded then) and SCK ≤ 1 MHz (the fault lands ≈ 30 clk after the 8th edge; tested to 1.67 MHz); 69 + table + 1 words | spi_tgt.s header, D211 |
| 14 | data is sampled 0–40 ns after the SCK pad edge (same 2-FF synchronizer, metastability = one more clk): the target must hold data ≥ 40 ns + skew after the sampling edge; with ≤ 5 ns assumed SCK-to-data skew, 12.5 MHz leaves only the target's clock-to-out as margin, 8 MHz leaves 17.5 ns. CS high ≥ 500 ns (800 ns after a partial byte or loss); outside it a frame may lose its first bits (LOST when two SCK edges merge, a single late edge can flip a bit unreported, D055). Sustained rate = host link (both lines: SCK ≤ 830 kHz at B = 16, 3.3 MHz with the PIO link, emulated only); faster frames are lossless up to the 4-entry FIFOs, then LOST. TS = 1: CS high ≥ 5.6 µs, first edge ≥ 4.8 µs after CS falls, CS rise ≥ 32 clk after the last edge, data hold ≥ 14 clk; a TS is ≤ 24 clk late near a wrap; not repaired: a frame whose SCK pauses > one wrap and whose CS rise cuts the wrap call; after LOST a new time epoch | spi_mon.s header, D214 |
| 87 | sd_spi.s: at 6.25 MHz card plus pads must answer within 40 ns of the SCK fall (ISS; a default-speed card is specified at 14 ns); single blocks only; uses the shared LFSR during a block; the card model is written from the protocol description, no real card yet; 3.3 V card, MISO pull-up | header, f11 tests |
| 97 | all four engines; read only; the host joins four streams; IO2 / IO3 need pull-ups; flash model written from the datasheet, no real part yet | header, f12 tests |

#### Checked against the standard: SPI

<!-- matrix:2 -->

| Parameter | Options in practice | Cleo |
|---|---|---|
| Roles | Controller, target, monitor | DONE all three |
| Mode (CPOL/CPHA) | 0, 1, 2, 3 | DONE all four, all roles |
| Bit order | MSB first, LSB first | DONE (controller); target MSB first |
| Word size | 4–32 bits typical, arbitrary | DONE 1–16 (controller) · DONE 24/32 (controller: 2–3 shifter words under one CS; target spi_wtgt.s) · VERIFY (ISS only): the 24-bit target |
| Clock rate | kHz to 100+ MHz (device dependent) | DONE controller 6.25 MHz (R); target 4.44 MHz (R), 2 MHz guaranteed; monitor 12.5 MHz (R, simulation), ≤ 8 MHz claimed for the bench |
| Chip select | Active low (standard) or active high; held for a whole transfer or toggled per word | DONE active low or active high (`CSHI=1`), held for n words or per word |
| CS timing | Setup, hold and inactive time programmable | DONE (CSDLY) |
| Multiple targets | Separate CS per target | DONE one controller engine, 4 open-drain chip selects (spi_ctrl.s `NCS`) · VERIFY (ISS only): 2 push-pull chip selects |
| Daisy chain | Data passes through each device | DONE controller (spi_ctrl.s + host) and chain device (spi_chain.s) |
| 3-wire (bidirectional data, half duplex) | Shared SDIO with turnaround | DONE controller (spi_hd.s) and register target (spi_3wt.s) |
| Dual / Quad / Octal SPI (QPI, DTR) | 2/4/8 data lines, often DDR | Dual DONE at low speed (controller: spi_hd.s `DUAL=1` + spi_dsmp.s; target: 3B in spi_flash.s) · VERIFY (ISS only): dual input received by spi_mon.s · PART: no dual-I/O (BB) target · Quad: DONE 1-1-4 flash read (row 12.5, one engine per line); PART: no 1-4-4, quad write or quad target · Octal: NO (8 data lines + SCK + CS: 4 engines sample 4) |
| Command/address/dummy phases | Flash-style transactions, turnaround cycles | DONE SPI-flash personality (spi_flash.s) |
| Target response delay | Programmable latency | PART fixed: one register byte, then the table |
| Variants | Microwire, TI SSI (frame-sync pulse) | DONE Microwire (controller, 93C46 emulation, National frame controller and device) · DONE TI SSI (controller and slave) · VERIFY (ISS only): 93C66 and x8 emulation, TI SSI LSB first |
| Errors / robustness | Shared-bus SCK while CS high, short/long words | DONE shared bus · DONE fault injection (target bit flip, short/long word) |

#### Work list: SPI

| # | Family | Item | Status |
|---|---|---|---|
| 8.1 | SPI | 3-wire | DONE: controller spi_hd.s 30 words (6.25 MHz SCK, `TA` turnaround clocks, line released before the next edge); register target spi_3wt.s 28 + NREG words, ≤ 1.85 MHz (T 27), read start register modulo NREG; lockstep SF1 (mode 0, 8 bit). VERIFY (ISS only): modes 1–3, other word lengths, `TA`, LSB first (D312, D314, D325) |
| 8.2 | SPI | Microwire | DONE: controller spi_mw.s 58 words (93C46 class, x8 / x16, ready / busy poll; `NSM=1` National frame 42 words), BIT ≥ 8; 93Cx6 emulation spi_mwt.s 104 (x8: 102) + NW words, SK ≤ 1.92 MHz, CS low ≥ 30 clk, 93C46 x16 / x8 and 93C66 x16 (`ABITS=8`, array at word 0); National Microwire device spi_3wt.s `NSM=1` 17 (DW ≠ 8: 21) + NREG words, ≤ 1.92 MHz, read only; lockstep SF2 (93C46 x16 both ends, National frame, National device DW 12). VERIFY (ISS only): x8 and 93C66 emulation, the default 3 ms write time. 93C66 x8 NO (512-byte array = the whole memory) (D316, D317, D324, D327) |
| 8.3 | SPI | TI SSI | DONE: controller spi_ssi.s 34 words (WL > 8: 38), 6.25 MHz, back-to-back frames add no clock; slave spi_ssit.s 18 words (WL > 8: 34) full duplex ≤ 1.85 MHz (WL > 8: 1.06 MHz), `TX=0` receiver 9 (16) words ≤ 5 MHz (2.77 MHz), no misaligned word after a host stall; lockstep SF3 (WL 16 both ends to the receiver, WL 8 full duplex). VERIFY (ISS only): other WL, host-stall paths, frame sync longer than one clock at the slave (up to WL clocks; WL + 1 fails), LSB first (host word reversal, 0 words, spi_layers.reverse). Controller frame sync other than one clock NO: probe `p1 <- 0` beside `p0 <- 1, p2 <- d` in the bit pair is `unencodable action combination` (both loop words are used by every bit) (D315, D320, D322, D328) |
| 8.4 | SPI | Multi-CS | DONE: spi_ctrl.s `NCS=4` 33 words (open-drain pairs, pull-ups, active low), CS number per transfer, unused numbers select nothing; default build unchanged; lockstep SF4. VERIFY (ISS only): `NCS=2` 25 words (push-pull) (D309, D326) |
| 8.5 | SPI | Daisy chain | DONE: controller = spi_ctrl.s unchanged + host/spi_layers.py; chain device spi_chain.s 22 words (WL > 8: 24), ≤ 5 MHz, CS high ≥ 40 clk, a frame running when a late report ends is not joined; lockstep SF5. VERIFY (ISS only): WL ≠ 8, modes 1–3, the late-host paths (D310, D321) |
| 8.6 | SPI | 24/32-bit words | DONE: controller = spi_ctrl.s unchanged + host split / join; target spi_wtgt.s 29 words (`BITS` 32), ≤ 4.16 MHz, one word per CS frame, CS high ≥ 60 clk, a running frame is not joined after a stall; lockstep SF6 (32 bit). VERIFY (ISS only): `BITS=24` (D311, D321) |
| 8.7 | SPI | Active-high CS | DONE: `CSHI=1` in spi_ctrl.s and spi_tgt.s (pad / binding invert, same word count); lockstep SF7 (controller with target). VERIFY (ISS only): `CSHI=1` of spi_hd.s, spi_3wt.s, spi_chain.s, spi_wtgt.s (D309) |
| 8.8 | SPI | Dual SPI at low speed | DONE (controller): spi_hd.s `DUAL=1` 62 words + spi_dsmp.s 5 words on a second engine for reads (3B, BB, A2): reads SCK 6.25 MHz, 8.7 Mbit/s streamed; writes SCK 3.1 MHz, 4.8 Mbit/s; lockstep SF8. PART (target): dual output 3B in row 8.9 (≤ 1.72 MHz, lockstep SF9); VERIFY (ISS only): BB at the controller, dual input received by spi_mon.s on both lines (14 words, 2 engines, host join spi_layers.dual_received). Dual-I/O (BB) answer not built: spi_flash.s `DUAL=1` ignores BB (test); probe of the missing part (second-lane sampler + spread-table merge): 31 words + 16 table words (69 free in the 208-word image at SIZE 128), data byte loaded 56–60 clk after the last address edge with 4.5 SCK periods to the first data edge (≤ 3.6 MHz before opcode decode); it needs a third engine in the flash image (D313, D329) |
| 8.9 | SPI | SPI-flash personality | DONE: spi_flash.s 192 words (`DUAL=1` 208) + SIZE + PAGE + 1 data words, 2 engines: 9F, 03, 0B, 05, 06 / 04, 02, 20, 3B, WIP / WEL; ≤ 2.08 MHz, but 1.61 MHz (T 31) for a 03 / 0B read wrapping past the last byte (3B ≤ 1.72 MHz); contents in chip memory, 64 / 128 bytes (256: code 192 words + 273 data words > 422); host-backed contents NO (a host round trip exceeds a dummy byte); lockstep SF9. VERIFY (ISS only): modes 1–3, SIZE 64, cut and refused commands, the default 0.7 ms / 45 ms times (D318, D323) |
| 11.9 | SPI | SD card in SPI mode (init, CMD / R1, CRC-7, block read / write, CRC-16) | DONE: sd_spi.s 143 words (spi_ctrl.s unchanged cannot hold CS over the token wait and a 512-byte block: n <= 255 words per CS frame): power-up clocks, commands with R1 / R3 / R7, CS held between operations, CMD16(512) for byte-addressed cards, single-block read and write, CRC-16 both ways on the chip, CRC-7 on the host, token / busy waits with timeouts; 400 kHz init and 6.25 MHz by command; 512-byte block over the link at B = 16: read 304 kB/s, write 290 kB/s (R, host always ready); chip alone about 100 clk per byte = 500 kB/s (I); lockstep Y17. VERIFY (ISS only): timeout / error-token / rejected-write / no-card paths, byte-addressed card, SCK 3.1 and 1.6 MHz. Not built: CMD18 / CMD25 multi-block, SD bus mode |
| 11.10 | Display | MAX7219 and TM1637 drivers | DONE: MAX7219 = spi_ctrl.s unchanged (`WL=16 BIT=8 SMP=4`, 18 + 3 words, 6.25 MHz; `BIT=7` 7.14 MHz, I) + host layer, cascade as one transfer of n words (the n words read back must be drained); TM1637 tm1637.s 62 words (start / stop, LSB first, ACK, keyscan read), 100 kHz default, 500 kHz at `Q=25` (the part's limit); lockstep Y10 (2-device chain), Y11 (display, keys, no ACK). VERIFY (ISS only): TM1637 stuck-DIO event, late host, `Q` 12 / 50 / 125; MAX7219 chains of 4 and 8, `BIT=7` |
| 12.5 | SPI | Quad SPI flash read (1-1-4 / 1-4-4) as controller | DONE (1-1-4 read, 6Bh): spi_hd.s `DUAL=1` (62 words, unchanged) + qspi_smp.s 24 words, all 4 engines: one engine can take one bit per instruction, so each data line has its own; QE set through spi_hd.s; SCK up to 8.3 MHz (I, BIT 6; BIT 5 fails), 1.72 MB/s at SCK 6.25 MHz with a host that always reads (the host link is the real limit; SCK stops, nothing lost); reads up to 1020 bytes; lockstep Z5 (SCK 6.25 MHz). Source: W25Q128JV datasheet read. VERIFY (ISS only): SCK 8.3 MHz, long reads, slow host. 1-4-4 (EBh) and quad write not built: the address would need 4 driven lines |

<a id="fam-i2c"></a>

### 3.3 I2C

In the brief: yes. Diagram: [i2c_ctrl](../diagrams/03_protocols/i2c_ctrl.light.svg) · [i2c_tgt](../diagrams/03_protocols/i2c_tgt.light.svg). Wiring: [i2c](WIRING.md#wire-i2c). Signals and waveforms: [WAVEFORMS](WAVEFORMS.md#3-signals-per-protocol).

**Programs, demos and tests**

| Protocol | Role | Program | Host example | Tests (ISS / RTL / GL) | Sigrok decoder |
|---|---|---|---|---|---|
| I2C (START / Sr / STOP, stretching with timeout) | controller | [i2c_ctrl.s](spec/programs/i2c_ctrl.s#L2) | none (library only: [i2c_layers.py](../host/i2c_layers.py)) | ISS: [test_i2c.py](../sw/tests/test_i2c.py#L140), [test_i2c_family.py](../sw/tests/test_i2c_family.py#L1212), [test_hostlink.py](../sw/tests/test_hostlink.py), +3 more<br>RTL: [test_i2c.py](../test/test_i2c.py#L303), [test_i2c_family.py](../test/test_i2c_family.py#L73)<br>GL: 13 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L86)) | i2c ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| I2C (7-bit; GC, 10-bit, PEC options) | target | [i2c_tgt.s](spec/programs/i2c_tgt.s#L2) | [i2c.py](../host/examples/i2c.py), [i2c_sensor_stretch.yaml](../scenarios/i2c_sensor_stretch.yaml) | ISS: [test_i2c.py](../sw/tests/test_i2c.py#L50), [test_i2c_family.py](../sw/tests/test_i2c_family.py#L100), [test_usecases.py](../sw/tests/test_usecases.py#L20), +6 more<br>RTL: [test_i2c.py](../test/test_i2c.py#L303), [test_i2c_family.py](../test/test_i2c_family.py#L73), [test_usecases.py](../test/test_usecases.py#L25), +1 more<br>GL: 16 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L86)) | i2c ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check), and SMBus PEC target cases, line 45) |
| I2C | monitor | [i2c_mon.s](spec/programs/i2c_mon.s#L2) | none (library only: [monitor.py](../host/monitor.py)) | ISS: [test_i2c_mon.py](../sw/tests/test_i2c_mon.py#L101), [test_mon1.py](../sw/tests/test_mon1.py#L114)<br>RTL: none<br>GL: none (no RTL test) | none (no RTL test) |
| Multi-controller I2C (with bus watcher i2c_busw) | controller | [i2c_mc.s](spec/programs/i2c_mc.s#L3) | none (library only: [i2c_layers.py](../host/i2c_layers.py)) | ISS: [test_i2c_family.py](../sw/tests/test_i2c_family.py#L421)<br>RTL: [test_i2c_family.py](../test/test_i2c_family.py#L94)<br>GL: 2 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L101)) | i2c ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| I2C bus watcher (busy / arbitration flags for i2c_mc) | monitor (helper engine) | [i2c_busw.s](spec/programs/i2c_busw.s#L3) | none | ISS: [test_i2c_family.py](../sw/tests/test_i2c_family.py#L421)<br>RTL: [test_i2c_family.py](../test/test_i2c_family.py#L94)<br>GL: 3 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L98)) | i2c ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| SMBus with Packet Error Checking | controller | [i2c_pec.s](spec/programs/i2c_pec.s#L2) | none (library only: [i2c_layers.py](../host/i2c_layers.py)) | ISS: [test_i2c_family.py](../sw/tests/test_i2c_family.py#L912)<br>RTL: [test_i2c_family.py](../test/test_i2c_family.py#L195)<br>GL: 3 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L98)) | i2c ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check), SMBus rows) |
| 24C01 / 24C02 EEPROM personality | target | [i2c_eeprom.s](spec/programs/i2c_eeprom.s#L1) | none (library only: [i2c_layers.py](../host/i2c_layers.py)) | ISS: [test_i2c_family.py](../sw/tests/test_i2c_family.py#L207)<br>RTL: [test_i2c_family.py](../test/test_i2c_family.py#L234)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L106)) | i2c + eeprom24xx ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| Register-map sensor personality | target | [i2c_regs.s](spec/programs/i2c_regs.s#L3) | none (library only: [i2c_layers.py](../host/i2c_layers.py)) | ISS: [test_i2c_family.py](../sw/tests/test_i2c_family.py#L207)<br>RTL: [test_i2c_family.py](../test/test_i2c_family.py#L266)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L107)) | i2c ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |

**Using the programs**

| # | File | Protocol, role | Batch | Words | Engines (default) | Pads (default) | `-D` options | Host → chip | Chip → host, events | Host example |
|---|---|---|---|---|---|---|---|---|---|---|
| 5 | [i2c_ctrl.s](spec/programs/i2c_ctrl.s) | I2C controller | 1 | 41–42 (`RECOV=1`: 68–70) | 1 (E0) | SCL `uio[6]` od, SDA `uio[5]` od | `TLOW`, `THIGH`, `THD`, `DEADLINE`, `RECOV`, `ENG`, `ORG` | two bytes per step: flags (START, transfer, ninth bit, STOP; `RECOV=1`: 0x10 bus clear), data (0xFF to read) | per byte two bytes as sampled on the bus; event 3 = SCL held past the deadline; `RECOV=1`: 4 bus free, 5 SDA still low | [host/i2c_layers.py](../host/i2c_layers.py) |
| 6 | [i2c_tgt.s](spec/programs/i2c_tgt.s) | I2C target | 1 | 32 (`GC` 34, `TEN` 53–59, `PEC` 72–74) | 1 (E0) | SCL `uio[6]` od, SDA `uio[5]` od | `ADDR`, `THD`, `TSU`, `GC`, `TEN`, `PEC`, `GSEL`, `ENG`, `ORG` | bytes to send on reads (SCL stretched until they arrive); `PEC=1`: control, data pairs | address byte(s), then received bytes; `PEC=1`: events 1 PEC good, 2 bad at STOP | [i2c.py](../host/examples/i2c.py), [host/i2c_layers.py](../host/i2c_layers.py) |
| 15 | [i2c_mon.s](spec/programs/i2c_mon.s) | I2C monitor | added after 18 Nov; ISS | 39 | 1 (E0) | inputs only: SCL `uio[6]`, SDA `uio[5]` | `RATE`, `ENG`, `ORG` | - | evt 1 START, 2 Sr, 3 STOP, bytes (first = address + R/W), evt 4 NACK, evt 5 + lo, hi long SCL low, evt 63 LOST | `i2c()` |
| 49 | [i2c_mc.s](spec/programs/i2c_mc.s) ([design note](spec/programs/i2c_options_design.md)) | Multi-controller I2C controller | added after 18 Nov; ISS + RTL lockstep; not on hardware | 86–87 | 1 (E0) + i2c_busw | SCL `uio[6]` od, SDA `uio[5]` od | `TLOW`, `THIGH`, `THD`, `DEADLINE`, `SMB`, `ENG`, `ORG` | two bytes per step: flags (as row 5 + 0x10 READ, 0x20 NEW), data | two bytes per byte; events 1 STOP sent, 3 timeout / stuck, 4 arbitration lost | [host/i2c_layers.py](../host/i2c_layers.py) |
| 49 | [i2c_busw.s](spec/programs/i2c_busw.s) ([design note](spec/programs/i2c_options_design.md)) | I2C bus state watcher | added after 18 Nov; ISS + RTL lockstep; not on hardware | 25 | 1 (E3) + G4, G5 | inputs only: SCL `uio_in[6]`, SDA `uio_in[5]` | `TTO_US`, `IDLE_US`, `ENG`, `ORG` | - | events 1 SCL low too long, 2 SDA stuck, 3 released | [host/i2c_layers.py](../host/i2c_layers.py) |
| 50 | [i2c_pec.s](spec/programs/i2c_pec.s) ([design note](spec/programs/i2c_options_design.md)) | SMBus controller with PEC | added after 18 Nov; ISS + RTL lockstep; not on hardware | 76 (`SMBT=1`: 80) | 1 (E0), shared LFSR | SCL `uio[6]` od, SDA `uio[5]` od | `TLOW`, `THIGH`, `THD`, `DEADLINE`, `SMBT`, `ENG`, `ORG` | two bytes per step: flags (as row 5 + 0x10 PEC, 0x20 CHECK), data | per byte: value, ninth bit; events 3 timeout, 5 PEC good, 6 bad | [host/i2c_layers.py](../host/i2c_layers.py) |
| 51 | [i2c_eeprom.s](spec/programs/i2c_eeprom.s) ([design note](spec/programs/i2c_options_design.md)) | EEPROM personality (24C01 / 24C02 class) | added after 18 Nov; ISS + RTL lockstep; not on hardware | 98–101 + SIZE + PAGE data | 1 (E0) | SCL `uio[6]` od, SDA `uio[5]` od | `ADDR`, `SIZE`, `PAGE`, `TWR_US`, `THD`, `TSU`, `TOP`, `ENG`, `ORG` | none (contents by WRMEM) | event 1 write cycle ended | [host/i2c_layers.py](../host/i2c_layers.py) |
| 52 | [i2c_regs.s](spec/programs/i2c_regs.s) ([design note](spec/programs/i2c_options_design.md)) | Register-map sensor personality | added after 18 Nov; ISS + RTL lockstep; not on hardware | 53–56 + NREG data | 1 (E0) | SCL `uio[6]` od, SDA `uio[5]` od | `ADDR`, `NREG`, `RO`, `NOTIFY`, `THD`, `TSU`, `TOP`, `ENG`, `ORG` | none (values by WRMEM) | accepted writes: register, value | [host/i2c_layers.py](../host/i2c_layers.py) |

**Modes and rates**

| # | Protocol, role | Batch | Modes and options | Tested configurations | Max rate (source) | Words | Engines | Program | Tests | Freeze |
|---|---|---|---|---|---|---|---|---|---|---|
| <a id="cap-5"></a>5 | I2C controller | 1 designed in | START, repeated START, STOP, write/read, ACK/NACK, clock stretching with timeout (event 3); 10-bit addressing, general call and START byte by host steps; bus clear on chip (`RECOV=1`) | 400 kHz with 300 ns rise, UM10204 Fm table; 100 kHz with 1 µs rise, Sm table; stretches 2 µs–500 µs, 1.2 ms timeout (R, G); 10-bit (R), bus clear (R) | 0.83 MHz, Fm+ table met (R and I agree, D096) | 41 (40 with THD 0); RECOV 70 | 1 | [i2c_ctrl.s](spec/programs/i2c_ctrl.s) | [sw](../sw/tests/test_i2c.py), [rtl](../test/test_i2c.py), options: [sw](../sw/tests/test_i2c_family.py), [rtl](../test/test_i2c_family.py), [host/i2c_layers.py](../host/i2c_layers.py) | before |
| <a id="cap-6"></a>6 | I2C target | 1 designed in | 7-bit address (changeable by EXEC), receive with ACK, transmit until NACK, clock stretching while the host is late; options: 10-bit address (`TEN=1`), general call (`GC=1`), SMBus PEC (`PEC=1`) | 400 kHz and 100 kHz writes/reads of 1–16 bytes; START/STOP at every bit position; host late by 10 µs–1 ms; controller + target engines on one bus (R, G); 10-bit + general call (R), PEC good / bad / read (R); options at 400 kHz on all slot phases (I) | 400 kHz (R); 1 MHz marginal (B) | 32; GC 34, TEN 53 (59 with GC), PEC 72 (74) | 1 | [i2c_tgt.s](spec/programs/i2c_tgt.s) | same, options: [sw](../sw/tests/test_i2c_family.py), [rtl](../test/test_i2c_family.py) | before |
| <a id="cap-15"></a>15 | Monitor: I2C (passive, both pads `en` = 0) | added after 18 Nov | START, repeated START, STOP, address + R/W, data, NACK (evt 4), long SCL low next to an ACK (evt 5 + length; target stretch or controller pause), LOST in band; no timestamps | controller model ↔ target model at 100 k / 400 k / 1 MHz × 4 slot phases, stretches 800 / 1200 clk, NACKed address and data, START/STOP mid-byte, 40-byte transfer, host stall; bus history identical with and without the chip (I); MON1: live i2c_ctrl bus decoded exactly (I) | 400 kHz and 1 MHz (SCL high 13 / low 25 clk), simulation (I); sustained at 1 MHz at any link rate (with PIO link: unchanged) | 39 | 1 | [i2c_mon.s](spec/programs/i2c_mon.s) | [sw](../sw/tests/test_i2c_mon.py), [MON1](../sw/tests/test_mon1.py) | **after**; ISS; not on hardware |
| <a id="cap-49"></a>49 | Multi-controller I2C controller with bus watcher (i2c_mc.s, i2c_busw.s) | added after 18 Nov | waits for a free bus, clock synchronisation, arbitration (loss: bus released, event, host resends), stretching; watcher: busy flag, SCL low > 30 ms (SMBus timeout), stuck SDA; `SMB=1` leaves the timeout to the watcher | two engines arbitrating, stuck SCL and SDA with a 200 µs limit (R); model controller at other SCL rates and skews, two chips, UM10204 Fm and Sm tables, 30 ms limit as written (I) | 400 kHz and 100 kHz (I) | 87 + 25 | 2 + flags G4, G5 | [i2c_mc.s](spec/programs/i2c_mc.s), [i2c_busw.s](spec/programs/i2c_busw.s) | [sw](../sw/tests/test_i2c_family.py), [rtl](../test/test_i2c_family.py), [host/i2c_layers.py](../host/i2c_layers.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-50"></a>50 | SMBus controller with Packet Error Checking (i2c_pec.s) | added after 18 Nov | as row 5 in 8-bit words; PEC (CRC-8) generated and checked on the shared LFSR; `SMBT=1` SMBus timeouts through i2c_busw.s | write and read with good and bad PEC at 400 kHz (R); 100 and 400 kHz, two chips with the row 6 PEC target, `SMBT=1` (I) | 400 kHz (I) | 76 (`SMBT=1`: 80) | 1 (+ 1 with `SMBT=1`) | [i2c_pec.s](spec/programs/i2c_pec.s) | [sw](../sw/tests/test_i2c_family.py), [rtl](../test/test_i2c_family.py), [host/i2c_layers.py](../host/i2c_layers.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-51"></a>51 | EEPROM personality, 24C01 / 24C02 class (i2c_eeprom.s) | added after 18 Nov | word address pointer, page write with wrap, write cycle with ACK polling, current / random / sequential read; contents loaded and read back by the host | page write with wrap, polling, random and current read, 100 µs write cycle (R); random operation scripts, 64–256 bytes, 100 and 400 kHz, 5 ms cycle, row 5 as controller (I) | 400 kHz, SCL stretched ≤ 1.9 µs at a written byte (I) | 98–101 + SIZE + PAGE data words | 1 | [i2c_eeprom.s](spec/programs/i2c_eeprom.s) | [sw](../sw/tests/test_i2c_family.py), [rtl](../test/test_i2c_family.py), [host/i2c_layers.py](../host/i2c_layers.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-52"></a>52 | Register-map sensor personality (i2c_regs.s) | added after 18 Nov | register pointer, auto-increment with wrap, read-only range, writes reported to the host, values updated by WRMEM while the bus runs | read-only boundary, host update between reads (R); random scripts, 16–128 registers, full host FIFO, row 5 as controller (I) | 400 kHz, SCL stretched ≤ 1.74 µs at a written byte (I) | 56 + NREG data words | 1 | [i2c_regs.s](spec/programs/i2c_regs.s) | [sw](../sw/tests/test_i2c_family.py), [rtl](../test/test_i2c_family.py), [host/i2c_layers.py](../host/i2c_layers.py) | **after**; ISS + RTL lockstep; not on hardware |

**Limits**

| # | Limit | Source |
|---|---|---|
| 6 | options: the PEC target acknowledges a bad PEC byte and reports it at STOP (it does not know the message length); `TEN` and `PEC` are separate builds; two `TEN=1` targets need different signal flags (`GSEL` = 3 − `ENG`); `PEC=1`: abandoned message then a Receive Byte gives one wrong PEC | i2c_tgt.s header, D298, D301 |
| 49 | other devices must hold SDA ≥ 300 ns after SCL falls; UM10204's undefined cases (repeated START or STOP against a data bit) are caught only as listed; no controller-as-target after a loss; the watcher drives no pad (a stuck Cleo target is restarted by the host) | i2c_mc.s, i2c_busw.s headers, D300 |
| 50 | owns the shared LFSR (one user per chip); no SMBus alert or ARP | i2c_pec.s header |
| 51 | ≤ 256 bytes (one address byte), 512-word build; stretches SCL, unlike the part | i2c_eeprom.s header, D302 |
| 52 | multi-byte values are not latched against a host update; 512-word build | i2c_regs.s header, D303 |
| 5 | no arbitration check or bus-free wait (several controllers: row 49); SDA stuck low: a `RECOV=1` step or a host recovery step; 10-bit addressing is composed by the host | i2c_ctrl.s header, D041, D299 |
| 6 | 1 MHz needs THD 5 and has a 13-clk high phase against a 14-clk bound: marginal | i2c_tgt.s header |
| 6 | `FAULTS = 1`: the fault-word check at every ACK slot stretches SCL even when unarmed (≈ 40 clk after the fall; the bus sees +10–17 clk at 400 kHz, none at 100 kHz; +62–69 clk while POS counts down); UM10204 Fm/Sm timing checked clean (I); 111 + 1 words | i2c_tgt.s header, D210, test_faults.py |
| 15 | low phases inside a byte are not measured (only the two next to each ACK); stretch lengths are modulo 21 ms; bits of an unfinished byte at START/STOP are dropped without an event; no timestamps (both cells hold the START/STOP watchers) | i2c_mon.s header, D215 |

#### Checked against the standard: I²C

<!-- matrix:3 -->

| Parameter | Options in practice | Cleo |
|---|---|---|
| Speed modes | Standard 100 kHz, Fast 400 kHz, Fast-mode Plus 1 MHz, High-speed 3.4 MHz, Ultra-fast 5 MHz (push-pull, write-only) | DONE 100/400 kHz · PART Fm+: controller 0.83 MHz (R), target 1 MHz marginal (B) · NO Hs (current-source pull-up, reaction time) · NO UFm |
| Roles | Controller, target, multi-controller, monitor | DONE controller, target, monitor, multi-controller (i2c_mc.s + i2c_busw.s) |
| Addressing | 7-bit, 10-bit | DONE 7-bit · DONE 10-bit (controller: host/i2c_layers.py on i2c_ctrl.s; target: i2c_tgt.s `TEN=1`) |
| Reserved addresses | General call (0x00), START byte, CBUS, device ID, Hs-mode code | DONE general call (send; targets ignore it, or `GC=1` accepts), START byte (send; never acknowledged) · PROG device ID |
| Conditions | START, repeated START, STOP | DONE |
| ACK/NACK | Generate and check | DONE |
| Clock stretching | Target holds SCL low | DONE (target stretches; controller waits, timeout event 3) |
| Arbitration and clock synchronisation | Multi-controller, wired-AND | DONE i2c_mc.s, 400 and 100 kHz; UM10204's undefined cases (repeated START or STOP against a data bit) caught only as listed in its header |
| Bus recovery | 9 SCL pulses + STOP when SDA stuck low | DONE i2c_ctrl.s `RECOV=1` (pulses and STOP on chip, still-stuck report) |
| Bus busy / stuck-low detection, timeout | SMBus: 25–35 ms clock-low timeout | DONE controller stretch timeout, bus-busy flag, SCL-low timeout 30 ms and stuck-SDA report (i2c_busw.s) · HOST release by a stuck Cleo target (the host restarts its engine) |
| Spike filter | 50 ns suppression (Fm, Fm+) | PART: hardware 3-sample filter per input (FILT, removes < 40 ns, the spec asks 50 ns); i2c_tgt.s with `.filter` on SCL and SDA suppresses 1-clk spikes (ISS test, COVERAGE [Checked against the standard: USB Low Speed](#checked-against-the-standard-usb-low-speed)) |
| Timing compliance | tSU/tHD/tLOW/tHIGH per UM10204, rise-time limits | DONE checked by a UM10204 timing checker (Sm, Fm, Fm+ controller) |
| Higher layers | SMBus (PEC CRC-8, alert, ARP), PMBus, SPD, MCTP | DONE SMBus PEC on the shared LFSR (i2c_pec.s, i2c_tgt.s `PEC=1`) and the 25–35 ms timeout · HOST PMBus, SPD, MCTP · PROG alert, ARP |
| Device personalities | EEPROM, sensor register map, RTC | DONE EEPROM 24C01 / 24C02 class (i2c_eeprom.s) and register map (i2c_regs.s), 512-word build · HOST RTC (register map, the host writes the time; not tested as an RTC) |

#### Work list: I2C

| # | Family | Item | Status |
|---|---|---|---|
| 7.1 | I2C | 10-bit addressing | DONE: target i2c_tgt.s `TEN=1` 53 words (59 with GC), 400 kHz; two such targets on one chip use separate selection flags (`GSEL` = 3 − `ENG`, lockstep IF12); controller side is host-only: i2c_ctrl.s unchanged with host/i2c_layers.py steps; lockstep IF1 (D298, D306) |
| 7.2 | I2C | General call | DONE: send = host steps on i2c_ctrl.s; target i2c_tgt.s `GC=1` 34 words accepts, the default build ignores; lockstep IF1 (accept); ignore and second-byte forwarding in the ISS (D298) |
| 7.3 | I2C | START byte | DONE: send = host steps (START, 0x01, repeated START); i2c_tgt.s (default, `GC`, `TEN`, `PEC`, `FAULTS`), i2c_eeprom.s and i2c_regs.s do not acknowledge 0x01, the i2c_tgt.s builds answer after the repeated START (`PEC`: 0x01 is not in the CRC); lockstep IF1 (default / `TEN` / `GC`), the rest ISS (D298) |
| 7.4 | I2C | Multi-controller arbitration + clock sync | DONE: i2c_mc.s 87 words + i2c_busw.s 25 words on a second engine, 400 kHz (Fm) and 100 kHz; clock synchronisation, loss detected, bus released, winner intact, retry in host/i2c_layers.py (retries counted per transaction); events and replies wait for a late host; vs a model controller at other SCL rates and skews, two Cleo chips and two engines (ISS), two engines in lockstep IF2. Limits: needs SDA held ≥ 300 ns by the others; a repeated START or STOP against a data bit is caught only in the cases the header lists (D300, D304) |
| 7.5 | I2C | Bus recovery | DONE: i2c_ctrl.s `RECOV=1` 70 words (68 with THD 0): up to 9 SCL pulses, STOP, evt 4 free / evt 5 still stuck / evt 3 SCL stuck, each waiting for a late host (ISS); lockstep IF4 (D299, D304) |
| 7.6 | I2C | Bus-busy / stuck-low detect | DONE: i2c_busw.s: bus-busy flag (i2c_mc.s sends no START while it is set), SCL low > 30 ms and stuck SDA reported, flag aborts the controller; detection 30.0 ms as written (ISS only), scaled to 200 µs in lockstep IF3. i2c_ctrl.s alone does not watch for a busy bus. The watcher drives no pad: a stuck Cleo target is restarted by the host (D300) |
| 7.7 | I2C | SMBus PEC | DONE: controller i2c_pec.s 76 words (400 kHz with TLOW 72 THIGH 32, 100 kHz as written; `SMBT=1` 80), target i2c_tgt.s `PEC=1` 72 words, CRC-8 on the shared LFSR (one LFSR user per chip), generated and checked, bad PEC both ways; lockstep IF5 / IF6, late host IF9, abandoned message IF10, `SMBT=1` steps on a stuck bus IF11 (200 µs limit); `SMBT=1` with the 30 ms limit and a long legal stretch VERIFY (ISS only). The target acknowledges a bad PEC byte and reports it at STOP; verdicts wait for the host; abandoned message followed directly by a Receive Byte: one wrong PEC (D301, D304, D305) |
| 7.8 | I2C | EEPROM personality | DONE: i2c_eeprom.s 98 words (101) + SIZE + PAGE data words + host/i2c_layers.py: pointer, page write with wrap, current / random / sequential read, ACK polling, 400 kHz with SCL stretched ≤ 1.9 µs at a written byte; lockstep IF7 with a scaled write cycle, the 5 ms cycle ISS only. Up to 256 bytes (one address byte), 512-word build (D302) |
| 7.9 | I2C | Register-map sensor personality | DONE: i2c_regs.s 56 words + NREG data words + host/i2c_layers.py: pointer, auto-increment, read-only range, writes reported, values updated by WRMEM while the bus runs, 400 kHz with SCL stretched ≤ 1.74 µs at a written byte; lockstep IF8. Multi-byte values are not latched (D303). One image with row 7.8 needs the `-D` set of MEMMAP.md (ISS) |

<a id="fam-bridges"></a>

### 3.4 Bridges (UART, SPI, I2C)

In the brief: yes. Diagram: [bridge_uart_spi](../diagrams/03_protocols/bridge_uart_spi.light.svg) · [bridge_i2c_uart](../diagrams/03_protocols/bridge_i2c_uart.light.svg). Wiring: [i2c](WIRING.md#wire-i2c). Signals and waveforms: [WAVEFORMS](WAVEFORMS.md#3-signals-per-protocol).

**Programs, demos and tests**

| Protocol | Role | Program | Host example | Tests (ISS / RTL / GL) | Sigrok decoder |
|---|---|---|---|---|---|
| UART RX to SPI controller TX | bridge | [bridge_uart_spi.s](spec/programs/bridge_uart_spi.s#L2) | [bridge.py](../host/examples/bridge.py); scenario [bridge_uart_spi.yaml](../scenarios/bridge_uart_spi.yaml) | ISS: [test_bridge.py](../sw/tests/test_bridge.py#L74), [test_toolchain.py](../sw/tests/test_toolchain.py#L84)<br>RTL: [test_bridge.py](../test/test_bridge.py#L67)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L13)) | none ([test_bridge not decoded](VERIFICATION.md#not-covered)) |
| I2C target write to UART TX | bridge | [bridge_i2c_uart.s](spec/programs/bridge_i2c_uart.s#L2) | [bridge.py](../host/examples/bridge.py) | ISS: [test_bridge.py](../sw/tests/test_bridge.py#L205), [test_toolchain.py](../sw/tests/test_toolchain.py#L84)<br>RTL: [test_bridge.py](../test/test_bridge.py#L87)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L14)) | none ([test_bridge not decoded](VERIFICATION.md#not-covered)) |

**Using the programs**

| # | File | Protocol, role | Batch | Words | Engines (default) | Pads (default) | `-D` options | Host → chip | Chip → host, events | Host example |
|---|---|---|---|---|---|---|---|---|---|---|
| 11 | [bridge_uart_spi.s](spec/programs/bridge_uart_spi.s) ([design note](spec/programs/bridge_design.md)) | Bridge UART RX → SPI controller TX | added after 18 Nov; ISS + RTL lockstep; not on hardware | 47 + 32 ring (`BR_RING` 480–511, MEMMAP) | 2 (E1 UART RX, E0 SPI) | RXD `ui_in[7]` (`RXPIN`), SCK `uio[3]`, CS `uio[0]`, MOSI `uio[1]` | `UBIT`, `BIT`, `SMP`, `CSDLY`, `RXPIN` | none (load only) | events only: 1 framing error (byte forwarded), 2 overrun (byte dropped) | [bridge.py](../host/examples/bridge.py) (`uart_spi`; not run on hardware) |
| 12 | [bridge_i2c_uart.s](spec/programs/bridge_i2c_uart.s) ([design note](spec/programs/bridge_design.md)) | Bridge I2C target write → UART TX (write-only target, reads NACKed) | added after 18 Nov; ISS + RTL lockstep; not on hardware | 30 + 1 mailbox (`BR_MBOX` 479, MEMMAP) | 2 (E0 I2C, E1 UART TX) | SCL `uio[6]` od, SDA `uio[5]` od, TXD `uo_out[0]` | `ADDR`, `THD`, `TSU`, `UBIT` | none (load only) | none | [bridge.py](../host/examples/bridge.py) (`i2c_uart`; not run on hardware) |

**Modes and rates**

| # | Protocol, role | Batch | Modes and options | Tested configurations | Max rate (source) | Words | Engines | Program | Tests | Freeze |
|---|---|---|---|---|---|---|---|---|---|---|
| <a id="cap-11"></a>11 | Bridge UART RX → SPI controller TX (no host in the data path) | added after 18 Nov | UART 8N1 → SPI mode 0, MSB first, one byte per CS; 32-byte ring in memory, G0 handoff; overrun drops the new byte + event 2, framing error event 1 | (UART BIT, SPI BIT) = (14, 6), (14, 8), (50, 8), (434, 30), 4 phases, senders ±2 % at 14; 400 bytes sustained at (14, 6); first drop at 68 / 117 / 306–307 (SPI BIT 20 / 12 / 8, 4 phases); SPI byte period at BIT 4 / 8 / 20; overrun vs a ring model; all from random memory (I); BR1 lockstep: 24 bytes at UBIT 14 + SPI BIT 6, 80 bytes at SPI BIT 20 with overrun (R) | 3.57 Mbaud = 357 kB/s at UART BIT 14, senders ±2 % (I); sustained iff SPI byte P = 9·BIT + 3·CSDLY + 36 clk ≤ 10·UBIT, i.e. SPI BIT ≤ 6 at 3.57 Mbaud; else first drop at byte ≈ 32·P/(P − 10·UBIT): 307 / 117 / 68 at SPI BIT 8 / 12 / 20 (I) | 47 + 32 ring | 2 | [bridge_uart_spi.s](spec/programs/bridge_uart_spi.s), [design](spec/programs/bridge_design.md) | [sw](../sw/tests/test_bridge.py), [rtl](../test/test_bridge.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-12"></a>12 | Bridge I2C target write → UART TX (no host in the data path) | added after 18 Nov | write-only target: 7-bit address, reads NACKed at the address (as are other addresses); 1-word mailbox, G0 handoff; SCL stretched on chip while the mailbox is full | 400 kHz and 100 kHz × UART BIT 50, 4 phases, UM10204 Fm/Sm tables; UART BIT 434/1736 with stretching; repeated START, STOP between transfers; from random memory (I); BR2 lockstep at UBIT 50 and 434, read NACKed, UM10204 Fm target timing (R) | 38.8 kB/s at 400 kHz, 9.96 kB/s at 100 kHz, 12-byte writes, while the UART is faster (I); slower UART: lossless, paced by the UART, stretch = one character − one I2C byte (I) | 30 + 1 mailbox | 2 | [bridge_i2c_uart.s](spec/programs/bridge_i2c_uart.s), [design](spec/programs/bridge_design.md) | [sw](../sw/tests/test_bridge.py), [rtl](../test/test_bridge.py) | **after**; ISS + RTL lockstep; not on hardware |

**Limits**

| # | Limit | Source |
|---|---|---|
| 11 | UART cannot be paused: an SPI side slower than the UART loses bytes after the ring fills (event 2 per byte); MISO ignored; 8N1 only; ring fixed at 32 words at 480–511 (`BR_RING`, MEMMAP) | bridge_uart_spi.s header, D205 |
| 12 | write-only target (reads NACKed); a stretch lasts up to one UART character; SMBus: one stretch < 25 ms needs > 400 baud, the cumulative 25 ms per message about n·10/baud < 25 ms (32 bytes: > 13 kbaud); 8N1 only | bridge_i2c_uart.s header |

<a id="fam-usb"></a>

### 3.5 USB low speed

In the brief: as a stretch goal. Diagram: [usb_ls](../diagrams/03_protocols/usb_ls.light.svg). Wiring: [usb_dev](WIRING.md#wire-usb_dev), [usb_host](WIRING.md#wire-usb_host). Signals and waveforms: [WAVEFORMS](WAVEFORMS.md#3-signals-per-protocol).

**Programs, demos and tests**

| Protocol | Role | Program | Host example | Tests (ISS / RTL / GL) | Sigrok decoder |
|---|---|---|---|---|---|
| USB 2.0 low speed (HID keyboard demo) | target (device) | [usb_ls.s](spec/programs/usb_ls.s#L12) | [usb_hid.py](../host/examples/usb_hid.py); scenario [usb_enum.yaml](../scenarios/usb_enum.yaml); [usbip_cleo.py](../scripts/usbip_cleo.py) | ISS: [test_usb.py](../sw/tests/test_usb.py#L84), [test_usb_dev.py](../sw/tests/test_usb_dev.py#L56), [test_usb_enum.py](../sw/tests/test_usb_enum.py#L46), +4 more<br>RTL: [test_usb_family.py](../test/test_usb_family.py#L110), [test_usb_ls.py](../test/test_usb_ls.py#L37)<br>GL: 5 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L165)) | usb_signalling + usb_packet ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| USB low speed, one directly attached device | controller (host) | [usb_hc.s](spec/programs/usb_hc.s#L2) | none | ISS: [test_usb_hc.py](../sw/tests/test_usb_hc.py#L71)<br>RTL: [test_usb_family.py](../test/test_usb_family.py#L185)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L168)) | usb_signalling + usb_packet ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| USB low speed sniffer (no pad driven) | monitor | [usb_sniff.s](spec/programs/usb_sniff.s#L3) | none | ISS: [test_usb_sniff.py](../sw/tests/test_usb_sniff.py#L56)<br>RTL: [test_usb_family.py](../test/test_usb_family.py#L149)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L167)) | usb_signalling + usb_packet ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |

**Using the programs**

| # | File | Protocol, role | Batch | Words | Engines (default) | Pads (default) | `-D` options | Host → chip | Chip → host, events | Host example |
|---|---|---|---|---|---|---|---|---|---|---|
| 10 | [usb_ls.s](spec/programs/usb_ls.s) ([design note](spec/programs/usb_ls_design.md)) | USB 2.0 LS device (HID keyboard) | added after 18 Nov; ISS + RTL lockstep; not on hardware | 128 (128-word build), 147 (512-word build), 172–278 with the options | 2 (E0 TX, E1 RX) | D+ `uio[4]`, D− `uio[5]` inv, pull-up `uio[6]` | `MEMWORDS` 512 (default, D204) / 128 sets the defaults; `OWNCHK`, `PIDCHK`, `EOPCHK` 0–3, `TXJK`, `SAMPLE`, `TOCK`. 128: crossover SE0 ≤ 167 ns, read-back J/K, no PID check; 512: full 210 ns, register J/K, PID checks. 512-word options (default 0): `CRC5`, `RSTDET` (`RSTT`), `PWR` (`SUSPT`, `WAKEG`, `WAKET`); `SLOTS` | WRMEM only while the bus is active: IN buffer, token keys, BUFKEY | per SETUP/OUT data packet: DATA PID, payload, CRC, token PID + event 1 (OK) / 2 (CRC); event 3 = IN data ACKed; `RSTDET`: 4 reset; `PWR`: 5 suspend, 6 resume, 7 wake-up (one host byte to E1 asks for it) | [usb_hid.py](../host/examples/usb_hid.py) (default build only; not run on hardware) |
| 35 | [usb_sniff.s](spec/programs/usb_sniff.s) | USB LS sniffer (passive) | added after 18 Nov; ISS + RTL | 74 | 1 (E0) | D+ `uio_in[4]`, D− `uio_in[5]` (no pad driven) | `CLK_HZ`, `RSTT`, `ENG`, `ORG`, `SLOTS` | - | packet bytes + event 1 good / 2 bad; 3 keep-alive, 4 reset, 63 LOST | - |
| 36 | [usb_hc.s](spec/programs/usb_hc.s) | USB LS host (one device) | added after 18 Nov; ISS + RTL | 158 + 10 buffer (MEMMAP `USB_BUF`) | 2 (E0 TX, E1 RX) | D+ `uio[4]`, D− `uio[5]` inv | `KAT`, `RSTLEN`, `RSMLEN`, `TMO`, `SLOTS` | WRMEM the buffer, then command byte to E0: 1 IN, 2 SETUP / OUT, 3 reset, 4 suspend, 5 resume | E1: reply bytes + event 1 data ACKed, 2 bad, 3 handshake, 4 timeout; E0: 5 reset done, 6 resume done | - |

**Modes and rates**

| # | Protocol, role | Batch | Modes and options | Tested configurations | Max rate (source) | Words | Engines | Program | Tests | Freeze |
|---|---|---|---|---|---|---|---|---|---|---|
| <a id="cap-10"></a>10 | USB 2.0 low-speed device (HID keyboard demo) | added after 18 Nov | control endpoint 0 + interrupt IN 1; NRZI, stuffing, token check by CRC keys from the RP2350, CRC16 RX/TX, ACK/NAK/STALL, resend until ACK; builds by `MEMWORDS`: 512 words (default, D204: PID checks, SE0 confirm ≥ 21 clk, J/K register) or 128 words for the flop fallback (no PID check, SE0 confirm at 9–10 clk, D+ read-back J/K) | full enumeration + 10 reports with an RP2350 stand-in over the B = 16 link, both builds (I); GET_DESCRIPTOR control transfer in lockstep (R); turnaround at all slot phases; crossover SE0/SE1 and 300 ns edges (I) | 1.5 Mbit/s, fixed by USB LS (R) | 128 / 147 | 2 | [usb_ls.s](spec/programs/usb_ls.s), [design](spec/programs/usb_ls_design.md) | [sw](../sw/tests/test_usb.py), [edges](../sw/tests/test_usb_edges.py), [rtl](../test/test_usb_ls.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-35"></a>35 | USB LS device options (`-D CRC5=1`, `RSTDET=1`, `PWR=1`; 512 words) | added after 18 Nov | token CRC-5 checked on chip (key words = 0x100 + address + endpoint, no CRC on the RP2350); bus reset detected on chip (address-0 keys written, evt 4); suspend after 3 ms idle (evt 5), resume (evt 6), remote wake-up K 10 ms on a host byte (evt 7) | option sets `CRC5`, `RSTDET`, both, `RSTDET PWR`, all: handshakes, data, 300 ns edges with crossover, packets 1 bit after an EOP, enumeration, bound vs ISS; `CRC5`: all single-bit token errors, all 128 addresses, malformed / overlong / dribble-bit tokens, lost EOP; reset thresholds and mid-packet resets; suspend / resume / wake-up with scaled and as-written counts (I); `CRC5`, `RSTDET`, `RSTDET PWR` and all in lockstep (R: USB-F6, F2, F5, F1, scaled suspend counts) | 1.5 Mbit/s (R); turnaround 2.7–3.5 bits (I) | 172–278 | 2 | [usb_ls.s](spec/programs/usb_ls.s), [design](spec/programs/usb_ls_design.md) | [sw](../sw/tests/test_usb_dev.py), [rtl](../test/test_usb_family.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-36"></a>36 | USB LS sniffer (passive, no pad driven) | added after 18 Nov | both directions; every packet's bytes, PID first, then one verdict event (CRC-5 / CRC-16 / handshake length); keep-alive, bus reset and LOST events | random sessions at -1.5 / 0 / +1.5 %, 4 slot phases, two engine placements, 1-bit and 2-bit gaps, bad CRC / length / truncation, 300 ns edges, a captured enumeration replayed (usb_ls + host model) against an independent decoder, 3 Mbaud link keeping up, blocked host (LOST) (I); CLK_HZ 50 MHz (I); USB-F3 lockstep (R) | 1.5 Mbit/s (R) | 74 | 1 | [usb_sniff.s](spec/programs/usb_sniff.s) | [sw](../sw/tests/test_usb_sniff.py), [rtl](../test/test_usb_family.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-37"></a>37 | USB LS host, one directly attached device (reduced scope) | added after 18 Nov | SETUP / OUT / IN transactions from a memory buffer, ACK of good DATA by the chip, NAK / STALL / bad / timeout events, keep-alive after 1 ms idle, bus reset, suspend, resume | independent device model: handshakes, 0–8 byte data both ways, reply delay 2–16 bits, ±1.5 %, 300 ns edges, bad replies, timeouts, keep-alive, reset (10 ms as written), suspend / resume; usb_ls.s (default and all options) enumerated on a second ISS chip (I); USB-F4 lockstep (R, scaled counts) | 1.5 Mbit/s (R); ACK 2.75 bits (I) | 158 + 10 buffer | 2 | [usb_hc.s](spec/programs/usb_hc.s) | [sw](../sw/tests/test_usb_hc.py), [rtl](../test/test_usb_family.py) | **after**; ISS + RTL lockstep; not on hardware |

**Limits**

| # | Limit | Source |
|---|---|---|
| 10 | 128 words: crossover SE0 ≤ 167 ns (8 clk) tolerated, longer ends the packet (host retries); J/K from D+ read back 6 clk before each drive (≤ 417 ns edge delay); no PID check (a corrupted PID → the RP2350 STALLs that request; OUT data lost). 512 words: the full 210 ns, J/K in a register, PID checks. Both: RP2350 sends no RDMEM/RDREG/SYNC while the bus is active; bus reset seen on RP2350 GPIOs; not run on hardware | usb_ls.s header, usb_ls_design.md 9, 12, D200–D202 |
| 35 | 512-word build only; resume has no debounce beyond the input filter; the wake-up byte must come ≥ 2 ms after evt 5 (earlier bytes are dropped) and the remote-wake-up feature bit is the host software's; a packet sent to a suspended device without a resume K is lost; a keep-alive ends suspend without evt 6; on evt 4 the host rewrites the address-0 keys; an SE0 starting before the J of a token to the device is not counted as a reset; host/examples/usb_hid.py supports the default build only; `CRC5=1`: the IN handshake is decided later (≤ 4.6 bits with a 26-clk host SE0), a DATA PID with bit 1 flipped gives evt 2 with no bytes; not usable at 50 MHz | usb_ls.s header, D261–D263 |
| 36 | the PID check nibble and the packet length are not tested on chip (a wrong length can alias to a good verdict); no bit-stuff error flag; a lost EOP gives 0xFF bytes until the next SE0; direction is not on the wire; 0x1B payload bytes double on the host link; 50 MHz run in the ISS only | usb_sniff.s header, D264 |
| 37 | one device, no hub / PRE / SOF; transfers, toggles, retries, the token CRC-5 and reply length checks are the RP2350's; commands closer than 1 ms replace the keep-alive; a root-port reset (50 ms) is five reset commands; attach, detach and remote wake-up are read on the RP2350 pins; one command at a time; a bus that toggles for ever hangs the command (reload); needs 15 kΩ pull-downs and VBUS; 48 MHz only | usb_hc.s header, D265 |

#### Checked against the standard: USB Low Speed

<!-- matrix:4 -->

| Parameter | Options in practice | Cleo |
|---|---|---|
| Bit rate | 1.5 Mbit/s ± 1.5 % | DONE at 48 MHz (32 clk/bit), all roles. 50 MHz (33.3 clk/bit): sniffer only, receive (I); device and host not supported there |
| Roles | Device, host, hub, sniffer | DONE device (usb_ls.s) · DONE sniffer (usb_sniff.s) · DONE host, reduced scope (usb_hc.s: one directly attached device; no hub, PRE or SOF; attach and remote wake-up read by the RP2350) · hub not assessed |
| Line coding | NRZI, bit stuffing after 6 ones, SYNC, EOP (2 bits SE0 + J) | DONE on chip (no stuff-error check: the CRC or key compare catches it) |
| CRC | CRC-5 (tokens), CRC-16 (data) | DONE CRC-16 on chip · DONE CRC-5 checked on chip in the device (`CRC5=1`, 512 words) and the sniffer; the default device build matches CRC-16 keys from the RP2350; the host's token CRC-5 comes from the RP2350 |
| Clock recovery | Resync on every transition | DONE (software, per NRZI edge) |
| Packets | Tokens SETUP/IN/OUT, DATA0/DATA1, ACK/NAK/STALL, PRE (via hub) | DONE all except PRE (the sniffer reports PRE as a packet; the host never sends it) |
| Transfers | Control (EP0) and interrupt only; max packet 8 bytes | DONE both |
| Turnaround | Reply within 6.5 bit times (device), 7.5 (host) | DONE device 2.7–3.2 bit times default build, 2.7–3.5 with the options; host ACK 2.75 (I) |
| Enumeration | Reset, GET_DESCRIPTOR, SET_ADDRESS, SET_CONFIGURATION, class requests | DONE in simulation, descriptors served by the RP2350; usb_hc.s enumerates usb_ls.s on a second chip (I) |
| Bus reset | SE0 ≥ 10 ms | DONE on chip: device `RSTDET=1` (SE0 ≥ 4.8 µs, or `RSTT` 15000 = 10 ms), sniffer evt 4, host sends 10 ms; default device build: RP2350 reads the pins |
| Keep-alive | LS host sends a short EOP every 1 ms | DONE device ignores it, sniffer reports it, host sends it after 1 ms idle |
| Suspend / resume / remote wake-up | 3 ms idle → suspend; K-state resume | DONE device `PWR=1` (evt 5 / 6, 10 ms wake-up K on a host byte); host commands suspend and resume |
| Electrical | 1.5 kΩ pull-up on D−, 75–300 ns edges, SE0 at crossover up to 210 ns | DONE via Pmod; crossover SE0 210 ns (512-word build), 167 ns (128-word build); host: 15 kΩ pull-downs and VBUS on the Pmod |

#### Work list: USB low speed

| # | Family | Item | Status |
|---|---|---|---|
| 4.1 | USB | CRC-5 computed on chip (512-word build) | DONE: usb_ls.s `-D CRC5=1` 206 words, turnaround 2.7–3.4 bits (≤ 4.6 with a 26-clk host SE0); USB-F6 (alone) and F1 (all options) lockstep (D261, D267) |
| 4.2 | USB | Bus reset (SE0 ≥ 10 ms) detected on chip | DONE: usb_ls.s `-D RSTDET=1` 172 words (229 with CRC5): SE0 ≥ 231–233 clk (4.8 µs) writes the address-0 keys, evt 4 (host rewrites them once its queued writes have landed); an SE0 starting before the J of a token to us is not counted; USB-F2, F1 lockstep; the 10 ms count (`RSTT=15000`) ISS only (D262) |
| 4.3 | USB | Suspend / resume + remote wake-up | DONE: usb_ls.s `-D RSTDET=1 -D PWR=1` 221 words (278 with CRC5): suspend after 3 ms, resume on K, wake-up K 10 ms on a host byte ≥ 2 ms after the suspend event; USB-F5, F1 lockstep with scaled counts, the as-written counts ISS only; resume has no debounce; a keep-alive ends suspend without evt 6 (D263) |
| 4.4 | USB | LS sniffer | DONE: usb_sniff.s 74 words, one engine, no pad driven; every packet with a CRC verdict, keep-alive, reset, lost; back-to-back traffic at 16 clk per link bit; USB-F3 lockstep (D264) |
| 4.5 | USB | LS host | DONE, reduced scope: usb_hc.s 158 words + 10-word buffer, two engines: SETUP / OUT / IN with auto-ACK, timeout, keep-alive, reset, suspend, resume; USB-F4 lockstep against a device model; usb_ls.s enumerated on a second ISS chip. Not covered: hub, PRE, SOF, transfers and toggles (RP2350), token CRC-5 (RP2350), reply length checks (RP2350), attach and remote-wake detection (RP2350 pins) (D265, D267) |
| 12.7 | High speed | USB full speed feasibility probe | RTL: not built. Probe in the ISS (sw/tests/test_f12_usbfs.py), 4 clk per bit at 48 MHz, 4.17 at 50 MHz: replaying host-encoded levels works (1 instruction per bit; at 50 MHz the edges move by more than 15 ns peak to peak, against a source jitter of a few ns); NRZI and bit stuffing decided on the chip need 14 clk per bit; sample + NRZI + destuff without CRC, EOP or PID needs 5 clk per bit; 12 Mbit/s is 1.5 MB/s, more than the host link carries. USB 2.0 jitter and turnaround figures from memory, not re-read |

<a id="fam-eth"></a>

### 3.6 10BASE-T Ethernet, MDIO, MII

In the brief: as a stretch goal. Diagram: [ethernet_10baset](../diagrams/03_protocols/ethernet_10baset.light.svg) · [eth_tx](../diagrams/03_protocols/eth_tx.light.svg) · [eth_rx](../diagrams/03_protocols/eth_rx.light.svg) · [mdio_ctrl](../diagrams/03_protocols/mdio_ctrl.light.svg). Wiring: [eth](WIRING.md#wire-eth), [mii](WIRING.md#wire-mii), [mdio](WIRING.md#wire-mdio). Signals and waveforms: [WAVEFORMS](WAVEFORMS.md#3-signals-per-protocol).

**Programs, demos and tests**

| Protocol | Role | Program | Host example | Tests (ISS / RTL / GL) | Sigrok decoder |
|---|---|---|---|---|---|
| 10BASE-T TX (Manchester from the hardware feeder) | peer (TX) | [eth_tx.s](spec/programs/eth_tx.s#L3) | [eth_arp.py](../host/examples/eth_arp.py) (ISS only) | ISS: [test_eth_arp.py](../sw/tests/test_eth_arp.py#L52), [test_eth_tx.py](../sw/tests/test_eth_tx.py#L66), [test_f12_eth.py](../sw/tests/test_f12_eth.py#L69), +1 more<br>RTL: [test_eth.py](../test/test_eth.py#L231), [test_eth_rx.py](../test/test_eth_rx.py#L195)<br>GL: 2 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L33)) | none ([not covered](VERIFICATION.md#not-covered)) |
| 10BASE-T RX (hardware block, not a program) | peer (RX) | none: RTL block [jspe_eth_rx.v](../src/jspe_eth_rx.v) | [eth_arp.py](../host/examples/eth_arp.py) (ISS only) | ISS: [test_eth_rx_host.py](../sw/tests/test_eth_rx_host.py), [test_eth_rx_iss.py](../sw/tests/test_eth_rx_iss.py), [test_eth_rx_model.py](../sw/tests/test_eth_rx_model.py)<br>RTL: [test_eth_rx.py](../test/test_eth_rx.py#L120)<br>GL: 5 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L39)) | none |
| 10BASE-T link pulses NLP / FLP | peer (TX) | [lp_tx.s](spec/programs/lp_tx.s#L1) | none (library only: [eth.py](../host/eth.py)) | ISS: [test_lp.py](../sw/tests/test_lp.py#L44), [test_eth_probe.py](../sw/tests/test_eth_probe.py#L126)<br>RTL: [test_eth.py](../test/test_eth.py#L107)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L37)) | none ([not covered](VERIFICATION.md#not-covered)) |
| 10BASE-T link integrity, FLP decode | peer (RX) | [lp_rx.s](spec/programs/lp_rx.s#L2) | none (library only: [eth.py](../host/eth.py)) | ISS: [test_lp.py](../sw/tests/test_lp.py#L120), [test_eth_probe.py](../sw/tests/test_eth_probe.py#L126)<br>RTL: [test_eth.py](../test/test_eth.py#L107), [test_eth_rx.py](../test/test_eth_rx.py#L181)<br>GL: 2 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L37)) | none ([not covered](VERIFICATION.md#not-covered)) |
| MII 10 Mb/s TX to a PHY chip | controller (MAC) | [mii_tx.s](spec/programs/mii_tx.s#L4) | none (library only: [eth.py](../host/eth.py)) | ISS: [test_eth.py](../sw/tests/test_eth.py#L137), [test_f12_eth.py](../sw/tests/test_f12_eth.py#L81)<br>RTL: [test_eth.py](../test/test_eth.py#L166), [test_f12.py](../test/test_f12.py#L113)<br>GL: 2 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L38)) | none ([not covered](VERIFICATION.md#not-covered)) |
| CRC-32 (IEEE 802.3 FCS) on the shared LFSR | helper (no wire) | [crc32.s](spec/programs/crc32.s#L2) | none (library only: [eth.py](../host/eth.py)) | ISS: [test_crc32.py](../sw/tests/test_crc32.py#L25), [test_eth_probe.py](../sw/tests/test_eth_probe.py#L126)<br>RTL: [test_eth.py](../test/test_eth.py#L107)<br>GL: 2 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L33)) | none (no wire signal) |
| MDIO clause 22 + 45 | controller (station) | [mdio_ctrl.s](spec/programs/mdio_ctrl.s#L2) | none (library only: [eth.py](../host/eth.py)) | ISS: [test_mdio.py](../sw/tests/test_mdio.py#L83), [test_eth_probe.py](../sw/tests/test_eth_probe.py#L126)<br>RTL: [test_eth.py](../test/test_eth.py#L62)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L36)) | mdio ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| MDIO PHY / MMD emulator | target (PHY) | [mdio_phy.s](spec/programs/mdio_phy.s#L3) | none (library only: [eth.py](../host/eth.py)) | ISS: [test_mdio.py](../sw/tests/test_mdio.py#L245)<br>RTL: [test_eth.py](../test/test_eth.py#L62)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L36)) | mdio ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| Gratuitous ARP and UDP TX (eth_tx or mii_tx + host) | peer (TX) | uses [eth_tx.s](spec/programs/eth_tx.s) or [mii_tx.s](spec/programs/mii_tx.s) | [eth_arp.py](../host/examples/eth_arp.py): one ARP request with eth_tx (ISS only); UDP and MII: library only, [f12_layers.py](../host/f12_layers.py) | ISS: [test_f12_eth.py](../sw/tests/test_f12_eth.py#L69), [test_eth_arp.py](../sw/tests/test_eth_arp.py#L52)<br>RTL: [test_f12.py](../test/test_f12.py#L113) (MII)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L84)) | none ([not covered](VERIFICATION.md#not-covered)) |

**Using the programs**

| # | File | Protocol, role | Batch | Words | Engines (default) | Pads (default) | `-D` options | Host → chip | Chip → host, events | Host example |
|---|---|---|---|---|---|---|---|---|---|---|
| 29 | [lp_tx.s](spec/programs/lp_tx.s) ([design](spec/programs/eth_design.md)) | 10BASE-T link pulses TX (NLP / FLP) | added after 18 Nov; ISS + RTL | 28 | 1 (E0) | TXP `uio[0]`, TXN `uio[1]` (held 0) | `CLK_HZ`, `TP`, `PW`, `NTICK`, `ENG`, `ORG` | 0x00 NLP, 0x01 + code word FLP, 0x02 silence (per period) | - | [host/eth.py](../host/eth.py) `lp_cmd`, `Autoneg` |
| 30 | [lp_rx.s](spec/programs/lp_rx.s) | 10BASE-T link pulses RX (link integrity, FLP decode) | added after 18 Nov; ISS + RTL | 57 | 1 (E1) | RXD `uio_in[2]`, LED `uio[3]` | `CLK_HZ`, `PRE`, `LOSS`, `TMIN`, `TH`, `TEND`, `LC`, `ENG`, `ORG` | - | evt 1 UP, 2 DOWN, 3 FLP + 2 bytes, 4 BAD | [host/eth.py](../host/eth.py) `rx_parse`, `Autoneg` |
| 31 | [crc32.s](spec/programs/crc32.s) | CRC-32 (802.3 FCS) on the shared LFSR | added after 18 Nov; ISS + RTL | 19 | 1 (E0) | none (padless p3) | `ENG`, `ORG` | length (2 bytes) + bytes | CRC-32, 4 bytes low first | [host/eth.py](../host/eth.py) `crc_cmd`, `crc_value` |
| 32 | [mdio_ctrl.s](spec/programs/mdio_ctrl.s) | MDIO station, clause 22 / 45 | added after 18 Nov; ISS + RTL | 48 | 1 (E0) | MDC `uio[4]`, MDIO `uio[5]` (pull-up) | `BIT`, `SMP`, `ENG`, `ORG` | header 2 bytes (+ 2 data bytes for writes) | read data 2 bytes, evt 1 NOPHY before it | [host/eth.py](../host/eth.py) `c22_read`, `c22_write`, `c45_*`, `mdio_parse` |
| 33 | [mdio_phy.s](spec/programs/mdio_phy.s) | MDIO PHY / MMD emulator | added after 18 Nov; ISS + RTL | 45 (`C45=1`: 66) + 33 box (MEMMAP `MDIO_BOX`) | 1 (E0) | MDC `uio_in[4]`, MDIO `uio[5]` (`PINS2=1`: `uio_in[6]`, `uio[7]`) | `ADDR`, `C45`, `NPRE`, `PINS2`, `ENG`, `ORG` | box words by WRMEM | writes: type, data low, high; C45 reads: type | [host/eth.py](../host/eth.py) `PhyRegs` |
| 34 | [mii_tx.s](spec/programs/mii_tx.s) | MII 10 Mb/s transmit | added after 18 Nov; ISS + RTL | 44 + 2 x NW (NW 18: 80) | 2 (E0, E1; `.slots` E0,E1,E0,E1) | TX_CLK `uio_in[7]`, TXD0..3 `uio[0..3]`, TX_EN `uio[6]` | `NW`, `ENGA`, `ENGB`, `ORG` | WRMEM bufa / bufb, then 2 bytes to ENGB and ENGA | evt SENT | [host/eth.py](../host/eth.py) `mii_frame`, `mii_words`, `mii_load` |
| 98 | eth_tx.s or mii_tx.s + host layer ([design note](spec/programs/f12_design.md)) | Gratuitous ARP, UDP transmit | added after 18 Nov; ISS + RTL lockstep; not on hardware | as the TX program | as the TX program | as the TX program | - | frame from `arp_announce` / `udp_frame` | as the TX program | [f12_layers.py](../host/f12_layers.py) |
| 99 | [eth_tx.s](spec/programs/eth_tx.s) ([design](spec/eth_rtl_design.md)) | 10BASE-T transmit (Manchester from the memory feeder, link pulses between frames) | added after 18 Nov; ISS + RTL lockstep; not on hardware | 18 (31 at 40 MHz) + frame buffer | 1 (E0) | TXP `uio[0]`, TXN `uio[1]` (`inv`); both released when idle | `CLK_HZ` 20000000 or 40000000, `NTICK`, `FBUF`, `FBUF_N`, `ENG`, `ORG` | no stream: frame by WRMEM at `FBUF`, then `FADDR`, `FLEN`, `FEED` | none (done = feeder flag) | [eth_arp.py](../host/examples/eth_arp.py) (ISS only), [eth.py](../host/eth.py) `etx_send` |

**Modes and rates**

| # | Protocol, role | Batch | Modes and options | Tested configurations | Max rate (source) | Words | Engines | Program | Tests | Freeze |
|---|---|---|---|---|---|---|---|---|---|---|
| <a id="cap-29"></a>29 | 10BASE-T link pulses, transmit (NLP / FLP) | added after 18 Nov | NLP every period (16 ms), FLP bursts with a link code word (17 clock + 16 data positions, 62.5 µs apart, D0 first), silence (link loss / autoneg restart); pulse width exact (tick / tock) | independent pulse and FLP-word decoders: TP 100–400 clk, PW 2–9, NTICK 36–64, the as-written rate (TP 3125, PW 5), modes switched between periods, split command, 4 slot phases (I); FLP word + NLPs into lp_rx in ETH-R2 lockstep (R) | TP ≥ 100 clk, PW 2..TP / 2 (B) | 28 | 1 | [lp_tx.s](spec/programs/lp_tx.s), [design](spec/programs/eth_design.md) | [sw](../sw/tests/test_lp.py), [rtl](../test/test_eth.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-30"></a>30 | 10BASE-T link pulses, receive (link integrity, FLP decode) | added after 18 Nov | link up after LC (3) NLPs spaced TMIN..LOSS (4–100 ms), link fail after LOSS silence, LED; FLP bursts → evt FLP + code word; evt BAD for other pulse groups; ringing < 1 timer step ignored; autonegotiation arbitration on the host (host/eth.py `Autoneg`) | independent pulse-train model: NLP up / down, early NLP, FLP words with ±9-clk jitter, bad groups, ringing, as-written rate (PRE 2), loop-back autoneg to 10FD (I); lp_tx → lp_rx link up + FLP word in ETH-R2 lockstep (R) | pulses ≥ 0.6 TP apart in a burst (I) | 57 | 1 | [lp_rx.s](spec/programs/lp_rx.s) | [sw](../sw/tests/test_lp.py), [rtl](../test/test_eth.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-31"></a>31 | CRC-32 (IEEE 802.3 FCS) on the shared LFSR | added after 18 Nov | host length + bytes → CRC-32 (= zlib.crc32, FCS bytes in wire order); check mode: frame + FCS gives the residue 0x2144DF1C | vs zlib: empty, 1, 9 (check value 0xCBF43926), 256, random and 0xFF messages, 4 slot phases, engines 0 and 3, back to back, Ethernet frame FCS + residue + corrupted FCS, another engine writing the LFSR (wrong CRC: negative), full reply FIFO holds the loop (I); three messages in ETH-R2 lockstep (R) | 20 clk/byte = 2.5 MB/s, 14 solo (I); the host link is slower | 19 | 1 | [crc32.s](spec/programs/crc32.s) | [sw](../sw/tests/test_crc32.py), [rtl](../test/test_eth.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-32"></a>32 | MDIO station (management controller), clause 22 + 45 | added after 18 Nov | C22 read / write, C45 address / write / read / read-increment; preamble or none; evt NOPHY when the second TA bit is not 0; frame encoders on the host (host/eth.py) | independent PHY model (C22 registers, C45 MMDs, address match, preamble need): BIT 6 / 8 / 20 / 50, engines 0 / 1 / 3, 4 slot phases, bits on the wire = 802.3 frame, wrong address (NOPHY, 0xFFFF), preamble suppression vs strict PHY, two PHYs on one bus, answer window BIT − 4.5 ok / BIT − 1.8 late, MDC low / high times (I); with mdio_phy in ETH-R1 lockstep (R) | MDC 2.5 MHz as written, 8.3 MHz (BIT 6, I) | 48 | 1 | [mdio_ctrl.s](spec/programs/mdio_ctrl.s), [design](spec/programs/eth_design.md) | [sw](../sw/tests/test_mdio.py), [rtl](../test/test_eth.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-33"></a>33 | MDIO PHY / MMD emulator, clause 22 (+ 45 with `C45=1`) | added after 18 Nov | answers PHYAD = `ADDR`: C22 reads from a 32-register box, writes stored + pushed for the host's register semantics (host/eth.py `PhyRegs`: read-only, self-clearing reset); C45 address / write pushed, reads from box word 32 refreshed by the host; other addresses and invalid frames silent | independent station model: MDC periods 20–200 clk, addresses 0 / 1 / 31, 4 slot phases, C22 + C45 sessions, host serving 300 / 2000 clk late, wrong address / C45 off / OP 00 silent, ST 11 aliasing measured, C45 refill bound both sides, DEVAD mismatch, bad TA and short preamble ignored, lockstep with mdio_ctrl in the ISS (I); ETH-R1 lockstep (R) | MDC ≤ 2.5 MHz with `C45=1`, ≤ 3.1 MHz C22 only, station sampling before each rise (I) | 45 / 66 + 33 box | 1 | [mdio_phy.s](spec/programs/mdio_phy.s), [design](spec/programs/eth_design.md) | [sw](../sw/tests/test_mdio.py), [rtl](../test/test_eth.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-34"></a>34 | MII 10 Mb/s transmit (MAC side, to a PHY chip) | added after 18 Nov | frame bytes (preamble + SFD + data + FCS, host/eth.py `mii_frame`) from two memory tables, nibbles on the PHY's TX_CLK, TX_EN; any length up to 4 x NW bytes; evt SENT | PHY model sampling at TX_CLK rises with setup / idle checks: periods 16-40 clk (12 fails), duty 35-65 %, ±1 clk jitter, 4 slot phases, lengths with k = 2, 4, 6, 8 nibbles in the last word, engines 0/1 and 2/3, start bytes at 72 offsets and skewed ±200 clk, reload mid-frame without rst_n, every guarded step vs the bound (I); ETH-R3 lockstep, 3 frames, both byte orders, pads driven (R) | TX_CLK 2.5 MHz (period ≥ 16 clk by the bound and measured with the host gap, ≥ 18 clk without it, I) | 44 + 2 x NW | 2 | [mii_tx.s](spec/programs/mii_tx.s), [design](spec/programs/eth_design.md) | [sw](../sw/tests/test_eth.py), [rtl](../test/test_eth.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-98"></a>98 | Ethernet gratuitous ARP and UDP transmit (eth_tx.s or mii_tx.s + host layer) | added after 18 Nov | frame built on the host; transmit only | ARP + 18-byte datagram on MII (R); 10BASE-T up to 754 payload bytes, MII 300 bytes (I) | the rate of the TX path used | as the TX program | as the TX program | [eth_tx.s](spec/programs/eth_tx.s), [mii_tx.s](spec/programs/mii_tx.s) | [test_f12.py](../test/test_f12.py) Z6; [test_f12_eth.py](../sw/tests/test_f12_eth.py), [f12_layers.py](../host/f12_layers.py) | no RTL change |

**Limits**

| # | Limit | Source |
|---|---|---|
| 29 | one command per period (taken at the period start); pulse shape and line driver on the Pmod; TP and PW in whole clocks | lp_tx.s header |
| 30 | resolution one timer step (5.12 µs as written); FLP bursts never bring the link up (the host decides); a too-early NLP restarts the count; no polarity detection | lp_rx.s header |
| 31 | needs the shared LFSR alone (not with can.s or the usb_*.s programs); messages ≤ 65535 bytes; the host link (~0.3 MB/s) limits the rate | crc32.s header, D241 |
| 32 | read data must be driven ≤ BIT − 4.5 clk after the rise at the chip pin; between words MDC stays high longer (the clock restarts per word); one frame in flight | mdio_ctrl.s header, D242 |
| 33 | needs the full 32-bit preamble (no preamble suppression); invalid ST 1x frames are not rejected and can alias 1-3 bits late (then MDIO is driven up to 3 bits into the next preamble); one instance per chip (one box); the host refills the C45 word < 45.5 MDC periods + gap after the push (18.2 µs at 2.5 MHz back to back); one C45 word for all MMDs: a read must follow a frame of the same DEVAD; C22 reads are not reported, so latched status bits are not emulated; 3.1 MHz C22 rate ISS only; a full reply FIFO delays the hunt | mdio_phy.s header, D243, D246 |
| 34 | TX only (no MII RX, no collision handling: full duplex); owns the slot map (slots ENGA, ENGB, ENGA, ENGB: the other two engines get no slots); frames from memory only (NW 18 = 72 bytes; at most ~756 bytes below MEM_DATA; a 1518-byte frame does not fit); the host waits for SENT, then the 9.6 µs gap (start bytes queued earlier need TX_CLK ≥ 18 clk, else OVR); signal flags G0, G1; a pull-down on TX_EN (undriven while an image loads) | mii_tx.s header, D244, D245 |
| 98 | no receive, no ARP replies, no IP stack; no PHY connected | f12_design.md |

#### Checked against the standard: 10BASE-T Ethernet

<!-- matrix:5 -->

| Parameter | Options in practice | Cleo |
|---|---|---|
| Line rate | 10 Mbit/s Manchester (50 ns half-bits) | DONE in simulation, at clk = 40 MHz only (not the 50 MHz default): TX eth_tx.s (31 words) through `jspe_feed`, 2 clk per half-bit; RX `jspe_eth_rx`, 8 samples per bit; RTL = ISS every clock, TX → RX in loop mode (R, test_eth_rx.py). Not on silicon; the analog Pmod is unbuilt. Software Manchester alone stays at TX 2.27 / RX 2.78 Mbit/s |
| Link integrity | Normal link pulses: 100 ns every 16 ± 8 ms | DONE: lp_tx.s NLP every 16 ms (100 ns); lp_rx.s link up after 3 NLPs spaced 4–100 ms, link fail after 100 ms silence, LED; TX → RX loop-back in lockstep (R, ETH-R2) |
| Auto-negotiation | Fast link pulse bursts advertising half/full duplex | DONE: lp_tx.s FLP bursts (17 clock + 16 data positions), lp_rx.s decodes the code word (evt FLP), arbitration / ACK / priority resolution on the host (host/eth.py `Autoneg`, I); FLP word in lockstep (R, ETH-R2) |
| Frame format | Preamble, SFD, MACs, EtherType, 46–1500 B payload, CRC-32 FCS | PART: DONE preamble, SFD and FCS in eth_tx.s from a frame the host writes to memory (46 B minimum to the buffer size, about 800 B; 1518 B does not fit memory), checked by a separate parser; RX `jspe_eth_rx` finds SFD and checks CRC-32 (residue 0xDEBB20E3) into a slot ring (the ARP image keeps 126 B per slot, longer frames set TRUNC); no MAC filter (host or program); R (RX7) and I |
| CRC-32 | Generator/checker | DONE: crc32.s on the shared LFSR, = zlib.crc32, check mode by the 0x2144DF1C residue; values R (ETH-R2), rate 20 clk/byte = 2.5 MB/s I |
| End of frame, inter-frame gap | TP_IDL, 96 bit times | PART: DONE TX TP_IDL ≥ 250 ns by construction (eth_tx.s; 400–450 ns measured at 20 MHz), gap ≥ 9.6 µs; RX takes frames 96 bit times apart; the 9.6 µs minimum is checked at the receiver, TX gap in the ISS only; R (RX7) and I |
| Duplex | Half (CSMA/CD) or full | PART: no CSMA/CD: no collision detect, no back-off, no jam, so half duplex is not met; separate TX and RX pairs work as full duplex, advertised in the lp_tx.s FLP word (unverified against a real partner); the host retries |
| Receiver | Squelch, polarity, clock recovery, ±100 ppm | PART: DONE squelch (16 alternating mid-bit edges), DPLL clock recovery (peak edge displacement 12 ns at ±100 ppm, ±2000 ppm with 8 ns jitter), noise gives no frame, ring drop and order; I and R (RX7, ARP over TAP, run 49590575074); no polarity detection or swap, no analog squelch or levels (Pmod comparator unbuilt) |
| PHY-chip routes | MII (4-bit, 2.5 MHz) or RMII (2-bit at 50 MHz ref) | PART: MII 10 Mb/s TX DONE (mii_tx.s, 2 engines, frames from memory up to the buffer size, ETH-R3 lockstep; D245); MII RX not built; RMII-10 not built: data path works in the ISS on 2 engines (slots 0,1,0,1, external start pin) but the chip clock must be the PHY's REF_CLK with 4 / 2 ns setup / hold (hardware only); 1518-byte frames do not fit memory and the host link cannot stream them (D244) |
| Management | MDIO Clause 22/45 | DONE: station mdio_ctrl.s (C22 + C45 frames, NOPHY, preamble optional; MDC 2.5 MHz as written, 8.3 MHz max, I) and PHY emulator mdio_phy.s (32-register box + C45 MMD via the host, MDC ≤ 2.5 MHz with C45, I; host refills the C45 word < 45.5 MDC periods after the push; latched status bits not emulated); station ↔ emulator in lockstep (R, ETH-R1) |
| Electrical | Differential through a transformer | Pmod (external driver and comparator) |

#### Work list: 10BASE-T Ethernet, MDIO, MII

| # | Family | Item | Status |
|---|---|---|---|
| 3.1 | Ethernet | 10BASE-T normal link pulses | DONE: lp_tx.s 28 words (NLP 100 ns / 16 ms), lp_rx.s 57 words (link up / fail, LED); ETH-R2 loop-back lockstep (scaled constants, link up, FLP word); link fail, silence and the as-written prescaler I only |
| 3.2 | Ethernet | FLP auto-negotiation burst | DONE: lp_tx.s FLP code word bursts, lp_rx.s decode; FLP send/decode in simulation; arbitration only on the host (host/eth.py, loop-back to 10FD, I), never against a real PHY; FLP word in ETH-R2 lockstep |
| 3.3 | Ethernet | CRC-32 on the LFSR at program rate | DONE: crc32.s 19 words, vs zlib incl. residue check and LFSR contention; values in ETH-R2 lockstep (R), rate 20 clk/byte (14 solo) I (D241) |
| 3.4 | Ethernet | MDIO Clause 22/45 controller | DONE: mdio_ctrl.s 48 words, MDC 2.5 MHz as written, ≤ 8.3 MHz; vs MdioPhy model; ETH-R1 lockstep (D242) |
| 3.5 | Ethernet | MDIO PHY emulator | DONE: mdio_phy.s 45 words (C45 = 1: 66) + 33 box, MDC ≤ 2.5 MHz (C45, R at BIT 20) / 3.1 MHz (C22, I); vs MdioStation model + host PhyRegs; ETH-R1 lockstep with mdio_ctrl (D243); limits measured: invalid ST 1x frames alias, C45 refill < 45.5 MDC periods, one C45 word for all MMDs (D246) |
| 3.6 | Ethernet | RMII-10 / MII TX feasibility probe | PART (measured, D244, D245): MII 10 Mb/s TX DONE: mii_tx.s 44 words + 2 x NW buffer on 2 engines (slots A,B,A,B), TX_CLK 2.5 MHz (≥ 16 clk period by the bound and measured, with the host's inter-frame gap), frames up to 4 x NW bytes from memory, ETH-R3 lockstep; RMII-10 reclassified NO for this run: 2-engine data path works in the ISS (dibits 10 clk, skew 0, slots 0,1,0,1 + external start) but needs the chip clock = REF_CLK with 4 / 2 ns at the PHY (hardware only); one engine: TXD1 1 clk after TXD0; 1518-byte frames: 763 words > 512, host link < 1.25 MB/s |
| 12.6 | Ethernet | Gratuitous ARP and UDP datagram transmit (host layer) | DONE: host layer only (`arp_announce`, `udp_frame` in host/f12_layers.py) over eth_tx.s (10BASE-T, up to 754 UDP payload bytes) and mii_tx.s (frame size set by `NW`); frames checked by a separate parser (FCS, IPv4 and UDP checksums); lockstep Z6 (mii_tx.s). Transmit only. RFC 826 / 5227 / 791 / 768 from memory, not re-read. VERIFY (ISS only): the 10BASE-T path |

<a id="fam-can"></a>

### 3.7 CAN

In the brief: no. Diagram: [can](../diagrams/03_protocols/can.light.svg). Wiring: [can_bench](WIRING.md#wire-can_bench), [can](WIRING.md#wire-can). Signals and waveforms: [WAVEFORMS](WAVEFORMS.md#3-signals-per-protocol).

**Programs, demos and tests**

| Protocol | Role | Program | Host example | Tests (ISS / RTL / GL) | Sigrok decoder |
|---|---|---|---|---|---|
| CAN 2.0A (legacy bench demo, superseded by can2b) | peer (node) | [can.s](spec/programs/can.s#L2) | [can.py](../host/examples/can.py) (ISS only); scenario [can_uart.yaml](../scenarios/can_uart.yaml) | ISS: [test_can.py](../sw/tests/test_can.py#L76), [test_concurrent.py](../sw/tests/test_concurrent.py#L59), [test_ei1.py](../sw/tests/test_ei1.py#L23), +2 more<br>RTL: [test_can.py](../test/test_can.py#L84), [test_concurrent.py](../test/test_concurrent.py#L46)<br>GL: 5 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L15)) | can ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| CAN 2.0A/B (29-bit, overload frames, SJW / triple sampling) | peer (node) | [can2b.s](spec/programs/can2b.s#L3) | [can.py](../host/examples/can.py) with a can2b image, 11-bit frames (ISS only) | ISS: [test_can2b.py](../sw/tests/test_can2b.py#L111), [test_f11_can.py](../sw/tests/test_f11_can.py#L30)<br>RTL: [test_can_family.py](../test/test_can_family.py#L150)<br>GL: 11 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L19)) | can ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check), 1 fail F8 is the FD monitor case) |
| CAN listen-only and CAN FD monitor (can2b LISTEN=1, FD=1) | monitor | option of [can2b.s](spec/programs/can2b.s#L8) | none (library only: [canfd.py](../host/canfd.py)) | ISS: [test_can2b.py](../sw/tests/test_can2b.py#L946)<br>RTL: [test_can_family.py](../test/test_can_family.py#L276)<br>GL: 3 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L24)) | can ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check), 1 fail F8: 2-bit FD ACK slot) |

**Using the programs**

| # | File | Protocol, role | Batch | Words | Engines (default) | Pads (default) | `-D` options | Host → chip | Chip → host, events | Host example |
|---|---|---|---|---|---|---|---|---|---|---|
| 9 | [can.s](spec/programs/can.s) ([design note](spec/programs/can_design.md)) | CAN 2.0A node | 3 | 128 | 2 (E_RX, E_TX) | bus `uio[4]` od | `BIT`, `ORG_TX`, `ORG_RX` (`-D ORG_TX=0 -D ORG_RX=62` on the flop build) | frames to send | received frames as bytes + event (1 = frame OK, others = errors; see header) | [can.py](../host/examples/can.py) (ISS only) |
| 37 | [can2b.s](spec/programs/can2b.s) ([design note](spec/programs/can_design.md)) | CAN 2.0A/B node, listen-only, FD monitor | added after 18 Nov; ISS + RTL | node 215–294, listen-only 106–185, FD monitor 186–226 | 2 (E0 TX, E1 RX); 1 with `LISTEN=1` | bus `uio[4]` od (no pad with `LISTEN=1`); `XCVR=1`: TXD `uio[4\|7]` push-pull, RXD `ui_in[6]` | `BIT`, `SPP`, `SJW`, `TRIPLE`, `LISTEN`, `FD`, `SLOTS`, `NOMAP`, `ENG_TX`, `ENG_RX`, `ORG_TX`, `ORG_RX`, `XCVR`, `TXPAD`, `RXPIN` | frames to send (29 bit: NB \| 0x80) | header (3 or 6 bytes) + data + event: 1 good, 2 CRC, 3 stuff, 4 form, 5 overload, 6 FD, 7 FD with BRS; TX events as can.s | [can.py](../host/examples/can.py) (ISS only), [canfd.py](../host/canfd.py) (FD check) |

**Modes and rates**

| # | Protocol, role | Batch | Modes and options | Tested configurations | Max rate (source) | Words | Engines | Program | Tests | Freeze |
|---|---|---|---|---|---|---|---|---|---|---|
| <a id="cap-9"></a>9 | CAN 2.0A node (can.s): **legacy bench demo, superseded by can2b.s** (rows 38, 39); 3 known bugs, not fixed (128-word image full): a second receiver's early ACK makes this node's ACK destroy the frame (limit 9); loop delay > 3 clk fails every own frame, so no transceiver (limit 10); an own dominant bit read recessive is reported as arbitration lost and a late TX byte can leave the host stream one byte out (limit 11) | 3 not designed in | 11-bit ID, data and remote frames, arbitration, bit stuffing, CRC-15 on the shared LFSR, ACK, error flags; fault confinement left to the host | 500 kbit/s chip TX, chip RX, arbitration, errors vs an independent node model (R, G); 500 and 125 kbit/s at ±1 % between nodes, glitches, SOF race (I) | 500 kbit/s (R); limit 625 kbit/s (B) | 128 (RX 66 + TX 62) | 2 | [can.s](spec/programs/can.s), [design](spec/programs/can_design.md) | [sw](../sw/tests/test_can.py), [rtl](../test/test_can.py) | **after** |
| <a id="cap-38"></a>38 | CAN 2.0A/B node (can2b.s): 29-bit, delimiter / EOF checks, overload, options SJW and triple sampling | added after 18 Nov | 11- and 29-bit data and remote frames, mixed arbitration, ACK delimiter and EOF form errors, sent / OK only for a good frame, overload frames; `SJW` receiver resynchronisation; `TRIPLE` majority sampling; `SLOTS=0` default slot map; `XCVR=1` separate TXD / RXD pads for a bus transceiver | ISO 11898-1 node model: frames and arbitration (11 identifier pairs), every delimiter, EOF and error-delimiter position, intermission bits 1 to 3, missing ACK, a second receiver with an early ACK, loop delay, late host bytes, phase steps against the model's sample clock, glitches and pulses, clock offsets, next to UART TX + RX (I); transceiver-pin build behind a delayed transceiver model, chip to chip (I); CAN-F1, F2, F3, F5, F7, F9, F10, F11 lockstep (R) | 1 Mbit/s node without transceiver (R); SJW 781, TRIPLE 704, both 625 kbit/s, default map 746 kbit/s (I); 500 kbit/s with a loop delay up to 18 clk (R) | 215–294 | 2 | [can2b.s](spec/programs/can2b.s), [design](spec/programs/can_design.md) | [sw](../sw/tests/test_can2b.py), [rtl](../test/test_can_family.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-39"></a>39 | CAN listen-only and CAN FD monitor (can2b.s `LISTEN=1`, `FD=1`) | added after 18 Nov | never drives (no pad); classic 11 / 29 bit with CRC on chip; `FD=1`: FD frames without bit-rate switching, 0–64 bytes, fixed stuff bits on chip, stuff count + CRC-17 / 21 on the RP2350 (host/canfd.py) | errors without a flag, FD every length both identifier sizes, 1 and 2 ACK bits, CRC / stuff count / stuff-bit faults, recessive reserved bit, BRS with a real faster data phase, mixed with classic, ±0.3 %, beside UART TX + RX (I); CAN-F4, F6, F8 lockstep (R) | 1 Mbit/s (R; FD 1 Mbit/s I, FD on the RTL at 500 kbit/s) | 106–226 | 1 | [can2b.s](spec/programs/can2b.s), [canfd.py](../host/canfd.py) | [sw](../sw/tests/test_can2b.py), [rtl](../test/test_can_family.py) | **after**; ISS + RTL lockstep; not on hardware |

**Limits**

| # | Limit | Source |
|---|---|---|
| 9 | 128 words: on the shipped 512-word SRAM build it runs next to UART TX + RX (measured, row "all"); on the flop fallback it fills the memory and runs alone; ACK delimiter and EOF unchecked; 29-bit frames error-flagged (rows 38, 39: can2b.s covers these); resync is a hard re-time on every recessive→dominant edge (an 8-clk glitch 28–72 clk into a recessive bit drops that bit → CRC error, retry); TEC/REC/bus-off on the host; host must read ≥ 1 byte per 8 CAN bits; **one other receiver only** (a second receiver's ACK ≥ 2 clk early makes this node's ACK destroy the frame, reported OK here); **loop delay ≤ 3 clk, so no transceiver**; own dominant bit read recessive in arbitration = "lost"; a late TX byte can leave the host stream one byte out (can.s limits 9–11, found 2026-11-30; not fixed, the 128-word image is full); rows 38, 39 (can2b.s) fix these on a bench bus; a transceiver bus also needs separate TXD / RXD pads in the program (not written) | can.s header, D102–D105 |
| 9 | `FAULTS = 1`: 512-word build only (150 + 1 words); rates unchanged; the chip's own RX reports a CRC-faulted frame as OK because RX and TX share the LFSR state (D211): detection is by the partner node | can.s header, D211 |
| 38 | 512-word build; `SLOTS=1` (needed for 1 Mbit/s) gives the other engines no memory; owns the shared LFSR and flags G0..G4 (SJW build without TRIPLE or `SLOTS=0`: also G5); loop delay TXD → bus → RXD ≤ 3 clk at BIT 50, 12 at BIT 80, 18 at BIT 100 (default map 12), so a 250 ns transceiver needs about BIT 90; the transmitter never resynchronises (29-bit arbitration clean to 0.8 % offset) and checks its bits with one read; SJW: no resynchronisation in CRC delimiter..EOF bit 6 or close before the sample point, early edges measured up to 5 clk short (7 with TRIPLE; a first early edge on a field start of the plain SJW build waits for the next edge, D521), BIT up to about 700; TRIPLE votes data and stuff bits only; ACK leaves the pad 10–14 clk after the bit edge; a queued frame does not join an arbitration that starts in intermission bit 3 and may itself start up to 24 clk early; the host queues whole frames (a late byte gives the frame up, the rest is dropped); not FD tolerant; fault confinement on the host; reference model not checked against the standard text; `XCVR=1`: transceiver and a TXD pull-up are external, a stopped image keeps the last TXD level (reload or reset) | can2b.s header, D268–D273, D409 |
| 39 | no ACK (another node must acknowledge); owns the shared LFSR and flags G0..G4 (`SJW` without `TRIPLE`, `FD` or `SLOTS=0`: also G5); FD: no bit-rate switching (event 7, the frame is skipped), CRC and stuff count only checked by the host, RRS of an 11-bit frame assumed dominant, not with TRIPLE; classic and FD frames share one stream, told apart by the event | can2b.s header, D272 |

#### Checked against the standard: CAN

<!-- matrix:9 -->

Two programs: [can.s](spec/programs/can.s) (CAN 2.0A, 128 words, also the flop build; **legacy bench demo, superseded by can2b.s**; 3 known bugs, not fixed (128-word image full): a second receiver's early ACK makes this node's ACK destroy the frame (limit 9); loop delay > 3 clk fails every own frame, so no transceiver (limit 10); an own dominant bit read recessive is reported as arbitration lost and a late TX byte can leave the host stream one byte out (limit 11)) and [can2b.s](spec/programs/can2b.s) (512 words, options `SJW`, `TRIPLE`, `LISTEN`, `FD`, `SLOTS`). "BIT" is clocks per bit; rates at 50 MHz, from the ISS battery unless marked R.

| Parameter | Options in practice | Cleo |
|---|---|---|
| Versions | 2.0A, 2.0B (29-bit), CAN FD, CAN XL | DONE 2.0A · DONE 2.0B (can2b.s) · PART FD without BRS: receive monitor only, CRC on the RP2350 (row 5.7) · RTL FD with BRS · NO XL |
| Bit rate | 10 kbit/s – 1 Mbit/s | DONE can.s 500 kbit/s (R), 125 kbit/s (I), 625 kbit/s limit (B) · DONE can2b.s node 1 Mbit/s without transceiver (R at BIT 50, loop delay ≤ 60 ns), with SJW 781, triple 704, both 625 kbit/s, default slot map 746 kbit/s (I); with a 250 ns transceiver loop about 500 kbit/s (18 clk passed at BIT 100, I) · tested down to 125 kbit/s (I) |
| Bit timing | Sample point, SJW, triple sampling | DONE configurable sample point · PART SJW resynchronisation (can2b.s `SJW`, receiver only, row 5.2) · DONE triple sampling (data and stuff bits) |
| Frames | Data, remote, error, overload, interframe space | DONE data/remote/error flags · DONE overload frames (can2b.s) |
| Arbitration, stuffing, CRC-15, ACK | | DONE on chip, 11- and 29-bit identifiers mixed |
| EOF / delimiters | 7 recessive bits, ACK and CRC delimiters | DONE can2b.s: form errors, "sent" / "OK" only for a good frame · can.s: ACK delimiter and EOF not checked, and with a second receiver on the bus its late ACK can destroy the frame (can.s limit 9) |
| Error confinement | Bit/stuff/CRC/form/ACK errors; TEC/REC; passive; bus-off | DONE error detection · HOST counters and states |
| Operating modes | Normal, listen-only, loopback, one-shot | DONE normal, self-reception · DONE listen-only (can2b.s `LISTEN=1`: no pad) · HOST one-shot |
| Acceptance filters | ID masks | HOST |
| Concurrency | With other protocols | DONE can.s + UART TX + RX, timing identical to alone (I, R) · DONE can2b.s `SLOTS=0` node or listen-only + UART TX + RX (I, R), FD monitor + UART (I); `SLOTS=1` leaves no memory slot for other engines |
| Electrical | Transceiver or open-drain bench bus | DONE open-drain bench bus · DONE transceiver bus with can2b.s `XCVR=1` (row 11.12; transceiver external); loop delay can2b.s 18 clk at BIT 100, 48 at BIT 200 (I, 18 also R), can.s ≤ 3 clk (no transceiver) |

#### Work list: CAN

| # | Family | Item | Status |
|---|---|---|---|
| 5.1 | CAN | 2.0B 29-bit frames | DONE: can2b.s (node 215 words, 2 engines): 29-bit data and remote frames both ways, arbitration across 11 / 29 bit including SRR and IDE; 29-bit header 6 bytes, host marks TX with NB \| 0x80; BIT ≥ 50 (1 Mbit/s); 29-bit arbitration clean to 0.8 % relative clock offset against a model node whose transmitter does not resynchronise either (this node's never does; −1.0 % fails when it wins); ISS vs an ISO node model, CAN-F1 / F5 / F7 lockstep (D268, D269) |
| 5.2 | CAN | Proper SJW resync | PART: `-D SJW=n` (+77 words, D524; with `TRIPLE` or `SLOTS=0` +40), receiver: phase correction min(error, SJW), hard sync only outside frames; chip vs ISO model sample clock at BIT 100, SJW 12: late edges ≤ 1 clk (≤ 3 with TRIPLE), early edges ≤ 5 clk (≤ 7); an 8-clk glitch loses a bit only on the sample instant (can.s: 28–72 clk). Not covered: no correction in CRC delimiter..EOF bit 6 or for edges < 36 − SJW clk before the sample point; the transmitter never resynchronises: a handler like the receiver's takes 35 clk from edge to timer restart, the transmitter has 16–23 clk between its sample point and the next bit (BIT 100); measured consequence in row 5.1. BIT 64 (781 kbit/s) to about 700; hard sync from EOF bit 7 (ISO: intermission bit 2); SJW without TRIPLE and with it on the RTL (CAN-F3, F2, F4) (D270) |
| 5.3 | CAN | EOF / ACK delimiter checks | DONE: can2b.s: CRC delimiter, ACK delimiter, EOF bits 1..6 and error delimiter bits 2..7 are form errors; receiver OK after EOF bit 6, transmitter sent only after EOF bit 7, a dominant delimiter or EOF bit is event 3 with an error flag; hard sync is off from the CRC field to EOF bit 6 so a second receiver's early ACK does not move ours (tested 1..20 clk early); CAN-F1, F10 lockstep (D269, D273) |
| 5.4 | CAN | Overload frames | DONE: can2b.s: overload condition at EOF bit 7 (receiver), intermission bits 1 and 2 and delimiter bit 8: six-bit flag, delimiter, event 5; a dominant intermission bit 3 is a start of frame (a queued own frame does not join that arbitration); CAN-F1 lockstep (overload), CAN-F2 / F3 (start of frame in intermission bit 3) (D269) |
| 5.5 | CAN | Listen-only | DONE: can2b.s `LISTEN=1`: one engine, 106 words, no `.pad` (the image cannot drive), no ACK or flag; BIT ≥ 50 (R), with SJW + TRIPLE ≥ 64 (that combination ISS only); `SLOTS=0` (BIT ≥ 64, with SJW ≥ 100) runs beside UART TX + RX; CAN-F4, F6, F8 lockstep (D268) |
| 5.6 | CAN | Triple sampling | DONE: can2b.s `TRIPLE=1` (+39 words; the transmitter's bit check stays one read): data and stuff bits are the majority of three reads 5–7 clk apart (first at 60 %), BIT ≥ 71 (I; RTL at BIT 100); with SJW inverted pulses ≤ 5 clk are removed (BIT 100), alone a falling edge still re-times the receiver; SOF, delimiters, ACK and EOF are single reads; not with FD; CAN-F2 (with SJW), F9 (alone) lockstep (D271) |
| 5.7 | CAN | CAN FD without BRS | PART: receive monitor only, `LISTEN=1 FD=1` (186 words, 226 with SJW, one engine): 11 / 29 bit, 0..64 data bytes, dynamic and fixed stuff bits and delimiters on chip, stuff count and CRC-17 / CRC-21 by host/canfd.py on the RP2350; BIT ≥ 50, with SJW ≥ 64; CAN-F4 lockstep. Not built: ACK, error flags, FD transmit, on-chip FD CRC: one shared LFSR, CRC-15 / 17 / 21 told apart only 15..41 bits after SOF; a software CRC-21 step measured 18–46 clk per bit and 20 words on one engine in the default map, so an acknowledging node needs two CRC engines beside the two CAN engines. BRS needs RTL; a BRS frame is reported (event 7) and skipped (data bit 20, 25, 50 clk, I) (D272) |
| 11.12 | CAN | can2b.s with separate TXD / RXD pads for a transceiver | DONE: `XCVR=1` (no extra words; other builds bit-identical, test): TXD push-pull `uio[4]` or `uio[7]` (`TXPAD`), RXD any pad (`RXPIN`, default `ui_in[6]`); transceiver external, 10 k pull-up on TXD (the pad is high-Z until the program runs); `LISTEN=1` drives nothing; widest TXD + RXD delay (I): BIT 50: 3 clk, 67: 9, 80: 12, 100: 18 (360 ns at 500 kbit/s; SJW 17, TRIPLE 15, both 15, `SLOTS=0` 12), 200: 48; lockstep CAN-F11 (18 clk: both ways, arbitration lost, error flag). VERIFY (ISS only): other delays and BIT, `TXPAD=7`, other `RXPIN`, listen-only, two chips |

<a id="fam-debug"></a>

### 3.8 Debug and programming (JTAG, SWD, SWO, SWIM)

In the brief: no. Diagram: [jtag_ctrl](../diagrams/03_protocols/jtag_ctrl.light.svg) · [swd_host](../diagrams/03_protocols/swd_host.light.svg). Wiring: [swd](WIRING.md#wire-swd), [od_one](WIRING.md#wire-od_one). Signals and waveforms: [WAVEFORMS](WAVEFORMS.md#3-signals-per-protocol).

**Programs, demos and tests**

| Protocol | Role | Program | Host example | Tests (ISS / RTL / GL) | Sigrok decoder |
|---|---|---|---|---|---|
| JTAG | controller (probe) | [jtag_ctrl.s](spec/programs/jtag_ctrl.s#L2) | none (library only: [debug.py](../host/debug.py)) | ISS: [test_jtag.py](../sw/tests/test_jtag.py#L52)<br>RTL: [test_debug.py](../test/test_debug.py#L24)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L31)) | jtag ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check), 1 fail F9) |
| JTAG TAP emulator | target | [jtag_tap.s](spec/programs/jtag_tap.s#L2) | none | ISS: [test_jtag.py](../sw/tests/test_jtag.py#L207)<br>RTL: [test_debug.py](../test/test_debug.py#L24)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L31)) | jtag ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check), 1 fail F9) |
| SWD | controller (probe) | [swd_host.s](spec/programs/swd_host.s#L2) | none (library only: [debug.py](../host/debug.py)) | ISS: [test_swd.py](../sw/tests/test_swd.py#L66)<br>RTL: [test_debug.py](../test/test_debug.py#L92)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L32)) | swd ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| SWD DP emulator, v1 and v2 multidrop | target | [swd_dp.s](spec/programs/swd_dp.s#L3) | none (library only: [debug.py](../host/debug.py)) | ISS: [test_swd.py](../sw/tests/test_swd.py#L288)<br>RTL: [test_debug.py](../test/test_debug.py#L92)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L32)) | swd ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| SWO trace, Manchester | peer (RX) | [swo_man.s](spec/programs/swo_man.s#L3) | none | ISS: [test_swo.py](../sw/tests/test_swo.py#L128)<br>RTL: none<br>GL: none (no RTL test) | none (no RTL test) |
| SWO trace, NRZ (uart_rx unchanged) | peer (RX) | uses [uart_rx.s](spec/programs/uart_rx.s) | none (library only: [debug.py](../host/debug.py)) | ISS: [test_swo.py](../sw/tests/test_swo.py#L60)<br>RTL: none<br>GL: none (no RTL test) | none (no RTL test of this use) |
| SWIM (STM8) | controller (host) | [swim.s](spec/programs/swim.s#L3) | none (library only: [f11_layers.py](../host/f11_layers.py)) | ISS: [test_f11_swim.py](../sw/tests/test_f11_swim.py#L34)<br>RTL: [test_f11.py](../test/test_f11.py#L277)<br>GL: 2 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L71)) | none ([decoder crashes](VERIFICATION.md#not-covered)) |

**Using the programs**

| # | File | Protocol, role | Batch | Words | Engines (default) | Pads (default) | `-D` options | Host → chip | Chip → host, events | Host example |
|---|---|---|---|---|---|---|---|---|---|---|
| 21 | [jtag_ctrl.s](spec/programs/jtag_ctrl.s) ([design](spec/programs/debug_design.md)) | JTAG controller | added after 18 Nov; ISS + RTL | 23 | 1 (E0) | TCK `uio[3]`, TMS `uio[0]`, TDI `uio[1]`, TDO `uio[2]` in | `BIT`, `SMP`, `ENG`, `ORG` | header ([0] held level, [1] to TMS, [4:2] n − 1) + data byte | one TDO byte per command | [host/debug.py](../host/debug.py) `Jtag` |
| 22 | [jtag_tap.s](spec/programs/jtag_tap.s) | JTAG TAP emulator | added after 18 Nov; ISS + RTL | 94 | 1 per TAP (E0) | TCK `uio_in[3]`, TMS `uio_in[0]`, TDI `uio_in[1]`, TRST `uio_in[4]`, TDO `uio[2]` (released outside Shift) | `IRLEN`, `IDC`, `USR`, `ULEN`, `UINIT`, `IDCODE`, `TRST`, `TDIPIN`, `TDOPAD`, `ENG`, `ORG` | - | user DR value after each Update-DR (1–2 bytes) | - |
| 23 | [swd_host.s](spec/programs/swd_host.s) | SWD host | added after 18 Nov; ISS + RTL | 68 | 1 (E0) | SWCLK `uio[3]`, SWDIO `uio[1]` (pull-up) | `BIT`, `SMP`, `ENG`, `ORG` | request byte (+ 4 data + parity for writes), or raw header + data byte | ACK byte (+ 4 data + parity for OK reads), raw: one byte | [host/debug.py](../host/debug.py) `swd_xfer`, `swd_line_reset`, `swd_jtag_to_swd`, `swd_targetsel` |
| 24 | [swd_dp.s](spec/programs/swd_dp.s) | SWD DP emulator | added after 18 Nov; ISS + RTL | 222 + 5 box | 1 per DP (E0; E1 with `DIO=4`) | SWCLK `uio_in[3]`, SWDIO `uio[1]` | `DPIDR`, `MDROP`, `TSEL`, `DIO`, `ENG` (0–1), `ORG` | box by WRMEM (RDB, ST) | request byte 0x10 \| A3 A2 RnW APnDP per AP access / SELECT write | [host/debug.py](../host/debug.py) `DpBox` |
| 28 | [swo_man.s](spec/programs/swo_man.s) | SWO trace receiver, Manchester (TPIU) | added after 18 Nov; ISS | 6 | 1 (E1) | SWO `ui_in[7]` (`RXPIN`) | `BIT`, `POL`, `RXPIN`, `ENG`, `ORG` | - | data bytes (ITM stream), no events | [host/debug.py](../host/debug.py) `itm_decode` |
| 86 | [swim.s](spec/programs/swim.s) ([design note](spec/programs/f11_design.md)) | SWIM host | added after 18 Nov; ISS + RTL lockstep; not on hardware | 151 | 1 (E0) | SWIM `uio[4]` od | `HS`, `NRETRY`, `TOUS`, `ACTUS`, `H1US` | records: ns, ns frames, nr (`swim_srst` / `swim_rotf` / `swim_wotf`); [0, 8] = entry, [0, 0] = communication reset | bytes + evt 1; evt 2 NACK, 3 timeout, 4 parity, 5 header; entry / reset: 2 bytes + evt 1 | [f11_layers.py](../host/f11_layers.py) |

**Modes and rates**

| # | Protocol, role | Batch | Modes and options | Tested configurations | Max rate (source) | Words | Engines | Program | Tests | Freeze |
|---|---|---|---|---|---|---|---|---|---|---|
| <a id="cap-21"></a>21 | JTAG controller (probe side) | added after 18 Nov | TMS walks and IR/DR scans streamed from the host (header + data byte per 1–8 bits, one TDO byte back); host/debug.py walks the 16-state TAP and splits scans; TRST on an RP2350 GPIO | IDCODE, IR, user DR against IEEE 1149.1 TAP models, 4 slot phases; 2-TAP chain (IDCODEs, IR captures, BYPASS + 12-bit DR) at BIT/SMP 12/6, 8/6, 6/4, 50/25; every TAP state reached and reset by 5 × TMS = 1; TDO window SMP − 3 clk passes, SMP − 2 fails (I); DBG-R1 lockstep driving jtag_tap (R) | 6.25 MHz (BIT 8, SMP 6), 4.17 MHz symmetric (I); 1.25 MHz into jtag_tap (R) | 23 | 1 | [jtag_ctrl.s](spec/programs/jtag_ctrl.s), [design](spec/programs/debug_design.md) | [sw](../sw/tests/test_jtag.py), [rtl](../test/test_debug.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-22"></a>22 | JTAG TAP emulator (target side) | added after 18 Nov | 16-state TAP, IR 2–16 bits (captures ..01), IDCODE (32 bits), one user DR 1–16 bits (pushed on Update-DR), BYPASS for other opcodes, exact shift-register lengths, Pause/Exit2 resume, TRST (watcher) and 5 × TMS = 1; chains = one engine per TAP | same TCK/TMS/TDI into the emulator and an IEEE 1149.1 model, every TDO bit and TDO enable compared: sessions at TCK 100/50/40/36 clk in 4 slot phases, IR/DR lengths 2/1, 16/16, 6/13, TRST mid-shift and held, 2 engines in series; 16 clk fails (I); DBG-R1 lockstep (R) | TCK ≤ 1.39 MHz (period ≥ 36 clk; 32 fails), 2.78 MHz in the solo slot map (I) | 94 | 1 per TAP | [jtag_tap.s](spec/programs/jtag_tap.s), [design](spec/programs/debug_design.md) | [sw](../sw/tests/test_jtag.py), [rtl](../test/test_debug.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-23"></a>23 | SWD host (probe side) | added after 18 Nov | transaction on chip (request, turnaround, ACK, read data + parity or write data, write bytes dropped when not OK), raw bit commands for line reset, JTAG-to-SWD, idle, TARGETSEL; parities, WAIT retries on the host | against an ADIv5 wire-protocol target model: sessions at BIT 6/8/10/50, 4 slot phases; JTAG-to-SWD bits on the wire; WAIT ×3, FAULT, no reply, read parity error, bad write parity; TARGETSEL select/deselect; target answer window BIT − 4 clk passes, BIT − 2 fails (I); DBG-R2 lockstep with swd_dp (R) | 8.3 MHz (BIT 6) (I); 781 kHz into swd_dp (R) | 68 | 1 | [swd_host.s](spec/programs/swd_host.s), [design](spec/programs/debug_design.md) | [sw](../sw/tests/test_swd.py), [rtl](../test/test_debug.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-24"></a>24 | SWD DP emulator (target side), v1 and v2 multidrop | added after 18 Nov | DPIDR, CTRL/STAT (power-up ACK = REQ, WDATAERR, STICKYERR), ABORT, RDBUFF on chip; SELECT and AP registers through a 5-word memory box served by the host (posted AP reads, WAIT while busy, host AP error → STICKYERR); FAULT on sticky flags; protocol error → lockout until line reset; `MDROP=1` TARGETSEL | online ADIv5 host model (samples at the rising or the falling edge): sessions at 50–200 clk, 4 slot phases; WAIT with a slow box; write parity and AP errors, FAULT, ABORT clears; bad request parity/stop, not-DPIDR after line reset, JTAG-to-SWD; back to back with box latency 200 clk; two DPs on one bus with TARGETSEL (I); DBG-R2 lockstep from swd_host incl. WAIT, box by WRMEM, FAULT, ABORT (R) | SWCLK ≤ 781 kHz back to back (period ≥ 64 clk; 60 fails), 1.04 MHz with ≥ 2 idle cycles (I) | 222 + 5 box (MDROP 244 + 5; ORUN=0: 189 + 5 / 209 + 5) | 1 per DP | [swd_dp.s](spec/programs/swd_dp.s), [design](spec/programs/debug_design.md) | [sw](../sw/tests/test_swd.py), [rtl](../test/test_debug.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-25"></a>25 | SWO trace receive, NRZ (uart_rx.s unchanged) | added after 18 Nov | ITM/DWT packets as UART 8N1 bytes; host/debug.py `itm_decode` (sync, overflow, instrumentation/hardware source, timestamps) | random ITM streams at 115.2 k, 1 M, 2 M, 3.125 Mbaud, senders ±2 %, 4 slot phases; > 3.3 Mbaud refused by the assembler (I) | 3.125 Mbaud tested, 3.3 Mbaud limit of uart_rx (I, B) | 8 | 1 | [uart_rx.s](spec/programs/uart_rx.s) | [sw](../sw/tests/test_swo.py) | **after**; ISS; not on hardware |
| <a id="cap-28"></a>28 | SWO trace receive, Manchester (ARM TPIU: start bit, LSB first) | added after 18 Nov | idle low, one start bit per frame, bytes LSB first, frame end = 1.25 bits without a mid-bit edge; `POL` for the other convention; ITM bytes to host/debug.py `itm_decode` | independent sender model (half-bit levels, jitter, cut, code violation, glitches): random ITM streams at BIT 12, 17, 25, 50, 200 (4.17 M … 250 kbit/s), ±2 %, jitter (BIT/4 − 2)/2, minimum idle, both polarities, 4 slot phases; BIT 11 refused by the deadline check; T5/T6 (I) | BIT ≥ 12 = 4.17 Mbit/s (B, I) | 6 | 1 | [swo_man.s](spec/programs/swo_man.s) | [sw](../sw/tests/test_swo.py) | **after**; ISS only; not on hardware |
| <a id="cap-86"></a>86 | SWIM host (swim.s) | added after 18 Nov | entry sequence, sync pulse width to the host, low and high speed builds, SRST / ROTF / WOTF, resend on NACK, communication reset after an error | entry (pulses scaled), SRST, WOTF with a NACK, ROTF with a parity error, silent target, reply NACK limit and communication reset; high speed with a 3 % fast target (R); 500 / 250 us entry, target +-5 %, ACK delay 0..20 SWIM clocks, write NACK limit, header error (I) | 800 kbit/s on the wire, `HS=1` (R) | 151 | 1 | [swim.s](spec/programs/swim.s) | [test_f11.py](../test/test_f11.py) Y15 Y16; [test_f11_swim.py](../sw/tests/test_f11_swim.py), [f11_layers.py](../host/f11_layers.py) | no RTL change |

**Limits**

| # | Limit | Source |
|---|---|---|
| 21 | TDO must be valid (SMP − 3) clk − 10 ns after the falling edge at the pad; TCK low between commands for ~60 clk + the host bytes (static, IEEE 1149.1 allows it); one TDO byte per command also during walks; throughput link-bound (2 bytes per ≤ 8 TCK); no RTCK, no TRST pin (RP2350 GPIO) | jtag_ctrl.s header, D230 |
| 22 | TCK period ≥ 36 clk with TMS/TDI changing at the falling edge (Update-IR decode is the longest work); TDO changes 4–5 clk + pad after each rising edge (not at the falling edge); one user DR, IDCODE, BYPASS only (no boundary scan); opcodes < 256; TDO pad on uio[2] or uio[7]; chains need one engine per TAP | jtag_tap.s header, D231 |
| 23 | target must answer BIT − 4 clk − pad after the rising edge; parities, WAIT retry, sequences on the host; no overrun-detect data phase on WAIT/FAULT; SWCLK stays high between words for the inter-word work | swd_host.s header, D232 |
| 24 | SWCLK ≤ 781 kHz back to back (1.04 MHz with ≥ 2 idle cycles); AP accesses wait for the host (one outstanding; WAIT until the box is served: host latency, not the wire, sets the AP rate); RESEND answered as RDBUFF, DPBANKSEL ignored, no dormant state, ABORT DAPABORT ignored (a stalled box keeps AP accesses at WAIT); line reset ≥ 50 ones from a transaction boundary (44 after any 0 while locked out; inside a write data phase the ones are data, ~90 needed); MDROP: a DPIDR read after a line reset is answered without TARGETSEL; two DPs at most (box region), each its own code copy (both in one image only with `ORUN=0`) | swd_dp.s header, D233, D527 |
| 25 | NRZ only; Manchester SWO is row 28 (manchester.s expects a 0x55 preamble + SFD, MSB first) | D234 |
| 28 | idle between frames ≥ 3/4 bit + 8 clk; a code violation ends the frame at the timeout and the rest of it may give a junk byte (relock on a later fall) until idle; no frame-end or error events; not run on the RTL | swo_man.s header, D240 |
| 86 | swim.s: one speed per build; open drain and a '1' is only 250 ns low, so the pull-up must rise much faster than that; the target model is written from the protocol description, no real device or standard text compared (reply timing, ACK spacing and tolerance are assumptions); a target that stops inside a frame ends in evt 3; after evt 2 / 3 / 5 the host sends the communication reset before the next record | header, f11 tests |

#### Checked against the standard: JTAG (IEEE 1149.1)

<!-- matrix:6 -->

| Parameter | Options in practice | Cleo |
|---|---|---|
| Signals | TCK, TMS, TDI, TDO, optional TRST | DONE (controller: TRST as an RP2350 GPIO; emulator: TRST input) |
| Roles | Controller (probe), target (TAP emulator), monitor | DONE controller (jtag_ctrl.s), TAP emulator (jtag_tap.s) · PROG monitor |
| TAP state machine | 16 states; reset by TRST or 5 × TMS = 1 | DONE both roles (host/debug.py walks the TAP; emulator: one guarded jump per state, TRST and 5 × TMS = 1) |
| Instructions | BYPASS, EXTEST, SAMPLE/PRELOAD, IDCODE, USERCODE, private | DONE emulator: IDCODE (32 bits), one user DR (1–16 bits, pushed to the host on Update-DR), BYPASS for every other opcode · PROG boundary-scan instructions (as further user DRs) |
| IR/DR lengths, chains | Any length; multiple TAPs, BYPASS the others | DONE: controller any length (host splits scans); emulator IR 2–16 bits, exact shift registers; chains tested (2 model TAPs behind the controller; 2 emulator engines in series) |
| TCK rate | kHz to tens of MHz | DONE controller ≤ 6.25 MHz (BIT 8, TDO window SMP − 3 clk), 4.17 MHz symmetric (I); emulator ≤ 1.39 MHz (2.78 MHz solo slot map) (I); controller → emulator lockstep at 1.25 MHz (R) |
| Variants | RTCK, cJTAG (IEEE 1149.7), JTAG-to-SWD switch | DONE JTAG-to-SWD sequence (swd_host raw bits) · PROG RTCK, cJTAG (10.1) |

#### Checked against the standard: SWD (ADIv5/ADIv6)

<!-- matrix:7 -->

| Parameter | Options in practice | Cleo |
|---|---|---|
| Signals | SWCLK, SWDIO (bidirectional), optional SWO, nRESET | DONE (SWDIO on a uio pin with a pull-up; nRESET as an RP2350 GPIO) |
| Roles | Host, target (DP emulator), monitor, SWO receiver | DONE host (swd_host.s), DP emulator (swd_dp.s), SWO NRZ receiver (uart_rx.s) · PROG monitor |
| Packet | Request, turnaround, ACK (OK/WAIT/FAULT), 32-bit data + parity | DONE both roles |
| Line reset / switching | ≥ 50 ones + idle; JTAG-to-SWD 0xE79E; dormant wake-up | DONE line reset and JTAG-to-SWD (both roles) · PROG dormant wake-up (host raw bits; emulator does not model dormant state) |
| Versions | v1; v2 multidrop (TARGETSEL) | DONE v1 · DONE v2 TARGETSEL (host: raw sequence; emulator `MDROP=1`, two DPs on one bus) |
| DP registers | DPIDR, CTRL/STAT, SELECT, RDBUFF; posted AP reads | DONE emulator: DPIDR, CTRL/STAT (power-up ACK = REQ, WDATAERR, STICKYERR), ABORT, SELECT and AP registers on the host, RDBUFF, posted AP reads · PART RESEND answered as RDBUFF, DPBANKSEL ignored |
| Error handling | WAIT/FAULT, sticky errors, parity error | DONE host (WAIT retry, FAULT, no reply, read parity check); emulator (WAIT while the host serves an AP access, FAULT on sticky flags, write parity → WDATAERR, protocol error → lockout until line reset) |
| SWO trace | UART/NRZ or Manchester | DONE NRZ (uart_rx.s unchanged, ITM decoder on the host, ≤ 3.125 Mbaud tested) · VERIFY (ISS only) Manchester (swo_man.s 6 words: start-bit hunt on the mid-bit fall, LSB first, ≤ 4.17 Mbit/s, D240) |
| Rate | Probe-defined, typically 1–50 MHz | host ≤ 8.3 MHz (BIT 6; target answer window BIT − 4 clk) (I, R at 781 kHz); emulator ≤ 781 kHz back to back, 1.04 MHz with ≥ 2 idle cycles (I) |

#### Work list: Debug and programming (JTAG, SWD, SWO, SWIM)

| # | Family | Item | Status |
|---|---|---|---|
| 1.1 | Debug | JTAG controller (TAP walk, IR/DR shift streamed from the host) | DONE: jtag_ctrl.s 23 words, ≤ 6.25 MHz (D230) |
| 1.2 | Debug | JTAG TAP emulator (IDCODE, BYPASS, IR/DR lengths, chains, TLR by TMS / TRST) | DONE: jtag_tap.s 94 words, ≤ 1.39 MHz (D231) |
| 1.3 | Debug | SWD host (request, ACK, WAIT/FAULT, parity, line reset, JTAG-to-SWD) | DONE: swd_host.s 68 words, ≤ 8.3 MHz (D232) |
| 1.4 | Debug | SWD DP emulator (DPIDR, CTRL/STAT, SELECT, RDBUFF, WAIT/FAULT, parity error) | DONE: swd_dp.s 222 + 5 box words, ≤ 781 kHz back to back (D233), ADIv5 overrun detection (D527) |
| 1.5 | Debug | SWD v2 multidrop (TARGETSEL) | DONE: swd_dp.s `MDROP=1` (+22 words; two DPs in one image need `ORUN=0`), host raw sequence (D233) |
| 1.6 | Debug | SWO receive (UART/NRZ and Manchester, reusing uart_rx / manchester) | PART: NRZ DONE (uart_rx unchanged, ITM tests); Manchester VERIFY (ISS only): swo_man.s 6 words (manchester.s needs a 0x55 preamble + SFD and is MSB first, so a separate start-bit variant), BIT ≥ 12 = 4.17 Mbit/s by the deadline check, ITM / ±2 % / jitter / min-gap / glitch, cut and code-violation tests, both polarities, T5/T6 (D234, D240) |
| 11.2 | Debug | SWIM host (single wire, low-speed bit format, entry sequence, parity, ACK / NACK) | DONE: host swim.s 151 words: entry sequence and sync pulse measurement, low speed (22 SWIM clocks of 8 MHz, 363.6 kbit/s on the wire) and, as a second build `HS=1`, high speed (10 clocks, 800 kbit/s); parity both ways, ACK / NACK with up to 4 resends per record, timeout and header events, communication reset (low >= 128 SWIM clocks, sync pulse) to resume after an error; SRST / ROTF / WOTF records on the host; target clock +-5 % in the ISS; lockstep Y15 (low speed, entry pulses scaled to 20 us, reply NACK limit and communication reset), Y16 (high speed). VERIFY (ISS only): 500 / 250 us entry pulses, write NACK limit, header event, communication reset in the high-speed build, other slot phases. No target emulator (a Python model drives the wire in the tests); WOTF is split on the host above 250 bytes |

<a id="fam-ps2"></a>

### 3.9 PS/2

In the brief: no. Diagram: [how_a_protocol_runs](../diagrams/03_protocols/how_a_protocol_runs.light.svg). Wiring: [ps2](WIRING.md#wire-ps2). Signals and waveforms: [WAVEFORMS](WAVEFORMS.md#3-signals-per-protocol).

**Programs, demos and tests**

| Protocol | Role | Program | Host example | Tests (ISS / RTL / GL) | Sigrok decoder |
|---|---|---|---|---|---|
| PS/2 keyboard / mouse side | target (device) | [ps2_dev.s](spec/programs/ps2_dev.s#L3) | none (library only: [ps2.py](../host/ps2.py)) | ISS: [test_ps2.py](../sw/tests/test_ps2.py#L75)<br>RTL: [test_ps2.py](../test/test_ps2.py#L78)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L116)) | ps2 ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check), 1 fail F10) |
| PS/2 | controller (host) | [ps2_host.s](spec/programs/ps2_host.s#L4) | none (library only: [ps2.py](../host/ps2.py)) | ISS: [test_ps2.py](../sw/tests/test_ps2.py#L288)<br>RTL: [test_ps2.py](../test/test_ps2.py#L78)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L116)) | ps2 ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check), host-to-device frames not decoded) |

**Using the programs**

| # | File | Protocol, role | Batch | Words | Engines (default) | Pads (default) | `-D` options | Host → chip | Chip → host, events | Host example |
|---|---|---|---|---|---|---|---|---|---|---|
| 26 | [ps2_dev.s](spec/programs/ps2_dev.s) ([design](spec/programs/ps2_design.md)) | PS/2 device (keyboard / mouse) | added after 18 Nov; ISS + RTL | 70 | 1 (E0) | CLK `uio[6]`, DATA `uio[5]`, open drain (`PINS2=1`: `uio[4]`, `uio[7]`) | `HALF`, `IDLE`, `PINS2`, `ENG`, `ORG` | one byte per frame (one in flight) | evt 1 SENT, 2 ABORT; received command bytes, evt 6 DROP / 3 PERR before them, 4 FERR, 5 RABORT | [host/ps2.py](../host/ps2.py) `Keyboard`, `Mouse`, `DevLink` |
| 27 | [ps2_host.s](spec/programs/ps2_host.s) | PS/2 host | added after 18 Nov; ISS + RTL (FERR retry: ISS only) | 57 | 1 (E0) | CLK `uio[6]`, DATA `uio[5]`, open drain (`PINS2=1`: `uio[4]`, `uio[7]`) | `TBIT`, `TDSU`, `TFIRST`, `PINS2`, `ENG`, `ORG` | 0x00 release, 0x01 inhibit, 0x02 + byte send | evt 1 ACK, 2 NACK, 5 TMO per send; received bytes, evt 3 PERR before a bad one, 4 FERR (after 3 program Resends), 5 TMO | [host/ps2.py](../host/ps2.py) `transact`, `h_parse` |

**Modes and rates**

| # | Protocol, role | Batch | Modes and options | Tested configurations | Max rate (source) | Words | Engines | Program | Tests | Freeze |
|---|---|---|---|---|---|---|---|---|---|---|
| <a id="cap-26"></a>26 | PS/2 device (keyboard / mouse side) | added after 18 Nov | device clock (`HALF`), frames with odd parity, bus idle 50 µs before a frame, host inhibit before the 11th fall → abort (evt ABORT, host resends), request-to-send → 11 pulses + ACK; parity error (ACK, evt PERR), stop 0 (no ACK, clocks until DATA released, evt FERR), host gives up mid-byte (evt RABORT), a waiting byte dropped when a command arrives (evt DROP); keyboard and mouse command models on the host (host/ps2.py `Keyboard`, `Mouse`, `DevLink`) | independent PS/2 host model (frame decode, CLK phase lengths, DATA setup / stable checks): HALF 28, 60, 100, 120, 200, 1500, 2000 (12.5 kHz, program constants as written), 4 slot phases; keyboard commands, IntelliMouse sequence + 4-byte packets, inhibit after fall 1–11 in CLK low and CLK high (incl. the window before the 11th fall), 100 µs inhibits around the start bit, inhibit before start, parity / stop / cut errors (incl. host giving up at parity and stop), DROP (I); PS2-R1 lockstep: driven by ps2_host on one bus, incl. inhibit + DROP (R) | HALF ≥ 28 clk: 893 kHz bit clock (I); PS/2 needs 10–16.7 kHz | 70 | 1 | [ps2_dev.s](spec/programs/ps2_dev.s), [design](spec/programs/ps2_design.md) | [sw](../sw/tests/test_ps2.py), [rtl](../test/test_ps2.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-27"></a>27 | PS/2 host | added after 18 Nov | receive frames (watcher on the first CLK fall), inhibit / release, send a command byte (inhibit 200 µs, request-to-send, bits after each device fall, ACK read at pulse 11 → evt ACK / NACK); evt PERR before a byte with a parity error; start 1 or stop 0 → Resend (FE) by the program, up to 3, then evt FERR; evt TMO (no fall for 200 µs in a frame, no first clock 15 ms after a request-to-send); command sequencing with FA / FE handling on the host (host/ps2.py `transact`) | independent PS/2 device model (inhibit detection, request-to-send, ACK, error injection): device half periods 14, 28, 40, 60, 80, 100, 300, 2000 clk (12.5 kHz with the constants as written), 4 slot phases; keyboard and IntelliMouse sessions; parity / start / stop errors, cut frame (TMO), no clock (TMO), NACK, framing errors recovered by 1–3 Resends and given up after the 4th (evt FERR, count reset; ISS only), `transact` bounded, device stops mid-command (TMO), 0x02 and its byte split across a device frame, host FIFO full (CLK held low, no byte lost), inhibit / release, device cut by the request-to-send (I); PS2-R1 lockstep with ps2_dev (R) | device CLK phases ≥ 14 clk (1.79 MHz, I) | 57 | 1 | [ps2_host.s](spec/programs/ps2_host.s), [design](spec/programs/ps2_design.md) | [sw](../sw/tests/test_ps2.py), [rtl](../test/test_ps2.py) | **after**; ISS + RTL lockstep; not on hardware |

**Limits**

| # | Limit | Source |
|---|---|---|
| 26 | one byte in flight (the host waits for SENT / ABORT before the next); the inhibit is detected once per bit (in CLK high), so a host inhibit shorter than one bit period (2 HALF: 80 µs at 12.5 kHz, 100 µs at 10 kHz, where a minimal 100 µs inhibit only just covers a check) can be missed; a stop bit 0 from the host keeps the device clocking until DATA is released (no pulse limit); a host byte arriving in a ~5 clk window after a command is not dropped and goes out before the response; no timeout (the device owns the clock); timer constants in clk: other clocks need `HALF`, `IDLE` | ps2_dev.s header, D236 |
| 27 | the inhibit before a request-to-send is the frame timeout (TBIT, 200 µs; PS/2 asks ≥ 100 µs); commands are read only between frames (a command during a device frame waits for its end); CLK is held low from the last fall of a frame until idle (flow control); a device that pauses < TBIT inside a frame and starts the next frame runs both together (garbled byte or TMO); a 0x00 sent while released turns the frame start watcher off for ~20 clk: a frame starting then is misread (TMO, or a framing error the program answers with Resend); a Resend's NACK / TMO is reported as such; timer steps are 16 clk | ps2_host.s header, D237, D239 |

#### Checked against the standard: PS/2

<!-- matrix:8 -->

| Parameter | Options in practice | Cleo |
|---|---|---|
| Signals | CLK, DATA, open collector | DONE (uio pads, open drain, pull-ups on the Pmod) |
| Clock | Device generates 10–16.7 kHz | DONE device: `HALF` 1500–2500 clk (12.5 kHz as written; ≥ 28 clk, 893 kHz, I); host follows any device clock with phases ≥ 14 clk (I) |
| Frame | Start 0, 8 data LSB first, odd parity, stop 1 | DONE both roles (parity from PAR / `q`) |
| Host → device | Inhibit (CLK low ≥ 100 µs), request-to-send, device clocks, ACK bit | DONE both roles: host inhibits 200 µs, DATA low 5 µs before release, bits after each device fall, ACK read at pulse 11; device detects request-to-send (watcher), clocks 11 pulses, samples mid-high, ACK |
| Roles | Keyboard/mouse device, host, sniffer | DONE device (ps2_dev.s), host (ps2_host.s), device ↔ host on one bus (R) · PROG sniffer (not built; optional) |
| Keyboard, mouse command models | Scan codes, commands, mouse packets and IDs | HOST DONE (host/ps2.py: keyboard FF/ED/F2/F0/F3/F4/F5/F6/EE/FE, set-2 scan codes; mouse FF/F2/F3/E8/E6/E7/E9/F4/F5/F6, IntelliMouse ID 3 and 4, 3/4-byte packets; host driver with FE resend) |
| Errors | Parity error, timeout, resend | DONE device: host inhibit before the 11th fall → abort + resend, parity error (ACK, FE asked), stop 0 (no ACK, clocks until DATA released, FE), host gives up mid-byte; host: parity, start/stop framing, per-bit timeout 200 µs, no first clock 15 ms, NACK; framing error → up to 3 Resends (FE) by ps2_host.s, then evt FERR: VERIFY (ISS only) (D239) |

#### Work list: PS/2

| # | Family | Item | Status |
|---|---|---|---|
| 2.1 | PS/2 | Device: keyboard and mouse framing, clock generation, request-to-send, ACK | DONE: ps2_dev.s 70 words, 12.5 kHz as written, ≤ 893 kHz (D236, D238) |
| 2.2 | PS/2 | Host: inhibit, request-to-send, receive, parity/timeout errors | DONE: ps2_host.s 57 words, device clock phases ≥ 14 clk; PS2-R1 lockstep with ps2_dev (D237, D238); framing-error retry bounded (3 Resends, then evt FERR): VERIFY (ISS only) (D239) |

<a id="fam-manchester"></a>

### 3.10 Manchester and Differential Manchester

In the brief: no. Diagram: [manchester](../diagrams/03_protocols/manchester.light.svg). Wiring: [spdif](WIRING.md#wire-spdif). Signals and waveforms: [WAVEFORMS](WAVEFORMS.md#3-signals-per-protocol).

**Programs, demos and tests**

| Protocol | Role | Program | Host example | Tests (ISS / RTL / GL) | Sigrok decoder |
|---|---|---|---|---|---|
| Manchester (802.3 convention or inverted) | peer (TX + RX) | [manchester.s](spec/programs/manchester.s#L2) | [manchester.py](../host/examples/manchester.py) | ISS: [test_first.py](../sw/tests/test_first.py#L186), [test_hostlink.py](../sw/tests/test_hostlink.py), [test_notdesigned.py](../sw/tests/test_notdesigned.py#L59), +1 more<br>RTL: [test_manchester.py](../test/test_manchester.py#L133), [test_ws2812.py](../test/test_ws2812.py)<br>GL: 4 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L109)) | none ([not covered](VERIFICATION.md#not-covered)) |
| Differential Manchester | peer (TX) | [dman_tx.s](spec/programs/dman_tx.s#L4) | none (library only: [f12_layers.py](../host/f12_layers.py)) | ISS: [test_f12_dman.py](../sw/tests/test_f12_dman.py#L31)<br>RTL: [test_f12.py](../test/test_f12.py#L140)<br>GL: Z7 pass (local `make gl-local`, Gate 2 netlist; not in the Gate 2 report) | none ([not covered](VERIFICATION.md#not-covered)) |
| Differential Manchester | peer (RX) | [dman_rx.s](spec/programs/dman_rx.s#L4) | none (library only: [f12_layers.py](../host/f12_layers.py)) | ISS: [test_f12_dman.py](../sw/tests/test_f12_dman.py#L66)<br>RTL: [test_f12.py](../test/test_f12.py#L156)<br>GL: Z7, Z8 pass (local `make gl-local`, Gate 2 netlist; not in the Gate 2 report) | none ([not covered](VERIFICATION.md#not-covered)) |

**Using the programs**

| # | File | Protocol, role | Batch | Words | Engines (default) | Pads (default) | `-D` options | Host → chip | Chip → host, events | Host example |
|---|---|---|---|---|---|---|---|---|---|---|
| 8 | [manchester.s](spec/programs/manchester.s) | Manchester TX + RX | 2 | TX 9, RX 11–14 | 2 (E0 TX, E1 RX) | TX `uo_out[3]`, RX `ui_in[4]` | `BIT`, `CVCHK`; `inv` pad / bind invert for the other convention | TX bytes, sent MSB first without gaps | RX bytes after the SFD; event 4 = end of frame or code violation | [manchester.py](../host/examples/manchester.py) |
| 100 | [dman_tx.s](spec/programs/dman_tx.s) ([design note](spec/programs/f12_design.md)) | Differential Manchester transmit | added after 18 Nov (held until the trial draw); ISS + RTL lockstep + gate level (local); not on hardware | 15 | 1 (E0) | out `uo_out[6]` | `BAUD`, `ONE` | the bytes of a frame back to back | evt 1 frame sent | [f12_layers.py](../host/f12_layers.py) |
| 101 | [dman_rx.s](spec/programs/dman_rx.s) ([design note](spec/programs/f12_design.md)) | Differential Manchester receive | added after 18 Nov (held until the trial draw); ISS + RTL lockstep + gate level (local); not on hardware | 28 | 1 (E1) | in `ui_in[6]` | `BAUD`, `ONE` | - | bytes, evt 1 frame end, 2 error (`dman_parse`) | [f12_layers.py](../host/f12_layers.py) |

**Modes and rates**

| # | Protocol, role | Batch | Modes and options | Tested configurations | Max rate (source) | Words | Engines | Program | Tests | Freeze |
|---|---|---|---|---|---|---|---|---|---|---|
| <a id="cap-8"></a>8 | Manchester TX + RX (IEEE 802.3 convention or inverted) | 2 not designed in | TX gapless while data waits; RX clock recovery by windowed timer sync, end-of-frame event 4, code-violation check (CVCHK) | TX BIT 50 and 22; RX BIT 50, 22, 18 with ±2 % and cycle-to-cycle jitter up to BIT/4 − 2; loop-back both polarities at 1 Mbit/s and BIT 22 (R, G) | TX 2.27 Mbit/s at BIT 22, the bound's limit (R; header rounds to 2.2); RX 2.78 Mbit/s at BIT 18, the D100 limit (R; header: 2.7) | TX 9, RX 14 (11 with CVCHK 0) | 2 | [manchester.s](spec/programs/manchester.s) | same, [rtl](../test/test_manchester.py) | before |
| <a id="cap-99"></a>99 | Differential Manchester transmitter and receiver (dman_tx.s, dman_rx.s) | added after 18 Nov (held until the trial draw) | start bit, whole bytes LSB first, frame end by silence; IEEE 802.5 rule or the opposite (`ONE`); polarity free | 1 Mbit/s TX -> RX and 500 kbit/s RX with ONE = 1, inverted line, jitter, a missing middle edge (R, G); 115 kbit/s - 3.1 Mbit/s TX, rate +-5 %, edge jitter +-45 clk at 125 kbit/s, missing edges, frames 2.9 bit apart (I) | 3.5 Mbit/s TX, 1.85 Mbit/s RX (I) | 15 + 28 | 1 + 1 | [dman_tx.s](spec/programs/dman_tx.s), [dman_rx.s](spec/programs/dman_rx.s) | [test_f12.py](../test/test_f12.py) Z7, Z8; [test_f12_dman.py](../sw/tests/test_f12_dman.py), [f12_layers.py](../host/f12_layers.py) | after the trial draw; no RTL change |

**Limits**

| # | Limit | Source |
|---|---|---|
| 8 | CVCHK = 0 has no code-violation check | manchester.s header, D099 |
| 99 | whole bytes only; a middle edge missing at the first bit of a byte looks like a frame end and a missing start edge turns a 0 into a 1 (length / check on the host); no Token Ring J / K symbols; coding rule from memory (IEEE 802.5 not read); line driver external | dman headers |

#### Work list: Manchester and Differential Manchester

| # | Family | Item | Status |
|---|---|---|---|
| 12.8 | Serial | Differential Manchester transmit and receive | DONE (after the trial draw, not drawn): dman_tx.s 15 words, dman_rx.s 28 words; start bit, whole bytes LSB first, frame end by silence; IEEE 802.5 rule (a 0 has an edge at its start) or the opposite with `ONE = 1`; polarity free; 3.5 Mbit/s TX, 1.85 Mbit/s RX (I); lockstep Z7 (TX -> RX, 1 Mbit/s), Z8 (RX against the line model: ONE = 1, inverted line, jitter, a missing middle edge), both also at gate level (local, Gate 2 netlist). Reference: Python line model and decoder (sigrok has no decoder). Not built: Token Ring J / K symbols, delimiters, CRC (host). Source: the coding rule from memory, IEEE 802.5 not read |

<a id="fam-measurement"></a>

### 3.11 Measurement

In the brief: no. Diagram: [monitor](../diagrams/03_protocols/monitor.light.svg). Wiring: [ir](WIRING.md#wire-ir). Signals and waveforms: [WAVEFORMS](WAVEFORMS.md#3-signals-per-protocol).

**Programs, demos and tests**

| Protocol | Role | Program | Host example | Tests (ISS / RTL / GL) | Sigrok decoder |
|---|---|---|---|---|---|
| Pulse meter (high and low time per period) | monitor | [meter.s](spec/programs/meter.s#L2) | scenario [meter.yaml](../scenarios/meter.yaml) | ISS: [test_extras_meas.py](../sw/tests/test_extras_meas.py#L98), [test_measure.py](../sw/tests/test_measure.py#L63), [test_measure_host.py](../sw/tests/test_measure_host.py#L77)<br>RTL: [test_extras.py](../test/test_extras.py#L184), [test_measure.py](../test/test_measure.py#L34)<br>GL: 3 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L55)) | pwm ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check): the PWM input it measures) |
| Frequency counter | monitor | [freq.s](spec/programs/freq.s#L2) | none (library only: [measure.py](../host/measure.py)) | ISS: [test_extras_meas.py](../sw/tests/test_extras_meas.py#L312), [test_measure.py](../sw/tests/test_measure.py#L200), [test_measure_host.py](../sw/tests/test_measure_host.py#L46)<br>RTL: [test_extras.py](../test/test_extras.py#L404), [test_measure.py](../test/test_measure.py#L34)<br>GL: 2 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L55)) | none ([test_measure not decoded](VERIFICATION.md#not-covered)) |
| NEC IR receiver (from an IR receiver module) | peer (RX) | [nec.s](spec/programs/nec.s#L2) | none (library only: [measure.py](../host/measure.py)) | ISS: [test_extras_pulse.py](../sw/tests/test_extras_pulse.py#L331), [test_measure.py](../sw/tests/test_measure.py#L304)<br>RTL: none<br>GL: none (no RTL test) | none (no RTL test) |

**Using the programs**

| # | File | Protocol, role | Batch | Words | Engines (default) | Pads (default) | `-D` options | Host → chip | Chip → host, events | Host example |
|---|---|---|---|---|---|---|---|---|---|---|
| 17 | [meter.s](spec/programs/meter.s) ([design note](spec/programs/measure_design.md)) | pulse meter: low and high time of every period | added after 18 Nov; ISS + RTL lockstep | 7 (`EXT` 9) | 1 (E0) | input only: `ui_in[0]` (`MPIN`) | `PRE`, `EXT`, `INV`, `MPIN`, `ENG`, `ORG` | - | per period: low lo, hi, high lo, hi (steps = 0x10000 − T; 0 = over range); EXT: evt 1 = wrap inside the next phase | [host/measure.py](../host/measure.py) `meter()`, `stats()` |
| 18 | [freq.s](spec/programs/freq.s) ([design note](spec/programs/measure_design.md)) | frequency counter: rising edges per gate window | added after 18 Nov; ISS + RTL lockstep | 17 | 1 (E0) | input only: `ui_in[0]` (`FPIN`) | `PRE`, `GATE`, `FPIN`, `ENG`, `ORG` | - | per window: S lo, hi, R0 lo, hi (edges = popcount(S) + 16·R0); evt 2 = edges merged | [host/measure.py](../host/measure.py) `freq()`, `freq_hz()`, `gate_for()` |
| 19 | [nec.s](spec/programs/nec.s) ([design note](spec/programs/measure_design.md)) | NEC IR receiver | added after 18 Nov; ISS | 30 | 1 (E0) | input only: `ui_in[0]` (`NPIN`), IR receiver module on a Pmod | `NPIN`, `CLK_HZ`, `PRE`, `ENG`, `ORG` | - | per frame: addr, ~addr, cmd, ~cmd; evt 1 repeat; evt 2 frame broken off | [host/measure.py](../host/measure.py) `nec()` |

**Modes and rates**

| # | Protocol, role | Batch | Modes and options | Tested configurations | Max rate (source) | Words | Engines | Program | Tests | Freeze |
|---|---|---|---|---|---|---|---|---|---|---|
| <a id="cap-17"></a>17 | Measurement: pulse meter (low and high time of every period, passive input) | added after 18 Nov | timer restarted in hardware on both edges (TCFG sedge), each capture = the phase that just ended; `PRE` 0/1/2; `EXT=1` wrap events for phases of any length at 1 clk | random phases 1.5–3 000 clk, duty 1–99 % at 20 kHz, glitches 3 / 5 clk, over range, PRE 1 and 2, EXT phases 70 k–200 k clk and every edge offset around a wrap, 4 slot phases (I) | ±1 clk per phase and per sum of phases; phases ≥ 1 clk high / 22 clk low (EXT 10 / 14; `INV` swaps them); one record per period: falls ≥ 40·B clk apart (≤ 100·B with escapes and a stream change), on average ≤ 78 k periods/s at B = 16, 312 k with the PIO link (I); MEAS-R lockstep with freq.s on the same pin (R) | 7 (EXT 9) | 1 | [meter.s](spec/programs/meter.s) ([design note](spec/programs/measure_design.md)) | [sw](../sw/tests/test_measure.py), [host](../sw/tests/test_measure_host.py), [rtl](../test/test_measure.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-18"></a>18 | Measurement: frequency counter (rising edges per gate window, passive input) | added after 18 Nov | window = tock to tick of a one-shot timer, exact GATE × 16^PRE clk (1 ms / 10 ms / 100 ms defaults), windows back to back; evt 2 = edges merged in that window | periods 7–1 000 clk, pulses 1 clk high or low, sub-clock pulses, overload at 5–6 clk, PRE 1 and 2 windows, 4 slot phases (I) | input ≤ 7.1 MHz (period ≥ 7 clk, high and low ≥ 1 clk), count −1…+1 edge per window (I); MEAS-R lockstep (R) | 17 | 1 | [freq.s](spec/programs/freq.s) ([design note](spec/programs/measure_design.md)) | [sw](../sw/tests/test_measure.py), [rtl](../test/test_measure.py) | **after**; ISS + RTL lockstep; not on hardware |
| <a id="cap-19"></a>19 | Measurement: NEC IR receiver (passive input from an IR receiver module) | added after 18 Nov | leader ≥ 6.75 ms, repeat codes (evt 1), frames cut off (evt 2), 32 bits sampled 0.84 ms after each mark end; complements and extended 16-bit addresses checked on the host | random frames with ±10 % jitter per edge, ×0.8 / ×1.2 timing, repeats, short leaders and leader spaces, frames cut after 10 bits, 4 slot phases, at a scaled clock (same code) and one frame at 50 MHz (I); T6 sweep with structured IR traffic, 4 maps × 4 phases: bound = measured on every step (I) | NEC timing ±20 % (I) | 30 | 1 | [nec.s](spec/programs/nec.s) ([design note](spec/programs/measure_design.md)) | [sw](../sw/tests/test_measure.py), [host](../sw/tests/test_measure_host.py) | **after**; ISS; not on hardware |

**Limits**

| # | Limit | Source |
|---|---|---|
| 17 | readings ≤ the minimum are ambiguous: a 1-clk low reads 21–22 clk (a rise in the clock after a fall does not restart the timer), host flags lows ≤ 22 (EXT ≤ 14 / highs ≤ 10) as short, so an unflagged low needs ≥ 24 clk; PRE > 0: a phase ≤ 1 step reads 1 step and the next phase includes it (host flags both). Minimum phases are asymmetric because the fall guard is armed 1 clk after the rise capture while the 4 pushes + jmp (~22 clk) run between the fall capture and the next rise guard; to measure short low pulses set `INV=1` (BIND invert: low ≥ 1 clk, high ≥ 22 clk, records high then low). A phase shorter than the minimum (1 clk high, 22 clk low; EXT 10 / 14) is captured late and reads below the minimum (length unknown); pulses < 1 clk may vanish and merge their neighbours; range per phase 65 535 steps (1.31 ms / 21 ms / 335 ms), longer = over range (T = 0) unless EXT = 1; EXT: an edge 0–13 clk after a wrap is −12…+13.5 clk; PRE > 0: ±(step / 2 + 1 clk); sustained rate = host link | meter.s header, D222 |
| 18 | max input 7.1 MHz (period ≥ 7 clk); at 6–7 clk one edge per window may be lost unreported, faster inputs lose edges with evt 2; pulses < 1 clk (20 ns) vanish and inputs > 25 MHz alias **silently** (wrong count, no report); 2^20 edges per window (100 ms only up to 10.4 MHz); gap between windows (handler + 8 clk or one step) is not counted | freq.s header, D222 |
| 19 | leader mark ≥ 6.75 ms, leader space ≥ 1.69 ms (shorter: ignored silently); a 0 needs space ≤ 0.84 ms < space + next mark, a 1 needs space > 0.84 ms (±20 % holds); a frame with a missing mark end for 3 ms is dropped (evt 2); complements are not checked on chip (host); NEC only (no RC5) | nec.s header, D223 |

<a id="fam-pulse"></a>

### 3.12 Pulse, LED and motor

In the brief: no. Diagram: [ws2812](../diagrams/03_protocols/ws2812.light.svg). Wiring: [ws2812](WIRING.md#wire-ws2812), [buf5](WIRING.md#wire-buf5), [ir](WIRING.md#wire-ir), [div5](WIRING.md#wire-div5). Signals and waveforms: [WAVEFORMS](WAVEFORMS.md#3-signals-per-protocol).

**Programs, demos and tests**

| Protocol | Role | Program | Host example | Tests (ISS / RTL / GL) | Sigrok decoder |
|---|---|---|---|---|---|
| WS2812 LED stream | controller (TX) | [ws2812.s](spec/programs/ws2812.s#L2) | [ws2812.py](../host/examples/ws2812.py) | ISS: [test_extras_pulse.py](../sw/tests/test_extras_pulse.py#L90), [test_first.py](../sw/tests/test_first.py#L168), [test_hostlink.py](../sw/tests/test_hostlink.py), +2 more<br>RTL: [test_extras.py](../test/test_extras.py#L137), [test_ws2812.py](../test/test_ws2812.py#L112), [test_uart.py](../test/test_uart.py#L622)<br>GL: 4 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L60)) | rgb_led_ws281x ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check), 1 fail F7) |
| SK6812 LED stream (ws2812 QUAD=1) | controller (TX) | option of [ws2812.s](spec/programs/ws2812.s) | none | ISS: [test_extras_pulse.py](../sw/tests/test_extras_pulse.py)<br>RTL: [test_extras.py](../test/test_extras.py#L137)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L60)) | rgb_led_ws281x ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check), 1 fail F6) |
| APA102 / SK9822 LED chain | controller (TX) | [apa102.s](spec/programs/apa102.s#L2) | none (library only: [extras_layers.py](../host/extras_layers.py)) | ISS: [test_extras_pulse.py](../sw/tests/test_extras_pulse.py#L143)<br>RTL: [test_extras.py](../test/test_extras.py#L153)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L61)) | spi ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| DShot150 / 300 / 600 | controller (TX) | [dshot.s](spec/programs/dshot.s#L2) | none (library only: [extras_layers.py](../host/extras_layers.py)) | ISS: [test_extras_pulse.py](../sw/tests/test_extras_pulse.py#L28)<br>RTL: [test_extras.py](../test/test_extras.py#L126)<br>GL: 3 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L51)) | none ([not covered](VERIFICATION.md#not-covered)) |
| PWM / servo | controller (TX) | [pwm.s](spec/programs/pwm.s#L3) | none (library only: [extras_layers.py](../host/extras_layers.py)) | ISS: [test_extras_meas.py](../sw/tests/test_extras_meas.py#L25)<br>RTL: [test_extras.py](../test/test_extras.py#L184)<br>GL: 2 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L56)) | pwm ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check), and servo, line 49) |
| PPM (RC) generate | controller (TX) | [ppm.s](spec/programs/ppm.s#L3) | none (library only: [extras_layers.py](../host/extras_layers.py)) | ISS: [test_extras_meas.py](../sw/tests/test_extras_meas.py#L25)<br>RTL: [test_extras.py](../test/test_extras.py#L184)<br>GL: 2 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L55)) | none ([not covered](VERIFICATION.md#not-covered)) |
| Quadrature encoder decode | peer (RX) | [quad.s](spec/programs/quad.s#L2) | none (library only: [extras_layers.py](../host/extras_layers.py)) | ISS: [test_extras_meas.py](../sw/tests/test_extras_meas.py#L25)<br>RTL: [test_extras.py](../test/test_extras.py#L203)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L64)) | graycode ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| Quadrature encoder generate | peer (TX) | [quad_gen.s](spec/programs/quad_gen.s#L2) | none (library only: [extras_layers.py](../host/extras_layers.py)) | ISS: [test_extras_meas.py](../sw/tests/test_extras_meas.py#L25)<br>RTL: [test_extras.py](../test/test_extras.py#L203)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L64)) | graycode ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| Step / direction pulses | controller (TX) | [stepdir.s](spec/programs/stepdir.s#L2) | none (library only: [f11_layers.py](../host/f11_layers.py)) | ISS: [test_f11_motion.py](../sw/tests/test_f11_motion.py#L28)<br>RTL: [test_f11.py](../test/test_f11.py#L104)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L68)) | stepper_motor ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| Infrared TX with carrier | peer (TX) | [ir_tx.s](spec/programs/ir_tx.s#L3) | none (library only: [extras_layers.py](../host/extras_layers.py)) | ISS: [test_extras_pulse.py](../sw/tests/test_extras_pulse.py#L201)<br>RTL: [test_extras.py](../test/test_extras.py#L167)<br>GL: 2 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L53)) | ir_nec, ir_rc5, ir_rc6 ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| Infrared RX (demodulated) | peer (RX) | [ir_rx.s](spec/programs/ir_rx.s#L3) | none (library only: [extras_layers.py](../host/extras_layers.py)) | ISS: [test_extras_pulse.py](../sw/tests/test_extras_pulse.py#L201)<br>RTL: [test_extras.py](../test/test_extras.py#L167)<br>GL: 2 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L53)) | ir_nec, ir_rc5, ir_rc6 ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| HC-SR04 ultrasonic | controller (measuring side) | [hcsr04.s](spec/programs/hcsr04.s#L2) | none (library only: [extras_layers.py](../host/extras_layers.py)) | ISS: [test_extras_meas.py](../sw/tests/test_extras_meas.py#L341)<br>RTL: [test_extras.py](../test/test_extras.py#L218)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L65)) | none ([not covered](VERIFICATION.md#not-covered)) |
| HC-SR04 sensor emulator | target | [hcsr04_dev.s](spec/programs/hcsr04_dev.s#L3) | none (library only: [extras_layers.py](../host/extras_layers.py)) | ISS: [test_extras_meas.py](../sw/tests/test_extras_meas.py#L341)<br>RTL: [test_extras.py](../test/test_extras.py#L218)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L65)) | none ([not covered](VERIFICATION.md#not-covered)) |

**Using the programs**

| # | File | Protocol, role | Batch | Words | Engines (default) | Pads (default) | `-D` options | Host → chip | Chip → host, events | Host example |
|---|---|---|---|---|---|---|---|---|---|---|
| 7 | [ws2812.s](spec/programs/ws2812.s) | WS2812 / SK6812 | 2 | 9 | 1 (E0) | DOUT `uo_out[2]` | `ENG`, `ORG` | 3 bytes per LED (G, R, B) as one burst; pause ≥ 280 µs latches | - | [ws2812.py](../host/examples/ws2812.py) |
| 66 | [dshot.s](spec/programs/dshot.s) ([design note](spec/programs/extras_design.md)) | DShot150 / 300 / 600 transmit | added after 18 Nov; ISS + RTL lockstep; not on hardware | 22 | 1 (E0) | `uo_out[6]` (`DPIN`) | `RATE`, `CLK_HZ`, `DPIN`, `ENG`, `ORG` | 2 bytes per frame (value << 4) | - | [extras_layers.py](../host/extras_layers.py) |
| 67 | [ws2812.s](spec/programs/ws2812.s) ([design note](spec/programs/extras_design.md)) | SK6812 timing (`QUAD=1`) | added after 18 Nov; ISS + RTL lockstep; not on hardware | 10 | 1 (E0) | DOUT `uo_out[2]` | `QUAD` | 4 bytes per LED (G, R, B, W) | - | [extras_layers.py](../host/extras_layers.py) |
| 68 | [apa102.s](spec/programs/apa102.s) ([design note](spec/programs/extras_design.md)) | APA102 / SK9822 LED chain | added after 18 Nov; ISS + RTL lockstep; not on hardware | 34 | 1 (E0) | CKI `uo_out[6]`, DI `uo_out[7]` | `HALF`, `ENG`, `ORG` | LED count (2), then 4 bytes per LED | - | [extras_layers.py](../host/extras_layers.py) |
| 69 | [ir_tx.s](spec/programs/ir_tx.s) ([design note](spec/programs/extras_design.md)) | Infrared transmit with carrier | added after 18 Nov; ISS + RTL lockstep; not on hardware | 15 | 1 (E0) | `uo_out[6]` (`IPIN`) | `CARRIER`, `CLK_HZ`, `IPIN` | 4 bytes per mark / space pair | - | [extras_layers.py](../host/extras_layers.py) |
| 70 | [ir_rx.s](spec/programs/ir_rx.s) ([design note](spec/programs/extras_design.md)) | Infrared receive (demodulated) | added after 18 Nov; ISS + RTL lockstep; not on hardware | 15 | 1 (E0) | `ui_in[6]` (`IPIN`) | `CLK_HZ`, `PRE`, `IPIN`, `INV` | - | 2 bytes per segment; evt 1 end of frame, 2 stuck | [extras_layers.py](../host/extras_layers.py) |
| 71 | [pwm.s](spec/programs/pwm.s) [ppm.s](spec/programs/ppm.s) [quad.s](spec/programs/quad.s) [quad_gen.s](spec/programs/quad_gen.s) ([design note](spec/programs/extras_design.md)) | PWM / servo, PPM generate; quadrature decode and generate (inputs: meter.s, freq.s) | added after 18 Nov; ISS + RTL lockstep; not on hardware | 19 / 8 / 39 / 21 | 1 each | out `uo_out[6]` (quad_gen `uo_out[7:6]`); quad A `ui_in[5]`, B `ui_in[6]` | `PERIOD`, `PRE`, `OPIN`; `PW_US`; `APIN`, `BPIN`; `STEP` | pwm: high time (2); ppm: gaps (2 per pulse); quad: any byte = read; quad_gen: direction + cycles | quad: position (2 bytes) | [extras_layers.py](../host/extras_layers.py) |
| 72 | [hcsr04.s](spec/programs/hcsr04.s) [hcsr04_dev.s](spec/programs/hcsr04_dev.s) ([design note](spec/programs/extras_design.md)) | HC-SR04 measuring side; sensor emulator | added after 18 Nov; ISS + RTL lockstep; not on hardware | 22 / 14 | 1 (E0) / 1 (E1) | TRIG / ECHO `uo_out[6]` / `ui_in[6]`; emulator `ui_in[5]` / `uo_out[7]` | `CLK_HZ`, `PRE`, `EPIN`, `TPIN` | any byte / echo width (2) | width (2); evt 1 no echo, 2 too long, 3 stuck | [extras_layers.py](../host/extras_layers.py) |
| 81 | [stepdir.s](spec/programs/stepdir.s) ([design note](spec/programs/f11_design.md)) | Step / direction generator | added after 18 Nov; ISS + RTL lockstep; not on hardware | 35 | 1 (E0) | STEP `uo_out[6]`, DIR `uo_out[7]`, ESTOP `ui_in[6]` | `PRE`, `PULSE_NS`, `DIR_NS` | per move: direction (bit 1 = re-arm after a stop), count (2), period - 1 in steps (2) | evt 1 done; pulses left (2) + evt 2 | [f11_layers.py](../host/f11_layers.py) |

**Modes and rates**

| # | Protocol, role | Batch | Modes and options | Tested configurations | Max rate (source) | Words | Engines | Program | Tests | Freeze |
|---|---|---|---|---|---|---|---|---|---|---|
| <a id="cap-7"></a>7 | WS2812 LED stream (SK6812 timing: `QUAD=1`, row 67) | 2 not designed in | any number of LEDs, 3 bytes per LED, latch by pause | 256 LEDs streamed at link B = 16: T0H 420, T1H 840, T0L 840, T1L 420 ns on every bit (±150 ns allowed); host pauses of 10/100 µs (R, G) | 794 kbit/s, fixed by the LED (R) | 9 | 1 | [ws2812.s](spec/programs/ws2812.s) | [sw](../sw/tests/test_notdesigned.py), [rtl](../test/test_ws2812.py) | before |
| <a id="cap-66"></a>66 | DShot150 / 300 / 600 transmit (dshot.s) | added after 18 Nov | CRC-4 on the chip (LFSR); no bidirectional telemetry | 150 / 300 / 600 (R); rate sweeps, back to back, late host (I) | DShot600 | 22 | 1 (E0) | [dshot.s](spec/programs/dshot.s) | [test_extras.py](../test/test_extras.py) X3, X17, X18; [test_extras_pulse.py](../sw/tests/test_extras_pulse.py) | no RTL change |
| <a id="cap-67"></a>67 | SK6812 timing (`QUAD=1`) (ws2812.s) | added after 18 Nov | T0H / T1H / T0L / T1L 300 / 600 / 900 / 600 ns; default build unchanged | two LEDs (R); long chain, late host (I) | 833 kbit/s | 10 | 1 (E0) | [ws2812.s](spec/programs/ws2812.s) | [test_extras.py](../test/test_extras.py) X4; [test_extras_pulse.py](../sw/tests/test_extras_pulse.py) | no RTL change |
| <a id="cap-68"></a>68 | APA102 / SK9822 LED chain (apa102.s) | added after 18 Nov | start frame and end clocks made on the chip, 0..65535 LEDs | 3 LEDs (R); 0..300 LEDs, late host (I) | SCK 4.17 MHz in a word (`HALF=5`: 5 MHz) | 34 | 1 (E0) | [apa102.s](spec/programs/apa102.s) | [test_extras.py](../test/test_extras.py) X5; [test_extras_pulse.py](../sw/tests/test_extras_pulse.py) | no RTL change |
| <a id="cap-69"></a>69 | Infrared transmit with carrier (ir_tx.s) | added after 18 Nov | 36..40 kHz, duty 1/3; NEC, RC5, RC6 mode 0, Sony built on the host | Sony, NEC, RC5, RC6 into ir_rx at 38 kHz (R); 36 / 40 kHz carriers, envelopes, NEC into nec.s (I) | carrier +-1 clk | 15 | 1 (E0) | [ir_tx.s](spec/programs/ir_tx.s) | [test_extras.py](../test/test_extras.py) X6, X19; [test_extras_pulse.py](../sw/tests/test_extras_pulse.py) | no RTL change |
| <a id="cap-70"></a>70 | Infrared receive (demodulated) (ir_rx.s) | added after 18 Nov | mark / space capture, 12 ms end of frame; RC5 / RC6 / Sony / NEC decode on the host | Sony, NEC, RC5, RC6 from ir_tx (R); four protocols with +-12 % jitter, +-4 % clock, cut frames, stuck input, late host (I) | segments >= 0.1 ms (+-5.12 us) | 15 | 1 (E0) | [ir_rx.s](spec/programs/ir_rx.s) | [test_extras.py](../test/test_extras.py) X6, X19; [test_extras_pulse.py](../sw/tests/test_extras_pulse.py) | no RTL change |
| <a id="cap-71"></a>71 | PWM / servo, PPM generate; quadrature decode and generate (inputs: meter.s, freq.s) (pwm.s, ppm.s, quad.s, quad_gen.s) | added after 18 Nov | PWM 50 kHz at 0.1 %, servo 20 ms; glitch-free update while the old low time >= 48 clk; PPM any channel count; quadrature 4x; tachometer = meter.s / freq.s | PWM into meter.s, PPM and its decode, tachometer (freq.s), servo, quad_gen into quad (R); duties, 0 / 100 %, tachometer (meter.s), step-rate limit (I) | quad edges >= 24 clk (about 2 M steps/s), >= 56 clk around a read | 19 / 8 / 39 / 21 | 1 each | [pwm.s](spec/programs/pwm.s) [ppm.s](spec/programs/ppm.s) [quad.s](spec/programs/quad.s) [quad_gen.s](spec/programs/quad_gen.s) | [test_extras.py](../test/test_extras.py) X7, X8, X20, X21; [test_extras_meas.py](../sw/tests/test_extras_meas.py) | no RTL change |
| <a id="cap-72"></a>72 | HC-SR04 measuring side; sensor emulator (hcsr04.s, hcsr04_dev.s) | added after 18 Nov | 10 us trigger, 450 us delay, 38 ms echoes | pair (R); against models, short trigger, no echo, stuck (I) | 5.12 us steps | 22 / 14 | 1 (E0) / 1 (E1) | [hcsr04.s](spec/programs/hcsr04.s) [hcsr04_dev.s](spec/programs/hcsr04_dev.s) | [test_extras.py](../test/test_extras.py) X9; [test_extras_meas.py](../sw/tests/test_extras_meas.py) | no RTL change |
| <a id="cap-81"></a>81 | Step / direction pulse generator (stepdir.s) | added after 18 Nov | period, count, DIR setup / hold 5 us, pulse width, ESTOP input with the pulses left, latched until a re-armed move; ramps as host move lists | `PRE=0` 1 us pulses: moves, DIR changes, ESTOP, refused and re-armed move, 64-clk period (R); `PRE` 0 / 1 / 2, rate limit at 10 / 50 / 100-clk pulses, ramp, ESTOP during a queued ramp, 43 / 48 MHz builds (I) | 781 kHz at 1 us pulses (R), 438 kHz at 2 us (I) | 35 | 1 | [stepdir.s](spec/programs/stepdir.s) | [test_f11.py](../test/test_f11.py) Y12; [test_f11_motion.py](../sw/tests/test_f11_motion.py), [f11_layers.py](../host/f11_layers.py) | no RTL change |

**Limits**

| # | Limit | Source |
|---|---|---|
| 71 | pwm.s: after a high time that leaves < 48 clk of low, one period after an update may be late by <= 48 clk | pwm.s header |
| 81 | stepdir.s: no ramp on the chip (a ramp is a list of moves with >= 10 us STEP-low pause plus the command time between them); ESTOP acts at the next pulse start (up to one period) and is only sampled there (a pulse on ESTOP between moves is not seen); the chip does not check the period (a too small one gives short pulses): host check | header |

#### Work list: Pulse, LED and motor

| # | Family | Item | Status |
|---|---|---|---|
| 9.3 | Extras | DShot150/300/600 | DONE: dshot.s 22 words, `RATE` 150 / 300 / 600, CRC-4 on the chip (LFSR); transmit only, no bidirectional telemetry; lockstep X3 (600), X17 (300), X18 (150). VERIFY (ISS only): a late second byte |
| 9.4 | Extras | SK6812 | DONE: ws2812.s `QUAD=1` 10 words, T0H / T1H / T0L / T1L 300 / 600 / 900 / 600 ns, RGBW as 4 host bytes, 833 kbit/s; default build unchanged (9 words); lockstep X4. VERIFY (ISS only): late bytes |
| 9.5 | Extras | APA102 | DONE: apa102.s 34 words, SCK 4.17 MHz within a word (`HALF=6`; 5 MHz tested), start frame and end clocks on the chip, 0..65535 LEDs; lockstep X5. VERIFY (ISS only): `HALF=5` (5 MHz), 0 LEDs and long chains, late host |
| 9.6 | Extras | IR TX with carrier | DONE: ir_tx.s 15 words, carrier 36..40 kHz, duty 1/3; NEC, RC5, RC6 mode 0, Sony envelopes built on the host; IR LED driver external; lockstep X6, X19 (38 kHz). VERIFY (ISS only): 36 / 40 kHz carriers |
| 9.7 | Extras | RC5 / RC6 / Sony RX | DONE: ir_rx.s 15 words captures mark / space lengths (+-5.12 us), RC5 / RC6 mode 0 / Sony 12, 15, 20 / NEC decoded on the host; tolerance +-8..12 % jitter and cut frames (I); demodulating receiver module external; lockstep X6 (Sony), X19 (NEC, RC5, RC6). VERIFY (ISS only): Sony 15 / 20 bit, jitter and stretch tolerance, cut frames, stuck input, late host, the 50 MHz prescale-256 build |
| 9.8 | Extras | PWM / servo / PPM / quadrature / tachometer | DONE: pwm.s 19 words (50 kHz 0.1 % steps; servo 20 ms; glitch-free updates while the old low time >= 48 clk), ppm.s 8 words, quad.s 39 words (4x count, edges >= 24 clk, >= 56 around a read), quad_gen.s 21 words; PWM / servo / PPM / tachometer input = meter.s and freq.s unchanged; lockstep X7, X8, X20 (PPM decode, tachometer with freq.s), X21 (servo, scaled clock). VERIFY (ISS only): 0 / 100 % duty and updates at high duty, tachometer with meter.s, quadrature reverse steps with reads during motion, queued reads and the step-rate limit, the 20 ms servo build at 50 MHz |
| 9.9 | Extras | HC-SR04 echo emulation | DONE: sensor emulator hcsr04_dev.s 14 words and measuring side hcsr04.s 22 words (5.12 us steps); lockstep X9 (pair, one width). VERIFY (ISS only): no echo, echo too long or stuck, a short trigger, the default prescale-256 builds |
| 11.11 | Motion | Step / direction pulse generator (programmable rate, count, direction setup) | DONE: stepdir.s 35 words (period, 0..65535 pulses per move, DIR setup / hold, pulse width, ESTOP before each pulse with the count left; the stop latches: queued moves are refused until a re-arm bit); max step rate with `PRE=0` 50 MHz / (HIGH + 14): 781 kHz at 1 us pulses (R), 438 kHz at 2 us, 2.08 MHz at 200 ns (I); ramps are lists of moves (a pause at each change); lockstep Y12. VERIFY (ISS only): the default `PRE=1` / `PRE=2` builds, count 0 |

<a id="fam-sensors"></a>

### 3.13 Sensors and encoders

In the brief: no. Diagram: [how_a_protocol_runs](../diagrams/03_protocols/how_a_protocol_runs.light.svg). Wiring: [onewire](WIRING.md#wire-onewire), [div5](WIRING.md#wire-div5), [rs422](WIRING.md#wire-rs422), [buf5](WIRING.md#wire-buf5), [psi5](WIRING.md#wire-psi5), [wiegand](WIRING.md#wire-wiegand). Signals and waveforms: [WAVEFORMS](WAVEFORMS.md#3-signals-per-protocol).

**Programs, demos and tests**

| Protocol | Role | Program | Host example | Tests (ISS / RTL / GL) | Sigrok decoder |
|---|---|---|---|---|---|
| 1-Wire (standard and overdrive) | controller | [onewire.s](spec/programs/onewire.s#L3) | none (library only: [extras_layers.py](../host/extras_layers.py)) | ISS: [test_extras_wire.py](../sw/tests/test_extras_wire.py#L62)<br>RTL: [test_extras.py](../test/test_extras.py#L93)<br>GL: 2 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L50)) | onewire_link (+ onewire_network) ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| 1-Wire scripted device | target | [onewire_dev.s](spec/programs/onewire_dev.s#L3) | none | ISS: [test_extras_wire.py](../sw/tests/test_extras_wire.py#L208)<br>RTL: [test_extras.py](../test/test_extras.py#L93)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L54)) | onewire_link ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| DHT22 reader | controller | [dht.s](spec/programs/dht.s#L2) | none (library only: [extras_layers.py](../host/extras_layers.py)) | ISS: [test_extras_wire.py](../sw/tests/test_extras_wire.py#L287)<br>RTL: [test_extras.py](../test/test_extras.py#L111)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L58)) | am230x ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| DHT22 sensor emulator | target | [dht_dev.s](spec/programs/dht_dev.s#L2) | none (library only: [extras_layers.py](../host/extras_layers.py)) | ISS: [test_extras_wire.py](../sw/tests/test_extras_wire.py#L287)<br>RTL: [test_extras.py](../test/test_extras.py#L111)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L58)) | am230x ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| HX711 24-bit ADC reader | controller | [hx711.s](spec/programs/hx711.s#L2) | none (library only: [f11_layers.py](../host/f11_layers.py)) | ISS: [test_f11_sensor.py](../sw/tests/test_f11_sensor.py#L28)<br>RTL: [test_f11.py](../test/test_f11.py#L43)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L77)) | none ([not covered](VERIFICATION.md#not-covered)) |
| HX711 emulator | target | [hx711_dev.s](spec/programs/hx711_dev.s#L2) | none (library only: [f11_layers.py](../host/f11_layers.py)) | ISS: [test_f11_sensor.py](../sw/tests/test_f11_sensor.py#L28)<br>RTL: [test_f11.py](../test/test_f11.py#L43)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L77)) | none ([not covered](VERIFICATION.md#not-covered)) |
| SSI and BiSS-C encoder | controller (master) | [ssi.s](spec/programs/ssi.s#L2) | none (library only: [f11_layers.py](../host/f11_layers.py)) | ISS: [test_f11_encoder.py](../sw/tests/test_f11_encoder.py#L34)<br>RTL: [test_f11.py](../test/test_f11.py#L161)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L76)) | none ([not covered](VERIFICATION.md#not-covered)) |
| SSI / BiSS-C encoder emulator | target | [ssi_enc.s](spec/programs/ssi_enc.s#L2) | none (library only: [f11_layers.py](../host/f11_layers.py)) | ISS: [test_f11_encoder.py](../sw/tests/test_f11_encoder.py#L34)<br>RTL: [test_f11.py](../test/test_f11.py#L161)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L76)) | none ([not covered](VERIFICATION.md#not-covered)) |
| SENT (SAE J2716) | peer (RX, ECU side) | [sent_rx.s](spec/programs/sent_rx.s#L2) | none (library only: [extras_layers.py](../host/extras_layers.py)) | ISS: [test_extras_bus.py](../sw/tests/test_extras_bus.py#L407)<br>RTL: [test_extras.py](../test/test_extras.py#L275)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L47)) | none ([not covered](VERIFICATION.md#not-covered)) |
| SENT (SAE J2716) | peer (TX, sensor side) | [sent_tx.s](spec/programs/sent_tx.s#L3) | none (library only: [extras_layers.py](../host/extras_layers.py)) | ISS: [test_extras_bus.py](../sw/tests/test_extras_bus.py#L407)<br>RTL: [test_extras.py](../test/test_extras.py#L262)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L46)) | none ([not covered](VERIFICATION.md#not-covered)) |
| PSI5 | peer (TX, sensor side) | [psi5_tx.s](spec/programs/psi5_tx.s#L4) | none (library only: [f12_layers.py](../host/f12_layers.py)) | ISS: [test_f12_psi5.py](../sw/tests/test_f12_psi5.py#L14)<br>RTL: [test_f12.py](../test/test_f12.py#L38)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L80)) | none ([not covered](VERIFICATION.md#not-covered)) |
| PSI5 | peer (RX, ECU side) | [psi5_rx.s](spec/programs/psi5_rx.s#L3) | none (library only: [f12_layers.py](../host/f12_layers.py)) | ISS: [test_f12_psi5.py](../sw/tests/test_f12_psi5.py#L14)<br>RTL: [test_f12.py](../test/test_f12.py#L38)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L80)) | none ([not covered](VERIFICATION.md#not-covered)) |
| Wiegand | peer (TX) | [wiegand_tx.s](spec/programs/wiegand_tx.s#L2) | none (library only: [extras_layers.py](../host/extras_layers.py)) | ISS: [test_extras_bus.py](../sw/tests/test_extras_bus.py#L577)<br>RTL: [test_extras.py](../test/test_extras.py#L290)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L48)) | wiegand ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| Wiegand | peer (RX) | [wiegand_rx.s](spec/programs/wiegand_rx.s#L2) | none (library only: [extras_layers.py](../host/extras_layers.py)) | ISS: [test_extras_bus.py](../sw/tests/test_extras_bus.py#L577)<br>RTL: [test_extras.py](../test/test_extras.py#L290)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L48)) | wiegand ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |

**Using the programs**

| # | File | Protocol, role | Batch | Words | Engines (default) | Pads (default) | `-D` options | Host → chip | Chip → host, events | Host example |
|---|---|---|---|---|---|---|---|---|---|---|
| 64 | [onewire.s](spec/programs/onewire.s) [onewire_dev.s](spec/programs/onewire_dev.s) ([design note](spec/programs/extras_design.md)) | 1-Wire master; scripted 1-Wire device | added after 18 Nov; ISS + RTL lockstep; not on hardware | 56 / 30 | 1 (E0) / 1 (E1) | DQ `uio[4]` od / `uio[7]` od | `DQPAD`, `OD` (device), `ENG`, `ORG` | master: command bytes (reset, 1..8 slots, CRC read, timing set); device: reply bytes | slot bytes, CRC byte; evt 1 presence, 2 none, 3 stuck / device: bytes on the wire, evt 1 reset | [extras_layers.py](../host/extras_layers.py) |
| 65 | [dht.s](spec/programs/dht.s) [dht_dev.s](spec/programs/dht_dev.s) ([design note](spec/programs/extras_design.md)) | DHT22 reader; DHT22 sensor emulator | added after 18 Nov; ISS + RTL lockstep; not on hardware | 45 / 43 | 1 (E0) / 1 (E1) | DATA `uio[4]` od / `uio[7]` od | `CLK_HZ`, `DPAD`, `ENG`, `ORG` | reader: any byte; emulator: 5 bytes per read | reader: 5 bytes + evt 1; evt 2 no response, 3 frame cut, 4 stuck; emulator: evt 1 = short frame dropped | [extras_layers.py](../host/extras_layers.py) |
| 75 | [sent_rx.s](spec/programs/sent_rx.s) [sent_tx.s](spec/programs/sent_tx.s) ([design note](spec/programs/extras_design.md)) | SENT receive; SENT transmit | added after 18 Nov; ISS + RTL lockstep; not on hardware | 77 / 58 | 1 each (one shared LFSR: not both on a chip) | RX `ui_in[6]` / TX `uo_out[6]` | `TICK_NS`, `NIB`, `PAUSE`, `CLK_HZ` | TX: status + data nibbles; evt 1 = late byte, frame spoiled | RX: nibbles; evt 1 CRC ok, 2 bad, 3 bad pulse | [extras_layers.py](../host/extras_layers.py) |
| 76 | [wiegand_tx.s](spec/programs/wiegand_tx.s) [wiegand_rx.s](spec/programs/wiegand_rx.s) ([design note](spec/programs/extras_design.md)) | Wiegand transmit; receive | added after 18 Nov; ISS + RTL lockstep; not on hardware | 19 / 45 | 1 (E0) / 1 (E1) | D0 / D1 out `uo_out[7:6]`, in `ui_in[6:5]` | `INTERVAL_US`, `PULSE_US`, `END_US`, `APIN`, `BPIN` | bit count, bytes | bytes, rest, count, evt 1; evt 2 both low, 3 stuck, 4 report was late | [extras_layers.py](../host/extras_layers.py) |
| 78 | [hx711.s](spec/programs/hx711.s), [hx711_dev.s](spec/programs/hx711_dev.s) ([design note](spec/programs/f11_design.md)) | HX711 ADC reader; ADC emulator | added after 18 Nov; ISS + RTL lockstep; not on hardware | 46; 38 | 1 each | reader SCK `uo_out[6]`, DOUT `ui_in[6]`; emulator SCK `ui_in[5]`, DOUT `uo_out[7]` | `HALF`, `PRE`, `TO_US`, `PD_US`; `QUIET_US` | reader: 1 / 2 / 3 read (A128 / B32 / A64 next), 0 power down; emulator: 3 bytes per conversion, LSB first | reader: 3 bytes MSB first + evt 1, or evt 2..5; emulator: clock count, evt 1 power-down, evt 2 cut | [f11_layers.py](../host/f11_layers.py) |
| 83 | [ssi.s](spec/programs/ssi.s), [ssi_enc.s](spec/programs/ssi_enc.s) ([design note](spec/programs/f11_design.md)) | SSI / BiSS-C master; encoder emulator | added after 18 Nov; ISS + RTL lockstep; not on hardware | 69; 18 | 1 each | master MA `uo_out[6]`, SLO `ui_in[6]`; emulator MA `ui_in[5]`, SLO `uo_out[7]` | `HALF`, `TO_US`, `NACK`, `NSTART`; `TM_US` | master: k, or 0x80 + k (BiSS); emulator: one frame's bit string | 6 bytes + evt 1, or evt 2..6; emulator: evt 1 per frame | [f11_layers.py](../host/f11_layers.py) |
| 92 | [psi5_tx.s](spec/programs/psi5_tx.s) ([design note](spec/programs/f12_design.md)) | PSI5 sensor | added after 18 Nov; ISS + RTL lockstep; not on hardware | 17–28 | 1 (E0) | out `uo_out[6]`, sync `ui_in[6]` | `BAUD`, `NBITS`, `SYNC`, `SLOT_US` | ceil(NBITS / 8) bytes per frame (`psi5_frame`) | evt 1 sent | [f12_layers.py](../host/f12_layers.py) |
| 93 | [psi5_rx.s](spec/programs/psi5_rx.s) ([design note](spec/programs/f12_design.md)) | PSI5 ECU receiver | added after 18 Nov; ISS + RTL lockstep; not on hardware | 31–37 | 1 (E1) | in `ui_in[6]` | `BAUD`, `NBITS` | - | bytes, evt 1 frame, 2 error (`psi5_parse`) | [f12_layers.py](../host/f12_layers.py) |

**Modes and rates**

| # | Protocol, role | Batch | Modes and options | Tested configurations | Max rate (source) | Words | Engines | Program | Tests | Freeze |
|---|---|---|---|---|---|---|---|---|---|---|
| <a id="cap-64"></a>64 | 1-Wire master; scripted 1-Wire device (onewire.s, onewire_dev.s) | added after 18 Nov | standard and overdrive, reset / presence / stuck low, CRC-8 on the shared LFSR; Search ROM and timing on the host; the device does not emulate Search ROM | pair in overdrive, no presence, overdrive Search ROM of 2 devices (R); Read ROM, scratchpad, standard-speed search, slave extremes, stuck, bad CRC (I) | 14.2 kbit/s standard, 116 kbit/s overdrive (I) | 56 / 30 | 1 (E0) / 1 (E1) | [onewire.s](spec/programs/onewire.s) [onewire_dev.s](spec/programs/onewire_dev.s) | [test_extras.py](../test/test_extras.py) X1, X16; [test_extras_wire.py](../sw/tests/test_extras_wire.py) | no RTL change |
| <a id="cap-65"></a>65 | DHT22 reader; DHT22 sensor emulator (dht.s, dht_dev.s) | added after 18 Nov | start pulse, 40 bits, timeouts; checksum and scaling on the host | pair (R); model sensor with timing extremes, missing bit, stuck; emulator against a model host (I) | sensor-limited (one read per 2 s) | 45 / 43 | 1 (E0) / 1 (E1) | [dht.s](spec/programs/dht.s) [dht_dev.s](spec/programs/dht_dev.s) | [test_extras.py](../test/test_extras.py) X2; [test_extras_wire.py](../sw/tests/test_extras_wire.py) | no RTL change |
| <a id="cap-75"></a>75 | SENT receive; SENT transmit (sent_rx.s, sent_tx.s) | added after 18 Nov | tick 3..90 us, sync calibration, CRC-4 on the LFSR, pause pulse; no slow serial channel | TX and RX against reference waveforms (R); tick +-20 %, jitter, 1..6 nibbles, 90 us, TX waveform into RX (I) | 3 us tick | 77 / 58 | 1 each (one shared LFSR: not both on a chip) | [sent_rx.s](spec/programs/sent_rx.s) [sent_tx.s](spec/programs/sent_tx.s) | [test_extras.py](../test/test_extras.py) X12, X13; [test_extras_bus.py](../sw/tests/test_extras_bus.py) | no RTL change |
| <a id="cap-76"></a>76 | Wiegand transmit; receive (wiegand_tx.s, wiegand_rx.s) | added after 18 Nov | 1..255 bits; 26 / 34-bit parity on the host | pair, 26 bit (R); lengths, pulse 12 clk at 64 clk spacing, faults (I) | bit spacing >= 4 us | 19 / 45 | 1 (E0) / 1 (E1) | [wiegand_tx.s](spec/programs/wiegand_tx.s) [wiegand_rx.s](spec/programs/wiegand_rx.s) | [test_extras.py](../test/test_extras.py) X14; [test_extras_bus.py](../sw/tests/test_extras_bus.py) | no RTL change |
| <a id="cap-78"></a>78 | HX711 24-bit ADC reader and emulator (hx711.s, hx711_dev.s) | added after 18 Nov | A128 / B32 / A64, ready timeout up to 335 ms, power-down and wake, stuck-DOUT event; emulator counts the clocks and detects power-down | pair: read, power-down, wake (R); all gains, extreme values, timeout, stuck line, cut frame (I) | SCK 2.5 MHz reader (`HALF=10`, I); emulator follows 5-clk phases (I, one phase) | 46; emulator 38 | 1 each | [hx711.s](spec/programs/hx711.s), [hx711_dev.s](spec/programs/hx711_dev.s) | [test_f11.py](../test/test_f11.py) Y4; [test_f11_sensor.py](../sw/tests/test_f11_sensor.py) | no RTL change |
| <a id="cap-83"></a>83 | SSI and BiSS-C encoder master; encoder emulator (ssi.s, ssi_enc.s) | added after 18 Nov | k = 1..48 bits per command; BiSS ACK and start search; timeout checked; gray / binary, nE / nW, CRC-6 on the host; emulator replays the host's bit string with a 20 us timeout and drops what a short read left | pair, 26-bit SSI and BiSS, no slave (R); 1..48 bits, BiSS 8..39 position bits, ACK 1..199 clocks, round trip, error events, short read of a 24..96 bit string (I) | MA 1.38 MHz (`HALF=18`, I), 1 MHz (R) | 69; emulator 18 | 1 each | [ssi.s](spec/programs/ssi.s), [ssi_enc.s](spec/programs/ssi_enc.s) | [test_f11.py](../test/test_f11.py) Y3; [test_f11_encoder.py](../sw/tests/test_f11_encoder.py), [f11_layers.py](../host/f11_layers.py) | no RTL change |
| <a id="cap-92"></a>92 | PSI5 sensor transmitter (psi5_tx.s) | added after 18 Nov | two start bits, Manchester, 9..31 bits, frame gap, sync time slot | 189 kbit/s with CRC (R); 125 / 189 kbit/s, parity, sync slots (I) | 1.67 Mbit/s (I) | 25 (28 with SYNC) | 1 | [psi5_tx.s](spec/programs/psi5_tx.s) | [test_f12.py](../test/test_f12.py) Z2; [test_f12_psi5.py](../sw/tests/test_f12_psi5.py), [f12_layers.py](../host/f12_layers.py) | no RTL change |
| <a id="cap-93"></a>93 | PSI5 ECU receiver (psi5_rx.s) | added after 18 Nov | clock recovery, code and length errors; parity / CRC-3 on the host | 189 kbit/s with CRC (R); rate +-5 %, jitter, 0.4-bit gap, error cases (I) | 1.85 Mbit/s (I) | 37 | 1 | [psi5_rx.s](spec/programs/psi5_rx.s) | [test_f12.py](../test/test_f12.py) Z2; [test_f12_psi5.py](../sw/tests/test_f12_psi5.py), [f12_layers.py](../host/f12_layers.py) | no RTL change |

**Limits**

| # | Limit | Source |
|---|---|---|
| 64 | onewire_dev.s answers from a host-queued script: Search ROM is not emulated (the master's choices arrive too late for a host answer) | onewire_dev.s header |
| 75 | sent_rx.s and sent_tx.s each own the shared LFSR: one of them per chip; no slow serial channel | headers |
| 78 | hx711.s: a 5 V module needs a divider on DOUT; after power-up at 10 SPS the first read times out (400 ms > 335 ms), repeat it. hx711_dev.s: a frame ends only after 62 us without an SCK edge; a power-down with no conversion queued is reported with the next bytes | headers |
| 83 | ssi.s: no line-delay compensation (round trip <= 2 x HALF - 5 clk, 900 ns at 1 MHz), no CDM or register channel; RS-422 transceivers external; the MA pad is low from reset until the program drives it, which a connected encoder sees as one clock edge. ssi_enc.s: after a short read the host must keep delivering a long string's bytes within `TM_US` of each other | headers |
| 92, 93 | written from secondary sources (standard text not read); the current-loop transmitter, comparator and sensor supply are external; no multi-sensor bus timing beyond one slot | f12_design.md |

#### Work list: Sensors and encoders

| # | Family | Item | Status |
|---|---|---|---|
| 9.1 | Extras | 1-Wire (ROM search, CRC-8) | DONE: master onewire.s 56 words (reset / presence / stuck low, 1..8 bit slots, CRC-8 on the shared LFSR; standard 14.2 kbit/s, overdrive 116 kbit/s; Search ROM and timing set in host/extras_layers.py); scripted device onewire_dev.s 30 words (Search ROM not emulated); lockstep X1 (overdrive, pair on one chip), X16 (no presence, standard reset and write, overdrive Search ROM of 2 devices). VERIFY (ISS only): standard-speed read and Search ROM, the stuck-low event, 2..7-bit words, onewire_dev.s at standard speed and after an abandoned read, late host |
| 9.2 | Extras | DHT22 | DONE: reader dht.s 45 words (40 bits, no response / cut / stuck events, checksum on the host); sensor emulator dht_dev.s 43 words; lockstep X2 (pair, one good read). VERIFY (ISS only): the reader's no-response / cut / stuck timeouts, a bad checksum, the emulator's short-frame drop, late host |
| 9.12 | Extras | SENT | DONE: receiver sent_rx.s 77 words (tick 3..90 us, sync calibration +-20 %, CRC-4 on the LFSR), transmitter sent_tx.s 58 words; one LFSR: not both on one chip; slow serial channel not decoded; lockstep X12, X13 (6 nibbles, 3 us tick and +15 %, a CRC error). VERIFY (ISS only): other `NIB` and tick values, pause pulses, long-pulse and calibration rejects, a late transmit byte, a late receive host |
| 9.13 | Extras | Wiegand | DONE: wiegand_tx.s 19 words, wiegand_rx.s 45 words (any length up to 255 bits, 26 / 34-bit parity on the host, both-low and stuck events); level shifting external; lockstep X14 (26 bit). VERIFY (ISS only): 34-bit and other lengths, both-low and stuck events, late host, the 50 MHz default builds |
| 11.3 | Encoder | SSI / BiSS-C absolute encoder: master (clock, ACK / start / CDS, data, CRC-6) and encoder emulator | DONE: master ssi.s 69 words (SSI and BiSS-C, k = 1..48 bits per command, ACK / start search, slave-timeout check, six error events), MA 1 MHz default, 1.38 MHz at `HALF=18` (I), round trip <= 2 HALF - 5 clk; gray code, error / warning and CRC-6 (0x43, inverted) checked on the host; encoder emulator ssi_enc.s 18 words (host gives the wire bit string; MA half >= 10 clk, I; the unread tail of a string is dropped after a short read); lockstep Y3 (pair, SSI and BiSS 26 bit, no-slave event). VERIFY (ISS only): other widths and `HALF`, events 2 / 3 / 4 / 6, delayed data, short read. Not built: CDM (MA stays high), BiSS register channel, line-delay compensation (a fast BiSS rate needs it) |
| 11.4 | Sensor | HX711 24-bit ADC reader (gain / channel pulses, power-down) and emulator | DONE: reader hx711.s 46 words (ready wait + timeout, 25 / 26 / 27 clocks, power-down, stuck DOUT), SCK 500 kHz default, 2.5 MHz at `HALF=10` (the part's 0.2 us minimum, I); emulator hx711_dev.s 38 words; lockstep Y4 (pair, gain B32, power-down and wake). VERIFY (ISS only): A64, timeout / stuck / bad-command events, `HALF` other than 50, the emulator's cut frame |
| 12.2 | Sensor | PSI5 sensor (Manchester transmitter) and ECU receiver, 125 / 189 kbit/s | DONE: psi5_tx.s 25 words (`SYNC=1`: 28, one frame per sync pulse at `SLOT_US`), psi5_rx.s 37 words; 9..31 bits per frame, parity / CRC-3 on the host; up to 1.67 Mbit/s TX, 1.85 Mbit/s RX (I); lockstep Z2 (189 kbit/s, 10 data + CRC). Current-loop transmitter, comparator and supply external. Source: secondary only (instrument-vendor application note, search extracts of spec copies); the PSI5 standard text was not read. VERIFY (ISS only): 125 kbit/s, parity frames, sync slot, errors |

<a id="fam-other"></a>

### 3.14 Other buses and links

In the brief: no. Diagram: [how_a_protocol_runs](../diagrams/03_protocols/how_a_protocol_runs.light.svg). Wiring: [dali](WIRING.md#wire-dali), [cec](WIRING.md#wire-cec), [j1850](WIRING.md#wire-j1850), [i2s](WIRING.md#wire-i2s), [spdif](WIRING.md#wire-spdif), [od_one](WIRING.md#wire-od_one), [rs422](WIRING.md#wire-rs422), [spw](WIRING.md#wire-spw). Signals and waveforms: [WAVEFORMS](WAVEFORMS.md#3-signals-per-protocol).

**Programs, demos and tests**

| Protocol | Role | Program | Host example | Tests (ISS / RTL / GL) | Sigrok decoder |
|---|---|---|---|---|---|
| DALI | controller (master) | [dali.s](spec/programs/dali.s#L2) | none (library only: [extras_layers.py](../host/extras_layers.py)) | ISS: [test_extras_bus.py](../sw/tests/test_extras_bus.py#L25)<br>RTL: [test_extras.py](../test/test_extras.py#L230)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L44)) | dali ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| DALI control gear | target | [dali_gear.s](spec/programs/dali_gear.s#L2) | none (library only: [extras_layers.py](../host/extras_layers.py)) | ISS: [test_extras_bus.py](../sw/tests/test_extras_bus.py#L25)<br>RTL: [test_extras.py](../test/test_extras.py#L230)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L44)) | dali ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| HDMI-CEC | controller (initiator) | [cec_init.s](spec/programs/cec_init.s#L3) | none (library only: [extras_layers.py](../host/extras_layers.py)) | ISS: [test_extras_bus.py](../sw/tests/test_extras_bus.py#L192)<br>RTL: [test_extras.py](../test/test_extras.py#L249)<br>GL: 2 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L45)) | cec ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| HDMI-CEC | target (follower) | [cec_fol.s](spec/programs/cec_fol.s#L3) | none (library only: [extras_layers.py](../host/extras_layers.py)) | ISS: [test_extras_bus.py](../sw/tests/test_extras_bus.py#L192)<br>RTL: [test_extras.py](../test/test_extras.py#L249)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L45)) | cec ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| SAE J1850 VPW | peer (node) | [j1850_vpw.s](spec/programs/j1850_vpw.s#L2) | none (library only: [f11_layers.py](../host/f11_layers.py)) | ISS: [test_f11_j1850.py](../sw/tests/test_f11_j1850.py#L90)<br>RTL: [test_f11.py](../test/test_f11.py#L447)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L74)) | none ([not covered](VERIFICATION.md#not-covered)) |
| SAE J1850 PWM | peer (node) | [j1850_pwm.s](spec/programs/j1850_pwm.s#L2) | none (library only: [f11_layers.py](../host/f11_layers.py)) | ISS: [test_f11_j1850.py](../sw/tests/test_f11_j1850.py#L320)<br>RTL: [test_f11.py](../test/test_f11.py#L453)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L75)) | none ([not covered](VERIFICATION.md#not-covered)) |
| I2S 16-bit stereo, optional receive | controller | [i2s.s](spec/programs/i2s.s#L2) | none (library only: [extras_layers.py](../host/extras_layers.py)) | ISS: [test_extras_bus.py](../sw/tests/test_extras_bus.py#L743)<br>RTL: [test_extras.py](../test/test_extras.py#L305)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L49)) | i2s ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| S/PDIF (IEC 60958) | peer (TX) | [spdif_tx.s](spec/programs/spdif_tx.s#L2) | none (library only: [f11_layers.py](../host/f11_layers.py)) | ISS: [test_f11_audio.py](../sw/tests/test_f11_audio.py#L32)<br>RTL: [test_f11.py](../test/test_f11.py#L139)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L78)) | spdif ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| S/PDIF (IEC 60958) | peer (RX) | [spdif_rx.s](spec/programs/spdif_rx.s#L1) | none (library only: [f12_layers.py](../host/f12_layers.py)) | ISS: [test_f12_spdif.py](../sw/tests/test_f12_spdif.py#L16)<br>RTL: [test_f12.py](../test/test_f12.py#L226), [Z12](../test/test_f12.py#L243)<br>GL: Z11, Z12 pass (local `make gl-local`, Gate 2 netlist; not in the Gate 2 report) | spdif ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| TM1637 display driver with keyscan | controller | [tm1637.s](spec/programs/tm1637.s#L2) | none (library only: [f11_layers.py](../host/f11_layers.py)) | ISS: [test_f11_display.py](../sw/tests/test_f11_display.py#L26)<br>RTL: [test_f11.py](../test/test_f11.py#L90)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L67)) | none ([not covered](VERIFICATION.md#not-covered)) |
| IRIG-B DC level shift | peer (TX) | [irig_tx.s](spec/programs/irig_tx.s#L4) | none (library only: [f12_layers.py](../host/f12_layers.py)) | ISS: [test_f12_irig.py](../sw/tests/test_f12_irig.py#L21)<br>RTL: [test_f12.py](../test/test_f12.py#L28)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L79)) | none ([not covered](VERIFICATION.md#not-covered)) |
| IRIG-B DC level shift | peer (RX) | [irig_rx.s](spec/programs/irig_rx.s#L3) | none (library only: [f12_layers.py](../host/f12_layers.py)) | ISS: [test_f12_irig.py](../sw/tests/test_f12_irig.py#L21)<br>RTL: [test_f12.py](../test/test_f12.py#L28)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L79)) | none ([not covered](VERIFICATION.md#not-covered)) |
| SMPTE LTC | peer (TX) | [ltc_tx.s](spec/programs/ltc_tx.s#L3) | none (library only: [f12_layers.py](../host/f12_layers.py)) | ISS: [test_f12_ltc.py](../sw/tests/test_f12_ltc.py#L60)<br>RTL: [test_f12.py](../test/test_f12.py#L181)<br>GL: Z9 pass (local `make gl-local`, Gate 2 netlist; not in the Gate 2 report) | none ([not covered](VERIFICATION.md#not-covered)) |
| SMPTE LTC | peer (RX) | [ltc_rx.s](spec/programs/ltc_rx.s#L3) | none (library only: [f12_layers.py](../host/f12_layers.py)) | ISS: [test_f12_ltc.py](../sw/tests/test_f12_ltc.py#L95)<br>RTL: [test_f12.py](../test/test_f12.py#L181), [Z10](../test/test_f12.py#L198)<br>GL: Z9, Z10 pass (local `make gl-local`, Gate 2 netlist; not in the Gate 2 report) | none ([not covered](VERIFICATION.md#not-covered)) |
| SpaceWire burst | peer (TX) | [spw_tx.s](spec/programs/spw_tx.s#L2) | none (library only: [f12_layers.py](../host/f12_layers.py)) | ISS: [test_f12_spw.py](../sw/tests/test_f12_spw.py#L28)<br>RTL: [test_f12.py](../test/test_f12.py#L67)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L82)) | none ([not covered](VERIFICATION.md#not-covered)) |
| SpaceWire bit receiver | peer (RX) | [spw_rx.s](spec/programs/spw_rx.s#L2) | none (library only: [f12_layers.py](../host/f12_layers.py)) | ISS: [test_f12_spw.py](../sw/tests/test_f12_spw.py#L28)<br>RTL: [test_f12.py](../test/test_f12.py#L67)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L82)) | none ([not covered](VERIFICATION.md#not-covered)) |

**Using the programs**

| # | File | Protocol, role | Batch | Words | Engines (default) | Pads (default) | `-D` options | Host → chip | Chip → host, events | Host example |
|---|---|---|---|---|---|---|---|---|---|---|
| 73 | [dali.s](spec/programs/dali.s) [dali_gear.s](spec/programs/dali_gear.s) ([design note](spec/programs/extras_design.md)) | DALI master; DALI control gear | added after 18 Nov; ISS + RTL lockstep; not on hardware | 54 / 58 | 1 (E0) / 1 (E1) | TX / RX `uo_out[6]` / `ui_in[6]`; gear `uo_out[7]` / `ui_in[5]` | `CLK_HZ`, `PRE`, `RPIN` | master: data, address; gear: reply byte | master: byte + evt 2, or evt 1 / 3 / 4; gear: data, address; evt 3 | [extras_layers.py](../host/extras_layers.py) |
| 74 | [cec_init.s](spec/programs/cec_init.s) [cec_fol.s](spec/programs/cec_fol.s) ([design note](spec/programs/extras_design.md)) | HDMI-CEC initiator; follower | added after 18 Nov; ISS + RTL lockstep; not on hardware | 73 / 50 | 1 (E0) / 1 (E1) | CEC `uio[4]` od / `uio[7]` od | `CLK_HZ`, `PRE`, `CPAD`, `ADDR` | 2 bytes per block | initiator: evt 1 ok, 2 NACK, 3 lost, 4 stuck, 5 next block late; follower: evt 1 start, blocks, evt 2 broken | [extras_layers.py](../host/extras_layers.py) |
| 77 | [i2s.s](spec/programs/i2s.s) ([design note](spec/programs/extras_design.md)) | I2S controller, 16-bit stereo, optional receive | added after 18 Nov; ISS + RTL lockstep; not on hardware | 27 (`DUPLEX=1` 31) | 1 (E0) | BCLK `uo_out[6]`, WS `uo_out[7]`, SD `uo_out[3]`, SDIN `ui_in[6]` | `HALF`, `FRAC`, `DUPLEX` | 4 bytes per frame | `DUPLEX=1`: 4 bytes per frame | [extras_layers.py](../host/extras_layers.py) |
| 80 | [tm1637.s](spec/programs/tm1637.s) ([design note](spec/programs/f11_design.md)) | TM1637 display / keyscan; MAX7219 runs on spi_ctrl.s (row 3) with `WL=16 SMP=4` | added after 18 Nov; ISS + RTL lockstep; not on hardware | 62 | 1 (E0) | CLK `uo_out[6]`, DIO `uio[4]` od | `Q`, `ENG`, `ORG` | header n (+ 0x80: read the keys) then n bytes | [key] + evt 1; evt 2 no ACK, evt 3 DIO stuck | [f11_layers.py](../host/f11_layers.py) |
| 82 | [spdif_tx.s](spec/programs/spdif_tx.s) ([design note](spec/programs/f11_design.md)) | S/PDIF transmitter | added after 18 Nov; ISS + RTL lockstep; not on hardware | 34 | 1 (E0, solo) | `uo_out[6]` | `CLK_HZ`, `FS`, `QUIET`, `ENG` | A0, then per subframe A(n+1), B(n) (16-bit words, `spdif_stream` / `SpdifStream`), closing A = 0 | evt 1 stream ended, evt 2 underrun | [f11_layers.py](../host/f11_layers.py) |
| 88 | [j1850_vpw.s](spec/programs/j1850_vpw.s) ([design note](spec/programs/f11_design.md)) | SAE J1850 VPW node | added after 18 Nov; ISS + RTL lockstep; not on hardware | 171 | 2 (E0 TX, E1 RX) | TXD `uo_out[6]`, RXD `ui_in[6]`, high = active (transceiver external) | `CLK_HZ`, `PRE`, `TDEL`, `RPIN`, `ENG_TX`, `ENG_RX`, `ORG_TX`, `ORG_RX` | `[n]` frame with CRC, `[0]` break, `[0x80 \| n]` response | bytes + evt 1 CRC good, 2 bad, 3 symbol, 4 response follows, 6 long normalisation bit, 7 break; TX evt 1 sent, 2 lost, 3 bit error, 4 late byte, 5 response dropped | [f11_layers.py](../host/f11_layers.py) |
| 89 | [j1850_pwm.s](spec/programs/j1850_pwm.s) ([design note](spec/programs/f11_design.md)) | SAE J1850 PWM node | added after 18 Nov; ISS + RTL lockstep; not on hardware | 150 | 2 (E0 TX, E1 RX) | TXD `uo_out[6]`, RXD `ui_in[6]`, high = active (transceiver external) | `CLK_HZ`, `RPIN`, `ENG_TX`, `ENG_RX`, `ORG_TX`, `ORG_RX` | `[n]` frame with CRC, `[0]` break, `[0x80 \| n]` response | bytes + evt 1 CRC good, 2 bad, 3 symbol, 4 response follows, 7 break; TX evt 1 sent, 2 lost, 3 bit error, 4 late byte, 5 response dropped | [f11_layers.py](../host/f11_layers.py) |
| 90 | [irig_tx.s](spec/programs/irig_tx.s) ([design note](spec/programs/f12_design.md)) | IRIG-B transmitter | added after 18 Nov; ISS + RTL lockstep; not on hardware | 28–31 | 1 (E0) | out `uo_out[6]`, PPS `ui_in[7]` | `ELEM_US`, `PPS`, `CLK_HZ` | one byte per element: width in tenths (`irig_frame`) | evt 1 line idle | [f12_layers.py](../host/f12_layers.py) |
| 91 | [irig_rx.s](spec/programs/irig_rx.s) ([design note](spec/programs/f12_design.md)) | IRIG-B receiver | added after 18 Nov; ISS + RTL lockstep; not on hardware | 74 | 1 (E1) | in `ui_in[6]`, 1PPS `uo_out[7]` | `ELEM_US`, `CLK_HZ` | - | 0 / 1 / 2 per element; evt 1 Pr next, 2 bad pulse, 3 signal lost (`irig_parse`) | [f12_layers.py](../host/f12_layers.py) |
| 95 | [spw_tx.s](spec/programs/spw_tx.s) ([design note](spec/programs/f12_design.md)) | SpaceWire transmitter | added after 18 Nov; ISS + RTL lockstep; not on hardware | 8 | 1 (E0) | D `uo_out[6]`, S `uo_out[7]` | `BIT` | burst from the feeder (`spw_burst`) | evt 1 sent | [f12_layers.py](../host/f12_layers.py) |
| 96 | [spw_rx.s](spec/programs/spw_rx.s) ([design note](spec/programs/f12_design.md)) | SpaceWire bit receiver | added after 18 Nov; ISS + RTL lockstep; not on hardware | 4 | 1 (E1) | D `ui_in[6]`, S `ui_in[5]` | `ENG`, `ORG` | - | raw bytes (`spw_parse`) | [f12_layers.py](../host/f12_layers.py) |
| 102 | [ltc_tx.s](spec/programs/ltc_tx.s) ([design note](spec/programs/f12_design.md)) | SMPTE LTC transmit | added after 18 Nov (held until the trial draw); ISS + RTL lockstep + gate level (local); not on hardware | 6 | 1 (E0) | out `uo_out[6]` | `FPS`, `NTSC` | 10 bytes per frame (`ltc_frame`) | evt 1 stream ended | [f12_layers.py](../host/f12_layers.py) |
| 103 | [ltc_rx.s](spec/programs/ltc_rx.s) ([design note](spec/programs/f12_design.md)) | SMPTE LTC receive | added after 18 Nov (held until the trial draw); ISS + RTL lockstep + gate level (local); not on hardware | 21 | 1 (E1) | in `ui_in[6]` | `FPS`, `NTSC` | - | 8 bytes per frame, evt 1 frame, 2 broken off (`ltc_parse`) | [f12_layers.py](../host/f12_layers.py) |
| 104 | [spdif_rx.s](spec/programs/spdif_rx.s) ([design note](spec/programs/f12_design.md)) | S/PDIF receiver | added after 18 Nov (held until the trial draw); ISS + RTL lockstep + gate level (local); not on hardware | 38 | 1 (E1) | in `ui_in[6]` | `FS` | - | 4 bytes per subframe, evt 2 lock lost (`spdif_parse`, `spdif_status`) | [f12_layers.py](../host/f12_layers.py) |

**Modes and rates**

| # | Protocol, role | Batch | Modes and options | Tested configurations | Max rate (source) | Words | Engines | Program | Tests | Freeze |
|---|---|---|---|---|---|---|---|---|---|---|
| <a id="cap-73"></a>73 | DALI master; DALI control gear (dali.s, dali_gear.s) | added after 18 Nov | forward 16 bit, backward 8 bit, answer window, code violation; frame spacing and send-twice on the host | pair (R); TE +-10 %, windows, violations, stuck bus (I) | 1200 bit/s | 54 / 58 | 1 (E0) / 1 (E1) | [dali.s](spec/programs/dali.s) [dali_gear.s](spec/programs/dali_gear.s) | [test_extras.py](../test/test_extras.py) X10; [test_extras_bus.py](../sw/tests/test_extras_bus.py) | no RTL change |
| <a id="cap-74"></a>74 | HDMI-CEC initiator; follower (cec_init.s, cec_fol.s) | added after 18 Nov | free time, start bit, EOM / ACK, arbitration loss; one assemble-time follower address; retransmission on the host | pair, arbitration lost (R); bit-timing tolerances, ACK / broadcast, stuck, broken message (I) | 417 bit/s | 73 / 50 | 1 (E0) / 1 (E1) | [cec_init.s](spec/programs/cec_init.s) [cec_fol.s](spec/programs/cec_fol.s) | [test_extras.py](../test/test_extras.py) X11, X22; [test_extras_bus.py](../sw/tests/test_extras_bus.py) | no RTL change |
| <a id="cap-77"></a>77 | I2S controller, 16-bit stereo, optional receive (i2s.s) | added after 18 Nov | one-bit I2S delay by host packing, silent frame on underrun; sustained audio needs a host DMA / PIO feeder (not written) | duplex at 48 kHz (R); format, fraction, underrun, shortest half period (I) | 65 kHz frames default slot map, 111 kHz all slots (I) | 27 (`DUPLEX=1` 31) | 1 (E0) | [i2s.s](spec/programs/i2s.s) | [test_extras.py](../test/test_extras.py) X15; [test_extras_bus.py](../sw/tests/test_extras_bus.py) | no RTL change |
| <a id="cap-80"></a>80 | TM1637 display driver with keyscan (tm1637.s) | added after 18 Nov | start / stop, bytes LSB first, ACK checked, one key byte per read frame, DIO open drain | display, keys, no ACK (R); stuck DIO, late host, DIO rise time up to 1.5 us at `Q=125` (I) | 500 kHz at `Q=25` (I, R), 100 kHz default | 62 | 1 | [tm1637.s](spec/programs/tm1637.s) | [test_f11.py](../test/test_f11.py) Y10, Y11; [test_f11_display.py](../sw/tests/test_f11_display.py) | no RTL change |
| <a id="cap-82"></a>82 | S/PDIF (IEC 60958) transmitter (spdif_tx.s) | added after 18 Nov | B / M / W preambles and biphase mark on the chip; parity, validity, user and channel-status bits from the host; 24-bit slots; end-of-stream and underrun events (a host late at a subframe end is an underrun); chunked host encoder | 48 kHz over the link at B = 4 (R); 192-frame block, 44.1 / 32 kHz, 43 MHz integer-UI build, B = 4 / 8 / 16, underrun inside a subframe, chunked stream (I); underrun at a subframe end (R) | 48 kHz stereo (3.072 Mbit/s) at B <= 8 (I, R); jitter 1 clk p-p unless the UI is an integer (I) | 34 | 1 (solo slot map) | [spdif_tx.s](spec/programs/spdif_tx.s) | [test_f11.py](../test/test_f11.py) Y8; [test_f11_audio.py](../sw/tests/test_f11_audio.py), [f11_layers.py](../host/f11_layers.py) | no RTL change |
| <a id="cap-88"></a>88 | SAE J1850 VPW node, 10.4 kbit/s (j1850_vpw.s) | added after 18 Nov | SOF, pulse widths, bitwise arbitration, CRC-8 checked on chip, break both ways, in-frame response (short / long normalisation bit) sent and received, echo of own frames | both engines against a partner node: transmit, a foreign frame answered by the chip, arbitration lost, break (R, timer counts of the 50 MHz build); clocks +-3 %, 12 arbitration cases, two chips, late byte, dead RXD, CRC / symbol / break errors, TDEL 0..30 us, 50 MHz build, queued response dropped with its frame (I); dropped on a cut frame or after another node's response (R) | 10.4 kbit/s (protocol rate); response 203.8..203.9 us after the last edge (I) | 171 | 2 | [j1850_vpw.s](spec/programs/j1850_vpw.s) | [test_f11.py](../test/test_f11.py) Y18; [test_f11_j1850.py](../sw/tests/test_f11_j1850.py), [f11_layers.py](../host/f11_layers.py) | no RTL change |
| <a id="cap-89"></a>89 | SAE J1850 PWM node, 41.6 kbit/s (j1850_pwm.s) | added after 18 Nov | as row 88 with PWM symbols; in-frame response of 1..63 bytes | transmit, a foreign frame answered by the chip, arbitration lost, break (R, 50 MHz); clocks +-3 %, 18 arbitration cases, two chips, late byte, dead RXD, CRC / SOF / break errors, transceiver delay 0..3.75 us, response timing in 4 slot phases, queued response dropped with its frame (I); dropped on a cut frame or after another node's response (R) | 41.6 kbit/s (R); response 47.9..48.0 us after the last bit's rise (I) | 150 | 2 | [j1850_pwm.s](spec/programs/j1850_pwm.s) | [test_f11.py](../test/test_f11.py) Y19; [test_f11_j1850.py](../sw/tests/test_f11_j1850.py), [f11_layers.py](../host/f11_layers.py) | no RTL change |
| <a id="cap-90"></a>90 | IRIG-B DC level shift transmitter (irig_tx.s) | added after 18 Nov | element grid and widths on the chip, one host byte per element; start at a PPS edge | element 40 us (R); 40 / 60 us frames, underrun, PPS (I); 10 ms (I, slow test) | element 36 us, 18 us for widths 2 / 5 / 8 (I) | 28 (31 with PPS) | 1 | [irig_tx.s](spec/programs/irig_tx.s) | [test_f12.py](../test/test_f12.py) Z1; [test_f12_irig.py](../sw/tests/test_f12_irig.py), [f12_layers.py](../host/f12_layers.py) | no RTL change |
| <a id="cap-91"></a>91 | IRIG-B DC level shift receiver (irig_rx.s) | added after 18 Nov | width classes, period check, reference marker, 1PPS output, signal lost | element 40 us (R); 8 / 40 / 60 / 700 us, +-3 %, width and period limits, missing identifier, stuck line (I) | element 8 us (I) | 74 | 1 | [irig_rx.s](spec/programs/irig_rx.s) | [test_f12.py](../test/test_f12.py) Z1; [test_f12_irig.py](../sw/tests/test_f12_irig.py), [f12_layers.py](../host/f12_layers.py) | no RTL change |
| <a id="cap-95"></a>95 | SpaceWire burst transmitter (spw_tx.s) | added after 18 Nov | data-strobe encoding; characters, parity and Nulls packed by the host, sent from the feeder | 10 Mbit/s (R); 2..25 clk per bit, starved stream (I) | 25 Mbit/s (I) | 8 | 1 | [spw_tx.s](spec/programs/spw_tx.s) | [test_f12.py](../test/test_f12.py) Z4; [test_f12_spw.py](../sw/tests/test_f12_spw.py), [f12_layers.py](../host/f12_layers.py) | no RTL change |
| <a id="cap-96"></a>96 | SpaceWire bit receiver (spw_rx.s) | added after 18 Nov | clock from D xor S, raw bytes; alignment and parity on the host | 10 Mbit/s (R); 2..50 clk per bit, parity error, overrun (I) | 25 Mbit/s (I, ideal edges) | 4 | 1 | [spw_rx.s](spec/programs/spw_rx.s) | [test_f12.py](../test/test_f12.py) Z4; [test_f12_spw.py](../sw/tests/test_f12_spw.py), [f12_layers.py](../host/f12_layers.py) | no RTL change |
| <a id="cap-100"></a>100 | SMPTE LTC transmitter and receiver (ltc_tx.s, ltc_rx.s) | added after 18 Nov (held until the trial draw) | biphase mark; 80-bit frames built and parsed on the host; RX: sync word search, frame broken off on a missing edge or sync | 25 fps TX -> RX and 30 fps RX at 1.15 x, inverted, a dropout, time scaled to 100 clk per bit (R, G); 24 / 25 / 30 / 29.97 fps TX, RX at 0.85 - 1.25 x, jitter, damaged sync and data bits, scaled (I); 24 fps at the real 50 MHz rate (I) | any LTC rate; biphase mark up to 3.5 Mbit/s TX, 1 Mbit/s RX (I) | 6 + 21 | 1 + 1 | [ltc_tx.s](spec/programs/ltc_tx.s), [ltc_rx.s](spec/programs/ltc_rx.s) | [test_f12.py](../test/test_f12.py) Z9, Z10; [test_f12_ltc.py](../sw/tests/test_f12_ltc.py), [f12_layers.py](../host/f12_layers.py) | after the trial draw; no RTL change |
| <a id="cap-101"></a>101 | S/PDIF (IEC 60958) receiver (spdif_rx.s) | added after 18 Nov (held until the trial draw) | preamble search and check, preamble type and 28 slots per subframe to the host; parity and channel status on the host; lock lost (evt 2) and found again | 48 kHz inverted line and 44.1 kHz from mid-subframe with a dropout (R, G); 32 / 44.1 / 48 kHz, +-0.2 % rate, jitter, a whole channel-status block, spdif_tx.s into spdif_rx.s (I); sigrok `spdif` on the input pad (R) | 32 - 48 kHz at 50 MHz (UI >= 8 clk) (I) | 38 | 1 | [spdif_rx.s](spec/programs/spdif_rx.s) | [test_f12.py](../test/test_f12.py) Z11, Z12; [test_f12_spdif.py](../sw/tests/test_f12_spdif.py), [f12_layers.py](../host/f12_layers.py) | after the trial draw; no RTL change |

**Limits**

| # | Limit | Source |
|---|---|---|
| 77 | i2s.s: 48 kHz stereo needs 192 kB/s over the host link; no DMA / PIO feeder is written and nothing is measured on hardware | i2s.s header |
| 80 | tm1637.s: the DIO rise time must be below `Q` clk (modules with line capacitors need a larger `Q`); key codes are passed raw | header |
| 82 | spdif_tx.s: no other engine can run (solo slot map); at 50 MHz the UI is fractional, so edge jitter is 0.12 UI peak to peak at 48 kHz; 4 x 96000 = 384 kB/s must come over the host link (B <= 8, PIO link, emulated only, feeder not written); not connected to a receiver yet | header, f11 tests |
| 88, 89 | J1850: a response command that misses its frame's window with no other response following stays queued and answers the next frame; a receive FIFO left full stalls the receiver (frames are lost until it is read); no retransmission; the nodes and the bus are models | headers, f11 tests |
| 88, 89 | bus transceiver external; the host appends the transmit CRC, decides about an in-frame response and retransmits; a frame queued while another SOF is already on the bus waits for the next idle; no arbitration retry between responders; own the shared LFSR and flags G4..G7 (PWM G5..G7); the node models are written from the symbol definitions, not checked against the SAE text, no vehicle or transceiver yet; VPW: set `TDEL` to the transceiver delay; PWM: delay below 4 us | headers, D410, D411 |
| 90, 91 | DC level shift only (no 1 kHz AM carrier); element times are tested scaled down; the 1PPS output is a prediction from element 99, not a confirmation of Pr; no IRIG receiver or source connected yet | headers, f12 tests |
| 95, 96 | not a SpaceWire link: no initialisation state machine, flow control, disconnect or Nulls between bursts; D edges 1 clk after S edges; LVDS external; reception longer than a few bytes needs the host link to keep up | headers |
| 100 | forwards at 0.8 .. 1.33 x play speed only (no reverse play or shuttle); frame layout from memory of SMPTE 12M; the first frame is reported after the first whole sync word; level shifter and rise-time filter external | ltc headers |
| 101 | up to 48 kHz at 50 MHz; at 48 kHz the first lock after a quiet line can be one frame late; parity and channel status checked on the host; the last subframe of a stream is not given (it is confirmed by the next preamble); coax / optical receiver external | spdif_rx header |

#### Work list: Other buses and links

| # | Family | Item | Status |
|---|---|---|---|
| 9.10 | Extras | DALI | DONE: master dali.s 54 words (forward frame, backward frame / no answer / violation / stuck), control gear dali_gear.s 58 words; TE tolerance +-10 %; bus interface external; addressing, send-twice and frame spacing on the host; lockstep X10 (pair, frame and answer). VERIFY (ISS only): no answer, violation and stuck-bus events, the gear's late reply and violation handling, TE tolerance |
| 9.11 | Extras | HDMI-CEC | DONE: initiator cec_init.s 73 words (free time, start bit, EOM / ACK, arbitration loss, stuck bus), follower cec_fol.s 50 words (one assemble-time address, ACK); level interface external; no retransmission on the chip; lockstep X11 (pair), X22 (arbitration lost, then the next message). VERIFY (ISS only): NACK and rejected broadcast, stuck bus, a late continuation block, a follower with a full host FIFO, a message for another address |
| 9.14 | Extras | I2S at low rate (one engine) | DONE: i2s.s 27 words (`DUPLEX=1` 31), controller, 16-bit stereo, 48 kHz default; shortest BCLK half period 12 clk (DUPLEX 16) with the default slot map = 65 kHz frames, 7 (9) with all slots = 111 (86) kHz (I); one-bit I2S delay by host packing; a host feeder for sustained audio (192 kB/s at 48 kHz) is not written; no target mode, no MCLK; lockstep X15 (duplex). VERIFY (ISS only): transmit-only build, underrun silence, a late reader, other `HALF` values |
| 10.1 | Debug | cJTAG (IEEE 1149.7), optional | PROG |
| 11.5 | Vehicle | SAE J1850 VPW (10.4 kbit/s): transmit, receive, arbitration, CRC-8 | DONE: j1850_vpw.s 171 words, 2 engines: SOF / widths / arbitration / echo / break / CRC check on chip, in-frame response (after the host's command, 203.8..203.9 us after the last edge) sent and received, dropped (evt 5, nothing driven) on a bad CRC, a broken frame, a response already taken or a full receive FIFO; host appends the transmit CRC; transceiver external, `TDEL` = its delay (<= 30 us passes, I); lockstep Y18. VERIFY (ISS only): arbitration won, CRC / break errors, response dropped on bad CRC, break or full receive FIFO, late byte, dead RXD, `TDEL` > 0, the 50 MHz prescale-16 build. Not built: retransmission, joining a SOF already on the bus, 4x (41.6 kbit/s) mode |
| 11.6 | Vehicle | SAE J1850 PWM (41.6 kbit/s): transmit, receive, arbitration, CRC-8, in-frame response | DONE: j1850_pwm.s 150 words, 2 engines, as 11.5; in-frame response 1..63 bytes starting 47.9..48.0 us after the last bit's rise (I; command in the chip 2 us before the 36 us end-of-data flag, derived); transceiver delay <= 3.75 us (I); lockstep Y19 (50 MHz). VERIFY (ISS only): arbitration won, CRC / SOF / break errors, response dropped on bad CRC, break or full receive FIFO, multi-byte response, late byte, dead RXD, delay > 0. Not built: retransmission, responder arbitration retry |
| 11.8 | Audio | S/PDIF (IEC 60958) transmit: biphase mark, preambles, parity | PART: spdif_tx.s 34 words (preambles and biphase mark on the chip, parity / status on the host), solo slot map; 48 kHz stereo streams at link B = 4 (R) and B = 8 (I) at 50 MHz, not at B = 16 (384 kB/s needed, 312 raw); 44.1 kHz needs B <= 8, 32 kHz runs at B = 16 (I). Not met: with a fractional UI the edge jitter is 1 clk = 0.12 UI peak to peak at 48 kHz (0.11 at 44.1, 0.08 at 32), above the 0.05 UI usually quoted for IEC 60958-3 (not checked against the standard text); none only with an integer UI (clk 43.0 MHz, 47.99 kHz, I). B <= 8 needs the PIO link (emulated only); no host feeder written. Lockstep Y8. VERIFY (ISS only): 44.1 / 32 kHz, the 43 MHz build, underrun inside a subframe, B = 8 / 16 |
| 12.1 | Time | IRIG-B (B00x DC level shift) transmit and receive | DONE: irig_tx.s 28 words (`PPS=1`: 31: first element at a PPS edge), irig_rx.s 74 words (classes 0 / 1 / identifier, width and period check, Pr, signal lost, 1PPS out 3..6 clk after the pad), time fields on the host; element time down to 36 us TX (18 us for the IRIG widths 2 / 5 / 8) / 8 us RX (I; IRIG-B is 10 ms, IRIG-G 100 us); lockstep Z1 (40 us elements). Source: RCC 200-16 read (table 5-4). VERIFY (ISS only): frames, error cases, PPS; the 10 ms default only as two elements. B12x (1 kHz AM carrier) not built: analog |
| 12.4 | Serial | SpaceWire transmit (data-strobe); receive if feasible | PART: spw_tx.s 8 words (data-strobe, bursts from the feeder, 10 Mbit/s default, 25 Mbit/s max (I)), spw_rx.s 4 words (clock from D xor S, raw bytes, 25 Mbit/s max with ideal edges (I); continuous reception limited by the host link, 10 Mbit/s of line bits raw at link B = 4, not measured); characters and parity on the host; lockstep Z4 (10 Mbit/s). Not built: link initialisation, flow control, disconnect detection, Nulls between bursts (so not a SpaceWire link, only its signal and character level). LVDS external. Source: ECSS-E-ST-50-12C Rev.1 read. VERIFY (ISS only): other rates |
| 12.9 | Time | SMPTE LTC transmit and receive | DONE (after the trial draw, not drawn): ltc_tx.s 6 words (biphase mark from host bytes; the host builds the 80-bit frames, `ltc_frame`), ltc_rx.s 21 words (bit recovery on bit-start edges, sync word search in a 16-bit window, 8 bytes + evt per frame, sync checked every frame, evt 2 when a frame breaks off); 24 / 25 / 30 and 29.97 fps, receive speed 0.8 .. 1.33 x (ideal edges); the RX one-shot fits 16 bits down to 24 fps at 50 MHz (tested at the real rate, I). Lockstep Z9 (TX -> RX, 25 fps scaled to 100 clk per bit), Z10 (RX against the model: 1.15 x speed, inverted, a dropout), both also at gate level (local, Gate 2 netlist). Reference: frame layout and biphase-mark model in f12_models.py (sigrok has no LTC decoder). Not built: reverse play, shuttle speeds beyond 1.33 x, the output rise-time filter. Source: SMPTE 12M layout from memory, not read |
| 12.10 | Audio | S/PDIF (IEC 60958) receive | DONE (after the trial draw, not drawn): spdif_rx.s 38 words: a timer tock in every UI (restarted at every edge), preamble search (a change, 2 UIs without one, a change), preamble type and the 28 slots (one `diff` + `inv` sample per slot) to the host as 4 bytes per subframe, preamble checked every subframe, evt 2 when it fails; the host checks parity and builds the 192-bit channel status (`spdif_parse`, `spdif_status`). 32 / 44.1 / 48 kHz at 50 MHz (UI >= 8 clk, edge jitter +-1 clk); at 48 kHz the first lock after a quiet line can be one frame late. ISS: line model, spdif_tx.s on a second chip into spdif_rx.s, a whole channel-status block. Lockstep Z11 (48 kHz, inverted line), Z12 (44.1 kHz from mid-subframe, a dropout), both also at gate level (local, Gate 2 netlist); sigrok `spdif` decodes the input pad in Z11. Not built: rates above 48 kHz at 50 MHz, the coax / optical receiver (external) |
| - | High speed | CAN FD BRS, I²C Hs/UFm, USB full speed (12.7), SD 4-bit / HUB75 / 8080 LCD (quad SPI flash read: 12.5) | RTL or NO (out of scope); 10BASE-T frames: [Checked against the standard: 10BASE-T Ethernet](#checked-against-the-standard-10base-t-ethernet), simulation only |

<a id="fam-fault"></a>

### 3.15 Fault injection

In the brief: no. Diagram: [fault_injection](../diagrams/03_protocols/fault_injection.light.svg). Wiring: direct 3.3 V connection, or as the base program. Signals and waveforms: [WAVEFORMS](WAVEFORMS.md#3-signals-per-protocol).

**Programs, demos and tests**

| Protocol | Role | Program | Host example | Tests (ISS / RTL / GL) | Sigrok decoder |
|---|---|---|---|---|---|
| Fault injection (FAULTS=1 builds of uart_tx, spi_tgt, i2c_tgt, can) | as the base program | -D FAULTS=1 of the base programs | scenario [fault_campaign_uart.yaml](../scenarios/fault_campaign_uart.yaml); none (library only: [fault.py](../host/fault.py)) | ISS: [test_faults.py](../sw/tests/test_faults.py)<br>RTL: [test_fault.py](../test/test_fault.py#L22)<br>GL: 1 pass ([report](../files/24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt#L85)) | none ([test_fault not decoded](VERIFICATION.md#not-covered)) |

**Using the programs**

| # | File | Protocol, role | Batch | Words | Engines (default) | Pads (default) | `-D` options | Host → chip | Chip → host, events | Host example |
|---|---|---|---|---|---|---|---|---|---|---|
| 13 | [fault_design.md](spec/programs/fault_design.md): `-D FAULTS=1` of uart_tx, i2c_tgt, spi_tgt, can | Fault injection | added after 18 Nov; ISS + RTL lockstep (UART); not on hardware | 29 / 111 / 69 + 8 / 150, + 1 fault word at FAULT_W + engine (MEMMAP) | as the base program | as the base program | `FAULTS` (+ the base options) | the fault word by WRMEM between transactions (`host/fault.py`: `arm`, `fired`, `campaign`) | as the base program; the partner reports the fault | [fault.py](../host/fault.py) |

**Modes and rates**

| # | Protocol, role | Batch | Modes and options | Tested configurations | Max rate (source) | Words | Engines | Program | Tests | Freeze |
|---|---|---|---|---|---|---|---|---|---|---|
| <a id="cap-13"></a>13 | Fault injection (`-D FAULTS=1` variants of rows 1, 4, 6, 9; error injection not designed in) | added after 18 Nov | one fault word per engine (FAULT_W + engine: ARMED, TYPE, POS, ARG; fires once, cleared by the program): UART TX parity flip, low stop bit, break; I2C target NACK ×N, extra stretch, ignored address, stuck SDA at ACK slot POS; SPI target bit flip (mask), short/long word at response byte POS; CAN TX CRC corrupted by ARG (≠ 0); hot-unplug by PAD `en` = 0 (no program change); seeded random campaigns (host/fault.py, xorshift: same seed, same campaign on PC and RP2350) | every type at its position, 4 phases, against uart_rx + independent decoder, I2C controller model (+ UM10204 Fm/Sm timing of the fault build), SPI controller model, CAN node model; EI1 seeded campaigns (3 seeds × 4 protocols, every fault reported once by the matching receiver, the rest clean); default images byte-identical (I); FI1 lockstep, faults armed by WRMEM (R) | UART ≤ 1.08 Mbaud, SPI ≤ 1 MHz (first edge ≥ 160 clk after CS falls), I2C 400 kHz, CAN 625–125 kbit/s (I) | uart_tx 29, i2c_tgt 111, spi_tgt 69 + 8, can 150; + 1 fault word | as the base program | [fault_design.md](spec/programs/fault_design.md), [host/fault.py](../host/fault.py) | [sw](../sw/tests/test_faults.py), [EI1](../sw/tests/test_ei1.py), [rtl](../test/test_fault.py) | **after**; ISS + RTL lockstep (UART); not on hardware |

<a id="fam-trial"></a>

### 3.16 Flexibility trial (drawn 17 Dec 2026)

In the brief: no. Diagram: [how_a_protocol_runs](../diagrams/03_protocols/how_a_protocol_runs.light.svg). Wiring: [lpc](WIRING.md#wire-lpc), [rfid](WIRING.md#wire-rfid). Signals and waveforms: [WAVEFORMS](WAVEFORMS.md#3-signals-per-protocol).

**Programs, demos and tests**

| Protocol | Role | Program | Host example | Tests (ISS / RTL / GL) | Sigrok decoder |
|---|---|---|---|---|---|
| TDM audio, 8 slots of 16 bits | controller (TX, bus master) | [tdm.s](spec/programs/tdm.s#L1) | none (library only: [trial_layers.py](../host/trial_layers.py)) | ISS: [test_trial_tdm.py](../sw/tests/test_trial_tdm.py#L58)<br>RTL: [test_trial_tdm.py](../test/test_trial_tdm.py#L25)<br>GL: 3 pass ([gds run 50574104214](https://github.com/NotCleo/JS-PE/actions/runs/50574104214); not in the Gate 2 report) | tdm_audio ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| TDM audio, 8 slots of 16 bits | target (RX, bus slave) | [tdm.s](spec/programs/tdm.s#L1) | none (library only: [trial_layers.py](../host/trial_layers.py)) | ISS: [test_trial_tdm.py](../sw/tests/test_trial_tdm.py#L106)<br>RTL: [test_trial_tdm.py](../test/test_trial_tdm.py#L47)<br>GL: 3 pass ([gds run 50574104214](https://github.com/NotCleo/JS-PE/actions/runs/50574104214); not in the Gate 2 report) | tdm_audio ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| Low Pin Count (LPC), I/O cycles | controller (host) | [lpc.s](spec/programs/lpc.s#L1) | none (library only: [trial_layers.py](../host/trial_layers.py)) | ISS: [test_trial_lpc.py](../sw/tests/test_trial_lpc.py#L52)<br>RTL: [test_trial_lpc.py](../test/test_trial_lpc.py#L42)<br>GL: 3 pass ([gds run 50574104214](https://github.com/NotCleo/JS-PE/actions/runs/50574104214); not in the Gate 2 report) | none passes: `lpc` reads neither I/O writes nor wait states ([VERIFICATION F10](VERIFICATION.md#failures-and-their-root-causes)); own reference decoder |
| EM4100 RFID, digital data line | peer (tag, TX) | [em4100.s](spec/programs/em4100.s#L1) | none (library only: [trial_layers.py](../host/trial_layers.py)) | ISS: [test_trial_em4100.py](../sw/tests/test_trial_em4100.py#L49)<br>RTL: [test_trial_em4100.py](../test/test_trial_em4100.py#L40)<br>GL: 3 pass ([gds run 50574104214](https://github.com/NotCleo/JS-PE/actions/runs/50574104214); not in the Gate 2 report) | em4100 ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| EM4100 RFID, digital data line | peer (reader, RX) | [em4100.s](spec/programs/em4100.s#L1) | none (library only: [trial_layers.py](../host/trial_layers.py)) | ISS: [test_trial_em4100.py](../sw/tests/test_trial_em4100.py#L93)<br>RTL: [test_trial_em4100.py](../test/test_trial_em4100.py#L62)<br>GL: 3 pass ([gds run 50574104214](https://github.com/NotCleo/JS-PE/actions/runs/50574104214); not in the Gate 2 report) | em4100 ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| Qi power receiver backchannel | peer (TX) | [qi.s](spec/programs/qi.s#L1) | none (library only: [trial_layers.py](../host/trial_layers.py)) | ISS: [test_trial_qi.py](../sw/tests/test_trial_qi.py#L45)<br>RTL: [test_trial_qi.py](../test/test_trial_qi.py#L47)<br>GL: 3 pass ([gds run 50574104214](https://github.com/NotCleo/JS-PE/actions/runs/50574104214); not in the Gate 2 report) | qi ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| Qi power receiver backchannel | peer (RX) | [qi.s](spec/programs/qi.s#L1) | none (library only: [trial_layers.py](../host/trial_layers.py)) | ISS: [test_trial_qi.py](../sw/tests/test_trial_qi.py#L66)<br>RTL: [test_trial_qi.py](../test/test_trial_qi.py#L68)<br>GL: 3 pass ([gds run 50574104214](https://github.com/NotCleo/JS-PE/actions/runs/50574104214); not in the Gate 2 report) | qi ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |
| SEGA Maple bus | controller (host) | [maple.s](spec/programs/maple.s#L1) | none (library only: [trial_layers.py](../host/trial_layers.py)) | ISS: [test_trial_maple.py](../sw/tests/test_trial_maple.py#L39)<br>RTL: [test_trial_maple.py](../test/test_trial_maple.py#L40)<br>GL: 3 pass ([gds run 50574104214](https://github.com/NotCleo/JS-PE/actions/runs/50574104214); not in the Gate 2 report) | maple_bus ([VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)) |

**Using the programs**

| # | File | Protocol, role | Batch | Words | Engines (default) | Pads (default) | `-D` options | Host → chip | Chip → host, events | Host example |
|---|---|---|---|---|---|---|---|---|---|---|
| 105 | [tdm.s](spec/programs/tdm.s) ([design note](spec/programs/tdm_design.md)) | TDM audio, 8 slots x 16 bits, transmitter (bus master) and receiver | flexibility trial (drawn 17 Dec); ISS + RTL lockstep + gate level (CI); not on hardware | 46 + 13 | 2 (E0 TX, E1 RX) | TX BCLK `uo_out[6]`, FS `uo_out[7]`, SD `uo_out[3]`; RX BCLK `ui_in[4]`, FS `ui_in[5]`, SD `ui_in[6]` | `HALF`, `FRAC`, `ENG_TX`, `ORG_TX`, `ENG_RX`, `ORG_RX` | 16 bytes per frame, low byte first | 16 bytes per frame, high byte first (`tdm_frames`); evt 0 frame end, 1 frame sync inside a byte | none (library: [trial_layers.py](../host/trial_layers.py)) |
| 106 | [lpc.s](spec/programs/lpc.s) ([design note](spec/programs/lpc_design.md)) | Low Pin Count bus host, I/O read and write | flexibility trial (drawn 17 Dec); ISS + RTL lockstep + gate level (CI); not on hardware | 136 + 8 | 2 (E0 LAD, E1 LCLK and LFRAME#); E2, E3 must stay stopped | LAD `uio[0..3]`, LCLK `uio[4]`, LFRAME# `uio[5]`; pull-ups on LAD | `PER` (even), `LIMIT`, `ENG`, `ENG_CK`, `ORG`, `ORG_CK` | 4 bytes per cycle (`lpc_write`, `lpc_read`) | read data byte; evt 0 done, 1 SYNC error, 2 no device, 3 wait limit (`lpc_results`) | none (library: [trial_layers.py](../host/trial_layers.py)) |
| 107 | [em4100.s](spec/programs/em4100.s) ([design note](spec/programs/em4100_design.md)) | EM4100 RFID tag and reader (digital data line) | flexibility trial (drawn 17 Dec); ISS + RTL lockstep + gate level (CI); not on hardware | 19 + 47 (+ 4 buffer) | 2 (E0 tag, E1 reader) | tag out `uo_out[6]`, reader in `ui_in[5]` | `BIT`, `INV`, `ENG_TAG`, `ORG_TAG`, `BUF`, `ENG_RD`, `ORG_RD` | 8 bytes = the frame (`em_frame`) | 5 ID bytes; evt 0 right, 1 parity or stop bit, 2 code violation (`em_ids`) | none (library: [trial_layers.py](../host/trial_layers.py)) |
| 108 | [qi.s](spec/programs/qi.s) ([design note](spec/programs/qi_design.md)) | Qi power receiver backchannel, sender and receiver | flexibility trial (drawn 17 Dec); ISS + RTL lockstep + gate level (CI); not on hardware | 26 + 59 | 2 (E0 TX, E1 RX) | TX `uo_out[6]`, RX `ui_in[5]` | `BIT`, `PRE`, `GAP`, `ENG_TX`, `ORG_TX`, `ENG_RX`, `ORG_RX` | byte count, then the packet (`qi_packet`) | packet bytes; evt 0 right, 1 parity, 2 framing, 3 checksum (`qi_packets`) | none (library: [trial_layers.py](../host/trial_layers.py)) |
| 109 | [maple.s](spec/programs/maple.s) ([design note](spec/programs/maple_design.md)) | SEGA Maple bus host, request and reply | flexibility trial (drawn 17 Dec); ISS + RTL lockstep + gate level (CI); not on hardware | 138 | 1 (E0) | SDCKA `uio[6]`, SDCKB `uio[7]`; pull-ups | `HALF`, `TMO`, `PINA`, `PINB`, `ENG`, `ORG` | frame without its checksum (`maple_request`) | reply bytes; evt 0 right, 1 checksum, 2 no reply or cut off, 3 wrong pattern (`maple_reply`) | none (library: [trial_layers.py](../host/trial_layers.py)) |

**Modes and rates**

| # | Protocol, role | Batch | Modes and options | Tested configurations | Max rate (source) | Words | Engines | Program | Tests | Freeze |
|---|---|---|---|---|---|---|---|---|---|---|
| <a id="cap-102"></a>102 | TDM audio transmitter and receiver (tdm.s) | flexibility trial (drawn 17 Dec): PASS | 8 slots of 16 bits, one-bit frame sync; a missing frame is sent as silence, a late byte stretches BCLK; RX reports a damaged frame and recovers | 1.024 MHz TX -> RX, 2.048 MHz RX with a short frame, a late byte (R, G); RX at any frame-sync length, 1 to 120 bits missing (I); sigrok `tdm_audio` (R) | TX 1.67 MHz with exact half periods, RX 2.5 MHz (I) | 46 + 13 | 1 + 1 | [tdm.s](spec/programs/tdm.s) | [test_trial_tdm.py](../test/test_trial_tdm.py); [test_trial_tdm.py](../sw/tests/test_trial_tdm.py), [trial_layers.py](../host/trial_layers.py) | after the trial draw; no RTL change |
| <a id="cap-103"></a>103 | Low Pin Count bus host, I/O read and write (lpc.s) | flexibility trial (drawn 17 Dec): FAIL: sigrok `lpc` reads neither I/O writes nor wait states | short and long wait states, SYNC error, no device, wait limit with abort; no memory, firmware or DMA cycles | LCLK 781 kHz, write and read with wait states, error SYNC, no device, 262 waits (R, G); 0 to 8 random waits, slow host (I) | LCLK 1.14 MHz, the fastest tried (I) | 136 + 8 | 2; E2 and E3 must stay stopped | [lpc.s](spec/programs/lpc.s) | [test_trial_lpc.py](../test/test_trial_lpc.py); [test_trial_lpc.py](../sw/tests/test_trial_lpc.py), [trial_layers.py](../host/trial_layers.py) | after the trial draw; no RTL change |
| <a id="cap-104"></a>104 | EM4100 RFID tag and reader, digital data line (em4100.s) | flexibility trial (drawn 17 Dec): PASS | 64-bit frame repeated without a gap; row and column parity checked on the chip; `INV` | tag -> reader, parity errors, inverted line, tag removed, at 400 clk per bit (R, G); one test at the real 512 us per bit; rate +-2 %, jitter +-5 %, duty +-10 % (I); sigrok `em4100` (R) | RF/64 at 125 kHz, the protocol's (I); 400 clk per bit tested | 19 + 47 | 1 + 1 | [em4100.s](spec/programs/em4100.s) | [test_trial_em4100.py](../test/test_trial_em4100.py); [test_trial_em4100.py](../sw/tests/test_trial_em4100.py), [trial_layers.py](../host/trial_layers.py) | after the trial draw; no RTL change |
| <a id="cap-105"></a>105 | Qi receiver backchannel, sender and receiver (qi.s) | flexibility trial (drawn 17 Dec): PASS | Signal Strength, Identification, Configuration packets; differential biphase, parity, framing and checksum checked on the chip | sender -> receiver, parity error, damaged signals, at 400 clk per bit (R, G); one test at the real 500 us per bit; rate and jitter +-4 %, signal cut off anywhere (I); sigrok `qi` (R) | 2 kbit/s, the protocol's (I); 400 clk per bit tested | 26 + 59 | 1 + 1 | [qi.s](spec/programs/qi.s) | [test_trial_qi.py](../test/test_trial_qi.py); [test_trial_qi.py](../sw/tests/test_trial_qi.py), [trial_layers.py](../host/trial_layers.py) | after the trial draw; no RTL change |
| <a id="cap-106"></a>106 | SEGA Maple bus host (maple.s) | flexibility trial (drawn 17 Dec): PASS | one request and its reply; checksum added and checked on the chip; start and end patterns checked, reply timeout | 1 Mbit/s Device Info, data frame, wrong checksum, no device, wrong patterns, late host (R, G); reply rate +-10 %, jitter (I); sigrok `maple_bus` (R) | 2.08 Mbit/s sending, 2.3 receiving, the fastest tried (I) | 138 | 1 | [maple.s](spec/programs/maple.s) | [test_trial_maple.py](../test/test_trial_maple.py); [test_trial_maple.py](../sw/tests/test_trial_maple.py), [trial_layers.py](../host/trial_layers.py) | after the trial draw; no RTL change |

### 3.17 Limits that hold for every protocol

| # | Limit | Source |
|---|---|---|
| all | programs that fit together: 512 words shared by 4 engines, e.g. CAN + UART TX + RX = 144 words, 4 engines, pads disjoint (`jspe_asm.py -D uart_tx.s:ENG=2 -D uart_rx.s:ENG=3 can.s uart_tx.s uart_rx.s`). Measured running together: CAN 500 kbit/s (chip frame sent + self-received, node frame received and ACKed) during 1 Mbaud UART traffic both ways, all four slot phases; every CAN bus level and chip drive, every TXD edge and every RX byte time identical to each protocol's image alone (I, [test_concurrent.py](../sw/tests/test_concurrent.py)); lockstep CU1: 2 CAN frames during 48 bytes each way, UART TX back to back with gap 0 and bit error 0 (R, [test_concurrent.py](../test/test_concurrent.py)); engines (4), not words, are now the usual limit. Flop fallback: 128 words, UART TX + RX fit next to anything except CAN | ARCH 10, D131 (D062 for the fallback) |

#### Notes to the work lists

Program/host only: no change to the RTL, the ISA or the ISS. Status codes as above; a reclassified item carries its measured reason. Families are worked in this order.

#### Notes to the tables

Words are as stated in each header (range = options). The sum has to fit 512 words for programs that run together (128 on the flop fallback): e.g. CAN + UART TX + RX = 144 words on 4 engines.

Batch 1 is the v1 scope (REQUIREMENTS). Batch 2 programs were chosen in Phase 1 as the not-designed-in demos (D006: no dedicated hardware) and drafted as paper programs in Phase 2b while the ISA was being specified, so they could have influenced it; they were brought up after the 18 Nov freeze with no RTL change. Batch 3 was written after that freeze and got no hardware of its own.

**Scenario files** ([host/scenario.py](../host/scenario.py), PASS on the ISS; `make scenario S=… [BACKEND=rtl|board]`): row 1 + 2 [uart_echo](../scenarios/uart_echo.yaml) (also RTL), row 9 + 1 + 2 [can_uart](../scenarios/can_uart.yaml) (also RTL), row 10 [usb_enum](../scenarios/usb_enum.yaml), row 11 [bridge_uart_spi](../scenarios/bridge_uart_spi.yaml), row 13 [fault_campaign_uart](../scenarios/fault_campaign_uart.yaml), row 16 [uart_monitor](../scenarios/uart_monitor.yaml), row 17 [meter](../scenarios/meter.yaml). Board backend: not run on hardware.

## 4. Combinations that have been run together

| Image | Engines | Where tested |
|---|---|---|
| uart_frm + uart_brk / uart_gap; uart_hd + uart_md; irda_tx + irda_rx; iso7816 + lin_resp; uart_gap + uart_maj | E0, E1 | [test/test_uart_family.py](../test/test_uart_family.py) (R) |
| i2c_ctrl + i2c_tgt `TEN=1 GC=1` on one bus; i2c_mc x 2 + i2c_busw; i2c_mc + i2c_busw | E0, E1, E3 | [test/test_i2c_family.py](../test/test_i2c_family.py) (R) |
| spi_mw + spi_mwt; spi_mw + spi_3wt (both `NSM=1`); spi_ssi + spi_ssit `TX=0`; spi_ctrl + spi_tgt (both `CSHI=1`); spi_ctrl + spi_chain; spi_ctrl `WL=16` + spi_wtgt; spi_hd `DUAL=1` + spi_dsmp; spi_flash + spi_ctrl (E2) | E0–E2 | [test/test_spi_family.py](../test/test_spi_family.py) (R) |
| uart_tx + uart_rx | E0, E1 | [test/test_uart.py](../test/test_uart.py) (R, G) |
| i2c_tgt + uart_tx + uart_rx + spi_tgt (PINS 3.7), then E3 reloaded to ws2812 while E1/E2 stream UART at 1 Mbaud | E0–E3 | `test_c2_reload_while_streaming` in test/test_uart.py (R) |
| spi_ctrl (E0) talking to spi_tgt (E1) on the same pads | E0, E1 | `test_ctrl_tgt_two_engines` in [test/test_spi.py](../test/test_spi.py) (R) |
| i2c_ctrl (E0) + i2c_tgt (E1) on one bus | E0, E1 | `test_ctrl_tgt_two_engines` in [test/test_i2c.py](../test/test_i2c.py) (R) |
| manchester TX → RX loop-back | E0, E1 | `test_m4_loopback` in [test/test_manchester.py](../test/test_manchester.py) (R) |
| can.s alone (both engines) | E_RX, E_TX | [test/test_can.py](../test/test_can.py) (R, G) |
| MON1: spi_ctrl ↔ spi_tgt + spi_mon; uart_tx → uart_rx + uart_mon (both lines); i2c_ctrl + i2c_mon | E0–E3 / E0–E3 / E0–E1 | [sw/tests/test_mon1.py](../sw/tests/test_mon1.py) (I) |
| spi_mon at 12.5 MHz, modes 0 and 3 | E0, E1 | [test/test_monitor.py](../test/test_monitor.py) (R) |
| meter + freq on the same input (`freq.s:ENG=1`, `freq.s:ORG=40`) | E0, E1 | [test/test_measure.py](../test/test_measure.py) (R) |
| usb_ls.s alone (both engines) | E0, E1 | [test/test_usb_ls.py](../test/test_usb_ls.py) (R), [sw/tests/test_usb_enum.py](../sw/tests/test_usb_enum.py) (I) |
| bridge_uart_spi, bridge_i2c_uart (each alone, both engines) | E0, E1 | `test_br1_uart_spi`, `test_br2_i2c_uart` in [test/test_bridge.py](../test/test_bridge.py) (R), [sw/tests/test_bridge.py](../sw/tests/test_bridge.py) (I) |
| uart_tx + uart_rx (scenario) | E0, E1 | [uart_echo.yaml](../scenarios/uart_echo.yaml) (I, R) |
| can2b `SLOTS=0` node (E0, E1) + uart_tx (E2) + uart_rx (E3); `uart_tx.s:ORG=384`, `uart_rx.s:ORG=400` | E0–E3 | `test_f5_node_default_map_with_uart` in [test/test_can_family.py](../test/test_can_family.py) (R), `test_node_default_map_next_to_uart` in [sw/tests/test_can2b.py](../sw/tests/test_can2b.py) (I) |
| can2b `LISTEN=1 SLOTS=0` (E1) + uart_tx (E2) + uart_rx (E3) | E1–E3 | `test_f6_listen_default_map_with_uart` (R), `test_listen_default_map_next_to_uart` (I) |
| can + uart_tx + uart_rx (scenario) | E0–E3 | [can_uart.yaml](../scenarios/can_uart.yaml) (I, R) |
| uart_tx FAULTS=1 + uart_rx, jumper, seeded campaign (scenario) | E0, E1 | [fault_campaign_uart.yaml](../scenarios/fault_campaign_uart.yaml) (I) |
| jtag_ctrl (E0) driving jtag_tap (E1) on the same pads | E0, E1 | `test_dbg_r1_jtag_ctrl_to_tap` in [test/test_debug.py](../test/test_debug.py) (R) |
| swd_host (E0) talking to swd_dp (E1, `DIO=4`), SWDIO uio[1] + uio[4] wired | E0, E1 | `test_dbg_r2_swd_host_to_dp` in [test/test_debug.py](../test/test_debug.py) (R) |
| swd_dp x 2 (`MDROP=1`, E0 + E1 with `DIO=4`) on one SWD bus | E0, E1 | `test_dp_multidrop_two_targets` in [sw/tests/test_swd.py](../sw/tests/test_swd.py) (I) |
| ps2_host (E0, `uio[6:5]`) and ps2_dev (E1, `PINS2=1`, `uio[4]`, `uio[7]`) on one open-drain bus, keyboard behind DevLink, inhibit + DROP | E0, E1 | `test_ps2_r1_host_to_device` in [test/test_ps2.py](../test/test_ps2.py) (R) |
| mdio_ctrl (E0, `uio[5:4]`) and mdio_phy (E1, `C45=1`, `PINS2=1`: MDC `uio_in[6]`, MDIO `uio[7]`) on one MDIO wire, box served by `PhyRegs` over WRMEM, C22 + C45 frames, NOPHY | E0, E1 | `test_eth_r1_mdio_ctrl_to_phy` in [test/test_eth.py](../test/test_eth.py) (R), `test_lockstep_ctrl_phy` in [sw/tests/test_mdio.py](../sw/tests/test_mdio.py) (I) |
| lp_tx (E0) → lp_rx (E1) loop-back (`uio[0]` → `uio_in[2]`) + crc32 (E2) | E0–E2 | `test_eth_r2_link_pulses_crc32` in [test/test_eth.py](../test/test_eth.py) (R), `test_loopback_autoneg` in [sw/tests/test_lp.py](../sw/tests/test_lp.py) (I) |
| mii_tx (E0 TX_EN + TXD0/1, E1 TXD2/3) to a PHY model on TX_CLK 20.13 clk, three frames (72, 69, 70 bytes; the third with ENGA's bytes first) | E0, E1 | `test_eth_r3_mii_tx` in [test/test_eth.py](../test/test_eth.py) (R), `test_mii_tx_*` in [sw/tests/test_eth.py](../sw/tests/test_eth.py) (I) |

## 5. Building an image

```sh
# one program (512 words by default; --mem 128 for the flop fallback)
python sw/jspe_asm.py docs/spec/programs/uart_tx.s -o uart_tx
# two programs in one image, variant selected with -D, clock recorded for the host's check
python sw/jspe_asm.py -D CLK_HZ=48000000 -D BAUD=115200 \
    docs/spec/programs/uart_tx.s docs/spec/programs/uart_rx.s -o uart
# move a program to another engine / load address
python sw/jspe_asm.py -D spi_tgt.s:ENG=3 -D spi_tgt.s:ORG=64 docs/spec/programs/spi_tgt.s -o spi3
```

Outputs: `<name>.bin` (load image for [host/jspe.py](../host/jspe.py)), `<name>.hex` (simulation), `<name>.lst` (listing with the arming bound per guarded instruction). The default `ORG` of some programs (i2c_tgt 144, ws2812 176) assumes the 512-word layout; on the 128-word build give `-D ORG=…` so the image fits, or the `--mem 128` check fails.

## 6. Adding a program

1. Write the header in the same form (words, clk/bit, max, engines, pins, host, events, timing).
2. Put `.deadline` after every guarded instruction whose follow-up is timing-critical and `.assume armed` where a wait is guaranteed by the protocol; the assembler fails the build if a path is too slow.
3. Add an ISS test in `sw/tests/` against an independent model, then a cocotb lockstep test in `test/`.
4. Add a row to section 3 here and to [PROTOCOLS](PROTOCOLS.md) section 3.

## 7. Row counts, programs without a demo, notes

### 7.1 Rows per family

| Family | Rows |
|---|---|
| Brief: UART | 22 |
| Brief: SPI | 16 |
| Brief: I2C | 8 |
| Brief: Bridges (UART / SPI / I2C) | 2 |
| Stretch: USB low speed | 3 |
| Stretch: 10BASE-T Ethernet (and its management bits) | 9 |
| Others: CAN | 3 |
| Others: Debug and programming | 7 |
| Others: PS/2 | 2 |
| Others: Manchester | 3 |
| Others: Measurement | 3 |
| Others: Pulse, LED and motor | 13 |
| Others: Sensors and encoders | 14 |
| Others: Other buses and links | 16 |
| Others: Fault injection | 1 |
| Others: Flexibility trial (drawn 17 Dec 2026) | 8 |
| **Total** | **130** |

### 7.2 Programs with no host example

No runnable demo for these rows. Most have a host library (named in the table) that the tests use; the ones marked "no host code at all" are driven only from tests.

- **Brief: UART:**
  - UART with autobaud (0x55 sync): peer (RX)
  - Framed UART TX: RS-485, LIN controller, DMX512, Modbus RTU presets: controller (TX)
  - UART RX with gap timing (idle timeout, Modbus RTU framing): peer (RX)
  - UART RX with break by length (DMX512 RX, LIN): peer (RX)
  - 9-bit multidrop RX, own-address match: target (no host code at all)
  - UART RX, 3-sample majority + noise flag: peer (RX) (no host code at all)
  - Half-duplex single-wire UART, collision detect (SDI-12, UPDI presets): peer (TX + RX)
  - IrDA SIR: peer (TX) (no host code at all)
  - IrDA SIR: peer (RX) (no host code at all)
  - LIN responder (controller: uart_frm preset + host): target
  - ISO 7816-3 T=0 character layer: controller (terminal) or target (card)
  - DMX512 (preset: uart_frm DMX + uart_brk): controller (TX) and target (RX)
  - Modbus RTU (preset: uart_frm + uart_gap MODBUS=1): controller or target
  - LIN controller (preset: uart_frm + host): controller
  - SDI-12 (preset: uart_hd): controller (data recorder) or target (sensor)
  - MIDI (uart_tx / uart_rx at 31250 baud): peer (TX / RX)
  - Profibus-DP UART layer (uart_frm + uart_gap): controller or target
  - UPDI programmer and target emulator (uart_hd preset): controller (programmer) / target
  - Futaba S.BUS (uart_tx + uart_gap): peer (TX / RX)
- **Brief: SPI:**
  - SPI, both data lines: monitor
  - SPI 3-wire (half duplex); dual read with spi_dsmp: controller
  - SPI dual read, second data line (with spi_hd DUAL=1): controller (helper engine)
  - SPI 3-wire target; National Microwire device (NSM=1): target (no host code at all)
  - Microwire: 93C46 EEPROM and National frame: controller
  - Microwire 93C46 EEPROM emulation: target
  - TI SSI: controller
  - TI SSI: target (or receive-only)
  - SPI daisy-chain device: target (no host code at all)
  - SPI 24 / 32-bit word: target
  - SPI serial flash personality: target
  - Quad SPI flash read 6Bh (qspi_smp + spi_hd DUAL=1): controller
  - SD card in SPI mode: controller
  - MAX7219 LED driver chain (spi_ctrl unchanged): controller
- **Brief: I2C:**
  - I2C: monitor
  - Multi-controller I2C (with bus watcher i2c_busw): controller
  - I2C bus watcher (busy / arbitration flags for i2c_mc): monitor (helper engine) (no host code at all)
  - SMBus with Packet Error Checking: controller
  - 24C01 / 24C02 EEPROM personality: target
  - Register-map sensor personality: target
- **Stretch: USB low speed:**
  - USB low speed, one directly attached device: controller (host) (no host code at all)
  - USB low speed sniffer (no pad driven): monitor (no host code at all)
- **Stretch: 10BASE-T Ethernet (and its management bits):**
  - 10BASE-T link pulses NLP / FLP: peer (TX)
  - 10BASE-T link integrity, FLP decode: peer (RX)
  - MII 10 Mb/s TX to a PHY chip: controller (MAC)
  - CRC-32 (IEEE 802.3 FCS) on the shared LFSR: helper (no wire)
  - MDIO clause 22 + 45: controller (station)
  - MDIO PHY / MMD emulator: target (PHY)
- **Others: CAN:**
  - CAN listen-only and CAN FD monitor (can2b LISTEN=1, FD=1): monitor
- **Others: Debug and programming:**
  - JTAG: controller (probe)
  - JTAG TAP emulator: target (no host code at all)
  - SWD: controller (probe)
  - SWD DP emulator, v1 and v2 multidrop: target
  - SWO trace, Manchester: peer (RX) (no host code at all)
  - SWO trace, NRZ (uart_rx unchanged): peer (RX)
  - SWIM (STM8): controller (host)
- **Others: PS/2:**
  - PS/2 keyboard / mouse side: target (device)
  - PS/2: controller (host)
- **Others: Measurement:**
  - Frequency counter: monitor
  - NEC IR receiver (from an IR receiver module): peer (RX)
- **Others: Pulse, LED and motor:**
  - SK6812 LED stream (ws2812 QUAD=1): controller (TX) (no host code at all)
  - APA102 / SK9822 LED chain: controller (TX)
  - DShot150 / 300 / 600: controller (TX)
  - PPM (RC) generate: controller (TX)
  - Quadrature encoder decode: peer (RX)
  - Quadrature encoder generate: peer (TX)
  - Step / direction pulses: controller (TX)
  - Infrared TX with carrier: peer (TX)
  - Infrared RX (demodulated): peer (RX)
  - HC-SR04 ultrasonic: controller (measuring side)
  - HC-SR04 sensor emulator: target
- **Others: Sensors and encoders:**
  - 1-Wire (standard and overdrive): controller
  - 1-Wire scripted device: target (no host code at all)
  - DHT22 reader: controller
  - DHT22 sensor emulator: target
  - HX711 24-bit ADC reader: controller
  - HX711 emulator: target
  - SSI and BiSS-C encoder: controller (master)
  - SSI / BiSS-C encoder emulator: target
  - SENT (SAE J2716): peer (RX, ECU side)
  - SENT (SAE J2716): peer (TX, sensor side)
  - PSI5: peer (TX, sensor side)
  - PSI5: peer (RX, ECU side)
  - Wiegand: peer (TX)
  - Wiegand: peer (RX)
- **Others: Manchester:**
  - Differential Manchester: peer (TX)
  - Differential Manchester: peer (RX)
- **Others: Other buses and links:**
  - DALI: controller (master)
  - DALI control gear: target
  - HDMI-CEC: controller (initiator)
  - HDMI-CEC: target (follower)
  - SAE J1850 VPW: peer (node)
  - SAE J1850 PWM: peer (node)
  - I2S 16-bit stereo, optional receive: controller
  - S/PDIF (IEC 60958): peer (TX)
  - S/PDIF (IEC 60958): peer (RX)
  - TM1637 display driver with keyscan: controller
  - IRIG-B DC level shift: peer (TX)
  - IRIG-B DC level shift: peer (RX)
  - SpaceWire burst: peer (TX)
  - SpaceWire bit receiver: peer (RX)
  - SMPTE LTC: peer (TX)
  - SMPTE LTC: peer (RX)
- **Others: Flexibility trial (drawn 17 Dec 2026):**
  - TDM audio, 8 slots of 16 bits: controller (TX, bus master)
  - TDM audio, 8 slots of 16 bits: target (RX, bus slave)
  - Low Pin Count (LPC), I/O cycles: controller (host)
  - EM4100 RFID, digital data line: peer (tag, TX)
  - EM4100 RFID, digital data line: peer (reader, RX)
  - Qi power receiver backchannel: peer (TX)
  - Qi power receiver backchannel: peer (RX)
  - SEGA Maple bus: controller (host)

### 7.3 Notes

- The table covers all 112 `.s` files in [docs/spec/programs](spec/programs). Presets and options that the docs list as protocols of their own (DMX512, Modbus RTU, LIN controller, SDI-12, MIDI, Profibus-DP, UPDI, S.BUS, MAX7219, SK6812, CAN listen-only / FD monitor, SWO NRZ, ARP / UDP, fault injection) have their own rows, so some programs appear more than once.
- 10BASE-T receive is the RTL block [src/jspe_eth_rx.v](../src/jspe_eth_rx.v) ([spec](spec/eth_rx.md)), not a program. It has a row so the family is complete.
- Left out: [sw/trial/template/prog.s](../sw/trial/template/prog.s) (a template) and USB full speed, a feasibility probe with no product program ([test_f12_usbfs.py](../sw/tests/test_f12_usbfs.py#L1)).
- Two ISS files cover every program except the five of the flexibility trial and are not listed per row: [test_sweep.py](../sw/tests/test_sweep.py#L1) (assembler timing bound against the ISS for every guarded instruction) and [test_bounds.py](../sw/tests/test_bounds.py).
- The rows with "RTL: none" have run in the ISS only.
- Two sources round differently: Manchester is 2.2 / 2.7 Mbit/s in its header and 2.27 / 2.78 in the "Modes and rates" table.

## 8. Flexibility trial

What was designed in, and what was not: the first protocols ran on the RTL of the 18 Nov freeze. Since then the RTL has changed three times: a reset bug fix found by formal verification (D109), a generic memory feeder (D249) and the 10BASE-T receive block (8 Dec). Every other protocol added since is a program on that chip. UART, SPI and I2C were in the brief. WS2812 and Manchester were sketched while the ISA was written. CAN 2.0A/B, USB low speed, JTAG, SWD, bridges, monitors, measurement, fault injection and families 11 and 12 came later.

Cleo's main claim is that it runs protocols it was not designed for. This trial tests that on protocols nobody chose: five of the 25 below are drawn after the rules are public. The rules, the pool and the draw script are fixed by the commit that adds this file; results are appended under "Results", whatever they are.

Added after the trial: Counts as of `4ec5fad` (branch applications, 2026-12-24; `src/` = tag `rtl-freeze`), all passing: 4 085 assembler and simulator tests, 232 formal properties and 329 covers in [verify run 51518109734](https://github.com/NotCleo/JS-PE/actions/runs/51518109734); 193 system tests at RTL (15 of them trial tests) and 65 block tests in [test run 51518109739](https://github.com/NotCleo/JS-PE/actions/runs/51518109739); gate level 191/191 (the 2 use-case tests run at gate level in the final gds run) in [gds run 50610213595](https://github.com/NotCleo/JS-PE/actions/runs/50610213595); SDF, netlist equivalence and power in [sdf run 50610217136](https://github.com/NotCleo/JS-PE/actions/runs/50610217136), [neteq run 50610219945](https://github.com/NotCleo/JS-PE/actions/runs/50610219945) and [power run 50610223642](https://github.com/NotCleo/JS-PE/actions/runs/50610223642). Any other count below belongs to the older run named with it.

### Draw

- Beacon: drand quicknet (League of Entropy), chain `52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971`, round **34901812**, published at **2026-12-17 12:00:00 UTC** (genesis 1692803367, period 3 s).
- Value: `https://api.drand.sh/52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971/public/34901812` (any drand relay serves the same round). Fields `randomness` and `signature`.
- Draw: `python3 sw/trial/draw.py <randomness> <signature>`. It sorts the pool ids by SHA-256(randomness bytes ‖ id) and takes the first five; the second argument checks randomness = SHA-256(signature). The BLS signature can be checked with any drand client.
- Fallback, only if that round is still unpublished on 18 Dec 12:00 UTC: the NIST Randomness Beacon 2.0 pulse of 2026-12-18 12:00:00 UTC, `python3 sw/trial/draw.py <outputValue>`; the time box then starts at that instant.

### Pool

Selection: none is implemented in this repository, and none is only a register map over a transport that is (UART, SPI, I2C, 1-Wire, CAN, USB). Rows 1-15 have a decoder in libsigrokdecode 0.5.3; rows 16-25 are defined by the cited specification. The "required" column is the whole functional bar and does not change after the draw.

| # | id | protocol | required (Cleo's role, content, rate) | checked by |
|---|---|---|---|---|
| 1 | `dcf77` | DCF77 time code | station: one full minute frame with time, date and parity | sigrok `dcf77` |
| 2 | `morse` | Morse code | send and receive "CQ CQ DE CLEO K" at 20 words/min | sigrok `morse` |
| 3 | `pt2262` | PT2262 remote control | encoder and decoder: 12-symbol code word with sync, oscillator period unit 350 µs | sigrok `rc_encode` |
| 4 | `qi` | Qi receiver backchannel | send and receive Signal Strength, Identification and Configuration packets, 2 kbit/s | sigrok `qi` |
| 5 | `em4100` | EM4100 RFID | tag and reader (digital data line): 64-bit ID frame, Manchester, RF/64 at 125 kHz | sigrok `em4100` |
| 6 | `t55xx` | T55xx RFID downlink | reader: write one block (gap-coded) | sigrok `t55xx` |
| 7 | `oregon` | Oregon Scientific v2.1 | sensor and receiver: one temperature message | sigrok `ook_oregon` |
| 8 | `miller` | modified Miller (ISO/IEC 14443-2 type A) | send and receive REQA and one standard frame, 106 kbit/s | sigrok `miller` |
| 9 | `usbpd` | USB Power Delivery (CC line) | source: Source_Capabilities with CRC-32, receive GoodCRC, BMC 300 kbit/s ±10 % | sigrok `usb_power_delivery` |
| 10 | `pdi` | Atmel PDI | programmer: enable PDI, read the 3-byte device signature, clock ≥ 500 kHz | sigrok `avr_pdi` |
| 11 | `sd1bit` | SD card, SD bus mode, 1 bit | host: CMD0, 8, ACMD41, 2, 3, 7, read one 512-byte block; 400 kHz init, data ≥ 1 MHz | sigrok `sdcard_sd` |
| 12 | `iec` | Commodore IEC serial bus | controller: LISTEN and send 8 bytes, TALK and receive 8 bytes with EOI | sigrok `iec` |
| 13 | `lpc` | Low Pin Count bus | host: one I/O write and one I/O read with wait states, LCLK ≥ 500 kHz | sigrok `lpc` |
| 14 | `maple` | SEGA Maple bus | host: Device Info request and its reply, 1 Mbit/s | sigrok `maple_bus` |
| 15 | `tdm` | TDM audio | transmitter and receiver: 8 slots of 16 bits with frame sync, bit clock ≥ 1 MHz | sigrok `tdm_audio` |
| 16 | `hdlc` | HDLC, synchronous NRZ with clock | send and receive frames: flags, zero insertion, FCS-16, 1 Mbit/s | ISO/IEC 13239 |
| 17 | `unio` | UNI/O | master: standby, start header, write then read an 11LC EEPROM, 100 kbit/s | Microchip UNI/O Bus Specification, DS22076 |
| 18 | `hdq` | TI HDQ | host and gauge: write and read one register | TI application report SLUA408A |
| 19 | `dcc` | NMRA DCC | command station and decoder: preamble, address, speed instruction, error byte | NMRA S-9.1 and S-9.2 |
| 20 | `adb` | Apple Desktop Bus | host: attention, sync, Talk register 3, Listen; host timing ±3 % | Apple Desktop Bus specification; Apple Technical Note HW01 |
| 21 | `milstd1553` | MIL-STD-1553B | bus controller: command and 4 data words to a terminal, receive its status, 1 Mbit/s | MIL-STD-1553B |
| 22 | `arinc429` | ARINC 429 | send and receive 32-bit words with odd parity, RZ on two lines, 100 kbit/s | ARINC 429 Part 1 |
| 23 | `i3c` | MIPI I3C, SDR | controller: ENTDAA, one private write and one private read, SCL ≥ 1 MHz | MIPI I3C Basic v1.1.1 |
| 24 | `endat` | EnDat 2.2 | master: "encoder send position values" with CRC-5, clock ≥ 1 MHz | Heidenhain Technical Information ID 383942 |
| 25 | `bdc` | HCS08 background debug (BDC) | host: SYNC, WRITE_BYTE and READ_BYTE, target BDC clock 4 MHz | Freescale HCS08 Family Reference Manual (HCS08RMv1) |

### Pass criteria

A drawn protocol is PASS only if all of these hold, otherwise FAIL. There is no partial pass.

1. Program: assembled by the assembler as it is, lint as errors, no warnings.
2. ISS: tests against a partner model written from the specification (not from the program) pass, with no notes or overruns.
3. RTL: a cocotb test of the same traffic passes with the pads equal to the ISS on every clock.
4. Gate level: that test passes on the netlist of the GDS run of the tested `src/`.
5. Rows 1-15: `sigrok-cli` decodes the RTL pad waveform to exactly the expected data and prints no warning. Rows 16-25: a reference decoder written from the specification, in a file separate from the partner model, does the same on the RTL waveform. A decoder limitation does not turn a FAIL into a PASS; its cause is reported beside the verdict.
6. No change to `src/`, the instruction set, the assembler or the ISS. The chip under test is `src/` at tag `rtl-freeze` as it stands at the draw instant. A bug in any of these that blocks a protocol makes it FAIL and is reported.

Allowed: engine programs, host (RP2350) code, partner models and tests; external transceivers or level shifters, named in the result. For protocols slower than 10 kbit/s a build with a scaled clock constant is allowed (all ratios unchanged, as in [VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)).

### Rules of conduct

- Time box: 72 hours from the draw instant, ending **2026-12-20 12:00 UTC**. What is committed and pushed by then is the result.
- One draw, no redraws, no substitutions. A drawn protocol that turns out to be infeasible is a FAIL with the reason.
- No program, model or test for a pool protocol is written before the draw.
- Every failure is reported as it is, with its cause, next to the passes.
- The work is AI-assisted like the rest of the project ([AI_USAGE.md](AI_USAGE.md)); the result lists the commits.

### Run checklist

Added 2026-12-08, before the draw. It changes no rule, pool entry or pass criterion; where it differs from them, they hold. Row numbers T.n are in [PROTOCOLS](PROTOCOLS.md) section 9. Ticked after the trial: every item was done; the CI runs on main are listed per protocol under Entries.

At the draw:

- [x] Run the draw command, copy randomness, signature and its output under Results, commit and push (the "draw commit").
- [x] `git diff --exit-code rtl-freeze HEAD -- src` is empty; record `git rev-parse rtl-freeze`.
- [x] Netlist: `make gl-fetch RUN=<GDS run of that src/>` (range requests, about 1 MB; prints the run's commit, and `git diff --exit-code <that commit> rtl-freeze -- src` must be empty; since Gate 2: run 49389605957 (commit 451bfdc, `src/` = tag rtl-freeze 2387fee), artifact kept until about 2027-03-14; if the tag moves again, the run of the new `src/`).

For each of the five (`<id>` = pool id):

- [x] Work folder: `python3 sw/trial/new_protocol.py <id>` writes the stubs below from `sw/trial/template/` (checked by `sw/tests/test_trial_template.py`) and adds the cocotb module to `test/Makefile`; it refuses a pool id before the draw.
- [x] Design note and program: `docs/spec/programs/<id>_design.md`, `docs/spec/programs/<id>.s`.
- [x] Partner model from the specification; rows 16-25 also a reference decoder in its own file.
- [x] Criteria 1 and 2: `JSPE_LINT=error python3 -m pytest sw/tests/test_trial_<id>.py`, no warnings, notes or overruns.
- [x] Criterion 3: `test/test_trial_<id>.py`, added to `COCOTB_TEST_MODULES` in `test/Makefile`; `make -C test COCOTB_TEST_MODULES=test_trial_<id>`, then `python3 -m cocotb_tools.check_results test/results.xml` (make alone does not fail).
- [x] Criterion 4: `make gl-all M=test_trial_<id>`.
- [x] Criterion 5, rows 1-15: a `sigrok_hook.case` whose annotation list includes every warning and error class of the decoder; `make sigrok M=test_trial_<id>` (`ook_oregon` is stacked on `ook`). Rows 16-25: the reference decoder on the RTL pad levels.
- [x] Criterion 6: `git diff --exit-code rtl-freeze HEAD -- src` and `git diff --exit-code <draw commit> HEAD -- sw/jspe_asm.py sw/jspe_iss.py sw/gen_isa.py docs/spec/isa.yaml`, both empty.
- [x] Log entry (form below), commit, push.

Before the end of the time box:

- [x] Results table and the T.n matrix rows filled; full `make sigrok` (rewrites [VERIFICATION 14](VERIFICATION.md#14-sigrok-cross-check)).
- [x] CI green on the pushed commit; its run ids in the log entries. Pushed before 2026-12-20 12:00 UTC.

### Results

Draw: drand quicknet round 34901812, published 2026-12-17 12:00:00 UTC (17:30 IST), fetched from `https://api.drand.sh/52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971/public/34901812`.

- randomness `a10835f05d16204b59bd55cd875991a9b3d4dff16326f177cee6622dc9f45ef0`
- signature `b85bed2f9e18e47ceba46cd29e1f2e620dcb8d8066d9a5d0c8fd4bb0678bf39edbfb050e4fc68607eca1b7d9589abfb1`
- `python3 sw/trial/draw.py <randomness> <signature>` (signature check passes): 1 `tdm`, 2 `lpc`, 3 `em4100`, 4 `qi`, 5 `maple`

Late start: the value was public from 17:30 IST; the draw command was run and the work started at 2026-12-17 19:00 IST (13:30 UTC), 1 h 30 min into the 72 h box. The box still ends 2026-12-20 12:00 UTC. Nothing for a pool protocol was written before the draw.

Chip under test: `src/` = tag rtl-freeze, commit `2387fee53e0b8824d3607d1c72cbb6c8a3381768`; `git diff --exit-code rtl-freeze HEAD -- src` is empty. Netlist: GDS run 49389605957, commit 451bfdc, no `src/` difference to rtl-freeze; SHA-256 `966fb91485f09bbfbdcb2d584f1311c9b0a771f38d8618d9e6e1f07b6846f69c`, fetched again at the start and equal to the local file.

Dry runs of the draw command (not the trial): drand round 1000000 (2026-12-08) gives `hdlc`, `tdm`, `bdc`, `endat`, `hdq` (rows T.16, T.15, T.25, T.24, T.18); round 12345678 (2026-12-14, 2024-10-25 07:13:18 UTC) gives `usbpd`, `unio`, `iec`, `oregon`, `endat` (rows T.9, T.17, T.12, T.7, T.24); the signature check passes in both.

| draw | id | row | words / engines | 1 lint | 2 ISS | 3 RTL | 4 GL | 5 decode | 6 chip unchanged | verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | tdm | T.15 | 59 (46 + 13) / 2 | PASS | PASS | PASS | PASS | PASS | yes | **PASS** |
| 2 | lpc | T.13 | 144 (136 + 8) / 2 | PASS | PASS | PASS | PASS | FAIL (decoder) | yes | **FAIL** |
| 3 | em4100 | T.5 | 66 (19 + 47) / 2 | PASS | PASS | PASS | PASS | PASS | yes | **PASS** |
| 4 | qi | T.4 | 85 (26 + 59) / 2 | PASS | PASS | PASS | PASS | PASS | yes | **PASS** |
| 5 | maple | T.14 | 138 / 1 | PASS | PASS | PASS | PASS | PASS | yes | **PASS** |

Summary (draw order; first pass = time to the first passing version, IST on 2026-12-17):

| protocol | status | ISS | RTL | GL (random / X power-up) | independent decode | first pass | notes |
|---|---|---|---|---|---|---|---|
| `tdm` | PASS | 56 | 3/3 | 3/3, 3/3 | sigrok 2/2 | 23 min | no program bug found |
| `lpc` | **FAIL** | 36 | 3/3 | 3/3, 3/3 | sigrok 0/2, own reference decoder 3/3 in RTL and GL (it reads the pad log, checked equal to the chip pads every clock) | 20 min | the sigrok decoder cannot read the cycles the row asks for |
| `em4100` | PASS | 54 | 3/3 | 3/3, 3/3 | sigrok 2/2 | 21 min | time scaled by 64 for RTL and GL |
| `qi` | PASS | 136 | 3/3 | 3/3, 3/3 | sigrok 2/2 | 31 min | time scaled by 62.5 for RTL and GL |
| `maple` | PASS | 37 | 3/3 | 3/3, 3/3 | sigrok 2/2 | 26 min | not scaled |

The times overlap: gate-level runs of one protocol went on while the next was written. A review of all five programs followed from 20:50 to 22:45 (see "Review" below); the numbers here are those of the reviewed programs. Nothing needed a frozen file. Nothing was run on hardware.

**Verdict: 4 of 5 PASS (tdm, em4100, qi, maple); lpc FAIL: it failed criterion 5: the sigrok decode check that was fixed before the draw.** Total time about 3 h 50 min, review included: work started 19:00 IST, the reviewed programs were committed at 22:51 IST on 2026-12-17.

Timing: 44 of 112 programs carry 118 `.deadline` checks; the rest rely on the test_sweep arming sweep and lockstep tests. The five trial programs have no `.deadline` and are not in the sweep, so their timing is shown by their tests only: ISS, RTL and gate level at the stated rates and limits.

The decoders of the pool were not dry-run before the draw: that `lpc` cannot decode the cycles its row asks for was found during the trial.

Log entry, one per drawn protocol:

```
### <draw>. <id>: PASS or FAIL
- commits:
- command and last output line for criteria 1-6:
- CI runs (test, verify):
- netlist GDS run:
- external parts, scaled clock constant:
- cause of a FAIL, decoder limitations:
```

#### Entries

##### 8.1 tdm: PASS
- CI on main: RTL 3/3 in test [50444610676](https://github.com/NotCleo/JS-PE/actions/runs/50444610676) and, at the trial's merge commit 2a712b0, [50353869413](https://github.com/NotCleo/JS-PE/actions/runs/50353869413); ISS without the slow tests in verify [50455864746](https://github.com/NotCleo/JS-PE/actions/runs/50455864746) and, at 2a712b0, [50353869493](https://github.com/NotCleo/JS-PE/actions/runs/50353869493); gate level 3/3 in gds [50439717436](https://github.com/NotCleo/JS-PE/actions/runs/50439717436); sigrok row in the committed [SIGROK.md](https://github.com/NotCleo/JS-PE/blob/4728ac9/docs/SIGROK.md?plain=1#L55)
- commits: 9367030, then d05eb52 (review)
- time: 2026-12-17 19:06 to 19:29 IST
- program: [tdm.s](spec/programs/tdm.s), 59 words, 2 engines, default slot map, host link B = 4; 1.024 MHz default; note [tdm_design.md](spec/programs/tdm_design.md)
- 1, 2: `JSPE_LINT=error pytest sw/tests/test_trial_tdm.py`: 56 passed
- 3: `make -C test COCOTB_TEST_MODULES=test_trial_tdm`: TESTS=3 PASS=3 FAIL=0 SKIP=0
- 4: `make gl-all M=test_trial_tdm`: PASS 3, FAIL 0, SKIP 0 of 3 with random power-up (seeds 1342539841, 1008376702, 62925004), the same with X power-up (`GL_RAND=0`)
- 5: `make sigrok M=test_trial_tdm`: 2 cases, 2 passed, 0 failed
- 6: both `git diff --exit-code` commands empty
- netlist GDS run: 49389605957
- external parts, scaled clock constant: none
- problems: the first gate-level call ran no test: some test modules put sw/tests, which has a file of the same name, in front of `sys.path`. Trial modules now stand first in `COCOTB_TEST_MODULES` (test/Makefile)

##### 8.3 em4100: PASS
- CI on main: RTL 3/3 in test [50444610676](https://github.com/NotCleo/JS-PE/actions/runs/50444610676) and, at the trial's merge commit 2a712b0, [50353869413](https://github.com/NotCleo/JS-PE/actions/runs/50353869413); ISS without the slow tests in verify [50455864746](https://github.com/NotCleo/JS-PE/actions/runs/50455864746) and, at 2a712b0, [50353869493](https://github.com/NotCleo/JS-PE/actions/runs/50353869493); gate level 3/3 in gds [50439717436](https://github.com/NotCleo/JS-PE/actions/runs/50439717436); sigrok row in the committed [SIGROK.md](https://github.com/NotCleo/JS-PE/blob/4728ac9/docs/SIGROK.md?plain=1#L18)
- commits: 62518ea, then d05eb52 (review)
- time: 2026-12-17 19:21 to 19:42 IST
- program: [em4100.s](spec/programs/em4100.s), 66 words and a 4-word buffer, 2 engines, default slot map; note [em4100_design.md](spec/programs/em4100_design.md)
- 1, 2: `JSPE_LINT=error pytest sw/tests/test_trial_em4100.py`: 54 passed (one of them at the real 512 µs per bit)
- 3: `make -C test COCOTB_TEST_MODULES=test_trial_em4100`: TESTS=3 PASS=3 FAIL=0 SKIP=0
- 4: `make gl-all M=test_trial_em4100`: PASS 3, FAIL 0, SKIP 0 of 3 with random power-up (seeds 1122235821, 1089349105, 2120662631), the same with X power-up
- 5: `make sigrok M=test_trial_em4100`: 2 cases, 2 passed, 0 failed; the second case has a wrong data bit on purpose and the decoder reports its row and its column parity error (the reader on the chip reports the frame with one event 1)
- 6: both `git diff --exit-code` commands empty
- netlist GDS run: 49389605957
- external parts, scaled clock constant: modulator / demodulator front end; RTL, GL and sigrok at BIT = 400 instead of 25600 (factor 64)
- problems: two reader bugs found by the ISS tests and fixed in the program: every second frame was skipped, and a good frame right behind a damaged one

##### 8.4 qi: PASS
- CI on main: RTL 3/3 in test [50444610676](https://github.com/NotCleo/JS-PE/actions/runs/50444610676) and, at the trial's merge commit 2a712b0, [50353869413](https://github.com/NotCleo/JS-PE/actions/runs/50353869413); ISS without the slow tests in verify [50455864746](https://github.com/NotCleo/JS-PE/actions/runs/50455864746) and, at 2a712b0, [50353869493](https://github.com/NotCleo/JS-PE/actions/runs/50353869493); gate level 3/3 in gds [50439717436](https://github.com/NotCleo/JS-PE/actions/runs/50439717436); sigrok row in the committed [SIGROK.md](https://github.com/NotCleo/JS-PE/blob/4728ac9/docs/SIGROK.md?plain=1#L41)
- commits: 8d98442, then d05eb52 (review)
- time: 2026-12-17 19:35 to 20:06 IST
- program: [qi.s](spec/programs/qi.s), 85 words, 2 engines, default slot map; note [qi_design.md](spec/programs/qi_design.md)
- 1, 2: `JSPE_LINT=error pytest sw/tests/test_trial_qi.py`: 136 passed (one of them at the real 500 µs per bit)
- 3: `make -C test COCOTB_TEST_MODULES=test_trial_qi`: TESTS=3 PASS=3 FAIL=0 SKIP=0
- 4: `make gl-all M=test_trial_qi`: PASS 3, FAIL 0, SKIP 0 of 3 with random power-up (seeds 1840226064, 513523146, 1472980365), the same with X power-up
- 5: `make sigrok M=test_trial_qi`: 2 cases, 2 passed, 0 failed; the second case has a wrong data bit on purpose and the decoder reports its parity and checksum errors
- 6: both `git diff --exit-code` commands empty
- netlist GDS run: 49389605957
- external parts, scaled clock constant: modulator / demodulator front end; RTL, GL and sigrok at BIT = 400 instead of 25000 (factor 62.5)
- problems: one receiver bug found by the ISS tests and fixed in the program: a packet cut off inside a byte made the receiver miss the event of the next packet

##### 8.5 maple: PASS
- CI on main: RTL 3/3 in test [50444610676](https://github.com/NotCleo/JS-PE/actions/runs/50444610676) and, at the trial's merge commit 2a712b0, [50353869413](https://github.com/NotCleo/JS-PE/actions/runs/50353869413); ISS without the slow tests in verify [50455864746](https://github.com/NotCleo/JS-PE/actions/runs/50455864746) and, at 2a712b0, [50353869493](https://github.com/NotCleo/JS-PE/actions/runs/50353869493); gate level 3/3 in gds [50439717436](https://github.com/NotCleo/JS-PE/actions/runs/50439717436); sigrok row in the committed [SIGROK.md](https://github.com/NotCleo/JS-PE/blob/4728ac9/docs/SIGROK.md?plain=1#L34)
- commits: 66cd0e0, then d05eb52 (review)
- time: 2026-12-17 19:51 to 20:17 IST
- program: [maple.s](spec/programs/maple.s), 138 words, 1 engine, default slot map; note [maple_design.md](spec/programs/maple_design.md)
- 1, 2: `JSPE_LINT=error pytest sw/tests/test_trial_maple.py`: 37 passed
- 3: `make -C test COCOTB_TEST_MODULES=test_trial_maple`: TESTS=3 PASS=3 FAIL=0 SKIP=0
- 4: `make gl-all M=test_trial_maple`: PASS 3, FAIL 0, SKIP 0 of 3 with random power-up (seeds 1742194610, 1539562345, 657462399), the same with X power-up
- 5: `make sigrok M=test_trial_maple`: 2 cases, 2 passed, 0 failed; the second case has a wrong checksum on purpose and the decoder reports it
- 6: both `git diff --exit-code` commands empty
- netlist GDS run: 49389605957
- external parts, scaled clock constant: pull-ups; not scaled
- problems: one program bug found by the ISS tests and fixed: the checksum XOR overwrote the zero flag of the byte counter

##### 8.2 lpc: FAIL
- CI on main: RTL 3/3 in test [50444610676](https://github.com/NotCleo/JS-PE/actions/runs/50444610676) and, at the trial's merge commit 2a712b0, [50353869413](https://github.com/NotCleo/JS-PE/actions/runs/50353869413); ISS without the slow tests in verify [50455864746](https://github.com/NotCleo/JS-PE/actions/runs/50455864746) and, at 2a712b0, [50353869493](https://github.com/NotCleo/JS-PE/actions/runs/50353869493); gate level 3/3 in gds [50439717436](https://github.com/NotCleo/JS-PE/actions/runs/50439717436); sigrok row in the committed [SIGROK.md](https://github.com/NotCleo/JS-PE/blob/4728ac9/docs/SIGROK.md?plain=1#L29) and failure notes [F10](https://github.com/NotCleo/JS-PE/blob/4728ac9/docs/SIGROK.md?plain=1#L73), [F11](https://github.com/NotCleo/JS-PE/blob/4728ac9/docs/SIGROK.md?plain=1#L74)
- commits: 3f4b0fb, then d05eb52 (review)
- time: 2026-12-17 20:06 to 20:26 IST
- program: [lpc.s](spec/programs/lpc.s), 144 words, 2 engines, slot map 0, 1, 0, 1 (E2 and E3 stopped); note [lpc_design.md](spec/programs/lpc_design.md)
- 1, 2: `JSPE_LINT=error pytest sw/tests/test_trial_lpc.py`: 36 passed
- 3: `make -C test COCOTB_TEST_MODULES=test_trial_lpc`: TESTS=3 PASS=3 FAIL=0 SKIP=0
- 4: `make gl-all M=test_trial_lpc`: PASS 3, FAIL 0, SKIP 0 of 3 with random power-up (seeds 1942881088, 166726542, 1190801407), the same with X power-up
- 5: **fails**: `make sigrok M=test_trial_lpc`: 2 cases, 0 passed, 2 failed (0 unexplained)
- 6: both `git diff --exit-code` commands empty
- netlist GDS run: 49389605957
- external parts, scaled clock constant: pull-ups on LAD; not scaled
- cause of the FAIL, a decoder limitation: `lpc` of libsigrokdecode 0.5.3 ("Only memory read/write is currently supported/tested" in its source) expects the data of every cycle after SYNC and exactly one SYNC clock. So no waveform of an I/O write, or of an I/O read with wait states, can decode; ideal waveforms made without the chip fail the same way. Both cycles are required by the row, so this pool row could not pass as written. The pool table, written before the draw, does not mention this limit
- extra evidence, not a criterion: the decoder [trial_lpc_ref.py](../sw/tests/trial_lpc_ref.py), written from memory of the LPC bus and then checked against the published LPC specification (no difference found), reads both cycles correctly from the RTL pads. It has the same author as the program, so it is weaker than sigrok
- problems: none in the first pass; see the review

#### Review

After the first pass of all five, a review by a separate AI agent (2026-12-17 20:50 to 22:45 IST with the fixes and reruns) found bugs which the first tests had missed. All were in programs or tests, none in the chip, the assembler or the ISS:

- `qi`: a packet whose preamble is cut off made the receiver lose the next packet as well
- `lpc`: with a slow host, an error SYNC could cost the read data; an odd clock period was accepted and gave a wrong rate, now an assembler error
- `maple`: wrong start and end patterns were accepted
- tests: cases added for each of these, for slow hosts (ISS only: the RTL bench has no slow-host model), and one more RTL and gate-level test per protocol. Those RTL tests carry the same kinds of traffic as the ISS tests, with fewer cases

Every criterion was run again on the changed files; the entries above hold only the new results.

Sources: the partner models were written from memory of the public formats. Checked afterwards: `lpc` against the published specification, `maple` and `em4100` against public format descriptions, `qi` in part against a receiver data sheet, `tdm` against nothing but the sigrok decoder. The design notes name the sources.

Correction: commits 8d98442 and 66cd0e0 also overwrote row 4 of the pool table by a script error (a result written into the wrong table). 3f4b0fb restored it; pool, criteria and rules are equal to the draw commit b99c079. From b99c079 until the review commit `test_trial_draw.py` was red: it compares every row of the form number, quoted id with the pool, and the rows of the results table had that form too. The ids there are now unquoted; the test is unchanged.

CI runs on main: the totals are at the top of this file, the runs per protocol in the entries. The development-machine runs above (gate level in both power-up modes, sigrok, the two slow tests at the real rate) are not CI runs; their logs are in [trial_logs/](trial_logs/README.md).

## 9. Flexibility trial pool: status of all 25

One row per id of [section 8](#8-flexibility-trial) (row T.n = pool number n). The draw of 2026-12-17 12:00 UTC chose T.15, T.13, T.5, T.4 and T.14; they were built after it. The other 20 were not drawn and are not built. The pass bar is the pool table, not this one.

| # | id | Protocol | Status |
|---|---|---|---|
| T.1 | `dcf77` | DCF77 time code | VERIFY: not built, feasibility not measured; not drawn |
| T.2 | `morse` | Morse code | VERIFY: not built, feasibility not measured; not drawn |
| T.3 | `pt2262` | PT2262 remote control | VERIFY: not built, feasibility not measured; not drawn |
| T.4 | `qi` | Qi receiver backchannel | DONE: qi.s sender 26 + receiver 59 words, 2 engines; 2 kbit/s (RTL at BIT 400, scaled by 62.5); trial 2026-12-17, sigrok `qi` agrees |
| T.5 | `em4100` | EM4100 RFID | DONE: em4100.s tag 19 + reader 47 words, 2 engines; RF/64 at 125 kHz (RTL at BIT 400, scaled by 64); trial 2026-12-17, sigrok `em4100` agrees |
| T.6 | `t55xx` | T55xx RFID downlink | VERIFY: not built, feasibility not measured; not drawn |
| T.7 | `oregon` | Oregon Scientific v2.1 | VERIFY: not built, feasibility not measured; not drawn |
| T.8 | `miller` | modified Miller (ISO/IEC 14443-2 type A) | VERIFY: not built, feasibility not measured; not drawn |
| T.9 | `usbpd` | USB Power Delivery (CC line) | VERIFY: not built, feasibility not measured; not drawn |
| T.10 | `pdi` | Atmel PDI | VERIFY: not built, feasibility not measured; not drawn |
| T.11 | `sd1bit` | SD card, SD bus mode, 1 bit | VERIFY: not built, feasibility not measured; not drawn |
| T.12 | `iec` | Commodore IEC serial bus | VERIFY: not built, feasibility not measured; not drawn |
| T.13 | `lpc` | Low Pin Count bus | FAIL (trial) 2026-12-17: sigrok `lpc` cannot decode an I/O write or wait states. lpc.s host 136 + 8 words, 2 engines, LCLK 781 kHz; ISS, RTL and GL pass, pads read by a reference decoder |
| T.14 | `maple` | SEGA Maple bus | DONE: maple.s 138 words, 1 engine; 1 Mbit/s (ISS: receives to 2.3, sends to 2.08); trial 2026-12-17, sigrok `maple_bus` agrees |
| T.15 | `tdm` | TDM audio | DONE: tdm.s transmitter 46 + receiver 13 words, 2 engines; 1.024 MHz default, receiver to 2.5 MHz; trial 2026-12-17, sigrok `tdm_audio` agrees |
| T.16 | `hdlc` | HDLC, synchronous NRZ with clock | VERIFY: not built, feasibility not measured; not drawn |
| T.17 | `unio` | UNI/O | VERIFY: not built, feasibility not measured; not drawn |
| T.18 | `hdq` | TI HDQ | VERIFY: not built, feasibility not measured; not drawn |
| T.19 | `dcc` | NMRA DCC | VERIFY: not built, feasibility not measured; not drawn |
| T.20 | `adb` | Apple Desktop Bus | VERIFY: not built, feasibility not measured; not drawn |
| T.21 | `milstd1553` | MIL-STD-1553B | VERIFY: not built, feasibility not measured; not drawn |
| T.22 | `arinc429` | ARINC 429 | VERIFY: not built, feasibility not measured; not drawn |
| T.23 | `i3c` | MIPI I3C, SDR | VERIFY: not built, feasibility not measured; not drawn |
| T.24 | `endat` | EnDat 2.2 | VERIFY: not built, feasibility not measured; not drawn |
| T.25 | `bdc` | HCS08 background debug (BDC) | VERIFY: not built, feasibility not measured; not drawn |

## 10. History

The entries below use the page names of their time: CAPABILITY, PROGRAMS, PROTOCOL_MATRIX and INTERFACING are older pages that this page and [WIRING](WIRING.md) replaced (D580).

### 10.1 Corrections made while checking (2026-11-27)

| Cell | Was | Now, with evidence |
|---|---|---|
| UART RTS/CTS | claimed in CAPABILITY rows 1–2, PROGRAMS, INTERFACING | PROG: neither uart_tx.s nor uart_rx.s reads CTS or drives RTS; no test (built 2026-12-02, row 6.1) |
| SK6812 | listed with WS2812 (CAPABILITY row 7) | PART: T1H 840 ns is outside SK6812's 0.45–0.75 µs (met by `QUAD=1`, 2026-12-05, row 9.4) |
| SPI active-high CS | unverified | PROG: pad invert would do it; no test (built 2026-12-04, row 8.7) |
| I2C spike filter | DONE | PART: FILT exists; the I2C tests run with FILT = 0 |
| I2C bus recovery | PROG | PART: host step sequence in the i2c_ctrl.s header; untested (built 2026-12-04, row 7.5) |
| CAN FD no BRS | PART | PROG: nothing of FD is implemented |
| CAN EOF | PART | PROG: ACK delimiter and EOF both unchecked (can.s limit 4) |
| SWO | PROG | PART: the existing receivers decode it; no test (2026-11-27: NRZ tested, Manchester does not fit manchester.s framing, D234; 2026-11-28: Manchester = swo_man.s, ISS only, D240) |
| 9-bit multidrop | PROG | PART: 9-bit frames done, address match missing |
| SPI target response delay | DONE | PART: fixed one-byte latency |

### 10.2 Change log

| Date | Rows | Note |
|---|---|---|
| 2026-11-20 | 1–9 | first version, from program headers, PROGRESS and the test files |
| 2026-11-25 | G tag, 9, all | SRAM build shipped (D131): 512 words, G now also from run 45553919240 |
| 2026-11-25 | 10 | USB LS merged; default build = 512 words (D204) |
| 2026-11-25 | 9, all | CAN + UART concurrency measured (ISS 4 phases, timing equal to alone; RTL lockstep CU1) |
| 2026-11-26 | 1, 4, 6, 9, 13 | fault injection variants (D208–D211), EI1; limits rows for the FAULTS builds |
| 2026-11-25 | 11 | UART → SPI bridge (BACKLOG rank 1), ISS |
| 2026-11-25 | 12 | I2C → UART bridge, ISS |
| 2026-11-25 | 11, 12 | RTL lockstep BR1/BR2; row 12 states write-only target |
| 2026-11-26 | 14 | SPI monitor (BACKLOG rank 3), ISS; 12.5 MHz labelled simulation, bench ≤ 8 MHz |
| 2026-11-26 | 14–16 | I2C and UART monitors, MON1 (ISS), MON-R lockstep (SPI 12.5 MHz); UART speed modes measured (TS=0/1/2) |
| 2026-11-26 | 17, 18 | measurement programs meter.s and freq.s (D221, D222) |
| 2026-11-26 | 17–20 | NEC receiver and autobaud UART rows; meter/freq link rules and MEAS-R lockstep (D224) |
| 2026-11-27 | 1, 2, 7 | checked against PROTOCOL_MATRIX: RTS/CTS removed (not in the programs), SK6812 qualified |
| 2026-11-26 | 1, 9, 10, 11, 13, 16, 17 | scenario files linked (D225–D227); row 10: 147 words, IN decided first, late = 0 (D228) |
| 2026-11-27 | 21–25 | debug family: JTAG controller and TAP emulator, SWD host and DP emulator (multidrop), SWO NRZ (D230–D234) |
| 2026-11-27 | 26, 27 | PS/2 device and host (PROTOCOL_MATRIX 2.1, 2.2; D236–D238, reviewer fixes): ISS + PS2-R1 lockstep |
| 2026-11-28 | 27, 28 | PS/2 host framing-error retry bounded (3 Resends, then evt FERR; D239); SWO Manchester receiver swo_man.s (D240); both ISS only |
| 2026-11-28 | 29–33 | Ethernet family: link pulses TX / RX (9f91b50), CRC-32, MDIO station and PHY emulator (D241–D243); ISS + ETH-R1 / ETH-R2 lockstep; RMII / MII route NO (D244) |
| 2026-11-29 | 33, 34 | mdio_phy limits measured (D246); MII 10 Mb/s TX mii_tx.s (D245), RMII-10 reclassified with the 2-engine probe (D244); ISS + ETH-R3 lockstep |
| 2026-11-30 | 35–37 | USB LS completion (D261–D266): device CRC-5 / bus reset / suspend options, sniffer, host; ISS + USB-F1..F6 lockstep |
| 2026-11-30 | 38, 39 | CAN completion (D268–D272): can2b.s node, listen-only and FD monitor; ISS + CAN-F1..F10 lockstep; review fixes (D273) |
| 2026-11-30 | 9 | can.s limits found in the CAN review: second receiver, loop delay, own dominant bit, late byte (D273) |
| 2026-12-02 | 1, 2, 40–48 | UART options and layers (PROTOCOL_MATRIX 10 family 6, D286–D293): ISS + lockstep UF1–UF10; MIDI = rows 1, 2 at 31 250 baud |
| 2026-12-03 | 40–42, 46–48 | UART review fixes (D295, D296): IrDA bounce, DMX start code with a late host, Modbus gap above 19 200 baud, stuck line, LIN break in any header state and release on a bit error; lockstep UF1–UF11; words updated |
| 2026-12-04 | 5, 6, 49–52 | I2C options (PROTOCOL_MATRIX 10 family 7, D298–D303): ISS + lockstep IF1–IF8 |
| 2026-12-04 | 5, 6, 49–52 | I2C review fixes (D304–D307): events wait for a late host, PEC target restarts its CRC after an abandoned message, SMBT steps on a stuck bus, step pairs stay aligned, per-instance 10-bit flag, movable data regions; lockstep IF1–IF12; words updated |
| 2026-12-04 | 53–63 | SPI options (PROTOCOL_MATRIX 10 family 8, D309–D318): ISS + lockstep SF1–SF9 |
| 2026-12-04 | 54, 56–63 | SPI review fixes (D320–D329): no misaligned or joined frames after a host stall, flash commands while busy, 93C66 x16, National Microwire device, NCS 2 unused numbers; words and rates updated |
| 2026-12-05 | 7, 64–77 | extras family (PROTOCOL_MATRIX 9.1–9.14): program and host only, rates from the ISS, lockstep X1–X22; reviewer findings fixed (D356–D367) |
| 2026-12-07 | 38 | CAN transceiver pins (can2b.s `XCVR=1`, row 11.12): ISS + lockstep CAN-F11 (D409) |
| 2026-12-07 | 88, 89 | SAE J1850 VPW and PWM nodes (rows 11.5, 11.6): ISS + lockstep Y18, Y19 (D410, D411) |
| 2026-12-08 | 62, 90–98 | family 12 (ISS + lockstep test_f12.py Z1–Z6); USB full speed probed, not built (matrix 12.7) |
| 2026-12-18 | 99 | differential Manchester (matrix 12.8, after the trial draw): ISS + lockstep Z7, Z8, gate level local (D471) |
| 2026-12-18 | 100 | SMPTE LTC (matrix 12.9, after the trial draw): ISS + lockstep Z9, Z10, gate level local (D472) |
| 2026-12-18 | 101 | S/PDIF receive (matrix 12.10, after the trial draw): ISS + lockstep Z11, Z12, gate level local, sigrok spdif on the input pad (D473) |
| 2026-12-20 | 102–106 | the five programs of the [flexibility trial](#8-flexibility-trial), written 2026-12-17 (matrix T.15, T.13, T.5, T.4, T.14): ISS + lockstep `test_trial_*`, gate level in CI (D541) |
