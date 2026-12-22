# 16 Clock tree synthesis

[Root README](../../README.md) · [files/](../README.md) · previous: [15_DETAILED_PLACEMENT](../15_DETAILED_PLACEMENT/README.md) · next: [17_POST_CTS_OPTIMIZATION](../17_POST_CTS_OPTIMIZATION/README.md)

Builds the clock tree: 429 clock buffers, 2 575 sinks.

**Tool:** OpenROAD TritonCTS

| file | what it is | in repo or link | size |
|---|---|---|---|
| `cts_skew_latency.rpt` | clock tree report | in repo: [reports/35-openroad-cts.cts.rpt](reports/35-openroad-cts.cts.rpt), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/35-openroad-cts/cts.rpt` | 297 B |
| `cts_skew_latency.rpt` | setup clock skew after CTS | in repo: [reports/36-openroad-stamidpnr-1.skew.max.rpt](reports/36-openroad-stamidpnr-1.skew.max.rpt), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/36-openroad-stamidpnr-1/skew.max.rpt` | 516 B |
| `ws.max.rpt` | worst setup slack after CTS | in repo: [reports/36-openroad-stamidpnr-1.ws.max.rpt](reports/36-openroad-stamidpnr-1.ws.max.rpt), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/36-openroad-stamidpnr-1/ws.max.rpt` | 289 B |
| `ws.min.rpt` | worst hold slack after CTS | in repo: [reports/36-openroad-stamidpnr-1.ws.min.rpt](reports/36-openroad-stamidpnr-1.ws.min.rpt), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/36-openroad-stamidpnr-1/ws.min.rpt` | 293 B |
| `cts.log` | CTS log | in repo: [reports/35-openroad-cts.openroad-cts.log](reports/35-openroad-cts.openroad-cts.log), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/35-openroad-cts/openroad-cts.log` | 25.4 kB |
| `top.cts.def` | layout with clock tree (DEF) | Not copied: 6.1 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/35-openroad-cts/tt_um_notcleo_jspe.def` | 6.1 MB |
| `top.cts.odb` | layout with clock tree (OpenDB) | Not copied: 15.3 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/35-openroad-cts/tt_um_notcleo_jspe.odb` | 15.3 MB |
| `top.cts.v` | netlist with clock tree | Not copied: 3.2 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/35-openroad-cts/tt_um_notcleo_jspe.nl.v` | 3.2 MB |
