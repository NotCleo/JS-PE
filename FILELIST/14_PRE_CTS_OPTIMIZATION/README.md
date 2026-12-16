# 14 Pre-CTS optimisation

**Tool:** OpenROAD (LibreLane 3.1.0rc1) resizer: `repair_design` (buffering, sizing); OpenSTA

## Inputs

- Global placement; wire length limit 200 um, slew / cap margins 50 %

## Outputs

- 17 input buffers and 2 125 repair buffers; mid-flow STA reports

## Template files

| Template file | Here |
|---|---|
| `pre_cts_timing.rpt` | STA just before the repair: [reports/31-openroad-stamidpnr.ws.max.rpt](reports/31-openroad-stamidpnr.ws.max.rpt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/31-openroad-stamidpnr/ws.max.rpt`) [reports/31-openroad-stamidpnr.ws.min.rpt](reports/31-openroad-stamidpnr.ws.min.rpt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/31-openroad-stamidpnr/ws.min.rpt`) |
| `top.rsz_pre_cts.def` | CI artifact: 49389605957 / `GDS_logs/runs/wokwi/32-openroad-repairdesignpostgpl/tt_um_notcleo_jspe.def` |
| `top.rsz_pre_cts.odb` | CI artifact: 49389605957 / `GDS_logs/runs/wokwi/32-openroad-repairdesignpostgpl/tt_um_notcleo_jspe.odb` |

## Files in the repository

- [src/config.json](../../src/config.json)

## More reports from run 49389605957

- [reports/32-openroad-repairdesignpostgpl.openroad-repairdesignpostgpl.log](reports/32-openroad-repairdesignpostgpl.openroad-repairdesignpostgpl.log): CI artifact: 49389605957 / GDS_logs/runs/wokwi/32-openroad-repairdesignpostgpl/openroad-repairdesignpostgpl.log
- [reports/31-openroad-stamidpnr.tns.max.rpt](reports/31-openroad-stamidpnr.tns.max.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/31-openroad-stamidpnr/tns.max.rpt

## Not copied (GitHub deletes artifacts about 90 days after the run)

- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/32-openroad-repairdesignpostgpl/tt_um_notcleo_jspe.odb` (15.1 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/32-openroad-repairdesignpostgpl/tt_um_notcleo_jspe.def` (6.0 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/31-openroad-stamidpnr/max.rpt` (4.9 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/31-openroad-stamidpnr/min.rpt` (2.9 MB)
