# 16 Clock tree synthesis

[Root README](../../README.md) · [files/](../README.md) · previous: [15_DETAILED_PLACEMENT](../15_DETAILED_PLACEMENT/README.md) · next: [17_POST_CTS_OPTIMIZATION](../17_POST_CTS_OPTIMIZATION/README.md)

- Builds the tree of buffers that brings the clock to every register.
- Result: 429 clock buffers for 2 575 clock pins.
- Tool: OpenROAD TritonCTS.

| File | What it is | Where | Size |
|---|---|---|---|
| [cts_skew_latency.rpt](reports/35-openroad-cts.cts.rpt) | clock tree report | here | 297 B |
| [cts_skew_latency.rpt](reports/36-openroad-stamidpnr-1.skew.max.rpt) | setup clock skew after CTS | here | 516 B |
| [ws.max.rpt](reports/36-openroad-stamidpnr-1.ws.max.rpt) | worst setup slack after CTS | here | 289 B |
| [ws.min.rpt](reports/36-openroad-stamidpnr-1.ws.min.rpt) | worst hold slack after CTS | here | 293 B |
| [cts.log](reports/35-openroad-cts.openroad-cts.log) | CTS log | here | 25.4 kB |
| `top.cts.def` | layout with clock tree (DEF) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 6.1 MB |
| `top.cts.odb` | layout with clock tree (OpenDB) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 15.3 MB |
| `top.cts.v` | netlist with clock tree | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 3.2 MB |
