# 21 Fill and decap insertion

[Root README](../../README.md) · [files/](../README.md) · previous: [20_POST_ROUTE_ANTENNA_REPAIR](../20_POST_ROUTE_ANTENNA_REPAIR/README.md) · next: [22_PARASITIC_EXTRACTION](../22_PARASITIC_EXTRACTION/README.md)

Fills the empty sites: 74 055 filler and decap instances.

**Tool:** OpenROAD `filler_placement`

| file | what it is | in repo or link | size |
|---|---|---|---|
| `fillinsertion.log` | fill log | in repo: [reports/53-openroad-fillinsertion.openroad-fillinsertion.log](reports/53-openroad-fillinsertion.openroad-fillinsertion.log), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/53-openroad-fillinsertion/openroad-fillinsertion.log` | 12.3 kB |
| `cell.rpt` | instances per cell | in repo: [reports/54-odb-cellfrequencytables.cell.rpt](reports/54-odb-cellfrequencytables.cell.rpt), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/54-odb-cellfrequencytables/cell.rpt` | 10.8 kB |
| `cell_function.rpt` | instances per cell function | in repo: [reports/54-odb-cellfrequencytables.cell_function.rpt](reports/54-odb-cellfrequencytables.cell_function.rpt), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/54-odb-cellfrequencytables/cell_function.rpt` | 1.8 kB |
| `top.filled.def` | filled layout (DEF) | Not copied: 35.7 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/53-openroad-fillinsertion/tt_um_notcleo_jspe.def` | 35.7 MB |
| `top.filled.odb` | filled layout (OpenDB) | Not copied: 58.2 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/53-openroad-fillinsertion/tt_um_notcleo_jspe.odb` | 58.2 MB |
| `top.pnl.v` | netlist with power pins after fill | Not copied: 9.4 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/53-openroad-fillinsertion/tt_um_notcleo_jspe.pnl.v` | 9.4 MB |
| `final.nl.v` | final netlist | Not copied: 6.4 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/final/nl/tt_um_notcleo_jspe.nl.v` | 6.4 MB |
| `final.pnl.v` | final netlist with power pins | Not copied: 9.4 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/final/pnl/tt_um_notcleo_jspe.pnl.v` | 9.4 MB |
