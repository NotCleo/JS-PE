# Slide facts

Every number on the slides comes from this file. One fact per line: id, value, source file:line.
Baseline: final runs "as of 50c9b86" (2026-12-20, `src/` = tag `rtl-freeze`): gds 50610213595 (GL 191/191), sdf 50610217136, neteq 50610219945, power 50610223642, verify 50610209062, test 50610226424. Test counts since 2026-12-24: verify 51518109734, test 51518109739.
sdf, neteq and power read the Gate 2 netlist (gds 49389605957, same `src/`).
Sections are added before the slides that use them.

## Chip

- F001 | name Cleo, title "Cleo Programmable Protocol Emulator" | info.yaml:3
- F002 | top module tt_um_notcleo_jspe | info.yaml:14
- F003 | tiles 8x4 | info.yaml:11
- F004 | process IHP SG13 CMOS5L 130 nm (PDK ihp-sg13cmos5l) | README.md:20, .github/workflows/gds.yaml:27
- F005 | rated clock 50 MHz (clock_hz 50000000) | info.yaml:8, README.md:122
- F006 | Fmax estimate about 55.7 MHz from slack; 55.6 and 60 MHz layout runs failed setup | README.md:122
- F007 | 10BASE-T images run at 40 MHz | README.md:123
- F008 | 4 identical engines share one 512 x 16 program memory | README.md:339
- F009 | pin edge to pin change 3 to 4 clocks | README.md:12
- F010 | no silicon yet | README.md:14
- F011 | no silicon, no hardware result claimed | docs/LIMITS.md:9, docs/LIMITS.md:10
- F012 | 130 program rows in 16 families | README.md:13
- F013 | flexibility trial: 5 drawn protocols, 4 passed, LPC failed only the sigrok check | README.md:13
- F014 | sign-off baseline commit 50c9b86, 2026-12-20; test counts of 2026-12-24 | docs/LOG_INDEX.md:3, README.md:85

## Blocks

- F020 | 8 FIFOs, 4-entry byte FIFO each direction per engine | README.md:354
- F021 | 8 signal flags shared by engines and host | README.md:355
- F022 | one shared 32-bit LFSR for CRCs | README.md:356
- F023 | input pads: 2 flip-flops, optional 3-sample filter | docs/ARCHITECTURE.md:36
- F024 | 16 clean input levels go to all 4 engines | docs/ARCHITECTURE.md:37
- F025 | host link 3 pins: H_RX in, H_TX and H_RDY out | docs/ARCHITECTURE.md:22
- F026 | H_RX = ui_in[3], H_TX = uo_out[4], H_RDY = uo_out[5] | docs/ARCHITECTURE.md:67-69
- F027 | 10BASE-T RXD = uio_in[2] | docs/ARCHITECTURE.md:75
- F028 | host load and reads use a slot no engine uses | docs/ARCHITECTURE.md:23
- F029 | Ethernet receiver: bit clock, frame, CRC, ring in memory | docs/ARCHITECTURE.md:44
- F030 | SRAM macro RM_IHPSG13_1P_512x16, 45 309 um2 | README.md:132

## ISA

- F040 | 16-bit instructions, 6 formats, 67 instructions, 15 configuration registers | README.md:369, docs/ISA_REFERENCE.md:3
- F041 | E: guard yes; pin actions on up to 2 logical pins, shin, loop field; 1 clk | docs/ISA_REFERENCE.md:23
- F042 | JP: guard yes; jhi, jlo, +/-64 words; 1 clk | docs/ISA_REFERENCE.md:24
- F043 | JF: no guard; jmp and 24 conditional flag jumps; 1 clk | docs/ISA_REFERENCE.md:25
- F044 | GM: guard yes; mov, stream, timer, control, event; 1 clk | docs/ISA_REFERENCE.md:26
- F045 | IM: no guard; li, lih, add #, cmp #; 1 clk | docs/ISA_REFERENCE.md:27
- F046 | RX: no guard; 12 ALU ops, jmpa, call, ld, st, wcfg, rcfg; 1 clk, ld 2 to 5, st 1 to 4 | docs/ISA_REFERENCE.md:28
- F047 | next instruction armed 1 clk later if prefetched, else 2 to 5 clk | docs/ISA_REFERENCE.md:7
- F048 | 1-word prefetch and jump folding in rtl-freeze (D018, D025); D438 removed only pfm mode | docs/DECISIONS.md (D018, D025, D438)
- F050 | example line `@tick : p0 <- 0` (start bit) | docs/spec/programs/uart_tx.s:94
- F049 | 16 guards: always, tick, tock, hrx, htx, c0, c1, never, rise p0 to p3, fall p0 to p3 | docs/ISA_REFERENCE.md:51-58

