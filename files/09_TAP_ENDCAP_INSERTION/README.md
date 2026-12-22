# 09 Tap and endcap insertion

[Root README](../../README.md) · [files/](../README.md) · previous: [08_FLOORPLANNING](../08_FLOORPLANNING/README.md) · next: [10_IO_PLACEMENT](../10_IO_PLACEMENT/README.md)

The step ran and added no cells: this library has no tap or endcap cell configured (33 063 instances before and after).

**Tool:** OpenROAD `tapcell -distance 0`

| file | what it is | in repo or link | size |
|---|---|---|---|
| `tapcell_spacing.rpt` | tap / endcap log; no spacing report, no cells inserted | in repo: [reports/19-openroad-tapendcapinsertion.openroad-tapendcapinsertion.log](reports/19-openroad-tapendcapinsertion.openroad-tapendcapinsertion.log), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/19-openroad-tapendcapinsertion/openroad-tapendcapinsertion.log` | 12.1 kB |
| `top.tapcell.def` | layout after the step (DEF) | Not copied: 3.7 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/19-openroad-tapendcapinsertion/tt_um_notcleo_jspe.def` | 3.7 MB |
| `top.tapcell.odb` | layout after the step (OpenDB) | Not copied: 15.5 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/19-openroad-tapendcapinsertion/tt_um_notcleo_jspe.odb` | 15.5 MB |
