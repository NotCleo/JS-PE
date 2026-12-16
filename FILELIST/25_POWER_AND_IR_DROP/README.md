# 25 Power and IR drop

**Tool:** OpenSTA `report_power`; OpenROAD PSM; activity-based: Icarus VCD + OpenSTA

## Inputs

- Final netlist, SPEF, power grid; for activity power, gate-level VCD windows

## Outputs

- Flow estimate 10.86 mW (typical); worst static IR drop 0.38 mV (VPWR), 0.29 mV (VGND)
- Activity-based power: [docs/POWER.md](../../docs/POWER.md), power run [49619252415](https://github.com/NotCleo/JS-PE/actions/runs/49619252415); hand estimate: [docs/IR_DROP.md](../../docs/IR_DROP.md)

## Template files

| Template file | Here |
|---|---|
| `dynamic_ir_drop.rpt` | not run: static IR drop only; activity power in [docs/POWER.md](../../docs/POWER.md) |
| `ir_drop_heatmap.csv` | CI artifact: 49389605957 / `GDS_logs/runs/wokwi/57-openroad-irdropreport/net-VPWR.csv` CI artifact: 49389605957 / `GDS_logs/runs/wokwi/57-openroad-irdropreport/net-VGND.csv` |
| `power_breakdown.rpt` | [reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.power.rpt](reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.power.rpt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_typ_1p20V_25C/power.rpt`) |
| `static_ir_drop.rpt` | [reports/57-openroad-irdropreport.irdrop.rpt](reports/57-openroad-irdropreport.irdrop.rpt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/57-openroad-irdropreport/irdrop.rpt`) |

## Files in the repository

- [docs/POWER.md](../../docs/POWER.md)
- [docs/IR_DROP.md](../../docs/IR_DROP.md)
- [scripts/power.tcl](../../scripts/power.tcl)
- [scripts/power_table.py](../../scripts/power_table.py)
- [scripts/vcd_window.py](../../scripts/vcd_window.py)
- [scripts/gds_file.py](../../scripts/gds_file.py)
- [test/power_gl.py](../../test/power_gl.py)
- [.github/workflows/power.yaml](../../.github/workflows/power.yaml)

## More reports from run 49389605957

- [reports/57-openroad-irdropreport.openroad-irdropreport.log](reports/57-openroad-irdropreport.openroad-irdropreport.log): CI artifact: 49389605957 / GDS_logs/runs/wokwi/57-openroad-irdropreport/openroad-irdropreport.log
- [reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.power.rpt](reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.power.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_fast_1p32V_m40C/power.rpt
- [reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.power.rpt](reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.power.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_slow_1p08V_125C/power.rpt

## Not copied (GitHub deletes artifacts about 90 days after the run)

- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/57-openroad-irdropreport/net-VGND.csv` (5.5 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/57-openroad-irdropreport/net-VPWR.csv` (5.5 MB)
