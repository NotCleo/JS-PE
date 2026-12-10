# Interoperability with off-the-shelf software

The other protocol tests check Cleo against models written in this repository. Here the other end is software nobody here wrote.

## OpenOCD (JTAG and SWD)

Design:

- OpenOCD's `remote_bitbang` adapter sends one character per pin change over TCP. `test/interop_openocd.py` is a cocotb test that serves that socket and drives the pads of the RTL simulation; the ISS runs beside the RTL and every output is compared every clock.
- The bridge holds each TCK / SWCLK level for 40 clk (625 kHz at 50 MHz). The programs' limits are 1.39 MHz (`jtag_tap.s`) and 781 kHz (`swd_dp.s`).
- JTAG: `jtag_tap.s` has no memory of its own to offer, so a build option `MEM=1` adds two instructions over a 16-bit data register: `MADR` (0x2: Update-DR sets the address, Capture-DR returns the word there) and `MDAT` (0x3: Update-DR writes the word at the address). The memory is Cleo's own SRAM, so the test also reads it back over the host link. `MEM=0`, the default, assembles to the same image as before.
- SWD: `swd_dp.s` is unchanged. It forwards AP accesses to the host, and the test plays the host with `host/debug.py` `DpBox` plus a small MEM-AP (CSW, TAR, DRW), so OpenOCD's own `mem_ap` target does the memory reads and writes. The memory is the host's.
