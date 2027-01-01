# 25 Power and IR drop

[Root README](../../README.md) · [files/](../README.md) · previous: [24_POST_LAYOUT_GLS](../24_POST_LAYOUT_GLS/README.md) · next: [26_GDS_STREAMOUT_AND_FILL](../26_GDS_STREAMOUT_AND_FILL/README.md)

- Estimates the power, and the voltage lost in the supply grid.
- Power at 50 MHz, typical corner: 10.78 mW idle, 11.32 mW with UART and SPI running.
- Supply drop: 0.81 mV at most (0.07 %, limit 5 %), with the tile fed at Tiny Tapeout's straps. The flow's own report has 0.38 mV, because it treats every stripe as ideal.
- How these are measured: [power](../../docs/15_power.md).
- Tool: OpenSTA, OpenROAD PSM, Icarus Verilog for the activity.

| File | What it is | Where | Size |
|---|---|---|---|
| [power_breakdown.rpt](reports/57-openroad-stapostpnr.nom_slow_1p08V_125C.power.rpt) | power by group, slow corner | here | 1.1 kB |
| [power_breakdown.rpt](reports/57-openroad-stapostpnr.nom_typ_1p20V_25C.power.rpt) | power by group, typical corner | here | 1.1 kB |
| [power_breakdown.rpt](reports/57-openroad-stapostpnr.nom_fast_1p32V_m40C.power.rpt) | power by group, fast corner | here | 1.1 kB |
| [static_ir_drop.rpt](reports/58-openroad-irdropreport.irdrop.rpt) | static IR drop summary | here | 1.0 kB |
| [irdropreport.log](reports/58-openroad-irdropreport.openroad-irdropreport.log) | IR drop log | here | 11.8 kB |
| `ir_drop_heatmap.csv` | VPWR voltage per node | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/52278803811/artifacts/18049176748) | 5.5 MB |
| `ir_drop_heatmap.csv` | VGND voltage per node | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/52278803811/artifacts/18049176748) | 5.5 MB |
| `dynamic_ir_drop.rpt` | dynamic IR drop: not run; only static IR drop | no file |  |
| [15_power.md](../../docs/15_power.md) | power from simulated activity ([power run](https://github.com/NotCleo/JS-PE/actions/runs/52238820059)), and the [IR drop](../../docs/15_power.md#ir-drop-verif_plan-9) | repository | 23.2 kB |
| [power.tcl](../../scripts/power.tcl) | OpenSTA power script | repository | 984 B |
| [power_table.py](../../scripts/power_table.py) | table of the power reports | repository | 1.9 kB |
| [vcd_window.py](../../scripts/vcd_window.py) | cuts the power window out of a VCD | repository | 699 B |
| [gds_file.py](../../scripts/gds_file.py) | fetches single files of a run artifact | repository | 1.1 kB |
| [power_gl.py](../../test/power_gl.py) | activity windows for the power runs | repository | 4.5 kB |
| [power.yaml](../../.github/workflows/power.yaml) | CI workflow of the power runs | repository | 4.0 kB |
