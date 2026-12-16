# 07 Flow scripts and resolved settings

**Tool:** LibreLane 3.1.0rc1, run by the Tiny Tapeout `ttihp27a` GitHub action

## Inputs

- `src/`, `info.yaml`, Tiny Tapeout DEF template `tt_block_8x4_pgvdd.def`

## Outputs

- One folder per flow step in artifact `GDS_logs`; final metrics

## Files in the repository

- [.github/workflows/gds.yaml](../../.github/workflows/gds.yaml): the run: gds, precheck, viewer, gate-level shards
- [src/config.json](../../src/config.json)
- [src/pdn_cfg.tcl](../../src/pdn_cfg.tcl): power grid script
- [Makefile](../../Makefile): local targets; no local layout run is used

## Reports copied from run 49389605957

- [reports/resolved.json](reports/resolved.json): CI artifact: 49389605957 / GDS_logs/runs/wokwi/resolved.json
- [reports/flow.log](reports/flow.log): CI artifact: 49389605957 / GDS_logs/runs/wokwi/flow.log
- [reports/warning.log](reports/warning.log): CI artifact: 49389605957 / GDS_logs/runs/wokwi/warning.log
- [reports/metrics.json](reports/metrics.json): CI artifact: 49389605957 / GDS_logs/runs/wokwi/final/metrics.json
- [reports/metrics.csv](reports/metrics.csv): CI artifact: 49389605957 / tt_submission/tt_submission/stats/metrics.csv

## Not copied (GitHub deletes artifacts about 90 days after the run)

- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/final/metrics.csv` (11.3 kB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `tt_submission/tt_submission/resolved.json` (24.5 kB)
