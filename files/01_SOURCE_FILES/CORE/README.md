# 01 RTL source / modules

[Root README](../../../README.md) · [files/](../../README.md) · [01_SOURCE_FILES](../README.md)

- The Verilog modules of the chip, frozen since the tag `rtl-freeze`.
- Tool: written by hand in Verilog-2005.

| File | What it is | Where | Size |
|---|---|---|---|
| [tt_um_notcleo_jspe.v](../../../src/tt_um_notcleo_jspe.v) | top module: connects all blocks and the pins | repository | 8.9 kB |
| [jspe_engine.v](../../../src/jspe_engine.v) | one engine: sequencer, timer, shifter, ALU / registers, logical pins | repository | 5.0 kB |
| [jspe_seq.v](../../../src/jspe_seq.v) | engine sequencer: fetch, guards, event flags, watchers | repository | 11.7 kB |
| [jspe_alu.v](../../../src/jspe_alu.v) | engine registers R0-R2, ALU, shared adder | repository | 4.9 kB |
| [jspe_shift.v](../../../src/jspe_shift.v) | engine shifter: shift register, bit counter, taps, auto-transfer | repository | 5.0 kB |
| [jspe_timer.v](../../../src/jspe_timer.v) | engine timer: period, counter, fraction accumulator, prescaler | repository | 2.7 kB |
| [jspe_epins.v](../../../src/jspe_epins.v) | engine logical pins: pin binding, edges, output state | repository | 3.0 kB |
| [jspe_pins.v](../../../src/jspe_pins.v) | pin plane: synchroniser, filter, pad registers | repository | 2.4 kB |
| [jspe_link.v](../../../src/jspe_link.v) | host link: 8N1 receiver and transmitter, command parser, host registers | repository | 16.5 kB |
| [jspe_feed.v](../../../src/jspe_feed.v) | memory to engine RX FIFO byte feeder | repository | 2.3 kB |
| [jspe_fifo.v](../../../src/jspe_fifo.v) | stream FIFO, depth 4 | repository | 1.3 kB |
| [jspe_arb.v](../../../src/jspe_arb.v) | memory port arbiter, time division by slot | repository | 1.6 kB |
| [jspe_mem.v](../../../src/jspe_mem.v) | 512x16 program / table memory: SRAM macro, or a 128x16 flop fallback | repository | 1.1 kB |
| [jspe_sig.v](../../../src/jspe_sig.v) | inter-engine signal flags G0-G7 | repository | 803 B |
| [jspe_lfsr.v](../../../src/jspe_lfsr.v) | shared 32-bit LFSR / CRC with programmable polynomial | repository | 2.0 kB |
| [jspe_eth_rx.v](../../../src/jspe_eth_rx.v) | 10BASE-T receiver: two samples per clock, DPLL, SFD, CRC, frame ring | repository | 6.9 kB |
| [jspe_eth_smp.v](../../../src/jspe_eth_smp.v) | Ethernet RX half-clock sampler | repository | 472 B |
| [jspe_eth_dpll.v](../../../src/jspe_eth_dpll.v) | one sample step of the 10BASE-T decoder | repository | 2.7 kB |
| [jspe_eth_crc.v](../../../src/jspe_eth_crc.v) | CRC-32, one bit per step | repository | 560 B |
| [RM_IHPSG13_1P_512x16_c2_bm_bist_bb.v](../../../src/RM_IHPSG13_1P_512x16_c2_bm_bist_bb.v) | port list of the IHP SRAM macro for synthesis | repository | 919 B |
