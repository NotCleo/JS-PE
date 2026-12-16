# 24 Post-layout gate-level simulation

**Tool:** Icarus Verilog + cocotb

## Inputs

- Final netlist (`tt_submission/tt_um_notcleo_jspe.v`), PDK cell and SRAM models; SDF of the slow corner for the timed runs

## Outputs

- Without delays, random power-up, in the GDS run: 167 pass, 0 fail (jobs gl_test, 6 shards)
- With the slow-corner SDF: 10 of 10 runs pass, 0 timing violations, sdf run [49666909540](https://github.com/NotCleo/JS-PE/actions/runs/49666909540), [docs/SDF_SIM.md](../../docs/SDF_SIM.md)

## Template files

| Template file | Here |
|---|---|
| `gls_func_pass_fail.rpt` | artifacts `gl-results-0` to `gl-results-5` of run 49389605957; timed runs in [docs/SDF_SIM.md](../../docs/SDF_SIM.md) |
| `gls_scan_pass_fail.rpt` | skipped: no scan |
| `tb_gls.sv` | [test/tb.v](../../test/tb.v) (`GATES=yes`) |
| `tb_scan_patterns.sv` | skipped: no scan |
| `top_func_pnr.vcd` | not kept; `make sdf` and `make power-vcd` make waveforms locally |

## Files in the repository

- [scripts/gl_netlist.py](../../scripts/gl_netlist.py): netlist by range reads
- [scripts/gl_all.py](../../scripts/gl_all.py)
- [test/gl_rand.v](../../test/gl_rand.v)
- [test/tb.v](../../test/tb.v)
- [test/Makefile](../../test/Makefile)
- [scripts/sdf_prep.py](../../scripts/sdf_prep.py): SDF rewrite for Icarus
- [scripts/sdf_log.py](../../scripts/sdf_log.py)
- [test/sdf_check.v](../../test/sdf_check.v)
- [test/sdf_cases.v](../../test/sdf_cases.v)
- [test/sdf_cases.sdf](../../test/sdf_cases.sdf)
- [.github/workflows/gds.yaml](../../.github/workflows/gds.yaml)
- [.github/workflows/sdf.yaml](../../.github/workflows/sdf.yaml)
- [docs/SDF_SIM.md](../../docs/SDF_SIM.md)

## Not copied (GitHub deletes artifacts about 90 days after the run)

- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `tt_submission/tt_submission/tt_um_notcleo_jspe.v` (6.4 MB)

## Notes

- Per-test results of the zero-delay runs: artifacts `gl-results-0` to `gl-results-5` of run [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) (one `<module>.<test>.xml` per test).
