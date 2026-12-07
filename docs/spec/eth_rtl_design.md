# 10BASE-T TX/RX block `jspe_eth` — RTL design note (2026-11-30)

Status: design note only, no src/ change. Proposes an opt-in block `jspe_eth` for 10BASE-T frames (802.3 clause 14 MAU signalling, Manchester, frames with FCS); every new configuration bit resets to 0, and with all of them 0 the chip is today's chip (signed-off build of D131). Decisions taken here are measured (ISS, RTL lockstep, yosys) or marked as estimates.

Inputs: ARCH.md, MEMMAP.md, PINS.md, ISA.md, HOSTIF.md; programs lp_tx.s, lp_rx.s, manchester.s, mii_tx.s, programs/eth_design.md; D081, D128–D131, D244–D246. 802.3 clauses 14 and 28 and the magnetics datasheet were not available when this note was written: 802.3 figures below are quoted from memory; checked 2026-11-30 against the TI DP83848 datasheet (SNLS266E; 10BASE-T electrical/timing sections only: 5.5 DC, 5.6 AC timing, 6.5.1.3 10BASE-T transceiver) and marked "PHY datasheet" (figure found there) or "unverified" (802.3 itself is still not available).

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
**Clock.** Ethernet runs with the whole chip at clk = 40 MHz (RP2350: 240 MHz / 6, crystal-locked, ±0.01 % bit rate (unverified: no bit-rate tolerance in the DP83848 10BASE-T sections; its own 25 MHz reference is ±50 ppm, a pin-table figure) easily met). A bit is 4 clk and a half-bit 2 clk, so every edge lies on the clock grid. Sign-off stays at 50 MHz, and 50 MHz STA covers 40 MHz except the half-cycle paths of section 6. At 50 MHz a half-bit would be 2.5 clk, so there is no 50 MHz Ethernet mode. A half-bit length register (20/40/60 MHz) would cost ≈ 10 cells and is not proposed (Done = 40 MHz).

**Block.** `jspe_eth` = `jspe_eth_tx` + `jspe_eth_rx` (section 3) + `jspe_eth_crc` (one per direction, so full duplex and on-chip loopback both work) + configuration and the frame-buffer client (section 4). All flops are on `clk` except the RX negedge sampler (section 6). With ETHCFG = 0 (reset) the block issues no memory request, sets or clears no signal flag and overrides no pad. `make equiv` checks this (section 8).

**Frame source.** A TX descriptor at word `TXB` of the frame buffer: word 0 = [10:0] length L in bytes (destination address through payload; 1…2·(N−1)), [14] `NOPRE` (the frame carries its own preamble and SFD), [15] `NOFCS` (the frame carries its own FCS). Then ⌈L/2⌉ words, low byte first, LSB first on the wire. A 2-word prefetch FIFO reads one word per 64 clk (16 bits x 4 clk). Section 4 says where the words live.

**Start and done (no new instruction).** The host register ETHCFG names a signal flag `TXG`. If `TXG` is 1 while TX is idle and the inter-frame gap has passed, TX reads the descriptor and starts. TX clears `TXG` when its idle guard (below) ends, through jspe_sig's clear input (clear wins, ARCH 2.6). An engine therefore starts a frame with `sset #TXG` and sees TX done as `@fall` of a pin bound to source 16 + TXG. The host does the same with WRREG SIG. One flag carries both the request and the done handshake, so no start race can occur. mii_tx.s needed GR/G and two stale-edge waits because two engines had to agree on a TX_CLK edge (D245). Here one block owns the bit clock.

**Serializer.** A per bit: preamble and SFD from a 6-bit counter (63 bits 1,0,1,…, then 1; skipped with `NOPRE`); data bits from a 16-bit shift register fed by the prefetch FIFO; then the 32 FCS bits = complement of the CRC register, LSB first (skipped with `NOFCS`). The CRC is the reflected 802.3 form: shift right, polynomial 0xEDB88320, preset all ones, one step per data bit. That is the same arithmetic as crc32.s on the shared LFSR, which stays free for other programs. The Manchester encoder is a 2-bit phase counter: clocks 0–1 drive ¬b, clocks 2–3 drive b.

**End of frame (TP_IDL) and gap.** After the last bit the line is held positive for 10 clk (250 ns), or 12 clk total when the last half-bit was already high, then returns to idle. The window is ≥ 250 ns positive (PHY datasheet: DP83848 T2.16.1/T2.16.2 end-of-packet high time min 250 ns, typ 300 ns, with a 0 or a 1 ending bit; no maximum given, upper limit unverified; 6.5.1.3.9: the last transition is positive, at the centre of the cell for a final 1, at its end for a final 0). A guard time of 160 clk (4 µs) follows with both pads driven low. Only after it does TX clear `TXG`, and the next start waits a further 9.6 µs IFG counter (384 clk from the end of TP_IDL). Underrun (prefetch FIFO empty when a word is due, only possible with the frame-buffer option of section 4 that has no guaranteed slot) ends the frame at that bit with TP_IDL. ETHST gets `TXUND`, and the frame's CRC is then wrong, so receivers drop it.

