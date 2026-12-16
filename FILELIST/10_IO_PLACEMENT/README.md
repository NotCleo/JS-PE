# 10 IO pin placement

**Tool:** LibreLane `Odb.ApplyDEFTemplate` (OpenDB)

## Inputs

- Tiny Tapeout template `tt_block_8x4_pgvdd.def` (fixed pin positions)

## Outputs

- Die with the template's signal and power pins; one unconnected input (`ena`, not critical)

## Template files

| Template file | Here |
|---|---|
| `pin_assignment.rpt` | no report file; pins come from the DEF template [reports/27-odb-applydeftemplate.odb-applydeftemplate.log](reports/27-odb-applydeftemplate.odb-applydeftemplate.log) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/27-odb-applydeftemplate/odb-applydeftemplate.log`) |
| `top.io.def` | CI artifact: 49389605957 / `GDS_logs/runs/wokwi/27-odb-applydeftemplate/tt_um_notcleo_jspe.def` |
| `top.io.odb` | CI artifact: 49389605957 / `GDS_logs/runs/wokwi/27-odb-applydeftemplate/tt_um_notcleo_jspe.odb` |

## Files in the repository

- [info.yaml](../../info.yaml)
- [docs/spec/PINS.md](../../docs/spec/PINS.md)

## More reports from run 49389605957

- [reports/49-odb-reportdisconnectedpins.full_disconnected_pins_table.txt](reports/49-odb-reportdisconnectedpins.full_disconnected_pins_table.txt): CI artifact: 49389605957 / GDS_logs/runs/wokwi/49-odb-reportdisconnectedpins/full_disconnected_pins_table.txt

## Not copied (GitHub deletes artifacts about 90 days after the run)

- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/27-odb-applydeftemplate/tt_um_notcleo_jspe.odb` (16.4 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/27-odb-applydeftemplate/tt_um_notcleo_jspe.def` (5.3 MB)
