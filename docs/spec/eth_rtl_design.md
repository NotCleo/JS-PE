# 10BASE-T TX/RX block `jspe_eth` — RTL design note (2026-11-30)

Status: design note only, no src/ change. Proposes an opt-in block `jspe_eth` for 10BASE-T frames (802.3 clause 14 MAU signalling, Manchester, frames with FCS); every new configuration bit resets to 0, and with all of them 0 the chip is today's chip (signed-off build of D131). Decisions taken here are measured (ISS, RTL lockstep, yosys) or marked as estimates.

Inputs: ARCH.md, MEMMAP.md, PINS.md, ISA.md, HOSTIF.md; programs lp_tx.s, lp_rx.s, manchester.s, mii_tx.s, programs/eth_design.md; D081, D128–D131, D244–D246. `docs/inputs/eth/` (802.3 clauses 14 and 28, magnetics datasheet) was empty when this note was written: 802.3 figures below are quoted from memory and marked "(802.3, check)"; they must be checked before any RTL work.

Conventions as ARCH.md: clock *k* = interval between rising edges *k* and *k+1*; areas = `make area` (yosys, sg13g2 typical liberty); placed = synthesized x 1.458 (run 10 factor, BACKLOG 3.5); the 60 % limit is 724.9k µm² placed, run 10 = 457.9k (37.9 %).

## 1. No-RTL probe: Manchester from a micro-loop at clk = 20 MHz
At clk = 20 MHz a 10 Mb/s half-bit (50 ns) is exactly 1 clk, so only an unguarded micro-loop pair can keep up: head `p0 <- out` (SHCFG `inv`: drives the complement of the bit, then shifts, LSB first), tail `p0 <- t` (mid-bit transition to the bit itself: 1 = low then high). TXP `uio[0]` and TXN `uio[1]` are one logical pin, TXN's pad with `inv`; `z` releases both (Pmod pull-downs: both low). Programs and line decoder: sw/tests/eth_probe_src.py. ISS: sw/tests/test_eth_probe.py (7 tests). RTL: test/test_eth.py `test_eth_p1_manchester_fifo` / `_mem` (lockstep every clock, RTL == ISS on all pads, both pass).

| Probe | Slot map | Measured |
|---|---|---|
| A: bytes from the RX FIFO, `apull` at `wend`, FIFO never empty (ideal host) | default, solo | every half-bit 1 clk across all 39 byte boundaries (320 bits decode); only the frame's first half-bit is long, 4 / 2 clk (the tail is fetched after the head's first pass) |
| A, one host byte every 16 / 20 / 40 clk | default | continuous / released after 51 clk / released after 19 clk |
| A on the RTL, link B = 4 (1 byte per 40 clk), 4 bytes buffered first | default | first half-bit 5 clk, then 1 clk; 40 bits right, line released 84 clk after the start (5 of 12 bytes) |
| B: 16-bit words from memory, `ld S` and rearm at every word | default / solo | the last half-bit of every word held 14–18 / 8–10 clk (ISS and RTL equal) |
| A at clk = 40 MHz: same pair paced by the timer (P = 3, C = 2: 2 clk per half-bit) | default / solo | 2 clk per half-bit after the start; default map: first half-bit 4 clk, first bit lost, OVR set (the first tock is latched before the tail is armed); solo: clean |

**Answer: yes.** With the next byte in the RX FIFO, the existing pair plus auto-pull emits Manchester at exactly 1 clk per half-bit on the ISS and the RTL, with no change to the engine, ISA or loop. Preamble and SFD are data bytes; TP_IDL (`p0 <- 1` held, then `z`) and NLPs (lp_tx.s timing) are program on the same engine between frames; the FCS comes with the frame (host CRC or crc32.s). The first half-bit artefact falls inside the preamble.

**The only missing piece is the byte supply.** The loop takes one byte per 16 clk (1.25 MB/s). The host link gives at most one per 40 clk at 20 MHz (B = 4: 5 Mbaud, 0.5 MB/s before escapes; even at 50 MHz B = 4 is 1.25 MB/s with no margin and no integer half-bit). A reload from memory leaves the loop for 8–18 clk. A **memory → RX FIFO feeder** fixes this: a read pointer and a byte count, one memory access per 2 bytes (1 per 32 clk at 20 MHz), writing the engine's RX FIFO in place of the link. This TX path needs the whole chip at 20 MHz while Ethernet runs: the host link at 20 MHz is 2.5× slower, and every program assembles with `-D CLK_HZ` (D126). It has no RX counterpart. One sample per half-bit cannot recover the clock (manchester.s RX needs BIT ≥ 18, ≥ 9 clk per half-bit), so RX needs the hardware sampler of section 3 at any clock.

## 2. TX
**Clock.** Ethernet runs with the whole chip at clk = 40 MHz (RP2350: 240 MHz / 6, crystal-locked, ±0.01 % bit rate (802.3, check) easily met). A bit is 4 clk and a half-bit 2 clk, so every edge lies on the clock grid. Sign-off stays at 50 MHz, and 50 MHz STA covers 40 MHz except the half-cycle paths of section 6. At 50 MHz a half-bit would be 2.5 clk, so there is no 50 MHz Ethernet mode. A half-bit length register (20/40/60 MHz) would cost ≈ 10 cells and is not proposed (Done = 40 MHz).

