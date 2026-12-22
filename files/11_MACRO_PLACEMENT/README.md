# 11 SRAM macro placement

[Root README](../../README.md) · [files/](../README.md) · previous: [10_IO_PLACEMENT](../10_IO_PLACEMENT/README.md) · next: [12_PDN_GENERATION](../12_PDN_GENERATION/README.md)

Places and fixes the SRAM `u_mem.u_sram` at 3.36, 18.9, orientation FS (pins up).

**Tool:** LibreLane `Odb.ManualMacroPlacement`; OpenROAD macro check

| file | what it is | in repo or link | size |
|---|---|---|---|
| `macro_halos.rpt` | macro check log; halo 2.0 x 0.48 um, no separate halo report | in repo: [reports/11-openroad-checkmacroinstances.openroad-checkmacroinstances.log](reports/11-openroad-checkmacroinstances.openroad-checkmacroinstances.log), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/11-openroad-checkmacroinstances/openroad-checkmacroinstances.log` | 10.7 kB |
| `placement.cfg` | macro position applied | in repo: [reports/17-odb-manualmacroplacement.placement.cfg](reports/17-odb-manualmacroplacement.placement.cfg), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/17-odb-manualmacroplacement/placement.cfg` | 26 B |
| `manualmacroplacement.log` | placement log | in repo: [reports/17-odb-manualmacroplacement.odb-manualmacroplacement.log](reports/17-odb-manualmacroplacement.odb-manualmacroplacement.log), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/17-odb-manualmacroplacement/odb-manualmacroplacement.log` | 220 B |
| `top.macro.def` | layout with the macro (DEF) | Not copied: 3.7 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/17-odb-manualmacroplacement/tt_um_notcleo_jspe.def` | 3.7 MB |
| `top.macro.odb` | layout with the macro (OpenDB) | Not copied: 15.5 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/17-odb-manualmacroplacement/tt_um_notcleo_jspe.odb` | 15.5 MB |
| `jspe_mem.v` | module that instantiates the macro | in repo: [src/jspe_mem.v](../../src/jspe_mem.v) | 1.1 kB |
| `config.json` | `MACROS` position | in repo: [src/config.json](../../src/config.json) | 6.3 kB |
