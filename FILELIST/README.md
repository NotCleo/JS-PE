# FILELIST: the files of each ASIC flow step

The design is `tt_um_notcleo_jspe` on IHP SG13 CMOS5L (Tiny Tapeout, 8x4 tiles, 50 MHz). Back-end files come from the Gate 2 GDS run [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) (commit 451bfdc, `src/` = tag rtl-freeze), LibreLane 3.1.0rc1, PDK e73adb4.

Sources, the GDS and the layout databases are not copied here: each step links the file in the repository or names it inside the run's artifacts (`GDS_logs`, `tt_submission`, `precheck_reports`). Small text reports are copied into `reports/` of the step. The artifacts expire in March 2027; the copies stay.

Folder numbers follow the ASIC flow. LibreLane's own step numbers (in the artifact paths) differ, because it places the macro before tap insertion and IO pins after the power grid. Not part of this flow, so no folder: scan insertion, ATPG, post-DFT STA, scan constraints and simulations, UPF power intent, and a separate synthesis-to-CTS equivalence check (step 29 compares the final netlist with the RTL).

```
FILELIST/
├── 01_PDK/
├── 02_SOURCE/
├── 03_LINT/
├── 04_FUNCTIONAL_VERIFICATION/
├── 05_FORMAL/
├── 06_CONSTRAINTS/
├── 07_FLOW_SCRIPTS/
├── 08_SYNTHESIS/
├── 09_FLOORPLAN/
├── 10_TAP_ENDCAP/
├── 11_IO_PLACEMENT/
├── 12_MACRO_PLACEMENT/
├── 13_PDN/
├── 14_GLOBAL_PLACE/
├── 15_PRE_CTS_OPT/
├── 16_DETAILED_PLACE/
├── 17_CTS/
├── 18_POST_CTS_OPT/
├── 19_GLOBAL_ROUTE/
├── 20_DETAILED_ROUTE/
├── 21_ANTENNA/
├── 22_FILL_DECAP/
├── 23_RC_EXTRACTION/
├── 24_POST_ROUTE_STA_SDF/
├── 25_POST_LAYOUT_GLS/
├── 26_POWER_IR_DROP/
├── 27_GDS_STREAMOUT/
├── 28_DRC/
├── 29_LVS_EQUIVALENCE/
└── 30_TT_PRECHECK/
```

