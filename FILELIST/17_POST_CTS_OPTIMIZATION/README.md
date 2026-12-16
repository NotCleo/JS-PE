# 17 Post-CTS optimisation

**Tool:** OpenROAD (LibreLane 3.1.0rc1) resizer: `repair_timing` (setup, hold) and `repair_design` after global routing

## Inputs

- Clock tree; hold margin 0.1 ns, setup margin 0.05 ns

## Outputs

- 3 206 hold buffers; no setup violations; 618 more buffers after global routing (slew / cap / length)

## Template files

| Template file | Here |
|---|---|
| `post_cts_timing.rpt` | [reports/38-openroad-stamidpnr-2.ws.max.rpt](reports/38-openroad-stamidpnr-2.ws.max.rpt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/38-openroad-stamidpnr-2/ws.max.rpt`) [reports/38-openroad-stamidpnr-2.ws.min.rpt](reports/38-openroad-stamidpnr-2.ws.min.rpt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/38-openroad-stamidpnr-2/ws.min.rpt`) |
| `top.rsz_post_cts.def` | CI artifact: 49389605957 / `GDS_logs/runs/wokwi/37-openroad-resizertimingpostcts/tt_um_notcleo_jspe.def` |
| `top.rsz_post_cts.odb` | CI artifact: 49389605957 / `GDS_logs/runs/wokwi/37-openroad-resizertimingpostcts/tt_um_notcleo_jspe.odb` |

## More reports from run 49389605957

- [reports/37-openroad-resizertimingpostcts.openroad-resizertimingpostcts.log](reports/37-openroad-resizertimingpostcts.openroad-resizertimingpostcts.log): CI artifact: 49389605957 / GDS_logs/runs/wokwi/37-openroad-resizertimingpostcts/openroad-resizertimingpostcts.log
- [reports/41-openroad-repairdesignpostgrt.openroad-repairdesignpostgrt.log](reports/41-openroad-repairdesignpostgrt.openroad-repairdesignpostgrt.log): CI artifact: 49389605957 / GDS_logs/runs/wokwi/41-openroad-repairdesignpostgrt/openroad-repairdesignpostgrt.log

## Not copied (GitHub deletes artifacts about 90 days after the run)

- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/37-openroad-resizertimingpostcts/tt_um_notcleo_jspe.odb` (16.4 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/37-openroad-resizertimingpostcts/tt_um_notcleo_jspe.def` (6.6 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/41-openroad-repairdesignpostgrt/tt_um_notcleo_jspe.odb` (25.8 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/41-openroad-repairdesignpostgrt/tt_um_notcleo_jspe.def` (6.7 MB)
