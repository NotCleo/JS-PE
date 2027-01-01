# Cleo on two FPGA boards: a functional prototype, not the chip

[Root README](../README.md) · [Steps at the boards](steps.md) · [Verification](../docs/08_verification.md) · [Limits](../docs/17_limits.md)

- Two Digilent boards run Cleo's own RTL and talk to each other over 12 signal wires and 2 ground wires. Each side checks the other.
- **It shows function, not silicon.** Speed, power, pads and analog behaviour of the chip are those of the IHP process and cannot be seen here. Cleo runs at 50 MHz, as planned for the chip.
- [src/](../src), the assembler, the simulator and the protocol programs are used as they are. Only the memory macro has a stand-in.
- Status: built, and every demo passes in a simulation of both boards. **Nothing here has run on hardware yet**; the results come back by [steps.md](steps.md).

| | Board A | Board B |
|---|---|---|
| Board | Digilent Arty A7-100T | Digilent Nexys Video |
| FPGA | xc7a100ticsg324-1L | xc7a200tsbg484-1 |
| Contents | Cleo, host player, console, ILA | Cleo, host player, partner parts, ILA |
| Chooses the demo | 4 switches | follows board A |
| Status | LEDs, PuTTY | OLED, LEDs, its own USB-UART |

## What each demo proves

D0 runs first after every connection. The other demos stay locked until it passes.

| Switches | Demo | What it proves | What it does not |
|---|---|---|---|
| 0000 | D0 wiring check, clock switch | every wire both ways; Cleo answers with its ID at 50 MHz, 48 MHz and 50 MHz again | signal quality |
| 0001 | D1 UART, console to console | text typed in PuTTY goes through two Cleos and back at 1 Mbaud | other bit rates |
| 0010 | D2 SWD | board A's Cleo as probe reads the ID and a memory word of a debug port played by board B's Cleo | a real microcontroller |
| 0011 | D3 hot swap | programs are loaded, started, stopped and replaced while others run: [the scenario](../docs/11_demo_hotswap.md) with real partners on wires | the comparison with a run alone, which is simulation |
| 0100 | D4 SPI display | a **real** SSD1306 display shows text sent by Cleo | reading over SPI |
| 0101 | D5 all engines | I2C, SPI and UART both ways in one Cleo at the same time, on both boards | full bus load |
| 0110 | D6 I2C, real and emulated | one reader program reads a **real** part, the ADAU1761 codec, then board A's Cleo as an ADT7420 temperature sensor | that a real ADT7420 is equal in every detail |
| 0111 | D7 I2C faults | the same reader against a NACK, a missing target, a short and an endless clock stretch, and a stuck data line | other faults |
| 1000 | D8 audio | Cleo sets up the **real** codec over I2C and plays a tone over I2S, then passes line-in to the headphones | sound quality |
| 1001 | D9 keyboard | Cleo as PS/2 host reads a **real** USB keyboard behind the board's converter. No keyboard: SKIP | a PS/2 keyboard on its own plug |
| 1010 | D10 MDIO | Cleo reads the ID registers of the **real** Ethernet PHY | network traffic |
| 1011 | D11 microSD | Cleo reads block 0 of a **real** card. No card: SKIP | writing |
| 1111 | D15 all | D0 to D11 one after the other and a table of results | |

Left out:

- USB low speed between the boards: it needs pull-down resistors on both data lines, and the pull-ups of the wiring check are in the way. No external parts are used here.
- 10BASE-T: Cleo's receiver samples on both clock edges at 40 MHz. The ILA records one edge, so a capture could not be replayed.

## How a result is checked

1. **At once, by the partner.** Every reply of the other board or of the real part is compared in the FPGA. A demo says PASS only if both boards agree. A wrong value gives FAIL with what was expected and what came.
2. **Afterwards, by the simulator.** The ILA stores Cleo's 8 + 8 inputs and 24 outputs at every change, up to 32,768 samples from the start of a demo. [check_ila.py](tools/check_ila.py) feeds the recorded inputs to the [reference simulator](../sw/jspe_iss.py) and compares all 24 outputs in every clock. A long demo fills the buffer before it ends; the tool prints how many clocks it covered.

## The wrapper

Both boards use the same core, [cleo_fpga_core.v](rtl/cleo_fpga_core.v). The board tops only map pins and add board parts.

