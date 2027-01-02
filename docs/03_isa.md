# Instruction set

Every instruction is `guard : operation`: the engine holds it until the guard is true, then does the whole operation in that clock.

- This page explains why the instruction set looks this way, every opcode, guard, register and assembler directive, and how to write a program.
- New here: read [section 16](#16-background) for the reasons, then follow [section 14](#14-write-your-own-program) with the two-page [reference card](03_isa_card.pdf) at hand.
- The normative text is [spec/isa.md](spec/isa.md), the encodings come from [isa.yaml](spec/isa.yaml).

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
- [14. Write your own program](#14-write-your-own-program)
- [15. Common mistakes](#15-common-mistakes)
- [16. Background](#16-background)
- [17. Endianness and bit order](#17-endianness-and-bit-order)
- [18. Fine points](#18-fine-points)

- Machine-readable source for the assembler, the ISS and the RTL decoder: [docs/spec/isa.yaml](spec/isa.yaml) (67 instruction entries, 6 formats, 15 configuration registers).
- [sw/gen_isa.py](../sw/gen_isa.py) generates [sw/isa_def.py](../sw/isa_def.py) and [src/jspe_isa.vh](../src/jspe_isa.vh) from it, and the formal decoder check (`formal/fv_seq_dec.v`, k=1) proves the RTL decoder matches it.

## 1. Execution model

- Each engine holds one armed instruction `guard : operation`.
- It waits until the guard is true, does the whole operation in that clock, and the next instruction is armed 1 clk later if it was prefetched (else 2–5 clk with the default slot map).
- Formats without a guard field act as `always`. Two watchers can preempt any wait.
- Pin edges and timer events that occur while the engine is busy are latched and answered late. If a second one came while the first was pending, the instruction that takes the event sets the sticky OVR flag.
- Section 10 follows one edge through the chip clock by clock.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/01_concepts/instruction_time.dark.svg">
  <img alt="One instruction in time: bit timer, waiting instruction, next instruction and pin over clocks -1 to 3 and 49 to 52, with 6 numbered steps" src="../diagrams/01_concepts/instruction_time.light.svg">
</picture>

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
| JP | yes | `jhi`, `jlo` (jump on a pin level, ±64 words) | 1 |
| JF | no | `jmp` and 24 conditional jumps on flags | 1 |
| GM | yes | moves, stream, timer, `smp`, `wrst`, `ovclr`, `ret`, `halt`, flags, `watch`,<br>`evt` | 1 |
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
| Pin and shift (E) | `pK <- 0 \| 1 \| z \| d \| out \| q \| f`, `pK <- t` (p0,<br>p1), `shin`, `nop`, `loop { … }` | drive, release, shift or sample a pin;<br>repeat until a word completes |
| Pin level jump (JP) | `jhi pK, l`, `jlo pK, l` | branch on a live pin level, optionally<br>after a guard |
| Flag jump (JF) | `jmp`, `jz/jnz`, `jc/jnc`, `jb/jnb`,<br>`jpar/jnpar`, `jrun/jnrun`, `jw/jnw`, `jrx/jnrx`,<br>`jtx/jntx`, `jc0/jnc0`, `jc1/jnc1`, `jovr/jnovr`,<br>`jmis/jnmis` | relative branch on a flag; unconditional<br>`jmp` is folded by the prefetcher (no<br>execute clock) |
| Move | `mov rd, rs` | register copy; `mov rd, T` captures the<br>timer |
| Stream | `push`, `pushh`, `pull`, `pullh`, `evt #c` | byte to/from the host FIFOs (low or high<br>half); `evt` sends a 6-bit event code in<br>stream order |
| Timer | `tsync`, `tset rs`, `tstop` | periodic start from P, one-shot start<br>from a register, stop |
| Shifter control | `smp`, `wrst` | sample a bit without shifting it in<br>(parity, stuff, ACK bits); restart the<br>word |
| Control | `ret`, `halt`, `watch #m`, `ovclr` | return from `call` or a call-mode watcher;<br>stop with a notice; enable watchers;<br>clear OVR |
| Signals | `sset #n`, `sclr #n` | set/clear inter-engine flag G n |
| Immediate | `li`, `lih`, `add rd, #s8`, `cmp rd, #u8` | load low byte (zero-extend) / high byte,<br>add, compare |
| ALU | `add`, `adc`, `sub`, `cmp`, `and`, `or`, `xor`, `tst`, `shl`, `shr`,<br>`rlc`, `rrc` | 16-bit register–register; shifts by one<br>through CY |
| Far jump | `jmp` (absolute, or `ljmp`), `call` | 9-bit absolute target |
| Memory | `ld rd, [rb]`, `[rb+1]!`, `[rb+S]`, `[rb+S]!`; `st` the<br>same | base, pre-increment, indexed by S; `!`<br>writes the address back |
| Configuration | `wcfg creg, rs`, `rcfg rd, creg` | write a configuration register; read<br>LFSR_LO/HI or SIG |

- `0`, `1` drive the level, `z` releases the pin, `d` drives the data bit, `out` drives it and shifts.
- `q` drives an alternate tap (parity, inverted bit, stuff bit), `f` follows the shifter, `t` toggles. `shin` samples a bit into S.
- `rb` is one of R0–R2 or S. An unconditional `jmp` is folded by the prefetcher and takes no execute clock.

Removed in the trim of D048 (now trap): `stgl`, `sbc`, `swap`, `not`, `wcfg SIG`.

## 6. Configuration registers

| Index | Register | Fields (isa.yaml) | Scope |
|---|---|---|---|
| 0 | SHCFG | word length − 1 [3:0] (1–16 bits), LSB first [4], input pin [6:5], invert [7],<br>differential [8], auto-push [9], auto-pull [10] (reset 0x0007: 8 bit, MSB first,<br>p0) | engine |
| 1 | TAPCFG | alternate tap select [1:0], odd parity [2], LFSR enable [3], run-length limit<br>[6:4] and mode [7] | engine |
| 2 | TCFG | fraction [7:0] (1/256), prescaler [9:8] ÷1/16/256, sync edge [11:10], sync pin<br>[13:12], window mode [14] | engine |
| 3, 4 | BIND01, BIND23 | per logical pin: source [4:0] / [12:8] (0–31: pads 0–15, signal flags 16–23,<br>constant 0/1) and invert [5] / [13] | engine |
| 5, 6 | CC0, CC1 | condition cell: selects [3:0] and [7:4], LUT [11:8], mode [13:12] (off / abort<br>watcher / call watcher) | engine |
| 7, 8 | WV0, WV1 | watcher vector [8:0] (9-bit address) | engine |
| 16 | LFSR_LO | LFSR state, low half [15:0] | shared |
| 17 | LFSR_HI | LFSR state, high half [15:0] | shared |
| 18 | POLY_LO | polynomial, low half [15:0] (write only) | shared |
| 19 | POLY_HI | polynomial, high half [15:0] (write only) | shared |
| 20 | LFCFG | LFSR form [0] (left / right) | shared |
| 21 | SIG | signal flags [7:0], read-only for engines | shared |

## 7. Assembler

- [sw/jspe_asm.py](../sw/jspe_asm.py). One statement per line: `[label:] [@guard :] operation [; comment]`.
- Expressions with the usual integer operators, `$`, `lo()`, `hi()`.

| Directive | Meaning |
|---|---|
| `.equ`, `.org`, `.word`, `.space` | constants, location, data |
| `.reserve addr, n`, `.include "file"` | claim a data region (no other file may use it, [memory map](spec/memmap.md)); insert a shared<br>file such as `cleo_mem.inc` |
| `.engine n` | following `.init`, `.entry`, `.pad` and code belong to engine n |
| `.init` … `.code` | initialisation emitted as host-injected instructions (no memory used) |
| `.entry label` | injected `jmp label` after `.init` |
| `.pad PIN, [eN.]pK {, od} {, inv}` | pad configuration, enabled after initialisation |
| `.slots a, b, c, d` | SLOTMAP |
| `.filter PIN …` | input filter enables |
| `.if/.else/.endif`, `.assert expr, "text"` | conditional assembly, assembly-time checks |
| `.deadline n` | after a guarded instruction G: the next guard on that path must be armed<br>≤ n clk after G fires, else assembly fails |
| `.deadline n, label` | the same for the path that takes the first conditional jump to `label`.<br>If G itself is a jump, its taken path is not covered: put a `.deadline`<br>after the first instruction at the target |
| `.assume armed m` | after G: G fires ≥ m clk after it is armed, a stated environment<br>precondition that credits the prefetch; checked by ISS test T6 |

- Command line: `jspe_asm.py [-D NAME=expr] [--mem n] file.s {file.s}` (`--mem` default 512; 128 for the flop fallback) assembles several files into one image (per-file labels; `-D` selects variants, engines, load addresses).
- Outputs: `.hex`, `.bin` (load image for the host, [architecture 10](02_architecture.md#10-host-link-chip-side)), `.lst` (address, word, source, arming bound).
- The shipped build is the 512-word SRAM build (default `--mem 512`, D131); `--mem 128` targets the flop fallback.

## 8. Static arming bound

- For every guarded instruction G and every path from it, the assembler computes the clocks from G firing to the next guard being armed (isa.md 10, D054, D100).
- With G = largest gap between the engine's slots (4 default, 1 solo), K = chained-access step, j = memory accesses on the path and x = accesses still missing when G fires:

- x = 0: 1 + (G + 1) + (j − 1)·K (1 for j = 0).
- x ≥ 1: F + (x − 1 + j)·K with F = G + 1, or max(G, K₁) + 1 when G's successor is a `jmp` and G waited exactly G clk: the `jmp` then arrives in the firing clock and executes instead of being folded (K₁ = chained step from a slot that ends a largest gap; 1 clk more on maps 0x00, 0x24, 0x90).
- Default map: 4j + 2 and 4(x + j) + 1.
- Prefetch of G's successor is credited only if the program states `.assume armed m`; without it the wait is 0.
- `.deadline n` turns a path's bound into an error when it exceeds n. The paper programs give the bound itself as n, so an event spaced ≥ n + 1 clk after the previous one finds its guard armed.

- The ISS checks the model: T5 measures every `.deadline` path.
- T6 sweeps every step of every program in slot maps 0xE4, 0x00, 0x44, 0x24 x 4 phases with event spacing down to 0, with 0 violations.
- The first step is swept on all 256 slot maps and checked in RTL lockstep on 0x00, 0x24, 0x90 (D297) ([sw/tests/test_timing.py](../sw/tests/test_timing.py), [sw/tests/test_bounds.py](../sw/tests/test_bounds.py), PROGRESS "Write-up findings").

## 9. Encoding summary

- The bit-level table is isa.md 11; the decode masks and values are the `instructions:` list of isa.yaml.
- Every instruction by opcode, guards, registers and modes: [section 12](#12-every-encoding), and as a two-page [reference card](03_isa_card.pdf).
- Example program fragment (SPI controller bit loop, [docs/spec/programs/spi_ctrl.s](spec/programs/spi_ctrl.s)): one `loop { head; tail }` pair toggles SCK and shifts MOSI/MISO for a whole word without a fetch.

## 10. Worked timing example

Engine 0 copies an input pin to an output pin. Logical pin p0 is bound to `ui_in[0]`, and p1 drives `uo_out[0]`.

```
        .org  0x40
again:  @rise p0 : p1 <- 1      ; address 0x040, word 0x2808
        @fall p0 : p1 <- 0      ; address 0x041, word 0x240C
        jmp   again             ; address 0x042, word 0xC07D
```

- At the start the first instruction is waiting and the second is already prefetched.
- The input filter is off (it would add 2 clocks). The slot map is the default: slot 0 belongs to engine 0, slot 1 to engine 1 and so on.
- "Clock 0" is the clock in which the input pad changes.

| Clock | Slot | Pin path | Engine 0 | Fetch |
|---|---|---|---|---|
| 0 | 3 | **the input pad rises** | waits at `@rise p0` | `@fall` is prefetched |
| 1 | 0 | first synchronizer flip-flop =<br>1 | waits | - |
| 2 | 1 | second flip-flop = 1: the<br>engine sees the level and the<br>edge | **the guard is true, the<br>operation runs** | - |
| 3 | 2 | pin state p1 = 1 | `@fall p0` is armed | asks for address 0x042; not its slot |
| 4 | 3 | **the output pad rises** | waits | request waits |
| 5 | 0 | - | waits | **own slot: granted**, address goes to the<br>memory |
| 6 | 1 | - | waits | the memory delivers 0xC07D |
| 7 | 2 | - | waits | the word is prefetched. It is a `jmp`, so<br>the engine asks for its target, 0x040,<br>right away |
| 8 | 3 | - | waits | request waits |
| 9 | 0 | - | waits | **own slot: granted** |
| 10 | 1 | - | waits | the memory delivers 0x2808 |
| 11 | 2 | - | waits | `@rise` is prefetched; the `jmp` never took<br>a clock of its own |

What to read from it:

- The reaction takes 3 to 4 clocks. The output pad changes at the start of clock 4.
- The input may have changed at the end of clock 0 (3 clocks earlier) or at its start (4 clocks). That is 60 to 80 ns at 50 MHz, plus the pads.
- There is no fetch in the reaction path. The next instruction was armed in clock 3, one clock after the guard, because it was already prefetched.
- The fetch waits only for the slot of its own engine. Here the guard fired in slot 1 and the grant came in clock 5.
- Fired in slot 3, the grant comes in clock 3 (best case); fired in slot 0, in clock 6 (worst case).
- An early edge is kept. If the pin falls before clock 11, `@fall` fires on time, and only the instruction after it arrives later. Section 8 gives the bound for that.

- The clock numbers were read from an RTL simulation of the whole chip (`src/` at tag `rtl-freeze`, a local run on 2026-12-16).
- The signals are `s1`, `lvl` and `uo_out` in `jspe_pins`, `val` in `jspe_epins`, `fire`, `req`, `gnt`, `ir` and `pf` in `jspe_seq`, and `slot` in `jspe_arb`.

## 11. Modes at a glance

The settings that change how a program runs, and who sets them (moved here from the README).

| Mode | Settings | Set by |
|---|---|---|
| Slot map | default `0xE4`: one slot per engine every 4 clk; `0x00`: solo, E0 every<br>clock | `.slots`, host SLOTMAP |
| Memory addressing | `ld`/`st` `[rb]`, `[rb+1]!`, `[rb+S]`, `[rb+S]!` | instruction |
| Micro-loop | `rep` (repeat one instruction), `head`/`tail` (alternate two) until the<br>shifter completes a word | E format loop field |
| Pads | push-pull, open-drain (`uio` only), invert; enable writable by the host<br>only | `.pad`, host PAD registers |
| Input filter | 3-sample filter on any input (+2 clk, removes pulses < 40 ns) | `.filter`, host FILT |
| Host link | 8N1 at 16, 8 or 4 clk per bit, H_RDY flow control | host LINK register |
| Memory build | 512 x 16 SRAM (shipped) or 128 x 16 flip-flops<br>(`-DJSPE_MEM_FLOP`, `--mem 128`) | build option |

## 12. Every encoding

<!-- isa_card:begin -->

- 67 instructions, 6 formats, 16 guards, 15 configuration registers, 16-bit words, 9-bit addresses. Normative text: [spec/isa.md](spec/isa.md).
- The same content for printing: [reference card](03_isa_card.pdf), two pages.
- `make check` fails if this section, the figure or the card differ from [isa.yaml](spec/isa.yaml).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/08_isa/formats.dark.svg">
  <img alt="Cleo instruction formats: bit fields of every encoding" src="../diagrams/08_isa/formats.light.svg">
</picture>

### Table 1. Instructions by opcode

op = the format's fixed top bits; function bits = the other fixed bits; every other bit is a field.

| assembly | op | function bits | format | description |
|---|---|---|---|---|
| `pK <- a, pJ <- b, shin` | `0` | - | E | pin actions, shift-in, micro-loop (rr) |
| `jlo pK, label` | `10` | `[13]=0` | JP | jump if logical pin pK is 0 |
| `jhi pK, label` | `10` | `[13]=1` | JP | jump if logical pin pK is 1 |
| `jmp label` | `1100` | `[11:7]=00000` | JF | jump (relative, folded by the prefetcher) |
| `jz label` | `1100` | `[11:7]=00010` | JF | jump if Z |
| `jnz label` | `1100` | `[11:7]=00011` | JF | jump if not Z |
| `jc label` | `1100` | `[11:7]=00100` | JF | jump if CY |
| `jnc label` | `1100` | `[11:7]=00101` | JF | jump if not CY |
| `jb label` | `1100` | `[11:7]=00110` | JF | jump if the last bit B is 1 |
| `jnb label` | `1100` | `[11:7]=00111` | JF | jump if not the last bit B is 1 |
| `jpar label` | `1100` | `[11:7]=01000` | JF | jump if parity PAR is 1 |
| `jnpar label` | `1100` | `[11:7]=01001` | JF | jump if not parity PAR is 1 |
| `jrun label` | `1100` | `[11:7]=01010` | JF | jump if the run limit is reached |
| `jnrun label` | `1100` | `[11:7]=01011` | JF | jump if not the run limit is reached |
| `jw label` | `1100` | `[11:7]=01100` | JF | jump if inside a word (N != 0) |
| `jnw label` | `1100` | `[11:7]=01101` | JF | jump if not inside a word (N != 0) |
| `jrx label` | `1100` | `[11:7]=01110` | JF | jump if a host byte is waiting |
| `jnrx label` | `1100` | `[11:7]=01111` | JF | jump if not a host byte is waiting |
| `jtx label` | `1100` | `[11:7]=10000` | JF | jump if the TX FIFO has room |
| `jntx label` | `1100` | `[11:7]=10001` | JF | jump if not the TX FIFO has room |
| `jc0 label` | `1100` | `[11:7]=10010` | JF | jump if condition cell 0 |
| `jnc0 label` | `1100` | `[11:7]=10011` | JF | jump if not condition cell 0 |
| `jc1 label` | `1100` | `[11:7]=10100` | JF | jump if condition cell 1 |
| `jnc1 label` | `1100` | `[11:7]=10101` | JF | jump if not condition cell 1 |
| `jovr label` | `1100` | `[11:7]=10110` | JF | jump if OVR |
| `jnovr label` | `1100` | `[11:7]=10111` | JF | jump if not OVR |
| `jmis label` | `1100` | `[11:7]=11000` | JF | jump if MIS (input != driven bit) |
| `jnmis label` | `1100` | `[11:7]=11001` | JF | jump if not MIS (input != driven bit) |
| `mov rd, rs` | `1101` | `[11:10]=00` | GM | copy a register; mov rd, T captures the timer |
| `push rs` | `1101` | `[11:7]=01000` | GM | send the low byte to the host |
| `pushh rs` | `1101` | `[11:7]=01001` | GM | send the high byte to the host |
| `pull rd` | `1101` | `[11:7]=01010` | GM | take a host byte, zero-extended |
| `pullh rd` | `1101` | `[11:7]=01011` | GM | take a host byte into the high half |
| `tsync` | `1101` | `[11:4]=10000000` | GM | start the timer, periodic |
| `tstop` | `1101` | `[11:4]=10000001` | GM | stop the timer |
| `smp` | `1101` | `[11:4]=10000010` | GM | sample the input pin, no shift |
| `wrst` | `1101` | `[11:4]=10000011` | GM | restart the shifter word |
| `ovclr` | `1101` | `[11:4]=10000100` | GM | clear the sticky overrun flag |
| `ret` | `1101` | `[11:4]=10000101` | GM | return from call or call watcher |
| `halt` | `1101` | `[11:4]=10000110` | GM | stop the engine, notify the host |
| `tset rs` | `1101` | `[11:7]=10001` | GM | start the timer, one-shot |
| `sset #n` | `1101` | `[11:7]=10010` | GM | set signal flag G n |
| `sclr #n` | `1101` | `[11:7]=10011` | GM | clear signal flag G n |
| `watch #m` | `1101` | `[11:6]=101010` | GM | enable watchers (bit k = watcher k) |
| `evt #c` | `1101` | `[11:10]=11` | GM | send event code c in stream order |
| `li rd, #imm8` | `1110` | `[11:10]=00` | IM | load low byte |
| `lih rd, #imm8` | `1110` | `[11:10]=01` | IM | load high byte |
| `add rd, #simm8` | `1110` | `[11:10]=10` | IM | add signed immediate (isa.yaml: addi) |
| `cmp rd, #imm8` | `1110` | `[11:10]=11` | IM | compare with immediate (isa.yaml: cmpi) |
| `add rd, rs` | `1111` | `[11:6]=000000` | RX | add |
| `adc rd, rs` | `1111` | `[11:6]=000001` | RX | add with carry |
| `sub rd, rs` | `1111` | `[11:6]=000010` | RX | subtract (CY = no borrow) |
| `cmp rd, rs` | `1111` | `[11:6]=000100` | RX | compare (CY = rd >= rs) |
| `and rd, rs` | `1111` | `[11:6]=000101` | RX | bitwise and |
| `or rd, rs` | `1111` | `[11:6]=000110` | RX | bitwise or |
| `xor rd, rs` | `1111` | `[11:6]=000111` | RX | bitwise exclusive or |
| `tst rd, rs` | `1111` | `[11:6]=001000` | RX | test bits |
| `shl rd, rs` | `1111` | `[11:6]=001001` | RX | shift left by one |
| `shr rd, rs` | `1111` | `[11:6]=001010` | RX | shift right by one (logical) |
| `rlc rd, rs` | `1111` | `[11:6]=001011` | RX | rotate left through CY |
| `rrc rd, rs` | `1111` | `[11:6]=001100` | RX | rotate right through CY |
| `jmp label` | `1111` | `[11:9]=010` | RX | absolute jump, folded (isa.yaml: jmpa) |
| `call label` | `1111` | `[11:9]=011` | RX | call a subroutine |
| `ld rd, [rb]` | `1111` | `[11:8]=1000, [0]=0` | RX | load a word |
| `st rs, [rb]` | `1111` | `[11:8]=1001, [0]=0` | RX | store a word |
| `wcfg creg, rs` | `1111` | `[11:8]=1010` | RX | write a configuration register |
| `rcfg rd, creg` | `1111` | `[11:8]=1011` | RX | read a configuration register |

What each one does, in the same order, and the flags it changes:

| assembly | operation | flags |
|---|---|---|
| `pK <- a, pJ <- b, shin` | `pK <- a; pJ <- b; s: S <- shift(S, bin)` | B PAR RUN N |
| `jlo pK, label` | `if pK == 0: PC <- PC + 1 + rel7` | - |
| `jhi pK, label` | `if pK == 1: PC <- PC + 1 + rel7` | - |
| `jmp label` | `PC <- PC + 1 + rel7` | - |
| `jz label` | `if Z: PC <- PC + 1 + rel7` | - |
| `jnz label` | `if !Z: PC <- PC + 1 + rel7` | - |
| `jc label` | `if CY: PC <- PC + 1 + rel7` | - |
| `jnc label` | `if !CY: PC <- PC + 1 + rel7` | - |
| `jb label` | `if B: PC <- PC + 1 + rel7` | - |
| `jnb label` | `if !B: PC <- PC + 1 + rel7` | - |
| `jpar label` | `if PAR: PC <- PC + 1 + rel7` | - |
| `jnpar label` | `if !PAR: PC <- PC + 1 + rel7` | - |
| `jrun label` | `if RUN: PC <- PC + 1 + rel7` | - |
| `jnrun label` | `if !RUN: PC <- PC + 1 + rel7` | - |
| `jw label` | `if N != 0: PC <- PC + 1 + rel7` | - |
| `jnw label` | `if N == 0: PC <- PC + 1 + rel7` | - |
| `jrx label` | `if hrx: PC <- PC + 1 + rel7` | - |
| `jnrx label` | `if !hrx: PC <- PC + 1 + rel7` | - |
| `jtx label` | `if htx: PC <- PC + 1 + rel7` | - |
| `jntx label` | `if !htx: PC <- PC + 1 + rel7` | - |
| `jc0 label` | `if cc0: PC <- PC + 1 + rel7` | - |
| `jnc0 label` | `if !cc0: PC <- PC + 1 + rel7` | - |
| `jc1 label` | `if cc1: PC <- PC + 1 + rel7` | - |
| `jnc1 label` | `if !cc1: PC <- PC + 1 + rel7` | - |
| `jovr label` | `if OVR: PC <- PC + 1 + rel7` | - |
| `jnovr label` | `if !OVR: PC <- PC + 1 + rel7` | - |
| `jmis label` | `if MIS: PC <- PC + 1 + rel7` | - |
| `jnmis label` | `if !MIS: PC <- PC + 1 + rel7` | - |
| `mov rd, rs` | `rd <- rs` | - |
| `push rs` | `TXF <- rs[7:0]` | OVR |
| `pushh rs` | `TXF <- rs[15:8]` | OVR |
| `pull rd` | `rd <- zext(RXF)` | OVR |
| `pullh rd` | `rd[15:8] <- RXF` | OVR |
| `tsync` | `T <- P; periodic` | - |
| `tstop` | `T holds` | - |
| `smp` | `B, PAR, RUN <- tap(bin)` | B RUN PAR |
| `wrst` | `N <- 0; PAR <- podd; RUN <- 0` | PAR RUN N |
| `ovclr` | `OVR <- 0` | OVR |
| `ret` | `PC <- L` | - |
| `halt` | `halted <- 1` | - |
| `tset rs` | `T <- rs; one-shot` | - |
| `sset #n` | `G[n] <- 1` | - |
| `sclr #n` | `G[n] <- 0` | - |
| `watch #m` | `wen <- m` | - |
| `evt #c` | `TXF <- {1, c}` | OVR |
| `li rd, #imm8` | `rd <- zext(imm8)` | - |
| `lih rd, #imm8` | `rd[15:8] <- imm8` | - |
| `add rd, #simm8` | `rd <- rd + sext(imm8)` | Z CY |
| `cmp rd, #imm8` | `flags(rd - zext(imm8))` | Z CY |
| `add rd, rs` | `rd <- rd + rs` | Z CY |
| `adc rd, rs` | `rd <- rd + rs + CY` | Z CY |
| `sub rd, rs` | `rd <- rd - rs` | Z CY |
| `cmp rd, rs` | `flags(rd - rs)` | Z CY |
| `and rd, rs` | `rd <- rd & rs` | Z |
| `or rd, rs` | `rd <- rd \| rs` | Z |
| `xor rd, rs` | `rd <- rd ^ rs` | Z |
| `tst rd, rs` | `flags(rd & rs)` | Z |
| `shl rd, rs` | `rd <- rs << 1; CY <- rs[15]` | Z CY |
| `shr rd, rs` | `rd <- rs >> 1; CY <- rs[0]` | Z CY |
| `rlc rd, rs` | `rd <- {rs[14:0], CY}; CY <- rs[15]` | Z CY |
| `rrc rd, rs` | `rd <- {CY, rs[15:1]}; CY <- rs[0]` | Z CY |
| `jmp label` | `PC <- addr9` | - |
| `call label` | `L <- PC + 1; PC <- addr9` | - |
| `ld rd, [rb]` | `rd <- mem[ea]; wb: rb <- ea` | - |
| `st rs, [rb]` | `mem[ea] <- rs; wb: rb <- ea` | - |
| `wcfg creg, rs` | `creg <- rs` | PAR RUN N |
| `rcfg rd, creg` | `rd <- creg` | - |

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
| creg 0 | SHCFG | `wl[3:0] lsb[4] inpin[6:5] inv[7]`<br>`diff[8] apush[9] apull[10]` | shifter: word length - 1, LSB first, input pin, invert,<br>differential, auto-push, auto-pull; a write also does wrst<br>(engine, write-only, reset 0x0007) |
| creg 1 | TAPCFG | `alt[1:0] podd[2] lfen[3] rl[6:4]`<br>`r1[7]` | alternate tap for q, parity start, LFSR step enable, run<br>limit, count ones only (engine, write-only, reset 0) |
| creg 2 | TCFG | `frac[7:0] pre[9:8] sedge[11:10]`<br>`spin[13:12] swin[14]` | timer fraction (1/256), prescaler, auto-sync edge, sync<br>pin, window mode (engine, write-only, reset 0) |
| creg 3 | BIND01 | `p0_src[4:0] p0_inv[5]`<br>`p1_src[12:8] p1_inv[13]` | logical pins p0, p1: source (Table 4) and invert (engine,<br>write-only, reset 0) |
| creg 4 | BIND23 | `p2_src[4:0] p2_inv[5]`<br>`p3_src[12:8] p3_inv[13]` | logical pins p2, p3: as BIND01 (engine, write-only, reset<br>0) |
| creg 5 | CC0 | `sel_a[3:0] sel_b[7:4] lut[11:8]`<br>`mode[13:12]` | condition cell 0: two selects, 4-entry LUT, watcher mode<br>(engine, write-only, reset 0) |
| creg 6 | CC1 | `sel_a[3:0] sel_b[7:4] lut[11:8]`<br>`mode[13:12]` | condition cell 1: as CC0 (engine, write-only, reset 0) |
| creg 7 | WV0 | `vec[8:0]` | watcher 0 vector (engine, write-only, reset 0) |
| creg 8 | WV1 | `vec[8:0]` | watcher 1 vector (engine, write-only, reset 0) |
| creg 16 | LFSR_LO | `v[15:0]` | LFSR state, low half (shared, read/write) |
| creg 17 | LFSR_HI | `v[15:0]` | LFSR state, high half (shared, read/write) |
| creg 18 | POLY_LO | `v[15:0]` | LFSR polynomial, low half (shared, write-only) |
| creg 19 | POLY_HI | `v[15:0]` | LFSR polynomial, high half (shared, write-only) |
| creg 20 | LFCFG | `right[0]` | LFSR form: 1 = right-shifting (reflected) (shared,<br>write-only, reset 0) |
| creg 21 | SIG | `g[7:0]` | signal flags G7..G0; engines change them with sset/sclr<br>only (shared, read-only, reset 0) |

### Table 4. Modes and options

Field encodings that select a mode. The run-time modes (slot map, pads, input filter, host link, memory build) are in [section 11](#11-modes-at-a-glance).

| option | field | encodings |
|---|---|---|
| pin action A | E aa [12:10] | 0 none, 1 drive0, 2 drive1, 3 z, 4 d, 5 out, 6 q, 7 f |
| pin action B (p0, p1) | E ab [8:7] | 0 none, 1 drive0, 2 drive1, 3 t |
| micro-loop | E rr [5:4] | 0 none, 1 rep, 2 head, 3 tail |
| memory addressing | ld/st mode [2:1] | 0 `[rb]` (base), 1 `[rb+1]!` (pre1_wb), 2 `[rb+S]` (idx_s), 3 `[rb+S]!`<br>(idx_s_wb) |
| jump condition | JF cond[4:1] = [11:8];<br>[7] inverts | 0 true, 1 z, 2 cy, 3 b, 4 par, 5 run, 6 w, 7 hrx, 8 htx, 9 c0,<br>10 c1, 11 ovr, 12 mis |
| ALU operation | RX [9:6] | 0 add, 1 adc, 2 sub, 4 cmp, 5 and, 6 or, 7 xor, 8 tst, 9 shl, 10<br>shr, 11 rlc, 12 rrc |
| immediate operation | IM [11:10] | 0 li, 1 lih, 2 add, 3 cmp |
| alternate tap (q) | TAPCFG alt [1:0] | 0 par, 1 ndata, 2 stuff, 3 b |
| timer prescaler | TCFG pre [9:8] | 0 div1, 1 div16, 2 div256 |
| timer auto-sync edge | TCFG sedge [11:10] | 0 none, 1 rise, 2 fall, 3 both |
| condition cell input | CCk sel_a [3:0], sel_b<br>[7:4] | 0-3 lvl_p0..lvl_p3, 4-7 rise_p0..rise_p3, 8-11 fall_p0..fall_p3,<br>12 tick, 13 tock, 14 mis, 15 hrx |
| watcher mode | CCk mode [13:12] | 0 off, 1 abort, 2 call |
| logical pin source | BINDxx pK_src (5 bits) | 0-7 ui0..ui7, 8-15 uio0..uio7, 16-23 g0..g7, 24 zero, 25 one |

### Table 5. Instructions by unit, full encoding

Letters are fields, by isa.yaml name in the notation below; a jump and its opposite share a row (bit n).

**Pin and shift unit**

| instruction | encoding | operation | description |
|---|---|---|---|
| `pK <- a, pJ <- b, shin` | `0ppa aaqb bsrr gggg` | `pK <- a; pJ <- b; s: S <-`<br>`shift(S, bin)` | pin actions, shift-in,<br>micro-loop (rr) |
| `smp` | `1101 1000 0010 gggg` | `B, PAR, RUN <- tap(bin)` | sample the input pin, no shift |
| `wrst` | `1101 1000 0011 gggg` | `N <- 0; PAR <- podd; RUN <- 0` | restart the shifter word |

**Control flow**

| instruction | encoding | operation | description |
|---|---|---|---|
| `jlo pK, label` | `100p prrr rrrr gggg` | `if pK == 0: PC <- PC + 1 + rel7` | jump if logical pin pK is 0 |
| `jhi pK, label` | `101p prrr rrrr gggg` | `if pK == 1: PC <- PC + 1 + rel7` | jump if logical pin pK is 1 |
| `jmp label` | `1100 0000 0rrr rrrr` | `PC <- PC + 1 + rel7` | jump (relative, folded by the<br>prefetcher) |
| `jz / jnz label` | `1100 0001 nrrr rrrr` | `if Z: PC <- PC + 1 + rel7`; n = 1<br>tests `!Z` | jump if Z (n = 1: if not) |
| `jc / jnc label` | `1100 0010 nrrr rrrr` | `if CY: PC <- PC + 1 + rel7`; n = 1<br>tests `!CY` | jump if CY (n = 1: if not) |
| `jb / jnb label` | `1100 0011 nrrr rrrr` | `if B: PC <- PC + 1 + rel7`; n = 1<br>tests `!B` | jump if the last bit B is 1 (n =<br>1: if not) |
| `jpar / jnpar label` | `1100 0100 nrrr rrrr` | `if PAR: PC <- PC + 1 + rel7`; n = 1<br>tests `!PAR` | jump if parity PAR is 1 (n = 1: if<br>not) |
| `jrun / jnrun label` | `1100 0101 nrrr rrrr` | `if RUN: PC <- PC + 1 + rel7`; n = 1<br>tests `!RUN` | jump if the run limit is reached<br>(n = 1: if not) |
| `jw / jnw label` | `1100 0110 nrrr rrrr` | `if N != 0: PC <- PC + 1 + rel7`; n =<br>1 tests `N == 0` | jump if inside a word (N != 0) (n<br>= 1: if not) |
| `jrx / jnrx label` | `1100 0111 nrrr rrrr` | `if hrx: PC <- PC + 1 + rel7`; n = 1<br>tests `!hrx` | jump if a host byte is waiting (n<br>= 1: if not) |
| `jtx / jntx label` | `1100 1000 nrrr rrrr` | `if htx: PC <- PC + 1 + rel7`; n = 1<br>tests `!htx` | jump if the TX FIFO has room (n =<br>1: if not) |
| `jc0 / jnc0 label` | `1100 1001 nrrr rrrr` | `if cc0: PC <- PC + 1 + rel7`; n = 1<br>tests `!cc0` | jump if condition cell 0 (n = 1:<br>if not) |
| `jc1 / jnc1 label` | `1100 1010 nrrr rrrr` | `if cc1: PC <- PC + 1 + rel7`; n = 1<br>tests `!cc1` | jump if condition cell 1 (n = 1:<br>if not) |
| `jovr / jnovr label` | `1100 1011 nrrr rrrr` | `if OVR: PC <- PC + 1 + rel7`; n = 1<br>tests `!OVR` | jump if OVR (n = 1: if not) |
| `jmis / jnmis label` | `1100 1100 nrrr rrrr` | `if MIS: PC <- PC + 1 + rel7`; n = 1<br>tests `!MIS` | jump if MIS (input != driven bit)<br>(n = 1: if not) |
| `jmp label` | `1111 010a aaaa aaaa` | `PC <- addr9` | absolute jump, folded (isa.yaml:<br>jmpa) |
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
- `imm8` = 8-bit immediate (zero-extended); `simm8` = signed; `rel7` = label - (PC + 1), signed, -64..+63; `addr9` = absolute word address 0..511; `#n`, `#m`, `#c` = small immediates from their field width.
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
| `@tick : p0 <- out` in a `loop` | one bit per timer period; the loop ends at the shifter's<br>word boundary, with no counter to keep | [uart_tx.s](spec/programs/uart_tx.s) |
| `@rise` or `@fall` guard with a shift | samples on a partner's clock edge, 3 to 4 clocks after<br>the pad | [spi_tgt.s](spec/programs/spi_tgt.s) |
| Clear a latched event before waiting for<br>the next one | a guard armed after its event fires at once; clearing<br>first avoids answering an old edge (D055) | section 4 |
| `tsync` on an edge | restarts the bit timer, so the receiver follows the<br>sender's phase | [uart_rx.s](spec/programs/uart_rx.s) |
| `.assume` and `.deadline` | states how long the partner waits; the assembler then<br>proves the next guard is armed in time | [uart_tx.s](spec/programs/uart_tx.s) |
| `.init` | sets timers and pins over the host link, so it takes no<br>program memory | every program |
| `.equ` with `-D` | makes one program cover many modes | [protocols](07_protocols.md) |

| Choice | Reason | Rejected |
|---|---|---|
| The wait is part of the instruction | the reaction does not depend on the<br>protocol (D009) | a separate wait instruction,<br>then the action |
| Two loop bits inside the pin and shift<br>instructions | no fetch when a loop starts or ends<br>(D024) | a `loop n` header word; a second<br>counter |
| Latched events with an overrun flag | a late program answers late, and a<br>missed event is visible (D019) | events that exist for one<br>clock |
| Taps on the shifted bit (parity, run<br>length, differential, CRC step) | one branch per bit instead of a hardware<br>mode (D013, D029) | NRZI, Manchester, stuffing and<br>CRC engines |
| Configuration by instructions the host<br>injects | no second access path into the engines,<br>no init code in memory (D030) | a host configuration bus |
| 16-bit data path | 9-bit characters, 16-bit words and timer<br>constants in one register (D022) | 8 bits, about 290 cells less<br>per engine |
| `stgl`, `sbc`, `swap`, `not`, `wcfg SIG` removed | no program needed them; 67 instructions<br>remain (D048) | keeping them |

The full reasoning is in [architecture 11](02_architecture.md#11-why-this-design).

## 14. Write your own program

Three programs, from an empty file to two engines that work together. Each step says what to type and what you should see.

- New here: do the [first program in 15 minutes](../template/README.md#first-program-in-15-minutes) first. It runs the program of 14.1; this section explains every line of it.
- You need `./cleo.sh setup`, then `. .venv/bin/activate` in each new shell.
- The files are also in [template/first/](../template/first). To copy all of them: `mkdir -p build/tutorial && cp template/first/* build/tutorial/`.
- Type every command in the top folder of the repository, with the environment active.
- Save the files in `build/tutorial`. Git ignores that folder, and the last step deletes it.

```
mkdir -p build/tutorial
```

### 14.1 Beginner: a transmitter

The program takes bytes from the host and sends each one as a start bit (0), 8 data bits and a stop bit (1), at 1 Mbit/s.

**Step 1. Save this as `build/tutorial/hello.s`.**

<!-- tutorial: hello.s -->
```asm
; hello.s - my first program: sends each host byte as start bit, 8 data bits, stop bit
.equ  CLK_HZ, 50000000
.equ  BIT,    50
.pad  uo0, p0
.init
        li    R0, #BIT - 1
        mov   P, R0
        li    R0, #0x17
        wcfg  SHCFG, R0
        p0 <- 1
.entry idle
.code
idle:   @hrx  : nop
        tsync
send:   pull  S
        @tick : p0 <- 0
        loop { @tick : p0 <- out }
        @tick : p0 <- 1
        .assume armed BIT - 5
        .deadline 10, send
        jrx   send
        jmp   idle
```

**Step 2. Read it line by line.**

| Line | What it does |
|---|---|
| `; hello.s ...` | a comment: everything after `;` is ignored |
| `.equ CLK_HZ, 50000000` | the clock this program is written for. The loader refuses the program at another<br>clock. |
| `.equ BIT, 50` | our own constant: 50 clocks per bit at 50 MHz are 1 Mbit/s |
| `.pad uo0, p0` | the program's pin p0 drives the chip pin `uo_out[0]` |
| `.init` | from here on: setup, done once by the host. It takes no program memory. |
| `li R0, #BIT - 1` | load a number into register R0 |
| `mov P, R0` | timer period. The timer counts P, P - 1, ... 0, so a bit of 50 clocks needs 49. |
| `li R0, #0x17`, `wcfg SHCFG, R0` | shifter setup: 7 = 8 bits (length minus 1), 0x10 = lowest bit first |
| `p0 <- 1` | the line rests at 1, as every UART line does |
| `.entry idle` | start at the label `idle` after the setup |
| `.code` | from here on: the program in memory |
| `idle: @hrx : nop` | wait until a byte from the host is there. `nop` does nothing: the waiting is the<br>point. |
| `tsync` | start the timer. From now on `@tick` is true every 50 clocks. |
| `send: pull S` | take the byte from the host into the shifter word S |
| `@tick : p0 <- 0` | wait for the tick, then drive 0: the start bit |
| `loop { @tick : p0 <- out }` | at every tick drive the next bit of S. The loop ends by itself after 8 bits. |
| `@tick : p0 <- 1` | one tick later: the stop bit |
| `.assume armed BIT - 5` | a note to the assembler: this guard waits at least 45 clocks before it fires |
| `.deadline 10, send` | a check, no code: on the way over `send`, the next guard must be ready within<br>10 clocks |
| `jrx send` | if another byte is waiting, send it without a pause |
| `jmp idle` | otherwise go back and wait |

**Step 3. Assemble it.**

```
python3 sw/jspe_asm.py build/tutorial/hello.s -o build/tutorial/hello
```

It prints one line, which says (`./cleo.sh assemble` shows the same with the timing, and a hint after a typing error):

- 8 words of the 512 are used, by one engine, and the timing check passed.
- Three files are new: `hello.hex` (the words), `hello.bin` (what the host loads) and `hello.lst` (the listing).

**Step 4. Read the listing.**

```
cat build/tutorial/hello.lst
```

You should see this, shortened here:

```
000  0003  idle:   @hrx  : nop                              hello.s:13  ; next guard armed <= 13 clk
001  d800  tsync                                            hello.s:14
002  d530  send:   pull  S                                  hello.s:15
003  0401  @tick : p0 <- 0                                  hello.s:16  ; next guard armed <= 5 clk
004  1411  loop { @tick : p0 <- out }                       hello.s:17  ; next guard armed <= 5 clk
005  0801  @tick : p0 <- 1                                  hello.s:18  ; next guard armed <= 10 clk
006  c77b  jrx   send                                       hello.s:21
007  c078  jmp   idle                                       hello.s:22
...
deadline hello.s:20  n=10 bound=10 path=send
assume 005 armed >= 45 clk before it fires
```

- First column: the address. Second: the 16-bit word. Then your line, and where it came from.
- `next guard armed <= 5 clk`: after this step fires, the next one is ready at most 5 clocks later. A bit is 50 clocks, so nothing is late.
- `deadline ... n=10 bound=10`: the worst case from the stop bit to the next start bit is 10 clocks, and 10 are allowed.
- Lines with `init` are the setup instructions that the host sends.

**Step 5. Describe a test.** Save this as `build/tutorial/hello.yaml`.

<!-- tutorial: hello.yaml -->
```yaml
name: hello
clk_hz: 50000000
programs:
  - {file: hello.s, engines: [0]}
stimulus:
  - {at: 100, send: {e: 0, data: [0x48, 0x69]}}
expect:
  - {pad: "uo_out[0]", uart: {bit: 50}, data: [0x48, 0x69]}
  - {clean: [ovr, late, trap]}
timeout: 5000
```

- `stimulus`: 100 clocks after the start, the host sends the bytes 0x48 and 0x69 ("Hi") to engine 0.
- `expect`: a UART receiver at 50 clocks per bit reads the same two bytes from `uo_out[0]`, and the engine reports no error.
- `timeout`: give up after 5 000 clocks.

**Step 6. Run it on the simulator.**

```
make scenario S=build/tutorial/hello.yaml
```

You should see:

```
PASS pad uo_out[0] uart: 2 chars, drift 0.000 (<= 0.020)
PASS clean ovr/late/trap: none
PASS hello
```

**Step 7. Run it on the RTL.** This is the Verilog of the chip, compared with the simulator at every clock.

```
make scenario S=build/tutorial/hello.yaml BACKEND=rtl
```

You should see, after a few seconds:

```
PASS: PASS 1, FAIL 0, SKIP 0 of 1  (log: test/last.log)
```

**Step 8. Change something.** Set `BIT` to 100 in `hello.s` and run step 6 again: it fails, because the test still reads at 50 clocks per bit. Set `bit: 100` in `hello.yaml` too, and it passes.

### 14.2 Intermediate: a receiver

The program watches `ui_in[7]`, finds the start bit, samples every bit in its middle and gives the byte to the host.

**Step 1. Save this as `build/tutorial/listen.s`.**

<!-- tutorial: listen.s -->
```asm
; listen.s - receives start bit, 8 data bits, stop bit on ui_in[7] and sends each byte to the host
.equ  CLK_HZ, 50000000
.equ  BIT,    50
.engine 1
.init
        li    R0, #BIT - 1
        mov   P, R0
        li    R0, #BIT - BIT / 2
        mov   C, R0
        li    R0, #0x17
        wcfg  SHCFG, R0
        li    R0, #7
        wcfg  BIND01, R0
.entry wait
.code
.org  16
wait:   @fall p0 : tsync
        @tock : jhi p0, wait
        loop { @tock : shin }
        push  S
        @tock : jlo p0, bad
        .assume armed BIT - 6
        .deadline 1
        jmp   wait
bad:    evt   #1
        jmp   wait
```

**Step 2. The new ideas.**

| Line | What it does |
|---|---|
| `.engine 1` | this program runs on engine 1, so it can run beside `hello.s` on engine 0 |
| `li R0, #7`, `wcfg BIND01, R0` | connects the program's pin p0 to input 7,<br>`ui_in[7]`. Inputs need this; outputs need `.pad`. |
| `mov C, R0` with 25 | the second event of the timer: `@tock` is true when the count reaches C, half a bit<br>after the start |
| `.org 16` | place the code at address 16, away from `hello.s` |
| `wait: @fall p0 : tsync` | the falling edge of the start bit starts the timer, so the program follows the<br>sender's phase |
| `@tock : jhi p0, wait` | in the middle of the start bit: if the line is high again it was only a glitch, so<br>start over |
| `loop { @tock : shin }` | in the middle of each data bit: shift the level of the line into S, 8 times |
| `push S` | give the byte to the host |
| `@tock : jlo p0, bad` | in the middle of the stop bit: it must be 1 |
| `.deadline 1` | the receiver waits for the next start bit 1 clock after that sample |
| `evt #1` | tells the host "event 1" in the same stream as the bytes: here, a bad stop bit |

- Why the middle: sender and receiver have different clocks. The sample drifts a little with every bit, and the middle leaves half a bit of room on both sides.
- The shifter reads p0 because bits 6 and 5 of SHCFG are 0 (input pin 0).

**Step 3. Save the test as `build/tutorial/listen.yaml`.** The partner is a UART transmitter that sends "Cleo".

<!-- tutorial: listen.yaml -->
```yaml
name: listen
clk_hz: 50000000
programs:
  - {file: listen.s, engines: [1]}
gpio: {rp: ["ui_in[7]"]}
stimulus:
  - {at: 200, partner: {model: uart, pin: "ui_in[7]", bit: 50, bytes: [0x43, 0x6C, 0x65, 0x6F]}}
expect:
  - {stream: {e: 1}, data: [0x43, 0x6C, 0x65, 0x6F]}
  - {events: {e: 1}, data: []}
  - {clean: [ovr, late, trap]}
timeout: 5000
```

**Step 4. Run it on both.**

```
make scenario S=build/tutorial/listen.yaml
make scenario S=build/tutorial/listen.yaml BACKEND=rtl
```

You should see, for the first command:

```
PASS stream E1: 4 entries, want 4, last at 2129 clk
PASS events E1: 0 entries, want 0, last at 0 clk
PASS clean ovr/late/trap: none
PASS listen
```

**Step 5. Test the limit.** Change `bit: 50` in `listen.yaml` and run it again:

- 52 (sender 4 % slow): still passes.
- 53 (6 % slow): the bytes are right, but every byte brings event 1. The stop bit is sampled too early.
- 54 (8 % slow): the bytes are wrong too.

### 14.3 Advanced: open-drain, clock stretching and two engines

An I2C sensor at address 0x48. Engine 0 speaks I2C. When a reading is asked for, it holds the clock line low and asks engine 1 for a new value.

**Step 1. Save this as `build/tutorial/sensor.s`.**

<!-- tutorial: sensor.s -->
```asm
; sensor.s - an I2C sensor at address 0x48. Engine 0 speaks I2C, engine 1 makes the readings.
.equ  CLK_HZ, 50000000
.equ  ADDR,   0x48
.equ  BOX,    60

.engine 0
.pad  uio6, p0, od
.pad  uio5, p1, od
.init
        li    R0, #14 | (13 << 8)
        wcfg  BIND01, R0
        li    R0, #17
        wcfg  BIND23, R0
        li    R0, #0x27
        wcfg  SHCFG, R0
        li    R0, #0x1809
        wcfg  CC0, R0
        li    R0, #start
        wcfg  WV0, R0
        li    R0, #0x1805
        wcfg  CC1, R0
        li    R0, #idle
        wcfg  WV1, R0
        li    R1, #ADDR
        li    R2, #BOX
        watch #3
.entry idle
.code
.org  0
idle:   p0 <- 1, p1 <- 1
        @never : nop
start:  p0 <- 1, p1 <- 1
        wrst
        loop { @rise p0 : shin }
        .assume armed 8
        .deadline 14
        shr   R0, S
        cmp   R0, R1
        jnz   idle
        @fall p0 : p0 <- 0
        p1 <- 0
        jb    read
write:  p0 <- 1
        @fall p0 : p1 <- 1
        loop { @rise p0 : shin }
        @fall p0 : p0 <- 0
        p1 <- 0
        @htx  : push S
        jmp   write
read:   p0 <- 1
next:   @fall p0 : p0 <- 0
        p1 <- 1
        sset  #0
        @rise p2 : sclr #1
        ld    S, [R2]
        p1 <- out
        p0 <- 1
        loop { @fall p0 : p1 <- out }
        @fall p0 : p1 <- 1
        @rise p0 : jhi p1, idle
        jmp   next

.engine 1
.init
        li    R0, #16
        wcfg  BIND01, R0
        li    R0, #999
        mov   P, R0
        li    R1, #BOX
        li    R2, #0x19
.entry rest
.code
.org  40
rest:   @rise p0 : sclr #0
        tset  P
        @tick : nop
        st    R2, [R1]
        add   R2, #1
        sset  #1
        jmp   rest

.reserve BOX, 1
.org  BOX
        .word 0
```

**Step 2. The setup of engine 0.**

| Line | What it does |
|---|---|
| `.pad uio6, p0, od` | open-drain: 0 pulls the line low, 1 lets go of it. Only `uio` pins can do this. |
| `BIND01` = 14 and 13 | p0 listens to `uio[6]` (8 + 6), the clock SCL; p1 to `uio[5]` (8 + 5), the data SDA |
| `BIND23` = 17 | p2 listens to signal flag 1 (16 + 1), which engine 1 sets |
| `SHCFG` = 0x27 | 8 bits, highest bit first, input pin p1 |
| `CC0`, `WV0`, `CC1`, `WV1` | two watchers: SDA falls while SCL is high (START) jumps to<br>`start`; SDA rises while SCL is high (STOP) jumps to `idle` |
| `watch #3` | switches both watchers on. They end any wait, at any place in the program. |

**Step 3. The main path.**

| Line | What it does |
|---|---|
| `idle: p0 <- 1, p1 <- 1` | let go of both lines |
| `@never : nop` | wait for ever; only a watcher ends this |
| `loop { @rise p0 : shin }` | read 8 bits, each on a rising clock edge: address and read/write bit |
| `.assume armed 8` | the time between two rising edges is long enough that this guard<br>always waits 8 clocks or more |
| `.deadline 14` | the next guard is ready 14 clocks after the last edge. SCL must stay<br>high longer than that; at 400 kHz it does for 30. |
| `shr`, `cmp`, `jnz idle` | drop the read/write bit, compare with our address, ignore others |
| `@fall p0 : p0 <- 0` | SCL falls: hold it low. The controller now has to wait for us (clock<br>stretching). |
| `p1 <- 0`, then `p0 <- 1` | acknowledge, then let the clock go on |
| `jb read` | the last bit read was the read/write bit: 1 means read |
| `sset #0` | set signal flag 0: engine 1 starts a reading |
| `@rise p2 : sclr #1` | wait for flag 1, the answer, and clear it. SCL is held low all this<br>time. |
| `ld S, [R2]` | fetch the reading from the shared memory word `BOX` |
| `p1 <- out`, `loop { @fall p0 : p1 <- out }` | the first bit, then one bit per falling edge |
| `@rise p0 : jhi p1, idle` | the controller's answer: high means it wants no more bytes |

**Step 4. Engine 1 and the shared word.**

- Its p0 listens to signal flag 0 (source 16).
- `tset P` starts the timer once: the reading takes 1 000 clocks, 20 µs.
- `st R2, [R1]` writes the value to `BOX`, `sset #1` says that it is ready.
- `.reserve BOX, 1` keeps other files off that word.

**Step 5. Save the test as `build/tutorial/sensor.yaml`.** The partner is an I2C controller at 100 kHz that writes the register number 7 and reads one byte, three times.

<!-- tutorial: sensor.yaml -->
```yaml
name: sensor
clk_hz: 50000000
programs:
  - {file: sensor.s, engines: [0, 1]}
gpio: {pmod: ["uio[6]:od", "uio[5]:od"]}
stimulus:
  - {at: 3000, partner: {model: i2c_ctrl, id: master, pins: ["uio[6]:od", "uio[5]:od"], addr: 0x48, reg: 0x07, reads: 3, thigh: 250, tlow: 250}}
expect:
  - {partner: master, data: [0x19, 0x1A, 0x1B], slack: 4}
  - {stream: {e: 0}, data: [0x07, 0x07, 0x07]}
  - {clean: [ovr, trap]}
timeout: 100000
```

- `slack: 4`: the three stretches may differ by up to 4 clocks, because the controller is not in step with the engines.

**Step 6. Run it on both.**

```
make scenario S=build/tutorial/sensor.yaml
make scenario S=build/tutorial/sensor.yaml BACKEND=rtl
```

You should see, for the first command:

```
PASS i2c controller: 3 reads, SCL held low [2, 0, 0] clk longer
PASS stream E0: 3 entries, want 3, last at 53427 clk
PASS clean ovr/trap: none
PASS sensor
```

- The bytes read are 0x19, 0x1A and 0x1B: each read got a new reading, so the engines did work together.
- The complete I2C target, with more addresses, checksums and error injection, is [i2c_tgt.s](spec/programs/i2c_tgt.s).

**Step 7. Use `.deadline` to find a slow path.** Delete the line `.assume armed 8` and assemble. You should see:

```
error: sensor.s:35: deadline 14 exceeded: bound 17 clk (14 if the guard waits long enough:
state its minimum wait with .assume armed, ISA.md 10)
```

- Without the note the assembler must assume that the last edge came at once, before the next instruction was fetched.
- So write `.assume` only when the protocol guarantees it. The test suite checks the notes of the shipped programs on the simulator.

**Step 8. Clean up.**

```
rm -r build/tutorial
```

### 14.4 From here to a protocol of the repository

- `python3 sw/trial/new_protocol.py --dry <name>` creates the program, a design page, a simulator test and an RTL test: [template guide, section 6](../template/README.md#6-write-your-own-protocol).
- One file with every part that most programs use, explained by number: [the general template](../template/README.md#the-general-template).
- Look for a program close to yours in [protocols](07_protocols.md) and start from it.

## 15. Common mistakes

Every message below was produced by making the mistake in one of the three programs above, or in the shipped UART programs.

| Mistake | What you see | Fix |
|---|---|---|
| A guard on `jmp` | `a guard on jmp is not allowed` | `@tick : nop` first, then the `jmp` |
| `.deadline n, label` read as "the<br>label is reached in time" | `deadline 40 exceeded: bound 57 clk`, the<br>bound of another path | `label` names the jump that is<br>taken; the straight path has no<br>label |
| `CLK_HZ` is not the clock of the<br>board or test | `REJECT clock: hello.s CLK_HZ 48000000 !=`<br>`clk_hz 50000000`; the host loader refuses<br>the image too | one clock everywhere: program,<br>test and board |
| Two files with different `CLK_HZ` | `CLK_HZ 48000000 differs from 50000000 in an`<br>`earlier file` | set it for both with<br>`-D CLK_HZ=...` |
| A program without `CLK_HZ` next to<br>one for 40 or 48 MHz | the assembler says nothing and it runs<br>slow; a test refuses the image:<br>`i2c_ctrl.s has no CLK_HZ` | set its times with `-D`, see<br>[mixing clocks](15_timing.md#mixing-clocks) |
| No `wcfg BIND01`: the guard<br>watches another pin and never<br>fires | `FAIL stream E1: 0 entries [], want 4`, then<br>a timeout | bind every logical pin that you<br>read |
| No `tsync`: the timer never starts | `FAIL pad uo_out[0] uart: 0 chars []`, then a<br>timeout | `tsync` or `tset` before the first<br>`@tick` |
| P = BIT instead of BIT - 1 | bits are 1 clock too long: `drift 0.020` at<br>50 clocks per bit | the timer counts from P to 0, so<br>load BIT - 1 |
| C not set for `@tock` | wrong bytes: `2 entries ['0x14', '0xeb'],`<br>`want 4` | load C with the phase of the<br>sample |
| A path is too slow for its<br>`.deadline` | `deadline 10 exceeded: bound 13 clk` | shorten the path, or add<br>`.assume armed` if the guard surely<br>waits |
| Two programs use the CRC unit<br>(LFSR) | no message; both checksums are wrong | one CRC user per chip at a time |
| No `.pad` line for an output | `FAIL pad uo_out[0] uart: 0 chars []`; the<br>pin stays at 0 | `.pad uo0, p0` |
| `od` on a `uo_out` pin: these pads<br>have no output enable | the assembler says nothing and the pin<br>drives 0 and 1; a test refuses the image:<br>`uo_out[2] (E0) is marked od` | use a `uio` pin for a shared line |
| `od` missing on a shared line | `REJECT pads: uio[5] driven by the chip`<br>`(push-pull) and by the pmod` | `.pad uio5, p1, od` |
| Bit order swapped in SHCFG | mirrored bytes: 0x12 and 0x96 instead of<br>0x48 and 0x69 | 0x10 in SHCFG for lowest bit<br>first |
| Word length off by one in SHCFG | `2 chars ['0xc8', '0xfa']` | the field holds the length minus<br>1: 7 for 8 bits |
| No idle level in `.init` | the first byte is wrong: `['0x2a', '0xfb']` | `p0 <- 1` in `.init` for a line that<br>rests high |
| `loop { }` forgotten around the<br>bit | one bit only: `1 chars ['0xfa']` | `loop { @tick : p0 <- out }` |
| A guard on an instruction<br>without a guard field | `a guard on st is not allowed` | `@tick : nop` first, then the<br>instruction |
| The program runs past its last<br>line | `IssError e0 armed an unwritten word at 7`;<br>on the chip a trap or leftover code | end every path with `jmp` |
| Code or data past the end of the<br>memory | `address past 511` | fewer words, or a lower `.org` |
| Two files at the same address | `address 4 already used by uart_tx.s:132` | move one with `-D file.s:ORG=...` |
| A signal flag is never cleared | works once, then hangs: `1 of 3 reads done` | the engine that waits for the<br>flag also clears it |
| Wrong input pin in SHCFG | every bit reads the clock line: no<br>acknowledge, all bytes 0xFF | bits 6 and 5 of SHCFG name the<br>pin that `shin` reads |
| The host link's pins used | `uo4/uo5 are the host link` | leave `ui_in[3]`, `uo_out[4]`,<br>`uo_out[5]` free |
| A constant too big for an<br>instruction | `value 300 outside -128..127` | `li` it into a register first |
| A name mistyped after `-D` | `-D BUAD matches no .equ` | look up the names at the top of<br>the program |
| Label mistyped | `undefined symbol 'send'` | labels are case-sensitive |
| Program and test name different<br>engines | `REJECT engines: listen.s uses [0], scenario`<br>`says [1]` | `.engine 1` in the program, or<br>`engines: [0]` in the test |
| The test drives an input it does<br>not list | `REJECT pads: partner pin ui_in[7] not in`<br>`gpio.rp or gpio.pmod` | add the pin under `gpio:` |

<a id="background"></a>

## 16. Background

What we wanted from the instruction set, and how each choice was settled. The numbers in brackets are entries of [22_decisions.md](22_decisions.md).

### What we wanted

- Protocols nobody planned for must run as programs, so no instruction may belong to one protocol.
- Protocols are driven by events: a clock edge from a partner, a timer that runs out, a byte from the host.
- The answer to an event must come after a fixed, short time. A loop that polls a pin cannot promise that.
- The time of each step must be known before the program runs, so the assembler can check it.
- Four engines share one memory of 512 words, so programs must be short.

### How the choices were made, in order

- Three architectures were worked out on paper: hardware bit lanes with a small sequencer, guarded engines, and one event-driven processor with timed pins ([comparison](history/arch_candidates.md)).
- Guarded engines won: unplanned bit behaviour is ordinary instructions there, and the hardware still waits for the edge (D009, D017).
- The memory port was then divided into fixed time slots, one per engine, with one prefetched instruction each. No engine can slow down another (D018).
- Events became latched: an edge that arrives while the engine is busy is answered late, not lost (D019).
- The data path width, the instruction formats and the loop bits followed from paper programs for the first protocols (D022 to D025).
- Five instructions that no program needed were removed after a review of the whole set; 67 remain (D048).
- A search for a deeper prefetcher ended without one: it cost more area than planned and missed 50 MHz (D438).

### What was chosen

| Choice | Why | Not taken | Entry |
|---|---|---|---|
| 16-bit instruction word | one read of the 16-bit memory is one<br>whole instruction | 8-bit memory with two reads per<br>instruction | D010 |
| `guard : operation` | waiting and acting are one step, so the<br>reaction takes 3 to 4 clocks in every<br>protocol | a wait instruction, then an<br>action | D009 |
| Guard field only in E,<br>JP and GM | pin actions, samples and timer starts<br>need an exact clock; arithmetic does not | a guard in every word: no room<br>left for operands | D023 |
| 6 formats | the top 1 to 4 bits select the format, so<br>pin actions get 15 bits and can move two<br>pins at once | one fixed split of 4 + 4 +<br>8 bits, one pin per instruction | D023 |
| R0 to R2 and S, 16 bits | 9-bit addresses, timer constants, 9-bit<br>characters and 16-bit SPI words fit one<br>register | 8 bits: about 290 cells less<br>per engine, but longer programs | D022 |
| P, C, T, L beside them | the timer and the return address stay out<br>of the general registers | timer values in memory | D012, D028 |
| 8-bit immediates | `li` and `lih` load any 16-bit value in two<br>words; most constants need one | a second word for the constant | D023 |
| Timer that counts down,<br>with two events | `@tick` at 0 and `@tock` at a chosen phase<br>give bit clocks, mid-bit samples and<br>timeouts | clock dividers with counted<br>delay loops | D012, D028 |
| Shifter of 1 to 16 bits<br>with taps | parity, run length, differential level<br>and CRC are taken from the shifted bit by<br>any program | fixed NRZI, Manchester,<br>stuffing and CRC units | D013, D029 |
| One shared 32-bit LFSR | it covers CRC-5 to CRC-32 with a<br>polynomial the program sets | one CRC unit per engine | D013 |
| Loop bits inside the<br>instruction | a bit loop needs no counter, no loop word<br>and no fetch | a `loop n` word | D024 |
| Two watchers per engine | a STOP condition or a timeout ends any<br>wait, without a test in every loop | polling the abort condition | D009, D032 |
| Configuration by<br>injected instructions | setup takes no program memory and no<br>second path into the engine | a configuration bus | D030 |

### Why there are no other branches

- `jhi` and `jlo` test a pin and can wait on a guard. Protocols branch on a sampled bit, and that needs the exact clock.
- The 24 flag jumps cover every flag of the ALU, the shifter, the FIFOs and the watchers.
- Conditional jumps reach 64 words in both directions. That covers the loops, and 7 bits leave room for the guard (D023).
- `jmp` and `call` with a 9-bit address reach the whole memory.
- There is no compare-and-branch: `cmp` and a flag jump do it in two words. A computed jump is `mov L, rs` and `ret`.
- There is one return address (L) and no stack: a stack would need memory reads inside timed code. A nested call has to save L in a register first.
- An unconditional `jmp` costs no clock, because the prefetcher follows it (D025).

<a id="endianness-and-bit-order"></a>

## 17. Endianness and bit order

### Words and files

| Where | Order |
|---|---|
| Program memory | 512 words of 16 bits. Addresses count words; there are no byte addresses. |
| `.hex` file | one word per line as 4 hex digits, highest digit first |
| `.bin` load image | little-endian: the low byte of every 16-bit and 32-bit field comes first |
| Bytes in a memory word | the low byte is the first of the two, for the memory feeder and for received Ethernet<br>frames |
| Values above 16 bits | a program keeps them in two registers or words; `adc` adds the carry. No order is built<br>in. |

- An Ethernet frame with an odd length leaves 0 in the high byte of its last word.

The `.bin` image starts with the text `JSPE`, a version byte (1), a zero byte and the number of records. Each record starts with its type:

| Type | Record | Fields after the type byte |
|---|---|---|
| 1 | memory | address (2 bytes), number of words (2 bytes), the words |
| 2 | register | register number (1 byte), value (2 bytes) |
| 3 | injected instruction | engine (1 byte), instruction (2 bytes) |
| 4 | run | engine mask |
| 5 | reset | engine mask |
| 6 | clock | the clock the program was built for, in Hz (4 bytes) |

### On the host link

- Every byte travels as 8N1 with its lowest bit first, like any UART.
- Every 16-bit value travels low byte first: addresses, register values, injected instructions and memory words, in both directions.
- `push` sends bits 7 to 0 of a register, `pushh` bits 15 to 8. `pull` fills the low half and clears the high half, `pullh` fills the high half.
- A 16-bit value for the host is therefore `push S`, then `pushh S`, if the host expects the low byte first.

### On the wire

- S holds the word right-aligned: a word of n bits is in bits n - 1 to 0.
- Bit 4 of SHCFG selects the order. 1: bit 0 leaves first and a new bit enters at the top of the word. 0: the top bit leaves first and a new bit enters at bit 0.
- The value after reset is 0x0007: 8 bits, highest bit first.
- A received word has its usual value in S in both cases. No program has to reverse bits.
- The CRC unit has its own order: LFCFG selects the left-shifting or the right-shifting (reflected) form.

| Order | Programs, in their default build |
|---|---|
| Lowest bit first | UART and its relatives (autobaud, IrDA, ISO 7816, LIN), PS/2<br>device, 1-Wire device, USB, Ethernet transmit |
| Lowest bit first | SWD, JTAG target, SWO, TM1637, NEC infrared, PSI5, S/PDIF,<br>SpaceWire, LTC, Qi, differential Manchester |
| Highest bit first | SPI family, I2C family, CAN, I2S, TDM, APA102, WS2812, MDIO,<br>SD card, HX711, SWIM |
| Highest bit first | Manchester, J1850, Wiegand, DHT device, DALI, CEC, SENT, SSI,<br>EM4100, LPC, Maple |
| Bit by bit, order set by the host or the program | JTAG probe, 1-Wire controller, DHT reader, DShot, MII<br>transmit, PS/2 host |

- Many programs have a build option for the other order, for example `-D MSB=1` for UART. [protocols](07_protocols.md) lists the options.
- Where a protocol sends its bytes in another order than its bits, the host or the program orders the bytes. The Modbus CRC, for example, goes out low byte first.

## 18. Fine points

A second model was written from these documents alone ([verification 20](10_verification.md#20-independent-reference-model)). Where it had to guess, this is what the chip does.

| Case | What the chip does |
|---|---|
| `shin` and `pK <- q` in one<br>instruction | The input bit is sampled first. `q` then shows the parity or<br>the inverted bit with that bit included. |
| The same with `q` = stuff bit | B and RUN are updated twice: with the sampled bit, then with<br>the stuff bit. So B is the inverted sample, and RUN starts<br>again at the stuff bit. PAR and the LFSR take the sampled bit<br>only. |
| `tstop` in the clock in which T<br>would count or reload | T keeps its value: the count step of that clock is dropped, as<br>it is for a start. |
| A second event while the first is<br>pending | OVR is set when an instruction takes the event, not when the<br>second one arrives. If nothing takes it, OVR stays 0. |
| A host write to a register, a<br>signal flag or the RX FIFO | The new value is there in the clock after the stop bit of the<br>last byte is sampled. |
| `EXEC`, `RUN` or `STEP` refused by<br>the host link | Decided when the stop bit of the last byte is sampled. If the<br>transmitter is free, the pad starts the notice 2 clocks later. |
| `STEP` and a watcher | A watcher that fires does not count as the instruction: the<br>engine still executes one. Each pass of a `rep` counts as one. |
| `STEP` after a `halt` | It clears the `halted` flag, as `RUN` does, so the next `halt`<br>sends its notice again. |
| The host line is low when reset<br>ends | The input synchronizers start at 0, so a start bit begins at<br>once. If the line is still low 8 clocks later, a byte is read. |
| Host register PINS | It shows the levels before the input filter, also for pins with<br>the filter on. Guards and jumps use the filtered level. |
