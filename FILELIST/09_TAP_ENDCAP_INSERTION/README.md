# 09 Tap and endcap insertion

**Tool:** OpenROAD (LibreLane 3.1.0rc1): `tapcell -distance 0`

## Inputs

- Floorplan with cut rows

## Outputs

- The step ran and added no cells: no tap or endcap cell is configured for this library (33 063 instances before and after)

## Template files

| Template file | Here |
|---|---|
| `tapcell_spacing.rpt` | none: no tap or endcap cells are inserted [reports/19-openroad-tapendcapinsertion.openroad-tapendcapinsertion.log](reports/19-openroad-tapendcapinsertion.openroad-tapendcapinsertion.log) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/19-openroad-tapendcapinsertion/openroad-tapendcapinsertion.log`) |
| `top.tapcell.def` | CI artifact: 49389605957 / `GDS_logs/runs/wokwi/19-openroad-tapendcapinsertion/tt_um_notcleo_jspe.def` |
| `top.tapcell.odb` | CI artifact: 49389605957 / `GDS_logs/runs/wokwi/19-openroad-tapendcapinsertion/tt_um_notcleo_jspe.odb` |

## Not copied (GitHub deletes artifacts about 90 days after the run)

- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/19-openroad-tapendcapinsertion/tt_um_notcleo_jspe.odb` (15.5 MB)
- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/19-openroad-tapendcapinsertion/tt_um_notcleo_jspe.def` (3.7 MB)
