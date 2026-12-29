# Miscellaneous

Where numbers and files came from, and how some pages grew. Nothing here is needed to use Cleo.

- [Counts and runs](#counts-and-runs)
- [Layout runs before the final one](#layout-runs-before-the-final-one)
- [Layout and prefetcher experiments](#layout-and-prefetcher-experiments)
- [Gate-level runs](#gate-level-runs)
- [SDF runs](#sdf-runs)
- [Sign-off files](#sign-off-files)
- [Flexibility trial](#flexibility-trial)
- [Documents](#documents)
- [Diagrams: how the set grew](#diagrams-how-the-set-grew)
- [Licence, terms and credits](#licence-terms-and-credits)

## Counts and runs

Counts as of `68f2f6f` (28 December 2026, `src/` = tag `rtl-freeze`). All pass, except the 3 tests named below:

- 4 135 assembler and simulator tests, 232 formal properties and 329 covers: [verify run 52238849266](https://github.com/NotCleo/JS-PE/actions/runs/52238849266). It also ran the 332 planted errors.
- 193 system tests at RTL (15 of them trial tests) and 65 block tests: [test run 52238829528](https://github.com/NotCleo/JS-PE/actions/runs/52238829528).
- 193/193 system tests at gate level, layout and precheck: [gds run 52238805297](https://github.com/NotCleo/JS-PE/actions/runs/52238805297), PDK e73adb4, LibreLane 3.1.0.
- All 704 slow tests, the random runs, and gate level from 3 random seeds (193/193 each) and from X (190 pass, 3 fail because the cell models keep unknown values): [full run 52247960300](https://github.com/NotCleo/JS-PE/actions/runs/52247960300), on the netlist of that gds run.
- Delays: [sdf run 52238810741](https://github.com/NotCleo/JS-PE/actions/runs/52238810741). Netlist against RTL: [neteq run 52238815277](https://github.com/NotCleo/JS-PE/actions/runs/52238815277). Power: [power run 52238820059](https://github.com/NotCleo/JS-PE/actions/runs/52238820059).
- OpenOCD, Linux USB and Linux ARP: [interop run 52238834492](https://github.com/NotCleo/JS-PE/actions/runs/52238834492).
- Any other count in the documents belongs to the older run named with it.

The submitted commit adds only documents and copies of reports to `68f2f6f`, and the gds workflow ran again on it. The release page names that run.

Which layout the sdf, neteq and power runs read:

- They read the files of the sign-off run below, not those of the final gds run.
- The netlist is the same file in both runs, byte for byte. So the equivalence proof and the gate-level results hold for the final layout as they are.
- The wire delays differ slightly, because the router is a newer version: the slack of the two layouts differs by at most 0.002 ns, the power by 0.001 mW.

The sign-off run of 15 December, called "Gate 2" in the logs:

- [GDS run 49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957), commit `451bfdc`, `src/` = tag `rtl-freeze` (`2387fee`), PDK e73adb4, LibreLane 3.1.0rc1.
- Slack: setup 2.059 / 6.194 / 6.045 ns, hold 0.601 / 0.283 / 0.104 ns (slow / typical / fast). Area and cell counts equal the final run.
- The first runs of the other checks on it gave the same numbers: [sdf run 49666909540](https://github.com/NotCleo/JS-PE/actions/runs/49666909540), [neteq run 49625708540](https://github.com/NotCleo/JS-PE/actions/runs/49625708540), [power run 49619252415](https://github.com/NotCleo/JS-PE/actions/runs/49619252415).
- A set of final runs on commit `50c9b86` (20 December) also gave them; the [log index](log_index.md#proven-by-ci) has its run ids.

The earlier version of this submission, tag [submission-v1](https://github.com/NotCleo/JS-PE/releases/tag/submission-v1):

- Tagged on 24 December 2026 on commit `6fdf0da`, replaced by `submission-v2` and not sent.
- Its [gds run 51531819193](https://github.com/NotCleo/JS-PE/actions/runs/51531819193) passed. `src/` and `info.yaml` are the same in both tags.

Dates of checks by hand:

- The protocol tables were checked against commit `50e3746` (16 December 2026), and the trial rows against `37c9c72` (20 December 2026).
- Line anchors in links to programs are from those commits and drift when a file changes.
- The cycle counts were measured at commit `9c58c32`, on 24 December 2026.
- The index of runs was built on 8 December 2026, and rows were added until the final runs.

## Layout runs before the final one

Setup and hold are the worst slack in ns, slow / typical / fast corner.

| Run | Build | Setup | Hold | Core used |
|---|---|---|---|---|
| [47765044466](https://github.com/NotCleo/JS-PE/actions/runs/47765044466) | SRAM, commit `dc6012e` | 1.752 / 8.531 / 12.379 | 0.591 / 0.278 / 0.102 | 38.7 % |
| [46595517421](https://github.com/NotCleo/JS-PE/actions/runs/46595517421) | SRAM at y = 3.78 µm | 0.598 / 7.754 / 11.854 | 0.595 / 0.276 / 0.096 | 38.5 % |
| [45553919240](https://github.com/NotCleo/JS-PE/actions/runs/45553919240) | SRAM, tag `signoff-v1` | 2.68 / 9.08 / 12.66 | 0.602 / 0.284 / 0.105 | 37.9 % |
| [44625407065](https://github.com/NotCleo/JS-PE/actions/runs/44625407065) | memory in flip-flops | 1.183 / 8.105 / 12.128 | 0.097 / 0.273 / 0.588 | 57.3 % |

- 47765044466: 12 maximum-slew pins in the slow corner, 1 typical, 1 fast, on 4 nets; none on the worst setup path. 10.24 mW, PSM drop 0.39 mV.
- 46595517421: 15 slow-corner slew and 2 capacitance violations, 465 319 µm², 9.58 mW, PSM drop 0.46 mV. PDK 89d42ee, LibreLane 3.1.0.dev4.
- 46595517421 fails at the IR-drop step with the later tool versions (D369, D370).
- 45553919240: 457.9k µm², 10.0 mW, before the memory feeder (D249). It is the first layout with the SRAM that passed every check (D131).
- The slack fell from 2.68 to 0.598 ns because the paths from pins to the SRAM were routed longer; there was no new kind of path (D278).
- 44625407065: 2 slow-corner slew violations, 692 464 µm², 19.5 mW.
- Before the sign-off run, the worst lumped supply drop was 23.3 mV per net at 10.0 mW. The power grid has not changed since `dc6012e`.

How the first runs went:

- Runs 1 and 2 failed at the supply check (PSM-0069).
- Run 3, with the SRAM, failed LVS because the macro's supply pins were not connected (D060 to D062, cause corrected in D128).
- Run 44184771880 failed setup in the slow corner by 1.17 ns on the path from a pin through the engine to the pad register (D081).
- Run 5 (44246474825) passed with 57.7 % of the core used and 1.56 ns of slack.
- Run 6 changed the synthesis goal and the fanout limit and failed slow setup by 4.983 ns (D119).
- Run 7 changed only the fanout limit and failed by 0.499 ns (D120).
- Run 8 went back to the settings of run 5 and signed off the flip-flop build (D121).
- The SRAM build passed on its second new attempt, run 45553919240 (D128 to D131).

## Layout and prefetcher experiments

We tried to get past 50 MHz with a mode that fetched branch targets early, with faster clock targets and with other synthesis settings, and to shorten wires with the memory macro in the middle. None of these layouts passed every check, and the prefetcher made even the 50 MHz result depend on placement. The chip therefore stays at 50 MHz with the macro at the bottom left; what did help, timing-driven placement with wider slew and capacitance margins, is in the final flow.

The commit of each run is in the [log index](log_index.md#dropped-experiments).

| Idea | Goal | What happened | Kept instead |
|---|---|---|---|
| Prefetching branch targets | about 57 MHz | slow-corner setup failed at<br>50 MHz | rated 50 MHz |
| SRAM macro at the bottom centre | shorter wires | routing errors and supply<br>shorts, twice | macro at the bottom<br>left |
| Clock target of 55.6 or 60 MHz | a faster rating | layout unchanged, setup failed | 50 MHz |
| Other synthesis settings | timing or area | slow-corner setup failed | flow default strategy |
| Program memory in flip-flops | avoid the SRAM macro | 128 words, 57.3 % of the core | 512-word SRAM;<br>flip-flops stay an<br>option |

### Prefetcher

The slowest path starts at a pin and ends at the memory. An optional mode was meant to take the pins out of that path by fetching the target of a branch early. All runs below have a 20 ns clock.

| Build | Slow setup slack | Run |
|---|---|---|
| Ethernet RX + prefetcher, default flow | −2.683 ns | [first layout](https://github.com/NotCleo/JS-PE/actions/runs/48022639828) |
| with timing-driven placement and wider repair margins | +0.509 ns | [second layout](https://github.com/NotCleo/JS-PE/actions/runs/48056753344) |
| a later version, after a tool update | +0.275 ns | [third layout](https://github.com/NotCleo/JS-PE/actions/runs/48120352923) |
| the next version | −1.215 ns | [last layout with it](https://github.com/NotCleo/JS-PE/actions/runs/48153335233) |
| **Ethernet RX only (kept)** | **+2.059 ns** | [layout without it](https://github.com/NotCleo/JS-PE/actions/runs/48230954600) |

- The 57 MHz check failed in both runs that passed at 50 MHz.
- Even with the mode switched off, its logic was in the path. It had a fixed time limit and was removed before that limit (D438). The one-word prefetch of each engine stays.

### Floorplan

- The macro sits at the left edge, so some wires cross the die.
- Centring it left 1 195 routing errors ([first try](https://github.com/NotCleo/JS-PE/actions/runs/47908081007)), and 822 with more space around it ([second try](https://github.com/NotCleo/JS-PE/actions/runs/47968427731)). Both runs also had supply shorts at the macro's top edge.
- A third try would have needed a new power grid, so the macro stayed (D430).

### Flow settings

Slow-corner setup slack at each run's own clock target. The baselines differ, so compare only within a group.

| Group | Change | Clock | Slack | Run |
|---|---|---|---|---|
| SRAM build | baseline | 20 ns | +0.598 ns | [baseline](https://github.com/NotCleo/JS-PE/actions/runs/46595517421) |
| | faster clock | 18 ns | −1.402 ns | [18 ns](https://github.com/NotCleo/JS-PE/actions/runs/46596211885) |
| | faster clock | 16.67 ns | −2.732 ns | [16.67 ns](https://github.com/NotCleo/JS-PE/actions/runs/46596211927) |
| | 16.67 ns and SRAM moved right | 16.67 ns | −3.477 ns | [macro moved](https://github.com/NotCleo/JS-PE/actions/runs/46598171502) |
| | 16.67 ns and synthesis strategy DELAY 1 | 16.67 ns | −13.314 ns | [DELAY 1](https://github.com/NotCleo/JS-PE/actions/runs/46598171398) |
| Flip-flop build | AREA 0 synthesis, fan-out 16 | 20 ns | −4.983 ns | [area-first synthesis](https://github.com/NotCleo/JS-PE/actions/runs/44563418098) |
| | fan-out 16 only | 20 ns | −0.499 ns | [fan-out 16](https://github.com/NotCleo/JS-PE/actions/runs/44600383906) |
| | neither (signed off) | 20 ns | +1.183 ns | [signed off](https://github.com/NotCleo/JS-PE/actions/runs/44625407065) |

A faster clock target gave the same cell area and wire length as the baseline: the repair step most likely looks only at the typical corner ([flow sweep](spec/flow_sweep.md)).

## Gate-level runs

- 167/167: the job of the sign-off [GDS run 49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957), 6 shards. The 167 were every system test of that day.
- 109 pass and 52 skipped: [GDS run 48488557905](https://github.com/NotCleo/JS-PE/actions/runs/48488557905), one job, same `src/`, before the skips were removed (D446).
- Every one of the 191 tests of 20 December: [gds run 50574104214](https://github.com/NotCleo/JS-PE/actions/runs/50574104214) on `7d1918a` and [gds run 50610213595](https://github.com/NotCleo/JS-PE/actions/runs/50610213595), 8 shards.
- 193/193: the final [gds run 52238805297](https://github.com/NotCleo/JS-PE/actions/runs/52238805297). 26 system tests were added after the sign-off run of 15 December.
- [Full run 48608906344](https://github.com/NotCleo/JS-PE/actions/runs/48608906344), commit `652e2c2`: 3 random seeds and X start-up on the netlist of the sign-off run.
- With X start-up the 3 failures are at cycle 64 149 (`uio_out[3]`) and cycle 70 101 (`uio_oe[1]`).
- [Full run 48577990493](https://github.com/NotCleo/JS-PE/actions/runs/48577990493), on the netlist of run 47765044466: random power-up 165/165 on 3 seeds, X start-up 155 pass and 10 fail, all from the X values of the models.
- Those 10 are `test_it1_tgt_address`, `test_it2_it3_tgt_rw`, `test_it4_tgt_start_stop_anywhere`, `test_it5_tgt_stretch`, `test_it7_tgt_fm_min`, `test_it8_tgt_ack_setup`, `test_i2c_if7_eeprom`, `test_i2c_if8_register_map`, `test_i2c_if12_two_ten_bit_targets` and `test_dbg_r2_swd_host_to_dp`.

## SDF runs

- [sdf run 49625479973](https://github.com/NotCleo/JS-PE/actions/runs/49625479973): 7 lockstep failures without a timing violation. The bench changed `rst_n` on the clock edge.
- The first reset flip-flop caught the new value 1.430 ns after `rst_n`, against 21.430 ns with the input delay of the SDC. The chip ran one clock ahead.
- On hardware this is harmless, because reset is asynchronous to the clock. A lockstep comparison needs the exact clock.
- [sdf run 49644118544](https://github.com/NotCleo/JS-PE/actions/runs/49644118544): 9 of 10. `test_ctrl_tgt_two_engines` read X on `uio_oe[1]` at cycle 70 101.
- The clock started at 0 ns: 7 453 991 captures of X in `test_run_after_reset_word0_once`.
- With the clock held for 40 ns there are 5, all in the falling-edge sampler (`u_esmp.n1`, `u_esmp.n2`, `smp_neg`) and all before 82 ns, in reset.

## Sign-off files

How the copies in [files/](../files/README.md) were made:

- All reports come from the final gds run 52238805297, except where a folder names another run.
- Text reports up to 2 MB are copied into the repository. Larger files stay in the run's artifacts.
- The artifacts `GDS_logs` and `tt_submission` expire on 28 March 2027, and a download needs a GitHub login. The [release](https://github.com/NotCleo/JS-PE/releases/tag/submission-v2) keeps the layout, the netlist and the delays.
- A copied report is named `<step folder>.<file>`. It is in `runs/wokwi/<step folder>/` of `GDS_logs`, or in the folder `reports/` below it.
- `<step folder>.commands.txt` is the file `COMMANDS` of that step.
- The gate-level report was written from the result files of the eight shards.
- The PDK folder `ihp-sg13cmos5l` links to the SRAM files of `ihp-sg13g2`.

Copies whose name does not show where they came from:

| Copy in files/ | Artifact | Path in the artifact |
|---|---|---|
| [00_PDK/reports/pdk.json](../files/00_PDK/reports/pdk.json) | `tt_submission` | `tt_submission/pdk.json` |
| [05_CONSTRAINTS/reports/tt_um_notcleo_jspe.sdc](../files/05_CONSTRAINTS/reports/tt_um_notcleo_jspe.sdc) | `GDS_logs` | `runs/wokwi/final/sdc/tt_um_notcleo_jspe.sdc` |
| [05_CONSTRAINTS/reports/commit_id.json](../files/05_CONSTRAINTS/reports/commit_id.json) | `GDS_logs` | `runs/wokwi/final/commit_id.json` |
| [06_FLOW_SCRIPTS/reports/metrics.json](../files/06_FLOW_SCRIPTS/reports/metrics.json) | `GDS_logs` | `runs/wokwi/final/metrics.json` |
| [06_FLOW_SCRIPTS/reports/metrics.csv](../files/06_FLOW_SCRIPTS/reports/metrics.csv) | `tt_submission` | `tt_submission/stats/metrics.csv` |
| [07_SYNTHESIS/reports/synthesis-stats.txt](../files/07_SYNTHESIS/reports/synthesis-stats.txt) | `tt_submission` | `tt_submission/stats/synthesis-stats.txt` |
| [20_POST_ROUTE_ANTENNA_REPAIR/reports/43-openroad-repairantennaspostgrt.antenna_summary.rpt](../files/20_POST_ROUTE_ANTENNA_REPAIR/reports/43-openroad-repairantennaspostgrt.antenna_summary.rpt) | `GDS_logs` | `runs/wokwi/43-openroad-repairantennaspostgrt/2-openroad-checkantennas/reports/antenna_summary.rpt` |
| [20_POST_ROUTE_ANTENNA_REPAIR/reports/43-openroad-repairantennaspostgrt.openroad-grtantennarepair.log](../files/20_POST_ROUTE_ANTENNA_REPAIR/reports/43-openroad-repairantennaspostgrt.openroad-grtantennarepair.log) | `GDS_logs` | `runs/wokwi/43-openroad-repairantennaspostgrt/1-openroad-grtantennarepair/openroad-grtantennarepair.log` |
| [22_PARASITIC_EXTRACTION/reports/56-openroad-rcx.rcx.log](../files/22_PARASITIC_EXTRACTION/reports/56-openroad-rcx.rcx.log) | `GDS_logs` | `runs/wokwi/56-openroad-rcx/nom/rcx.log` |
| [29_TT_PRECHECK/reports/commit_id.json](../files/29_TT_PRECHECK/reports/commit_id.json) | `tt_submission` | `tt_submission/commit_id.json` |

Files that are only in the artifacts:

| Folder | File | Artifact | Path in the artifact |
|---|---|---|---|
| 07_SYNTHESIS | `top.nl.v` | `GDS_logs` | `runs/wokwi/06-yosys-synthesis/tt_um_notcleo_jspe.nl.v` |
| 07_SYNTHESIS | `top.json` | `GDS_logs` | `runs/wokwi/06-yosys-synthesis/tt_um_notcleo_jspe.nl.v.json` |
| 08_FLOORPLANNING | `top.floorplan.def` | `GDS_logs` | `runs/wokwi/13-openroad-floorplan/tt_um_notcleo_jspe.def` |
| 08_FLOORPLANNING | `top.floorplan.odb` | `GDS_logs` | `runs/wokwi/13-openroad-floorplan/tt_um_notcleo_jspe.odb` |
| 08_FLOORPLANNING | `top.cutrows.def` | `GDS_logs` | `runs/wokwi/18-openroad-cutrows/tt_um_notcleo_jspe.def` |
| 08_FLOORPLANNING | `top.cutrows.odb` | `GDS_logs` | `runs/wokwi/18-openroad-cutrows/tt_um_notcleo_jspe.odb` |
| 09_TAP_ENDCAP_INSERTION | `top.tapcell.def` | `GDS_logs` | `runs/wokwi/19-openroad-tapendcapinsertion/tt_um_notcleo_jspe.def` |
| 09_TAP_ENDCAP_INSERTION | `top.tapcell.odb` | `GDS_logs` | `runs/wokwi/19-openroad-tapendcapinsertion/tt_um_notcleo_jspe.odb` |
| 10_IO_PLACEMENT | `top.io.def` | `GDS_logs` | `runs/wokwi/27-odb-applydeftemplate/tt_um_notcleo_jspe.def` |
| 10_IO_PLACEMENT | `top.io.odb` | `GDS_logs` | `runs/wokwi/27-odb-applydeftemplate/tt_um_notcleo_jspe.odb` |
| 11_MACRO_PLACEMENT | `top.macro.def` | `GDS_logs` | `runs/wokwi/17-odb-manualmacroplacement/tt_um_notcleo_jspe.def` |
| 11_MACRO_PLACEMENT | `top.macro.odb` | `GDS_logs` | `runs/wokwi/17-odb-manualmacroplacement/tt_um_notcleo_jspe.odb` |
| 12_PDN_GENERATION | `top.pdn.def` | `GDS_logs` | `runs/wokwi/21-openroad-generatepdn/tt_um_notcleo_jspe.def` |
| 12_PDN_GENERATION | `top.pdn.odb` | `GDS_logs` | `runs/wokwi/21-openroad-generatepdn/tt_um_notcleo_jspe.odb` |
| 13_GLOBAL_PLACEMENT | `top.gpl.def` | `GDS_logs` | `runs/wokwi/28-openroad-globalplacement/tt_um_notcleo_jspe.def` |
| 13_GLOBAL_PLACEMENT | `top.gpl.odb` | `GDS_logs` | `runs/wokwi/28-openroad-globalplacement/tt_um_notcleo_jspe.odb` |
| 13_GLOBAL_PLACEMENT | `top.gpl.v` | `GDS_logs` | `runs/wokwi/28-openroad-globalplacement/tt_um_notcleo_jspe.nl.v` |
| 14_PRE_CTS_OPTIMIZATION | `max.rpt` | `GDS_logs` | `runs/wokwi/31-openroad-stamidpnr/max.rpt` |
| 14_PRE_CTS_OPTIMIZATION | `min.rpt` | `GDS_logs` | `runs/wokwi/31-openroad-stamidpnr/min.rpt` |
| 14_PRE_CTS_OPTIMIZATION | `top.rsz_pre_cts.def` | `GDS_logs` | `runs/wokwi/32-openroad-repairdesignpostgpl/tt_um_notcleo_jspe.def` |
| 14_PRE_CTS_OPTIMIZATION | `top.rsz_pre_cts.odb` | `GDS_logs` | `runs/wokwi/32-openroad-repairdesignpostgpl/tt_um_notcleo_jspe.odb` |
| 15_DETAILED_PLACEMENT | `top.dpl.def` | `GDS_logs` | `runs/wokwi/34-openroad-detailedplacement/tt_um_notcleo_jspe.def` |
| 15_DETAILED_PLACEMENT | `top.dpl.odb` | `GDS_logs` | `runs/wokwi/34-openroad-detailedplacement/tt_um_notcleo_jspe.odb` |
| 15_DETAILED_PLACEMENT | `top.dpl.v` | `GDS_logs` | `runs/wokwi/34-openroad-detailedplacement/tt_um_notcleo_jspe.nl.v` |
| 16_CLOCK_TREE_SYNTHESIS | `top.cts.def` | `GDS_logs` | `runs/wokwi/35-openroad-cts/tt_um_notcleo_jspe.def` |
| 16_CLOCK_TREE_SYNTHESIS | `top.cts.odb` | `GDS_logs` | `runs/wokwi/35-openroad-cts/tt_um_notcleo_jspe.odb` |
| 16_CLOCK_TREE_SYNTHESIS | `top.cts.v` | `GDS_logs` | `runs/wokwi/35-openroad-cts/tt_um_notcleo_jspe.nl.v` |
| 17_POST_CTS_OPTIMIZATION | `top.rsz_post_cts.def` | `GDS_logs` | `runs/wokwi/37-openroad-resizertimingpostcts/tt_um_notcleo_jspe.def` |
| 17_POST_CTS_OPTIMIZATION | `top.rsz_post_cts.odb` | `GDS_logs` | `runs/wokwi/37-openroad-resizertimingpostcts/tt_um_notcleo_jspe.odb` |
| 17_POST_CTS_OPTIMIZATION | `top.rsz_post_grt.def` | `GDS_logs` | `runs/wokwi/41-openroad-repairdesignpostgrt/tt_um_notcleo_jspe.def` |
| 17_POST_CTS_OPTIMIZATION | `top.rsz_post_grt.odb` | `GDS_logs` | `runs/wokwi/41-openroad-repairdesignpostgrt/tt_um_notcleo_jspe.odb` |
| 18_GLOBAL_ROUTING | `top.guide` | `GDS_logs` | `runs/wokwi/39-openroad-globalrouting/after_grt.guide` |
| 18_GLOBAL_ROUTING | `after_repair.guide` | `GDS_logs` | `runs/wokwi/41-openroad-repairdesignpostgrt/after_grt.guide` |
| 18_GLOBAL_ROUTING | `top.grt.def` | `GDS_logs` | `runs/wokwi/39-openroad-globalrouting/tt_um_notcleo_jspe.def` |
| 18_GLOBAL_ROUTING | `top.grt.odb` | `GDS_logs` | `runs/wokwi/39-openroad-globalrouting/tt_um_notcleo_jspe.odb` |
| 19_DETAILED_ROUTING | `top.drt.def` | `GDS_logs` | `runs/wokwi/45-openroad-detailedrouting/tt_um_notcleo_jspe.def` |
| 19_DETAILED_ROUTING | `top.drt.odb` | `GDS_logs` | `runs/wokwi/45-openroad-detailedrouting/tt_um_notcleo_jspe.odb` |
| 19_DETAILED_ROUTING | `top.drt.v` | `GDS_logs` | `runs/wokwi/45-openroad-detailedrouting/tt_um_notcleo_jspe.nl.v` |
| 19_DETAILED_ROUTING | `top.drt.pnl.v` | `GDS_logs` | `runs/wokwi/45-openroad-detailedrouting/tt_um_notcleo_jspe.pnl.v` |
| 20_POST_ROUTE_ANTENNA_REPAIR | `top.antenna.def` | `GDS_logs` | `runs/wokwi/43-openroad-repairantennaspostgrt/1-openroad-grtantennarepair/tt_um_notcleo_jspe.def` |
| 20_POST_ROUTE_ANTENNA_REPAIR | `top.antenna.odb` | `GDS_logs` | `runs/wokwi/43-openroad-repairantennaspostgrt/1-openroad-grtantennarepair/tt_um_notcleo_jspe.odb` |
| 21_FILLER_DECAP_INSERTION | `top.filled.def` | `GDS_logs` | `runs/wokwi/54-openroad-fillinsertion/tt_um_notcleo_jspe.def` |
| 21_FILLER_DECAP_INSERTION | `top.filled.odb` | `GDS_logs` | `runs/wokwi/54-openroad-fillinsertion/tt_um_notcleo_jspe.odb` |
| 21_FILLER_DECAP_INSERTION | `top.pnl.v` | `GDS_logs` | `runs/wokwi/54-openroad-fillinsertion/tt_um_notcleo_jspe.pnl.v` |
| 21_FILLER_DECAP_INSERTION | `final.nl.v` | `GDS_logs` | `runs/wokwi/final/nl/tt_um_notcleo_jspe.nl.v` |
| 21_FILLER_DECAP_INSERTION | `final.pnl.v` | `GDS_logs` | `runs/wokwi/final/pnl/tt_um_notcleo_jspe.pnl.v` |
| 22_PARASITIC_EXTRACTION | `top_nom.spef` | `GDS_logs` | `runs/wokwi/56-openroad-rcx/nom/tt_um_notcleo_jspe.nom.spef` |
| 23_STA_POST_PNR | `signoff_func_setup_max.rpt` | `GDS_logs` | `runs/wokwi/57-openroad-stapostpnr/nom_slow_1p08V_125C/max.rpt` |
| 23_STA_POST_PNR | `min.rpt` | `GDS_logs` | `runs/wokwi/57-openroad-stapostpnr/nom_slow_1p08V_125C/min.rpt` |
| 23_STA_POST_PNR | `max.rpt` | `GDS_logs` | `runs/wokwi/57-openroad-stapostpnr/nom_typ_1p20V_25C/max.rpt` |
| 23_STA_POST_PNR | `min.rpt` | `GDS_logs` | `runs/wokwi/57-openroad-stapostpnr/nom_typ_1p20V_25C/min.rpt` |
| 23_STA_POST_PNR | `max.rpt` | `GDS_logs` | `runs/wokwi/57-openroad-stapostpnr/nom_fast_1p32V_m40C/max.rpt` |
| 23_STA_POST_PNR | `signoff_func_hold_min.rpt` | `GDS_logs` | `runs/wokwi/57-openroad-stapostpnr/nom_fast_1p32V_m40C/min.rpt` |
| 23_STA_POST_PNR | `top_slow.sdf` | `GDS_logs` | `runs/wokwi/final/sdf/nom_slow_1p08V_125C/tt_um_notcleo_jspe__nom_slow_1p08V_125C.sdf` |
| 23_STA_POST_PNR | `tt_um_notcleo_jspe__nom_slow_1p08V_125C.lib` | `GDS_logs` | `runs/wokwi/final/lib/nom_slow_1p08V_125C/tt_um_notcleo_jspe__nom_slow_1p08V_125C.lib` |
| 23_STA_POST_PNR | `top_typ.sdf` | `GDS_logs` | `runs/wokwi/final/sdf/nom_typ_1p20V_25C/tt_um_notcleo_jspe__nom_typ_1p20V_25C.sdf` |
| 23_STA_POST_PNR | `tt_um_notcleo_jspe__nom_typ_1p20V_25C.lib` | `GDS_logs` | `runs/wokwi/final/lib/nom_typ_1p20V_25C/tt_um_notcleo_jspe__nom_typ_1p20V_25C.lib` |
| 23_STA_POST_PNR | `top_fast.sdf` | `GDS_logs` | `runs/wokwi/final/sdf/nom_fast_1p32V_m40C/tt_um_notcleo_jspe__nom_fast_1p32V_m40C.sdf` |
| 23_STA_POST_PNR | `tt_um_notcleo_jspe__nom_fast_1p32V_m40C.lib` | `GDS_logs` | `runs/wokwi/final/lib/nom_fast_1p32V_m40C/tt_um_notcleo_jspe__nom_fast_1p32V_m40C.lib` |
| 24_POST_LAYOUT_GLS | `top.gls.v` | `tt_submission` | `tt_submission/tt_um_notcleo_jspe.v` |
| 25_POWER_AND_IR_DROP | `ir_drop_heatmap.csv` | `GDS_logs` | `runs/wokwi/58-openroad-irdropreport/net-VPWR.csv` |
| 25_POWER_AND_IR_DROP | `ir_drop_heatmap.csv` | `GDS_logs` | `runs/wokwi/58-openroad-irdropreport/net-VGND.csv` |
| 26_GDS_STREAMOUT_AND_FILL | `top.klayout.gds` | `GDS_logs` | `runs/wokwi/60-klayout-streamout/tt_um_notcleo_jspe.klayout.gds` |
| 26_GDS_STREAMOUT_AND_FILL | `tt_um_notcleo_jspe.gds` | `tt_submission` | `tt_submission/tt_um_notcleo_jspe.gds` |
| 26_GDS_STREAMOUT_AND_FILL | `tt_um_notcleo_jspe.oas` | `tt_submission` | `tt_submission/tt_um_notcleo_jspe.oas` |
| 26_GDS_STREAMOUT_AND_FILL | `top.magic.gds` | `GDS_logs` | `runs/wokwi/59-magic-streamout/tt_um_notcleo_jspe.magic.gds` |
| 26_GDS_STREAMOUT_AND_FILL | `render.png` | `GDS_logs` | `runs/wokwi/final/render/tt_um_notcleo_jspe.png` |
| 28_LVS_AND_FINAL_LEC | `top.extracted.spice` | `GDS_logs` | `runs/wokwi/66-magic-spiceextraction/tt_um_notcleo_jspe.spice` |

## Flexibility trial

The rules, the pool and the results are in [protocols 8](protocols.md#8-flexibility-trial).

- Chip under test: commit `2387fee53e0b8824d3607d1c72cbb6c8a3381768`, tag `rtl-freeze`. `git diff --exit-code rtl-freeze HEAD -- src` was empty.
- Netlist: [GDS run 49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957), SHA-256 `966fb91485f09bbfbdcb2d584f1311c9b0a771f38d8618d9e6e1f07b6846f69c`, fetched again at the start and equal to the local file.
- The draw command was run at 2026-12-17 19:00 IST (13:30 UTC), 1 h 30 min after the value was public.
- Dry run 1, not the trial: drand round 1000000 (2026-12-08) gives `hdlc`, `tdm`, `bdc`, `endat`, `hdq` (rows T.16, T.15, T.25, T.24, T.18).
- Dry run 2: round 12345678 (2026-12-14) gives `usbpd`, `unio`, `iec`, `oregon`, `endat` (rows T.9, T.17, T.12, T.7, T.24). The signature check passes in both.
- Commits `8d98442` and `66cd0e0` overwrote row 4 of the pool table by a script error: a result was written into the wrong table.
- `3f4b0fb` restored the row. Pool, criteria and rules are equal to the draw commit `b99c079`.
- From `b99c079` until the review commit `test_trial_draw.py` was red: it also read the rows of the results table, whose ids had the form of a pool row.
- The ids in the results table are now unquoted, and the test is unchanged.

## Documents

- The line "Counts as of" was in four pages until 26 December 2026. It is now only here (D600).
- The README was shortened on 25 December 2026. D577 in [decisions](decisions.md) lists where each part went.
- The slides were removed on 25 December 2026 (D578).
- On 29 December 2026 the README became an entry page and the write-up a paper to read from start to end. D626 lists where each part went.

## Diagrams: how the set grew

The drawings are listed in [diagrams/README.md](../diagrams/README.md). This is how the set came about, in the order of the work.

- 21 December 2026: a first set of 26 was drawn: 9 concepts, 14 protocols and 3 uses.
- 21 December: every text and number of the concepts and protocols was compared with the program headers and the documents.
- 21 December: the 3 uses were replaced by application drawings: driver test, bus monitor, bridge, fault testing and scenario files.
- 21 December: one general drawing, how a protocol runs, covers every protocol that uses the chip in the usual way.
- 21 December: the bridges, the bus monitor, fault injection and data in memory got their own, because they use the chip differently.
- 21 December: 25 verification drawings were added, one per method, in batches of at most three.
- 21 December: reviews found wrong claims in some drawings of each batch, and those were corrected.
- 21 December: a script now compares each step list with the badges on the drawing.
- 22 December: the instruction formats were added, drawn from the ISA source.
- 23 December: the architecture, 10BASE-T in one picture, the layout map and the pin headers of the demo board were added.
- 24 December: the two uses that the competition describes were added: the emulated sensor and the controller that is loaded again.
- 24 December: 37 schematics, 39 wiring guides and 3 SPICE plots were added; the first two come from one table of external parts.
- 25 December: three software drawings were added: the toolchain, the host library and the steps of a new protocol.
- 25 December: the UART echo on the demo board and the Ethernet Pmod brought the numbered set to 68.
- 26 December: the folders got the numbers 01 to 09, one README lists every drawing, and `diagrams/template/` has a script for each kind.
- 27 December: the plots became 39, one per external circuit, each with an LTspice and an ngspice file.
- The wording is controller and target in every drawing.
- CI run ids come from one file, `diagrams/gen/runs.py`, and are never typed into a drawing.
- A drawing that shows something not run on hardware says so.

## Licence, terms and credits

The repository is licensed under Apache-2.0 ([LICENSE](../LICENSE)). Copies must include the licence text and keep the copyright notices, and changed files must say that they were changed.

The parts of the [Tiny Tapeout terms](https://tinytapeout.com/terms/) that concern a submitted design, and how this repository meets them:

| Term | In this repository |
|---|---|
| 4.1 Apache-2.0 or a compatible licence | Design and documentation are under Apache-2.0. |
| 1.2 Submission requirements, documentation | The structure is that of the Verilog template, and the precheck<br>passes. |
| 1.3 Design and documentation are published | The repository is public, with its CI runs. |
| 4.1 Third-party files keep their own terms | The files below are under Apache-2.0 and keep their notices. |

Third-party files:

- the IHP SRAM model in [test/ihp_sram/](../test/ihp_sram)
- the process files in [files/00_PDK/](../files/00_PDK/README.md)
- the power-grid script [src/pdn_cfg.tcl](../src/pdn_cfg.tcl), which is based on LibreLane's

Credits:

- Jane Street, for the competition.
- Tiny Tapeout and IHP, for the template, the layout flow and the process.
- The authors of LibreLane, OpenROAD, Yosys, SymbiYosys, Icarus Verilog, Verilator, cocotb, sigrok and Hardcaml.
- Ken Pettit, for the walkthrough of the IHP SRAM macro.
- Anthropic, for Claude.
