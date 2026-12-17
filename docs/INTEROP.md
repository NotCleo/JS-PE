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

- The kernel gives a control request 5 s, and in that CI run the slowest (the report descriptor) took 4.9 s. That time is the simulator computing the transfer, not the design: the chip answers a packet within a few bit times (microseconds, [usb_ls_design.md](spec/programs/usb_ls_design.md) §4; not measured on silicon). A slower machine can miss the limit: in [run 49590575074](https://github.com/NotCleo/JS-PE/actions/runs/49590575074/job/152706517661) the report descriptor took 6.6 s, so `lsusb` listed everything except that one. Whether the kernel's HID driver finished binding an input device was not checked.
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

## ARP over a TAP device (10BASE-T RX and TX)

`test/interop_arp_rtl.py` is a bridge between a Linux TAP device and the RTL simulation ([design note](spec/arp_tap_design.md), D451). Each frame Linux sends on tap0 is padded to 60 bytes, given its FCS and played as a Manchester waveform on RXD (the RX kit's line model, [eth_rx_kit.md](spec/eth_rx_kit.md)). The RX block puts it in the ring; the host model, host/eth.py over the UART host link (`erx_recv`, then `f12_layers.arp_answer`, then `etx_send`), answers an ARP request for 198.18.7.2 with MAC 02:c1:e0:00:00:02; eth_tx.s (40 MHz) sends the reply on TXP/TXN; the bridge decodes the pads, checks the FCS and writes the frame to tap0. The ISS runs beside the RTL and every output is compared every clock.

| Simulator | Other end | Result |
|---|---|---|
| RTL, equal to the ISS every clock | Linux 7.0 kernel (tap0 198.18.7.1/24, neighbour resolution started by a UDP datagram) and iputils `arping` 20240117 ([CI run 49995903953](https://github.com/NotCleo/JS-PE/actions/runs/49995903953/job/154110360056), host link 4 clk per bit) | `ip neigh`: `198.18.7.2 lladdr 02:c1:e0:00:00:02 REACHABLE` 6.1 s after the datagram; `arping`: "Unicast reply from 198.18.7.2 [02:C1:E0:00:00:02]", exit 0; the queued UDP datagram received and ignored; 2 replies, 15 387 and 14 758 clk each (385 / 369 µs at 40 MHz), 6.0 and 5.7 s of wall time |
| RTL, equal to the ISS every clock | a test client in the bridge (`make interop-arp-rtl` without `CLEO_TAP`) | a UDP frame for another MAC ignored; an ARP request answered, the reply byte-equal to `arp_answer`'s frame padded to 60 bytes, FCS good |

Limits:

- Linux's ARP gives up after 3 probes 1 s apart (`mcast_solicit` 3, `retrans_time_ms` 1000), and the RTL simulation needs 3.6–6.0 s per exchange (CI run above and [49502866094](https://github.com/NotCleo/JS-PE/actions/runs/49502866094), quoted for its timing only: the kernel part passed there, but `arping` quit before its reply and the job failed; 4.6 s on a laptop). So the CI job sets `net.ipv4.neigh.tap0.retrans_time_ms` = 120 000 on tap0; the kernel's code is unchanged. In simulated time an exchange is 369–385 µs at 40 MHz with the host link at 4 clk per bit (LINK = 2; request on the line, read-out, reply written and sent); the host's own time to build the reply is not counted, and nothing is measured on silicon.
- `arping` sends a request every second until the first reply; its requests queue in the bridge, the first is answered, and arping times the reply from its latest request (67 ms in that run), not from the one answered.
- The clock runs only while a frame is played, received, answered and sent: no link pulses between frames, so no link-integrity check by a PHY.
- The waits on the reply (done flag, line idle) are clock-level conditions of the bench; a real host would poll SIG over the link.
- Frames over 126 bytes are truncated by the default 2 x 64-word ring and dropped by the host; only ARP requests for 198.18.7.2 are answered.
- IPv6 is turned off on tap0 so that only IPv4 traffic reaches the bridge. Simulation only; no TAP run on a laptop (needs root).

On a Linux machine with root:

```
sudo ip tuntap add dev tap0 mode tap user "$(id -un)"
sudo sysctl -w net.ipv6.conf.tap0.disable_ipv6=1 net.ipv4.neigh.tap0.retrans_time_ms=120000
sudo ip addr add 198.18.7.1/24 dev tap0 && sudo ip link set tap0 up
sudo setcap cap_net_raw+ep "$(command -v arping)"
CLEO_TAP=tap0 make interop-arp-rtl            # kernel neighbour entry, then arping; log in test/last_interop.log
```
