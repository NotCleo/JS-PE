# FILELIST: the files of each ASIC flow step

The design is `tt_um_notcleo_jspe` on IHP SG13 CMOS5L (Tiny Tapeout, 8x4 tiles, 50 MHz). Back-end files come from the Gate 2 GDS run [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) (commit 451bfdc, `src/` = tag rtl-freeze), LibreLane 3.1.0rc1, PDK e73adb4.

Folder names and order follow a standard ASIC-flow template, renumbered. Each step has a "Template files" table: what stands for each file of the template, or why there is none. Sources, the GDS and the layout databases are not copied here: they are linked in the repository or named inside the run's artifacts (`GDS_logs`, `tt_submission`, `precheck_reports`). Small text reports and the step commands are copied into `reports/`. The artifacts expire in March 2027; the copies stay.

LibreLane's own step numbers (in the artifact paths) differ from the folder numbers.

```
FILELIST/
├── 00_PDK
│   ├── 01_TECH_LEF
│   ├── 02_LIBERTY
│   ├── 03_SPICE_GDS
│   ├── 04_RCX_PARASITICS
│   └── 05_SIGNOFF_DECKS
├── 01_SOURCE_FILES
│   ├── CORE
│   └── INCLUDES
├── 02_RTL_LINT
├── 03_FUNCTIONAL_VERIFICATION
│   ├── COCOTB
│   ├── COVERAGE
│   ├── SV_TB
│   └── WAVEFORMS
├── 04_FORMAL_VERIFICATION
│   ├── BMC_PROOFS
│   └── PROPERTIES
├── 05_CONSTRAINTS
├── 06_FLOW_SCRIPTS
├── 07_SYNTHESIS
├── 08_FLOORPLANNING
├── 09_TAP_ENDCAP_INSERTION
├── 10_IO_PLACEMENT
├── 11_MACRO_PLACEMENT
├── 12_PDN_GENERATION
├── 13_GLOBAL_PLACEMENT
├── 14_PRE_CTS_OPTIMIZATION
├── 15_DETAILED_PLACEMENT
├── 16_CLOCK_TREE_SYNTHESIS
├── 17_POST_CTS_OPTIMIZATION
├── 18_GLOBAL_ROUTING
├── 19_DETAILED_ROUTING
├── 20_POST_ROUTE_ANTENNA_REPAIR
├── 21_FILLER_DECAP_INSERTION
├── 22_PARASITIC_EXTRACTION
├── 23_STA_POST_PNR
├── 24_POST_LAYOUT_GLS
├── 25_POWER_AND_IR_DROP
├── 26_GDS_STREAMOUT_AND_FILL
├── 27_PHYSICAL_VERIFICATION_DRC
├── 28_LVS_AND_FINAL_LEC
└── 29_TT_PRECHECK
```

Template steps with no folder, because this flow does not run them: RTL-vs-synthesis LEC (the final netlist is compared with the RTL in step 28), DFT scan insertion, ATPG fault simulation, STA post-DFT, synthesis-vs-CTS LEC. The template's post-layout "GLS and scan simulation" is `24_POST_LAYOUT_GLS` (no scan). `29_TT_PRECHECK` is added for Tiny Tapeout.

