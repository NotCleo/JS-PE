# 07 Logic synthesis

[Root README](../../README.md) · [files/](../README.md) · previous: [06_FLOW_SCRIPTS](../06_FLOW_SCRIPTS/README.md) · next: [08_FLOORPLANNING](../08_FLOORPLANNING/README.md)

- Turns the RTL into standard cells.
- Result: 33 062 cells and 1 SRAM macro, no unmapped cells and no check errors.
- Tool: Yosys and ABC, strategy `DELAY 4`.

| File | What it is | Where | Size |
|---|---|---|---|
| [synth_stat.rpt](reports/06-yosys-synthesis.stat.rpt) | cell counts and area | here | 2.5 kB |
| [synthesis-stats.txt](reports/synthesis-stats.txt) | cell counts as submitted | here | 2.5 kB |
| [hierarchy_check.rpt](reports/06-yosys-synthesis.pre_synth_chk.rpt) | check before synthesis | here | 787 B |
| [chk.rpt](reports/06-yosys-synthesis.chk.rpt) | check after synthesis | here | 129 B |
| [latch.rpt](reports/06-yosys-synthesis.latch.rpt) | latch report | here | 6.6 kB |
| `unmapped_cells.rpt` | unmapped cells: the check passes and writes no report of its own | no file |  |
| [yosys-synthesis.log](reports/06-yosys-synthesis.yosys-synthesis.log) | full yosys log | here | 1.6 MB |
| `top.nl.v` | synthesised netlist | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 3.6 MB |
| `top.json` | synthesised netlist as JSON | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 20.3 MB |
| [area.py](../../scripts/area.py) | local area estimate, `make area` | repository | 1.4 kB |
