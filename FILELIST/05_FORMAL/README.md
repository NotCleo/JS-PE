# 05 Formal property checks

**Tool:** SymbiYosys (yosys)

## Inputs

- RTL in `src/` and the property files in `formal/`

## Outputs

- Proofs per block: [formal/RESULTS.md](../../formal/RESULTS.md); plan: [formal/PLAN.md](../../formal/PLAN.md)

## Files in the repository

- [formal/PLAN.md](../../formal/PLAN.md)
- [formal/RESULTS.md](../../formal/RESULTS.md)
- [formal/alu.sby](../../formal/alu.sby)
- [formal/arb.sby](../../formal/arb.sby)
- [formal/epins.sby](../../formal/epins.sby)
- [formal/equiv.sby](../../formal/equiv.sby)
- [formal/eth_rx.sby](../../formal/eth_rx.sby)
- [formal/feed.sby](../../formal/feed.sby)
- [formal/fifo.sby](../../formal/fifo.sby)
- [formal/lfsr.sby](../../formal/lfsr.sby)
- [formal/link.sby](../../formal/link.sby)
- [formal/mem.sby](../../formal/mem.sby)
- [formal/pins.sby](../../formal/pins.sby)
- [formal/seq.sby](../../formal/seq.sby)
- [formal/shift.sby](../../formal/shift.sby)
- [formal/sig.sby](../../formal/sig.sby)
- [formal/timer.sby](../../formal/timer.sby)
- [formal/top.sby](../../formal/top.sby)
- [formal/fv_alu.v](../../formal/fv_alu.v)
- [formal/fv_arb.v](../../formal/fv_arb.v)
- [formal/fv_epins.v](../../formal/fv_epins.v)
- [formal/fv_equiv.v](../../formal/fv_equiv.v)
- [formal/fv_eth_rx.v](../../formal/fv_eth_rx.v)
- [formal/fv_feed.v](../../formal/fv_feed.v)
- [formal/fv_fifo.v](../../formal/fv_fifo.v)
- [formal/fv_gap.vh](../../formal/fv_gap.vh)
- [formal/fv_lfsr.v](../../formal/fv_lfsr.v)
- [formal/fv_link.v](../../formal/fv_link.v)
- [formal/fv_link_env.vh](../../formal/fv_link_env.vh)
- [formal/fv_mem.v](../../formal/fv_mem.v)
- [formal/fv_pins.v](../../formal/fv_pins.v)
- [formal/fv_seq_dec.v](../../formal/fv_seq_dec.v)
- [formal/fv_seq_dut.vh](../../formal/fv_seq_dut.vh)
- [formal/fv_seq_evt.v](../../formal/fv_seq_evt.v)
- [formal/fv_seq_fetch.v](../../formal/fv_seq_fetch.v)
- [formal/fv_seq_wch.v](../../formal/fv_seq_wch.v)
- [formal/fv_shift.v](../../formal/fv_shift.v)
- [formal/fv_sig.v](../../formal/fv_sig.v)
- [formal/fv_sram.v](../../formal/fv_sram.v)
- [formal/fv_timer.v](../../formal/fv_timer.v)
- [formal/fv_top.v](../../formal/fv_top.v)
- [formal/jspe_fv_isa.vh](../../formal/jspe_fv_isa.vh)
- [formal/equiv_ties.txt](../../formal/equiv_ties.txt)
- [formal/mutants/alu.yaml](../../formal/mutants/alu.yaml)
- [formal/mutants/arb.yaml](../../formal/mutants/arb.yaml)
- [formal/mutants/epins.yaml](../../formal/mutants/epins.yaml)
- [formal/mutants/eth_rx.yaml](../../formal/mutants/eth_rx.yaml)
- [formal/mutants/feed.yaml](../../formal/mutants/feed.yaml)
- [formal/mutants/fifo.yaml](../../formal/mutants/fifo.yaml)
- [formal/mutants/lfsr.yaml](../../formal/mutants/lfsr.yaml)
- [formal/mutants/link.yaml](../../formal/mutants/link.yaml)
- [formal/mutants/mem.yaml](../../formal/mutants/mem.yaml)
- [formal/mutants/pins.yaml](../../formal/mutants/pins.yaml)
- [formal/mutants/seq.yaml](../../formal/mutants/seq.yaml)
- [formal/mutants/shift.yaml](../../formal/mutants/shift.yaml)
- [formal/mutants/sig.yaml](../../formal/mutants/sig.yaml)
- [formal/mutants/timer.yaml](../../formal/mutants/timer.yaml)
- [formal/mutants/top.yaml](../../formal/mutants/top.yaml)
- [scripts/formal_summary.py](../../scripts/formal_summary.py)
- [.github/workflows/verify.yaml](../../.github/workflows/verify.yaml)

## Notes

- `make formal B=<block>`. Not an output of the GDS run (verify workflow).
