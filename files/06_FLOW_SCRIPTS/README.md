# 06 Flow scripts and resolved settings

[Root README](../../README.md) · [files/](../README.md) · previous: [05_CONSTRAINTS](../05_CONSTRAINTS/README.md) · next: [07_SYNTHESIS](../07_SYNTHESIS/README.md)

- The exact command of every step, and the settings and logs of the whole run.
- Tool: LibreLane 3.1.0, started by the Tiny Tapeout `ttihp27a` GitHub action.
- The paths in these files are those of the CI runner; to run the flow again, start the [gds workflow](../../.github/workflows/gds.yaml).

| File | What it is | Where | Size |
|---|---|---|---|
| [run_librelane.py](../../.github/workflows/gds.yaml) | the CI workflow that starts LibreLane and the precheck | repository | 3.5 kB |
| [config.json](../../src/config.json) | clock, repair margins, die size, SRAM position, excluded cells | repository | 6.3 kB |
| [Makefile](../../Makefile) | local targets (no local layout run) | repository | 20.2 kB |
| [resolved.json](reports/resolved.json) | every flow setting after resolution | here | 24.5 kB |
| [flow.log](reports/flow.log) | log of the whole flow | here | 81.1 kB |
| [warning.log](reports/warning.log) | all warnings | here | 62.7 kB |
| [metrics.json](reports/metrics.json) | final metrics | here | 12.8 kB |
| [metrics.csv](reports/metrics.csv) | final metrics as submitted | here | 11.3 kB |
| [02_verilator_lint.sh](reports/01-verilator-lint.commands.txt) | lint command; locally `make lint` | here | 1.6 kB |
| [03_run_sim_cov.sh](../../Makefile) | simulation and coverage: `make test`, `make cov` | repository | 20.2 kB |
| [04_symbiyosys_formal.sh](../../Makefile) | formal: `make formal B=<block>` | repository | 20.2 kB |
| [07_yosys_synth.tcl](reports/06-yosys-synthesis.commands.txt) | synthesis command | here | 403 B |
| `08_eqy_rtl_vs_synth.sh` | equivalence after synthesis: step 28 compares the final netlist instead | no file |  |
| `09_fault_dft_scan.sh` | scan insertion: this flow does not run the step | no file |  |
| `10_atalanta_atpg.sh` | ATPG: this flow does not run the step | no file |  |
| `11_sta_post_dft.tcl` | STA after DFT: this flow does not run the step | no file |  |
| [12_openroad_floorplan.tcl](reports/13-openroad-floorplan.commands.txt) | floorplan command | here | 263 B |
| [13_openroad_tap_endcap.tcl](reports/19-openroad-tapendcapinsertion.commands.txt) | tap / endcap command | here | 270 B |
| [14_openroad_io_place.tcl](reports/27-odb-applydeftemplate.commands.txt) | IO placement command | here | 1.0 kB |
| [15_openroad_macro_place.tcl](reports/17-odb-manualmacroplacement.commands.txt) | macro placement command | here | 1.1 kB |
| [16_openroad_pdn.tcl](reports/21-openroad-generatepdn.commands.txt) | power grid command | here | 259 B |
| [17_openroad_global_place.tcl](reports/28-openroad-globalplacement.commands.txt) | global placement command | here | 263 B |
| [18_openroad_resizer_pre_cts.tcl](reports/32-openroad-repairdesignpostgpl.commands.txt) | pre-CTS repair command | here | 277 B |
| [19_openroad_detailed_place.tcl](reports/34-openroad-detailedplacement.commands.txt) | detailed placement command | here | 265 B |
| [20_openroad_cts.tcl](reports/35-openroad-cts.commands.txt) | clock tree command | here | 251 B |
| `21_eqy_synth_vs_cts.sh` | equivalence after CTS: this flow does not run the step | no file |  |
| [22_openroad_resizer_post_cts.tcl](reports/37-openroad-resizertimingpostcts.commands.txt) | post-CTS repair command | here | 283 B |
| [23_openroad_global_route.tcl](reports/39-openroad-globalrouting.commands.txt) | global routing command | here | 261 B |
| [24_openroad_detailed_route.tcl](reports/45-openroad-detailedrouting.commands.txt) | detailed routing command | here | 263 B |
| [25_openroad_antenna_repair.tcl](reports/43-openroad-repairantennaspostgrt.1-openroad-grtantennarepair.commands.txt) | antenna diode insertion command | here | 312 B |
| [25_openroad_antenna_repair.tcl](reports/43-openroad-repairantennaspostgrt.2-openroad-checkantennas.commands.txt) | antenna re-check command | here | 304 B |
| [26_openroad_fill_decap.tcl](reports/54-openroad-fillinsertion.commands.txt) | fill and decap command | here | 262 B |
| [27_openrcx_extract.tcl](reports/56-openroad-rcx.commands.txt) | extraction command | here | 251 B |
| [28_sta_post_pnr.tcl](reports/57-openroad-stapostpnr.commands.txt) | post-route STA command | here | 3.1 kB |
| [29_iverilog_gls_scan.sh](../../scripts/gl_all.py) | gate-level simulation runner (no scan) | repository | 6.2 kB |
| [30_opensta_pdnsim_power.tcl](reports/58-openroad-irdropreport.commands.txt) | IR drop command | here | 263 B |
| [30_opensta_pdnsim_power.tcl](../../scripts/power.tcl) | activity-based power script | repository | 984 B |
| [31_magic_klayout_gds.tcl](reports/59-magic-streamout.commands.txt) | Magic streamout command | here | 596 B |
| [31_magic_klayout_gds.tcl](reports/60-klayout-streamout.commands.txt) | KLayout streamout command | here | 2.0 kB |
| [32_magic_klayout_drc.tcl](reports/64-klayout-drc.commands.txt) | KLayout DRC command (Magic DRC is off) | here | 879 B |
| [33_netgen_eqy_signoff.tcl](reports/66-magic-spiceextraction.commands.txt) | SPICE extraction command | here | 298 B |
| [33_netgen_eqy_signoff.tcl](reports/68-netgen-lvs.commands.txt) | LVS command | here | 102 B |
| [33_netgen_eqy_signoff.tcl](../../scripts/neteq.py) | netlist-to-RTL equivalence script | repository | 16.5 kB |
