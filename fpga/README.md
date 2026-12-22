# Cleo on an FPGA (Digilent Arty A7-100T or Arty S7-25)

[Root README](../README.md) · [handover/](handover/README.md) (ready bitstreams) · [FPGA_MANUAL](../docs/FPGA_MANUAL.md)

The chip's RTL from `src/`, unchanged, in a small wrapper. Purpose: run the real design at 50 MHz on a bench before silicon exists. How to use a board: [FPGA_MANUAL](../docs/FPGA_MANUAL.md).

Board status: the S7-25 bitstream ran on one Arty S7-25 board (a team member's report of 18 Dec, [Tested on a board](../docs/FPGA_MANUAL_ARTY_S7.md#tested-on-a-board-arty-s7-25); no captures in the repo). The A7-100T bitstream has not run on a board.

## What the wrapper adds

| Part | File | Function |
|---|---|---|
| Clock | `rtl/fpga_clk.v` | 100 MHz in, MMCM, 50 MHz or 40 MHz (Ethernet), chosen by sw2 |
| Memory | `rtl/fpga_sram.v` | block RAM with the module name, ports and one-clock read of the IHP SRAM macro |
| Host player | `rtl/fpga_player.v` | plays a stored host byte stream (load, pads, RUN, data) into H_RX; 4 images |
| PC bridge | `rtl/fpga_uart.v` | USB-UART bytes through a FIFO into H_RX, held back while H_RDY is high, as the RP2350's CTS does |
| Run monitor | `rtl/fpga_runmon.v` | follows the H_RX bytes to show on an LED which engines were started |
| Top | `rtl/fpga_top.v` | reset, buttons, switches, LEDs, Pmods, logic-analyzer header |

Other files: [constraints/](constraints) (`common.xdc` plus one pin file per board), [programs/uart_echo.s](programs/uart_echo.s) (image 0), [tools/make_rom.py](tools/make_rom.py) (writes `rom/images.mem`), [sim/](sim) (wrapper tests `test_fpga.py`, PC tool tests `test_pc_tool.py`, netlist bench `net_tb.v`), and the Vivado scripts `build.tcl`, `netsim.tcl`, `make_project.tcl`, `files.tcl`.

## Choices

| Choice | Reason |
|---|---|
| `src/` is read, never copied or edited | it is frozen; the FPGA must run the same RTL as the chip |
| The player's streams are recorded from `host/jspe.py` `Link.load()` | the same bytes the RP2350 would send, including the read-back requests |
| sw3 picks ROM or PC mode, sw1-0 the image, btn0 starts it | no PC software needed for the four demos |
| In ROM mode with image 0 the USB-UART is wired to the echo program's pins | the first test needs only the USB cable and a serial terminal (115200, 8N1) |
| H_RDY hold-back gives up after 50 ms per byte | a blocked stream can still be stopped from the PC |
| JD carries the pins of the chosen image | the logic analyzer is wired once |
| One top module for both boards, one pin file per board (`constraints/<board>.xdc`), the rest in `constraints/common.xdc` | both boards have the same clock, switches, buttons, LEDs, Pmods and USB-UART |
| 40 MHz is for PC mode only | the stored images are built for 50 MHz |

## Image store (`rom/images.mem`)

4 x 1024 words of 9 bits, written by `tools/make_rom.py`. Bit 8 = 0: send the byte. Bit 8 = 1: 0 to 252 = wait that many ms after the last byte has left, 253 = end, 254 = loop start, 255 = go to the loop start.

## Commands

| Command | Does |
|---|---|
| `make -C fpga rom` | assemble the images, write `rom/images.mem` |
| `make -C fpga sim` | wrapper simulation (cocotb, Icarus) |
| `python3 -m pytest -q fpga/sim/test_pc_tool.py` | `cleo_pc.py` against the simulator (about 10 s) |
| `make -C fpga netsim BOARD=<board>` | simulate the synthesized netlist running image 0 (Vivado) |
| `python3 fpga/tools/expected.py` | pictures and decoder output for the manual (sigrok-cli) |
| `python3 fpga/tools/cleo_pc.py` | PC mode: load and drive programs, show the engines' status, stop them |
| `make -C fpga bit BOARD=<board>` | Vivado batch build: reports in `fpga/build/<board>/`; `.bit`, `.bin`, `SHA256SUMS`, `utilization.txt` and `timing_summary.txt` in `fpga/handover/<board>/` |
| `make -C fpga project BOARD=<board>` | Vivado project for the GUI: `fpga/vivado/<board>/cleo_<board>.xpr`, not in git |

`BOARD` is `arty_a7_100` (default) or `arty_s7_25`. Vivado needs the device support of that FPGA family: "Artix-7" for the A7, "Spartan-7" for the S7. Add it with the Vivado installer, "Add Design Tools or Devices".
