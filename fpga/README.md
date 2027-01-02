# Two Cleos on one FPGA board: a functional prototype, not the chip

[Root README](../README.md) · [Steps at the board](steps.md) · [Design note](../docs/spec/fpga_one_board_design.md) · [Verification](../docs/10_verification.md) · [Limits](../docs/12_limits.md)

- One Digilent Nexys Video runs Cleo's own RTL twice. The two Cleos talk to each other and to the real parts of the board, and each side checks the other.
- **It shows function, not silicon.** Speed, power, pads and analog behaviour of the chip are those of the IHP process and cannot be seen here. Cleo runs at 50 MHz, as planned for the chip.
- [src/](../src), the assembler, the simulator and the protocol programs are used as they are. Only the memory macro has a stand-in.
- Status: run twice on a board. The first run found two demo failures in our test set-up around Cleo; the second, with the released build, had none: [results on the board](#results-on-the-board).
- The version for two boards, an Arty A7-100T and a Nexys Video with wires between them, is at the tag [fpga-two-boards-final](https://github.com/NotCleo/JS-PE/tree/fpga-two-boards-final/fpga).

## What each demo proves

D0 runs by itself after programming. The script starts all of them over JTAG, also from far away: nobody has to be at the board, and its switches and buttons are ignored meanwhile. By hand, SW3 to SW0 and BTNC start one.

| Switches | Demo | What it proves | What it does not |
|---|---|---|---|
| 0000 | D0 self-test | wires, both clocks at 50 and 48 MHz, both chip IDs, codec and Ethernet chip answer | signal quality |
| 0001 | D1 UART | typed text goes through two Cleos and back at 1 Mbaud, with different clocks | other bit rates |
| 0010 | D2 SWD | Cleo A as probe reads the ID and a memory word of a debug port played by Cleo B | a real microcontroller |
| 0011 | D3 hot swap | programs are loaded, started, stopped and replaced while others run: [the scenario](../docs/08_demo_hotswap.md) | the comparison with a run alone, which is simulation |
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

## Results on the board

Two runs on a Nexys Video on 2 January 2027, started over SSH with nobody at the board. No USB keyboard and no microSD card were plugged in. This is the function of the RTL in an FPGA, not a result of the chip.

<!-- fpga-runs:begin -->

|  | Run 1, [rc2](https://github.com/NotCleo/JS-PE/releases/tag/fpga-nexys-v1-rc2) | Run 2, [rc3](https://github.com/NotCleo/JS-PE/releases/tag/fpga-nexys-v1-rc3) = [v1](https://github.com/NotCleo/JS-PE/releases/tag/fpga-nexys-v1) |
|---|---|---|
| What ran | the automatic self-test, each demo once | the automatic self-test, each demo once, D8 once<br>more, all demos in a row three times, D3 for 60 s<br>(442 rounds) |
| Lines of the table | 9 PASS, 2 FAIL, 1 SKIP; the automatic<br>self-test, not in the table, failed | 47 PASS, 0 FAIL, 8 SKIP |
| Recordings replayed | 19, 7 073 253 clocks, 0 mismatches | 23, 11 284 109 clocks, 0 mismatches |

| Demo | Run 1 | Recorded: Cleo A; Cleo B | Run 2, once; three times<br>in a row | Recorded: Cleo A; Cleo B |
|---|---|---|---|---|
| D0, automatic | FAIL | - | PASS | whole; whole |
| D0 | PASS | whole; whole | PASS; PASS PASS PASS | whole; whole |
| D1 | PASS | whole; whole | PASS; PASS PASS PASS | whole; whole |
| D2 | PASS | whole; whole | PASS; PASS PASS PASS | whole; whole |
| D3 | FAIL | first 33.7 ms; first 20.0 ms | PASS; PASS PASS PASS | whole; whole |
| D4 | PASS | not used; whole | PASS; PASS PASS PASS | not used; whole |
| D5 | PASS | whole; whole | PASS; PASS PASS PASS | whole; whole |
| D6 | PASS | whole; whole | PASS; PASS PASS PASS | whole; whole |
| D7 | PASS | whole; whole | PASS; PASS PASS PASS | whole; whole |
| D8 | PASS | not used; first 14.5 ms | PASS; PASS PASS PASS | not used; first 20.9 ms and<br>13.1 ms from 204.5 ms on |
| D9 | FAIL | not used; whole | SKIP; SKIP SKIP SKIP | not used; whole |
| D10 | PASS | not used; whole | PASS; PASS PASS PASS | not used; whole |
| D11 | SKIP | not used; whole | SKIP; SKIP SKIP SKIP | not used; whole |
| D12 | - | - | PASS; PASS PASS PASS | first 33.9 ms; first 46.4 ms |

<!-- fpga-runs:end -->

- "Recorded" is the part of a demo that was replayed in the simulator. The second part of D8, in the middle of its tone, was decoded and compared with the tone.
- The CSV and VCD files, all texts and the logs: release [fpga-nexys-results](https://github.com/NotCleo/JS-PE/releases/tag/fpga-nexys-results). Their checksums, both tables and both replay reports: [board_runs/](board_runs).

The failures of run 1 came from our test set-up, not from Cleo's RTL. The RTL is the same in both runs; with the hosts corrected, run 2 passed. The recordings of run 1 equal the simulator too, as far as they reach.

| Failed in run 1 | Cause | Changed in rc3 (D660) | Run 2 |
|---|---|---|---|
| D3 | the FPGA's host of Cleo A did not empty the<br>receive queue of engine 1 during the text<br>of 1000 words, and it overflowed. The<br>simulation used 3 words and did not see it | the host empties the queue<br>while it talks; the<br>simulation runs the texts of<br>the board; D12 keeps the 1000<br>words | D3 and D12 PASS |
| D9 | the board's USB converter takes a command<br>also without a keyboard; the demo called<br>the silence after it an error | silence is SKIP; only a wrong<br>answer is FAIL | SKIP |
| automatic self-test | the Ethernet chip was read about 10 ms<br>after its reset, its datasheet asks for<br>30 ms. Started again by the script, the<br>test passed | 40 ms, and more than one try | PASS |

What the two runs do not show:

- The 60 s of hot swap are separate starts of a demo of about 27 ms, together about 12 s of activity.
- The recordings of D12 hold every swap but end before its text does. All demos in a row and the 60 s have results, no recordings.
- Nobody saw the display or heard the tone: it was a remote run. The keyboard and the microSD card are untested.
- D10 reads only the ID of the Ethernet chip. No network traffic was sent.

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
| [board_runs/](board_runs) | the two runs on a board: tables, replay reports, checksums of the recordings |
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

AMD's IPs have simple models here. That the JTAG console and the ILAs work on hardware is shown by the [runs on the board](#results-on-the-board).

## Build

Vivado 2023.2. The number is the first 7 hex digits of the commit.

```sh
make fpga-build ID=0000000
```

The released build, xc7a200tsbg484-1, both Cleos with hosts, console and ILAs:

| Item | Result |
|---|---|
| LUT | 18 652 of 133 800 (13.9 %) |
| Flip-flops | 15 963 of 269 200 (5.9 %) |
| Block RAM, 36 kbit | 263 of 365 (72.1 %), most of it the ILAs |
| Worst setup slack | +1.191 ns |
| Worst hold slack | +0.036 ns |

The reports are in the project archive of the [release](https://github.com/NotCleo/JS-PE/releases), folder `reports`.

AMD's IPs (ILA, JTAG-to-AXI, block-RAM controller, Clocking Wizard) are generated during the build. They are inside the bitstream, not in this repository nor in the project archive: AMD's licence does not allow passing them on.
