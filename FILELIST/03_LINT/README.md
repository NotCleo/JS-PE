# 03 Lint

**Tool:** Verilator `--lint-only -Wall`

## Inputs

- `src/*.v`, `src/jspe_isa.vh`, PDK cell models (`LINTER_INCLUDE_PDK_MODELS`)

## Outputs

- 0 errors, 0 warnings, 0 timing constructs (`final/metrics.json`)

## Files in the repository

- [Makefile](../../Makefile): `make lint`, one block: `make lint B=<module>`
- [src/config.json](../../src/config.json)

## Reports copied from run 49389605957

- [reports/verilator-lint.log](reports/verilator-lint.log): CI artifact: 49389605957 / GDS_logs/runs/wokwi/01-verilator-lint/verilator-lint.log
