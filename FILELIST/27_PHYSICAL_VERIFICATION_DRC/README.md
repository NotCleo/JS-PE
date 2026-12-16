# 27 Design rule check

**Tool:** KLayout with the CMOS5L deck (Magic DRC is off, `RUN_MAGIC_DRC` 0)

## Inputs

- Streamed GDS

## Outputs

- All rule counts 0 in the flow report; the Tiny Tapeout precheck runs KLayout DRC again (step 29)

## Template files

| Template file | Here |
|---|---|
| `klayout_drc.rpt` | [reports/63-klayout-drc.drc.klayout.json](reports/63-klayout-drc.drc.klayout.json) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/63-klayout-drc/reports/drc.klayout.json`) |
| `magic_drc.rpt` | not run (`RUN_MAGIC_DRC` 0) |
| `post_gds_antenna.rpt` | not run on the GDS; antennas are checked after routing (step 20) |

## Files in the repository

- [src/config.json](../../src/config.json)

## Not copied (GitHub deletes artifacts about 90 days after the run)

- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/63-klayout-drc/reports/drc.klayout.lyrdb` (66.0 kB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/63-klayout-drc/klayout-drc.log` (63.3 kB)
