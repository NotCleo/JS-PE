# 26 GDS streamout and abstract

[Root README](../../README.md) · [files/](../README.md) · previous: [25_POWER_AND_IR_DROP](../25_POWER_AND_IR_DROP/README.md) · next: [27_PHYSICAL_VERIFICATION_DRC](../27_PHYSICAL_VERIFICATION_DRC/README.md)

Writes the submitted GDS (the KLayout stream) and the abstract LEF of the design. The files below are from the Gate 2 run; the final gds run on `50c9b86` has the same `src/`.

**Tool:** Magic and KLayout streamout; Magic LEF writer

| file | what it is | in repo or link | size |
|---|---|---|---|
| `top.klayout.gds` | KLayout stream; the submitted GDS | Not copied: 29.5 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/59-klayout-streamout/tt_um_notcleo_jspe.klayout.gds` | 29.5 MB |
| `tt_um_notcleo_jspe.gds` | the same design as packaged for Tiny Tapeout | Not copied: 29.5 MB, too large for the repo: artifact [tt_submission](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16812628613) `tt_submission/tt_um_notcleo_jspe.gds` | 29.5 MB |
| `tt_um_notcleo_jspe.oas` | the layout in OASIS format | Not copied: 1.1 MB, too large for the repo: artifact [tt_submission](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16812628613) `tt_submission/tt_um_notcleo_jspe.oas` | 1.1 MB |
| `top.magic.gds` | Magic stream | Not copied: 51.5 MB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/58-magic-streamout/tt_um_notcleo_jspe.magic.gds` | 51.5 MB |
| `top.lef` | abstract LEF of the design | in repo: [reports/61-magic-writelef.tt_um_notcleo_jspe.lef](reports/61-magic-writelef.tt_um_notcleo_jspe.lef), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/61-magic-writelef/tt_um_notcleo_jspe.lef` | 19.1 kB |
| `render.png` | layout render | Not copied: 129.9 kB, too large for the repo: artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/final/render/tt_um_notcleo_jspe.png` | 129.9 kB |
| `floorplan.jpeg` | the layout in the Tiny Tapeout GDS viewer, screen capture used by the documentation (D545) | in repo: [docs/images/floorplan.jpeg](../../docs/images/floorplan.jpeg) | 302.1 kB |
| `magic-streamout.log` | Magic streamout log | in repo: [reports/58-magic-streamout.magic-streamout.log](reports/58-magic-streamout.magic-streamout.log), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/58-magic-streamout/magic-streamout.log` | 22.7 kB |
| `klayout-streamout.log` | KLayout streamout log | in repo: [reports/59-klayout-streamout.klayout-streamout.log](reports/59-klayout-streamout.klayout-streamout.log), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/59-klayout-streamout/klayout-streamout.log` | 322 B |
| `magic-writelef.log` | LEF writer log | in repo: [reports/61-magic-writelef.magic-writelef.log](reports/61-magic-writelef.magic-writelef.log), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/61-magic-writelef/magic-writelef.log` | 17.7 kB |
| `gds_xor_diff.rpt` | XOR of the two streams | no file: not run (`RUN_KLAYOUT_XOR` 0) | – |
| `top.final_filled.gds` | GDS with metal fill | no file: the flow runs no metal fill | – |
