> Historical handoff file, see [docs/ai_usage.md](docs/ai_usage.md).

# PROGRESS (handoff file; keep ≤15 lines above the ledger; overwrite, don't append history)

Status 2026-12-25: design, verification, trial, write-up, diagrams and ISA card done and merged; tag `submission-v1` = 6fdf0da (D574); after it a polish round (D575), the Hardcaml equivalence proof (D576), the README trim (D577), slides removed (D578), punctuation and the files/ index (D579). docs consolidation (D580). README rewrite open for review (D581). Older status notes: `git log -p PROGRESS.md`.

- 2026-12-24 (PR #111): the competition's two uses as ISS + RTL tests (D570), load() without reset (D571), external parts table with 37 schematics and 39 wiring guides (D572), 3 SPICE plots (D573).
- 2026-12-24: GDS Explorer link and repository tree (D562); 303 scenarios (docs/scenarios, D563); cycle counts per scenario in docs/timing.md, ISS, five checked on the RTL with `make cycles-rtl` (D564, D565); power of 55 scenario workloads (+1 load workload, 8 check runs) for 286 scenarios at three corners, inputs from the ISS, netlist outputs equal on every clock (docs/power.md, D566, D567); waveforms of every scenario in the gallery.
- RTL: frozen at tag `rtl-freeze` (2387fee); `src/` and `info.yaml` on main equal it, checked in CI (freeze). Only a real bug reopens it, with a full GDS run and gate level again (D280).
- Gate 2 sign-off, GDS run 49389605957 (SRAM build, PDK e73adb4): 41.1 % of the core, setup +2.059 ns slow and hold +0.104 ns fast at 50 MHz, 0 slew / cap, DRC, LVS, antenna and precheck clean.
- Further sign-off, final runs on 50c9b86 against the Gate 2 netlist: netlist = RTL (neteq 50610219945), slow-corner SDF 10/10 (sdf 50610217136), power from activity 8.76 to 11.32 mW (power 50610223642).
- Tests: 193/193 system tests at RTL; gate level 193/193 (gds 51531819193, on tag submission-v1, D574), 65 block tests, 232 formal properties, 327 of 332 mutants caught, 5 equivalent; pytest counts and run ids: docs/misc.md.
- Interop in CI, all in simulation: Linux ARP over TAP, Linux USB over USB/IP, OpenOCD on JTAG and SWD (docs/verification.md).
- Flexibility trial: 4 of 5 drawn protocols PASS; lpc FAIL on criterion 5, the sigrok decoder (docs/protocols.md, D541).
- Hardware: no result claimed. Not run: silicon, RP2350 host code, Ethernet Pmod. Earlier board line withdrawn: FPGA work moved to tag archive/fpga-v1 (D557).
- Next: the final set on the final commit, then one pass over the count stamps and the tag submission-v2. Sources of every number: docs/log_index.md. Story: docs/writeup.md. Limits: docs/limits.md.
- 2026-12-26 (PR-7): README title, intro, tip box and datasheet table (D596, D599), folder guides (D597), no wrapped units in tables (D598), docs/misc.md (D600), one requirements.txt (D601).
- Diagrams (D548, folders numbered in D595): 68 diagrams in diagrams/, list in diagrams/README.md, scripts to start from in diagrams/template/, run ids in diagrams/gen/runs.py (50c9b86 runs); gallery https://notcleo.github.io/cleo-gallery/. ISA card (D550): scripts/isa_card.py, `--check` in make check and docs CI.
- Baseline (D549): final runs on 50c9b86 (gds 50610213595, GL 191/191; sdf 50610217136; neteq 50610219945; power 50610223642; verify 50610209062; test 50610226424). README rewritten for judges (PR #95).

## Area ledger (yosys cells and µm² from `make area LIB=…`; update after each block)
| module | cells | area µm² | cap µm² | note |
|---|---|---|---|---|
| tt_um_notcleo_jspe (skeleton, cmos5l typ lib) | 1 011 | 18 571 | - | Phase 5: link 967 / 16 668, pins 38 / 1 742, stub, top; + SRAM 45 309 |
| tt_um_notcleo_jspe (flop build, cmos5l typ lib) | 6 001 | 184 344 | 724 900 (core 60 %) | jspe_mem 4 990 / 165 756, link 969 / 16 690, pins 38 / 1 742; placed x1.2 ≈ 221k = 18.3 % of core |
| run 3 (SRAM build, flow) | 1 899 std cells, 219 FF | 29 640 std + 45 309 macro | - | utilisation 6.2 %, KLayout DRC 0, LVS fail (D062) |
| jspe_engine (sg13g2 typ lib, 2026-11-17) | 3 691 | 52 012 | 53 500 | caps as re-split in D070: seq 1 243 / 18 889 (cap 19 500), alu 1 099 / 12 374 (12 700), timer 504 / 8 192 (8 400), shift 453 / 6 621 (6 800), epins 299 / 5 122 (5 250), glue 98 / 815 (850); x4 = 208.0k; 378 flops (seq 160, timer 82, alu 48, shift 46, epins 42) |
| jspe_arb (sg13g2 typ lib, 2026-11-16) | 150 | 1 612 | 2 800 (budget 2 400) | 2 flops (slot counter); per mux bit a22oi + 3 nand3 + nand4 (26 bits ≈ 1 227 µm²); mux4-then-mux2 coding measured 1 789 (D071) |
| jspe_fifo (sg13g2 typ lib, 2026-11-16) | 137 (4x8), 151 (4x9) | 2 959 (4x8), 3 273 (4x9); x8 = 24 929 | 28 500 (budget 26 904) | 36 / 40 flops; shift register with the head in entry 0; pointer coding 3 121 / 3 420, shift-up with head AND-OR 2 706 / 2 997 (not adopted, D072) |
| jspe_sig (sg13g2 typ lib, 2026-11-16) | 57 | 862 | 2 200 with top and reset (budget 1 800) | 8 flops; ports `e_set` / `e_clr` (D073) |
| jspe_lfsr (sg13g2 typ lib, 2026-11-16) | 366 | 6 310 | 7 500 (budget 6 500) | 65 flops (3 066 µm²); write folded into the per-bit one-hot select; separate write mux 6 654, mux form 6 966 (D074) |
| jspe_pins (sg13g2 typ lib, 2026-11-18) | 750 | 17 545 | 22 000 (budget 19 000) | 196 flops (sync 32, filter 48, PAD config 92, pads 24); largest: mux4 110 (owner mux), a21oi 102 (D076) |
| jspe_link (sg13g2 typ lib, 2026-11-18) | 1 539 | 23 770 | 24 000 (D079) | 243 flops; first coding 1 636 / 26 728 / 290 flops, merges in D079; skeleton was 969 / 16 690 |
| **run 4 flow, flop build (43849101041)** | 12 940 std cells, 2 275 FF, 3 021 repair + 237 clock buffers | 262 373 placed (synth 184 344 → x1.42) | 724 900 | utilisation 21.7 %; setup WS 8.48 ns (slow) / 12.64 (typ); hold WS 0.097 ns (fast); LVS 0 err; Magic + route DRC 0; antenna 0; precheck 10/10 (KLayout DRC ok); GL 5/5; power 8.4 mW (typ); wire 686 mm |
| **full top, flop build (sg13g2 typ lib, 2026-11-18)** | 23 683 | 445 378 | 724 900 placed (core 60 %) | logic 283 273 + jspe_mem 162 106; engines 4 x 51 998, link 23 814, fifo x8 24 929, pins 17 625, lfsr 6 310, arb 1 612, sig 862, top 131; placed x1.42 ≈ 632.4k = 52.3 % |
| full top after D081 (sg13g2 typ lib, 2026-11-18) | 23 681 | 445 495 | 724 900 placed | epins 294 / 5 089 per engine (was 299 / 5 122); placed x1.42 ≈ 632.6k = 52.4 % |
| jspe_seq after D109 FP reset (sg13g2 typ lib, 2026-11-19) | 1 257 | 18 917.7 | 19 500 | was 1 250 / 18 883.1 measured the same day; +34.6 µm² per engine, x4 = +138 µm² |
| **run 5 flow, full top (44246474825, 2026-11-18)** | 42 044 cells (TT summary: 4 387 dfrbpq, 12 445 buf, 4 247 dlygate, 4 240 mux); metrics: 46 535 inst, 9 620 buffer, 6 627 timing-repair buffer, 4 242 hold buffer, 445 clock buffer + 168 clock inv | final std-cell area 697 098 (synth 445 495 → x1.56); TT summary utilisation 52.5 % | 724 900 | final utilisation 57.7 % of core 1 208 170; setup WS slow 1.562 / typ 8.390 / fast 12.307 ns, TNS 0; hold WS fast 0.070 / typ 0.240 / slow 0.548 ns, TNS 0; max slew 2 (slow corner, was 17), max cap 0 (was 9), max fanout 307 (not a signoff check); route DRC 0, Magic DRC 0, LVS 0 err, antenna 0 (53 diodes); precheck all ok; GL test pass; power 19.1 mW (typ); wire 2 148 mm |
| note: Metal4 cost of the SRAM all-column straps (retry only) | 32 straps x ≈ 6 tracks | - | - | ≈ 186 of 493 vertical Metal4 tracks (pitch 0.48) above the macro (≈ 38 % locally, full die height; ≈ 5 % of the die's 3 592) |
| **run 10 flow, SRAM build (45553919240; confirmed all green on main by 45591139824, 2026-11-25)** | std cells + 1 macro (RM_IHPSG13_1P_512x16) | 457.9k placed incl. macro | 1 208 170 core | 37.9 % (run 8 flop build 57.3 %); LVS 0, KLayout/route DRC 0, precheck pass; setup WS 2.68 / 9.08 / 12.66 ns, hold WS 0.602 / 0.284 / 0.105 ns (slow/typ/fast) |
| tt_um_notcleo_jspe + jspe_feed (sg13g2 typ lib, 2026-11-30, D249) | 19 108 | 288 402 + 45 309 macro | 1 208 170 core | jspe_feed 268 / 4 400; link + top glue +972; delta +5 372 vs D131 (user-requested feeder) |
| tt_um_notcleo_jspe, SRAM default build (sg13g2 typ lib, 2026-11-25, D131) | 18 802 | 283 014 + 45 309 macro | 1 208 170 core | `make area`; flop fallback `make area MEM=flop` 23 669 / 445 560 → −162.5k synthesized; formal top prove (a_rst, a_safe, h_en) still k=4 on the SRAM default |
| jspe_eth_rx incl. 2x jspe_eth_dpll + jspe_eth_crc, jspe_eth_smp (sg13g2 typ lib, 2026-12-08, D422) | 1 347 + 5 | 20 761 + 152 | 18 000 (D422 est.) | +2.9k over the estimate (flag at milestone); the two DPLLs ≈ 42 % of the cells (two samples per clock) |