## Sign-off (gds 50610213595 unless noted)

- F060 | setup slack 2.059 / 6.194 / 6.045 ns (slow / typ / fast) | README.md:118-120
- F061 | hold slack 0.601 / 0.283 / 0.104 ns (slow / typ / fast) | README.md:118-120
- F062 | total negative slack 0 in every corner | README.md:114
- F063 | placed area 41.1 % of core, macro included, limit 60 % | README.md:22, README.md:130
- F064 | 33 473 standard cells, 2 573 flip-flops | README.md:131
- F065 | synthesized 20 698 cells, 314 383 um2 plus macro | README.md:133
- F066 | DRC 0, LVS 0 differences, antenna 0, precheck pass | README.md:160-163
- F067 | IR drop hand estimate 4.2 % worst (VDD + VSS), limit 5 %; PSM 0.38 mV, rails and vias only, optimistic | README.md:164
- F068 | power typ 50 MHz: 10.78 mW idle, 11.32 mW UART + SPI (power 50610223642, Gate 2 netlist) | README.md:24
- F069 | idle costs 95 % of busy, no clock gating | README.md:154
- F070 | GL 191/191, random power-up, 8 shards | README.md:172
- F071 | SDF slow corner 10 of 10, 0 violations, margins 8.492 ns setup, 0.810 ns hold (sdf 50610217136) | README.md:171
- F072 | netlist equivalence 2 691 + 18 functions, 20 of 20 netlist mutants caught (neteq 50610219945) | README.md:28, README.md:170

## Tests (verify 51518109734, test 51518109739)

- F080 | 4 085 assembler and simulator tests pass | README.md:25
- F081 | 193/193 system tests at RTL, 15 of them trial tests; 65 block tests | README.md:26, README.md:85
- F082 | 232 formal properties, 329 covers, 15 blocks | README.md:27, README.md:173
- F083 | 327 of 332 mutants caught, 5 equivalent (run 50354262902) | README.md:689

## Requirements and why

- F100 | brief: UART, SPI, I2C first; low-speed USB and 10 Mbit Ethernet stretch; at most 8x4 tiles | README.md:93
- F101 | deliverables: RTL, tests, passing GDS and precheck, arch and ISA docs, assembler, programs, verification write-up; GL strongly recommended | README.md:94
- F102 | judging: flexibility first, protocols not designed in | README.md:95
- F103 | AI allowed if the write-up says how it was used | README.md:93
- F104 | deliverables due 2027-01-18 | docs/spec/REQUIREMENTS.md:39
- F105 | 24 digital pins, 3.3 V, no analog pads, no on-chip pull-ups | docs/spec/REQUIREMENTS.md:19
- F106 | fixed hardware per family serves only planned protocols; one CPU runs out of reaction time; eFPGA did not fit the area | docs/WRITEUP.md:28
- F107 | differs from programmable I/O blocks: guard : operation, latched events, time-division fetch with proven bounds, 4 engines share memory, formal sign-off | docs/DESIGN_RATIONALE.md:5
- F108 | reaction 3 to 4 clk + pad whatever the protocol | docs/DESIGN_RATIONALE.md:29
- F109 | when Cleo helps: case 3 line parts but no IP, case 4 needs a breakout Pmod too | diagrams/DIAGRAMS.md:87
- F110 | flexibility trial: 5 protocols, 72 hours each, pass rules published before the draw | README.md:558
- F111 | trial words/engines: TDM 59/2 PASS, LPC 144/2 FAIL, EM4100 66/2 PASS, Qi 85/2 PASS, Maple 138/1 PASS | README.md:562-566
- F112 | trial took about 3 h 50 min, no frozen file changed | README.md:568
- F113 | RTL changed 3 times after 18 Nov freeze: D109 reset fix, D249 feeder, 10BASE-T RX block | README.md:556

