# 13 Global placement

**Tool:** OpenROAD (LibreLane 3.1.0rc1): `global_placement` (timing driven)

## Inputs

- Floorplan with PDN and pins; `PL_TARGET_DENSITY_PCT` 60, `PL_TIMING_DRIVEN` 1

## Outputs

- Cell locations before legalisation

## Template files

| Template file | Here |
|---|---|
| `hpwl_overflow.rpt` | [reports/28-openroad-globalplacement.openroad-globalplacement.log](reports/28-openroad-globalplacement.openroad-globalplacement.log) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/28-openroad-globalplacement/openroad-globalplacement.log`) |
| `top.gpl.def` | CI artifact: 49389605957 / `GDS_logs/runs/wokwi/28-openroad-globalplacement/tt_um_notcleo_jspe.def` |
| `top.gpl.odb` | CI artifact: 49389605957 / `GDS_logs/runs/wokwi/28-openroad-globalplacement/tt_um_notcleo_jspe.odb` |

## Files in the repository

- [src/config.json](../../src/config.json)

## Not copied (GitHub deletes artifacts about 90 days after the run)

- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/28-openroad-globalplacement/tt_um_notcleo_jspe.odb` (14.4 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/28-openroad-globalplacement/tt_um_notcleo_jspe.def` (5.6 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/28-openroad-globalplacement/tt_um_notcleo_jspe.nl.v` (2.9 MB)
