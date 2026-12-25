# Limits

What is not claimed for Cleo, and why.

- The CI run behind each number: [log_index.md](log_index.md).
- The limits of each program: [protocols](protocols.md).

## Hardware

| Not claimed | Why |
|---|---|
| Working silicon | The chip has not been manufactured yet. Every result is simulation, proof or layout sign-off. |
| Any hardware result | Every rate comes from simulation; the demo-board scripts have not run on a board. |
| A tested host | The RP2350 code has only run against simulations, never on an RP2350. |
| The fastest host link (4 clocks per bit) | Its RP2350 side ran only in a PIO emulation. |

## Timing and power

| Not claimed | Why |
|---|---|
| Measured timing margins | Static analysis (STA) signs off the timing, with library models. |
| More than 50 MHz | Slow-corner setup slack is 2.059 ns at 50 MHz. Every layout run with a faster clock target failed. |
| Measured power | 8.76 to 11.32 mW comes from simulated activity, typical corner ([power](power.md)). |
| A signed-off IR drop | It is a [hand estimate](power.md#ir-drop-hand-estimate-verif_plan-9). |
| Output pins that idle high from reset on | `uo_out` pins are 0 until the first program is loaded. |
| Held output pins under a four-engine image | `load()` needs a free engine to hold the old program's pins. |
| Behaviour under metastability | Not simulated; the input synchronizers are checked by structure only. |

- Simulation with layout delays covers only the paths that the tests toggle, at the slow corner ([verification 13](verification.md#13-gate-level-with-real-delays-sdf)).
- The power leaves out glitches, pads and the board.
- The tool's own IR-drop figure treats the power stripes as ideal sources.
- A UART device that is already powered sees one break when Cleo comes out of reset. Load Cleo first, or ignore the first break.
- Only a hardware change could avoid that break.
- On a change of program, `load()` keeps the old `uo_out` pins at their idle level with an engine that the new image does not use.
- An image on all four engines leaves none, so these pins are 0 during the load. Use three engines or fewer if a UART line must stay high.

## Protocols

| Not claimed | Why |
|---|---|
| Ethernet on a real cable | 10BASE-T runs in simulation only; the [Pmod](wiring.md#8-ethernet-pmod-parts-and-calculations) has not been built. |
| A compliant 10BASE-T transmitter | The Pmod misses the harmonic and return-loss limits of 802.3; 100 m is not a target. |
| Both Ethernet transmit pins driven low when idle | The program releases them, so the Pmod must pull them down. |
| A typical end-of-frame pulse at 40 MHz | It lasts 800 to 900 ns in simulation; the minimum is 250 ns, the typical value 300 ns. |
| Ethernet link supervision during traffic | The receiver ignores link pulses. |
| A swapped Ethernet receive pair | There is no polarity correction. |
| A general Ethernet interface | Replies are ARP only, frames up to 126 bytes by default, no collision handling. |
| USB on a real port | USB low speed runs in simulation only. |
| USB full speed | Not feasible: 4 clocks per bit at 48 MHz, and a program needs 14. |
| A SpaceWire link | Bits are sent and received; no link start-up, flow control or disconnect detection. |
| S/PDIF within its jitter limit | At 48 kHz edges move by 0.12 of a unit interval, against the usual 0.05. |
| S/PDIF receive above 48 kHz | `spdif_rx.s` needs a unit interval of 8 clk or more: 48 kHz at 50 MHz. |
| SMPTE LTC beyond play speed | `ltc_rx.s` reads 0.8 to 1.33 x play speed, forwards only. |
| Differential Manchester as a full link | Frames of whole bytes only: no J and K symbols, no delimiters, no CRC on the chip. |
| CAN FD as a full node | Receive only, without bit-rate switching or acknowledge; the RP2350 checks the CRC. |
| CAN error counters on the chip | Fault confinement is left to the host. |
| I2C High-speed and Ultra-fast modes | They need a faster reaction, High-speed mode also a current-source pull-up. |
| RMII | It needs a new bit in every clock at 50 MHz. |
| Any mix of programs at once | 512 words of memory and one CRC unit are shared by all four engines. |
| An assembler check for two CRC users, or for code above the data limit | The rules are only in the program headers and in [memmap.md](spec/memmap.md). |
| Conformance to every standard | Some programs were written from secondary sources or memory; [protocols](protocols.md) says which. |

- No upper limit was checked for the end-of-frame pulse of 10BASE-T.
- The program that checks link pulses (`lp_rx.s`) has not run together with frame transmit and receive.
- Autonegotiation: link code words are sent and decoded in simulation. The arbitration is only on the host and has never met a real PHY.
- Ethernet receive needs a 40 MHz clock.
- Linux attached to the instruction-set simulator. The RTL simulation was too slow for the kernel's limit of 5 s ([verification 15](verification.md#15-interoperability-with-outside-software)).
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
| Partner models independent of memory | The five formats were written from memory and checked afterwards. |
| A slow host on the RTL | Slow-host cases ran in the ISS only; the RTL bench has no slow-host model. |
| `em4100` and `qi` at their real rate on the RTL | The bit time was scaled by 64 and 62.5; one ISS test each runs at the real rate. |
| Timing checked by the assembler | The trial programs have no `.deadline`; only the tests show their timing. |
| Any trial protocol on hardware | None was run on a board or on silicon. |
| `lpc` | Failed criterion 5, the sigrok decode check that was fixed before the draw. |

- Checked against public descriptions: `lpc`, `maple`, `em4100` (frame and polarity), and `qi` in part. `tdm` was checked only by the sigrok decoder ([protocols 8](protocols.md#8-flexibility-trial)).
- The rules allow a scaled bit time below 10 kbit/s. It was used on the RTL, at gate level and with sigrok.
- Of all 112 programs, 44 carry 118 `.deadline` checks. The rest rely on the test_sweep arming sweep (60 of them) and lockstep tests.
- sigrok's `lpc` decoder reads neither I/O writes nor wait states, which the row of `lpc` asks for.

## Verification

| Not claimed | Why |
|---|---|
| Two independent readings of the spec | Simulator and RTL follow the same one. |
| Formal proof of protocols | The proofs cover the hardware blocks, not the programs. |
| A proof of the SRAM macro's inside | It is a black box in the [netlist equivalence](verification.md#12-netlist-equivalence), and a PDK model in simulation. |
| A clean gate-level run from X start-up | 3 of 167 tests fail there, because the cell models keep unknown values. |
| Full code coverage | Two lines and some expressions are never hit ([VERIFICATION 10](verification.md#10-coverage)). |
| Sign-off of the flip-flop memory option | Its last layout run is older than the Ethernet receiver. |

- Independent bus models, formal properties and outside software reduce the risk of a shared misreading.
- All 167 tests pass from random 0/1 states ([verification 8](verification.md#8-gate-level-run)).

## Strengths and limitations by area

Per program: [PROTOCOLS 3](protocols.md#3-families).

### ISA

| Strength | Limitation |
|---|---|
| waiting is the instruction: no polling loop, no polling jitter | 512 words, shared by all four engines |
| a whole SPI byte is one held instruction pair | one CRC unit: one user per chip at a time, not checked |
| 16-bit data path: 9-bit UART and 16-bit SPI words in one register | FIFOs are 4 entries deep: only a short host delay |
| one source file (isa.yaml) for assembler, ISS, RTL and formal decoder | no 32-bit shifts for long fields |

### Firmware and toolchain

| Strength | Limitation |
|---|---|
| the assembler proves each `.deadline` path: 118 checks in 44 programs | 68 programs have no `.deadline` |
| ISS exact to the clock, written before the RTL | no assembler check for two CRC users in one image |
| each image carries its clock; the loader refuses a mismatch | the RP2350 host code has run only against simulations |

- Of the 68 programs without a `.deadline`, 60 rely on the arming sweep of [test_sweep.py](../sw/tests/test_sweep.py) and lockstep tests.
- The other 8 rely on their own ISS and lockstep tests only.

### Verification of the chip

| Strength | Limitation |
|---|---|
| RTL compared with the ISS on all 24 output pad bits in every clock | ISS and RTL follow one reading of the spec |
| formal proofs for every block, and mutants show the proofs can fail | formal covers the hardware blocks, not the protocols |
| outside software as partner: OpenOCD, Linux USB, Linux ARP | [code coverage](verification.md#10-coverage) below 100 % |

Code coverage: line 186/188, branch 568/570, expression 1 247/1 261, toggle 10 936/11 470.

### Architecture

| Strength | Limitation |
|---|---|
| 3–4 clk from pad edge to pad change, with no fetch in that path | RMII and USB full speed are out of reach at 50 MHz |
| events are latched; a missed event sets OVR | 10BASE-T receive needs exactly 40 MHz |
| one owner per pad, enabled only by the host: no contention | the chip keeps no state when deselected |
| one engine can be reloaded while the others run | no I2C High-speed mode; Fast-mode Plus only in part |

### ASIC implementation

| Strength | Limitation |
|---|---|
| setup and hold met in all corners, 2.059 ns slow-corner setup slack at 50 MHz | no silicon |
| 41.1 % of the core used, limit 60 % | no clock gating (project rule), so power hardly depends on the load |
| netlist proven equivalent to the RTL | IR drop is a hand estimate; the SRAM macro is a black box |
| gate level passes from random power-up | from X start-up, 3 of 167 tests fail |
