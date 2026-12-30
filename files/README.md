# files: the files of each ASIC flow step

[Root README](../README.md) · [verification](../docs/verification.md) · [log index](../docs/log_index.md) · [limits](../docs/limits.md)

- This folder holds the files of the whole layout flow: inputs, settings, reports and results.
- There is one folder per step, in the order of a standard ASIC flow. Each has a short guide and a table of its files.
- The design is `tt_um_notcleo_jspe` on IHP SG13 CMOS5L, with 8x4 Tiny Tapeout tiles and a 50 MHz clock.
- Text files are copied here. Large files, such as GDS and DEF, are linked.
- LibreLane's own step numbers in artifact paths differ from the folder numbers.
- RTL-vs-synthesis LEC, DFT scan insertion, ATPG, STA after DFT and synthesis-vs-CTS LEC have no folder: this flow does not run them.
- `29_TT_PRECHECK` is added for Tiny Tapeout.
- Which run each file comes from, and how to fetch the large ones: [notes](../docs/misc.md#sign-off-files).

| Folder | What is in it | Tool |
|---|---|---|
| [00_PDK](00_PDK/README.md) | PDK and libraries | ciel |
| [01_SOURCE_FILES](01_SOURCE_FILES/README.md) | RTL source and specifications | Verilog-2005 |
| [02_RTL_LINT](02_RTL_LINT/README.md) | lint | Verilator |
| [03_FUNCTIONAL_VERIFICATION](03_FUNCTIONAL_VERIFICATION/README.md) | RTL tests | Icarus, cocotb, pytest, sigrok |
| [04_FORMAL_VERIFICATION](04_FORMAL_VERIFICATION/README.md) | formal proofs | SymbiYosys |
| [05_CONSTRAINTS](05_CONSTRAINTS/README.md) | timing and physical constraints | SDC, JSON |
| [06_FLOW_SCRIPTS](06_FLOW_SCRIPTS/README.md) | step commands, settings, flow logs | LibreLane 3.1.0 |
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

One row per file, by step folder.

<!-- files_index:begin -->
### 00_PDK

| File | Contents | Size |
|---|---|---|
| [01_TECH_LEF/README.md](00_PDK/01_TECH_LEF/README.md) | Guide to this folder: the technology and abstract LEF views. | 1.2 kB |
| [01_TECH_LEF/RM_IHPSG13_1P_512x16_c2_bm_bist.lef](00_PDK/01_TECH_LEF/RM_IHPSG13_1P_512x16_c2_bm_bist.lef) | Outline, pins and blockages of the 512x16 SRAM macro. | 74.0 kB |
| [01_TECH_LEF/reports/13-openroad-floorplan.config.tracks](00_PDK/01_TECH_LEF/reports/13-openroad-floorplan.config.tracks) | Routing track pitch and offset per layer in this run. | 380 B |
| [01_TECH_LEF/sg13cmos5l_tech.lef](00_PDK/01_TECH_LEF/sg13cmos5l_tech.lef) | Technology LEF of IHP SG13 CMOS5L: routing layers, vias and their rules. | 21.5 kB |
| [01_TECH_LEF/tracks.info](00_PDK/01_TECH_LEF/tracks.info) | Default routing track pitch and offset per layer from the PDK. | 188 B |
| [02_LIBERTY/README.md](00_PDK/02_LIBERTY/README.md) | Guide to this folder: the timing libraries (linked, not copied). | 2.1 kB |
| [03_SPICE_GDS/README.md](00_PDK/03_SPICE_GDS/README.md) | Guide to this folder: the cell and SRAM layout and netlists. | 1.0 kB |
| [03_SPICE_GDS/RM_IHPSG13_1P_512x16_c2_bm_bist.cdl](00_PDK/03_SPICE_GDS/RM_IHPSG13_1P_512x16_c2_bm_bist.cdl) | Transistor netlist of the SRAM macro, the reference for LVS. | 404.0 kB |
| [03_SPICE_GDS/sg13cmos5l_stdcell.spice](00_PDK/03_SPICE_GDS/sg13cmos5l_stdcell.spice) | Transistor netlists of the standard cells, the reference for LVS. | 119.0 kB |
| [04_RCX_PARASITICS/IHP_rcx_patterns.rules](00_PDK/04_RCX_PARASITICS/IHP_rcx_patterns.rules) | OpenRCX rules: wire resistance and capacitance per layer, nominal corner. | 50.3 kB |
| [04_RCX_PARASITICS/README.md](00_PDK/04_RCX_PARASITICS/README.md) | Guide to this folder: the extraction rules. | 628 B |
| [05_SIGNOFF_DECKS/README.md](00_PDK/05_SIGNOFF_DECKS/README.md) | Guide to this folder: the DRC, extraction and LVS setup. | 774 B |
| [05_SIGNOFF_DECKS/ihp-sg13cmos5l.drc](00_PDK/05_SIGNOFF_DECKS/ihp-sg13cmos5l.drc) | Top KLayout DRC deck; it loads the rule files of the PDK. | 17.2 kB |
| [05_SIGNOFF_DECKS/ihp-sg13cmos5l.magicrc](00_PDK/05_SIGNOFF_DECKS/ihp-sg13cmos5l.magicrc) | Magic startup file for this PDK. | 2.0 kB |
| [05_SIGNOFF_DECKS/ihp-sg13cmos5l.tech](00_PDK/05_SIGNOFF_DECKS/ihp-sg13cmos5l.tech) | Magic technology file: layers, extraction and streamout rules. | 18.9 kB |
| [05_SIGNOFF_DECKS/ihp-sg13cmos5l_setup.tcl](00_PDK/05_SIGNOFF_DECKS/ihp-sg13cmos5l_setup.tcl) | Netgen setup for LVS: which devices and pins count as equal. | 11.7 kB |
| [README.md](00_PDK/README.md) | Guide to this folder: the PDK, pinned to one version. | 1.5 kB |
| [pdk.json](00_PDK/reports/pdk.json) | PDK name, PDK commit and flow version recorded by the run. | 177 B |

### 01_SOURCE_FILES

| File | Contents | Size |
|---|---|---|
| [CORE/README.md](01_SOURCE_FILES/CORE/README.md) | Guide to this folder: the Verilog modules. | 2.7 kB |
| [INCLUDES/README.md](01_SOURCE_FILES/INCLUDES/README.md) | Guide to this folder: the generated instruction encodings. | 460 B |
| [README.md](01_SOURCE_FILES/README.md) | Guide to this folder: the RTL, its source list and the specifications. | 1.5 kB |

### 02_RTL_LINT

| File | Contents | Size |
|---|---|---|
| [README.md](02_RTL_LINT/README.md) | Guide to this folder: the lint and structure checks. | 1.1 kB |
| [README.md](02_RTL_LINT/README.md) | Guide to this folder: the lint and structure checks. | 1.1 kB |
| [README.md](02_RTL_LINT/README.md) | Guide to this folder: the lint and structure checks. | 1.1 kB |
| [01-verilator-lint.verilator-lint.log](02_RTL_LINT/reports/01-verilator-lint.verilator-lint.log) | Verilator lint log of the RTL. | 290 B |
| [06-yosys-synthesis.latch.rpt](02_RTL_LINT/reports/06-yosys-synthesis.latch.rpt) | Yosys latch report: no signal became a latch. | 6.6 kB |
| [06-yosys-synthesis.pre_synth_chk.rpt](02_RTL_LINT/reports/06-yosys-synthesis.pre_synth_chk.rpt) | Yosys check before synthesis: loops, nets with no or several drivers. | 787 B |

### 03_FUNCTIONAL_VERIFICATION

| File | Contents | Size |
|---|---|---|
| [COCOTB/README.md](03_FUNCTIONAL_VERIFICATION/COCOTB/README.md) | Guide to this folder: the cocotb system and block tests. | 5.2 kB |
| [COVERAGE/README.md](03_FUNCTIONAL_VERIFICATION/COVERAGE/README.md) | Guide to this folder: the coverage reports. | 523 B |
| [COVERAGE/README.md](03_FUNCTIONAL_VERIFICATION/COVERAGE/README.md) | Guide to this folder: the coverage reports. | 523 B |
| [COVERAGE/README.md](03_FUNCTIONAL_VERIFICATION/COVERAGE/README.md) | Guide to this folder: the coverage reports. | 523 B |
| [README.md](03_FUNCTIONAL_VERIFICATION/README.md) | Guide to this folder: the RTL and simulator tests. | 18.8 kB |
| [README.md](03_FUNCTIONAL_VERIFICATION/README.md) | Guide to this folder: the RTL and simulator tests. | 18.8 kB |
| [README.md](03_FUNCTIONAL_VERIFICATION/README.md) | Guide to this folder: the RTL and simulator tests. | 18.8 kB |
| [SV_TB/README.md](03_FUNCTIONAL_VERIFICATION/SV_TB/README.md) | Guide to this folder: the testbench top. | 380 B |
| [WAVEFORMS/README.md](03_FUNCTIONAL_VERIFICATION/WAVEFORMS/README.md) | Guide to this folder: the waveform files a run writes. | 358 B |

### 04_FORMAL_VERIFICATION

| File | Contents | Size |
|---|---|---|
| [BMC_PROOFS/README.md](04_FORMAL_VERIFICATION/BMC_PROOFS/README.md) | Guide to this folder: the proof scripts and results. | 1.9 kB |
| [PROPERTIES/README.md](04_FORMAL_VERIFICATION/PROPERTIES/README.md) | Guide to this folder: the assertions and the planted errors. | 4.3 kB |
| [README.md](04_FORMAL_VERIFICATION/README.md) | Guide to this folder: the formal proofs. | 1.1 kB |

### 05_CONSTRAINTS

| File | Contents | Size |
|---|---|---|
| [README.md](05_CONSTRAINTS/README.md) | Guide to this folder: the clock, die, macro and repair limits. | 2.1 kB |
| [17-odb-manualmacroplacement.placement.cfg](05_CONSTRAINTS/reports/17-odb-manualmacroplacement.placement.cfg) | Position and orientation of the SRAM macro as the run applied it. | 26 B |
| [commit_id.json](05_CONSTRAINTS/reports/commit_id.json) | Commit, repository and CI run the build came from. | 223 B |
| [resolved.json](05_CONSTRAINTS/reports/resolved.json) | Every flow setting after resolution: defaults, PDK and src/config.json merged. | 24.5 kB |
| [tt_um_notcleo_jspe.sdc](05_CONSTRAINTS/reports/tt_um_notcleo_jspe.sdc) | Timing constraints the flow used: clock, input and output delays, derate. | 8.4 kB |

### 06_FLOW_SCRIPTS

| File | Contents | Size |
|---|---|---|
| [README.md](06_FLOW_SCRIPTS/README.md) | Guide to this folder: the commands, settings and logs of the whole run. | 5.4 kB |
| [README.md](06_FLOW_SCRIPTS/README.md) | Guide to this folder: the commands, settings and logs of the whole run. | 5.4 kB |
| [README.md](06_FLOW_SCRIPTS/README.md) | Guide to this folder: the commands, settings and logs of the whole run. | 5.4 kB |
| [01-verilator-lint.commands.txt](06_FLOW_SCRIPTS/reports/01-verilator-lint.commands.txt) | Tool command: Verilator lint. | 1.6 kB |
| [06-yosys-synthesis.commands.txt](06_FLOW_SCRIPTS/reports/06-yosys-synthesis.commands.txt) | Tool command: synthesis. | 403 B |
| [13-openroad-floorplan.commands.txt](06_FLOW_SCRIPTS/reports/13-openroad-floorplan.commands.txt) | Tool command: floorplanning. | 263 B |
| [17-odb-manualmacroplacement.commands.txt](06_FLOW_SCRIPTS/reports/17-odb-manualmacroplacement.commands.txt) | Tool command: SRAM placement. | 1.1 kB |
| [19-openroad-tapendcapinsertion.commands.txt](06_FLOW_SCRIPTS/reports/19-openroad-tapendcapinsertion.commands.txt) | Tool command: tap and endcap insertion. | 270 B |
| [21-openroad-generatepdn.commands.txt](06_FLOW_SCRIPTS/reports/21-openroad-generatepdn.commands.txt) | Tool command: power grid generation. | 259 B |
| [27-odb-applydeftemplate.commands.txt](06_FLOW_SCRIPTS/reports/27-odb-applydeftemplate.commands.txt) | Tool command: applying the Tiny Tapeout pin template. | 1.0 kB |
| [28-openroad-globalplacement.commands.txt](06_FLOW_SCRIPTS/reports/28-openroad-globalplacement.commands.txt) | Tool command: global placement. | 263 B |
| [32-openroad-repairdesignpostgpl.commands.txt](06_FLOW_SCRIPTS/reports/32-openroad-repairdesignpostgpl.commands.txt) | Tool command: design repair after global placement. | 277 B |
| [34-openroad-detailedplacement.commands.txt](06_FLOW_SCRIPTS/reports/34-openroad-detailedplacement.commands.txt) | Tool command: detailed placement. | 265 B |
| [35-openroad-cts.commands.txt](06_FLOW_SCRIPTS/reports/35-openroad-cts.commands.txt) | Tool command: clock tree synthesis. | 251 B |
| [37-openroad-resizertimingpostcts.commands.txt](06_FLOW_SCRIPTS/reports/37-openroad-resizertimingpostcts.commands.txt) | Tool command: timing repair after the clock tree. | 283 B |
| [39-openroad-globalrouting.commands.txt](06_FLOW_SCRIPTS/reports/39-openroad-globalrouting.commands.txt) | Tool command: global routing. | 261 B |
| [43-openroad-repairantennaspostgrt.1-openroad-grtantennarepair.commands.txt](06_FLOW_SCRIPTS/reports/43-openroad-repairantennaspostgrt.1-openroad-grtantennarepair.commands.txt) | Tool command: antenna diodes. | 312 B |
| [43-openroad-repairantennaspostgrt.2-openroad-checkantennas.commands.txt](06_FLOW_SCRIPTS/reports/43-openroad-repairantennaspostgrt.2-openroad-checkantennas.commands.txt) | Tool command: antenna check after the diodes. | 304 B |
| [45-openroad-detailedrouting.commands.txt](06_FLOW_SCRIPTS/reports/45-openroad-detailedrouting.commands.txt) | Tool command: detailed routing. | 263 B |
| [54-openroad-fillinsertion.commands.txt](06_FLOW_SCRIPTS/reports/54-openroad-fillinsertion.commands.txt) | Tool command: filler and decap insertion. | 262 B |
| [56-openroad-rcx.commands.txt](06_FLOW_SCRIPTS/reports/56-openroad-rcx.commands.txt) | Tool command: parasitic extraction. | 251 B |
| [57-openroad-stapostpnr.commands.txt](06_FLOW_SCRIPTS/reports/57-openroad-stapostpnr.commands.txt) | Tool command: sign-off timing and power. | 3.1 kB |
| [58-openroad-irdropreport.commands.txt](06_FLOW_SCRIPTS/reports/58-openroad-irdropreport.commands.txt) | Tool command: IR drop analysis. | 263 B |
| [59-magic-streamout.commands.txt](06_FLOW_SCRIPTS/reports/59-magic-streamout.commands.txt) | Tool command: GDS output with Magic. | 596 B |
| [60-klayout-streamout.commands.txt](06_FLOW_SCRIPTS/reports/60-klayout-streamout.commands.txt) | Tool command: GDS output with KLayout. | 2.0 kB |
| [64-klayout-drc.commands.txt](06_FLOW_SCRIPTS/reports/64-klayout-drc.commands.txt) | Tool command: KLayout DRC. | 879 B |
| [66-magic-spiceextraction.commands.txt](06_FLOW_SCRIPTS/reports/66-magic-spiceextraction.commands.txt) | Tool command: SPICE extraction from the layout. | 298 B |
| [68-netgen-lvs.commands.txt](06_FLOW_SCRIPTS/reports/68-netgen-lvs.commands.txt) | Tool command: LVS. | 102 B |
| [flow.log](06_FLOW_SCRIPTS/reports/flow.log) | Log of the whole LibreLane run, step by step. | 81.1 kB |
| [metrics.csv](06_FLOW_SCRIPTS/reports/metrics.csv) | Final flow metrics as one table, as submitted to Tiny Tapeout. | 11.3 kB |
| [metrics.json](06_FLOW_SCRIPTS/reports/metrics.json) | Final flow metrics: area, timing, power, DRC and LVS counts. | 12.8 kB |
| [resolved.json](06_FLOW_SCRIPTS/reports/resolved.json) | Every flow setting after resolution: defaults, PDK and src/config.json merged. | 24.5 kB |
| [warning.log](06_FLOW_SCRIPTS/reports/warning.log) | All warnings of the LibreLane run. | 62.7 kB |

### 07_SYNTHESIS

| File | Contents | Size |
|---|---|---|
| [README.md](07_SYNTHESIS/README.md) | Guide to this folder: logic synthesis. | 1.5 kB |
| [06-yosys-synthesis.chk.rpt](07_SYNTHESIS/reports/06-yosys-synthesis.chk.rpt) | Yosys check after synthesis: loops, nets with no or several drivers. | 129 B |
| [06-yosys-synthesis.latch.rpt](07_SYNTHESIS/reports/06-yosys-synthesis.latch.rpt) | Yosys latch report: no signal became a latch. | 6.6 kB |
| [06-yosys-synthesis.pre_synth_chk.rpt](07_SYNTHESIS/reports/06-yosys-synthesis.pre_synth_chk.rpt) | Yosys check before synthesis: loops, nets with no or several drivers. | 787 B |
| [06-yosys-synthesis.stat.rpt](07_SYNTHESIS/reports/06-yosys-synthesis.stat.rpt) | Cell counts and area per cell type after synthesis. | 2.5 kB |
| [06-yosys-synthesis.yosys-synthesis.log](07_SYNTHESIS/reports/06-yosys-synthesis.yosys-synthesis.log) | Full Yosys log of synthesis and technology mapping. | 1.6 MB |
| [synthesis-stats.txt](07_SYNTHESIS/reports/synthesis-stats.txt) | Cell statistics after synthesis, as the Tiny Tapeout action extracts them. | 2.5 kB |

### 08_FLOORPLANNING

| File | Contents | Size |
|---|---|---|
| [README.md](08_FLOORPLANNING/README.md) | Guide to this folder: the floorplan step. | 1.4 kB |
| [13-openroad-floorplan.openroad-floorplan.log](08_FLOORPLANNING/reports/13-openroad-floorplan.openroad-floorplan.log) | Tool log of floorplanning. | 15.2 kB |
| [18-openroad-cutrows.openroad-cutrows.log](08_FLOORPLANNING/reports/18-openroad-cutrows.openroad-cutrows.log) | Tool log of cutting the cell rows around the SRAM. | 11.7 kB |

### 09_TAP_ENDCAP_INSERTION

| File | Contents | Size |
|---|---|---|
| [README.md](09_TAP_ENDCAP_INSERTION/README.md) | Guide to this folder: tap and endcap cells. | 968 B |
| [19-openroad-tapendcapinsertion.openroad-tapendcapinsertion.log](09_TAP_ENDCAP_INSERTION/reports/19-openroad-tapendcapinsertion.openroad-tapendcapinsertion.log) | Tool log of tap and endcap insertion. | 12.1 kB |

### 10_IO_PLACEMENT

| File | Contents | Size |
|---|---|---|
| [README.md](10_IO_PLACEMENT/README.md) | Guide to this folder: pin placement. | 1.3 kB |
| [27-odb-applydeftemplate.odb-applydeftemplate.log](10_IO_PLACEMENT/reports/27-odb-applydeftemplate.odb-applydeftemplate.log) | Tool log of applying the Tiny Tapeout pin template. | 6.0 kB |
| [50-odb-reportdisconnectedpins.full_disconnected_pins_table.txt](10_IO_PLACEMENT/reports/50-odb-reportdisconnectedpins.full_disconnected_pins_table.txt) | Pins of the chip and the SRAM that are not connected. | 4.7 kB |

### 11_MACRO_PLACEMENT

| File | Contents | Size |
|---|---|---|
| [README.md](11_MACRO_PLACEMENT/README.md) | Guide to this folder: SRAM placement. | 1.4 kB |
| [11-openroad-checkmacroinstances.openroad-checkmacroinstances.log](11_MACRO_PLACEMENT/reports/11-openroad-checkmacroinstances.openroad-checkmacroinstances.log) | Tool log of the macro instance check. | 10.7 kB |
| [17-odb-manualmacroplacement.odb-manualmacroplacement.log](11_MACRO_PLACEMENT/reports/17-odb-manualmacroplacement.odb-manualmacroplacement.log) | Tool log of SRAM placement. | 220 B |
| [17-odb-manualmacroplacement.placement.cfg](11_MACRO_PLACEMENT/reports/17-odb-manualmacroplacement.placement.cfg) | Position and orientation of the SRAM macro as the run applied it. | 26 B |

### 12_PDN_GENERATION

| File | Contents | Size |
|---|---|---|
| [README.md](12_PDN_GENERATION/README.md) | Guide to this folder: the power grid. | 1.4 kB |
| [21-openroad-generatepdn.VGND-grid-errors.rpt](12_PDN_GENERATION/reports/21-openroad-generatepdn.VGND-grid-errors.rpt) | Ground grid shapes that are not connected (empty: none). | 1 B |
| [21-openroad-generatepdn.VPWR-grid-errors.rpt](12_PDN_GENERATION/reports/21-openroad-generatepdn.VPWR-grid-errors.rpt) | Supply grid shapes that are not connected (empty: none). | 1 B |
| [21-openroad-generatepdn.openroad-generatepdn.log](12_PDN_GENERATION/reports/21-openroad-generatepdn.openroad-generatepdn.log) | Tool log of power grid generation. | 21.1 kB |

### 13_GLOBAL_PLACEMENT

| File | Contents | Size |
|---|---|---|
| [README.md](13_GLOBAL_PLACEMENT/README.md) | Guide to this folder: global placement. | 1.2 kB |
| [28-openroad-globalplacement.openroad-globalplacement.log](13_GLOBAL_PLACEMENT/reports/28-openroad-globalplacement.openroad-globalplacement.log) | Tool log of global placement. | 41.4 kB |

### 14_PRE_CTS_OPTIMIZATION

| File | Contents | Size |
|---|---|---|
| [README.md](14_PRE_CTS_OPTIMIZATION/README.md) | Guide to this folder: buffering before the clock tree. | 1.8 kB |
| [31-openroad-stamidpnr.tns.max.rpt](14_PRE_CTS_OPTIMIZATION/reports/31-openroad-stamidpnr.tns.max.rpt) | Total negative setup slack before the clock tree, estimated wires. | 271 B |
| [31-openroad-stamidpnr.ws.max.rpt](14_PRE_CTS_OPTIMIZATION/reports/31-openroad-stamidpnr.ws.max.rpt) | Worst setup slack before the clock tree, estimated wires. | 289 B |
| [31-openroad-stamidpnr.ws.min.rpt](14_PRE_CTS_OPTIMIZATION/reports/31-openroad-stamidpnr.ws.min.rpt) | Worst hold slack before the clock tree, estimated wires. | 291 B |
| [32-openroad-repairdesignpostgpl.openroad-repairdesignpostgpl.log](14_PRE_CTS_OPTIMIZATION/reports/32-openroad-repairdesignpostgpl.openroad-repairdesignpostgpl.log) | Tool log of design repair after global placement. | 19.4 kB |

### 15_DETAILED_PLACEMENT

| File | Contents | Size |
|---|---|---|
| [README.md](15_DETAILED_PLACEMENT/README.md) | Guide to this folder: detailed placement. | 1.1 kB |
| [34-openroad-detailedplacement.openroad-detailedplacement.log](15_DETAILED_PLACEMENT/reports/34-openroad-detailedplacement.openroad-detailedplacement.log) | Tool log of detailed placement. | 13.4 kB |

### 16_CLOCK_TREE_SYNTHESIS

| File | Contents | Size |
|---|---|---|
| [README.md](16_CLOCK_TREE_SYNTHESIS/README.md) | Guide to this folder: the clock tree. | 1.4 kB |
| [35-openroad-cts.cts.rpt](16_CLOCK_TREE_SYNTHESIS/reports/35-openroad-cts.cts.rpt) | Clock tree result: roots, buffers, subnets and sinks. | 297 B |
| [35-openroad-cts.openroad-cts.log](16_CLOCK_TREE_SYNTHESIS/reports/35-openroad-cts.openroad-cts.log) | Tool log of clock tree synthesis. | 25.4 kB |
| [36-openroad-stamidpnr-1.skew.max.rpt](16_CLOCK_TREE_SYNTHESIS/reports/36-openroad-stamidpnr-1.skew.max.rpt) | Clock skew for setup checks right after clock tree synthesis, estimated wires. | 516 B |
| [36-openroad-stamidpnr-1.ws.max.rpt](16_CLOCK_TREE_SYNTHESIS/reports/36-openroad-stamidpnr-1.ws.max.rpt) | Worst setup slack right after clock tree synthesis, estimated wires. | 289 B |
| [36-openroad-stamidpnr-1.ws.min.rpt](16_CLOCK_TREE_SYNTHESIS/reports/36-openroad-stamidpnr-1.ws.min.rpt) | Worst hold slack right after clock tree synthesis, estimated wires. | 293 B |

### 17_POST_CTS_OPTIMIZATION

| File | Contents | Size |
|---|---|---|
| [README.md](17_POST_CTS_OPTIMIZATION/README.md) | Guide to this folder: timing repair after the clock tree. | 1.8 kB |
| [37-openroad-resizertimingpostcts.openroad-resizertimingpostcts.log](17_POST_CTS_OPTIMIZATION/reports/37-openroad-resizertimingpostcts.openroad-resizertimingpostcts.log) | Tool log of timing repair after the clock tree. | 39.9 kB |
| [38-openroad-stamidpnr-2.ws.max.rpt](17_POST_CTS_OPTIMIZATION/reports/38-openroad-stamidpnr-2.ws.max.rpt) | Worst setup slack after post-CTS timing repair, estimated wires. | 289 B |
| [38-openroad-stamidpnr-2.ws.min.rpt](17_POST_CTS_OPTIMIZATION/reports/38-openroad-stamidpnr-2.ws.min.rpt) | Worst hold slack after post-CTS timing repair, estimated wires. | 285 B |
| [41-openroad-repairdesignpostgrt.openroad-repairdesignpostgrt.log](17_POST_CTS_OPTIMIZATION/reports/41-openroad-repairdesignpostgrt.openroad-repairdesignpostgrt.log) | Tool log of design repair after global routing. | 93.0 kB |

### 18_GLOBAL_ROUTING

| File | Contents | Size |
|---|---|---|
| [README.md](18_GLOBAL_ROUTING/README.md) | Guide to this folder: global routing. | 1.2 kB |
| [39-openroad-globalrouting.openroad-globalrouting.log](18_GLOBAL_ROUTING/reports/39-openroad-globalrouting.openroad-globalrouting.log) | Tool log of global routing. | 14.3 kB |

### 19_DETAILED_ROUTING

| File | Contents | Size |
|---|---|---|
| [README.md](19_DETAILED_ROUTING/README.md) | Guide to this folder: detailed routing. | 1.4 kB |
| [45-openroad-detailedrouting.openroad-detailedrouting.log](19_DETAILED_ROUTING/reports/45-openroad-detailedrouting.openroad-detailedrouting.log) | Tool log of detailed routing. | 29.0 kB |
| [45-openroad-detailedrouting.tt_um_notcleo_jspe.drc](19_DETAILED_ROUTING/reports/45-openroad-detailedrouting.tt_um_notcleo_jspe.drc) | Routing rule violations left after detailed routing (empty: none). | 0 B |
| [52-odb-reportwirelength.wire_lengths.csv](19_DETAILED_ROUTING/reports/52-odb-reportwirelength.wire_lengths.csv) | Routed length of every net. | 616.4 kB |

### 20_POST_ROUTE_ANTENNA_REPAIR

| File | Contents | Size |
|---|---|---|
| [README.md](20_POST_ROUTE_ANTENNA_REPAIR/README.md) | Guide to this folder: antenna checks and repair. | 1.5 kB |
| [40-openroad-checkantennas.antenna_summary.rpt](20_POST_ROUTE_ANTENNA_REPAIR/reports/40-openroad-checkantennas.antenna_summary.rpt) | Antenna violations after global routing, before repair. | 1.5 kB |
| [43-openroad-repairantennaspostgrt.antenna_summary.rpt](20_POST_ROUTE_ANTENNA_REPAIR/reports/43-openroad-repairantennaspostgrt.antenna_summary.rpt) | Antenna violations after the diodes were inserted. | 518 B |
| [43-openroad-repairantennaspostgrt.openroad-grtantennarepair.log](20_POST_ROUTE_ANTENNA_REPAIR/reports/43-openroad-repairantennaspostgrt.openroad-grtantennarepair.log) | Tool log of antenna repair. | 12.3 kB |
| [48-openroad-checkantennas-1.antenna.rpt](20_POST_ROUTE_ANTENNA_REPAIR/reports/48-openroad-checkantennas-1.antenna.rpt) | Antenna check after detailed routing: violating nets and pins. | 80 B |
| [48-openroad-checkantennas-1.antenna_summary.rpt](20_POST_ROUTE_ANTENNA_REPAIR/reports/48-openroad-checkantennas-1.antenna_summary.rpt) | Antenna violations after detailed routing (empty table: none). | 518 B |

### 21_FILLER_DECAP_INSERTION

| File | Contents | Size |
|---|---|---|
| [README.md](21_FILLER_DECAP_INSERTION/README.md) | Guide to this folder: filler and decap cells. | 1.5 kB |
| [54-openroad-fillinsertion.openroad-fillinsertion.log](21_FILLER_DECAP_INSERTION/reports/54-openroad-fillinsertion.openroad-fillinsertion.log) | Tool log of filler and decap insertion. | 12.3 kB |
| [55-odb-cellfrequencytables.cell.rpt](21_FILLER_DECAP_INSERTION/reports/55-odb-cellfrequencytables.cell.rpt) | Cell count and area of every library cell in the final layout. | 10.8 kB |
| [55-odb-cellfrequencytables.cell_function.rpt](21_FILLER_DECAP_INSERTION/reports/55-odb-cellfrequencytables.cell_function.rpt) | Cell count and area by function: logic, buffers, flops, filler, decap. | 1.8 kB |

### 22_PARASITIC_EXTRACTION

| File | Contents | Size |
|---|---|---|
| [README.md](22_PARASITIC_EXTRACTION/README.md) | Guide to this folder: parasitic extraction. | 839 B |
| [56-openroad-rcx.rcx.log](22_PARASITIC_EXTRACTION/reports/56-openroad-rcx.rcx.log) | Tool log of parasitic extraction. | 4.6 kB |

### 23_STA_POST_PNR

| File | Contents | Size |
|---|---|---|
| [README.md](23_STA_POST_PNR/README.md) | Guide to this folder: sign-off timing. | 6.5 kB |
| [57-openroad-stapostpnr.nom_fast_1p32V_m40C.checks.rpt](23_STA_POST_PNR/reports/57-openroad-stapostpnr.nom_fast_1p32V_m40C.checks.rpt) | Constraint checks, fast corner: slew, fanout, load. | 6.1 kB |
| [57-openroad-stapostpnr.nom_fast_1p32V_m40C.clock.rpt](23_STA_POST_PNR/reports/57-openroad-stapostpnr.nom_fast_1p32V_m40C.clock.rpt) | Clock definition and clock tree properties, fast corner. | 1.7 kB |
| [57-openroad-stapostpnr.nom_fast_1p32V_m40C.skew.max.rpt](23_STA_POST_PNR/reports/57-openroad-stapostpnr.nom_fast_1p32V_m40C.skew.max.rpt) | Clock skew for setup checks, fast corner. | 432 B |
| [57-openroad-stapostpnr.nom_fast_1p32V_m40C.skew.min.rpt](23_STA_POST_PNR/reports/57-openroad-stapostpnr.nom_fast_1p32V_m40C.skew.min.rpt) | Clock skew for hold checks, fast corner. | 426 B |
| [57-openroad-stapostpnr.nom_fast_1p32V_m40C.tns.max.rpt](23_STA_POST_PNR/reports/57-openroad-stapostpnr.nom_fast_1p32V_m40C.tns.max.rpt) | Total negative setup slack, fast corner (0: none). | 208 B |
| [57-openroad-stapostpnr.nom_fast_1p32V_m40C.tns.min.rpt](23_STA_POST_PNR/reports/57-openroad-stapostpnr.nom_fast_1p32V_m40C.tns.min.rpt) | Total negative hold slack, fast corner (0: none). | 207 B |
| [57-openroad-stapostpnr.nom_fast_1p32V_m40C.violator_list.rpt](23_STA_POST_PNR/reports/57-openroad-stapostpnr.nom_fast_1p32V_m40C.violator_list.rpt) | Paths that fail timing, fast corner (empty: none). | 168 B |
| [57-openroad-stapostpnr.nom_fast_1p32V_m40C.ws.max.rpt](23_STA_POST_PNR/reports/57-openroad-stapostpnr.nom_fast_1p32V_m40C.ws.max.rpt) | Worst setup slack, fast corner. | 213 B |
| [57-openroad-stapostpnr.nom_fast_1p32V_m40C.ws.min.rpt](23_STA_POST_PNR/reports/57-openroad-stapostpnr.nom_fast_1p32V_m40C.ws.min.rpt) | Worst hold slack, fast corner. | 214 B |
| [57-openroad-stapostpnr.nom_slow_1p08V_125C.checks.rpt](23_STA_POST_PNR/reports/57-openroad-stapostpnr.nom_slow_1p08V_125C.checks.rpt) | Constraint checks, slow corner: slew, fanout, load. | 20.1 kB |
| [57-openroad-stapostpnr.nom_slow_1p08V_125C.clock.rpt](23_STA_POST_PNR/reports/57-openroad-stapostpnr.nom_slow_1p08V_125C.clock.rpt) | Clock definition and clock tree properties, slow corner. | 1.7 kB |
| [57-openroad-stapostpnr.nom_slow_1p08V_125C.skew.max.rpt](23_STA_POST_PNR/reports/57-openroad-stapostpnr.nom_slow_1p08V_125C.skew.max.rpt) | Clock skew for setup checks, slow corner. | 432 B |
| [57-openroad-stapostpnr.nom_slow_1p08V_125C.skew.min.rpt](23_STA_POST_PNR/reports/57-openroad-stapostpnr.nom_slow_1p08V_125C.skew.min.rpt) | Clock skew for hold checks, slow corner. | 426 B |
| [57-openroad-stapostpnr.nom_slow_1p08V_125C.tns.max.rpt](23_STA_POST_PNR/reports/57-openroad-stapostpnr.nom_slow_1p08V_125C.tns.max.rpt) | Total negative setup slack, slow corner (0: none). | 208 B |
| [57-openroad-stapostpnr.nom_slow_1p08V_125C.tns.min.rpt](23_STA_POST_PNR/reports/57-openroad-stapostpnr.nom_slow_1p08V_125C.tns.min.rpt) | Total negative hold slack, slow corner (0: none). | 207 B |
| [57-openroad-stapostpnr.nom_slow_1p08V_125C.violator_list.rpt](23_STA_POST_PNR/reports/57-openroad-stapostpnr.nom_slow_1p08V_125C.violator_list.rpt) | Paths that fail timing, slow corner (empty: none). | 168 B |
| [57-openroad-stapostpnr.nom_slow_1p08V_125C.ws.max.rpt](23_STA_POST_PNR/reports/57-openroad-stapostpnr.nom_slow_1p08V_125C.ws.max.rpt) | Worst setup slack, slow corner. | 214 B |
| [57-openroad-stapostpnr.nom_slow_1p08V_125C.ws.min.rpt](23_STA_POST_PNR/reports/57-openroad-stapostpnr.nom_slow_1p08V_125C.ws.min.rpt) | Worst hold slack, slow corner. | 213 B |
| [57-openroad-stapostpnr.nom_typ_1p20V_25C.checks.rpt](23_STA_POST_PNR/reports/57-openroad-stapostpnr.nom_typ_1p20V_25C.checks.rpt) | Constraint checks, typical corner: slew, fanout, load. | 6.1 kB |
| [57-openroad-stapostpnr.nom_typ_1p20V_25C.clock.rpt](23_STA_POST_PNR/reports/57-openroad-stapostpnr.nom_typ_1p20V_25C.clock.rpt) | Clock definition and clock tree properties, typical corner. | 1.7 kB |
| [57-openroad-stapostpnr.nom_typ_1p20V_25C.skew.max.rpt](23_STA_POST_PNR/reports/57-openroad-stapostpnr.nom_typ_1p20V_25C.skew.max.rpt) | Clock skew for setup checks, typical corner. | 430 B |
| [57-openroad-stapostpnr.nom_typ_1p20V_25C.skew.min.rpt](23_STA_POST_PNR/reports/57-openroad-stapostpnr.nom_typ_1p20V_25C.skew.min.rpt) | Clock skew for hold checks, typical corner. | 424 B |
| [57-openroad-stapostpnr.nom_typ_1p20V_25C.tns.max.rpt](23_STA_POST_PNR/reports/57-openroad-stapostpnr.nom_typ_1p20V_25C.tns.max.rpt) | Total negative setup slack, typical corner (0: none). | 206 B |
| [57-openroad-stapostpnr.nom_typ_1p20V_25C.tns.min.rpt](23_STA_POST_PNR/reports/57-openroad-stapostpnr.nom_typ_1p20V_25C.tns.min.rpt) | Total negative hold slack, typical corner (0: none). | 205 B |
| [57-openroad-stapostpnr.nom_typ_1p20V_25C.violator_list.rpt](23_STA_POST_PNR/reports/57-openroad-stapostpnr.nom_typ_1p20V_25C.violator_list.rpt) | Paths that fail timing, typical corner (empty: none). | 168 B |
| [57-openroad-stapostpnr.nom_typ_1p20V_25C.ws.max.rpt](23_STA_POST_PNR/reports/57-openroad-stapostpnr.nom_typ_1p20V_25C.ws.max.rpt) | Worst setup slack, typical corner. | 211 B |
| [57-openroad-stapostpnr.nom_typ_1p20V_25C.ws.min.rpt](23_STA_POST_PNR/reports/57-openroad-stapostpnr.nom_typ_1p20V_25C.ws.min.rpt) | Worst hold slack, typical corner. | 212 B |
| [57-openroad-stapostpnr.summary.rpt](23_STA_POST_PNR/reports/57-openroad-stapostpnr.summary.rpt) | Sign-off timing summary of all corners: slack, violations, slew and capacitance. | 2.6 kB |

### 24_POST_LAYOUT_GLS

| File | Contents | Size |
|---|---|---|
| [README.md](24_POST_LAYOUT_GLS/README.md) | Guide to this folder: gate-level simulation. | 2.6 kB |
| [README.md](24_POST_LAYOUT_GLS/README.md) | Guide to this folder: gate-level simulation. | 2.6 kB |
| [README.md](24_POST_LAYOUT_GLS/README.md) | Guide to this folder: gate-level simulation. | 2.6 kB |
| [gls_func_pass_fail.rpt](24_POST_LAYOUT_GLS/reports/gls_func_pass_fail.rpt) | Result of every gate-level test of the GDS run, one line per test. | 11.4 kB |

### 25_POWER_AND_IR_DROP

| File | Contents | Size |
|---|---|---|
| [README.md](25_POWER_AND_IR_DROP/README.md) | Guide to this folder: power and IR drop. | 2.6 kB |
| [57-openroad-stapostpnr.nom_fast_1p32V_m40C.power.rpt](25_POWER_AND_IR_DROP/reports/57-openroad-stapostpnr.nom_fast_1p32V_m40C.power.rpt) | Power by group of cells, fast corner, default activity. | 1.1 kB |
| [57-openroad-stapostpnr.nom_slow_1p08V_125C.power.rpt](25_POWER_AND_IR_DROP/reports/57-openroad-stapostpnr.nom_slow_1p08V_125C.power.rpt) | Power by group of cells, slow corner, default activity. | 1.1 kB |
| [57-openroad-stapostpnr.nom_typ_1p20V_25C.power.rpt](25_POWER_AND_IR_DROP/reports/57-openroad-stapostpnr.nom_typ_1p20V_25C.power.rpt) | Power by group of cells, typical corner, default activity. | 1.1 kB |
| [58-openroad-irdropreport.irdrop.rpt](25_POWER_AND_IR_DROP/reports/58-openroad-irdropreport.irdrop.rpt) | Worst and average IR drop on the supply and ground nets. | 1.0 kB |
| [58-openroad-irdropreport.openroad-irdropreport.log](25_POWER_AND_IR_DROP/reports/58-openroad-irdropreport.openroad-irdropreport.log) | Tool log of IR drop analysis. | 11.8 kB |

### 26_GDS_STREAMOUT_AND_FILL

| File | Contents | Size |
|---|---|---|
| [README.md](26_GDS_STREAMOUT_AND_FILL/README.md) | Guide to this folder: GDS and LEF output. | 2.0 kB |
| [59-magic-streamout.magic-streamout.log](26_GDS_STREAMOUT_AND_FILL/reports/59-magic-streamout.magic-streamout.log) | Tool log of GDS output with Magic. | 22.7 kB |
| [60-klayout-streamout.klayout-streamout.log](26_GDS_STREAMOUT_AND_FILL/reports/60-klayout-streamout.klayout-streamout.log) | Tool log of GDS output with KLayout. | 322 B |
| [62-magic-writelef.magic-writelef.log](26_GDS_STREAMOUT_AND_FILL/reports/62-magic-writelef.magic-writelef.log) | Tool log of writing the LEF view. | 17.7 kB |
| [62-magic-writelef.tt_um_notcleo_jspe.lef](26_GDS_STREAMOUT_AND_FILL/reports/62-magic-writelef.tt_um_notcleo_jspe.lef) | Abstract view of the finished chip: outline, pins and blockages. | 19.1 kB |

### 27_PHYSICAL_VERIFICATION_DRC

| File | Contents | Size |
|---|---|---|
| [README.md](27_PHYSICAL_VERIFICATION_DRC/README.md) | Guide to this folder: design rule checks. | 1.1 kB |
| [64-klayout-drc.drc.klayout.json](27_PHYSICAL_VERIFICATION_DRC/reports/64-klayout-drc.drc.klayout.json) | Number of KLayout DRC violations per rule. | 8.1 kB |
| [64-klayout-drc.drc.klayout.lyrdb](27_PHYSICAL_VERIFICATION_DRC/reports/64-klayout-drc.drc.klayout.lyrdb) | KLayout DRC report database, opened with the marker browser. | 66.0 kB |
| [64-klayout-drc.klayout-drc.log](27_PHYSICAL_VERIFICATION_DRC/reports/64-klayout-drc.klayout-drc.log) | Tool log of KLayout DRC. | 63.3 kB |

### 28_LVS_AND_FINAL_LEC

| File | Contents | Size |
|---|---|---|
| [README.md](28_LVS_AND_FINAL_LEC/README.md) | Guide to this folder: LVS and netlist-to-RTL equivalence. | 2.1 kB |
| [README.md](28_LVS_AND_FINAL_LEC/README.md) | Guide to this folder: LVS and netlist-to-RTL equivalence. | 2.1 kB |
| [README.md](28_LVS_AND_FINAL_LEC/README.md) | Guide to this folder: LVS and netlist-to-RTL equivalence. | 2.1 kB |
| [66-magic-spiceextraction.magic-spiceextraction.log](28_LVS_AND_FINAL_LEC/reports/66-magic-spiceextraction.magic-spiceextraction.log) | Tool log of SPICE extraction from the layout. | 16.6 kB |
| [68-netgen-lvs.lvs.netgen.json](28_LVS_AND_FINAL_LEC/reports/68-netgen-lvs.lvs.netgen.json) | LVS result in machine-readable form: devices, nets and pins of both netlists. | 21.5 kB |
| [68-netgen-lvs.lvs.netgen.rpt](28_LVS_AND_FINAL_LEC/reports/68-netgen-lvs.lvs.netgen.rpt) | LVS comparison report: layout netlist against the final Verilog netlist. | 77.9 kB |
| [68-netgen-lvs.lvs_script.lvs](28_LVS_AND_FINAL_LEC/reports/68-netgen-lvs.lvs_script.lvs) | Netgen script of the LVS run. | 1.4 kB |
| [68-netgen-lvs.netgen-lvs.log](28_LVS_AND_FINAL_LEC/reports/68-netgen-lvs.netgen-lvs.log) | Tool log of LVS. | 20.4 kB |

### 29_TT_PRECHECK

| File | Contents | Size |
|---|---|---|
| [README.md](29_TT_PRECHECK/README.md) | Guide to this folder: the Tiny Tapeout precheck. | 1.1 kB |
| [commit_id.json](29_TT_PRECHECK/reports/commit_id.json) | Commit, repository and CI run the build came from. | 223 B |
| [drc_pin_label.xml](29_TT_PRECHECK/reports/drc_pin_label.xml) | Precheck report: pin labels must lie on their metal. | 4.1 kB |
| [drc_sg13cmos5l.xml](29_TT_PRECHECK/reports/drc_sg13cmos5l.xml) | Precheck report: full KLayout DRC. | 66.8 kB |
| [drc_zero_area.xml](29_TT_PRECHECK/reports/drc_zero_area.xml) | Precheck report: shapes with zero area. | 447 B |
| [results.md](29_TT_PRECHECK/reports/results.md) | Result of every Tiny Tapeout precheck, as a table. | 459 B |
| [results.xml](29_TT_PRECHECK/reports/results.xml) | The same precheck results as JUnit XML. | 633 B |
<!-- files_index:end -->
