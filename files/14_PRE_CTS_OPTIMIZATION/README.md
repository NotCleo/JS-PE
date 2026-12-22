# 14 Pre-CTS optimisation

[Root README](../../README.md) · [files/](../README.md) · previous: [13_GLOBAL_PLACEMENT](../13_GLOBAL_PLACEMENT/README.md) · next: [15_DETAILED_PLACEMENT](../15_DETAILED_PLACEMENT/README.md)

Buffering and sizing before the clock tree: 17 input buffers and 2 125 repair buffers (wire limit 200 um, slew / cap margins 50 %).

**Tool:** OpenROAD resizer `repair_design`; OpenSTA

| file | what it is | in repo or link | size |
|---|---|---|---|
| `pre_cts_timing.rpt` | worst setup slack before the repair | in repo: [reports/31-openroad-stamidpnr.ws.max.rpt](reports/31-openroad-stamidpnr.ws.max.rpt), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/31-openroad-stamidpnr/ws.max.rpt` | 289 B |
| `pre_cts_timing.rpt` | worst hold slack before the repair | in repo: [reports/31-openroad-stamidpnr.ws.min.rpt](reports/31-openroad-stamidpnr.ws.min.rpt), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/31-openroad-stamidpnr/ws.min.rpt` | 291 B |
| `tns.max.rpt` | total negative setup slack before the repair | in repo: [reports/31-openroad-stamidpnr.tns.max.rpt](reports/31-openroad-stamidpnr.tns.max.rpt), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/31-openroad-stamidpnr/tns.max.rpt` | 271 B |
| `max.rpt` | setup paths before the repair | Not copied: 4.9 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/31-openroad-stamidpnr/max.rpt` | 4.9 MB |
| `min.rpt` | hold paths before the repair | Not copied: 2.9 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/31-openroad-stamidpnr/min.rpt` | 2.9 MB |
| `repairdesign.log` | repair log | in repo: [reports/32-openroad-repairdesignpostgpl.openroad-repairdesignpostgpl.log](reports/32-openroad-repairdesignpostgpl.openroad-repairdesignpostgpl.log), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/32-openroad-repairdesignpostgpl/openroad-repairdesignpostgpl.log` | 19.4 kB |
| `top.rsz_pre_cts.def` | layout after the repair (DEF) | Not copied: 6.0 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/32-openroad-repairdesignpostgpl/tt_um_notcleo_jspe.def` | 6.0 MB |
| `top.rsz_pre_cts.odb` | layout after the repair (OpenDB) | Not copied: 15.1 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/32-openroad-repairdesignpostgpl/tt_um_notcleo_jspe.odb` | 15.1 MB |
| `config.json` | repair margins | in repo: [src/config.json](../../src/config.json) | 6.3 kB |
