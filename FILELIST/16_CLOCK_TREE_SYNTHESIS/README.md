# 16 Clock tree synthesis

**Tool:** OpenROAD (LibreLane 3.1.0rc1): TritonCTS

## Inputs

- Legal placement, clock `clk`; buffers `sg13cmos5l_buf_8/4/2`

## Outputs

- 429 clock buffers inserted, 2 575 sinks

## Template files

| Template file | Here |
|---|---|
| `cts_skew_latency.rpt` | [reports/35-openroad-cts.cts.rpt](reports/35-openroad-cts.cts.rpt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/35-openroad-cts/cts.rpt`) [reports/36-openroad-stamidpnr-1.skew.max.rpt](reports/36-openroad-stamidpnr-1.skew.max.rpt) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/36-openroad-stamidpnr-1/skew.max.rpt`) |
| `top.cts.def` | CI artifact: 49389605957 / `GDS_logs/runs/wokwi/35-openroad-cts/tt_um_notcleo_jspe.def` |
| `top.cts.odb` | CI artifact: 49389605957 / `GDS_logs/runs/wokwi/35-openroad-cts/tt_um_notcleo_jspe.odb` |
| `top.cts.v` | CI artifact: 49389605957 / `GDS_logs/runs/wokwi/35-openroad-cts/tt_um_notcleo_jspe.nl.v` |

## More reports from run 49389605957

- [reports/35-openroad-cts.openroad-cts.log](reports/35-openroad-cts.openroad-cts.log): CI artifact: 49389605957 / GDS_logs/runs/wokwi/35-openroad-cts/openroad-cts.log
- [reports/36-openroad-stamidpnr-1.ws.max.rpt](reports/36-openroad-stamidpnr-1.ws.max.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/36-openroad-stamidpnr-1/ws.max.rpt
- [reports/36-openroad-stamidpnr-1.ws.min.rpt](reports/36-openroad-stamidpnr-1.ws.min.rpt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/36-openroad-stamidpnr-1/ws.min.rpt

## Not copied (GitHub deletes artifacts about 90 days after the run)

- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/35-openroad-cts/tt_um_notcleo_jspe.odb` (15.3 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/35-openroad-cts/tt_um_notcleo_jspe.def` (6.1 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/35-openroad-cts/tt_um_notcleo_jspe.nl.v` (3.2 MB)
