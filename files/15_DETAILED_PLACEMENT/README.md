# 15 Detailed placement

[Root README](../../README.md) · [files/](../README.md) · previous: [14_PRE_CTS_OPTIMIZATION](../14_PRE_CTS_OPTIMIZATION/README.md) · next: [16_CLOCK_TREE_SYNTHESIS](../16_CLOCK_TREE_SYNTHESIS/README.md)

- Moves every cell to a legal place in a row.
- Result: cells fill 35.4 % of the rows and moved by 1.1 µm on average.
- Tool: OpenROAD `detailed_placement`.

| File | What it is | Where | Size |
|---|---|---|---|
| [dpl_legality.rpt](reports/34-openroad-detailedplacement.openroad-detailedplacement.log) | detailed placement log: legality and displacement | here | 13.4 kB |
| `top.dpl.def` | legal placement (DEF) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 6.0 MB |
| `top.dpl.odb` | legal placement (OpenDB) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 15.1 MB |
| `top.dpl.v` | netlist after detailed placement | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 3.1 MB |
