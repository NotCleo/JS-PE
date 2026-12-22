# 04 Formal / properties and mutants

[Root README](../../../README.md) · [files/](../../README.md) · [04_FORMAL_VERIFICATION](../README.md)

The assertions per block, and the RTL mutants that test whether they catch bugs.

**Tool:** SymbiYosys; `scripts/mutate.py`

| file | what it is | in repo or link | size |
|---|---|---|---|
| `fv_alu.v` | properties: engine registers and ALU | in repo: [formal/fv_alu.v](../../../formal/fv_alu.v) | 10.0 kB |
| `fv_arb.v` | properties: memory arbiter | in repo: [formal/fv_arb.v](../../../formal/fv_arb.v) | 4.9 kB |
| `fv_epins.v` | properties: engine logical pins | in repo: [formal/fv_epins.v](../../../formal/fv_epins.v) | 6.7 kB |
| `fv_equiv.v` | equivalence miter | in repo: [formal/fv_equiv.v](../../../formal/fv_equiv.v) | 709 B |
| `fv_eth_rx.v` | properties: 10BASE-T receiver | in repo: [formal/fv_eth_rx.v](../../../formal/fv_eth_rx.v) | 12.6 kB |
| `fv_feed.v` | properties: memory feeder | in repo: [formal/fv_feed.v](../../../formal/fv_feed.v) | 6.0 kB |
| `fv_fifo.v` | properties: stream FIFO | in repo: [formal/fv_fifo.v](../../../formal/fv_fifo.v) | 3.9 kB |
| `fv_gap.vh` | slot-gap helper shared by the properties | in repo: [formal/fv_gap.vh](../../../formal/fv_gap.vh) | 977 B |
| `fv_lfsr.v` | properties: shared LFSR | in repo: [formal/fv_lfsr.v](../../../formal/fv_lfsr.v) | 4.1 kB |
| `fv_link.v` | properties: host link | in repo: [formal/fv_link.v](../../../formal/fv_link.v) | 18.4 kB |
| `fv_link_env.vh` | host link environment assumptions | in repo: [formal/fv_link_env.vh](../../../formal/fv_link_env.vh) | 387 B |
| `fv_mem.v` | properties: memory | in repo: [formal/fv_mem.v](../../../formal/fv_mem.v) | 1.2 kB |
| `fv_pins.v` | properties: pin plane | in repo: [formal/fv_pins.v](../../../formal/fv_pins.v) | 7.5 kB |
| `fv_seq_dec.v` | properties: sequencer decoder | in repo: [formal/fv_seq_dec.v](../../../formal/fv_seq_dec.v) | 3.7 kB |
| `fv_seq_dut.vh` | sequencer instance and exposed signals | in repo: [formal/fv_seq_dut.vh](../../../formal/fv_seq_dut.vh) | 2.9 kB |
| `fv_seq_evt.v` | properties: sequencer events and overrun | in repo: [formal/fv_seq_evt.v](../../../formal/fv_seq_evt.v) | 6.7 kB |
| `fv_seq_fetch.v` | properties: sequencer fetch | in repo: [formal/fv_seq_fetch.v](../../../formal/fv_seq_fetch.v) | 8.7 kB |
| `fv_seq_wch.v` | properties: watchers, trap, halt | in repo: [formal/fv_seq_wch.v](../../../formal/fv_seq_wch.v) | 9.3 kB |
| `fv_shift.v` | properties: shifter | in repo: [formal/fv_shift.v](../../../formal/fv_shift.v) | 8.9 kB |
| `fv_sig.v` | properties: signal flags | in repo: [formal/fv_sig.v](../../../formal/fv_sig.v) | 2.6 kB |
| `fv_sram.v` | formal stand-in for the SRAM wrapper | in repo: [formal/fv_sram.v](../../../formal/fv_sram.v) | 1.3 kB |
| `fv_timer.v` | properties: timer | in repo: [formal/fv_timer.v](../../../formal/fv_timer.v) | 8.6 kB |
| `fv_top.v` | properties: top module | in repo: [formal/fv_top.v](../../../formal/fv_top.v) | 5.0 kB |
| `jspe_fv_isa.vh` | generated decoder predicate from `isa.yaml` | in repo: [formal/jspe_fv_isa.vh](../../../formal/jspe_fv_isa.vh) | 4.5 kB |
| `mutants/alu.yaml` | mutants: engine registers and ALU | in repo: [formal/mutants/alu.yaml](../../../formal/mutants/alu.yaml) | 2.1 kB |
| `mutants/arb.yaml` | mutants: memory arbiter | in repo: [formal/mutants/arb.yaml](../../../formal/mutants/arb.yaml) | 1.3 kB |
| `mutants/epins.yaml` | mutants: engine logical pins | in repo: [formal/mutants/epins.yaml](../../../formal/mutants/epins.yaml) | 2.9 kB |
| `mutants/eth_rx.yaml` | mutants: 10BASE-T receiver | in repo: [formal/mutants/eth_rx.yaml](../../../formal/mutants/eth_rx.yaml) | 5.2 kB |
| `mutants/feed.yaml` | mutants: memory feeder | in repo: [formal/mutants/feed.yaml](../../../formal/mutants/feed.yaml) | 3.0 kB |
| `mutants/fifo.yaml` | mutants: stream FIFO | in repo: [formal/mutants/fifo.yaml](../../../formal/mutants/fifo.yaml) | 1.7 kB |
| `mutants/lfsr.yaml` | mutants: shared LFSR | in repo: [formal/mutants/lfsr.yaml](../../../formal/mutants/lfsr.yaml) | 1.5 kB |
| `mutants/link.yaml` | mutants: host link | in repo: [formal/mutants/link.yaml](../../../formal/mutants/link.yaml) | 5.8 kB |
| `mutants/mem.yaml` | mutants: memory | in repo: [formal/mutants/mem.yaml](../../../formal/mutants/mem.yaml) | 1.3 kB |
| `mutants/pins.yaml` | mutants: pin plane | in repo: [formal/mutants/pins.yaml](../../../formal/mutants/pins.yaml) | 2.4 kB |
| `mutants/seq.yaml` | mutants: sequencer | in repo: [formal/mutants/seq.yaml](../../../formal/mutants/seq.yaml) | 8.9 kB |
| `mutants/shift.yaml` | mutants: shifter | in repo: [formal/mutants/shift.yaml](../../../formal/mutants/shift.yaml) | 2.7 kB |
| `mutants/sig.yaml` | mutants: signal flags | in repo: [formal/mutants/sig.yaml](../../../formal/mutants/sig.yaml) | 1.5 kB |
| `mutants/timer.yaml` | mutants: timer | in repo: [formal/mutants/timer.yaml](../../../formal/mutants/timer.yaml) | 2.7 kB |
| `mutants/top.yaml` | mutants: top module | in repo: [formal/mutants/top.yaml](../../../formal/mutants/top.yaml) | 1.8 kB |
