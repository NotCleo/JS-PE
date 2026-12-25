# files: the files of each ASIC flow step

[Root README](../README.md) · [VERIFICATION](../docs/VERIFICATION.md) · [LOG_INDEX](../docs/LOG_INDEX.md) · [LIMITS](../docs/LIMITS.md)

The design is `tt_um_notcleo_jspe` on IHP SG13 CMOS5L (Tiny Tapeout, 8x4 tiles, 50 MHz). Back-end files come from [Gate 2 gds run](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) (`src/` = tag rtl-freeze), with LibreLane 3.1.0rc1 and the IHP SG13 PDK.

The final runs are [gds run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595) (gate level 191/191), [sdf run](https://github.com/NotCleo/JS-PE/actions/runs/50610217136), [neteq run](https://github.com/NotCleo/JS-PE/actions/runs/50610219945) and [power run](https://github.com/NotCleo/JS-PE/actions/runs/50610223642). Their `src/` is the same tag rtl-freeze and their numbers equal the Gate 2 run's; sdf, neteq and power check the netlist of the Gate 2 run. The files here stay the copies from the Gate 2 run; the gate-level count went from 167 to 191 because tests were added, not because the netlist changed.

Each step folder has one table: every file, what it is, and where it is. Text files up to 2 MB are copied into the repository. Liberty, the full cell LEF, layout files (GDS, OAS, DEF, ODB, SPEF) and files over 2 MB are linked instead: PDK files on GitHub at the pinned version, flow outputs as run artifact and path inside it. Artifact downloads need a GitHub login and expire on 2027-03-14; the copies stay.

The folder order follows a standard ASIC flow. LibreLane's own step numbers in artifact paths differ from the folder numbers. RTL-vs-synthesis LEC, DFT scan insertion, ATPG, STA after DFT and synthesis-vs-CTS LEC have no folder because this flow does not run them; `29_TT_PRECHECK` is added for Tiny Tapeout.

| folder | what is in it | tool |
|---|---|---|
| [00_PDK](00_PDK/README.md) | PDK and libraries | ciel |
| [01_SOURCE_FILES](01_SOURCE_FILES/README.md) | RTL source and specifications | Verilog-2005 |
| [02_RTL_LINT](02_RTL_LINT/README.md) | lint | Verilator |
| [03_FUNCTIONAL_VERIFICATION](03_FUNCTIONAL_VERIFICATION/README.md) | RTL tests | Icarus, cocotb, pytest, sigrok |
| [04_FORMAL_VERIFICATION](04_FORMAL_VERIFICATION/README.md) | formal proofs | SymbiYosys |
| [05_CONSTRAINTS](05_CONSTRAINTS/README.md) | timing and physical constraints | SDC, JSON |
| [06_FLOW_SCRIPTS](06_FLOW_SCRIPTS/README.md) | step commands, settings, flow logs | LibreLane 3.1.0rc1 |
| [07_SYNTHESIS](07_SYNTHESIS/README.md) | logic synthesis | yosys + ABC |
| [08_FLOORPLANNING](08_FLOORPLANNING/README.md) | floorplan | OpenROAD |
| [09_TAP_ENDCAP_INSERTION](09_TAP_ENDCAP_INSERTION/README.md) | tap and endcap cells | OpenROAD |
| [10_IO_PLACEMENT](10_IO_PLACEMENT/README.md) | pin placement | OpenDB |
| [11_MACRO_PLACEMENT](11_MACRO_PLACEMENT/README.md) | SRAM placement | OpenDB, OpenROAD |
| [12_PDN_GENERATION](12_PDN_GENERATION/README.md) | power grid | OpenROAD |
| [13_GLOBAL_PLACEMENT](13_GLOBAL_PLACEMENT/README.md) | global placement | OpenROAD |
| [14_PRE_CTS_OPTIMIZATION](14_PRE_CTS_OPTIMIZATION/README.md) | buffering before the clock tree | OpenROAD |
| [15_DETAILED_PLACEMENT](15_DETAILED_PLACEMENT/README.md) | legalisation | OpenROAD |
| [16_CLOCK_TREE_SYNTHESIS](16_CLOCK_TREE_SYNTHESIS/README.md) | clock tree | TritonCTS |
| [17_POST_CTS_OPTIMIZATION](17_POST_CTS_OPTIMIZATION/README.md) | timing repair | OpenROAD |
| [18_GLOBAL_ROUTING](18_GLOBAL_ROUTING/README.md) | global routing | FastRoute |
| [19_DETAILED_ROUTING](19_DETAILED_ROUTING/README.md) | detailed routing | TritonRoute |
| [20_POST_ROUTE_ANTENNA_REPAIR](20_POST_ROUTE_ANTENNA_REPAIR/README.md) | antenna check and repair | OpenROAD |
| [21_FILLER_DECAP_INSERTION](21_FILLER_DECAP_INSERTION/README.md) | fill and decap | OpenROAD |
| [22_PARASITIC_EXTRACTION](22_PARASITIC_EXTRACTION/README.md) | parasitic extraction | OpenRCX |
| [23_STA_POST_PNR](23_STA_POST_PNR/README.md) | signoff timing and SDF | OpenSTA |
| [24_POST_LAYOUT_GLS](24_POST_LAYOUT_GLS/README.md) | gate-level simulation | Icarus, cocotb |
| [25_POWER_AND_IR_DROP](25_POWER_AND_IR_DROP/README.md) | power and IR drop | OpenSTA, PSM |
| [26_GDS_STREAMOUT_AND_FILL](26_GDS_STREAMOUT_AND_FILL/README.md) | GDS and LEF output | KLayout, Magic |
| [27_PHYSICAL_VERIFICATION_DRC](27_PHYSICAL_VERIFICATION_DRC/README.md) | design rule check | KLayout |
| [28_LVS_AND_FINAL_LEC](28_LVS_AND_FINAL_LEC/README.md) | LVS and netlist-to-RTL equivalence | netgen, yosys + ABC |
| [29_TT_PRECHECK](29_TT_PRECHECK/README.md) | Tiny Tapeout precheck | TT precheck action |

## Every file in this folder

One row per file in the repository, by step folder. The table is made by `python3 scripts/files_index.py --write`; `make check` and CI compare it with the files on disk.

<!-- files_index:begin -->
### 00_PDK

| File | Contents | Size |
|---|---|---|
| [01_TECH_LEF/README.md](00_PDK/01_TECH_LEF/README.md) | What this folder holds: the technology and abstract LEF views, with a link for every file that is too large to copy. | 3.0 kB |
| [01_TECH_LEF/RM_IHPSG13_1P_512x16_c2_bm_bist.lef](00_PDK/01_TECH_LEF/RM_IHPSG13_1P_512x16_c2_bm_bist.lef) | Abstract view of the 512x16 SRAM macro: outline, pins and blockages. | 74.0 kB |
| [01_TECH_LEF/reports/13-openroad-floorplan.config.tracks](00_PDK/01_TECH_LEF/reports/13-openroad-floorplan.config.tracks) | Routing track pitch and offset per layer as this run used them. | 380 B |
| [01_TECH_LEF/sg13cmos5l_tech.lef](00_PDK/01_TECH_LEF/sg13cmos5l_tech.lef) | Technology LEF of IHP SG13 CMOS5L: routing layers, vias and their rules. | 21.5 kB |
| [01_TECH_LEF/tracks.info](00_PDK/01_TECH_LEF/tracks.info) | Default routing track pitch and offset per layer from the PDK. | 188 B |
| [02_LIBERTY/README.md](00_PDK/02_LIBERTY/README.md) | What this folder holds: the timing libraries (linked, not copied), with a link for every file that is too large to copy. | 3.0 kB |
| [03_SPICE_GDS/README.md](00_PDK/03_SPICE_GDS/README.md) | What this folder holds: the cell and SRAM layout and netlists, with a link for every file that is too large to copy. | 1.9 kB |
| [03_SPICE_GDS/RM_IHPSG13_1P_512x16_c2_bm_bist.cdl](00_PDK/03_SPICE_GDS/RM_IHPSG13_1P_512x16_c2_bm_bist.cdl) | Transistor netlist of the SRAM macro, the reference for LVS. | 404.0 kB |
| [03_SPICE_GDS/sg13cmos5l_stdcell.spice](00_PDK/03_SPICE_GDS/sg13cmos5l_stdcell.spice) | Transistor netlists of the standard cells, the reference for LVS. | 119.0 kB |
| [04_RCX_PARASITICS/IHP_rcx_patterns.rules](00_PDK/04_RCX_PARASITICS/IHP_rcx_patterns.rules) | OpenRCX rules: wire resistance and capacitance per layer, nominal corner. | 50.3 kB |
| [04_RCX_PARASITICS/README.md](00_PDK/04_RCX_PARASITICS/README.md) | What this folder holds: the extraction rules, with a link for every file that is too large to copy. | 961 B |
| [05_SIGNOFF_DECKS/README.md](00_PDK/05_SIGNOFF_DECKS/README.md) | What this folder holds: the DRC, extraction and LVS setup, with a link for every file that is too large to copy. | 1.9 kB |
| [05_SIGNOFF_DECKS/ihp-sg13cmos5l.drc](00_PDK/05_SIGNOFF_DECKS/ihp-sg13cmos5l.drc) | Top KLayout DRC deck; it loads the rule files of the PDK. | 17.2 kB |
| [05_SIGNOFF_DECKS/ihp-sg13cmos5l.magicrc](00_PDK/05_SIGNOFF_DECKS/ihp-sg13cmos5l.magicrc) | Magic startup file for this PDK. | 2.0 kB |
| [05_SIGNOFF_DECKS/ihp-sg13cmos5l.tech](00_PDK/05_SIGNOFF_DECKS/ihp-sg13cmos5l.tech) | Magic technology file: layers, extraction and streamout rules. | 18.9 kB |
| [05_SIGNOFF_DECKS/ihp-sg13cmos5l_setup.tcl](00_PDK/05_SIGNOFF_DECKS/ihp-sg13cmos5l_setup.tcl) | Netgen setup for LVS: which devices and pins count as equal. | 11.7 kB |
| [README.md](00_PDK/README.md) | What this folder holds: the PDK, pinned to one version, with a link for every file that is too large to copy. | 1.9 kB |
| [reports/pdk.json](00_PDK/reports/pdk.json) | PDK name, PDK commit and flow version recorded by the run. | 180 B |

### 01_SOURCE_FILES

| File | Contents | Size |
|---|---|---|
| [CORE/README.md](01_SOURCE_FILES/CORE/README.md) | What this folder holds: the Verilog modules, with a link for every file that is too large to copy. | 3.2 kB |
| [INCLUDES/README.md](01_SOURCE_FILES/INCLUDES/README.md) | What this folder holds: the generated instruction encodings, with a link for every file that is too large to copy. | 493 B |
| [README.md](01_SOURCE_FILES/README.md) | What this folder holds: the RTL, its source list and the specifications, with a link for every file that is too large to copy. | 1.8 kB |

### 02_RTL_LINT

| File | Contents | Size |
|---|---|---|
| [README.md](02_RTL_LINT/README.md) | What this folder holds: the lint and structure checks, with a link for every file that is too large to copy. | 1.8 kB |
| [reports/01-verilator-lint.verilator-lint.log](02_RTL_LINT/reports/01-verilator-lint.verilator-lint.log) | Verilator lint log of the RTL. | 290 B |
| [reports/06-yosys-synthesis.latch.rpt](02_RTL_LINT/reports/06-yosys-synthesis.latch.rpt) | Yosys latch report: which signals were checked, and that none became a latch. | 6.6 kB |
| [reports/06-yosys-synthesis.pre_synth_chk.rpt](02_RTL_LINT/reports/06-yosys-synthesis.pre_synth_chk.rpt) | Yosys check before synthesis: combinational loops and undriven or multiply driven nets. | 787 B |

### 03_FUNCTIONAL_VERIFICATION

| File | Contents | Size |
|---|---|---|
| [COCOTB/README.md](03_FUNCTIONAL_VERIFICATION/COCOTB/README.md) | What this folder holds: the cocotb system and block tests, with a link for every file that is too large to copy. | 6.2 kB |
| [COVERAGE/README.md](03_FUNCTIONAL_VERIFICATION/COVERAGE/README.md) | What this folder holds: the coverage reports, with a link for every file that is too large to copy. | 541 B |
| [README.md](03_FUNCTIONAL_VERIFICATION/README.md) | What this folder holds: the RTL and simulator tests, with a link for every file that is too large to copy. | 22.4 kB |
| [SV_TB/README.md](03_FUNCTIONAL_VERIFICATION/SV_TB/README.md) | What this folder holds: the testbench top, with a link for every file that is too large to copy. | 405 B |
| [WAVEFORMS/README.md](03_FUNCTIONAL_VERIFICATION/WAVEFORMS/README.md) | What this folder holds: the waveform files a run writes, with a link for every file that is too large to copy. | 407 B |

### 04_FORMAL_VERIFICATION

| File | Contents | Size |
|---|---|---|
| [BMC_PROOFS/README.md](04_FORMAL_VERIFICATION/BMC_PROOFS/README.md) | What this folder holds: the proof scripts and results, with a link for every file that is too large to copy. | 2.1 kB |
| [PROPERTIES/README.md](04_FORMAL_VERIFICATION/PROPERTIES/README.md) | What this folder holds: the assertions and the planted errors, with a link for every file that is too large to copy. | 5.1 kB |
| [README.md](04_FORMAL_VERIFICATION/README.md) | What this folder holds: the formal proofs, with a link for every file that is too large to copy. | 1.4 kB |

### 05_CONSTRAINTS

| File | Contents | Size |
|---|---|---|
| [README.md](05_CONSTRAINTS/README.md) | What this folder holds: the clock, die, macro and repair limits, with a link for every file that is too large to copy. | 3.4 kB |
| [reports/17-odb-manualmacroplacement.placement.cfg](05_CONSTRAINTS/reports/17-odb-manualmacroplacement.placement.cfg) | Position and orientation of the SRAM macro as the run applied it. | 26 B |
| [reports/commit_id.json](05_CONSTRAINTS/reports/commit_id.json) | Commit, repository and CI run the build came from. | 223 B |
| [reports/resolved.json](05_CONSTRAINTS/reports/resolved.json) | Every flow setting after resolution: defaults, PDK and src/config.json merged. | 24.5 kB |
| [reports/tt_um_notcleo_jspe.sdc](05_CONSTRAINTS/reports/tt_um_notcleo_jspe.sdc) | Timing constraints the flow used: clock, input and output delays, derate. | 8.4 kB |

### 06_FLOW_SCRIPTS

| File | Contents | Size |
|---|---|---|
| [README.md](06_FLOW_SCRIPTS/README.md) | What this folder holds: the commands, settings and logs of the whole run, with a link for every file that is too large to copy. | 11.5 kB |
| [reports/01-verilator-lint.commands.txt](06_FLOW_SCRIPTS/reports/01-verilator-lint.commands.txt) | Exact tool command of the flow step for Verilator lint. | 1.6 kB |
| [reports/06-yosys-synthesis.commands.txt](06_FLOW_SCRIPTS/reports/06-yosys-synthesis.commands.txt) | Exact tool command of the flow step for synthesis. | 403 B |
| [reports/13-openroad-floorplan.commands.txt](06_FLOW_SCRIPTS/reports/13-openroad-floorplan.commands.txt) | Exact tool command of the flow step for floorplanning. | 263 B |
| [reports/17-odb-manualmacroplacement.commands.txt](06_FLOW_SCRIPTS/reports/17-odb-manualmacroplacement.commands.txt) | Exact tool command of the flow step for SRAM placement. | 1.1 kB |
| [reports/19-openroad-tapendcapinsertion.commands.txt](06_FLOW_SCRIPTS/reports/19-openroad-tapendcapinsertion.commands.txt) | Exact tool command of the flow step for tap and endcap insertion. | 270 B |
| [reports/21-openroad-generatepdn.commands.txt](06_FLOW_SCRIPTS/reports/21-openroad-generatepdn.commands.txt) | Exact tool command of the flow step for power grid generation. | 259 B |
| [reports/27-odb-applydeftemplate.commands.txt](06_FLOW_SCRIPTS/reports/27-odb-applydeftemplate.commands.txt) | Exact tool command of the flow step for applying the Tiny Tapeout pin template. | 1.0 kB |
| [reports/28-openroad-globalplacement.commands.txt](06_FLOW_SCRIPTS/reports/28-openroad-globalplacement.commands.txt) | Exact tool command of the flow step for global placement. | 263 B |
| [reports/32-openroad-repairdesignpostgpl.commands.txt](06_FLOW_SCRIPTS/reports/32-openroad-repairdesignpostgpl.commands.txt) | Exact tool command of the flow step for design repair after global placement. | 277 B |
| [reports/34-openroad-detailedplacement.commands.txt](06_FLOW_SCRIPTS/reports/34-openroad-detailedplacement.commands.txt) | Exact tool command of the flow step for detailed placement. | 265 B |
| [reports/35-openroad-cts.commands.txt](06_FLOW_SCRIPTS/reports/35-openroad-cts.commands.txt) | Exact tool command of the flow step for clock tree synthesis. | 251 B |
| [reports/37-openroad-resizertimingpostcts.commands.txt](06_FLOW_SCRIPTS/reports/37-openroad-resizertimingpostcts.commands.txt) | Exact tool command of the flow step for timing repair after the clock tree. | 283 B |
| [reports/39-openroad-globalrouting.commands.txt](06_FLOW_SCRIPTS/reports/39-openroad-globalrouting.commands.txt) | Exact tool command of the flow step for global routing. | 261 B |
| [reports/43-openroad-repairantennas.1-openroad-diodeinsertion.commands.txt](06_FLOW_SCRIPTS/reports/43-openroad-repairantennas.1-openroad-diodeinsertion.commands.txt) | Exact tool command of the flow step for antenna diode insertion. | 299 B |
| [reports/43-openroad-repairantennas.2-openroad-checkantennas.commands.txt](06_FLOW_SCRIPTS/reports/43-openroad-repairantennas.2-openroad-checkantennas.commands.txt) | Exact tool command of the flow step for the antenna check after diode insertion. | 297 B |
| [reports/45-openroad-detailedrouting.commands.txt](06_FLOW_SCRIPTS/reports/45-openroad-detailedrouting.commands.txt) | Exact tool command of the flow step for detailed routing. | 263 B |
| [reports/53-openroad-fillinsertion.commands.txt](06_FLOW_SCRIPTS/reports/53-openroad-fillinsertion.commands.txt) | Exact tool command of the flow step for filler and decap insertion. | 262 B |
| [reports/55-openroad-rcx.commands.txt](06_FLOW_SCRIPTS/reports/55-openroad-rcx.commands.txt) | Exact tool command of the flow step for parasitic extraction. | 251 B |
| [reports/56-openroad-stapostpnr.commands.txt](06_FLOW_SCRIPTS/reports/56-openroad-stapostpnr.commands.txt) | Exact tool command of the flow step for sign-off timing and power. | 3.1 kB |
| [reports/57-openroad-irdropreport.commands.txt](06_FLOW_SCRIPTS/reports/57-openroad-irdropreport.commands.txt) | Exact tool command of the flow step for IR drop analysis. | 263 B |
| [reports/58-magic-streamout.commands.txt](06_FLOW_SCRIPTS/reports/58-magic-streamout.commands.txt) | Exact tool command of the flow step for GDS output with Magic. | 596 B |
| [reports/59-klayout-streamout.commands.txt](06_FLOW_SCRIPTS/reports/59-klayout-streamout.commands.txt) | Exact tool command of the flow step for GDS output with KLayout. | 2.0 kB |
| [reports/63-klayout-drc.commands.txt](06_FLOW_SCRIPTS/reports/63-klayout-drc.commands.txt) | Exact tool command of the flow step for KLayout DRC. | 879 B |
| [reports/65-magic-spiceextraction.commands.txt](06_FLOW_SCRIPTS/reports/65-magic-spiceextraction.commands.txt) | Exact tool command of the flow step for SPICE extraction from the layout. | 298 B |
| [reports/67-netgen-lvs.commands.txt](06_FLOW_SCRIPTS/reports/67-netgen-lvs.commands.txt) | Exact tool command of the flow step for LVS. | 102 B |
| [reports/flow.log](06_FLOW_SCRIPTS/reports/flow.log) | Log of the whole LibreLane run, step by step. | 79.1 kB |
| [reports/metrics.csv](06_FLOW_SCRIPTS/reports/metrics.csv) | Final flow metrics as one table, as submitted to Tiny Tapeout. | 11.3 kB |
| [reports/metrics.json](06_FLOW_SCRIPTS/reports/metrics.json) | Final flow metrics: area, timing, power, DRC and LVS counts. | 12.8 kB |
| [reports/resolved.json](06_FLOW_SCRIPTS/reports/resolved.json) | Every flow setting after resolution: defaults, PDK and src/config.json merged. | 24.5 kB |
| [reports/warning.log](06_FLOW_SCRIPTS/reports/warning.log) | All warnings of the LibreLane run. | 61.5 kB |

### 07_SYNTHESIS

| File | Contents | Size |
|---|---|---|
| [README.md](07_SYNTHESIS/README.md) | What this folder holds: logic synthesis, with a link for every file that is too large to copy. | 3.0 kB |
| [reports/06-yosys-synthesis.chk.rpt](07_SYNTHESIS/reports/06-yosys-synthesis.chk.rpt) | Yosys check after synthesis: loops and undriven or multiply driven nets. | 129 B |
| [reports/06-yosys-synthesis.latch.rpt](07_SYNTHESIS/reports/06-yosys-synthesis.latch.rpt) | Yosys latch report: which signals were checked, and that none became a latch. | 6.6 kB |
| [reports/06-yosys-synthesis.pre_synth_chk.rpt](07_SYNTHESIS/reports/06-yosys-synthesis.pre_synth_chk.rpt) | Yosys check before synthesis: combinational loops and undriven or multiply driven nets. | 787 B |
| [reports/06-yosys-synthesis.stat.rpt](07_SYNTHESIS/reports/06-yosys-synthesis.stat.rpt) | Cell counts and area per cell type after synthesis. | 2.5 kB |
| [reports/06-yosys-synthesis.yosys-synthesis.log](07_SYNTHESIS/reports/06-yosys-synthesis.yosys-synthesis.log) | Full Yosys log of synthesis and technology mapping. | 1.6 MB |
| [reports/synthesis-stats.txt](07_SYNTHESIS/reports/synthesis-stats.txt) | Cell statistics after synthesis, as the Tiny Tapeout action extracts them. | 2.5 kB |

### 08_FLOORPLANNING

| File | Contents | Size |
|---|---|---|
| [README.md](08_FLOORPLANNING/README.md) | What this folder holds: the floorplan step, with a link for every file that is too large to copy. | 2.2 kB |
| [reports/13-openroad-floorplan.openroad-floorplan.log](08_FLOORPLANNING/reports/13-openroad-floorplan.openroad-floorplan.log) | Tool log of floorplanning. | 15.2 kB |
| [reports/18-openroad-cutrows.openroad-cutrows.log](08_FLOORPLANNING/reports/18-openroad-cutrows.openroad-cutrows.log) | Tool log of cutting the cell rows around the SRAM. | 11.7 kB |

### 09_TAP_ENDCAP_INSERTION

| File | Contents | Size |
|---|---|---|
| [README.md](09_TAP_ENDCAP_INSERTION/README.md) | What this folder holds: tap and endcap cells, with a link for every file that is too large to copy. | 1.4 kB |
| [reports/19-openroad-tapendcapinsertion.openroad-tapendcapinsertion.log](09_TAP_ENDCAP_INSERTION/reports/19-openroad-tapendcapinsertion.openroad-tapendcapinsertion.log) | Tool log of tap and endcap insertion. | 12.1 kB |

### 10_IO_PLACEMENT

| File | Contents | Size |
|---|---|---|
| [README.md](10_IO_PLACEMENT/README.md) | What this folder holds: pin placement, with a link for every file that is too large to copy. | 2.0 kB |
| [reports/27-odb-applydeftemplate.odb-applydeftemplate.log](10_IO_PLACEMENT/reports/27-odb-applydeftemplate.odb-applydeftemplate.log) | Tool log of applying the Tiny Tapeout pin template. | 6.0 kB |
| [reports/49-odb-reportdisconnectedpins.full_disconnected_pins_table.txt](10_IO_PLACEMENT/reports/49-odb-reportdisconnectedpins.full_disconnected_pins_table.txt) | Power and signal pins of the chip and the SRAM, and which of them are not connected. | 4.7 kB |

### 11_MACRO_PLACEMENT

| File | Contents | Size |
|---|---|---|
| [README.md](11_MACRO_PLACEMENT/README.md) | What this folder holds: SRAM placement, with a link for every file that is too large to copy. | 2.3 kB |
| [reports/11-openroad-checkmacroinstances.openroad-checkmacroinstances.log](11_MACRO_PLACEMENT/reports/11-openroad-checkmacroinstances.openroad-checkmacroinstances.log) | Tool log of the macro instance check. | 10.7 kB |
| [reports/17-odb-manualmacroplacement.odb-manualmacroplacement.log](11_MACRO_PLACEMENT/reports/17-odb-manualmacroplacement.odb-manualmacroplacement.log) | Tool log of SRAM placement. | 220 B |
| [reports/17-odb-manualmacroplacement.placement.cfg](11_MACRO_PLACEMENT/reports/17-odb-manualmacroplacement.placement.cfg) | Position and orientation of the SRAM macro as the run applied it. | 26 B |

### 12_PDN_GENERATION

| File | Contents | Size |
|---|---|---|
| [README.md](12_PDN_GENERATION/README.md) | What this folder holds: the power grid, with a link for every file that is too large to copy. | 2.2 kB |
| [reports/21-openroad-generatepdn.VGND-grid-errors.rpt](12_PDN_GENERATION/reports/21-openroad-generatepdn.VGND-grid-errors.rpt) | Ground grid shapes that are not connected (empty: none). | 1 B |
| [reports/21-openroad-generatepdn.VPWR-grid-errors.rpt](12_PDN_GENERATION/reports/21-openroad-generatepdn.VPWR-grid-errors.rpt) | Supply grid shapes that are not connected (empty: none). | 1 B |
| [reports/21-openroad-generatepdn.openroad-generatepdn.log](12_PDN_GENERATION/reports/21-openroad-generatepdn.openroad-generatepdn.log) | Tool log of power grid generation. | 21.1 kB |

### 13_GLOBAL_PLACEMENT

| File | Contents | Size |
|---|---|---|
| [README.md](13_GLOBAL_PLACEMENT/README.md) | What this folder holds: global placement, with a link for every file that is too large to copy. | 1.8 kB |
| [reports/28-openroad-globalplacement.openroad-globalplacement.log](13_GLOBAL_PLACEMENT/reports/28-openroad-globalplacement.openroad-globalplacement.log) | Tool log of global placement. | 41.4 kB |

### 14_PRE_CTS_OPTIMIZATION

| File | Contents | Size |
|---|---|---|
| [README.md](14_PRE_CTS_OPTIMIZATION/README.md) | What this folder holds: buffering before the clock tree, with a link for every file that is too large to copy. | 3.0 kB |
| [reports/31-openroad-stamidpnr.tns.max.rpt](14_PRE_CTS_OPTIMIZATION/reports/31-openroad-stamidpnr.tns.max.rpt) | Total negative setup slack before the clock tree, estimated wires. | 271 B |
| [reports/31-openroad-stamidpnr.ws.max.rpt](14_PRE_CTS_OPTIMIZATION/reports/31-openroad-stamidpnr.ws.max.rpt) | Worst setup slack before the clock tree, estimated wires. | 289 B |
| [reports/31-openroad-stamidpnr.ws.min.rpt](14_PRE_CTS_OPTIMIZATION/reports/31-openroad-stamidpnr.ws.min.rpt) | Worst hold slack before the clock tree, estimated wires. | 291 B |
| [reports/32-openroad-repairdesignpostgpl.openroad-repairdesignpostgpl.log](14_PRE_CTS_OPTIMIZATION/reports/32-openroad-repairdesignpostgpl.openroad-repairdesignpostgpl.log) | Tool log of design repair after global placement. | 19.4 kB |

### 15_DETAILED_PLACEMENT

| File | Contents | Size |
|---|---|---|
| [README.md](15_DETAILED_PLACEMENT/README.md) | What this folder holds: detailed placement, with a link for every file that is too large to copy. | 1.7 kB |
| [reports/34-openroad-detailedplacement.openroad-detailedplacement.log](15_DETAILED_PLACEMENT/reports/34-openroad-detailedplacement.openroad-detailedplacement.log) | Tool log of detailed placement. | 13.4 kB |

### 16_CLOCK_TREE_SYNTHESIS

| File | Contents | Size |
|---|---|---|
| [README.md](16_CLOCK_TREE_SYNTHESIS/README.md) | What this folder holds: the clock tree, with a link for every file that is too large to copy. | 2.7 kB |
| [reports/35-openroad-cts.cts.rpt](16_CLOCK_TREE_SYNTHESIS/reports/35-openroad-cts.cts.rpt) | Clock tree result: roots, buffers, subnets and sinks. | 297 B |
| [reports/35-openroad-cts.openroad-cts.log](16_CLOCK_TREE_SYNTHESIS/reports/35-openroad-cts.openroad-cts.log) | Tool log of clock tree synthesis. | 25.4 kB |
| [reports/36-openroad-stamidpnr-1.skew.max.rpt](16_CLOCK_TREE_SYNTHESIS/reports/36-openroad-stamidpnr-1.skew.max.rpt) | Clock skew for setup checks right after clock tree synthesis, estimated wires. | 516 B |
| [reports/36-openroad-stamidpnr-1.ws.max.rpt](16_CLOCK_TREE_SYNTHESIS/reports/36-openroad-stamidpnr-1.ws.max.rpt) | Worst setup slack right after clock tree synthesis, estimated wires. | 289 B |
| [reports/36-openroad-stamidpnr-1.ws.min.rpt](16_CLOCK_TREE_SYNTHESIS/reports/36-openroad-stamidpnr-1.ws.min.rpt) | Worst hold slack right after clock tree synthesis, estimated wires. | 293 B |

### 17_POST_CTS_OPTIMIZATION

| File | Contents | Size |
|---|---|---|
| [README.md](17_POST_CTS_OPTIMIZATION/README.md) | What this folder holds: timing repair after the clock tree, with a link for every file that is too large to copy. | 3.1 kB |
| [reports/37-openroad-resizertimingpostcts.openroad-resizertimingpostcts.log](17_POST_CTS_OPTIMIZATION/reports/37-openroad-resizertimingpostcts.openroad-resizertimingpostcts.log) | Tool log of timing repair after the clock tree. | 39.9 kB |
| [reports/38-openroad-stamidpnr-2.ws.max.rpt](17_POST_CTS_OPTIMIZATION/reports/38-openroad-stamidpnr-2.ws.max.rpt) | Worst setup slack after post-CTS timing repair, estimated wires. | 289 B |
| [reports/38-openroad-stamidpnr-2.ws.min.rpt](17_POST_CTS_OPTIMIZATION/reports/38-openroad-stamidpnr-2.ws.min.rpt) | Worst hold slack after post-CTS timing repair, estimated wires. | 285 B |
| [reports/41-openroad-repairdesignpostgrt.openroad-repairdesignpostgrt.log](17_POST_CTS_OPTIMIZATION/reports/41-openroad-repairdesignpostgrt.openroad-repairdesignpostgrt.log) | Tool log of design repair after global routing. | 92.4 kB |

### 18_GLOBAL_ROUTING

| File | Contents | Size |
|---|---|---|
| [README.md](18_GLOBAL_ROUTING/README.md) | What this folder holds: global routing, with a link for every file that is too large to copy. | 1.8 kB |
| [reports/39-openroad-globalrouting.openroad-globalrouting.log](18_GLOBAL_ROUTING/reports/39-openroad-globalrouting.openroad-globalrouting.log) | Tool log of global routing. | 14.3 kB |

### 19_DETAILED_ROUTING

| File | Contents | Size |
|---|---|---|
| [README.md](19_DETAILED_ROUTING/README.md) | What this folder holds: detailed routing, with a link for every file that is too large to copy. | 2.6 kB |
| [reports/45-openroad-detailedrouting.openroad-detailedrouting.log](19_DETAILED_ROUTING/reports/45-openroad-detailedrouting.openroad-detailedrouting.log) | Tool log of detailed routing. | 40.4 kB |
| [reports/45-openroad-detailedrouting.tt_um_notcleo_jspe.drc](19_DETAILED_ROUTING/reports/45-openroad-detailedrouting.tt_um_notcleo_jspe.drc) | Routing rule violations left after detailed routing (empty: none). | 0 B |
| [reports/51-odb-reportwirelength.wire_lengths.csv](19_DETAILED_ROUTING/reports/51-odb-reportwirelength.wire_lengths.csv) | Routed length of every net. | 616.4 kB |

### 20_POST_ROUTE_ANTENNA_REPAIR

| File | Contents | Size |
|---|---|---|
| [README.md](20_POST_ROUTE_ANTENNA_REPAIR/README.md) | What this folder holds: antenna checks and repair, with a link for every file that is too large to copy. | 3.0 kB |
| [reports/40-openroad-checkantennas.antenna_summary.rpt](20_POST_ROUTE_ANTENNA_REPAIR/reports/40-openroad-checkantennas.antenna_summary.rpt) | Antenna violations after global routing, before repair. | 1.5 kB |
| [reports/43-openroad-repairantennas.antenna_summary.rpt](20_POST_ROUTE_ANTENNA_REPAIR/reports/43-openroad-repairantennas.antenna_summary.rpt) | Antenna violations after the diodes were inserted. | 518 B |
| [reports/43-openroad-repairantennas.openroad-diodeinsertion.log](20_POST_ROUTE_ANTENNA_REPAIR/reports/43-openroad-repairantennas.openroad-diodeinsertion.log) | Tool log of antenna repair. | 12.3 kB |
| [reports/47-openroad-checkantennas-1.antenna.rpt](20_POST_ROUTE_ANTENNA_REPAIR/reports/47-openroad-checkantennas-1.antenna.rpt) | Antenna check after detailed routing: violating nets and pins. | 80 B |
| [reports/47-openroad-checkantennas-1.antenna_summary.rpt](20_POST_ROUTE_ANTENNA_REPAIR/reports/47-openroad-checkantennas-1.antenna_summary.rpt) | Antenna violations after detailed routing (empty table: none). | 518 B |

### 21_FILLER_DECAP_INSERTION

| File | Contents | Size |
|---|---|---|
| [README.md](21_FILLER_DECAP_INSERTION/README.md) | What this folder holds: filler and decap cells, with a link for every file that is too large to copy. | 2.7 kB |
| [reports/53-openroad-fillinsertion.openroad-fillinsertion.log](21_FILLER_DECAP_INSERTION/reports/53-openroad-fillinsertion.openroad-fillinsertion.log) | Tool log of filler and decap insertion. | 12.3 kB |
| [reports/54-odb-cellfrequencytables.cell.rpt](21_FILLER_DECAP_INSERTION/reports/54-odb-cellfrequencytables.cell.rpt) | Cell count and area of every library cell in the final layout. | 10.8 kB |
| [reports/54-odb-cellfrequencytables.cell_function.rpt](21_FILLER_DECAP_INSERTION/reports/54-odb-cellfrequencytables.cell_function.rpt) | Cell count and area by function: logic, buffers, flops, filler, decap. | 1.8 kB |

### 22_PARASITIC_EXTRACTION

| File | Contents | Size |
|---|---|---|
| [README.md](22_PARASITIC_EXTRACTION/README.md) | What this folder holds: parasitic extraction, with a link for every file that is too large to copy. | 1.1 kB |
| [reports/55-openroad-rcx.rcx.log](22_PARASITIC_EXTRACTION/reports/55-openroad-rcx.rcx.log) | Tool log of parasitic extraction. | 4.6 kB |

### 23_STA_POST_PNR

| File | Contents | Size |
|---|---|---|
| [README.md](23_STA_POST_PNR/README.md) | What this folder holds: sign-off timing, with a link for every file that is too large to copy. | 14.8 kB |
| [reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.checks.rpt](23_STA_POST_PNR/reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.checks.rpt) | Constraint checks in the fast corner (1.32 V, -40 °C): unconstrained paths, slew, fanout and capacitance violations, nets without wire data. | 6.1 kB |
| [reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.clock.rpt](23_STA_POST_PNR/reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.clock.rpt) | Clock definition and clock tree properties in the fast corner (1.32 V, -40 °C). | 1.7 kB |
| [reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.skew.max.rpt](23_STA_POST_PNR/reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.skew.max.rpt) | Clock skew for setup checks in the fast corner (1.32 V, -40 °C). | 432 B |
| [reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.skew.min.rpt](23_STA_POST_PNR/reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.skew.min.rpt) | Clock skew for hold checks in the fast corner (1.32 V, -40 °C). | 426 B |
| [reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.tns.max.rpt](23_STA_POST_PNR/reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.tns.max.rpt) | Total negative setup slack in the fast corner (1.32 V, -40 °C); 0 means every path meets setup. | 208 B |
| [reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.tns.min.rpt](23_STA_POST_PNR/reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.tns.min.rpt) | Total negative hold slack in the fast corner (1.32 V, -40 °C); 0 means every path meets hold. | 207 B |
| [reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.violator_list.rpt](23_STA_POST_PNR/reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.violator_list.rpt) | List of the paths that fail timing in the fast corner (1.32 V, -40 °C) (empty: none). | 168 B |
| [reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.ws.max.rpt](23_STA_POST_PNR/reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.ws.max.rpt) | Worst setup slack in the fast corner (1.32 V, -40 °C). | 213 B |
| [reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.ws.min.rpt](23_STA_POST_PNR/reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.ws.min.rpt) | Worst hold slack in the fast corner (1.32 V, -40 °C). | 214 B |
| [reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.checks.rpt](23_STA_POST_PNR/reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.checks.rpt) | Constraint checks in the slow corner (1.08 V, 125 °C): unconstrained paths, slew, fanout and capacitance violations, nets without wire data. | 20.1 kB |
| [reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.clock.rpt](23_STA_POST_PNR/reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.clock.rpt) | Clock definition and clock tree properties in the slow corner (1.08 V, 125 °C). | 1.7 kB |
| [reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.skew.max.rpt](23_STA_POST_PNR/reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.skew.max.rpt) | Clock skew for setup checks in the slow corner (1.08 V, 125 °C). | 432 B |
| [reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.skew.min.rpt](23_STA_POST_PNR/reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.skew.min.rpt) | Clock skew for hold checks in the slow corner (1.08 V, 125 °C). | 426 B |
| [reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.tns.max.rpt](23_STA_POST_PNR/reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.tns.max.rpt) | Total negative setup slack in the slow corner (1.08 V, 125 °C); 0 means every path meets setup. | 208 B |
| [reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.tns.min.rpt](23_STA_POST_PNR/reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.tns.min.rpt) | Total negative hold slack in the slow corner (1.08 V, 125 °C); 0 means every path meets hold. | 207 B |
| [reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.violator_list.rpt](23_STA_POST_PNR/reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.violator_list.rpt) | List of the paths that fail timing in the slow corner (1.08 V, 125 °C) (empty: none). | 168 B |
| [reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.ws.max.rpt](23_STA_POST_PNR/reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.ws.max.rpt) | Worst setup slack in the slow corner (1.08 V, 125 °C). | 213 B |
| [reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.ws.min.rpt](23_STA_POST_PNR/reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.ws.min.rpt) | Worst hold slack in the slow corner (1.08 V, 125 °C). | 213 B |
| [reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.checks.rpt](23_STA_POST_PNR/reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.checks.rpt) | Constraint checks in the typical corner (1.20 V, 25 °C): unconstrained paths, slew, fanout and capacitance violations, nets without wire data. | 6.1 kB |
| [reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.clock.rpt](23_STA_POST_PNR/reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.clock.rpt) | Clock definition and clock tree properties in the typical corner (1.20 V, 25 °C). | 1.7 kB |
| [reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.skew.max.rpt](23_STA_POST_PNR/reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.skew.max.rpt) | Clock skew for setup checks in the typical corner (1.20 V, 25 °C). | 430 B |
| [reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.skew.min.rpt](23_STA_POST_PNR/reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.skew.min.rpt) | Clock skew for hold checks in the typical corner (1.20 V, 25 °C). | 424 B |
| [reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.tns.max.rpt](23_STA_POST_PNR/reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.tns.max.rpt) | Total negative setup slack in the typical corner (1.20 V, 25 °C); 0 means every path meets setup. | 206 B |
| [reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.tns.min.rpt](23_STA_POST_PNR/reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.tns.min.rpt) | Total negative hold slack in the typical corner (1.20 V, 25 °C); 0 means every path meets hold. | 205 B |
| [reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.violator_list.rpt](23_STA_POST_PNR/reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.violator_list.rpt) | List of the paths that fail timing in the typical corner (1.20 V, 25 °C) (empty: none). | 168 B |
| [reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.ws.max.rpt](23_STA_POST_PNR/reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.ws.max.rpt) | Worst setup slack in the typical corner (1.20 V, 25 °C). | 210 B |
| [reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.ws.min.rpt](23_STA_POST_PNR/reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.ws.min.rpt) | Worst hold slack in the typical corner (1.20 V, 25 °C). | 211 B |
| [reports/56-openroad-stapostpnr.summary.rpt](23_STA_POST_PNR/reports/56-openroad-stapostpnr.summary.rpt) | Sign-off timing summary of all corners: slack, violations, slew and capacitance. | 2.6 kB |

### 24_POST_LAYOUT_GLS

| File | Contents | Size |
|---|---|---|
| [README.md](24_POST_LAYOUT_GLS/README.md) | What this folder holds: gate-level simulation, with a link for every file that is too large to copy. | 3.7 kB |
| [reports/gls_func_pass_fail.rpt](24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt) | Result of every gate-level test of the GDS run, one line per test. | 10.0 kB |

### 25_POWER_AND_IR_DROP

| File | Contents | Size |
|---|---|---|
| [README.md](25_POWER_AND_IR_DROP/README.md) | What this folder holds: power and IR drop, with a link for every file that is too large to copy. | 4.2 kB |
| [reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.power.rpt](25_POWER_AND_IR_DROP/reports/56-openroad-stapostpnr.nom_fast_1p32V_m40C.power.rpt) | Power by group (sequential, combinational, clock, macro) in the fast corner (1.32 V, -40 °C), default activity. | 1.1 kB |
| [reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.power.rpt](25_POWER_AND_IR_DROP/reports/56-openroad-stapostpnr.nom_slow_1p08V_125C.power.rpt) | Power by group (sequential, combinational, clock, macro) in the slow corner (1.08 V, 125 °C), default activity. | 1.1 kB |
| [reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.power.rpt](25_POWER_AND_IR_DROP/reports/56-openroad-stapostpnr.nom_typ_1p20V_25C.power.rpt) | Power by group (sequential, combinational, clock, macro) in the typical corner (1.20 V, 25 °C), default activity. | 1.1 kB |
| [reports/57-openroad-irdropreport.irdrop.rpt](25_POWER_AND_IR_DROP/reports/57-openroad-irdropreport.irdrop.rpt) | Worst and average IR drop on the supply and ground nets. | 1.0 kB |
| [reports/57-openroad-irdropreport.openroad-irdropreport.log](25_POWER_AND_IR_DROP/reports/57-openroad-irdropreport.openroad-irdropreport.log) | Tool log of IR drop analysis. | 11.8 kB |

### 26_GDS_STREAMOUT_AND_FILL

| File | Contents | Size |
|---|---|---|
| [README.md](26_GDS_STREAMOUT_AND_FILL/README.md) | What this folder holds: GDS and LEF output, with a link for every file that is too large to copy. | 3.5 kB |
| [reports/58-magic-streamout.magic-streamout.log](26_GDS_STREAMOUT_AND_FILL/reports/58-magic-streamout.magic-streamout.log) | Tool log of GDS output with Magic. | 22.7 kB |
| [reports/59-klayout-streamout.klayout-streamout.log](26_GDS_STREAMOUT_AND_FILL/reports/59-klayout-streamout.klayout-streamout.log) | Tool log of GDS output with KLayout. | 322 B |
| [reports/61-magic-writelef.magic-writelef.log](26_GDS_STREAMOUT_AND_FILL/reports/61-magic-writelef.magic-writelef.log) | Tool log of writing the LEF view. | 17.7 kB |
| [reports/61-magic-writelef.tt_um_notcleo_jspe.lef](26_GDS_STREAMOUT_AND_FILL/reports/61-magic-writelef.tt_um_notcleo_jspe.lef) | Abstract view of the finished chip: outline, pins and blockages. | 19.1 kB |

### 27_PHYSICAL_VERIFICATION_DRC

| File | Contents | Size |
|---|---|---|
| [README.md](27_PHYSICAL_VERIFICATION_DRC/README.md) | What this folder holds: design rule checks, with a link for every file that is too large to copy. | 1.7 kB |
| [reports/63-klayout-drc.drc.klayout.json](27_PHYSICAL_VERIFICATION_DRC/reports/63-klayout-drc.drc.klayout.json) | Number of KLayout DRC violations per rule. | 8.1 kB |
| [reports/63-klayout-drc.drc.klayout.lyrdb](27_PHYSICAL_VERIFICATION_DRC/reports/63-klayout-drc.drc.klayout.lyrdb) | KLayout DRC report database, opened with the marker browser. | 66.0 kB |
| [reports/63-klayout-drc.klayout-drc.log](27_PHYSICAL_VERIFICATION_DRC/reports/63-klayout-drc.klayout-drc.log) | Tool log of KLayout DRC. | 63.3 kB |

### 28_LVS_AND_FINAL_LEC

| File | Contents | Size |
|---|---|---|
| [README.md](28_LVS_AND_FINAL_LEC/README.md) | What this folder holds: LVS and netlist-to-RTL equivalence, with a link for every file that is too large to copy. | 3.5 kB |
| [reports/65-magic-spiceextraction.magic-spiceextraction.log](28_LVS_AND_FINAL_LEC/reports/65-magic-spiceextraction.magic-spiceextraction.log) | Tool log of SPICE extraction from the layout. | 16.6 kB |
| [reports/67-netgen-lvs.lvs.netgen.json](28_LVS_AND_FINAL_LEC/reports/67-netgen-lvs.lvs.netgen.json) | LVS result in machine-readable form: devices, nets and pins of both netlists. | 21.5 kB |
| [reports/67-netgen-lvs.lvs.netgen.rpt](28_LVS_AND_FINAL_LEC/reports/67-netgen-lvs.lvs.netgen.rpt) | LVS comparison report: layout netlist against the final Verilog netlist. | 77.9 kB |
| [reports/67-netgen-lvs.lvs_script.lvs](28_LVS_AND_FINAL_LEC/reports/67-netgen-lvs.lvs_script.lvs) | Netgen script of the LVS run. | 1.4 kB |
| [reports/67-netgen-lvs.netgen-lvs.log](28_LVS_AND_FINAL_LEC/reports/67-netgen-lvs.netgen-lvs.log) | Tool log of LVS. | 20.4 kB |

### 29_TT_PRECHECK

| File | Contents | Size |
|---|---|---|
| [README.md](29_TT_PRECHECK/README.md) | What this folder holds: the Tiny Tapeout precheck, with a link for every file that is too large to copy. | 2.3 kB |
| [reports/commit_id.json](29_TT_PRECHECK/reports/commit_id.json) | Commit, repository and CI run the build came from. | 223 B |
| [reports/drc_pin_label.xml](29_TT_PRECHECK/reports/drc_pin_label.xml) | Precheck report: pin labels must lie on their metal. | 4.1 kB |
| [reports/drc_sg13cmos5l.xml](29_TT_PRECHECK/reports/drc_sg13cmos5l.xml) | Precheck report: full KLayout DRC. | 66.8 kB |
| [reports/drc_zero_area.xml](29_TT_PRECHECK/reports/drc_zero_area.xml) | Precheck report: shapes with zero area. | 447 B |
| [reports/results.md](29_TT_PRECHECK/reports/results.md) | Result of every Tiny Tapeout precheck, as a table. | 459 B |
| [reports/results.xml](29_TT_PRECHECK/reports/results.xml) | The same precheck results as JUnit XML. | 632 B |
<!-- files_index:end -->