| Step | What | Tool |
|---|---|---|
| [00_PDK](00_PDK/README.md) | PDK and libraries | ciel (PDK manager); files used by every later step |
| [01_SOURCE_FILES](01_SOURCE_FILES/README.md) | RTL source | Verilog-2005 by hand; `sw/gen_isa.py` generates the ISA header |
| [02_RTL_LINT](02_RTL_LINT/README.md) | Lint | Verilator `--lint-only -Wall` |
| [03_FUNCTIONAL_VERIFICATION](03_FUNCTIONAL_VERIFICATION/README.md) | Functional verification (RTL) | Icarus Verilog + cocotb; pytest (golden simulator); sigrok; OpenOCD, USB/IP and Linux ARP interop |
| [04_FORMAL_VERIFICATION](04_FORMAL_VERIFICATION/README.md) | Formal property checks | SymbiYosys (yosys) |
| [05_CONSTRAINTS](05_CONSTRAINTS/README.md) | Timing and physical constraints | SDC and LibreLane JSON |
| [06_FLOW_SCRIPTS](06_FLOW_SCRIPTS/README.md) | Flow scripts and resolved settings | LibreLane 3.1.0rc1, run by the Tiny Tapeout `ttihp27a` GitHub action |
| [07_SYNTHESIS](07_SYNTHESIS/README.md) | Logic synthesis | yosys + ABC (strategy `DELAY 4`) |
| [08_FLOORPLANNING](08_FLOORPLANNING/README.md) | Floorplan | OpenROAD (LibreLane 3.1.0rc1): `initialize_floorplan`, row cutting |
| [09_TAP_ENDCAP_INSERTION](09_TAP_ENDCAP_INSERTION/README.md) | Tap and endcap insertion | OpenROAD (LibreLane 3.1.0rc1): `tapcell -distance 0` |
| [10_IO_PLACEMENT](10_IO_PLACEMENT/README.md) | IO pin placement | LibreLane `Odb.ApplyDEFTemplate` (OpenDB) |
| [11_MACRO_PLACEMENT](11_MACRO_PLACEMENT/README.md) | SRAM macro placement | LibreLane `Odb.ManualMacroPlacement`; OpenROAD (LibreLane 3.1.0rc1) macro check |
| [12_PDN_GENERATION](12_PDN_GENERATION/README.md) | Power distribution network | OpenROAD (LibreLane 3.1.0rc1): `pdngen` with a project script |
| [13_GLOBAL_PLACEMENT](13_GLOBAL_PLACEMENT/README.md) | Global placement | OpenROAD (LibreLane 3.1.0rc1): `global_placement` (timing driven) |
| [14_PRE_CTS_OPTIMIZATION](14_PRE_CTS_OPTIMIZATION/README.md) | Pre-CTS optimisation | OpenROAD (LibreLane 3.1.0rc1) resizer: `repair_design` (buffering, sizing); OpenSTA |
| [15_DETAILED_PLACEMENT](15_DETAILED_PLACEMENT/README.md) | Detailed placement | OpenROAD (LibreLane 3.1.0rc1): `detailed_placement` |
| [16_CLOCK_TREE_SYNTHESIS](16_CLOCK_TREE_SYNTHESIS/README.md) | Clock tree synthesis | OpenROAD (LibreLane 3.1.0rc1): TritonCTS |
| [17_POST_CTS_OPTIMIZATION](17_POST_CTS_OPTIMIZATION/README.md) | Post-CTS optimisation | OpenROAD (LibreLane 3.1.0rc1) resizer: `repair_timing` (setup, hold) and `repair_design` after global routing |
| [18_GLOBAL_ROUTING](18_GLOBAL_ROUTING/README.md) | Global routing | OpenROAD (LibreLane 3.1.0rc1): FastRoute |
| [19_DETAILED_ROUTING](19_DETAILED_ROUTING/README.md) | Detailed routing | OpenROAD (LibreLane 3.1.0rc1): TritonRoute |
| [20_POST_ROUTE_ANTENNA_REPAIR](20_POST_ROUTE_ANTENNA_REPAIR/README.md) | Antenna check and repair | OpenROAD (LibreLane 3.1.0rc1): `check_antennas`, diode insertion (`sg13cmos5l_antennanp`) |
| [21_FILLER_DECAP_INSERTION](21_FILLER_DECAP_INSERTION/README.md) | Fill and decap insertion | OpenROAD (LibreLane 3.1.0rc1): `filler_placement` |
| [22_PARASITIC_EXTRACTION](22_PARASITIC_EXTRACTION/README.md) | Parasitic extraction | OpenRCX (in OpenROAD) |
| [23_STA_POST_PNR](23_STA_POST_PNR/README.md) | Post-route STA and SDF | OpenSTA |
| [24_POST_LAYOUT_GLS](24_POST_LAYOUT_GLS/README.md) | Post-layout gate-level simulation | Icarus Verilog + cocotb |
| [25_POWER_AND_IR_DROP](25_POWER_AND_IR_DROP/README.md) | Power and IR drop | OpenSTA `report_power`; OpenROAD PSM; activity-based: Icarus VCD + OpenSTA |
| [26_GDS_STREAMOUT_AND_FILL](26_GDS_STREAMOUT_AND_FILL/README.md) | GDS streamout and abstract | Magic and KLayout streamout; Magic LEF writer |
| [27_PHYSICAL_VERIFICATION_DRC](27_PHYSICAL_VERIFICATION_DRC/README.md) | Design rule check | KLayout with the CMOS5L deck (Magic DRC is off, `RUN_MAGIC_DRC` 0) |
| [28_LVS_AND_FINAL_LEC](28_LVS_AND_FINAL_LEC/README.md) | LVS and netlist-to-RTL equivalence | Magic extraction + netgen (LVS); yosys + ABC `cec` (equivalence) |
| [29_TT_PRECHECK](29_TT_PRECHECK/README.md) | Tiny Tapeout precheck | Tiny Tapeout precheck action (KLayout, Magic, netlist and pin checks) |
