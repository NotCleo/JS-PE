# 26 GDS streamout and abstract

[Root README](../../README.md) · [files/](../README.md) · previous: [25_POWER_AND_IR_DROP](../25_POWER_AND_IR_DROP/README.md) · next: [27_PHYSICAL_VERIFICATION_DRC](../27_PHYSICAL_VERIFICATION_DRC/README.md)

- Writes the layout file for manufacturing, and an outline of the chip for the next level.
- The submitted GDS is the one from KLayout.
- Tool: KLayout and Magic.

| File | What it is | Where | Size |
|---|---|---|---|
| `top.klayout.gds` | KLayout stream; the submitted GDS | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 29.5 MB |
| `tt_um_notcleo_jspe.gds` | the same design as packaged for Tiny Tapeout | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16812628613) | 29.5 MB |
| `tt_um_notcleo_jspe.oas` | the layout in OASIS format | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16812628613) | 1.1 MB |
| `top.magic.gds` | Magic stream | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 51.5 MB |
| [top.lef](reports/61-magic-writelef.tt_um_notcleo_jspe.lef) | abstract LEF of the design | here | 19.1 kB |
| `render.png` | layout render | [run artifact](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) | 129.9 kB |
| [floorplan.jpeg](../../docs/images/floorplan.jpeg) | the layout in the Tiny Tapeout GDS viewer | repository | 302.1 kB |
| [magic-streamout.log](reports/58-magic-streamout.magic-streamout.log) | Magic streamout log | here | 22.7 kB |
| [klayout-streamout.log](reports/59-klayout-streamout.klayout-streamout.log) | KLayout streamout log | here | 322 B |
| [magic-writelef.log](reports/61-magic-writelef.magic-writelef.log) | LEF writer log | here | 17.7 kB |
| `gds_xor_diff.rpt` | XOR of the two streams: not run (`RUN_KLAYOUT_XOR` 0) | no file |  |
| `top.final_filled.gds` | GDS with metal fill: the flow runs no metal fill | no file |  |
