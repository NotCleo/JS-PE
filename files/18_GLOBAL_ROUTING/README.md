# 18 Global routing

[Root README](../../README.md) · [files/](../README.md) · previous: [17_POST_CTS_OPTIMIZATION](../17_POST_CTS_OPTIMIZATION/README.md) · next: [19_DETAILED_ROUTING](../19_DETAILED_ROUTING/README.md)

- Plans the path of each wire on a coarse grid.
- Result: 29.8 % of the routing space used, no overflow.
- Tool: OpenROAD FastRoute.

| File | What it is | Where | Size |
|---|---|---|---|
| [grt_congestion.rpt](reports/39-openroad-globalrouting.openroad-globalrouting.log) | global routing log with the congestion table | here | 14.3 kB |
| `top.guide` | route guides | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 8.8 MB |
| `after_repair.guide` | route guides after the step 17 repair | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 8.9 MB |
| `top.grt.def` | layout after global routing (DEF) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 6.6 MB |
| `top.grt.odb` | layout after global routing (OpenDB) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 25.5 MB |
