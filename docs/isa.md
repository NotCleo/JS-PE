# Instruction set

Every instruction is `guard : operation`: the engine holds it until the guard is true, then does the whole operation in that clock.
This page explains the execution model, every opcode, guard, register and assembler directive, and why the instruction set looks this way.
The normative text is [spec/isa.md](spec/isa.md), the encodings come from [isa.yaml](spec/isa.yaml), and the tables of section 12 as a printable card are [isa_card.pdf](isa_card.pdf).

- [1. Execution model](#1-execution-model)
- [2. Formats](#2-formats)
- [3. Registers and flags](#3-registers-and-flags)
- [4. Guards](#4-guards)
- [5. Instructions by group](#5-instructions-by-group)
- [6. Configuration registers](#6-configuration-registers)
- [7. Assembler](#7-assembler)
- [8. Static arming bound](#8-static-arming-bound)
- [9. Encoding summary](#9-encoding-summary)
- [10. Worked timing example](#10-worked-timing-example)
- [11. Modes at a glance](#11-modes-at-a-glance)
- [12. Every encoding](#12-every-encoding)
- [13. Idioms, reasons and rejected alternatives](#13-idioms-reasons-and-rejected-alternatives)

The reader's version of the instruction set. Normative text: [docs/spec/isa.md](spec/isa.md). Machine-readable source for the assembler, the ISS and the RTL decoder: [docs/spec/isa.yaml](spec/isa.yaml) (67 instruction entries, 6 formats, 15 configuration registers). [sw/gen_isa.py](../sw/gen_isa.py) generates [sw/isa_def.py](../sw/isa_def.py) and [src/jspe_isa.vh](../src/jspe_isa.vh) from it, and the formal decoder check (`formal/fv_seq_dec.v`, k=1) proves the RTL decoder matches it.

## 1. Execution model

Each engine holds one armed instruction `guard : operation`. It waits until the guard is true, does the whole operation in that clock, and the next instruction is armed 1 clk later if it was prefetched (else 2–5 clk with the default slot map). Formats without a guard field act as `always`. Two watchers can preempt any wait. Pin edges and timer events that occur while the engine is busy are latched and answered late; a second one while the first is pending sets the sticky OVR flag. Section 10 follows one edge through the chip clock by clock.

## 2. Formats

```
bit      15 14 13 12 11 10  9  8  7  6  5  4  3  2  1  0
E         0 [ pa ] [  aa  ] pb [ ab ]  s [ rr ] [  guard  ]   pin/shift instant
JP        1  0 lv [ pin] [       rel7       ] [  guard  ]   jump on pin level
JF        1  1  0  0 [    cond     ] [       rel7       ]   jump on flag
GM        1  1  0  1 [sub ] [       x6       ] [  guard  ]   move, stream, timer, control, event
IM        1  1  1  0 [ op ] [ rd ] [         imm8         ]   immediate
RX        1  1  1  1 [               x12                 ]   ALU, memory, configuration, far jump
```

| Format | Waits on a guard | Instructions | Clocks fire → done |
|---|---|---|---|
| E | yes | `pin` actions on up to two logical pins, optional `shin`, loop field | 1 |
| JP | yes | `jhi`, `jlo` (jump on a pin level, ±64 words) | 1 |
| JF | no | `jmp` and 24 conditional jumps on flags | 1 |
| GM | yes | `mov`, stream (`push`, `pushh`, `pull`, `pullh`), timer (`tsync`, `tset`, `tstop`), `smp`, `wrst`, `ovclr`, `ret`, `halt`, `sset`, `sclr`, `watch`, `evt` | 1 |
| IM | no | `li`, `lih`, `add #`, `cmp #` (isa.yaml: `addi`, `cmpi`) | 1 |
| RX | no | 12 ALU ops, `jmp` absolute (isa.yaml: `jmpa`), `call`, `ld`, `st`, `wcfg`, `rcfg` | 1; `ld` 2–5, `st` 1–4 |

Every encoding not listed is undefined and traps the engine (halts it with the trap flag and a notice to the host).

## 3. Registers and flags

| Code | Register | Bits | Use |
|---|---|---|---|
| 0–2 | R0, R1, R2 | 16 | general |
| 3 | S | 16 | shifter word |
| 4 | P | 16 | timer period |
| 5 | C | 16 | timer compare (tock) |
| 6 | T | 16 | timer count, read-only |
| 7 | L | 9 | link register |

T is read-only: a write to it is ignored. Programs use that: `shl T, rs` sets CY = bit 15 of rs (and Z) without changing rs; `ld T, [rb]` spends one memory access and changes no register or flag.

Flags: Z, CY (ALU); B (last bit), PAR (word parity), RUN (run-length condition), N ≠ 0 (`w`, word incomplete), OVR (sticky overrun), MIS (input level ≠ last bit this engine drove: arbitration and collision detect).

## 4. Guards

| Code | Guard | True when |
|---|---|---|
| 0 | (none) / `@always` | every clock |
| 1, 2 | `@tick`, `@tock` | timer reached 0 / equals C (latched) |
| 3, 4 | `@hrx`, `@htx` | RX FIFO not empty / TX FIFO not full (level) |
| 5, 6 | `@c0`, `@c1` | condition cell output 1 (level) |
| 7 | `@never` | never; only a watcher or the host ends the wait |
| 8–11 | `@rise p0`…`p3` | rising edge of a logical pin (latched) |
| 12–15 | `@fall p0`…`p3` | falling edge (latched) |

A latched event that arrived before the guard was armed fires it at once ("stale event", D055); isa.md 4 gives the idiom that forces one waiting clock where that matters.

## 5. Instructions by group

| Group | Instructions | What they do |
|---|---|---|
| Pin and shift (E) | `pK <- 0 \| 1 \| z \| d \| out \| q \| f`, `pK <- t` (p0, p1), `shin`, `nop`, `loop { … }` | drive 0/1, release (`z`), drive the data bit (`d`), drive and shift (`out`), drive an alternate tap (`q`: parity, inverted bit, stuff bit), follow the shifter (`f`), toggle (`t`); sample a bit into S (`shin`); repeat or pair-loop until a word completes |
| Pin level jump (JP) | `jhi pK, l`, `jlo pK, l` | branch on a live pin level, optionally after a guard |
| Flag jump (JF) | `jmp`, `jz/jnz`, `jc/jnc`, `jb/jnb`, `jpar/jnpar`, `jrun/jnrun`, `jw/jnw`, `jrx/jnrx`, `jtx/jntx`, `jc0/jnc0`, `jc1/jnc1`, `jovr/jnovr`, `jmis/jnmis` | relative branch on a flag; unconditional `jmp` is folded by the prefetcher (no execute clock) |
| Move | `mov rd, rs` | register copy; `mov rd, T` captures the timer |
| Stream | `push`, `pushh`, `pull`, `pullh`, `evt #c` | byte to/from the host FIFOs (low or high half); `evt` sends a 6-bit event code in stream order |
| Timer | `tsync`, `tset rs`, `tstop` | periodic start from P, one-shot start from a register, stop |
| Shifter control | `smp`, `wrst` | sample a bit without shifting it in (parity, stuff, ACK bits); restart the word |
| Control | `ret`, `halt`, `watch #m`, `ovclr` | return from `call` or a call-mode watcher; stop with a notice; enable watchers; clear OVR |
| Signals | `sset #n`, `sclr #n` | set/clear inter-engine flag G n |
| Immediate | `li`, `lih`, `add rd, #s8`, `cmp rd, #u8` | load low byte (zero-extend) / high byte, add, compare |
| ALU | `add`, `adc`, `sub`, `cmp`, `and`, `or`, `xor`, `tst`, `shl`, `shr`, `rlc`, `rrc` | 16-bit register–register; shifts by one through CY |
| Far jump | `jmp` (absolute, or `ljmp`), `call` | 9-bit absolute target |
| Memory | `ld rd, [rb]`, `[rb+1]!`, `[rb+S]`, `[rb+S]!`; `st` the same | base, pre-increment with write-back, indexed by S, indexed with write-back (`rb` ∈ R0–R2, S) |
| Configuration | `wcfg creg, rs`, `rcfg rd, creg` | write a configuration register; read LFSR_LO/HI or SIG |

Removed in the trim of D048 (now trap): `stgl`, `sbc`, `swap`, `not`, `wcfg SIG`.

## 6. Configuration registers

| Index | Register | Fields (isa.yaml) | Scope |
|---|---|---|---|
| 0 | SHCFG | word length − 1 [3:0] (1–16 bits), LSB first [4], input pin [6:5], invert [7], differential [8], auto-push [9], auto-pull [10] (reset 0x0007: 8 bit, MSB first, p0) | engine |
| 1 | TAPCFG | alternate tap select [1:0], odd parity [2], LFSR enable [3], run-length limit [6:4] and mode [7] | engine |
| 2 | TCFG | fraction [7:0] (1/256), prescaler [9:8] ÷1/16/256, sync edge [11:10], sync pin [13:12], window mode [14] | engine |
| 3, 4 | BIND01, BIND23 | per logical pin: source [4:0] / [12:8] (0–31: pads 0–15, signal flags 16–23, constant 0/1) and invert [5] / [13] | engine |
| 5, 6 | CC0, CC1 | condition cell: selects [3:0] and [7:4], LUT [11:8], mode [13:12] (off / abort watcher / call watcher) | engine |
| 7, 8 | WV0, WV1 | watcher vector [8:0] (9-bit address) | engine |
| 16 | LFSR_LO | LFSR state, low half [15:0] | shared |
| 17 | LFSR_HI | LFSR state, high half [15:0] | shared |
| 18 | POLY_LO | polynomial, low half [15:0] (write only) | shared |
| 19 | POLY_HI | polynomial, high half [15:0] (write only) | shared |
| 20 | LFCFG | LFSR form [0] (left / right) | shared |
| 21 | SIG | signal flags [7:0], read-only for engines | shared |

## 7. Assembler

[sw/jspe_asm.py](../sw/jspe_asm.py). One statement per line: `[label:] [@guard :] operation [; comment]`. Expressions with the usual integer operators, `$`, `lo()`, `hi()`.

| Directive | Meaning |
|---|---|
| `.equ`, `.org`, `.word`, `.space` | constants, location, data |
| `.reserve addr, n`, `.include "file"` | claim a data region (no other file may use it, [MEMMAP](spec/memmap.md)); insert a shared file such as `cleo_mem.inc` |
| `.engine n` | following `.init`, `.entry`, `.pad` and code belong to engine n |
| `.init` … `.code` | initialisation emitted as host-injected instructions (no memory used) |
| `.entry label` | injected `jmp label` after `.init` |
| `.pad PIN, [eN.]pK {, od} {, inv}` | pad configuration, enabled after initialisation |
| `.slots a, b, c, d` | SLOTMAP |
| `.filter PIN …` | input filter enables |
| `.if/.else/.endif`, `.assert expr, "text"` | conditional assembly, assembly-time checks |
| `.deadline n [, label]` | after a guarded instruction G: the next guard on that path must be armed ≤ n clk after G fires, else assembly fails |
| `.assume armed m` | after G: G fires ≥ m clk after it is armed, a stated environment precondition that credits the prefetch; checked by ISS test T6 |

Command line: `jspe_asm.py [-D NAME=expr] [--mem n] file.s {file.s}` (`--mem` default 512; 128 for the flop fallback) assembles several files into one image (per-file labels; `-D` selects variants, engines, load addresses). Outputs: `.hex`, `.bin` (load image for the host, [ARCHITECTURE 10](architecture.md#10-host-link-chip-side)), `.lst` (address, word, source, arming bound). The shipped build is the 512-word SRAM build (default `--mem 512`, D131); `--mem 128` targets the flop fallback.

## 8. Static arming bound

For every guarded instruction G and every path from it, the assembler computes the clocks from G firing to the next guard being armed (isa.md 10, D054, D100). With G = largest gap between the engine's slots (4 default, 1 solo), K = chained-access step, j = memory accesses on the path and x = accesses still missing when G fires:

- x = 0: 1 + (G + 1) + (j − 1)·K (1 for j = 0); x ≥ 1: F + (x − 1 + j)·K with F = G + 1, or max(G, K₁) + 1 when G's successor is a `jmp` and G waited exactly G clk: the `jmp` then arrives in the firing clock and executes instead of being folded (K₁ = chained step from a slot that ends a largest gap; 1 clk more on maps 0x00, 0x24, 0x90). Default map: 4j + 2 and 4(x + j) + 1.
- Prefetch of G's successor is credited only if the program states `.assume armed m`; without it the wait is 0.
- `.deadline n` turns a path's bound into an error when it exceeds n. The paper programs give the bound itself as n, so an event spaced ≥ n + 1 clk after the previous one finds its guard armed.

The ISS checks the model: T5 measures every `.deadline` path; T6 sweeps every step of every program in slot maps 0xE4, 0x00, 0x44, 0x24 x 4 phases with event spacing down to 0, with 0 violations; the first step is swept on all 256 slot maps and checked in RTL lockstep on 0x00, 0x24, 0x90 (D297) ([sw/tests/test_timing.py](../sw/tests/test_timing.py), [sw/tests/test_bounds.py](../sw/tests/test_bounds.py), PROGRESS "Write-up findings").

## 9. Encoding summary

The bit-level table is isa.md 11; the decode masks and values are the `instructions:` list of isa.yaml. One-page card generated from isa.yaml (every instruction by opcode, guards, registers, modes): [section 12](#12-every-encoding), [PDF](isa_card.pdf). Example program fragment (SPI controller bit loop, [docs/spec/programs/spi_ctrl.s](spec/programs/spi_ctrl.s)): one `loop { head; tail }` pair toggles SCK and shifts MOSI/MISO for a whole word without a fetch.

## 10. Worked timing example

Engine 0 copies an input pin to an output pin. Logical pin p0 is bound to `ui_in[0]`, and p1 drives `uo_out[0]`.

```
        .org  0x40
again:  @rise p0 : p1 <- 1      ; address 0x040, word 0x2808
        @fall p0 : p1 <- 0      ; address 0x041, word 0x240C
        jmp   again             ; address 0x042, word 0xC07D
```

At the start the first instruction is waiting and the second is already prefetched. The input filter is off (it would add 2 clocks). The slot map is the default: slot 0 belongs to engine 0, slot 1 to engine 1 and so on. "Clock 0" is the clock in which the input pad changes.

| Clock | Slot | Pin path | Engine 0 | Fetch |
|---|---|---|---|---|
| 0 | 3 | **the input pad rises** | waits at `@rise p0` | `@fall` is prefetched |
| 1 | 0 | first synchronizer flip-flop = 1 | waits | - |
| 2 | 1 | second flip-flop = 1: the engine sees the level and the edge | **the guard is true, the operation runs** | - |
| 3 | 2 | pin state p1 = 1 | `@fall p0` is armed | asks for address 0x042; not its slot |
| 4 | 3 | **the output pad rises** | waits | request waits |
| 5 | 0 | - | waits | **own slot: granted**, address goes to the memory |
| 6 | 1 | - | waits | the memory delivers 0xC07D |
| 7 | 2 | - | waits | the word is prefetched. It is a `jmp`, so the engine asks for its target, 0x040, right away |
| 8 | 3 | - | waits | request waits |
| 9 | 0 | - | waits | **own slot: granted** |
| 10 | 1 | - | waits | the memory delivers 0x2808 |
| 11 | 2 | - | waits | `@rise` is prefetched; the `jmp` never took a clock of its own |

What to read from it:

- The reaction takes 3 to 4 clocks. The output pad changes at the start of clock 4. The input may have changed at the end of clock 0 (3 clocks earlier) or at its start (4 clocks). That is 60 to 80 ns at 50 MHz, plus the pads.
- There is no fetch in the reaction path. The next instruction was armed in clock 3, one clock after the guard, because it was already prefetched.
- The fetch waits only for the slot of its own engine. Here the guard fired in slot 1 and the grant came in clock 5. Fired in slot 3, the grant comes in clock 3 (best case); fired in slot 0, in clock 6 (worst case).
- An early edge is kept. If the pin falls before clock 11, `@fall` fires on time, and only the instruction after it arrives later. Section 8 gives the bound for that.

The clock numbers were read from an RTL simulation of the whole chip (`src/` at tag `rtl-freeze`, a local run on 2026-12-16). The signals are `s1`, `lvl` and `uo_out` in `jspe_pins`, `val` in `jspe_epins`, `fire`, `req`, `gnt`, `ir` and `pf` in `jspe_seq`, and `slot` in `jspe_arb`.

## 11. Modes at a glance

The settings that change how a program runs, and who sets them (moved here from the README).

| Mode | Settings | Set by |
|---|---|---|
| Slot map | default `0xE4`: one slot per engine every 4 clk; `0x00`: solo, E0 every clock | `.slots`, host SLOTMAP |
| Memory addressing | `ld`/`st` `[rb]`, `[rb+1]!`, `[rb+S]`, `[rb+S]!` | instruction |
| Micro-loop | `rep` (repeat one instruction), `head`/`tail` (alternate two) until the shifter completes a word | E format loop field |
| Pads | push-pull, open-drain (`uio` only), invert; enable writable by the host only | `.pad`, host PAD registers |
| Input filter | 3-sample filter on any input (+2 clk, removes pulses < 40 ns) | `.filter`, host FILT |
| Host link | 8N1 at 16, 8 or 4 clk per bit, H_RDY flow control | host LINK register |
| Memory build | 512 x 16 SRAM (shipped) or 128 x 16 flip-flops (`-DJSPE_MEM_FLOP`, `--mem 128`) | build option |

## 12. Every encoding

<!-- isa_card:begin -->

Generated by [scripts/isa_card.py](../scripts/isa_card.py) from [docs/spec/isa.yaml](spec/isa.yaml); `python3 scripts/isa_card.py --check` (in `make check` and the docs workflow) fails if this section, the figure or [isa_card.pdf](isa_card.pdf) differ from isa.yaml. 67 instructions, 6 formats, 16 guards, 15 configuration registers, 16-bit words, 9-bit addresses. Normative text: [spec/isa.md](spec/isa.md).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/08_isa/formats.dark.svg">
  <img alt="Cleo instruction formats: bit fields of every encoding" src="../diagrams/08_isa/formats.light.svg">
</picture>

### Table 1. Instructions by opcode

op = the format's fixed top bits; function bits = the other fixed bits; every other bit is a field.

| op | function bits | format | assembly | description | operation | flags |
|---|---|---|---|---|---|---|
| `0` | - | E | `pK <- a, pJ <- b, shin` | pin actions, shift-in, micro-loop (rr) | `pK <- a; pJ <- b; s: S <- shift(S, bin)` | B PAR RUN N |
| `10` | `[13]=0` | JP | `jlo pK, label` | jump if logical pin pK is 0 | `if pK == 0: PC <- PC + 1 + sext(rel7)` | - |
| `10` | `[13]=1` | JP | `jhi pK, label` | jump if logical pin pK is 1 | `if pK == 1: PC <- PC + 1 + sext(rel7)` | - |
| `1100` | `[11:7]=00000` | JF | `jmp label` | jump (relative, folded by the prefetcher) | `PC <- PC + 1 + sext(rel7)` | - |
| `1100` | `[11:7]=00010` | JF | `jz label` | jump if Z | `if Z: PC <- PC + 1 + sext(rel7)` | - |
| `1100` | `[11:7]=00011` | JF | `jnz label` | jump if not Z | `if !Z: PC <- PC + 1 + sext(rel7)` | - |
| `1100` | `[11:7]=00100` | JF | `jc label` | jump if CY | `if CY: PC <- PC + 1 + sext(rel7)` | - |
| `1100` | `[11:7]=00101` | JF | `jnc label` | jump if not CY | `if !CY: PC <- PC + 1 + sext(rel7)` | - |
| `1100` | `[11:7]=00110` | JF | `jb label` | jump if the last bit B is 1 | `if B: PC <- PC + 1 + sext(rel7)` | - |
| `1100` | `[11:7]=00111` | JF | `jnb label` | jump if not the last bit B is 1 | `if !B: PC <- PC + 1 + sext(rel7)` | - |
| `1100` | `[11:7]=01000` | JF | `jpar label` | jump if parity PAR is 1 | `if PAR: PC <- PC + 1 + sext(rel7)` | - |
| `1100` | `[11:7]=01001` | JF | `jnpar label` | jump if not parity PAR is 1 | `if !PAR: PC <- PC + 1 + sext(rel7)` | - |
| `1100` | `[11:7]=01010` | JF | `jrun label` | jump if the run limit is reached | `if RUN: PC <- PC + 1 + sext(rel7)` | - |
| `1100` | `[11:7]=01011` | JF | `jnrun label` | jump if not the run limit is reached | `if !RUN: PC <- PC + 1 + sext(rel7)` | - |
| `1100` | `[11:7]=01100` | JF | `jw label` | jump if inside a word (N != 0) | `if N != 0: PC <- PC + 1 + sext(rel7)` | - |
| `1100` | `[11:7]=01101` | JF | `jnw label` | jump if not inside a word (N != 0) | `if N == 0: PC <- PC + 1 + sext(rel7)` | - |
| `1100` | `[11:7]=01110` | JF | `jrx label` | jump if a host byte is waiting | `if hrx: PC <- PC + 1 + sext(rel7)` | - |
| `1100` | `[11:7]=01111` | JF | `jnrx label` | jump if not a host byte is waiting | `if !hrx: PC <- PC + 1 + sext(rel7)` | - |
| `1100` | `[11:7]=10000` | JF | `jtx label` | jump if the TX FIFO has room | `if htx: PC <- PC + 1 + sext(rel7)` | - |
| `1100` | `[11:7]=10001` | JF | `jntx label` | jump if not the TX FIFO has room | `if !htx: PC <- PC + 1 + sext(rel7)` | - |
| `1100` | `[11:7]=10010` | JF | `jc0 label` | jump if condition cell 0 | `if cc0: PC <- PC + 1 + sext(rel7)` | - |
| `1100` | `[11:7]=10011` | JF | `jnc0 label` | jump if not condition cell 0 | `if !cc0: PC <- PC + 1 + sext(rel7)` | - |
| `1100` | `[11:7]=10100` | JF | `jc1 label` | jump if condition cell 1 | `if cc1: PC <- PC + 1 + sext(rel7)` | - |
| `1100` | `[11:7]=10101` | JF | `jnc1 label` | jump if not condition cell 1 | `if !cc1: PC <- PC + 1 + sext(rel7)` | - |
| `1100` | `[11:7]=10110` | JF | `jovr label` | jump if OVR | `if OVR: PC <- PC + 1 + sext(rel7)` | - |
| `1100` | `[11:7]=10111` | JF | `jnovr label` | jump if not OVR | `if !OVR: PC <- PC + 1 + sext(rel7)` | - |
| `1100` | `[11:7]=11000` | JF | `jmis label` | jump if MIS (input != driven bit) | `if MIS: PC <- PC + 1 + sext(rel7)` | - |
| `1100` | `[11:7]=11001` | JF | `jnmis label` | jump if not MIS (input != driven bit) | `if !MIS: PC <- PC + 1 + sext(rel7)` | - |
| `1101` | `[11:10]=00` | GM | `mov rd, rs` | copy a register; mov rd, T captures the timer | `rd <- rs` | - |
| `1101` | `[11:7]=01000` | GM | `push rs` | send the low byte to the host | `TXF <- rs[7:0]` | OVR |
| `1101` | `[11:7]=01001` | GM | `pushh rs` | send the high byte to the host | `TXF <- rs[15:8]` | OVR |
| `1101` | `[11:7]=01010` | GM | `pull rd` | take a host byte, zero-extended | `rd <- zext(RXF)` | OVR |
| `1101` | `[11:7]=01011` | GM | `pullh rd` | take a host byte into the high half | `rd[15:8] <- RXF` | OVR |
| `1101` | `[11:4]=10000000` | GM | `tsync` | start the timer, periodic | `T <- P; periodic` | - |
| `1101` | `[11:4]=10000001` | GM | `tstop` | stop the timer | `T holds` | - |
| `1101` | `[11:4]=10000010` | GM | `smp` | sample the input pin, no shift | `B, PAR, RUN <- tap(bin)` | B RUN PAR |
| `1101` | `[11:4]=10000011` | GM | `wrst` | restart the shifter word | `N <- 0; PAR <- podd; RUN <- 0` | PAR RUN N |
| `1101` | `[11:4]=10000100` | GM | `ovclr` | clear the sticky overrun flag | `OVR <- 0` | OVR |
| `1101` | `[11:4]=10000101` | GM | `ret` | return from call or call watcher | `PC <- L` | - |
| `1101` | `[11:4]=10000110` | GM | `halt` | stop the engine, notify the host | `halted <- 1` | - |
| `1101` | `[11:7]=10001` | GM | `tset rs` | start the timer, one-shot | `T <- rs; one-shot` | - |
| `1101` | `[11:7]=10010` | GM | `sset #n` | set signal flag G n | `G[n] <- 1` | - |
| `1101` | `[11:7]=10011` | GM | `sclr #n` | clear signal flag G n | `G[n] <- 0` | - |
| `1101` | `[11:6]=101010` | GM | `watch #m` | enable watchers (bit k = watcher k) | `wen <- m` | - |
| `1101` | `[11:10]=11` | GM | `evt #c` | send event code c in stream order | `TXF <- {1, c}` | OVR |
| `1110` | `[11:10]=00` | IM | `li rd, #imm8` | load low byte | `rd <- zext(imm8)` | - |
| `1110` | `[11:10]=01` | IM | `lih rd, #imm8` | load high byte | `rd[15:8] <- imm8` | - |
| `1110` | `[11:10]=10` | IM | `add rd, #simm8` | add signed immediate (isa.yaml: addi) | `rd <- rd + sext(imm8)` | Z CY |
| `1110` | `[11:10]=11` | IM | `cmp rd, #imm8` | compare with immediate (isa.yaml: cmpi) | `flags(rd - zext(imm8))` | Z CY |
| `1111` | `[11:6]=000000` | RX | `add rd, rs` | add | `rd <- rd + rs` | Z CY |
| `1111` | `[11:6]=000001` | RX | `adc rd, rs` | add with carry | `rd <- rd + rs + CY` | Z CY |
| `1111` | `[11:6]=000010` | RX | `sub rd, rs` | subtract (CY = no borrow) | `rd <- rd - rs` | Z CY |
| `1111` | `[11:6]=000100` | RX | `cmp rd, rs` | compare (CY = rd >= rs) | `flags(rd - rs)` | Z CY |
| `1111` | `[11:6]=000101` | RX | `and rd, rs` | bitwise and | `rd <- rd & rs` | Z |
| `1111` | `[11:6]=000110` | RX | `or rd, rs` | bitwise or | `rd <- rd \| rs` | Z |
| `1111` | `[11:6]=000111` | RX | `xor rd, rs` | bitwise exclusive or | `rd <- rd ^ rs` | Z |
| `1111` | `[11:6]=001000` | RX | `tst rd, rs` | test bits | `flags(rd & rs)` | Z |
| `1111` | `[11:6]=001001` | RX | `shl rd, rs` | shift left by one | `rd <- rs << 1; CY <- rs[15]` | Z CY |
| `1111` | `[11:6]=001010` | RX | `shr rd, rs` | shift right by one (logical) | `rd <- rs >> 1; CY <- rs[0]` | Z CY |
| `1111` | `[11:6]=001011` | RX | `rlc rd, rs` | rotate left through CY | `rd <- {rs[14:0], CY}; CY <- rs[15]` | Z CY |
| `1111` | `[11:6]=001100` | RX | `rrc rd, rs` | rotate right through CY | `rd <- {CY, rs[15:1]}; CY <- rs[0]` | Z CY |
| `1111` | `[11:9]=010` | RX | `jmp label` | absolute jump, folded (isa.yaml: jmpa) | `PC <- addr9` | - |
| `1111` | `[11:9]=011` | RX | `call label` | call a subroutine | `L <- PC + 1; PC <- addr9` | - |
| `1111` | `[11:8]=1000, [0]=0` | RX | `ld rd, [rb]` | load a word | `rd <- mem[ea]; wb: rb <- ea` | - |
| `1111` | `[11:8]=1001, [0]=0` | RX | `st rs, [rb]` | store a word | `mem[ea] <- rs; wb: rb <- ea` | - |
| `1111` | `[11:8]=1010` | RX | `wcfg creg, rs` | write a configuration register | `creg <- rs` | PAR RUN N |
| `1111` | `[11:8]=1011` | RX | `rcfg rd, creg` | read a configuration register | `rd <- creg` | - |

Every word that matches no row traps the engine (halts it with the trap flag and notifies the host), and so do these words inside a row: `0xfaa8` under mask `0xfff8` (wcfg SIG: the signal flags are read-only for the engines (D048)).

### Table 2. Guards

Formats E, JP, GM carry the guard in bits [3:0]; the others act as `@always`.

| encoding | syntax | meaning |
|---|---|---|
| `0000` (0) | `(none) or @always` | every clock |
| `0001` (1) | `@tick` | timer reached 0 (latched) |
| `0010` (2) | `@tock` | timer equals C (latched) |
| `0011` (3) | `@hrx` | RX FIFO not empty (level) |
| `0100` (4) | `@htx` | TX FIFO not full (level) |
| `0101` (5) | `@c0` | condition cell 0 is 1 (level) |
| `0110` (6) | `@c1` | condition cell 1 is 1 (level) |
| `0111` (7) | `@never` | never: only a watcher or the host ends the wait |
| `1000` (8) | `@rise p0` | rising edge of logical pin p0 (latched) |
| `1001` (9) | `@rise p1` | rising edge of logical pin p1 (latched) |
| `1010` (10) | `@rise p2` | rising edge of logical pin p2 (latched) |
| `1011` (11) | `@rise p3` | rising edge of logical pin p3 (latched) |
| `1100` (12) | `@fall p0` | falling edge of logical pin p0 (latched) |
| `1101` (13) | `@fall p1` | falling edge of logical pin p1 (latched) |
| `1110` (14) | `@fall p2` | falling edge of logical pin p2 (latched) |
| `1111` (15) | `@fall p3` | falling edge of logical pin p3 (latched) |

### Table 3. Registers and configuration registers

Registers are the 3-bit `rd`/`rs` fields; IM and the memory base `rb` use 2 bits (0 R0, 1 R1, 2 R2, 3 S). Configuration registers are `creg` of `wcfg`/`rcfg`; bits not listed are ignored.

| index | name | bits | meaning |
|---|---|---|---|
| reg 0 | R0 | [15:0] | general |
| reg 1 | R1 | [15:0] | general |
| reg 2 | R2 | [15:0] | general |
| reg 3 | S | [15:0] | shifter word |
| reg 4 | P | [15:0] | timer period |
| reg 5 | C | [15:0] | timer compare (tock) |
| reg 6 | T | [15:0] | timer count; read-only, a write is ignored |
| reg 7 | L | [8:0] | link register |
| creg 0 | SHCFG | `wl[3:0] lsb[4] inpin[6:5] inv[7] diff[8] apush[9] apull[10]` | shifter: word length - 1, LSB first, input pin, invert, differential, auto-push, auto-pull; a write also does wrst (engine, write-only, reset 0x0007) |
| creg 1 | TAPCFG | `alt[1:0] podd[2] lfen[3] rl[6:4] r1[7]` | alternate tap for q, parity start, LFSR step enable, run limit, count ones only (engine, write-only, reset 0) |
| creg 2 | TCFG | `frac[7:0] pre[9:8] sedge[11:10] spin[13:12] swin[14]` | timer fraction (1/256), prescaler, auto-sync edge, sync pin, window mode (engine, write-only, reset 0) |
| creg 3 | BIND01 | `p0_src[4:0] p0_inv[5] p1_src[12:8] p1_inv[13]` | logical pins p0, p1: source (Table 4) and invert (engine, write-only, reset 0) |
| creg 4 | BIND23 | `p2_src[4:0] p2_inv[5] p3_src[12:8] p3_inv[13]` | logical pins p2, p3: as BIND01 (engine, write-only, reset 0) |
| creg 5 | CC0 | `sel_a[3:0] sel_b[7:4] lut[11:8] mode[13:12]` | condition cell 0: two selects, 4-entry LUT, watcher mode (engine, write-only, reset 0) |
| creg 6 | CC1 | `sel_a[3:0] sel_b[7:4] lut[11:8] mode[13:12]` | condition cell 1: as CC0 (engine, write-only, reset 0) |
| creg 7 | WV0 | `vec[8:0]` | watcher 0 vector (engine, write-only, reset 0) |
| creg 8 | WV1 | `vec[8:0]` | watcher 1 vector (engine, write-only, reset 0) |
| creg 16 | LFSR_LO | `v[15:0]` | LFSR state, low half (shared, read/write) |
| creg 17 | LFSR_HI | `v[15:0]` | LFSR state, high half (shared, read/write) |
| creg 18 | POLY_LO | `v[15:0]` | LFSR polynomial, low half (shared, write-only) |
| creg 19 | POLY_HI | `v[15:0]` | LFSR polynomial, high half (shared, write-only) |
| creg 20 | LFCFG | `right[0]` | LFSR form: 1 = right-shifting (reflected) (shared, write-only, reset 0) |
| creg 21 | SIG | `g[7:0]` | signal flags G7..G0; engines change them with sset/sclr only (shared, read-only, reset 0) |

### Table 4. Modes and options

Field encodings that select a mode. The run-time modes (slot map, pads, input filter, host link, memory build) are in [section 11](#11-modes-at-a-glance).

| option | field | encodings |
|---|---|---|
| pin action A | E aa [12:10] | 0 none, 1 drive0, 2 drive1, 3 z, 4 d, 5 out, 6 q, 7 f |
| pin action B (p0, p1) | E ab [8:7] | 0 none, 1 drive0, 2 drive1, 3 t |
| micro-loop | E rr [5:4] | 0 none, 1 rep, 2 head, 3 tail |
| memory addressing | ld/st mode [2:1] | 0 `[rb]` (base), 1 `[rb+1]!` (pre1_wb), 2 `[rb+S]` (idx_s), 3 `[rb+S]!` (idx_s_wb) |
| jump condition | JF cond[4:1] = [11:8]; [7] inverts | 0 true, 1 z, 2 cy, 3 b, 4 par, 5 run, 6 w, 7 hrx, 8 htx, 9 c0, 10 c1, 11 ovr, 12 mis |
| ALU operation | RX [9:6] | 0 add, 1 adc, 2 sub, 4 cmp, 5 and, 6 or, 7 xor, 8 tst, 9 shl, 10 shr, 11 rlc, 12 rrc |
| immediate operation | IM [11:10] | 0 li, 1 lih, 2 add, 3 cmp |
| alternate tap (q) | TAPCFG alt [1:0] | 0 par, 1 ndata, 2 stuff, 3 b |
| timer prescaler | TCFG pre [9:8] | 0 div1, 1 div16, 2 div256 |
| timer auto-sync edge | TCFG sedge [11:10] | 0 none, 1 rise, 2 fall, 3 both |
| condition cell input | CCk sel_a [3:0], sel_b [7:4] | 0-3 lvl_p0..lvl_p3, 4-7 rise_p0..rise_p3, 8-11 fall_p0..fall_p3, 12 tick, 13 tock, 14 mis, 15 hrx |
| watcher mode | CCk mode [13:12] | 0 off, 1 abort, 2 call |
| logical pin source | BINDxx pK_src (5 bits) | 0-7 ui0..ui7, 8-15 uio0..uio7, 16-23 g0..g7, 24 zero, 25 one |

### Table 5. Instructions by unit, full encoding

Letters are fields, by isa.yaml name in the notation below; a jump and its opposite share a row (bit n).

**Pin and shift unit**

| instruction | encoding | operation | description |
|---|---|---|---|
| `pK <- a, pJ <- b, shin` | `0ppa aaqb bsrr gggg` | `pK <- a; pJ <- b; s: S <- shift(S, bin)` | pin actions, shift-in, micro-loop (rr) |
| `smp` | `1101 1000 0010 gggg` | `B, PAR, RUN <- tap(bin)` | sample the input pin, no shift |
| `wrst` | `1101 1000 0011 gggg` | `N <- 0; PAR <- podd; RUN <- 0` | restart the shifter word |

**Control flow**

| instruction | encoding | operation | description |
|---|---|---|---|
| `jlo pK, label` | `100p prrr rrrr gggg` | `if pK == 0: PC <- PC + 1 + sext(rel7)` | jump if logical pin pK is 0 |
| `jhi pK, label` | `101p prrr rrrr gggg` | `if pK == 1: PC <- PC + 1 + sext(rel7)` | jump if logical pin pK is 1 |
| `jmp label` | `1100 0000 0rrr rrrr` | `PC <- PC + 1 + sext(rel7)` | jump (relative, folded by the prefetcher) |
| `jz / jnz label` | `1100 0001 nrrr rrrr` | `if Z: PC <- PC + 1 + sext(rel7)`; n = 1 tests `!Z` | jump if Z (n = 1: if not) |
| `jc / jnc label` | `1100 0010 nrrr rrrr` | `if CY: PC <- PC + 1 + sext(rel7)`; n = 1 tests `!CY` | jump if CY (n = 1: if not) |
| `jb / jnb label` | `1100 0011 nrrr rrrr` | `if B: PC <- PC + 1 + sext(rel7)`; n = 1 tests `!B` | jump if the last bit B is 1 (n = 1: if not) |
| `jpar / jnpar label` | `1100 0100 nrrr rrrr` | `if PAR: PC <- PC + 1 + sext(rel7)`; n = 1 tests `!PAR` | jump if parity PAR is 1 (n = 1: if not) |
| `jrun / jnrun label` | `1100 0101 nrrr rrrr` | `if RUN: PC <- PC + 1 + sext(rel7)`; n = 1 tests `!RUN` | jump if the run limit is reached (n = 1: if not) |
| `jw / jnw label` | `1100 0110 nrrr rrrr` | `if N != 0: PC <- PC + 1 + sext(rel7)`; n = 1 tests `N == 0` | jump if inside a word (N != 0) (n = 1: if not) |
| `jrx / jnrx label` | `1100 0111 nrrr rrrr` | `if hrx: PC <- PC + 1 + sext(rel7)`; n = 1 tests `!hrx` | jump if a host byte is waiting (n = 1: if not) |
| `jtx / jntx label` | `1100 1000 nrrr rrrr` | `if htx: PC <- PC + 1 + sext(rel7)`; n = 1 tests `!htx` | jump if the TX FIFO has room (n = 1: if not) |
| `jc0 / jnc0 label` | `1100 1001 nrrr rrrr` | `if cc0: PC <- PC + 1 + sext(rel7)`; n = 1 tests `!cc0` | jump if condition cell 0 (n = 1: if not) |
| `jc1 / jnc1 label` | `1100 1010 nrrr rrrr` | `if cc1: PC <- PC + 1 + sext(rel7)`; n = 1 tests `!cc1` | jump if condition cell 1 (n = 1: if not) |
| `jovr / jnovr label` | `1100 1011 nrrr rrrr` | `if OVR: PC <- PC + 1 + sext(rel7)`; n = 1 tests `!OVR` | jump if OVR (n = 1: if not) |
| `jmis / jnmis label` | `1100 1100 nrrr rrrr` | `if MIS: PC <- PC + 1 + sext(rel7)`; n = 1 tests `!MIS` | jump if MIS (input != driven bit) (n = 1: if not) |
| `jmp label` | `1111 010a aaaa aaaa` | `PC <- addr9` | absolute jump, folded (isa.yaml: jmpa) |
| `call label` | `1111 011a aaaa aaaa` | `L <- PC + 1; PC <- addr9` | call a subroutine |
| `ret` | `1101 1000 0101 gggg` | `PC <- L` | return from call or call watcher |

**ALU**

| instruction | encoding | operation | description |
|---|---|---|---|
| `add rd, rs` | `1111 0000 00dd dsss` | `rd <- rd + rs` | add |
| `adc rd, rs` | `1111 0000 01dd dsss` | `rd <- rd + rs + CY` | add with carry |
| `sub rd, rs` | `1111 0000 10dd dsss` | `rd <- rd - rs` | subtract (CY = no borrow) |
| `cmp rd, rs` | `1111 0001 00dd dsss` | `flags(rd - rs)` | compare (CY = rd >= rs) |
| `and rd, rs` | `1111 0001 01dd dsss` | `rd <- rd & rs` | bitwise and |
| `or rd, rs` | `1111 0001 10dd dsss` | `rd <- rd \| rs` | bitwise or |
| `xor rd, rs` | `1111 0001 11dd dsss` | `rd <- rd ^ rs` | bitwise exclusive or |
| `tst rd, rs` | `1111 0010 00dd dsss` | `flags(rd & rs)` | test bits |

**Shift and rotate**

| instruction | encoding | operation | description |
|---|---|---|---|
| `shl rd, rs` | `1111 0010 01dd dsss` | `rd <- rs << 1; CY <- rs[15]` | shift left by one |
| `shr rd, rs` | `1111 0010 10dd dsss` | `rd <- rs >> 1; CY <- rs[0]` | shift right by one (logical) |
| `rlc rd, rs` | `1111 0010 11dd dsss` | `rd <- {rs[14:0], CY}; CY <- rs[15]` | rotate left through CY |
| `rrc rd, rs` | `1111 0011 00dd dsss` | `rd <- {CY, rs[15:1]}; CY <- rs[0]` | rotate right through CY |

**Immediate**

| instruction | encoding | operation | description |
|---|---|---|---|
| `li rd, #imm8` | `1110 00dd iiii iiii` | `rd <- zext(imm8)` | load low byte |
| `lih rd, #imm8` | `1110 01dd iiii iiii` | `rd[15:8] <- imm8` | load high byte |
| `add rd, #simm8` | `1110 10dd iiii iiii` | `rd <- rd + sext(imm8)` | add signed immediate (isa.yaml: addi) |
| `cmp rd, #imm8` | `1110 11dd iiii iiii` | `flags(rd - zext(imm8))` | compare with immediate (isa.yaml: cmpi) |

**Move and memory**

| instruction | encoding | operation | description |
|---|---|---|---|
| `mov rd, rs` | `1101 00dd dsss gggg` | `rd <- rs` | copy a register; mov rd, T captures the timer |
| `ld rd, [rb]` | `1111 1000 dddb bmm0` | `rd <- mem[ea]; wb: rb <- ea` | load a word |
| `st rs, [rb]` | `1111 1001 sssb bmm0` | `mem[ea] <- rs; wb: rb <- ea` | store a word |

**Host stream**

| instruction | encoding | operation | description |
|---|---|---|---|
| `push rs` | `1101 0100 0sss gggg` | `TXF <- rs[7:0]` | send the low byte to the host |
| `pushh rs` | `1101 0100 1sss gggg` | `TXF <- rs[15:8]` | send the high byte to the host |
| `pull rd` | `1101 0101 0ddd gggg` | `rd <- zext(RXF)` | take a host byte, zero-extended |
| `pullh rd` | `1101 0101 1ddd gggg` | `rd[15:8] <- RXF` | take a host byte into the high half |
| `evt #c` | `1101 11cc cccc gggg` | `TXF <- {1, c}` | send event code c in stream order |

**Timer**

| instruction | encoding | operation | description |
|---|---|---|---|
| `tsync` | `1101 1000 0000 gggg` | `T <- P; periodic` | start the timer, periodic |
| `tset rs` | `1101 1000 1sss gggg` | `T <- rs; one-shot` | start the timer, one-shot |
| `tstop` | `1101 1000 0001 gggg` | `T holds` | stop the timer |

**System and configuration**

| instruction | encoding | operation | description |
|---|---|---|---|
| `halt` | `1101 1000 0110 gggg` | `halted <- 1` | stop the engine, notify the host |
| `ovclr` | `1101 1000 0100 gggg` | `OVR <- 0` | clear the sticky overrun flag |
| `watch #m` | `1101 1010 10mm gggg` | `wen <- m` | enable watchers (bit k = watcher k) |
| `sset #n` | `1101 1001 0nnn gggg` | `G[n] <- 1` | set signal flag G n |
| `sclr #n` | `1101 1001 1nnn gggg` | `G[n] <- 0` | clear signal flag G n |
| `wcfg creg, rs` | `1111 1010 cccc csss` | `creg <- rs` | write a configuration register |
| `rcfg rd, creg` | `1111 1011 cccc cddd` | `rd <- creg` | read a configuration register |

### Notation

- `<-` = update at the end of the clock in which the instruction fires; `sext`/`zext` = sign/zero extension to 16 bits; `{a, b}` = concatenation; `flags(x)` = Z and CY from x, result dropped.
- `rd`, `rs` = registers R0..L (3 bits; 2 bits = R0, R1, R2, S in IM and `rb`); a write to T is dropped, L keeps 9 bits. Encoding letters, by isa.yaml field: a aa, addr; b ab, rb; c c, creg; d rd; g g; i imm; m m, mode; n n; p pa, pin; q pb; r rr, rel; s s, rs.
- `imm8` = 8-bit immediate (zero-extended); `simm8` = signed; `rel7` = label - (PC + 1), -64..+63; `addr9` = absolute word address 0..511; `#n`, `#m`, `#c` = small immediates from their field width.
- `T` = timer count, `P` = period, `C` = compare; `@tick` when T reaches 0, `@tock` when T equals C.
- `Z` = 16-bit result is 0; `CY` = carry out, or for `sub`/`cmp` 1 if there is no borrow (rd >= rs, unsigned). Flags column: stored flags the instruction can change (N = bit counter of the word, `w` = N != 0).
- Guard = bits [3:0] of E, JP, GM: `@guard : op` waits until it is true, then the whole operation runs in one clock; JF, IM and RX never wait. Guards: `@always`, `@tick`, `@tock`, `@hrx`, `@htx`, `@c0`, `@c1`, `@never`, `@rise pK`, `@fall pK`.
- `pK`, `pJ` = logical pins p0..p3 (bound to a pad, a signal flag or a constant by BIND01/BIND23); `a`, `b` = pin actions A (any pin) and B (p0, p1) of Table 4; `shin` = shift the input bit into S; `bin` = sampled input bit; `tap(t)` = update B, PAR, RUN with bit t; `TXF`/`RXF` = engine-to-host / host-to-engine FIFO; `G[n]` = signal flag n; `wen` = watcher enables.
- `ea` = memory address from `rb` and the mode (Table 4); `wb` = modes with `!` write `ea` back to rb. `ld` takes 2-5 clocks, `st` 1-4 (one memory slot); every other instruction 1 clock.
- Slot = the memory cycle owned by one engine (slot map, default 0xE4: one slot per engine every 4 clocks); the next instruction is armed 1 clock after the fire if it was prefetched, else 2-5 clocks.
- Arming bound = clocks from a guard firing to the next guard being armed, computed per path by the assembler; `.deadline n` fails the assembly if it exceeds n ([section 8](#8-static-arming-bound)).

### Aliases

- `add ...` with an immediate is isa.yaml `addi`
- `cmp ...` with an immediate is isa.yaml `cmpi`
- `jmp ...` with a far label is isa.yaml `jmpa`
- `sub rd, #n` = `add rd, #-n`; `li rd, #v` with v > 255 = `li` + `lih`.
- `jmp label` picks the relative (JF) or absolute (RX) form; `ljmp` forces the absolute form.
- `nop` = `0x0000` (E with no action); `loop { a }` sets rr = rep, `loop { a; b }` head and tail.

<!-- isa_card:end -->

## 13. Idioms, reasons and rejected alternatives

| Idiom | What it does | Example |
|---|---|---|
| `@tick : p0 <- out` in a `loop` | one bit per timer period; the loop ends at the shifter's word boundary, with no counter to keep | [uart_tx.s](spec/programs/uart_tx.s) |
| `@rise` or `@fall` guard with a shift | samples on a partner's clock edge, 3 to 4 clocks after the pad | [spi_tgt.s](spec/programs/spi_tgt.s) |
| Clear a latched event before waiting for the next one | a guard armed after its event fires at once; clearing first avoids answering an old edge (D055) | section 4 |
| `tsync` on an edge | restarts the bit timer, so the receiver follows the sender's phase | [uart_rx.s](spec/programs/uart_rx.s) |
| `.assume` and `.deadline` | states how long the partner waits; the assembler then proves the next guard is armed in time | [uart_tx.s](spec/programs/uart_tx.s) |
| `.init` | sets timers and pins over the host link, so it takes no program memory | every program |
| `.equ` with `-D` | makes one program cover many modes | [PROTOCOLS](protocols.md) |

| Choice | Reason | Rejected |
|---|---|---|
| The wait is part of the instruction | the reaction does not depend on the protocol (D009) | a separate wait instruction, then the action |
| Two loop bits inside the pin and shift instructions | no fetch when a loop starts or ends (D024) | a `loop n` header word; a second counter |
| Latched events with an overrun flag | a late program answers late, and a missed event is visible (D019) | events that exist for one clock |
| Taps on the shifted bit (parity, run length, differential, CRC step) | one branch per bit instead of a hardware mode (D013, D029) | NRZI, Manchester, stuffing and CRC engines |
| Configuration by instructions the host injects | no second access path into the engines, no init code in memory (D030) | a host configuration bus |
| 16-bit data path | 9-bit characters, 16-bit words and timer constants in one register (D022) | 8 bits, about 290 cells less per engine |
| `stgl`, `sbc`, `swap`, `not`, `wcfg SIG` removed | no program needed them; 67 instructions remain (D048) | keeping them |

The full reasoning is in [ARCHITECTURE 11](architecture.md#11-why-this-design).
