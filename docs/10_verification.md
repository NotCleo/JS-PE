# Verification

What was checked, how, how to run it again, and what is still open.

- Nothing has been tested on silicon or on a demo board: every protocol figure is from simulation. The simulator was written before the RTL. The RTL has run [in an FPGA](../fpga/README.md#results-on-the-board), which shows function only.
- The RTL must match it on all 24 output pad bits in every clock, and proofs, planted errors, gate-level runs and outside software check both.
- For a quick view, read [section 2](#2-all-methods-in-one-table): every method, what it covers and what nobody has checked.
- The plan is [docs/spec/verif_plan.md](spec/verif_plan.md); every CI run behind a number is in [log index](24_log_index.md).

- [1. Strategy in one paragraph](#1-strategy-in-one-paragraph)
- [2. All methods in one table](#2-all-methods-in-one-table)
- [3. Formal results per block](#3-formal-results-per-block)
- [4. Timing, physical and power sign-off](#4-timing-physical-and-power-sign-off)
- [5. Protocol coverage](#5-protocol-coverage)
- [6. How to rerun](#6-how-to-rerun)
- [7. Known gaps](#7-known-gaps)
- [8. Gate-level run](#8-gate-level-run)
- [9. What this does not prove](#9-what-this-does-not-prove)
- [10. Coverage](#10-coverage)
- [11. Mutation](#11-mutation)
- [12. Netlist equivalence](#12-netlist-equivalence)
- [13. Gate level with real delays (SDF)](#13-gate-level-with-real-delays-sdf)
- [14. sigrok cross-check](#14-sigrok-cross-check)
- [15. Interoperability with outside software](#15-interoperability-with-outside-software)
- [16. Timing margin](#16-timing-margin)
- [17. Hardcaml equivalence](#17-hardcaml-equivalence)
- [18. Verification diagrams](#18-verification-diagrams)
- [19. How verification grew](#19-how-verification-grew)
- [20. Independent reference model](#20-independent-reference-model)
- [21. Host code under MicroPython](#21-host-code-under-micropython)
- [22. Input edges one clock late](#22-input-edges-one-clock-late)

- Every test file, with what it checks, why, how to run it and its time, and what is not tested: [test index](test_index.md).
- Results of the proofs, one row per block: [formal](../formal/README.md#proof-blocks); each property: [formal/RESULTS.md](../formal/RESULTS.md), written by `make formal`.
- The CI runs behind the test counts: [counts and runs](25_misc.md#counts-and-runs).

## 1. Strategy in one paragraph

- A cycle-accurate Python ISS ([sw/jspe_iss.py](../sw/jspe_iss.py)) was written from the spec before any RTL and every program was proven on it against protocol models that share no code with it.
- The RTL was then written to match the ISS clock for clock, and the top-level cocotb tests compare all 24 output pad bits against the ISS in every clock (lockstep) while independent bus models check the protocol on the pads.
- Formal proofs (k-induction, PDR for the memory) cover every block against properties transcribed from the spec, and mutation testing checks that the proofs can fail.
- The system tests then ran on the post-layout netlist in CI (section 8).

- The weak point is shared: ISS and RTL come from the same reading of the spec.
- The independent protocol models, the formal properties written from arch.md, and a reviewer pass per block and per protocol are the counterweights (VERIF_PLAN 13).
- Since 30 December a second model, written from the documents alone, is compared with the ISS ([section 20](#20-independent-reference-model)).
- Section 9 lists what all of this does not prove.

## 2. All methods in one table

<a id="2-methods"></a>
<a id="20-all-methods-in-one-table"></a>

Counts and runs: [misc](25_misc.md#counts-and-runs) and the [log index](24_log_index.md). The name of a method opens its diagram.

- Counts are those of the submitted programs. CI also runs the two chip tests of the [Joybus demo](05_demo_new_protocol.md), so it prints 219 of 219 both at RTL ([test run](https://github.com/NotCleo/JS-PE/actions/runs/53067000979)) and at gate level ([full run](https://github.com/NotCleo/JS-PE/actions/runs/53146843151), each seed). The verify runs include that demo's software tests too.

| Method | What it verifies | What it does not | Result | Command, details |
|---|---|---|---|---|
| [Lint and structure](../diagrams/04_verification/v01_lint.light.svg) | clean Verilog; no<br>latches, loops or double<br>drivers | behaviour | clean, all RTL files, both memory builds | `make lint`, `make struct` |
| [ISA consistency](../diagrams/04_verification/v02_isa_source.light.svg) | assembler, simulator and<br>RTL use the encodings of<br>isa.yaml | what an<br>instruction does | clean | `sw/gen_isa.py --check` |
| [Simulator tests](../diagrams/04_verification/v03_iss_tests.light.svg) | every program meets its<br>protocol on [bus models](../sw/tests/models.py)<br>written from the<br>standards | the RTL | `make swtest`: 4 338 tests (all pass in the [verify runs](https://github.com/NotCleo/JS-PE/actions/workflows/verify.yaml?query=branch%3Amain+event%3Apush); 716 slow ones pass in the last [full run](https://github.com/NotCleo/JS-PE/actions/runs/53146843151)); 112<br>programs | `make swtest`,<br>`make swtest-all` |
| [Bound sweep](../diagrams/04_verification/v04_bounds.light.svg) | the assembler's timing<br>bound is never too<br>short, for 4 slot maps<br>and 4 phases | paths that reach<br>no `.deadline` and<br>no sweep | 0 violations (D100); 118 `.deadline` checks in 44 programs, 104<br>programs swept | [test_bounds.py](../sw/tests/test_bounds.py),<br>[test_sweep.py](../sw/tests/test_sweep.py) |
| Lint for reads before<br>writes | no program uses state<br>that nobody set | wrong values that<br>were set | clean in every simulator test | in `make swtest` |
| [Block tests](../diagrams/04_verification/v05_block_tests.light.svg) | one block against its<br>spec, the engine against<br>the ISS | the joins between<br>blocks | 65 block tests pass, 9 blocks | `make unit-all`, [test/unit/](../test/unit) |
| [Engine lockstep](../diagrams/04_verification/v06_engine_lockstep.light.svg) | RTL engine equals the<br>simulated engine inside,<br>in every clock | the rest of the<br>chip | 6.24 million clocks, 312 seeds ([full run](https://github.com/NotCleo/JS-PE/actions/runs/53146843151)) | `make unit B=jspe_engine` |
| [System tests](../diagrams/04_verification/v07_system_lockstep.light.svg) | the chip equals the<br>simulator on 24 pad bits<br>in every clock; the<br>protocol is right | a wrong reading of<br>the spec that both<br>share | `make test`: 217/217; 101 DONE rows: 101 ISS, RTL 72 full / 29 part<br>/ 0 none | `make test`, `make test-par` |
| [Random full chip](../diagrams/04_verification/v08_random.light.svg) | the same with random<br>programs, host commands,<br>breaks and resets | meaningful traffic | 200 seeds, 27.9 million clocks, no difference ([full run](https://github.com/NotCleo/JS-PE/actions/runs/53146843151)) | `test_random_system_vs_iss`<br>in [test/test.py](../test/test.py) |
| [Random traffic](../diagrams/04_verification/v08_random.light.svg) | programs hold their<br>limits with random data,<br>rate and line errors | partners outside<br>their own limits | 17 400 runs on the simulator and 60 on the RTL pass ([full run](https://github.com/NotCleo/JS-PE/actions/runs/53146843151)) | `make rnd`, `make rnd-rtl` |
| [Code coverage](../diagrams/04_verification/v09_coverage.light.svg) | which RTL the tests use | whether the result<br>was checked | line 186/188, branch 568/570, expression 1 247/1 261, toggle<br>10 936/11 470, with 167 system + 65 block tests | `make cov`: it also runs every<br>system test in Verilator, a<br>second RTL simulator beside<br>Icarus; [section 10](#10-coverage) |
| [Formal proofs](../diagrams/04_verification/v10_formal.light.svg) | properties of each block<br>for all inputs and all<br>times; one UART program | the other<br>programs, and what<br>no property says | 232 properties proven, 329 covers reached, 15 blocks | `make formal B=<block>`, [section 3](#3-formal-results-per-block) |
| [Mutation](../diagrams/04_verification/v11_mutation.light.svg) | the proofs can fail | faults of a kind<br>nobody planted | 332 mutants: 327 caught, 5 equivalent | `make mutate B=<block>`,<br>[section 11](#11-mutation) |
| RTL equivalence | the last RTL equals the<br>one before it while new<br>blocks are off | the new blocks | 11 630 points | `make equiv` |
| [Gate level](../diagrams/04_verification/v12_gate_level.light.svg) | the netlist of the<br>layout passes the system<br>tests from random start<br>values | delays | 217/217 tests ([full run](https://github.com/NotCleo/JS-PE/actions/runs/53146843151)); from X,<br>3 of 217 fail | `make gl-all`, [section 8](#8-gate-level-run) |
| [Netlist equivalence](../diagrams/04_verification/v14_neteq.light.svg) | the routed netlist<br>equals the RTL for all<br>inputs | the memory macro,<br>delays | 2 691 + 18 functions, 20 of 20 planted errors<br>([netlist-equivalence run](https://github.com/NotCleo/JS-PE/actions/runs/52238815277)) | [scripts/neteq.py](../scripts/neteq.py),<br>[section 12](#12-netlist-equivalence) |
| [Timing analysis](../diagrams/04_verification/v15_signoff.light.svg) | setup and hold on every<br>path at three corners | wrong constraints | least setup 2.061 ns, hold 0.102 ns ([gds run](https://github.com/NotCleo/JS-PE/actions/runs/52278803811)) | in the layout run,<br>[section 4](#4-timing-physical-and-power-sign-off) |
| [Simulation with delays](../diagrams/04_verification/v13_sdf.light.svg) | the same timing by<br>simulation, with our own<br>timing checker | paths these tests<br>do not use, the<br>typical corner | 10 of 10 runs at each<br>of two corners, no violation ([SDF timing run](https://github.com/NotCleo/JS-PE/actions/runs/52238810741)) | `make sdf`, [section 13](#13-gate-level-with-real-delays-sdf) |
| [Layout checks](../diagrams/04_verification/v15_signoff.light.svg) | the layout can be made<br>and matches the netlist | function | DRC, LVS, antenna, Tiny Tapeout precheck: 0 errors | in the layout run |
| [Power](../diagrams/04_verification/v16_power.light.svg) | power with real activity | glitches, the<br>board | 55 scenario workloads (+1 load workload) for 286 scenarios, three<br>corners ([power run](https://github.com/NotCleo/JS-PE/actions/runs/52238820059)) | `make power-vcd`, [power](17_power.md) |
| [Supply drop](../diagrams/04_verification/v16_power.light.svg) | the drop in the power<br>grid is below 5 % | a drop that<br>changes with<br>activity | OpenROAD, fed at the straps of the chip: 0.81 mV per net at<br>most, 1.37 mV for both = 0.11 % | `make ir-drop`, [power](17_power.md#ir-drop-verif_plan-9) |
| [Timing margin](../diagrams/04_verification/v17_margin.light.svg) | how far a partner's<br>clock may be off | all other programs | UART and SPI receivers: no predicted point fails; CAN within<br>0.30 % of theory | `make margin`, [section 16](#16-timing-margin) |
| [sigrok](../diagrams/04_verification/v18_sigrok.light.svg) | outside decoders read<br>the same data | timing limits | 361 of 373 captures; the 12 failures are explained | `make sigrok`, [section 14](#14-sigrok-cross-check) |
| [OpenOCD](../diagrams/04_verification/v19a_openocd.light.svg) | a real debugger drives<br>the JTAG and SWD targets<br>on the RTL | features it does<br>not use; real<br>cables | IDCODE found, memory read and written ([interop run](https://github.com/NotCleo/JS-PE/actions/runs/53067001058)) | `make interop`, [section 15](#15-interoperability-with-outside-software) |
| [Linux USB](../diagrams/04_verification/v19b_usbip.light.svg) | the kernel finds the USB<br>low-speed device | the RTL: it runs<br>on the simulator | keyboard descriptors listed ([interop run](https://github.com/NotCleo/JS-PE/actions/runs/53067001058)) | `make interop-usbip`,<br>[section 15](#15-interoperability-with-outside-software) |
| [Driver bench](../diagrams/02_applications/driver_bench.light.svg) | stock Linux drivers and<br>OpenOCD work with Cleo's<br>programs; its faults<br>reach them as meant | the RTL, except<br>for OpenOCD;<br>real bus speeds | every row the same in two runs, or the difference<br>is named ([results](11_driver_bench.md#2-results)) | `tools/driver_bench/run.sh all`,<br>[bench](../tools/driver_bench/README.md) |
| [Linux ARP and ping](../diagrams/04_verification/v19c_arp_tap.light.svg) | 10BASE-T receive and<br>transmit against Linux,<br>on the RTL | cables; traffic other<br>than ARP and `ping` | REACHABLE, `arping` and `ping` get their replies ([interop run](https://github.com/NotCleo/JS-PE/actions/runs/53067001058)) | `make interop-arp-rtl`,<br>[section 15](#15-interoperability-with-outside-software) |
| [PIO host link](../diagrams/04_verification/v20_pio_model.light.svg) | the 4-clock link of<br>host/jspe.py, on a model<br>that two references<br>agree with | an RP2350 | pass on simulator and RTL | [test_pio_link.py](../sw/tests/test_pio_link.py),<br>[section 6](#6-how-to-rerun) |
| [Scenario runner](../diagrams/04_verification/v21_scenario.light.svg) | the same bench passes on<br>simulator and RTL, after<br>a conflict check | - | 8 scenarios, 7 of them on the RTL | `make scenario S=<file>`,<br>[scenarios/](../scenarios) |
| [FPGA prototype](../fpga/README.md) | the RTL twice in one FPGA,<br>each checking the other,<br>against real parts of the board | the chip: speed, power,<br>pads, layout; keyboard,<br>microSD; display and<br>sound, which nobody<br>saw or heard | two runs on a board. Run 1 (rc2): D3, D9 and the automatic<br>self-test failed through our test set-up, fixed in rc3.<br>Run 2 (rc3): no failure in single runs, three times all demos and 442 rounds of the hot swap;<br>11 284 109 recorded clocks, 0 mismatches | [results](../fpga/README.md#results-on-the-board), [steps](../fpga/steps.md),<br>`make fpga-check`, `make fpga-sim` |
| [Flexibility trial](../diagrams/04_verification/v22_trial.light.svg) | protocols nobody chose<br>can be added in 72 hours | protocols outside<br>the list of 25 | 4 of 5 pass | [flexibility trial](06_flexibility_trial.md) |
| Independent model | a second model, written<br>from the documents only,<br>equals the simulator on<br>24 pad bits in every clock | an error in the<br>documents; the<br>feeder and the<br>Ethernet receiver | 557 programs, 4.98 million clocks, no difference left; one register<br>differs from the documents (B109); 100 of 102 planted faults noticed | `./cleo.sh indep-model`,<br>[section 20](#20-independent-reference-model) |
| Hot swap | a program runs as when<br>alone while others are<br>loaded, started and<br>stopped, on every pad<br>and clock | other sets of<br>programs; a board | 4 programs, 488 108 clocks on the RTL, 0 different; 2 planted mistakes found | `./cleo.sh demo-hotswap`,<br>[demo](08_demo_hotswap.md) |
| Hardcaml simulation | the Hardcaml copy, in its<br>own simulator, equals the<br>ISS on 24 pad bits in<br>every clock | the Ethernet<br>receiver; the<br>SRAM is a model | 5 recorded system tests, 449 356 clocks, 0 mismatches | [hardcaml_sim.sh](../scripts/hardcaml_sim.sh),<br>[how it works](../src_hardcaml/README.md#simulate-in-cyclesim) |
| The chip in the browser | the WebAssembly build of<br>the RTL equals Icarus on<br>24 pad bits before both<br>edges of every clock | the first 20<br>clocks; the<br>SRAM is a model | 8 recorded system tests, 1 239 000 clocks, 0 different; four planted errors found | `./cleo.sh sim-check`,<br>[how it works](../simulator/README.md#what-is-compared-with-what) |
| Hardcaml equivalence | the Hardcaml copy equals<br>the RTL | the memory macro | 19 modules, 57 of 57 planted errors | [hardcaml_equiv.sh](../scripts/hardcaml_equiv.sh),<br>[section 17](#17-hardcaml-equivalence) |

### What each method catches that the others don't

| Method | Catches what the others miss | Blind spot |
|---|---|---|
| ISS + independent bus models | protocol timing against the standard, before any RTL exists | a misreading shared by the ISS and the RTL |
| RTL lockstep | any RTL difference from the ISS, on every pad in every clock | the same shared misreading; only the states the tests reach |
| Formal + mutation | bugs in states no test reaches (the reset bug D109); properties that prove nothing | protocols, except one program at one setting; whole-chip behaviour beyond the top-level properties |
| Gate level | synthesis, X and reset problems in the real netlist | timing (zero-delay); only the paths the tests toggle |
| Netlist equivalence | any logic difference between netlist and RTL, for all inputs | the SRAM macro (black box); timing |
| SDF simulation | timing problems with real layout delays on exercised paths | untoggled paths; the typical corner (STA covers all paths and corners) |
| Interop (OpenOCD, Linux) | a misread spec: the partner is software nobody here wrote | only the features that partner uses; simulation speed limits |

### Overall coverage

| Level | Result |
|---|---|
| Programs | all 112 run in tests; 130 rows of protocol and role |
| Cycle counts | 303 scenarios measured, 23 values repeated on the RTL |
| Benches of [scenarios/](../scenarios/README.md) | all 8 on the simulator, 7 also on the RTL |
| Four engines, four protocols | I2C target, UART both ways and SPI target for 200 000 clocks on<br>the RTL; each engine has the same pads as when it runs alone |
| Trial programs | each also with a slow host on the RTL; EM4100 and Qi once at<br>their real bit rate |
| Ethernet | frames both ways with the link-pulse program beside them, on the<br>RTL |
| RTL blocks | all 15 with proofs; every system test in step with the simulator |
| RTL code | 186 of 188 lines; the other two cannot be reached |
| Netlist | all outputs and registers proven equal to the RTL |
| Random clocks | 34.1 million on the RTL (full chip and engine together) |

### Known blind spots

- The simulator and the RTL follow one reading of the spec. A second model checks that reading against the documents, not the documents themselves; outside software does that for a few protocols only.
- One protocol program is proven: `uart_tx.s`, for 8N1 at 11 clocks per bit ([section 3](#one-program-proven-uart_txs)). Tests cover all others.
- The memory macro is a black box in every proof; its model comes from the PDK.
- Analog effects are not simulated: pads, supply noise, crosstalk, cables. Metastability only as [edges one clock late](#22-input-edges-one-clock-late).
- Ethernet ran without a transformer, a cable or auto-negotiation. Linux attached to the USB device on the simulator, not on the RTL.
- 29 of the 101 finished protocol rows have only some of their items tested on the RTL.
- Supply drop is a static analysis of our tile, without the power gate and the chip's own grid.

More detail: [known gaps](#7-known-gaps), [what this does not prove](#9-what-this-does-not-prove) and [limits](12_limits.md).

## 3. Formal results per block

From [formal/RESULTS.md](../formal/RESULTS.md) (blocks last run 2026-11-19 to 2026-12-18). Properties = assertions + helper invariants, all PASS; method per block in [formal/PLAN.md](../formal/PLAN.md) and [decisions](22_decisions.md) D106 onward.

| Block | Properties | Depth | Covers | Mutants caught | Environment assumptions |
|---|---|---|---|---|---|
| alu | 11 | k=2 | 36 | 18/18 | none on inputs; checked in clocks with at most one of fire / ld_done / st_done, a done strobe only with its ld / st in IR, no fire on an undefined word (other clocks excluded by seq) |
| arb | 15 | k-induction k=4 | 20 | 6/6 | none beyond the constant slot map |
| epins | 9 | k=2 | 17 | 26/26 | none, every input free |
| eth_rx | 43 | k=4 (real decoder, base 12); decoder cut under its proven contract (base 16) | 48 | 43/44, 1 equivalent | RXD samples, grants and host writes free; one host register write per clock (link decode); memory = one symbolic word |
| feed | 19 | k=3 | 20 | 27/28, 1 equivalent | inputs free; memory = one symbolic word returned the clock after its grant (ARCH 2.3, not proven here) |
| fifo | 8 (7 + 1 helper) | k=2, W = 8 and 9 | 10 | 14/14 | flush in step 0 only |
| lfsr | 5 | k=2 | 6 | 11/11 | none, every input free |
| link | 23 (18 + 5 helpers) | k=2 (+ bmc 16 on receiver-cut tasks) | 34 | 44/44 | host bit stream free: holds for any host behaviour |
| mem | 1 | PDR (unbounded), flop and SRAM builds | 2 | 9/10, 1 equivalent | none; SRAM build uses the PDK behavioural model of the macro |
| pins | 10 (9 + 1 helper) | k=4 | 15 | 20/20 | none, every input free |
| seq | 56 (47 + 9 helpers) | k=1 (decoder vs isa.yaml), 2, 3, 7 (fetch latency) | 83 | 47/49, 2 equivalent | arbiter behaviour (proven in arb); host rules discharged by link proofs |
| shift | 7 | k=2 | 8 | 21/21 | none, every input free |
| sig | 6 | k=2 | 6 | 10/10 | none, every input free |
| timer | 12 (11 + 1 helper) | k=2 | 16 | 20/20 | none, every input free |
| top | 7 (6 + 1 helper) | k=4 from an arbitrary state; whole-chip idle bmc 40 | 8 | 11/11 | none (other blocks cut to free outputs) |
| Total | 232 | | 329 | 327/332, 5 equivalent | |

- What the top-level proof gives: from any state, reset reaches the reset values with no X, and no pad drives until the host enables it (a_rst, a_safe).
- The link proofs show the D107 host obligations of the sequencer hold for *any* host, so no host rule is needed for them.
- `jspe_alu` is proven against ISA 8.4–8.9 and `jspe_mem` against ARCH 2.3 in both builds (the SRAM build through the PDK behavioural model).
- Not covered formally: protocols, except the program below.

### One program proven: uart_tx.s

[uart_tx.s](spec/programs/uart_tx.s) is proven on the assembled engine (`jspe_engine`, RTL unchanged), at 8N1 and 11 clocks per bit, 4.545 Mbaud at 50 MHz (D641). [Job](../formal/uart_tx.sby), [properties](../formal/fv_uart_tx.v).

- Shown: for every byte and every moment it arrives, the pin carries one start bit 0, the 8 data bits from the lowest up and one stop bit 1, each exactly 11 clocks long.
- Also shown: no byte is lost, repeated or sent without need. A byte that waits when the stop bit begins follows with no gap. On an idle line a waiting byte starts within 21 clocks.
- No limit in time: the first half of the proof goes from reset to RUN, the second is an induction over all later clocks.
- Free: the byte, the host's timing, which memory slots the engine owns (at least one) and their phase, registers without a reset, all pads and flags.
- Assumed: the 8 program words and the 7 init words as the assembler writes them ([formal_prog.py](../scripts/formal_prog.py), compared in `make check`); init words 3 clocks apart; no stop, step or clear after RUN; FIFO and arbiter as proven in their own blocks; the RX FIFO does not overflow.
- Not shown: other bit times, parity, two stop bits, CTS, other programs, the way from the engine to the pad.
- One program: 15 properties, 15 covers; 26 planted errors, 25 caught, 1 equivalent. 9 of them change a word of the program, the others the RTL. These numbers are not in the table above.

## 4. Timing, physical and power sign-off

The flow is the Tiny Tapeout action `ttihp27a` with LibreLane 3.1.0 and the IHP SG13 PDK. The numbers are those of the final runs:

| Check | Result | Run |
|---|---|---|
| Layout | precheck passes | [gds run 52278803811](https://github.com/NotCleo/JS-PE/actions/runs/52278803811) |
| Gate level, netlist of that layout | 217/217 tests, 3 random seeds | [full run 53146843151](https://github.com/NotCleo/JS-PE/actions/runs/53146843151) |
| Delays of the fast corner | 10/10 tests, 0 violations | [sdf run 52761953508](https://github.com/NotCleo/JS-PE/actions/runs/52761953508) |
| Delays of the slow corner | 10/10 tests, 0 violations | [sdf run 52238810741](https://github.com/NotCleo/JS-PE/actions/runs/52238810741) |
| Netlist against RTL | 2 691 + 18 functions equal, 20/20 mutants caught | [neteq run 52238815277](https://github.com/NotCleo/JS-PE/actions/runs/52238815277) |
| Power, typical corner | 10.78 / 11.32 / 8.76 mW | [power run 52238820059](https://github.com/NotCleo/JS-PE/actions/runs/52238820059) |

| Check | Result | Source |
|---|---|---|
| Setup worst slack, slow / typ / fast | 2.061 / 6.195 / 6.046 ns, TNS 0 | run metrics (`final/metrics.json`) |
| Hold worst slack, slow / typ / fast | 0.601 / 0.283 / 0.102 ns, TNS 0 | same |
| Max slew / max cap | 0 / 0 at every corner | same (VERIF_PLAN 9 asks for zero) |
| DRC (route, KLayout), LVS, antenna | 0, 0, 0 | same |
| TT precheck | pass | same |
| Placed area | 497 060 µm² incl. the 45 309 µm² macro = 41.1 % of core (limit 60 %); standard cells alone 38.8 % | same; D051 |
| Tiles, core | 8x4 tiles, core 1 208 170 µm² | [info.yaml](../info.yaml) |
| Standard cells | 33 473, of them 2 573 flip-flops, 8 096 timing-repair and 3 206 hold buffers | same |
| Power (typ) | 10.86 mW (internal 8.95, switching 1.86, leakage 0.05) | same |
| IR drop | PSM, fed at Tiny Tapeout's straps: 0.805 mV VPWR, 0.595 mV VGND (limit 5 % = 60 mV); fed at one edge only: 5.909 mV | [power](17_power.md#ir-drop-verif_plan-9) |
| Fmax estimate | ≈ 55.7 MHz, an estimate from the slack (slow corner, 17.94 ns = 20 − 2.061); an earlier layout run with a 55.6 MHz target failed setup | derived; [flow_sweep](spec/flow_sweep.md) |
| Rated clock | 50 MHz: 2.061 ns slow setup slack (48 MHz stays the TT host demo default; 10BASE-T runs at 40 MHz) | derived, D370 (supersedes the D369 rating) |

The flip-flop memory build and earlier layout runs: [notes on layout runs](25_misc.md#layout-runs-before-the-final-one).

## 5. Protocol coverage

- Test IDs refer to VERIF_PLAN 7–8. I = ISS (pytest), R = RTL lockstep (cocotb), G = gate level. "Model" = the independent checker used.
- Rates and timing claims per protocol are in [protocols](07_protocols.md). Silicon: no chip exists yet, and no hardware result is claimed.

| Protocol | ISS tests | Bound sweep T5/T6 | RTL lockstep | Model | GL | Formal | Silicon |
|---|---|---|---|---|---|---|---|
| UART TX/RX | [test_uart.py](../sw/tests/test_uart.py) (10) + variants | yes | [test/test_uart.py](../test/test_uart.py) (10): rates, formats, duplex, long streams, RX errors, overflow, reload while streaming, mid-run reset | UART sender/receiver (edge times, drift, framing, parity, break) | 10/10 | blocks only | none |
| SPI controller | [test_spi.py](../sw/tests/test_spi.py) (12, shared) | yes | [test/test_spi.py](../test/test_spi.py): SC1–SC4 | SPI target model (setup/hold, CS timing) | pass | blocks only | none |
| SPI target | same | yes | ST1–ST5, CS-high minimum, two engines | SPI controller model | pass | blocks only | none |
| I2C controller | [test_i2c.py](../sw/tests/test_i2c.py) (13, shared) + [test_sweep.py](../sw/tests/test_sweep.py) | yes | [test/test_i2c.py](../test/test_i2c.py): IC1–IC4, IC6 (100 kHz, 400 kHz, Fm+, stretching) | UM10204 bus checker + target model | pass | blocks only | none |
| I2C target | same | yes | IT1–IT5, IT7, IT8; controller + target on one bus | UM10204 bus checker + controller model | pass | blocks only | none |
| WS2812 (not designed in) | [test_notdesigned.py](../sw/tests/test_notdesigned.py) | yes | [test/test_ws2812.py](../test/test_ws2812.py): W1 256-LED stream, W2 host pauses | WS2812 pulse classifier | 2/2 | blocks only | none |
| Manchester (not designed in) | same | yes | [test/test_manchester.py](../test/test_manchester.py): M1–M4 TX, RX, errors, loop-back | Manchester encoder/decoder (offset, jitter) | 4/4 | blocks only | none |
| CAN 2.0A (not designed in) | [test_can.py](../sw/tests/test_can.py) (14) | yes | [test/test_can.py](../test/test_can.py): C1–C4 chip TX, chip RX, arbitration, errors | independent CAN node model | 4/4 | blocks only | none |
| CAN 2.0A/B, listen-only, FD monitor (can2b.s, after the freeze) | [test_can2b.py](../sw/tests/test_can2b.py) + [test_sweep.py](../sw/tests/test_sweep.py) | yes | [test/test_can_family.py](../test/test_can_family.py): CAN-F1..F9 (node variants, FD monitor, beside UART, 1 Mbit/s) | ISO 11898-1 node model and FD frame builder (not checked against the standard text) | pass | blocks only | none |
| UART, SPI, I2C options (LIN, DMX, Modbus, IrDA, Microwire, dual SPI, PEC, two controllers, ...) | [test_uart_family.py](../sw/tests/test_uart_family.py), [test_spi_family.py](../sw/tests/test_spi_family.py), [test_i2c_family.py](../sw/tests/test_i2c_family.py) | yes | [test/test_uart_family.py](../test/test_uart_family.py), [test/test_spi_family.py](../test/test_spi_family.py), [test/test_i2c_family.py](../test/test_i2c_family.py) | bus models per option | pass | blocks only | none |
| USB 2.0 low speed (device, host, sniffer) | [test_usb.py](../sw/tests/test_usb.py), [test_usb_enum.py](../sw/tests/test_usb_enum.py), [test_usb_hc.py](../sw/tests/test_usb_hc.py), [test_usb_sniff.py](../sw/tests/test_usb_sniff.py) | yes | [test/test_usb_ls.py](../test/test_usb_ls.py), [test/test_usb_family.py](../test/test_usb_family.py) | USB line model; Linux enumeration over USB/IP ([section 15](#15-interoperability-with-outside-software)) | pass | blocks only | none |
| 10BASE-T Ethernet, MDIO, MII | [test_eth.py](../sw/tests/test_eth.py), [test_eth_tx.py](../sw/tests/test_eth_tx.py), [test_eth_rx_iss.py](../sw/tests/test_eth_rx_iss.py), [test_eth_arp.py](../sw/tests/test_eth_arp.py) | yes | [test/test_eth.py](../test/test_eth.py), [test/test_eth_rx.py](../test/test_eth_rx.py), [test/test_f12.py](../test/test_f12.py) | Manchester, MDIO and MII models; Linux ARP over a TAP device | pass | eth_rx: 43 properties; others blocks only | none: no PHY, no cable |
| JTAG and SWD (probe and target) | [test_jtag.py](../sw/tests/test_jtag.py), [test_swd.py](../sw/tests/test_swd.py) | yes | [test/test_debug.py](../test/test_debug.py) | TAP and SWD models; OpenOCD drives the targets ([section 15](#15-interoperability-with-outside-software)) | pass | blocks only | none |
| PS/2 | [test_ps2.py](../sw/tests/test_ps2.py) | yes | [test/test_ps2.py](../test/test_ps2.py) | PS/2 device and host model | pass | blocks only | none |
| Bridges (no host in the data path) | [test_bridge.py](../sw/tests/test_bridge.py) | yes | [test/test_bridge.py](../test/test_bridge.py) | bus models on both sides | pass | blocks only | none |
| Bus monitors (SPI, I2C, UART) | [test_spi_mon.py](../sw/tests/test_spi_mon.py), [test_i2c_mon.py](../sw/tests/test_i2c_mon.py), [test_uart_mon.py](../sw/tests/test_uart_mon.py), [test_mon1.py](../sw/tests/test_mon1.py) | yes | [test/test_monitor.py](../test/test_monitor.py) (SPI only) | traffic between two models; `uio_oe` stays 0 | pass | safe-pad property (top) | none |
| Measurement and fault injection | [test_measure.py](../sw/tests/test_measure.py), [test_faults.py](../sw/tests/test_faults.py) | yes | [test/test_measure.py](../test/test_measure.py), [test/test_fault.py](../test/test_fault.py) (frequency meter, UART faults) | signal generators and bus models | pass | blocks only | none |
| Sensor, LED, audio, motor and other wires (1-Wire, DShot, IR, I2S, SD, SpaceWire, ...) | [test_extras_wire.py](../sw/tests/test_extras_wire.py), [test_extras_pulse.py](../sw/tests/test_extras_pulse.py), [test_f11_sd.py](../sw/tests/test_f11_sd.py), [test_f12_spw.py](../sw/tests/test_f12_spw.py) and the other `test_extras_*` / `test_f1*` | yes | [test/test_extras.py](../test/test_extras.py), [test/test_f11.py](../test/test_f11.py), [test/test_f12.py](../test/test_f12.py) | one model per protocol | pass | blocks only | none |
| Flexibility trial: TDM, EM4100, Qi, SEGA Maple (PASS), LPC (FAIL: sigrok decoder limit) | [test_trial_tdm.py](../sw/tests/test_trial_tdm.py), [test_trial_em4100.py](../sw/tests/test_trial_em4100.py), [test_trial_qi.py](../sw/tests/test_trial_qi.py), [test_trial_maple.py](../sw/tests/test_trial_maple.py), [test_trial_lpc.py](../sw/tests/test_trial_lpc.py) | no | [test_trial_tdm.py](../test/test_trial_tdm.py), [test_trial_em4100.py](../test/test_trial_em4100.py), [test_trial_qi.py](../test/test_trial_qi.py), [test_trial_maple.py](../test/test_trial_maple.py), [test_trial_lpc.py](../test/test_trial_lpc.py): 3 tests each | one partner model per protocol; sigrok on the RTL pads for all but LPC ([flexibility trial](06_flexibility_trial.md)) | 15/15 | blocks only | none |
| Host link, system | [test_hostlink.py](../sw/tests/test_hostlink.py) (9) | - | [test/test.py](../test/test.py) (9): reset/SYNC, load/read-back, link rates, errors, random full chip | host-link model | 9/9 | link: 23 properties | none |
| PIO host link (B = 4, host side, emulated) | [test_pio_link.py](../sw/tests/test_pio_link.py) (11): host/jspe.py on a PIO model + ISS | - | [test/test.py](../test/test.py) `test_pio_link_b4`: load/read-back, H_RDY hold, echo | PIO model checked against pico-examples UART programs and rp2040-pio-emulator, cycle for cycle (scripts below) | pass | - | not run on hardware |

## 6. How to rerun

Run from the repository root with `.venv` active (README.md); `make help` lists every target.

| Claim | Command |
|---|---|
| lint clean | `make lint` |
| ISS/toolchain tests | `make swtest` (`make swtest-all` includes the slow ones, > 20 s each) |
| block tests | `make unit-all` (CI), or one: `make unit B=jspe_arb` (… `jspe_engine`, `jspe_eth_rx`, `jspe_feed`, `jspe_fifo`, `jspe_lfsr`, `jspe_link`, `jspe_pins`, `jspe_sig`) |
| 217 system tests | `make test` (the 3 RND2 ones with one seed each; more seeds: `make rnd-rtl`) |
| formal | `make formal B=<block>` (alu, arb, epins, eth_rx, feed, fifo, lfsr, link, mem, pins, seq, shift, sig, timer, top) |
| mutation | `make mutate B=<block>` |
| gate level | `make gl-fetch RUN=52278803811`, then `GL_ALL=1 make gl-all` (`GL_ALL=1`: also the D274 CI skips; flop fallback: `RUN=44625407065`, `MEM=flop`) |
| random regression | `make rnd N=200` (ISS), `make rnd-rtl N=20` (RTL) |
| coverage | `make cov` (Verilator; per-module points in build/cov/summary.txt) |
| area | `make area LIB=<sg13g2 typ liberty>` |
| PIO model vs references (not CI) | `.venv/bin/python scripts/pio_check_pico.py`; `python3 -m venv build/pioemu-venv && build/pioemu-venv/bin/pip install rp2040-pio-emulator==0.88.0 && build/pioemu-venv/bin/python scripts/pio_check_xemu.py` |

## 7. Known gaps

From VERIF_PLAN 13 and the test reports (updated 2026-12-16):

| Gap | Effect |
|---|---|
| No measurement on the chip | every chip rate and timing figure is from ISS, RTL or gate-level simulation; `host/` has never run on an RP2350 |
| The FPGA prototype is recorded in parts | D12 ends after its recording does, and of the 442 rounds of the hot swap only the results are kept. They are about 12 s of activity in 60 s. D10 reads only the ID of the Ethernet chip ([results](../fpga/README.md#results-on-the-board)) |
| RTL code coverage below 100 % | measured (2026-12-16): line 186/188 (98.9 %), expression 1 247/1 261, toggle 10 936/11 470; the 2 unhit lines are unreachable defaults of the link state machines, the rest are expression terms (link, top, Ethernet RX, one FIFO term) and toggles of upper pad and counter bits |
| Plan cases: H3, H6 and MON1 now run at RTL ([test_rows.py](../test/test_rows.py), [long_echo_rtl.py](../test/long_echo_rtl.py)) | H6: 102 400 bytes at 16, 8 and 4 clocks per bit all came back, at the full link rate; it runs in Verilator without the simulator beside it (`make long-echo`, about 16 min, weekly in `full`); RND1 (random programs) runs 200 seeds weekly (`full`), 2 on a push; RND2 (random protocol traffic) runs in `full`, at RTL for UART / SPI / I2C only, and there with one seed each on a push |
| No block tests for `jspe_mem`, `jspe_alu`/`timer`/`shift`/`epins`/`seq` or the Ethernet helpers `jspe_eth_crc`/`dpll`/`smp` | covered through engine lockstep, the `eth_rx` block tests and the system tests; formal covers all of them except the three Ethernet helpers on their own (they are inside the `eth_rx` proof) |
| Ethernet is simulation only | no PHY, no cable, no auto-negotiation arbitration on the chip; receive needs a 40 MHz clock |
| IR drop is static and covers the tile only | average current with default activity, no di/dt; the power gate, the chip's grid and the pads are not included |
| Metastability simulated only as input edges one clock late | no failure rate of the synchronizer; [section 22](#22-input-edges-one-clock-late) |
| ISS and RTL share one reading of the spec | countered by a second model from the documents ([section 20](#20-independent-reference-model)), bus models, formal, reviewer passes |

## 8. Gate-level run

- Final netlist: 217 pass, 0 fail, 0 skipped, from a random power-up state ([full run 53146843151](https://github.com/NotCleo/JS-PE/actions/runs/53146843151), on the netlist of [gds run 52278803811](https://github.com/NotCleo/JS-PE/actions/runs/52278803811)). These are the same tests as at RTL ([test run 53067000979](https://github.com/NotCleo/JS-PE/actions/runs/53067000979)).
- Earlier gate-level runs: [notes](25_misc.md#gate-level-runs).

The full run takes every test on that netlist from two kinds of power-up:

| power-up | result |
|---|---|
| random, `GL_RAND=1` (default, D441), seeds 1, 2, 3 | 217 pass, 0 fail on each seed |
| X, `GL_RAND=0` | 214 pass, 3 fail |

The 3 failures come from the X values of the cell models, not from the design (D439, D441, proven in D642):

- `test_eth_r3_mii_tx` and `test_z6_arp_udp_mii` differ at `uio_out[3]`, `test_ctrl_tgt_two_engines` at `uio_oe[1]`.
- The flip-flop models and the SRAM read register start at X. Silicon powers up at 0 or 1.
- The mapped multiplexer logic keeps such an X even after a defined write.
- The weekly run repeats the X job and reports it, but does not fail on it.

### Do the three pads depend on the unknown bits?

No. `make x-sat` runs the three tests from X, records inputs and pads, and decides it on the netlist (D642, [x_sat.py](../scripts/x_sat.py), [neteq run 52774632683](https://github.com/NotCleo/JS-PE/actions/runs/52774632683)).

| Test | Pads that read X | Recorded clock | Result |
|---|---|---|---|
| `test_eth_r3_mii_tx` | `uio_out[3]` | 64 160 | always 0, as the simulator expects |
| `test_z6_arp_udp_mii` | `uio_out[3]` | 64 160 | always 0, as the simulator expects |
| `test_ctrl_tgt_two_engines` | `uio_oe[2]`, `uio_oe[1]` | 70 112 | always 0, as the simulator expects |

- Method: every register and every SRAM bit is unknown at power-up. The recorded inputs then run through the gates of the netlist, clock by clock. Where the cell models would keep an X, all values of the unknown bits behind it are tried; if they agree, the bit is known from there on.
- So the result holds for every power-up state, with the inputs of these three tests.
- Few register inputs need such a decision: 2 different ones up to the three failures, 9 in a whole run of an MII test. A SAT solver confirms each of them.
- All pads are known from the second recorded clock on, up to the failing clock. With the inputs of the passing runs (random power-up) the same holds to the end of the three tests.
- The shorter question is not enough: with the registers of one clock earlier and their X bits free, the pads can differ (1 or 2 unknown bits reach them). The models had lost the value many clocks before.
- The check can fail: with `ui_in` unknown for 50 clocks, it finds pads that differ.
- Not covered: the other 190 tests (they pass from X), other inputs, the inside of the SRAM macro (its PDK model is used).

## 9. What this does not prove

| Not proven | Why | What reduces the risk |
|---|---|---|
| That the spec was read correctly | The ISS and the RTL follow the same reading. If it is wrong, both are wrong in the same way and the lockstep stays green. | a second model written from the documents only ([section 20](#20-independent-reference-model)), bus models that share no code with the ISS, formal properties written from the spec, and OpenOCD and Linux as partners ([section 15](#15-interoperability-with-outside-software)) |
| The behaviour of a manufactured chip | Every result is simulation, formal proof, layout sign-off or function in an FPGA. | gate-level simulation of the final netlist, DRC, LVS, the Tiny Tapeout precheck |
| Anything analog | Pads, supply noise, crosstalk and cable effects are not simulated; metastability only as [edges one clock late](#22-input-edges-one-clock-late). The IR drop is a static analysis. | 2-flop synchronizers on every input, optional input filters |
| Ethernet and USB on a real link | Both ran in simulation only. There was no PHY, transformer or cable, and Linux attached to the USB device on the ISS, not on the RTL. | Linux ARP against the RTL; edge displacement tests on the receiver |
| Measured timing margins | Timing is signed off by static analysis (STA) with library models at three corners. Simulation with layout delays covers only the paths the tests toggle, at the slow and the fast corner ([section 13](#13-gate-level-with-real-delays-sdf)). | 2.061 ns setup slack in the slow corner at 50 MHz |

The formal proofs cover the hardware blocks and one program, `uart_tx.s` for 8N1 at 11 clocks per bit ([section 3](#one-program-proven-uart_txs)). No other protocol program is proven. More limits, with reasons: [12_limits.md](12_limits.md).

## 10. Coverage

- Numbers only; as of `b3cea74` (2026-12-16, `src/` = tag rtl-freeze).
- Formal covers: [formal/RESULTS.md](../formal/RESULTS.md).
- `make cov`: Verilator 5.055 coverage of the 167 system tests and the 65 block tests, 232/232 passing, without the 3 RND2 tests.
- A point counts once over the four engine instances.
- Protocols: the DONE rows of the protocol tables and their tests, in [spec/protocol_tests.yaml](spec/protocol_tests.yaml).
- Random programs: `make rnd` and `make rnd-rtl` (D283), all 87 generators, [full run 53146843151](https://github.com/NotCleo/JS-PE/actions/runs/53146843151).
- Checked by `scripts/doc_lint.py` (D284).

### 10.1 Blocks: cover points

| Block | Formal covers reached | Line | Branch | Expression | Toggle |
|---|---|---|---|---|---|
| jspe_alu | 36 | 27/27 | 76/76 | 68/68 | 852/852 |
| jspe_arb | 20 | 1/1 | 2/2 | 14/14 | 372/372 |
| jspe_engine | - | 0/0 | 8/8 | 37/37 | 852/852 |
| jspe_epins | 17 | 9/9 | 16/16 | 41/41 | 347/362 |
| jspe_eth_crc | - | 2/2 | 2/2 | 0/0 | 136/136 |
| jspe_eth_dpll | - | 8/8 | 7/8 | 28/29 | 284/284 |
| jspe_eth_rx | 48 | 12/12 | 73/74 | 150/152 | 887/988 |
| jspe_eth_smp | - | 2/2 | 0/0 | 0/0 | 10/10 |
| jspe_feed | 20 | 7/7 | 14/14 | 33/33 | 250/250 |
| jspe_fifo | 10 | 7/7 | 10/10 | 24/25 | 146/146 |
| jspe_lfsr | 6 | 3/3 | 6/6 | 24/24 | 578/578 |
| jspe_link | 34 | 49/51 | 162/162 | 225/232 | 1510/1644 |
| jspe_mem | 2 | 0/0 | 0/0 | 0/0 | 88/88 |
| jspe_pins | 15 | 7/7 | 10/10 | 28/28 | 760/760 |
| jspe_seq | 83 | 38/38 | 90/90 | 380/380 | 982/984 |
| jspe_shift | 8 | 2/2 | 64/64 | 124/124 | 535/536 |
| jspe_sig | 6 | 4/4 | 0/0 | 2/2 | 214/214 |
| jspe_timer | 16 | 7/7 | 18/18 | 54/54 | 364/364 |
| tt_um_notcleo_jspe | 8 | 1/1 | 10/10 | 15/18 | 1769/2050 |
| Total | 329 | 186/188 | 568/570 | 1247/1261 | 10936/11470 |

### 10.2 Protocol modes: DONE rows of the protocol tables

| Section | DONE rows | With an ISS test | RTL test, every DONE item | RTL test, some items | No RTL test |
|---|---|---|---|---|---|
| 1. UART | 20 | 20 | 15 | 5 | 0 |
| 2. SPI | 14 | 14 | 11 | 3 | 0 |
| 3. I²C | 13 | 13 | 12 | 1 | 0 |
| 4. USB Low Speed | 13 | 13 | 7 | 6 | 0 |
| 5. 10BASE-T Ethernet | 9 | 9 | 5 | 4 | 0 |
| 6. JTAG (IEEE 1149.1) | 7 | 7 | 4 | 3 | 0 |
| 7. SWD (ADIv5/ADIv6) | 8 | 8 | 4 | 4 | 0 |
| 8. PS/2 | 7 | 7 | 5 | 2 | 0 |
| 9. CAN | 10 | 10 | 9 | 1 | 0 |
| Total | 101 | 101 | 72 | 29 | 0 |

### 10.3 Random regression (RND2)

| Level | Programs / tests | Seeds | Runs | Pass | Fail |
|---|---|---|---|---|---|
| ISS, every program | 87 | 200 | 17400 | 17400 | 0 |
| RTL lockstep, UART / SPI / I2C | 3 | 20 | 60 | 60 | 0 |
| Total | 90 | - | 17460 | 17460 | 0 |

### 10.4 Protocol mode rows outside the DONE mapping (P12, 2026-12-09)

Every row of a "Checked against the standard" table in [protocols](07_protocols.md) with a DONE item is mapped to its tests in [spec/protocol_tests.yaml](spec/protocol_tests.yaml) (section 2). The other rows:

| Rows | Test |
|---|---|
| 2, Target response delay (PART: fixed, one register byte, then the table) | `sw/tests/test_spi.py::test_tgt_modes` (spi_tgt.s register byte then table) |
| 3, Spike filter (PART: the filter removes < 40 ns, the spec asks 50 ns) | `sw/tests/test_modes_cover.py` (i2c_tgt.s with `.filter` on SCL and SDA: 1-clk spikes suppressed; the same spikes break the unfiltered build) |
| 3 rows of those tables with no DONE or PART item (PROG, HOST, RTL, NO, VERIFY only) | none: nothing is claimed |

- The work lists in [protocols](07_protocols.md) (families 1 to 12, rows 1.1 to 12.10): 93 DONE/PART rows of the work lists each name a program; every named program is run by a test in `sw/tests` (name search, checked by `scripts/doc_lint.py`).
- A name match shows the program is exercised, not that every option in the row is.
- The five built rows of the trial pool (T.n) are not in the 93: their tests are in [flexibility trial](06_flexibility_trial.md).

### 10.5 Simulator: instruction cases (VERIF_PLAN 10)

- `sw/tests/iss_cover.py` wraps the simulator's `Engine.step` and records which cases the software tests reach. The simulator is unchanged.
- CI adds the four parts of `make swtest` up and fails on an empty bin without a written reason. No bin needs one.
- By hand: `make cover-iss`.

| Group | Bins reached | What one bin is |
|---|---|---|
| instruction | 67/67 | an instruction that ran |
| guard on format | 48/48 | a guard code on a format that has guards |
| guard x instruction x mode | 345/345 | a guard on one guarded instruction; pin instructions by loop mode |
| mode of an unguarded instruction | 25/25 | address modes of `ld` and `st`, registers of `wcfg` and `rcfg` |
| pin action | 37/37 | an action on a logical pin, `shin`, both together, none |
| conditional jump | 52/52 | a condition, taken or not taken |
| next instruction | 22/22 | a row of arch.md 4.2: how the next instruction arrives |
| micro-loop | 9/9 | a row of arch.md 4.4 |
| event | 50/50 | an edge or timer event: seen live, latched, used from the flag, doubled, overrun |
| watcher | 5/5 | a watcher cell aborts or calls; both in one clock |
| undefined word | 11/11 | a hole in the encoding; all 3 416 undefined words trap |
| FIFO | 9/9 | full, empty, and an instruction that meets the limit |
| auto-transfer | 6/6 | push, pull or both, possible or blocked |
| all | 686/686 | |

- A reached bin shows that a case ran, not that its result was checked. `sw/tests/test_cover.py` checks results: a guard changes when an instruction runs and nothing else, what an event during a store leaves behind, every pin action on every pin, every jump against its flag, the FIFO limits.
- Not recorded: a memory grant after more than 3 clk, which only a changed slot map under a running engine gives.

## 11. Mutation

- `make mutate B=<block>` for all 15 blocks, on 28 December 2026: [verify run 52238849266](https://github.com/NotCleo/JS-PE/actions/runs/52238849266).
- Each hand-written RTL mutant of `formal/mutants/<block>.yaml` is planted and the block's prove tasks run; *caught* = a prove task fails with a counterexample.
- No mutant was unproven or ended in a tool error.

332 mutants: 327 caught, 5 survive, all 5 equivalent: they cannot change observable behaviour.

| block | mutants | caught | survivors |
|---|---|---|---|
| alu | 18 | 18 | 0 |
| arb | 6 | 6 | 0 |
| epins | 26 | 26 | 0 |
| eth_rx | 44 | 43 | 1 |
| feed | 28 | 27 | 1 |
| fifo | 14 | 14 | 0 |
| lfsr | 11 | 11 | 0 |
| link | 44 | 44 | 0 |
| mem | 10 | 9 | 1 |
| pins | 20 | 20 | 0 |
| seq | 49 | 47 | 2 |
| shift | 21 | 21 | 0 |
| sig | 10 | 10 | 0 |
| timer | 20 | 20 | 0 |
| top | 11 | 11 | 0 |
| **total** | **332** | **327** | **5** |

### Surviving mutants

| block | mutant | why it cannot be detected |
|---|---|---|
| eth_rx | `take_d_over_r` | the status-write and data-write requests are never both pending (a_rd), so the extra term is redundant |
| feed | `capture_always` | w is read only while have = 1, and have = 1 blocks the extra captures (fl = 0) |
| mem | `s_ren_on` | write-through only changes A_DOUT in the clock after a write, which the ARCH 2.3 contract leaves undefined |
| seq | `m10_ld_succ_late` | an instruction read in flight implies no ld/st in progress (h_fi, proven), so ~mo_v is 1 whenever arr_f is |
| seq | `w02_vec_prio` | wf1 already contains ~wf0 (jspe_seq.v:102), the watcher fires are exclusive, so the target mux order cannot matter |

The [proof of uart_tx.s](#one-program-proven-uart_txs) has its own planted errors, not counted here.

The equivalence reasons are arguments written in the mutant files, not machine proofs.

- Limits: the mutants were chosen by hand for these properties, so the score shows that the proofs can fail for these faults, not that they would catch any fault.
- The memory block uses a simulation model of the SRAM macro. The per-mutant result files are in the run's `formal-results` artifact.

## 12. Netlist equivalence

Decision: D455 in [decisions](22_decisions.md).

- [neteq run 52238815277](https://github.com/NotCleo/JS-PE/actions/runs/52238815277): 2 691 + 18 functions proven, 20 of 20 mutants caught.
- Which layout run the netlist came from: [notes](25_misc.md#counts-and-runs).
- The full proof closes; no part had to be left to simulation.
- The netlist after synthesis, placement, clock tree, hold repair and routing computes the same function as the RTL in every output and every register, with the SRAM macro as a black box.

| Step | Result |
|---|---|
| Register pairing | RTL 2 566, netlist 2 573: 2 557 pairs by name; 16 netlist registers hold the 4 state machines that yosys re-encoded (`u_erx.fs`, `u_link.cur`, `u_link.p_st`, `u_link.rx_st`); 1 RTL register has no partner (below) |
| Clock pins | every register and the macro trace to `clk` through buffers and inverters only, with the same edge as in the RTL; falling edge only in `u_esmp.n1`, `u_esmp.n2` |
| Proof 1: 2 691 functions | equivalent: all outputs, all SRAM inputs, the next state of every register |
| Proof 2: 18 functions | equivalent: one clock of internal reset brings the re-encoded state machines into a matching state from any power-up state |
| Cell functions | 47 combinational cell types and the flop: liberty function (used here) = PDK Verilog model (used by gate-level simulation), every input pattern |
| Can it fail? | 20 netlist mutants (one random gate replaced): 20 fail the proof |

### Method
- [scripts/neteq.py](../scripts/neteq.py), CI [neteq.yaml](../.github/workflows/neteq.yaml), about a minute. Yosys reduces both sides to AND / NOT gates and flops.
- Each side becomes one combinational network: inputs are the pins, the SRAM read data and the register state; outputs are the pins, the SRAM inputs and the next state.
- ABC `cec` compares the two networks.
- Registers pair one to one, so this is an inductive proof with no depth limit: equal state now gives equal outputs now and equal state after the clock.

- Re-encoded state machines: the pairing is the code table of the synthesis log (2-bit state to one-hot, partly also kept in binary).
- It is an assumption on the present state in proof 1, checked there on the next state, and established by reset in proof 2.
- The RTL states that have no code (3 in `u_erx.fs` and `u_link.rx_st`) are proven never entered.
- `u_link.tx_sh[8]` (stop bit of the link transmitter) has no reset and only ever loads 1.
- Synthesis replaced it by the constant 1; proof 1 shows that the value 1 is kept.
- The netlist therefore acts like an RTL that powered up with a 1 there.
- Registers without reset: for any power-up value in the netlist the statement holds for the RTL with the same power-up value.

### What it relies on
- The SRAM macro itself (PDK model, simulated in gate level only); its 91 input bits besides the clock are in the proof.
- Yosys reads the RTL both in synthesis and here: a misreading common to both would not show. The gate-level lockstep simulation (217/217) and the RTL simulation use Icarus instead.
- Layout = netlist is the flow's LVS (0 errors), not this proof. Timing is STA and the SDF simulation.
- Undriven nets and `x` in the RTL read as 0.

## 13. Gate level with real delays (SDF)

Decisions: D454, D640 in [decisions](22_decisions.md).

- [sdf run 52238810741](https://github.com/NotCleo/JS-PE/actions/runs/52238810741): 50 MHz, delays of the corner `nom_slow_1p08V_125C`.
- Which layout run the netlist came from: [notes](25_misc.md#counts-and-runs).
- All 10 tests pass with 0 setup, hold or pulse-width violations and no X after reset.
- Least simulated margins: setup 8.492 ns, hold 0.810 ns.
- Output pins settle within 1.52 ns of the clock edge at the chip's `clk` pin.

### Slow corner

| Test | Covers | Setup margin, ns |
|---|---|---|
| `test_reset_and_sync` | reset, link synchronisation | 9.653 |
| `test_load_readback` | SRAM write and read over the host link | 8.492 |
| `test_run_after_reset_word0_once` | program start after reset | 9.565 |
| `test_u3_u7_duplex` | UART, both directions | 8.492 |
| `test_sc1_ctrl_formats` | SPI controller | 8.492 |
| `test_st1_st2_tgt_modes` | SPI target | 8.492 |
| `test_ctrl_tgt_two_engines` | I2C controller and target on one bus | 8.492 |
| `test_c2_chip_rx` | CAN receive | 8.492 |
| `test_eth_rx_frames`, 25 ns | 10BASE-T receive at its rated 40 MHz clock | 12.135 |
| `test_eth_rx_frames`, 20 ns | the same at 50 MHz, line rate also 5/4 faster | 8.492 |

The least hold margin is 0.810 ns in every run (`u_pins.s1[3]` to `lvl_raw[3]`, flop to flop through one hold buffer). One power-up seed (1).

### Fast corner
The slow corner is the hard case for setup, the fast one for hold: a signal that arrives too early is the failure that a slower clock does not cure. The same 10 runs with the delays of `nom_fast_1p32V_m40C`, from the same layout run (D640).

- [sdf run 52761953508](https://github.com/NotCleo/JS-PE/actions/runs/52761953508): all 10 tests pass, 0 setup, hold or pulse-width violations, no X after reset.
- Least simulated margins: hold 0.350 ns, setup 9.915 ns. STA, over all paths and with its derating, gives a hold slack of 0.102 ns at this corner.
- Where the file gives a shortest and a longest delay, this corner takes the shortest (`-Tmin`) and the fastest output bit of the SRAM. The limits stay the largest ones. For hold, both choices are the hard case.

| Test | Hold margin, ns | Setup margin, ns |
|---|---|---|
| `test_reset_and_sync` | 0.350 | 9.923 |
| `test_load_readback` | 0.350 | 9.923 |
| `test_run_after_reset_word0_once` | 0.350 | 9.923 |
| `test_u3_u7_duplex` | 0.350 | 9.915 |
| `test_sc1_ctrl_formats` | 0.350 | 9.915 |
| `test_st1_st2_tgt_modes` | 0.350 | 9.915 |
| `test_ctrl_tgt_two_engines` | 0.350 | 9.915 |
| `test_c2_chip_rx` | 0.350 | 9.915 |
| `test_eth_rx_frames`, 25 ns | 0.350 | 12.415 |
| `test_eth_rx_frames`, 20 ns | 0.350 | 9.915 |

### What Icarus does with the SDF
Found with directed cases of known delay ([test/sdf_cases.v](../test/sdf_cases.v), first step of every job).

| SDF content | Icarus | In this set-up |
|---|---|---|
| INTERCONNECT (wire delay) | applied, with `-ginterconnect` | 46 881 wires; 22 487 of 0.000 ns left out for speed |
| IOPATH, rise and fall, max column (`-Tmax`; fast corner: min column, `-Tmin`) | applied | every logic cell and flop |
| COND IOPATH | applied, but an unconditional IOPATH after it overwrites it | the unconditional entries are moved first |
| IOPATH to one bit of a bus (SRAM `A_DOUT[n]`) | syntax error, rest of the file lost | one entry for the bus with the slowest bit (fast corner: the fastest) |
| TIMINGCHECK (setup, hold, width) | **ignored** | separate checkers with the limits of the same SDF: 2 617 setup / hold pairs, 2 574 pulse widths ([test/sdf_check.v](../test/sdf_check.v)) |
| recovery, removal | ignored | none needed: reset is synchronous, every RESET_B pin is tied high |

### What it checks
- Function at the annotated delays: in the seven protocol runs every output pin is compared with the instruction-set model at every falling clock edge; the first three tests check the replies on the host link.
- Setup, hold and clock pulse width of every register and of the SRAM, on every edge these tests produce. The clock starts after 40 ns, when the logic has settled, so every check counts from the first edge.
- Power-up: registers and SRAM start from seeded random 0/1 (D441), and the job fails if any register captures X after 150 ns (reset is released at 180 ns or later).
- Inputs change 4 ns after the clock edge, the `set_input_delay` of the SDC.

### What it does not check
- A violation is reported and fails the job; it does not corrupt the register.
- Only paths that these tests toggle. STA covers all paths, so it stays the timing sign-off (setup +2.061 ns at this corner).
- Simulated margins are larger, partly because STA adds 0.25 ns clock uncertainty and 5 % derating that the SDF does not hold (about 1 ns together), otherwise because the tests do not toggle the critical path.
- A pulse shorter than a gate or wire delay disappears (inertial delays), so glitches are not fully shown.
- Negative setup and hold limits count as 0 (stricter than the library).
- The SRAM is the PDK behavioural model with one delay for all output bits. No pads, no board, no metastability, no typical corner.

### Two test bench errors found on the way

- The bench changed `rst_n` on the clock edge itself, so the chip ran one clock ahead of the model. The bench now applies the input delay of the SDC.
- The clock started before the delayed logic had settled, so the first edge loaded X into registers. The bench now holds the clock for 40 ns.
- Neither was a timing violation, and `src/` did not change. The numbers: [notes on the SDF runs](25_misc.md#sdf-runs).

## 14. sigrok cross-check

<!-- sigrok:begin -->

Decoder: sigrok-cli 0.7.2; method: [sigrok_check.md](spec/sigrok_check.md); to decode again: `make sigrok`. A case is one decode of one line of one test, compared item by item with the data that test asserts.

373 cases, 361 pass, 12 fail.

| family | decoder | cases | pass | fail | tests | notes |
|---|---|---|---|---|---|---|
| 1-Wire | onewire_link | 1 | 1 | 0 | x1_onewire |  |
| 1-Wire | onewire_link + onewire_network | 1 | 1 | 0 | x16_onewire_no_presence_and_search |  |
| APA102 | spi | 1 | 1 | 0 | x5_apa102 |  |
| CAN | can | 15 | 14 | 1 | c1_chip_tx, c2_chip_rx, c3_arbitration, c4_errors, f10_node_delay_second_ack_late_byte, f11_node_transceiver_pins, f1_node, f2_node_sjw_triple, f3_node_sjw, f4_listen_fd, f5_node_default_map_with_uart, f6_listen_default_map_with_uart, f7_node_1mbit, f8_listen_1mbit, f9_node_triple | 1: see F7 |
| CAN + UART | uart | 2 | 2 | 0 | f5_node_default_map_with_uart |  |
| DALI | dali | 1 | 1 | 0 | x10_dali |  |
| DHT22 | am230x | 1 | 1 | 0 | x2_dht22 |  |
| DMX512 | dmx512 | 2 | 0 | 2 | uart_uf1_dmx | 2: see F1 |
| DMX512 | uart | 2 | 2 | 0 | uart_uf1_dmx |  |
| EM4100 | em4100 | 2 | 2 | 0 | em4100_reader, em4100_tag_to_reader |  |
| HDMI-CEC | cec | 1 | 1 | 0 | x11_cec |  |
| I2C | i2c | 37 | 37 | 0 | ctrl_tgt_two_engines, i2c_if12_two_ten_bit_targets, i2c_if1_ten_bit_general_call_start_byte, i2c_if2_two_controllers, i2c_if3_stuck_bus_and_timeout, i2c_if4_bus_recovery, i2c_if8_register_map, ic1_ic3_ctrl, ic2_ctrl_100k, ic4_ctrl_stretch, ic6_ctrl_fmplus, it1_tgt_address, it2_it3_tgt_rw, it5_tgt_stretch, it7_tgt_fm_min, it8_tgt_ack_setup |  |
| I2C EEPROM 24xx | i2c + eeprom24xx | 1 | 1 | 0 | i2c_if7_eeprom |  |
| I2S | i2s | 2 | 2 | 0 | x15_i2s_duplex |  |
| IR NEC | ir_nec | 1 | 1 | 0 | x19_ir_rx_nec_rc5_rc6 |  |
| IR RC5 | ir_rc5 | 1 | 1 | 0 | x19_ir_rx_nec_rc5_rc6 |  |
| IR RC6 | ir_rc6 | 1 | 1 | 0 | x19_ir_rx_nec_rc5_rc6 |  |
| ISO 7816 | uart | 3 | 2 | 1 | uart_uf5_iso7816_lin | 1: see F3 |
| JTAG | jtag | 1 | 0 | 1 | dbg_r1_jtag_ctrl_to_tap | 1: see F8 |
| LIN | uart + lin | 1 | 1 | 0 | uart_uf11_lin_roles |  |
| LPC | lpc | 2 | 0 | 2 | lpc_error_and_no_device, lpc_write_and_read | 1: see F10; 1: see F11 |
| MAX7219 | spi | 1 | 1 | 0 | y10_max7219 |  |
| MAX7219 | spi + max7219 | 1 | 1 | 0 | y10_max7219 |  |
| MDIO | mdio | 1 | 1 | 0 | eth_r1_mdio_ctrl_to_phy |  |
| MIDI | uart + midi | 1 | 1 | 0 | uart_uf10_midi |  |
| Maple bus | maple_bus | 2 | 2 | 0 | maple_device_info, maple_errors |  |
| Microwire 93C46 | microwire + eeprom93xx | 1 | 1 | 0 | sf2_microwire_both_ends |  |
| Modbus RTU | uart | 1 | 1 | 0 | uart_uf2_modbus |  |
| Modbus RTU | uart + modbus | 2 | 1 | 1 | uart_uf2_modbus | 1: see F2 |
| PS/2 | ps2 | 9 | 8 | 1 | ps2_r1_host_to_device | 1: see F9 |
| PWM | pwm | 1 | 1 | 0 | x7_pwm_meter_ppm |  |
| Profibus-DP (UART) | uart | 2 | 2 | 0 | y13_profibus |  |
| Qi | qi | 2 | 2 | 0 | qi_receiver, qi_sender_to_receiver |  |
| Quad SPI flash read | spi | 5 | 5 | 0 | z5_qspi_flash |  |
| Quadrature | graycode | 1 | 1 | 0 | x8_quadrature |  |
| S.BUS (UART) | uart | 1 | 1 | 0 | z3_sbus |  |
| S/PDIF | spdif | 1 | 1 | 0 | y8_spdif |  |
| S/PDIF receive | spdif | 1 | 1 | 0 | z11_spdif_rx |  |
| SD card (SPI) | spi + sdcard_spi | 1 | 1 | 0 | y17_sd |  |
| SDI-12 | uart | 2 | 2 | 0 | uart_uf9_sdi12_build |  |
| SK6812 | rgb_led_ws281x | 1 | 0 | 1 | x4_sk6812 | 1: see F5 |
| SMBus | i2c | 5 | 5 | 0 | i2c_if10_pec_target_abandoned_and_late, i2c_if11_smbt_stuck_bus, i2c_if5_pec_controller, i2c_if6_pec_target, i2c_if9_late_host_keeps_events |  |
| SPI | spi | 182 | 182 | 0 | ctrl_tgt_two_engines, sc1_ctrl_formats, sc2_cs_timing, sc4_host_late, sf1_3wire_controller, sf1_3wire_target, sf4_multi_cs, sf5_daisy_chain_device, sf6_wide_words, sf7_active_high_cs_both_ends, st1_st2_tgt_modes, st2_cs_high_min, st3_cs_abort, st4_st5_shared_bus |  |
| SPI flash | spi + spiflash | 1 | 1 | 0 | sf9_flash_with_controller |  |
| SWD | swd | 1 | 1 | 0 | dbg_r2_swd_host_to_dp |  |
| Servo PWM | pwm | 1 | 1 | 0 | x21_servo |  |
| Step / direction | stepper_motor | 1 | 1 | 0 | y12_stepdir |  |
| TDM audio | tdm_audio | 2 | 2 | 0 | tdm_receiver, tdm_transmitter_to_receiver |  |
| UART | uart | 48 | 47 | 1 | u1_u4_rates, u2_u5_formats, u3_u7_duplex, u4_long, uart_uf3_half_duplex_multidrop, uart_uf6_cts_rts, uart_uf7_gap_idle_majority, uart_uf8_mark_space | 1: see F4 |
| UPDI (UART) | uart | 1 | 1 | 0 | y14_updi |  |
| USB low speed | usb_signalling + usb_packet | 11 | 11 | 0 | f1_device_all_options, f2_device_reset_only, f3_sniffer, f4_host, f5_device_power_crc16_keys, f6_device_crc5_only, u1_control_read |  |
| WS2812 | rgb_led_ws281x | 3 | 2 | 1 | w1_stream, w2_pauses | 1: see F6 |
| Wiegand | wiegand | 1 | 1 | 0 | x14_wiegand |  |

### Failures and their root causes

- F1 (decoder limit), `test_uart_family.test_uart_uf1_dmx`: `dmx512` loses sync when a slot follows the two stop bits with no mark time (allowed by DMX512-A; the program sends none). It does the same on an ideal generated waveform, and decodes it once 1 sample of mark is added. The slot bytes of the same packets pass with `uart`.
- F2 (decoder limit), `test_uart_family.test_uart_uf2_modbus`: the third response has a 25-bit gap inside the frame, which the receiver must reject (t1.5); `modbus` splits frames only at 28 bits (`framegap`) and reports its CRC as correct.
- F3 (decoder limit), `test_uart_family.test_uart_uf5_iso7816_lin`: T=0 error signal: the receiver pulls I/O low from 10.5 etu; `uart` has no such rule and reads the pulse as a start bit. The characters without an error signal pass.
- F4 (decoder limit), `test_uart_family.test_uart_uf7_gap_idle_majority`: an 8-clk spike covers the middle of one data bit; the program votes over 3 samples and reads 0xFF (and flags it), `uart` samples once and reads 0xF7.
- F5 (decoder limit), `test_extras.test_x4_sk6812`: SK6812 T1H 600 ns in a 1200 ns bit (measured on the pad; its nominal timing) is exactly 50 % duty; `rgb_led_ws281x` reads a 1 only above 50 %.
- F6 (decoder limit), `test_ws2812.test_w2_pauses`: host pauses of 10 and 100 us stretch one low time inside the frame (the LED latches at 280 us). `rgb_led_ws281x` takes the bit from high / period, so the stretched 1 reads 0, and it treats > 50 us as reset.
- F7 (decoder limit), `test_can_family.test_f4_listen_fd`: one frame has a 2-bit ACK slot (allowed in CAN FD); `can` warns 'ACK delimiter must be a recessive bit'. Identifiers, lengths and all data bytes of the 4 frames are equal.
- F8 (decoder limit), `test_debug.test_dbg_r1_jtag_ctrl_to_tap`: one walk goes Capture-DR, Exit1-DR, Pause-DR, Exit2-DR, Shift-DR; `jtag` counts a bit in that first Exit1-DR, where IEEE 1149.1 shifts none, and reports 5 bits for 4. The other 7 scans are equal.
- F9 (decoder limit), `test_ps2.test_ps2_r1_host_to_device`: `ps2` prints a word only when a 12th falling clock edge arrives; a PS/2 frame has 11 and this is the last frame of the run.
- F10 (decoder limit), `test_trial_lpc.test_lpc_write_and_read`: flexibility trial, row 13: `lpc` reads every cycle in the field order of a read with exactly one SYNC clock, and counts pin changes while LCLK is high as clocks. No waveform of an I/O write or of a read with wait states decodes, ideal ones included (docs/spec/programs/lpc_design.md). The trial counts this as a FAIL.
- F11 (decoder limit), `test_trial_lpc.test_lpc_error_and_no_device`: the same; here `lpc` ends with an exception (negative shift count).

### Not covered

| family | why |
|---|---|
| TI SSI, National Microwire frame | `spi` has no frame-sync or turnaround-bit mode |
| dual SPI (3Bh and dual write) | `spi` samples one data line |
| PS/2 host-to-device frames | `ps2` samples every bit on the falling clock edge; the host's bits are valid on the rising edge |
| USB PRE packets | PRE belongs to full-speed segments; on one, `usb_signalling` switches to reversed polarity |
| USB keep-alive, reset, suspend and resume signalling | only packets are compared |
| SWIM | `swim` in libsigrokdecode 0.5.3 raises AttributeError in start() before it reads any sample |
| HX711, TM1637, SSI / BiSS-C encoder, J1850 VPW / PWM | no decoder in libsigrokdecode 0.5.3 (`ssi32` is an unrelated SPI-based interface) |
| SD card data blocks and R3 / R7 payload bytes | only commands and R1 are compared |
| DShot, SENT, HC-SR04, PPM / tachometer, Sony SIRC, IrDA SIR | no decoder in libsigrokdecode 0.5.3 |
| Manchester, 10BASE-T link pulses, MII | no decoder in libsigrokdecode 0.5.3 |
| IRIG-B, PSI5, SpaceWire, Ethernet ARP / UDP on MII, differential Manchester, SMPTE LTC (family 12) | no decoder in libsigrokdecode 0.5.3 |
| quad SPI as a 4-bit bus | `spi` samples one data line: each line is decoded on its own against its share of the data bytes |
| test_bridge, test_concurrent, test_fault, test_manchester, test_measure, test_monitor, test_rnd, test_scenario, test (top level) | not decoded: they add no protocol family to the table above |

<!-- sigrok:end -->

## 15. Interoperability with outside software

The other protocol tests check Cleo against models written in this repository. Here the other end is software nobody here wrote.

### OpenOCD (JTAG and SWD)

Design:

- OpenOCD's `remote_bitbang` adapter sends one character per pin change over TCP.
- `test/interop_openocd.py` is a cocotb test that serves that socket and drives the pads of the RTL simulation; the ISS runs beside the RTL and every output is compared every clock.
- The bridge holds each TCK / SWCLK level for 40 clk (625 kHz at 50 MHz). The programs' limits are 1.39 MHz (`jtag_tap.s`) and 781 kHz (`swd_dp.s`).
- JTAG: `jtag_tap.s` has no memory of its own to offer, so a build option `MEM=1` adds two instructions over a 16-bit data register: `MADR` (0x2: Update-DR sets the address, Capture-DR returns the word there) and `MDAT` (0x3: Update-DR writes the word at the address).
- The memory is Cleo's own SRAM, so the test also reads it back over the host link.
- `MEM=0`, the default, assembles to the same image as before.
- SWD: `swd_dp.s` forwards AP accesses to the host, and the test plays the host with `host/debug.py` `DpBox` plus a small MEM-AP (CSW, TAR, DRW), so OpenOCD's own `mem_ap` target does the memory reads and writes.
- The memory is the host's.
- While the host is busy the DP answers WAIT; OpenOCD turns on ADIv5 overrun detection, so it clocks a data phase after the WAIT, clears the sticky overrun flag through ABORT and retries, and the DP follows that (D527).

Run: `make interop` (needs OpenOCD with `remote_bitbang` SWD support; the OSS CAD Suite's is used when present). CI runs it in the `interop` workflow.

What OpenOCD 0.12.0+dev did on the RTL simulation:

| Link | OpenOCD side | Checked |
|---|---|---|
| JTAG | `jtag newtap` + `init`, `irscan`, `drscan` | its chain scan finds IDCODE 0x1C1E0001; IDCODE, user register and BYPASS scans; two words written over JTAG and read back, a third written by the host link read over JTAG; the same words read over the host link |
| SWD | `swd newdap`, `dap create`, `target create ... mem_ap`, `mww`, `write_memory`, `read_memory` | DPIDR 0x0C001001; AP IDR; four preset words read, five written and read back; SWDIO never driven from both ends |
| SWD, slow host | the same session, the host answering each AP request 40 000 clk (0.8 ms at 50 MHz) late | OpenOCD gets WAIT replies, retries, and reads and writes the same words |

Limits:

- WAIT handling needs `swd_dp.s` built with overrun detection (`ORUN=1`, the default). Two multidrop DPs fit one memory image only with `ORUN=0`, and then a WAIT breaks an OpenOCD session.
- Simulation only: OpenOCD has not been run against a chip or an RP2350.
- OpenOCD's TCK / SWCLK speed setting does nothing through `remote_bitbang`; the bridge fixes it at 625 kHz.

### USB/IP (USB low speed)

- `scripts/usbip_cleo.py` is a USB/IP server.
- Behind it `usb_ls.s` (the 48 MHz build) runs in the simulator; every request Linux sends becomes packets on D+/D−, put there by the host model in `sw/tests/usb_host.py`.
- The RP2350's part (descriptors, filling the IN buffer over the host link) is the model in the same file.
- So the descriptors Linux reads are the RP2350 model's, and Cleo does the packet layer: SYNC, PID, CRC, handshakes, NAK until the buffer is armed.

| Simulator | Other end | Result |
|---|---|---|
| ISS | Linux 7.0 kernel (`vhci-hcd`, `usbip attach`) and `lsusb -v` ([CI run 53067001058](https://github.com/NotCleo/JS-PE/actions/runs/53067001058)) | "new low-speed USB device", idVendor 1209, idProduct 0001, configured; `lsusb` lists the device, configuration, HID boot-keyboard interface, endpoint 0x81 and the 63-byte report descriptor; detached cleanly |
| ISS | `usbip list`, and a client sending the kernel's requests (`make interop-usbip`) | every descriptor byte compared; STALL for the missing string descriptor; interrupt IN held while the device NAKs, then unlinked; key reports in order |
| RTL, equal to the ISS every clock | `usbip list` where installed, and the same client (`make interop-usbip-rtl`) | the same enumeration, every descriptor byte compared |

Limits:

- The kernel gives a control request 5 s, and in that CI run the slowest (the report descriptor) took 4.9 s.
- That time is the simulator computing the transfer, not the design: the chip answers a packet within a few bit times (microseconds, [usb_ls_design.md](spec/programs/usb_ls_design.md) §4; not measured on silicon).
- A slower machine can miss the limit: in [run 49590575074](https://github.com/NotCleo/JS-PE/actions/runs/49590575074/job/152706517661) the report descriptor took 6.6 s, so `lsusb` listed everything except that one.
- Whether the kernel's HID driver finished binding an input device was not checked.
- The kernel attach was run with the ISS only: the RTL simulation is too slow for the 5 s.
- The server does the bus reset and SET_ADDRESS itself: a USB/IP server never receives the attaching kernel's SET_ADDRESS.
- A control request with an OUT data stage (a keyboard's LED report) is not carried to the wire; the firmware takes none, and the answer is STALL.
- The chip's clock runs only while a request is in progress, so there are no keep-alives or suspend between requests.

On a Linux machine (a fast one, see above):

```
.venv/bin/python scripts/usbip_cleo.py                # terminal 1; --keys types "abcde" into the attaching machine
sudo modprobe vhci-hcd                                # terminal 2
sudo usbip attach -r 127.0.0.1 -b 1-1
lsusb -v -d 1209:0001
sudo usbip detach -p 0
```

### ARP over a TAP device (10BASE-T RX and TX)

- `test/interop_arp_rtl.py` is a bridge between a Linux TAP device and the RTL simulation ([design note](spec/arp_tap_design.md), D451).
- Each frame Linux sends on tap0 is padded to 60 bytes, given its FCS and played as a Manchester waveform on RXD (the RX kit's line model, [eth_rx_kit.md](spec/eth_rx_kit.md)).
- The RX block puts it in the ring.
- The host model, host/eth.py over the UART host link (`erx_recv`, then `f12_layers.arp_answer`, then `etx_send`), answers an ARP request for 198.18.7.2 with MAC 02:c1:e0:00:00:02.
- eth_tx.s (40 MHz) sends the reply on TXP/TXN. The bridge decodes the pads, checks the FCS and writes the frame to tap0.
- The ISS runs beside the RTL and every output is compared every clock.

| Simulator | Other end | Result |
|---|---|---|
| RTL, equal to the ISS every clock | Linux 7.0 kernel (tap0 198.18.7.1/24, neighbour resolution started by a UDP datagram) and iputils `arping` 20240117 ([interop run 53067001058](https://github.com/NotCleo/JS-PE/actions/runs/53067001058) on main, host link 4 clk per bit) | `ip neigh`: `198.18.7.2 lladdr 02:c1:e0:00:00:02 REACHABLE` 6.6 s after the datagram; `arping`: "Unicast reply from 198.18.7.2 [02:C1:E0:00:00:02]", exit 0; the queued UDP datagram received and ignored; 2 replies, 15 387 and 14 758 clk each (385 / 369 µs at 40 MHz), 6.1 and 5.8 s of wall time |
| RTL, equal to the ISS every clock | a test client in the bridge (`make interop-arp-rtl` without `CLEO_TAP`) | a UDP frame for another MAC ignored; an ARP request answered, the reply byte-equal to `arp_answer`'s frame padded to 60 bytes, FCS good |

Limits:

- Linux's ARP gives up after 3 probes 1 s apart (`mcast_solicit` 3, `retrans_time_ms` 1000).
- The RTL simulation needs 3.6 to 9.5 s per exchange in CI, and 4.6 s on a laptop.
- So the CI job sets `net.ipv4.neigh.tap0.retrans_time_ms` = 120 000 on tap0; the kernel's code is unchanged.
- In simulated time an exchange is 369–385 µs at 40 MHz with the host link at 4 clk per bit (LINK = 2; request on the line, read-out, reply written and sent).
- The host's own time to build the reply is not counted, and nothing is measured on silicon.
- `arping` sends a request every second until the first reply; its requests queue in the bridge, the first is answered, and arping times the reply from its latest request (148 ms in that run), not from the one answered.
- The clock runs only while a frame is played, received, answered and sent: no link pulses between frames, so no link-integrity check by a PHY.
- The waits on the reply (done flag, line idle) are clock-level conditions of the bench; a real host would poll SIG over the link.
- Frames over 126 bytes are truncated by the default 2 x 64-word ring and dropped by the host; only ARP requests and echo requests (ping) for 198.18.7.2 are answered.
- IPv6 is turned off on tap0 so that only IPv4 traffic reaches the bridge. Simulation only; no TAP run on a laptop (needs root).

On a Linux machine with root:

```
sudo ip tuntap add dev tap0 mode tap user "$(id -un)"
sudo sysctl -w net.ipv6.conf.tap0.disable_ipv6=1 net.ipv4.neigh.tap0.retrans_time_ms=120000
sudo ip addr add 198.18.7.1/24 dev tap0 && sudo ip link set tap0 up
sudo setcap cap_net_raw+ep "$(command -v arping)"
CLEO_TAP=tap0 make interop-arp-rtl            # kernel neighbour entry, then arping; log in test/last_interop.log
```

### Ping over the same device

- Added on 30 December 2026, after the tag `submission-v2` (D644). The programs and the RTL are those of the tag; only the host's answer and the test are new.
- `f12_layers.net_answer` answers ARP and, with `icmp_answer`, an ICMP echo request: it checks the MAC, both checksums and the length, and returns the same data. Everything else is ignored.
- The same job then runs Linux's own `ping` (iputils) against the RTL: three requests of the usual 56 data bytes, then one of 80 bytes, the largest that fits the default ring.
- One exchange takes seconds of simulation, so `ping` gets a long wait: `CLEO_PING_WAIT` (seconds, default 900) for the reply, `CLEO_PING` for the number of requests (0 skips it), `CLEO_ARP_WAIT` for the first ARP answer.

| Other end | Result (the same [interop run](https://github.com/NotCleo/JS-PE/actions/runs/53067001058)) |
|---|---|
| Linux `ping -c 3`, 56 data bytes | 3 of 3 replies; 20 736 clocks (518 µs at 40 MHz) from the request to the end of the reply, 8.2 s of simulation each |
| Linux `ping -c 1 -s 80` | 1 of 1; 24 004 clocks (600 µs), 9.5 s of simulation |
| the test client on a PC without root | the same two sizes answered; an echo request with a wrong checksum gets no reply |

- `ping` itself prints 10 to 70 s, because it counts simulation time and because earlier frames were still in the queue.
- As for ARP, the time the host needs to build the reply is not in these figures.

### Stock Linux drivers with faults

The [driver bench](11_driver_bench.md) runs the kernel's own I2C, SPI and USB drivers in a virtual machine against the simulated Cleo, and OpenOCD against the RTL, with one fault per run. The interop workflow runs four of its rows.

## 16. Timing margin

<!-- margin:begin -->

Swept on the ISS; method and derivation: [margin_design.md](spec/margin_design.md). To sweep again: `make margin`. A point passes only if all of 55 AA 00 FF 55 arrive for all 4 slot phases and both start-edge extremes.

### UART receiver (uart_rx.s, 8N1)

| BIT (clk) | Mbaud | sample point | predicted error range | measured (0.1 % steps) | predicted points | of them failing | passing beyond prediction |
|---|---|---|---|---|---|---|---|
| 50 | 1 | 25 | -4.8 .. +5.5 % | -4.8 .. +5.5 % | 907 | 0 | 70 |
| 16 | 3.12 | 8 | -4.3 .. +5.5 % | -4.3 .. +5.5 % | 214 | 0 | 76 |

### BIT = 50

![uart_rx margin, BIT 50](images/margin_uart_rx_bit50.svg)

Assembler: first sample guard armed <= 5 clk after the start edge; start guard armed 1 clk after the stop sample.

- The sampling inequality alone (without the assembler's s >= 5) equals the measured passing set in 33 of 33 error columns.
- Points also pass below s = 5, so the bound is conservative: the assembler credits prefetch only where `.assume armed` states a minimum wait (isa.md 10), and the start edge states none.

| error % | predicted s | measured passing s |
|---|---|---|
| -8 | 5-9 | 1-9 |
| -7 | 5-14 | 1-14 |
| -6 | 5-19 | 1-19 |
| -5 | 5-24 | 1-24 |
| -4 | 5-29 | 1-29 |
| -3 | 5-34 | 1-34 |
| -2 | 5-39 | 1-39 |
| -1 | 5-44 | 1-44 |
| +0 | 5-49 | 1-49 |
| +1 | 5-49 | 5-49 |
| +2 | 9-49 | 9-49 |
| +3 | 14-49 | 14-49 |
| +4 | 18-49 | 18-49 |
| +5 | 23-49 | 23-49 |
| +6 | 27-49 | 27-49 |
| +7 | 32-49 | 32-49 |
| +8 | 36-49 | 36-49 |

### BIT = 16

![uart_rx margin, BIT 16](images/margin_uart_rx_bit16.svg)

Assembler: first sample guard armed <= 5 clk after the start edge; start guard armed 1 clk after the stop sample.

- The sampling inequality alone (without the assembler's s >= 5) equals the measured passing set in 33 of 33 error columns.
- Points also pass below s = 5, so the bound is conservative: the assembler credits prefetch only where `.assume armed` states a minimum wait (isa.md 10), and the start edge states none.

| error % | predicted s | measured passing s |
|---|---|---|
| -8 | none | 1-2 |
| -7 | none | 1-3 |
| -6 | 5 | 1-5 |
| -5 | 5-7 | 1-7 |
| -4 | 5-8 | 1-8 |
| -3 | 5-10 | 1-10 |
| -2 | 5-11 | 1-11 |
| -1 | 5-13 | 1-13 |
| +0 | 5-15 | 1-15 |
| +1 | 5-15 | 2-15 |
| +2 | 5-15 | 3-15 |
| +3 | 5-15 | 5-15 |
| +4 | 6-15 | 6-15 |
| +5 | 8-15 | 8-15 |
| +6 | 9-15 | 9-15 |
| +7 | 11-15 | 11-15 |
| +8 | 12-15 | 12-15 |

### SPI target (spi_tgt.s, mode 0)

![spi_tgt margin](images/margin_spi_tgt.svg)

A point passes only if the three register reads return the table bytes for all 4 slot phases and both edge extremes. ISS pad levels: pad and wire delays are not included.

| boundary | CS lead (clk) | SCK period (clk) |
|---|---|---|
| derived: tick after CS low, MISO latency | >= 7 | >= 10 |
| predicted: with the sampler never late (assembler) | >= 7 | >= 14 |
| measured | >= 7 | >= 10 |

The derived boundary equals the measurement at 315 of 315 points. Between 10 and 13 clk the sampler is armed late and still samples inside the data window.

### CAN receiver (can2b.s, SJW resynchronisation)

![can2b margin](images/margin_can_rx.svg)

- Listen-only build, BIT 100 clk, SJW 12 clk.
- A point passes only if three frames (321 bits with long runs and stuff bits) are received with good events for 2 slot phases and both edge extremes.
- The sender is open loop with its own bit period; ISS pad levels, no transceiver or wire delay.

Unlike UART and SPI, there is no proven pass region here. At the default sample point the chip reaches the theoretical window to within 0.30 % on both sides; away from it the gap is wider.

| at sample point 70 % (0.05 % steps) | sender error range |
|---|---|
| theoretical | -2.10 .. +2.60 % |
| measured | -1.80 .. +2.30 % |

| grid (891 points) | count |
|---|---|
| inside the theoretical boundary | 509 |
| of them passing | 287 |
| passing outside it | 0 |

- Supported sample point: 47-77 %, default 70 %. Every 3 % grid step passes -1.75..+2.0 % sender error on the swept frames.
- Higher is not supported: 83-86 % fails even with a nominal sender, so not 87.5 %. Below 30 % is out of scope.
- The swept frames are not the worst case: an 8-byte frame with the most stuff bits (one resynchronising edge in 10 bits) passes at 70 % only from -1.25 to +1.5 % (`test_sjw_max_stuff_clock_offset`; SJW / 10 bits = 1.2 %).
- Sample points that pass every swept error within +-1 %: 38-77 %.
- Theoretical boundary: hard sync at the start of frame, jumps of at most SJW on recessive-to-dominant edges up to the CRC, none after it, no processing time.
- Assembler: only the start-of-frame sample is proven (s >= 21). Paths that return from the receive subroutine have no static bound, so it guarantees nothing about the rest of the frame.
- The rest of the gap: the receiver watches for an edge only some clocks after a sample (processing); an edge that comes sooner is measured late. Since D521 a receiver that has seen an early edge watches at the end of each field before processing it.
- Early sample points: restarting the bit timer after an edge takes longer than the time left to the new sample point, and a bit is lost (seen in the ISS trace at 14 %, -1 %).
- D521 / D524 apply to the SJW builds with their own slot map (node 0,1,0,1, listen-only 1,0,1,0); the triple-sampling, FD and default-map builds are unchanged (the change narrowed their loop delay or minimum bit time).
- Receiver margin against one sender only: error flags and the transmit side are not swept.

<!-- margin:end -->

## 17. Hardcaml equivalence

The port in [src_hardcaml/](../src_hardcaml/README.md) is compared with `src/` module by module, for both memory builds, by [scripts/hardcaml_equiv.sh](../scripts/hardcaml_equiv.sh) (Yosys and ABC). CI runs it in [hardcaml.yaml](../.github/workflows/hardcaml.yaml).

| Step | What it shows | Result |
|---|---|---|
| Register pairing | every register bit in `src/` has one partner in the port, with the same clock and edge | all 19 modules |
| Induction | from any state that is equal on both sides, all outputs and registers stay equal, without a time limit | proven, 19 modules, both builds |
| Miter from zero | both sides flat, all registers at 0, inputs and resets free: the outputs are always equal | proven, 19 modules, both builds |
| Planted errors | one error in each block below the top, three seeds, SRAM build | 57 of 57 found |
| Constants | the 370 constants of the port against `src/jspe_isa.vh`, value and width | equal |
| Simulation | `test_u3_u7_duplex`, `test_sc1_ctrl_formats` and `test_ic1_ic3_ctrl` on the generated top | 3 of 3 pass |

The SRAM macro is a black box: its inputs are compared, its read data is a free input shared by both sides. The other system tests have not been run on the generated top, and it has not been synthesized or laid out.

The port also runs in Cyclesim, Hardcaml's own simulator, against the ISS: [Simulate in Cyclesim](../src_hardcaml/README.md#simulate-in-cyclesim).

```sh
scripts/hardcaml_equiv.sh -j $(nproc)           # every module, both memories, about 5 minutes
scripts/hardcaml_equiv.sh -x 1 jspe_timer       # with one planted error, which must be found
```

## 18. Verification diagrams

One drawing per method; the numbered steps are listed in [diagrams/README.md](../diagrams/README.md#04_verification).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/04_verification/v01_lint.dark.svg">
  <img alt="1 · Lint and structure: Verilator and yosys read every RTL file" src="../diagrams/04_verification/v01_lint.light.svg">
</picture>

*1 · Lint and structure: Verilator and yosys read every RTL file.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/04_verification/v02_isa_source.dark.svg">
  <img alt="2 · One ISA source: isa.yaml generates every encoding" src="../diagrams/04_verification/v02_isa_source.light.svg">
</picture>

*2 · One ISA source: isa.yaml generates every encoding.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/04_verification/v03_iss_tests.dark.svg">
  <img alt="3 · ISS and toolchain tests: all 112 programs against independent bus models" src="../diagrams/04_verification/v03_iss_tests.light.svg">
</picture>

*3 · ISS and toolchain tests: all 112 programs against independent bus models.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/04_verification/v04_bounds.dark.svg">
  <img alt="4 · Static arming bound against the ISS sweep" src="../diagrams/04_verification/v04_bounds.light.svg">
</picture>

*4 · Static arming bound against the ISS sweep.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/04_verification/v05_block_tests.dark.svg">
  <img alt="5 · RTL block tests: one cocotb test file per block" src="../diagrams/04_verification/v05_block_tests.light.svg">
</picture>

*5 · RTL block tests: one cocotb test file per block.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/04_verification/v06_engine_lockstep.dark.svg">
  <img alt="6 · Engine lockstep: one RTL engine against the ISS, clock by clock" src="../diagrams/04_verification/v06_engine_lockstep.light.svg">
</picture>

*6 · Engine lockstep: one RTL engine against the ISS, clock by clock.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/04_verification/v07_system_lockstep.dark.svg">
  <img alt="7 · System lockstep: the whole chip against the ISS at the pads" src="../diagrams/04_verification/v07_system_lockstep.light.svg">
</picture>

*7 · System lockstep: the whole chip against the ISS at the pads.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/04_verification/v08_random.dark.svg">
  <img alt="8 · Random regression: random programs (RND1) and random protocol traffic (RND2)" src="../diagrams/04_verification/v08_random.light.svg">
</picture>

*8 · Random regression: random programs (RND1) and random protocol traffic (RND2).*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/04_verification/v09_coverage.dark.svg">
  <img alt="9 · Coverage: what the tests and proofs reach" src="../diagrams/04_verification/v09_coverage.light.svg">
</picture>

*9 · Coverage: what the tests and proofs reach.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/04_verification/v10_formal.dark.svg">
  <img alt="10 · Formal: every block proven against properties from the spec" src="../diagrams/04_verification/v10_formal.light.svg">
</picture>

*10 · Formal: every block proven against properties from the spec.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/04_verification/v11_mutation.dark.svg">
  <img alt="11 · Mutation: do the formal properties catch real faults?" src="../diagrams/04_verification/v11_mutation.light.svg">
</picture>

*11 · Mutation: do the formal properties catch real faults?.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/04_verification/v12_gate_level.dark.svg">
  <img alt="12 · Gate level: the system tests on the post-layout netlist" src="../diagrams/04_verification/v12_gate_level.light.svg">
</picture>

*12 · Gate level: the system tests on the post-layout netlist.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/04_verification/v13_sdf.dark.svg">
  <img alt="13 · SDF simulation: the netlist with slow-corner delays" src="../diagrams/04_verification/v13_sdf.light.svg">
</picture>

*13 · SDF simulation: the netlist with slow-corner delays.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/04_verification/v14_neteq.dark.svg">
  <img alt="14 · Netlist equivalence: the post-route netlist computes the RTL" src="../diagrams/04_verification/v14_neteq.light.svg">
</picture>

*14 · Netlist equivalence: the post-route netlist computes the RTL.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/04_verification/v15_signoff.dark.svg">
  <img alt="15 · Physical sign-off: timing, layout checks, power" src="../diagrams/04_verification/v15_signoff.light.svg">
</picture>

*15 · Physical sign-off: timing, layout checks, power.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/04_verification/v16_power.dark.svg">
  <img alt="16 · Power from real workloads, and IR drop" src="../diagrams/04_verification/v16_power.light.svg">
</picture>

*16 · Power from real workloads, and IR drop.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/04_verification/v17_margin.dark.svg">
  <img alt="17 · Timing margin: sweep two parameters, compare with the predicted boundary" src="../diagrams/04_verification/v17_margin.light.svg">
</picture>

*17 · Timing margin: sweep two parameters, compare with the predicted boundary.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/04_verification/v18_sigrok.dark.svg">
  <img alt="18 · sigrok cross-check: third-party decoders read the RTL pads" src="../diagrams/04_verification/v18_sigrok.light.svg">
</picture>

*18 · sigrok cross-check: third-party decoders read the RTL pads.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/04_verification/v19a_openocd.dark.svg">
  <img alt="19a · Interop: unmodified OpenOCD debugs Cleo over JTAG and SWD" src="../diagrams/04_verification/v19a_openocd.light.svg">
</picture>

*19a · Interop: unmodified OpenOCD debugs Cleo over JTAG and SWD.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/04_verification/v19b_usbip.dark.svg">
  <img alt="19b · Interop: the Linux kernel enumerates Cleo's USB device over USB/IP" src="../diagrams/04_verification/v19b_usbip.light.svg">
</picture>

*19b · Interop: the Linux kernel enumerates Cleo's USB device over USB/IP.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/04_verification/v19c_arp_tap.dark.svg">
  <img alt="19c · Interop: Linux resolves Cleo's address with ARP over a TAP device" src="../diagrams/04_verification/v19c_arp_tap.light.svg">
</picture>

*19c · Interop: Linux resolves Cleo's address with ARP over a TAP device.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/04_verification/v20_pio_model.dark.svg">
  <img alt="20 · PIO host link: checked on a PIO model that two references agree with" src="../diagrams/04_verification/v20_pio_model.light.svg">
</picture>

*20 · PIO host link: checked on a PIO model that two references agree with.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/04_verification/v21_scenario.dark.svg">
  <img alt="21 · Scenario runner: one YAML file, checked, then run on the ISS, the RTL or a board" src="../diagrams/04_verification/v21_scenario.light.svg">
</picture>

*21 · Scenario runner: one YAML file, checked, then run on the ISS, the RTL or a board.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/04_verification/v22_trial.dark.svg">
  <img alt="22 · Flexibility trial: five protocols drawn by a public beacon, on the frozen chip" src="../diagrams/04_verification/v22_trial.light.svg">
</picture>

*22 · Flexibility trial: five protocols drawn by a public beacon, on the frozen chip.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/04_verification/v24_overview.dark.svg">
  <img alt="24 · Every method, by the layer it checks" src="../diagrams/04_verification/v24_overview.light.svg">
</picture>

*24 · Every method, by the layer it checks.*

## 19. How verification grew

We started with a simulator and tests of single programs. Each later method was added because the ones before it left a gap. The whole project in the same order: [story](21_story.md).

| # | From | Method | The gap it closes | What it found first |
|---|---|---|---|---|
| 1 | 16 Nov | Simulator (ISS) and bus models | A spec on paper cannot be run. | Old events and a short timing bound, on day one. |
| 2 | 16 Nov | Block tests, engine compared with the ISS | The ISS says what should happen, not what the RTL does. | An access that swallowed an instruction (D067). |
| 3 | 18 Nov | Full chip compared with the ISS, 24 pad bits in every clock | Good blocks can be joined wrongly. A protocol test forgives a shift of one clock. | A byte could get lost in the host link (D080). |
| 4 | 18 Nov | Review by a session that did not write the RTL | Tests check only what somebody thought of. | 12 gaps in the spec, no fault in the RTL. |
| 5 | 18 Nov | Random programs on the full chip | Planned programs are tidy. | No difference. It runs on as a guard. |
| 6 | 19 Nov | Sweep of the timing bound | The assembler's promise was only a formula. | The formula was unsound (D100). |
| 7 | 19 Nov | Formal proofs per block | Random tests reach some states. A proof covers all. | Word 0 ran twice after reset (D109). |
| 8 | 19 Nov | Planted errors (mutants) | A proof can pass because it says nothing. | The proofs do fail when they should. |
| 9 | 20 Nov | Gate-level simulation | Everything so far looked at the RTL, not at what is made. | No difference; but skips had been printed as passes. |
| 10 | 25 Nov | Lint for reads before writes | State without reset can be right by luck. | One program (D203). |
| 11 | 26 Nov | Scenario runner on ISS and RTL | Tests used one protocol at a time. | A late USB answer (D228). |
| 12 | 26 Nov | Our model of the RP2350 against two others | Program and model were both ours. | No difference (D220). |
| 13 | 30 Nov | Equivalence of two RTL versions | A new block may change the old ones. | The feeder changes nothing while it is off (D248). |
| 14 | 30 Nov | Everything in CI | A result on one laptop is not a result. | Missing covers in one proof (D275). |
| 15 | 2 Dec | Random traffic per protocol, code coverage | Which lines and options did nobody test? | Two broken block tests (D284). |
| 16 | 7 Dec | sigrok decoders | Our bus models share our reading of the standards. | 12 differences, all limits of the decoders. |
| 17 | 8 Dec | Timing margins | Tests use a perfect partner clock. | A gap in the CAN receiver (D521). |
| 18 | 10 Dec | OpenOCD and Linux as partners | A decoder only listens. A partner answers and gives up. | A missing SWD mode (D527). |
| 19 | 10 Dec | Random start values at gate level | "Unknown" start values gave false errors. | The false errors went away (D441). |
| 20 | 16 Dec | Power from real activity | The layout flow guesses the activity. | 8.76 to 11.32 mW against the guess of 10.86 mW. |
| 21 | 16 Dec | Simulation with layout delays | Gate level has no delays; timing analysis trusts our constraints. | Two faults of the test bench, none of the chip. |
| 22 | 16 Dec | Netlist proven equal to the RTL | Gate-level tests cover only the paths they use. | No difference. |
| 23 | 17 Dec | Trial with protocols drawn at random | We chose every protocol before. | Four pass, one fails. |
| 24 | 17 to 21 Dec | Checks of the checks | A check that cannot fail looks like a pass. | `make lint` could not fail (D469); three tests never ran (D542). |
| 25 | 24 Dec | The two uses in the brief, end to end | Protocols were tested, not the way a user works. | A reload left old pads driven (D571). |
| 26 | 25 Dec | Hardcaml copy proven equal | The copy had never been compared. | All 19 modules equal. |
| 27 | 30 Dec | Second model from the documents only | Simulator and RTL share one reading of the spec. | One register differs from the documents (B109); six rules were missing in them. |
| 28 | 30 Dec | The board's code in the board's own interpreter | It had only run in CPython. | Steps with equal times ran in the wrong order (D647). |
| 29 | 30 Dec | Input edges one clock late at random | The simulated synchronizer never hesitates. | I2S receive has no time to spare at 48 kHz (D645). |
| 30 | 30 Dec | Noise on the host link | Replies were always whole. | One lost byte spoiled the next answer too (D646). |

## 20. Independent reference model

A second model of the chip, [sw/indep/cleo_ref.py](../sw/indep/cleo_ref.py), written from the documents only and compared with the simulator in every clock.

### The question

- The simulator was written from the specification and the RTL was written to match the simulator. A misread sentence would be in both, and the lockstep tests would still pass.
- So we had the chip written once more, by a session that had not seen the first model.

### Rules

- Read: the instruction set, architecture, memory, pin and host link documents, `isa.yaml` for the encodings, and how to call the simulator.
- Not read: the simulator, the generated tables, the RTL, the Hardcaml copy, the tests, the proofs.
- The first version was committed before the first comparison.
- For each difference the documents decide first which side is wrong. Only then may the simulator's source be opened, for that point. That happened once.
- Each open question is written down with the reading that was chosen: [list](../sw/indep/README.md#where-the-documents-left-a-choice).

### What is compared

- All 24 output pad bits after every clock. The bytes of the host stream are part of them.
- Both models get the same pin inputs and the same host traffic, as a UART signal on the pad at 4 clocks per bit.
- Programs: every instruction alone, random sequences, four engines at once, a faulty host link, 70 directed programs, and all 113 programs of [docs/spec/programs/](spec/programs) with random pins: the 112 of the submission and `joybus_dev.s`, the [demo of a new protocol](05_demo_new_protocol.md).

### Results

| Part | Programs | Clocks | Differences |
|---|---:|---:|---|
| Directed | 70 | 198 337 | none |
| Every instruction alone (`single`), seeds 20000 to 20133 | 134 | 719 677 | none |
| One engine (`short`, `long`), seeds 20000 to 20059 | 120 | 1 029 245 | none |
| Four engines (`chip`), seeds 20000 to 20059 | 60 | 646 407 | none |
| Faulty host link (`link`), seeds 20000 to 20059 | 60 | 608 609 | none |
| Programs of the repository, seed 2 | 113 | 1 777 572 | none |
| **All** | **557** | **4 979 847** | **none** |

- 13 687 bytes came back from the chip in these runs. The numbers are from the last version of the model.

The differences found on the way:

| Class | Points | What |
|---|---:|---|
| The new model was wrong | 3 | effects of host commands came one clock late; a watcher ended a `STEP`; a loop pair stayed loaded after a `rep` |
| The documents were silent or not exact | 7 | six rules, now in [Instruction set 18](03_isa.md#18-fine-points), and one inexact sentence about OVR in its section 1 |
| The chip differs from the documents | 1 | the host register PINS shows the levels before the input filter ([B109](23_bugs.md#b109)) |

- No difference changes what a program of this repository does.

### Can it fail?

- [plant.py](../sw/indep/plant.py) plants one fault at a time in the new model: 100 of 102 are noticed. The other two change nothing that can happen: the host cannot clear a flag and overflow a FIFO in one clock, and one address is computed again before its next use.
- The first random programs missed many of them, because a wrong flag or register seldom reached a pad. The directed programs were added for that reason, and one of them found the `STEP` rule.

### What it does not show

- Both models come from the same documents. A mistake in the documents is in both. Only partners from outside ([section 15](#15-interoperability-with-outside-software)) can find that.
- The same AI wrote both models, so both may read an unclear sentence in the same wrong way.
- The feeder, the 10BASE-T receiver and the flip-flop memory are not modelled.
- Memory and registers that the chip does not reset start at 0 in both models.
- Pads only: a wrong value inside that never reaches a pad is not seen.
- Host link timing after a refused command was fitted to the simulator, because the documents did not give it.

## 21. Host code under MicroPython

The files in `host/` run on the board under MicroPython. Until now their tests ran them in CPython, with a fake board. `make micropython` runs the same files in the real interpreter, the MicroPython Unix build (1.22.1, Ubuntu package `micropython`). A job of the [verify workflow](../.github/workflows/verify.yaml) does it on every push.

- Only what needs the board is a stub: `machine` (Pin, UART, PWM, mem32, freq), `rp2` (PIO, state machine, DMA), `ttboard` and the clock. Each stub call goes over a pipe to the simulator with its model of the board ([run_micropython.py](../sw/tests/run_micropython.py), [stubs](../sw/tests/micropython)).
- `json`, `struct`, `array`, `uctypes`, the file system and the language itself are MicroPython's own.

| Case | What runs | Result |
|---|---|---|
| Files | every file of `host/` is imported, every example compiled | all accepted except [scenario.py](../host/scenario.py), which runs on the PC only |
| Link, UART and PIO | [jspe.py](../host/jspe.py): sync, link at 16, 8 and 4 clocks per bit, load with read-back, 67 bytes echoed, registers, memory, refused images | 6 of 6 pass |
| Cold start | [coldstart.py](../host/coldstart.py): pins, reset order, release, a pin held high from outside | pass |
| Scenarios | [scenario_board.py](../host/scenario_board.py) with every file of [scenarios/](../scenarios/README.md) but `usb_enum`, which takes too long | same verdicts as in CPython |

What MicroPython did not accept:

- `scenario.py`: syntax error. It is the planner on the PC and never copied to the board.
- `sorted()` with a key does not keep the order of equal keys in MicroPython. Two scenarios have steps with the same time; they ran in the wrong order and failed. Fixed in `scenario_board.py`, and in the merged UART log of `monitor.py`.

Not covered: the RP2350 itself, its PIO and DMA hardware, its speed, and its memory limit (the heap here is 4 MB).

### Noise on the host link

[test_link_noise.py](../sw/tests/test_link_noise.py) feeds the reply parser of `jspe.py` random streams in random pieces, and lost, doubled and added bytes.

- Undamaged: every data byte, event, notice and reply arrives once, in order, whatever the cuts.
- Damage in the data between replies costs no reply and doubles none.
- Damage in a reply: that command fails or returns a wrong value, because the link has no checksum. The next command gets its own answer.
- The last point was wrong before D646: after one lost byte, the rest of the reply stayed in the buffer and the next answer was completed from both.

## 22. Input edges one clock late

A flip-flop that samples an input during its change can settle either way. Behind the 2-flop synchronizer the edge is then seen in this clock or in the next one. The simulator and the RTL model neither hesitate, so this was never exercised.

- `make edge-delay SEED=<n>` runs the system tests with every input edge held back by 0 or 1 clock at random ([edge_delay.py](../test/edge_delay.py), D645). RTL and simulator get the same choice, so the comparison in every clock still holds.
- It is harsher than silicon, where only an edge right at the sampling moment can go either way. Here every edge can. In effect it takes one clock (20 ns at 50 MHz) from every timing limit.
- First run, seed 1, tests unchanged: 1 875 864 input edges, 936 617 of them late, 200 tests, 29 failures and one stopped after 30 minutes. In none of them did RTL and simulator differ.
- Seeds 2 and 3 then ran all 216 tests with the corrections made so far: 5 and 3 new failures, marked in the table. After the last correction each failing test passes with the seed that found it.

| Tests that failed | What failed | Decision |
|---|---|---|
| I2C target: `test_it1`, `it2_it3`, `it4`, `it5`, `it7`, `it8`, `test_ctrl_tgt_two_engines`, `test_br2_i2c_uart`, `test_rnd_i2c` | SCL held 5 clocks after its fall instead of 4, or SDA moved after 18 instead of 17 | exact figure in the test; the I2C limits themselves are met |
| SPI target: `test_st1_st2`, `st3`, `st4_st5`, `test_ctrl_tgt_two_engines` | MISO driven or released one clock later than the stated 4 and 9 | exact figure in the test |
| `test_x9_hcsr04` | 1 004 µs instead of 1 000 ± 3 | the test runs at 1 MHz, where a clock is 1 µs |
| `test_meas_r_meter_freq` | pulses of 1 clock not counted | a pulse of one clock can fall between two samples; 2 clocks are safe |
| `test_x16_onewire_no_presence_and_search` | overdrive bits misread | the test runs with 10 clocks per µs instead of 50 |
| `test_c1_four_engines` | an engine alone gave other pads | the test had recorded the pads before the delay; corrected |
| SPI controller: `test_sc1`, `test_sc3`, `test_rnd_spi` | read data wrong | partner at the limit: the 50 ns answer window becomes 30 ns |
| `test_sf5_daisy_chain_device` | read data wrong | two Cleo programs use up all clocks at `SMP` 8; with `SMP` 10 one is spare |
| `test_f11_node_transceiver_pins` | CAN form error | loop delay at the stated 18 clocks; 17 pass |
| `test_y17_sd` | block read stops | card output delay 40 ns at 6.25 MHz; 20 ns pass |
| `test_m2_rx` | Manchester frame lost | jitter at the stated limit of BIT/4 - 2; one clock less passes |
| `test_st2_cs_high_min` (both seeds) | MISO driven after 5.1 clocks instead of 4 | exact figure in the test |
| `test_first_step_slot_maps` (seed 2) | the worst case did not occur in one slot map | the test wants to see the worst case once; the bound itself was met |
| `test_row_jtag_to_swd` (seed 2) | no reply | the target answers after 7.5 clocks, the stated maximum of BIT - 4.5; 6.5 pass |
| `test_row_usb_edges_128_words` (seed 2) | SETUP packet not acknowledged | edge skew at the stated 8 clocks of the 128-word build; 7 pass |
| `test_h3_stopped_engine_8_clk` (seed 2) | the host had begun one more byte | the test counted on the earlier clock; no byte was lost |
| `test_f10_node_delay_second_ack_late_byte` (seed 3) | CAN form error | loop delay at the stated 18 clocks, as above |
| **`test_mon_r_spi_12m5_mode3`** (seed 3) | SPI monitor loses the last byte | CS rose 1 clock after the last SCK edge: 334 of 400 runs wrong on the simulator with late edges, none of 400 with 2 clocks, at 6.25 to 12.5 MHz alike. The program had no rule for it; its header now asks for 2 |
| **`test_st4_st5_shared_bus`** (seed 3) | SPI target answers with a wrong byte | **limit too tight**: the first SCK edge may come 7 clocks (140 ns) after CS falls, but if CS is seen late, 437 of 3 600 transfers go wrong on the simulator. With 8 clocks (160 ns) none of 3 600 do. The header of `spi_tgt.s` now advises 8 |
| **`test_x15_i2s_duplex`** | last bit of a word wrong | **real**: at 48 kHz with the default slot map nothing is left for the codec's own delay. With `.slots 0, 1, 0, 1` up to 160 ns are (`i2s.s`, [limits](12_limits.md)) |
| 10BASE-T receive: `test_eth_rx_frames`, `link_contention`, `tx_with_link_pulses`; `starve` was stopped after 30 minutes | no frame received | fault of the first version of the option: RXD is sampled on both clock edges, and only the rising-edge samples were moved, by two samples. Corrected, see below |

How to read a limit in clocks after this: a partner may use less than the stated number. One that needs exactly that number can be seen one clock later.

The exact figures and the partners at their limit get one clock of slack while the option is on.

For 10BASE-T the option moves each line edge by 0 or 1 sample (12.5 ns), the same for both samplers. All six receive tests pass that way. That shift alone is ±6.25 ns of jitter, so `test_eth_rx_frames` adds only ±3.75 and ±5.75 ns of line jitter instead of ±10 and ±12; with ±10 ns on top, a frame is damaged. This is the receiver's known budget of ±12 ns ([design note](spec/eth_rtl_design.md)), not a new limit.

Not affected, because they drive the pins without a line function: `test_errors`, `test_link_rate_and_pins`, `test_load_readback`, `test_pio_link_b4`, `test_reset_and_sync` and `test_run_after_reset_word0_once`. The option says nothing about how often a synchronizer fails on silicon; no such rate has been worked out.
