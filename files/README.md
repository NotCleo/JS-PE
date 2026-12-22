# files: the files of each ASIC flow step

[Root README](../README.md) · [VERIFICATION](../docs/VERIFICATION.md) · [LOG_INDEX](../docs/LOG_INDEX.md) · [LIMITS](../docs/LIMITS.md)

The design is `tt_um_notcleo_jspe` on IHP SG13 CMOS5L (Tiny Tapeout, 8x4 tiles, 50 MHz). Back-end files come from GDS run [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) (commit 451bfdc, `src/` = tag rtl-freeze), LibreLane 3.1.0rc1, PDK commit e73adb4.

The final runs on main `50c9b86` are gds [50610213595](https://github.com/NotCleo/JS-PE/actions/runs/50610213595) (gate level 191/191), sdf [50610217136](https://github.com/NotCleo/JS-PE/actions/runs/50610217136), neteq [50610219945](https://github.com/NotCleo/JS-PE/actions/runs/50610219945) and power [50610223642](https://github.com/NotCleo/JS-PE/actions/runs/50610223642). Their `src/` is the same tag rtl-freeze and their numbers equal the Gate 2 run's; sdf, neteq and power check the netlist of the Gate 2 run. The files here stay the copies from the Gate 2 run; the gate-level count went from 167 to 191 because tests were added, not because the netlist changed.

Each step folder has one table: every file, what it is, and where it is. Text files up to 2 MB are copied into the repository. Liberty, the full cell LEF, layout files (GDS, OAS, DEF, ODB, SPEF) and files over 2 MB are linked instead: PDK files on GitHub at the pinned commit, flow outputs as run artifact and path inside it. Artifact downloads need a GitHub login and expire on 2027-03-14; the copies stay.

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
