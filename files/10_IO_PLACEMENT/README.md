# 10 IO pin placement

[Root README](../../README.md) · [files/](../README.md) · previous: [09_TAP_ENDCAP_INSERTION](../09_TAP_ENDCAP_INSERTION/README.md) · next: [11_MACRO_PLACEMENT](../11_MACRO_PLACEMENT/README.md)

Signal and power pins taken from the Tiny Tapeout template `tt_block_8x4_pgvdd.def`; one unconnected input (`ena`).

**Tool:** LibreLane `Odb.ApplyDEFTemplate` (OpenDB)

| file | what it is | in repo or link | size |
|---|---|---|---|
| `pin_assignment.rpt` | log of applying the DEF template; the flow writes no separate pin report | in repo: [reports/27-odb-applydeftemplate.odb-applydeftemplate.log](reports/27-odb-applydeftemplate.odb-applydeftemplate.log), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/27-odb-applydeftemplate/odb-applydeftemplate.log` | 6.0 kB |
| `disconnected_pins.txt` | disconnected pin table | in repo: [reports/49-odb-reportdisconnectedpins.full_disconnected_pins_table.txt](reports/49-odb-reportdisconnectedpins.full_disconnected_pins_table.txt), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/49-odb-reportdisconnectedpins/full_disconnected_pins_table.txt` | 4.7 kB |
| `top.io.def` | layout with pins (DEF) | Not copied: 5.3 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/27-odb-applydeftemplate/tt_um_notcleo_jspe.def` | 5.3 MB |
| `top.io.odb` | layout with pins (OpenDB) | Not copied: 16.4 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/27-odb-applydeftemplate/tt_um_notcleo_jspe.odb` | 16.4 MB |
| `info.yaml` | pin names | in repo: [info.yaml](../../info.yaml) | 2.5 kB |
| `PINS.md` | pin specification | in repo: [docs/spec/PINS.md](../../docs/spec/PINS.md) | 13.5 kB |
