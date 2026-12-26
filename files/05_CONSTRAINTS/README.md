# 05 Timing and physical constraints

[Root README](../../README.md) · [files/](../README.md) · previous: [04_FORMAL_VERIFICATION](../04_FORMAL_VERIFICATION/README.md) · next: [06_FLOW_SCRIPTS](../06_FLOW_SCRIPTS/README.md)

- The limits given to the layout flow: clock, die, SRAM position and repair margins.
- The clock period is 20 ns, which is 50 MHz.
- Tool: an SDC file and LibreLane's JSON settings.

| File | What it is | Where | Size |
|---|---|---|---|
| [config.json](../../src/config.json) | clock, repair margins, die size, SRAM position, excluded cells | repository | 6.3 kB |
| [func_mode.sdc](reports/tt_um_notcleo_jspe.sdc) | constraints the flow used: LibreLane's default file | here | 8.4 kB |
| [signoff.sdc](reports/tt_um_notcleo_jspe.sdc) | the same file: no other one is set for sign-off | here | 8.4 kB |
| [sdc_review.md](../../docs/spec/sdc_review.md) | review of the fallback SDC | repository | 8.7 kB |
| [macro_placement.cfg](reports/17-odb-manualmacroplacement.placement.cfg) | SRAM position as the run applied it | here | 26 B |
| [pdn_cfg.tcl](../../src/pdn_cfg.tcl) | power grid script | repository | 15.9 kB |
| [info.yaml](../../info.yaml) | `clock_hz`, tile count, pin names | repository | 2.5 kB |
| [cts_buffers.list](reports/resolved.json) | clock buffers, key `CTS_CLK_BUFFERS` | here | 24.5 kB |
| [dont_use_cells.list](reports/resolved.json) | cells the flow must not use, key `EXTRA_EXCLUDED_CELLS` | here | 24.5 kB |
| [commit_id.json](reports/commit_id.json) | commit the run built | here | 223 B |
| `mmmc.tcl` | multi-mode multi-corner setup: one mode; the three corners come from `STA_CORNERS` | no file |  |
| `pin_order.cfg` | pin order: pin positions are fixed by the Tiny Tapeout DEF template | no file |  |
| `power.upf` | power intent: one power domain | no file |  |
| `dft_scan.cfg` | scan configuration: the design has no scan | no file |  |
| `scan_shift.sdc` | scan shift constraints: the design has no scan | no file |  |
| `scan_capture.sdc` | scan capture constraints: the design has no scan | no file |  |
