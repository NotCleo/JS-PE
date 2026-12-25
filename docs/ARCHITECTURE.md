# Architecture

This is the reader's version of the architecture. The normative text, with every per-clock rule, is [docs/spec/ARCH.md](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/ARCH.md); where this page and the spec differ, the spec wins. Section numbers in brackets (ARCH 4.2) point into it.

Code identifiers use the prefix jspe_ (the project's working name); the chip is Cleo.

## 1. The idea in one paragraph

Four identical engines (E0–E3) run 16-bit `guard : operation` instructions from one shared 512 x 16 program memory (an IHP SRAM macro). An engine holds one *armed* instruction and waits until its guard (a pin edge, a timer event, a FIFO level, a condition) is true; the whole operation then happens in that clock. Nothing protocol-specific is in hardware: the hardware gives events, a timer, a shifter with taps, an ALU, pin actions and byte FIFOs to the host, and the program decides what a "bit", a "frame" or an "acknowledge" is. The reaction from a pad edge to a pad change is 3–4 clk + pad (70–90 ns at 50 MHz) with no instruction fetch in between (ARCH 4.1, D081).

## 2. Data paths

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/01_concepts/architecture.dark.svg">
  <img alt="Cleo architecture: pin plane, host link, FIFOs, arbiter, SRAM, feeder, four engines, shared flags and LFSR, Ethernet receiver, with 27 numbered connections" src="../diagrams/01_concepts/architecture.light.svg">
</picture>

The numbers are the steps under the drawing. The same steps with the reasons behind them:

**Program load (1–6)**

- The RP2350 talks over three pins: H_RX in (1), H_TX and H_RDY out (2). They use the same input synchronizer and output flip-flops as all other pins, but not the filter.
- Program words and memory reads take a slot no engine uses (3), so they never delay an engine. The arbiter makes one access per clock (4).
- The word comes back one clock later, on the same 16 wires for the engines, the host link, the feeder and the Ethernet receiver (5).
- Only the host writes the configuration: pads, filter, slot map, feeder and Ethernet receiver (6).

**Run (7–16)**

- The host link starts, stops and steps the engines and can inject one instruction (7).
- An engine sends a request and an address to the arbiter; for a store, the data goes the same way (8). The slot counter picks one engine per clock.
- Bytes for a running program go through the FIFOs: host to engine (9, 10) and engine to host (10, 11). The feeder fills an engine's input FIFO from memory instead (12, 13).
- Engines never talk to each other directly: they share eight flags (14), which the host also reads and writes (15), one LFSR for CRCs (16), and the memory.

**Pin I/O (17–22)**

- Every input pad goes through two flip-flops (17), and through a 3-sample filter if the host switched it on (18).
- The 16 clean levels go to all four engines (19). Each engine picks the pins it needs.
- When the waiting instruction's guard is true, the engine changes its pin state in that clock (20).
- Each output pad takes the state of the one engine that owns it (21), through an output flip-flop (22). Only the host can enable a pad.

**Ethernet RX (23–27)**

- The receive line is sampled twice per clock: at the falling edge by the sampler (23, 24), at the rising edge by the pin synchronizer (25).
- The receiver recovers the bit clock, finds the frame, checks its CRC and writes it to a ring in the memory, again in free slots (26). The host link goes first, the feeder last.
- A flag tells engines and host that a frame is complete (27).

Not drawn: `clk` and reset, the host link's read of all pin levels, the feeder's done flag, and the receiver's loopback from TXP. Ethernet transmit has no block of its own: it is a program on an engine.

<details>
<summary>The same in text form, with signal names and register addresses</summary>

```
 ui_in[7:0] ──┐  jspe_pins                                  ┌── uo_out[7:0]
 uio_in[7:0] ─┤  2-FF sync → optional filter → lvl[15:0]    ├── uio_out[7:0]
              │  pad config (owner, mode, enable: host only)├── uio_oe[7:0]
              │  owner mux → pad registers ◄── val/oe 4x4 ──┤
              └───────┬─────────────────────────────────────┘
                      │ lvl[15:0]     sig[7:0] ◄► jspe_sig      jspe_lfsr (shared LFSR-32)
        ┌─────────────┼───────────────┬───────────────┬───────────────┐
   ┌────▼─────┐  ┌────▼─────┐    ┌────▼─────┐    ┌────▼─────┐
   │ engine 0 │  │ engine 1 │    │ engine 2 │    │ engine 3 │    jspe_engine x4
   │ seq timer│  │          │    │          │    │          │    (jspe_seq, jspe_timer, jspe_shift,
   │ shift alu│  │          │    │          │    │          │     jspe_alu, jspe_epins)
   └─┬──────┬─┘  └─┬──────┬─┘    └─┬──────┬─┘    └─┬──────┬─┘
     │      └──────┼──────┴────────┼──────┴────────┼──────┴── rx/tx FIFO pair per engine (jspe_fifo x8)
     │ req/gnt     │               │               │                  │
   ┌─▼─────────────▼───────────────▼───────────────▼─┐          ┌─────▼─────┐  H_RX  = ui_in[3]
   │ jspe_arb: slot counter, slot map, address mux   │◄─────────┤ jspe_link │  H_TX  = uo_out[4]
   └────────────────────┬────────────────────────────┘ host req └───────────┘  H_RDY = uo_out[5]
                   ┌────▼─────┐
                   │ jspe_mem │  512x16 SRAM macro (shipped, D131); 128x16 flops with -DJSPE_MEM_FLOP
                   └────▲─────┘
                        │ host leg of jspe_arb: req/gnt, address, data (RX frame slot ring)
   ┌───────────────┐  ┌─┴────────────────────┐   ┌───────────────┐
 ─►│ jspe_eth_smp  ├─►│ jspe_eth_rx          │◄─►│ jspe_eth_crc  │   RXD = uio_in[2]
   │ negedge 2-FF  │  │ DPLL, SFD, packer,   │   │ CRC-32        │   (s_pos = lvl_raw[10])
   └───────────────┘  │ slot ring, status    │   └───────────────┘
                      └──────────▲─────────┬─┘
        host regs 0x20-0x24 ─────┘         └─► flag rxg set/clear ─► jspe_sig
        (ERXCFG ERXB ERXS ERXST ERXCMD, from jspe_link)
```

</details>

### Module map

Lines of each file in `src/` at tag `rtl-freeze`, comments included; 19 modules, 2 445 lines. Area, proofs and tests per module are in section 3.

| Module | Lines | Purpose |
|---|---|---|
| `tt_um_notcleo_jspe` | [332](https://github.com/NotCleo/JS-PE/blob/main/src/tt_um_notcleo_jspe.v) | top level: reset synchronizer, wiring, host leg of the arbiter |
| `jspe_pins` | [92](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_pins.v) | input synchronizers and filter, pad ownership, output flip-flops |
| `jspe_engine` | [121](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_engine.v) | one engine: connects the five blocks below |
| `jspe_seq` | [344](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_seq.v) | fetch, decode, guards, watchers, jumps, run control |
| `jspe_alu` | [134](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_alu.v) | registers R0 to R2, 16-bit arithmetic, memory addresses |
| `jspe_timer` | [88](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_timer.v) | bit timer with fraction, prescaler and sync to a pin edge |
| `jspe_shift` | [149](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_shift.v) | shift register, bit counter, parity and run-length taps |
| `jspe_epins` | [98](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_epins.v) | four logical pins: source select, edge detect, pin state |
| `jspe_arb` | [47](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_arb.v) | four-slot time-division arbiter for the memory port |
| `jspe_mem` | [41](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_mem.v) | 512 x 16 SRAM macro (or a flip-flop memory as a build option) |
| `jspe_link` | [488](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_link.v) | host link: serial framing, commands, registers, byte streams |
| `jspe_fifo` | [45](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_fifo.v) | 4-entry byte FIFO, one in and one out per engine |
| `jspe_sig` | [23](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_sig.v) | eight flags shared by engines and host |
| `jspe_lfsr` | [55](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_lfsr.v) | shared 32-bit shift register for CRCs |
| `jspe_feed` | [84](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_feed.v) | memory feeder: copies bytes from memory into one engine's FIFO |
| `jspe_eth_smp` | [17](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_eth_smp.v) | samples the Ethernet input on the falling clock edge |
| `jspe_eth_rx` | [192](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_eth_rx.v) | 10BASE-T receiver: finds the frame, stores it in the memory ring |
| `jspe_eth_dpll` | [76](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_eth_dpll.v) | recovers the bit clock, decodes Manchester |
| `jspe_eth_crc` | [19](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_eth_crc.v) | CRC-32 check of the received frame |

The top module [src/tt_um_notcleo_jspe.v](https://github.com/NotCleo/JS-PE/blob/main/src/tt_um_notcleo_jspe.v) synchronizes `rst_n` once (2 FF) into the internal synchronous active-low reset and wires the blocks. There is one clock, `clk`; no gated or generated clocks.

## 3. Modules

Area: `make area LIB=<sg13g2 typ liberty>` (yosys + abc, typical corner, synthesized, not placed), run 2026-12-16 on commit `b3cea74` (`src/` = tag rtl-freeze), PDK e73adb4. Formal: [formal/RESULTS.md](https://github.com/NotCleo/JS-PE/blob/main/formal/RESULTS.md); "properties" counts assertions plus helper invariants, all proven. Unit tests: cocotb files under [test/unit/](https://github.com/NotCleo/JS-PE/tree/main/test/unit).

| Module | Purpose | Inst. | Cells | Area µm² (each) | Formal | Unit tests |
|---|---|---|---|---|---|---|
| [tt_um_notcleo_jspe](https://github.com/NotCleo/JS-PE/blob/main/src/tt_um_notcleo_jspe.v) | top: reset sync, wiring, `_unused` | 1 | 99 | 1 179 | top: 7 properties, k-induction k=4 from an arbitrary state + whole-chip idle bmc 40; 11/11 mutants | [test/test.py](https://github.com/NotCleo/JS-PE/blob/main/test/test.py) (7) |
| [jspe_engine](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_engine.v) | one engine; glue only (stream mux, requests, status) | 4 | 98 | 815 | via sub-blocks | [test_jspe_engine.py](https://github.com/NotCleo/JS-PE/blob/main/test/unit/jspe_engine/test_jspe_engine.py) (12, lockstep vs ISS) |
| [jspe_seq](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_seq.v) | IR/PF/HR, fetch FSM, decode, guards, watchers, events | 4 | 1 262 | 18 976 | 56 properties, k=1…7; 47/49 mutants (2 equivalent) | engine lockstep |
| [jspe_alu](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_alu.v) | R0–R2, 16-bit ALU, address adder | 4 | 1 099 | 12 462 | 11 properties, k=2; 18/18 mutants | engine lockstep |
| [jspe_timer](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_timer.v) | T/P/C timer, fraction, prescaler, sync | 4 | 495 | 8 290 | 12 properties, k=2 (ghost: every prescaler and fraction); 20/20 mutants | engine lockstep |
| [jspe_shift](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_shift.v) | S register, bit counter, taps, auto-transfer | 4 | 482 | 6 815 | 7 properties, k=2; 21/21 mutants | engine lockstep |
| [jspe_epins](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_epins.v) | 4 logical pins: bind, edges, pin state | 4 | 311 | 5 244 | 9 properties, k=2; 26/26 mutants | engine lockstep |
| [jspe_link](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_link.v) | host link: UART framing, commands, registers, streams | 1 | 1 546 | 24 519 | 23 properties, k=2 (+ bmc 16 cut tasks); 44/44 mutants | [test_jspe_link.py](https://github.com/NotCleo/JS-PE/blob/main/test/unit/jspe_link/test_jspe_link.py) (5) |
| [jspe_pins](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_pins.v) | sync, filter, pad config, owner mux, pad registers | 1 | 728 | 17 980 | 10 properties, k=4; 20/20 mutants | [test_jspe_pins.py](https://github.com/NotCleo/JS-PE/blob/main/test/unit/jspe_pins/test_jspe_pins.py) (7) |
| [jspe_mem](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_mem.v) | 512 x 16 program/table memory: IHP `RM_IHPSG13_1P_512x16` macro (45 309 µm², not in the cell count); flop fallback 128 x 16: 5 002 cells / 162 095 µm² | 1 | 2 | 5 | read = last write, both builds, PDR; 9/10 mutants (1 equivalent) | top-level tests |
| [jspe_fifo](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_fifo.v) | 4-deep byte FIFO; RX W=8, TX W=9 | 4 + 4 | 138 / 151 | 3 025 / 3 346 | 8 properties, k=2, both widths; 14/14 mutants | [test_jspe_fifo.py](https://github.com/NotCleo/JS-PE/blob/main/test/unit/jspe_fifo/test_jspe_fifo.py) (8) |
| [jspe_arb](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_arb.v) | memory slot arbiter | 1 | 150 | 1 616 | 15 properties, k=4; 6/6 mutants | [test_jspe_arb.py](https://github.com/NotCleo/JS-PE/blob/main/test/unit/jspe_arb/test_jspe_arb.py) (9) |
| [jspe_lfsr](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_lfsr.v) | shared 32-bit LFSR / CRC | 1 | 366 | 6 428 | 5 properties, k=2; 11/11 mutants | [test_jspe_lfsr.py](https://github.com/NotCleo/JS-PE/blob/main/test/unit/jspe_lfsr/test_jspe_lfsr.py) (8) |
| [jspe_sig](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_sig.v) | 8 inter-engine signal flags | 1 | 65 | 934 | 6 properties, k=2; 10/10 mutants | [test_jspe_sig.py](https://github.com/NotCleo/JS-PE/blob/main/test/unit/jspe_sig/test_jspe_sig.py) (7) |
| [jspe_feed](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_feed.v) | memory feeder: streams bytes from program memory into one engine's RX FIFO (host-to-engine side) | 1 | 279 | 4 552 | 19 properties, k=3; 27/28 mutants (1 equivalent) | [test_jspe_feed.py](https://github.com/NotCleo/JS-PE/blob/main/test/unit/jspe_feed/test_jspe_feed.py) (2) |
| [jspe_eth_rx](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_eth_rx.v) | 10BASE-T receiver: preamble, SFD, frame ring in program memory, status | 1 | 828 | 14 501 | 43 properties, k=4; 43/44 mutants (1 equivalent) | [test_jspe_eth_rx.py](https://github.com/NotCleo/JS-PE/blob/main/test/unit/jspe_eth_rx/test_jspe_eth_rx.py) (6) |
| [jspe_eth_dpll](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_eth_dpll.v) | bit-clock recovery and Manchester decode | 1 | 209 | 1 992 | inside the `eth_rx` proof | with `jspe_eth_rx` |
| [jspe_eth_crc](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_eth_crc.v) | CRC-32 check of the received frame | 1 | 112 | 2 645 | inside the `eth_rx` proof | with `jspe_eth_rx` |
| [jspe_eth_smp](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_eth_smp.v) | samples RXD on the falling edge (2 FF), retimed to the rising edge | 1 | 5 | 158 | inside the `eth_rx` proof | with `jspe_eth_rx` |

Totals: one engine 52 484 µm² (x 4 = 209 936); shipped SRAM build 20 698 cells / 314 383 µm² synthesized + the 45 309 µm² macro. After place and route (Gate 2, GDS run [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957)): 497.1k µm² placed including the macro = 41.1 % of the 1 208 170 µm² core (limit 60 %, D051); 33 473 standard cells (3 206 hold buffers, 8 096 timing-repair buffers), 2 573 flip-flops. Before Gate 2: 457.9k = 37.9 % (run [45553919240](https://github.com/NotCleo/JS-PE/actions/runs/45553919240), D131) and 38.7 % (run 47765044466). The macro failed LVS in run 3 because pdngen left its supply pins unconnected (D128); a macro power grid on all 40 supply columns fixed it (D128–D130). Flop fallback (`-DJSPE_MEM_FLOP`, D062): 23 669 cells / 445 560 µm² synthesized, 692 464 µm² placed = 57.3 % (run [44625407065](https://github.com/NotCleo/JS-PE/actions/runs/44625407065)); there the memory alone is 36 % of the synthesized area.

Generated file: [src/jspe_isa.vh](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_isa.vh) holds the encodings, written by [sw/gen_isa.py](https://github.com/NotCleo/JS-PE/blob/main/sw/gen_isa.py) from [docs/spec/isa.yaml](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/isa.yaml). [src/RM_IHPSG13_1P_512x16_c2_bm_bist_bb.v](https://github.com/NotCleo/JS-PE/blob/main/src/RM_IHPSG13_1P_512x16_c2_bm_bist_bb.v) is the macro's black box for synthesis and lint (simulation uses the PDK model in test/ihp_sram); unused with `-DJSPE_MEM_FLOP`.

### Cells per block after layout

Regions: cells of each block in the placed design ([final sign-off run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595)), drawn by [scripts/layout_map.py](../scripts/layout_map.py) in the [labelled layout](../diagrams/layout/layout_map.png). Each 20 µm square belongs to the block with the most cells in it; a label counts all cells of its block, also the few outside its area.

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

## 4. Shared blocks

| Block | What it does | Numbers that matter |
|---|---|---|
| Pins (ARCH 2.1) | Every input: pad → 2 FF → optional 3-sample filter → `lvl[15:0]`. Every output pad has a 7-bit host-only config `PAD[j]`: enable, open-drain, invert, owning engine, logical pin. Exactly one (engine, pin) owns a pad, so two engines can never drive one pad. | filter +2 clk, removes pulses < 40 ns; `en` is host-only, so a program loaded with all `en` = 0 cannot drive anything (monitor guarantee) |
| Arbiter (ARCH 2.2) | One memory port, four slots. A 2-bit counter picks the slot owner from the 8-bit SLOTMAP; an unused slot serves the host. | default `0xE4` = one slot per engine every 4 clk (max wait 3 clk); `0x00` = solo, E0 every clock |
| Memory (ARCH 2.3) | 512 x 16 single-port SRAM macro, read data one clock after the grant. Holds code, `.word` tables and buffers of every engine; no protection. | 9-bit addresses, 512 words (flop fallback: 128 words, alias modulo 128); contents undefined after reset or deselect |
| FIFOs (ARCH 2.4) | Per engine an RX FIFO (host → engine, 8 bit) and a TX FIFO (engine → host, 9 bit; bit 8 marks an event code). | depth 4; write to full / read of empty is ignored and sets the engine's sticky OVR |
| Host link (ARCH 2.5) | UART-style link to the RP2350: framing, commands, registers, memory access, stream multiplexing. See [HOST_INTERFACE.md](https://github.com/NotCleo/JS-PE/blob/main/docs/HOST_INTERFACE.md). | 8N1 at 16, 8 or 4 clk per bit; H_RDY flow control |
| Signal flags (ARCH 2.6) | Eight flags G0–G7 that engines set/clear and read as if they were pins (level, rise, fall). | clear wins over set; the host can write all eight |
| LFSR (ARCH 2.7) | One shared 32-bit LFSR with programmable polynomial, left or right form, stepped by any engine's shifter. Used for CRC. | lowest-numbered engine wins on a collision (D074, D084) |

## 5. The engine

| Sub-block | Holds |
|---|---|
| `jspe_seq` | armed instruction IR, prefetch PF, loop partner HR, PC, FP, link L; memory request FSM; decode; guard mux; two condition cells and two watchers; event flags; Z, C; run/stop/step/exec control |
| `jspe_timer` | T (count), P (period), C (compare), 8-bit fraction accumulator, prescaler (÷1/16/256), sync on a pin edge; events `tick` (T reached 0) and `tock` (T = C) |
| `jspe_shift` | S (1–16-bit word), bit counter N, taps: last bit B, parity, run length, differential decode/encode, LFSR step; auto-push/pull at the word boundary |
| `jspe_alu` | R0–R2, 16-bit add/sub/logic/shift-by-one, address adder for `ld`/`st` |
| `jspe_epins` | four logical pins p0–p3, each bound to any of 32 sources (16 pads, 8 signal flags, constants) with invert, rise/fall detect, and an output state (`val`, `oe`, `follow`) |

What makes it fast enough for bit-level protocols without a high clock:

- **Act in the clock of the event.** The guard is evaluated every clock against live events; the operation needs no fetch. Edges and timer events that happen while the engine is busy are latched and answered late, and a second one while the first is pending sets OVR (ARCH 6).
- **Prefetch with jump folding.** One prefetch word; an unconditional `jmp` in the prefetch buffer is replaced by its target and never executes (ARCH 4.2).
- **Micro-loop.** An E-format instruction can repeat itself (`rep`) or alternate with its neighbour (`head`/`tail`) without fetching, until the shifter completes a word (ARCH 4.4). A whole SPI byte is one held pair.
- **Follow pins and auto-transfer.** A pin can follow the shifter's out tap every clock; at a word boundary the shifter can push the finished byte and pull the next one from the FIFOs in the same clock (ARCH 8, D026).
- **Watchers.** Two condition cells (any 2-input function of levels, flags or timer state) can preempt any wait with an abort or a call — used for timeouts, STOP conditions, CS rising (ISA 6).
- **Timer idiom.** *tock = end of a phase, tick = deadline*: normal flow restarts the timer before it reaches 0, so a tick means the phase overran and goes to a watcher (ARCH 7).

## 6. Cycle timing

| Path | Latency (ARCH 4.1, 4.2) |
|---|---|
| pad edge → pin action on a pad | 3–4 clk + pad (70–90 ns at 50 MHz): the reaction floor |
| same with input filter | 5–6 clk + pad |
| pad edge → shift → pin in follow mode | 4–5 clk + pad |
| timer event → pad | cycle-exact, no jitter |
| next instruction after a fire, successor prefetched | 1 clk |
| next instruction, fetch needed (default map / solo) | 2–5 clk / 2 clk |
| unguarded straight-line code | 1 instruction per slot period (4 clk default, 2 clk solo) |

Every program states its timing assumptions; the assembler proves, per path, that the next guard is armed before the next event can arrive (static arming bound, [ISA_REFERENCE.md](https://github.com/NotCleo/JS-PE/blob/main/docs/ISA_REFERENCE.md) section 8). At run time OVR is the witness when an event was missed.

## 7. Memory map

| Space | Size | Contents |
|---|---|---|
| Program/table memory | 512 x 16 (9-bit addresses; flop fallback 128 x 16, alias modulo 128) | code, `.word` tables, buffers of all engines |
| Engine registers | 8 per engine | R0, R1, R2, S, P, C, T, L |
| Engine configuration | index 0–8 | SHCFG, TAPCFG, TCFG, BIND01, BIND23, CC0, CC1, WV0, WV1 |
| Shared configuration | index 16–21 | LFSR_LO/HI, POLY_LO/HI, LFCFG; SIG read-only |
| Host registers | 8-bit address | ID, LINK, SLOTMAP, SIG, FILT, PINS, ECLR, EST0–3, FEED, FADDR, FLEN, PAD[0–15], ERXCFG, ERXB, ERXS, ERXST, ERXCMD |

Data map of the 512-word build ([cleo_mem.inc](spec/programs/cleo_mem.inc), [MEMMAP](spec/MEMMAP.md)):

```mermaid
flowchart TB
  A["0 ... 293: code and tables of the loaded programs"]
  B["294 ... 421: 10BASE-T RX ring, when used; else code"]
  C["422 ... 454: MDIO register box"]
  D["455 ... 464: SWD boxes"]
  E["465 ... 474: USB buffers"]
  F["475 ... 478: fault word per engine"]
  G["479: bridge mailbox"]
  K["480 ... 511: UART to SPI bridge ring"]
  A --- B --- C --- D --- E --- F --- G --- K
```

Code and tables stay below 422 (`MEM_DATA`); a program claims a data region only when it uses it.

Initialisation code does not use memory: the assembler emits it as host-injected instructions (`EXEC`, D030).

## 8. Reset, start, reload

- Reset (`rst_n` low ≥ 2 clk, or host `RST e` for one engine): engines stopped, pin states 0, timers stopped, FIFOs empty, pads disabled (`uo_out` = 0 except H_TX = 1, H_RDY = 0; `uio_oe` = 0). Data registers, memory and the LFSR are not reset (ARCH 9.1).
- Start of a program: `RST`, injected initialisation, injected `jmp entry`, `RUN`. One `RUN` mask can start several engines in the same clock.
- The chip keeps no state across deselect: the host reloads the full image every time (ARCH 9.3). One engine can be reloaded while the others run; host memory writes use free slots.

## 9. Timing closure

Sign-off figures from GDS run [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) (Gate 2, commit 451bfdc, `src/` = tag rtl-freeze; SRAM build, TT action `ttihp27a` = LibreLane 3.1.0rc1, PDK e73adb4, D434), `CLOCK_PERIOD` 20 ns: setup worst slack 2.059 ns (slow) / 6.194 (typ) / 6.045 (fast); hold worst slack 0.104 ns (fast) / 0.283 (typ) / 0.601 (slow); TNS 0; max slew 0 and max cap 0 at every corner; IR drop (PSM) 0.38 mV; power 10.86 mW (typ). **Rated clock: 50 MHz** (D370): 2.059 ns slow-corner setup slack; the TT host demos keep 48 MHz as their default (3 Mbaud host UART = 16 clk per bit), and 10BASE-T Ethernet runs at 40 MHz (RX decoder, 8 samples per bit). 60 MHz was a stretch goal (D007) and is not met: ≈ 55.7 MHz slow corner (estimate, 1 / (20 − 2.059) ns); the 16.67 ns flow runs failed setup (D277). Before Gate 2 (dc6012e, run [47765044466](https://github.com/NotCleo/JS-PE/actions/runs/47765044466), D370): setup 1.752 / 8.531 / 12.379 ns, hold 0.591 / 0.278 / 0.102 ns, 12 slow-corner max-slew pins, 38.7 %, 10.24 mW, PSM 0.39 mV. Earlier SRAM sign-off (run 45553919240): 2.68 ns slow setup slack, the drop is explained in D278. Flop fallback, run 44625407065: setup 1.183 / 8.105 / 12.128 ns, hold 0.097 / 0.273 / 0.588 ns. How timing was closed (runs 5–8, D081, D119–D121): [VERIFICATION.md](https://github.com/NotCleo/JS-PE/blob/main/docs/VERIFICATION.md) and [DESIGN_RATIONALE.md](https://github.com/NotCleo/JS-PE/blob/main/docs/DESIGN_RATIONALE.md).
