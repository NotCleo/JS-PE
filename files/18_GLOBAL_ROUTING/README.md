# 18 Global routing

[Root README](../../README.md) · [files/](../README.md) · previous: [17_POST_CTS_OPTIMIZATION](../17_POST_CTS_OPTIMIZATION/README.md) · next: [19_DETAILED_ROUTING](../19_DETAILED_ROUTING/README.md)

Plans the routes: 29.8 % of routing resource used, 0 overflow.

**Tool:** OpenROAD FastRoute

| file | what it is | in repo or link | size |
|---|---|---|---|
| `grt_congestion.rpt` | global routing log with the congestion table | in repo: [reports/39-openroad-globalrouting.openroad-globalrouting.log](reports/39-openroad-globalrouting.openroad-globalrouting.log), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/39-openroad-globalrouting/openroad-globalrouting.log` | 14.3 kB |
| `top.guide` | route guides | Not copied: 8.8 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/39-openroad-globalrouting/after_grt.guide` | 8.8 MB |
| `after_repair.guide` | route guides after the step 17 repair | Not copied: 8.9 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/41-openroad-repairdesignpostgrt/after_grt.guide` | 8.9 MB |
| `top.grt.def` | layout after global routing (DEF) | Not copied: 6.6 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/39-openroad-globalrouting/tt_um_notcleo_jspe.def` | 6.6 MB |
| `top.grt.odb` | layout after global routing (OpenDB) | Not copied: 25.5 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/39-openroad-globalrouting/tt_um_notcleo_jspe.odb` | 25.5 MB |
