# 21 Fill and decap insertion

[Root README](../../README.md) · [files/](../README.md) · previous: [20_POST_ROUTE_ANTENNA_REPAIR](../20_POST_ROUTE_ANTENNA_REPAIR/README.md) · next: [22_PARASITIC_EXTRACTION](../22_PARASITIC_EXTRACTION/README.md)

- Fills the empty places in the rows with filler and decoupling cells.
- Result: 74 055 cells.
- Tool: OpenROAD `filler_placement`.

| File | What it is | Where | Size |
|---|---|---|---|
| [fillinsertion.log](reports/53-openroad-fillinsertion.openroad-fillinsertion.log) | fill log | here | 12.3 kB |
| [cell.rpt](reports/54-odb-cellfrequencytables.cell.rpt) | instances per cell | here | 10.8 kB |
| [cell_function.rpt](reports/54-odb-cellfrequencytables.cell_function.rpt) | instances per cell function | here | 1.8 kB |
| `top.filled.def` | filled layout (DEF) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 35.7 MB |
| `top.filled.odb` | filled layout (OpenDB) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 58.2 MB |
| `top.pnl.v` | netlist with power pins after fill | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 9.4 MB |
| `final.nl.v` | final netlist | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 6.4 MB |
| `final.pnl.v` | final netlist with power pins | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 9.4 MB |
