# 07 Logic synthesis

**Tool:** yosys + ABC (strategy `DELAY 4`)

## Inputs

- `src/*.v`, standard-cell liberty, SRAM black box

## Outputs

- Netlist of 33 062 standard cells and 1 SRAM macro; no unmapped cells, no synthesis check errors

## Template files

| Template file | Here |
|---|---|
| `hierarchy_check.rpt` | [reports/06-yosys-synthesis.pre_synth_chk.rpt](reports/06-yosys-synthesis.pre_synth_chk.rpt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/06-yosys-synthesis/reports/pre_synth_chk.rpt`) |
| `synth_stat.rpt` | [reports/06-yosys-synthesis.stat.rpt](reports/06-yosys-synthesis.stat.rpt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/06-yosys-synthesis/reports/stat.rpt`) |
| `top.json` | CI artifact: 49389605957 / `GDS_logs/runs/wokwi/06-yosys-synthesis/tt_um_notcleo_jspe.nl.v.json` |
| `top.nl.v` | CI artifact: 49389605957 / `GDS_logs/runs/wokwi/06-yosys-synthesis/tt_um_notcleo_jspe.nl.v` |
| `unmapped_cells.rpt` | no report file: the `YosysUnmappedCells` check passes (`flow.log`, step 06) |

## Files in the repository

- [scripts/area.py](../../scripts/area.py): local area estimate, `make area`

## More reports from run 49389605957

- [reports/06-yosys-synthesis.chk.rpt](reports/06-yosys-synthesis.chk.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/06-yosys-synthesis/reports/chk.rpt
- [reports/06-yosys-synthesis.latch.rpt](reports/06-yosys-synthesis.latch.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/06-yosys-synthesis/reports/latch.rpt
- [reports/synthesis-stats.txt](reports/synthesis-stats.txt): CI artifact: 49389605957 / tt_submission/tt_submission/stats/synthesis-stats.txt

## Not copied (GitHub deletes artifacts about 90 days after the run)

- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/06-yosys-synthesis/tt_um_notcleo_jspe.nl.v` (3.6 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/06-yosys-synthesis/yosys-synthesis.log` (1.6 MB)
