# ISA reference

The reader's version of the instruction set. Normative text: [docs/spec/ISA.md](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/ISA.md). Machine-readable source for the assembler, the ISS and the RTL decoder: [docs/spec/isa.yaml](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/isa.yaml) (67 instruction entries, 6 formats, 15 configuration registers). [sw/gen_isa.py](https://github.com/NotCleo/JS-PE/blob/main/sw/gen_isa.py) generates [sw/isa_def.py](https://github.com/NotCleo/JS-PE/blob/main/sw/isa_def.py) and [src/jspe_isa.vh](https://github.com/NotCleo/JS-PE/blob/main/src/jspe_isa.vh) from it, and the formal decoder check (`formal/fv_seq_dec.v`, k=1) proves the RTL decoder matches it.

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

A latched event that arrived before the guard was armed fires it at once ("stale event", D055); ISA.md 4 gives the idiom that forces one waiting clock where that matters.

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

[sw/jspe_asm.py](https://github.com/NotCleo/JS-PE/blob/main/sw/jspe_asm.py). One statement per line: `[label:] [@guard :] operation [; comment]`. Expressions with the usual integer operators, `$`, `lo()`, `hi()`.

| Directive | Meaning |
|---|---|
| `.equ`, `.org`, `.word`, `.space` | constants, location, data |
| `.reserve addr, n`, `.include "file"` | claim a data region (no other file may use it, [MEMMAP](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/MEMMAP.md)); insert a shared file such as `cleo_mem.inc` |
| `.engine n` | following `.init`, `.entry`, `.pad` and code belong to engine n |
| `.init` … `.code` | initialisation emitted as host-injected instructions (no memory used) |
| `.entry label` | injected `jmp label` after `.init` |
| `.pad PIN, [eN.]pK {, od} {, inv}` | pad configuration, enabled after initialisation |
| `.slots a, b, c, d` | SLOTMAP |
| `.filter PIN …` | input filter enables |
| `.if/.else/.endif`, `.assert expr, "text"` | conditional assembly, assembly-time checks |
| `.deadline n [, label]` | after a guarded instruction G: the next guard on that path must be armed ≤ n clk after G fires, else assembly fails |
| `.assume armed m` | after G: G fires ≥ m clk after it is armed, a stated environment precondition that credits the prefetch; checked by ISS test T6 |

Command line: `jspe_asm.py [-D NAME=expr] [--mem n] file.s {file.s}` (`--mem` default 512; 128 for the flop fallback) assembles several files into one image (per-file labels; `-D` selects variants, engines, load addresses). Outputs: `.hex`, `.bin` (load image for the host, [HOST_INTERFACE.md](https://github.com/NotCleo/JS-PE/blob/main/docs/HOST_INTERFACE.md)), `.lst` (address, word, source, arming bound). The shipped build is the 512-word SRAM build (default `--mem 512`, D131); `--mem 128` targets the flop fallback.

## 8. Static arming bound

For every guarded instruction G and every path from it, the assembler computes the clocks from G firing to the next guard being armed (ISA.md 10, D054, D100). With G = largest gap between the engine's slots (4 default, 1 solo), K = chained-access step, j = memory accesses on the path and x = accesses still missing when G fires:

- x = 0: 1 + (G + 1) + (j − 1)·K (1 for j = 0); x ≥ 1: F + (x − 1 + j)·K with F = G + 1, or max(G, K₁) + 1 when G's successor is a `jmp` and G waited exactly G clk: the `jmp` then arrives in the firing clock and executes instead of being folded (K₁ = chained step from a slot that ends a largest gap; 1 clk more on maps 0x00, 0x24, 0x90). Default map: 4j + 2 and 4(x + j) + 1.
- Prefetch of G's successor is credited only if the program states `.assume armed m`; without it the wait is 0.
- `.deadline n` turns a path's bound into an error when it exceeds n. The paper programs give the bound itself as n, so an event spaced ≥ n + 1 clk after the previous one finds its guard armed.

The ISS checks the model: T5 measures every `.deadline` path; T6 sweeps every step of every program in slot maps 0xE4, 0x00, 0x44, 0x24 x 4 phases with event spacing down to 0, with 0 violations; the first step is swept on all 256 slot maps and checked in RTL lockstep on 0x00, 0x24, 0x90 (D297) ([sw/tests/test_timing.py](https://github.com/NotCleo/JS-PE/blob/main/sw/tests/test_timing.py), [sw/tests/test_bounds.py](https://github.com/NotCleo/JS-PE/blob/main/sw/tests/test_bounds.py), PROGRESS "Write-up findings").

## 9. Encoding summary

The bit-level table is ISA.md 11; the decode masks and values are the `instructions:` list of isa.yaml. One-page card generated from isa.yaml (every instruction by opcode, guards, registers, modes): [ISA_CARD](ISA_CARD.md), [PDF](ISA_CARD.pdf). Example program fragment (SPI controller bit loop, [docs/spec/programs/spi_ctrl.s](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/programs/spi_ctrl.s)): one `loop { head; tail }` pair toggles SCK and shifts MOSI/MISO for a whole word without a fetch.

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

- **Reaction: 3 to 4 clocks.** The output pad changes at the start of clock 4. The input may have changed at the end of clock 0 (3 clocks earlier) or at its start (4 clocks). That is 60 to 80 ns at 50 MHz, plus the pads.
- **No fetch in the reaction path.** The next instruction was armed in clock 3, one clock after the guard, because it was already prefetched.
- **The fetch waits for the slot, not for other engines.** Here the guard fired in slot 1 and the grant came in clock 5. Fired in slot 3, the grant comes in clock 3 (best case); fired in slot 0, in clock 6 (worst case).
- **An early edge is not lost.** If the pin falls before clock 11, `@fall` fires on time, and only the instruction after it arrives later. Section 8 gives the bound for that.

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
