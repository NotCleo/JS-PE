# 19 Detailed routing

[Root README](../../README.md) · [files/](../README.md) · previous: [18_GLOBAL_ROUTING](../18_GLOBAL_ROUTING/README.md) · next: [20_POST_ROUTE_ANTENNA_REPAIR](../20_POST_ROUTE_ANTENNA_REPAIR/README.md)

- Draws the final wires and vias.
- Result: 1 443 653 µm of wire, no routing errors.
- Tool: OpenROAD TritonRoute.

| File | What it is | Where | Size |
|---|---|---|---|
| [tritonroute_drc.rpt](reports/45-openroad-detailedrouting.tt_um_notcleo_jspe.drc) | routing DRC report: empty, no violations | here | 0 B |
| [detailedrouting.log](reports/45-openroad-detailedrouting.openroad-detailedrouting.log) | routing log with violations per iteration | here | 40.4 kB |
| [wire_lengths.csv](reports/51-odb-reportwirelength.wire_lengths.csv) | wire length per net | here | 616.4 kB |
| `top.drt.def` | routed layout (DEF) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 29.4 MB |
| `top.drt.odb` | routed layout (OpenDB) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 41.0 MB |
| `top.drt.v` | routed netlist | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 3.5 MB |
| `top.drt.pnl.v` | routed netlist with power pins | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 4.6 MB |
