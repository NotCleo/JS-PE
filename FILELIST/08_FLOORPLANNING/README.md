# 08 Floorplan

**Tool:** OpenROAD (LibreLane 3.1.0rc1): `initialize_floorplan`, row cutting

## Inputs

- Synthesis netlist, die 1724.16 x 710.64 um (8x4 tiles)

## Outputs

- Core 2.88,3.78 to 1721.28,706.86 (1 208 173 um2), 186 rows; rows cut around the macro

## Template files

| Template file | Here |
|---|---|
| `floorplan_area.rpt` | [reports/13-openroad-floorplan.openroad-floorplan.log](reports/13-openroad-floorplan.openroad-floorplan.log) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/13-openroad-floorplan/openroad-floorplan.log`) |
| `top.floorplan.def` | CI artifact: 49389605957 / `GDS_logs/runs/wokwi/13-openroad-floorplan/tt_um_notcleo_jspe.def` |
| `top.floorplan.odb` | CI artifact: 49389605957 / `GDS_logs/runs/wokwi/13-openroad-floorplan/tt_um_notcleo_jspe.odb` |

## Files in the repository

- [src/config.json](../../src/config.json)

## More reports from run 49389605957

- [reports/18-openroad-cutrows.openroad-cutrows.log](reports/18-openroad-cutrows.openroad-cutrows.log): CI artifact: 49389605957 / GDS_logs/runs/wokwi/18-openroad-cutrows/openroad-cutrows.log

## Not copied (GitHub deletes artifacts about 90 days after the run)

- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/13-openroad-floorplan/tt_um_notcleo_jspe.odb` (15.5 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/13-openroad-floorplan/tt_um_notcleo_jspe.def` (3.7 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/18-openroad-cutrows/tt_um_notcleo_jspe.odb` (15.5 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/18-openroad-cutrows/tt_um_notcleo_jspe.def` (3.7 MB)
