# 13 Global placement

[Root README](../../README.md) · [files/](../README.md) · previous: [12_PDN_GENERATION](../12_PDN_GENERATION/README.md) · next: [14_PRE_CTS_OPTIMIZATION](../14_PRE_CTS_OPTIMIZATION/README.md)

Timing-driven placement of the cells before legalisation (target density 60 %).

**Tool:** OpenROAD `global_placement`

| file | what it is | in repo or link | size |
|---|---|---|---|
| `hpwl_overflow.rpt` | placement log: wire length and overflow | in repo: [reports/28-openroad-globalplacement.openroad-globalplacement.log](reports/28-openroad-globalplacement.openroad-globalplacement.log), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/28-openroad-globalplacement/openroad-globalplacement.log` | 41.4 kB |
| `top.gpl.def` | layout after global placement (DEF) | Not copied: 5.6 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/28-openroad-globalplacement/tt_um_notcleo_jspe.def` | 5.6 MB |
| `top.gpl.odb` | layout after global placement (OpenDB) | Not copied: 14.4 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/28-openroad-globalplacement/tt_um_notcleo_jspe.odb` | 14.4 MB |
| `top.gpl.v` | netlist after global placement | Not copied: 2.9 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/28-openroad-globalplacement/tt_um_notcleo_jspe.nl.v` | 2.9 MB |
| `config.json` | `PL_TARGET_DENSITY_PCT`, `PL_TIMING_DRIVEN` | in repo: [src/config.json](../../src/config.json) | 6.3 kB |
