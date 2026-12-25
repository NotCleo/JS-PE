# Area

The placed design fills 41.1 % of the core of 8x4 tiles, with the SRAM macro counted in; the project's own limit is 60 %.
This page breaks that down by cell type, by module and by block of the layout.
Sources: the metrics of the GDS run in [files/06_FLOW_SCRIPTS](../files/06_FLOW_SCRIPTS/README.md), the synthesis reports in [files/07_SYNTHESIS](../files/07_SYNTHESIS/README.md) and `make area`.

- [1. Result](#1-result)
- [2. Cells by kind](#2-cells-by-kind)
- [3. Area per module](#3-area-per-module)
- [4. Cells per block after layout](#4-cells-per-block-after-layout)
- [5. SRAM macro](#5-sram-macro)
- [6. Measure it again](#6-measure-it-again)

## 1. Result

| Item | Value |
|---|---|
| Tiles | 8x4 |
| Die | 1 724.16 x 710.64 µm = 1 225 260 µm² |
| Core | 1 208 170 µm² |
| Placed standard cells | 451 751 µm² |
| SRAM macro | 45 309 µm² |
| Placed total | 497 060 µm² = **41.1 %** of the core (limit 60 %, D051); standard cells alone 38.8 % |
| Wire | 1 443 653 µm in total, longest net 989 µm, 213 691 vias |

Gate 2 run [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957); the final run repeats the numbers.

## 2. Cells by kind

| Kind | Cells | Area µm² |
|---|---|---|
| Logic, more than one input | 21 456 | 216 494 |
| Flip-flops | 2 573 | 126 048 |
| Timing repair buffers | 8 096 | 92 308 |
| Clock buffers and inverters | 446 | 11 918 |
| Inverters and one buffer | 892 | 4 928 |
| Antenna cells | 10 | 54 |
| **Standard cells** | **33 473** | **451 751** |
| Fill and decap cells | 74 055 | 709 341 |

- 3 206 of the timing repair buffers fix hold; none fixes setup.
- Fill and decap cells take the empty sites; they hold no logic and are not in the placed total ([files/21_FILLER_DECAP_INSERTION](../files/21_FILLER_DECAP_INSERTION/README.md)).
- Synthesis, before placement: 33 063 cells including 2 636 tie cells, 423 458 µm², 29.8 % of it flip-flops.

## 3. Area per module

Synthesized, not placed. Area: `make area LIB=<sg13g2 typ liberty>` (yosys + abc, typical corner, synthesized, not placed), run 2026-12-16 on commit `b3cea74` (`src/` = tag rtl-freeze), PDK e73adb4.

| Module | Instances | Cells (each) | Area µm² (each) |
|---|---|---|---|
| [tt_um_notcleo_jspe](../src/tt_um_notcleo_jspe.v) | 1 | 99 | 1 179 |
| [jspe_engine](../src/jspe_engine.v) | 4 | 98 | 815 |
| [jspe_seq](../src/jspe_seq.v) | 4 | 1 262 | 18 976 |
| [jspe_alu](../src/jspe_alu.v) | 4 | 1 099 | 12 462 |
| [jspe_timer](../src/jspe_timer.v) | 4 | 495 | 8 290 |
| [jspe_shift](../src/jspe_shift.v) | 4 | 482 | 6 815 |
| [jspe_epins](../src/jspe_epins.v) | 4 | 311 | 5 244 |
| [jspe_link](../src/jspe_link.v) | 1 | 1 546 | 24 519 |
| [jspe_pins](../src/jspe_pins.v) | 1 | 728 | 17 980 |
| [jspe_mem](../src/jspe_mem.v) | 1 | 2 | 5 |
| [jspe_fifo](../src/jspe_fifo.v) | 4 + 4 | 138 / 151 | 3 025 / 3 346 |
| [jspe_arb](../src/jspe_arb.v) | 1 | 150 | 1 616 |
| [jspe_lfsr](../src/jspe_lfsr.v) | 1 | 366 | 6 428 |
| [jspe_sig](../src/jspe_sig.v) | 1 | 65 | 934 |
| [jspe_feed](../src/jspe_feed.v) | 1 | 279 | 4 552 |
| [jspe_eth_rx](../src/jspe_eth_rx.v) | 1 | 828 | 14 501 |
| [jspe_eth_dpll](../src/jspe_eth_dpll.v) | 1 | 209 | 1 992 |
| [jspe_eth_crc](../src/jspe_eth_crc.v) | 1 | 112 | 2 645 |
| [jspe_eth_smp](../src/jspe_eth_smp.v) | 1 | 5 | 158 |

Totals: one engine 52 484 µm² (x 4 = 209 936); shipped SRAM build 20 698 cells / 314 383 µm² synthesized + the 45 309 µm² macro. After place and route (Gate 2, GDS run [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957)): 497.1k µm² placed including the macro = 41.1 % of the 1 208 170 µm² core (limit 60 %, D051); 33 473 standard cells (3 206 hold buffers, 8 096 timing-repair buffers), 2 573 flip-flops. Before Gate 2: 457.9k = 37.9 % (run [45553919240](https://github.com/NotCleo/JS-PE/actions/runs/45553919240), D131) and 38.7 % (run 47765044466). The macro failed LVS in run 3 because pdngen left its supply pins unconnected (D128); a macro power grid on all 40 supply columns fixed it (D128–D130). Flop fallback (`-DJSPE_MEM_FLOP`, D062): 23 669 cells / 445 560 µm² synthesized, 692 464 µm² placed = 57.3 % (run [44625407065](https://github.com/NotCleo/JS-PE/actions/runs/44625407065)); there the memory alone is 36 % of the synthesized area.

## 4. Cells per block after layout

Regions: cells of each block in the placed design ([final sign-off run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595)), drawn by [scripts/layout_map.py](../scripts/layout_map.py) in the [labelled layout](../diagrams/09_layout/layout_map.png). Each 20 µm square belongs to the block with the most cells in it; a label counts all cells of its block, also the few outside its area.

| Engine | Cells | FFs | Share of logic cells |
|---|---|---|---|
| E0 | 5 671 | 378 | 16.9 % |
| E1 | 5 644 | 378 | 16.9 % |
| E2 | 5 809 | 378 | 17.4 % |
| E3 | 5 627 | 378 | 16.8 % |

each: sequencer, timer, shifter, ALU, four logical pins

| Block | What it does | Cells (FFs) | Share |
|---|---|---|---|
| Host link | serial framing, commands, registers, byte streams | 2 452 (242) | 7.3 % |
| FIFOs x8 | 4-entry byte FIFO, one in and one out per engine | 2 413 (304) | 7.2 % |
| Pins | input synchronizers and filter, pad ownership, output flip-flops | 1 450 (196) | 4.3 % |
| Ethernet RX | 10BASE-T receiver: finds the frame, stores it in the memory ring | 2 155 (196) | 6.4 % |
| LFSR | shared 32-bit shift register for CRCs | 830 (65) | 2.5 % |
| Feeder | copies bytes from memory into one engine's FIFO | 423 (46) | 1.3 % |
| Arbiter | four time slots for the memory port | 266 (2) | 0.8 % |
| Flags | eight flags shared by engines and host | 142 (8) | 0.4 % |
| SRAM macro + pin cells | program and table memory, 512 x 16 | 1 macro + 126 (0) | 0.4 % |
| Clock tree and reset | clock buffers and reset flip-flops, spread over the whole chip | 455 (2) | 1.4 % |

100 % = 33 463 assigned logic cells with 2 573 flip-flops, without the SRAM macro; 10 antenna diodes make up the 33 473 standard cells of the design. Flip-flops are assigned to a block by register name, the other cells by the flip-flops they connect to, so counts at the borders between blocks are close, not exact.

## 5. SRAM macro

One IHP `RM_IHPSG13_1P_512x16` macro (512 words of 16 bits, single port) holds programs, tables and buffers. It takes 45 309 µm², 9 % of the placed area. The fallback in flip-flops (`-DJSPE_MEM_FLOP`) holds only 128 words and takes 162 095 µm² synthesized. How its supply pins are connected: [IMPLEMENTATION](implementation.md#4-sram-power-straps).

## 6. Measure it again

```sh
make area                                  # cell count of every module (yosys)
make area B=jspe_seq LIB=<liberty file>    # one module, with µm²
```

The placed area comes only from the GDS workflow in CI. The area of every RTL change is in the ledger of [PROGRESS](../PROGRESS.md).
