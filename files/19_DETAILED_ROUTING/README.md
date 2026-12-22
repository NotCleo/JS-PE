# 19 Detailed routing

[Root README](../../README.md) · [files/](../README.md) · previous: [18_GLOBAL_ROUTING](../18_GLOBAL_ROUTING/README.md) · next: [20_POST_ROUTE_ANTENNA_REPAIR](../20_POST_ROUTE_ANTENNA_REPAIR/README.md)

Draws the wires: 1 443 653 um, 0 routing DRC errors.

**Tool:** OpenROAD TritonRoute

| file | what it is | in repo or link | size |
|---|---|---|---|
| `tritonroute_drc.rpt` | routing DRC report: empty, no violations | in repo: [reports/45-openroad-detailedrouting.tt_um_notcleo_jspe.drc](reports/45-openroad-detailedrouting.tt_um_notcleo_jspe.drc), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/45-openroad-detailedrouting/tt_um_notcleo_jspe.drc` | 0 B |
| `detailedrouting.log` | routing log with violations per iteration | in repo: [reports/45-openroad-detailedrouting.openroad-detailedrouting.log](reports/45-openroad-detailedrouting.openroad-detailedrouting.log), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/45-openroad-detailedrouting/openroad-detailedrouting.log` | 40.4 kB |
| `wire_lengths.csv` | wire length per net | in repo: [reports/51-odb-reportwirelength.wire_lengths.csv](reports/51-odb-reportwirelength.wire_lengths.csv), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/51-odb-reportwirelength/wire_lengths.csv` | 616.4 kB |
| `top.drt.def` | routed layout (DEF) | Not copied: 29.4 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/45-openroad-detailedrouting/tt_um_notcleo_jspe.def` | 29.4 MB |
| `top.drt.odb` | routed layout (OpenDB) | Not copied: 41.0 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/45-openroad-detailedrouting/tt_um_notcleo_jspe.odb` | 41.0 MB |
| `top.drt.v` | routed netlist | Not copied: 3.5 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/45-openroad-detailedrouting/tt_um_notcleo_jspe.nl.v` | 3.5 MB |
| `top.drt.pnl.v` | routed netlist with power pins | Not copied: 4.6 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/45-openroad-detailedrouting/tt_um_notcleo_jspe.pnl.v` | 4.6 MB |
