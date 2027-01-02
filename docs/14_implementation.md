# Implementation

How the RTL became a layout: goals, flow, settings, power for the SRAM, tools and CI.

- The layout is made only in CI, by the Tiny Tapeout action with LibreLane; nothing was laid out by hand.
- Reports, logs and settings of every step are in [files/](../files/README.md), one folder per step.

- [1. Goals and results](#1-goals-and-results)
- [2. The flow, step by step](#2-the-flow-step-by-step)
- [3. What we changed in config.json, and why](#3-what-we-changed-in-configjson-and-why)
- [4. SRAM power straps](#4-sram-power-straps)
- [5. Flow changes that Tiny Tapeout should know about](#5-flow-changes-that-tiny-tapeout-should-know-about)
- [6. Tools, languages and libraries](#6-tools-languages-and-libraries)
- [7. Clock and bit-rate calculations](#7-clock-and-bit-rate-calculations)
- [8. ASIC terms used here](#8-asic-terms-used-here)
- [9. CI workflows](#9-ci-workflows)
- [10. Look at the layout](#10-look-at-the-layout)

## 1. Goals and results

| Goal | Target | Result | Details |
|---|---|---|---|
| Clock | 50 MHz, slow corner; stretch goal 60 MHz | 50 MHz with 2.061 ns slack; 60 MHz<br>not met | [timing](15_timing.md) |
| Area | at most 60 % of the core of 8x4 tiles (D051) | 41.1 %, SRAM macro included | [area](16_area.md) |
| Power | no target; IR drop at most 5 % per net | 10.86 mW typical; IR drop<br>0.81 mV = 0.07 % | [power](17_power.md) |
| Clean checks | 0 violations: DRC, LVS, antenna, slew,<br>capacitance; Tiny Tapeout precheck passes | met | [verification](10_verification.md#4-timing-physical-and-power-sign-off) |
| RTL | one clock, no latches, no gated clocks, no<br>combinational loops | met, checked by `make lint` and<br>`make struct` | [architecture](02_architecture.md) |

Two counts in [metrics.json](../files/06_FLOW_SCRIPTS/reports/metrics.json) are not 0 and are harmless: the 1 disconnected pin is `ena`, an input that every Tiny Tapeout design has and Cleo does not use, and the 9 unannotated nets are `ena` and the unconnected outputs of 8 cells (`clkload0` to `clkload7`) that only add load to balance the clock tree.

The RTL was frozen at the tag `rtl-freeze`; a CI job fails when `src/` or `info.yaml` differs from it.

## 2. The flow, step by step

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/09_layout/layout_flow.dark.svg">
  <img alt="The layout flow in 15 boxes from Verilog to GDS, with the two files that Cleo changed: config.json and pdn_cfg.tcl" src="../diagrams/09_layout/layout_flow.light.svg">
</picture>

What each check looks at:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/04_verification/v15_signoff.dark.svg">
  <img alt="15 · Physical sign-off: timing, layout checks, power" src="../diagrams/04_verification/v15_signoff.light.svg">
</picture>

| Step | What happens | Tool |
|---|---|---|
| [00 PDK](../files/00_PDK/README.md) | IHP SG13 CMOS5L at one pinned version | ciel |
| [01 Sources](../files/01_SOURCE_FILES/README.md) | 19 Verilog modules, one header generated from isa.yaml | - |
| [02 Lint](../files/02_RTL_LINT/README.md) | 0 errors, 0 warnings | Verilator |
| [03 Functional verification](../files/03_FUNCTIONAL_VERIFICATION/README.md) | RTL against the simulator and bus models | Icarus Verilog, cocotb,<br>pytest, sigrok |
| [04 Formal verification](../files/04_FORMAL_VERIFICATION/README.md) | properties of every block for all inputs (outside the<br>layout run) | SymbiYosys |
| [05 Constraints](../files/05_CONSTRAINTS/README.md) | 20 ns clock, 4 ns input and output delay | SDC, config.json |
| [06 Flow scripts](../files/06_FLOW_SCRIPTS/README.md) | the exact command of every step | LibreLane |
| [07 Synthesis](../files/07_SYNTHESIS/README.md) | RTL to standard cells, no unmapped cells | Yosys, ABC |
| [08 Floorplan](../files/08_FLOORPLANNING/README.md) | die of 8x4 tiles, 186 rows, cut around the SRAM | OpenROAD |
| [09 Tap and endcap cells](../files/09_TAP_ENDCAP_INSERTION/README.md) | adds none: the library has no such cell configured | OpenROAD |
| [10 Pins](../files/10_IO_PLACEMENT/README.md) | pin positions from the Tiny Tapeout template | OpenDB |
| [11 Macro](../files/11_MACRO_PLACEMENT/README.md) | SRAM fixed at 3.36, 18.9 µm, its pins up | OpenDB, OpenROAD |
| [12 Power grid](../files/12_PDN_GENERATION/README.md) | stripes, rails and straps to the SRAM | OpenROAD pdngen, own script |
| [13 Global placement](../files/13_GLOBAL_PLACEMENT/README.md) | rough cell positions, driven by timing | OpenROAD |
| [14 Before the clock tree](../files/14_PRE_CTS_OPTIMIZATION/README.md) | 2 125 repair buffers and 17 input buffers | OpenROAD resizer |
| [15 Detailed placement](../files/15_DETAILED_PLACEMENT/README.md) | cells moved onto legal sites, 1.1 µm on average | OpenROAD |
| [16 Clock tree](../files/16_CLOCK_TREE_SYNTHESIS/README.md) | 429 clock buffers, 2 575 sinks | TritonCTS |
| [17 After the clock tree](../files/17_POST_CTS_OPTIMIZATION/README.md) | 3 206 hold buffers, no setup violations | OpenROAD resizer |
| [18 Global routing](../files/18_GLOBAL_ROUTING/README.md) | 29.8 % of the routing resource, no overflow | FastRoute |
| [19 Detailed routing](../files/19_DETAILED_ROUTING/README.md) | 1.44 m of wire, 0 rule errors | TritonRoute |
| [20 Antenna repair](../files/20_POST_ROUTE_ANTENNA_REPAIR/README.md) | diodes added; 0 nets violate after it | OpenROAD |
| [21 Fill](../files/21_FILLER_DECAP_INSERTION/README.md) | 74 055 filler and decap cells in the empty sites | OpenROAD |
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
| `CLOCK_PERIOD` | 20 ns | the 50 MHz rating |
| `PL_TARGET_DENSITY_PCT` | 60 | room for buffers and routing |
| `PL_TIMING_DRIVEN` | 1 | placement follows the critical paths |
| `PL_RESIZER_HOLD_SLACK_MARGIN`, `GRT_RESIZER_HOLD_SLACK_MARGIN` | 0.1, 0.05 ns | hold repair keeps a small reserve |
| `RUN_POST_GRT_DESIGN_REPAIR` | 1 | repairs slew and capacitance again with<br>routed wire lengths |
| `DESIGN_REPAIR_MAX_SLEW_PCT`, `..._CAP_PCT`<br>and the `GRT_` pair | 50 | repairs well before the limit, so the slow<br>corner has no violations |
| `DESIGN_REPAIR_MAX_WIRE_LENGTH` and the `GRT_`<br>one | 200 µm | splits long wires (D436) |
| `EXTRA_EXCLUDED_CELLS` | `sg13cmos5l_IOPad*` | keeps pad cells of the library out of<br>synthesis and repair (D434) |
| `MACROS` | SRAM at 3.36, 18.9 µm,<br>orientation FS | next to the edge, with its pins towards the<br>logic (D370) |
| `PDN_CFG`, `PDN_MACRO_CONNECTIONS` | own script; `VDD!`, `VDDARRAY!`,<br>`VSS!` | connects the SRAM's supply pins (section 4) |
| `FP_PDN_VPITCH`, `VOFFSET`, `VSPACING` | 67.66, 17.39, 3.52 µm | lines the power stripes up with the SRAM's<br>supply columns |
| `RUN_KLAYOUT_DRC`, `RUN_MAGIC_DRC` | 1, 0 | the KLayout deck is the one for this process |

Checks and constraints that go with these settings:

- There is no SDC file of our own. The flow uses the generic one of LibreLane ([review](spec/sdc_review.md)): 4 ns input and output delay, 0.25 ns clock uncertainty, 5 % derating, no false paths and no multicycle paths.
- The KLayout deck is also the one that the Tiny Tapeout precheck uses for this process (D129).
- `ERROR_ON_ILLEGAL_OVERLAPS` is 0, because the abstract of the SRAM macro has a blocked area that holds no metal in the real layout (D129).
- One LibreLane version used the pad cells of the library as buffers, so they are excluded (D434).

Tried and taken back: area-first synthesis and a fanout limit of 16 failed setup in the slow corner (D119 to D121). Other experiments are in [flow_sweep](spec/flow_sweep.md).

## 4. SRAM power straps

- The first layout with the SRAM passed DRC and timing but failed LVS: the power grid generator had cut every stripe at the macro's edge, so the supply pins were not connected (D128).
- [src/pdn_cfg.tcl](../src/pdn_cfg.tcl) reads the macro's supply columns from its abstract and draws a Metal4 strap over each of the 40 (D129, D130).
- For the current PDK version the macro moved to y = 18.9 µm and the stripes were shifted to match (D370).
- The stripes have another pitch and offset than the template (67.66 and 17.39 µm instead of 50 µm), so that they meet the columns.
- `VDD!` and `VDDARRAY!` of the macro are both connected to `VPWR`, `VSS!` to `VGND`.
- Until this worked, a 128-word memory in flip-flops was the product. It stays as a build option, `-DJSPE_MEM_FLOP`.

## 5. Flow changes that Tiny Tapeout should know about

<a id="did-you-change-anything-in-the-flow-that-we-or-tiny-tapeout-should-know-about-sram-power-fixes-custom-timing-constraints-pinned-tool-versions"></a>

The layout is made by the unchanged Tiny Tapeout action, and nothing was edited by hand. All changes are in [src/config.json](../src/config.json) and [src/pdn_cfg.tcl](../src/pdn_cfg.tcl):

- SRAM power: the stock power grid leaves the supply pins of the SRAM macro open. Any design with this macro in the stock flow needs the same fix ([section 4](#4-sram-power-straps)).
- Timing: the constraints are the stock ones at 20 ns; only the hold margins and the repair limits are stricter ([section 3](#3-what-we-changed-in-configjson-and-why)).
- Checks: KLayout DRC is on and Magic DRC is off, and one overlap check is off because of the macro's abstract ([section 3](#3-what-we-changed-in-configjson-and-why)).
- Tool versions: the layout tools are not pinned by us, they come with the action ([section 6](#6-tools-languages-and-libraries)).

## 6. Tools, languages and libraries

| Area | Used |
|---|---|
| Languages | Verilog-2005, Python 3.11, MicroPython, Cleo assembly, OCaml with Hardcaml, Tcl, YAML |
| ASIC flow | Tiny Tapeout IHP template, LibreLane 3.1.0, OpenROAD, OpenSTA, KLayout, Netgen |
| Verification | cocotb, Icarus Verilog, Verilator, Yosys, SymbiYosys, pytest, sigrok-cli 0.7.2, OpenOCD 0.12.0+dev |
| AI | Claude Code with Fable 5.2, Opus 5.5 and 5.6, Sonnet 5.5, Haiku 5.5; a claude.ai chat for the plan |

| Item | Version |
|---|---|
| LibreLane | 3.1.0, in the Tiny Tapeout action `ttihp27a` |
| PDK | IHP SG13 CMOS5L, open_pdks commit e73adb4 |
| Python packages | cocotb 2.0.1, pytest 8.4.2, pytest-xdist 3.8.0, pyyaml 6.0.3, pioasm 1.3.8 ([requirements.txt](../requirements.txt)) |
| Hardcaml port | OCaml 5.3.0, Hardcaml v0.17.1 |

- We do not pin the layout tools: they come with the Tiny Tapeout action `ttihp27a`, which moved several times during the project.
- Layouts before 24 December used LibreLane 3.1.0rc1 with the same PDK. The netlist is the same, byte for byte, and the slack changed by at most 0.002 ns (D574).
- Icarus Verilog, Yosys and SymbiYosys are pinned: one release of the OSS CAD Suite, checked by its SHA-256 (D281).
- CI runs docs, gds, test, freeze and spice on Ubuntu 26.04 with Python 3.11, as the Tiny Tapeout template does, and the other jobs on Ubuntu 24.04 (one of them with Python 3.12); the image pins Ubuntu 24.04 with Python 3.12.3, because that release keeps the exact tool versions.

<a id="clock-and-bit-rate-calculations"></a>

## 7. Clock and bit-rate calculations

How the clock and the fastest rate of each protocol follow from a few numbers. The measured counts are in [timing 5](15_timing.md#5-cycle-counts-per-scenario).

### The common case: UART, SPI, I2C and similar

- Clocks per bit = clock frequency / bit rate. At 50 MHz one clock is 20 ns.
- The timer counts whole clocks, so the result must be a whole number, or the timer adds a fraction in steps of 1/256 clock.
- With a fraction the average rate is right, and a single edge is at most 1 clock early or late.
- The next instruction must be ready before the next event. That gives the smallest number of clocks per bit of each program.
- A partner's edge is answered 3 to 4 clocks later, 70 to 90 ns with the pads. Where the partner makes the clock, this time has to fit into half a clock period.

| Protocol | Calculation at 50 MHz | Clocks per bit |
|---|---|---|
| UART, 1 Mbaud | 50 000 000 / 1 000 000 | 50 |
| UART, 115 200 baud | 434.03: 434 and 7/256 | 434, sometimes 435 |
| UART, 921 600 baud | 54.25: 54 and 64/256 | 54, every fourth 55 |
| SPI controller, 6.25 MHz | 50 / 6.25 | 8 |
| I2C, 400 kHz | 50 000 / 400 | 125 |
| CAN, 500 kbit/s | 50 000 / 500 | 100 |
| WS2812, 794 kbit/s | 3 phases of 21 clocks | 63 |

What sets the limit:

| Program | Fewest clocks per bit | Fastest rate | Reason |
|---|---|---|---|
| UART transmitter | 11 | 4.5 Mbaud | the start bit after a stop bit is ready after 10 clocks |
| UART receiver | 15 | 3.3 Mbaud | it must wait for the next start bit after the stop sample |
| SPI controller,<br>reading | 8 | 6.25 MHz | the answer of the target needs 50 ns and passes the input<br>synchronizer |
| SPI controller,<br>write only | 6 | 8.3 MHz | nothing to sample; 4 clocks and 12.5 MHz if one engine<br>has the memory alone |
| SPI target | 12.5 | 4 MHz | half a period is 125 ns, the answer takes 4 to 5 clocks<br>and the pads |
| I2C controller | 60 | 0.83 MHz | the low and high times of the standard, plus the fetches<br>between them |
| I2C target | 125 | 400 kHz | each phase must last longer than the 14 clocks to the<br>next guard; at 1 MHz a phase can be 13 |

How exact a UART has to be:

- The receiver takes its last sample 9.5 bits after the start edge. Half a bit of error there is too much, so both sides together may differ by about 5 %.
- Our side uses little of that: with the fraction, the error of the average rate is below 1/256 clock per bit.

### 10BASE-T: 10 Mbit/s, clock exactly 40 MHz

- One bit lasts 100 ns and has two halves of 50 ns, because Manchester coding changes the level in the middle of every bit.
- The receiver samples on both clock edges: 40 MHz x 2 = 80 million samples per second, 8 per bit, 4 per half.
- 8 is built into the receiver's clock recovery, which counts one bit as 8 samples. Another clock frequency gives another number, so nothing valid is decoded.
- Sampling on both edges also needs a clock that is high for half of the time.
- The transmitter needs a whole number of clocks per 50 ns half: 1 at 20 MHz, 2 at 40 MHz.
- At 50 MHz a half would be 2.5 clocks. Every second edge would be 10 ns off, a fifth of a half bit, and the receiver would see 10 samples per bit instead of 8.

### USB low speed: 1.5 Mbit/s, clock 48 MHz

- 48 / 1.5 = 32 clocks per bit, exactly.
- 50 / 1.5 = 33.33. The program cuts this to 33, so every bit would be 1 % too short.
- USB allows 1.5 % for low speed. Two thirds of that would be gone before any other error, and no build was tested, so 50 MHz is not supported.
- Full speed has 12 Mbit/s: 4 clocks per bit at 48 MHz, and a program needs 14.

### S/PDIF: 48 kHz audio, fraction needed

- A frame has 64 bits and every bit two halves: 48 000 x 128 = 6.144 million halves per second.
- 50 / 6.144 = 8.14 clocks. The timer uses 8 and 35/256, which is 0.016 % too fast.
- Edges move by 1 clock, 0.12 of a half bit. A clock of 43.008 MHz gives exactly 7 clocks and no such movement.
- The receiver needs at least 8 clocks per half, so 48 kHz is the fastest rate at 50 MHz.

### Very slow rates

- The timer has 16 bits: at most 65 536 clocks per event, 1.3 ms at 50 MHz.
- Below 763 baud the UART programs divide the clock by 16 first, below 48 baud by 256. Events are then exact to 16 or 256 clocks.

### The host link

- The bit time is 16, 8 or 4 clocks by definition, so the ratio is exact at every clock frequency. The host's baud rate is the clock divided by that number.
- The error budget: [timing 2.1](15_timing.md#21-the-host-link-16-8-or-4-clocks-per-bit).

## 8. ASIC terms used here

| Term | Meaning in this project |
|---|---|
| CTS | clock tree synthesis: buffers that bring the clock to all 2 573 flip-flops at nearly the same<br>time |
| PDN | power distribution network: the metal stripes and rails that carry the supply |
| Antenna rule | a long wire can collect charge during manufacture and damage a gate; diodes carry it away |
| Fill and decap | cells without logic in the empty sites: they keep the layers even and buffer the supply |
| STA, corner | static timing analysis adds up all delays; a corner is one set of process, voltage,<br>temperature |
| Setup, hold slack | the time left before the clock edge, and after it, in which data must be stable |
| LVS | layout versus schematic: the drawn transistors and wires equal the netlist |
| LEC | logic equivalence check: the final netlist computes the same functions as the RTL |
| DRC | design rule check: every shape can be manufactured |
| SDF, SPEF | files with the delays, and with the wire resistance and capacitance, of the layout |

## 9. CI workflows

| Workflow | Runs on | Checks | Typical time |
|---|---|---|---|
| [test](../.github/workflows/test.yaml) | push that touches RTL, tests or<br>tools | system tests in lockstep with the<br>simulator, block tests | 12 to 15 min |
| [verify](../.github/workflows/verify.yaml) | push that touches RTL, tools or<br>proofs | software tests, all proofs, equivalence<br>with the frozen RTL, `host/` under MicroPython | 25 to 38 min |
| [gds](../.github/workflows/gds.yaml) | push that touches<br>`src/` or `info.yaml`, or by hand | layout, precheck, gate-level tests,<br>viewer page | 1 h 40 min to 2 h 15 min |
| [sdf](../.github/workflows/sdf.yaml) | push that touches its scripts, or<br>by hand | gate level with slow-corner and<br>fast-corner delays | 2 h 20 min to 5 h 20 min |
| [neteq](../.github/workflows/neteq.yaml) | push that touches its scripts, or<br>by hand | final netlist equals RTL, 20 planted<br>errors | 4 to 9 min |
| [power](../.github/workflows/power.yaml) | push that touches its scripts, or<br>by hand | power from simulated activity at three<br>corners | 10 to 23 min |
| [irdrop](../.github/workflows/irdrop.yaml) | push that touches its scripts, or<br>by hand | IR drop of the final layout, three ways<br>to feed the tile | about 4 min |
| [full](../.github/workflows/full.yaml) | weekly, or by hand | slow tests, random programs, 100 KB echo,<br>gate level with three seeds | 1 h 30 min to 2 h 10 min |
| [interop](../.github/workflows/interop.yaml) | pull request, main | OpenOCD, Linux USB/IP, Linux ARP and `ping` | 8 to 19 min |
| [hardcaml](../.github/workflows/hardcaml.yaml) | pull request, main | the Hardcaml port equals the RTL, 57<br>planted errors, three system tests | 4 to 11 min |
| [docs](../.github/workflows/docs.yaml) | every push | links, counts, cited runs, generated<br>tables, the datasheet, quick tasks of<br>[cleo.sh](../cleo.sh) | about 1 min |
| [spice](../.github/workflows/spice.yaml) | push that touches the circuits or<br>the wiring page | every external circuit in ngspice<br>against its calculation | about 1 min |
| [freeze](../.github/workflows/freeze.yaml) | main, and pull requests that<br>touch<br>`src/` or `info.yaml` | `src/` and `info.yaml` equal the tag<br>`rtl-freeze` | under 1 min |
| [workspace](../.github/workflows/workspace.yaml) | main, and pull requests that<br>touch the<br>image, the [guide](../template/README.md), scripts or<br>tools | the Docker image on two processors, and<br>the guide followed step by step | 1 h 30 min to 2 h 30 min |

### Jobs that are split

Every part is a machine of its own, and one summary job fails when a part fails or a test is missing.

| Workflow | Job | Split into |
|---|---|---|
| test | system tests | 4 parts, about equal in time |
| verify | software tests | 4 parts; the proofs run in one more job |
| gds | gate-level tests | 8 parts |
| sdf | gate level with delays | 10 tests at two corners, one machine each |
| power | scenario workloads | 6 parts |
| full | slow software tests | 8 parts |
| full | random programs, simulator / RTL /<br>whole chip | 6 / 4 / 8 parts |
| full | gate level from random states | 3 seeds x 6 parts |
| full | gate level from unknown states | 6 parts |
| hardcaml | equivalence | 6 cases: blocks, two memory builds, three with planted errors |
| hardcaml | simulation | 3 tests |
| interop | outside software | 3 jobs: OpenOCD and USB/IP client, Linux USB, Linux ARP and `ping` |
| workspace | Docker image and guide | amd64 and arm64, plus native Ubuntu and the dev container |

### What is cached

| Item | Key | Used by |
|---|---|---|
| OSS CAD Suite, one pinned<br>release | its version; the download is checked by<br>SHA-256 | every job that simulates or proves |
| IHP PDK | the PDK commit of the layout run | gate level, sdf, neteq, power |
| Python packages | content of requirements.txt | test, verify, docs, interop, hardcaml |
| Docker image | tag of the commit in the container registry | workspace |

### Artifacts

GitHub keeps them for 90 days; no workflow sets another time.

| Workflow | Artifacts |
|---|---|
| gds | `tt_submission` (GDS, netlist, parasitics), `GDS_logs` (all reports, 345 MB), a picture,<br>precheck reports, gate-level results |
| test, verify | results and logs per part, formal results |
| sdf, neteq, power, full | logs, reports and one table per run |
| hardcaml | the generated Verilog and the proof logs |

- The reports behind the numbers of these pages are also in [files/](../files/README.md), so they stay after the artifacts are gone.

### What starts a run

- A push starts a workflow only if it changes a path that the workflow lists. A change of text alone starts docs.
- A new push to the same branch cancels the older run of the same workflow. full and freeze are not cancelled.
- Pushing a tag starts nothing.
- Every workflow except freeze can be started by hand, for example the layout run on the final commit.
- verify has a switch for the mutation runs, which are off by default. full takes the number of the layout run whose netlist it tests.
- full also starts by itself every Sunday at 03:00 UTC.
- sdf, neteq and power read the netlist of the sign-off run, not the newest one. Its number is written in the workflow file.

## 10. Look at the layout

Two viewers show the final layout in a browser, with nothing to install:

- [Tiny Tapeout GDS viewer](https://gds-viewer.tinytapeout.com/?pdk=ihp-sg13cmos5l&model=https%3A%2F%2Fnotcleo.github.io%2FJS-PE%2Ftinytapeout.oas): the layout in 3D, all layers.
- [Tiny Tapeout GDS Explorer](https://gds-explorer.tinytapeout.com/viewer?file=https%3A%2F%2Fnotcleo.github.io%2FJS-PE%2Ftinytapeout.oas&pdk=ihp-sg13cmos5l): the layout simulated transistor by transistor.

The program memory is at the bottom left, the logic in the middle, and fill cells are on the right.

Tips for the GDS viewer:

- Click a cell, then press an arrow key: Left and Right go to the previous and next cell, Up selects the parent.
- Open the closed folder "Cells/Instances" in the menu and set "Sort By" to "Count": each cell type is listed with its number and a checkbox that hides it.
- In the folder "Experimental", the slider "Separate layers" moves the metal layers apart, and "Show section" draws a cross-section at the mouse pointer.

Tips for the GDS Explorer:

- In the panel "Controls", type a pin name such as `uo_out` into "Search tree..." and pick an entry below it: the whole net is highlighted.
- In the panel "Circuit Monitor", click a signal such as `rst_n`, or one bit of `ui_in`, to change its level. The slider "Speed" also starts a paused simulation.
- The button "POWER NETS" in "Controls" is on at the start. Switch it off to see the signal wires below the power grid.