| Step | What | Tool |
|---|---|---|
| [01_PDK](01_PDK/README.md) | PDK and libraries | ciel (PDK manager); files used by every later step |
| [02_SOURCE](02_SOURCE/README.md) | RTL source | Verilog-2005 by hand; `sw/gen_isa.py` generates the ISA header |
| [03_LINT](03_LINT/README.md) | Lint | Verilator `--lint-only -Wall` |
| [04_FUNCTIONAL_VERIFICATION](04_FUNCTIONAL_VERIFICATION/README.md) | Functional verification (RTL) | Icarus Verilog + cocotb; pytest (golden simulator); sigrok; OpenOCD, USB/IP and Linux ARP interop |
| [05_FORMAL](05_FORMAL/README.md) | Formal property checks | SymbiYosys (yosys) |
| [06_CONSTRAINTS](06_CONSTRAINTS/README.md) | Timing and physical constraints | SDC and LibreLane JSON |
| [07_FLOW_SCRIPTS](07_FLOW_SCRIPTS/README.md) | Flow scripts and resolved settings | LibreLane 3.1.0rc1, run by the Tiny Tapeout `ttihp27a` GitHub action |
| [08_SYNTHESIS](08_SYNTHESIS/README.md) | Logic synthesis | yosys + ABC (strategy `DELAY 4`) |
| [09_FLOORPLAN](09_FLOORPLAN/README.md) | Floorplan | OpenROAD (LibreLane 3.1.0rc1): `initialize_floorplan`, row cutting |
| [10_TAP_ENDCAP](10_TAP_ENDCAP/README.md) | Tap and endcap insertion | OpenROAD (LibreLane 3.1.0rc1): `tapcell -distance 0` |
| [11_IO_PLACEMENT](11_IO_PLACEMENT/README.md) | IO pin placement | LibreLane `Odb.ApplyDEFTemplate` (OpenDB) |
| [12_MACRO_PLACEMENT](12_MACRO_PLACEMENT/README.md) | SRAM macro placement | LibreLane `Odb.ManualMacroPlacement`; OpenROAD (LibreLane 3.1.0rc1) macro check |
| [13_PDN](13_PDN/README.md) | Power distribution network | OpenROAD (LibreLane 3.1.0rc1): `pdngen` with a project script |
| [14_GLOBAL_PLACE](14_GLOBAL_PLACE/README.md) | Global placement | OpenROAD (LibreLane 3.1.0rc1): `global_placement` (timing driven) |
| [15_PRE_CTS_OPT](15_PRE_CTS_OPT/README.md) | Pre-CTS optimisation | OpenROAD (LibreLane 3.1.0rc1) resizer: `repair_design` (buffering, sizing); OpenSTA |
| [16_DETAILED_PLACE](16_DETAILED_PLACE/README.md) | Detailed placement | OpenROAD (LibreLane 3.1.0rc1): `detailed_placement` |
| [17_CTS](17_CTS/README.md) | Clock tree synthesis | OpenROAD (LibreLane 3.1.0rc1): TritonCTS |
| [18_POST_CTS_OPT](18_POST_CTS_OPT/README.md) | Post-CTS optimisation | OpenROAD (LibreLane 3.1.0rc1) resizer: `repair_timing` (setup, hold) and `repair_design` after global routing |
| [19_GLOBAL_ROUTE](19_GLOBAL_ROUTE/README.md) | Global routing | OpenROAD (LibreLane 3.1.0rc1): FastRoute |
| [20_DETAILED_ROUTE](20_DETAILED_ROUTE/README.md) | Detailed routing | OpenROAD (LibreLane 3.1.0rc1): TritonRoute |
| [21_ANTENNA](21_ANTENNA/README.md) | Antenna check and repair | OpenROAD (LibreLane 3.1.0rc1): `check_antennas`, diode insertion (`sg13cmos5l_antennanp`) |
| [22_FILL_DECAP](22_FILL_DECAP/README.md) | Fill and decap insertion | OpenROAD (LibreLane 3.1.0rc1): `filler_placement` |
| [23_RC_EXTRACTION](23_RC_EXTRACTION/README.md) | Parasitic extraction | OpenRCX (in OpenROAD) |
| [24_POST_ROUTE_STA_SDF](24_POST_ROUTE_STA_SDF/README.md) | Post-route STA and SDF | OpenSTA |
| [25_POST_LAYOUT_GLS](25_POST_LAYOUT_GLS/README.md) | Post-layout gate-level simulation | Icarus Verilog + cocotb |
| [26_POWER_IR_DROP](26_POWER_IR_DROP/README.md) | Power and IR drop | OpenSTA `report_power`; OpenROAD PSM; activity-based: Icarus VCD + OpenSTA |
| [27_GDS_STREAMOUT](27_GDS_STREAMOUT/README.md) | GDS streamout and abstract | Magic and KLayout streamout; Magic LEF writer |
| [28_DRC](28_DRC/README.md) | Design rule check | KLayout with the CMOS5L deck (Magic DRC is off, `RUN_MAGIC_DRC` 0) |
| [29_LVS_EQUIVALENCE](29_LVS_EQUIVALENCE/README.md) | LVS and netlist-to-RTL equivalence | Magic extraction + netgen (LVS); yosys + ABC `cec` (equivalence) |
| [30_TT_PRECHECK](30_TT_PRECHECK/README.md) | Tiny Tapeout precheck | Tiny Tapeout precheck action (KLayout, Magic, netlist and pin checks) |
