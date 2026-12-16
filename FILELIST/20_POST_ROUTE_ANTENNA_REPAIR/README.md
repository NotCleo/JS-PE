# 20 Antenna check and repair

**Tool:** OpenROAD (LibreLane 3.1.0rc1): `check_antennas`, diode insertion (`sg13cmos5l_antennanp`)

## Inputs

- Global routes, then the detailed routes

## Outputs

- 6 diodes inserted in repair; 0 violating nets and pins after detailed routing

## Template files

| Template file | Here |
|---|---|
| `post_drt_antenna.rpt` | [reports/47-openroad-checkantennas-1.antenna_summary.rpt](reports/47-openroad-checkantennas-1.antenna_summary.rpt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/47-openroad-checkantennas-1/reports/antenna_summary.rpt`) |
| `top.antenna.def` | diodes go in before detailed routing: CI artifact: 49389605957 / `GDS_logs/runs/wokwi/43-openroad-repairantennas/1-openroad-diodeinsertion/tt_um_notcleo_jspe.def` |
| `top.antenna.odb` | CI artifact: 49389605957 / `GDS_logs/runs/wokwi/43-openroad-repairantennas/1-openroad-diodeinsertion/tt_um_notcleo_jspe.odb` |

## More reports from run 49389605957

- [reports/40-openroad-checkantennas.antenna_summary.rpt](reports/40-openroad-checkantennas.antenna_summary.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/40-openroad-checkantennas/reports/antenna_summary.rpt
- [reports/43-openroad-repairantennas.openroad-diodeinsertion.log](reports/43-openroad-repairantennas.openroad-diodeinsertion.log): CI artifact: 49389605957 / GDS_logs/runs/wokwi/43-openroad-repairantennas/1-openroad-diodeinsertion/openroad-diodeinsertion.log
- [reports/43-openroad-repairantennas.antenna_summary.rpt](reports/43-openroad-repairantennas.antenna_summary.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/43-openroad-repairantennas/2-openroad-checkantennas/reports/antenna_summary.rpt
- [reports/47-openroad-checkantennas-1.antenna.rpt](reports/47-openroad-checkantennas-1.antenna.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/47-openroad-checkantennas-1/reports/antenna.rpt

## Not copied (GitHub deletes artifacts about 90 days after the run)

- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/43-openroad-repairantennas/1-openroad-diodeinsertion/tt_um_notcleo_jspe.odb` (26.1 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/43-openroad-repairantennas/1-openroad-diodeinsertion/tt_um_notcleo_jspe.def` (6.7 MB)
