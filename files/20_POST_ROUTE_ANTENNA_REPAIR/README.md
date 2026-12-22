# 20 Antenna check and repair

[Root README](../../README.md) · [files/](../README.md) · previous: [19_DETAILED_ROUTING](../19_DETAILED_ROUTING/README.md) · next: [21_FILLER_DECAP_INSERTION](../21_FILLER_DECAP_INSERTION/README.md)

Inserts 6 diodes (`sg13cmos5l_antennanp`) before detailed routing; 0 violating nets and pins after it.

**Tool:** OpenROAD `check_antennas`, diode insertion

| file | what it is | in repo or link | size |
|---|---|---|---|
| `post_drt_antenna.rpt` | antenna summary after detailed routing | in repo: [reports/47-openroad-checkantennas-1.antenna_summary.rpt](reports/47-openroad-checkantennas-1.antenna_summary.rpt), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/47-openroad-checkantennas-1/reports/antenna_summary.rpt` | 518 B |
| `post_drt_antenna_detail.rpt` | antenna detail after detailed routing | in repo: [reports/47-openroad-checkantennas-1.antenna.rpt](reports/47-openroad-checkantennas-1.antenna.rpt), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/47-openroad-checkantennas-1/reports/antenna.rpt` | 80 B |
| `pre_repair_antenna.rpt` | antenna summary before repair | in repo: [reports/40-openroad-checkantennas.antenna_summary.rpt](reports/40-openroad-checkantennas.antenna_summary.rpt), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/40-openroad-checkantennas/reports/antenna_summary.rpt` | 1.5 kB |
| `post_repair_antenna.rpt` | antenna summary after diode insertion | in repo: [reports/43-openroad-repairantennas.antenna_summary.rpt](reports/43-openroad-repairantennas.antenna_summary.rpt), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/43-openroad-repairantennas/2-openroad-checkantennas/reports/antenna_summary.rpt` | 518 B |
| `diodeinsertion.log` | diode insertion log | in repo: [reports/43-openroad-repairantennas.openroad-diodeinsertion.log](reports/43-openroad-repairantennas.openroad-diodeinsertion.log), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/43-openroad-repairantennas/1-openroad-diodeinsertion/openroad-diodeinsertion.log` | 12.3 kB |
| `top.antenna.def` | layout with diodes (DEF) | Not copied: 6.7 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/43-openroad-repairantennas/1-openroad-diodeinsertion/tt_um_notcleo_jspe.def` | 6.7 MB |
| `top.antenna.odb` | layout with diodes (OpenDB) | Not copied: 26.1 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/43-openroad-repairantennas/1-openroad-diodeinsertion/tt_um_notcleo_jspe.odb` | 26.1 MB |
