# Protocol matrix

Modes, configurations and operating conditions of the protocols a protocol emulator is usually asked for, with Cleo's status for each. Section 10 is the work list for protocols and options not yet built; it is updated as items land.

Every Cleo cell was checked against [CAPABILITY.md](CAPABILITY.md), the program headers in [docs/spec/programs](spec/programs) and the tests (2026-11-27). Rates assume the 50 MHz sign-off clock unless stated; source tags as in CAPABILITY §1 (R = RTL lockstep, I = ISS, B = static bound or header derivation).

| Code | Meaning |
|---|---|
| **DONE** | Implemented and verified in simulation (ISS tests; RTL lockstep for at least one representative configuration of the family) |
| **PART** | Partly implemented (see note) |
| **PROG** | Possible as a program on the current chip, not written yet |
| **HOST** | Belongs in host software (RP2350/PC), not on the chip |
| **RTL** | Needs new hardware (RTL change) |
| **NO** | Not possible on this chip (pads, clock, analog or pin count) |
| **VERIFY** | Feasibility not yet measured |

---

## 1. UART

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
| Built on UART | LIN, Modbus RTU, DMX512, MIDI, ISO 7816 (smartcard), SDI-12 | DONE LIN, Modbus RTU, DMX512, MIDI, SDI-12, ISO 7816 T=0 character layer (section 10, family 6) · VERIFY (ISS only): ISO 7816 card side and inverse convention, SDI-12 at 1200 baud, 512-slot DMX |

## 2. SPI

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

## 3. I²C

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
| Spike filter | 50 ns suppression (Fm, Fm+) | PART: hardware 3-sample filter per input (FILT, removes < 40 ns, the spec asks 50 ns); i2c_tgt.s with `.filter` on SCL and SDA suppresses 1-clk spikes (ISS test, COVERAGE section 4) |
| Timing compliance | tSU/tHD/tLOW/tHIGH per UM10204, rise-time limits | DONE checked by a UM10204 timing checker (Sm, Fm, Fm+ controller) |
| Higher layers | SMBus (PEC CRC-8, alert, ARP), PMBus, SPD, MCTP | DONE SMBus PEC on the shared LFSR (i2c_pec.s, i2c_tgt.s `PEC=1`) and the 25–35 ms timeout · HOST PMBus, SPD, MCTP · PROG alert, ARP |
| Device personalities | EEPROM, sensor register map, RTC | DONE EEPROM 24C01 / 24C02 class (i2c_eeprom.s) and register map (i2c_regs.s), 512-word build · HOST RTC (register map, the host writes the time; not tested as an RTC) |

## 4. USB Low Speed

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

## 5. 10BASE-T Ethernet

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

## 6. JTAG (IEEE 1149.1)

| Parameter | Options in practice | Cleo |
|---|---|---|
| Signals | TCK, TMS, TDI, TDO, optional TRST | DONE (controller: TRST as an RP2350 GPIO; emulator: TRST input) |
| Roles | Controller (probe), target (TAP emulator), monitor | DONE controller (jtag_ctrl.s), TAP emulator (jtag_tap.s) · PROG monitor |
| TAP state machine | 16 states; reset by TRST or 5 × TMS = 1 | DONE both roles (host/debug.py walks the TAP; emulator: one guarded jump per state, TRST and 5 × TMS = 1) |
| Instructions | BYPASS, EXTEST, SAMPLE/PRELOAD, IDCODE, USERCODE, private | DONE emulator: IDCODE (32 bits), one user DR (1–16 bits, pushed to the host on Update-DR), BYPASS for every other opcode · PROG boundary-scan instructions (as further user DRs) |
| IR/DR lengths, chains | Any length; multiple TAPs, BYPASS the others | DONE: controller any length (host splits scans); emulator IR 2–16 bits, exact shift registers; chains tested (2 model TAPs behind the controller; 2 emulator engines in series) |
| TCK rate | kHz to tens of MHz | DONE controller ≤ 6.25 MHz (BIT 8, TDO window SMP − 3 clk), 4.17 MHz symmetric (I); emulator ≤ 1.39 MHz (2.78 MHz solo slot map) (I); controller → emulator lockstep at 1.25 MHz (R) |
| Variants | RTCK, cJTAG (IEEE 1149.7), JTAG-to-SWD switch | DONE JTAG-to-SWD sequence (swd_host raw bits) · PROG RTCK, cJTAG (10.1) |

## 7. SWD (ADIv5/ADIv6)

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

## 8. PS/2

| Parameter | Options in practice | Cleo |
|---|---|---|
| Signals | CLK, DATA, open collector | DONE (uio pads, open drain, pull-ups on the Pmod) |
| Clock | Device generates 10–16.7 kHz | DONE device: `HALF` 1500–2500 clk (12.5 kHz as written; ≥ 28 clk, 893 kHz, I); host follows any device clock with phases ≥ 14 clk (I) |
| Frame | Start 0, 8 data LSB first, odd parity, stop 1 | DONE both roles (parity from PAR / `q`) |
| Host → device | Inhibit (CLK low ≥ 100 µs), request-to-send, device clocks, ACK bit | DONE both roles: host inhibits 200 µs, DATA low 5 µs before release, bits after each device fall, ACK read at pulse 11; device detects request-to-send (watcher), clocks 11 pulses, samples mid-high, ACK |
| Roles | Keyboard/mouse device, host, sniffer | DONE device (ps2_dev.s), host (ps2_host.s), device ↔ host on one bus (R) · PROG sniffer (not built; optional) |
| Keyboard, mouse command models | Scan codes, commands, mouse packets and IDs | HOST DONE (host/ps2.py: keyboard FF/ED/F2/F0/F3/F4/F5/F6/EE/FE, set-2 scan codes; mouse FF/F2/F3/E8/E6/E7/E9/F4/F5/F6, IntelliMouse ID 3 and 4, 3/4-byte packets; host driver with FE resend) |
| Errors | Parity error, timeout, resend | DONE device: host inhibit before the 11th fall → abort + resend, parity error (ACK, FE asked), stop 0 (no ACK, clocks until DATA released, FE), host gives up mid-byte; host: parity, start/stop framing, per-bit timeout 200 µs, no first clock 15 ms, NACK; framing error → up to 3 Resends (FE) by ps2_host.s, then evt FERR: VERIFY (ISS only) (D239) |

## 9. CAN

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

---

## 10. Work list (protocols and options not yet built)

Program/host only: no change to the RTL, the ISA or the ISS. Status codes as above; a reclassified item carries its measured reason. Families are worked in this order.

