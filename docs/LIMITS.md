# Limits

What is **not** claimed for Cleo, and why. Run ids are in [LOG_INDEX.md](LOG_INDEX.md); limits of each program are in [PROTOCOLS](PROTOCOLS.md).

## Hardware

| Not claimed | Why |
|---|---|
| Working silicon | The chip has not been manufactured yet. Every result is simulation, formal proof or layout sign-off. |
| Any hardware result | None is claimed: every rate comes from simulation, and the demo-board scripts have not run on a board. |
| A tested host | The RP2350 code has only run against simulations, never on an RP2350. |
| The fastest host link (4 clocks per bit) | Its RP2350 side ran only in a PIO emulation. |

## Timing and power

| Not claimed | Why |
|---|---|
| Measured timing margins | Timing is signed off by static analysis (STA) with library models. Simulation with layout delays covers only the paths the tests toggle, at the slow corner ([VERIFICATION 13](VERIFICATION.md#13-gate-level-with-real-delays-sdf)). |
| More than 50 MHz | Slow-corner setup slack is 2.059 ns at 50 MHz. Every layout run with a faster clock target failed. |
| Measured power | 8.76 to 11.32 mW (typical corner) comes from simulated activity; glitches, pads and the board are not included ([POWER.md](POWER.md)). |
| A signed-off IR drop | It is a hand estimate. The tool's own figure treats the power stripes as ideal sources ([POWER](POWER.md#ir-drop-hand-estimate-verif_plan-9)). |
| Output pins that idle high from reset on | `uo_out` pins are 0 from reset until the first program is loaded, so a UART device that is already powered sees one break. Only a hardware change could avoid it. Work-around: load Cleo first, then enable the device, or ignore the first break. |
| Held output pins under a four-engine image | On a change of program, `load()` holds the old program's `uo_out` pins at their idle level with an engine the new image does not use. An image on all four engines leaves none, so these pins are 0 during the load. Work-around: load a program on three engines or fewer when a UART line must stay high. |
| Behaviour under metastability | Not simulated; the input synchronizers are checked by structure only. |

## Protocols

| Not claimed | Why |
|---|---|
| Ethernet on a real cable | 10BASE-T runs in simulation only. The Pmod with magnetics and line receiver has not been built ([WIRING 8](WIRING.md#8-ethernet-pmod-parts-and-calculations)). |
| A compliant 10BASE-T transmitter | The Pmod's driver does not meet the harmonic and return-loss limits of 802.3, and 100 m of cable is not a target. |
| Both Ethernet transmit pins driven low when idle | The program releases them, so the Pmod must pull them down. |
| A typical end-of-frame pulse at 40 MHz | It lasts 800 to 900 ns on the simulator. The 250 ns minimum is met, but the typical value is 300 ns and an upper limit was not checked. |
| Ethernet link supervision during traffic | The receiver ignores link pulses. The program that checks them (`lp_rx.s`) has not run together with frame transmit and receive. |
| A swapped Ethernet receive pair | There is no polarity correction. |
| A general Ethernet interface | Tested replies are ARP only; the default buffer holds frames up to 126 bytes; no collision handling, autonegotiation only as FLP send/decode in simulation (arbitration only on the host, never against a real PHY), and receive needs a 40 MHz clock. |
| USB on a real port | USB low speed runs in simulation only. Linux attached to the instruction-set simulator; the RTL was too slow for the kernel's 5 s limit ([VERIFICATION 15](VERIFICATION.md#15-interoperability-with-outside-software)). |
| USB full speed | Not feasible: there are 4 clocks per bit at 48 MHz, and coding plus bit stuffing in a program needs 14. |
| A SpaceWire link | Partial: bits are sent and received, but there is no link start-up, flow control or disconnect detection. LVDS drivers are external. |
| S/PDIF within its jitter limit | Transmit is partial: at 50 MHz edges move by 0.12 of a unit interval at 48 kHz, against the 0.05 usually quoted. No receiver has been connected. |
| S/PDIF receive above 48 kHz | spdif_rx.s needs a unit interval of 8 clk or more: 48 kHz at 50 MHz, 96 kHz not at all. At 48 kHz the first lock after a quiet line can be one frame late (2 of 96 starts in the ISS); the host checks parity and channel status, the chip only the preambles. Coax or optical receiver external. |
| SMPTE LTC beyond play speed | ltc_rx.s reads 0.8 .. 1.33 x play speed forwards only: no reverse play, no shuttle; the frame layout is SMPTE 12M from memory (the standard was not read); level shifting and the rise-time filter are external. |
| Differential Manchester as a full link | dman_tx.s / dman_rx.s carry frames of whole bytes only: no Token Ring J / K symbols, no delimiters or CRC on the chip (host), no rate above 1.85 Mbit/s receive (3.5 transmit); the coding rule is from memory, IEEE 802.5 was not read. |
| CAN FD as a full node | Receive only, without bit-rate switching and without acknowledge; the RP2350 checks the CRC. |
| CAN error counters on the chip | Fault confinement is left to the host. |
| I2C High-speed and Ultra-fast modes | High-speed mode needs a current-source pull-up and a faster reaction. Fast-mode Plus is reached only in part: the controller runs at 0.83 MHz. |
| RMII | It needs a new bit in every clock at 50 MHz. |
| Any mix of programs at once | All four engines share 512 words of memory, and there is one CRC unit (the shared LFSR): one CRC/LFSR user per chip at a time; the assembler does not check this yet. Example: a Modbus RTU sender and receiver on one chip spoil each other's CRC when both see the same frame. |
| An assembler check for two CRC users in one image, or for code above the data map's limit | After submission. Until then the program headers (`can2b.s`) and [MEMMAP.md](spec/MEMMAP.md) (`lpc.s`, `maple.s`) state both rules. |
| Conformance to every standard | Some programs were written from secondary sources or from memory; [PROTOCOLS](PROTOCOLS.md) says which. |

## Flexibility trial

| Not claimed | Why |
|---|---|
| Partner models independent of memory | The five formats were written from memory of the public descriptions, then checked against them afterwards: `lpc`, `maple` and `em4100` (frame and polarity), `qi` in part. `tdm` was checked only by the sigrok decoder ([PROTOCOLS 8](PROTOCOLS.md#8-flexibility-trial)). |
| A slow host on the RTL | Slow-host cases ran in the ISS only; the RTL bench has no slow-host model. |
| `em4100` and `qi` at their real rate on the RTL | RTL, gate level and sigrok ran with the bit time scaled by 64 and 62.5 (allowed below 10 kbit/s); one ISS test each runs at the real rate. |
| Timing checked by the assembler | The trial programs carry no `.deadline`; their timing is shown by the tests only. Of all 112 programs, 44 carry 118 `.deadline` checks; the rest rely on the test_sweep arming sweep (60 of them) and lockstep tests. |
| Any trial protocol on hardware | None was run on a board or on silicon. |
| `lpc` | Failed criterion 5, the sigrok decode check that was fixed before the draw: sigrok's `lpc` reads neither I/O writes nor wait states, which its row asks for. |

## Verification

| Not claimed | Why |
|---|---|
| Two independent readings of the spec | Simulator and RTL follow the same one. Independent bus models, formal properties and outside software reduce the risk. |
| Formal proof of protocols | The proofs cover the hardware blocks, not the programs. |
| A proof of the SRAM macro's inside | The netlist equivalence treats it as a black box, and simulation uses the PDK's model ([VERIFICATION 12](VERIFICATION.md#12-netlist-equivalence)). |
| A clean gate-level run from X start-up | At the Gate 2 sign-off 3 of 167 tests fail there because the cell models keep unknown values. All 167 pass from random 0/1 states ([VERIFICATION.md](VERIFICATION.md), section 8). |
| Full code coverage | Two lines and some expressions are never hit ([VERIFICATION 10](VERIFICATION.md#10-coverage)). |
| Sign-off of the flip-flop memory option | Its last layout run is older than the Ethernet receiver; only the SRAM build was signed off at Gate 2. |

## Strengths and limitations by area

Per program: [PROTOCOLS 3](PROTOCOLS.md#3-families).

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
| the assembler proves each `.deadline` path from the slot map: 44 of 112 programs carry 118 `.deadline` checks; the ISS sweep never measured a path above the bound | the other 68, the 5 trial programs included, have no `.deadline`: 60 rely on the arming sweep of [test_sweep.py](../sw/tests/test_sweep.py) and lockstep tests, 8 on their own ISS and lockstep tests only |
| cycle-accurate ISS, written before the RTL; scenario files run on ISS, RTL and board | no assembler check yet for two CRC users in one image, or for code above the data map's limit |
| each image carries its clock; the loader refuses a mismatch | the RP2350 host code has run only against simulations; the 4-clk-per-bit PIO host link only on a PIO model |

**Verification**

| Strength | Limitation |
|---|---|
| RTL compared with the ISS on all 24 output pad bits in every clock, with bus models written from the standards | ISS and RTL follow one reading of the spec; independent models, formal properties and outside software are the counterweight |
| formal proofs for every block, and mutants show the proofs can fail | formal covers the hardware blocks, not the protocols |
| outside software as partner: OpenOCD, the Linux USB stack, Linux ARP | code coverage below 100 % (line 186/188, branch 568/570, expression 1 247/1 261, toggle 10 936/11 470; local `make cov`, 167 system + 65 block tests, [VERIFICATION 10](VERIFICATION.md#10-coverage)) |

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
| gate level passes from random power-up | from X start-up, 3 of 167 Gate 2 tests fail: the cell models keep X values that silicon does not have ([VERIFICATION 8](VERIFICATION.md#8-gate-level-run)) |
