# 07 Logic synthesis

[Root README](../../README.md) · [files/](../README.md) · previous: [06_FLOW_SCRIPTS](../06_FLOW_SCRIPTS/README.md) · next: [08_FLOORPLANNING](../08_FLOORPLANNING/README.md)

RTL to standard cells: 33 062 cells and 1 SRAM macro, no unmapped cells, no check errors.

**Tool:** yosys + ABC (strategy `DELAY 4`)

| file | what it is | in repo or link | size |
|---|---|---|---|
| `synth_stat.rpt` | cell counts and area | in repo: [reports/06-yosys-synthesis.stat.rpt](reports/06-yosys-synthesis.stat.rpt), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/06-yosys-synthesis/reports/stat.rpt` | 2.5 kB |
| `synthesis-stats.txt` | cell counts as submitted | in repo: [reports/synthesis-stats.txt](reports/synthesis-stats.txt), copy of artifact [tt_submission](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16812628613) `tt_submission/stats/synthesis-stats.txt` | 2.5 kB |
| `hierarchy_check.rpt` | check before synthesis | in repo: [reports/06-yosys-synthesis.pre_synth_chk.rpt](reports/06-yosys-synthesis.pre_synth_chk.rpt), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/06-yosys-synthesis/reports/pre_synth_chk.rpt` | 787 B |
| `chk.rpt` | check after synthesis | in repo: [reports/06-yosys-synthesis.chk.rpt](reports/06-yosys-synthesis.chk.rpt), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/06-yosys-synthesis/reports/chk.rpt` | 129 B |
| `latch.rpt` | latch report | in repo: [reports/06-yosys-synthesis.latch.rpt](reports/06-yosys-synthesis.latch.rpt), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/06-yosys-synthesis/reports/latch.rpt` | 6.6 kB |
| `unmapped_cells.rpt` | unmapped cell report; the `YosysUnmappedCells` check of step 06 passes | no file: the check writes no report; its result is in the flow log of step 06 | – |
| `yosys-synthesis.log` | full yosys log | in repo: [reports/06-yosys-synthesis.yosys-synthesis.log](reports/06-yosys-synthesis.yosys-synthesis.log), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/06-yosys-synthesis/yosys-synthesis.log` | 1.6 MB |
| `top.nl.v` | synthesised netlist | Not copied: 3.6 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/06-yosys-synthesis/tt_um_notcleo_jspe.nl.v` | 3.6 MB |
| `top.json` | synthesised netlist as JSON | Not copied: 20.3 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/06-yosys-synthesis/tt_um_notcleo_jspe.nl.v.json` | 20.3 MB |
| `area.py` | local area estimate, `make area` | in repo: [scripts/area.py](../../scripts/area.py) | 1.4 kB |
