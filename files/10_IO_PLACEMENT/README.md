# 10 IO pin placement

[Root README](../../README.md) · [files/](../README.md) · previous: [09_TAP_ENDCAP_INSERTION](../09_TAP_ENDCAP_INSERTION/README.md) · next: [11_MACRO_PLACEMENT](../11_MACRO_PLACEMENT/README.md)

- Puts the pins where the Tiny Tapeout chip expects them.
- Result: all pins taken from the template `tt_block_8x4_pgvdd.def`. One input, `ena`, is not connected.
- Tool: LibreLane `Odb.ApplyDEFTemplate`.

| File | What it is | Where | Size |
|---|---|---|---|
| [pin_assignment.rpt](reports/27-odb-applydeftemplate.odb-applydeftemplate.log) | log of applying the DEF template; the flow writes no separate pin report | here | 6.0 kB |
| [disconnected_pins.txt](reports/49-odb-reportdisconnectedpins.full_disconnected_pins_table.txt) | disconnected pin table | here | 4.7 kB |
| `top.io.def` | layout with pins (DEF) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 5.3 MB |
| `top.io.odb` | layout with pins (OpenDB) | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 16.4 MB |
| [info.yaml](../../info.yaml) | pin names | repository | 2.5 kB |
| [pins.md](../../docs/spec/pins.md) | pin specification | repository | 13.5 kB |
