# Limits

What is not claimed for Cleo, and why.

- The CI run behind each number: [24_log_index.md](24_log_index.md).
- The limits of each program: [protocols](07_protocols.md).
- What does not fit on the chip together: [budgets](09_budgets.md).

## Hardware

| Not claimed | Why |
|---|---|
| A result of the chip | Every result is simulation, proof, layout sign-off or the function of the RTL in an<br>[FPGA](../fpga/README.md#results-on-the-board). The demo-board scripts have not run on a board. |
| A keyboard, a microSD card, a picture or<br>a sound at the FPGA board | Both runs were remote. No keyboard and no card were plugged in, and nobody saw the<br>display or heard the tone. |
| Ethernet traffic at the FPGA board | D10 reads only the ID of the Ethernet chip. |
| 60 s of hot swap without a break | In the FPGA it is 442 rounds of the hot swap, each started anew and about 27 ms long:<br>about 12 s of activity in 60 s. |
| Recordings of everything that ran on the<br>FPGA board | The recordings of D12 end before its text does, D8 is recorded in two parts, and all<br>demos in a row and the 60 s have results only. |
| A tested host | The RP2350 code has only run against simulations, never on an RP2350. |
| The fastest host link (4 clocks per bit) | Its RP2350 side ran only in a PIO emulation. |
| Filtered levels in the host register PINS | It shows the levels before the input filter; the architecture document<br>says after it. Programs see the filtered level ([B109](23_bugs.md#b109)). |

## Timing and power

| Not claimed | Why |
|---|---|
| Measured timing margins | Static analysis (STA) signs off the timing, with library models. |
| More than 50 MHz | Slow-corner setup slack is 2.061 ns at 50 MHz. Every layout run with<br>a faster clock target failed. |
| Measured power | 8.76 to 11.32 mW comes from simulated activity, typical corner<br>([power](17_power.md)). |
| IR drop of the whole chip | The [analysis](17_power.md#ir-drop-verif_plan-9) covers our tile: 0.81 mV at most, fed at Tiny<br>Tapeout's straps. The power gate, the chip's grid and the pads are not in it. |
| Output pins that idle high from reset on | `uo_out` pins are 0 until the first program is loaded. |
| Held output pins under a four-engine image | `load()` needs a free engine to hold the old program's pins. |
| Behaviour under metastability | Simulated only as input edges that arrive one clock late<br>([verification](10_verification.md#22-input-edges-one-clock-late)); no failure rate is given. A partner should stay<br>one clock below every limit stated in clocks. |

- Simulation with layout delays covers only the paths that the tests toggle, at the slow and the fast corner ([verification 13](10_verification.md#13-gate-level-with-real-delays-sdf)).
- The power leaves out glitches, pads and the board.
- The IR drop is static: an average current, no di/dt and no decoupling.
- A UART device that is already powered sees one break when Cleo comes out of reset. Load Cleo first, or ignore the first break.
- Only a hardware change could avoid that break.
- On a change of program, `load()` keeps the old `uo_out` pins at their idle level with an engine that the new image does not use.
- An image on all four engines leaves none, so these pins are 0 during the load. Use three engines or fewer if a UART line must stay high.

## Protocols

| Not claimed | Why |
|---|---|
| Ethernet on a real cable | 10BASE-T runs in simulation only; the [Pmod](18_wiring.md#8-ethernet-pmod-parts-and-calculations) has not been built. |
| A compliant 10BASE-T transmitter | The Pmod misses the harmonic and return-loss limits of 802.3; 100 m is<br>not a target. |
| Both Ethernet transmit pins driven<br>low when idle | The program releases them, so the Pmod must pull them down. |
| A typical end-of-frame pulse at<br>40 MHz | It lasts 800 to 900 ns in simulation; the minimum is 250 ns, the typical<br>value 300 ns. |
| Exact link reports during Ethernet<br>traffic | `lp_rx.s` keeps the link up next to frames, but reports each group of<br>frames as one bad pulse group and sets its overrun flag. |
| A swapped Ethernet receive pair | There is no polarity correction. |
| A general Ethernet interface | Replies to ARP and to `ping` only (up to 80 bytes of ping data, no IP<br>options or fragments), frames up to 126 bytes by default, no collision<br>handling. |
| USB on a real port | USB low speed runs in simulation only. |
| USB full speed | Not feasible: 4 clocks per bit at 48 MHz, and a program needs 14. |
| I2S receive at 48 kHz with one<br>memory slot | A codec whose data comes 20 ns or more after the bit clock is read<br>wrong. With `.slots 0, 1, 0, 1` it may take 160 ns (`i2s.s`). |
| SPI target and SPI monitor at their<br>shortest CS times | If an edge is seen one clock late, 140 ns from CS fall to the first SCK edge<br>is too short for `spi_tgt.s`, and 20 ns from the last SCK edge to CS rise<br>for `spi_mon.s`. Use 160 ns and 40 ns. |
| A SpaceWire link | Bits are sent and received; no link start-up, flow control or disconnect<br>detection. |
| S/PDIF within its jitter limit | At 48 kHz edges move by 0.12 of a unit interval, against the usual 0.05. |
| S/PDIF receive above 48 kHz | `spdif_rx.s` needs a unit interval of 8 clk or more: 48 kHz at 50 MHz. |
| SMPTE LTC beyond play speed | `ltc_rx.s` reads 0.8 to 1.33 x play speed, forwards only. |
| Differential Manchester as a full<br>link | Frames of whole bytes only: no J and K symbols, no delimiters, no CRC on<br>the chip. |
| CAN FD as a full node | Receive only, without bit-rate switching or acknowledge; the RP2350<br>checks the CRC. |
| CAN error counters on the chip | Fault confinement is left to the host. |
| I2C High-speed and Ultra-fast modes | They need a faster reaction, High-speed mode also a current-source<br>pull-up. |
| RMII | It needs a new bit in every clock at 50 MHz. |
| Any mix of programs at once | 512 words of memory and one CRC unit are shared by all four engines. |
| An assembler check for two CRC<br>users, code above the data limit,<br>open drain on `uo_out` or mixed<br>clocks | The assembler is frozen. A script checks them instead: [scn_load.py](../scripts/scn_load.py) `check`<br>builds all 112 programs and 293 scenario images. An image of your own is<br>not checked; the rules are in [memmap.md](spec/memmap.md). |
| A compiler | Programs are written by hand in assembly, see below. |
| Conformance to every standard | Some programs were written from secondary sources or memory; [protocols](07_protocols.md)<br>says which. |

- No compiler or protocol-description language; programs are written in Cleo assembly (101 of the 112 programs have 8 to 150 words, the range is 4 to 227). A frame-description generator for UART/SPI-like protocols is a possible next step.
- No upper limit was checked for the end-of-frame pulse of 10BASE-T.
- The frame receiver itself ignores link pulses. The program `lp_rx.s` checks them, on a third engine. One RTL test runs it together with frame transmit and receive, with link pulses every 0.4 ms instead of 16 ms; the host must ignore its reports "bad" and "overrun" while frames arrive.
- Autonegotiation: link code words are sent and decoded in simulation. The arbitration is only on the host and has never met a real PHY.
- Ethernet receive needs a 40 MHz clock.
- Linux attached to the instruction-set simulator. The RTL simulation was too slow for the kernel's limit of 5 s ([verification 15](10_verification.md#15-interoperability-with-outside-software)).
- The LVDS drivers for SpaceWire are external.
- No S/PDIF receiver has been connected to the transmitter.
- At 48 kHz the first S/PDIF lock after a quiet line can be one frame late (2 of 96 starts in the ISS).
- The chip checks only the S/PDIF preambles, the host checks parity and channel status. The coax or optical receiver is external.
- The LTC frame layout is SMPTE 12M from memory; the standard was not read. Level shifting and the rise-time filter are external.
- Differential Manchester receives up to 1.85 Mbit/s and transmits up to 3.5 Mbit/s. The coding rule is from memory; IEEE 802.5 was not read.
- Fast-mode Plus is reached only in part: the I2C controller runs at 0.83 MHz.
- Only one program at a time may use the CRC unit (LFSR). A Modbus RTU sender and receiver on one chip spoil each other's CRC when both see the same frame.

## Flexibility trial

| Not claimed | Why |
|---|---|
| Partner models independent of<br>memory | The five formats were written from memory and checked afterwards. |
| Every slow-host case on the RTL | One case per program ran on the RTL ([test_slow_host.py](../test/test_slow_host.py)); the sweep of<br>delays ran in the simulator only. |
| `em4100` and `qi` at gate level at<br>their real rate | The bit time was scaled by 64 and 62.5. At the real rate one RTL and one<br>simulator test each ran after the trial. |
| Timing checked by the assembler | The trial programs have no `.deadline`; the arming sweep and the tests<br>show their timing. |
| Any trial protocol on hardware | None was run on a board. |
| `lpc` | Failed criterion 5, the sigrok decode check that was fixed before the draw. |

- Checked against public descriptions: `lpc`, `maple`, `em4100` (frame and polarity), and `qi` in part. `tdm` was checked only by the sigrok decoder ([flexibility trial](06_flexibility_trial.md)).
- The rules allow a scaled bit time below 10 kbit/s. It was used on the RTL, at gate level and with sigrok.
- Of all 112 programs, 44 carry 118 `.deadline` checks. The rest rely on the arming sweep (65 of them) and lockstep tests.
- sigrok's `lpc` decoder reads neither I/O writes nor wait states, which the row of `lpc` asks for.

## Verification

| Not claimed | Why |
|---|---|
| Readings of the spec by different people | Simulator and RTL follow one reading. A [second model](10_verification.md#20-independent-reference-model)<br>was written by another session of the same AI. |
| Formal proof of the other protocol programs | Only `uart_tx.s` is proven, for 8N1 at 11 clocks per bit. Reason below. |
| A proof of the SRAM macro's inside | It is a black box in the [netlist equivalence](10_verification.md#12-netlist-equivalence), and a PDK model in<br>simulation. |
| A clean gate-level run from X start-up | 3 of 217 tests fail there, because the cell models keep unknown values. The pads do not depend on them ([proven](10_verification.md#do-the-three-pads-depend-on-the-unknown-bits)). |
| Full code coverage | Two lines and some expressions are never hit ([verification 10](10_verification.md#10-coverage)). |
| Sign-off of the flip-flop memory option | Its last layout run is older than the Ethernet receiver. Reason for the<br>option below. |

- Independent bus models, formal properties and outside software reduce the risk of a shared misreading.
- All 217 tests pass from random 0/1 states ([verification 8](10_verification.md#8-gate-level-run)).

### Why is only one protocol program proven?

- One is: [uart_tx.s](10_verification.md#one-program-proven-uart_txs) on the assembled engine, for every byte and every host timing, for 8N1 at 11 clocks per bit. It has 8 words, one output pin and a partner that only has to deliver bytes.
- A proof needs a formal description of the other side: every partner, every legal timing, every error. For most protocols that description would be larger than the program, and a mistake in it would be proven too.
- A program runs for thousands of clocks per frame, with a memory of 512 words, four engines and a host. That is far beyond the depth that the proof tools reach clock by clock. An induction avoids the depth, but needs facts about every step of the program, written by hand for that program.
- What is proven for all: every hardware block for all inputs, and for programs with `.deadline` lines that each next instruction is ready in time.
- What the other programs have instead of a proof: tests against bus models that were written separately, with swept timing, errors and random data.

### Why is MBIST not a proof of the SRAM macro?

- MBIST is a test circuit that writes and reads patterns in a finished chip. It finds memory cells that were damaged in manufacturing.
- It cannot show that the design of the macro, its timing model or its simulation model is right, and before there is silicon it has nothing to test.
- The macro has pins for such a test. Cleo ties them off; the host can write and read all 512 words over the link, which is a simple memory test.
- The macro comes from the PDK of the foundry, and we rely on that. Our proof covers how Cleo uses its pins.

### Why does the flip-flop memory option exist?

- The first layout runs with the SRAM macro failed, because its supply pins were not connected. The option kept the project going with 128 words until that was solved (D062, D131).
- It is still in the frozen RTL as a build option for tests, `-DJSPE_MEM_FLOP`.
- It is not signed off and it is not the chip. The chip has the SRAM macro with 512 words.

## Strengths and limitations by area

Per program: [protocols 3](07_protocols.md#3-families).

### ISA

| Strength | Limitation |
|---|---|
| waiting is the instruction: no polling loop, no polling<br>jitter | 512 words, shared by all four engines |
| a whole SPI byte is one held instruction pair | one CRC unit: one user per chip at a time, checked by<br>a script, not by the assembler |
| 16-bit data path: 9-bit UART and 16-bit SPI words in one<br>register | FIFOs are 4 entries deep: only a short host delay |
| one source file (isa.yaml) for assembler, ISS, RTL and<br>formal decoder | no 32-bit shifts for long fields |

### Firmware and toolchain

| Strength | Limitation |
|---|---|
| the assembler proves each `.deadline` path: 118 checks in<br>44 programs | 68 programs have no `.deadline` |
| ISS exact to the clock, written before the RTL | two CRC users in one image are found by a script, not<br>by the assembler |
| each image carries its clock; the loader refuses a<br>mismatch | the RP2350 host code has run in MicroPython, but<br>only against simulations |

Three known quirks of the two frozen tools, [jspe_asm.py](../sw/jspe_asm.py) and [jspe_iss.py](../sw/jspe_iss.py). They stay as they are, because every result was made with them:

| Started directly | Use instead |
|---|---|
| `--help` or a wrong file name ends in a Python error, `FileNotFoundError` | `./cleo.sh assemble --help`, `./cleo.sh simulate --help` |
| a typing error inside `loop { }`, such as `ot` for `out`, gives "only pin/shift instructions inside a loop" | `./cleo.sh assemble` adds the unknown word and a suggestion |
| the result says "1 engines, 1 deadlines ok" | `./cleo.sh assemble` counts in words |

- Of the 68 programs without a `.deadline`, 65 rely on the arming sweep of [test_sweep.py](../sw/tests/test_sweep.py) and [test_sweep_trial.py](../sw/tests/test_sweep_trial.py), and on lockstep tests.
- The other 3 (2 bridges and `i2c_mon`) rely on their own ISS and lockstep tests only.

### Verification of the chip

| Strength | Limitation |
|---|---|
| RTL compared with the ISS on all 24 output pad bits in every clock,<br>and the ISS with a second model written from the documents | an error in the documents, or one that both<br>readings share |
| formal proofs for every block, and mutants show the proofs can fail | formal covers the hardware blocks and one<br>program, not the other protocols |
| outside software as partner: OpenOCD, Linux USB, Linux ARP | [code coverage](10_verification.md#10-coverage) below 100 % |

Code coverage: line 186/188, branch 568/570, expression 1 247/1 261, toggle 10 936/11 470.

### Architecture

| Strength | Limitation |
|---|---|
| 3–4 clk from pad edge to pad change, with no fetch in that<br>path | RMII and USB full speed are out of reach at 50 MHz |
| events are latched; a missed event sets OVR | 10BASE-T receive needs exactly 40 MHz |
| one owner per pad, enabled only by the host: no contention | the chip keeps no state when deselected |
| one engine can be reloaded while the others run | no I2C High-speed mode; Fast-mode Plus only in part |

### ASIC implementation

| Strength | Limitation |
|---|---|
| setup and hold met in all corners,<br>2.061 ns slow-corner setup slack at<br>50 MHz | signed off with library models, not measured |
| 41.1 % of the core used, limit 60 % | no clock gating (project rule), so power hardly depends on the load |
| netlist proven equivalent to the RTL | the IR drop leaves out the power gate and the chip's own grid;<br>the SRAM macro is a black box |
| gate level passes from random power-up | from X start-up, 3 of 217 tests fail; proven<br>to be the cell models, not the design |

## What can still be fixed

An estimate for the time before 18 January 2027. Frozen files are the RTL, the pin list, the assembler and the instruction-set simulator. The rows marked "done" are fixed. Effort: small is one script or one test, medium is several tests, large is a new tool.

| Limit | Can it be fixed<br>before 18 Jan? | Effort | Touches frozen<br>files? |
|---|---|---|---|
| 68 programs without a `.deadline` | in part, one program<br>at a time | small for each program | no, but program<br>files change |
| No check for two CRC users, code above the<br>data limit, open drain on `uo_out` or mixed<br>clocks | done, as a script next<br>to the assembler | small | no |
| No slow-host case on the RTL for the trial<br>protocols | done, one per program | small | no |
| `em4100` and `qi` on the RTL only at a scaled<br>rate | done, one long run<br>each | small | no |
| Four engines at once, and `lp_rx.s` next to<br>Ethernet frames, not run on the RTL | done, one test each | small | no |
| `ltc_rx.s` reads up to 1.33 x play speed | perhaps, needs a new<br>timing analysis | medium | no |
| Standards read from secondary sources | in part, where the<br>standard is public | medium for each protocol | no |
| A generator for UART and SPI-like programs | a first version | large | no |
| Host code never run on an RP2350 | yes, with a demo board | medium | no |
| Ethernet, USB or S/PDIF with real devices | no, the chip must<br>exist first | - | no |
| Ethernet receive pair swapped | no | new hardware | yes, RTL |
| One CRC unit, FIFOs of 4 entries, 512 words | no | new layout and sign-off | yes, RTL |
| More than 50 MHz | no | new RTL and layout | yes, RTL |
| `uo_out` pins low until a program is loaded | no | new layout | yes, RTL |
| No clock gating | no, a project rule | new layout and sign-off | yes, RTL |
| 3 of 217 gate-level tests fail from X | no, it comes from the<br>cell models (proven) | - | no |
| Measured power, margins and IR drop | no, the chip must<br>exist first | - | no |