## Engine and timing

- F120 | sequencer: IR, prefetch PF, PC, link L, decode, guard mux, 2 condition cells, 2 watchers | docs/ARCHITECTURE.md:94
- F121 | timer: T, P, C, 8-bit fraction, prescaler 1/16/256, tick and tock | docs/ARCHITECTURE.md:96
- F122 | shifter: S 1 to 16 bits, counter N, taps B, parity, run length, LFSR step, auto push/pull | docs/ARCHITECTURE.md:97
- F123 | ALU: R0 to R2, 16-bit add, sub, logic, shift by one, address adder | docs/ARCHITECTURE.md:95
- F124 | logical pins p0 to p3, 32 sources, edge detect, follow | docs/ARCHITECTURE.md:98
- F125 | micro-loop: SPI byte is one held instruction pair | docs/ARCHITECTURE.md:169
- F126 | worked example: pad rises clock 0, guard true clock 2, p1 = 1 clock 3, output pad clock 4 | docs/ISA_REFERENCE.md:148
- F127 | worked example: grant clock 5, memory word 0xC07D clock 6, grant clock 9, 0x2808 clock 10, rise prefetched clock 11 | docs/ISA_REFERENCE.md:153
- F128 | reaction 3 to 4 clocks = 60 to 80 ns at 50 MHz plus pads | docs/ISA_REFERENCE.md:163
- F129 | default slot map 0xE4: slot s owned by engine s, one slot per engine every 4 clk | docs/spec/ARCH.md:81
- F130 | next instruction: prefetched 1 clk; fetch 2 to 5 clk default map, 2 clk solo | docs/ARCHITECTURE.md:183
- F131 | unconditional jmp in prefetch buffer: 0 clk (folded) | README.md:620
- F132 | rel7 = label - (PC + 1), -64 to +63 | README.md:480
- F133 | ISA_REFERENCE states JP range as +/-64 words (rel7 is -64 to +63) | docs/ISA_REFERENCE.md:24

## Design decisions

- F140 | 4 reactive engines, guard : operation (D009, D017); rejected bit lanes, one CPU, eFPGA | README.md:495
- F141 | strict time-division fetch, 1-word prefetch, jump folding (D018, D025); rejected fixed priority | README.md:496
- F142 | latched events, second sets OVR (D019); rejected unlatched | README.md:497
- F143 | generic shifter taps, one shared LFSR (D013, D029); rejected per-protocol coders | README.md:498
- F144 | one owner per pad, enable by host only (D014, D033); monitor cannot drive, a_safe proven | README.md:499
- F145 | 3-pin UART-style host link, push model (D001, D011, D031); rejected SPI host link | README.md:500
- F146 | static arming bound in assembler (D054, D100); rejected simulation only | README.md:502
- F147 | pads load registered pin state (D081): slow corner failed by 1.17 ns, +1 clk | README.md:503

## ISA tools and UART example

- F150 | UART TX default program 8 words | README.md:487
- F151 | UART TX code excerpt (idle, tsync, pull, start, loop, stop, jrx, jmp) | README.md:579-588
- F152 | assembler prints 8 words, 1 engines, 1 deadlines ok | README.md:591
- F153 | example bytes Hello = 48 65 6c 6c 6f at 1 Mbaud on uo_out[0] | README.md:605
- F154 | gen_isa.py makes sw/isa_def.py and src/jspe_isa.vh; formal check fv_seq_dec.v proves decoder | docs/ISA_REFERENCE.md:3
- F155 | isa_card.py generates tables, figure, card; --check fails on any difference | README.md:369

