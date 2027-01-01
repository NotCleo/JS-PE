# 10BASE-T RX block: spec (rtl-v2, 2026-12-08)

Supersedes the RX parts of eth_rtl_design.md sections 3 and 5 (TX stays on the feeder, section 10 there). Every new bit resets to 0; with ERXCFG `en` = 0 the chip is equivalent to tag rtl-freeze (D421).

## 1. Line and external parts

- RXD = `uio_in[2]`; TXP = `uio[0]`, TXN = `uio[1]` (eth_tx.s with the feeder, 2 clk per half-bit at 40 MHz). The chip does Manchester, framing and CRC only.
- The Pmod carries the analog part: RJ45 with integrated magnetics, the TX resistor network driving the pair from TXP/TXN, and an RX line receiver (comparator with hysteresis) whose 3.3 V output idles low (PINS 5).
- Full duplex, no collision handling, no link-pulse generation in hardware (NLPs from a program, lp_tx.s). Clock: the RX block assumes clk = 40 MHz (8 samples per bit); at other clocks it decodes nothing valid (no damage, it only writes inside its ring).

## 2. Blocks
| Module | Contents |
|---|---|
| jspe_eth_smp | 2 falling-edge flops + 1 rising-edge retiming flop on RXD: `s_neg` = RXD sampled half a clock before jspe_pins' `lvl_raw[10]` (`s_pos`), both valid in the same clock. The only falling-edge flops in the design (ARCH 2.10) |
| jspe_eth_crc | reflected CRC-32 (polynomial 0xEDB88320, preset all ones), one bit per step; good-frame residue 0xDEBB20E3 |
| jspe_eth_rx | source select (`loop`), edge detect, DPLL, squelch, SFD, packer, 2-word write buffer, slot ring, status, host registers' state |

`loop` = 1: both samples come from the TXP pad register (`uio_out[0]` & `uio_oe[0]`) instead of the pin: a TX program is received without a cable.

## 3. Decoder (two steps per clock, `s_neg` first)
Integer form of the reference decoder (sw/tests/eth_rx_model.py, gain ⅛). Units: 1/32 sample, T = one bit = 8 samples = 256.
| State | Per sample x (edge = x ≠ previous sample) |
|---|---|
| idle (`ph` invalid) | edge → `ph` = 16, run = 1, last = x |
| tracking: `ph` += 32, est = `ph` − 16 | edge and est ≥ 192: mid-bit edge, err = est − 256, `ph` ← `ph` − 256 − ((err + 4) >>> 3) (gain ⅛, rounded), bit = x |
| | edge and est < 192: bit-boundary edge; while hunting it restarts the hunt (`ph` = 16, run = 1, last = x); after carrier it is ignored |
| | no edge and est > 320: carrier lost → end of frame if in one, back to idle |

- Squelch: carrier comes on after 16 mid-bit edges in a row with alternating bits (run counts them; a repeated bit restarts run at 1, last = the bit).
- After carrier, bits are counted from the next mid-bit edge (the 16th squelch bit is not one of them): the first two consecutive 1s end the SFD; two consecutive 0s before that drop back to idle silently (an addition to the reference decoder).
- At most one mid-bit edge, SFD or end of frame occurs per clock (after a mid-bit edge `ph` ≤ 100). Bits after the SFD (FCS included) pack LSB first into bytes, two bytes (low first) into a word, and step the CRC. CRCOK is taken at the last complete byte.

## 4. Frame storage (ring in program memory, host leg of the arbiter)
Slot k = words RXB + k·SW … RXB + k·SW + SW − 1 (mod 512), k = 0 … NS − 1. Word 0 of a slot = status, words 1 … SW − 1 = data (2(SW − 1) bytes).
| Step | Access |
|---|---|
| SFD seen | read the status word of the next slot. Bit 15 = 1 (full): frame dropped, RXDROP + 1, no write |
| every 2 bytes | write one data word (one per 64 clk at line rate); data beyond 2(SW − 1) bytes are not written (TRUNC) |
| end of frame, ≥ 8 bits after the SFD | write the last odd byte (high byte 0), then the status word; set signal flag `rxg`; next slot (wraps after NS) |
| end, < 8 bits | nothing written, slot unchanged |

