# Two Cleos on one FPGA board: a functional prototype, not the chip

[Root README](../README.md) · [Steps at the board](steps.md) · [Design note](../docs/spec/fpga_one_board_design.md) · [Verification](../docs/08_verification.md) · [Limits](../docs/17_limits.md)

- One Digilent Nexys Video runs Cleo's own RTL twice. The two Cleos talk to each other and to the real parts of the board, and each side checks the other.
- **It shows function, not silicon.** Speed, power, pads and analog behaviour of the chip are those of the IHP process and cannot be seen here. Cleo runs at 50 MHz, as planned for the chip.
- [src/](../src), the assembler, the simulator and the protocol programs are used as they are. Only the memory macro has a stand-in.
- Status: built in Vivado with timing met, and every demo passes in simulation. This page holds no result from a board; such results come back by [steps.md](steps.md).
- The version for two boards, an Arty A7-100T and a Nexys Video with wires between them, is at the tag [fpga-two-boards-final](https://github.com/NotCleo/JS-PE/tree/fpga-two-boards-final/fpga).

## What each demo proves

D0 runs by itself after programming. The script starts all of them over JTAG, also from far away: nobody has to be at the board, and its switches and buttons are ignored meanwhile. By hand, SW3 to SW0 and BTNC start one.

| Switches | Demo | What it proves | What it does not |
|---|---|---|---|
| 0000 | D0 self-test | wires, both clocks at 50 and 48 MHz, both chip IDs, codec and Ethernet chip answer | signal quality |
| 0001 | D1 UART | typed text goes through two Cleos and back at 1 Mbaud, with different clocks | other bit rates |
| 0010 | D2 SWD | Cleo A as probe reads the ID and a memory word of a debug port played by Cleo B | a real microcontroller |
| 0011 | D3 hot swap | programs are loaded, started, stopped and replaced while others run: [the scenario](../docs/11_demo_hotswap.md) | the comparison with a run alone, which is simulation |
| 0100 | D4 SPI display | a **real** SSD1306 display shows text sent by Cleo | reading over SPI |
| 0101 | D5 all engines | I2C, SPI and UART both ways in one Cleo at the same time, in both Cleos | full bus load |
| 0110 | D6 I2C, real and emulated | one reader program reads a **real** part, the ADAU1761 codec, then Cleo A as an ADT7420 temperature sensor | that a real ADT7420 is equal in every detail |
| 0111 | D7 I2C faults | the same reader against a NACK, a missing target, a short and an endless clock stretch, and a stuck data line | other faults |
| 1000 | D8 audio | Cleo sets up the **real** codec over I2C and plays a tone over I2S, then passes line-in to the headphones | sound quality; the board cannot tell whether somebody listens |
| 1001 | D9 keyboard | Cleo as PS/2 host reads a **real** USB keyboard behind the board's converter. The converter takes commands also when nothing is plugged in, so only an answer counts: none gives SKIP | a PS/2 keyboard on its own plug |
| 1010 | D10 MDIO | Cleo reads the ID registers of the **real** Ethernet PHY | network traffic |
| 1011 | D11 microSD | Cleo reads block 0 of a **real** card. No card: SKIP | writing |
| 1100 | D12 long hot swap | D3 with 1000 words of text at its end, while I2C and Joybus go on | |
| 1111 | D15 all | D0 to D12 one after the other and a table of results | |

Left out: USB low speed and 10BASE-T. The first needs resistors outside the FPGA; in the second Cleo samples on both clock edges, which an ILA capture cannot replay.

## How a result is checked

1. **At once, by the partner.** Every reply of the other Cleo or of the real part is compared in the FPGA. A demo says PASS only if both sides agree. A wrong value gives FAIL with what was expected and what came.
2. **Afterwards, by the simulator.** One ILA per Cleo stores its 8 + 8 inputs and 24 outputs at every change, up to 32,768 samples of Cleo A and 65,536 of Cleo B from the start of a demo. [check_ila.py](tools/check_ila.py) feeds the recorded inputs to the [reference simulator](../sw/jspe_iss.py) and compares all 24 outputs in every clock. The tool prints how much of a demo it covered. In the middle of D8's tone Cleo's state is not known, so there it decodes the I2S frames and compares them with the tone.

## The design

A block design, `cleo_nexys`, made by [create_project.tcl](vivado/create_project.tcl).

| Item | How |
|---|---|
| Cleo A and B | `tt_um_notcleo_jspe` twice |
| Clocks | B 50.000 and 48.000 MHz, A 49.902 and 48.026 MHz, from two MMCMs; the codec's 12.5 MHz; a steady 50 MHz for console and debug |
| Wires between A and B | ten, inside the FPGA, with the behaviour of pull-ups, and a detector for two drivers at the same time |
| Hosts | a small player per Cleo sends what [host/jspe.py](../host/jspe.py) sends: the generator runs that file and records it |
| Link between the hosts | frames with a CRC: demo number, state, step. 5 ms without a good frame: all outputs off |
| Inputs | two flip-flops on every input; open-drain lines also need five equal samples |
| Console | a 64 KB text buffer that the script reads over JTAG; the USB-UART J13 sends the same |
| Remote bit | the script sets it over JTAG: switches, BTNC and the USB-UART's input are ignored, and no demo waits for a person |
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
| [steps.md](steps.md) | the run step by step: over SSH, or at the board |
| [rtl/](rtl) | wrapper, player, console, recorder, parts of the board |
| [constr/](constr) | pins and timing; [Digilent's file](constr/digilent/README.md) as the reference |
| [vivado/create_project.tcl](vivado/create_project.tcl), [build.tcl](vivado/build.tcl) | the project and its block design; synthesis, implementation, reports |
| [vivado/run.tcl](vivado/run.tcl), [README.txt](vivado/README.txt) | programs the board, runs all demos, saves and packs the captures, over SSH or in Vivado's window; console commands. The page that goes with it |
| [tools/](tools) | demo scripts, ROM generator, pin check, capture check, log cleaner, release files |
| [sim/](sim) | Vivado's netlist of the block design, models of AMD's IPs and of the parts of the board, testbench, runner |
| [formal/](formal) | proof that the memory stand-in equals IHP's model |

## Checks without a board

Needs `verilator`, `tclsh`, Python and, for the proof, SymbiYosys. The [fpga workflow](../.github/workflows/fpga.yaml) runs the same on every push that touches these files.

```sh
make fpga-check
make fpga-tools
make fpga-sim J=8
```

| Check | What |
|---|---|
| Pins | every pin and I/O standard equals Digilent's master file |
| Lint | `verilator -Wall` on the whole block design |
| Proof | memory stand-in against IHP's model, with a planted error that must be found |
| Same as the board | the simulation uses the board's ROMs, texts, counts and host times: [test_same.py](sim/test_same.py) fails if they differ |
| Simulation | the whole block design: every demo, with and without keyboard and card; started over JTAG and by switches and BTNC; all demos as the script starts them, with captures, while switches, BTNC and USB-UART input change all the time; another demo, reset, a lost clock and a cut link in the middle of a demo |
| Replay | the captures of these simulations through `check_ila.py`, and planted errors that it must find |
| Scripts | `run.tcl` against a stand-in for Vivado: no cable, busy cable, no power, wrong board, two boards, no `hw_server`, no ILA, damaged file, a demo that fails or hangs, lost text, names in the results, a failure in the first run, in a row of demos or in the soak |

AMD's IPs have simple models here. That the JTAG console and the ILAs work on hardware is only shown by a run on the board.

## Build

Vivado 2023.2. The number is the first 7 hex digits of the commit.

```sh
make fpga-build ID=0000000
```

The released build, xc7a200tsbg484-1, both Cleos with hosts, console and ILAs:

| Item | Result |
|---|---|
| LUT | 18 393 of 134 600 (13.7 %) |
| Flip-flops | 15 818 of 269 200 (5.9 %) |
| Block RAM, 36 kbit | 188 of 365 (51.5 %), most of it the ILAs |
| Worst setup slack | +0.342 ns |
| Worst hold slack | +0.015 ns |

The reports are in the project archive of the [release](https://github.com/NotCleo/JS-PE/releases), folder `reports`.

AMD's IPs (ILA, JTAG-to-AXI, block-RAM controller, Clocking Wizard) are generated during the build. They are inside the bitstream, not in this repository nor in the project archive: AMD's licence does not allow passing them on.
