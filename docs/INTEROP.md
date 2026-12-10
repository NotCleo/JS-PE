# Interoperability with off-the-shelf software

The other protocol tests check Cleo against models written in this repository. Here the other end is software nobody here wrote.

## OpenOCD (JTAG and SWD)

Design:

- OpenOCD's `remote_bitbang` adapter sends one character per pin change over TCP. `test/interop_openocd.py` is a cocotb test that serves that socket and drives the pads of the RTL simulation; the ISS runs beside the RTL and every output is compared every clock.
- The bridge holds each TCK / SWCLK level for 40 clk (625 kHz at 50 MHz). The programs' limits are 1.39 MHz (`jtag_tap.s`) and 781 kHz (`swd_dp.s`).
- JTAG: `jtag_tap.s` has no memory of its own to offer, so a build option `MEM=1` adds two instructions over a 16-bit data register: `MADR` (0x2: Update-DR sets the address, Capture-DR returns the word there) and `MDAT` (0x3: Update-DR writes the word at the address). The memory is Cleo's own SRAM, so the test also reads it back over the host link. `MEM=0`, the default, assembles to the same image as before.
- SWD: `swd_dp.s` forwards AP accesses to the host, and the test plays the host with `host/debug.py` `DpBox` plus a small MEM-AP (CSW, TAR, DRW), so OpenOCD's own `mem_ap` target does the memory reads and writes. The memory is the host's. While the host is busy the DP answers WAIT; OpenOCD turns on ADIv5 overrun detection, so it clocks a data phase after the WAIT, clears the sticky overrun flag through ABORT and retries, and the DP follows that (D527).

Run: `make interop` (needs OpenOCD with `remote_bitbang` SWD support; the OSS CAD Suite's is used when present). CI runs it in the `interop` workflow.

What OpenOCD 0.12.0+dev did on the RTL simulation:

| Link | OpenOCD side | Checked |
|---|---|---|
| JTAG | `jtag newtap` + `init`, `irscan`, `drscan` | its chain scan finds IDCODE 0x1C1E0001; IDCODE, user register and BYPASS scans; two words written over JTAG and read back, a third written by the host link read over JTAG; the same words read over the host link |
| SWD | `swd newdap`, `dap create`, `target create ... mem_ap`, `mww`, `write_memory`, `read_memory` | DPIDR 0x0C001001; AP IDR; four preset words read, five written and read back; SWDIO never driven from both ends |
| SWD, slow host | the same session, the host answering each AP request 40 000 clk (0.8 ms at 50 MHz) late | OpenOCD gets WAIT replies, retries, and reads and writes the same words |

Limits:

- WAIT handling needs `swd_dp.s` built with overrun detection (`ORUN=1`, the default). Two multidrop DPs fit one memory image only with `ORUN=0`, and then a WAIT breaks an OpenOCD session.
- Simulation only: OpenOCD has not been run against a chip or an RP2350.
- OpenOCD's TCK / SWCLK speed setting does nothing through `remote_bitbang`; the bridge fixes it at 625 kHz.

## USB/IP (USB low speed)

`scripts/usbip_cleo.py` is a USB/IP server. Behind it `usb_ls.s` (the 48 MHz build) runs in the simulator; every request Linux sends becomes packets on D+/D−, put there by the host model in `sw/tests/usb_host.py`. The RP2350's part (descriptors, filling the IN buffer over the host link) is the model in the same file. So the descriptors Linux reads are the RP2350 model's, and Cleo does the packet layer: SYNC, PID, CRC, handshakes, NAK until the buffer is armed.

| Simulator | Other end | Result |
|---|---|---|
| ISS | Linux 7.0 kernel (`vhci-hcd`, `usbip attach`) and `lsusb -v` ([CI run 48482964318](https://github.com/NotCleo/JS-PE/actions/runs/48482964318)) | "new low-speed USB device", idVendor 1209, idProduct 0001, configured; `lsusb` lists the device, configuration, HID boot-keyboard interface, endpoint 0x81 and the 63-byte report descriptor; detached cleanly |
| ISS | `usbip list`, and a client sending the kernel's requests (`make interop-usbip`) | every descriptor byte compared; STALL for the missing string descriptor; interrupt IN held while the device NAKs, then unlinked; key reports in order |
| RTL, equal to the ISS every clock | `usbip list` where installed, and the same client (`make interop-usbip-rtl`) | the same enumeration, every descriptor byte compared |

Limits:

- The kernel gives a control request 5 s, and in that CI run the slowest (the report descriptor) took 4.9 s. That time is the simulator computing the transfer, not the design: the chip answers a packet within a few bit times (microseconds, [usb_ls_design.md](spec/programs/usb_ls_design.md) §4; not measured on silicon). A slower machine can miss the limit. Whether the kernel's HID driver finished binding an input device was not checked.
- The kernel attach was run with the ISS only: the RTL simulation is too slow for the 5 s.
- The server does the bus reset and SET_ADDRESS itself: a USB/IP server never receives the attaching kernel's SET_ADDRESS.
- A control request with an OUT data stage (a keyboard's LED report) is not carried to the wire; the firmware takes none, and the answer is STALL.
- The chip's clock runs only while a request is in progress, so there are no keep-alives or suspend between requests.

On a Linux machine (a fast one, see above):

```
.venv/bin/python scripts/usbip_cleo.py                # terminal 1; --keys types "abcde" into the attaching machine
sudo modprobe vhci-hcd                                # terminal 2
sudo usbip attach -r 127.0.0.1 -b 1-1
lsusb -v -d 1209:0001
sudo usbip detach -p 0
```