**Block.** `jspe_eth` = `jspe_eth_tx` + `jspe_eth_rx` (section 3) + `jspe_eth_crc` (one per direction, so full duplex and on-chip loopback both work) + configuration and the frame-buffer client (section 4). All flops are on `clk` except the RX negedge sampler (section 6). With ETHCFG = 0 (reset) the block issues no memory request, sets or clears no signal flag and overrides no pad. `make equiv` checks this (section 8).

**Frame source.** A TX descriptor at word `TXB` of the frame buffer: word 0 = [10:0] length L in bytes (destination address through payload; 1…2·(N−1)), [14] `NOPRE` (the frame carries its own preamble and SFD), [15] `NOFCS` (the frame carries its own FCS). Then ⌈L/2⌉ words, low byte first, LSB first on the wire. A 2-word prefetch FIFO reads one word per 64 clk (16 bits x 4 clk). Section 4 says where the words live.

**Start and done (no new instruction).** The host register ETHCFG names a signal flag `TXG`. If `TXG` is 1 while TX is idle and the inter-frame gap has passed, TX reads the descriptor and starts. TX clears `TXG` when its idle guard (below) ends, through jspe_sig's clear input (clear wins, ARCH 2.6). An engine therefore starts a frame with `sset #TXG` and sees TX done as `@fall` of a pin bound to source 16 + TXG. The host does the same with WRREG SIG. One flag carries both the request and the done handshake, so no start race can occur. mii_tx.s needed GR/G and two stale-edge waits because two engines had to agree on a TX_CLK edge (D245). Here one block owns the bit clock.

**Serializer.** A per bit: preamble and SFD from a 6-bit counter (63 bits 1,0,1,…, then 1; skipped with `NOPRE`); data bits from a 16-bit shift register fed by the prefetch FIFO; then the 32 FCS bits = complement of the CRC register, LSB first (skipped with `NOFCS`). The CRC is the reflected 802.3 form: shift right, polynomial 0xEDB88320, preset all ones, one step per data bit. That is the same arithmetic as crc32.s on the shared LFSR, which stays free for other programs. The Manchester encoder is a 2-bit phase counter: clocks 0–1 drive ¬b, clocks 2–3 drive b.

**End of frame (TP_IDL) and gap.** After the last bit the line is held positive for 10 clk (250 ns), or 12 clk total when the last half-bit was already high, then returns to idle. The 802.3 window is ≥ 250 ns positive (802.3 cl. 14.3.1.2.1, check the upper limit). A guard time of 160 clk (4 µs) follows with both pads driven low. Only after it does TX clear `TXG`, and the next start waits a further 9.6 µs IFG counter (384 clk from the end of TP_IDL). Underrun (prefetch FIFO empty when a word is due, only possible with the frame-buffer option of section 4 that has no guaranteed slot) ends the frame at that bit with TP_IDL. ETHST gets `TXUND`, and the frame's CRC is then wrong, so receivers drop it.

**Pads: one logical pin on two uio pads, one inverted, idle both low.** The block has one output pair, `m` (Manchester value) and `act` (frame, TP_IDL or guard time). With ETHCFG `TXPAD` = 1 and `act` = 1, jspe_pins loads the pad registers of `uio[0]` = `m` and `uio[1]` = `¬m` with `uio_oe` = 1 (the 10BASE-T Pmod pins of eth_design.md: TXP, TXN). In the TP_IDL high phase that is TXP 1 / TXN 0; in the guard time both are 0. When `act` = 0 the pads follow their PAD owner as today. That gives:
- **NLP/FLP coexistence:** lp_tx.s keeps owning `uio[0]`/`uio[1]` and drives its pulses and both-low idle unchanged. A pulse that falls into a frame or its guard time is hidden by the override, so no pulse is ever sent within 4 µs of a frame. Frames count as link activity at the partner. lp_rx.s keeps the RX pin for link integrity (`uio_in[2]`, shared with the RX decoder of section 3: inputs have any number of readers).
- **Duplex:** no CSMA/CD. The program advertises 10BASE-T full duplex in its FLP code word (lp_tx.s `0x01` command, technology bit A1; 802.3 cl. 28, check). A partner that falls back to half duplex by parallel detection would see collisions. TX reports `TXCOL` (RX carrier during TX) in ETHST, and retry is the host's job.
- **Rejected:** a fifth pad owner in PAD (needs an eighth PAD bit and a wider owner mux on all 16 pads, against 2 mux bits on 2 fixed pads); TX at 20 MHz through the memory → RX FIFO feeder of section 1 (fewer cells, kept as the fallback in section 9, but the whole chip at 20 MHz and still no RX).

## 3. RX
(pending)

## 4. Frame storage
(pending)

## 5. Host and engine interface
(pending)

## 6. Timing
(pending)

## 7. Area
(pending)

## 8. Verification plan
(pending)

## 9. Schedule and recommendation
(pending)
