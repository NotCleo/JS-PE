# 02 Lint

[Root README](../../README.md) · [files/](../README.md) · previous: [01_SOURCE_FILES](../01_SOURCE_FILES/README.md) · next: [03_FUNCTIONAL_VERIFICATION](../03_FUNCTIONAL_VERIFICATION/README.md)

Static checks of the RTL: 0 errors, 0 warnings in the GDS run.

**Tool:** Verilator `--lint-only -Wall`

**Run:** `make lint` and `make struct` (yosys: no latches, no combinational loops), each also with `MEM=flop`; each takes about a second.

| file | what it is | in repo or link | size |
|---|---|---|---|
| `verilator_lint.rpt` | Verilator lint log of the run | in repo: [reports/01-verilator-lint.verilator-lint.log](reports/01-verilator-lint.verilator-lint.log), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/01-verilator-lint/verilator-lint.log` | 290 B |
| `latch_and_loop_check.rpt` | yosys latch report | in repo: [reports/06-yosys-synthesis.latch.rpt](reports/06-yosys-synthesis.latch.rpt), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/06-yosys-synthesis/reports/latch.rpt` | 6.6 kB |
| `latch_and_loop_check.rpt` | yosys check before synthesis: loops, undriven nets | in repo: [reports/06-yosys-synthesis.pre_synth_chk.rpt](reports/06-yosys-synthesis.pre_synth_chk.rpt), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/06-yosys-synthesis/reports/pre_synth_chk.rpt` | 787 B |
| `Makefile` | local lint: `make lint`, one module `make lint B=<module>` | in repo: [Makefile](../../Makefile) | 15.1 kB |
| `config.json` | linter settings of the run | in repo: [src/config.json](../../src/config.json) | 6.3 kB |
