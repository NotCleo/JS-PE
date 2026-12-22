# 17 Post-CTS optimisation

[Root README](../../README.md) · [files/](../README.md) · previous: [16_CLOCK_TREE_SYNTHESIS](../16_CLOCK_TREE_SYNTHESIS/README.md) · next: [18_GLOBAL_ROUTING](../18_GLOBAL_ROUTING/README.md)

Timing repair: 3 206 hold buffers, no setup violations, 618 buffers after global routing (hold margin 0.1 ns, setup 0.05 ns).

**Tool:** OpenROAD resizer `repair_timing`, `repair_design`

| file | what it is | in repo or link | size |
|---|---|---|---|
| `post_cts_timing.rpt` | worst setup slack after repair | in repo: [reports/38-openroad-stamidpnr-2.ws.max.rpt](reports/38-openroad-stamidpnr-2.ws.max.rpt), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/38-openroad-stamidpnr-2/ws.max.rpt` | 289 B |
| `post_cts_timing.rpt` | worst hold slack after repair | in repo: [reports/38-openroad-stamidpnr-2.ws.min.rpt](reports/38-openroad-stamidpnr-2.ws.min.rpt), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/38-openroad-stamidpnr-2/ws.min.rpt` | 285 B |
| `resizertimingpostcts.log` | timing repair log | in repo: [reports/37-openroad-resizertimingpostcts.openroad-resizertimingpostcts.log](reports/37-openroad-resizertimingpostcts.openroad-resizertimingpostcts.log), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/37-openroad-resizertimingpostcts/openroad-resizertimingpostcts.log` | 39.9 kB |
| `repairdesignpostgrt.log` | repair log after global routing | in repo: [reports/41-openroad-repairdesignpostgrt.openroad-repairdesignpostgrt.log](reports/41-openroad-repairdesignpostgrt.openroad-repairdesignpostgrt.log), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/41-openroad-repairdesignpostgrt/openroad-repairdesignpostgrt.log` | 92.4 kB |
| `top.rsz_post_cts.def` | layout after timing repair (DEF) | Not copied: 6.6 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/37-openroad-resizertimingpostcts/tt_um_notcleo_jspe.def` | 6.6 MB |
| `top.rsz_post_cts.odb` | layout after timing repair (OpenDB) | Not copied: 16.4 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/37-openroad-resizertimingpostcts/tt_um_notcleo_jspe.odb` | 16.4 MB |
| `top.rsz_post_grt.def` | layout after the post-routing repair (DEF) | Not copied: 6.7 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/41-openroad-repairdesignpostgrt/tt_um_notcleo_jspe.def` | 6.7 MB |
| `top.rsz_post_grt.odb` | layout after the post-routing repair (OpenDB) | Not copied: 25.8 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/41-openroad-repairdesignpostgrt/tt_um_notcleo_jspe.odb` | 25.8 MB |
