# 01 RTL source / modules

[Root README](../../../README.md) · [files/](../../README.md) · [01_SOURCE_FILES](../README.md)

The hardened Verilog-2005 modules, frozen at tag rtl-freeze (2387fee).

**Tool:** written by hand

| file | what it is | in repo or link | size |
|---|---|---|---|
| `tt_um_notcleo_jspe.v` | top module: pins, host link, arbiter, memory, 4 engines with RX/TX FIFOs, signal flags, LFSR | in repo: [src/tt_um_notcleo_jspe.v](../../../src/tt_um_notcleo_jspe.v) | 8.9 kB |
| `jspe_engine.v` | one engine: sequencer, timer, shifter, ALU / registers, logical pins | in repo: [src/jspe_engine.v](../../../src/jspe_engine.v) | 5.0 kB |
| `jspe_seq.v` | engine sequencer: fetch, prefetch, jump folding, guards, event flags, watchers, micro-loop | in repo: [src/jspe_seq.v](../../../src/jspe_seq.v) | 11.7 kB |
| `jspe_alu.v` | engine registers R0-R2, ALU, shared adder | in repo: [src/jspe_alu.v](../../../src/jspe_alu.v) | 4.9 kB |
| `jspe_shift.v` | engine shifter: shift register, bit counter, taps, auto-transfer | in repo: [src/jspe_shift.v](../../../src/jspe_shift.v) | 5.0 kB |
| `jspe_timer.v` | engine timer: period, counter, fraction accumulator, prescaler | in repo: [src/jspe_timer.v](../../../src/jspe_timer.v) | 2.7 kB |
| `jspe_epins.v` | engine logical pins: pin binding, edges, output state | in repo: [src/jspe_epins.v](../../../src/jspe_epins.v) | 3.0 kB |
| `jspe_pins.v` | pin plane: 2-FF synchronizer, optional filter, pad configuration, registered pads | in repo: [src/jspe_pins.v](../../../src/jspe_pins.v) | 2.4 kB |
| `jspe_link.v` | host link: 8N1 receiver and transmitter, command parser, host registers | in repo: [src/jspe_link.v](../../../src/jspe_link.v) | 16.5 kB |
| `jspe_feed.v` | memory to engine RX FIFO byte feeder | in repo: [src/jspe_feed.v](../../../src/jspe_feed.v) | 2.3 kB |
| `jspe_fifo.v` | stream FIFO, depth 4 | in repo: [src/jspe_fifo.v](../../../src/jspe_fifo.v) | 1.3 kB |
| `jspe_arb.v` | memory port arbiter, time division by slot | in repo: [src/jspe_arb.v](../../../src/jspe_arb.v) | 1.6 kB |
| `jspe_mem.v` | 512x16 program / table memory: SRAM macro, or a 128x16 flop fallback | in repo: [src/jspe_mem.v](../../../src/jspe_mem.v) | 1.1 kB |
| `jspe_sig.v` | inter-engine signal flags G0-G7 | in repo: [src/jspe_sig.v](../../../src/jspe_sig.v) | 803 B |
| `jspe_lfsr.v` | shared 32-bit LFSR / CRC with programmable polynomial | in repo: [src/jspe_lfsr.v](../../../src/jspe_lfsr.v) | 2.0 kB |
| `jspe_eth_rx.v` | 10BASE-T receiver: two samples per clock, DPLL, SFD, CRC, frame ring | in repo: [src/jspe_eth_rx.v](../../../src/jspe_eth_rx.v) | 6.9 kB |
| `jspe_eth_smp.v` | Ethernet RX half-clock sampler | in repo: [src/jspe_eth_smp.v](../../../src/jspe_eth_smp.v) | 472 B |
| `jspe_eth_dpll.v` | one sample step of the 10BASE-T decoder | in repo: [src/jspe_eth_dpll.v](../../../src/jspe_eth_dpll.v) | 2.7 kB |
| `jspe_eth_crc.v` | CRC-32, one bit per step | in repo: [src/jspe_eth_crc.v](../../../src/jspe_eth_crc.v) | 560 B |
| `RM_IHPSG13_1P_512x16_c2_bm_bist_bb.v` | port list of the IHP SRAM macro for synthesis | in repo: [src/RM_IHPSG13_1P_512x16_c2_bm_bist_bb.v](../../../src/RM_IHPSG13_1P_512x16_c2_bm_bist_bb.v) | 919 B |
