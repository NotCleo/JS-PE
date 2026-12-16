# 12 Power distribution network

**Tool:** OpenROAD (LibreLane 3.1.0rc1): `pdngen` with a project script

## Inputs

- Floorplan, `src/pdn_cfg.tcl` (straps to the SRAM supply pins), `FP_PDN_*` settings

## Outputs

- Power grid; no grid errors on VPWR or VGND

## Template files

| Template file | Here |
|---|---|
| `pdn_connectivity.rpt` | [reports/21-openroad-generatepdn.openroad-generatepdn.log](reports/21-openroad-generatepdn.openroad-generatepdn.log) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/21-openroad-generatepdn/openroad-generatepdn.log`) grid error files are empty; PSM reports all shapes connected (step 25) |
| `top.pdn.def` | CI artifact: 49389605957 / `GDS_logs/runs/wokwi/21-openroad-generatepdn/tt_um_notcleo_jspe.def` |
| `top.pdn.odb` | CI artifact: 49389605957 / `GDS_logs/runs/wokwi/21-openroad-generatepdn/tt_um_notcleo_jspe.odb` |

## Files in the repository

- [src/pdn_cfg.tcl](../../src/pdn_cfg.tcl)
- [src/config.json](../../src/config.json)

## Not copied (GitHub deletes artifacts about 90 days after the run)

- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/21-openroad-generatepdn/tt_um_notcleo_jspe.odb` (16.4 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/21-openroad-generatepdn/tt_um_notcleo_jspe.def` (5.3 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/21-openroad-generatepdn/VGND-grid-errors.rpt` (1 B)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/21-openroad-generatepdn/VPWR-grid-errors.rpt` (1 B)
