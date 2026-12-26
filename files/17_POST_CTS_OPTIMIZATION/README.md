# 17 Post-CTS optimisation

[Root README](../../README.md) · [files/](../README.md) · previous: [16_CLOCK_TREE_SYNTHESIS](../16_CLOCK_TREE_SYNTHESIS/README.md) · next: [18_GLOBAL_ROUTING](../18_GLOBAL_ROUTING/README.md)

- Repairs timing with the real clock tree, before and after global routing.
- Result: 3 206 hold buffers, no setup violations, and 618 buffers after global routing.
- Margins: 0.1 ns for hold, 0.05 ns for setup.
- Tool: OpenROAD `repair_timing` and `repair_design`.

| File | What it is | Where | Size |
|---|---|---|---|
| [post_cts_timing.rpt](reports/38-openroad-stamidpnr-2.ws.max.rpt) | worst setup slack after repair | here | 289 B |
| [post_cts_timing.rpt](reports/38-openroad-stamidpnr-2.ws.min.rpt) | worst hold slack after repair | here | 285 B |
| [resizertimingpostcts.log](reports/37-openroad-resizertimingpostcts.openroad-resizertimingpostcts.log) | timing repair log | here | 39.9 kB |
| [repairdesignpostgrt.log](reports/41-openroad-repairdesignpostgrt.openroad-repairdesignpostgrt.log) | repair log after global routing | here | 92.4 kB |
| `top.rsz_post_cts.def` | layout after timing repair (DEF) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 6.6 MB |
| `top.rsz_post_cts.odb` | layout after timing repair (OpenDB) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 16.4 MB |
| `top.rsz_post_grt.def` | layout after the post-routing repair (DEF) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 6.7 MB |
| `top.rsz_post_grt.odb` | layout after the post-routing repair (OpenDB) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 25.8 MB |