**Pads: one logical pin on two uio pads, one inverted, idle both low.** The block has one output pair, `m` (Manchester value) and `act` (frame, TP_IDL or guard time). With ETHCFG `TXPAD` = 1 and `act` = 1, jspe_pins loads the pad registers of `uio[0]` = `m` and `uio[1]` = `¬m` with `uio_oe` = 1 (the 10BASE-T Pmod pins of eth_design.md: TXP, TXN). In the TP_IDL high phase that is TXP 1 / TXN 0; in the guard time both are 0. When `act` = 0 the pads follow their PAD owner as today. That gives:
- **NLP/FLP coexistence:** lp_tx.s keeps owning `uio[0]`/`uio[1]` and drives its pulses and both-low idle unchanged. A pulse that falls into a frame or its guard time is hidden by the override, so no pulse is ever sent within 4 µs of a frame. Frames count as link activity at the partner. lp_rx.s keeps the RX pin for link integrity (`uio_in[2]`, shared with the RX decoder of section 3: inputs have any number of readers).
- **Duplex:** no CSMA/CD. The program advertises 10BASE-T full duplex in its FLP code word (lp_tx.s `0x01` command, technology bit A1; unverified: link code word bits are outside the DP83848 10BASE-T sections). A partner that falls back to half duplex by parallel detection would see collisions. TX reports `TXCOL` (RX carrier during TX) in ETHST, and retry is the host's job.
- **Rejected:** a fifth pad owner in PAD (needs an eighth PAD bit and a wider owner mux on all 16 pads, against 2 mux bits on 2 fixed pads); TX at 20 MHz through the memory → RX FIFO feeder of section 1 (fewer cells, kept as the fallback in section 9, but the whole chip at 20 MHz and still no RX).

## 3. RX
Superseded for rtl-v2 by eth_rx.md (D422): TX is the feeder (section 10), so the registers of section 5 are replaced by ERXCFG…ERXCMD; the decoder below is kept.
Input: RXD = `uio_in[2]` (Pmod receiver/comparator output, idles 0; the pin lp_rx.s already uses). Choices below are measured on the sample-level model sw/tests/eth_rx_model.py (test_eth_rx_model.py, 5 tests: 40 frames of 64 random bytes per point, random sampling phase, ±200 ppm). That model becomes the golden RX reference once it is rewritten in the RTL's integer arithmetic (section 8).

**Sampler (dual edge, 4 samples per half-bit).** RXD enters jspe_pins' shared synchronizer twice: the existing posedge 2-FF (`lvl[10]`) and a new negedge 2-FF chain plus one posedge retiming flop. In clock k+2 the block gets the pair (sample at the falling edge in clock k, sample at the rising edge k+1), in time order, 12.5 ns apart at 40 MHz. Edge detection compares neighbouring samples, so an edge is known to one sample (12.5 ns). Measured: posedge only (2 samples per half-bit) loses frames even with no jitter. The negedge chain is the only exception to single-edge clocking, and section 6 covers it.

**Clock recovery (DPLL).** `ph` = time since the recovered mid-bit point, in sub-sample units. An edge detected at `ph` happened within the last sample, so its estimate is `ph` − ½ sample. Estimate < ¾ bit: bit-boundary edge, ignored. ¾…5/4 bit: mid-bit edge, bit = new level, recovered point moved by **⅛** of the error. No edge by 5/4 bit: end of frame.

