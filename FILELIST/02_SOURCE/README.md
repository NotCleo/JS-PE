# 02 RTL source

**Tool:** Verilog-2005 by hand; `sw/gen_isa.py` generates the ISA header

## Inputs

- Specs in `docs/spec/` (requirements, architecture, ISA, pins, host interface)
- `docs/spec/isa.yaml`, the machine-readable instruction set

## Outputs

- Verilog in `src/`, frozen at tag rtl-freeze (2387fee)

## Files in the repository

- [info.yaml](../../info.yaml)
- [src/RM_IHPSG13_1P_512x16_c2_bm_bist_bb.v](../../src/RM_IHPSG13_1P_512x16_c2_bm_bist_bb.v)
- [src/jspe_alu.v](../../src/jspe_alu.v)
- [src/jspe_arb.v](../../src/jspe_arb.v)
- [src/jspe_engine.v](../../src/jspe_engine.v)
- [src/jspe_epins.v](../../src/jspe_epins.v)
- [src/jspe_eth_crc.v](../../src/jspe_eth_crc.v)
- [src/jspe_eth_dpll.v](../../src/jspe_eth_dpll.v)
- [src/jspe_eth_rx.v](../../src/jspe_eth_rx.v)
- [src/jspe_eth_smp.v](../../src/jspe_eth_smp.v)
- [src/jspe_feed.v](../../src/jspe_feed.v)
- [src/jspe_fifo.v](../../src/jspe_fifo.v)
- [src/jspe_lfsr.v](../../src/jspe_lfsr.v)
- [src/jspe_link.v](../../src/jspe_link.v)
- [src/jspe_mem.v](../../src/jspe_mem.v)
- [src/jspe_pins.v](../../src/jspe_pins.v)
- [src/jspe_seq.v](../../src/jspe_seq.v)
- [src/jspe_shift.v](../../src/jspe_shift.v)
- [src/jspe_sig.v](../../src/jspe_sig.v)
- [src/jspe_timer.v](../../src/jspe_timer.v)
- [src/tt_um_notcleo_jspe.v](../../src/tt_um_notcleo_jspe.v)
- [src/jspe_isa.vh](../../src/jspe_isa.vh)
- [sw/gen_isa.py](../../sw/gen_isa.py)
- [docs/spec/isa.yaml](../../docs/spec/isa.yaml)
- [docs/spec/REQUIREMENTS.md](../../docs/spec/REQUIREMENTS.md)
- [docs/spec/ARCH.md](../../docs/spec/ARCH.md)
- [docs/spec/ISA.md](../../docs/spec/ISA.md)
- [docs/spec/PINS.md](../../docs/spec/PINS.md)
- [docs/spec/HOSTIF.md](../../docs/spec/HOSTIF.md)

## Not copied (GitHub deletes artifacts about 90 days after the run)

- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `tt_submission/src/tt_um_notcleo_jspe.v` (8.9 kB)

## Notes

- The run's `src/` copy (in `tt_submission` and `precheck_reports` paths) is what was hardened.
