# 26 GDS streamout and abstract

**Tool:** Magic and KLayout streamout; Magic LEF writer

## Inputs

- Final DEF, cell and macro GDS

## Outputs

- GDS (KLayout stream is the submitted one), OAS, LEF, layout render ([docs/images/floorplan.jpeg](../../docs/images/floorplan.jpeg) is the labelled render in the repository, from the `gds_render` artifact)

## Template files

| Template file | Here |
|---|---|
| `gds_xor_diff.rpt` | not run (`RUN_KLAYOUT_XOR` 0) |
| `top.final_filled.gds` | not produced: the flow runs no metal fill |
| `top.klayout.gds` | CI artifact: 49389605957 / `GDS_logs/runs/wokwi/59-klayout-streamout/tt_um_notcleo_jspe.klayout.gds` (the submitted GDS) |
| `top.lef` | CI artifact: 49389605957 / `GDS_logs/runs/wokwi/61-magic-writelef/tt_um_notcleo_jspe.lef` |
| `top.magic.gds` | CI artifact: 49389605957 / `GDS_logs/runs/wokwi/58-magic-streamout/tt_um_notcleo_jspe.magic.gds` |

## Files in the repository

- [docs/images/floorplan.jpeg](../../docs/images/floorplan.jpeg)

## More reports from run 49389605957

- [reports/58-magic-streamout.magic-streamout.log](reports/58-magic-streamout.magic-streamout.log): CI artifact: 49389605957 / GDS_logs/runs/wokwi/58-magic-streamout/magic-streamout.log
- [reports/59-klayout-streamout.klayout-streamout.log](reports/59-klayout-streamout.klayout-streamout.log): CI artifact: 49389605957 / GDS_logs/runs/wokwi/59-klayout-streamout/klayout-streamout.log
- [reports/61-magic-writelef.magic-writelef.log](reports/61-magic-writelef.magic-writelef.log): CI artifact: 49389605957 / GDS_logs/runs/wokwi/61-magic-writelef/magic-writelef.log

## Not copied (GitHub deletes artifacts about 90 days after the run)

- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `tt_submission/tt_submission/tt_um_notcleo_jspe.gds` (29.5 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `tt_submission/tt_submission/tt_um_notcleo_jspe.oas` (1.1 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `tt_submission/tt_submission/tt_um_notcleo_jspe.lef` (19.1 kB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/final/gds/tt_um_notcleo_jspe.gds` (29.5 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/final/mag_gds/tt_um_notcleo_jspe.magic.gds` (51.5 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/final/render/tt_um_notcleo_jspe.png` (129.9 kB)
