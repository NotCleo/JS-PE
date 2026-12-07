# Flexibility trial: five protocols drawn by a public beacon

Cleo's main claim is that it runs protocols it was not designed for. This trial tests that on protocols nobody chose: five of the 25 below are drawn after the rules are public. The rules, the pool and the draw script are fixed by the commit that adds this file; results are appended under "Results", whatever they are.

## Draw

- Beacon: drand quicknet (League of Entropy), chain `52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971`, round **34901812**, published at **2026-12-17 12:00:00 UTC** (genesis 1692803367, period 3 s).
- Value: `https://api.drand.sh/52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971/public/34901812` (any drand relay serves the same round). Fields `randomness` and `signature`.
- Draw: `python3 sw/trial/draw.py <randomness> <signature>`. It sorts the pool ids by SHA-256(randomness bytes ‖ id) and takes the first five; the second argument checks randomness = SHA-256(signature). The BLS signature can be checked with any drand client.
- Fallback, only if that round is still unpublished on 18 Dec 12:00 UTC: the NIST Randomness Beacon 2.0 pulse of 2026-12-18 12:00:00 UTC, `python3 sw/trial/draw.py <outputValue>`; the time box then starts at that instant.

## Pool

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

## Pass criteria

A drawn protocol is PASS only if all of these hold, otherwise FAIL. There is no partial pass.

1. Program: assembled by the assembler as it is, lint as errors, no warnings.
2. ISS: tests against a partner model written from the specification (not from the program) pass, with no notes or overruns.
3. RTL: a cocotb test of the same traffic passes with the pads equal to the ISS on every clock.
4. Gate level: that test passes on the netlist of the GDS run of the tested `src/`.
5. Rows 1-15: `sigrok-cli` decodes the RTL pad waveform to exactly the expected data and prints no warning. Rows 16-25: a reference decoder written from the specification, in a file separate from the partner model, does the same on the RTL waveform. A decoder limitation does not turn a FAIL into a PASS; its cause is reported beside the verdict.
6. No change to `src/`, the instruction set, the assembler or the ISS. The chip under test is `src/` at tag `rtl-freeze` as it stands at the draw instant. A bug in any of these that blocks a protocol makes it FAIL and is reported.

Allowed: engine programs, host (RP2350) code, partner models and tests; external transceivers or level shifters, named in the result. For protocols slower than 10 kbit/s a build with a scaled clock constant is allowed (all ratios unchanged, as in [SIGROK.md](SIGROK.md)).

## Rules of conduct

- Time box: 72 hours from the draw instant, ending **2026-12-20 12:00 UTC**. What is committed and pushed by then is the result.
- One draw, no redraws, no substitutions. A drawn protocol that turns out to be infeasible is a FAIL with the reason.
- No program, model or test for a pool protocol is written before the draw.
- Every failure is reported as it is, with its cause, next to the passes.
- The work is AI-assisted like the rest of the project ([AI_USAGE.md](AI_USAGE.md)); the result lists the commits.

## Results

Not drawn yet.
