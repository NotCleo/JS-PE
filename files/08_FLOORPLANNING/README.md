# 08 Floorplan

[Root README](../../README.md) · [files/](../README.md) · previous: [07_SYNTHESIS](../07_SYNTHESIS/README.md) · next: [09_TAP_ENDCAP_INSERTION](../09_TAP_ENDCAP_INSERTION/README.md)

Die 1724.16 x 710.64 um (8x4 tiles), core 1 208 173 um2, 186 rows, rows cut around the SRAM.

**Tool:** OpenROAD `initialize_floorplan`, row cutting

| file | what it is | in repo or link | size |
|---|---|---|---|
| `floorplan_area.rpt` | floorplan log: die and core area | in repo: [reports/13-openroad-floorplan.openroad-floorplan.log](reports/13-openroad-floorplan.openroad-floorplan.log), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/13-openroad-floorplan/openroad-floorplan.log` | 15.2 kB |
| `cutrows.log` | row cutting around the macro | in repo: [reports/18-openroad-cutrows.openroad-cutrows.log](reports/18-openroad-cutrows.openroad-cutrows.log), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/18-openroad-cutrows/openroad-cutrows.log` | 11.7 kB |
| `top.floorplan.def` | layout after floorplan (DEF) | Not copied: 3.7 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/13-openroad-floorplan/tt_um_notcleo_jspe.def` | 3.7 MB |
| `top.floorplan.odb` | layout after floorplan (OpenDB) | Not copied: 15.5 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/13-openroad-floorplan/tt_um_notcleo_jspe.odb` | 15.5 MB |
| `top.cutrows.def` | layout after row cutting (DEF) | Not copied: 3.7 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/18-openroad-cutrows/tt_um_notcleo_jspe.def` | 3.7 MB |
| `top.cutrows.odb` | layout after row cutting (OpenDB) | Not copied: 15.5 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/18-openroad-cutrows/tt_um_notcleo_jspe.odb` | 15.5 MB |
