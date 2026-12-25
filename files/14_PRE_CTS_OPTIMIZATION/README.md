# 14 Pre-CTS optimisation

[Root README](../../README.md) · [files/](../README.md) · previous: [13_GLOBAL_PLACEMENT](../13_GLOBAL_PLACEMENT/README.md) · next: [15_DETAILED_PLACEMENT](../15_DETAILED_PLACEMENT/README.md)

- Adds buffers to long or heavily loaded wires before the clock tree is built.
- Result: 17 input buffers and 2 125 repair buffers.
- Limits: wires up to 200 µm, 50 % margin on slew and capacitance.
- Tool: OpenROAD `repair_design`, OpenSTA.

| File | What it is | Where | Size |
|---|---|---|---|
| [pre_cts_timing.rpt](reports/31-openroad-stamidpnr.ws.max.rpt) | worst setup slack before the repair | here | 289 B |
| [pre_cts_timing.rpt](reports/31-openroad-stamidpnr.ws.min.rpt) | worst hold slack before the repair | here | 291 B |
| [tns.max.rpt](reports/31-openroad-stamidpnr.tns.max.rpt) | total negative setup slack before the repair | here | 271 B |
| `max.rpt` | setup paths before the repair | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 4.9 MB |
| `min.rpt` | hold paths before the repair | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 2.9 MB |
| [repairdesign.log](reports/32-openroad-repairdesignpostgpl.openroad-repairdesignpostgpl.log) | repair log | here | 19.4 kB |
| `top.rsz_pre_cts.def` | layout after the repair (DEF) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 6.0 MB |
| `top.rsz_pre_cts.odb` | layout after the repair (OpenDB) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 15.1 MB |
| [config.json](../../src/config.json) | clock, repair margins, die size, SRAM position, excluded cells | repository | 6.3 kB |
