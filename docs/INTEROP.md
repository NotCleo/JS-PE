# Interoperability with off-the-shelf software

The other protocol tests check Cleo against models written in this repository. Here the other end is software nobody here wrote.

## OpenOCD (JTAG and SWD)

Design:

- OpenOCD's `remote_bitbang` adapter sends one character per pin change over TCP. `test/interop_openocd.py` is a cocotb test that serves that socket and drives the pads of the RTL simulation; the ISS runs beside the RTL and every output is compared every clock.
- The bridge holds each TCK / SWCLK level for 40 clk (625 kHz at 50 MHz). The programs' limits are 1.39 MHz (`jtag_tap.s`) and 781 kHz (`swd_dp.s`).
- JTAG: `jtag_tap.s` has no memory of its own to offer, so a build option `MEM=1` adds two instructions over a 16-bit data register: `MADR` (0x2: Update-DR sets the address, Capture-DR returns the word there) and `MDAT` (0x3: Update-DR writes the word at the address). The memory is Cleo's own SRAM, so the test also reads it back over the host link. `MEM=0`, the default, assembles to the same image as before.
- SWD: `swd_dp.s` is unchanged. It forwards AP accesses to the host, and the test plays the host with `host/debug.py` `DpBox` plus a small MEM-AP (CSW, TAR, DRW), so OpenOCD's own `mem_ap` target does the memory reads and writes. The memory is the host's.

Run: `make interop` (needs OpenOCD with `remote_bitbang` SWD support; the OSS CAD Suite's is used when present). CI runs it in the `interop` workflow.

What OpenOCD 0.12.0+dev did on the RTL simulation:

| Link | OpenOCD side | Checked |
|---|---|---|
| JTAG | `jtag newtap` + `init`, `irscan`, `drscan` | its chain scan finds IDCODE 0x1C1E0001; IDCODE, user register and BYPASS scans; two words written over JTAG and read back, a third written by the host link read over JTAG; the same words read over the host link |
| SWD | `swd newdap`, `dap create`, `target create ... mem_ap`, `mww`, `write_memory`, `read_memory` | DPIDR 0x0C001001; AP IDR; four preset words read, five written and read back; SWDIO never driven from both ends |

Limits:

- **A WAIT reply breaks an OpenOCD session.** The test answers each AP request before SWCLK moves again, so OpenOCD never sees WAIT. With the host's answer delayed, OpenOCD reconnected and then failed with `Failed to read memory`. A likely reason, not verified on the wire: OpenOCD turns overrun detection on, so it expects a data phase after WAIT, and `swd_dp.s` does not clock one. On hardware the host must answer within the idle cycles OpenOCD inserts after an AP access.
- Simulation only: OpenOCD has not been run against a chip or an RP2350.
- OpenOCD's TCK / SWCLK speed setting does nothing through `remote_bitbang`; the bridge fixes it at 625 kHz.
