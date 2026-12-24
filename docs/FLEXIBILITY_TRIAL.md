# Flexibility trial: five protocols drawn by a public beacon

Cleo's main claim is that it runs protocols it was not designed for. This trial tests that on protocols nobody chose: five of the 25 below are drawn after the rules are public. The rules, the pool and the draw script are fixed by the commit that adds this file; results are appended under "Results", whatever they are.

Added after the trial: Counts as of `4ec5fad` (branch applications, 2026-12-24; `src/` = tag `rtl-freeze`), all passing: 4 085 assembler and simulator tests, 232 formal properties and 329 covers in [verify run 51518109734](https://github.com/NotCleo/JS-PE/actions/runs/51518109734); 193 system tests at RTL (15 of them trial tests) and 65 block tests in [test run 51518109739](https://github.com/NotCleo/JS-PE/actions/runs/51518109739); gate level 191/191 (the 2 use-case tests run at gate level in the final gds run) in [gds run 50610213595](https://github.com/NotCleo/JS-PE/actions/runs/50610213595); SDF, netlist equivalence and power in [sdf run 50610217136](https://github.com/NotCleo/JS-PE/actions/runs/50610217136), [neteq run 50610219945](https://github.com/NotCleo/JS-PE/actions/runs/50610219945) and [power run 50610223642](https://github.com/NotCleo/JS-PE/actions/runs/50610223642). Any other count below belongs to the older run named with it.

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

## Run checklist

Added 2026-12-08, before the draw. It changes no rule, pool entry or pass criterion; where it differs from them, they hold. Row numbers T.n are in [PROTOCOL_MATRIX.md](PROTOCOL_MATRIX.md) section 12. Ticked after the trial: every item was done; the CI runs on main are listed per protocol under Entries.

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

- [x] Results table and the T.n matrix rows filled; full `make sigrok` (rewrites [SIGROK.md](SIGROK.md)).
- [x] CI green on the pushed commit; its run ids in the log entries. Pushed before 2026-12-20 12:00 UTC.

## Results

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

### Entries

#### 1. tdm: PASS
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

#### 3. em4100: PASS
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

#### 4. qi: PASS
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

#### 5. maple: PASS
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

#### 2. lpc: FAIL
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

### Review

After the first pass of all five, a review by a separate AI agent (2026-12-17 20:50 to 22:45 IST with the fixes and reruns) found bugs which the first tests had missed. All were in programs or tests, none in the chip, the assembler or the ISS:

- `qi`: a packet whose preamble is cut off made the receiver lose the next packet as well
- `lpc`: with a slow host, an error SYNC could cost the read data; an odd clock period was accepted and gave a wrong rate, now an assembler error
- `maple`: wrong start and end patterns were accepted
- tests: cases added for each of these, for slow hosts (ISS only: the RTL bench has no slow-host model), and one more RTL and gate-level test per protocol. Those RTL tests carry the same kinds of traffic as the ISS tests, with fewer cases

Every criterion was run again on the changed files; the entries above hold only the new results.

Sources: the partner models were written from memory of the public formats. Checked afterwards: `lpc` against the published specification, `maple` and `em4100` against public format descriptions, `qi` in part against a receiver data sheet, `tdm` against nothing but the sigrok decoder. The design notes name the sources.

Correction: commits 8d98442 and 66cd0e0 also overwrote row 4 of the pool table by a script error (a result written into the wrong table). 3f4b0fb restored it; pool, criteria and rules are equal to the draw commit b99c079. From b99c079 until the review commit `test_trial_draw.py` was red: it compares every row of the form number, quoted id with the pool, and the rows of the results table had that form too. The ids there are now unquoted; the test is unchanged.

CI runs on main: the totals are at the top of this file, the runs per protocol in the entries. The development-machine runs above (gate level in both power-up modes, sigrok, the two slow tests at the real rate) are not CI runs; their logs are in [trial_logs/](trial_logs/README.md).
