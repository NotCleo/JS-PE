# 09 Tap and endcap insertion

[Root README](../../README.md) · [files/](../README.md) · previous: [08_FLOORPLANNING](../08_FLOORPLANNING/README.md) · next: [10_IO_PLACEMENT](../10_IO_PLACEMENT/README.md)

- Adds the cells that tie the wells and close the rows, if the library has them.
- Result: no cells added, because this library has no tap or endcap cell configured.
- Tool: OpenROAD `tapcell -distance 0`.

| File | What it is | Where | Size |
|---|---|---|---|
| [tapcell_spacing.rpt](reports/19-openroad-tapendcapinsertion.openroad-tapendcapinsertion.log) | tap / endcap log; no spacing report, no cells inserted | here | 12.1 kB |
| `top.tapcell.def` | layout after the step (DEF) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 3.7 MB |
| `top.tapcell.odb` | layout after the step (OpenDB) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 15.5 MB |