| Recovery | Edge jitter with 0 frames lost (worst case: alternating extremes / uniform) |
|---|---|
| hard re-time on every mid-bit edge (manchester.s style) | ±6 ns / — (fails 40/40 at ±7.5: the interval carries both edges' jitter) |
| DPLL, gain ½ / ¼ | ±12 / ±12.5 ns |
| **DPLL, gain ⅛ (chosen)** | **±12 / ±13.5 ns**; ±12.5 alternating fails (the one-sample bound); ±2000 ppm at ±10 ns clean |

802.3 asks the receiver to accept ±13.5 ns (unverified: the DP83848 10BASE-T sections give no receive jitter tolerance; 802.3 cl. 14.3.1.3 not available). The 4x sampler meets it for random jitter but not for worst-case alternating jitter, which is 1.5 ns short by construction. Duty-cycle distortion counts against the same budget: 6 ns DCD costs 1/40 frames at ±10 ns. Closing the gap would take 8 samples per half-bit (an 80 MHz sampling grid), which is not available. The Arty test (section 8) measures the real margin on a cable.

**Squelch by pattern.** There is no analogue squelch. Carrier comes on after **16** mid-bit edges in a row, one bit apart, with alternating bits (the preamble's 1,0,…); any other edge while hunting restarts the hunt. Measured: one NLP never opens it; random edge bursts (60 edges, spacing 10–150 ns) open it 47 / 1 / 0 times in 4000 at 8 / 12 / 16 edges. A 56-bit preamble that loses its first bits still leaves ≥ 30 bits.

**SFD, bytes, CRC, end.** After carrier: the first "1,1" ends the SFD, and "0,0" before it drops the frame silently and re-hunts. Bits pack LSB first into bytes and two bytes (low first) into a word, which is written to the RX slot (section 4) through a 1-word write buffer: one access per 64 clk. CRC-32, same form as TX, runs over every bit after the SFD including the FCS; a good frame leaves 0xDEBB20E3 (zlib residue 0x2144DF1C, tested). End of frame = no mid-bit edge by 5/4 bit: TP_IDL or loss of signal; at most 1 dribble bit was measured, and incomplete bytes are dropped.

**Status and events.** At end of frame the block writes the slot's status word: [10:0] length L in bytes including the FCS, [11] `CRCOK`, [12] `ALIGN` (bits after the SFD not a multiple of 8 and CRC bad), [13] `TRUNC` (frame longer than the slot: data stopped at the slot end, length still counted up to 2047), [14] `RUNT` (L < 64), [15] = 1 (slot full). Then it sets the signal flag `RXG`. Consumer protocol: on `@rise RXG`, `sclr RXG`, then take full slots in ring order, writing status 0 to free each one. A frame that lands after the clear raises `RXG` again, so no frame can be missed. A frame whose slot is still full is dropped and counted in ETHST `RXDROP` (8 bits, saturating).

**Not built.** No address filter: a switch forwards only broadcast, multicast and our unicast, and the host or engine filters further (48 flops + compare, ≈ 2.5k µm² saved). No collision handling (full duplex, section 2). lp_rx.s keeps running on the same pin: frames restart its loss timer, so they keep the link up, and each frame ends in an `evt BAD` pulse group (one per frame, which the host ignores).

## 4. Frame storage
Bandwidth needed: 16 bits per 64 clk per direction at 40 MHz. TX takes one read, RX one write, and RX one status read when it opens a slot, so ≤ 3 accesses per 64 clk with both directions busy.

| | (a) region of program memory, host path of the arbiter | (b) dedicated 512x16 SRAM macro inside `jspe_eth` |
|---|---|---|
| Memory access | `jspe_eth` shares the arbiter's host client with the link (2:1 mux in front of `h_req`, eth first); jspe_arb unchanged (its formal proof and "an engine's grant times depend on the counter and the slot map only" stay true). Measured, ISS, sw/tests/test_eth_probe.py: lp_tx + lp_rx + crc32 (host bytes always waiting) + mdio_ctrl (reads back to back), default map: longest stretch with no free slot 24 clk, 73 % of clocks free; with E3 stopped ≤ 3 clk (its slot is always free); 4 self-jumps starve the host path without bound | own port, no arbitration, no slot used |
| Slots taken | none in best-effort mode; guaranteed mode = one engine stopped (or slotless in SLOTMAP), whose slot then always serves eth: ≤ 3 clk wait, 3 engines left (lp_tx, lp_rx, one free). mii_tx.s took both of the other engines' slots (D245); this takes at most one stopped engine's | none |
| Host access to frames | existing WRMEM/RDMEM, no link change | new: link address bit 9 selects the eth SRAM (WRMEM/RDMEM carry a 16-bit address); jspe_link change + its formal proof (20 asserts) redone |
| Engine access to frames | `ld`/`st` as any table: an engine can parse, build and answer frames (ARP, ping) with no host: programs, i.e. the primary axis | none: ISA addresses are 9 bits and wrap (ARCH 10); a window would change isa.yaml |
| Area | 0 for storage | macro 45.3k µm² (+ 35 % halo per ARCH 11 = 61.2k) → 37.9 % → ≈ 41.6 % (43.0 % with halo) before logic |
| PDN / LVS / precheck risk | none (no new macro) | the existing macro took 2 GDS attempts (D128–D130: straps cut at the macro → open supply; then the TT power-pin rule). src/pdn_cfg.tcl already loops over every BLOCK instance and orientations R0/MX/MY/R180, but it was never run with two macros. Each macro takes ≈ 38 % of the Metal4 tracks above it, the second must also sit on the tile's bottom edge (D130 pin boxes run from the macro's bottom), and the single max-cap of D131 (macro output net) would repeat. ≥ 1 extra GDS attempt, likely 2 |
| Isolation | eth addresses = base + offset with offset < configured size (a formal property): the block can never write outside its RX slots; a region configured over code is a host error, as WRMEM is today | complete |
| Max frame | set by the host per image: TX ≤ 2·(TXN − 1) bytes, RX ≤ 2·(SW − 1) per slot. Example: 512-word image, code ≤ 160 words, TX 128 words (254 B), RX 2 slots x 112 words (222 B) | 512 words = 1022 B in one slot, e.g. TX 192 w (382 B) + RX 2 x 160 w (318 B) |
| 1518-byte frames | no (759 words) | no (> 512 words) |

**Decision: (a).** It needs no macro, so none of the D128–D130 risk returns before the 2026-12-20 cut-off. It needs no link change, and the arbiter is not touched. Engines can see and build frames, which is the only way an on-chip Ethernet *program* (responder, bridge, filter) exists. (b) buys about 2x the frame size (both options are below 1518 B) for one extra macro, a link change and ≥ 1 GDS attempt. Region placement: there is no fixed MEMMAP row, because a 128-word region would move `MEM_DATA` from 422 to 294 under the default ORGs of mii_tx.s and mdio_phy.s (300). An Ethernet image claims its buffer with `.reserve` (ISA 9), and the host programs the bases from the image's labels, as host/eth.py `mii_load` takes NW from the image (D245). MEMMAP.md gets one rule line: "ETH buffers: per image, `.reserve`d, never in a fixed region".

## 5. Host and engine interface
**Host registers (new, HOSTIF 5; 16-bit data; reset 0).** Writes to ETHTX, ETHRX and ETHRXS are accepted only while ETHCFG `tx` = `rx` = 0; others are refused as SLOTMAP writes are (HOSTIF 9).

| Addr | Name | Access | Fields |
|---|---|---|---|
| 0x20 | ETHCFG | RW | [0] `tx`, [1] `rx`, [2] `txpad` (uio[0]/uio[1] override, section 2), [3] `loop` (RX samples the TX line, not the pad: self-test without a cable), [6:4] `txg`, [9:7] `rxg` (signal flag indices) |
| 0x21 | ETHTX | W | [8:0] `TXB`, TX descriptor address |
| 0x22 | ETHRX | W | [8:0] `RXB`, first RX slot |
| 0x23 | ETHRXS | W | [8:0] `SW` slot words incl. status (3…511), [11:9] `NS` − 1 (1–8 slots, ring) |
| 0x24 | ETHCMD | W | [0] set TXG, [1] clear RXG, [2] clear ETHST sticky bits. The eth block's own set/clear inputs of jspe_sig are used: no read-modify-write of SIG, which a WRREG would replace whole (HOSTIF 5) and so race the engines' flags |
| 0x25 | ETHST | R | [7:0] `RXDROP`, [8] `TXUND`, [9] `TXCOL`, [10] `RXUND` (RX word not written in time: frame ends `TRUNC`), [11] carrier (live), [12] TX active (live), [15:13] next RX slot |

**Events to an engine: signal flags only.** An engine binds a logical pin to source 16 + `txg` / 16 + `rxg` (ISA 5) and gets level, rise and fall, latched events, condition cells and watchers, all unchanged. A watcher on `RXG` gives an interrupt-style receive handler. Send and receive (R2 = TXB, R0 = current slot, p0 ← TXG, p1 ← RXG):
```
        st    R1, [R2]            ; descriptor: length | NOPRE | NOFCS, frame words after it
        sset  #TXG                ; start; TX clears TXG after TP_IDL + 4 us guard
        @fall p0 : nop            ; done (armed long before: >= 2048 clk per minimum frame)

rx:     @rise p1 : sclr #RXG      ; a frame landed (a later one raises RXG again: latched rise)
next:   ld    R1, [R0]            ; slot status, bit 15 = full
        ...                       ; empty -> rx; else parse / answer / push to the host, then
        st    R3, [R0]            ; R3 = 0: slot free;  R0 += SW (ring of NS), jmp next
```
Host-only use needs no engine: WRMEM the frame, WRREG ETHCMD = 1, poll ETHST bit 12 / RDREG SIG, RDMEM the slot, WRMEM status 0, ETHCMD = 2. A 4-word relay (`@rise p1 : evt #k`, loop) turns RXG into a host event with no link change. A 64-byte frame read costs RDMEM 32 words ≈ 70 link bytes = 70 µs at 10 Mbaud (B = 4 at 40 MHz), so the host keeps up with ~1 frame per 0.1 ms. Line rate (1.25 MB/s) is not reachable through the link (D244). Back-to-back frames are what the NS-slot ring is for.

**isa.yaml: only `host.regs` changes (6 rows added). Instructions, guards, configuration indices and bind sources do not change.** This is unavoidable: an opt-in block needs an enable that resets to 0 and that no program can set, like PAD `en` (ARCH 2.1). The only host-only state of Cleo is the host register file, and isa.yaml is its source (generated into src/jspe_isa.vh for the link decode, never hand-edited). The change is additive: no existing address, field or encoding moves, and the assembler and ISS instruction semantics are untouched. Rejected: bind sources 26–31 for eth levels (isa.yaml `bind_src` rows plus a changed meaning of "reads 0"); configuration read from memory (needs a memory request while disabled, against "ETHCFG = 0 = today's chip"); a new guard or `wcfg` index (ISA change).

**ISS and host model changes.**
- sw/jspe_iss.py: an `Eth` block stepped after the engines in `Chip.step`. It carries the host-path request ahead of the link with the same grant rule; TX timing (descriptor read, prefetch, preamble/SFD/FCS, 4 clk per bit, TP_IDL, guard, IFG); RX on sample pairs with the integer DPLL of section 3; flag set/clear merged into jspe_sig's (G \| S) & ~C; registers; the pad override inserted in the D081 pad path (pin state at the start of the clock).
- `Chip.step(ui, uio, uio_neg=None)`: the negedge sample of `uio_in[2]`; None = same as the posedge level, so every existing test stays bit-identical.
- Harness and cocotb bench: RXD driven with sub-clock edge times (both samples).
- host/eth.py: `eth_cfg`, `eth_send`, `eth_recv` from the image's labels.
- Assembler: no change (`.reserve` for the buffers). gen_isa regenerates the header; everything else is identical (section 8: `make equiv`).

## 6. Timing
Reference: run 10 / 11 (SRAM build), slow corner setup WS 2.68 ns at 50 MHz, hold WS 0.105 ns (fast). Estimates are logic only, in ARCH 12 style (slow corner); wires come on top, as D081 measured (≈ 7 ns of three long nets).

| New path | Estimate | Notes |
|---|---|---|
| E1 TX serializer: phase/bit counters → shift/CRC step → Manchester → `m`/`act` register | ≈ 3 ns | inside `jspe_eth` |
| E2 pad override: `m`/`act` register → wire → 2:1 mux → pad register (`uio[0]`, `uio[1]` only) | P3b + 0.4 ns (≈ 3 ns + wire) | after the D081 cut: P3 still ends at the engine's pin state register; the mux sits between the owner mux and the pad register. Place `jspe_eth` next to `jspe_pins` |
| E3 host path: eth request/address register → eth/link 2:1 mux → arb host leg → SRAM setup | ≈ 3.5 ns | the engine leg of the arbiter mux (P4, ≈ 7.7) is unchanged; the link's grant gains one AND (`h_gnt & ~eth_req`, +0.2 ns) |
| E4 grant: engine request (state + IR decode, D068) → arb `h_gnt` → eth pointer / FIFO enables | ≈ P8 class, 8 ns | same structure as the link's grant path today; the one eth path that touches a shared net. Check the run-10 path report first: if its critical path is `h_gnt`, register the eth side (one clock more per access, harmless at 3 per 64 clk) |
| E5 read data: SRAM out → TX prefetch register | ≈ 7 ns (P1) | SRAM output gets one more load (A_DOUT already has the one max-cap of D131: buffer it inside eth) |
| E6 RX: sample pair → edge → DPLL (8-bit add, compare) → bit → shift / CRC / packer | ≈ 6 ns | inside `jspe_eth` |
| E7 flags: eth set/clear register → jspe_sig (G \| S) & ~C | +0.2 ns | registered: no new combinational input into the bind mux, so P3/P6/P7 (D081) are unchanged |
| E8 negedge sampler: FFn2 (falling edge) → retiming FF (rising edge) | half cycle: 10 ns at 50 MHz, 12.5 at 40; path = one wire | below |

**Negedge sampler constraints.** The sg13g2 library has posedge flops only (`dfrbp`, `sdfbbp`; checked in the typ liberty), so yosys maps the three `negedge clk` flops (FFn1, FFn2 and a reset-free form) to posedge flops behind one clock inverter. STA handles that without an SDC change: OpenSTA propagates the inverted clock sense from the `clk` port definition. FFn1 → FFn2 is a full cycle (metastability resolution ≈ 19 ns, as the posedge pair). FFn2 → FFr is a half-cycle setup path with half a cycle of hold margin, so no hold buffers are needed and skew of the inverted branch (3 sinks) is ≪ 10 ns.

Risks (none provable before a GDS run):
- CTS treats the inverter output as a separate clock net: unbalanced, but only these 3 sinks.
- The rule "single clock domain, no generated clocks" (CLAUDE.md RTL rules) needs a DECISIONS exception: it is the same clock, inverted, on 3 flops of one synchronizer.
- SymbiYosys needs `multiclock on` for the sampler (or a formal wrapper that feeds the sample pair as two free inputs, the chosen way, section 8).

Rejected: a transparent-high latch (`dlhq`) as the falling-edge sampler (no clock inverter, but latches are banned); RXD on two pads through an external delay (part tolerance, a second pin).

**Verdict.** At 50 MHz no new path reaches the current worst slack's logic depth, except E4, which is shared with the link and is to be checked against the run-10 report. Placed area goes from 37.9 % to ≈ 42 % (section 7). Run 8 closed at 57.3 % with 1.18 ns, so density is not the risk. Highest risk: the clock inverter through CTS/STA/GLS in the LibreLane flow. Mitigation: a sampler-only GDS attempt (the 3 negedge flops and nothing else) as the first src/ step.

## 7. Area
Method: proxy RTL of sections 2–5 written for this estimate (scratch, not in src/; ARCH 11 "proxy" method), mapped with the `make area` flow (yosys `synth`, `dfflibmap` + `abc` with the sg13g2 typical liberty, `stat -liberty`). Proxies: TX FSM with descriptor read, 2-word prefetch, preamble/SFD/FCS, Manchester, TP_IDL/guard/IFG counters; RX with the integer DPLL, squelch, SFD, packer, write buffer, slot ring, status word; one CRC-32 per direction; registers, host-path mux, flag set/clear, the negedge sampler and the 2-pad override. ±25 % until the real RTL is measured (ARCH 11).

| Block | Cells | Synth µm² | Placed (x 1.458) |
|---|---|---|---|
| `jspe_eth_tx` (incl. its CRC) | 754 | 12 820 | |
| `jspe_eth_rx` (excl. CRC) | 819 | 12 277 | |
| `jspe_eth_crc` x 2 | 224 | 4 942 | |
| `jspe_eth` registers, host-path mux, flags, sampler, pad override | 282 | 5 617 | |
| **`jspe_eth` flattened** | **1 988 (359 flops)** | **33 065** | **48.2k** |
| link decode of 6 registers + read mux (estimate, not a proxy) | ≈ 50 | ≈ 800 | 1.2k |
| **Total TX + RX** | **≈ 2.04K** | **≈ 33.9k** | **≈ 49.4k** |
| TX only (tx + top glue without RX, estimate from the rows above) | ≈ 1.0K | ≈ 16.3k | ≈ 23.8k |
| Fallback TX-lite: memory → engine RX FIFO feeder of section 1 (proxy `jspe_feed`: pointer, count, word register, host-path mux, FIFO write mux) | 282 | 4 505 | 6.6k |

Against the 60 % limit (724.9k placed incl. macro; run 10 = 457.9k = 37.9 %, headroom 267.0k):

| Build | Placed | % of core | ±25 % |
|---|---|---|---|
| today (run 10) | 457.9k | 37.9 % | — |
| + TX + RX, option (a) | ≈ 507.3k | **≈ 42.0 %** | 41.0–43.0 % |
| + TX only | ≈ 481.7k | ≈ 39.9 % | 39.4–40.4 % |
| + TX-lite feeder | ≈ 464.5k | ≈ 38.4 % | — |
| + TX + RX, option (b) (macro 45.3k, 61.2k with halo) | ≈ 552.5k–568.4k | 45.7–47.0 % | |

Area is not the constraint. The area freeze rule (CLAUDE.md: any synthesized increase > 2k µm² needs the user's approval) applies to every row except "today"; TX + RX is ≈ 17x that threshold.

## 8. Verification plan
The D127 chain applies in full: isa.yaml → gen_isa → ISS → RTL → formal → lockstep → bound sweep → GDS → GLS. Rows below are in that order; days = working days of one person with the agent (estimates, section 9).

| Level | What | Pass | Days |
|---|---|---|---|
| Spec | HOSTIF 5 rows, ARCH 2.x `jspe_eth`, PINS (TX override, RXD negedge), MEMMAP rule line, isa.yaml `host.regs` (+6), DECISIONS lines (block, negedge exception, option (a), full duplex) | reviewer pass on the spec diff | 0.5 |
| Golden models | eth_rx_model.py rewritten in the RTL's integer DPLL; a TX reference (bits from frame bytes: preamble, SFD, LSB first, FCS = zlib); host/eth.py `eth_cfg/send/recv` | test_eth_rx_model numbers unchanged (±1 frame) | 0.5 |
| ISS | `Eth` block in jspe_iss.py (section 5); `Chip.step(..., uio_neg)` | all existing sw tests bit-identical with eth off (`make swtest`, 1078+); new ISS tests: TX frame == reference, TP_IDL 10/12 clk, guard 160, IFG 384, NOPRE/NOFCS, underrun (host path starved by 4 self-jumps), RX jitter sweep (the section 3 table on the ISS), squelch, SFD, CRC, ring of NS slots, drop, trunc, runt, loop mode | 1.5 |
| RTL | `jspe_eth`, `jspe_eth_tx`, `jspe_eth_rx`, `jspe_eth_crc` + integration (jspe_pins negedge chain and 2-pad override, link decode, jspe_sig inputs, top); info.yaml and test/Makefile source lists | `make lint` clean, `make area` within section 7 | 2.5 |
| Unit (cocotb) | test/unit/eth/test_jspe_eth.py against the golden models: TX, RX (sub-clock RXD edges so both samples are exercised), loop, register refusals | all pass; RX ±12 ns alternating / ±13.5 uniform at 0 lost frames on the RTL | 1.5 |
| Formal (formal/eth.sby, k-induction) | a_off: ETHCFG = 0 → no eth request, no flag set/clear, pads pass through; a_tx_addr: reads only TXB … TXB + ⌈L/2⌉; a_rx_addr: writes only inside the ring [RXB, RXB + NS·SW), and only to a slot whose status read was empty; a_hs: request held until grant, ≤ 1 access in flight; a_flag: TXG cleared once per started frame, RXG set once per status write, never set and cleared by eth in one clock; a_pad: override iff `txpad & act`, TXP and TXN never both 1; a_idle: after the last bit, positive 10 or 12 clk, then 160 clk both low, next start ≥ 384 clk after TP_IDL; a_cfg: base/size writes refused while enabled. Sampler outside the model: (s0, s1) free inputs. Covers: min frame out, good frame in, drop, trunc, underrun | all asserts proven, all covers reached; `make mutate B=eth` ≥ 25 mutants, all caught or explained equivalent | 2 |
| Lockstep (cocotb, RTL == ISS every clock) | ETH-R4 TX frames on the line (both byte orders of start, 3 frames incl. 1 underrun); ETH-R5 RX from the line model with jitter at sub-clock times, 2 slots; ETH-R6 lp_tx + lp_rx + TX + RX together (NLPs hidden in frames, link stays up, `loop`); ETH-R7 an engine ARP/ping responder program (not designed in) | pass | 1.5 |
| Bound sweep | T6 sweep unchanged: eth takes only host-path slots, so no engine grant moves (ARCH 2.2) | `make swtest` incl. T6 green | 0 |
| `make equiv` (new target) | yosys: gold = src at tag `signoff-v1`, gate = new src with the link's ETH register write strobe cut to 0 (`connect` in the script, no RTL ifdef), reset applied; `equiv_make` (registers matched by name), `equiv_simple -seq 5`, `equiv_induct`, `equiv_status -assert`. Fallback if induction does not close on the whole chip: SymbiYosys miter, bmc 40 from reset (as top a_idle) + per-block `equiv` on the changed blocks (link, pins, sig, top) | equal on all top outputs | 1 |
| GDS + STA | sampler-only GDS attempt first (section 6); full GDS at CLOCK_PERIOD 20; STA at 50 MHz (sign-off, all corners) and 40 MHz (Ethernet operating point, OpenSTA on the run's netlist + SPEF with a 25 ns SDC) | setup/hold ≥ 0 all corners at both; precheck, LVS, DRC, antenna clean; area within section 7 | 1 + CI time per attempt |
| GLS | `make gl-all` 45/45 + the new eth unit and lockstep tests on the run's netlist | all pass, no RTL-vs-GL mismatch | 1 (≈ 2 h CI) |
| FPGA (Arty A7) | Cleo RTL at 40 MHz (MMCM), SRAM model in BRAM, host link on the USB-UART; the 10BASE-T Pmod (TX magnetics + driver on uio[0]/uio[1], comparator on uio_in[2]) on a Pmod port; cable to the Arty's own RJ45, whose on-board 10/100 PHY (MII) is driven by a small FPGA test MAC forced to 10BASE-T: frames both ways, CRC checked at both ends, link pulses; then a PC NIC: ping through the engine responder | 10⁴ frames each way with 0 CRC errors on a 1 m and a 30 m cable; ping replies | 2 (no FPGA flow in the repo yet) |
| Reviewer | `reviewer` subagent on spec + RTL + programs; findings fixed | 0 open | 0.5 |

Sum ≈ 15.5 days plus CI and GDS turnaround. Before the go/no-go gate (no src/): spec, models, ISS, unit benches ≈ 4 days; after it: the remaining ≈ 9.5 + Arty 2. VERIF_PLAN 1 still holds: the FPGA build is a bring-up aid, not sign-off evidence.

## 9. Schedule and recommendation
Gates: the G1–G4 gate plan was not in the repo when this note was written. The mapping below uses the gate table of BACKLOG.md and ROADMAP_V2 §6 and must be re-checked against that plan: **G1** 2026-12-10 RTL go/no-go (default no-go; needs ranks 1–4 and 6 green, no open board-side issue, an approved ≤ 1-page note, fresh area/timing); **G2** 2026-12-20 last src/ change (D124); **G3** 2027-01-05 / 01-10 final GDS + GLS, docs; **G4** 2027-01-15 submit. G1 → G2 = 7 working days (10 calendar). G1 has one RTL slot, already pencilled in for the second LFSR (BACKLOG (ii)).

| Option | Before G1 (no src/) | G1 → G2 | Fits 7 days? | Main risk | Primary axis |
|---|---|---|---|---|---|
| TX + RX `jspe_eth` | 4 d | 9.5 d (+ Arty 2 d after G2, findings no longer fixable) | **no** | negedge sampler through CTS/STA (no negedge cell); 2 GDS attempts likely; RX jitter ±12 ns worst case vs ±13.5 (unverified) | low: a designed-in protocol, not a program |
| TX only `jspe_eth_tx` | 2 d | ≈ 6.5 d (one GDS attempt, no sampler) | yes, 0.5 d margin, no room for a second GDS attempt | E4 grant path; FPGA test only after G2 | low: designed in, and with no receive path it cannot answer ARP |
| TX-lite feeder (section 1; generic memory → RX FIFO stream, 4.5k synth) | 1 d | ≈ 5 d (link/FIFO formal touched) | yes, 2 d margin | E4 class grant path only | **high**: 10BASE-T TX becomes a *program* (measured loop: 1 clk/half-bit at 20 MHz; 2 clk at 40 MHz, clean in solo map), and so do other memory-streamed outputs (long WS2812 strings, SPI-flash personality reads) |
| none | 0 | 0 | — | — | the write-up documents the measured gap (D125) |

**Recommendation: none for `jspe_eth` in this tapeout.**
- TX + RX misses the G1 → G2 window by ≈ 2.5 days before any GDS retry.
- Its one risky novelty, the clock-inverted sampler, cannot be de-risked before G1 without a src/ change.
- TX only fits, but with no retry margin, and it adds a designed-in transmitter that the primary axis does not reward.

The measured facts go into the write-up instead: section 1 (TX is a program except for the byte supply), section 3 (RX needs a 4x dual-edge sampler: posedge-only sampling loses frames even with no jitter), and section 7 (area is not the reason). If G1 opens an RTL slot, the candidate from this study is the **feeder**, not `jspe_eth`. It needs its own ≤ 1-page note (isa.yaml: host registers only; formal: link + FIFO write path) and competes with the second LFSR there.

Reused findings:
- mii_tx.s took the other engines' slots: (a) here uses only host-path slots, and guaranteed mode costs one stopped engine.
- mii_tx.s needed a two-flag start handshake with stale-edge waits (D245): here one flag carries request and done.
- mii_tx.s kept its frame buffer in program memory with NW taken from the image (D245): here a per-image `.reserve` and labels.
- Measured limits instead of claims (D246): every figure above comes from a test or a yosys run named in its section.

## 10. Feeder `jspe_feed` (D247 accepted 2026-11-30: no `jspe_eth`; the feeder of section 1 is built, D249)
Generic memory → engine RX FIFO byte stream, host-armed. With FEED `en` = 0 (reset) it issues no memory request, writes no FIFO and sets no flag: the chip is signoff-v1 (`make equiv`, ties in formal/equiv_ties.txt).

**Host registers (isa.yaml `host.regs`, 3 rows added; HOSTIF 5; reset 0).** Unavoidable: an opt-in enable that no program can set must be host-only state, and the link decodes host registers from the generated header (eth_rtl_design 5). Instructions, guards, configuration and bind sources are unchanged.

| Addr | Name | Access | Fields |
|---|---|---|---|
| 0x0C | FEED | RW | [0] `en`, [2:1] `eng` target engine, [3] `dsig` set a flag when done, [6:4] `sidx` that flag |
| 0x0D | FADDR | RW | [8:0] next word address (advances by 1 per word read; wraps at 512) |
| 0x0E | FLEN | RW | [10:0] bytes still to write (counts down; 0 = done) |
FADDR and FLEN writes are refused (error notice 0x8C, as SLOTMAP) while the feeder is busy (`en`, or a read in flight); a FADDR write empties the word buffer. FEED is always writable.

**Data path.** Word buffer `w` (16 bits) + `have` + `hi`. Low byte first, then high (HOSTIF word order); an odd FLEN ends on a low byte. One memory read per 2 bytes, issued when `en` & FLEN ≠ 0 & buffer empty & no read in flight.

**Arbiter path: host/free slot only.** `jspe_arb` unchanged. A 2:1 mux in front of its host leg, link first: `h_req = l_req | f_req`, `f_req` only while `l_req` = 0, `f_gnt = h_gnt & ~l_req`, link grant `h_gnt & l_req` (= today's). The feeder never takes an engine's slot and never delays the link, so engine grant times (T6 sweep) and WRMEM write-loss behaviour are unchanged. Read data captured the clock after the grant (as the link's RDMEM).

**FIFO write path.** One shared 8-bit mux: `rx_wdata = f_wr ? f_byte : l_rx_wdata`; `f_wr[e] = en & have & e == eng & ~full[e] & ~|l_rx_wr`. The link always wins (the feeder waits 1 clk per link stream byte, ≥ 40 clk apart).

**Overflow / underflow.** Overflow cannot happen: the feeder writes only a non-full FIFO (registered level) and holds the byte otherwise (formal). Underflow is the program's view of an empty RX FIFO, as with a slow host: no new event. Supply bound: 2 bytes per 4 clk with the host path free every clock; a program's slot use and link memory traffic (WRMEM/RDMEM) delay it. Host streaming to the target engine while the feeder runs interleaves bytes (host error, not detected).

**Events and stop.** Done = `en` & FLEN = 0: `en` clears in that clock and, with `dsig`, flag `sidx` is set (OR into jspe_sig's set inputs; clear wins and a host SIG write replaces, ARCH 2.6). An engine binds that flag (source 16 + `sidx`) for `@rise`. Clearing `en` pauses: no request or FIFO write from the next clock; a read in flight completes into the buffer; `en` = 1 resumes in order.

**ISS.** `Feed` in jspe_iss.py, stepped after the link with the same grant rule (`Chip.step`); registers through `Link.wrreg/rdreg`; direct mode (no link) arms it through `chip.feed`. Assembler: no change.

**Datasheet checks for eth_tx.s (DP83848 10BASE-T sections).** NLP width 100 ns, period 16 ms (T2.21.1/2, 6.5.1.3.5): eth_tx.s 100 ns, 257 × 62.5 µs = 16.06 ms. End-of-packet high ≥ 250 ns (T2.16): 400–450 ns measured. Deviation: after a final 0 bit the positive transition comes one half-bit (50 ns) after the cell end (6.5.1.3.9: at the end), because the instruction after the post-loop tail arms 2 clk later; a receiver sees it as one dribble bit (not a whole octet, dropped; the FCS is still good, which is what 802.3 frame acceptance checks).

**Known deviations of eth_tx.s (measured on the ISS and the RTL, ETH-F1; D251).**
1. *TP_IDL 400–450 ns.* The end-of-frame high after the last whole bit cell is 8 clk (400 ns) or 9 clk (450 ns), depending on the last bit; measured from the last positive transition it is 350–400 ns after a final 0 and 450–500 ns after a final 1. DP83848 T2.16 asks ≥ 250 ns (typ 300, no maximum): met. An 802.3 upper limit (some PHYs quote 350 ns) is unverified until clause 14 is available; a final-1 frame would exceed such a limit. Cause: after the micro-loop the TP_IDL instruction, `tset` and the `@tick` guard arm in sequence; IDL (the `tset` value) only lengthens it, the arming latency sets the minimum (static floor IDL + 2 = 5 clk).
2. *Late final edge after a 0 bit.* The last half-bit is held 2 clk (100 ns) because the instruction after the post-loop tail arms 2 clk later, so after a final 0 the positive transition comes 50 ns after the cell end (DP83848 6.5.1.3.9: at the end of the cell). A receiver sees one extra mid-bit edge = one dribble bit (1). It is not a whole octet and is dropped; the FCS of the frame is still good, so the frame is accepted (frame acceptance checks the FCS on the octet boundary). After a final 1 there is no extra edge (the tail is already high). Not fixable in program: two pin changes 1 clk apart after a micro-loop exit need a prefetched successor.

**Verification.** Unit cocotb test/unit/jspe_feed; formal/feed.sby (k-induction): a_off (no request/write/flag while `en` = 0), a_ovf (no write to a full FIFO or while the link writes), a_order (k-th byte = memory byte FADDR·2 + k, symbolic address/data), a_len (exactly FLEN bytes per FLEN write, then done), a_host (requests only with `l_req` = 0), a_ref (refused writes change nothing); mutants via `make mutate B=feed`; ETH-F lockstep (RTL == ISS); `make equiv` with the feeder strobes tied; `make area`.
