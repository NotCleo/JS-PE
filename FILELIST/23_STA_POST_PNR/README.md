# 23 Post-route STA and SDF

**Tool:** OpenSTA

## Inputs

- Final netlist, SPEF, SDC, liberty at slow 1.08 V 125 C, typical 1.20 V 25 C, fast 1.32 V -40 C

## Outputs

- Setup slack 2.059 / 6.194 / 6.045 ns (slow / typ / fast), hold 0.601 / 0.283 / 0.104 ns; 0 setup, hold, slew and cap violations
- SDF and timing model per corner

## Template files

| Template file | Here |
|---|---|
| `clock_skew_signoff.rpt` | [reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.skew.max.rpt](reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.skew.max.rpt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_slow_1p08V_125C/skew.max.rpt`) [reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.skew.min.rpt](reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.skew.min.rpt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_fast_1p32V_m40C/skew.min.rpt`) |
| `signoff_func_hold_min.rpt` | CI artifact: 49389605957 / `GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_fast_1p32V_m40C/min.rpt` [reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.ws.min.rpt](reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.ws.min.rpt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_fast_1p32V_m40C/ws.min.rpt`) |
| `signoff_func_setup_max.rpt` | CI artifact: 49389605957 / `GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_slow_1p08V_125C/max.rpt` [reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.ws.max.rpt](reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.ws.max.rpt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_slow_1p08V_125C/ws.max.rpt`) |
| `signoff_scan_shift_hold.rpt` | skipped: no scan |
| `top_fast.sdf` | CI artifact: 49389605957 / `GDS_logs/runs/wokwi/final/sdf/nom_fast_1p32V_m40C/tt_um_notcleo_jspe__nom_fast_1p32V_m40C.sdf` |
| `top_slow.sdf` | CI artifact: 49389605957 / `GDS_logs/runs/wokwi/final/sdf/nom_slow_1p08V_125C/tt_um_notcleo_jspe__nom_slow_1p08V_125C.sdf` |
| `top_typ.sdf` | CI artifact: 49389605957 / `GDS_logs/runs/wokwi/final/sdf/nom_typ_1p20V_25C/tt_um_notcleo_jspe__nom_typ_1p20V_25C.sdf` |

## More reports from run 49389605957

- [reports/56-openroad-stapostpnr.summary.rpt](reports/56-openroad-stapostpnr.summary.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/56-openroad-stapostpnr/summary.rpt
- [reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.ws.max.rpt](reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.ws.max.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_fast_1p32V_m40C/ws.max.rpt
- [reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.ws.max.rpt](reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.ws.max.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_typ_1p20V_25C/ws.max.rpt
- [reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.ws.min.rpt](reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.ws.min.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_slow_1p08V_125C/ws.min.rpt
- [reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.ws.min.rpt](reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.ws.min.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_typ_1p20V_25C/ws.min.rpt
- [reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.tns.max.rpt](reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.tns.max.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_fast_1p32V_m40C/tns.max.rpt
- [reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.tns.max.rpt](reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.tns.max.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_slow_1p08V_125C/tns.max.rpt
- [reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.tns.max.rpt](reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.tns.max.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_typ_1p20V_25C/tns.max.rpt
- [reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.tns.min.rpt](reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.tns.min.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_fast_1p32V_m40C/tns.min.rpt
- [reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.tns.min.rpt](reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.tns.min.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_slow_1p08V_125C/tns.min.rpt
- [reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.tns.min.rpt](reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.tns.min.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_typ_1p20V_25C/tns.min.rpt
- [reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.skew.max.rpt](reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.skew.max.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_fast_1p32V_m40C/skew.max.rpt
- [reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.skew.max.rpt](reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.skew.max.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_typ_1p20V_25C/skew.max.rpt
- [reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.skew.min.rpt](reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.skew.min.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_slow_1p08V_125C/skew.min.rpt
- [reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.skew.min.rpt](reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.skew.min.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_typ_1p20V_25C/skew.min.rpt
- [reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.violator_list.rpt](reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.violator_list.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_fast_1p32V_m40C/violator_list.rpt
- [reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.violator_list.rpt](reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.violator_list.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_slow_1p08V_125C/violator_list.rpt
- [reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.violator_list.rpt](reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.violator_list.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_typ_1p20V_25C/violator_list.rpt
- [reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.checks.rpt](reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.checks.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_fast_1p32V_m40C/checks.rpt
- [reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.checks.rpt](reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.checks.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_slow_1p08V_125C/checks.rpt
- [reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.checks.rpt](reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.checks.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_typ_1p20V_25C/checks.rpt
- [reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.clock.rpt](reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.clock.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_fast_1p32V_m40C/clock.rpt
- [reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.clock.rpt](reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.clock.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_slow_1p08V_125C/clock.rpt
- [reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.clock.rpt](reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.clock.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_typ_1p20V_25C/clock.rpt

## Not copied (GitHub deletes artifacts about 90 days after the run)

- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/final/sdf/nom_fast_1p32V_m40C/tt_um_notcleo_jspe__nom_fast_1p32V_m40C.sdf` (17.6 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/final/sdf/nom_slow_1p08V_125C/tt_um_notcleo_jspe__nom_slow_1p08V_125C.sdf` (17.6 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/final/sdf/nom_typ_1p20V_25C/tt_um_notcleo_jspe__nom_typ_1p20V_25C.sdf` (17.6 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/final/lib/nom_fast_1p32V_m40C/tt_um_notcleo_jspe__nom_fast_1p32V_m40C.lib` (37.8 kB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/final/lib/nom_slow_1p08V_125C/tt_um_notcleo_jspe__nom_slow_1p08V_125C.lib` (37.8 kB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/final/lib/nom_typ_1p20V_25C/tt_um_notcleo_jspe__nom_typ_1p20V_25C.lib` (37.8 kB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_fast_1p32V_m40C/max.rpt` (14.0 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_slow_1p08V_125C/max.rpt` (14.0 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_typ_1p20V_25C/max.rpt` (14.0 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_fast_1p32V_m40C/min.rpt` (6.4 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_slow_1p08V_125C/min.rpt` (6.4 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/56-openroad-stapostpnr/nom_typ_1p20V_25C/min.rpt` (6.4 MB)
