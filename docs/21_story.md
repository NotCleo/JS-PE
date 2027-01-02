# How the project went

The whole project in time order: what we did, why, what we had not thought of yet, and where we had to go back.

- "We" is our team. "Claude" is the language model that wrote most of the code.
- Dates are 2026. D numbers are rows in [22_decisions.md](22_decisions.md); B numbers are rows in [23_bugs.md](23_bugs.md).
- "Back" in the last column marks a return to an earlier step.
- Sources: the decision log, the [prompts](ai/prompt-list/prompts.md), the git history, the [CI runs](24_log_index.md#all-ci-runs) and the [AI usage page](20_ai_usage.md).

- [1. Who decided what](#1-who-decided-what)
- [2. Start and architecture](#2-start-and-architecture)
- [3. First RTL, first layouts, first freeze](#3-first-rtl-first-layouts-first-freeze)
- [4. Memory macro, Ethernet and many protocols](#4-memory-macro-ethernet-and-many-protocols)
- [5. Final RTL, sign-off and the trial](#5-final-rtl-sign-off-and-the-trial)
- [6. Documents and release](#6-documents-and-release)
- [7. What we would do earlier next time](#7-what-we-would-do-earlier-next-time)

## 1. Who decided what

| Topic | Our team | Claude |
|---|---|---|
| Requirements | wrote the limits: pins, clock, rates, area | put them in one list and asked what was missing |
| Architecture | chose candidate B and changed its memory access and events | drew up three candidates with costs |
| Instruction set | cut five instructions, asked for numbers before choosing 8 or 16 bit | designed the formats, wrote the spec |
| Area and timing | set the 60 % ceiling, stopped layout tuning, kept 50 MHz | measured, proposed fixes |
| RTL, tools, tests, proofs | read results and reviews, answered open questions | wrote them |
| Verification | asked for planted errors, lint, equivalence and full gate level | proposed and built the methods |
| Freeze and release | every freeze, merge and tag | prepared them |

## 2. Start and architecture

| # | When | What we did | Why | Did not consider yet | Went back / problem |
|---|---|---|---|---|---|
| 1 | before 14 Nov | Read the brief and the Tiny Tapeout template. | To know the limits: 24 pins, 8x4 tiles, one clock. | How much of the die the layout flow itself needs. | - |
| 2 | before 14 Nov | Studied small processors, the programmable IO of the RP2350, and how UART, SPI, I2C, CAN and USB work on the wire. | A chip for unknown protocols must fit what protocols share: edges, bit times, shifting. | Protocols faster than an instruction per bit. | - |
| 3 | before 14 Nov | Planned the phases with Claude in a chat: rules file, phase commands, two subagents. | A model forgets; files do not. Every session starts from the same rules. | That the plan itself needs checks: the chat made 7 of the logged mistakes. | [B66](23_bugs.md#b66) to [B72](23_bugs.md#b72) |
| 4 | 14 Nov | Created the repository. Claude turned the brief into requirements; we answered its open questions (D001 to D008). | Decide the hard limits before any design. | Who watches CI. | The docs check was red from the first push ([B91](23_bugs.md#b91)). |
| 5 | 14 Nov | Claude drew up three architectures: lanes, guarded engines, one event CPU. | Compare before choosing. Generality counted most. | Real cell sizes: the first counts were by hand. | The flop memory cost more than guessed (D015). |
| 6 | 15 Nov | We chose B, four guarded engines, and changed two things: fixed memory time slots, and events that are stored (D017 to D019). | Fixed slots make the slowest case computable. Stored events mean a busy engine loses no edge. | A stored event can also be old. | Old events caused faults the next day (step 9). |
| 7 | 15 Nov | Wrote the full spec, the instruction set and eight programs on paper. | Paper programs show missing instructions for free. | Nothing had run yet. | - |
| 8 | 16 Nov | A fresh session attacked the spec. We removed five instructions and set the area limit in cell area (D048, D051). | The author of a text does not see its gaps. | - | 18 findings, 3 of them high. The area budget was 2 times too low. |
| 9 | 16 Nov | Assembler and simulator (ISS), before any RTL. Ran the paper programs against separate bus models. | Find spec errors while a fix costs one line. | That the assembler's own timing bound could be wrong. | Back to the programs: 26 of 84 SPI target cases failed on old events (D055). The bound was too short (D054). |

## 3. First RTL, first layouts, first freeze

| # | When | What we did | Why | Did not consider yet | Went back / problem |
|---|---|---|---|---|---|
| 10 | 16 Nov | Sent a small design with the IHP SRAM macro through the whole layout flow. | A layout surprise is cheap before the RTL exists. | How the power grid meets a macro. | Runs 1 and 2 failed at the supply check, run 3 at LVS. Back to a memory of flip-flops (D062). |
| 11 | 16 Nov | Limited ourselves to 60 % of the core area, the ceiling for all later choices (D063). | The router and the timing repair need the free space. | The flop memory takes a large part of it. | Run 4 passed. |
| 12 | 16 to 18 Nov | RTL block by block, each with tests first and in step with the ISS. | One block at a time keeps an error close to its cause. | Faults in the glue between blocks. | The host link was larger than planned; we raised its limit (D079). |
| 13 | 18 Nov | Joined the blocks. The system test compares all 24 output bits with the ISS in every clock. | A protocol test forgives small shifts. A bit compare does not. | The path from a pin through an engine to a pad in one clock. | Layout missed the slow corner by 1.17 ns. Back to the spec: pads one clock later (D081). |
| 14 | 18 Nov | Layout run 5 passed at 57.7 % of the core. We froze the area (D083). | Any growth could break routing. | - | - |
| 15 | 18 Nov | A session that had not written the RTL reviewed all of it. Added random programs on the full chip. | Reading and random input find what planned tests skip. | Reviews do not find everything: a reset fault stayed. | 12 small findings, no RTL change (D084 to D086). |
| 16 | 18 to 19 Nov | UART, SPI and I2C on the full chip, then the first RTL freeze. | The three required protocols come first. | - | Two test limits did not match the design and were restated from measurements (D093, D095). |
| 17 | 19 Nov | First protocols that were not designed in: WS2812, Manchester, then CAN. | This is what the chip is for. | - | A program showed that the static bound was unsound. Back to the assembler (D100). |
| 18 | 19 Nov | Four attempts to write CAN in one reply produced no file. | - | A reply has a size limit. | New rule: design note first, then small steps ([B20](23_bugs.md#b20)). |
| 19 | 19 to 20 Nov | Formal proofs per block, then planted errors to test the proofs. | Tests try some states, a proof covers all. A proof that cannot fail is worth nothing. | Proofs of the memory, the ALU and the timer over long runs. | A proof found a reset fault: word 0 ran twice. RTL fix after the freeze (D109). |
| 20 | 19 to 20 Nov | Tried two flow settings to save area. | 57.7 % left little room. | Smaller cells are slower. | Slow corner missed by 4.98 ns and 0.50 ns. Back to the settings of run 5 (D119 to D121). |
| 21 | 20 Nov | Gate-level simulation of the finished netlist. | The layout tools could change the logic. | Time: 45 tests took hours. | Skipped tests had been printed as passed. Back: all 45 ran (D123). |
| 22 | 20 Nov | Cleaned up, wrote the first README, joined the history into one commit. | One clean start. | Later we wanted the first days back. | Early commits are no longer public. |

## 4. Memory macro, Ethernet and many protocols

| # | When | What we did | Why | Did not consider yet | Went back / problem |
|---|---|---|---|---|---|
| 23 | 24 to 25 Nov | We asked for a second try with the SRAM macro, two layout runs at most (D124). | 128 words were full with CAN. | That the first diagnosis was wrong. | The pins had never been connected; the names were fine (D128). First run failed the precheck, second passed (D130, D131). |
| 24 | 25 Nov | SRAM build became the chip: 512 words, 37.9 % of the core. | Four times the program space in less area. | - | Nine days on the small memory were not needed ([B16](23_bugs.md#b16)). |
| 25 | 25 Nov | USB low speed, bridges, fault injection. Added a lint for values read before they are written (D203). | Some state has no reset; a test can pass by luck. | Programs sharing memory. | The fault words lay on top of the bridge data. Back to one memory map for all (D209). |
| 26 | 26 Nov | Monitors, meters, a fast host link, a scenario runner. Checked our model of the RP2350's IO against two others (D220). | Our program and our model could share one mistake. | - | A review found a silent wrong bit in the SPI monitor (D218). |
| 27 | 27 to 29 Nov | JTAG, SWD, PS/2, MDIO, MII. | Debug and PC protocols widen the claim. | The overrun mode that real debuggers use. | Found two weeks later with OpenOCD (D527). |
| 28 | 30 Nov | Dropped a planned Ethernet block. Built a small memory feeder instead, and proved the rest unchanged (D247 to D249). | The feeder serves any fast sender, not one protocol. | Receiving Ethernet. | Back to this question on 7 Dec (step 34). |
| 29 | 30 Nov | Put tests and proofs in CI, and a check that documents match their sources (D256, D257). | A result that holds on one laptop is not a result. | The block tests: CI did not run them. | Two block tests had been broken unnoticed (D285). |
| 30 | 1 Dec | Six layout trials for a faster clock or more margin. We kept 50 MHz and froze the settings (D277 to D280). | To learn if 55 or 60 MHz is possible. | - | None passed. The sweep hit limits of the main path. |
| 31 | 2 Dec | Random traffic for every program, and a coverage report. | Planned tests use tidy values. Coverage shows what nobody tested. | - | Coverage exposed the broken block tests. Our own tests showed one more gap in the bound (D294, fixed in D297). |
| 32 | 2 to 7 Dec | Protocol families: UART, I2C, SPI, sensors, audio, automotive. A review after each one. | One chip, many programs. | - | The reviews found real faults in most families ([B40](23_bugs.md#b40) to [B43](23_bugs.md#b43)). |
| 33 | 5 to 7 Dec | Read the violation counts of a green layout run. | A green run is not a sign-off. | That the slew check was switched off in the flow. | 15 slew violations. First fix failed (D369). An update of the tools broke the build; power grid rebuilt (D370). |

## 5. Final RTL, sign-off and the trial

| # | When | What we did | Why | Did not consider yet | Went back / problem |
|---|---|---|---|---|---|
| 34 | 8 Dec | Added a 10BASE-T receive block and a longer prefetch mode for 57 MHz (D421 to D426). | 10 Mbit/s leaves 4 clocks per bit: too fast for a program. | The effect of the prefetcher on the normal 50 MHz path. | Moving the SRAM to the middle failed twice in routing (D430). |
| 35 | 8 to 9 Dec | Six layout runs in a row with the prefetcher, all red. | To save the plan. | - | Slow corner missed by 1.2 ns. Back: 20 commits removed, receive block kept (D438). |
| 36 | 8 Dec | Fixed the rules, the pool and the draw date of a trial with protocols nobody chooses (D442). | Our own choice of examples proves little. | How a decoder can fail a correct signal. | - |
| 37 | 7 to 8 Dec | Compared pads with the sigrok decoders. Measured timing margins of the receivers (D420, D443). | A decoder by others does not share our reading of a protocol. | - | The margin plot showed a gap in the CAN receiver. The first fix brought a new fault (D521, D524). |
| 38 | 10 Dec | OpenOCD and Linux talk to the simulated chip. | A real partner does what no model thinks of. | - | SWD lost real sessions on a wait. Program fixed (D527). |
| 39 | 10 Dec | Gate level starts from random values, not from "unknown" (D439, D441). | Silicon starts with real zeros and ones. | - | The "unknown" values had shown errors that were not there. |
| 40 | 10 to 14 Dec | Gate-level job reached the 6 hour limit of CI. Split it in shards (D446). | Results must arrive the same day. | - | More than 14 hours of runs lost. |
| 41 | 15 Dec | A review by several agents of the final RTL, then the merge and the last freeze (D447 to D450). | Last chance for a change. | - | One equivalence check had compared a constant with itself. Removed and proven another way (D447). |
| 42 | 15 Dec | Linux finds the chip by ARP over a virtual network. | Tests send and receive together. | - | Linux gives up after 3 s; the simulation needs longer. Its timer was raised (D451). |
| 43 | 15 to 16 Dec | Power from real activity, simulation with real delays, proof that netlist equals RTL (D453 to D455). | Each closes a gap of gate level: power, timing, untested paths. | - | Two errors in the test bench, none in the chip ([B51](23_bugs.md#b51), [B52](23_bugs.md#b52)). |
| 44 | 17 to 18 Dec | A public random beacon drew five protocols out of 25. 72 hours for each. | The hardest test of the main claim. | - | Four passed. LPC failed the sigrok rule and stays a fail (D541). |
| 45 | 17 to 19 Dec | Reviews of host code, scripts and CI. More proofs (D465 to D478). | The checks need checks. | - | `make lint` had always reported success (D469). Three tests had never run (D542). |

## 6. Documents and release

| # | When | What we did | Why | Did not consider yet | Went back / problem |
|---|---|---|---|---|---|
| 46 | 20 Dec | Translated the RTL to Hardcaml. | A second form of the design, readable by OCaml users. | Whether it is really equal. | Proven equal on 25 Dec, with 57 planted errors found (D576). |
| 47 | 20 to 22 Dec | Numbered diagrams, README for judges. | A chip nobody understands convinces nobody. | - | A document cited a check that nothing ran. The check was built (D547). |
| 48 | 24 Dec | Cycle counts for 303 scenarios, power for 286. Tests of the two uses in the brief (D563 to D571). | Numbers for each option, not one average. | - | Three scenarios used the one CRC unit twice (D567). A reload left old pads driven (D571). |
| 49 | 24 Dec | Tagged submission-v1 with all final runs green (D574). | A fixed version to fall back on. | - | - |
| 50 | 25 to 26 Dec | Merged 24 small pages, shortened the README, built a start guide and a container for every platform. | One place per question. | - | The README went from 1 060 lines to 426, then was written again (D577, D581). |
| 51 | 27 Dec | This page, the [bug list](23_bugs.md) and the [log of all CI runs](24_log_index.md#all-ci-runs). | To show the path, not only the result. | - | - |

## 7. What we would do earlier next time

- Prove a cause on the layout data before giving up a part. The memory macro cost nine days.
- Run every test in CI from the first day, and stop when a run is red.
- Make each new check fail once on purpose before trusting it.
- Talk to a real partner program, such as OpenOCD, before calling a protocol done.
- Test a speed option on the normal path first, then build the rest of it.