## Protocols

- F160 | UART TX >= 11 clk/bit, 4.5 Mbaud; 1 Mbaud tested RTL and GL | README.md:626
- F161 | UART RX 3.3 Mbaud 8N1 | README.md:627
- F162 | SPI controller 6.25 MHz SCK | README.md:628
- F163 | SPI target 4 MHz | README.md:629
- F164 | I2C controller 0.83 MHz; 100 and 400 kHz to the standard | README.md:630
- F165 | I2C target 400 kHz | README.md:631
- F166 | CAN 2.0A/B 1 Mbit/s | README.md:632
- F167 | USB LS 1.5 Mbit/s, 32 clk/bit at 48 MHz | README.md:633
- F168 | 10BASE-T 10 Mbit/s, 4 clk/bit at 40 MHz | README.md:634
- F169 | JTAG / SWD probe 6.25 / 8.3 MHz | README.md:637
- F170 | SPI monitor 12.5 MHz SCK, simulation only | README.md:638
- F171 | all rates from simulation | README.md:641
- F173 | OpenOCD JTAG and SWD on RTL: IDCODE, memory read and write (run 49590575074) | README.md:733
- F174 | Linux enumerates USB LS over USB/IP on the ISS (run 48482964318) | README.md:734
- F175 | Linux ARP over TAP on RTL: REACHABLE, arping reply (run 49995903953) | README.md:735
- F176 | CAN program 128 words | README.md:515
- F177 | bridges: UART RX to SPI TX via memory ring; I2C target to UART TX | README.md:796
- F178 | fault injection: -D FAULTS=1 builds of uart_tx, i2c_tgt, spi_tgt, can | README.md:842
- F179 | monitor: all pads disabled, cannot drive the bus | README.md:857
- F180 | measurement: pulse widths +/-1 clk, frequency <= 7.1 MHz | README.md:832
- F181 | scenario YAML runs on ISS and RTL in CI; board backend not run | README.md:860
- F182 | UART sequence steps | diagrams/DIAGRAMS.md:671
- F183 | SPI controller sequence steps | diagrams/DIAGRAMS.md:715
- F184 | I2C controller sequence steps | diagrams/DIAGRAMS.md:800
- F185 | USB LS device sequence steps; reply about 3 bit times after token (USB allows 6.5) | diagrams/DIAGRAMS.md:1086
- F186 | 10BASE-T TX steps: feeder to E0 FIFO, 50 ns half-bits on TXP/TXN | diagrams/DIAGRAMS.md:1130
- F187 | 10BASE-T RX steps: both clock edges, 8 samples/bit at 40 MHz, ring words 294 to 421, flag rxg | diagrams/DIAGRAMS.md:1172
- F188 | program load steps (SYNC, CLK, RST, REG, WRMEM, RDMEM, EXEC, PAD enable, RUN) | diagrams/DIAGRAMS.md:248
- F189 | system lockstep steps: 24 pad bits compared every clock | diagrams/DIAGRAMS.md:1903

## Verification

