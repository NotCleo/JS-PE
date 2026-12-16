# 06 Timing and physical constraints

**Tool:** SDC and LibreLane JSON

## Inputs

- `src/config.json`: `CLOCK_PERIOD` 20 ns, `CLOCK_PORT` clk, slew / cap / wire-length repair margins, die size, macro position

## Outputs

- `PNR_SDC_FILE` and `SIGNOFF_SDC_FILE` are not set, so LibreLane uses its fallback SDC (5 % timing derate, max fanout 10); the resolved SDC is below

## Files in the repository

- [src/config.json](../../src/config.json)
- [info.yaml](../../info.yaml): `clock_hz`, `tiles`, source list
- [docs/spec/sdc_review.md](../../docs/spec/sdc_review.md): review of the fallback SDC

## Reports copied from run 49389605957

- [reports/tt_um_notcleo_jspe.sdc](reports/tt_um_notcleo_jspe.sdc): CI artifact: 49389605957 / GDS_logs/runs/wokwi/final/sdc/tt_um_notcleo_jspe.sdc

## Not copied (GitHub deletes artifacts about 90 days after the run)

- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/final/commit_id.json` (223 B)
