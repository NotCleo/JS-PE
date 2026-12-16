# 02 Lint

**Tool:** Verilator `--lint-only -Wall`

## Inputs

- `src/*.v`, `src/jspe_isa.vh`, PDK cell models (`LINTER_INCLUDE_PDK_MODELS`)

## Outputs

- 0 errors, 0 warnings, 0 timing constructs (`final/metrics.json`)

## Template files

| Template file | Here |
|---|---|
| `latch_and_loop_check.rpt` | [reports/06-yosys-synthesis.latch.rpt](reports/06-yosys-synthesis.latch.rpt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/06-yosys-synthesis/reports/latch.rpt`) [reports/06-yosys-synthesis.pre_synth_chk.rpt](reports/06-yosys-synthesis.pre_synth_chk.rpt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/06-yosys-synthesis/reports/pre_synth_chk.rpt`) |
| `verilator_lint.rpt` | [reports/01-verilator-lint.verilator-lint.log](reports/01-verilator-lint.verilator-lint.log) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/01-verilator-lint/verilator-lint.log`) |

## Files in the repository

- [Makefile](../../Makefile): `make lint`, one block: `make lint B=<module>`
- [src/config.json](../../src/config.json)