- Status word: [10:0] L = bytes after the SFD incl. FCS (saturates at 2047), [11] CRCOK, [12] ALIGN (bit count not a multiple of 8 and CRC bad), [13] TRUNC, [14] RUNT (L < 64), [15] = 1. Buffer and errors: completed data words, including the final odd-byte word, wait in a 2-word buffer;
- a word within the slot's 2(SW − 1) bytes completing while the buffer held 2 at the start of the clock sets RXUND (sticky) and ends the frame's data (TRUNC; L keeps counting), also for a frame whose status read later returns full.
- The status word is not buffered: it is formed from the frame registers when it is written. RXDROP counts every frame whose status read returns full (whatever its length). An SFD while the previous frame's writes are still pending is dropped (RXDROP + 1).
- At most one request in flight; it is held until granted or until `en` = 0. All requests, addresses and data are functions of registered state (no grant-to-request path).
- Host leg: link > RX > feeder (2 grant masks in front of jspe_arb's host client, arbiter unchanged). An RX request waits for engine slots it does not own, so under a busy map frames can end TRUNC + RXUND; never a write outside the ring.
- Flag: one clock after the status write is granted, `rxg` is set through jspe_sig's set-wins input: `sig ← sig_we ? wdata : ((sig | s) & ~c) | x` (an engine `sclr` or ERXCMD clear in the same clock does not lose it; a host SIG write replaces all flags).
- An engine binds source 16 + `rxg` (ISA 5); a watcher on its rise is the receive interrupt. The consumer scans the ring from its own slot pointer after each clear and frees a slot by writing 0 to its status word.
- Host rule for TRUNC (D449): the status word cannot tell an underrun from the slot end when L > 2(SW − 1), and RXUND does not say which frame underran.
- So a TRUNC frame's data are valid only if L > 2(SW − 1) and RXUND reads 0 after its status word was read (an underrun in that frame set RXUND before the status write); otherwise the host discards them (host/eth.py erx_recv returns no bytes).
- RXUND stays set until the host clears it at a quiet point (ERXCMD [1] or a new erx_cfg, which also clears RXDROP); until then every TRUNC frame is discarded.

## 5. Host registers (HOSTIF 5)
| Addr | Name | Acc | Fields (reset 0) |
|---|---|---|---|
| 0x20 | ERXCFG | RW | [0] `en`, [1] `loop`, [4:2] `rxg` flag index. `en` = 0 holds the block in its reset state: decoder idle, buffer empty, request dropped, slot pointer 0; RXDROP/RXUND kept. While `en` = 1 only writes with `en` = 0 are accepted |
| 0x21 | ERXB | RW | [8:0] RXB, first slot address |
| 0x22 | ERXS | RW | [8:0] SW slot words incl. status (3 … 511; less is refused), [11:9] NS − 1. Host rule: NS·SW ≤ 512 and the ring does not overlap code |
| 0x23 | ERXST | R | [7:0] RXDROP (saturating), [8] RXUND, [9] carrier, [10] in frame, [13:11] next slot |
| 0x24 | ERXCMD | W | [0] clear flag `rxg` (a clear input of jspe_sig), [1] clear RXDROP and RXUND (wins over an increment in the same clock). Ignored while `en` = 0 |

- Refused writes (error notice, HOSTIF 9; nothing changes): ERXB / ERXS while `en` = 1, ERXS with SW < 3, ERXCFG with `en` = 1 while `en` = 1. ERXS resets to 0: `en` = 1 before any ERXS write gives SW = 0, so frames end as status-only TRUNC frames at ERXB, a full status there dropping the next as usual (nothing else in memory is written; the formal proof covers it).
- Arming (HOSTIF 6): ERXB, ERXS from the image labels, zero the status word of every slot (WRMEM; memory is undefined after reset), then ERXCFG with `en`, then ERXCMD = 2 (RXDROP / RXUND of an earlier session cleared; ERXCMD is ignored while `en` = 0).
- A load image sends ERXCFG = 0 after its RST record, before memory is rewritten (as FEED = 0, D252).
- Read-out: status word, then min(L, 2(SW − 1)) bytes in RDMEM reads of at most 256 words, then the status word zeroed; a TRUNC frame with L ≤ 2(SW − 1) is an underrun and its data are not returned (written length unknown; D440).

## 6. Memory map (MEMMAP per-image region)
`ETH_RX` (rx_ring.inc, `.reserve`): defaults NS 2, SW 64, TOP = MEM_DATA → words 294 … 421, frames ≤ 126 bytes (ARP, ping with 56 data bytes).

## 7. Verification

- Measured line tolerance (ISS = RTL, sw/tests/test_eth_rx_iss.py): peak edge displacement (DCD / 2 + jitter) up to 12 ns at ±100 ppm (13 ns fails); ±2000 ppm with 8 ns jitter.
- ISS `EthRx` (sw/jspe_iss.py) stepped after the link, before the feeder; `Chip.step(ui, uio, uio_neg=None)`, None = the rising-edge level (existing tests unchanged).
- formal/eth_rx.sby: off, address range, handshake, flag, length/TRUNC, drop, underrun, refused config, CRC step. cocotb RX1–RX9 on the RX verification kit (eth_rx_kit.md): golden frames, impairments (ppm, jitter, DCD), status flags, noise, ring overflow, host-leg starvation, TX→RX loop, RTL = ISS lockstep, `en` = 0 equivalence.