| # | Family | Item | Status |
|---|---|---|---|
| 1.1 | Debug | JTAG controller (TAP walk, IR/DR shift streamed from the host) | DONE: jtag_ctrl.s 23 words, ≤ 6.25 MHz (D230) |
| 1.2 | Debug | JTAG TAP emulator (IDCODE, BYPASS, IR/DR lengths, chains, TLR by TMS / TRST) | DONE: jtag_tap.s 94 words, ≤ 1.39 MHz (D231) |
| 1.3 | Debug | SWD host (request, ACK, WAIT/FAULT, parity, line reset, JTAG-to-SWD) | DONE: swd_host.s 68 words, ≤ 8.3 MHz (D232) |
| 1.4 | Debug | SWD DP emulator (DPIDR, CTRL/STAT, SELECT, RDBUFF, WAIT/FAULT, parity error) | DONE: swd_dp.s 222 + 5 box words, ≤ 781 kHz back to back (D233), ADIv5 overrun detection (D527) |
| 1.5 | Debug | SWD v2 multidrop (TARGETSEL) | DONE: swd_dp.s `MDROP=1` (+22 words; two DPs in one image need `ORUN=0`), host raw sequence (D233) |
| 1.6 | Debug | SWO receive (UART/NRZ and Manchester, reusing uart_rx / manchester) | PART: NRZ DONE (uart_rx unchanged, ITM tests); Manchester VERIFY (ISS only): swo_man.s 6 words (manchester.s needs a 0x55 preamble + SFD and is MSB first, so a separate start-bit variant), BIT ≥ 12 = 4.17 Mbit/s by the deadline check, ITM / ±2 % / jitter / min-gap / glitch, cut and code-violation tests, both polarities, T5/T6 (D234, D240) |
| 2.1 | PS/2 | Device: keyboard and mouse framing, clock generation, request-to-send, ACK | DONE: ps2_dev.s 70 words, 12.5 kHz as written, ≤ 893 kHz (D236, D238) |
| 2.2 | PS/2 | Host: inhibit, request-to-send, receive, parity/timeout errors | DONE: ps2_host.s 57 words, device clock phases ≥ 14 clk; PS2-R1 lockstep with ps2_dev (D237, D238); framing-error retry bounded (3 Resends, then evt FERR): VERIFY (ISS only) (D239) |
| 3.1 | Ethernet | 10BASE-T normal link pulses | DONE: lp_tx.s 28 words (NLP 100 ns / 16 ms), lp_rx.s 57 words (link up / fail, LED); ETH-R2 loop-back lockstep (scaled constants, link up, FLP word); link fail, silence and the as-written prescaler I only |
| 3.2 | Ethernet | FLP auto-negotiation burst | DONE: lp_tx.s FLP code word bursts, lp_rx.s decode; FLP send/decode in simulation; arbitration only on the host (host/eth.py, loop-back to 10FD, I), never against a real PHY; FLP word in ETH-R2 lockstep |
| 3.3 | Ethernet | CRC-32 on the LFSR at program rate | DONE: crc32.s 19 words, vs zlib incl. residue check and LFSR contention; values in ETH-R2 lockstep (R), rate 20 clk/byte (14 solo) I (D241) |
| 3.4 | Ethernet | MDIO Clause 22/45 controller | DONE: mdio_ctrl.s 48 words, MDC 2.5 MHz as written, ≤ 8.3 MHz; vs MdioPhy model; ETH-R1 lockstep (D242) |
| 3.5 | Ethernet | MDIO PHY emulator | DONE: mdio_phy.s 45 words (C45 = 1: 66) + 33 box, MDC ≤ 2.5 MHz (C45, R at BIT 20) / 3.1 MHz (C22, I); vs MdioStation model + host PhyRegs; ETH-R1 lockstep with mdio_ctrl (D243); limits measured: invalid ST 1x frames alias, C45 refill < 45.5 MDC periods, one C45 word for all MMDs (D246) |
| 3.6 | Ethernet | RMII-10 / MII TX feasibility probe | PART (measured, D244, D245): MII 10 Mb/s TX DONE: mii_tx.s 44 words + 2 x NW buffer on 2 engines (slots A,B,A,B), TX_CLK 2.5 MHz (≥ 16 clk period by the bound and measured, with the host's inter-frame gap), frames up to 4 x NW bytes from memory, ETH-R3 lockstep; RMII-10 reclassified NO for this run: 2-engine data path works in the ISS (dibits 10 clk, skew 0, slots 0,1,0,1 + external start) but needs the chip clock = REF_CLK with 4 / 2 ns at the PHY (hardware only); one engine: TXD1 1 clk after TXD0; 1518-byte frames: 763 words > 512, host link < 1.25 MB/s |
| 4.1 | USB | CRC-5 computed on chip (512-word build) | DONE: usb_ls.s `-D CRC5=1` 206 words, turnaround 2.7–3.4 bits (≤ 4.6 with a 26-clk host SE0); USB-F6 (alone) and F1 (all options) lockstep (D261, D267) |
| 4.2 | USB | Bus reset (SE0 ≥ 10 ms) detected on chip | DONE: usb_ls.s `-D RSTDET=1` 172 words (229 with CRC5): SE0 ≥ 231–233 clk (4.8 µs) writes the address-0 keys, evt 4 (host rewrites them once its queued writes have landed); an SE0 starting before the J of a token to us is not counted; USB-F2, F1 lockstep; the 10 ms count (`RSTT=15000`) ISS only (D262) |
| 4.3 | USB | Suspend / resume + remote wake-up | DONE: usb_ls.s `-D RSTDET=1 -D PWR=1` 221 words (278 with CRC5): suspend after 3 ms, resume on K, wake-up K 10 ms on a host byte ≥ 2 ms after the suspend event; USB-F5, F1 lockstep with scaled counts, the as-written counts ISS only; resume has no debounce; a keep-alive ends suspend without evt 6 (D263) |
| 4.4 | USB | LS sniffer | DONE: usb_sniff.s 74 words, one engine, no pad driven; every packet with a CRC verdict, keep-alive, reset, lost; back-to-back traffic at 16 clk per link bit; USB-F3 lockstep (D264) |
| 4.5 | USB | LS host | DONE, reduced scope: usb_hc.s 158 words + 10-word buffer, two engines: SETUP / OUT / IN with auto-ACK, timeout, keep-alive, reset, suspend, resume; USB-F4 lockstep against a device model; usb_ls.s enumerated on a second ISS chip. Not covered: hub, PRE, SOF, transfers and toggles (RP2350), token CRC-5 (RP2350), reply length checks (RP2350), attach and remote-wake detection (RP2350 pins) (D265, D267) |
| 5.1 | CAN | 2.0B 29-bit frames | DONE: can2b.s (node 215 words, 2 engines): 29-bit data and remote frames both ways, arbitration across 11 / 29 bit including SRR and IDE; 29-bit header 6 bytes, host marks TX with NB \| 0x80; BIT ≥ 50 (1 Mbit/s); 29-bit arbitration clean to 0.8 % relative clock offset against a model node whose transmitter does not resynchronise either (this node's never does; −1.0 % fails when it wins); ISS vs an ISO node model, CAN-F1 / F5 / F7 lockstep (D268, D269) |
| 5.2 | CAN | Proper SJW resync | PART: `-D SJW=n` (+77 words, D524; with `TRIPLE` or `SLOTS=0` +40), receiver: phase correction min(error, SJW), hard sync only outside frames; chip vs ISO model sample clock at BIT 100, SJW 12: late edges ≤ 1 clk (≤ 3 with TRIPLE), early edges ≤ 5 clk (≤ 7); an 8-clk glitch loses a bit only on the sample instant (can.s: 28–72 clk). Not covered: no correction in CRC delimiter..EOF bit 6 or for edges < 36 − SJW clk before the sample point; the transmitter never resynchronises: a handler like the receiver's takes 35 clk from edge to timer restart, the transmitter has 16–23 clk between its sample point and the next bit (BIT 100); measured consequence in row 5.1. BIT 64 (781 kbit/s) to about 700; hard sync from EOF bit 7 (ISO: intermission bit 2); SJW without TRIPLE and with it on the RTL (CAN-F3, F2, F4) (D270) |
| 5.3 | CAN | EOF / ACK delimiter checks | DONE: can2b.s: CRC delimiter, ACK delimiter, EOF bits 1..6 and error delimiter bits 2..7 are form errors; receiver OK after EOF bit 6, transmitter sent only after EOF bit 7, a dominant delimiter or EOF bit is event 3 with an error flag; hard sync is off from the CRC field to EOF bit 6 so a second receiver's early ACK does not move ours (tested 1..20 clk early); CAN-F1, F10 lockstep (D269, D273) |
| 5.4 | CAN | Overload frames | DONE: can2b.s: overload condition at EOF bit 7 (receiver), intermission bits 1 and 2 and delimiter bit 8: six-bit flag, delimiter, event 5; a dominant intermission bit 3 is a start of frame (a queued own frame does not join that arbitration); CAN-F1 lockstep (overload), CAN-F2 / F3 (start of frame in intermission bit 3) (D269) |
| 5.5 | CAN | Listen-only | DONE: can2b.s `LISTEN=1`: one engine, 106 words, no `.pad` (the image cannot drive), no ACK or flag; BIT ≥ 50 (R), with SJW + TRIPLE ≥ 64 (that combination ISS only); `SLOTS=0` (BIT ≥ 64, with SJW ≥ 100) runs beside UART TX + RX; CAN-F4, F6, F8 lockstep (D268) |
| 5.6 | CAN | Triple sampling | DONE: can2b.s `TRIPLE=1` (+39 words; the transmitter's bit check stays one read): data and stuff bits are the majority of three reads 5–7 clk apart (first at 60 %), BIT ≥ 71 (I; RTL at BIT 100); with SJW inverted pulses ≤ 5 clk are removed (BIT 100), alone a falling edge still re-times the receiver; SOF, delimiters, ACK and EOF are single reads; not with FD; CAN-F2 (with SJW), F9 (alone) lockstep (D271) |
| 5.7 | CAN | CAN FD without BRS | PART: receive monitor only, `LISTEN=1 FD=1` (186 words, 226 with SJW, one engine): 11 / 29 bit, 0..64 data bytes, dynamic and fixed stuff bits and delimiters on chip, stuff count and CRC-17 / CRC-21 by host/canfd.py on the RP2350; BIT ≥ 50, with SJW ≥ 64; CAN-F4 lockstep. Not built: ACK, error flags, FD transmit, on-chip FD CRC: one shared LFSR, CRC-15 / 17 / 21 told apart only 15..41 bits after SOF; a software CRC-21 step measured 18–46 clk per bit and 20 words on one engine in the default map, so an acknowledging node needs two CRC engines beside the two CAN engines. BRS needs RTL; a BRS frame is reported (event 7) and skipped (data bit 20, 25, 50 clk, I) (D272) |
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
| 7.1 | I2C | 10-bit addressing | DONE: target i2c_tgt.s `TEN=1` 53 words (59 with GC), 400 kHz; two such targets on one chip use separate selection flags (`GSEL` = 3 − `ENG`, lockstep IF12); controller side is host-only: i2c_ctrl.s unchanged with host/i2c_layers.py steps; lockstep IF1 (D298, D306) |
| 7.2 | I2C | General call | DONE: send = host steps on i2c_ctrl.s; target i2c_tgt.s `GC=1` 34 words accepts, the default build ignores; lockstep IF1 (accept); ignore and second-byte forwarding in the ISS (D298) |
| 7.3 | I2C | START byte | DONE: send = host steps (START, 0x01, repeated START); i2c_tgt.s (default, `GC`, `TEN`, `PEC`, `FAULTS`), i2c_eeprom.s and i2c_regs.s do not acknowledge 0x01, the i2c_tgt.s builds answer after the repeated START (`PEC`: 0x01 is not in the CRC); lockstep IF1 (default / `TEN` / `GC`), the rest ISS (D298) |
| 7.4 | I2C | Multi-controller arbitration + clock sync | DONE: i2c_mc.s 87 words + i2c_busw.s 25 words on a second engine, 400 kHz (Fm) and 100 kHz; clock synchronisation, loss detected, bus released, winner intact, retry in host/i2c_layers.py (retries counted per transaction); events and replies wait for a late host; vs a model controller at other SCL rates and skews, two Cleo chips and two engines (ISS), two engines in lockstep IF2. Limits: needs SDA held ≥ 300 ns by the others; a repeated START or STOP against a data bit is caught only in the cases the header lists (D300, D304) |
| 7.5 | I2C | Bus recovery | DONE: i2c_ctrl.s `RECOV=1` 70 words (68 with THD 0): up to 9 SCL pulses, STOP, evt 4 free / evt 5 still stuck / evt 3 SCL stuck, each waiting for a late host (ISS); lockstep IF4 (D299, D304) |
| 7.6 | I2C | Bus-busy / stuck-low detect | DONE: i2c_busw.s: bus-busy flag (i2c_mc.s sends no START while it is set), SCL low > 30 ms and stuck SDA reported, flag aborts the controller; detection 30.0 ms as written (ISS only), scaled to 200 µs in lockstep IF3. i2c_ctrl.s alone does not watch for a busy bus. The watcher drives no pad: a stuck Cleo target is restarted by the host (D300) |
| 7.7 | I2C | SMBus PEC | DONE: controller i2c_pec.s 76 words (400 kHz with TLOW 72 THIGH 32, 100 kHz as written; `SMBT=1` 80), target i2c_tgt.s `PEC=1` 72 words, CRC-8 on the shared LFSR (one LFSR user per chip), generated and checked, bad PEC both ways; lockstep IF5 / IF6, late host IF9, abandoned message IF10, `SMBT=1` steps on a stuck bus IF11 (200 µs limit); `SMBT=1` with the 30 ms limit and a long legal stretch VERIFY (ISS only). The target acknowledges a bad PEC byte and reports it at STOP; verdicts wait for the host; abandoned message followed directly by a Receive Byte: one wrong PEC (D301, D304, D305) |
| 7.8 | I2C | EEPROM personality | DONE: i2c_eeprom.s 98 words (101) + SIZE + PAGE data words + host/i2c_layers.py: pointer, page write with wrap, current / random / sequential read, ACK polling, 400 kHz with SCL stretched ≤ 1.9 µs at a written byte; lockstep IF7 with a scaled write cycle, the 5 ms cycle ISS only. Up to 256 bytes (one address byte), 512-word build (D302) |
| 7.9 | I2C | Register-map sensor personality | DONE: i2c_regs.s 56 words + NREG data words + host/i2c_layers.py: pointer, auto-increment, read-only range, writes reported, values updated by WRMEM while the bus runs, 400 kHz with SCL stretched ≤ 1.74 µs at a written byte; lockstep IF8. Multi-byte values are not latched (D303). One image with row 7.8 needs the `-D` set of MEMMAP.md (ISS) |
| 8.1 | SPI | 3-wire | DONE: controller spi_hd.s 30 words (6.25 MHz SCK, `TA` turnaround clocks, line released before the next edge); register target spi_3wt.s 28 + NREG words, ≤ 1.85 MHz (T 27), read start register modulo NREG; lockstep SF1 (mode 0, 8 bit). VERIFY (ISS only): modes 1–3, other word lengths, `TA`, LSB first (D312, D314, D325) |
| 8.2 | SPI | Microwire | DONE: controller spi_mw.s 58 words (93C46 class, x8 / x16, ready / busy poll; `NSM=1` National frame 42 words), BIT ≥ 8; 93Cx6 emulation spi_mwt.s 104 (x8: 102) + NW words, SK ≤ 1.92 MHz, CS low ≥ 30 clk, 93C46 x16 / x8 and 93C66 x16 (`ABITS=8`, array at word 0); National Microwire device spi_3wt.s `NSM=1` 17 (DW ≠ 8: 21) + NREG words, ≤ 1.92 MHz, read only; lockstep SF2 (93C46 x16 both ends, National frame, National device DW 12). VERIFY (ISS only): x8 and 93C66 emulation, the default 3 ms write time. 93C66 x8 NO (512-byte array = the whole memory) (D316, D317, D324, D327) |
| 8.3 | SPI | TI SSI | DONE: controller spi_ssi.s 34 words (WL > 8: 38), 6.25 MHz, back-to-back frames add no clock; slave spi_ssit.s 18 words (WL > 8: 34) full duplex ≤ 1.85 MHz (WL > 8: 1.06 MHz), `TX=0` receiver 9 (16) words ≤ 5 MHz (2.77 MHz), no misaligned word after a host stall; lockstep SF3 (WL 16 both ends to the receiver, WL 8 full duplex). VERIFY (ISS only): other WL, host-stall paths, frame sync longer than one clock at the slave (up to WL clocks; WL + 1 fails), LSB first (host word reversal, 0 words, spi_layers.reverse). Controller frame sync other than one clock NO: probe `p1 <- 0` beside `p0 <- 1, p2 <- d` in the bit pair is `unencodable action combination` (both loop words are used by every bit) (D315, D320, D322, D328) |
| 8.4 | SPI | Multi-CS | DONE: spi_ctrl.s `NCS=4` 33 words (open-drain pairs, pull-ups, active low), CS number per transfer, unused numbers select nothing; default build unchanged; lockstep SF4. VERIFY (ISS only): `NCS=2` 25 words (push-pull) (D309, D326) |
| 8.5 | SPI | Daisy chain | DONE: controller = spi_ctrl.s unchanged + host/spi_layers.py; chain device spi_chain.s 22 words (WL > 8: 24), ≤ 5 MHz, CS high ≥ 40 clk, a frame running when a late report ends is not joined; lockstep SF5. VERIFY (ISS only): WL ≠ 8, modes 1–3, the late-host paths (D310, D321) |
| 8.6 | SPI | 24/32-bit words | DONE: controller = spi_ctrl.s unchanged + host split / join; target spi_wtgt.s 29 words (`BITS` 32), ≤ 4.16 MHz, one word per CS frame, CS high ≥ 60 clk, a running frame is not joined after a stall; lockstep SF6 (32 bit). VERIFY (ISS only): `BITS=24` (D311, D321) |
| 8.7 | SPI | Active-high CS | DONE: `CSHI=1` in spi_ctrl.s and spi_tgt.s (pad / binding invert, same word count); lockstep SF7 (controller with target). VERIFY (ISS only): `CSHI=1` of spi_hd.s, spi_3wt.s, spi_chain.s, spi_wtgt.s (D309) |
| 8.8 | SPI | Dual SPI at low speed | DONE (controller): spi_hd.s `DUAL=1` 62 words + spi_dsmp.s 5 words on a second engine for reads (3B, BB, A2): reads SCK 6.25 MHz, 8.7 Mbit/s streamed; writes SCK 3.1 MHz, 4.8 Mbit/s; lockstep SF8. PART (target): dual output 3B in row 8.9 (≤ 1.72 MHz, lockstep SF9); VERIFY (ISS only): BB at the controller, dual input received by spi_mon.s on both lines (14 words, 2 engines, host join spi_layers.dual_received). Dual-I/O (BB) answer not built: spi_flash.s `DUAL=1` ignores BB (test); probe of the missing part (second-lane sampler + spread-table merge): 31 words + 16 table words (69 free in the 208-word image at SIZE 128), data byte loaded 56–60 clk after the last address edge with 4.5 SCK periods to the first data edge (≤ 3.6 MHz before opcode decode); it needs a third engine in the flash image (D313, D329) |
| 8.9 | SPI | SPI-flash personality | DONE: spi_flash.s 192 words (`DUAL=1` 208) + SIZE + PAGE + 1 data words, 2 engines: 9F, 03, 0B, 05, 06 / 04, 02, 20, 3B, WIP / WEL; ≤ 2.08 MHz, but 1.61 MHz (T 31) for a 03 / 0B read wrapping past the last byte (3B ≤ 1.72 MHz); contents in chip memory, 64 / 128 bytes (256: code 192 words + 273 data words > 422); host-backed contents NO (a host round trip exceeds a dummy byte); lockstep SF9. VERIFY (ISS only): modes 1–3, SIZE 64, cut and refused commands, the default 0.7 ms / 45 ms times (D318, D323) |
| 9.1 | Extras | 1-Wire (ROM search, CRC-8) | DONE: master onewire.s 56 words (reset / presence / stuck low, 1..8 bit slots, CRC-8 on the shared LFSR; standard 14.2 kbit/s, overdrive 116 kbit/s; Search ROM and timing set in host/extras_layers.py); scripted device onewire_dev.s 30 words (Search ROM not emulated); lockstep X1 (overdrive, pair on one chip), X16 (no presence, standard reset and write, overdrive Search ROM of 2 devices). VERIFY (ISS only): standard-speed read and Search ROM, the stuck-low event, 2..7-bit words, onewire_dev.s at standard speed and after an abandoned read, late host |
| 9.2 | Extras | DHT22 | DONE: reader dht.s 45 words (40 bits, no response / cut / stuck events, checksum on the host); sensor emulator dht_dev.s 43 words; lockstep X2 (pair, one good read). VERIFY (ISS only): the reader's no-response / cut / stuck timeouts, a bad checksum, the emulator's short-frame drop, late host |
| 9.3 | Extras | DShot150/300/600 | DONE: dshot.s 22 words, `RATE` 150 / 300 / 600, CRC-4 on the chip (LFSR); transmit only, no bidirectional telemetry; lockstep X3 (600), X17 (300), X18 (150). VERIFY (ISS only): a late second byte |
| 9.4 | Extras | SK6812 | DONE: ws2812.s `QUAD=1` 10 words, T0H / T1H / T0L / T1L 300 / 600 / 900 / 600 ns, RGBW as 4 host bytes, 833 kbit/s; default build unchanged (9 words); lockstep X4. VERIFY (ISS only): late bytes |
| 9.5 | Extras | APA102 | DONE: apa102.s 34 words, SCK 4.17 MHz within a word (`HALF=6`; 5 MHz tested), start frame and end clocks on the chip, 0..65535 LEDs; lockstep X5. VERIFY (ISS only): `HALF=5` (5 MHz), 0 LEDs and long chains, late host |
| 9.6 | Extras | IR TX with carrier | DONE: ir_tx.s 15 words, carrier 36..40 kHz, duty 1/3; NEC, RC5, RC6 mode 0, Sony envelopes built on the host; IR LED driver external; lockstep X6, X19 (38 kHz). VERIFY (ISS only): 36 / 40 kHz carriers |
| 9.7 | Extras | RC5 / RC6 / Sony RX | DONE: ir_rx.s 15 words captures mark / space lengths (+-5.12 us), RC5 / RC6 mode 0 / Sony 12, 15, 20 / NEC decoded on the host; tolerance +-8..12 % jitter and cut frames (I); demodulating receiver module external; lockstep X6 (Sony), X19 (NEC, RC5, RC6). VERIFY (ISS only): Sony 15 / 20 bit, jitter and stretch tolerance, cut frames, stuck input, late host, the 50 MHz prescale-256 build |
| 9.8 | Extras | PWM / servo / PPM / quadrature / tachometer | DONE: pwm.s 19 words (50 kHz 0.1 % steps; servo 20 ms; glitch-free updates while the old low time >= 48 clk), ppm.s 8 words, quad.s 39 words (4x count, edges >= 24 clk, >= 56 around a read), quad_gen.s 21 words; PWM / servo / PPM / tachometer input = meter.s and freq.s unchanged; lockstep X7, X8, X20 (PPM decode, tachometer with freq.s), X21 (servo, scaled clock). VERIFY (ISS only): 0 / 100 % duty and updates at high duty, tachometer with meter.s, quadrature reverse steps with reads during motion, queued reads and the step-rate limit, the 20 ms servo build at 50 MHz |
| 9.9 | Extras | HC-SR04 echo emulation | DONE: sensor emulator hcsr04_dev.s 14 words and measuring side hcsr04.s 22 words (5.12 us steps); lockstep X9 (pair, one width). VERIFY (ISS only): no echo, echo too long or stuck, a short trigger, the default prescale-256 builds |
| 9.10 | Extras | DALI | DONE: master dali.s 54 words (forward frame, backward frame / no answer / violation / stuck), control gear dali_gear.s 58 words; TE tolerance +-10 %; bus interface external; addressing, send-twice and frame spacing on the host; lockstep X10 (pair, frame and answer). VERIFY (ISS only): no answer, violation and stuck-bus events, the gear's late reply and violation handling, TE tolerance |
| 9.11 | Extras | HDMI-CEC | DONE: initiator cec_init.s 73 words (free time, start bit, EOM / ACK, arbitration loss, stuck bus), follower cec_fol.s 50 words (one assemble-time address, ACK); level interface external; no retransmission on the chip; lockstep X11 (pair), X22 (arbitration lost, then the next message). VERIFY (ISS only): NACK and rejected broadcast, stuck bus, a late continuation block, a follower with a full host FIFO, a message for another address |
| 9.12 | Extras | SENT | DONE: receiver sent_rx.s 77 words (tick 3..90 us, sync calibration +-20 %, CRC-4 on the LFSR), transmitter sent_tx.s 58 words; one LFSR: not both on one chip; slow serial channel not decoded; lockstep X12, X13 (6 nibbles, 3 us tick and +15 %, a CRC error). VERIFY (ISS only): other `NIB` and tick values, pause pulses, long-pulse and calibration rejects, a late transmit byte, a late receive host |
| 9.13 | Extras | Wiegand | DONE: wiegand_tx.s 19 words, wiegand_rx.s 45 words (any length up to 255 bits, 26 / 34-bit parity on the host, both-low and stuck events); level shifting external; lockstep X14 (26 bit). VERIFY (ISS only): 34-bit and other lengths, both-low and stuck events, late host, the 50 MHz default builds |
| 9.14 | Extras | I2S at low rate (one engine) | DONE: i2s.s 27 words (`DUPLEX=1` 31), controller, 16-bit stereo, 48 kHz default; shortest BCLK half period 12 clk (DUPLEX 16) with the default slot map = 65 kHz frames, 7 (9) with all slots = 111 (86) kHz (I); one-bit I2S delay by host packing; a host feeder for sustained audio (192 kB/s at 48 kHz) is not written; no target mode, no MCLK; lockstep X15 (duplex). VERIFY (ISS only): transmit-only build, underrun silence, a late reader, other `HALF` values |
| 10.1 | Debug | cJTAG (IEEE 1149.7), optional | PROG |
| 11.1 | Debug | UPDI programmer (single wire, 8E2, break, SYNCH 0x55, ACK) and target emulator if it fits | DONE: uart_hd.s with two new options (`STOP2`, `BRKU`; default builds unchanged), preset `PARITY=1 STOP2=1 BRKU` = 66 words: 8E2, break up to 24.6 ms in one record, echo / collision check; SYNCH, instructions, ACK 0x40, keys, SIB in the host layer; target emulator = the same program + `UpdiTarget` on the host (it answers after the host's turnaround, longer than any guard time, and does not measure the baud rate from SYNCH); up to 900 kbit/s (I), program limit 1.25 Mbaud; lockstep Y14 (programmer <-> emulator, 225 kbit/s). VERIFY (ISS only): 115.2 / 900 kbit/s, repeat load / store, SIB, collision, long break by calculation. Not built: HV / pulse UPDI entry |
| 11.2 | Debug | SWIM host (single wire, low-speed bit format, entry sequence, parity, ACK / NACK) | DONE: host swim.s 151 words: entry sequence and sync pulse measurement, low speed (22 SWIM clocks of 8 MHz, 363.6 kbit/s on the wire) and, as a second build `HS=1`, high speed (10 clocks, 800 kbit/s); parity both ways, ACK / NACK with up to 4 resends per record, timeout and header events, communication reset (low >= 128 SWIM clocks, sync pulse) to resume after an error; SRST / ROTF / WOTF records on the host; target clock +-5 % in the ISS; lockstep Y15 (low speed, entry pulses scaled to 20 us, reply NACK limit and communication reset), Y16 (high speed). VERIFY (ISS only): 500 / 250 us entry pulses, write NACK limit, header event, communication reset in the high-speed build, other slot phases. No target emulator (a Python model drives the wire in the tests); WOTF is split on the host above 250 bytes |
| 11.3 | Encoder | SSI / BiSS-C absolute encoder: master (clock, ACK / start / CDS, data, CRC-6) and encoder emulator | DONE: master ssi.s 69 words (SSI and BiSS-C, k = 1..48 bits per command, ACK / start search, slave-timeout check, six error events), MA 1 MHz default, 1.38 MHz at `HALF=18` (I), round trip <= 2 HALF - 5 clk; gray code, error / warning and CRC-6 (0x43, inverted) checked on the host; encoder emulator ssi_enc.s 18 words (host gives the wire bit string; MA half >= 10 clk, I; the unread tail of a string is dropped after a short read); lockstep Y3 (pair, SSI and BiSS 26 bit, no-slave event). VERIFY (ISS only): other widths and `HALF`, events 2 / 3 / 4 / 6, delayed data, short read. Not built: CDM (MA stays high), BiSS register channel, line-delay compensation (a fast BiSS rate needs it) |
| 11.4 | Sensor | HX711 24-bit ADC reader (gain / channel pulses, power-down) and emulator | DONE: reader hx711.s 46 words (ready wait + timeout, 25 / 26 / 27 clocks, power-down, stuck DOUT), SCK 500 kHz default, 2.5 MHz at `HALF=10` (the part's 0.2 us minimum, I); emulator hx711_dev.s 38 words; lockstep Y4 (pair, gain B32, power-down and wake). VERIFY (ISS only): A64, timeout / stuck / bad-command events, `HALF` other than 50, the emulator's cut frame |
| 11.5 | Vehicle | SAE J1850 VPW (10.4 kbit/s): transmit, receive, arbitration, CRC-8 | DONE: j1850_vpw.s 171 words, 2 engines: SOF / widths / arbitration / echo / break / CRC check on chip, in-frame response (after the host's command, 203.8..203.9 us after the last edge) sent and received, dropped (evt 5, nothing driven) on a bad CRC, a broken frame, a response already taken or a full receive FIFO; host appends the transmit CRC; transceiver external, `TDEL` = its delay (<= 30 us passes, I); lockstep Y18. VERIFY (ISS only): arbitration won, CRC / break errors, response dropped on bad CRC, break or full receive FIFO, late byte, dead RXD, `TDEL` > 0, the 50 MHz prescale-16 build. Not built: retransmission, joining a SOF already on the bus, 4x (41.6 kbit/s) mode |
| 11.6 | Vehicle | SAE J1850 PWM (41.6 kbit/s): transmit, receive, arbitration, CRC-8, in-frame response | DONE: j1850_pwm.s 150 words, 2 engines, as 11.5; in-frame response 1..63 bytes starting 47.9..48.0 us after the last bit's rise (I; command in the chip 2 us before the 36 us end-of-data flag, derived); transceiver delay <= 3.75 us (I); lockstep Y19 (50 MHz). VERIFY (ISS only): arbitration won, CRC / SOF / break errors, response dropped on bad CRC, break or full receive FIFO, multi-byte response, late byte, dead RXD, delay > 0. Not built: retransmission, responder arbitration retry |
| 11.7 | UART | Profibus-DP UART layer (8E1, SYN idle, telegram delimiting, FCS, RS-485 DE) | DONE: no new program, presets of uart_frm.s (34 words, `PARITY=1`, `LEAD=34` master / 13 responder) and uart_gap.s (51 words, `MODBUS=1`, `C15=3` / `C35=30` bit) + host layer (SD1 / SD2 / SD3 / SD4 / SC, FCS, DE); 9.6 kbit/s .. 1.5 Mbit/s (3 Mbit/s fails in the ISS, 12 Mbit/s out); SYN >= 33 bit and T_SDR >= 11 bit hold by LEAD; T_SDR 53.5 bit at 1.5 Mbit/s with the link at B = 16 and a host with no think time (max 150); lockstep Y13. VERIFY (ISS only): master preset, 500 / 187.5 kbit/s, rate error +-1.5 %. Not built: master / slave state machines (host), a gap of up to 2 bit is not reported; a token / SC is returned only with the next item (its SYN mark), SD1..SD3 at once, so a character error on their ED read later follows the telegram |
| 11.8 | Audio | S/PDIF (IEC 60958) transmit: biphase mark, preambles, parity | PART: spdif_tx.s 34 words (preambles and biphase mark on the chip, parity / status on the host), solo slot map; 48 kHz stereo streams at link B = 4 (R) and B = 8 (I) at 50 MHz, not at B = 16 (384 kB/s needed, 312 raw); 44.1 kHz needs B <= 8, 32 kHz runs at B = 16 (I). Not met: with a fractional UI the edge jitter is 1 clk = 0.12 UI peak to peak at 48 kHz (0.11 at 44.1, 0.08 at 32), above the 0.05 UI usually quoted for IEC 60958-3 (not checked against the standard text); none only with an integer UI (clk 43.0 MHz, 47.99 kHz, I). B <= 8 needs the PIO link (emulated only); no host feeder written. Lockstep Y8. VERIFY (ISS only): 44.1 / 32 kHz, the 43 MHz build, underrun inside a subframe, B = 8 / 16 |
| 11.9 | SPI | SD card in SPI mode (init, CMD / R1, CRC-7, block read / write, CRC-16) | DONE: sd_spi.s 143 words (spi_ctrl.s unchanged cannot hold CS over the token wait and a 512-byte block: n <= 255 words per CS frame): power-up clocks, commands with R1 / R3 / R7, CS held between operations, CMD16(512) for byte-addressed cards, single-block read and write, CRC-16 both ways on the chip, CRC-7 on the host, token / busy waits with timeouts; 400 kHz init and 6.25 MHz by command; 512-byte block over the link at B = 16: read 304 kB/s, write 290 kB/s (R, host always ready); chip alone about 100 clk per byte = 500 kB/s (I); lockstep Y17. VERIFY (ISS only): timeout / error-token / rejected-write / no-card paths, byte-addressed card, SCK 3.1 and 1.6 MHz. Not built: CMD18 / CMD25 multi-block, SD bus mode |
| 11.10 | Display | MAX7219 and TM1637 drivers | DONE: MAX7219 = spi_ctrl.s unchanged (`WL=16 BIT=8 SMP=4`, 18 + 3 words, 6.25 MHz; `BIT=7` 7.14 MHz, I) + host layer, cascade as one transfer of n words (the n words read back must be drained); TM1637 tm1637.s 62 words (start / stop, LSB first, ACK, keyscan read), 100 kHz default, 500 kHz at `Q=25` (the part's limit); lockstep Y10 (2-device chain), Y11 (display, keys, no ACK). VERIFY (ISS only): TM1637 stuck-DIO event, late host, `Q` 12 / 50 / 125; MAX7219 chains of 4 and 8, `BIT=7` |
| 11.11 | Motion | Step / direction pulse generator (programmable rate, count, direction setup) | DONE: stepdir.s 35 words (period, 0..65535 pulses per move, DIR setup / hold, pulse width, ESTOP before each pulse with the count left; the stop latches: queued moves are refused until a re-arm bit); max step rate with `PRE=0` 50 MHz / (HIGH + 14): 781 kHz at 1 us pulses (R), 438 kHz at 2 us, 2.08 MHz at 200 ns (I); ramps are lists of moves (a pause at each change); lockstep Y12. VERIFY (ISS only): the default `PRE=1` / `PRE=2` builds, count 0 |
| 11.12 | CAN | can2b.s with separate TXD / RXD pads for a transceiver | DONE: `XCVR=1` (no extra words; other builds bit-identical, test): TXD push-pull `uio[4]` or `uio[7]` (`TXPAD`), RXD any pad (`RXPIN`, default `ui_in[6]`); transceiver external, 10 k pull-up on TXD (the pad is high-Z until the program runs); `LISTEN=1` drives nothing; widest TXD + RXD delay (I): BIT 50: 3 clk, 67: 9, 80: 12, 100: 18 (360 ns at 500 kbit/s; SJW 17, TRIPLE 15, both 15, `SLOTS=0` 12), 200: 48; lockstep CAN-F11 (18 clk: both ways, arbitration lost, error flag). VERIFY (ISS only): other delays and BIT, `TXPAD=7`, other `RXPIN`, listen-only, two chips |
| 12.1 | Time | IRIG-B (B00x DC level shift) transmit and receive | DONE: irig_tx.s 28 words (`PPS=1`: 31: first element at a PPS edge), irig_rx.s 74 words (classes 0 / 1 / identifier, width and period check, Pr, signal lost, 1PPS out 3..6 clk after the pad), time fields on the host; element time down to 36 us TX (18 us for the IRIG widths 2 / 5 / 8) / 8 us RX (I; IRIG-B is 10 ms, IRIG-G 100 us); lockstep Z1 (40 us elements). Source: RCC 200-16 read (table 5-4). VERIFY (ISS only): frames, error cases, PPS; the 10 ms default only as two elements. B12x (1 kHz AM carrier) not built: analog |
| 12.2 | Sensor | PSI5 sensor (Manchester transmitter) and ECU receiver, 125 / 189 kbit/s | DONE: psi5_tx.s 25 words (`SYNC=1`: 28, one frame per sync pulse at `SLOT_US`), psi5_rx.s 37 words; 9..31 bits per frame, parity / CRC-3 on the host; up to 1.67 Mbit/s TX, 1.85 Mbit/s RX (I); lockstep Z2 (189 kbit/s, 10 data + CRC). Current-loop transmitter, comparator and supply external. Source: secondary only (instrument-vendor application note, search extracts of spec copies); the PSI5 standard text was not read. VERIFY (ISS only): 125 kbit/s, parity frames, sync slot, errors |
| 12.3 | UART | Futaba S.BUS transmit and receive | DONE: no new program, presets of uart_tx.s (10 words) and uart_gap.s (25 words) (`SBUS_TX` / `SBUS_RX`: 100 kbaud 8E2 inverted, idle event ends a frame), channel packing and flags on the host; lockstep Z3. Source: secondary only (open-source receiver library; no vendor specification found). VERIFY (ISS only): rate +-2 %, parity / framing / length errors. SBUS2 telemetry slots not built |
| 12.4 | Serial | SpaceWire transmit (data-strobe); receive if feasible | PART: spw_tx.s 8 words (data-strobe, bursts from the feeder, 10 Mbit/s default, 25 Mbit/s max (I)), spw_rx.s 4 words (clock from D xor S, raw bytes, 25 Mbit/s max with ideal edges (I); continuous reception limited by the host link, 10 Mbit/s of line bits raw at link B = 4, not measured); characters and parity on the host; lockstep Z4 (10 Mbit/s). Not built: link initialisation, flow control, disconnect detection, Nulls between bursts (so not a SpaceWire link, only its signal and character level). LVDS external. Source: ECSS-E-ST-50-12C Rev.1 read. VERIFY (ISS only): other rates |
| 12.5 | SPI | Quad SPI flash read (1-1-4 / 1-4-4) as controller | DONE (1-1-4 read, 6Bh): spi_hd.s `DUAL=1` (62 words, unchanged) + qspi_smp.s 24 words, all 4 engines: one engine can take one bit per instruction, so each data line has its own; QE set through spi_hd.s; SCK up to 8.3 MHz (I, BIT 6; BIT 5 fails), 1.72 MB/s at SCK 6.25 MHz with a host that always reads (the host link is the real limit; SCK stops, nothing lost); reads up to 1020 bytes; lockstep Z5 (SCK 6.25 MHz). Source: W25Q128JV datasheet read. VERIFY (ISS only): SCK 8.3 MHz, long reads, slow host. 1-4-4 (EBh) and quad write not built: the address would need 4 driven lines |
| 12.6 | Ethernet | Gratuitous ARP and UDP datagram transmit (host layer) | DONE: host layer only (`arp_announce`, `udp_frame` in host/f12_layers.py) over eth_tx.s (10BASE-T, up to 754 UDP payload bytes) and mii_tx.s (frame size set by `NW`); frames checked by a separate parser (FCS, IPv4 and UDP checksums); lockstep Z6 (mii_tx.s). Transmit only. RFC 826 / 5227 / 791 / 768 from memory, not re-read. VERIFY (ISS only): the 10BASE-T path |
| 12.7 | High speed | USB full speed feasibility probe | RTL: not built. Probe in the ISS (sw/tests/test_f12_usbfs.py), 4 clk per bit at 48 MHz, 4.17 at 50 MHz: replaying host-encoded levels works (1 instruction per bit; at 50 MHz the edges move by more than 15 ns peak to peak, against a source jitter of a few ns); NRZI and bit stuffing decided on the chip need 14 clk per bit; sample + NRZI + destuff without CRC, EOP or PID needs 5 clk per bit; 12 Mbit/s is 1.5 MB/s, more than the host link carries. USB 2.0 jitter and turnaround figures from memory, not re-read |
| 12.8 | Serial | Differential Manchester transmit and receive | HELD until after the flexibility-trial draw (2026-12-17): no program, model or test. It uses biphase mark, the line code of a trial pool protocol |
| 12.9 | Time | SMPTE LTC transmit and receive | HELD until after the flexibility-trial draw (2026-12-17): no program, model or test. It uses biphase mark, the line code of a trial pool protocol |
| 12.10 | Audio | S/PDIF (IEC 60958) receive | HELD until after the flexibility-trial draw (2026-12-17): no program, model or test. It uses biphase mark, the line code of a trial pool protocol |
| — | High speed | CAN FD BRS, I²C Hs/UFm, USB full speed (12.7), SD 4-bit / HUB75 / 8080 LCD (quad SPI flash read: 12.5) | RTL or NO (out of scope); 10BASE-T frames: section 5, simulation only |

## 11. Corrections made while checking (2026-11-27)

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

## 12. Flexibility trial pool

One row per id of [FLEXIBILITY_TRIAL.md](FLEXIBILITY_TRIAL.md) (row T.n = pool number n). None is built, and nothing may be written for any of them before the draw (2026-12-17 12:00 UTC); the pass bar is the pool table, not this one.

| # | id | Protocol | Status |
|---|---|---|---|
| T.1 | `dcf77` | DCF77 time code | VERIFY: not built, feasibility not measured; held until the draw |
| T.2 | `morse` | Morse code | VERIFY: not built, feasibility not measured; held until the draw |
| T.3 | `pt2262` | PT2262 remote control | VERIFY: not built, feasibility not measured; held until the draw |
| T.4 | `qi` | Qi receiver backchannel | VERIFY: not built, feasibility not measured; held until the draw |
| T.5 | `em4100` | EM4100 RFID | VERIFY: not built, feasibility not measured; held until the draw |
| T.6 | `t55xx` | T55xx RFID downlink | VERIFY: not built, feasibility not measured; held until the draw |
| T.7 | `oregon` | Oregon Scientific v2.1 | VERIFY: not built, feasibility not measured; held until the draw |
| T.8 | `miller` | modified Miller (ISO/IEC 14443-2 type A) | VERIFY: not built, feasibility not measured; held until the draw |
| T.9 | `usbpd` | USB Power Delivery (CC line) | VERIFY: not built, feasibility not measured; held until the draw |
| T.10 | `pdi` | Atmel PDI | VERIFY: not built, feasibility not measured; held until the draw |
| T.11 | `sd1bit` | SD card, SD bus mode, 1 bit | VERIFY: not built, feasibility not measured; held until the draw |
| T.12 | `iec` | Commodore IEC serial bus | VERIFY: not built, feasibility not measured; held until the draw |
| T.13 | `lpc` | Low Pin Count bus | VERIFY: not built, feasibility not measured; held until the draw |
| T.14 | `maple` | SEGA Maple bus | VERIFY: not built, feasibility not measured; held until the draw |
| T.15 | `tdm` | TDM audio | VERIFY: not built, feasibility not measured; held until the draw |
| T.16 | `hdlc` | HDLC, synchronous NRZ with clock | VERIFY: not built, feasibility not measured; held until the draw |
| T.17 | `unio` | UNI/O | VERIFY: not built, feasibility not measured; held until the draw |
| T.18 | `hdq` | TI HDQ | VERIFY: not built, feasibility not measured; held until the draw |
| T.19 | `dcc` | NMRA DCC | VERIFY: not built, feasibility not measured; held until the draw |
| T.20 | `adb` | Apple Desktop Bus | VERIFY: not built, feasibility not measured; held until the draw |
| T.21 | `milstd1553` | MIL-STD-1553B | VERIFY: not built, feasibility not measured; held until the draw |
| T.22 | `arinc429` | ARINC 429 | VERIFY: not built, feasibility not measured; held until the draw |
| T.23 | `i3c` | MIPI I3C, SDR | VERIFY: not built, feasibility not measured; held until the draw |
| T.24 | `endat` | EnDat 2.2 | VERIFY: not built, feasibility not measured; held until the draw |
| T.25 | `bdc` | HCS08 background debug (BDC) | VERIFY: not built, feasibility not measured; held until the draw |