- F200 | coverage line 186/188, branch 568/570, expression 1 247/1 261, toggle 10 936/11 470 (local make cov, b3cea74, 167 system + 65 block) | README.md:690
- F201 | 704 slow tests more; 4 789 assembler/simulator tests in all | README.md:684
- F202 | engine lockstep 6.24 M clocks, 312 seeds | README.md:710
- F203 | random regression 200 seeds, 27.9 M clocks, no divergence | README.md:712
- F204 | sigrok 361 of 373 pass, 12 failures root-caused; CAN 14/15, I2C 37/37, SPI 182/182, UART 47/48 | README.md:716
- F205 | X start-up: 3 of 167 Gate 2 tests fail, X pessimism of cell models | README.md:552
- F206 | formal engines k-induction, PDR | README.md:714
- F207 | bound vs sweep: 0 violations over 4 slot maps x 4 phases | README.md:700
- F208 | what each method misses (blind spots) | README.md:738
- F209 | D109 reset bug: RUN after reset without EXEC ran word 0 twice; caught by formal | docs/ai/LLM_FAILURES.md:27
- F210 | CAN resync fix ignored later edges; caught by author requiring a test (D521, D524) | docs/ai/LLM_FAILURES.md:25
- F211 | SWD target lacked overrun mode; caught by OpenOCD interop (D527) | docs/ai/LLM_FAILURES.md:26
- F212 | green sign-off run had 15 slew and 2 cap violations; caught in review (D369, D436) | docs/ai/LLM_FAILURES.md:16
- F213 | static bound unsound 3 times; caught by exhaustive sweeps (D294, D297) | docs/ai/LLM_FAILURES.md:17
- F214 | 2 block tests failing unnoticed, CI did not run them; caught by coverage run (D284, D285) | docs/ai/LLM_FAILURES.md:30
- F215 | SRAM LVS misdiagnosed, macro dropped 9 days; human asked for retry (D062, D128) | docs/ai/LLM_FAILURES.md:13
- F216 | prefetcher planned 6k, built 10.7k um2, failed slow setup -1.215 ns; caught by CI (D438) | docs/ai/LLM_FAILURES.md:14
- F217 | GL CI in one job, cancelled after 7 h 19 min; sharding after (D446) | docs/ai/LLM_FAILURES.md:15
- F218 | 25 failures listed, 6 false claims | README.md:964

## Physical and flow

- F220 | core 1 208 170 um2; placed 497 059 um2 = 41.1 % | README.md:129, README.md:130
- F221 | 8.76 mW typical, 10BASE-T receive at 40 MHz | README.md:142
- F222 | layout caption: SRAM bottom left, logic middle, fill cells right | README.md:48
- F223 | SRAM macro placed at (3.36, 18.9), orientation FS | src/config.json:95
- F224 | CLOCK_PERIOD 20 ns | src/config.json:20
- F225 | PL_TARGET_DENSITY_PCT 60 | src/config.json:16
- F226 | hold slack margins 0.1 ns (placement), 0.05 ns (global route) | src/config.json:23
- F227 | repair max slew and cap 50 % | src/config.json:35
- F228 | repair max wire length 200 | src/config.json:40
- F229 | SDC: LibreLane default, no hand-written SDC | README.md:182
- F230 | TT action ttihp27a = LibreLane 3.1.0rc1 (Gate 2 run) | docs/ARCHITECTURE.md:225
- F231 | flow step folders 00_PDK to 29_TT_PRECHECK | files/README.md:5
- F232 | KLayout DRC on, Magic DRC off | src/config.json:135

## How it was built

