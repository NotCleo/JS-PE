# 11 SRAM macro placement

[Root README](../../README.md) · [files/](../README.md) · previous: [10_IO_PLACEMENT](../10_IO_PLACEMENT/README.md) · next: [12_PDN_GENERATION](../12_PDN_GENERATION/README.md)

- Places the program memory and fixes it.
- Result: the SRAM is at 3.36, 18.9 µm, with its pins at the top.
- Tool: LibreLane `Odb.ManualMacroPlacement`, and OpenROAD's macro check.

| File | What it is | Where | Size |
|---|---|---|---|
| [macro_halos.rpt](reports/11-openroad-checkmacroinstances.openroad-checkmacroinstances.log) | macro check log; halo 2.0 x 0.48 um, no separate halo report | here | 10.7 kB |
| [placement.cfg](reports/17-odb-manualmacroplacement.placement.cfg) | macro position applied | here | 26 B |
| [manualmacroplacement.log](reports/17-odb-manualmacroplacement.odb-manualmacroplacement.log) | placement log | here | 220 B |
| `top.macro.def` | layout with the macro (DEF) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 3.7 MB |
| `top.macro.odb` | layout with the macro (OpenDB) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 15.5 MB |
| [jspe_mem.v](../../src/jspe_mem.v) | module that instantiates the macro | repository | 1.1 kB |
| [config.json](../../src/config.json) | clock, repair margins, die size, SRAM position, excluded cells | repository | 6.3 kB |
