# Branch-target prefetch mode `pfm` — spec (rtl-v2, 2026-12-08)

Purpose: take the pins out of the memory request path. Today a pin level can, in one clock, decide a guard, fire an instruction, redirect the fetcher, raise the engine's request, win or lose the arbiter and reach the SRAM address or the host leg (the slow-corner critical path, D425). With `pfm` = 1 every memory request of an engine is a function of registered state only, and a fire only selects between words that are already fetched. Default off: MODE = 0 is today's chip (D421).

## 1. Control
Host register 0x07 MODE: [0] `pfm` (reset 0). A write is accepted only while all engines are stopped and none has an injected instruction pending (as SLOTMAP); otherwise refused with the error notice.

## 2. Rules with `pfm` = 1 (ARCH 4.2 otherwise unchanged)
| # | Rule |
|---|---|
| 1 | `req`, `we`, `addr`, `wdata` of an engine depend on registered state only: no guard result, fire, condition cell, pin level, signal flag or watcher input of the current clock |
| 2 | BT buffer (16-bit word + valid + arrival tag): if the armed IR is a taken-capable jump with a static target (JP/JF pc-relative, `jmpa`, `call`; `ret` uses L), its target word is read into BT. `jmpa` and `call` carry no guard and fire in the clock they are armed, so their BT read is never granted in time: only guarded JP/JF and `ret` get a hit (formal mutant p12 equivalent for this reason; the `jmpa`/`call` decode term costs a few cells and is kept to avoid an RTL change). Priority: `ld`/`st` data > IR refill > PF > BT |
| 3 | Fire of a jump: taken with BT valid (or its word arriving in that clock) → IR ← BT, PC ← target, FP ← target + 1, armed in the next clock; a BT read granted in the fire clock is captured into IR in the next clock (armed f + 2). A BT hit is a redirect for `pfv`, `hrv` and reads in flight other than BT. Not taken → ordinary advance from PF. BT is invalidated by every advance and redirect |
| 4 | An access created by a fire (redirect without BT, `ld`/`st` data access, micro-loop redirect, IR refill, a `jmp` executing in IR) is requested from the next clock, also in a clock where a discarded word arrives. A read granted in the fire clock for a word the fire made useless is discarded on arrival |
| 5 | Watchers compare registered condition cells: `cc_q ← cc`, `wprev ← cc_q`, fire on `wen & cc_q & ~wprev`, one clock later than with `pfm` = 0; its vector read is requested in the watcher clock. One more instruction can fire (and complete, D046) before the watcher |
| 6 | Folding a `jmp` held in PF is unchanged (it depends on state only) |
The arbiter is unchanged. BT reads use only the engine's own slots, so an engine's grant times still depend on the counter and the slot map only; a slot used for BT is not free for the host leg (at most one extra read per armed jump).

## 3. Timing bound (ISA 10, D297 terms G, K, K1)
| Term | `pfm` = 0 | `pfm` = 1 |
|---|---|---|
| successor in PF | armed ≥ G | same |
| taken redirect target | never prefetched, x += 1, F = G + 1 | in BT if armed ≥ G + K (≥ G + 2K when the PF successor is a folded `jmp`), else x += 1 with F = G + 2 |
| `jmp` successor at wait exactly G (executes in IR) | F = max(G, K1) + 1 | F = max(G, K1) + 2 |
| each fire-created access | as now | + 1 clk |
| watcher reaction | as now | + 1 clk, one extra instruction |
Bound B1 as implemented (sw/jspe_asm.py fetch_cost / first_step with `pfm`, assembler `--pfm`): the D297 walk with the first missing access at G + 2, chained steps K and K1 recomputed with the request one clock later (slot_chain / slot_lead with d = 3: a later request can miss an own slot, so the penalty is slot-quantized, not + 1), and a BT hit (armed ≥ G + K, ≥ G + 2K behind a folded `jmp`) arming the target in the next clock, where a `jmp` executes in IR. Measured: sound on all 256 maps x 8 path shapes x waits 0–13 (sw/tests/test_bounds.py `*_pfm`), at most 1 clk pessimistic except where D297 itself is (jz). With `--pfm`, 92 of the 125 swept program configurations meet every `.deadline`; the other 33 exceed by 1 clk and run with `pfm` = 0. Engine lockstep with every scenario at pfm = 1 (JSPE_PFM=1 make unit B=jspe_engine): RTL = ISS every clock in all 12 tests; 13 scenario timing checks miss, all where B1 or the watcher's + 1 clk predicts it (deadlines of uart_tx, ws2812, manchester; SPI target setup at 11.25–25 ns and CS-high minimum; watcher cancel/repeat of a load or store, st6 6 MHz target): those programs keep `pfm` = 0. Evidence as D297: all 256 slot maps x path shapes x waits 0–13 x slot phase in the ISS with `pfm` = 1, then RTL lockstep on maps 0x00, 0x24, 0x90, 0xE4. Assembler `--pfm` checks `.deadline` against B1.

## 4. Timing sign-off
The default build is rated at 50 MHz (MODE = 0 keeps today's path). A second STA run with case analysis on the `pfm` flop (= 1) rates the `pfm` = 1 chip; expected ≈ 57 MHz (the next path, pin → fire → timer, has ≈ 3.4 ns slack at 20 ns). Both ratings are documented (D425).

## 5. Verification
ISS: `pfm` branch of the engine model (requests from start-of-clock state, BT, `cc_q`); all existing tests at `pfm` = 0 stay bit-identical. Formal: the seq proof suite at `pfm` = 0 and 1; new properties a_bt (BT valid and no write to the target since the fill → BT = memory at the target), a_sel (taken with BT valid → IR = BT next clock); a cone check (yosys, `pfm` tied 1: the fan-in cone of the engine's request, address and write data contains no pin level, signal flag, condition cell or guard). Equivalence with rtl-freeze at `pfm` = 0.

## 6. RTL mapping (jspe_seq, input `pfm` from jspe_link MODE)
New flops per engine: `btv`, `fl_bt` (the read in flight is a BT read), `ccq[1:0]`; the BT word is held in the existing HR register (D431), so a BT read needs `~hrv`. Synthesized +2.7k µm² per engine (jspe_seq 18 918 → 21 595).
| Item | `pfm` = 0 (unchanged) | `pfm` = 1 |
|---|---|---|
| watcher fire | `cc & ~wprev`, `wprev ← cc` | `ccq & ~wprev`, `wprev ← ccq`, `ccq ← cc` |
| request order | mem > redirect > fold > IR > PF | watcher > fold > mem (`mo_v`) > IR > PF > BT; no term from fire, guard, jump, loop, `cc`, pin |
| BT read | — | IR armed, a static-target jump (JP, JF, `jmpa`, `call`, `ret`), PF valid, `~btv`, `~hrv` (HR holds no loop word); address = the jump's target |
| read granted, word made useless by this clock (rule 4) | — | `fl_v` not set: fold read without fold; IR/PF read with a redirect; BT read with advance or redirect (except its own jump taken: then it is an IR read, armed f + 2) |
| fire of a taken jump with `btv` or BT arriving | redirect | IR ← HR (or the arriving word), `irv` = 1, PC ← target, FP ← target + 1 |
| BT arrival otherwise | — | HR ← word, `btv` = 1 if no advance, loop or redirect |
| `btv` cleared | — | redirect, advance, loop step, IR empty, EXEC |
