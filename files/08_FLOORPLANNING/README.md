# 08 Floorplan

[Root README](../../README.md) · [files/](../README.md) · previous: [07_SYNTHESIS](../07_SYNTHESIS/README.md) · next: [09_TAP_ENDCAP_INSERTION](../09_TAP_ENDCAP_INSERTION/README.md)

- Sets the size of the chip and the rows that the cells sit in.
- Result: a die of 1724.16 x 710.64 µm (8x4 tiles) with 186 rows, cut around the SRAM.
- Tool: OpenROAD `initialize_floorplan`.

| File | What it is | Where | Size |
|---|---|---|---|
| [floorplan_area.rpt](reports/13-openroad-floorplan.openroad-floorplan.log) | floorplan log: die and core area | here | 15.2 kB |
| [cutrows.log](reports/18-openroad-cutrows.openroad-cutrows.log) | row cutting around the macro | here | 11.7 kB |
| `top.floorplan.def` | layout after floorplan (DEF) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 3.7 MB |
| `top.floorplan.odb` | layout after floorplan (OpenDB) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 15.5 MB |
| `top.cutrows.def` | layout after row cutting (DEF) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 3.7 MB |
| `top.cutrows.odb` | layout after row cutting (OpenDB) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 15.5 MB |
