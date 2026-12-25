# Implementation

How the RTL became a layout: goals, flow, settings, power for the SRAM, tools and CI.
The layout is made only in CI, by the Tiny Tapeout action with LibreLane; nothing was laid out by hand.
Reports, logs and settings of every step are in [files/](../files/README.md), one folder per step.

- [1. Goals and results](#1-goals-and-results)
- [2. The flow, step by step](#2-the-flow-step-by-step)
- [3. What we changed in config.json, and why](#3-what-we-changed-in-configjson-and-why)
- [4. SRAM power straps](#4-sram-power-straps)
- [5. Tools, languages and libraries](#5-tools-languages-and-libraries)
- [6. ASIC terms used here](#6-asic-terms-used-here)
- [7. CI workflows](#7-ci-workflows)

## 1. Goals and results

| Goal | Target | Result | Details |
|---|---|---|---|
| Clock | 50 MHz in the slow corner; 60 MHz as a stretch goal | 50 MHz with 2.059 ns slack; 60 MHz not met (about 55.7 MHz, an estimate) | [TIMING](timing.md) |
| Area | at most 60 % of the core of 8x4 tiles (D051) | 41.1 %, SRAM macro included | [AREA](area.md) |
| Power | no target; IR drop at most 5 % per net | 10.86 mW typical; hand estimate 2.1 % per net | [POWER](power.md) |
| Clean checks | 0 violations: DRC, LVS, antenna, slew, capacitance; Tiny Tapeout precheck passes | met | [VERIFICATION](verification.md#4-timing-physical-and-power-sign-off) |
| RTL | one clock, no latches, no gated clocks, no combinational loops | met, checked by `make lint` and `make struct` | [ARCHITECTURE](architecture.md) |

The RTL was frozen at the tag `rtl-freeze`; a CI job fails when `src/` or `info.yaml` differs from it.

## 2. The flow, step by step

| Step | What happens | Tool |
|---|---|---|
| [00 PDK](../files/00_PDK/README.md) | IHP SG13 CMOS5L at one pinned version | ciel |
| [01 Sources](../files/01_SOURCE_FILES/README.md) | 19 Verilog modules, one header generated from isa.yaml | - |
| [02 Lint](../files/02_RTL_LINT/README.md) | 0 errors, 0 warnings | Verilator |
| [03 Functional verification](../files/03_FUNCTIONAL_VERIFICATION/README.md) | RTL against the simulator and bus models (outside the layout run) | Icarus Verilog, cocotb, pytest, sigrok |
| [04 Formal verification](../files/04_FORMAL_VERIFICATION/README.md) | properties of every block for all inputs (outside the layout run) | SymbiYosys |
| [05 Constraints](../files/05_CONSTRAINTS/README.md) | 20 ns clock, 4 ns input and output delay | SDC, config.json |
| [06 Flow scripts](../files/06_FLOW_SCRIPTS/README.md) | the exact command of every step | LibreLane |
| [07 Synthesis](../files/07_SYNTHESIS/README.md) | RTL to standard cells, no unmapped cells | Yosys, ABC |
| [08 Floorplan](../files/08_FLOORPLANNING/README.md) | die of 8x4 tiles, 186 rows, cut around the SRAM | OpenROAD |
| [09 Tap and endcap cells](../files/09_TAP_ENDCAP_INSERTION/README.md) | adds none: the library has no such cell configured | OpenROAD |
| [10 Pins](../files/10_IO_PLACEMENT/README.md) | pin positions from the Tiny Tapeout template | OpenDB |
| [11 Macro](../files/11_MACRO_PLACEMENT/README.md) | SRAM fixed at 3.36, 18.9 µm, its pins up | OpenDB, OpenROAD |
| [12 Power grid](../files/12_PDN_GENERATION/README.md) | stripes, rails and straps to the SRAM | OpenROAD pdngen, own script |
| [13 Global placement](../files/13_GLOBAL_PLACEMENT/README.md) | rough cell positions, driven by timing | OpenROAD |
| [14 Before the clock tree](../files/14_PRE_CTS_OPTIMIZATION/README.md) | 2 125 repair buffers and 17 input buffers | OpenROAD resizer |
| [15 Detailed placement](../files/15_DETAILED_PLACEMENT/README.md) | cells moved onto legal sites, 1.1 µm on average | OpenROAD |
| [16 Clock tree](../files/16_CLOCK_TREE_SYNTHESIS/README.md) | 429 clock buffers, 2 575 sinks | TritonCTS |
| [17 After the clock tree](../files/17_POST_CTS_OPTIMIZATION/README.md) | 3 206 hold buffers, no setup violations | OpenROAD resizer |
| [18 Global routing](../files/18_GLOBAL_ROUTING/README.md) | 29.8 % of the routing resource, no overflow | FastRoute |
| [19 Detailed routing](../files/19_DETAILED_ROUTING/README.md) | 1.44 m of wire, 0 rule errors | TritonRoute |
| [20 Antenna repair](../files/20_POST_ROUTE_ANTENNA_REPAIR/README.md) | diodes added; 0 nets violate after it | OpenROAD |
| [21 Fill](../files/21_FILLER_DECAP_INSERTION/README.md) | 74 055 filler and decap cells in the empty sites | OpenROAD |
| [22 Extraction](../files/22_PARASITIC_EXTRACTION/README.md) | resistance and capacitance of every wire | OpenRCX |
| [23 Timing sign-off](../files/23_STA_POST_PNR/README.md) | slow, typical and fast corner | OpenSTA |
| [24 Gate-level simulation](../files/24_POST_LAYOUT_GLS/README.md) | the system tests on the final netlist | Icarus Verilog, cocotb |
| [25 Power and IR drop](../files/25_POWER_AND_IR_DROP/README.md) | from default and from simulated activity | OpenSTA, PSM |
| [26 GDS](../files/26_GDS_STREAMOUT_AND_FILL/README.md) | the layout file and the abstract | KLayout, Magic |
| [27 DRC](../files/27_PHYSICAL_VERIFICATION_DRC/README.md) | 0 design rule errors | KLayout |
| [28 LVS and equivalence](../files/28_LVS_AND_FINAL_LEC/README.md) | layout equals netlist, netlist equals RTL | Magic, netgen, Yosys, ABC |
| [29 Precheck](../files/29_TT_PRECHECK/README.md) | Tiny Tapeout's 10 submission checks pass | TT precheck action |

## 3. What we changed in config.json, and why

[src/config.json](../src/config.json) starts from the Tiny Tapeout template.

| Setting | Value | Why |
|---|---|---|
| `CLOCK_PERIOD` | 20 ns | the 50 MHz rating |
| `PL_TARGET_DENSITY_PCT` | 60 | room for buffers and routing |
| `PL_TIMING_DRIVEN` | 1 | placement follows the critical paths |
| `PL_RESIZER_HOLD_SLACK_MARGIN`, `GRT_RESIZER_HOLD_SLACK_MARGIN` | 0.1, 0.05 ns | hold repair keeps a small reserve |
| `RUN_POST_GRT_DESIGN_REPAIR` | 1 | repairs slew and capacitance again with routed wire lengths |
| `DESIGN_REPAIR_MAX_SLEW_PCT`, `..._CAP_PCT` and the `GRT_` pair | 50 | repairs well before the limit, so the slow corner has no violations |
| `DESIGN_REPAIR_MAX_WIRE_LENGTH` and the `GRT_` one | 200 µm | splits long wires (D436) |
| `EXTRA_EXCLUDED_CELLS` | `sg13cmos5l_IOPad*` | keeps pad cells of the library out of synthesis and repair (D434) |
| `MACROS` | SRAM at 3.36, 18.9 µm, orientation FS | next to the edge, with its pins towards the logic (D370) |
| `PDN_CFG`, `PDN_MACRO_CONNECTIONS` | own script; `VDD!`, `VDDARRAY!`, `VSS!` | connects the SRAM's supply pins (section 4) |
| `FP_PDN_VPITCH`, `VOFFSET`, `VSPACING` | 67.66, 17.39, 3.52 µm | lines the power stripes up with the SRAM's supply columns |
| `RUN_KLAYOUT_DRC`, `RUN_MAGIC_DRC` | 1, 0 | the KLayout deck is the one for this process |

Tried and taken back: area-first synthesis and a fanout limit of 16 failed setup in the slow corner (D119 to D121). Other experiments are in [flow_sweep](spec/flow_sweep.md).

## 4. SRAM power straps

- The first layout with the SRAM passed DRC and timing but failed LVS: the power grid generator had cut every stripe at the macro's edge, so the supply pins were not connected (D128).
- [src/pdn_cfg.tcl](../src/pdn_cfg.tcl) reads the macro's supply columns from its abstract and draws a Metal4 strap over each of the 40 (D129, D130).
- For the current PDK version the macro moved to y = 18.9 µm and the stripes were shifted to match (D370).
- Until this worked, a 128-word memory in flip-flops was the product. It stays as a build option, `-DJSPE_MEM_FLOP`.

## 5. Tools, languages and libraries

| Area | Used |
|---|---|
| Languages | Verilog-2005 (RTL), Python 3.11 (assembler, ISS, tests, scripts), MicroPython (RP2350 host), Cleo assembly (programs), OCaml with Hardcaml (translation), Tcl (flow and power scripts), YAML (ISA, scenarios, CI) |
| ASIC flow | Tiny Tapeout IHP template, LibreLane 3.1.0rc1 with OpenROAD and OpenSTA, KLayout, Netgen, IHP SG13 PDK, IHP 512 x 16 SRAM macro |
| Verification | cocotb, Icarus Verilog, Verilator, Yosys, SymbiYosys, pytest, sigrok-cli 0.7.2, OpenOCD 0.12.0+dev, Linux USB/IP and TAP devices, rp2040-pio-emulator (reference only) |
| AI | Claude Code with Fable 5.2, Opus 5.5, Sonnet 5.5, Haiku 5.5; a claude.ai chat for the plan |

| Item | Version |
|---|---|
| LibreLane | 3.1.0rc1, in the Tiny Tapeout action `ttihp27a` |
| PDK | IHP SG13 CMOS5L, open_pdks commit e73adb4 |
| Python packages | cocotb 2.0.1, pytest 8.4.2, pytest-xdist 3.8.0, pyyaml 6.0.3, pioasm 1.3.8 ([test/requirements.txt](../test/requirements.txt)) |
| Hardcaml port | OCaml 5.3.0, Hardcaml v0.17.1 |

## 6. ASIC terms used here

| Term | Meaning in this project |
|---|---|
| CTS | clock tree synthesis: buffers that bring the clock to all 2 573 flip-flops at nearly the same time |
| PDN | power distribution network: the metal stripes and rails that carry the supply |
| Antenna rule | a long wire can collect charge during manufacture and damage a gate; diodes carry it away |
| Fill and decap | cells without logic in the empty sites: they keep the layers even and buffer the supply |
| STA, corner | static timing analysis adds up all delays without simulating; a corner is one combination of process, voltage and temperature |
| Setup, hold slack | the time left before the clock edge, and after it, in which data must be stable |
| LVS | layout versus schematic: the drawn transistors and wires equal the netlist |
| LEC | logic equivalence check: the final netlist computes the same functions as the RTL |
| DRC | design rule check: every shape can be manufactured |
| SDF, SPEF | files with the delays, and with the wire resistance and capacitance, of the layout |

## 7. CI workflows

| Workflow | Runs on | Checks | Typical time |
|---|---|---|---|
| [test](../.github/workflows/test.yaml) | push that touches RTL, tests or tools | system tests in lockstep with the simulator, block tests | 12 to 15 min |
| [verify](../.github/workflows/verify.yaml) | push that touches RTL, tools or proofs | assembler and simulator tests, all proofs, equivalence with the frozen RTL; mutants by hand | 25 to 38 min |
| [gds](../.github/workflows/gds.yaml) | push that touches `src/` or `info.yaml`, or by hand | the layout, precheck, every test at gate level, the viewer page | 1 h 40 min to 2 h 15 min |
| [sdf](../.github/workflows/sdf.yaml) | push that touches its scripts, or by hand | gate level with slow-corner delays | 2 h 20 min to 4 h 35 min |
| [neteq](../.github/workflows/neteq.yaml) | push that touches its scripts, or by hand | final netlist equals RTL, 20 planted errors | 4 to 9 min |
| [power](../.github/workflows/power.yaml) | push that touches its scripts, or by hand | power from simulated activity at three corners | 10 to 23 min |
| [full](../.github/workflows/full.yaml) | weekly, or by hand | slow tests, random regressions, every test at gate level with three seeds | 1 h 30 min to 2 h 10 min |
| [interop](../.github/workflows/interop.yaml) | pull request, main | OpenOCD, Linux USB/IP, Linux ARP | 8 to 19 min |
| [hardcaml](../.github/workflows/hardcaml.yaml) | pull request, main | the Hardcaml port equals the RTL, 57 planted errors, three system tests | 4 to 11 min |
| [docs](../.github/workflows/docs.yaml) | every push | links, counts, cited runs, generated tables, the datasheet | about 1 min |
| [freeze](../.github/workflows/freeze.yaml) | main, and pull requests that touch `src/` or `info.yaml` | `src/` and `info.yaml` equal the tag `rtl-freeze` | under 1 min |
