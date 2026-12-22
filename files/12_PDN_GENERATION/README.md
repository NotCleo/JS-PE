# 12 Power distribution network

[Root README](../../README.md) · [files/](../README.md) · previous: [11_MACRO_PLACEMENT](../11_MACRO_PLACEMENT/README.md) · next: [13_GLOBAL_PLACEMENT](../13_GLOBAL_PLACEMENT/README.md)

Power grid with straps to the SRAM supply pins; no grid errors on VPWR or VGND.

**Tool:** OpenROAD `pdngen` with a project script

| file | what it is | in repo or link | size |
|---|---|---|---|
| `pdn_connectivity.rpt` | power grid log | in repo: [reports/21-openroad-generatepdn.openroad-generatepdn.log](reports/21-openroad-generatepdn.openroad-generatepdn.log), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/21-openroad-generatepdn/openroad-generatepdn.log` | 21.1 kB |
| `VPWR-grid-errors.rpt` | VPWR grid errors: empty | in repo: [reports/21-openroad-generatepdn.VPWR-grid-errors.rpt](reports/21-openroad-generatepdn.VPWR-grid-errors.rpt), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/21-openroad-generatepdn/VPWR-grid-errors.rpt` | 1 B |
| `VGND-grid-errors.rpt` | VGND grid errors: empty | in repo: [reports/21-openroad-generatepdn.VGND-grid-errors.rpt](reports/21-openroad-generatepdn.VGND-grid-errors.rpt), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/21-openroad-generatepdn/VGND-grid-errors.rpt` | 1 B |
| `top.pdn.def` | layout with the grid (DEF) | Not copied: 5.3 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/21-openroad-generatepdn/tt_um_notcleo_jspe.def` | 5.3 MB |
| `top.pdn.odb` | layout with the grid (OpenDB) | Not copied: 16.4 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/21-openroad-generatepdn/tt_um_notcleo_jspe.odb` | 16.4 MB |
| `pdn_cfg.tcl` | power grid script | in repo: [src/pdn_cfg.tcl](../../src/pdn_cfg.tcl) | 15.9 kB |
| `config.json` | `FP_PDN_*` settings | in repo: [src/config.json](../../src/config.json) | 6.3 kB |
