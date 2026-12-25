# 02 Lint

[Root README](../../README.md) · [files/](../README.md) · previous: [01_SOURCE_FILES](../01_SOURCE_FILES/README.md) · next: [03_FUNCTIONAL_VERIFICATION](../03_FUNCTIONAL_VERIFICATION/README.md)

- Static checks of the RTL before anything is built.
- Result: 0 errors and 0 warnings.
- Tool: Verilator with `--lint-only -Wall`.
- Run: `make lint` and `make struct`, about a second each. The second finds latches and combinational loops.

| File | What it is | Where | Size |
|---|---|---|---|
| [verilator_lint.rpt](reports/01-verilator-lint.verilator-lint.log) | Verilator lint log of the run | here | 290 B |
| [latch_and_loop_check.rpt](reports/06-yosys-synthesis.latch.rpt) | yosys latch report | here | 6.6 kB |
| [latch_and_loop_check.rpt](reports/06-yosys-synthesis.pre_synth_chk.rpt) | yosys check before synthesis: loops, undriven nets | here | 787 B |
| [Makefile](../../Makefile) | local lint: `make lint`, one module `make lint B=<module>` | repository | 15.1 kB |
| [config.json](../../src/config.json) | clock, repair margins, die size, SRAM position, excluded cells | repository | 6.3 kB |
