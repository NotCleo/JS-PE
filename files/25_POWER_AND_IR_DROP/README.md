# 25 Power and IR drop

[Root README](../../README.md) · [files/](../README.md) · previous: [24_POST_LAYOUT_GLS](../24_POST_LAYOUT_GLS/README.md) · next: [26_GDS_STREAMOUT_AND_FILL](../26_GDS_STREAMOUT_AND_FILL/README.md)

IR drop: hand estimate 4.2 % VDD + VSS worst (2.1 % per net; limit 5 %), [POWER](../../docs/POWER.md#ir-drop-hand-estimate-verif_plan-9); OpenROAD's PSM: 0.38 mV (VPWR), 0.29 mV (VGND), rails and vias only, optimistic. Power: flow estimate 10.86 mW (typical); with activity from real workloads 10.78 mW idle and 11.32 mW UART + SPI (typical, 50 MHz), [POWER](../../docs/POWER.md), final [power run](https://github.com/NotCleo/JS-PE/actions/runs/50610223642) on the Gate 2 netlist.

**Tool:** OpenSTA `report_power`; OpenROAD PSM; Icarus VCD + OpenSTA for activity power

| file | what it is | in repo or link | size |
|---|---|---|---|
| `power_breakdown.rpt` | power by group, slow corner | in repo: [reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.power.rpt](reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.power.rpt), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/56-openroad-stapostpnr/nom_slow_1p08V_125C/power.rpt` | 1.1 kB |
| `power_breakdown.rpt` | power by group, typical corner | in repo: [reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.power.rpt](reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.power.rpt), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/56-openroad-stapostpnr/nom_typ_1p20V_25C/power.rpt` | 1.1 kB |
| `power_breakdown.rpt` | power by group, fast corner | in repo: [reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.power.rpt](reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.power.rpt), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/56-openroad-stapostpnr/nom_fast_1p32V_m40C/power.rpt` | 1.1 kB |
| `static_ir_drop.rpt` | static IR drop summary | in repo: [reports/57-openroad-irdropreport.irdrop.rpt](reports/57-openroad-irdropreport.irdrop.rpt), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/57-openroad-irdropreport/irdrop.rpt` | 1.0 kB |
| `irdropreport.log` | IR drop log | in repo: [reports/57-openroad-irdropreport.openroad-irdropreport.log](reports/57-openroad-irdropreport.openroad-irdropreport.log), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/57-openroad-irdropreport/openroad-irdropreport.log` | 11.8 kB |
| `ir_drop_heatmap.csv` | VPWR voltage per node | Not copied: 5.5 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/57-openroad-irdropreport/net-VPWR.csv` | 5.5 MB |
| `ir_drop_heatmap.csv` | VGND voltage per node | Not copied: 5.5 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/57-openroad-irdropreport/net-VGND.csv` | 5.5 MB |
| `dynamic_ir_drop.rpt` | dynamic IR drop | no file: not run; only static IR drop | – |
| `POWER.md` | activity-based power, [power run](https://github.com/NotCleo/JS-PE/actions/runs/49619252415) | in repo: [docs/POWER.md](../../docs/POWER.md) | 3.6 kB |
| `POWER.md` | hand estimate of IR drop | in repo: [POWER](../../docs/POWER.md#ir-drop-hand-estimate-verif_plan-9) | 3.6 kB |
| `power.tcl` | OpenSTA power script | in repo: [scripts/power.tcl](../../scripts/power.tcl) | 947 B |
| `power_table.py` | table of the power reports | in repo: [scripts/power_table.py](../../scripts/power_table.py) | 1.8 kB |
| `vcd_window.py` | cuts the power window out of a VCD | in repo: [scripts/vcd_window.py](../../scripts/vcd_window.py) | 699 B |
| `gds_file.py` | fetches single files of a run artifact | in repo: [scripts/gds_file.py](../../scripts/gds_file.py) | 873 B |
| `power_gl.py` | activity windows for the power runs | in repo: [test/power_gl.py](../../test/power_gl.py) | 4.5 kB |
| `power.yaml` | CI workflow of the power runs | in repo: [.github/workflows/power.yaml](../../.github/workflows/power.yaml) | 3.6 kB |
