# 23 Post-route STA and SDF

[Root README](../../README.md) · [files/](../README.md) · previous: [22_PARASITIC_EXTRACTION](../22_PARASITIC_EXTRACTION/README.md) · next: [24_POST_LAYOUT_GLS](../24_POST_LAYOUT_GLS/README.md)

- Checks every timing path of the finished layout at three corners.
- Setup slack: 2.059 ns slow, 6.194 ns typical, 6.045 ns fast.
- Hold slack: 0.601 ns slow, 0.283 ns typical, 0.104 ns fast.
- Violations: none for setup, hold, slew and capacitance.
- Tool: OpenSTA.

| File | What it is | Where | Size |
|---|---|---|---|
| [summary.rpt](reports/56-openroad-stapostpnr.summary.rpt) | slack and violation summary of all corners | here | 2.6 kB |
| [ws.max.rpt](reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.ws.max.rpt) | worst setup slack, slow corner | here | 213 B |
| [ws.min.rpt](reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.ws.min.rpt) | worst hold slack, slow corner | here | 213 B |
| [tns.max.rpt](reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.tns.max.rpt) | total negative setup slack, slow corner | here | 208 B |
| [tns.min.rpt](reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.tns.min.rpt) | total negative hold slack, slow corner | here | 207 B |
| [clock_skew_signoff.rpt](reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.skew.max.rpt) | setup clock skew, slow corner | here | 432 B |
| [skew.min.rpt](reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.skew.min.rpt) | hold clock skew, slow corner | here | 426 B |
| [violator_list.rpt](reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.violator_list.rpt) | violating paths, slow corner | here | 168 B |
| [checks.rpt](reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.checks.rpt) | slew, capacitance, fanout and timing checks, slow corner | here | 20.1 kB |
| [clock.rpt](reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.clock.rpt) | clock report, slow corner | here | 1.7 kB |
| `signoff_func_setup_max.rpt` | setup paths, slow corner | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 14.0 MB |
| `min.rpt` | hold paths, slow corner | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 6.4 MB |
| [ws.max.rpt](reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.ws.max.rpt) | worst setup slack, typical corner | here | 210 B |
| [ws.min.rpt](reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.ws.min.rpt) | worst hold slack, typical corner | here | 211 B |
| [tns.max.rpt](reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.tns.max.rpt) | total negative setup slack, typical corner | here | 206 B |
| [tns.min.rpt](reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.tns.min.rpt) | total negative hold slack, typical corner | here | 205 B |
| [skew.max.rpt](reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.skew.max.rpt) | setup clock skew, typical corner | here | 430 B |
| [skew.min.rpt](reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.skew.min.rpt) | hold clock skew, typical corner | here | 424 B |
| [violator_list.rpt](reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.violator_list.rpt) | violating paths, typical corner | here | 168 B |
| [checks.rpt](reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.checks.rpt) | slew, capacitance, fanout and timing checks, typical corner | here | 6.1 kB |
| [clock.rpt](reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.clock.rpt) | clock report, typical corner | here | 1.7 kB |
| `max.rpt` | setup paths, typical corner | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 14.0 MB |
| `min.rpt` | hold paths, typical corner | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 6.4 MB |
| [ws.max.rpt](reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.ws.max.rpt) | worst setup slack, fast corner | here | 213 B |
| [ws.min.rpt](reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.ws.min.rpt) | worst hold slack, fast corner | here | 214 B |
| [tns.max.rpt](reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.tns.max.rpt) | total negative setup slack, fast corner | here | 208 B |
| [tns.min.rpt](reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.tns.min.rpt) | total negative hold slack, fast corner | here | 207 B |
| [skew.max.rpt](reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.skew.max.rpt) | setup clock skew, fast corner | here | 432 B |
| [clock_skew_signoff.rpt](reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.skew.min.rpt) | hold clock skew, fast corner | here | 426 B |
| [violator_list.rpt](reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.violator_list.rpt) | violating paths, fast corner | here | 168 B |
| [checks.rpt](reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.checks.rpt) | slew, capacitance, fanout and timing checks, fast corner | here | 6.1 kB |
| [clock.rpt](reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.clock.rpt) | clock report, fast corner | here | 1.7 kB |
| `max.rpt` | setup paths, fast corner | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 14.0 MB |
| `signoff_func_hold_min.rpt` | hold paths, fast corner | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 6.4 MB |
| `top_slow.sdf` | back-annotation delays, slow corner | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 17.6 MB |
| `tt_um_notcleo_jspe__nom_slow_1p08V_125C.lib` | extracted timing model of the design, slow corner | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 37.8 kB |
| `top_typ.sdf` | back-annotation delays, typical corner | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 17.6 MB |
| `tt_um_notcleo_jspe__nom_typ_1p20V_25C.lib` | extracted timing model of the design, typical corner | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 37.8 kB |
| `top_fast.sdf` | back-annotation delays, fast corner | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 17.6 MB |
| `tt_um_notcleo_jspe__nom_fast_1p32V_m40C.lib` | extracted timing model of the design, fast corner | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 37.8 kB |
| `signoff_scan_shift_hold.rpt` | scan shift hold: the design has no scan | no file |  |
