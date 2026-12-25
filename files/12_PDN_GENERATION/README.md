# 12 Power distribution network

[Root README](../../README.md) · [files/](../README.md) · previous: [11_MACRO_PLACEMENT](../11_MACRO_PLACEMENT/README.md) · next: [13_GLOBAL_PLACEMENT](../13_GLOBAL_PLACEMENT/README.md)

- Builds the metal grid that supplies the cells and the SRAM.
- Result: no grid errors on supply or ground.
- Tool: OpenROAD `pdngen` with [the project script](../../src/pdn_cfg.tcl).

| File | What it is | Where | Size |
|---|---|---|---|
| [pdn_connectivity.rpt](reports/21-openroad-generatepdn.openroad-generatepdn.log) | power grid log | here | 21.1 kB |
| [VPWR-grid-errors.rpt](reports/21-openroad-generatepdn.VPWR-grid-errors.rpt) | VPWR grid errors: empty | here | 1 B |
| [VGND-grid-errors.rpt](reports/21-openroad-generatepdn.VGND-grid-errors.rpt) | VGND grid errors: empty | here | 1 B |
| `top.pdn.def` | layout with the grid (DEF) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 5.3 MB |
| `top.pdn.odb` | layout with the grid (OpenDB) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 16.4 MB |
| [pdn_cfg.tcl](../../src/pdn_cfg.tcl) | power grid script | repository | 15.9 kB |
| [config.json](../../src/config.json) | clock, repair margins, die size, SRAM position, excluded cells | repository | 6.3 kB |
