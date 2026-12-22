# 05 Timing and physical constraints

[Root README](../../README.md) · [files/](../README.md) · previous: [04_FORMAL_VERIFICATION](../04_FORMAL_VERIFICATION/README.md) · next: [06_FLOW_SCRIPTS](../06_FLOW_SCRIPTS/README.md)

Clock, die, macro and repair limits given to the flow (20 ns clock).

**Tool:** SDC and LibreLane JSON

| file | what it is | in repo or link | size |
|---|---|---|---|
| `config.json` | clock period and port, repair margins, die size, macro position (`MACROS`), excluded cells (`EXTRA_EXCLUDED_CELLS`) | in repo: [src/config.json](../../src/config.json) | 6.3 kB |
| `func_mode.sdc` | resolved SDC: the LibreLane fallback (5 % derate, max fanout 10); no hand-written SDC | in repo: [reports/tt_um_notcleo_jspe.sdc](reports/tt_um_notcleo_jspe.sdc), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/final/sdc/tt_um_notcleo_jspe.sdc` | 8.4 kB |
| `signoff.sdc` | signoff constraints: the same file as `func_mode.sdc`, `SIGNOFF_SDC_FILE` is not set | in repo: [reports/tt_um_notcleo_jspe.sdc](reports/tt_um_notcleo_jspe.sdc), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/final/sdc/tt_um_notcleo_jspe.sdc` | 8.4 kB |
| `sdc_review.md` | review of the fallback SDC | in repo: [docs/spec/sdc_review.md](../../docs/spec/sdc_review.md) | 8.7 kB |
| `macro_placement.cfg` | SRAM position as the run applied it | in repo: [reports/17-odb-manualmacroplacement.placement.cfg](reports/17-odb-manualmacroplacement.placement.cfg), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/17-odb-manualmacroplacement/placement.cfg` | 26 B |
| `pdn_cfg.tcl` | power grid script | in repo: [src/pdn_cfg.tcl](../../src/pdn_cfg.tcl) | 15.9 kB |
| `info.yaml` | `clock_hz`, tile count, pin names | in repo: [info.yaml](../../info.yaml) | 2.5 kB |
| `cts_buffers.list` | clock buffers (buf_8, buf_4, buf_2, root buf_16), key `CTS_CLK_BUFFERS` of the resolved settings | in repo: [reports/resolved.json](reports/resolved.json), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/resolved.json` | 24.5 kB |
| `dont_use_cells.list` | cells excluded from synthesis and place-and-route: `EXTRA_EXCLUDED_CELLS` plus the PDK exclude lists, resolved | in repo: [reports/resolved.json](reports/resolved.json), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/resolved.json` | 24.5 kB |
| `commit_id.json` | commit the run built | in repo: [reports/commit_id.json](reports/commit_id.json), copy of artifact [GDS_logs](https://github.com/NotCleo/JS-PE/actions/runs/49389605957/artifacts/16811769234) `runs/wokwi/final/commit_id.json` | 223 B |
| `mmmc.tcl` | multi-mode multi-corner setup | no file: one mode; the three corners come from `STA_CORNERS` | – |
| `pin_order.cfg` | pin order | no file: pin positions are fixed by the Tiny Tapeout DEF template | – |
| `power.upf` | power intent | no file: one power domain | – |
| `dft_scan.cfg` | scan configuration | no file: the design has no scan | – |
| `scan_shift.sdc` | scan shift constraints | no file: the design has no scan | – |
| `scan_capture.sdc` | scan capture constraints | no file: the design has no scan | – |
