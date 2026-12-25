# 13 Global placement

[Root README](../../README.md) · [files/](../README.md) · previous: [12_PDN_GENERATION](../12_PDN_GENERATION/README.md) · next: [14_PRE_CTS_OPTIMIZATION](../14_PRE_CTS_OPTIMIZATION/README.md)

- Finds a rough position for every cell, close to the cells it is wired to.
- Result: placed with a target density of 60 %.
- Tool: OpenROAD `global_placement`.

| File | What it is | Where | Size |
|---|---|---|---|
| [hpwl_overflow.rpt](reports/28-openroad-globalplacement.openroad-globalplacement.log) | placement log: wire length and overflow | here | 41.4 kB |
| `top.gpl.def` | layout after global placement (DEF) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 5.6 MB |
| `top.gpl.odb` | layout after global placement (OpenDB) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 14.4 MB |
| `top.gpl.v` | netlist after global placement | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 2.9 MB |
| [config.json](../../src/config.json) | clock, repair margins, die size, SRAM position, excluded cells | repository | 6.3 kB |
