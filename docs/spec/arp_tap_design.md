# Linux ARP and ping over a TAP device against the RTL simulation (design note, D451, D644)

Goal: Linux resolves Cleo's IPv4 address and its neighbour table shows Cleo's MAC, with every bit on the wire going through the RTL of the RX block (eth_rx.md) and eth_tx.s.

## Loop
1. Linux (tap0, 198.18.7.1/24; IPv6 off on tap0) sends an ARP request for 198.18.7.2: the kernel's own neighbour resolution (triggered by a UDP datagram) and iputils `arping`.
2. `test/interop_arp_rtl.py` (cocotb, RTL == ISS every clock, clk 40 MHz) reads the frame from /dev/net/tun, adds the FCS and plays it as a Manchester waveform on RXD (`uio_in[2]`) with the RX kit's `Line` (sw/tests/eth_rx_stim.py).
3. The RX block writes the frame into the ring of the image (eth_tx.s at 40 MHz + rx_ring.inc, FBUF below RX_B).
4. Host model = host/eth.py over the UART host link of the bench (LINK = 2, 4 clk per bit): `erx_recv` reads the slot, new `arp_answer(frame, mac, ip)` builds the reply, new `etx_send(chip, fbuf, frame, ...)` writes preamble + frame + FCS (`mii_frame`) and arms the feeder.
5. eth_tx.s drives TXP/TXN; the bridge decodes the pad trace with sw/tests/eth_line.py, checks the FCS and writes the frame without FCS to tap0.
6. Pass: `ip neigh` shows 198.18.7.2 with Cleo's MAC (02:c1:e0:00:00:02), and `arping` prints a reply from that MAC.
7. Then `ping` (D644): `net_answer` passes ARP to `arp_answer` and echo requests to `icmp_answer`. Pass: `ping -c 3` and `ping -c 1 -s 80` receive every reply.

## Timing

- Clock runs only while a frame is played, received, answered and sent; between frames the simulation waits on tap0 (no NLPs).
- One exchange is ~15 k clk (measured 14 758–15 387); the RTL + ISS bench runs ~3–4 k clk/s, so a reply takes 3.6–6.0 s (docs/10_verification.md). Linux's default ARP gives up after 3 probes 1 s apart.
- So the CI job raises the kernel's own retry timer on tap0 (`net.ipv4.neigh.tap0.retrans_time_ms`) and gives `arping` a long deadline; the kernel and arping stay unmodified. The measured time per exchange is logged and recorded in docs/10_verification.md.

## Modes
- `CLEO_TAP=<dev>` (CI, needs a TAP device owned by the runner user: `ip tuntap add ... user`, sudo): Linux end as above.
- unset (local, no sudo): a test client puts the same ARP request on the bridge and checks the reply bytes.

## Limits
Frames > 126 bytes are truncated by the 2 x 64-word ring (TRUNC; the host drops them). So a ping carries at most 80 data bytes. Frames that are neither an ARP request nor an echo request for Cleo's address, or whose checksum is wrong, are received and ignored. Simulation only.
