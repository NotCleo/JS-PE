# Architecture

Four identical engines run short programs of `guard : operation` instructions; a protocol is one of these programs, not a hardware block.

- This page describes the blocks, the timing and the memory of the chip, the host link that loads it, why it is built this way, and lists every diagram.
- The normative text is [docs/spec/arch.md](spec/arch.md); where this page and the spec differ, the spec wins.
- Section numbers in brackets (ARCH 4.2) point into it.

- [1. The idea in one paragraph](#1-the-idea-in-one-paragraph)
- [2. Data paths](#2-data-paths)
- [3. Modules](#3-modules)
- [4. Shared blocks](#4-shared-blocks)
- [5. The engine](#5-the-engine)
- [6. Cycle timing](#6-cycle-timing)
- [7. Memory map](#7-memory-map)
- [8. Reset, start, reload](#8-reset-start-reload)
- [9. Timing closure](#9-timing-closure)
- [10. Host link, chip side](#10-host-link-chip-side)
- [11. Why this design](#11-why-this-design)
  - [11.5 Why the engines are not pipelined](#115-why-the-engines-are-not-pipelined)
- [12. Hardcaml port](#12-hardcaml-port)
- [13. Concept diagrams](#13-concept-diagrams)
- [14. All diagrams](#14-all-diagrams)
- [15. Glossary](#15-glossary)

Code identifiers use the prefix jspe_ (the project's working name); the chip is Cleo.

## 1. The idea in one paragraph

- Four identical engines (E0–E3) run 16-bit `guard : operation` instructions from one shared 512 x 16 program memory (an IHP SRAM macro).
- An engine holds one *armed* instruction and waits until its guard (a pin edge, a timer event, a FIFO level, a condition) is true; the whole operation then happens in that clock.
- Nothing protocol-specific is in hardware: the hardware gives events, a timer, a shifter with taps, an ALU, pin actions and byte FIFOs to the host, and the program decides what a "bit", a "frame" or an "acknowledge" is.
- The reaction from a pad edge to a pad change is 3–4 clk + pad (70–90 ns at 50 MHz) with no instruction fetch in between (ARCH 4.1, D081).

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
| `tt_um_notcleo_jspe` | [332](../src/tt_um_notcleo_jspe.v) | top level: reset synchronizer, wiring, host leg of the arbiter |
| `jspe_pins` | [92](../src/jspe_pins.v) | input synchronizers and filter, pad ownership, output flip-flops |
| `jspe_engine` | [121](../src/jspe_engine.v) | one engine: connects the five blocks below |
| `jspe_seq` | [344](../src/jspe_seq.v) | fetch, decode, guards, watchers, jumps, run control |
| `jspe_alu` | [134](../src/jspe_alu.v) | registers R0 to R2, 16-bit arithmetic, memory addresses |
| `jspe_timer` | [88](../src/jspe_timer.v) | bit timer with fraction, prescaler and sync to a pin edge |
| `jspe_shift` | [149](../src/jspe_shift.v) | shift register, bit counter, parity and run-length taps |
| `jspe_epins` | [98](../src/jspe_epins.v) | four logical pins: source select, edge detect, pin state |
| `jspe_arb` | [47](../src/jspe_arb.v) | four-slot time-division arbiter for the memory port |
| `jspe_mem` | [41](../src/jspe_mem.v) | 512 x 16 SRAM macro (or a flip-flop memory as a build option) |
| `jspe_link` | [488](../src/jspe_link.v) | host link: serial framing, commands, registers, byte streams |
| `jspe_fifo` | [45](../src/jspe_fifo.v) | 4-entry byte FIFO, one in and one out per engine |
| `jspe_sig` | [23](../src/jspe_sig.v) | eight flags shared by engines and host |
| `jspe_lfsr` | [55](../src/jspe_lfsr.v) | shared 32-bit shift register for CRCs |
| `jspe_feed` | [84](../src/jspe_feed.v) | memory feeder: copies bytes from memory into one engine's FIFO |
| `jspe_eth_smp` | [17](../src/jspe_eth_smp.v) | samples the Ethernet input on the falling clock edge |
| `jspe_eth_rx` | [192](../src/jspe_eth_rx.v) | 10BASE-T receiver: finds the frame, stores it in the memory ring |
| `jspe_eth_dpll` | [76](../src/jspe_eth_dpll.v) | recovers the bit clock, decodes Manchester |
| `jspe_eth_crc` | [19](../src/jspe_eth_crc.v) | CRC-32 check of the received frame |

The top module [src/tt_um_notcleo_jspe.v](../src/tt_um_notcleo_jspe.v) synchronizes `rst_n` once (2 FF) into the internal synchronous active-low reset and wires the blocks. There is one clock, `clk`; no gated or generated clocks.

## 3. Modules

- Cells: synthesized, from `make area` on 2026-12-16; "4 x 1 262" means four instances of that size.
- Formal: [formal/RESULTS.md](../formal/RESULTS.md); "properties" counts assertions plus helper invariants, all proven. Unit tests: cocotb files under [test/unit/](../test/unit).

| Module | File | Job | Cells |
|---|---|---|---|
| [tt_um_notcleo_jspe](../src/tt_um_notcleo_jspe.v) | [tt_um_notcleo_jspe.v](../src/tt_um_notcleo_jspe.v), 332 lines | top: reset sync, wiring, `_unused` | 99 |
| [jspe_engine](../src/jspe_engine.v) | [jspe_engine.v](../src/jspe_engine.v), 121 lines | one engine; glue only (stream mux,<br>requests, status) | 4 x 98 |
| [jspe_seq](../src/jspe_seq.v) | [jspe_seq.v](../src/jspe_seq.v), 344 lines | IR/PF/HR, fetch FSM, decode, guards,<br>watchers, events | 4 x 1 262 |
| [jspe_alu](../src/jspe_alu.v) | [jspe_alu.v](../src/jspe_alu.v), 134 lines | R0–R2, 16-bit ALU, address adder | 4 x 1 099 |
| [jspe_timer](../src/jspe_timer.v) | [jspe_timer.v](../src/jspe_timer.v), 88 lines | T/P/C timer, fraction, prescaler, sync | 4 x 495 |
| [jspe_shift](../src/jspe_shift.v) | [jspe_shift.v](../src/jspe_shift.v), 149 lines | S register, bit counter, taps,<br>auto-transfer | 4 x 482 |
| [jspe_epins](../src/jspe_epins.v) | [jspe_epins.v](../src/jspe_epins.v), 98 lines | 4 logical pins: bind, edges, pin state | 4 x 311 |
| [jspe_link](../src/jspe_link.v) | [jspe_link.v](../src/jspe_link.v), 488 lines | host link: UART framing, commands,<br>registers, streams | 1 546 |
| [jspe_pins](../src/jspe_pins.v) | [jspe_pins.v](../src/jspe_pins.v), 92 lines | sync, filter, pad config, owner mux, pad<br>registers | 728 |
| [jspe_mem](../src/jspe_mem.v) | [jspe_mem.v](../src/jspe_mem.v), 41 lines | 512 x 16 memory: IHP SRAM macro, or 128 x<br>16 flip-flops | 2 |
| [jspe_fifo](../src/jspe_fifo.v) | [jspe_fifo.v](../src/jspe_fifo.v), 45 lines | 4-deep byte FIFO; RX W=8, TX W=9 | 4 + 4 x 138 / 151 |
| [jspe_arb](../src/jspe_arb.v) | [jspe_arb.v](../src/jspe_arb.v), 47 lines | memory slot arbiter | 150 |
| [jspe_lfsr](../src/jspe_lfsr.v) | [jspe_lfsr.v](../src/jspe_lfsr.v), 55 lines | shared 32-bit LFSR / CRC | 366 |
| [jspe_sig](../src/jspe_sig.v) | [jspe_sig.v](../src/jspe_sig.v), 23 lines | 8 inter-engine signal flags | 65 |
| [jspe_feed](../src/jspe_feed.v) | [jspe_feed.v](../src/jspe_feed.v), 84 lines | memory feeder: streams bytes from program<br>memory into one engine's RX FIFO<br>(host-to-engine side) | 279 |
| [jspe_eth_rx](../src/jspe_eth_rx.v) | [jspe_eth_rx.v](../src/jspe_eth_rx.v), 192 lines | 10BASE-T receiver: preamble, SFD, frame<br>ring in program memory, status | 828 |
| [jspe_eth_dpll](../src/jspe_eth_dpll.v) | [jspe_eth_dpll.v](../src/jspe_eth_dpll.v), 76 lines | bit-clock recovery and Manchester decode | 209 |
| [jspe_eth_crc](../src/jspe_eth_crc.v) | [jspe_eth_crc.v](../src/jspe_eth_crc.v), 19 lines | CRC-32 check of the received frame | 112 |
| [jspe_eth_smp](../src/jspe_eth_smp.v) | [jspe_eth_smp.v](../src/jspe_eth_smp.v), 17 lines | samples RXD on the falling edge (2 FF),<br>retimed to the rising edge | 5 |

How each module is checked:

| Module | Tests | Formal |
|---|---|---|
| [tt_um_notcleo_jspe](../src/tt_um_notcleo_jspe.v) | [test/test.py](../test/test.py) (7) | top: 7 properties, k-induction k=4 from an<br>arbitrary state + whole-chip idle bmc 40; 11/11<br>mutants |
| [jspe_engine](../src/jspe_engine.v) | [test_jspe_engine.py](../test/unit/jspe_engine/test_jspe_engine.py) (12, lockstep vs ISS) | via sub-blocks |
| [jspe_seq](../src/jspe_seq.v) | engine lockstep | 56 properties, k=1…7; 47/49 mutants (2 equivalent) |
| [jspe_alu](../src/jspe_alu.v) | engine lockstep | 11 properties, k=2; 18/18 mutants |
| [jspe_timer](../src/jspe_timer.v) | engine lockstep | 12 properties, k=2 (ghost: every prescaler and<br>fraction); 20/20 mutants |
| [jspe_shift](../src/jspe_shift.v) | engine lockstep | 7 properties, k=2; 21/21 mutants |
| [jspe_epins](../src/jspe_epins.v) | engine lockstep | 9 properties, k=2; 26/26 mutants |
| [jspe_link](../src/jspe_link.v) | [test_jspe_link.py](../test/unit/jspe_link/test_jspe_link.py) (5) | 23 properties, k=2 (+ bmc 16 cut tasks); 44/44<br>mutants |
| [jspe_pins](../src/jspe_pins.v) | [test_jspe_pins.py](../test/unit/jspe_pins/test_jspe_pins.py) (7) | 10 properties, k=4; 20/20 mutants |
| [jspe_mem](../src/jspe_mem.v) | top-level tests | read = last write, both builds, PDR; 9/10 mutants<br>(1 equivalent) |
| [jspe_fifo](../src/jspe_fifo.v) | [test_jspe_fifo.py](../test/unit/jspe_fifo/test_jspe_fifo.py) (8) | 8 properties, k=2, both widths; 14/14 mutants |
| [jspe_arb](../src/jspe_arb.v) | [test_jspe_arb.py](../test/unit/jspe_arb/test_jspe_arb.py) (9) | 15 properties, k=4; 6/6 mutants |
| [jspe_lfsr](../src/jspe_lfsr.v) | [test_jspe_lfsr.py](../test/unit/jspe_lfsr/test_jspe_lfsr.py) (8) | 5 properties, k=2; 11/11 mutants |
| [jspe_sig](../src/jspe_sig.v) | [test_jspe_sig.py](../test/unit/jspe_sig/test_jspe_sig.py) (7) | 6 properties, k=2; 10/10 mutants |
| [jspe_feed](../src/jspe_feed.v) | [test_jspe_feed.py](../test/unit/jspe_feed/test_jspe_feed.py) (2) | 19 properties, k=3; 27/28 mutants (1 equivalent) |
| [jspe_eth_rx](../src/jspe_eth_rx.v) | [test_jspe_eth_rx.py](../test/unit/jspe_eth_rx/test_jspe_eth_rx.py) (6) | 43 properties, k=4; 43/44 mutants (1 equivalent) |
| [jspe_eth_dpll](../src/jspe_eth_dpll.v) | with `jspe_eth_rx` | inside the `eth_rx` proof |
| [jspe_eth_crc](../src/jspe_eth_crc.v) | with `jspe_eth_rx` | inside the `eth_rx` proof |
| [jspe_eth_smp](../src/jspe_eth_smp.v) | with `jspe_eth_rx` | inside the `eth_rx` proof |

The SRAM macro takes 45 309 µm² and is not in the cell count. The memory in flip-flops takes 5 002 cells and 162 095 µm².

- Generated file: [src/jspe_isa.vh](../src/jspe_isa.vh) holds the encodings, written by [sw/gen_isa.py](../sw/gen_isa.py) from [docs/spec/isa.yaml](spec/isa.yaml).
- [src/RM_IHPSG13_1P_512x16_c2_bm_bist_bb.v](../src/RM_IHPSG13_1P_512x16_c2_bm_bist_bb.v) is the macro's black box for synthesis and lint (simulation uses the PDK model in test/ihp_sram); unused with `-DJSPE_MEM_FLOP`.

Area per module, cells per block after layout and the totals: [AREA](area.md).

## 4. Shared blocks

| Block | What it does | Numbers that matter |
|---|---|---|
| Pins (ARCH 2.1) | Input: pad → 2 FF → optional filter → `lvl[15:0]`.<br>Output: one owner per pad, set by the host. | filter +2 clk, removes pulses <<br>40 ns |
| Arbiter (ARCH 2.2) | One memory port, four slots; the 8-bit SLOTMAP<br>names the owner of each slot. | `0xE4` = every 4 clk per engine; `0x00`<br>= E0 alone |
| Memory (ARCH 2.3) | 512 x 16 single-port SRAM, read data one clock<br>after the grant. | 9-bit addresses; undefined after<br>reset or deselect |
| FIFOs (ARCH 2.4) | Per engine an RX FIFO (host → engine) and a TX FIFO<br>(engine → host). | depth 4; write to full or read of<br>empty sets OVR |
| Host link (ARCH 2.5) | UART-style link to the RP2350 ([section 10](#10-host-link-chip-side)). | 8N1 at 16, 8 or 4 clk per bit;<br>H_RDY flow control |
| Signal flags (ARCH 2.6) | Eight flags G0–G7 that engines set, clear and read<br>like pins. | clear wins over set; the host can<br>write all eight |
| LFSR (ARCH 2.7) | One shared 32-bit LFSR, polynomial programmable,<br>for CRCs. | on a collision the lowest engine<br>wins (D074, D084) |

- Each output pad has a 7-bit configuration `PAD[j]` that only the host writes: enable, open drain, invert, owning engine, logical pin.
- Two engines can never drive one pad, and a program loaded with all `en` = 0 cannot drive anything.
- A slot that its engine does not use serves the host. With the default slot map an engine waits at most 3 clk.
- The memory holds code, `.word` tables and buffers of every engine, without protection. The flop fallback has 128 words, alias modulo 128.
- The RX FIFO is 8 bits wide, the TX FIFO 9; bit 8 marks an event code.
- The LFSR has a left and a right form, and any engine's shifter can step it.

## 5. The engine

| Sub-block | Holds |
|---|---|
| `jspe_seq` | armed instruction, prefetch, loop partner, PC, fetch, decode, guards, conditions, watchers, events,<br>run control |
| `jspe_timer` | T (count), P (period), C (compare), 8-bit fraction, prescaler; events `tick` (T = 0) and `tock` (T = C) |
| `jspe_shift` | S (1–16-bit word), bit counter N, taps for parity, run length, differential code and LFSR;<br>auto-push/pull |
| `jspe_alu` | R0–R2, 16-bit add/sub/logic/shift-by-one, address adder for `ld`/`st` |
| `jspe_epins` | four logical pins p0–p3, each bound to one of 32 sources, with edge detect and an output state |

The 32 sources of a logical pin are 16 pads, 8 signal flags and constants; each can be inverted.

How an engine keeps up with single bits at a 50 MHz clock:

- The guard is evaluated every clock against live events; the operation needs no fetch.
- Edges and timer events that happen while the engine is busy are latched and answered late, and a second one while the first is pending sets OVR (ARCH 6).
- Each engine prefetches one word. An unconditional `jmp` in the prefetch buffer is replaced by its target and never executes (ARCH 4.2).
- An E-format instruction can repeat itself (`rep`) or alternate with its neighbour (`head`/`tail`) without fetching, until the shifter completes a word (ARCH 4.4). A whole SPI byte is one held pair.
- A pin can follow the shifter's out tap every clock; at a word boundary the shifter can push the finished byte and pull the next one from the FIFOs in the same clock (ARCH 8, D026).
- Two condition cells per engine, the watchers, take any 2-input function of levels, flags or timer state. They can preempt any wait with an abort or a call; used for timeouts, STOP conditions, CS rising (ISA 6).
- Programs use the timer in one way: tock is the end of a phase and tick is its deadline. Normal flow restarts the timer before it reaches 0, so a tick means the phase overran and goes to a watcher (ARCH 7).

## 6. Cycle timing

| Path | Latency (ARCH 4.1, 4.2) |
|---|---|
| pad edge → pin action on a pad | 3–4 clk + pad (70–90 ns at 50 MHz): the reaction floor |
| same with input filter | 5–6 clk + pad |
| pad edge → shift → pin in follow mode | 4–5 clk + pad |
| timer event → pad | cycle-exact, no jitter |
| next instruction after a fire, successor prefetched | 1 clk |
| next instruction, fetch needed (default map / solo) | 2–5 clk / 2 clk |
| unguarded straight-line code | 1 instruction per slot period (4 clk default, 2 clk solo) |

- Every program states its timing assumptions; the assembler proves, per path, that the next guard is armed before the next event can arrive (static arming bound, [ISA](isa.md) section 8).
- At run time OVR is the witness when an event was missed.

## 7. Memory map

| Space | Size | Contents |
|---|---|---|
| Program/table memory | 512 x 16 (9-bit addresses; flop fallback 128<br>x 16, alias modulo 128) | code, `.word` tables, buffers of all engines |
| Engine registers | 8 per engine | R0, R1, R2, S, P, C, T, L |
| Engine configuration | index 0–8 | SHCFG, TAPCFG, TCFG, BIND01, BIND23, CC0,<br>CC1, WV0, WV1 |
| Shared configuration | index 16–21 | LFSR_LO/HI, POLY_LO/HI, LFCFG; SIG read-only |
| Host registers | 8-bit address | table in [section 10.5](#105-host-registers) |

Data map of the 512-word build ([cleo_mem.inc](spec/programs/cleo_mem.inc), [MEMMAP](spec/memmap.md)):

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/03_protocols/memory_data.dark.svg">
  <img alt="Program memory of Cleo: code and tables, the data regions of each program, and the three paths that read and write it: engines, host link and feeder" src="../diagrams/03_protocols/memory_data.light.svg">
</picture>

*Who reads and writes the memory, and the region of each program.*

| Words | Region | Used by |
|---|---|---|
| 0 to 293 | code and tables of the loaded programs | every program |
| 294 to 421 | 10BASE-T receive ring, when used; else code | Ethernet receiver |
| 422 to 454 | MDIO register box | mdio_phy.s |
| 455 to 464 | SWD boxes | swd_dp.s |
| 465 to 474 | USB buffers | usb_ls.s, usb_hc.s |
| 475 to 478 | fault word per engine | programs built with `FAULTS=1` |
| 479 | bridge mailbox | bridge_i2c_uart.s |
| 480 to 511 | UART to SPI bridge ring | bridge_uart_spi.s |

Code and tables stay below 422 (`MEM_DATA`); a program claims a data region only when it uses it.

Initialisation code does not use memory: the assembler emits it as host-injected instructions (`EXEC`, D030).

## 8. Reset, start, reload

- Reset (`rst_n` low ≥ 2 clk, or host `RST e` for one engine): engines stopped, pin states 0, timers stopped, FIFOs empty, pads disabled (`uo_out` = 0 except H_TX = 1, H_RDY = 0; `uio_oe` = 0).
- Data registers, memory and the LFSR are not reset (ARCH 9.1).
- Start of a program: `RST`, injected initialisation, injected `jmp entry`, `RUN`. One `RUN` mask can start several engines in the same clock.
- The chip keeps no state across deselect: the host reloads the full image every time (ARCH 9.3). One engine can be reloaded while the others run; host memory writes use free slots.

## 9. Timing closure

The rated clock is 50 MHz, with 2.059 ns of setup slack in the slow corner. Slack per corner, the clock rules and how timing was closed: [TIMING](timing.md).

## 10. Host link, chip side

- How the RP2350 on the Tiny Tapeout demo board talks to the chip.
- Normative text: [docs/spec/hostif.md](spec/hostif.md) (framing, commands, registers, errors) and [docs/spec/pins.md](spec/pins.md) section 2 (pins, clocking).
- Host code: [host/jspe.py](../host/jspe.py) and [host/examples/](../host/examples). Step by step on the demo board: [start-here guide](../template/README.md#9-the-board). `host/jspe.py` has not run on a board.
- The test suite runs it on a fake RP2350 with the simulator ([sw/tests/test_uart_link.py](../sw/tests/test_uart_link.py)).
- [test/test_uart.py](../test/test_uart.py) replays the same load sequence against the RTL.

### 10.1 Physical layer

| Item | Value |
|---|---|
| Pins | H_RX = `ui_in[3]`, H_TX = `uo_out[4]`, H_RDY = `uo_out[5]` (0 = ready) |
| Byte | 8N1, LSB first, idle high |
| Bit time | 16 clk after reset; 8 or 4 clk via register LINK. At 50 MHz: 3.125 / 6.25 / 12.5 Mbaud |
| Clocking | `clk` and the host baud rate come from one clock, so the ratio is exact |
| Flow control | H_RDY toward the host; none toward the chip's transmitter, so the host buffers H_TX |

- At clk = 48 MHz the link is exact at 3 Mbaud, 16 clk per bit, because the RP2350 UART clock stays at 48 MHz. Most host examples use that.
- At any other clk, call `machine.freq(f, f)` with `f = machine.freq()`, after `tt.clock_project_PWM(clk)` and before opening the UART.
- Without that call the link is 4 % off at 50 MHz and 0.26 % off at 40 MHz ([wiring 7.4](wiring.md#74-clock)). `host/coldstart.py` and every script in `host/examples` make it.
- `set_rate(8)` on the hardware UART also needs it, at 48 MHz too. `set_rate(4)` is out of the hardware UART's reach.
- A PIO link reaches 4 clk per bit, 12 Mbaud ([design](spec/pio_link_design.md)). It was emulated, not run on hardware.
- On the RP2350, H_RX is GPIO20 (UART1 TX), H_TX is GPIO37 (UART1 RX) and H_RDY is GPIO38 (UART1 CTS).
- A hardware CTS input stops within one byte. For H_TX a ring buffer of 4 KB or more is recommended.

Who uses the memory slot that no engine takes, in this order:

| Part | Value | Connects to |
|---|---|---|
| RP2350 | UART, 8N1 | H_RX to `jspe_link`; H_TX and H_RDY back |
| `jspe_link` | first at the host port | the memory port shared with the two blocks below |
| 10BASE-T receive block | second | the same port, writes received frames |
| Memory feeder, `jspe_feed` | third | the same port, reads bytes for an engine's FIFO |
| `jspe_arb` | one engine or the host port per clock | engines 0 to 3 in their own slots, the host port<br>in the others; output to the SRAM, 512 x 16 |

Drawn with every connection: [architecture diagram](#2-data-paths), [gallery](https://notcleo.github.io/cleo-gallery/#architecture).

### 10.2 Framing

- `ESC` = 0x1B in both directions; any other byte is stream data.
- After `ESC` comes one operation byte and its fixed number of raw argument bytes.
- Host → chip data goes to the RX FIFO of the engine chosen with `SEL`; chip → host data comes from the TX FIFO of the current stream, and the chip announces every stream change.

### 10.3 Commands (host → chip, byte after ESC)

| Op | Name | Arguments | Effect | Reply |
|---|---|---|---|---|
| 0x1B | literal | - | data byte 0x1B | - |
| 0x00–0x03 | `SEL e` | - | select engine e for data | - |
| 0x20\|m | `STOP m` | - | stop engines in mask m | - |
| 0x30\|m | `RUN m` | - | start engines in m in the same clock | - |
| 0x40\|m | `STEP m` | - | one instruction, then stop | - |
| 0x50\|m | `RST m` | - | engine reset + flush its FIFOs | - |
| 0x60\|e | `EXEC e` | word lo, hi | inject one instruction into stopped<br>engine e | - |
| 0x70 | `WRMEM` | addr lo, hi, n−1, n words | write 1–256 words | - |
| 0x71 | `RDMEM` | addr lo, hi, n−1 | read n words | `ESC 0xC1` + 2n bytes |
| 0x72 | `WRREG` | reg, lo, hi | write a host register | - |
| 0x73 | `RDREG` | reg | read a host register | `ESC 0xC3` lo hi |
| 0x74 | `SYNC` | - | none | `ESC 0xC4` + ID (0x4A10) |

### 10.4 Chip → host escapes

| Code | Meaning |
|---|---|
| 0x1B | literal data 0x1B |
| 0x00–0x03 | following data and events belong to engine e |
| 0x40\|c | event c (0–63) from `evt #c`, in stream order |
| 0x80\|e, 0x84\|e, 0x88\|e | engine e: overrun set / halted / trapped |
| 0x8C | link error (framing, break, unknown op, data with no stream, refused command, lost<br>memory write) |
| 0xC1, 0xC3, 0xC4 | replies to `RDMEM`, `RDREG`, `SYNC` |

- Scheduling: reply in progress, then notices, then engine streams (a stream is served until empty, or 4 entries when another engine has data waiting).
- Escape sequences are never interleaved, proven for any host behaviour in [formal/RESULTS.md](../formal/RESULTS.md) (link, a_esc).

### 10.5 Host registers

| Addr | Name | Access | Contents |
|---|---|---|---|
| 0x00 | ID | R | 0x4A10 |
| 0x01 | LINK | RW | bit time 16 / 8 / 4 clk |
| 0x02 | SLOTMAP | RW | memory slot owners, reset 0xE4; accepted only with all<br>engines stopped |
| 0x03 | SIG | RW | signal flags G7–G0 |
| 0x04 | FILT | W | input filter enables (16 inputs) |
| 0x05 | PINS | R | synchronized input levels |
| 0x06 | ECLR | W | clear overrun / halt-trap flags |
| 0x08–0x0B | EST0–3 | R | engine status: PC, running, waiting, overrun, trap,<br>halted, RX/TX FIFO not empty |
| 0x0C | FEED | RW | memory feeder: enable, target engine, done flag |
| 0x0D | FADDR | RW | next memory word the feeder reads |
| 0x0E | FLEN | RW | bytes still to feed |
| 0x10–0x1F | PAD_UO0–7, PAD_UIO0–7 | W | pad configuration: logical pin, engine, invert,<br>open-drain, enable |
| 0x20–0x24 | ERXCFG, ERXB, ERXS, ERXST, ERXCMD | RW / R / W | 10BASE-T receiver: enable, ring base and slot size,<br>drop and underrun counts, flag clear |

Engine registers are not host registers; the host reads them by `EXEC`-ing `push R0` and reading the stream.

### 10.6 Load image and procedure

The assembler writes a `.bin` image: header `"JSPE"`, version 1, record count, then records the host replays in order:

| Record | Host action |
|---|---|
| 0x06 CLK | stop if the host does not drive `clk` at the image's clk_hz (D089) |
| 0x05 RST | `STOP` + `RST` the image's engines |
| 0x02 REG | `WRREG` (SLOTMAP, FILT, PAD with `en` = 0, later PAD with `en` = 1) |
| 0x01 MEM | `WRMEM` in ≤ 256-word chunks, then `RDMEM` read-back and compare |
| 0x03 EXEC | `EXEC` initialisation instructions, then `jmp entry` |
| 0x04 RUN | `RUN` mask |

- Pads are enabled only after initialisation, so no pad drives a wrong level while the program is being set up.
- While other engines keep running, the read-back uses short `RDMEM`s (4 / 11 / 23 words at 16 / 8 / 4 clk per bit) so that their streams never wait more than 2 000 clk behind a reply (D088).
- Program load: 1 KB in ≈ 3.3 ms at 16 clk per bit (HOSTIF 8; a full 512-word image is 1 KB; the 128-word flop fallback is 256 bytes).

### 10.7 Bandwidth

| Item | Value (HOSTIF 8) |
|---|---|
| Raw rate per direction at 50 MHz | 312.5 / 625 / 1250 KB/s at 16 / 8 / 4 clk per bit |
| Overhead | 1 link byte per data byte (2 for 0x1B); stream change +2; event 2 bytes |
| Host → FIFO latency | 9.5 B + 3 clk after the start bit (155 / 79 / 41 clk) |
| FIFOs | 4 bytes each way per engine; H_RDY keeps 2 entries in reserve, so no host<br>byte is lost |
| With the PIO link (B = 4, 48 MHz) | 1.18 MB/s host → chip, 1.2 MB/s chip → host, into a 16 KB DMA ring; emulated<br>only |

The PIO rate holds only as fast as the consumer reads. On-board parsing was not measured, and 0.8 MB/s over USB CDC is an assumption.

- Replies hold the chip → host link.
- A reply (`RDMEM`, `RDREG`, `SYNC`) is sent before any stream byte, so engines that push without waiting must not lose bytes behind it.
- For a program whose receiver pushes at line rate (USB LS, CAN), the host sends no command with a reply while the bus is active.
- USB LS measured: one 4-byte `RDREG` reply at a packet tail overflowed the 4-entry FIFO at 16 clk per bit (usb_ls_design.md §9).
- Line levels are read on the RP2350's own GPIOs instead: the demo board wires every ASIC pin to the RP2350, and those GPIOs stay inputs with no pulls while the chip drives the pins.

### 10.8 Errors and recovery

- Every error is reported, nothing hangs the link: framing errors, breaks, unknown ops, data with no stream selected and refused commands give `ESC 0x8C`; a byte for a full RX FIFO sets that engine's OVR (`ESC 0x80|e`).
- Recovery from any host-side confusion: a break (H_RX low ≥ 11 bit times), then `SYNC`.
- After reset or deselect all state is lost and the host reloads (HOSTIF 6, 9).

The host library, the cold start of the board and the scenario runner: [SOFTWARE](software.md#5-host-library-hostjspepy).

## 11. Why this design

### 11.1 Why not a CPU, an eFPGA, fixed blocks or a PIO

| Alternative | What speaks for it | Why Cleo is not that | Where |
|---|---|---|---|
| One event-driven CPU with timed<br>pin channels (candidate C,<br>"CONDUCTOR") | familiar to program,<br>compact | slow to react as soon as two<br>protocols run | D009,<br>[ARCH_CANDIDATES](history/arch_candidates.md) |
| An eFPGA fabric | runs any logic | does not fit the area of<br>32 tiles next to a program<br>memory | D009 |
| Fixed blocks (a UART, an SPI, an<br>I2C block, line-code engines) | small and fast for<br>planned protocols | useless for every other protocol | D013, D029 |
| Hardware bit lanes with a field<br>sequencer (candidate A, "LANES") | fast for the protocols<br>whose lanes were built | the same limit as fixed blocks,<br>one level lower | D009, D017 |
| A PIO-style state machine | proven for pin timing | runs an instruction, then waits;<br>a late program loses the edge | D018, D019, D054 |

Cleo's instruction holds a guard and does its whole operation in the clock the event arrives. Events are latched, and the fixed memory slots let the assembler prove the worst-case reaction.

- The decisions that shaped the chip, what was rejected, and why.
- Every decision has a line in [docs/decisions.md](decisions.md) (format: decision | alternatives rejected | why | cost | protocols); the D-numbers below point there.
- The candidate architectures and their scoring are in [docs/history/arch_candidates.md](history/arch_candidates.md).

### 11.2 Every main decision and what it replaced

| # | Decision | Rejected | D-IDs |
|---|---|---|---|
| 1 | Four reactive engines; every instruction is<br>`guard : operation`, held until the guard fires | A "LANES" (hardware bit lanes + field<br>sequencer), C "CONDUCTOR" (one event-driven<br>CPU + timed pin channels), an eFPGA fabric | D009, D017 |
| 2 | One memory port, strict time division (4 slots),<br>1-word prefetch with jump folding; slot map set<br>at load time | fixed priority between engines; depth-2<br>prefetch; run-time slot donation | D018, D025,<br>D027 |
| 3 | Guard events are latched; a late instruction<br>answers late, a second event sets OVR | instantaneous (unlatched) events | D019 |
| 4 | Micro-loop as 2 bits inside the pin/shift<br>instruction, ended by the shifter's word<br>boundary | a `loop n` header word; a separate iteration<br>counter | D024 |
| 5 | Follow pin + word-boundary auto-transfer instead<br>of a shift-on-edge unit | an autonomous shifter armed by one<br>instruction | D020, D026 |
| 6 | Bit-level helpers are generic taps (parity, run<br>length, differential, shared LFSR), no line-code<br>engines | fixed NRZI / Manchester / stuffing / CRC<br>pipelines | D013, D029 |
| 7 | One owner per output pad, host-only drive enable | engine-side output binding with OR/priority<br>resolution; fixed pin roles | D014, D033 |
| 8 | 3-pin UART-style host link, clock-ratio-locked,<br>push model with escape-multiplexed streams | SPI host link (pull model); host on `uio`;<br>more pins | D001, D011,<br>D031 |
| 9 | Configuration and start go through the ISA<br>(`wcfg`, host-injected `EXEC`); no init code in<br>memory | a host configuration bus with read-back<br>muxes | D030 |
| 10 | Static arming bound in the assembler; waits<br>credited only by a stated `.assume` | trusting simulation alone; crediting<br>prefetch implicitly | D054, D100 |
| 11 | 16-bit data path | 8-bit data path with a 16-bit timer | D022 |
| 12 | Program memory in flops (128 x 16) after the<br>SRAM macro failed LVS; later the 512 x 16 macro<br>after a fixed power grid (shipped) | further macro attempts before the deadline<br>(taken up in v2 step 1) | D003, D010,<br>D062, D063,<br>D128–D131 |
| 13 | Pads load the engine's registered pin state<br>(+1 clk latency) to close timing | keeping the combinational pin-value → pad<br>path | D081 |

### 11.3 The decisions one by one

### 11.3.1 Reactive engines (D009, D017)

- The judging axis is protocols that were not designed in.
- LANES would have been fast for the protocols whose bit lanes were built and useless for the rest; CONDUCTOR puts every bit through one CPU and runs out of reaction time once two protocols run.
- An eFPGA fabric did not fit the area.
- Cleo makes the *wait* the instruction: an engine sits on one armed instruction and acts in the clock its event arrives, so the reaction is 3–4 clk + pad (ARCH 4.1) no matter what the protocol is.
- Everything protocol-specific is a program, which is what let WS2812, Manchester and CAN run later with no RTL change.

### 11.3.2 Time-division memory (D018, D025, D027)

- D010 first proposed fixed priority E0 > E1 > E2 > E3. That makes E3's fetch time depend on what the others do, and no static timing claim survives that.
- Strict time division makes every engine's fetch latency a function of the slot counter and a load-time map only: 2–5 clk with the default map, 2 clk solo.
- One prefetch word plus jump folding covers every MUST path.
- A second prefetch word (≈ 45 cells per engine) would only have helped SPI target multi-byte reads at 4 MHz in the default map, which the solo map already covers (ARCH 13).

### 11.3.3 Latched events (D019)

- With instantaneous events, an edge that arrives while the engine is fetching is simply lost and the protocol breaks silently.
- Latching turns that into "answered late", and the doubled flag makes a truly missed event visible as OVR.
- The cost is the stale-event hazard: a guard armed after an event fires on it at once. That bit the SPI target in Phase 4 (26 of 84 cases, D055) and is now a documented idiom (ISA 4).

### 11.3.4 Micro-loop in the instruction (D024)

- A loop header word costs an un-prefetched fetch on every turnaround; an iteration counter is a second counter next to the shifter's bit counter that already knows where the word ends.
- Two loop bits in the E instruction (`rep`, `head`, `tail`) cost no fetch on entry and exit on the word boundary. A whole SPI byte is one held pair.

### 11.3.5 Follow pin and auto-transfer (D020, D026)

- Phase 2b looked at a separate shift-on-edge unit to push the SPI target past 4 MHz.
- It was ≈ 60–75 cells per engine, a second mechanism for what the micro-loop already does, and S would change under a running instruction.
- The follow pin state (a pin tracks the shifter's out tap every clock) and auto-push/pull at the word boundary cost ≈ 35 cells per engine and serve any shifted stream, not only SPI (ARCH 13).

### 11.3.6 Generic taps, no line-code engines (D013, D029)

- Fixed NRZI, Manchester, stuffing and CRC pipelines are what a protocol chip normally has, and each one is a protocol designed in.
- Taps on the shifted bit (parity, run length with limit, differential, an alternate drive source `q`, a step of the shared 32-bit LFSR) cost one branch per bit instead of a hardware mode.
- CAN's bit stuffing (run-length 5 + `q`) and CRC-15 (shared LFSR) are built from these.

### 11.3.7 One owner per pad (D014, D033)

- Engine-side output binding with OR or priority resolution allows two engines to drive one pad.
- Making the pad pick its owner (and making the drive enable writable only by the host) rules out contention by construction and gives a monitor mode for free: a program loaded with every `en` = 0 cannot drive anything (ARCH 2.1; proven at top level, a_safe).
- Signal flags reuse the same bind sources, so engines coordinate through the pin machinery (D033).

### 11.3.8 3-pin host link (D001, D011, D031)

- All eight `uio` pins are the only bidirectional/open-drain group, so the host stays on `ui_in`/`uo_out` (D001).
- An SPI host link is a pull model: the chip would need hundreds of bytes of FIFO or continuous polling.
- An asynchronous link at a fixed ratio to `clk` (16, 8 or 4 clk per bit) with a CTS-style ready line lets the chip push stream data and events when it has them, using a hardware UART on the RP2350.
- 1 Mbaud full-duplex UART moves 32 % of the slowest link setting (HOSTIF 8).

### 11.3.9 Configuration through the ISA (D030)

- A host configuration bus would need a second access path into every engine register plus read-back muxes.
- Instead the host injects instructions into a stopped engine (`EXEC`), and initialisation is emitted by the assembler as injected instructions rather than stored code, which matters on a 128-word memory.

### 11.3.10 Static arming bound (D054, D100)

- Every program claim is of the form "the next guard is armed before the next event".
- The assembler computes that bound per path from the slot map and turns `.deadline` into an assembly error.
- D054 fixed the formula for non-uniform maps after the ISS caught a 13-clk path; D100 made it sound by crediting a prefetch only when the program states the wait (`.assume armed m`), which the ISS then checks in contract (T6).
- This tightened several published limits (uart_rx 1-clk stop→start, Manchester RX BIT ≥ 18).

### 11.3.11 16-bit data path (D022)

- An 8-bit path saves ≈ 290 synthesized cells per engine (7 % of the total) but costs two registers for every timer constant and 9-bit address, no 9-bit UART or I2C word and no 16-bit SPI word in one shift, and grows the I2C controller from 41 to ≈ 50 words.
- After D018 the execute path is ≈ 8 ns either way (ARCH 13).

### 11.3.12 Flop memory (D003, D010, D062, D063)

- The plan was one 512 x 16 IHP SRAM macro (45.3k µm²) with a 128 x 16 flop fallback.
- Its first layout run failed LVS on supply names inside the macro (`VDD!` vs `VDD`, D062). Our team had set that run as the last attempt.
- So the flop build became the product for a while. Its memory took 36 % of the logic, which is why CAN is written to fit 128 words.
- The cause was misread: pdngen had cut every supply strap at the macro edge, so its supply pins were never connected (D128).
- A power grid over all 40 supply columns of the macro fixed it.
- The SRAM build ships, with 512 words (D131). The flop build stays as a fallback (`-DJSPE_MEM_FLOP`).

### 11.3.13 Registered pin state to the pads (D081)

- An early layout failed setup in the slow corner on one path: from the pin level through guard, shifter and owner mux to the pad register.
- About 7 ns of it were three long, weakly driven nets.
- Feeding the owner mux from the engine's registered pin state cut the path in two. It costs one clock of pad latency in every program.
- The slack of each run: [notes on layout runs](misc.md#layout-runs-before-the-final-one).

### 11.4 Smaller decisions worth knowing

| Topic | Decision | D-IDs |
|---|---|---|
| ISA trim | `stgl`, `sbc`, `swap`, `not`, `wcfg SIG` removed after the Phase 3 review; 67<br>instructions | D048 |
| Area rule | placed cell area ≤ 60 % of the *core* (724.9k µm²), not the nominal die | D051, D063,<br>D083 |
| Area freeze | from Phase 7 RTL changes are bug fixes only; one since the freeze (D109) | D083, D109 |
| Reload while running | short `RDMEM` read-back chunks so running streams wait < 2 000 clk | D088 |
| Clock check in the image | `.bin` CLK record; the loader refuses a wrong `clk` | D089 |
| Formal method | wrappers around unmodified RTL, assume-guarantee: link proven against a<br>free host, so the sequencer's host obligations need no host rule | D106, D107,<br>D114, D116 |
| Flow tuning | AREA synthesis and fanout limits tried and reverted after failing<br>slow-corner setup | D119, D120,<br>D121 |
| Gate-level sign-off | all 45 tests on the netlist (CI `gl_test`, run 45553919240) | D122, D123 |

### 11.5 Why the engines are not pipelined

An engine finishes one instruction before the next one starts to wait. A deeper pipeline would not make programs faster, because with the default slot map the memory gives each engine one word every 4 clocks.

What an engine does for one instruction:

| Step | Clocks | Where the time goes |
|---|---|---|
| Fetch | 2 to 5, default slot map | waits for the engine's own memory slot, then one clock to read the SRAM |
| Wait | as long as the event takes | the guard is compared with pins, timer and FIFOs in every clock |
| Execute | 1 | pin, shifter, timer or ALU, all in the clock in which the guard is true |

What already overlaps:

- One word is prefetched. While an instruction waits, the next one is read, so it is ready 1 clock after the current one fires (D018).
- An unconditional `jmp` is followed inside the prefetch buffer and never executed, so a loop closes without a lost clock (D025).
- The loop bits in an instruction repeat it, or a pair, without any fetch (D024).
- Fetch and execute therefore run at the same time already. What is missing are several instructions in execution at once.

What a deeper pipeline would run into:

- Protocol code mostly waits. The time of a program is set by the bit rate on the wire, not by the instruction rate.
- The memory is the limit: one port, 512 words, four engines. More stages would wait for the same slot.
- A guard may depend on the instruction before it: a timer that was just started, a flag, a pin that was just driven. It could only be tested after that instruction is complete, or with extra forwarding logic.
- Many instructions are followed by a jump on a sampled bit. Every wrong guess would throw away fetched words, and the slots they used.
- The reaction would get slower: each register between the pin and the pad adds a clock to the 3 to 4 there are now.
- `.deadline` is a proof because an engine has few states. With a deeper pipeline the bound would depend on what is in every stage ([ISA section 8](isa.md#8-static-arming-bound)).

What it would have cost:

| Item | Number | Source |
|---|---|---|
| One engine | 52 484 µm² synthesized, and there are four | [AREA](area.md) |
| Second prefetch word | about 45 cells per engine, helps one SPI case that<br>the solo slot map covers already | D025 |
| Prefetching the target of a jump, built and measured | 11 450 µm² for four engines | D438 |
| The same, timing | setup slack of -1.215 ns in the slow corner at<br>50 MHz, so it was removed | D438 |

- The longest path ends at the inputs of the SRAM: a guard becomes true, and that decides which word is fetched next. A register in this path would add a clock to every fetch (D425).

With more area we would do this first, in this order:

1. A second SRAM macro (45 309 µm²), with two engines on each, so that every engine gets a slot every 2 clocks. That shortens the wait for a fetch, which is the real limit.
2. A second prefetch word, once the memory can fill it.
3. A CRC unit per engine, because today one unit is shared.
4. More engines rather than faster ones: protocols need parallel waiting more than arithmetic.

These are ideas. None of them has been built or measured, except the prefetcher above.

## 12. Hardcaml port

- [src_hardcaml/](../src_hardcaml/README.md) is a hand translation of the frozen RTL into Hardcaml: one OCaml module per Verilog module, with the same ports, hierarchy and instance names.
- All 19 modules are proven equivalent to `src/`, in the SRAM build and in the flop-memory build.
- The silicon is built from the Verilog, not from the port. How the proof works: [VERIFICATION](verification.md#17-hardcaml-equivalence).

## 13. Concept diagrams

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/01_concepts/four_cases.dark.svg">
  <img alt="When Cleo helps: hard IP and physical interface present or missing" src="../diagrams/01_concepts/four_cases.light.svg">
</picture>

*When Cleo helps: hard IP and physical interface present or missing.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/01_concepts/hard_ip_setup.dark.svg">
  <img alt="Hard IP: mode setup" src="../diagrams/01_concepts/hard_ip_setup.light.svg">
</picture>

*Hard IP: mode setup.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/01_concepts/hard_ip_tx.dark.svg">
  <img alt="Hard IP: transmit" src="../diagrams/01_concepts/hard_ip_tx.light.svg">
</picture>

*Hard IP: transmit.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/01_concepts/hard_ip_rx.dark.svg">
  <img alt="Hard IP: receive" src="../diagrams/01_concepts/hard_ip_rx.light.svg">
</picture>

*Hard IP: receive.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/01_concepts/cleo_case_a.dark.svg">
  <img alt="Case 3 (hard IP missing, physical interface present): Cleo fills the IP" src="../diagrams/01_concepts/cleo_case_a.light.svg">
</picture>

*Case 3 (hard IP missing, physical interface present): Cleo fills the IP.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/01_concepts/cleo_case_b.dark.svg">
  <img alt="Case 4 (hard IP and physical interface missing): Cleo plus a breakout Pmod" src="../diagrams/01_concepts/cleo_case_b.light.svg">
</picture>

*Case 4 (hard IP and physical interface missing): Cleo plus a breakout Pmod.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/01_concepts/cleo_load.dark.svg">
  <img alt="Cleo: how a protocol program is loaded and started" src="../diagrams/01_concepts/cleo_load.light.svg">
</picture>

*Cleo: how a protocol program is loaded and started.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/01_concepts/cleo_tx.dark.svg">
  <img alt="Cleo: transmit path inside the chip" src="../diagrams/01_concepts/cleo_tx.light.svg">
</picture>

*Cleo: transmit path inside the chip.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/01_concepts/cleo_rx.dark.svg">
  <img alt="Cleo: receive path inside the chip" src="../diagrams/01_concepts/cleo_rx.light.svg">
</picture>

*Cleo: receive path inside the chip.*

The placed chip, every block in its own colour ([scripts/layout_map.py](../scripts/layout_map.py)):

![The placed chip, each block in its own colour](../diagrams/09_layout/layout_map.png)

## 14. All diagrams

Every picture in [diagrams/](../diagrams/README.md), with its page in the [gallery](https://notcleo.github.io/cleo-gallery/). Its README also has the numbered steps of each drawing as a table.

| Diagram | Description | Gallery |
|---|---|---|
| [architecture](../diagrams/01_concepts/architecture.light.svg) | Cleo architecture: blocks and connections of the RTL | [view](https://notcleo.github.io/cleo-gallery/#architecture_diagram) |
| [four_cases](../diagrams/01_concepts/four_cases.light.svg) | When Cleo helps: hard IP and physical interface present or missing | [view](https://notcleo.github.io/cleo-gallery/#four_cases) |
| [hard_ip_setup](../diagrams/01_concepts/hard_ip_setup.light.svg) | Hard IP: mode setup | [view](https://notcleo.github.io/cleo-gallery/#hard_ip_setup) |
| [hard_ip_tx](../diagrams/01_concepts/hard_ip_tx.light.svg) | Hard IP: transmit | [view](https://notcleo.github.io/cleo-gallery/#hard_ip_tx) |
| [hard_ip_rx](../diagrams/01_concepts/hard_ip_rx.light.svg) | Hard IP: receive | [view](https://notcleo.github.io/cleo-gallery/#hard_ip_rx) |
| [cleo_case_a](../diagrams/01_concepts/cleo_case_a.light.svg) | Case 3 (hard IP missing, physical interface present): Cleo fills the IP | [view](https://notcleo.github.io/cleo-gallery/#cleo_case_a) |
| [cleo_case_b](../diagrams/01_concepts/cleo_case_b.light.svg) | Case 4 (hard IP and physical interface missing): Cleo plus a breakout Pmod | [view](https://notcleo.github.io/cleo-gallery/#cleo_case_b) |
| [cleo_load](../diagrams/01_concepts/cleo_load.light.svg) | Cleo: how a protocol program is loaded and started | [view](https://notcleo.github.io/cleo-gallery/#cleo_load) |
| [cleo_tx](../diagrams/01_concepts/cleo_tx.light.svg) | Cleo: transmit path inside the chip | [view](https://notcleo.github.io/cleo-gallery/#cleo_tx) |
| [cleo_rx](../diagrams/01_concepts/cleo_rx.light.svg) | Cleo: receive path inside the chip | [view](https://notcleo.github.io/cleo-gallery/#cleo_rx) |
| [demo_board_echo](../diagrams/01_concepts/demo_board_echo.light.svg) | UART echo on the demo board: which RP2350 pin meets which Cleo pin | [view](https://notcleo.github.io/cleo-gallery/#demo_board_echo) |
| [sensor_emulation](../diagrams/02_applications/sensor_emulation.light.svg) | Sensor emulation: Cleo is the I2C sensor and stretches one chosen read | [view](https://notcleo.github.io/cleo-gallery/#sensor_emulation) |
| [controller_reload](../diagrams/02_applications/controller_reload.light.svg) | Controller in a system: a new program for each protocol, no reset | [view](https://notcleo.github.io/cleo-gallery/#controller_reload) |
| [driver_test](../diagrams/02_applications/driver_test.light.svg) | Testing a driver or firmware with Cleo as the device | [view](https://notcleo.github.io/cleo-gallery/#driver_test) |
| [bus_monitor](../diagrams/02_applications/bus_monitor.light.svg) | Bus monitor: Cleo listens and never drives | [view](https://notcleo.github.io/cleo-gallery/#bus_monitor) |
| [protocol_bridge](../diagrams/02_applications/protocol_bridge.light.svg) | Protocol bridge: two engines, the data never passes through the host | [view](https://notcleo.github.io/cleo-gallery/#protocol_bridge) |
| [fault_testing](../diagrams/02_applications/fault_testing.light.svg) | Fault and robustness testing with -D FAULTS=1 | [view](https://notcleo.github.io/cleo-gallery/#fault_testing) |
| [hil_ci](../diagrams/02_applications/hil_ci.light.svg) | Scenario files: one YAML, run on ISS and RTL in CI, board plan ready | [view](https://notcleo.github.io/cleo-gallery/#hil_ci) |
| [jtag_ctrl](../diagrams/03_protocols/jtag_ctrl.light.svg) | JTAG controller (jtag_ctrl.s) | [view](https://notcleo.github.io/cleo-gallery/#jtag_ctrl) |
| [uart](../diagrams/03_protocols/uart.light.svg) | UART TX and RX (uart_tx.s on E0, uart_rx.s on E1) | [view](https://notcleo.github.io/cleo-gallery/#uart) |
| [spi_ctrl](../diagrams/03_protocols/spi_ctrl.light.svg) | SPI controller (spi_ctrl.s on E0) | [view](https://notcleo.github.io/cleo-gallery/#spi_ctrl) |
| [spi_tgt](../diagrams/03_protocols/spi_tgt.light.svg) | SPI target with a register table (spi_tgt.s on E0) | [view](https://notcleo.github.io/cleo-gallery/#spi_tgt) |
| [i2c_ctrl](../diagrams/03_protocols/i2c_ctrl.light.svg) | I2C controller (i2c_ctrl.s on E0) | [view](https://notcleo.github.io/cleo-gallery/#i2c_ctrl) |
| [i2c_tgt](../diagrams/03_protocols/i2c_tgt.light.svg) | I2C target: Cleo plays the sensor (i2c_tgt.s on E0) | [view](https://notcleo.github.io/cleo-gallery/#i2c_tgt) |
| [swd_host](../diagrams/03_protocols/swd_host.light.svg) | SWD host (swd_host.s on E0) | [view](https://notcleo.github.io/cleo-gallery/#swd_host) |
| [mdio_ctrl](../diagrams/03_protocols/mdio_ctrl.light.svg) | MDIO station, clause 22 and 45 (mdio_ctrl.s on E0) | [view](https://notcleo.github.io/cleo-gallery/#mdio_ctrl) |
| [can](../diagrams/03_protocols/can.light.svg) | CAN 2.0A/B node with a transceiver (can2b.s, XCVR=1) | [view](https://notcleo.github.io/cleo-gallery/#can) |
| [ws2812](../diagrams/03_protocols/ws2812.light.svg) | WS2812 / SK6812 LEDs (ws2812.s on E0) | [view](https://notcleo.github.io/cleo-gallery/#ws2812) |
| [manchester](../diagrams/03_protocols/manchester.light.svg) | Manchester TX and RX (manchester.s: TX on E0, RX on E1) | [view](https://notcleo.github.io/cleo-gallery/#manchester) |
| [usb_ls](../diagrams/03_protocols/usb_ls.light.svg) | USB 2.0 low-speed device (usb_ls.s: TX on E0, RX on E1) | [view](https://notcleo.github.io/cleo-gallery/#usb_ls) |
| [eth_tx](../diagrams/03_protocols/eth_tx.light.svg) | 10BASE-T transmit (eth_tx.s on E0, fed from memory by jspe_feed) | [view](https://notcleo.github.io/cleo-gallery/#eth_tx) |
| [eth_rx](../diagrams/03_protocols/eth_rx.light.svg) | 10BASE-T receive (hardware block jspe_eth_rx, frames into a memory ring) | [view](https://notcleo.github.io/cleo-gallery/#eth_rx) |
| [ethernet_10baset](../diagrams/03_protocols/ethernet_10baset.light.svg) | 10BASE-T on Cleo: transmit is a program, receive has dedicated RTL | [view](https://notcleo.github.io/cleo-gallery/#ethernet_10baset) |
| [eth_pmod](../diagrams/03_protocols/eth_pmod.light.svg) | Ethernet Pmod: the analog parts between Cleo and the RJ45 jack | [view](https://notcleo.github.io/cleo-gallery/#eth_pmod) |
| [how_a_protocol_runs](../diagrams/03_protocols/how_a_protocol_runs.light.svg) | How a protocol runs on Cleo (any program, any engine) | [view](https://notcleo.github.io/cleo-gallery/#how_a_protocol_runs) |
| [bridge_uart_spi](../diagrams/03_protocols/bridge_uart_spi.light.svg) | Bridge UART RX → SPI controller TX (bridge_uart_spi.s on E1 and E0) | [view](https://notcleo.github.io/cleo-gallery/#bridge_uart_spi) |
| [bridge_i2c_uart](../diagrams/03_protocols/bridge_i2c_uart.light.svg) | Bridge I2C target write → UART TX (bridge_i2c_uart.s on E0 and E1) | [view](https://notcleo.github.io/cleo-gallery/#bridge_i2c_uart) |
| [monitor](../diagrams/03_protocols/monitor.light.svg) | SPI monitor: two engines listen, no pad is driven (spi_mon.s on E0 and E1) | [view](https://notcleo.github.io/cleo-gallery/#monitor) |
| [fault_injection](../diagrams/03_protocols/fault_injection.light.svg) | Fault injection: a fault word per engine, written by the host, read by the engine<br>(uart_tx.s FAULTS=1) | [view](https://notcleo.github.io/cleo-gallery/#fault_injection) |
| [memory_data](../diagrams/03_protocols/memory_data.light.svg) | Data in program memory: tables, buffers, rings and the feeder | [view](https://notcleo.github.io/cleo-gallery/#memory_data) |
| [v01_lint](../diagrams/04_verification/v01_lint.light.svg) | 1 · Lint and structure: Verilator and yosys read every RTL file | [view](https://notcleo.github.io/cleo-gallery/#v01_lint) |
| [v02_isa_source](../diagrams/04_verification/v02_isa_source.light.svg) | 2 · One ISA source: isa.yaml generates every encoding | [view](https://notcleo.github.io/cleo-gallery/#v02_isa_source) |
| [v03_iss_tests](../diagrams/04_verification/v03_iss_tests.light.svg) | 3 · ISS and toolchain tests: all 112 programs against independent bus models | [view](https://notcleo.github.io/cleo-gallery/#v03_iss_tests) |
| [v04_bounds](../diagrams/04_verification/v04_bounds.light.svg) | 4 · Static arming bound against the ISS sweep | [view](https://notcleo.github.io/cleo-gallery/#v04_bounds) |
| [v05_block_tests](../diagrams/04_verification/v05_block_tests.light.svg) | 5 · RTL block tests: one cocotb test file per block | [view](https://notcleo.github.io/cleo-gallery/#v05_block_tests) |
| [v06_engine_lockstep](../diagrams/04_verification/v06_engine_lockstep.light.svg) | 6 · Engine lockstep: one RTL engine against the ISS, clock by clock | [view](https://notcleo.github.io/cleo-gallery/#v06_engine_lockstep) |
| [v07_system_lockstep](../diagrams/04_verification/v07_system_lockstep.light.svg) | 7 · System lockstep: the whole chip against the ISS at the pads | [view](https://notcleo.github.io/cleo-gallery/#v07_system_lockstep) |
| [v08_random](../diagrams/04_verification/v08_random.light.svg) | 8 · Random regression: random programs (RND1) and random protocol traffic (RND2) | [view](https://notcleo.github.io/cleo-gallery/#v08_random) |
| [v09_coverage](../diagrams/04_verification/v09_coverage.light.svg) | 9 · Coverage: what the tests and proofs reach | [view](https://notcleo.github.io/cleo-gallery/#v09_coverage) |
| [v10_formal](../diagrams/04_verification/v10_formal.light.svg) | 10 · Formal: every block proven against properties from the spec | [view](https://notcleo.github.io/cleo-gallery/#v10_formal) |
| [v11_mutation](../diagrams/04_verification/v11_mutation.light.svg) | 11 · Mutation: do the formal properties catch real faults? | [view](https://notcleo.github.io/cleo-gallery/#v11_mutation) |
| [v12_gate_level](../diagrams/04_verification/v12_gate_level.light.svg) | 12 · Gate level: the system tests on the post-layout netlist | [view](https://notcleo.github.io/cleo-gallery/#v12_gate_level) |
| [v13_sdf](../diagrams/04_verification/v13_sdf.light.svg) | 13 · SDF simulation: the netlist with slow-corner delays | [view](https://notcleo.github.io/cleo-gallery/#v13_sdf) |
| [v14_neteq](../diagrams/04_verification/v14_neteq.light.svg) | 14 · Netlist equivalence: the post-route netlist computes the RTL | [view](https://notcleo.github.io/cleo-gallery/#v14_neteq) |
| [v15_signoff](../diagrams/04_verification/v15_signoff.light.svg) | 15 · Physical sign-off: timing, layout checks, power | [view](https://notcleo.github.io/cleo-gallery/#v15_signoff) |
| [v16_power](../diagrams/04_verification/v16_power.light.svg) | 16 · Power from real workloads, and IR drop | [view](https://notcleo.github.io/cleo-gallery/#v16_power) |
| [v17_margin](../diagrams/04_verification/v17_margin.light.svg) | 17 · Timing margin: sweep two parameters, compare with the predicted boundary | [view](https://notcleo.github.io/cleo-gallery/#v17_margin) |
| [v18_sigrok](../diagrams/04_verification/v18_sigrok.light.svg) | 18 · sigrok cross-check: third-party decoders read the RTL pads | [view](https://notcleo.github.io/cleo-gallery/#v18_sigrok) |
| [v19a_openocd](../diagrams/04_verification/v19a_openocd.light.svg) | 19a · Interop: unmodified OpenOCD debugs Cleo over JTAG and SWD | [view](https://notcleo.github.io/cleo-gallery/#v19a_openocd) |
| [v19b_usbip](../diagrams/04_verification/v19b_usbip.light.svg) | 19b · Interop: the Linux kernel enumerates Cleo's USB device over USB/IP | [view](https://notcleo.github.io/cleo-gallery/#v19b_usbip) |
| [v19c_arp_tap](../diagrams/04_verification/v19c_arp_tap.light.svg) | 19c · Interop: Linux resolves Cleo's address with ARP over a TAP device | [view](https://notcleo.github.io/cleo-gallery/#v19c_arp_tap) |
| [v20_pio_model](../diagrams/04_verification/v20_pio_model.light.svg) | 20 · PIO host link: checked on a PIO model that two references agree with | [view](https://notcleo.github.io/cleo-gallery/#v20_pio_model) |
| [v21_scenario](../diagrams/04_verification/v21_scenario.light.svg) | 21 · Scenario runner: one YAML file, checked, then run on the ISS, the RTL or a<br>board | [view](https://notcleo.github.io/cleo-gallery/#v21_scenario) |
| [v22_trial](../diagrams/04_verification/v22_trial.light.svg) | 22 · Flexibility trial: five protocols drawn by a public beacon, on the frozen chip | [view](https://notcleo.github.io/cleo-gallery/#v22_trial) |
| [v24_overview](../diagrams/04_verification/v24_overview.light.svg) | 24 · Every method, by the layer it checks | [view](https://notcleo.github.io/cleo-gallery/#v24_overview) |
| [formats](../diagrams/08_isa/formats.light.svg) | The 6 instruction formats, field by field | [view](https://notcleo.github.io/cleo-gallery/#isa_formats) |
| [pmod_pins](../diagrams/09_layout/pmod_pins.light.svg) | Pin numbers of the three Pmod headers on the demo board | [view](https://notcleo.github.io/cleo-gallery/#pmod_pins) |
| [buf5_schematic](../diagrams/06_schematics/buf5_schematic.light.svg) | Schematic: APA102, servo, PPM, DShot, SENT output at 5 V | [view](https://notcleo.github.io/cleo-gallery/#buf5_schematic) |
| [can_bench_schematic](../diagrams/06_schematics/can_bench_schematic.light.svg) | Schematic: CAN bench bus, no transceiver | [view](https://notcleo.github.io/cleo-gallery/#can_bench_schematic) |
| [can_schematic](../diagrams/06_schematics/can_schematic.light.svg) | Schematic: CAN with a transceiver (XCVR=1) | [view](https://notcleo.github.io/cleo-gallery/#can_schematic) |
| [cec_schematic](../diagrams/06_schematics/cec_schematic.light.svg) | Schematic: HDMI-CEC | [view](https://notcleo.github.io/cleo-gallery/#cec_schematic) |
| [dali_schematic](../diagrams/06_schematics/dali_schematic.light.svg) | Schematic: DALI | [view](https://notcleo.github.io/cleo-gallery/#dali_schematic) |
| [div5_schematic](../diagrams/06_schematics/div5_schematic.light.svg) | Schematic: HC-SR04, HX711, SENT, Wiegand input from 5 V parts | [view](https://notcleo.github.io/cleo-gallery/#div5_schematic) |
| [eth_schematic](../diagrams/06_schematics/eth_schematic.light.svg) | Schematic: 10BASE-T Ethernet | [view](https://notcleo.github.io/cleo-gallery/#eth_schematic) |
| [hd_schematic](../diagrams/06_schematics/hd_schematic.light.svg) | Schematic: Single-wire UART, UPDI, SDI-12 | [view](https://notcleo.github.io/cleo-gallery/#hd_schematic) |
| [i2c_schematic](../diagrams/06_schematics/i2c_schematic.light.svg) | Schematic: I2C, SMBus | [view](https://notcleo.github.io/cleo-gallery/#i2c_schematic) |
| [i2s_schematic](../diagrams/06_schematics/i2s_schematic.light.svg) | Schematic: I2S | [view](https://notcleo.github.io/cleo-gallery/#i2s_schematic) |
| [ir_schematic](../diagrams/06_schematics/ir_schematic.light.svg) | Schematic: Infrared remote control | [view](https://notcleo.github.io/cleo-gallery/#ir_schematic) |
| [irda_schematic](../diagrams/06_schematics/irda_schematic.light.svg) | Schematic: IrDA SIR | [view](https://notcleo.github.io/cleo-gallery/#irda_schematic) |
| [iso7816_schematic](../diagrams/06_schematics/iso7816_schematic.light.svg) | Schematic: ISO 7816 smart card | [view](https://notcleo.github.io/cleo-gallery/#iso7816_schematic) |
| [j1850_schematic](../diagrams/06_schematics/j1850_schematic.light.svg) | Schematic: SAE J1850 (VPW, PWM) | [view](https://notcleo.github.io/cleo-gallery/#j1850_schematic) |
| [lin_schematic](../diagrams/06_schematics/lin_schematic.light.svg) | Schematic: LIN | [view](https://notcleo.github.io/cleo-gallery/#lin_schematic) |
| [lpc_schematic](../diagrams/06_schematics/lpc_schematic.light.svg) | Schematic: LPC bus, SEGA Maple | [view](https://notcleo.github.io/cleo-gallery/#lpc_schematic) |
| [mdio_schematic](../diagrams/06_schematics/mdio_schematic.light.svg) | Schematic: MDIO | [view](https://notcleo.github.io/cleo-gallery/#mdio_schematic) |
| [midi_schematic](../diagrams/06_schematics/midi_schematic.light.svg) | Schematic: MIDI | [view](https://notcleo.github.io/cleo-gallery/#midi_schematic) |
| [mii_schematic](../diagrams/06_schematics/mii_schematic.light.svg) | Schematic: MII transmit, 10 Mbit/s | [view](https://notcleo.github.io/cleo-gallery/#mii_schematic) |
| [od_one_schematic](../diagrams/06_schematics/od_one_schematic.light.svg) | Schematic: TM1637 display, SWIM | [view](https://notcleo.github.io/cleo-gallery/#od_one_schematic) |
| [onewire_schematic](../diagrams/06_schematics/onewire_schematic.light.svg) | Schematic: 1-Wire, DHT22 | [view](https://notcleo.github.io/cleo-gallery/#onewire_schematic) |
| [ps2_schematic](../diagrams/06_schematics/ps2_schematic.light.svg) | Schematic: PS/2 | [view](https://notcleo.github.io/cleo-gallery/#ps2_schematic) |
| [psi5_schematic](../diagrams/06_schematics/psi5_schematic.light.svg) | Schematic: PSI5 | [view](https://notcleo.github.io/cleo-gallery/#psi5_schematic) |
| [qspi_schematic](../diagrams/06_schematics/qspi_schematic.light.svg) | Schematic: Quad SPI flash | [view](https://notcleo.github.io/cleo-gallery/#qspi_schematic) |
| [rfid_schematic](../diagrams/06_schematics/rfid_schematic.light.svg) | Schematic: EM4100 RFID, Qi backchannel | [view](https://notcleo.github.io/cleo-gallery/#rfid_schematic) |
| [rs232_schematic](../diagrams/06_schematics/rs232_schematic.light.svg) | Schematic: RS-232 | [view](https://notcleo.github.io/cleo-gallery/#rs232_schematic) |
| [rs422_schematic](../diagrams/06_schematics/rs422_schematic.light.svg) | Schematic: SSI and BiSS-C encoders, IRIG-B | [view](https://notcleo.github.io/cleo-gallery/#rs422_schematic) |
| [rs485_schematic](../diagrams/06_schematics/rs485_schematic.light.svg) | Schematic: RS-485, Modbus RTU, DMX512, PROFIBUS | [view](https://notcleo.github.io/cleo-gallery/#rs485_schematic) |
| [sd_schematic](../diagrams/06_schematics/sd_schematic.light.svg) | Schematic: SD card (SPI mode) | [view](https://notcleo.github.io/cleo-gallery/#sd_schematic) |
| [spdif_schematic](../diagrams/06_schematics/spdif_schematic.light.svg) | Schematic: S/PDIF, SMPTE LTC, Differential Manchester | [view](https://notcleo.github.io/cleo-gallery/#spdif_schematic) |
| [spi_cs_schematic](../diagrams/06_schematics/spi_cs_schematic.light.svg) | Schematic: SPI with four chip selects (NCS=4) | [view](https://notcleo.github.io/cleo-gallery/#spi_cs_schematic) |
| [eth_tx](../diagrams/06_schematics/spice/eth_tx.light.svg) | SPICE: 10BASE-T transmit, level at the RJ45 | [view](https://notcleo.github.io/cleo-gallery/#eth_tx_level) |
| [i2c_rise](../diagrams/06_schematics/spice/i2c_rise.light.svg) | SPICE: I2C rise time against bus capacitance | [view](https://notcleo.github.io/cleo-gallery/#i2c_rise) |
| [ws2812_level](../diagrams/06_schematics/spice/ws2812_level.light.svg) | SPICE: WS2812 data level and supply of a 5 V strip | [view](https://notcleo.github.io/cleo-gallery/#ws2812_level) |
| [spw_schematic](../diagrams/06_schematics/spw_schematic.light.svg) | Schematic: SpaceWire | [view](https://notcleo.github.io/cleo-gallery/#spw_schematic) |
| [swd_schematic](../diagrams/06_schematics/swd_schematic.light.svg) | Schematic: SWD | [view](https://notcleo.github.io/cleo-gallery/#swd_schematic) |
| [usb_dev_schematic](../diagrams/06_schematics/usb_dev_schematic.light.svg) | Schematic: USB low speed, device | [view](https://notcleo.github.io/cleo-gallery/#usb_dev_schematic) |
| [usb_host_schematic](../diagrams/06_schematics/usb_host_schematic.light.svg) | Schematic: USB low speed, host | [view](https://notcleo.github.io/cleo-gallery/#usb_host_schematic) |
| [wiegand_schematic](../diagrams/06_schematics/wiegand_schematic.light.svg) | Schematic: Wiegand output to a 5 V panel | [view](https://notcleo.github.io/cleo-gallery/#wiegand_schematic) |
| [ws2812_schematic](../diagrams/06_schematics/ws2812_schematic.light.svg) | Schematic: WS2812, SK6812 strip at 5 V | [view](https://notcleo.github.io/cleo-gallery/#ws2812_schematic) |
| [buf5_wiring](../diagrams/07_wiring/buf5_wiring.light.svg) | Wiring: APA102, servo, PPM, DShot, SENT output at 5 V | [view](https://notcleo.github.io/cleo-gallery/#buf5_wiring) |
| [can_bench_wiring](../diagrams/07_wiring/can_bench_wiring.light.svg) | Wiring: CAN bench bus, no transceiver | [view](https://notcleo.github.io/cleo-gallery/#can_bench_wiring) |
| [can_wiring](../diagrams/07_wiring/can_wiring.light.svg) | Wiring: CAN with a transceiver (XCVR=1) | [view](https://notcleo.github.io/cleo-gallery/#can_wiring) |
| [cec_wiring](../diagrams/07_wiring/cec_wiring.light.svg) | Wiring: HDMI-CEC | [view](https://notcleo.github.io/cleo-gallery/#cec_wiring) |
| [dali_wiring](../diagrams/07_wiring/dali_wiring.light.svg) | Wiring: DALI | [view](https://notcleo.github.io/cleo-gallery/#dali_wiring) |
| [div5_wiring](../diagrams/07_wiring/div5_wiring.light.svg) | Wiring: HC-SR04, HX711, SENT, Wiegand input from 5 V parts | [view](https://notcleo.github.io/cleo-gallery/#div5_wiring) |
| [eth_wiring](../diagrams/07_wiring/eth_wiring.light.svg) | Wiring: 10BASE-T Ethernet | [view](https://notcleo.github.io/cleo-gallery/#eth_wiring) |
| [hd_wiring](../diagrams/07_wiring/hd_wiring.light.svg) | Wiring: Single-wire UART, UPDI, SDI-12 | [view](https://notcleo.github.io/cleo-gallery/#hd_wiring) |
| [i2c_wiring](../diagrams/07_wiring/i2c_wiring.light.svg) | Wiring: I2C, SMBus | [view](https://notcleo.github.io/cleo-gallery/#i2c_wiring) |
| [i2s_wiring](../diagrams/07_wiring/i2s_wiring.light.svg) | Wiring: I2S | [view](https://notcleo.github.io/cleo-gallery/#i2s_wiring) |
| [ir_wiring](../diagrams/07_wiring/ir_wiring.light.svg) | Wiring: Infrared remote control | [view](https://notcleo.github.io/cleo-gallery/#ir_wiring) |
| [irda_wiring](../diagrams/07_wiring/irda_wiring.light.svg) | Wiring: IrDA SIR | [view](https://notcleo.github.io/cleo-gallery/#irda_wiring) |
| [iso7816_wiring](../diagrams/07_wiring/iso7816_wiring.light.svg) | Wiring: ISO 7816 smart card | [view](https://notcleo.github.io/cleo-gallery/#iso7816_wiring) |
| [j1850_wiring](../diagrams/07_wiring/j1850_wiring.light.svg) | Wiring: SAE J1850 (VPW, PWM) | [view](https://notcleo.github.io/cleo-gallery/#j1850_wiring) |
| [lin_wiring](../diagrams/07_wiring/lin_wiring.light.svg) | Wiring: LIN | [view](https://notcleo.github.io/cleo-gallery/#lin_wiring) |
| [lpc_wiring](../diagrams/07_wiring/lpc_wiring.light.svg) | Wiring: LPC bus, SEGA Maple | [view](https://notcleo.github.io/cleo-gallery/#lpc_wiring) |
| [mdio_wiring](../diagrams/07_wiring/mdio_wiring.light.svg) | Wiring: MDIO | [view](https://notcleo.github.io/cleo-gallery/#mdio_wiring) |
| [midi_wiring](../diagrams/07_wiring/midi_wiring.light.svg) | Wiring: MIDI | [view](https://notcleo.github.io/cleo-gallery/#midi_wiring) |
| [mii_wiring](../diagrams/07_wiring/mii_wiring.light.svg) | Wiring: MII transmit, 10 Mbit/s | [view](https://notcleo.github.io/cleo-gallery/#mii_wiring) |
| [od_one_wiring](../diagrams/07_wiring/od_one_wiring.light.svg) | Wiring: TM1637 display, SWIM | [view](https://notcleo.github.io/cleo-gallery/#od_one_wiring) |
| [onewire_wiring](../diagrams/07_wiring/onewire_wiring.light.svg) | Wiring: 1-Wire, DHT22 | [view](https://notcleo.github.io/cleo-gallery/#onewire_wiring) |
| [ps2_wiring](../diagrams/07_wiring/ps2_wiring.light.svg) | Wiring: PS/2 | [view](https://notcleo.github.io/cleo-gallery/#ps2_wiring) |
| [psi5_wiring](../diagrams/07_wiring/psi5_wiring.light.svg) | Wiring: PSI5 | [view](https://notcleo.github.io/cleo-gallery/#psi5_wiring) |
| [qspi_wiring](../diagrams/07_wiring/qspi_wiring.light.svg) | Wiring: Quad SPI flash | [view](https://notcleo.github.io/cleo-gallery/#qspi_wiring) |
| [rfid_wiring](../diagrams/07_wiring/rfid_wiring.light.svg) | Wiring: EM4100 RFID, Qi backchannel | [view](https://notcleo.github.io/cleo-gallery/#rfid_wiring) |
| [rs232_wiring](../diagrams/07_wiring/rs232_wiring.light.svg) | Wiring: RS-232 | [view](https://notcleo.github.io/cleo-gallery/#rs232_wiring) |
| [rs422_wiring](../diagrams/07_wiring/rs422_wiring.light.svg) | Wiring: SSI and BiSS-C encoders, IRIG-B | [view](https://notcleo.github.io/cleo-gallery/#rs422_wiring) |
| [rs485_wiring](../diagrams/07_wiring/rs485_wiring.light.svg) | Wiring: RS-485, Modbus RTU, DMX512, PROFIBUS | [view](https://notcleo.github.io/cleo-gallery/#rs485_wiring) |
| [sd_wiring](../diagrams/07_wiring/sd_wiring.light.svg) | Wiring: SD card (SPI mode) | [view](https://notcleo.github.io/cleo-gallery/#sd_wiring) |
| [spdif_wiring](../diagrams/07_wiring/spdif_wiring.light.svg) | Wiring: S/PDIF, SMPTE LTC, Differential Manchester | [view](https://notcleo.github.io/cleo-gallery/#spdif_wiring) |
| [spi_cs_wiring](../diagrams/07_wiring/spi_cs_wiring.light.svg) | Wiring: SPI with four chip selects (NCS=4) | [view](https://notcleo.github.io/cleo-gallery/#spi_cs_wiring) |
| [spw_wiring](../diagrams/07_wiring/spw_wiring.light.svg) | Wiring: SpaceWire | [view](https://notcleo.github.io/cleo-gallery/#spw_wiring) |
| [swd_wiring](../diagrams/07_wiring/swd_wiring.light.svg) | Wiring: SWD | [view](https://notcleo.github.io/cleo-gallery/#swd_wiring) |
| [usb_dev_wiring](../diagrams/07_wiring/usb_dev_wiring.light.svg) | Wiring: USB low speed, device | [view](https://notcleo.github.io/cleo-gallery/#usb_dev_wiring) |
| [usb_host_wiring](../diagrams/07_wiring/usb_host_wiring.light.svg) | Wiring: USB low speed, host | [view](https://notcleo.github.io/cleo-gallery/#usb_host_wiring) |
| [use_reload_wiring](../diagrams/07_wiring/use_reload_wiring.light.svg) | Wiring: Controller in a system: UART, SPI and I2C devices | [view](https://notcleo.github.io/cleo-gallery/#use_reload_wiring) |
| [use_sensor_wiring](../diagrams/07_wiring/use_sensor_wiring.light.svg) | Wiring: Sensor-driver bench: Cleo as the I2C sensor | [view](https://notcleo.github.io/cleo-gallery/#use_sensor_wiring) |
| [wiegand_wiring](../diagrams/07_wiring/wiegand_wiring.light.svg) | Wiring: Wiegand output to a 5 V panel | [view](https://notcleo.github.io/cleo-gallery/#wiegand_wiring) |
| [ws2812_wiring](../diagrams/07_wiring/ws2812_wiring.light.svg) | Wiring: WS2812, SK6812 strip at 5 V | [view](https://notcleo.github.io/cleo-gallery/#ws2812_wiring) |
| [layout_map](../diagrams/09_layout/layout_map.png) | The placed chip, each block in its own colour | [view](https://notcleo.github.io/cleo-gallery/#layout_map) |

## 15. Glossary

| Term | Meaning |
|---|---|
| engine | one of four identical units that hold and execute one instruction at a time (E0–E3) |
| guard | the event an instruction waits for: `@tick`, `@rise p0`, `@hrx`, …; written `guard : operation` |
| slot map | which engine owns each of the four memory slots; it fixes every engine's fetch time |
| arming bound | the assembler's worst-case clocks from one guard firing to the next being armed; `.deadline` turns<br>it into an error |
| host link | the 3-pin UART-style link to the RP2350 that loads programs and carries data |
| ISS | instruction-set simulator, the cycle-accurate Python model of the chip ([sw/jspe_iss.py](../sw/jspe_iss.py)) |
| lockstep | RTL and ISS run together, and every output pad is compared in every clock |
| GL | gate level: simulation of the post-layout netlist with the IHP cell models |
| X start-up | a gate-level run where every flip-flop starts unknown; the models keep X values that silicon would<br>not have |
| Pmod | a small plug-in board on the demo board's connectors |
