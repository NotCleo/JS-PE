# 12 SRAM macro placement

**Tool:** LibreLane `Odb.ManualMacroPlacement`; OpenROAD (LibreLane 3.1.0rc1) macro check

## Inputs

- `MACROS` in `src/config.json`: `u_mem.u_sram` at 3.36, 18.9, orientation FS (pins up)

## Outputs

- The macro placed and fixed

## Files in the repository

- [src/config.json](../../src/config.json)
- [src/jspe_mem.v](../../src/jspe_mem.v)

## Reports copied from run 49389605957

- [reports/17-odb-manualmacroplacement.placement.cfg](reports/17-odb-manualmacroplacement.placement.cfg): CI artifact: 49389605957 / GDS_logs/runs/wokwi/17-odb-manualmacroplacement/placement.cfg
- [reports/17-odb-manualmacroplacement.odb-manualmacroplacement.log](reports/17-odb-manualmacroplacement.odb-manualmacroplacement.log): CI artifact: 49389605957 / GDS_logs/runs/wokwi/17-odb-manualmacroplacement/odb-manualmacroplacement.log
- [reports/11-openroad-checkmacroinstances.openroad-checkmacroinstances.log](reports/11-openroad-checkmacroinstances.openroad-checkmacroinstances.log): CI artifact: 49389605957 / GDS_logs/runs/wokwi/11-openroad-checkmacroinstances/openroad-checkmacroinstances.log

## Not copied (GitHub deletes artifacts about 90 days after the run)

- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/17-odb-manualmacroplacement/tt_um_notcleo_jspe.odb` (15.5 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/17-odb-manualmacroplacement/tt_um_notcleo_jspe.def` (3.7 MB)
