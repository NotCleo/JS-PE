# 04 Formal / properties and mutants

[Root README](../../../README.md) · [files/](../../README.md) · [04_FORMAL_VERIFICATION](../README.md)

- The properties of each block, and the planted errors that test them.
- Tool: SymbiYosys, `scripts/mutate.py`.

| File | What it is | Where | Size |
|---|---|---|---|
| [fv_alu.v](../../../formal/fv_alu.v) | properties: engine registers and ALU | repository | 10.0 kB |
| [fv_arb.v](../../../formal/fv_arb.v) | properties: memory arbiter | repository | 4.9 kB |
| [fv_epins.v](../../../formal/fv_epins.v) | properties: engine logical pins | repository | 6.7 kB |
| [fv_equiv.v](../../../formal/fv_equiv.v) | equivalence miter | repository | 709 B |
| [fv_eth_rx.v](../../../formal/fv_eth_rx.v) | properties: 10BASE-T receiver | repository | 12.6 kB |
| [fv_feed.v](../../../formal/fv_feed.v) | properties: memory feeder | repository | 6.0 kB |
| [fv_fifo.v](../../../formal/fv_fifo.v) | properties: stream FIFO | repository | 3.9 kB |
| [fv_gap.vh](../../../formal/fv_gap.vh) | slot-gap helper shared by the properties | repository | 977 B |
| [fv_lfsr.v](../../../formal/fv_lfsr.v) | properties: shared LFSR | repository | 4.1 kB |
| [fv_link.v](../../../formal/fv_link.v) | properties: host link | repository | 18.4 kB |
| [fv_link_env.vh](../../../formal/fv_link_env.vh) | host link environment assumptions | repository | 387 B |
| [fv_mem.v](../../../formal/fv_mem.v) | properties: memory | repository | 1.2 kB |
| [fv_pins.v](../../../formal/fv_pins.v) | properties: pin plane | repository | 7.5 kB |
| [fv_seq_dec.v](../../../formal/fv_seq_dec.v) | properties: sequencer decoder | repository | 3.7 kB |
| [fv_seq_dut.vh](../../../formal/fv_seq_dut.vh) | sequencer instance and exposed signals | repository | 2.9 kB |
| [fv_seq_evt.v](../../../formal/fv_seq_evt.v) | properties: sequencer events and overrun | repository | 6.7 kB |
| [fv_seq_fetch.v](../../../formal/fv_seq_fetch.v) | properties: sequencer fetch | repository | 8.7 kB |
| [fv_seq_wch.v](../../../formal/fv_seq_wch.v) | properties: watchers, trap, halt | repository | 9.3 kB |
| [fv_shift.v](../../../formal/fv_shift.v) | properties: shifter | repository | 8.9 kB |
| [fv_sig.v](../../../formal/fv_sig.v) | properties: signal flags | repository | 2.6 kB |
| [fv_sram.v](../../../formal/fv_sram.v) | formal stand-in for the SRAM wrapper | repository | 1.3 kB |
| [fv_timer.v](../../../formal/fv_timer.v) | properties: timer | repository | 8.6 kB |
| [fv_top.v](../../../formal/fv_top.v) | properties: top module | repository | 5.0 kB |
| [jspe_fv_isa.vh](../../../formal/jspe_fv_isa.vh) | generated decoder predicate from `isa.yaml` | repository | 4.5 kB |
| [mutants/alu.yaml](../../../formal/mutants/alu.yaml) | mutants: engine registers and ALU | repository | 2.1 kB |
| [mutants/arb.yaml](../../../formal/mutants/arb.yaml) | mutants: memory arbiter | repository | 1.3 kB |
| [mutants/epins.yaml](../../../formal/mutants/epins.yaml) | mutants: engine logical pins | repository | 2.9 kB |
| [mutants/eth_rx.yaml](../../../formal/mutants/eth_rx.yaml) | mutants: 10BASE-T receiver | repository | 5.2 kB |
| [mutants/feed.yaml](../../../formal/mutants/feed.yaml) | mutants: memory feeder | repository | 3.0 kB |
| [mutants/fifo.yaml](../../../formal/mutants/fifo.yaml) | mutants: stream FIFO | repository | 1.7 kB |
| [mutants/lfsr.yaml](../../../formal/mutants/lfsr.yaml) | mutants: shared LFSR | repository | 1.5 kB |
| [mutants/link.yaml](../../../formal/mutants/link.yaml) | mutants: host link | repository | 5.8 kB |
| [mutants/mem.yaml](../../../formal/mutants/mem.yaml) | mutants: memory | repository | 1.3 kB |
| [mutants/pins.yaml](../../../formal/mutants/pins.yaml) | mutants: pin plane | repository | 2.4 kB |
| [mutants/seq.yaml](../../../formal/mutants/seq.yaml) | mutants: sequencer | repository | 8.9 kB |
| [mutants/shift.yaml](../../../formal/mutants/shift.yaml) | mutants: shifter | repository | 2.7 kB |
| [mutants/sig.yaml](../../../formal/mutants/sig.yaml) | mutants: signal flags | repository | 1.5 kB |
| [mutants/timer.yaml](../../../formal/mutants/timer.yaml) | mutants: timer | repository | 2.7 kB |
| [mutants/top.yaml](../../../formal/mutants/top.yaml) | mutants: top module | repository | 1.8 kB |