| Item | How |
|---|---|
| Clock | one MMCM at VCO 900 MHz: 50 MHz, 48 MHz and the codec's 12.5 MHz. The VCO range is 600 to 1 200 MHz, so 600 would have no margin |
| Reset | held until the MMCM is locked and stable; lost lock resets at once |
| Inputs | two flip-flops on every input; open-drain lines also need five equal samples, because an FPGA input has no hysteresis |
| Joybus wire | open drain with only the FPGAs' weak pull-ups is too slow for its 1 µs bits, so each side pushes the line up for 0.2 µs when it lets go |
| Outputs | high-impedance until the clock is locked and both boards have shaken hands |
| Watchdog | 5 ms without a good frame from the other board: all outputs off, and the demo starts again after the wiring check |
| Board link | one open-drain wire each way, frames with a CRC: demo number, state, step |
| Host | a small player sends what [host/jspe.py](../host/jspe.py) sends: the generator runs that file and records it |
| Memory | block RAM with the name and ports of the IHP macro, proven equal to IHP's model of it |
| Version | the build number is printed at start and with `v`; it is the commit of the build |

## Values and where they come from

| Part | Value | Source |
|---|---|---|
| ADAU1761 codec | I2C address 0x3B | Nexys Video manual and schematic |
| ADAU1761 codec | register numbers and settings of D6 and D8 | the Linux driver of the part and Digilent's example. The register pages of the datasheet were not available to us |
| ADT7420, emulated | address 0x4B, ID register 0x0B = 0xCB, 25.0 °C = 0x0C80 | datasheet |
| RTL8211E PHY | address 1; ID registers 0x001C and 0xC915 | Nexys Video manual; datasheet |
| SSD1306 display | set-up commands | Nexys Video manual, datasheet |
| SWD port | DPIDR 0x0C001001 | a made-up ID in Cleo's [swd_dp.s](../docs/spec/programs/swd_dp.s) |

## Files

| File | Contents |
|---|---|
| [steps.md](steps.md) | wiring, programming and running, step by step |
| [images/](images) | both boards from above with the pins of JA and JB, drawn for this guide; not to scale |
| [run.sh](run.sh) | lists cables and consoles, programs both boards, records captures, packs the results |
| [SHA256SUMS](SHA256SUMS) | checksums of the release files |
| [rtl/](rtl) | wrapper, player, recorder, board tops |
| [constr/](constr) | pins and timing; [Digilent's files](constr/digilent/README.md) as the reference |
| [vivado/build.tcl](vivado/build.tcl), [board.tcl](vivado/board.tcl) | build; program and capture |
| [tools/](tools) | demo scripts, ROM generator, pin check, capture check, log cleaner |
| [sim/](sim) | models of the primitives and the on-board parts, testbenches, runner |
| [formal/](formal) | proof that the memory stand-in equals IHP's model |

## Checks without a board

Needs `iverilog`, `verilator`, Python and, for the proof, SymbiYosys. The [fpga workflow](../.github/workflows/fpga.yaml) runs the same on every push that touches these files.

```sh
make fpga-check
make fpga-sim J=8
```

| Check | What |
|---|---|
| Pins | every pin and I/O standard equals Digilent's master file |
| Lint | `verilator -Wall` on both tops |
| Proof | memory stand-in against IHP's model, with a planted error that must be found |
| Wrapper alone | 26 checks: reset, lock, clock switch, handshake, watchdog, outputs |
| Both boards | every demo, with and without keyboard and card; open and swapped wires; switch change, reset and pulled wires in the middle of a demo; wires that rise in 1 µs with spikes |
| Scripts | `run.sh` and `board.tcl` against a stand-in for Vivado: busy cable, a board that fails, a damaged file, nothing overwritten |
| Replay | the captures of these simulations through `check_ila.py`, and planted errors that it must find |

## Build

Vivado 2023.2, about 15 minutes for both boards. The number is the first 7 hex digits of the commit.

```sh
make fpga-build ID=0000000
```

Bitstreams of the [release](https://github.com/NotCleo/JS-PE/releases/tag/fpga-prototype-v1). The commit they were built from is in the release notes, the reports are in `vivado_logs.tgz`.

| | Arty A7-100T | Nexys Video |
|---|---|---|
| Part | xc7a100ticsg324-1L | xc7a200tsbg484-1 |
| LUT | 7 825 of 63 400 (12.3 %) | 8 043 of 133 800 (6.0 %) |
| Flip-flops | 5 856 of 126 800 (4.6 %) | 5 970 of 269 200 (2.2 %) |
| Block RAM, 36 kbit | 83.5 of 135 (61.9 %) | 83.5 of 365 (22.9 %) |
| Worst setup slack | +0.897 ns | +0.920 ns |
| Worst hold slack | +0.020 ns | +0.040 ns |

Most of the block RAM is the ILA. The Nexys Video uses 46 of its 47 constrained pins: board B's console only sends, so nothing reads its serial input.

The ILA is AMD's core. It is generated during the build and is only inside the bitstreams, not in this repository.