- F240 | repo map | README.md:259
- F241 | 19 Verilog-2005 modules, one per file | README.md:181
- F242 | test: push, paths src, test, sw, programs, host | .github/workflows/test.yaml:5
- F243 | verify: swtest, formal, swtest_summary jobs | .github/workflows/verify.yaml:2
- F244 | gds: gds, precheck, gl_test, gl_summary, viewer; started by hand for sign-off (D480) | .github/workflows/gds.yaml:8
- F245 | sdf, neteq, power read the Gate 2 netlist | .github/workflows/neteq.yaml:2
- F246 | interop: OpenOCD JTAG/SWD on RTL, USB/IP, ARP | .github/workflows/interop.yaml:2
- F247 | freeze: src/ and info.yaml equal tag rtl-freeze | .github/workflows/freeze.yaml:3
- F248 | full: slow tests, RND2, random chip, engine lockstep; manual or schedule | .github/workflows/full.yaml:2
- F249 | docs: doc_lint and docs checks on docs changes | .github/workflows/docs.yaml:6
- F251 | hardcaml: builds translation, prints Verilog; no tests | .github/workflows/hardcaml.yaml:2
- F252 | author: requirements, rules, architecture, 65 logged decisions (rule: docs/AI_USAGE.md:70), pushes and CI, evidence review | README.md:942
- F253 | stage timeline with models (Opus 5.5, Fable 5.2, Sonnet 5.5; Haiku 5.5 subagents) | README.md:946
- F254 | Haiku 5.5 subagents ran tests and fetched pages | README.md:960
- F255 | 372 of 751 commits on main (20 Nov to 20 Dec) Opus co-author, 283 Sonnet | README.md:960
- F258 | RP2350 code ran only against simulations | docs/LIMITS.md:11
- F259 | 4-clk-per-bit link: RP2350 side only in PIO emulation | docs/LIMITS.md:12
- F260 | no silicon; every result simulation, proof or layout | docs/LIMITS.md:9
- F261 | more than 50 MHz not claimed; faster layout targets failed | docs/LIMITS.md:19
- F262 | 10BASE-T only in simulation; Pmod not built | docs/LIMITS.md:30
- F263 | USB only in simulation; USB full speed not feasible (4 clk/bit, needs 14) | docs/LIMITS.md:38
- F264 | RMII needs a new bit every clock | docs/LIMITS.md:47
- F265 | assembler check for two CRC users: after submission | docs/LIMITS.md:49
- F266 | demo board script written, not yet run | README.md:196
- F267 | 512 words shared, one CRC unit | docs/LIMITS.md:48

## Pins and host link

- F270 | default pins: host link ui_in[3], uo_out[4], uo_out[5] fixed; UART uo_out[0]/ui_in[7]; SPI uio[0..3]; I2C uio[6], uio[5]; CAN uio[4]; WS2812 uo_out[2]; Manchester uo_out[3]/ui_in[4]; 10BASE-T uio[0..2] | README.md:879-893
- F271 | only host link pins fixed; others set by program at load | README.md:916
- F272 | UART, SPI with one chip select and Manchester need no part; I2C needs 2 pull-ups to 3.3 V, 4.7 kΩ at 400 kHz; 3.3 V, no on-chip pull-ups, only uio open drain | README.md:211, README.md:215
- F273 | 10BASE-T Pmod: line driver, 1 kΩ pull-downs, comparator with hysteresis, RJ45 with magnetics; designed, not built | README.md:251
- F274 | host link: 8N1, 16 clk/bit after reset, 8 or 4 via LINK: 3.125 / 6.25 / 12.5 Mbaud at 50 MHz | docs/HOST_INTERFACE.md:11
- F275 | H_RDY 0 = ready; host buffers H_TX (>= 4 KB ring) | docs/HOST_INTERFACE.md:13
- F276 | image records CLK, RST, REG, MEM (<= 256-word chunks + read-back), EXEC, RUN | docs/HOST_INTERFACE.md:90
- F277 | SYNC reply ESC 0xC4 + ID 0x4A10 | docs/HOST_INTERFACE.md:46
- F278 | pads enabled only after initialisation | docs/HOST_INTERFACE.md:94
- F279 | glossary | README.md:1047

## Conflicts

- JP/JF jump range: docs/ISA_REFERENCE.md:24 says "+/-64 words"; README.md (F132) says rel7 = label - (PC + 1), -64..+63. Same encoding seen from PC (-63 to +64) or PC + 1 (-64 to +63); not a number conflict. Slides use "-64 to +63 from PC + 1".
- Resolved: README.md:955 (stage 13) said "prefetcher (later removed)"; it now says the pfm mode was removed and the 1-word prefetch stays (D018/D025), as F048.
- Resolved: "65 logged judgement calls" (F252) is the docs/AI_USAGE.md:70 rule ("user decision", "user request" or "approved", minus D273, D294, D438) at cab1038; the earlier recount of 55 left out "user request". scripts/doc_lint.py recounts it and checks the number in README, AI_USAGE, WRITEUP, F252 and the slides (D556).
- Stage dates: docs/AI_USAGE.md:21 gives stages 0 to 9 as one block, 14 to 20 Nov; slides show one row for it.
