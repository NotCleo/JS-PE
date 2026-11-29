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
(pending)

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
