# Cleo on an FPGA (Digilent Arty A7-100T)

The chip's RTL from `src/`, unchanged, in a small wrapper. Purpose: run the real design at 50 MHz on a bench before silicon exists. How to use the board: [FPGA_MANUAL](../docs/FPGA_MANUAL.md).

## What the wrapper adds

| Part | File | Function |
|---|---|---|
| Clock | `rtl/fpga_clk.v` | 100 MHz in, MMCM, 50 MHz or 40 MHz (Ethernet), chosen by sw2 |
| Memory | `rtl/fpga_sram.v` | block RAM with the module name, ports and one-clock read of the IHP SRAM macro |
| Host player | `rtl/fpga_player.v` | plays a stored host byte stream (load, pads, RUN, data) into H_RX; 4 images |
| PC bridge | `rtl/fpga_uart.v` | USB-UART bytes through a FIFO into H_RX, held back while H_RDY is high, as the RP2350's CTS does |
| Run monitor | `rtl/fpga_runmon.v` | follows the H_RX bytes to show on an LED which engines were started |
| Top | `rtl/fpga_top.v` | reset, buttons, switches, LEDs, Pmods, logic-analyzer header |

## Choices

| Choice | Reason |
|---|---|
| `src/` is read, never copied or edited | it is frozen; the FPGA must run the same RTL as the chip |
| The player's streams are recorded from `host/jspe.py` `Link.load()` | the same bytes the RP2350 would send, including the read-back requests |
| sw3 picks ROM or PC mode, sw1-0 the image, btn0 starts it | no PC software needed for the four demos |
| In ROM mode the USB-UART is wired to the echo program's pins | the echo demo needs only a serial terminal |
| H_RDY hold-back gives up after 50 ms per byte | a blocked stream can still be stopped from the PC |
| JD carries the pins of the chosen image | the logic analyzer is wired once |
| 40 MHz is for PC mode only | the stored images are built for 50 MHz |

## Image store (`rom/images.mem`)

4 x 1024 words of 9 bits, written by `tools/make_rom.py`. Bit 8 = 0: send the byte. Bit 8 = 1: 0 to 252 = wait that many ms after the last byte has left, 253 = end, 254 = loop start, 255 = go to the loop start.

## Commands

| Command | Does |
|---|---|
| `make -C fpga rom` | assemble the images, write `rom/images.mem` |
| `make -C fpga sim` | wrapper simulation (cocotb, Icarus) |
| `make -C fpga netsim` | simulate the synthesized netlist running image 0 (Vivado) |
| `python3 fpga/tools/expected.py` | pictures and decoder output for the manual (sigrok-cli) |
| `python3 fpga/tools/cleo_pc.py` | PC mode: load and drive programs |
| `make -C fpga bit` | Vivado batch build: reports in `fpga/build/`, bitstreams in `fpga/handover/` |
