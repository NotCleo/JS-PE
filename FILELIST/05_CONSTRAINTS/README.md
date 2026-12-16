# 05 Timing and physical constraints

**Tool:** SDC and LibreLane JSON

## Inputs

- `src/config.json`: `CLOCK_PERIOD` 20 ns, `CLOCK_PORT` clk, slew / cap / wire-length repair margins, die size, macro position

## Outputs

- `PNR_SDC_FILE` and `SIGNOFF_SDC_FILE` are not set, so LibreLane uses its fallback SDC (5 % timing derate, max fanout 10); the resolved SDC is below

## Template files

| Template file | Here |
|---|---|
| `cts_buffers.list` | `CTS_CLK_BUFFERS` (buf_8, buf_4, buf_2), root buf_16: `resolved.json` in step 06 |
| `dft_scan.cfg` | skipped: no scan |
| `dont_use_cells.list` | `EXTRA_EXCLUDED_CELLS` in [src/config.json](../../src/config.json) plus the PDK's `synth_exclude.cells` and `pnr_exclude.cells` |
| `func_mode.sdc` | [reports/tt_um_notcleo_jspe.sdc](reports/tt_um_notcleo_jspe.sdc) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/final/sdc/tt_um_notcleo_jspe.sdc`) (LibreLane fallback SDC; no hand-written SDC) |
| `macro_placement.cfg` | [src/config.json](../../src/config.json) (`MACROS`) [reports/17-odb-manualmacroplacement.placement.cfg](reports/17-odb-manualmacroplacement.placement.cfg) (CI artifact: 49389605957 / `GDS_logs/runs/wokwi/17-odb-manualmacroplacement/placement.cfg`) |
| `mmmc.tcl` | none: one mode, three corners from `STA_CORNERS` |
| `pdn_cfg.tcl` | [src/pdn_cfg.tcl](../../src/pdn_cfg.tcl) |
| `pin_order.cfg` | none: pin positions are fixed by the Tiny Tapeout DEF template; names in [info.yaml](../../info.yaml) |
| `power.upf` | skipped: one power domain, no UPF |
| `scan_capture.sdc` | skipped: no scan |
| `scan_shift.sdc` | skipped: no scan |
| `signoff.sdc` | same file as `func_mode.sdc` (`SIGNOFF_SDC_FILE` not set) |

## Files in the repository

- [src/config.json](../../src/config.json)
- [info.yaml](../../info.yaml): `clock_hz`, `tiles`, source list
- [docs/spec/sdc_review.md](../../docs/spec/sdc_review.md): review of the fallback SDC

## Not copied (GitHub deletes artifacts about 90 days after the run)

- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `GDS_logs/runs/wokwi/final/commit_id.json` (223 B)
