# Cleo: the prompts, in order

**375 prompts** typed into Claude Code for this project from 2026-11-14 to 2026-12-30, by day, with the time in IST (UTC+5:30). Source: the local session logs and the typing history. How the prompts were used: [AI usage](../../21_ai_usage.md).

| Month | Prompts |
| :--- | ---: |
| 2026-11 | 151 |
| 2026-12 | 224 |

## How Claude Code was set up for this project

| File | What it does |
| :--- | :--- |
| [CLAUDE.md](../../../CLAUDE.md) | Standing rules, read at the start of every session: limits of the chip, RTL rules, commands, reply length, commit steps |
| [PROGRESS.md](../../../PROGRESS.md) | Handoff ledger: what is done, what comes next, area numbers; updated after every subtask, so a new session can go on |
| A local handoff file, not in git | Notes for this computer: load rules, open runs, what is left |
| [.claude/settings.json](../../../.claude/settings.json) | Runs the hook below before every shell command |
| [.claude/hooks/no_pgrep_wait.sh](../../../.claude/hooks/no_pgrep_wait.sh) | Blocks wait loops that match their own process and never end |
| [.claude/agents/test-runner.md](../../../.claude/agents/test-runner.md) | Subagent on Claude Haiku: runs the make targets, returns pass and fail counts, keeps logs out of the main session |
| [.claude/agents/reviewer.md](../../../.claude/agents/reviewer.md) | Subagent with a fresh context, read only: looks for faults in RTL, programs and spec before a block counts as done |
| [.claude/commands/phase1-distill.md](../../../.claude/commands/phase1-distill.md) | Reads the task and the template, writes the requirements |
| [.claude/commands/phase2a-arch.md](../../../.claude/commands/phase2a-arch.md) | Draws up separate architecture candidates to choose from |
| [.claude/commands/phase2b-isa.md](../../../.claude/commands/phase2b-isa.md) | Writes the full spec, instruction set, first programs on paper and test plan of the chosen one |
| [.claude/commands/phase3-review.md](../../../.claude/commands/phase3-review.md) | Attacks the finished spec in a new session |
| [.claude/commands/phase4-iss.md](../../../.claude/commands/phase4-iss.md) | Builds the assembler and the simulator, runs the paper programs |
| [.claude/commands/phase5-skeleton.md](../../../.claude/commands/phase5-skeleton.md) | Takes a small design through the whole layout flow early |
| [.claude/commands/rtl-block.md](../../../.claude/commands/rtl-block.md) | Phase 6: one RTL block, tests first |
| [.claude/commands/protocol.md](../../../.claude/commands/protocol.md) | Phase 7: one protocol on the full chip, in lockstep with the simulator |
| [.claude/commands/phase8-signoff.md](../../../.claude/commands/phase8-signoff.md) | Formal proofs, gate-level simulation, timing |
| [.claude/commands/writeup.md](../../../.claude/commands/writeup.md) | Phase 9: the submission documents |
| [.claude/commands/checkpoint.md](../../../.claude/commands/checkpoint.md) | Saves the state in PROGRESS.md before a session ends |
| [.claude/commands/resume.md](../../../.claude/commands/resume.md) | Picks the work up from PROGRESS.md and git |
| [.claude/skills/numbered-flow-diagram](../../../.claude/skills/numbered-flow-diagram/SKILL.md) | How to draw the numbered diagrams of this repository with its own generator |

## About this list

**Notes on this list**

- Commands of the program itself, which send nothing to the model, are not listed (213: `/clear`, `/model`, `/effort`, shell lines with `!` and similar).
- Claude Code deletes its session logs after 30 days. 96 prompts, most of them before 2026-11-25, come from the typing history alone. It kept 8 long pastes only as a number of lines; their text here is from the planned prompt list in git, and each one says so.
- The text of 1 paste, shown as `[Pasted text #1 +15 lines]`.
- 19 more prompts are left out as a whole: the ones about work that was withdrawn from the repository (D557 in [decisions](../../18_decisions.md)), and others we chose not to publish. The numbers run on without a gap.
- Days without a prompt in this list: 2026-11-17, 2026-11-21, 2026-11-22, 2026-11-23, 2026-11-24, 2026-12-12, 2026-12-13.

**What was taken out before publishing, and why**

| Shown as | What it was | Times |
| :--- | :--- | ---: |
| `[redacted]` | Personal data: names, dates, e-mail addresses, phone numbers, keys | 12 |
| `[removed]` | Names, links and notes we chose not to publish | 1 |
| `[private file]`, `[private note removed]` | Names of private working notes and quotes from them | 150 |
| `[...]` | Names of working sessions | 150 |
| `[publishing rules]` | Clauses about what the public pages may say | 77 |
| `[pasted N lines of ...]` | Listings and tool output over 40 lines, with what they were | 1 |
| `~` | Home folder in a path | 3 |
| `<workdir>`, `<worktree>` | The folder of the project on our computer, and names of extra working copies in it | 89 |

The rest of each prompt is as typed, spelling included; only long lines are wrapped. After a project command stands the text of its file, as it was in git that day or in its first version. The same text sent twice within 2 minutes is one entry.

**Where each phase starts**

- [Phase 1: requirements](#phase-1-requirements), prompt 1
- [Phase 2a: architecture](#phase-2a-architecture), prompt 3
- [Phase 2b: full spec and ISA](#phase-2b-full-spec-and-isa), prompt 6
- [Phase 3: spec review, my decisions](#phase-3-adversarial-spec-review), prompt 11
- [Phase 4: assembler and simulator](#phase-4-assembler-and-golden-iss), prompt 13
- [Phase 5: walking skeleton through the GDS flow](#phase-5-walking-skeleton-through-the-tt-gds-flow), prompt 17
- [Phase 6: RTL blocks](#phase-6-rtl-blocks), prompt 22
- [Integration and timing closure](#integration-and-timing-closure), prompt 33
- [Phase 7: protocol bring-up](#phase-7-protocol-bring-up), prompt 40
- [Phase 8: formal verification](#phase-8-formal-verification), prompt 61
- [Phase 8: timing and area](#phase-8-timing-and-area), prompt 72
- [Phase 8: gate level and IR drop](#phase-8-gate-level-simulation-and-ir-drop), prompt 74
- [Cleanup and write-up](#cleanup-and-write-up), prompt 82

## 2026-11-14 (3 prompts)

<a id="phase-1-requirements"></a>

**1.** 20:03

```text
/phase1-distill
```

The command it runs, `.claude/commands/phase1-distill.md`:

```text
---
description: Phase 1 — read task, template, checklist; write REQUIREMENTS.md
---
Phase 1. Reading and distilling only — do NOT design anything.

Step A — read in this order:
1. [private file] (the competition brief).
2. The template: info.yaml, src/project.v, src/config.json, test/Makefile, test/test.py, .github/workflows/gds.yaml
   (skim). Note what the flow requires.
3. [private file] (my protocol/feature exploration list).

Step B — write docs/spec/REQUIREMENTS.md (≤1500 words), sections:
- Hard constraints: process, tiles/cell budget, pins with electrical capability per group, clock, host, reset/deselect
  behaviour, flow requirements (precheck, GL sim).
- Deliverables required by the brief.
- Judging criteria → what evidence we must produce for each.
- v1 MUST: UART (baud range, 5–9 bit, parity, stop bits), SPI controller modes 0–3 + SPI target, I2C controller
  100/400 kHz with ACK/NACK, repeated START, clock stretching; I2C target. Concrete numbers.
- SHOULD: concurrency (≥2 engines), monitor mode, error injection, one protocol not designed in.
- STRETCH (later): from the checklist, grouped by what HW primitive each needs.
- Out of scope v1.
- Operating roles (controller/target/TX/RX/monitor/pattern-gen): which primitive each needs.
- Open questions for me.
Commit.

Commit, update PROGRESS.md (Next: /phase2a-arch), stop.
```

**2.** 20:12

```text
Answers to REQUIREMENTS §9. Write them into REQUIREMENTS.md (replace §9 with "Resolved"), add DECISIONS.md lines,
commit.

1. Host link pins: max 4, prefer ≤3, only on ui_in/uo_out — all 8 uio stay free for protocols.
   Confirmed: the RP2350 is wired to every ASIC pin plus clk and rst_n, so host pins are lost to protocols.
   Phase 2a must compare at least a 2-pin UART-style link (TT convention ui_in[7]/uo_out[0]) against 3–4-pin SPI.
2. Host bandwidth: program load speed doesn't matter (≤1 KB). Runtime data must sustain UART 1 Mbaud full duplex
   (~200 KB/s) with no FIFO overrun. Target ≥1 MB/s, minimum 250 KB/s.
3. Memory: plan for the 1 KB SRAM macro. Phase 5 checks it passes the TT IHP flow.
   The architecture must also work with a flop-based fallback memory (≤256 B); state its cell cost.
4. UART full duplex: MUST (it also proves concurrency).
5. Pull-ups on a Pmod: allowed and documented (4.7k for I2C 400 kHz). RP2350 internal pull-ups are OK for 100 kHz
   demos.
6. After RTL freeze: the not-designed-in demos are WS2812 and Manchester TX/RX, with no RTL changes.
   Stretch showcase: CAN 2.0A (bit stuffing, arbitration), RP2350 as the other node.
7. Clock: timing must close at 50 MHz (CLOCK_PERIOD 20). 60 MHz is a stretch goal, only if slack allows.

Also add: the RP2350 is the default bus partner for all demos and tests on hardware (no external devices needed for
v1).
```

Text from the planned prompt list in git: the typing history kept only its number of lines, which is the same.

<a id="phase-2a-architecture"></a>

**3.** 20:16

```text
/phase2a-arch
```

The command it runs, `.claude/commands/phase2a-arch.md`:

```text
---
description: Phase 2a (Fable) — independent architecture candidates
---
Phase 2a. This is the most important thinking in the project. Think deeply; write files as you go so nothing is lost
if the session ends.

Read: CLAUDE.md, docs/spec/REQUIREMENTS.md, [private file] (skim for the range of protocols).
Do not model the design on RP2040 PIO or TI PRU/Sitara.

1. Write docs/history/ARCH_CANDIDATES.md with 2–3 genuinely different architectures. For each:
   - Execution model: number of engines/threads, instruction granularity (per-bit vs per-word/field), how timing is
     expressed (delays, wait-on-edge, timers).
   - Bit-plane facilities, if any: configurable shifters, line coding (NRZ/NRZI/Manchester), bit stuffing, CRC/LFSR,
     parity — configured by instructions, not hardwired per protocol.
   - Pin model: logical→physical mapping, OE/open-drain control, sharing/conflict rules between engines, sync + edge
     detect.
   - Host interface: pins used, protocol, bandwidth, runtime FIFO access, program load, status/IRQ.
   - Program/data memory: size, SRAM macro vs flops, width.
   - Cell estimate per block with stated assumptions; total vs budget.
   - Critical path and fmax argument at 50 and 60 MHz.
   - Walk-through of stress cases: I2C target with clock stretching + controller arbitration; SPI target at max SCLK
     (state the max); UART RX 16x oversampling + full duplex; CAN bit stuffing + arbitration + resync; USB LS NRZI +
     stuffing at 1.5 Mbit/s; 10 Mbit Manchester. State which are feasible.
   - Which operating roles (controller/target/TX/RX/monitor/pattern-gen) are pure software.
   - Top 3 risks.
2. Scoring table: generality (protocols not designed in), area, timing risk, verification effort, originality,
   write-up story.
3. Recommend one with reasons. Add DECISIONS.md lines. Commit.
4. Update PROGRESS.md (Next: user approves candidate, then /phase2b-isa). Stop and give me a ≤10-line summary of the
   recommendation and the decisions I must confirm.
```

## 2026-11-15 (7 prompts)

**4.** 01:22

```text
Read PROGRESS.md, docs/spec/REQUIREMENTS.md, docs/spec/ARCH_CANDIDATES.md and docs/DECISIONS.md first.

Approve Candidate B (REFLEX) with these changes — log in DECISIONS.md and update ARCH_CANDIDATES.md, then commit:

1. Memory arbitration: replace fixed priority with round-robin/TDM fetch + a 1-instruction prefetch buffer per engine.
   Guarantee a fixed, documented worst-case fetch latency per engine (state it in clocks), so the assembler bound is
   static and formally provable.
2. Events: every guard event (pin edge, timer tick, host data) is latched in a sticky per-engine flag, cleared when
   consumed.
   A delayed instruction must never lose an edge, only respond later. Add an overrun flag when a second event arrives
   before consume.
3. In 2b, evaluate a minimal shift-on-edge assist (shift one bit on a selected pin edge without an instruction fetch)
   to raise SPI target above 4 MHz.
   Adopt only if ≤500 cells and it stays protocol-agnostic; otherwise log why rejected.
4. Confirmed as proposed: 4 engines, 512×16 SRAM macro with 128×16 flop fallback, 3-pin host link (RX, TX, ready),
   the v1 exclusions listed, 16-bit vs 8-bit datapath to be settled in 2b with numbers.
Recompute the SPI target / UART RX / I2C target timing with the new arbitration and report the changed figures in ≤5
lines.
```

Text from the planned prompt list in git: the typing history kept only its number of lines, which is the same.

**5.** 01:52

```text
Both confirmed. Also add to D020's scope for 2b: evaluate a load-time "solo mode" bit that gives one active engine all
fetch slots (still deterministic per configuration); adopt only if cheap. Log it and commit. No other changes.
```

<a id="phase-2b-full-spec-and-isa"></a>

**6.** 01:54

```text
/phase2b-isa B
```

The command it runs, `.claude/commands/phase2b-isa.md`:

```text
---
description: Phase 2b (Fable) — full spec of the chosen architecture, ISA, pins, host interface, paper programs,
verification plan
---
Phase 2b. Approved candidate: $ARGUMENTS (if empty, use the recommendation in docs/history/ARCH_CANDIDATES.md).
Read: CLAUDE.md, REQUIREMENTS.md, docs/history/ARCH_CANDIDATES.md, DECISIONS.md. Write each file completely before
starting the next; commit after each.

1. docs/spec/ARCH.md — block diagram (text), every block's interface (ports, widths, handshake), cycle-level timing of
   the pipeline/sequencer, reset and reload behaviour, engine arbitration, memory map, area budget table per block
   (sum ≤70% of tile budget).
2. docs/spec/ISA.md — instruction formats, full encoding table, and for every instruction: syntax, encoding, semantics
   in pseudo-RTL, cycle count, effects on pins/flags/FIFOs/timers, illegal/undefined cases. Assembler syntax and
   directives.
   docs/spec/isa.yaml — the same encodings, machine-readable (assembler, ISS and RTL header are generated from it).
3. docs/spec/PINS.md — fixed host pins; per-demo pin maps for UART/SPI/I2C (controller and target); Pmod parts
   (pull-ups, level shift) needed.
4. docs/spec/HOSTIF.md — host link framing, commands, register map, load/run/stop/status, FIFO access, max bandwidth,
   error handling.
5. docs/spec/programs/*.s — paper programs: uart_tx, uart_rx, spi_ctrl (modes 0–3), spi_tgt, i2c_ctrl (ACK/NACK,
   repeated START, stretching), i2c_tgt, and two protocols NOT designed in (e.g. ws2812, manchester or 1-wire). Header
   line per program: instruction count, cycles/bit, max rate at 50 MHz, engines used.
   If any program needs hacks or exceeds the memory budget, fix the ISA first (log in DECISIONS.md), then continue.
6. docs/spec/VERIF_PLAN.md — levels (ISS pytest, block cocotb, system lockstep RTL-vs-ISS, formal properties list per
   block, gate-level sim, STA), test list per protocol incl. error cases, done criteria.
Update PROGRESS.md (Next: /phase3-review in a fresh session). Stop with a ≤10-line summary.
```

**7.** 02:20

```text
continue
```

**8.** 11:22

```text
Continue phase 2b for Candidate B. Read PROGRESS.md, git log --oneline -10, .claude/commands/phase2b-isa.md, ARCH.md,
ISA.md, isa.yaml, and docs/spec/programs/.
The last commit is a WIP: the session stopped mid-edit.
1. First check ISA.md and isa.yaml agree with each other and with ARCH.md; finish or fix any half-done edit. Commit.
2. Check each existing program in programs/ is complete and has its header line (instr count, cycles/bit, max rate at
   50 MHz, engines). Finish any partial one. Commit.
3. Write the remaining programs from the command's list, then VERIF_PLAN.md, committing after each file and updating
   PROGRESS.md.
Do not redo finished files. Final reply ≤10 lines.
```

**9.** 12:38

```text
Yes: specify UART timing as mean baud error ≤ ±1 % over a frame, plus max per-bit deviation ≤ 1 clk, plus stop-bit
sample point drift within ±(BIT/2 − 2 clk). Update VERIF_PLAN.md, log it, commit. Then update PROGRESS.md and stop.
```

**10.** 18:41

```text
First: if VERIF_PLAN.md does not yet specify UART timing as mean baud error ≤ ±1 % over a frame, max per-bit deviation
≤ 1 clk, and stop-bit sample drift within ±(BIT/2 − 2 clk), add it, log in DECISIONS.md, commit.

Then run the procedure in .claude/commands/phase3-review.md. In addition, check these specifically:
1. i2c_ctrl.s has no arbitration-lost check: after shin, SDA released high but read low means another controller won.
   Add a jmis-based exit + event if it costs ≤2 words, or justify the omission against REQUIREMENTS.
2. i2c_ctrl.s changes SDA 2–3 clk after driving SCL low. Legal (tHD;DAT ≥ 0), but with a slow SCL fall time this is a
   robustness risk. Decide whether a configurable SDA hold (~300 ns) is warranted.
3. Area: 4 engines × (R0–R2, S, P, C, T, L) plus per-engine ALU and shifter. Recheck the ARCH.md budget per engine
   against the 8x4 tile limit with the flop-fallback memory.
4. 71 instructions: list any that no paper program uses and that no plausible not-designed-in protocol needs; propose
   removals that simplify the decoder without losing generality.
5. Nothing has been executed yet. List the 5 claims most likely to be wrong in simulation (timing bounds, .deadline
   paths, auto-transfer at wend, watcher abort mid-memory-access, TDM slot phase) so Phase 4 tests them first.
Commit after each spec change, and update PROGRESS.md before stopping. Final reply ≤15 lines.
```

Text from the planned prompt list in git: the typing history kept only its number of lines, which is the same.

## 2026-11-16 (18 prompts)

<a id="phase-3-adversarial-spec-review"></a>

**11.** 00:00

```text
Decisions (REVIEW.md 7):
1. Area: restate the limit as cell area. SRAM macro is the primary path. If Phase 5 numbers exceed budget, apply in
   this order: (a) ISA trims, (b) flop fallback only if the macro fails precheck, (c) 3 engines as last resort. Log
   the order.
2. I2C target SDA hold: add it, default on (+3 words).
3. THIGH stays 32: the @c0 wait already absorbs slow SCL rise. Document THIGH=40 as an option for slow buses.
4. Remove stgl, wcfg SIG, sbc, not, swap. Keep adc, halt, rcfg SIG. Freed encodings → trap. Update ISA.md, isa.yaml,
   ARCH.md, affected programs, budgets.
5. THD = 12 stays default.
Apply to spec, log in DECISIONS.md, commit each change, update PROGRESS.md (Next: /phase4-iss). Final reply ≤8 lines.
```

**12.** 00:09

```text
Yes: update that CLAUDE.md line to "Area: placed cell area + macro ≤ 60 % of die (D051); measure with make area, track
in the PROGRESS.md ledger." Commit, then stop.
```

<a id="phase-4-assembler-and-golden-iss"></a>

**13.** 00:10

```text
Run the procedure in .claude/commands/phase4-iss.md.
Before the general tests, write the "test first" cases from docs/spec/REVIEW.md: all nine .deadline paths with zero
slack (run every program in all 4 TDM slot phases), auto-transfer at wend including apull, a watcher firing during
ld/st, and pad-referred timing numbers. Report each as pass/fail with the measured value.
Commit per file, update PROGRESS.md. Final reply ≤12 lines.
```

**14.** 11:53

```text
Resume phase 4 (.claude/commands/phase4-iss.md). The last session hit the usage limit mid-work; PROGRESS.md may be
stale.
First: git log --oneline -10, list sw/ and sw/tests/, run make swtest via the test-runner subagent. Then state in ≤5
lines what is done and what remains.
Then continue: finish the remaining parts, with the REVIEW.md "test first" cases before general tests. Commit after
each file and update PROGRESS.md after each commit.
Final reply ≤12 lines with pass/fail and measured values for the test-first cases.
```

**15.** 12:20

```text
Decisions:
1. Approve the slot-gap bound fix: update ISA.md 10 and the assembler. Add a test asserting assembler bound ≥
   ISS-measured arming time for every .deadline path on all 4 slot maps × 16 phases.
2. spi_tgt: take the 2-word fix (timer one-shot forcing one waiting clock). A spacing rule is unacceptable because
   shared SPI buses toggle SCK while our CS is high. Also add a general rule to ISA.md: how a program discards stale
   latched edges before a new wait, with this as the idiom. Check the other programs for the same hazard.
3. i2c_ctrl.s header: state the measured 0.89 MHz with 120 ns rise instead of 1 MHz.
4. U9: add .equ options to the UART programs for inverted lines (SHCFG inv), MSB-first (lsb=0) and low baud via the
   timer prescaler; test 300 baud. H3: close it or state in ≤2 lines why it needs a decision.
Log in DECISIONS.md, commit each, run make swtest via test-runner. Phase 4 is done when all tests pass with 0
failures. Update PROGRESS.md (Next: /phase5-skeleton). Final reply ≤8 lines.
```

**16.** 12:52

```text
Two small fixes, then stop:
1. VERIF_PLAN.md: replace the 3 Mbaud drift estimate 3.8 with the measured 4.55 clk (limit 6.33).
2. Mark the 300-baud tests (and any test >20 s) with @pytest.mark.slow. Make `make swtest` skip them (-m "not slow")
   and add `make swtest-all` that runs everything. Update CLAUDE.md commands line.
Commit each, update PROGRESS.md. Reply ≤3 lines.
```

<a id="phase-5-walking-skeleton-through-the-tt-gds-flow"></a>

**17.** 14:16

```text
/phase5-skeleton
Notes: info.yaml still has the template (top_module tt_um_example, source_files project.v) — the last GDS run built
the example adder, not ours. Replace it: top module tt_um_notcleo_jspe, 8x4 tiles, our source files, clock_hz
50000000, pinout names from PINS.md; update test/tb.v and test/Makefile to match. Use the 512x16 SRAM macro path per
D051; find how the TT IHP template expects macros (config.json, info.yaml, macro placement) and log it. Make sure the
host-link registers and memory read path drive real outputs so synthesis can't prune them. Keep the stub engine
trivial — this phase only proves the flow.
Write files as you go, commit after each. When local make test/lint/area pass, stop and tell me to push. Reply ≤10
lines.
```

The command it runs, `.claude/commands/phase5-skeleton.md`:

```text
---
description: Phase 5 — walking skeleton through the TT GDS flow (top + host link + memory + trivial engine)
---
Phase 5. Goal: flush out flow/macro/IO problems early, not features.
1. info.yaml: title, author, description, language Verilog, clock_hz, tiles, top_module, source_files, pinout names
   from PINS.md.
2. src/: top module with pin sync, host link per HOSTIF.md (load + readback only), program memory (SRAM macro if
   ARCH.md says so — find how the TT IHP flow expects macros to be instantiated/configured and record it in
   DECISIONS.md; provide a behavioural model for simulation), and a stub engine that copies one input pin to one
   output pin.
3. test/test.py: load a program over the host link model, read it back, check the stub path.
4. `make lint`, `make test`, `make area` locally. Then tell me to push so the GitHub GDS action runs; I'll paste back
   the summary (cells, utilisation, worst slack, precheck result).
Done = local tests pass and I confirm GDS + precheck green. Record numbers in PROGRESS.md. Commit. Stop.
```

**18.** 15:35

```text
Pushed. Watch run 3 (if gh can't access the run, tell me and I'll paste the results).
Macro rule: run 3 is the last attempt on the SRAM macro. If it fails on anything (LVS, DRC, precheck, timing), switch
to the flop-fallback memory per D051 contingency (b), log it, rerun locally, commit, and tell me to push.
Area: correct the limit using the core/placeable area reported by the GDS run (not nominal 1.225 mm²). Update ARCH 11
and D051, log it.
IR drop: add a Phase 8 task to VERIF_PLAN.md: estimate IR drop manually (stripe resistance × peak current from the
power report) since the flow check is disabled, and state this limitation in the write-up.
When green: record cells (incl. flip-flop count), utilisation, worst setup/hold slack, LVS, DRC and precheck in
PROGRESS.md (area ledger). Note how much Metal4 the 32 extra stripes block, as a routing risk for the full design.
Commit, push. Reply ≤8 lines.
```

**19.** 15:58

```text
Pushed. Watch run 4 and fill in the PROGRESS ledger when green.
Also log a deferred task in PROGRESS.md and VERIF_PLAN Phase 8: "SRAM macro retry (one attempt, after all protocols
pass on the flop build): fix the LVS supply-name mismatch (VDD!/VSS!/VDDARRAY! vs netlist names) via netgen equates or
the macro's powered netlist, starting from commit 6896dd8. Adopt only if gds + LVS + precheck + gl_test are all green;
otherwise stay on flops." Note the program-memory limit (128 words shared by 4 engines) in REQUIREMENTS as a known
constraint, and list which program combinations fit concurrently. Commit, push. Reply ≤6 lines.
```

**20.** 19:20

```text
Log for Phase 8 in PROGRESS.md and VERIF_PLAN §9: run 4 inserted 2417 dlygate4sd3 hold-delay cells (more than the 2275
flip-flops); they likely explain part of the 1.42× placed/synth ratio. Investigate cause (flop-memory read path, clock
skew, PL/GRT hold slack margins) and estimate area recoverable. No changes now. Commit, push. Reply 1 line.
```

**21.** 19:35

```text
Edit .github/workflows/gds.yaml (and test.yaml/docs.yaml if they also run on every push):
1. Run gds only when src/**, info.yaml, test/** or the workflow file change (on.push.paths), and keep
   workflow_dispatch so I can trigger it manually.
2. Add concurrency: group gds-${{ github.ref }}, cancel-in-progress: true, so a newer push cancels an older run.
Don't change any job steps. Commit, push. Reply 2 lines.
```

<a id="phase-6-rtl-blocks"></a>

**22.** 19:56

```text
/rtl-block jspe_engine
Scope: sequencer, TDM fetch + prefetch, guard evaluation, latched event flags + OVR, watchers, loop control — per
ARCH.md 4–6 and ISA.md. Must match sw/jspe_iss.py cycle-exact; reuse its test vectors. Memory is the 128x16 flop build
by default (JSPE_MEM_SRAM selects the macro); keep the memory interface identical for both.
Area is tight (D064: ~69k µm² margin): report synthesized area vs its ARCH 11 budget before committing.
Write files as you go, commit every ~20 min. Final reply ≤10 lines.
```

The command it runs, `.claude/commands/rtl-block.md`:

```text
---
description: Phase 6 — implement one RTL block test-first against the spec
argument-hint: <module name, e.g. jspe_shifter>
---
Implement block: $ARGUMENTS
Read: the ARCH.md section for this block, the relevant ISA.md parts, src/jspe_isa.vh, VERIF_PLAN.md entries for it,
PROGRESS.md area ledger. Read existing neighbour modules' port lists only.

1. Plan (≤15 lines): ports, internal state, corner cases from VERIF_PLAN, est. cells. Wait for my OK if I'm in plan
   mode.
2. Tests first: test/unit/$ARGUMENTS/test_$ARGUMENTS.py (cocotb 2.x). Cover normal ops, every corner case listed,
   reset mid-operation, back-to-back. Use a reference model from sw/ where one exists.
3. RTL src/$ARGUMENTS.v per CLAUDE.md rules. Add to info.yaml + test/Makefile.
4. `make lint` clean → test-runner `make unit B=$ARGUMENTS` → `make area B=$ARGUMENTS`.
5. If over budget: say so with the cause; don't silently redesign.
Done = tests pass, lint clean, area recorded in PROGRESS.md ledger, committed. Don't touch the spec; if it's wrong,
stop and report.
```

**23.** 20:51

```text
Limit is reset. Continue: first git status + commit any uncommitted engine work. Then rerun the reviewer subagent on
src/jspe_engine.v against ARCH.md 4–6 / ISA.md, fix high and medium findings, rerun make unit B=jspe_engine and the
ISS lockstep tests via test-runner, report area vs ARCH 11 budget, commit, update PROGRESS.md. Final reply ≤10 lines.
```

**24.** 22:02

```text
Answers: 1) Yes, correct ARCH 4.2 to match RTL/ISS (jmp behind ld executes); confirm the assembler bound model uses
the same rule. 2) Yes, add the gnt→st_done row to ARCH 12. 3) Yes, re-split ARCH 11 engine caps as measured, total ×4
≤ 214k; log the ALU/shifter 8:1 operand-mux structure as a Phase 8 area lever.
Log as D070, commit, push. Reply 2 lines.
```

**25.** 22:24

```text
/rtl-block jspe_arb
Area is tight: report synthesized area vs ARCH 11 budget. Run . .venv/bin/activate before make. Commit, update
PROGRESS.md. Final reply ≤8 lines.
```

The command it runs, `.claude/commands/rtl-block.md`:

```text
---
description: Phase 6 — implement one RTL block test-first against the spec
argument-hint: <module name, e.g. jspe_shifter>
---
Implement block: $ARGUMENTS
Read: the ARCH.md section for this block, the relevant ISA.md parts, src/jspe_isa.vh, VERIF_PLAN.md entries for it,
PROGRESS.md area ledger. Read existing neighbour modules' port lists only.

1. Plan (≤15 lines): ports, internal state, corner cases from VERIF_PLAN, est. cells. Wait for my OK if I'm in plan
   mode.
2. Tests first: test/unit/$ARGUMENTS/test_$ARGUMENTS.py (cocotb 2.x). Cover normal ops, every corner case listed,
   reset mid-operation, back-to-back. Use a reference model from sw/ where one exists.
3. RTL src/$ARGUMENTS.v per CLAUDE.md rules. Add to info.yaml + test/Makefile.
4. `make lint` clean → test-runner `make unit B=$ARGUMENTS` → `make area B=$ARGUMENTS`.
5. If over budget: say so with the cause; don't silently redesign.
Done = tests pass, lint clean, area recorded in PROGRESS.md ledger, committed. Don't touch the spec; if it's wrong,
stop and report.
```

**26.** 22:31

```text
/rtl-block jspe_fifo
```

The command it runs, `.claude/commands/rtl-block.md`:

```text
---
description: Phase 6 — implement one RTL block test-first against the spec
argument-hint: <module name, e.g. jspe_shifter>
---
Implement block: $ARGUMENTS
Read: the ARCH.md section for this block, the relevant ISA.md parts, src/jspe_isa.vh, VERIF_PLAN.md entries for it,
PROGRESS.md area ledger. Read existing neighbour modules' port lists only.

1. Plan (≤15 lines): ports, internal state, corner cases from VERIF_PLAN, est. cells. Wait for my OK if I'm in plan
   mode.
2. Tests first: test/unit/$ARGUMENTS/test_$ARGUMENTS.py (cocotb 2.x). Cover normal ops, every corner case listed,
   reset mid-operation, back-to-back. Use a reference model from sw/ where one exists.
3. RTL src/$ARGUMENTS.v per CLAUDE.md rules. Add to info.yaml + test/Makefile.
4. `make lint` clean → test-runner `make unit B=$ARGUMENTS` → `make area B=$ARGUMENTS`.
5. If over budget: say so with the cause; don't silently redesign.
Done = tests pass, lint clean, area recorded in PROGRESS.md ledger, committed. Don't touch the spec; if it's wrong,
stop and report.
```

**27.** 22:37

```text
/rtl-block jspe_sig
```

The command it runs, `.claude/commands/rtl-block.md`:

```text
---
description: Phase 6 — implement one RTL block test-first against the spec
argument-hint: <module name, e.g. jspe_shifter>
---
Implement block: $ARGUMENTS
Read: the ARCH.md section for this block, the relevant ISA.md parts, src/jspe_isa.vh, VERIF_PLAN.md entries for it,
PROGRESS.md area ledger. Read existing neighbour modules' port lists only.

1. Plan (≤15 lines): ports, internal state, corner cases from VERIF_PLAN, est. cells. Wait for my OK if I'm in plan
   mode.
2. Tests first: test/unit/$ARGUMENTS/test_$ARGUMENTS.py (cocotb 2.x). Cover normal ops, every corner case listed,
   reset mid-operation, back-to-back. Use a reference model from sw/ where one exists.
3. RTL src/$ARGUMENTS.v per CLAUDE.md rules. Add to info.yaml + test/Makefile.
4. `make lint` clean → test-runner `make unit B=$ARGUMENTS` → `make area B=$ARGUMENTS`.
5. If over budget: say so with the cause; don't silently redesign.
Done = tests pass, lint clean, area recorded in PROGRESS.md ledger, committed. Don't touch the spec; if it's wrong,
stop and report.
```

**28.** 22:40

```text
/rtl-block jspe_lfsr
```

The command it runs, `.claude/commands/rtl-block.md`:

```text
---
description: Phase 6 — implement one RTL block test-first against the spec
argument-hint: <module name, e.g. jspe_shifter>
---
Implement block: $ARGUMENTS
Read: the ARCH.md section for this block, the relevant ISA.md parts, src/jspe_isa.vh, VERIF_PLAN.md entries for it,
PROGRESS.md area ledger. Read existing neighbour modules' port lists only.

1. Plan (≤15 lines): ports, internal state, corner cases from VERIF_PLAN, est. cells. Wait for my OK if I'm in plan
   mode.
2. Tests first: test/unit/$ARGUMENTS/test_$ARGUMENTS.py (cocotb 2.x). Cover normal ops, every corner case listed,
   reset mid-operation, back-to-back. Use a reference model from sw/ where one exists.
3. RTL src/$ARGUMENTS.v per CLAUDE.md rules. Add to info.yaml + test/Makefile.
4. `make lint` clean → test-runner `make unit B=$ARGUMENTS` → `make area B=$ARGUMENTS`.
5. If over budget: say so with the cause; don't silently redesign.
Done = tests pass, lint clean, area recorded in PROGRESS.md ledger, committed. Don't touch the spec; if it's wrong,
stop and report.
```

## 2026-11-18 (16 prompts)

**29.** 02:02

```text
/resume
Check which of jspe_arb, jspe_fifo, jspe_sig, jspe_lfsr are done (git log, PROGRESS.md, make unit B=<each> via
test-runner). Finish any incomplete one per .claude/commands/rtl-block.md with area vs ARCH 11 budget. Commit each,
push, update PROGRESS.md. Reply ≤8 lines.
```

The command it runs, `.claude/commands/resume.md`:

```text
---
description: Resume after /clear, a new session, or a usage-limit break
---
Read PROGRESS.md and `git log --oneline -10`. Run `git status`; if there are uncommitted changes, summarize them in ≤5
lines and ask whether to keep them.
Run the relevant tests via the test-runner subagent. Then state in ≤5 lines: phase, last done, next step, blockers.
Then continue with "Next" unless it needs my decision.
```

**30.** 02:07

```text
FIFO: no — keep rdata registered per ARCH 2.4/P5. Log the alternative coding (−2.1k µm²) as a Phase 8 area lever.
Commit, push.
Then continue: /rtl-block jspe_pins, then /rtl-block jspe_link (the real host link replacing the Phase 5 skeleton),
each per .claude/commands/rtl-block.md with area vs ARCH 11 budget. Commit and push each, update PROGRESS.md. Stop
after jspe_link. Reply ≤8 lines.
```

**31.** 02:57

```text
Link area: apply the three counter/register merges (target ~23.4k), then raise the jspe_link cap to the measured value
(≤24k µm², ≤1.4K cells) in ARCH 11 and D016; log as D079. Rerun jspe_link unit tests, top test and engine lockstep via
test-runner.
Also retry the ARCH 2.5 H_TX/H_RDY wording edit so the spec matches the RTL/ISS (two flops to the pad); I'll approve
the permission prompt.
Commit, push, update PROGRESS.md (Next: top-level integration). Reply ≤5 lines.
```

**32.** 03:13

```text
Accept 1539 cells: area is the criterion. Update D016 to drop the cell-count cap (area cap only). Commit, push. Reply
1 line.
```

<a id="integration-and-timing-closure"></a>

**33.** 03:14

```text
Integrate jspe_engine ×4, jspe_arb, jspe_fifo, jspe_sig, jspe_lfsr, jspe_pins and jspe_link into tt_um_notcleo_jspe
per ARCH.md (block diagram, pad mux, SLOTMAP). Replace the Phase 5 stub engine.
Tests: make test must load a real assembled program over the host link and run it (start with uart_tx.s looped to
uart_rx.s on another engine, compared against the ISS).
Re-sum ARCH 11 totals with measured block areas; make area for the full design vs the 60 % core limit. Lint, commit,
push so GDS runs. Final reply ≤10 lines with area and test results.
```

**34.** 10:36

```text
GDS run 44184771880 failed at step 68-checker-setupviolations (everything up to LVS passed). The run artifacts are in
build/gds_run/runs/wokwi/.
Read only: error.log, 55-openroad-stapostpnr/summary.rpt, and for the failing corner(s) wns.max.rpt, tns.max.rpt and
the top 3 paths of max.rpt. Don't read .def/.odb/.spef/.gds.
Report in ≤8 lines: failing corner(s), WNS/TNS, the worst path (start → end, module chain, logic depth), and the
cause.
Then propose the minimal RTL fix (pipeline register / retime / split the mux), with its cycle impact on the ISS/ISA.
Don't apply it until I approve, unless it adds no cycle of latency and keeps ISS lockstep unchanged.

Also: H_RDY fix — approved. Keep H_RDY high (not ready) during the escape state; update ISS, jspe_link and HOSTIF §1,
add a test for the 4-clk/bit escaped-0x1B-into-one-free-entry case, remove the test's data-ordering workaround. Log as
a decision.
```

**35.** 10:43

```text
Apply the +1 clk fix: feed the jspe_pins owner mux from the engines' registered pin state (val/oe), not next-state.
Log as D081 with the reasoning (504 failing endpoints, WNS −1.17 ns slow corner, robustness over a marginal flow-side
fix).
Update in this order: ISS (pad_outputs from previous-clock val/oe) → RTL → ARCH 4.1/4.5/12 (reaction floor 3–4 clk +
pad, P3 new estimate) → ISA.md wherever pad timing is stated → every program header and .deadline/timing claim
(spi_tgt t+8, i2c_tgt SCL hold 3–4 clk, others) → VERIF_PLAN numbers.
Also fix the 17 max-slew violations flow-side (e.g. MAX_TRANSITION_CONSTRAINT / design-repair settings in
src/config.json), without touching the template's "do not change" section unless required; log it.
Re-run: make swtest-all, make unit for every block, make test, lint, via test-runner. All must pass. Check that every
REQUIREMENTS MUST still holds with the new latency (SPI target MHz, I2C 400 kHz, UART 1 Mbaud full duplex); list any
that changed.
Commit each step, push (including 4050e25), update PROGRESS.md. Reply ≤10 lines with the new ISS-measured limits.
```

Text from the planned prompt list in git: the typing history kept only its number of lines, which is the same.

**36.** 14:46

```text
GDS run 44246474825 is green: utilisation 52.545 %, 42044 cells (4387 dfrbpq, 12445 buf, 4247 dlygate, 4240 mux),
precheck all ✅, gl_test passed.
Use gh (gh run view / gh run download with only the needed files, not the whole artifact) to get slow/typ/fast setup
WNS, hold WNS and the max-slew/max-cap violation counts. If gh isn't authenticated, tell me and I'll paste them.
Record everything in the PROGRESS ledger. Add to the Phase 8 area list: 12445 buffers (~30 % of cells, likely from the
long-wire buffering in D082) and 4247 hold-delay cells — investigate both. Commit, push. Reply ≤5 lines.
```

**37.** 14:51

```text
Area is now the binding constraint (57.7 % placed, ~27.8k µm² left; placed/synth = 1.56×). Add to CLAUDE.md under hard
constraints:
"Area freeze: from Phase 7 on, RTL changes are bug fixes only. Every RTL commit reports synthesized area delta (make
area); any increase >2k µm² synthesized needs my approval first. Prefer program/ISS fixes over RTL."
Update ARCH 11 to use 1.56× as the placement factor. Commit, push. Reply 2 lines.
```

**38.** 14:52

```text
You did not write this RTL: review all of src/*.v against docs/spec (ARCH, ISA, HOSTIF, PINS). Focus: cross-block
integration (engine↔arb↔mem, link↔fifo↔engines, pins ownership/OE/open-drain, sig shared-flag resolution, reset and
host reload mid-run, STOP/EXEC races), X sources, and test gaps vs VERIF_PLAN.
Write findings to docs/spec/RTL_REVIEW.md as you go (ranked: severity, file:line, failure scenario, fix), commit it.
Fix high/medium findings with a regression test each, respecting the CLAUDE.md area freeze (report area delta per
fix). Run make test / make swtest / unit tests via test-runner. Commit each fix; batch the push to the end so only one
GDS run starts. List low findings and judgement calls for me. Update PROGRESS.md. Final reply ≤10 lines.
```

**39.** 16:05

```text
Decisions: J1–J4 — accept your recommendations; rule: current RTL+ISS behaviour defines these same-clock cases, the
spec text follows (no RTL change under the area freeze). J5 — yes, align the ISS reply handling with the RTL so
lockstep holds even when the host breaks the one-reply rule; add a test.
Approve spec edits F2 and F6–F11. Document both one-clock STOP races in HOSTIF as defined behaviour.
Log as decisions, commit each, push once at the end. Update PROGRESS.md (Next: /protocol uart). Reply ≤4 lines.
```

<a id="phase-7-protocol-bring-up"></a>

**40.** 16:42

```text
/protocol uart
Area freeze applies (CLAUDE.md): prefer program/ISS fixes over RTL. Batch pushes: push once at the end of this
protocol.
Also: in .github/workflows/gds.yaml, narrow on.push.paths to src/**, info.yaml and the workflow file (gl_test still
runs inside the gds workflow when RTL changes). Commit with the rest.
```

The command it runs, `.claude/commands/protocol.md`:

```text
---
description: Phase 7 — system-level bring-up of one protocol (RTL vs ISS lockstep + cocotb bus models)
argument-hint: uart | spi | i2c | <other>
---
Protocol bring-up: $ARGUMENTS
Read: VERIF_PLAN.md (this protocol), PINS.md, HOSTIF.md, docs/spec/programs/ for this protocol, test/test.py.

1. System tests in test/test_$ARGUMENTS.py (add to COCOTB_TEST_MODULES in test/Makefile): host loads the assembled
   program via the host-link model, then the DUT talks to a cocotb bus model (reuse sw/tests checkers where possible).
   Cover every role/config in VERIF_PLAN incl. error injection and timeouts.
2. Lockstep: run the same program on jspe_iss.py and compare per-cycle pin values; report the first divergence (cycle,
   pin, expected, got).
3. Fix RTL bugs. If the ISS is wrong, fix sw/ and say why. If the spec is wrong, stop and report.
4. Run the `reviewer` subagent on the touched RTL + programs; fix findings.
5. Add host/examples/$ARGUMENTS.py (MicroPython demo), minimal.
Done = all tests pass, lockstep clean, reviewer findings resolved, committed, PROGRESS.md updated.
```

**41.** 17:45

```text
Reload-while-streaming: yes, add the HOSTIF 8 rule. Also make host/jspe.py handle it automatically: when any engine is
running, read back in chunks of ≤5 words at B=16 (or use B=4 if the board supports it); C2 must pass using the default
loader. Add the C2 test.
Demo clock: host/examples must assemble programs with -D CLK_HZ matching the actual clock (48 MHz); add an assert that
the loader's clock and the image's CLK_HZ agree.
PINS.md GPIO map: verify the RP2350↔TT pin mapping against the TinyTapeout tt-micropython-firmware sources/docs (web),
correct PINS.md and the demo, cite the source.
Log decisions, commit, push once. Update PROGRESS.md (Next: /protocol spi). Reply ≤5 lines.
```

**42.** 18:18

```text
/protocol spi
Area freeze applies (CLAUDE.md): prefer program/ISS fixes over RTL. Batch pushes: push once at the end of this
protocol. Keep the default test run ≤5 min (full sweep behind an env flag, as for UART).
Cover: controller modes 0–3 × MSB/LSB × word sizes, SPI target modes 0–3 at the ISS-measured max SCLK, CS setup/hold,
back-to-back transfers, SCK activity while our CS is high (shared bus, D055), and controller+target on two engines
talking to each other.
```

The command it runs, `.claude/commands/protocol.md`:

```text
---
description: Phase 7 — system-level bring-up of one protocol (RTL vs ISS lockstep + cocotb bus models)
argument-hint: uart | spi | i2c | <other>
---
Protocol bring-up: $ARGUMENTS
Read: VERIF_PLAN.md (this protocol), PINS.md, HOSTIF.md, docs/spec/programs/ for this protocol, test/test.py.

1. System tests in test/test_$ARGUMENTS.py (add to COCOTB_TEST_MODULES in test/Makefile): host loads the assembled
   program via the host-link model, then the DUT talks to a cocotb bus model (reuse sw/tests checkers where possible).
   Cover every role/config in VERIF_PLAN incl. error injection and timeouts.
2. Lockstep: run the same program on jspe_iss.py and compare per-cycle pin values; report the first divergence (cycle,
   pin, expected, got).
3. Fix RTL bugs. If the ISS is wrong, fix sw/ and say why. If the spec is wrong, stop and report.
4. Run the `reviewer` subagent on the touched RTL + programs; fix findings.
5. Add host/examples/$ARGUMENTS.py (MicroPython demo), minimal.
Done = all tests pass, lockstep clean, reviewer findings resolved, committed, PROGRESS.md updated.
```

**43.** 23:43

```text
SC2: yes, reword VERIF_PLAN SC2 to the measured CS-hold range (11–16 clk + CSDLY), per D091.
ST2: accepted, but as an explicit limit: state a minimum CS-high (inactive) time for spi_tgt (≈25 clk + MISO setup) in
the spi_tgt.s header, PINS/REQUIREMENTS and ST2, and add a test at the boundary (min passes, min−1 shows the
documented late MISO). Log it.
Commit, push once. Reply ≤3 lines.
```

**44.** 23:49

```text
/protocol i2c
Area freeze applies (CLAUDE.md): prefer program/ISS fixes over RTL. Batch pushes: push once at the end of this
protocol. Keep the default test run ≤5 min (full sweep behind an env flag).
Cover: controller and target at 100 and 400 kHz, open-drain wired-AND bus model with pull-up rise time, ACK/NACK,
repeated START, clock stretching incl. the timeout watcher, SDA hold timing, and controller+target on two engines on
one bus. Test memory must be pre-filled with random words (as for SPI).
Before the final push, run the full make test once (UART + SPI + I2C) via test-runner.
```

The command it runs, `.claude/commands/protocol.md`:

```text
---
description: Phase 7 — system-level bring-up of one protocol (RTL vs ISS lockstep + cocotb bus models)
argument-hint: uart | spi | i2c | <other>
---
Protocol bring-up: $ARGUMENTS
Read: VERIF_PLAN.md (this protocol), PINS.md, HOSTIF.md, docs/spec/programs/ for this protocol, test/test.py.

1. System tests in test/test_$ARGUMENTS.py (add to COCOTB_TEST_MODULES in test/Makefile): host loads the assembled
   program via the host-link model, then the DUT talks to a cocotb bus model (reuse sw/tests checkers where possible).
   Cover every role/config in VERIF_PLAN incl. error injection and timeouts.
2. Lockstep: run the same program on jspe_iss.py and compare per-cycle pin values; report the first divergence (cycle,
   pin, expected, got).
3. Fix RTL bugs. If the ISS is wrong, fix sw/ and say why. If the spec is wrong, stop and report.
4. Run the `reviewer` subagent on the touched RTL + programs; fix findings.
5. Add host/examples/$ARGUMENTS.py (MicroPython demo), minimal.
Done = all tests pass, lockstep clean, reviewer findings resolved, committed, PROGRESS.md updated.
```

## 2026-11-19 (30 prompts)

**45.** 00:27

```text
Approve both spec fixes: (1) IT5 text → "TSU + 2..5 clk (≥ 440 ns with TSU 20)", IT5 asserts ≥ TSU+2; (2)
IC6/i2c_ctrl.s/D056 → 60 clk/bit (0.83 MHz), noting D081 as the cause. Log both, plus D094 for E1's uio[2:1] move.
ACK setup: don't rely on SCL rise time. In i2c_tgt.s, after placing ACK on SDA, keep SCL stretched until ACK has been
stable ≥ tSU;DAT + margin for the configured mode (≥ 300 ns at 100 kHz, ≥ 150 ns at 400 kHz) — program/.equ change
only, no RTL. Add a test asserting ACK-to-SCL-release ≥ that value with zero rise time, at both rates.
Then continue: reviewer, host demo, full make test via test-runner, commit, push once. Reply ≤8 lines.
```

**46.** 01:18

```text
Run JSPE_I2C_FULL=1 make test (I2C only) in the background via test-runner; report pass/fail when done. If it fails,
stop and report; don't fix yet.
```

**47.** 01:37

```text
Yes: update PROGRESS.md (I2C full sweep 11/11, 5.9 min), commit, push. Reply 1 line.
```

**48.** 01:39

```text
Bring up the not-designed-in programs (docs/spec/programs/ws2812.s, manchester.s) per .claude/commands/protocol.md
steps 1–4, using only the assembler and existing RTL — no RTL changes. If RTL changes would be needed, stop and list
them as a write-up finding.
WS2812: test bit timings (T0H/T1H/TL ±150 ns), reset ≥280 µs, ≥64 LEDs streamed from the host without underrun.
Manchester: TX+RX on two engines at ≥1 Mbit/s, the 0x55 preamble case, and an error case (missing transition).
Area freeze applies. Default test run ≤5 min. Pre-fill memory with random words. Full make test once via test-runner
before the single push.
```

**49.** 02:24

```text
Yes: create an annotated tag rtl-freeze-v1 on 42457db ("RTL used for all protocol bring-up; WS2812 and Manchester
added after with no RTL change") and push the tag. From now on, any src/ change must be listed against this tag in
PROGRESS.md.
Manchester: add an optional code-violation check to manchester.s (.equ CVCHK, default 1 if it fits ≤4 words; else
default 0) that ends the frame on a missing mid-bit transition; test it. Program change only.
Then do protocol step 5 for both: host/examples/ws2812.py and manchester.py, minimal. Commit, push once. Reply ≤5
lines.
```

**50.** 02:48

```text
The static bound under-estimating (6 vs measured 7) is a correctness bug in the guarantee, not a test issue. Fix the
assembler: where the "guard waited ≥ 4 clk" assumption cannot be shown from the program (e.g. a guard whose event can
arrive immediately), use the not-prefetched bound for that step, or require a .assume directive that states it. Revert
the ISS check to assert bound ≥ measured.
Then add a sweep test: for every program and every guarded instruction (not only .deadline paths), across all 4 slot
maps × phases and event spacings down to 0, assert assembler bound ≥ ISS-measured arming time. Log the decision,
update ISA.md 10. Commit, push once. Reply ≤5 lines.
```

**51.** 03:47

```text
spi_tgt timing: consolidate D093 and the new limits into one stated rule per PINS/REQUIREMENTS/ST2/spi_tgt.s header
(e.g. "min CS-high X clk, first SCK ≥ Y clk after CS falls; max SCLK Z"), so no reader has to combine three. Check
REQUIREMENTS MUSTs still hold. Commit, push. Reply 2 lines.
```

**52.** 10:25

```text
Write a new program docs/spec/programs/can.s for CAN 2.0A (11-bit ID) as a protocol NOT designed in: use only ISA.md
and the assembler; no RTL or ISS changes (rtl-freeze-v1). Open-drain-style bus on a uio pin (dominant = drive 0),
RP2350 or a second engine as the other node.
Features: SOF, 11-bit ID, RTR, DLC 0–8, data, CRC-15 via the shared LFSR, bit stuffing (stuff after 5 equal bits, both
TX and RX via ALT/run), stuff-error and CRC-error detection, ACK slot, EOF, and bitwise arbitration loss detection
with backoff (MIS). Bit rate 125–500 kbit/s with configurable sample point.
Tests (test/test_can.py, ≤5 min default): two nodes exchanging frames, arbitration between two transmitters with
different IDs, stuff-heavy IDs/data, injected stuff error and CRC error, missing ACK. Compare against a Python CAN
reference model; lockstep against the ISS. Run the assembler-bound ≥ ISS sweep on can.s too.
If something truly cannot be done without RTL, stop and document it as a write-up finding. Full make test once via
test-runner, commit, push once. Reply ≤10 lines with the measured bit rate and word count.
```

Text from the planned prompt list in git: the typing history kept only its number of lines, which is the same.

**53.** 12:03

```text
CAN 2.0A program (not designed in; no RTL/ISS changes, rtl-freeze-v1). Work in small steps, writing to disk and
committing after each; never design everything in one pass.

Step 1 (stop after it): write docs/spec/programs/can_design.md, ≤800 words: engine split (TX/RX on 1 or 2 engines),
bit timing + sample point via timer, stuffing via ALT/RUN, CRC-15 via shared LFSR, arbitration loss via MIS, ACK slot,
EOF, error handling, word budget vs 128-word memory, and anything that may need RTL (flag it, don't solve it). Commit.
Reply ≤6 lines.
```

**54.** 12:16

```text
Design approved. Document the three limits in can.s header and the write-up findings list (resync = hard re-time on
every recessive→dominant edge, i.e. SJW unlimited; ≤~700 kbit/s; fault confinement on host). Add a test later that
shows the glitch behaviour honestly.
Step 2: write can.s per can_design.md (RX path first, then TX + arbitration). Assemble it, run it on the ISS with a
minimal smoke test (one frame, one node TX → other RX). Commit. Reply ≤6 lines with word count.
```

**55.** 12:17

```text
Add to CLAUDE.md workflow rules: "Never reason through a large design in one response. For any task with design +
implementation, first write a short design note to a file and commit it, then implement in steps of ≤1 file or ≤1
feature per response." Commit. Reply 1 line.
```

**56.** 12:25

```text
Step 2b: TX path + arbitration per can_design.md. Assemble (default and --mem 128), report total words and whether
can.s + uart_tx + uart_rx still fit in 128. Commit. Reply ≤5 lines.
```

**57.** 12:33

```text
No cuts now: correctness first. Document "CAN uses 126/128 words; runs alone on the flop build" in can.s header and
REQUIREMENTS §1 combos, and note in PROGRESS that the SRAM retry (512 words) would allow CAN+UART concurrently.
Trimming options go in the write-up findings, not applied.
Step 2c: ISS smoke test — chip TX → Python CAN node RX, and Python TX → chip RX, one frame each at 500 kbit/s; also
chip TX → chip RX on two engines. Fix bugs in can.s only. Commit. Reply ≤5 lines.
```

**58.** 12:36

```text
Step 3: extend sw/tests/test_can.py with: arbitration between two transmitters with different IDs (incl. IDs differing
only in the last bit and in RTR), stuff-heavy IDs/data (runs of 5), injected stuff error and CRC error, missing ACK,
error flag behaviour, 125 and 500 kbit/s, ±1 % clock offset between nodes, and the glitch-behaviour test (document the
result honestly). Run the assembler-bound ≥ ISS sweep on can.s. Fix bugs in can.s only. Then run make swtest via
test-runner. Commit. Reply ≤6 lines.
```

**59.** 13:20

```text
Step 4: test/test_can.py (cocotb, lockstep vs ISS, ≤5 min default, random-filled memory), reviewer subagent, fix
findings in can.s only (it is at 128/128 words: any fix must trim elsewhere; list the trade-off), full make test via
test-runner, push once. Reply ≤10 lines with measured bit rate, word count, and write-up findings.
```

**60.** 15:32

```text
Yes: fix can_design.md §4 and §11 to 625 kbit/s. Also fix .claude/agents/test-runner.md: run make targets in the
foreground (or wait on the PID), never poll with pgrep -f on the command text (it matched itself and hung 1h25m).
Commit both, push. Reply 1 line.
```

<a id="phase-8-formal-verification"></a>

**61.** 15:33

```text
/phase8-signoff formal
Work per CLAUDE.md small-step rule: first write formal/PLAN.md (properties per block, ≤600 words) and commit, then one
block per response. Priorities: TDM fetch-latency bound, event latching/OVR, pin ownership + open-drain/OE safety,
FIFO invariants, host-link framing, no-X after reset. Report property → result → depth.
```

The command it runs, `.claude/commands/phase8-signoff.md`:

```text
---
description: Phase 8 — formal properties, gate-level sim, timing closure
argument-hint: formal | gls | timing
---
Sign-off task: $ARGUMENTS
- formal: formal/<block>.sby + properties for each block in VERIF_PLAN's formal list (FIFO invariants, host-link
  protocol, decoder legality, OE safety, no-X after reset, engine pin-ownership exclusivity). Use prove mode where
  possible; add cover statements for reachability. Report: property → result → depth.
- gls: run the template's gate-level test (GATES=yes) on the netlist from the GDS action; triage mismatches vs RTL.
- timing: from the GDS action reports I paste, list failing paths, propose minimal RTL fixes (register insertion,
  retiming), apply after my OK.
Keep output terse. Commit. Update PROGRESS.md.
```

**62.** 15:47

```text
Plan approved. Use prove (k-induction) wherever possible, falling back to bmc only with a stated depth and a reason;
add a cover for each property so vacuous passes are caught. Go: arb.
```

**63.** 15:59

```text
Next block: seq, split into sub-steps, one per response, committing each: (1) fetch latency ≤ G+1 + prefetch credit,
(2) event latching/OVR, (3) watchers + trap/halt, (4) decoder vs isa.yaml. If induction fails, add helper invariants
rather than falling back to bmc; if a property needs bmc, state the depth and why. Go: sub-step 1.
```

**64.** 16:23

```text
Good. Track the D107 assumptions as obligations: in the link step, prove the link cannot issue EXEC to a running
engine / with an injection pending, RUN/STEP while pending, or two pulse kinds per clock. If the link CAN
(host-dependent), say so: then it's a documented host rule (HOSTIF) and the write-up states the bound is conditional
on it — report before changing RTL.
Next sub-step: events/OVR.
```

**65.** 16:30

```text
Next sub-step: watchers + trap/halt.
```

**66.** 16:39

```text
Decision: (b). Reset FP to 1 (PC=0, FP=PC+1) in RTL, ISS and ARCH 9.1; it's a correctness bug, zero area. Log as a
decision and in PROGRESS's list of src/ changes since rtl-freeze-v1 (bug fix, unrelated to protocol bring-up). Add a
regression test (RUN straight after reset/RST with no EXEC runs word 0 exactly once) at ISS and cocotb level, and a
formal assertion in seq. Rerun make test + make swtest via test-runner and the seq formal suite. Commit; don't push
yet — batch the push with any other RTL fixes found during formal, so only one GDS run starts.
Then sub-step 4: decoder vs isa.yaml.
```

**67.** 17:10

```text
The test-runner keeps leaving `until grep … ; do sleep` waiter shells running after results are in (4 right now). Fix
.claude/agents/test-runner.md: run each make target in the foreground with a timeout (e.g. `timeout 1800 make …`),
read the summary from its own output, never start polling/until loops or background shells. Commit. Reply 1 line.
```

**68.** 17:11

```text
/resume
Continue /phase8-signoff formal from formal/PLAN.md, formal/RESULTS.md and PROGRESS.md: next block is pins + epins
(ownership, open-drain/OE safety, en=0 pads drive nothing). Keep the D107 link obligations in mind. RTL bug fixes: fix
+ regression test + log against rtl-freeze-v1, commit, don't push (batch at end of formal).
```

The command it runs, `.claude/commands/resume.md`:

```text
---
description: Resume after /clear, a new session, or a usage-limit break
---
Read PROGRESS.md and `git log --oneline -10`. Run `git status`; if there are uncommitted changes, summarize them in ≤5
lines and ask whether to keep them.
Run the relevant tests via the test-runner subagent. Then state in ≤5 lines: phase, last done, next step, blockers.
Then continue with "Next" unless it needs my decision.
```

**69.** 17:33

```text
Yes: move mut.py to scripts/mutate.py, add `make mutate B=<block>` (prints mutants tried / caught / survivors with
reason), and record each block's mutant files or generator settings so the counts in formal/RESULTS.md are
reproducible. Commit.
Then the link block: prove the D107 obligations (no EXEC to a running engine or with injection pending, no RUN/STEP
while pending, one pulse kind per clock) plus link framing, escape handling and H_RDY (D080). If an obligation depends
on the host, stop and report before changing RTL. Commit, don't push.
```

**70.** 17:55

```text
SLOTMAP: yes, change HOSTIF 5/9 and ARCH 2.2 to "accepted only while all engines are stopped and none has an injected
instruction pending"; log it. No RTL change.
Next block: top — from an arbitrary state, after reset all pad outputs and OEs take their reset values and stay safe
(no pad driven) until the host configures pads; no X on outputs after reset. Then timer, shift, sig, lfsr, one per
response. Commit each, don't push.
```

**71.** 18:08

```text
Next block.
```

<a id="phase-8-timing-and-area"></a>

**72.** 21:14

```text
/phase8-signoff timing
Context: GDS green with D109 (or paste failures). Placed area is 57.7 % of core (limit 60 %), 12445 buffers and 4247
hold-delay cells logged in PROGRESS as Phase 8 items.
Small steps, one per response: (1) diagnose buffer and hold-cell causes from the latest run artifacts (fetch only
needed reports via gh) and propose ranked fixes with estimated µm² saved and timing risk; stop for my approval. Don't
change RTL without approval (area freeze, rtl-freeze-v1 log).
```

The command it runs, `.claude/commands/phase8-signoff.md`:

```text
---
description: Phase 8 — formal properties, gate-level sim, timing closure
argument-hint: formal | gls | timing
---
Sign-off task: $ARGUMENTS
- formal: formal/<block>.sby + properties for each block in VERIF_PLAN's formal list (FIFO invariants, host-link
  protocol, decoder legality, OE safety, no-X after reset, engine pin-ownership exclusivity). Use prove mode where
  possible; add cover statements for reachability. Report: property → result → depth.
- gls: run the template's gate-level test (GATES=yes) on the netlist from the GDS action; triage mismatches vs RTL.
- timing: from the GDS action reports I paste, list failing paths, propose minimal RTL fixes (register insertion,
  retiming), apply after my OK.
Keep output terse. Commit. Update PROGRESS.md.
```

**73.** 21:40

```text
Approve T2 (SYNTH_STRATEGY AREA 0) + T3 (MAX_FANOUT 16). Reject T1: hold margin stays (unmeasured silicon, no OCV
derate; hold failures are unrecoverable post-silicon, setup isn't). Reject T4.
Rule for the run: if slow-corner setup goes negative, drop T2 and keep T3 — don't touch clock or hold margins. Log as
a decision.
Also fix the failing docs workflow ("Build docs") — likely docs/info.md format; check the TT docs template rules.
Commit both, push once. When the GDS run finishes, report placed area %, cells by category, setup/hold WNS per corner,
slew/cap counts, precheck, gl_test. Reply ≤8 lines now.
```

<a id="phase-8-gate-level-simulation-and-ir-drop"></a>

**74.** 22:28

```text
/phase8-signoff gls
Plan only, read-only (another session is waiting on a GDS run; don't commit or push): which existing cocotb tests
(uart/spi/i2c/ws2812/manchester/can, random system test) can run gate-level (GATES=yes) on the latest green GDS
netlist, runtime estimate each, and how to fetch only the netlist via gh. Reply ≤8 lines.
```

The command it runs, `.claude/commands/phase8-signoff.md`:

```text
---
description: Phase 8 — formal properties, gate-level sim, timing closure
argument-hint: formal | gls | timing
---
Sign-off task: $ARGUMENTS
- formal: formal/<block>.sby + properties for each block in VERIF_PLAN's formal list (FIFO invariants, host-link
  protocol, decoder legality, OE safety, no-X after reset, engine pin-ownership exclusivity). Use prove mode where
  possible; add cover statements for reachability. Report: property → result → depth.
- gls: run the template's gate-level test (GATES=yes) on the netlist from the GDS action; triage mismatches vs RTL.
- timing: from the GDS action reports I paste, list failing paths, propose minimal RTL fixes (register insertion,
  retiming), apply after my OK.
Keep output terse. Commit. Update PROGRESS.md.
```

## 2026-11-20 (16 prompts)

**75.** 01:07

```text
Stop the artifact download — not needed. Get the slow-corner setup WNS/TNS for run 44563418098 from the job text log
(gh run view --log-failed, grep the STA summary), or, if needed, fetch only that report via HTTP range requests as
before. Then log D120 with the number, commit and push the fallback (fanout 16 only) to start run 7. Reply ≤4 lines.
```

**76.** 01:07

```text
Add to CLAUDE.md: "Never download full GDS artifacts (300+ MB). Use gh run view --log/--log-failed, or HTTP range
requests for single files." Commit with the push above.
```

**77.** 01:15

```text
Yes, merge the two D120 lines into one (keep your numbers), commit, don't push (src unchanged, no new GDS).
Rule for run 7: if it fails setup, revert MAX_FANOUT_CONSTRAINT to the run-5 value (back to the known-green config),
log D121, push, and accept 57.7 % area. Report run 7 when done: placed area %, cells by category, setup/hold WNS per
corner, slew/cap, precheck, gl_test. Reply 2 lines now.
```

**78.** 12:12

```text
/phase8-signoff gls
Step 1: install the IHP ihp-sg13cmos5l PDK locally with ciel at the version ttihp27a uses (no sudo; under ~/.ciel).
Get the netlist of green run 44625407065 without downloading the full artifact (tt_submission artifact ~20 MB is OK;
never the 300+ MB one). Place it as test/gate_level_netlist.v (gitignored). Run one GL test (test_load_readback) to
prove the setup. Add make gl-local T=... . Commit tooling only, don't push. Reply ≤5 lines.
```

The command it runs, `.claude/commands/phase8-signoff.md`:

```text
---
description: Phase 8 — formal properties, gate-level sim, timing closure
argument-hint: formal | gls | timing
---
Sign-off task: $ARGUMENTS
- formal: formal/<block>.sby + properties for each block in VERIF_PLAN's formal list (FIFO invariants, host-link
  protocol, decoder legality, OE safety, no-X after reset, engine pin-ownership exclusivity). Use prove mode where
  possible; add cover statements for reachability. Report: property → result → depth.
- gls: run the template's gate-level test (GATES=yes) on the netlist from the GDS action; triage mismatches vs RTL.
- timing: from the GDS action reports I paste, list failing paths, propose minimal RTL fixes (register insertion,
  retiming), apply after my OK.
Keep output terse. Commit. Update PROGRESS.md.
```

**79.** 12:29

```text
Fix scripts/test_summary.py: report PASS/FAIL/SKIP separately ("PASS a, FAIL b, SKIP c of n"); a run with only skips
must not print PASS. Check every earlier reported pass count in PROGRESS.md that might have included skips and correct
any that did. Commit.
Then Step 2: remove skip=GL from every test that can run at gate level; run the full GL set locally via test-runner
(foreground, with timeout). Triage any RTL-vs-GL mismatch (X-propagation, reset/init, timing-sensitive test
assumptions) and report before changing RTL. Commit, don't push until all pass. Reply ≤8 lines with pass/fail/skip
counts and total runtime.
```

**80.** 14:30

```text
IR-drop hand estimate per VERIF_PLAN §9 (the flow's IR check is disabled): use run 44625407065's power report (19.5 mW
typ; fetch only text logs/reports, never full artifacts) and the PDN geometry from src/config.json + pdn script
(stripe width/pitch, metal sheet resistance from the PDK). Estimate worst-case static IR drop to the center of the
die, state assumptions, and compare to a 5–10 % budget at 1.2 V. Write docs/IR_DROP.md (≤400 words), commit, push.
Reply ≤4 lines.
```

**81.** 14:34

```text
Add to docs/IR_DROP.md: the combined VDD+VSS worst case (64.6 mV, 5.4 %) vs VERIF_PLAN's 5 % target, why it is
pessimistic (2× power, single-edge feed, lumped), the realistic combined figure, and that the slow-corner power wasn't
used (only in the full artifact). Update VERIF_PLAN §9 status accordingly. Commit, push. Reply 1 line.
```

<a id="cleanup-and-write-up"></a>

**82.** 17:20

```text
Cleanup for submission. Step 1 only: list candidates for removal (untracked build outputs, scratch scripts, stale
logs, sim_build, __pycache__, temporary artifacts, duplicate/obsolete docs, the kit's leftover files) with one line
each: path, size, why removable, and anything that references it. Do NOT delete. Keep: src/, test/, sw/, formal/,
host/, scripts/, docs/ (spec, programs, decisions, IR_DROP, info.md), .github/, info.yaml, Makefile, CLAUDE.md,
PROGRESS.md, .claude/ (needed for the AI-use write-up). Also check .gitignore covers build/ and test outputs. Reply as
a table.
```

**83.** 17:22

```text
Approved:
- Delete (git rm): test/tb.gtkw, .github/workflows/fpga.yaml, .devcontainer/, .vscode/. Remove any reference to
  tb.gtkw.
- Move (git mv) docs/spec/ARCH_CANDIDATES.md, REVIEW.md, RTL_REVIEW.md → docs/history/; update every reference
  (DECISIONS, ARCH, sw/tests/test_first.py, .claude/commands, PROGRESS). Add docs/history/README.md (3 lines: what
  these are).
- Rewrite test/README.md (≤10 lines): how to run make test, swtest, unit, gl-fetch/gl-local/gl-all, formal, mutate.
- Keep README.md (rewritten at writeup), can_design.md, formal/PLAN.md.
- Local delete (untracked): build/gds_run, build/gl_*, build/formal, build/asm, build/ivl, build/area.json,
  build/test_first_results.txt, test/sim_build, test/unit/sim_build, test/tb.fst, test/gate_level_netlist.v,
  test/last*.log, test/unit/last*.log, test results*.xml, all __pycache__ and .pytest_cache. Keep .venv and [private
  file].
- .gitignore: dedupe the PE block, add .pytest_cache/.
Then run make lint, make test, make swtest via test-runner (foreground). Commit, push. Reply ≤4 lines.
```

Text from the planned prompt list in git: the typing history kept only its number of lines, which is the same.

**84.** 18:25

```text
Write the submission README.md and its supporting docs. Small steps: one section group per response, commit after
each, reply ≤5 lines per step. Never print files.

Rules:
- Keep everything in README.md up to and including the line starting "![](../../workflows/gds/badge.svg)"
  byte-for-byte untouched; all new content goes after it.
- Style: like https://github.com/NotCleo/GDS-to-RTL README — long single page, first-person, plain and candid, tables
  carry most content, numbered sections with anchors, contents as grouped tables (number, linked section, "what it
  covers"), every file reference a repo link (blob/main/... or tree/main/...). No marketing language, no badges added.
- Every number must come from a source in the repo (test, formal/RESULTS.md, PROGRESS.md ledger, GDS run ID, DECISIONS
  ID). If unsure, mark "(estimate)" or leave TODO([redacted]) — never invent.
- Details live in docs/*.md; README summarises and links. Create/refresh: docs/ARCHITECTURE.md, docs/ISA_REFERENCE.md,
  docs/HOST_INTERFACE.md, docs/VERIFICATION.md, docs/DESIGN_RATIONALE.md, docs/CAPABILITY.md, docs/PROGRAMS.md,
  docs/AI_USAGE.md, docs/INTERFACING.md. Design CAPABILITY.md and PROGRAMS.md so future protocol batches only append
  rows.

README sections, in order:
Top: 1 title + 3-line pitch; 2 results-at-a-glance table; 3 contents (grouped tables: Start here / The chip / Using it
/ How it was built / Reference).
Start here: 4 the challenge (link Jane Street post, constraints); 5 timeline (from git log dates per phase); 6 how I
started (inputs, not copying PIO, files-as-memory); 7 what I built + docs/images/floorplan.png captioned "author's
drawing, simplified"; 8 quick start (copy-paste commands).
The chip: 9 sign-off table (GDS run, precheck, DRC, LVS, antenna, STA 3 corners setup/hold, slew/cap, IR estimate, GLS
45/45, area %); 10 pinout (host pins + per-demo pads, open-drain capable pins, from PINS.md); 11 architecture
overview; 12 module table (module, purpose, area µm², formal status, unit tests); 13 ISA (formats table + grouped
instruction summary, link isa.yaml); 14 design rationale (8–10 key decisions with rejected alternatives, D-IDs).
Using it: 15 software (assembler incl. .deadline/.assume + static bounds, ISS, gen_isa, host SDK host/jspe.py, make
targets table); 16 protocols table (protocol, roles/modes, tested configs, measured max rate, words, engines, links to
.s and test; mark items added after rtl-freeze-v1); 17 program catalogue (link PROGRAMS.md); 18 complete picture:
power-on → RP2350 boot (MicroPython/TT SDK) → project select + clock → reset → image load over host link + CLK check →
pad config → RUN → FIFO streaming → events/errors → reload another protocol; 19 interfacing external devices (table:
device class, protocol/modes, pins/Pmod, extra parts like pull-ups/transceivers/level shifters, status
supported/feasible/not supported; details in INTERFACING.md with one text/mermaid diagram per protocol family; include
docs/images/ethernet_concept.png captioned "concept only — not implemented: RMII needs 2 bits every clock at 50 MHz,
beyond the 3–4 clk reaction floor"); 20 verification (methods table: method, tool, scope, proves, result — ISS tests,
RTL unit, lockstep, random full-chip, bus models, bound-vs-ISS sweep, formal k-induction, mutation, GLS, STA, IR; then
protocol × method matrix); 21 limits and known issues stated plainly.
How it was built: 22 AI-assisted workflow (method summary; stage table: stage, model, effort, mode, prompt short form
+ link to the full prompt text saved under docs/ai/prompts/, tokens, outcome, human decision). For tokens: write
scripts/ai_usage.py that sums input/output/cache tokens per Claude Code session from ~/.claude/projects/<this
repo>/*.jsonl and maps sessions to stages by date/commit range; mark totals approximate and explain method; leave
TODO([redacted]) for stages whose logs are missing. Also state the two README images are author-made
(TODO([redacted]): confirm whether AI-assisted). 23 what went wrong; 24 human vs AI split (TODO([redacted]) to
confirm).
Reference: 25 repo map; 26 reproducing every result (claim → command); 27 future work (SRAM macro + area freed,
per-engine CRC, deeper FIFOs, capture/replay, USB LS, wide-shift); 28 acknowledgements + licence.

Step 1 now: the plan only — list each doc to write and any facts you can't source (as TODO([redacted])). Wait for my
OK.
```

Text from the planned prompt list in git: the typing history kept only its number of lines, which is the same.

**85.** 18:31

```text
Go: run all steps 1–11 in order without waiting for my OK between them. Commit after each step, update PROGRESS.md
"Next" after each. Never print files; reply ≤3 lines per step. If context passes ~60%, finish the current step,
commit, update PROGRESS.md and stop.

Answers to your TODOs:
- Images: I'll add docs/images/floorplan.png and ethernet_concept.png; reference them now. They were <made by me by
  hand / made with AI help — say which>.
- Narrative: <2–3 lines on your motivation/background>.
- Hardware: no board results yet; state clearly that all rates are from simulation (ISS / RTL / gate-level) and label
  each rate's source in the protocols table.
- 60 MHz: write "≈53 MHz slow corner (estimate from 1.183 ns slack)".
- Pre-11-14 AI use: the Claude Code kit (CLAUDE.md, agents, commands, scripts) and the overall plan were drafted with
  Claude in a claude.ai chat before the repo existed; no other directories were used.
- Prompts: yes, publish my typed prompts verbatim in docs/ai/prompts/ with personal details removed.
- Human vs AI, per-stage decisions, acknowledgements: draft them and mark TODO([redacted]) for me to confirm.
- ARCH.md memory size: yes, fix it to 128x16 (flop build) in its own spec commit.
- Leave line 1 untouched including the broken fpga badge.
```

Text from the planned prompt list in git: the typing history kept only its number of lines, which is the same.

**86.** 19:02

```text
[Pasted text #3 +8 lines]
```

**87.** 19:15

```text
I have included a new file myself at /docs/ai/PROMPT-LIST, so can you remove the other folder and keep mine and push
it
```

**88.** 20:13

```text
Remove "What went wrong" section and simplify "AI-assisted workflow" part, in README.md
```

**89.** 20:23

```text
remove Timeline section too and simplify the table of model mode token and remove prompt column, and rename my ASIC as
"Cleo" everywhere accordingly and overall simplify the README, its too verbose and filled with hyper specific
references
```

**90.** 20:24

```text
remove Timeline section too and simplify the table of model mode token and remove prompt column, and rename my ASIC as
"Cleo" everywhere accordingly and overall simplify the README, its too verbose and filled with hyper specific
references and push once all this is updated
```

## 2026-11-25 (27 prompts)

**91.** 01:10

```text
Naming: the chip/architecture is "Cleo" in all prose (code identifiers keep jspe_). [publishing rules], never a
specific source.
Log the v2 decisions in DECISIONS.md and mark docs/spec/ROADMAP_V2.md §4 as decided (dated):
1. rtl-freeze-v1 stays for step 1 (programs + host only). SRAM retry allowed as a flow/config change on the existing
   JSPE_MEM_SRAM path: max 2 GDS attempts, deadline 10 Dec, else stay on flops. RTL v2 (A+B, optional C) not approved;
   go/no-go 10 Dec only if SRAM is green and step 1 is done; hard cut-off for any src/ change 20 Dec. The pending src/
   comment rename (JS-PE→Cleo, tt_um_notcleo_jspe.v:6) rides on the next src/ commit.
2. Scope (b): USB LS program, 10BASE-T link pulses, PIO host link, SRAM retry. Full 10BASE-T out of scope; document
   the measured gap from ROADMAP_V2 §2.
3. Clocks: sign-off 50 MHz; USB LS demo 48 MHz (32 clk/bit); all demos assemble with -D CLK_HZ.
4. Any src/ change after this runs isa.yaml→gen_isa→ISS→RTL→formal (affected blocks)→lockstep→bound sweep→GDS→GLS
   before it counts.
Add ROADMAP_V2 §6 schedule: USB + link pulses + PIO link by 8 Dec, SRAM by 10 Dec, go/no-go 10 Dec, last src/ change
20 Dec, final GDS+GLS green 5 Jan, docs 10 Jan, submit 15 Jan.
Update PROGRESS.md: current state ([publishing rules], 38c19cf), Next = SRAM retry step 1 and USB LS design note.
Commit, push. Reply ≤3 lines.
```

**92.** 01:13

```text
Naming: the chip/architecture is "Cleo" in all prose (code identifiers keep jspe_). [publishing rules], never a
specific source.
SRAM macro retry per D124 and ROADMAP_V2 §3 item 1. Small steps.
Step 1 (stop after): read the run-3 LVS failure notes (D062), commit 6896dd8's src/config.json + src/pdn_cfg.tcl, and
the LibreLane/netgen docs for LVS setup. Write docs/spec/sram_retry.md (≤400 words): root cause (layout
VDD!/VSS!/VDDARRAY! vs netlist VDD/VSS/VDDARRAY), the fix (netgen equate vs renamed CDL/LEF — which file, how the TT
flow picks it up), what else from 6896dd8 is needed (macro grid stripes, PSM/IR settings), the sim model used for GLS,
the attempt budget (max 2 GDS runs, deadline 10 Dec), and risks. Commit locally, don't push. Reply ≤6 lines.
```

**93.** 01:32

```text
Yes. Add a DECISIONS line correcting D058/D061/D062 (real cause: macro supply pins never connected — straps ended at
the macro edge; supply names were not the issue), commit.
Step 2, on branch sram-retry, JSPE_MEM_SRAM build:
a. Fix src/pdn_cfg.tcl (macro grid with straps over all 40 supply columns, connected to the core grid). Include the
src/ comment rename (JS-PE→Cleo, tt_um_notcleo_jspe.v:6).
b. Prove it locally before any GDS attempt: run the PDN step (and placement up to PDN) with local OpenROAD on this
design; show zero "Unconnected instance" for u_mem.u_sram supplies and a via/strap on every macro supply column. If
you can run the full TT harden flow locally (LibreLane docker / tt tool), do that and run LVS too; say if not feasible
and why.
c. make lint, make test (both memory builds), make swtest via test-runner.
d. Only then push the branch and run GDS (gh workflow run gds.yaml --ref sram-retry if needed). Report: LVS, DRC,
precheck, setup/hold per corner, placed area %, Metal4 congestion/DRC around the macro.
If attempt 1 fails, one more fix max (attempt 2), then stop and report. Don't merge to main. Reply ≤8 lines.
```

**94.** 01:36

```text
Naming: the chip/architecture is "Cleo" in all prose (code identifiers keep jspe_). [publishing rules], never a
specific source.
You are in a git worktree on branch usb-ls; another session is working on branch sram-retry in <workdir>/JS-PE. Stay
on usb-ls; commit locally, never push, never switch branches.
USB Low-Speed device as a program — not designed in; no RTL/ISS changes (rtl-freeze-v1). CLAUDE.md small-step rule
applies.
Read: docs/spec/ROADMAP_V2.md §1–2, ISA.md, docs/spec/programs/can.s (stuffing, LFSR, padless-pin idioms),
manchester.s.
Step 1 only: write docs/spec/programs/usb_ls_design.md (≤900 words), commit, stop:
- Pins D+ uio[4], D− uio[5], pull-up enable uio[6]; LS idle J; how J/K/SE0 are driven from one E instruction; RX pin
  binds.
- 48 MHz, BIT 32 clk; sample point; resync on each NRZI transition; drift tolerance vs USB LS ±1.5 %.
- RX: SYNC detect, NRZI decode (diff), unstuffing (rl/r1 + smp), PID/~PID check, address+endpoint match, CRC5/CRC16
  (right-form LFSR), SE0/EOP watcher, push bytes + frame/error events.
- TX: SYNC, NRZI encode (per-bit branch), stuffing, CRC16, EOP (2 bit SE0 + J), drive/release; ACK/NAK/STALL; meeting
  the 7.5-bit turnaround (who answers, via which signal flag); NAK-until-ready from the RP2350.
- LFSR sharing: show RX and TX never need it at the same time, or how they hand over.
- Chip vs RP2350 split: tokens/data/handshake/data toggle on chip; descriptors and enumeration state on the RP2350.
  Demo target: enumerate as a HID keyboard.
- Word budget per routine; hard target ≤120 words (≤128 flop build; note headroom if the 512-word SRAM build lands);
  cut list if over.
- Anything that might need RTL: flag only.
Reply ≤8 lines with the word estimate and top risks.
```

**95.** 02:00

```text
Stop deliberating. Write docs/spec/programs/usb_ls_design.md section by section, appending each section to the file as
soon as it's written and committing after every two sections. Sections: 1 pins + line states, 2 timing (48 MHz, BIT
32, resync, drift), 3 RX path, 4 TX path + turnaround, 5 LFSR sharing, 6 chip vs RP2350 split, 7 word budget + cut
list, 8 RTL flags. Keep each section ≤150 words; decide, don't survey alternatives. Stay on branch usb-ls, commit
locally, don't push. Reply ≤8 lines with the word estimate and top risks.
```

**96.** 02:09

```text
Design accepted. Before tests, Step 2: write the full usb_ls.s (RX + TX, all routines) per the design note and
assemble it (default and --mem 128); report the real word count per routine vs the estimate. No tests yet. While
writing, handle and note in the design: (1) LS keep-alive EOP every ~1 ms must not be taken as a packet or bus reset
(reset = SE0 ≥10 ms, RP2350-detected); (2) SET_ADDRESS: status stage at address 0, token table switches only after it
completes; (3) IN-buffer updates by the RP2350 vs HOSTIF §8 (memory writes while engines run must not starve RX FIFO);
(4) RX FIFO drain: 4-deep FIFO vs an 11-byte DATA packet at 1.5 Mbit/s — state the required host drain rate and the
overflow behaviour. Stay on usb-ls, commit locally, don't push. Reply ≤6 lines.
```

**97.** 03:00

```text
1. Avoid DECISIONS ID clashes with sram-retry: renumber this branch's new decisions to D200+ (D129→D200, etc.)
   everywhere they're referenced on usb-ls; at merge we keep both ranges.
2. Host link for the USB demo: baseline LINK B=16 at 48 MHz (3 Mbaud, RP2350 hardware UART); B=8 needs the PIO host
   link (later). Show in the design note that B=16 drains a worst-case 12-byte packet + event with no overflow, given
   the RP2350 reads continuously; the ACK-then-STALL path is a documented fallback only.
3. Step 3: Python USB-LS packet model in sw/tests/models.py (NRZI, stuffing, CRC5/16, PIDs, EOP, keep-alive) and ISS
   tests for RX: SETUP+DATA0 and OUT+DATA0 matching the token key, wrong address/endpoint ignored, keep-alive ignored,
   stuffing-heavy payload, bad CRC16, FIFO drain at B=16. Test both OWNCHK=1 and 0. Fix usb_ls.s only; if a fix needs
   words beyond 128, report the trade-off instead. Stay on usb-ls, commit locally, don't push. Reply ≤6 lines.
```

**98.** 03:11

```text
Confirmed: the TT demo board wires the RP2350 to all ASIC I/O, so it can read uio4/uio5 directly. Requirements: those
RP2350 GPIOs stay inputs with no pulls during USB operation; note the added pin capacitance on D+/D− in the Pmod
section (fine at LS). Record this and the "no RDREG while bus active" rule in the design note and HOST_INTERFACE.md.
Then Step 4: TX + handshakes in ISS: ACK to valid DATA, NAK when the IN buffer isn't armed, IN → DATA0/1 with CRC16
from the buffer's start value, STALL, EOP; measure turnaround (EOP-in to SYNC-out) at every slot phase vs 6.5 bit
times. Assembler bound ≥ ISS sweep on usb_ls.s. Commit locally on usb-ls. Reply ≤5 lines.
```

**99.** 03:11

```text
That wait loop matched itself (pgrep -f on text in its own command line) and would never exit. Check the SRAM test
result directly: is results.xml fresh, what does the log end with? Report, then continue step b/d.
Also add to CLAUDE.md workflow rules: "Never wait with pgrep -f / until-grep polling loops. Run tests in the
foreground with timeout, or wait on a PID with `wait`/`tail --pid`." Commit on sram-retry.
```

**100.** 03:21

```text
Step 5: enumeration at ISS level: Python USB host model runs bus reset, GET_DESCRIPTOR(device) at addr 0, SET_ADDRESS
(key switch only after the status-stage ACK), GET_DESCRIPTOR (config, HID report), SET_CONFIGURATION, then 10
interrupt IN reports (key press/release). A Python stand-in for the RP2350 serves descriptors, tracks data toggle,
arms IN buffers via memory writes, detects reset from uio4/uio5 levels, and obeys the no-RDMEM/RDREG/SYNC-while-active
rule. Include one NAK-until-ready case and one host retry after a corrupted DATA packet.
Then test/test_usb_ls.py (cocotb, lockstep vs ISS, ≤3 min default) for one full control transfer. Reviewer subagent on
usb_ls.s + tests; fix findings (127/128 words: report any fix that needs words). make swtest + the new cocotb test via
test-runner (foreground, timeout). Commit locally on usb-ls. Reply ≤8 lines.
```

**101.** 10:56

```text
The local harden shell has been running 4h18m despite `timeout 7200`, so it's hung or its children survived. Check
harden3.log (tail, last step reached) and running processes (ps for openroad/magic/klayout/netgen/docker, not pgrep -f
on text from your own command). Kill what's stuck, report how far it got. If the PDN/LEF/pin-check part finished, use
those results; only rerun the steps still needed. Don't push attempt 2 until LVS, DRC and TT's pin check pass locally.
```

**102.** 10:56

```text
Decisions: PID checks — flop build default stays as is (documented: corrupted PID → RP2350 STALLs); if the 512-word
SRAM build lands, default becomes OWNCHK=1 PIDCHK=1. Make the build choose defaults from the memory size (.if on a
MEMWORDS symbol) and document both.
Hardware risks (LS edges are 75–300 ns by spec):
1. SE0 crossover up to 210 ns vs the 62.5 ns filter: add an EOP confirm (SE0 still present ~20 clk / ≥400 ns later)
   before EOP handling; test with crossover SE0 of 0–210 ns at random positions and with 300 ns rise/fall.
2. E_TX reads D+ back to pick J/K: replace with internal J/K state in a register if it fits; test with 300 ns edges
   either way.
Report word cost of each. If they don't fit 128, implement them under the SRAM-build .if only and document the
flop-build limit. Stay on usb-ls, commit locally. Reply ≤6 lines.
```

**103.** 12:48

```text
1. Confirm the 512-word build's defaults: OWNCHK=1, PIDCHK=1, TXJK=1, EOPCHK=3 checks — all on? List the default -D
   set for each build in the usb_ls.s header and design note.
2. Read-before-write lint: add an ISS check (warning, and an error under a test flag) when a program reads a register
   (R0–R2, S, P, C, T, L) or shifter/timer state before any write since reset/.init. Run it over every program in
   docs/spec/programs/ in all their tested -D variants; fix any program that trips it (.init writes only), report
   which. Add it to make swtest.
3. Step 6: host/examples/usb_hid.py (MicroPython: 48 MHz clock, LINK B=16, loads the usb_ls image for the build in
   use, serves descriptors, types a test string, reset detection on GPIO inputs with no pulls), clearly marked "not
   run on hardware". docs/INTERFACING.md USB LS Pmod section (27 Ω ×2, 1.5 kΩ D− pull-up switched by uio[6], micro-USB
   breakout, VBUS/ID unconnected; transceiver fallback e.g. a USB1T11A-class part if raw pads misbehave). Rows in
   CAPABILITY.md and PROGRAMS.md: "added after rtl-freeze-v1; ISS + RTL lockstep; not on hardware", with each build's
   limits (flop: crossover SE0 ≤167 ns, readback J/K; SRAM: full 210 ns, internal J/K, PID checks).
Stay on usb-ls, commit locally, don't push. Reply ≤6 lines.
```

**104.** 14:41

```text
Naming: the chip/architecture is "Cleo" in all prose (code identifiers keep jspe_). [publishing rules].
Merge sram-retry into main (normal merge, no history rewrite). The SRAM build is now the shipped build: make the
defaults follow it everywhere (info.yaml/config, assembler default --mem 512, make test/gl targets, CAPABILITY
"programs that fit together" now with 512 words, e.g. CAN + UART). Keep the flop build as a documented fallback
(JSPE_MEM_FLOP or equivalent) that still lints and passes make test.
Log D131: SRAM build adopted (run 45553919240: precheck/LVS/DRC/antenna clean, setup 2.68/9.08/12.66 ns, hold
0.602/0.284/0.105 ns, 37.9 % placed, GLS 45/45); D058/D061/D062 corrections stand (D130).
A_DOUT[13] max-cap (0.081 vs 0.064 pF): if a one-line flow setting fixes it, apply it; else list it in README known
issues.
Update README sign-off table, ARCHITECTURE (512×16 SRAM), IR_DROP (note the macro grid), PROGRESS. make lint, make
test, make swtest via test-runner (foreground, timeout). Push main once; main's gds run is the confirming run. Reply
≤6 lines.
```

**105.** 15:53

```text
Merge branch usb-ls into main (worktree <workdir>/<worktree>). Keep both DECISIONS ranges (main's D124–D131, usb-ls
D200+). Resolve PROGRESS/README/CAPABILITY/PROGRAMS/jspe_asm.py conflicts by keeping both sides. With the 512-word
build now default, usb_ls.s defaults to OWNCHK=1 PIDCHK=1 EOPCHK=3 TXJK=1. Run make swtest (lint on) + make test via
test-runner. Push once (no src/ change → no new gds). Then git worktree remove ../<worktree> and delete the merged
branches locally. Reply ≤5 lines.
```

**106.** 16:35

```text
The CAN + UART concurrency test from my last prompt wasn't added (make test is 45 + USB = 46). Add it: CAN (can.s
TX+RX) and UART (uart_tx + uart_rx) loaded together in one 512-word image, running at the same time — ISS test with
both protocols checked against their reference models, plus one cocotb lockstep case. Update CAPABILITY from
"assembles together" to the measured result. make swtest + the new test via test-runner. Commit, push once. Reply ≤3
lines.
```

**107.** 16:58

```text
Naming: "Cleo" in prose; [publishing rules].
Read [private file] (private notes: questions and ideas, partly out of date — memory is now 512 words via SRAM, D131;
USB LS is done, D200–D204). Do not copy its text; reason about it against the repo.
Analysis + measurement only, no features. Small steps, commit after each:
a. Write docs/spec/BACKLOG.md in your own words: for each topic (cold start + RP2350 GPIO release, CDR/resync, CDC,
protocol×role×mode matrix, firmware layout/parameter patching, resident set/hot swap, parallel/multi-lane, line codes,
DMA, operating roles, showcase ideas: device personalities, sensor profiles, fault injection, monitor, on-chip bridge,
scenario runner, pulse/measurement, LIN/Modbus/I2S) give a verdict: covered (cite file/D-ID) / improve (value, days,
RTL or not) / drop (reason). Check every factual claim against the repo; correct wrong ones.
b. Run the free experiments and report numbers:
   - Software DMA: a small program moving host FIFO → memory and memory → shifter; words/µs, and the effect on other
     engines' arming bounds under the slot map.
   - Instruction profile: per program, cycles per bit split by instruction class; which fused pair would save most.
   - Timer capture: can `mov rd, T` on an edge guard measure pulse width/frequency today? Resolution?
   - On-chip bridge feasibility: signal-flag bind + edge guard + ld/st; words and max byte rate for UART→SPI and
     I2C→UART.
   - Area-only yosys estimates on a scratch branch (never merged): oversampling capture register, timer-clocked shift,
     Manchester/biphase mode, second LFSR — synthesized µm² × the measured placement factor vs headroom at 37.9 %.
c. Ranked list merging program-only items with remaining ROADMAP_V2 items (link pulses, PIO host link): value for
reprogrammability / unique capabilities / verification, days, RTL yes/no.
d. Recommend (i) program/host only, or (ii) + at most 1–2 RTL features, with go/no-go 10 Dec and last src/ change 20
Dec. Don't implement anything.
Commit, push once (docs only). Reply ≤12 lines with the key numbers and the ranked top 6.
```

**108.** 20:12

```text
gds run 45591139824 on main (commit 3f9bb0a, SRAM default merge) failed after 2h18m, while sram-retry run 45553919240
passed. Read-only first:
1. gh run view 45591139824: which job failed (gds / precheck / gl_test / viewer)? gh run view --log-failed for that
   job, last ~60 relevant lines (no artifact downloads).
2. git diff b11ac59 3f9bb0a -- src/ info.yaml test/ .github/ (what differs between the green branch build and main's
   build: defines, source_files, config.json, pdn script, test list).
3. Cause in ≤8 lines and the minimal fix. Don't push until I approve.
```

**109.** 20:19

```text
I enabled Pages in Settings (Source: GitHub Actions). Run gh run rerun 45591139824 --failed and report when the viewer
job finishes. Then record run 45591139824 as the confirming green run for the SRAM build on main in PROGRESS.md and
the README sign-off table (replace references to 45553919240 where they claim "green"; that run's viewer also failed).
Commit, push once (docs only). Reply ≤3 lines.
```

**110.** 20:28

```text
Make the BACKLOG measurements reproducible: turn the software-DMA, timer-capture and bridge-feasibility experiments
into tests under sw/tests/ (marked slow if >20 s) that assert the reported numbers within tolerance; reference them
from BACKLOG.md. Delete the local scratch/area-est branch after recording its area numbers in BACKLOG.md with the
command used. Commit, push once. Reply ≤3 lines.
```

**111.** 21:14

```text
Naming: "Cleo" in prose; [publishing rules]. Program-only (no RTL/ISS changes). CLAUDE.md small steps.
BACKLOG rank 1: on-chip bridges with no host in the data path.
Step 1: docs/spec/programs/bridge_design.md (≤400 words): UART→SPI (controller) and I2C target→UART, engine split,
signal-flag handoff (sset + bound pin edge guard), ld/st buffer in memory with a memory map that can't overlap code,
backpressure (I2C stretch; UART side overrun policy), words, max rates from BACKLOG §3.4. Commit, stop.
Step 2: bridge_uart_spi.s + ISS tests vs reference models (rates up to the measured max, backpressure, overrun). Step
3: bridge_i2c_uart.s + ISS tests (stretching while UART slower). Step 4: one cocotb lockstep case each, reviewer, rows
in CAPABILITY/PROGRAMS, a host example that only configures and watches. One step per response, commit each; push once
at the end. Reply ≤5 lines per step.
```

**112.** 21:20

```text
Approved, with one change: no buffers at address 0. After reset PC=0 (D109), so a RUN without EXEC would execute
buffer data. Keep word 0 as code (e.g. jmp to the entry, or halt) and place the ring and mailbox at the top of memory
(.org near 512 − N, reserved with .space), with an assembler .assert that code ends below the buffer base. Update the
design note and D205.
Go: step 2.
```

**113.** 21:57

```text
1. Confirm the ring is initialized to "all free" (bit 15 set) by the image or .init, not by assumption — tests must
   start from random-filled memory (incl. the ring region); add that if missing.
2. Document in the program header, CAPABILITY and the design note: sustained-rate condition (SPI BIT ≤ 6 at 3.57
   Mbaud, and the general formula) and, for SPI BIT 8/12/20, the burst length before the first drop. Add a test
   asserting one of those burst lengths.
Go: step 3.
```

**114.** 22:10

```text
Go: step 4. Also note in CAPABILITY row 12 that the I2C→UART bridge is a write-only target (reads NACKed). Before the
single push, run the full make swtest and make test via test-runner (foreground, timeout).
```

**115.** 23:16

```text
Speed up the test loop:
1. Add pytest-xdist to requirements; make swtest / swtest-all run with -n auto (keep -m "not slow" for swtest). Fix
   any tests that aren't parallel-safe (shared temp files, fixed ports).
2. Add to CLAUDE.md workflow rules: "Per step, run only the tests for what changed. Run full make swtest only when
   shared code changed (sw/jspe_asm.py, sw/jspe_iss.py, sw/tests/models.py or harness, lint, Makefile). RTL/flow
   changes run the full suite. Before a push, don't duplicate the full suite locally — CI runs it; check the CI result
   after pushing."
Report the new make swtest wall time. Commit, push. Reply ≤3 lines.
```

**116.** 23:24

```text
Naming: "Cleo" in prose; [publishing rules]. Program-only (no RTL/ISS changes). CLAUDE.md small steps and the new test
rules apply.
BACKLOG rank 2: fault injection (REQUIREMENTS SHOULD, test EI1).
Step 1: docs/spec/programs/fault_design.md (≤400 words): one shared fault-control word convention (fixed address in
the reserved top-of-memory region, bit fields: fault type, count/position, armed flag; host writes it between
transactions; program clears "armed" when consumed so each fault fires exactly once). Which programs get it and how
(-D FAULTS=1 variant so default builds are unchanged): uart_tx (parity flip, framing error, break of N bits), i2c_tgt
(NACK next N bytes, extra stretch X µs, ignore address, hold SDA low), spi_tgt (bit flip at position k, short/long
word), can (CRC XOR mask). Hot-unplug via PAD en=0 (no program change). Reproducible random faults = host PRNG with
fixed seed. Words per variant vs default; memory map. Commit, stop.
Step 2: uart_tx + i2c_tgt fault variants + ISS tests: each fault observed exactly once at the right position by the
reference models/receivers (uart_rx reports framing/parity/break events; I2C controller model sees NACK/stretch/stuck
SDA), default build unchanged.
Step 3: spi_tgt + can fault variants + ISS tests (CAN: receiving node reports CRC error and the frame is not
delivered).
Step 4: host/fault.py (fault API + seeded random campaigns) and a test EI1 that runs a seeded campaign and checks
every injected fault is detected by the matching receiver; one cocotb lockstep case; reviewer; CAPABILITY/PROGRAMS
rows; README "unique capabilities" line. One step per response, commit each; push once at the end. Reply ≤5 lines per
step.
```

**117.** 23:29

```text
Conflict: fault words at 508–511 overlap the bridge ring (480–511) and mailbox (511). Fix it globally before step 2:
- Define one chip-wide memory map in a shared include (e.g. docs/spec/programs/cleo_mem.inc with .equ names) and
  document it in docs/spec/MEMMAP.md: fault words (one per engine), bridge ring, bridge mailbox, USB buffers/keys, and
  any other reserved data regions; code space below them.
- Make bridge, usb_ls, the fault variants and any program with data regions use these symbols (no hard-coded
  addresses).
- Add an overlap check: the assembler (or a multi-program image build) errors if two programs' code/data/reserved
  regions overlap; test it with a deliberately overlapping image.
- Update fault_design.md, bridge_design.md, D205/D208 accordingly. Run the affected programs' tests only (plus full
  swtest since the assembler changes). Commit.
Then go: step 2.
```

## 2026-11-26 (21 prompts)

**118.** 00:03

```text
Note both trade-offs in CAPABILITY and the program headers (uart_tx FAULTS=1 ≤1.08 Mbaud; i2c_tgt FAULTS=1 adds ~40
clk stretch per ACK even when unarmed, still UM10204-compliant — confirm with the timing checker).
Go: step 3.
```

**119.** 00:26

```text
1. Fix can.s FAULTS=1 so the fault applies only when the armed bit is set (unarmed non-zero words ignored); add a test
   that a non-zero unarmed word leaves frames intact. Keep the host API check too.
2. Document in can.s header, CAPABILITY and fault_design.md: the chip's own RX reports a CRC-faulted frame as OK
   because RX and TX share the LFSR state (D211); detection is by the partner node.
Go: step 4. Before the single push, run full make swtest and make test (shared models.py and the assembler changed in
this batch).
```

**120.** 01:35

```text
Naming: "Cleo" in prose; [publishing rules]. Program-only (no RTL/ISS changes). CLAUDE.md small steps and test rules
apply.
First, one line: confirm can.s FAULTS=1 ignores a non-zero unarmed fault word (test name), or fix it.
BACKLOG rank 3: decoded monitor programs (REQUIREMENTS SHOULD, test MON1). All pads used by a monitor stay en=0
(formally proven never to drive).
Step 1: docs/spec/programs/monitor_design.md (≤400 words): UART monitor (reuse uart_rx? what it adds: both directions
TX+RX on two engines, timestamps), SPI monitor (SCK/MOSI/MISO/CS, modes 0–3, both data lines per byte, CS framing
events), I2C monitor (START/repeated START/STOP, address+R/W, data, ACK/NACK, stretch detection). Event/stream format
to the host (byte + event codes, optional timestamp via mov rd, T with wrap handling), max sniffable rates per
protocol at 50 MHz, words, engines, MEMMAP use, host-link bandwidth limit and what happens when the host can't keep up
(overrun events, never silent loss). Commit, stop.
Step 2: SPI monitor + ISS tests against the controller/target models (all modes, both lines, CS framing, max rate,
overrun reporting).
Step 3: I2C monitor + ISS tests (START/Sr/STOP, ACK/NACK, stretching, 100/400 kHz, multi-byte, with the timing checker
on the bus to prove the monitor never affects it) and the UART dual-direction monitor with timestamps.
Step 4: host/monitor.py (decodes the stream to a readable log), test MON1 (monitor watches a live bus between two
other engines and reproduces the traffic exactly), one cocotb lockstep case, reviewer, CAPABILITY/PROGRAMS rows. One
step per response, commit each; push once at the end; check CI green. Reply ≤5 lines per step.
```

**121.** 01:41

```text
Design accepted. Note in the design note: sustained monitor rates are set by the host link; the PIO host link (BACKLOG
rank 7) raises them ~4× — give the expected numbers. If a memory-buffered burst mode (capture to a MEMMAP region at
engine speed, drain after) costs ≤15 words for SPI, add it as -D BURST=1; otherwise list it as a documented option.
Go: step 2.
```

**122.** 03:05

```text
In spi_mon.s header + CAPABILITY: label 12.5 MHz as "simulation (ISS + RTL)", state the assumed SCK-to-data skew
margin at the pads in ns, and give a conservative bench figure (e.g. ≤ 8 MHz) until measured on hardware.
Go: step 3.
```

**123.** 03:26

```text
UART monitor speed: (a) make uart_mon TS=0 the high-speed mode (both directions at the uart_rx rate, ≥1 Mbaud
back-to-back) and measure it; (b) evaluate TS=2 "timestamp first character after ≥N bit-times idle only" so bursts run
back-to-back at ≥1 Mbaud — implement if it fits; report words and measured rates for TS=0/1/2. Update
CAPABILITY/design note (replace the ≈1 Mbaud estimate with measured numbers).
Go: step 4.
```

**124.** 12:06

```text
Naming: "Cleo" in prose; [publishing rules]. Host-only work (no RTL/ISS changes). CLAUDE.md small steps and test rules
apply.
BACKLOG rank 7 (moved up): PIO host link on the RP2350 at LINK B=4.
Step 1: docs/spec/pio_link_design.md (≤400 words): clocking plan with exact ratios (RP2350 sys clock as a common
multiple: e.g. 144 MHz → project clk 48 MHz ÷3, link 12 Mbaud ÷12; also a 50 MHz option if one exists), PIO TX/RX
programs incl. H_RDY flow control and break, DMA from PIO RX FIFO into a ring buffer (rp2.DMA) so MicroPython only
reads the buffer, fallback to the hardware UART at B=16, expected throughput and what it does to the monitor sustained
rates (design-note numbers). Commit, stop.
Step 2: implement in host/jspe.py as an option (default stays hardware UART). Verify without hardware: run the PIO
program in a Python PIO emulator (e.g. a pip package such as rp2040-pio-emulator, or a minimal emulator if none fits)
and feed its TX waveform into the link (ISS model at B=4, and one cocotb case on RTL); check RX decoding of the chip's
H_TX waveform the same way, incl. H_RDY back-pressure. Step 3: docs (HOST_INTERFACE, CAPABILITY monitor rates "with
PIO link: …", README), clearly "emulated, not run on hardware". One step per response, commit each; push once; check
CI. Reply ≤5 lines per step.
```

**125.** 12:10

```text
Design accepted. Add a pass-through mode: the RP2350 forwards the raw DMA ring to the PC over USB CDC (no decoding on
the board), and host/monitor.py decodes on the PC; on-board decoding stays for low rates. State the USB CDC throughput
assumption and that it's unmeasured. Note "link pins above GPIO31 (gpiobase) in MicroPython" as a bench check in the
design note.
Go: step 2.
```

**126.** 12:43

```text
The PIO emulator and the PIO programs are both ours, so a shared misreading of PIO semantics would pass unnoticed. Add
two checks (scripts under scripts/, not CI): (1) run the pico-examples uart_tx/uart_rx PIO programs on sw/pio_emu.py
and compare bit timing against their documented behaviour; (2) in a separate venv, run our TX/RX PIO programs on
rp2040-pio-emulator and compare pin waveforms cycle by cycle with sw/pio_emu.py. Report agreement and any semantic
differences found (fix pio_emu or the programs if needed). Mention this validation in the docs.
Go: step 3.
```

**127.** 13:12

```text
Naming: "Cleo" in prose; [publishing rules]. Program-only (no RTL/ISS changes). CLAUDE.md small steps and test rules
apply.
BACKLOG rank 4: measurement programs, using the existing timer capture (`@edge : mov rd, T`, measured ±1 clk, BACKLOG
§3.3).
Step 1: docs/spec/programs/measure_design.md (≤400 words): (a) pulse-width + period + duty meter on one pin (high and
low times, prescaler for long pulses, wrap handling, result records to host); (b) frequency counter (edges per gate
time) for fast signals where period capture runs out; (c) NEC IR receiver (leader, 32-bit frame, repeat code, timing
tolerances, decoded address/command to host); (d) UART autobaud (measure start bit / known sync char 0x55, compute
BIT, re-EXEC uart_rx via host or self-configure). Ranges and resolution at 50 MHz, words, MEMMAP use. Commit, stop.
Step 2: pulse/period/duty meter + frequency counter + ISS tests (known waveforms across the range, duty 1–99 %,
glitches, wrap, prescaler). Step 3: NEC IR RX + autobaud + ISS tests (NEC with ±10 % timing jitter, repeat codes, bad
frames; autobaud at 300 baud–1 Mbaud incl. ±2 % senders). Step 4: host/measure.py helpers, one cocotb lockstep case,
reviewer, CAPABILITY/PROGRAMS rows. One step per response, commit each; push once; check CI. Reply ≤5 lines per step.
```

**128.** 13:21

```text
Design accepted. In step 2 also: (1) state accuracy for gate counting (±1 count/gate) vs period capture (±1 clk), and
the frequency where the host should switch methods (put that logic in the plan for host/measure.py); (2) measure the
real max input frequency of freq.s and state the minimum high/low pulse width (synchronizer + loop), and that inputs
beyond it alias silently — document in the header and CAPABILITY. Measure the wrap-handler capture delay you estimated
(~12 clk).
Go: step 2.
```

**129.** 13:38

```text
Approved: hardware restart on each edge (sedge=both, swin=1), update measure_design.md and log the decision.
Optional extension if ≤4 words: count timer ticks during a phase in a register (cleared at each edge) to extend the
range beyond 335 ms without the old ordering issue; verify the tick-in-the-same-clock-as-edge case. If it doesn't fit
or isn't clean, document the 1.5 Hz floor.
Go: step 2.
```

**130.** 14:13

```text
Explain the 1 clk high / 22 clk low asymmetry in meter.s header + CAPABILITY (why, and the workaround: invert the pin
via BIND invert to measure short low pulses), and add a test for the inverted case.
Go: step 3.
```

**131.** 14:44

```text
In step 4 also: put nec.s into the arming-bound sweep using structured stimulus (valid NEC frames with ±10 % jitter,
repeat codes, truncated frames) instead of random input, all 4 slot phases; report bound vs measured. Document both
autobaud departures (no stop/bit-8 check; ≥140 clk after the sync char's last fall) in autobaud.s header and
CAPABILITY.
Go: step 4.
```

**132.** 16:44

```text
Those two waiter shells were self-matching pgrep -f loops again, despite the CLAUDE.md rule. Enforce it: add a
PreToolUse hook in .claude/settings.json (script under .claude/hooks/) that rejects any Bash command containing "pgrep
-f", "until grep" or "while pgrep" with a message pointing to the CLAUDE.md rule (use timeout + foreground, or
`wait`/`tail --pid` on a PID captured at launch). Test the hook with one allowed and one blocked command. Commit with
c7932b8, push once. Reply ≤2 lines.
```

**133.** 16:46

```text
Naming: "Cleo" in prose; [publishing rules]. Host-only + docs (no RTL/ISS changes). CLAUDE.md small steps and test
rules apply.
BACKLOG rank 5: scenario runner + cold-start plan.
Step 1: docs/spec/scenario_design.md (≤400 words): scenario file format (YAML): programs + -D options + engines +
MEMMAP use, pad/GPIO plan, stimulus (host writes, fault arming, partner-side actions), expected events/streams with
tolerances, timeouts, PASS/FAIL report; runs against (a) the ISS, (b) cocotb RTL, (c) the board (same file); conflict
check before load (pads, engines, memory regions, slot map, LFSR users). Cold start: one documented sequence from
board power-up to RUN, incl. RP2350 GPIO directions per scenario (inputs, no pulls, for every pad the chip or a Pmod
drives) and the RDMEM/RDREG rules while buses are active. Commit, stop.
Step 2: host/scenario.py runner + conflict checker + ISS backend + tests (incl. deliberately conflicting scenarios
that must be rejected).
Step 3: 6–8 example scenarios in scenarios/ covering bridges, faults (seeded campaign), monitors, measurement, USB
enumeration, CAN+UART concurrency; all PASS on ISS; one also on cocotb RTL. Board backend written but marked "not run
on hardware".
Step 4: HOST_INTERFACE cold-start section, README quick-start using a scenario, CAPABILITY/PROGRAMS links, reviewer.
One step per response, commit each; push once; check CI. Reply ≤5 lines per step.
```

**134.** 16:48

```text
Cold start: the TT firmware normally drives ui_in from the RP2350 (RP-control mode). Check tt-micropython-firmware
(web/source) for the exact RPMode names and how to let a Pmod drive ui_in (e.g. a manual-inputs mode); put the correct
calls in the cold-start sequence and the board backend, per scenario (which ui_in pins the RP2350 drives vs releases).
Cite the source.
Go: step 2.
```

**135.** 17:10

```text
Go: step 3.
```

**136.** 17:42

```text
Before step 4: root-cause the usb_ls 512-word build's "E1 late = 14" per enumeration (D227). Which guard/event is
late, by how many clk, in which slot phases, and why (word count/memory slots grew with the 512 options? address above
255?). Does it threaten correctness under the spec's jitter/edge rates (sample point margin, turnaround)? Fix usb_ls.s
(program change allowed) so late = 0, or prove it harmless with a bound and document it. Then add `late` back to
usb_enum.yaml checks and make test_usb_enum assert it. Run the USB tests + usb_enum scenario. Commit.
Then go: step 4.
```

**137.** 18:56

```text
Status check, one line each: (1) was the usb_ls 512-word "E1 late = 14" root-caused and fixed (late = 0, asserted in
test_usb_enum and usb_enum.yaml)? If not, do it now per my previous prompt. (2) Push ebe61fd together with it once
tests pass. Reply ≤4 lines.
```

**138.** 19:22

```text
Docs consistency pass after D131 (SRAM build is shipped: 512×16 SRAM, 37.9 % placed, setup 2.68/9.08/12.66 ns, hold
0.602/0.284/0.105 ns, confirming run 45591139824). Fix stale figures in README.md, docs/ISA_REFERENCE.md §7,
docs/spec/ROADMAP_V2.md (area/headroom/word counts), and grep all docs for the old flop-build numbers (57.3 %, 57.7 %,
128 words as the shipped size, 692k/697k µm², run 44625407065 as current) — keep them only where explicitly labelled
as the flop fallback or history. Also make sure README's protocol/feature tables include everything added since (USB
LS, bridges, fault injection, monitors, measurement, scenario runner, PIO link) with links. Docs only; commit, push
once. Reply ≤5 lines with counts fixed per file.
```

## 2026-11-27 (1 prompt)

**139.** 02:12

```text
/goal Follow [private file] starting with its Setup (which creates docs/PROTOCOL_MATRIX.md); done when every item in
that matrix achievable without RTL is DONE with tests or reclassified with a measured reason
```

## 2026-11-28 (1 prompt)

**140.** 16:22

```text
/goal Follow [private file] "Revised order" steps 1-3 (small fixes, Family 3 incl. stash family3-wip), then stop; done
when those items are DONE with tests or reclassified with a measured reason
```

## 2026-11-29 (1 prompt)

**141.** 13:17

```text
The Family 3 subagent died mid-run. Do not restart from scratch:
1. Review the uncommitted diff (git diff) and the untracked files mdio_phy.s, sw/tests/test_eth.py, test/test_eth.py.
   Keep correct reviewer fixes for MDIO / cleo_mem.inc / MEMMAP; for the ps2_dev.s, ps2_host.s, swo_man.s edits,
   explain in 1 line each why they changed, keep only if they fix a real bug and their tests pass, else git checkout
   them.
2. Finish anything half-written in mdio_phy.s and the tests, run the affected tests (-n auto), commit in logical
   commits.
3. Continue Family 3: 3.6 RMII/MII TX probe, family RTL lockstep test, reviewer pass on what's not reviewed yet,
   PROTOCOL_MATRIX/CAPABILITY/PROGRAMS rows incl. 3.1/3.2 and the two step-1 items.
4. Stop and report ≤8 lines. Run in the foreground, not as a background agent.
```

## 2026-11-30 (10 prompts)

**142.** 00:57

```text
Write docs/spec/eth_rtl_design.md (public, no source names), section by section, each section committed. No src/
edits.
Inputs: [private file] (802.3 cl.14, cl.28, MagJack datasheet, if present), ARCH.md, MEMMAP.md, PINS.md, lp_tx.s,
lp_rx.s, manchester.s, mii_tx.s, docs/spec/programs/eth_design.md, D245/D246.
Scope: 10BASE-T TX and RX as an opt-in block jspe_eth; every new config bit defaults to 0 = today's chip.
Decide with measurements, not opinion:
1. No-RTL probe: can a head/tail micro-loop emit Manchester at 1 clk per half-bit at clk=20 MHz (ISS + RTL lockstep)?
   If yes, what is the only missing piece?
2. TX: Manchester serializer fed from memory at 40 MHz (2 clk/half-bit), TP_IDL, NLP coexistence with lp_tx.s;
   differential pair = one logical pin on two uio pads, one inverted, idle both low.
3. RX: dual-edge sampler (4 samples/half-bit at 40 MHz), clock recovery, squelch-by-pattern, preamble/SFD detect, byte
   packer, CRC-32 check, end-of-frame, events/status to an engine.
4. Frame storage: (a) region in program memory via arbiter host slot vs (b) dedicated 512x16 SRAM macro as frame
   buffer inside jspe_eth. Compare area, PDN/LVS risk (D128-D130), isolation from program memory, max frame size.
   TX/RX must not take all four slots (lesson from mii_tx.s).
5. Host/engine interface: registers, events, how a program sends/receives a frame; ISS model changes; isa.yaml must
   not change unless unavoidable (justify).
6. Timing: new paths at 50 MHz slow corner; D081 path impact; negedge sampling constraints.
7. Area estimate (yosys + make area method) against the 60% limit (now 37.9%).
8. Verification plan: unit cocotb, formal properties list, ISS model, lockstep, mutation, GLS, `make equiv` (tag
   signoff-v1 vs new with eth off), STA 40+50 MHz, Arty A7 FPGA test.
9. Schedule against gates G1-G4 in [private file]; recommend TX+RX, TX only, or none.
Reuse findings from mii_tx.s (slot usage, frame buffer, start-handshake race) and the measured limits in D246.
Reply ≤15 lines: recommendation, area, timing risk, days.
```

**143.** 01:47

```text
Build `make equiv`: sequential equivalence of src/ at tag signoff-v1 vs working src/ with all new config bits tied to
0 (yosys miter + SBY, or equiv_* flow; bounded depth ≥ 20 plus induction if it converges). Must pass on the unchanged
tree now. Add to CI (test workflow). Commit. Reply ≤5 lines.
```

**144.** 02:18

```text
D247 accepted: no jspe_eth. Implement the memory -> engine FIFO feeder from docs/spec/eth_rtl_design.md instead.
1. Short design section in eth_rtl_design.md first: registers (start address, length, target engine, enable; all
   default 0), arbiter path (host/free slot only), overflow/underflow behaviour, events, ISS model changes; isa.yaml
   unchanged unless unavoidable. Commit.
2. RTL: industry-grade (one clock, sync reset, no latches, registered outputs), default off. Per step: RTL -> ISS
   model -> cocotb unit test -> formal (never writes when disabled, in-order, exact length, no FIFO overflow, stops
   cleanly on disable) -> engine lockstep -> make equiv with the feeder enable/config nets listed in
   formal/equiv_ties.txt (feeder off = signoff-v1) -> mutation -> make area. Commit per step.
3. Program eth_tx.s at clk 20 MHz: preamble, SFD, payload from memory via the feeder, FCS precomputed by crc32.s,
   TP_IDL; NLPs from lp_tx.s between frames. Test: Python Manchester decoder -> frame -> zlib CRC check, in ISS and
   RTL; min frame (64 B) and the largest that fits MEMMAP.
4. One non-Ethernet demo using the feeder (ws2812 or uart_tx streaming a memory buffer) with tests.
5. Check every "(802.3, check)" figure in eth_rtl_design.md against [private file] (10BASE-T electrical/timing
   sections only); mark each "PHY datasheet" or "unverified".
6. Full make swtest + make test (-n auto), foreground, no background agents. Do not push. Reply ≤8 lines with G2
   status (area, equiv, formal, frame test).
```

**145.** 03:34

```text
Run the reviewer subagent in the foreground (not background) on commits since 744c33d: jspe_feed RTL, top-level mux
change, feed.sby, ISS model, eth_tx.s, uart_tx feeder demo, tests. Fix real findings with tests, commit. Also document
in eth_rtl_design.md the two known deviations (TP_IDL 400–450 ns, late final edge after a 0 bit). Reply ≤6 lines.
```

**146.** 13:36

```text
From the verification backlog, do only items independent of the feeder: I-14/I-15 formal for jspe_alu, jspe_mem
wrapper and timer prescaler; I-13 pytest + formal (incl. feed.sby, make equiv) in CI; I-11 doc lint; I-34 SDK UART
path in CI. Commit per item, foreground only. Do not push. Reply ≤6 lines.
```

**147.** 14:55

```text
D258 decisions: (1) cmd_noflow must drain queued bytes (still under flow control) before disabling flow control — do
not drop data; keep HOSTIF wording, add a test for queued-data-then-noflow. (2) Flush at the end of load(), add a test
that scenario timing starts after RUN. Remove the xfail once fixed. Commit, foreground. Reply ≤4 lines.
```

**148.** 14:59

```text
Apply the same D259 drain-then-noflow behaviour to the PIO port's cmd_noflow (raise OSError after drain_ms if blocked,
never drop). Add the same two tests for the PIO path. Commit. Reply ≤3 lines.
```

**149.** 15:07

```text
echo '[private note removed]' >> [private file]
```

**150.** 15:08

```text
/goal Follow [private file] rules (reading budget, per-program checks, commit per program) for Family 4 (USB
completion) and Family 5 (CAN completion) only; done when every item of those two families is DONE with tests or
reclassified with a measured reason in PROTOCOL_MATRIX.md
```

**151.** 22:15

```text
GL CI run 46378606909 on branch feeder: 65/66 pass; test_cu1_can_uart_together fails only at gate level:
AssertionError (108236, 92802), assert 108236 < 92802. Also test_u11_feeder_traffic takes 1786 s at GL (other tests
30-400 s). The GL suite will also grow by the 16 new USB/CAN RTL tests.
1. Read the test; explain what the two numbers measure.
2. Reproduce: cu1 at RTL (print the measured value) and at GL with this run's netlist (make gl-fetch for run
   46378606909, or gl-local); also cu1 at GL on the signoff-v1 netlist if the test existed then.
3. Root cause: RTL/GL mismatch (X, reset, uninitialised state), the feeder's top-level host-leg mux change, or a bound
   that is too tight. Fix the root cause; change the bound only if provably wrong, with numbers.
4. Make U11's per-clock ISS compare RTL-only (skip when GATES=yes) or cheaper. Estimate total GL suite time with the
   new USB/CAN tests; keep it under ~2 h (mark only the slowest pure-software-coverage tests RTL-only, never
   feeder/top-level ones).
5. Mark can.s in PROTOCOL_MATRIX/CAPABILITY as "legacy bench demo, superseded by can2b.s" with its 3 known bugs.
6. Re-run cu1 and U11 at GL locally, full make test, commit. Foreground only. Do not push. Reply ≤6 lines with the
   root cause.
```

## 2026-12-01 (7 prompts)

**152.** 02:17

```text
CI on branch feeder (commit 67b1802):
1. docs run 46502173117 failed doc_lint: docs/spec/eth_rtl_design.md references private paths `[private file]` and
   `[private file]`. Remove every [private file] reference from public files (grep the whole repo outside [private
   file] and .gitignore); make doc_lint fail on any [private file] path in public docs.
2. verify run 46502173022 (first run of verify.yaml) exited 1 although all formal blocks print PASS. Use `gh run view
   46502173022 --log-failed` to find the failing step (planted-false-assert check, make equiv, pytest, or a script
   exit code) and fix the root cause; reproduce locally first.
3. Check gds.yaml has workflow_dispatch; add it if missing.
Commit, foreground only, do not push. Reply ≤5 lines.
```

**153.** 02:29

```text
1. Show the CLAUDE.md diff. If any workflow instruction lost the location of the private inputs (RUN.md, PLAN_DEC.md,
   eth refs), move those lines to a new [private file] (add it to .gitignore) so future sessions still find them,
   without naming private paths in public files.
2. Regenerate the per-block formal table in docs/VERIFICATION.md from formal results (all 14 blocks incl. alu, feed,
   mem; current counts); make doc_lint check that table's totals.
Commit, do not push. Reply ≤3 lines.
```

**154.** 12:36

```text
Flow tuning on the final RTL (main, feeder merged). Create 4 branches from main, one config.json change each, push all
four, then trigger `gh workflow run gds --ref <branch>` only if a push did not start gds:
A flow-a: CLOCK_PERIOD 18
B flow-b: CLOCK_PERIOD 16.67
C flow-c: B + SRAM macro moved next to jspe_arb/engines (keep PDN straps per D128-D130; check LVS)
D flow-d: B + delay-oriented SYNTH_STRATEGY
Collect per variant from the gds job logs/summary (gh run view --log, grep; never download the full GDS artifacts):
setup WNS per corner, hold WNS per corner, TNS, area/util %, power, DRC/LVS/antenna, IR drop, gl_test result.
Write docs/spec/flow_sweep.md with one table incl. the current main run as baseline. Recommend one config that keeps
≥0.3 ns setup slack (slow) and ≥0.08 ns hold (fast) at its target, or keep 50 MHz if none does. Do not merge any
branch into main. Foreground; while CI runs, wait with a bounded sleep loop on `gh run list` (no pgrep). Reply ≤8
lines.
```

**155.** 16:37

```text
Slow-corner setup slack dropped from +2.68 ns (signoff-v1, run 45553919240) to +0.598 ns on main (feeder, D249). Find
out why, without downloading full GDS artifacts (read single report files as in D277).
1. Extract the top 10 slow-corner setup paths from main's latest green gds run and from signoff-v1's run; show
   start/end points, logic depth, and which are new or longer.
2. If the worst paths go through jspe_feed or the host-leg address mux: propose the smallest fix (e.g. register the
   feeder request or the mux select, one extra cycle on the host/feeder path only), with its effect on the ISS model,
   formal, make equiv ties and engine-visible timing (must be none).
3. Estimate the slack gain with yosys + OpenSTA locally if possible.
Do not change src/ yet. Write the findings as D278 in DECISIONS.md and reply ≤8 lines with the root path and the
proposed fix.
```

**156.** 17:04

```text
Yes. Apply RUN_POST_GRT_RESIZER_TIMING: 1 on a new branch flow-e (from main), push, let gds run. Accept only if: slow
setup ≥ +2.0 ns, fast hold ≥ +0.08 ns, DRC/LVS/antenna clean, precheck pass, gl_test pass. Wait with a bounded loop
(no pgrep). If accepted, merge flow-e into local main and update D278 + ARCHITECTURE/VERIFICATION timing numbers; if
not, record why and leave main as is. Do not push main. Reply ≤5 lines.
```

**157.** 20:17

```text
Last flow attempt for setup margin (D278/D279 context). New branch flow-f from main: RUN_POST_GRT_RESIZER_TIMING 1,
GRT_RESIZER_SETUP_SLACK_MARGIN 2.0, PL_RESIZER_SETUP_SLACK_MARGIN 1.0 (keep hold margins as main). Push; wait with a
bounded loop. Accept only if slow setup ≥ +1.5 ns, fast hold ≥ +0.08 ns, DRC/LVS/antenna/precheck clean, gl_test pass.
If accepted, merge into local main, update D280 + ARCHITECTURE/VERIFICATION numbers; if not, record D280 and keep
main. Also note in D280 the run-to-run placement variance (main +0.598 vs flow-e -0.133 on the same path) and that the
freeze run must be re-checked. Do not push main. Reply ≤5 lines.
```

**158.** 21:50

```text
1. CI: the formal job fails at "Install OSS CAD Suite" on main (and flow branches). Find why (URL/date-stamped
   release, rate limit, disk), fix robustly: pin a known release, cache it with actions/cache, retry on download
   failure. Verify by pushing to a test branch ci-fix and watching verify go green; then merge into local main and
   delete the branch.
2. Delete any large downloaded GDS artifact under /tmp or the repo.
3. Add to CLAUDE.md (public-safe wording): src/ and src/config.json are soft-frozen since D280; changes only for a
   real bug, with a full GDS + GL re-check.
Commit, push main only after verify is green on ci-fix. Reply ≤5 lines.
```

## 2026-12-02 (5 prompts)

**159.** 13:32

```text
Close the remaining verification items. src/ and config.json are soft-frozen (D280): do not change them.
1. Full gate-level suite locally on main's green gds netlist, including tests skipped at GL in CI (make gl-all, 16
   jobs); report pass/fail per test and wall time.
2. 200-seed random regression (randomised payloads, rates, error injection) across all protocol programs in ISS, plus
   20 seeds on RTL; any failure -> root cause, fix in programs/tests only.
3. Functional coverage report: per block cover points (formal covers + cocotb coverage) and per protocol mode (from
   PROTOCOL_MATRIX DONE cells: which have an ISS test, which an RTL test). Write docs/COVERAGE.md with numbers only;
   doc_lint checks its totals.
4. Update VERIFICATION.md numbers.
Foreground only, commit per item, do not push. Reply ≤6 lines.
```

**160.** 15:12

```text
/btw how much longer?
```

**161.** 18:09

```text
Cleanup without behaviour change; src/ and config.json soft-frozen (D280).
1. CI: add the block-level cocotb tests (test/unit, all blocks) to the test or verify workflow so they can't silently
   break again.
2. .gitignore covers build/, sim_build/, __pycache__/, *.pyc, *.fst, test/last*.log, results.xml, build/pioemu-venv,
   [private file]; git rm --cached anything tracked that should not be.
3. [publishing rules] (must be zero).
4. List dead/stale files and docs; remove only clearly dead ones, list the rest for me.
5. Makefile: `make help` lists every target with one line.
6. Consistent naming (Cleo in prose, jspe_ in code); markdown link check across docs/.
7. Makefile: make swtest/test/formal fail immediately with a clear message if .venv is not active (check VIRTUAL_ENV),
   instead of a pytest import error.
Full make swtest + make test after. Commit per item, foreground, do not push. Reply ≤6 lines.
```

**162.** 20:01

```text
Move docs/spec/ROADMAP_V2.md and docs/spec/sram_retry.md into docs/history/ (git mv), fix all links to them, doc_lint
+ link check clean. Keep everything else as is. Commit. Reply ≤2 lines.
```

**163.** 22:02

```text
/goal Follow [private file] rules (reading budget, per-program checks, commit per program; locations in [private
file]) for Family 6 (UART options + LIN, Modbus RTU, DMX512, MIDI, SDI-12, ISO 7816 T=0) only; done when every Family
6 item is DONE with tests or reclassified with a measured reason in PROTOCOL_MATRIX.md
```

## 2026-12-03 (2 prompts)

**164.** 01:26

```text
/btw how much longer till this full goal ends?
```

**165.** 23:50

```text
Fix D294: the assembler's static arming bound can be 1 clock short on slot maps 0x00, 0x24, 0x90, contradicting
docs/spec/ISA.md (timing guarantee section). The bound must be sound (>= true worst case) on every legal SLOTMAP.
1. Derive the exact worst-case fetch latency per slot map from ARCH/ISA and the RTL arbiter; prove the formula against
   an exhaustive sweep of all 256 SLOTMAP values in the ISS (and spot-check RTL lockstep on 0x00/0x24/0x90).
2. Fix jspe_asm.py's bound; add a test that fails on the old formula.
3. Re-run bound checks for every program on all slot maps they claim; any program whose published rate no longer holds
   -> fix the program or correct its published figure (CAPABILITY/PROGRAMS/matrix), never loosen the check.
4. Update ISA.md if the text was wrong. D295. Full make swtest + make test. Foreground, do not push. Reply ≤6 lines.
```

## 2026-12-04 (3 prompts)

**166.** 01:55

```text
/goal Follow [private file] rules (reading budget, per-program checks, commit per program; locations in [private
file]) for Family 7 (I2C options: 10-bit addressing, general call, START byte, multi-controller arbitration + clock
sync, bus recovery, bus-busy/stuck-low detect, SMBus PEC; personalities: EEPROM, register-map sensor) only; done when
every Family 7 item is DONE with tests or reclassified with a measured reason in PROTOCOL_MATRIX.md
```

**167.** 11:30

```text
i2c_ctrl.s default build: make the stretch-timeout event impossible to lose silently when the host drains late —
either wait for TX FIFO room before posting it or guarantee OVR is set and documented; pick the option that fits the
image, add a test for the late-drain case, rerun I2C tests + make test at the final commit. Commit, do not push. Reply
≤3 lines.
```

**168.** 14:35

```text
/goal Follow [private file] rules (reading budget, per-program checks, commit per program; locations in [private
file]) for Family 8 (SPI options: 3-wire, Microwire, TI SSI, multi-CS, daisy chain, 24/32-bit words, active-high CS,
dual SPI at low speed; SPI-flash personality) only; done when every Family 8 item is DONE with tests or reclassified
with a measured reason in PROTOCOL_MATRIX.md
```

## 2026-12-05 (6 prompts)

**169.** 10:55

```text
/goal Follow [private file] rules (reading budget, per-program checks, commit per program; locations in [private
file]) for Family 9 (1-Wire with ROM search + CRC-8, DHT22, DShot150/300/600, SK6812, APA102, IR TX with carrier,
RC5/RC6/Sony RX, PWM/servo/PPM/quadrature/tachometer, HC-SR04, DALI, HDMI-CEC, SENT, Wiegand, I2S at low rate if one
engine can do it) only; done when every Family 9 item is DONE with tests or reclassified with a measured reason in
PROTOCOL_MATRIX.md
```

**170.** 14:17

```text
/btw how much longer?
```

**171.** 18:42

```text
Create docs/ai/PROMPTING_GUIDE.md (public, no private paths, no source names): one table "Do | Don't | Instead | Why
(one line) | Example from this project" covering: rules/handoff in files not prompts (RUN/PLAN/PROGRESS/CLAUDE.local
pattern); point to file paths instead of attaching files or screenshots (paste text logs); "Reply ≤N lines" output
budgets; model split (Opus: planning, design notes, subtle RTL/formal/timing, reviews; Sonnet: pattern-based programs,
cleanup, CI, flow sweeps); effort levels (xhigh only for design notes; avoid max for long outputs); summarise large
specs once into markdown, batch-wise with parallel agents, feed summaries only; markdown over PDF; timeouts on every
long command, no self-matching wait loops, bounded waits; foreground agents; commit per item; /clear between tasks,
one task per session; reading budget with named template files; gates with numeric pass criteria; never loosen a check
to pass; safety nets (equivalence check, CI, planted-failure checks against vacuous passes); chain tests && push;
heaviest work at the start of a usage window. Add a short "Lessons learned" list with 8 concrete incidents from
DECISIONS/PROGRESS (e.g. orphaned background agent, vacuous planted assert, 128k output overrun, venv-less push). Link
it from AI_USAGE.md. ≤150 lines. Commit. Reply ≤3 lines.
```

**172.** 19:01

```text
Makefile: make every recipe that pipes test output (pytest | tail etc.) propagate the real exit status: SHELL :=
/bin/bash and .SHELLFLAGS := -eo pipefail -c (or equivalent), so `make swtest && git push` stops on a failing test.
Prove it: plant a failing test temporarily, show make returns non-zero, remove it. Commit. Reply ≤2 lines.
```

**173.** 20:10

```text
Read-only SDC correctness review (no edits to src/ or config): find the SDC/timing constraints the flow actually used
for main's green gds run; check clock definition, uncertainty/derate, input/output delays vs the Tiny Tapeout mux/pad
path, false/multicycle paths (each must be provably safe), reset sync path. Write docs/spec/sdc_review.md: each
constraint, status (correct / optimistic / pessimistic), risk. Commit. Reply ≤5 lines.
```

**174.** 20:28

```text
Fix the stale docs from sdc_review.md: D119 (flow has ±5% derate), VERIF_PLAN (inputs constrained at 4 ns),
ARCHITECTURE.md §9 (current run 46595517421, +0.598 ns, plus the slew caveat and the 48 MHz demo clock). doc_lint
clean. Commit. Reply ≤2 lines.
```

## 2026-12-06 (1 prompt)

**175.** 16:30

```text
Slew fix attempt (config-only, soft-freeze exception; record as the next D-number). Context: docs/spec/sdc_review.md,
D277-D280. The worst setup path in run 46595517421 has a 3.15 ns slew vs the 2.507 ns library max, so its +0.598 ns
slack is extrapolated.
1. Check whether that run's metrics counted slew violations and why design repair missed it (read single report files
   via range requests; never download full GDS artifacts).
2. On branch flow-g (from main) set the post-GRT design-repair slew/cap margins so routed slew is repaired; push; wait
   with a bounded loop (no pgrep).
3. Accept only if: zero slew/cap violations, slow setup >= +0.5 ns with every cell inside its table, fast hold >=
   +0.08 ns, DRC/LVS/antenna/precheck clean, gl_test pass.
4. If accepted: merge the config into main, move tag rtl-freeze to that commit (git tag -f, push --force for the tag
   only), update ARCHITECTURE/VERIFICATION numbers. If not: keep main and the tag, document the caveat and a 48 MHz
   rated clock in ARCHITECTURE/VERIFICATION.
Delete branch flow-g at the end. Foreground only. Reply ≤5 lines.
```

## 2026-12-07 (12 prompts)

**176.** 11:13

```text
Top priority: main no longer builds. TT gds action now pulls PDK e73adb4; the IR-drop step reports the SRAM macro
power pins unconnected (also fails on tag rtl-freeze's own 12-05 run). Sign-off was on PDK 89d42ee.
1. [publishing rules] (check the ttihp-verilog-template upstream: workflow files, action versions, recent
   commits/notes). If the template changed, sync our workflow files with it.
2. Diff the SRAM macro views (LEF pins, liberty, CDL, GDS pin names) between PDK 89d42ee and e73adb4; find why the
   IR-drop step sees unconnected supplies (pin names, PDN_MACRO_CONNECTIONS, pdn_cfg.tcl straps, D128-D130).
3. Fix in config/PDN only (src RTL untouched) on branch pdk-fix; push; bounded wait (no pgrep). Accept only if the
   full gds workflow is green on the PDK TT will use: IR drop, DRC, LVS, antenna, precheck, gl_test; record setup/hold
   per corner and the slew count.
4. If accepted: merge to main, move tag rtl-freeze to that commit (force-push the tag only), update
   ARCHITECTURE/VERIFICATION numbers, D-number it. If the right answer is pinning the PDK, show evidence that TT
   builds with that version.
Never download full GDS artifacts (range requests only). Foreground only. Reply ≤6 lines.
```

**177.** 13:01

```text
Resume
```

**178.** 13:04

```text
Resume
```

**179.** 14:06

```text
/goal Track B (branch track-b, this worktree <workdir>/<worktree>): follow [private file] rules (reading budget,
per-program checks, commit per program; locations in [private file]) for Family 11 (UPDI, SWIM, BiSS-C/SSI encoder,
HX711, SAE J1850 VPW/PWM, Profibus-DP UART layer, S/PDIF TX, SD card SPI mode, MAX7219/TM1637, step/dir) plus can2b.s
separate TXD/RXD pins for a CAN transceiver; add matrix rows first; done when every item is DONE with tests or
reclassified with a measured reason in PROTOCOL_MATRIX.md
```

**180.** 14:07

```text
New rules in [private file]: [private note removed]; another session (track-b) runs in parallel in
<workdir>/<worktree> — never touch that worktree; D-numbers below D500 are yours.
```

**181.** 16:15

```text
/btw how long is this goal?
```

**182.** 16:24

```text
Rate the clock at 50 MHz again (worst path now clean, +1.752 ns slow; 48 MHz stays the TT demo default). Update
ARCHITECTURE/VERIFICATION/README/D370 accordingly. Then check the confirming gds run on main.
```

**183.** 19:26

```text
/btw how long has make test run? and how long will it run?
```

**184.** 20:56

```text
A merge of origin/track-b into main is in progress with conflicts in PROGRESS.md and docs/DECISIONS.md. Resolve:
DECISIONS — keep every entry from both sides, ordered by D-number, no duplicates or renumbering; PROGRESS — keep both
sides' entries, newest status lines merged. Check no other conflict markers remain (git diff --check, grep '<<<<<<<').
Run doc_lint and the targeted tests for files touched by track-b (smoke only, under the lock). Commit the merge, push
main. Reply ≤3 lines.
```

**185.** 21:02

```text
Track B, branch track-b, never touch src/, config, MEMMAP, ISS core, assembler or main. Load rules in [private file]
(lock, 12 jobs). Terse.
1) Read-only facts for [...], written to [private file]: the real pin side and current SRAM location from config.json
   and the last gds run's DEF summary (range reads only); every IHP sg13 SRAM macro in the PDK LEFs with size/area.
2) Build the 10BASE-T RX verification kit (test side only): sw/tests/eth_rx_stim.py — Manchester waveform generator at
   10 Mbit/s with preamble/SFD, NLPs between frames, TX clock offset +/-100 ppm, edge jitter up to +/-13.5 ns,
   glitches, idle gaps; golden frames (ARP request/reply, UDP, minimum 64 B, long frame for truncation, bad CRC, runt,
   misaligned/dribble bits); a pure-Python reference RX decoder; pytest for the kit itself. Keep the chip-side
   interface abstract (one RXD pin sampled by the simulator), so [...] can bind it.
3) Commit, push track-b, reply <=6 lines with file paths and the API.
```

**186.** 21:43

```text
Phase 1 plan, READ-ONLY until I reply OK. Decisions already made by me: (a) Ethernet 10BASE-T RX in hardware;
organizer confirmed the Pmod may carry magnetics, connector and analog line driver/receiver, chip does Manchester,
framing, CRC — document external parts; Ethernet pins TXP=uio[0], TXN=uio[1], RXD=uio[2] (fix info.yaml). (b)
single-macro branch-target prefetcher so the pin only selects between prefetched words (remove pin->arbiter->SRAM from
the same-cycle path); (c) no second macro; (d) floorplan: all signal pins are on the top edge and the SRAM is
bottom-left ([private file]) -> move the macro to bottom-centre so engines sit between the top pins and the macro,
keeping the D370 power-grid scheme; (e) Ethernet scenario clock 40 MHz: TX via feeder at 2 clk/half-bit, RX dual-edge
sampler. All new features default-off.
Context: main fd8eea9 (Family 11 merged), rtl-freeze dc6012e, 50 MHz rated (+1.752 ns slow), PDK e73adb4. [...] built
the RX test kit on track-b: sw/tests/eth_rx_stim.py, docs/spec/eth_rx_kit.md (API:
Line(ppm,jitter,pattern,seed,max_len).frame()/.nlp()/.wave(); decode(); check()). [publishing rules]. Reuse existing
scripts. Load rules in [private file] (lock, 12 jobs).
Produce [private file] (<=150 lines, tables): 1) STA top 10 paths of run 47801658442 (range reads) confirming the path
through jspe_arb/SRAM; 2) RX block list with interfaces, registers, events, MEMMAP RX region, truncation/error flags,
ISS model changes, formal properties, cocotb tests bound to [...]'s kit; 3) prefetcher design: buffers, arbiter slot
use, new arming-bound formula vs D297, ISS/formal changes, expected slack gain; 4) floorplan config change; 5)
day-by-day order 8-12 Dec with a sampler-only GDS branch on day 1; 6) equivalence strategy (features off =
rtl-freeze); 7) anything [...] must add to the kit. Then reply <=10 lines and wait for OK.
```

**187.** 21:43

```text
Next, on track-b (never touch src/, config, MEMMAP, ISS core, assembler, main):
A13: .github/workflows/freeze.yaml — on pushes to main only, fail if src/ or src/config.json differ from tag
rtl-freeze (other branches like rtl-v2 must not be blocked). Test the logic locally with git diff against the tag.
A1: sigrok decoding of every protocol family that sigrok supports: generate RTL waveforms from existing cocotb tests
(VCD), convert pins, run sigrok-cli decoders, compare payloads with each test's expected data; results table
docs/SIGROK.md (family, decoder, cases, pass/fail, notes) and a make target. If sigrok-cli is missing, stop and tell
me the install command. Root-cause failures (program vs model vs decoder limit). Heavy runs under the lock.
Commit, push track-b, reply <=6 lines.
```

## 2026-12-08 (8 prompts)

**188.** 01:38

```text
OK. Q1: rate 50 MHz default; ~57 MHz with the prefetcher on, signed off by a second STA run using case analysis on its
mode bit; document both. 6k um2 approved.
First: merge origin/track-b into main (A13 freeze.yaml + A1 sigrok), resolve conflicts keeping both sides, doc_lint,
push main. Note the freeze guard: when rtl-v2 later merges, move tag rtl-freeze in the same step so main stays green.
Then execute [private file] on branch rtl-v2 from main: day 1 push gds-smp and gds-fp in parallel; then RX blocks
(bound to [...]'s kit, tests RX1-RX9), reverse path, ISS model, prefetcher, floorplan. Industry-grade RTL, default-off
features, smoke tests per block, milestone batches under the lock (12 workers) with all failures collected in
build/triage.md and fixed as one batch. Commit per block; push rtl-v2 at milestones only. Report <=8 lines at each
milestone with gate status and both GDS branch results.
```

**189.** 01:38

```text
Next on track-b:
A5 rules (public, docs/FLEXIBILITY_TRIAL.md): pool of 25 protocols Cleo has NOT implemented, each with a sigrok
decoder or a cited spec; draw = 5 protocols using a public randomness beacon round at a fixed future time (17 Dec 2026
12:00 UTC), procedure + script sw/trial/draw.py that takes the beacon value and is deterministic; pass criteria (ISS +
RTL + gate level + sigrok, no warnings), time box 72 h from the draw, no redraws, any failure reported as-is. Commit +
push track-b now so the rules are public before the draw.
A3 setup (ISS first): margin/shmoo framework for UART RX: sweep bit-period offset and sample phase, mark pass/fail,
overlay the assembler's proven arming bound and the derived theoretical boundary, output an SVG + table in
docs/MARGIN.md; then CAN and SPI target if time. Heavy runs under the lock.
Reply <=6 lines.
```

**190.** 12:01

```text
Approve +10.7k um2 for the prefetcher, time-boxed: it must be fully green (formal both modes, 256-map timing sweep,
integration GDS incl. the 57 MHz case-analysis check, gate level) by 13 Dec; if not, remove it from rtl-v2 and ship RX
only (rated 50 MHz) — record the outcome as a D-number. Keep RX untouched by prefetcher work (separate commits so it
can be reverted cleanly). Continue: commit the parked prefetcher code, run the plan, milestone batches under the lock,
push rtl-v2 at milestones. Report <=8 lines at the next milestone.
```

**191.** 12:02

```text
Next on track-b:
1) Family 12 — ONLY protocols NOT in the A5 trial pool (check docs/FLEXIBILITY_TRIAL.md first; pool protocols must not
   be touched before the 17 Dec draw). From [removed] section 2, take the remaining non-pool items; for each: matrix
   row first, then program + ISS tests vs a reference model + bounds + lint, commit per program. List which candidates
   were skipped because they are in the pool.
2) A3: add CAN margin to docs/MARGIN.md (bit-period offset x sample point, with SJW resync), same method as UART/SPI.
Follow RUN.md + [private file] rules, D-numbers from D500, heavy runs under the lock. Push track-b at the end. Reply
<=6 lines.
```

**192.** 14:51

```text
Next on track-b (same rules: never touch src/, config, MEMMAP, ISS core, assembler, main; RUN.md + [private file];
D-numbers from D500; heavy runs under the lock):
1) Fix can2b.s margin (D520 open): find why the measured window (-1.2..+2.3 % at 70 % SP) is narrower than theory
   (-2.1..+2.6 %) — sample-point placement, SJW resync handling, hard-sync on SOF, or edge-detection latency vs the
   arming bound. Change only the program (and its tests); target the theoretical window within 0.3 %. Re-run the CAN
   margin sweep + CAN ISS tests + CAN RTL tests; update MARGIN.md and the header with measured numbers.
2) sigrok checks for the new Family 11/12 programs that have a sigrok decoder; add rows to docs/SIGROK.md; root-cause
   any failure.
3) Do not touch held biphase-mark protocols or any pool protocol before the 17 Dec draw.
Commit per item, push track-b at the end. Reply <=6 lines.
```

**193.** 20:12

```text
Next on track-b (light work only; [...] needs the heavy lock soon; no make swtest/mutate/gl locally).

1) docs/MARGIN.md: add one line stating the supported CAN sample-point range (e.g. 60–90 %) and that points below 30 %
   are out of scope; link D-number for the SJW change.
2) A5 trial dry run: run sw/trial/draw.py against a past drand round (any round, NOT 34901812) and check end-to-end:
   the 5 drawn names resolve to PROTOCOL_MATRIX rows, the 72 h checklist in docs/FLEXIBILITY_TRIAL.md is complete (ISS
   + RTL + GL + sigrok + log entry per protocol), and a results table template exists. Fix gaps. Do not write any pool
   or held biphase-mark protocol code.
3) A10 log index: docs/LOG_INDEX.md mapping every claim number in README/docs (coverage %, formal counts, sigrok
   350/362, margin windows, mutation score) to the exact CI run or log file that proves it. Flag any claim with no
   source.
4) A12 devcontainer: .devcontainer/ that builds the venv + pinned OSS CAD Suite tarball (D281); verify only with a dry
   config check, don't build the image locally.

Commit per item, push track-b at the end. Reply <=6 lines with any unsourced claims listed.
```

**194.** 22:45

```text
/ultrareview
```

**195.** 23:23

```text
Yes, go ahead. [...] is only watching CI; use the lock for anything heavy.

1) Nit 1 is not a nit until proven: add the arbitration test FIRST. Cases: (a) fast node vs slow node arbitrating at
   the edge of the supported window, (b) longest frame (max stuffing) with one early edge at a field start followed by
   a slow sender. If either fails, fix can2b.s (late edges must still resync after an early one) and re-run the margin
   sweep under the lock. If both pass, note it in DECISIONS with the test name.
2) Fix nits 2-4 and the duplicate helper as you proposed. Document G5 use in the listen-only SJW build header + docs.
3) Log SVG/devcontainer file types as an allowed exception in DECISIONS.md.
4) Then continue the earlier plan: PR track-b -> main (freeze guard green, no src/ or config.json changes, merge only
   when all checks green), then overnight:
   [private note removed] make mutate -j 12
   Results + surviving mutants with one-line reasons in docs/MUTATION.md.
5) Report the LOG_INDEX unsourced-claims list.
Commit per item. Reply <=6 lines.
```

## 2026-12-09 (5 prompts)

**196.** 10:03

```text
Decision: remove the prefetcher now (D438). Ship RX only at 50 MHz.

1) Revert all pfm commits on rtl-v2 (keep RX, D434 pad exclusion, D436 wire-length buffering). Remove the pfm
   pin/mode, unit_pfm tests, 57 MHz case-analysis step, and pfm docs; record D438 with the numbers from your G1
   report.
2) make equiv must pass against gold dc6012e (pfm gone = equivalence should hold for non-RX logic; document any
   RX-only differences).
3) Push and run gds/verify/test on rtl-v2. Pass = slow setup >= +0.5 ns at 50 MHz on LibreLane rc1, hold/slew/cap/DRC
   clean, precheck + GL green. Record the rc1 slack vs the old +1.75 ns.
4) If setup < +0.5 ns: report the worst path and stop; do not start new flow experiments without my OK.
5) If green: run GL locally under the lock, then reply with the <=8-line G1 milestone report. Don't merge to main yet
   (Gate 2 is 16 Dec, after /ultrareview).
```

**197.** 10:03

```text
Write a 10-line handoff of open items into [private file] (no commit, it's private)
```

**198.** 10:04

```text
Read [private file] handoff first. Work on track-b, PR to main when done (same rules as PR #1).

1) Fix the 8 stale claims in README and VERIFICATION.md listed in docs/LOG_INDEX.md.
2) For each unsourced claim (695 slow tests, RND2 17 400+60, GL 82/82, 3.0 M full-chip clocks, 250-seed lockstep,
   flop-build GL 45/45, ~5.7 M tokens, "40 of ~120 decisions"): link the CI run/log that proves it, or re-run to get
   one, or delete/soften the claim. No unsourced numbers may stay in public docs.
3) Note in README: rated 50 MHz; prefetcher was tried and removed (one line, link D438 once [...] records it — leave a
   TODO if not yet).
4) Fresh-clone check: clone main into /tmp, follow README setup exactly, run the quick test target under the lock. Fix
   any README step that fails.
Commit per item. Reply <=6 lines.
```

**199.** 10:29

```text
Decision: keep the token table in AI_USAGE.md, labelled "self-reported (local logs)".

1) Wait for PR #2 checks; merge only when all green + freeze guard green.
2) Make the deleted claims provable instead of lost: add .github/workflows/full.yaml (workflow_dispatch + weekly
   schedule) that runs swtest-all, rnd (ISS) and rnd-rtl, and gl-all, sharded across matrix jobs so each stays under 5
   h. Reuse the cached pinned OSS CAD Suite (D281). Each job uploads a short summary artifact (pass/fail/skip counts
   only, no GDS).
3) PR it to main, trigger it once, and when it finishes restore the strongest deleted claims (RND seed count, GL
   totals, full-chip clocks) with links to that run in LOG_INDEX. Only the numbers the run actually shows.
4) While it runs: P12 mode coverage — every row in PROTOCOL_MODES has at least one test that exercises it; list
   uncovered rows and add tests (ISS level, targeted runs only).
Commit per item. Reply <=6 lines.
```

**200.** 12:49

```text
/btw how long till this task ends?
```

## 2026-12-10 (16 prompts)

**201.** 00:47

```text
Laptop crashed; your last command (make gl-fetch) was interrupted. Do NOT use gl-fetch: it downloads the whole
tt_submission artifact (forbidden). Get the rtl-freeze netlist by range-reading only the netlist member of the
artifact zip, as done before.

[...] independently saw the same X: 10 lockstep divergences ("got X") in I2C-target tests and
test_dbg_r2_swd_host_to_dp on run 47765044466. You own this bug; [...] won't touch it.

1) First, one line: gds#71 result on ab5abb0 (slow setup slack at 50 MHz, hold/slew/cap/DRC, precheck).
2) Is the X new on rtl-v2 or also on rtl-freeze? (same tests, GL, under the lock)
3) Decide real vs simulation artefact: re-run the failing GL tests with random register init (several seeds). If
   results differ between seeds, it's a real bug: silicon starts with random values.
4) If real: reset the engine registers that can be read before written (control state must always have reset), or
   prove with a formal check they're written before read. Smallest RTL fix on rtl-v2 only; equiv vs dc6012e must still
   pass except documented ties.
5) Record a D-number. Then continue to the G1 report.
Reply <=8 lines.
```

**202.** 00:47

```text
Laptop crashed; your background watch died. PR #5 CI is green (verify#64, test#121, docs#139).

1) Merge PR #5, then PR #4 (p12-modes), only when each PR's checks + freeze guard are green.
2) Re-trigger full on main. Restore claims only from a run whose own job results are clean (no failures hidden in
   counts).
3) The GL "got X" divergences belong to [...] now. Don't investigate; in LOG_INDEX mark the GL claim "pending [...]
   fix" if the rerun still shows them.
4) Never use make gl-fetch (whole artifact).
Reply <=6 lines.
```

**203.** 10:32

```text
/ultrareview
```

**204.** 10:32

```text
Decisions:
- Merge PR #6 now (claims come from clean jobs). GL stays "pending" until [...]'s random-init PR lands; then re-run
  full and restore GL.
- Yes, change full.yaml GL jobs to fetch only the netlist (range-read the member, same method [...] uses) instead of
  make gl-fetch.

New ownership: A4 interop is yours now (no src/ changes).
1) OpenOCD talking JTAG and SWD to the Cleo programs on RTL sim via a bridge (remote_bitbang or similar): read IDCODE,
   read/write memory. Add as tests + docs/INTEROP.md.
2) USB/IP low-speed: Linux usbip attaches to the Cleo USB device program on the ISS first, then RTL sim if time
   allows; enumerate and list descriptors.
Heavy sims under the lock; targeted tests only. Don't touch pool or held biphase-mark protocols before the 17 Dec
draw.
Commit per item, PR to main. Reply <=6 lines.
```

**205.** 12:04

```text
Decisions:
- config.json: remove the stale DESIGN_REPAIR_MAX_WIRE_LENGTH 500 line (+ update its D082 comment to point to D436).
  Re-run GDS on rtl-v2; result must match (same slack +2.059 ns +/- noise, 0 slew). Record in D440.
- Gate 2 is pulled in to 13 Dec, not 16.

Next, in order:
1) GL random-init (from my last prompt, not done yet): seeded random init of all flops + SRAM contents + SRAM read
   register, seed printed, default ON for GL. Small branch from main, PR to main (test-only, freeze guard green),
   cherry-pick to rtl-v2. Then ask [...]'s full.yaml rerun to show 0 X.
2) Gate 2 on 13 Dec: when CI on rtl-v2 (verify, test, gds, precheck, GL) is green, PR rtl-v2 -> main, move rtl-freeze
   + freeze guard in the same PR. Tell me before merging.
3) Then Ethernet RX -> Linux ARP via TAP on RTL sim (heavy under the lock).
Reply <=8 lines per milestone.
```

**206.** 12:05

```text
Decisions:
- Yes, fix the WAIT failure in swd_dp.s: WAIT must follow ADIv5 (host retries, sticky/ABORT handling correct) so
  OpenOCD recovers. Add a test that forces WAIT on the slowest host and passes with OpenOCD. Time-box: today.
- USB 4.9 s of 5 s: document as RTL-sim speed only (real silicon answers in us); keep the RTL kernel test using the
  test client.

1) WAIT fix + test, then merge PR #7 when all checks + freeze guard are green.
2) Write a 10-line handoff into [private file] (you are at 62% ctx), then tell me so I can /clear you.
Reply <=6 lines.
```

**207.** 14:27

```text
Write a 10-line handoff into [private file] now: PR #7 state, which CI runs are pending (ids), open items. Then stop.
```

**208.** 14:29

```text
Read the handoff in [private file]. Merge PR #7 when verify (48493463481), test, interop and freeze guard are all
green. Don't start heavy local runs ([...] is running gl-all under the lock). After merge: wait for [...]'s gl-rand
PR, then update full.yaml to run GL with GL_RAND=1 (3 seeds) plus a separate GL_RAND=0 job, re-trigger full on main,
and restore the GL claim with both numbers in LOG_INDEX. Reply <=6 lines.
```

**209.** 18:43

```text
Yes, with this order:
1) Resolve the DECISIONS.md conflict on gl-rand yourself (merge main in, keep both sides' lines in D-number order).
   Merge PR #8 when test + unit + docs are green; confirm freeze guard green on the merge push.
2) Don't dispatch full on main: [...] owns that (PR #9).
3) Full GL on rtl-v2 must run in CI, not locally: after [...] merges PR #9, merge main into rtl-v2 (brings full.yaml),
   then dispatch full.yaml on rtl-v2 with the netlist from gds#72 (48488557905). Pass = 0 failures with GL_RAND=1 x 3
   seeds.
4) Then open the Gate 2 PR (rtl-v2 -> main, rtl-freeze + freeze guard moved in the same PR). Tell me before merging;
   target 13 Dec.
Reply <=8 lines.
```

**210.** 18:43

```text
Don't touch [...]'s gl-rand branch: [...] resolves PR #8's conflict and merges it.
Your PR #9 design is right: GL_RAND=0 job non-blocking but its result reported in the summary and LOG_INDEX, never
hidden.
1) When PR #8 is merged, update PR #9 from main, merge when green.
2) Dispatch full on main (netlist dc6012e for now). Restore the GL claim in LOG_INDEX/VERIFICATION with both numbers:
   GL_RAND=1 (3 seeds) and GL_RAND=0 (X start-up, 10 known pessimism cases, D439/D441).
3) After Gate 2 (~13 Dec) the full.yaml default netlist must switch to the new main GDS run; leave a TODO in
   full.yaml.
Reply <=6 lines.
```

**211.** 23:14

```text
Write a 10-line handoff into [private file] (Gate 2 plan, run ids, open items), then stop.
```

**212.** 23:16

```text
Read the handoff in [private file]. PR #9 is already merged on main (1458370), and full run 48577990493 passed GL
165/165 x 3 seeds on main.
Rule: never merge a PR with checks still pending (PR #8 merged with swtest pending; it passed later, but don't
repeat).
1) Merge main into rtl-v2, then dispatch full.yaml on rtl-v2 with the netlist from gds#72 (48488557905). Pass = 0
   failures with GL_RAND=1 x 3 seeds; report the GL_RAND=0 result too.
2) If green: open the Gate 2 PR (rtl-v2 -> main) with rtl-freeze + freeze guard moved in the same PR, and the
   full.yaml default netlist switched to the new run ([...] left a TODO). Do NOT merge; tell me when it's open so I
   can run ultrareview.
Reply <=8 lines.
```

**213.** 23:16

```text
Yes, merge PR #10 when all checks are green (none pending) and freeze guard passes.

Next, light work while [...] runs Gate 2 (no heavy local runs):
1) Write-up skeleton (A11): docs/WRITEUP.md with headings only + 1-line intent per section: what Cleo is, why,
   architecture, ISA, verification evidence (link LOG_INDEX), interop, Ethernet RX, decisions that failed (prefetcher,
   floorplan, flow experiments), AI usage, limits. No numbers yet: numbers get filled after content freeze from
   LOG_INDEX.
2) List every diagram/figure in docs that still shows the prefetcher or old flow numbers; don't edit RTL docs owned by
   [...], just list them in PROGRESS for after Gate 2.
PR to main, commit per item. Reply <=6 lines.
```

**214.** 23:25

```text
Yes: move rtl-freeze to the Gate 2 PR head right before I merge, after ultrareview. First create tag rtl-freeze-v1 on
the old freeze commit (dc6012e) so history keeps both, and record both in DECISIONS. Make sure every citation of the
renumbered D442/D443 is updated (doc_lint clean).
Continue: when full 48608906344 + rtl-v2 CI are green, commit the full.yaml netlist switch + docs, open the Gate 2 PR,
don't merge. Tell me when it's open.
Reply <=8 lines.
```

**215.** 23:25

```text
Yes, merge PR #11 when all checks are green (none pending).
After Gate 2 merges (I'll tell you), your next items are: docs/info.md datasheet numbers from the new main GDS run,
and the 3 block diagrams updated with the Ethernet RX block. Don't start them before Gate 2 (avoid conflicts with
[...]). Until then: idle is fine.
Reply <=3 lines.
```

**216.** 23:56

```text
The rtl-freeze-g1 tag push triggered gds#73, verify#77, test#136 on dc6012e (already verified). They're holding the
runners: full 48608906344 is stuck queued behind them.
1) Cancel runs 48610262160, 48610261938, 48610261888 now.
2) Small PR to main (workflow files only, no src/): gds/verify/test/full/interop/docs ignore tag pushes (tags-ignore:
   ['**'] or branches-only push filters), so the Gate 2 rtl-freeze move doesn't re-run CI. Freeze guard keeps working
   (check it). Merge when all checks green, none pending.
3) Then continue: full + rtl-v2 CI green -> Gate 2 PR open, not merged. Tell me.
Reply <=6 lines.
```

## 2026-12-11 (1 prompt)

**217.** 11:33

```text
Laptop was shut down; your watchers died. State now: full 48608906344 passed (you reported it). PR #12's gds#74 was
CANCELLED after 7h19m, so its gl_test check will never finish.
1) Re-run gds (and gl_test) on PR #12. Don't merge with any check pending. If the rerun is again far slower than ~1h,
   find out why (runner queue, step that hangs) and report before retrying again.
2) When #12 is green: merge, confirm freeze guard on main, merge main into rtl-v2, open the Gate 2 PR (not merged).
   Tell me when it's open so I can run ultrareview.
Reply <=6 lines.
```

## 2026-12-14 (2 prompts)

**218.** 22:08

```text
I was away; status now (14 Dec): PR #12's gds#74 rerun completed successfully (7h05m total), all #12 checks green.
Scheduled full#5 on main passed 13 Dec. Gate 2 slipped past 13 Dec; new target: PR open tonight, merge 15 Dec.

1) Merge PR #12 (verify all checks green, none pending), confirm freeze guard on main.
2) gl_test in the gds workflow is now ~6h on slow runners and will hit GitHub's 6h job limit. Shard it into a matrix
   (GL_SHARD=k/n, e.g. n=4) with timeout-minutes per shard, plus a summary job that fails if any shard fails. Small PR
   to main, workflow files only. Merge when green.
3) Merge main into rtl-v2, open the Gate 2 PR (rtl-v2 -> main), don't merge. Tell me when it's open.
Reply <=6 lines.
```

**219.** 22:09

```text
Status: Gate 2 PR opens tonight, merge ~15 Dec. The A5 draw is 17 Dec 12:00 UTC (17:30 IST), with or without Gate 2.
Before the draw, light work only, no RTL docs owned by [...]:
1) A5 readiness check: re-run the trial dry run (past drand round, not 34901812) end to end on current main; confirm
   the 72h checklist, results template, and that ISS+RTL+GL+sigrok commands for a new protocol all work on main today.
   Fix gaps.
2) Prepare a pre-filled per-protocol work folder template (program stub, ISS test stub, RTL test stub, sigrok case
   stub) so each drawn protocol starts in minutes.
PR to main, merge when green (none pending). Reply <=6 lines.
```

## 2026-12-15 (12 prompts)

**220.** 00:10

```text
/ultrareview
```

**221.** 08:06

```text
/ultrareview 15
```

**222.** 08:15

```text
/ultrareview
```

**223.** 08:59

```text
Approved: Gate 2 merge, with these conditions in order:
1) Fix my [private file]: replace the [private note removed] line with the D447 truth (tie check removed; a_quiet
   proof covers the ties).
2) Replace the VERIFY_RUN placeholder once verify on the head is green; push.
3) Wait until ALL checks on #15's final head are green, none pending. If any src/ file differs from 451bfdc, stop and
   tell me (GDS must re-run).
4) Create tag rtl-freeze-v1 on dc6012e if missing; move rtl-freeze to the final head; push both tags.
5) Merge #15 (merge commit, not squash). Confirm the freeze guard passes on main after the merge.
6) Record Gate 2 in DECISIONS/PROGRESS (final head, GDS run 49389605957, GL 167/167, timing +2.059 ns).
7) Write a 10-line handoff into [private file], then stop.
Reply <=8 lines.
```

**224.** 13:53

```text
Delete the merged branches rtl-v2, ci-no-tags, ci-gl-shard, gate2-record. First: git checkout main && git pull. For
each, confirm it's fully merged into origin/main (git branch -r --merged origin/main) before deleting it, locally and
on origin. Don't touch track-b, main, or any tag. Reply with the list deleted, <=3 lines.
```

**225.** 14:03

```text
Gate 2 is merged into main (dd4c114; rtl-freeze 2387fee; GDS run 49389605957; GL 167/167). Pull main first.
1) docs/info.md: replace all area/slack/test-count numbers with the Gate 2 GDS run 49389605957 + full run results;
   cite them in LOG_INDEX. Also fix LOG_INDEX row 26 (old doc_lint run id).
2) The 3 block diagrams: add the Ethernet RX block (sampler, RX, CRC, memory path, host regs 0x20-0x24); no prefetcher
   anywhere.
3) Confirm full.yaml's default netlist is the Gate 2 GDS run.
PR to main, merge when all green, none pending. Reply <=6 lines.
```

**226.** 14:22

```text
Read the handoff in [private file]. Gate 2 is merged (main dd4c114, rtl-freeze 2387fee). No src/ changes from now on
unless a real bug.

Next: Ethernet RX -> Linux ARP over TAP on the RTL sim (time-box: 17 Dec end of day).
Loop: Linux arping on tap0 -> bridge script -> Manchester waveform on RXD in the cocotb RTL sim -> Cleo RX hardware ->
host reads the frame over the UART link -> host builds the ARP reply -> Cleo TX program (eth_tx.s) drives TXP/TXN ->
bridge decodes -> tap0 -> Linux ARP table shows Cleo's MAC.
- Run it in CI like the usbip job (runners have sudo for the TAP device); locally only targeted runs under the lock,
  no sudo locally.
- Add a CI job + docs/INTEROP.md row; cite the run in LOG_INDEX.
- If the sim is too slow for Linux's ARP timeouts, say so and use a test client instead (same as USB), documented.
Commit per step, PR to main, merge when all green, none pending. Reply <=8 lines.
```

**227.** 19:59

```text
Raise swtest's timeout-minutes to 150 in verify.yaml now (not conditional): slow runners take ~2h. Put it in PR #18
(CI file only, no src/), note it as D452. Merge #18 only when every check is green (conclusion success, none pending),
merge commit. Then reply <=6 lines with the ARP result (run id, what Linux saw) and stop.
```

**228.** 19:59

```text
Decisions on your 3 open points; you own all three. Start after [...]'s PR #18 (ARP over TAP) merges, to avoid README
conflicts:
1) README:237: Ethernet RX + Linux ARP over TAP are now claimed; link INTEROP and the ARP CI run ([...] will report
   the id).
2) README/VERIFICATION: replace citations of 48488557905 with the Gate 2 run 49389605957 everywhere (same src/, same
   numbers).
3) ethernet_concept.jpeg is wrong for Cleo (no MAC+RMII PHY chip): replace with a correct figure. Chip = MAC + digital
   PHY (Manchester, framing, CRC) on-chip; Pmod = magnetics, RJ45, line driver/receiver only; pins TXP=uio[0],
   TXN=uio[1], RXD=uio[2]. If you can't make a clean figure, remove it and the references.
PR to main, merge when every check is green (success, none pending). Then write a 10-line handoff into [private file]
for the A5 trial and stop.
Reply <=6 lines.
```

**229.** 23:41

```text
PR #18 is merged (main e7ed0a9). ARP evidence: CI run 49590575074 (interop / arp job, on main after merge); PR run
49504582209 has the same result. Linux ip neigh showed 198.18.7.2 lladdr 02:c1:e0:00:00:02 REACHABLE; arping got a
unicast reply.
Go: do your 3 items (README claim + link, Gate 2 run citations, the corrected Ethernet figure). You also own any other
old diagrams/flow figures listed in PROGRESS ([...] won't touch them).
PR to main, merge when every check is green (success, none pending). Then write the A5 trial handoff into [private
file] and stop.
Reply <=6 lines.
```

**230.** 23:42

```text
Write a 10-line handoff into [private file], then stop.
```

**231.** 23:49

```text
Read the handoff in [private file]. Main is e7ed0a9, rtl-freeze 2387fee, no src/ changes unless a real bug. Old
diagrams/flow figures belong to [...] now; don't touch them.

Your sign-off extras, in this order, each time-boxed; all heavy work in CI (never a local flow run):
1) A8 power (1 day): activity-based power for 3 scenarios (idle, UART+SPI busy, Ethernet RX) from sim VCD/SAIF into
   OpenSTA on the Gate 2 netlist + SPEF, slow/typ corners. Report table in docs/POWER.md vs the flow's 10.86 mW.
2) A7 SDF sim (1 day): back-annotated GL sim at the slow corner, 50 MHz, for 5-10 representative tests (reset, UART,
   SPI, CAN, Ethernet RX). If the simulator's SDF support is too limited, say exactly what it can and can't check, and
   document.
3) [...] netlist equivalence (1 day): post-route netlist vs RTL with yosys/eqy (SRAM macro black-boxed, IHP cell
   models). If full proof doesn't close, partition and report what's proven + what relies on GL lockstep sim instead.
Each: CI job or run id cited in LOG_INDEX, a D-number, PR to main, merge when every check is green. Target all three
done by 20 Dec (content freeze 21 Dec).
Reply <=8 lines per item.
```

## 2026-12-16 (12 prompts)

**232.** 09:07

```text
Write a 10-line handoff into [private file], then stop.
```

**233.** 09:53

```text
check sdf run 49697313039
```

**234.** 09:54

```text
Light task today, then stop: build a private submission checklist so nothing is missed in January. Read [private file]
(the rules notes, checklist.md, RUN.md) and the Tiny Tapeout submission requirements already in the repo (info.yaml,
precheck). Write [private file] (gitignored): [publishing rules], owner, status (done/todo), and the source line for
each requirement. Flag anything the rules require that we don't have. Reply <=6 lines.
```

**235.** 10:04

```text
Read the handoff in [private file]. Main 0a2ec43, rtl-freeze 2387fee; no src/ changes unless a real bug. [...] runs
the A5 trial 17-20 Dec: don't touch trial files or pool protocols.

1) CI hardening (today): test#155 failed because apt returned 403 installing iverilog. Make every workflow use the
   pinned cached OSS CAD Suite (D281) instead of apt. PR, merge when all green.
2) Write-up technical half (16-19 Dec): fill docs/WRITEUP.md sections architecture, ISA, RTL, Ethernet RX,
   timing/sign-off (STA, SDF, power, netlist equivalence), verification, "what we tried and removed". Every number
   from LOG_INDEX with run id. Plain, short, tables.
3) Also write docs/LIMITS.md: everything NOT claimed (Ethernet/USB sim only, no silicon yet, SpaceWire partial, USB
   full speed not feasible, S/PDIF TX status, timing STA-based) with one line why each. Link it from README.
4) After the draw (17 Dec 17:30 IST): held biphase-mark protocols NOT drawn are free: finish S/PDIF TX, then
   differential Manchester and LTC if time. Check the draw result in [...]'s trial files first; never touch a drawn
   protocol.
5) I'll hand you an Ethernet Pmod parts draft from another session later; you'll turn it into docs/ETHERNET_PMOD.md.
Commit per item, PR to main, merge when every check is green. Reply <=6 lines per item.
Priority change: the rules weigh the write-up heavily, so do item 2 (WRITEUP technical half) right after item 1 and
before anything else. Also quick fixes first today: README's D438 TODO link (D438 exists), and set the GitHub repo
description + topics with gh repo edit (description: "Cleo: a programmable protocol-emulator chip for Tiny Tapeout
(IHP 130 nm)"; topics: asic, tiny-tapeout, ihp-sg13g2, verilog, protocol-emulator, formal-verification, ethernet).
Post-merge sdf run 49697313039: check it once at the end of your first item; report only if not green.
```

**236.** 10:38

```text
Read the handoff in [private file]. Two docs tasks today; STOP by 17 Dec 15:00 IST at the latest (A5 trial draw 17:30
IST, you need a fresh session). Light local load only ([...] runs Vivado under the lock).

TASK 1: FILELIST/ folder (docs only).
Make FILELIST/ in the repo following the ASIC-flow order of this template, renumbered after dropping steps we don't
have (DFT scan insertion, ATPG, STA post-DFT, scan SDCs/sims, UPF, separate synth-vs-CTS LEC). Keep: PDK, source,
lint, functional verification, formal, constraints, flow scripts, synthesis, floorplan, tap/endcap, IO placement,
macro placement, PDN, global place, pre-CTS opt, detailed place, CTS, post-CTS opt, global route, detailed route,
antenna, fill/decap, RC extraction, post-route STA + SDF, post-layout GLS (GL + SDF sim), power/IR drop, GDS
streamout, DRC, LVS + final equivalence, plus TT precheck.
Each NN_STEP/README.md: tool used (LibreLane/OpenROAD/yosys/KLayout/Magic/netgen/OpenSTA...), inputs, outputs, and
every file as either a relative link into the repo or "CI artifact: <run id> / <path in artifact>" from the Gate 2 GDS
run 49389605957. Don't copy src/ or big binaries (GDS/DEF/ODB/SPEF); you MAY copy small text reports (< 200 KB) from
that run by range reads only, never a full artifact download. Top FILELIST/README.md = the tree. PR, merge when green.

Template tree:
<paste the template tree here>

TASK 2: LLM failure analysis.
Sources: all Claude Code transcripts for this project in ~/.claude/projects/*JS-PE*/ [...], plus [private file] prompt
files, DECISIONS, PROGRESS, git log (reverts, fix-ups), CI run history (gh run list). Use scripts to extract
candidates first (user corrections, "you're right", reverts, repeated CI failures on the same cause, rules broken,
long thinking times, tasks redone, claims later proven false); don't read whole transcripts into context.
Find every case where the model: failed to optimize area/timing when it should have been reachable; wrote docs badly
or wrongly; repeated the same bug/mistake; fixed something very late; spent too long on something simple; didn't do
what was instructed; ignored or missed an obvious bug; claimed something false or unverified; broke a standing rule.
Output: docs/ai/LLM_FAILURES.md (public). One master table[...], columns: ID, date, terminal ([...]), model
(Opus/Sonnet), category, what happened, evidence (commit / D-number / CI run id / PR), impact (time or risk), how it
was caught (human / CI / review / self), lesson. Then a summary table: count per category and per model, and the top 5
most costly. Also include these planner-chat failures I'm adding ([publishing rules]):
<paste the planner list below>
Rules: public file, so no private paths, emails, [publishing rules]; quotes < 15 words; facts only, each with
evidence. PR, merge when green.
Reply <=6 lines per task.

,

- Misread an old 29-day-old session row as "[...] rate limited"; told user to wait until 1:50 AM (no limit existed).
- Told user to use /restart after the CLI had removed it.
- Told user to run /ultrareview <PR#> without checking that a GitHub account was connected; failed twice.
- Approved the aggressive prefetcher plan; it broke the default 50 MHz rating and was removed after ~5 days (D438).
- Gave a merge prompt that was already stale ("merge #21 once swtest is green") after both PRs were merged.
- [publishing rules] (rule broken once).
- [publishing rules]; inconsistent naming not caught.

, Speed: do FILELIST first (target 2 h). For LLM_FAILURES, cap at the 25 most significant failures with evidence, not
an exhaustive list; target 4 h total. (ignore the 17 Dec Cap, it is safety cap only)
```

**237.** 11:28

```text
Answers: accept your figures (prefetcher ~2 days per git log; gl-fetch ran on 4 days). Planner model: "Opus
(claude.ai)".

Last items today, then hand off:
1) FILELIST: compare against my template tree below; rename/reorder folders to follow its order and names (renumbered,
   skipped steps dropped). PR, merge when green.
<paste the template tree here>
2) Merge [private file] into [private file]. Deadline is 18 Jan 2027 11:59 pm AoE = 19 Jan 17:29 IST; our target stays
   15 Jan. Check now: GitHub Pages source = GitHub Actions; docs/info.md has How it works / How to test / External
   hardware (link docs/ETHERNET_PMOD.md once [...] merges it); every image < 512 KB and all < 1 MB total. Fix what you
   can, PR, merge when green.
3) Write the A5 trial handoff into [private file] and stop.
Reply <=6 lines.

;
[pasted 216 lines of directory tree: the files and folders of the repository]
```

**238.** 12:10

```text
Read [private file]. One task now, then stop (A5 trial is tomorrow 17:30 IST in a new session).

Fix FILELIST/ and rename it to files/:
1) git mv FILELIST files; update every link to it (README, docs, LOG_INDEX, LLM_FAILURES, PROGRESS); doc_lint 0.
2) Remove vague wording everywhere ("Template files", "here", "see here"). Every entry must say what the file is and
   where it is, e.g. "merged.nom.lef: IHP SG13CMOS5L tech + cell LEF (PDK commit e73adb4) -> <direct link>".
3) Push the actual files where sensible: copy text files <= 2 MB (SDC, config, reports, small LEF, scripts). For
   anything larger or binary (liberty, full PDK LEF/GDS, DEF/ODB/SPEF/GDS, netlists > 2 MB) say "Not copied: <size>,
   too large for the repo" plus a direct link: PDK files -> the IHP-Open-PDK GitHub file at the pinned commit; flow
   outputs -> the CI run 49389605957 artifact name + path inside it. Range reads only, never a full artifact download.
4) Each folder README: one-line purpose of the step, tool, then a table: file | what it is | in repo or link | size.
PR, merge when every check is green. Then update the handoff and stop. Reply <=5 lines.
```

**239.** 13:09

```text
New task until ~20:00 IST today, then write the handoff and stop (A5 trial tomorrow in a fresh session).
Source: [private file] (a judge-style review of main at 28d3362). Fix it in this order, one PR per group, merge when
every check is green:
1) Story fix: README L8/L129 must match the RTL: "one small Ethernet receive block (added 8 Dec, Gate 2) + the memory
   feeder; every protocol is a program". Replace every rtl-freeze-v1 mention with the real tags (rtl-freeze = Gate 2
   final, rtl-freeze-g1 = first freeze, signoff-v1) and define each tag once. Define rtl-v2 and "Gate 2" once. Add one
   line: history before 20 Nov was squashed; older hashes refer to the local repo.
2) README for judges: link WRITEUP.md at the top; add a "For judges: where each deliverable is" table (rubric item ->
   file); a 10-row headline protocols table incl. Ethernet; split the Tests row (RTL / gate level / X start-up); add
   Ethernet pins uio[0..2] to the pin table; a precheck/verify badge; a short glossary for the jargon list in the
   review.
3) WRITEUP placeholders: use the review's drafts for "What Cleo is" and "Why" (keep facts; mark the one inferred
   sentence as framing or rephrase). Leave Interop and AI usage for a later draft I'll give you.
4) Stale numbers: VERIFICATION (170 tests, protocol table beyond CAN incl. Ethernet/USB/bridges/monitors, all 15
   formal blocks, refresh "Known gaps"), MUTATION.md (regenerate: 316/311), COVERAGE basis, IR drop (Gate 2 figures
   everywhere), one ARP run id everywhere (49590575074) + LOG_INDEX, same "counts as of" commit, the 55.7 MHz wording,
   the build-time line, ARCHITECTURE area (make area), autoneg wording, Ethernet figure credited to Claude. Extend
   doc_lint to check VERIFICATION, MUTATION and COVERAGE numbers.
5) info.md: Ethernet in How to test and External hardware (link ETHERNET_PMOD.md), and that Ethernet runs at 40 MHz.
Don't touch fpga/ ([...]). Reply <=6 lines per group.
```

**240.** 14:21

```text
Write a 10-line handoff into [private file], then stop.
```

**241.** 19:05

```text
Tonight, docs only (no src/, no trial files). PR per item, merge when every check is green.
1) WRITEUP "Interop" + "AI usage" sections and the AI_USAGE.md stage table 20 Nov-16 Dec from [private file]. Apply
   its "read before you paste" notes: USB kernel attach is ISS only; add one openocd and one usbip CI run id to
   LOG_INDEX; recount user-decision rows before quoting (else "about 60"); fix AI_USAGE L13/L16/L17/L41/L47; mention
   the history squash before 20 Nov once.
2) docs/ARCHITECTURE.md: one data-path block diagram as SVG (pins -> sync -> engines -> TDM arbiter -> SRAM; host UART
   link -> host interface; Ethernet RX path). Style: clean aligned blocks, colour-coded paths (control / data /
   pin-line), arrow directions, numbered step badges on arrows, a legend, and a numbered step list below. Plus a
   one-screen module map table (module, lines, purpose).
3) docs/ISA_REFERENCE.md: one worked timing example, clock by clock: a pin edge arrives -> sync -> guard fires ->
   operation -> pad changes (3-4 clocks), and the next-instruction fetch in its TDM slot. Table form, numbers from the
   RTL.
4) docs/VERIFICATION.md: a short "What this does not prove" section (same spec reading for ISS and RTL, no silicon, no
   analog, Ethernet/USB sim-only, STA-based timing, FPGA not run on a board).
Reply <=4 lines per item.
```

**242.** 19:17

```text
Three tasks tonight, stop by 23:00 IST and update the handoff (trial tomorrow 17:30 IST in a fresh session).
Do NOT edit README, WRITEUP, ARCHITECTURE, ISA_REFERENCE, VERIFICATION, AI_USAGE or LOG_INDEX tonight ([...] is
editing them). Put any run ids/claims for those files in your handoff instead.

1) full.yaml check: it changed in PR #23 and has never run since. Dispatch it on main (gh workflow run full.yaml --ref
   main), watch it, fix any workflow breakage (CI files only). Report pass/fail per job.
2) Host examples (judge gap): add host/examples for CAN and Ethernet in the same style as the existing ones
   (UART/SPI/I2C...). CAN: load the CAN program, send and receive one frame through the host link. Ethernet: load
   eth_tx.s/RX setup, send one ARP request frame and read back a received frame. Each runs against the ISS (and RTL
   where the existing examples do), with a test in sw/tests. Update host/examples/README.md only.
3) Make doc_lint trial-safe: trial tests will be added tomorrow and must not turn doc_lint red. Count tests under the
   trial folder separately (e.g. "trial tests: N"), so the frozen headline counts stay valid; add a doc_lint test for
   this.
PR per task, merge when every check is green. Reply <=4 lines per task.
```

**243.** 23:20

```text
Confirmed: the AI usage split is correct ([...]).

Tonight, three items, PR per item, merge when every check is green:
1) docs/PROGRAMS_BY_PROTOCOL.md from [private file] (118 rows). Verify at least one row per family and every [?] cell
   against the repo; resolve or keep the mark. [...] merged host/examples/can.py and eth_arp.py (#44): update the
   host-example cells for can2b and the 10BASE-T TX/ARP rows, and remove them from the "no host example" list. Link
   the page from the README "For judges" table and from docs/PROGRAMS.md.
2) Fix the disagreements it found: program header word counts in dht_dev.s (32 -> 43), swim.s (149 -> 151), lin_resp.s
   (74 -> 78) to match the assembler (comment-only); CAPABILITY.md swd_dp (189+5 -> 222+5) and ps2_dev (67 -> 70); an
   eth_tx.s row in PROGRAMS.md; docs/info.md still says there is no Ethernet demo, so point it to
   host/examples/eth_arp.py (ISS). Add a test that every program header's word count matches the assembler.
3) If not done yet: fpga/handover/arty_s7_25/QUICKSTART_ARTY_S7.md + a one-page PDF for a Linux user with Vivado, an
   Arty S7-25 and a micro-USB cable only: setup (picocom, dialout + log out/in, Vivado cable drivers), open picocom
   BEFORE programming (/dev/serial/by-id/*if01-port0, 115200), Vivado Hardware Manager steps, Test 1 UART echo (exact
   greeting text, type to echo), Test 2 PWM fade (switch setting, which LED by silkscreen name), switch ON/OFF
   direction and LED meanings by S7 silkscreen names (checked against the XDC; mark uncertain items "check on your
   board"), never press PROG, quit keys, results table.
Reply <=4 lines per item.
```

## 2026-12-17 (7 prompts)

**244.** 10:31

```text
New item, PR, merge when every check is green. Sources in [private file]: demo_board_guide.md, cleo_uart_echo.py,
run_sim.py (another session's draft; verify, don't trust).
1) docs/DEMO_BOARD.md from the guide (keep its unconfirmed table; no claim it ran on hardware). Put the script at
   host/examples/tt_demoboard/cleo_uart_echo.py, and turn run_sim.py into a pytest in sw/tests that runs the script
   against the ISS via fake_rp2 at 50, 48 and 40 MHz and checks the printed "ok" lines.
2) Clock catch: at 50 MHz the RP2350 UART needs machine.freq(2*clk, 2*clk) (clk_peri on the sys PLL) or the link is 4
   % off. Check every host/examples script and docs/HOST_INTERFACE.md for this; fix or document per script (48 MHz is
   exact without it).
3) Check the claim that host/examples/uart.py fails on hardware (PIO state machine on GPIO33 without
   rp2.PIO(0).gpio_base(Pin(16))). If true, fix it (set gpio_base, or move the partner to hardware UART0 TX GPIO18 =
   ui_in[1] with RXPIN=1) and keep its ISS test green.
4) Link DEMO_BOARD.md from docs/info.md "How to test" and the README judges table.
Also confirm main's post-merge runs for 09292d9 finished green.
Then wait: after the draw (17:30 IST) I'll send you the 5 drawn protocols for the biphase-mark work.
Reply <=5 lines per item.
```

**245.** 11:48

```text
An external audit is in [private file] (I'll save it as audit.md). Verify each item before acting; don't trust line
numbers blindly.

PRE-DRAW, URGENT (must be merged and green before 17:00 IST): separate small PR from main, only this:
BUG-01: sw/trial/template/iss.py.txt and ref.py.txt return 1 before the first edge although the pad starts low; change
to 0, add a test with an idle-low stub (level(0)==0 with no edge). Record a D-number with timestamp "before the draw".
Touch nothing else. Do NOT edit sw/jspe_asm.py (skip BUG-10).
Merge PR #50 when green too.

After that: wait for my post-draw message (corrected scope: Diff. Manchester 12.8, LTC 12.9, S/PDIF RX 12.10; S/PDIF
TX already exists).
Reply <=4 lines.
```

**246.** 11:49

```text
An external audit is in [private file] (I'll save it as audit.md). Verify each item before acting; don't trust line
numbers blindly.

PRE-DRAW, URGENT (must be merged and green before 17:00 IST): separate small PR from main, only this:
BUG-01: sw/trial/template/iss.py.txt and ref.py.txt return 1 before the first edge although the pad starts low; change
to 0, add a test with an idle-low stub (level(0)==0 with no edge). Record a D-number with timestamp "before the draw".
Touch nothing else. Do NOT edit sw/jspe_asm.py (skip BUG-10).
Merge PR #50 when green too.

After that: wait for my post-draw message (corrected scope: Diff. Manchester 12.8, LTC 12.9, S/PDIF RX 12.10; S/PDIF
TX already exists).
Reply <=4 lines.

, AUDIT_CHECKLIST.md
```

**247.** 12:22

```text
Quick fixes before the trial. Hard stop 16:15 IST: then write a 5-line handoff into [private file] and stop (the trial
starts in a fresh session at 17:00).
The external audit is at [private file]; findings were checked by a second review and hold. Do NOT touch src/,
sw/jspe_asm.py, sw/jspe_iss.py, sw/gen_isa.py, docs/spec/isa.yaml, sw/trial/**, host/examples/tt_demoboard/**,
host/examples/eth_arp.py, fpga/**, .github/workflows/** ([...] owns those). New tests change doc_lint counts: update
the counts in the same PR.
One PR per item, branch from origin/main, merge only when every check is green:
1) BUG-04: test/interop_arp_rtl.py self.B = b.hl.B (4 clk/bit at LINK=2); docs/INTEROP.md "4 clk per bit (LINK = 2)";
   refresh the simulated time figure if it changes.
2) BUG-08: host/examples/manchester.py: in the RELAY=False branch set Pin(21, Pin.IN, pull=None) before reset is
   released; test it.
3) DOC-02: docs/PROTOCOL_MATRIX.md section 5 and section 10: Ethernet line rate, frame format, end of frame/IFG,
   receiver -> DONE/PART with the real status (eth_tx.s at 40 MHz via jspe_feed; jspe_eth_rx; half duplex, no CSMA/CD
   collision detect; analog Pmod unbuilt). Add the matching tests to docs/spec/protocol_tests.yaml and update
   COVERAGE/VERIFICATION counts in the same commit.
4) BUG-09: .devcontainer/Dockerfile: cite .github/actions/oss-cad/action.yml, put OSS CAD Suite first in PATH (no apt
   iverilog/yosys shadowing), add sigrok-cli and openocd.
5) BUG-05 doc only: host/coldstart.py comment + docs/HOST_INTERFACE.md: on RP2350 A2 a floating input can read high
   (erratum E9; internal pull-down doesn't help); needs an external <= 8.2 kOhm pull-down or an A4 chip. No logic
   change.
Reply <=3 lines per item.
```

**248.** 12:22

```text
Go ahead and merge #50 and #51 when each is green, as planned. Then, before 17:00 IST (one PR per item, merge only
when every check is green; don't touch src/, sw/jspe_asm.py, sw/jspe_iss.py, sw/gen_isa.py, docs/spec/isa.yaml,
sw/trial/**, or scripts/gl_netlist.py; [...] is doing BUG-04/08/09, DOC-02 and the BUG-05 note):
1) BUG-07: host/examples/tt_demoboard/cleo_uart_echo.py: send the RST record's STOP with flow control off (wait
   txdone, re-init flow=0, write, flush, re-init CTS), like host/jspe.py op_noflow; wait txdone after RUN. Add a
   warm-reload test with H_RDY=1.
2) BUG-06: use f = machine.freq(); assert f % CLK == 0; machine.freq(f, f) instead of hard-coded 2*CLK (script +
   DEMO_BOARD.md + HOST_INTERFACE + info.md + host/examples/README); in eth_arp.py assert f % (2*CLK) == 0 (50 % duty
   for the negedge sampler).
3) BUG-02: copy full.yaml's PDK cache + 5-try retry into gds.yaml (gl_test), neteq.yaml, power.yaml, sdf.yaml.
4) IMP-01: fpga/tools/cleo_pc.py: default CLK_HZ from --clk when assembling; catch ValueError/AsmError with a one-line
   message.
5) MIS-02: scripts/fresh_clone_check.sh (<1 min, read-only checks: src/ == rtl-freeze, lint, gen_isa --check,
   doc_lint, FPGA SHA256SUMS, README quick-start commands, green workflows on HEAD).
At ~17:00, write a 10-line handoff into [private file] and stop; you're at 67 % context, so I'll start you fresh for
the post-draw biphase work.
Reply <=3 lines per item.
```

**249.** 18:55

```text
Answer to your question: yes, fix load() in host/jspe.py, but NO FPGA rebuild: per [private file] SBG-02,
fpga/tools/make_rom.py defines cmd_noflow = cmd, so prove with make -C fpga rom && git diff --exit-code fpga/rom that
the ROM is bit-identical.

A second review is in [private file]. Batch 1 now (verify each item first; one or two PRs; merge when every check is
green; new pytest tests go in a file listed in doc_lint POST_FREEZE or update counts atomically):
SBG-02, SBG-01 (DMA TRIGGER_SELF + fix the inverted fake_rp2 mock + wrap test), SBG-03 (test.yaml path triggers),
SBG-04 (make lint exit code), SBG-05 (fresh_clone_check: include workflow_dispatch runs, add info.yaml), SBG-07
(host/jspe.py hardening), SBG-08 (.s asserts only; prove assembled words unchanged at valid settings), SBG-10
(sdf_check.v X handling + etx_send bounds), REF-05 (machine.freq(f, f) in the other 8 examples + bridge.py pin
release).
Off limits during the trial: src/, sw/jspe_asm.py, sw/jspe_iss.py, sw/gen_isa.py, sw/jspe_lint.py, docs/spec/isa.yaml,
sw/trial/**, scripts/gl_all.py, scripts/gl_netlist.py. [...] has priority on the lock.
When I send the drawn names, pause the batch at a clean point and switch to the biphase protocols.
Reply <=2 lines per item.
```

**250.** 18:56

```text
You run the A5 blind flexibility trial for Cleo. Work on branch "trial" only (already created from origin/main). One
PR at the end.

TIMING (be honest in the log)
- Official draw: drand round 34901812, scheduled 17 Dec 12:00 UTC (17:30 IST). That round is already published, so the
  result is fixed whenever you run it.
- We are starting late. Record both times in the trial log: the official draw time (17:30 IST) and your actual start
  time (run `date`).
- Hard end of the window: 20 Dec 17:30 IST. Target: all 5 protocols done by 18 Dec ~22:00 IST.

0. PRE-CHECKS (stop and report if any fail)
- git status is clean; HEAD = origin/main; test/gate_level_netlist.v matches the signed-off one.
- Read the trial rules and the draw procedure already in the repo (sw/trial/**, the trial template, docs on Criterion
  6). Use them exactly as committed. Do not write a new draw tool.
- `make -s lint` and a quick ISS smoke test pass.

1. DRAW (first, before any other work)
- Run the committed draw procedure with round 34901812 against the 25-item pool. Save the randomness value, the beacon
  URL, and the 5 picked IDs/names.
- Commit the draw record immediately as its own commit ("trial: draw round 34901812") and push the branch. This commit
  is the Criterion 6 freeze point.
- Print the 5 names in one line (I relay them to [...]).

2. CRITERION 6 FREEZE (from the draw commit until the trial ends)
Do NOT edit: src/**, info.yaml, sw/jspe_asm.py, sw/jspe_iss.py, sw/gen_isa.py, docs/spec/isa.yaml, sw/trial/**,
scripts/gl_netlist.py.
If a protocol seems to need any of these, STOP on that protocol, write down why in the trial log (that is a valid
trial finding), and move to the next one. Never work around the freeze.

3. PER PROTOCOL (do them in order of expected difficulty, easiest first)
For each of the 5:
a) Program: docs/spec/programs/<name>.s, using only the existing ISA and assembler.
b) ISS: pytest in sw/tests/test_trial_<id>.py (the name pattern doc_lint exempts). Cover normal frames + at least one
error/edge case.
c) RTL: cocotb lockstep test against the ISS (test/test_trial_<id>.py or the template's location).
d) GL: run the same test on the signed-off gate-level netlist (random power-up, both modes as usual).
e) Independent check: sigrok decoder if one exists, otherwise a small independent reference decoder written from the
public spec (not derived from our ISS).
f) Log per protocol: start/end time, lines of .s, engines/memory used, max clock/baud, results of b–e, problems hit.
Keep it factual.
Commit after each protocol ("trial: <name> ISS+RTL+GL+ref"), push.

4. LAPTOP LOAD
- Every heavy run (RTL/GL/sigrok/full pytest) goes under: [private note removed], max 12 workers.
- You have priority on the lock; [...] yields to you.
- No local LibreLane/OpenROAD. Never download full GDS artifacts.

5. FINISH
- Update the trial log/summary table (5 rows: name, status, ISS/RTL/GL/ref result, time taken, notes) plus the
  late-start note.
- Update PROTOCOL_MATRIX / PROGRAMS_BY_PROTOCOL / doc_lint counts only if the trial template says to; keep doc_lint
  green.
- Run the full sigrok pass once (flock, nice) if time allows; otherwise list it as pending.
- Open ONE PR "A5 blind flexibility trial" against main. Do NOT merge. I will ultrareview it first.

REPORTING
- After the draw: one line with the 5 names.
- After each protocol: ≤5 lines (status, test counts, time taken, any freeze hit).
- If a single protocol is still stuck after ~3 h, log it as partial and move on.
```

## 2026-12-18 (9 prompts)

**251.** 09:42

```text
Before the ultrareview, one check on lpc (cap 2 h):
1. Read the trial rules: is an independent reference decoder an allowed substitute when the sigrok decoder can't
   decode? Quote the rule line.
2. If allowed: write a small independent LPC reference decoder from the public LPC spec (not derived from our ISS), in
   the trial test file test_trial_<lpc id>, and run it on the RTL and GL captures ([private note removed]). Don't
   touch any Criterion 6 frozen file.
3. In the trial log, keep the original sigrok FAIL entry with its time. Add a new entry with the time: "reference
   decoder added <time>, result X; sigrok decoder limitation: <one line why>". Update the summary row honestly (e.g.
   "PASS (ref decoder); sigrok FAIL: decoder limitation").
4. If not allowed or not done in 2 h: leave it as FAIL and say why in one line.
Commit, push, then wait for CI to go green.
Reply in 5 lines max.
```

**252.** 09:42

```text
1) Yes to uart_md.s: add a clear .assert before the .assume line (e.g. "BIT >= 47 clk: lower BAUD or raise CLK_HZ").
   Prove assembled words unchanged at every valid setting used in tests (50 MHz default and others).
In the same small PR: SBG-09 (test/test_spi.py noise pulses z-0.1 -> z-1.0); run make sigrok M=test_spi under
flock/nice and confirm SPI goes 182/182. Merge when every check is green.

2) Drawn names: read them yourself from the draw record on origin/trial (git fetch; the "trial: draw round 34901812"
   commit). Never touch a drawn protocol.
Then start the held biphase-mark protocols: Differential Manchester (12.8), SMPTE LTC (12.9), S/PDIF RX (12.10),
skipping any that was drawn; spdif_tx.s already exists. If usbpd was drawn, keep the branch unmerged until PR #64 is
merged. Per protocol: ISS + RTL + GL + sigrok/reference decoder. Update doc_lint counts, PROTOCOL_MATRIX 12.8-12.10,
LIMITS.md and PROGRAMS_BY_PROTOCOL in the same PR.
Criterion 6 freeze still applies until PR #64 merges: no src/, sw/jspe_asm.py, sw/jspe_iss.py, sw/gen_isa.py,
sw/jspe_lint.py, docs/spec/isa.yaml, sw/trial/**, scripts/gl_all.py, scripts/gl_netlist.py. [...] has priority on the
lock.

3) After biphase: batch 2 from [private file]: REF-01, REF-02, REF-03 (formal), update formal counts atomically.
Reply <=5 lines per step.
```

**253.** 09:43

```text
/code-review ultra 64
```

**254.** 09:44

```text
/ultrareview
```

**255.** 12:55

```text
Yes to the RND2 + test_eth_rx.py path fix, but later, as a separate PR. First merge PR #64 now: CI is green on
99474c3. Then reply in 1 line.
```

**256.** 12:55

```text
I'm shutting the laptop down; your background watch will stop. Write the handoff now: state of #67, #68, #69, and
what's left to merge. Don't start anything new
```

**257.** 15:00

```text
The laptop was shut down at ~12:56, so your full sigrok run was killed. Rerun it now on the merged tree (main 0cda317
includes #65's SPI fix, so this run also counts as Task 6's full sigrok): [private note removed], max 12 workers.
Then resolve the docs/SIGROK.md and LOG_INDEX.md conflicts with the regenerated files, push, wait until every check is
green with none pending, and merge PR #64. Before writing a decision number, check main for the next free one ([...]
last used D474).
Tell me in 3 lines: sigrok totals (SPI should be 182/182 now), merge commit, and run time.
Don't start the RND2/test_eth_rx PR yet.
```

**258.** 15:00

```text
Welcome back; CI finished while the laptop was off: #67 (b825fdb) and #68 (0db00e7) are fully green, and #69 verify is
green.
1. #67 now: if it doesn't touch docs/SIGROK.md or docs/LOG_INDEX.md, do the docs-only commit pointing its count lines
   at its green runs, wait for the checks that commit triggers, and merge.
2. #68: hold until [...] merges PR #64 (both touch SIGROK.md; [...] is regenerating it with a full sigrok run). Then
   rebase, keep #68's SIGROK row and counts, wait for green, merge.
3. #69 last: rebase after #68, fix the README "Toolchain and proofs" line and the WRITEUP formal row, wait for green,
   merge. Also rerun the mutation tests for the new formal properties (flock/nice) and report the score.
4. While you wait on CI: start batch 3 on a new branch from [private file]: OPT-01, OPT-02, OPT-05 first (CI speed-ups
   help every later run), then OPT-03, OPT-04, OPT-06. The trial freeze lifts when #64 merges, so SBG-06
   (jspe_lint.py) and OPT-03 (scripts/gl_all.py) wait until then. Prove each CI change with one dispatched run.
5. List in 1 line each anything from batch 1 still not done (SBG-01, 02, 07, SBG-10 etx_send, REF-05).
Don't run heavy local jobs while [...]'s sigrok holds the lock (except the mutation run, queued under flock).
```

**259.** 23:20

```text
PR #64 is merging now (all 40 checks green). Don't wait for me: poll `gh pr view 64 --json state` every 5 min (light
loop), and as soon as it's MERGED:
1. #67, then #68, then #69: rebase, point count lines at the PR's own runs, merge when every check is green. CI now
   takes ~35 min, so keep the chain moving.
2. In parallel on its own branch: OPT-03 (scripts/gl_all.py LPT + per-module) and SBG-06 (jspe_lint.py); both are now
   unfrozen.
3. Then: REF-04 (cleo_pc.py status/stop) and any batch 1 leftovers. Skip REF-06 and OPT-06.
Content freeze moves to 19 Dec 14:00 IST: nothing new after that, only review fixes.
The laptop is low on memory: no heavy local runs unless needed, always under flock/nice.
Reply <=2 lines per merge.
```

## 2026-12-19 (10 prompts)

**260.** 09:41

```text
Task 7: docs from the judge review. Main is 2a712b0+; [...] is still merging #67-#69, which edit the count lines in
README/VERIFICATION, so DON'T touch test/property counts yet (finding 2 comes later).
Fix these from the judge review (verify each first; ≤2 PRs; merge when green):
1. WRITEUP + README: add a 5-row Flexibility trial table (protocol, words/engines, verdict, cause) and a README "At a
   glance" line: "Trial: 4 of 5 randomly drawn protocols PASS on the frozen chip; lpc FAIL (sigrok decoder limit)".
   Also add the S7 board result line if missing.
3. Cite only CI runs on main; add every cited run id to LOG_INDEX.
4. Trial gate level: check whether the gds gl_test run on 6e157ee (gds#85) / main included the 15 trial tests. If yes,
   cite it per protocol. If not, say it plainly. Sigrok: link the committed SIGROK.md rows.
5. Tick (or remove) the trial checklist; add the merged-commit CI run ids per protocol.
6. One sentence: the pool's decoders weren't dry-run before the draw. Mark T.13 "FAIL (trial)" in PROTOCOL_MATRIX.
7. LIMITS: add a "Flexibility trial" row (partner models from memory, tdm checked only by sigrok, slow-host cases ISS
   only, scaled time for em4100/qi, no hardware).
8. Rename the per-protocol time column "first pass"; add the total time to the final verdict (~3 h 50 min, review
   included).
9. Say plainly the trial programs used 0 .deadline checks (timing shown by tests only).
10. Stale text: "None is built", "held until the draw" → "not drawn", the dates and commit counts.
Also DOC2-01 to DOC2-04 from [private file].
README organisation: top-to-bottom order = what Cleo is → at a glance (incl. trial + board) → architecture → protocols
→ verification → reproduce → repo map (folder by folder, incl. files/). Keep it tight.
No personal narrative; don't name outside sources.
Reply ≤2 lines per item.
```

**261.** 20:54

```text
Last ultrareview, covering everything since sign-off. Ultrareview reviews a PR's diff, so set one up:
1. git push origin signoff-v1:refs/heads/review-base   (a branch at the sign-off tag; cancel any CI runs this push
   starts)
2. gh pr create --draft --base review-base --head main --title "Final review (do not merge)" --body "Review scope:
   signoff-v1..main"
3. Tell me the PR number. If /code-review ultra <PR#> says GitHub isn't connected, run /web-setup first.
After the review: fix every confirmed finding on a branch from main (src/ and info.yaml stay frozen; report anything
that would need them), merge when green, then close the draft PR and delete review-base.
```

**262.** 20:54

```text
Answer: keep the 27 branch-run citations (they are the real sign-off runs); in LOG_INDEX name the branch and commit
for each, and add one line at the top explaining that sign-off runs were on branches before merge.
Also judge finding 2: make every test/property/formal count agree across README, VERIFICATION, WRITEUP and
FLEXIBILITY_TRIAL, taken from main 82b27ca's runs (verify 4,044/4,044 + formal; system tests 187/187 from gds#93 /
test on #68's merge); state that commit + run ids once at the top of each doc. doc_lint green.
One docs-only PR, merge when green. This is the last content change before the final GDS; reply in ≤3 lines.
```

**263.** 20:56

```text
/code-review ultra 77
```

**264.** 20:58

```text
/code-review ultra 77 refused: too large (672 files, 164k lines, ~93k in files/). Narrow it without touching main:
1. Make review-base = main, except the code paths reset to signoff-v1, so PR #77 (head main) shows only code changes:
   git switch -c review-base-new origin/main
   git restore --source=signoff-v1 --staged --worktree -- sw host scripts .github Makefile test formal
   docs/spec/programs scenarios fpga/tools
   git commit -m "review base: code at signoff-v1, everything else at main (do not merge)"
   git push -f origin review-base-new:review-base
   (git restore removes files that didn't exist at signoff-v1, which is what we want.)
2. Check the PR #77 size: gh pr diff 77 --name-only | wc -l and git diff --stat origin/review-base origin/main | tail
   -1.
3. If it's over ~150 files or ~25k lines: split by moving part of the code (e.g. test/ formal/ docs/spec/programs/)
   into a second base branch review-base-2 + draft PR #78 the same way, so each PR is under the limit. Exclude
   generated files (results XML, logs, sim_build, SIGROK/LOG_INDEX tables) from both.
4. Cancel any CI the pushes start. Reply: the PR number(s), files and lines each.
```

**265.** 21:01

```text
/code-review ultra 78
```

**266.** 21:01

```text
/code-review ultra 78 refused too: 145 files / 15.8k lines is still over the limit, and the limit isn't stated. Make
two narrower draft PRs the same way as before ([skip ci], base = signoff-v1 for those paths, head = main's files):
PR A (for me, now): host/, sw/jspe_lint.py and any other changed sw/*.py tools (not sw/tests), scripts/,
.github/workflows/, Makefile. Target ≤60 files and ≤6,000 lines; if it's over, drop the least risky files first (pure
renames, comments, generated files) and list what you dropped.
PR B (for [...]): docs/spec/programs/ files added or changed since signoff-v1, newest and riskiest first (the 5 trial
programs, dman, ltc, spdif_rx first), same ≤60 files / ≤6,000 lines target.
Reply: PR numbers, files and lines each, and what was left out.
```

**267.** 21:03

```text
/code-review ultra 82
```

**268.** 21:03

```text
/ultrareview 82
```

**269.** 22:46

```text
1. #84: merge main (e879f6b, has #80's single counts line) into review-fixes; update the counts line and tables in
   README, VERIFICATION, WRITEUP and FLEXIBILITY_TRIAL with #84's own green runs; doc_lint green; merge when every
   check is green.
2. Close #77, #78, #79, #81, #82 and delete their branches incl. review-base. Keep #83 and its branches until [...]'s
   review is done.
3. Then the art preview (the prompt I sent earlier) on branch art-preview; merge only if art.yaml is green and README
   labels it "not part of the submitted GDS". If it isn't done by 00:30, drop it.
4. Then, when [...]'s #83 fixes are merged too, dispatch gds.yaml on main and report the gate-level total (expect
   191/191) and the run id. Don't run the final set yet.
Reply ≤2 lines per step.
```

## 2026-12-20 (12 prompts)

**270.** 00:39

```text
/code-review ultra 83
```

**271.** 00:39

```text
/ultrareview 83
```

**272.** 00:39

```text
Art preview: go now (ignore the 00:30 drop). Layout = the one in <workdir>/JS-PE/art_src.png: in the empty right-hand
area of the die, top to bottom: text "[redacted]", the moai head, text "[redacted]". If art_src.png has a die
background, extract only the light-coloured art pixels.
On a new branch art-preview from main (must NOT change the deliverable GDS, src/ or info.yaml):
1. art/: the 1-bit source bitmap.
2. art/merge_art.py (KLayout Python): take the GDS from the latest green gds run (download in CI, never on the
   laptop), turn the bitmap into Metal4 (50/0) square pixels ≥0.5 µm on a 5 nm grid (no corner-only touches), place it
   in the empty right area, subtract existing Metal4 grown by 1 µm, keep it inside the die boundary. Output
   preview.gds (CI artifact only) + a PNG of the whole die in the same colours as the README layout image.
3. Basic DRC on the art: width ≥0.20 µm, spacing ≥0.21 µm; print the result.
4. .github/workflows/art.yaml: runs only on push to art-preview + workflow_dispatch; uploads preview.gds + PNG as
   artifacts.
5. Commit the PNG as docs/img/art_preview.png; one README line under the layout image: "Artwork preview (rendered in
   CI by art.yaml; not part of the submitted GDS)."
Merge when art.yaml + all checks are green. Hard stop 03:00: if it isn't green by then, leave it unmerged and tell me.
Keep watching main: once [...]'s #83 fixes AND the art PR (or its 03:00 drop) are on main, dispatch gds.yaml on main
and report the gate-level total (expect 191/191) and run id. Don't run the final set.
Reply ≤2 lines per step.
```

**273.** 08:39

```text
Don't wait for [...]. Dispatch gds.yaml on main now (7d1918a); [...]'s small PR touches only host checks, a comment
and MEMMAP.md, so the gate-level count won't change. Report the gate-level total (expect 191/191) and the run id as
soon as it's done; I'll pass it to [...].
Then keep watching main. When [...]'s PR merges, that merge commit is FINAL: dispatch gds, sdf, neteq and power on it
(the push-triggered workflows run on their own), wait until every workflow is green on that exact commit, and report
each run id. After that, no commits at all, from anyone.
Reply ≤3 lines per step.
```

**274.** 08:39

```text
Yes, do the small PR now: host helpers reject zero counts (sd_write, tm_write, ssi_read and the others you found) with
tests, a corrected can2b.s LFSR header comment, and the lpc/maple load-address exception in MEMMAP.md. No change to
program code or the assembler. The LFSR/ORG assembler check goes in a "after submission" line in LIMITS.md.
Counts: update the counts line with your branch's own green runs. [...] is running gds on main 7d1918a now; when I
send its run id, add "gate level 191/191 (gds <id>)" to the same counts line. I'll also send [...]'s last findings;
add them if they're small.
Merge only when every check is green; that merge is the FINAL commit. Then close #83 and delete its two review
branches (deleting branches doesn't add commits to main).
Reply ≤2 lines per item.
```

**275.** 08:47

```text
[...]'s last judge findings at 7d1918a; add them to your same small PR:
1. README:17 and WRITEUP:7 cite counts from branch review-fixes (0e40fe1). Cite main runs instead: main
   5e1d798/7d1918a runs for test/verify, and [...]'s gds run on 7d1918a for gate level. Your PR's new host tests: say
   "+N host-check tests added in this PR (branch run <id>)" in one short clause rather than re-basing every count on
   the branch run.
2. README:57 "187/187": becomes "191/191" with [...]'s gds run id once I send it. Until then, write nothing new there.
3. README:58 "4 752 … all passing": say exactly what passes in CI vs locally (e.g. "4 744 pass in CI; 8 slow tests
   pass locally"), matching README:189 and WRITEUP:161.
4. Trial evidence: gate level for the 15 trial tests is in CI (gds#93); say so at WRITEUP:207 / README:61. Commit the
   local power-up-seed and sigrok logs for the trial if they're small (<1 MB total) under files/ or docs/trial_logs/
   and link them; otherwise say plainly they are local only. Reword lpc: "lpc failed criterion 5: the sigrok decode
   check that was fixed before the draw".
5. README:79: embed docs/img/art_preview.png inline, with one line: "Artwork preview only: not in the GDS submitted
   for judging; [publishing rules]."
Everything else as before: merge only when every check is green; that merge is the FINAL commit.
```

**276.** 08:58

```text
Artwork: yes, the name and date can appear in the README; keep the image embedded.
But remove the art machinery: in PR #86, git rm -r art/ and .github/workflows/art.yaml (and any merge_art/art
references in Makefile, LOG_INDEX, decision log or doc_lint). Keep only docs/img/art_preview.png. README line under
the image becomes: "Artwork preview only: not in the GDS submitted for judging; [publishing rules]." No mention of
art.yaml.
gds id: 50574104214 is [...]'s run if `gh run view 50574104214 --json event,headSha` shows workflow_dispatch on
7d1918a; use it when it's green.
Then finish: counts line, doc_lint green, every check green, merge (FINAL commit), close #83, delete
review-head-5/review-base-5 and the art-preview branch.
```

**277.** 11:01

```text
The final run on 37c9c72 is superseded by one more short round ([private file]). Don't wait for those runs.
You own the CODE/CI items; [...] owns the docs items and merges first. One PR from main; merge it AFTER [...]'s PR is
on main (rebase or merge main in first).
Do: BUG-01 (fresh_clone_check: find Reproduce by title; gds and freeze must equal HEAD), BUG-03, BUG-04 (gds.yaml
lost-test guard, freeze.yaml info.yaml + pull_request), BUG-05 (+ tests; prove fpga/rom unchanged), BUG-07 item 3
(formal_summary.py pipe escaping only), BUG-08 (rerun the 2 slow real-rate ISS tests under flock/nice; refresh
docs/trial_logs/iss_real_rate.txt with paths removed + its README line), IMP-01 (image-budget, count and table/anchor
guards in doc_lint; they must pass on main after [...]'s merge), IMP-02, IMP-03 item 1 only (make check + help width),
IMP-04 (check test_demo_board first).
Skip OPT-01/02/03. Don't touch src/, info.yaml, the four Criterion 6 files, or the docs [...] owns. Don't update the
counts line (stamp commit comes after).
After merging: run scripts/fresh_clone_check.sh locally and report whether it passes except for the remote/HEAD
checks.
Reply ≤1 line per item.
```

**278.** 11:02

````text
Read [private file]. You own the DOCS items; [...] owns the code/CI items in parallel. One PR, merge FIRST ([...]
merges after you). Verify each item before changing it.
Do: BUG-02 (art preview -> docs/images/art_preview.jpeg <=115 kB, all docs/ images <1 MB total, each <512 kB; git rm
docs/img/; update README + D479), BUG-06, BUG-07 (incl. escaping pipes in formal/RESULTS.md by hand; [...] fixes
formal_summary.py), DOC-01, DOC-02, DOC-03 (put hardware commands in ```console blocks, so only local commands stay in
```sh in the Reproduce section), DOC-04 (skip the PDF regen if the tools are missing; say so), DOC-05, DOC-06 item 2
only (Python 3.11+; add the "make check" line, which [...] is adding).
Don't touch: src/, info.yaml, the four Criterion 6 files, scripts/, .github/, Makefile, host/, the counts line (that's
the later stamp commit).
Merge when every check is green. Reply ≤1 line per item.
````

**279.** 12:17

```text
Task: add src_hardcaml/, a complete, faithful translation of every Verilog module in src/ (19 modules, frozen at tag
rtl-freeze) into Hardcaml, as a complementary deliverable. No simulation and no equivalence checking, but it MUST
build.

Rules
- Never edit src/, info.yaml, sw/jspe_asm.py, sw/jspe_iss.py, sw/gen_isa.py, docs/spec/isa.yaml, or any file outside
  src_hardcaml/ except: one repo-map line in README.md (add it last, after rebasing on main, [publishing rules]) and
  an optional .github/workflows/hardcaml.yaml.
- Write everything from our own Verilog; copy no outside code.
- Heavy local commands under: [private note removed].

Translation
- One OCaml module per Verilog module, same file stem (src/jspe_link.v -> src_hardcaml/src/jspe_link.ml): I/O records
  with the same port names and widths, parameters as functor or labelled arguments, the same hierarchy
  (Hierarchy.In_scope) and instance names.
- Keep behaviour exact: reset style (async vs sync, Reg_spec reset vs clear), the negedge sampler in jspe_eth_smp
  (clock_edge Falling), every case/default, signedness and widths, the MEM=sram vs MEM=flop variants (SRAM macro as an
  Instantiation black box with the same name and ports; flop build as a Hardcaml memory or register file).
- Top: tt_um_notcleo_jspe with the Tiny Tapeout pin interface.
- Add a short header comment in each .ml naming its source .v file and anything that had to be expressed differently.

Build
- dune project: src_hardcaml/dune-project, src_hardcaml/src (library), src_hardcaml/bin/generate.ml (prints Verilog
  for the top, or for a module given by name, to stdout or build/).
- Install the toolchain once: opam (OCaml 5.x) + hardcaml + ppx_hardcaml + ppx_jane, under nice. Pin versions in a
  small src_hardcaml/opam file.
- Must pass: dune build, and generate prints Verilog for the top and for every module. Do NOT compare it with src/.
- Optional: .github/workflows/hardcaml.yaml running only on paths src_hardcaml/**, doing the same build + generate (no
  tests).

README (src_hardcaml/README.md, short)
- What it is: a hand translation of the frozen RTL into Hardcaml; the silicon is built from src/ Verilog.
- Status, stated plainly: builds and generates Verilog; not simulated; not checked for equivalence with src/.
- Install, build, generate (exact commands); a module table (Verilog file -> Hardcaml file -> notes).

Finish: one PR "src_hardcaml: Hardcaml translation of the RTL", merge when every check is green. Reply in 5 lines:
modules done, build result, any construct that couldn't be translated exactly, PR number.
```

**280.** 14:43

```text
Context: final pre-submission round. main = 4897a8f (PRs #87 docs, #88 code/CI, #89 src_hardcaml all merged, green).
After your PR, [...] makes the stamp commit and the final CI set; that commit is FINAL.
Task, one PR:
1. Layout picture: [private file] is a capture from the Tiny Tapeout GDS viewer of Cleo's published layout. Replace
   docs/images/floorplan.jpeg (keep the name): trim the thin dark border, JPEG ~1900 px wide, <512 kB; all docs/
   images must stay <1 MB total (doc_lint checks it). Leave art_preview.jpeg alone.
   Caption: "Cleo's layout in the Tiny Tapeout GDS viewer (GDS of CI run 49389605957; src/ = tag rtl-freeze): SRAM 512
   x 16 at bottom left, logic in the middle, fill cells on the right." Update the image credit lines in README and
   docs/AI_USAGE.md (it's now a viewer capture).
2. GDS viewer link: add "Open the layout in 3D: Tiny Tapeout GDS viewer" linking to
   https://gds-viewer.tinytapeout.com/?pdk=ihp-sg13cmos5l&model=https%3A%2F%2Fnotcleo.github.io%2FJS-PE%2Ftinytapeout.oas,
   under the layout picture in README, in WRITEUP (where the layout or GDS is described), and in the README repo
   map/sign-off section. Check the link opens.
Don't touch: src/, info.yaml, the 4 Criterion 6 files, the counts line. Merge when every check is green. Reply in 3
lines.
```

**281.** 14:43

```text
Context: final pre-submission round. main = 4897a8f (#87 docs, #88 your code/CI, #89 src_hardcaml merged, green).
[...] is merging one last PR (README layout picture + GDS viewer link, ~45 min).
1. Now: cancel the queued scheduled "full" run on main (non-blocking, it would only slow the final set).
2. When [...]'s PR is merged and main's push checks are green: you make the stamp commit: counts line in README,
   WRITEUP, VERIFICATION, FLEXIBILITY_TRIAL + LOG_INDEX from main's latest green runs (verify, test; gate level
   191/191 from gds 50574104214 until the final gds replaces it), NEW_TESTS back to 0. Merge when green.
3. That stamp merge commit is FINAL: dispatch gds, sdf, neteq and power on it; wait until every workflow is green on
   that exact commit; report each run id. No commits after it, from anyone.
4. Then cleanup: 0 open PRs; delete every remote branch except main (stop and list any not merged into main); keep
   tags rtl-freeze, rtl-freeze-g1, signoff-v1; remove the worktrees <workdir>/<worktree> and <workdir>/<worktree>
   (after [...]'s fresh-clone check) and their local branches. Report the final branch and tag list.
Reply ≤3 lines per step.
```

## 2026-12-21 (23 prompts)

**282.** 10:35

```text
Overrides for the task below (they win where the task text disagrees):
1. Folder: use top-level diagrams/ instead of docs/diagrams/ everywhere (gen/ paths, DIAGRAMS.md, the CLAUDE.md
   exception line in DECISIONS.md). Tiny Tapeout's image limit (D535) and doc_lint's image guard cover docs/ and only
   9 kB is left. First confirm the TT rule's scope; if images outside docs/ count too, STOP and tell me.
2. Commit only SVG (light + dark), the generator, DIAGRAMS.md, PLAN.md and the skill file. PNGs (2x) go to
   diagrams/build/ (gitignored); [...] publishes them to a separate gallery repo.
3. Branch "diagrams" from main in this worktree; commit per batch; do NOT merge or open a PR until I say.
4. Numbers from current main 50c9b86: 191 system tests (15 trial), 4 062 fast + 704 slow pytest, 65 block tests, 232
   properties / 329 covers, 327/332 mutants, gate level 191/191 (gds 50610213595), sdf 0 violations (50610217136),
   neteq equivalent (50610219945). Check every other number (e.g. sigrok cases) in its source file; the task text has
   stale values (e.g. "167 pass").
5. Board: only the Arty S7-25 ran (docs/FPGA_MANUAL_ARTY_S7.md); nothing on silicon or the RP2350 demo board.
6. PROGRESS.md: one line for this task, updated in place (≤15 lines above the ledger).
7. Rendering under nice; no heavy local runs.
Report after PLAN.md (before drawing anything), then after each batch in ≤3 lines.
```

**283.** 10:35

```text
1. Cleanup: yes, your fresh-clone check on 50c9b86 counts. Remove worktree <workdir>/<worktree> and local branch
   hardcaml. KEEP <workdir>/<worktree> ([...] works there on branch "diagrams").
   For each unmerged gds-* branch: create a tag archive/<branch> on its tip, push the tag, then delete the remote
   branch (show me the list before deleting). Keep archive/sram-retry. Result: remote branches = main (+ [...]'s
   diagrams branch later).
2. New repo for the diagram gallery (public): gh repo create NotCleo/cleo-gallery --public, with GitHub Pages from
   main. Contents:
   - index.html: one self-contained page; left sticky scroll index (sections: Concepts, Use cases, Protocols,
     Verification); right: each image (PNG, light theme, dark via prefers-color-scheme) with title + 1–2 line
     description + "source" link to the matching file in NotCleo/JS-PE. No frameworks; reads a manifest.json.
   - build.sh: copies PNGs + metadata from JS-PE's diagrams/build/ and diagrams/_registry.json, writes manifest.json,
     and makes video/cleo_diagrams.mp4: each image 5 s, 1920x1080 padded on the page background, title text on each
     frame, H.264 CRF 28 -preset veryfast, target <10 MB (report the size).
   - Start with the 26 existing diagrams from ~/Downloads/cleo_diagrams.zip so the page and video can be checked now;
     [...]'s diagrams get added later by rerunning build.sh.
   No commits to NotCleo/JS-PE. Give me the Pages URL and the MP4 size when done.
```

**284.** 11:06

```text
Yes, delete the nine gds-* remote branches (their archive tags are pushed). Then confirm the remote branch list is
main only (+ diagrams once [...] pushes). Nothing else for now.
```

**285.** 11:06

````text
Here is the task; apply the 7 overrides I sent before it.

# Task: numbered flow diagrams for every protocol program and every verification method

Repo: JS-PE (Cleo). Input zip: `~/Downloads/cleo_diagrams.zip` (26 diagrams, light + dark SVG, PNGs, `DIAGRAMS.md`,
generator in `gen/`).

## 0. Rules for this task

- CLAUDE.md applies, with two exceptions for this task only: `.svg` and `.png` files are allowed, and only under
  `docs/diagrams/`. Add one line to docs/DECISIONS.md saying so.
- `src/` is frozen. This task touches only `docs/diagrams/`, `.claude/skills/`, `docs/DECISIONS.md` and `PROGRESS.md`.
- Work in batches of at most 5 diagrams. Per batch: write → run the generator (0 warnings) → render PNGs → **open and
  look at every PNG, light and dark** → fix → commit → update PROGRESS.md.
- Every name, pin, program, word count, rate, register, command, test file, tool version and result number comes from
  the repo. Cite the source file in the step text or in the diagram's sources line in DIAGRAMS.md. If a value isn't in
  the repo, leave it out. Never invent a number.
- Mark anything that ran only in simulation as such (a Note row). Nothing has run on silicon; some functions ran on
  the Arty S7-25 board (docs/FPGA_MANUAL_ARTY_S7.md).

## 1. Setup (one commit)

1. `mkdir -p docs/diagrams && unzip -o ~/Downloads/cleo_diagrams.zip -d docs/diagrams`
2. Check that `python3 docs/diagrams/gen/run.py /tmp/dg_check` runs with 0 warnings. Set `INTER_DIR` if the Inter font
   is elsewhere (`fc-list | grep -i inter`); install `fonts-inter` and Pillow if missing.
3. Create the skill file `.claude/skills/numbered-flow-diagram/SKILL.md` with the exact text in section 6, then use it
   for every diagram below.
4. Read `docs/diagrams/gen/dg.py`, `frame.py`, `protocols.py` (one example: `jtag_ctrl`) and `concepts.py` before
   writing anything new. Reuse `D`, `box`, `container`, `arrow(badges=...)`, `legend`, `steps`, `cleo_frame`, `proto`.
   Do not restyle the existing diagrams.

## 2. Plan first (one commit, then continue)

Write `docs/diagrams/PLAN.md`, at most 2 tables:

- **Protocol diagrams.** Go through every row of docs/PROGRAMS_BY_PROTOCOL.md (131 rows, 16 families). Give one
  diagram per (protocol, role) whose pads, engines or data path differ from an existing diagram. A preset that only
  reuses a base program on the same pads (e.g. MIDI = uart_tx/uart_rx at 31 250 baud; DMX/Modbus/LIN presets of
  uart_frm) gets **no** new diagram: list it in an index table pointing at the base diagram, with its option values.
  Already drawn: uart, spi_ctrl, spi_tgt, i2c_ctrl, i2c_tgt, jtag_ctrl, swd_host, mdio_ctrl, can (XCVR=1), usb_ls,
  eth_tx, eth_rx, ws2812, manchester.
  Columns: diagram name | programs | engines | pads | external parts | host script | source rows.
- **Verification diagrams.** One per method in section 4. Columns: diagram name | method | tools | sources.

## 3. Protocol diagrams (same layout as `03_protocols/`)

- Use `proto()` / `cleo_frame()`: RP2350 + PC top left, target (and Pmod if any) top right, chip below with Host link,
  RX/TX FIFO per engine, engines (program name + word count + 2 short lines on what it does), Pads (`jspe_pins`, one
  row per pad: pad, signal, direction), Arbiter + Program memory only when the program uses memory (tables, buffers,
  feeder, rings).
- Pads, open-drain/bidir, pull-ups and external parts: docs/spec/PINS.md sections 3 and 5 and the program header. Host
  stream format: docs/PROGRAMS.md columns "host → chip" and "chip → host". Rates: program header "max" line or
  CAPABILITY.md.
- Multi-engine programs: one engine row each. Put the engine that reads memory last so the fetch arrows don't cross
  another engine (see usb_ls). Pads read by a second engine: duplicate rows with `noext=True`.
- No-engine hardware paths (like eth_rx) use `fifos=False` and `setup_override`.
- Monitors (spi_mon, i2c_mon, uart_mon, usb_sniff, can2b LISTEN=1): show every pad enable = 0 and target = "Bus under
  observation" with the two real parties; note "cannot drive any pad".
- Bridges (bridge_uart_spi, bridge_i2c_uart): two engines, data never goes through the host; show the memory ring or
  mailbox.
- Fault injection (`-D FAULTS=1` of uart_tx, i2c_tgt, spi_tgt, can): one diagram showing the fault word in memory per
  engine, written by the host, read by the engine (docs/spec/programs/fault_design.md).
- Steps: Setup group 1–4 as in `setup_steps()`, then operation steps in time order, then a Note group with limits.

## 4. Verification diagrams (new folder `04_verification/`)

Style: left-to-right pipeline, like the attached reference (Linux tools → kernel → bridge script → wire encoder → Cleo
model, numbered request/reply/pin-level arrows, a dashed container naming where it runs, e.g. "Simulation on your PC
(no real cable)" or "GitHub Actions run 49389605957"). Add a `pipeline()` helper to a new `gen/verif.py`; reuse dg.py
primitives. Roles: device under test (RTL, gate netlist, ISS, Cleo model) = `cleo`; independent reference or
third-party software = `hip`; tools and scripts = `host`; input artefacts (programs, SDF, netlist, GDS) = `mem`;
verdict box at the right = `test`, with the actual result from the doc ("232 properties proven", "167 pass, 0 fail",
"0 violations"). Legend kinds: `out` stimulus/request, `ret` result/reply, `line` pin-level signals, `ctl`
control/config, `mem` files and artefacts.

One diagram per method; sources in brackets:

1. Lint and structure: verilator `--lint-only -Wall`, yosys `check -assert` (VERIFICATION.md §2)
2. ISA single source: isa.yaml → gen_isa.py → assembler, ISS, src/jspe_isa.vh, `--check` (§2)
3. ISS and toolchain tests: pytest sw/tests, assembler → .bin → ISS → bus models (§2, sw/tests/models.py)
4. Static arming bound vs ISS sweep: test_bounds.py T5, test_sweep.py (§2, ISA_REFERENCE §8)
5. RTL block tests: cocotb + Icarus per block (test/unit)
6. Engine lockstep: one engine RTL vs ISS, clock by clock (test_jspe_engine.py)
7. System lockstep: whole chip through the pads, host link + bus models + ISS in lockstep (test/)
8. Random full chip and random protocol traffic RND2 (test.py `test_random_system_vs_iss`, test_rnd.py)
9. Coverage: `make cov`, Verilator line/branch/expression/toggle + formal covers (COVERAGE.md)
10. Formal: SymbiYosys per block, k-induction, covers (formal/RESULTS.md, VERIFICATION.md §3)
11. Mutation: `make mutate`, 332 mutants, 327 caught, 5 equivalent (MUTATION.md)
12. Gate-level simulation of the signed-off netlist (§8, gls_func_pass_fail.rpt)
13. SDF-annotated timing simulation, slow corner (SDF_SIM.md)
14. Netlist equivalence RTL vs final netlist, macro black-boxed (NETLIST_EQUIV.md)
15. STA, DRC, LVS, antenna, TT precheck (§4, LibreLane 3.1.0rc1, run 49389605957)
16. Power from gate-level workloads + IR drop PSM and hand estimate (POWER.md, IR_DROP.md)
17. Timing margin sweep (MARGIN.md, `make margin`)
18. Sigrok cross-check: RTL waveforms decoded by libsigrokdecode, compared item by item (SIGROK.md, 373 cases)
19. Interop with third-party software, three diagrams: OpenOCD over JTAG and SWD; USB/IP enumeration (vhci-hcd,
    lsusb); ARP over a TAP device (arping) (INTEROP.md)
20. PIO host link model checked against pico-examples and rp2040-pio-emulator (HOST_INTERFACE.md §8,
    scripts/pio_check_*.py)
21. Scenario runner: YAML → conflict check → ISS / RTL / board plan (HOST_INTERFACE.md §10, host/scenario.py)
22. Flexibility trial: rules and pool committed, protocols drawn afterwards, written, tested, sigrok-checked
    (FLEXIBILITY_TRIAL.md)
23. FPGA board run on Arty S7-25: ROM images, PC mode, logic analyzer (FPGA_MANUAL_ARTY_S7.md)
24. Overview: one diagram placing 1–23 on the path spec → ISA → ISS → RTL → netlist → layout → FPGA, each box naming
    the methods that check that step and its headline result.

Each verification diagram's step list ends with a Note group: what the method proves, and what it does not prove
(VERIFICATION.md §7 and §9).

## 5. Finish

- Extend `gen/run.py` to build everything; regenerate; 0 warnings.
- Extend `DIAGRAMS.md` (`gen/package.py` writes it from `_registry.json` after `run.py`: `python3
  docs/diagrams/gen/run.py docs/diagrams && python3 docs/diagrams/gen/package.py docs/diagrams`; extend it): sections
  Concepts, Use cases, Protocols, Verification; each entry = `<picture>` light/dark + folded steps table + a one-line
  sources list. Add the preset index table from PLAN.md under Protocols.
- PNGs at 2x in `docs/diagrams/png/`.
- Final check: every badge number on a drawing appears in its step list and vice versa (write a small check in
  `gen/check.py` that compares the registry with the drawn badges).
- Report in ≤10 lines: diagrams added per folder, anything left out and why.

## 6. Skill file: `.claude/skills/numbered-flow-diagram/SKILL.md`

```markdown
---
name: numbered-flow-diagram
description: Draw numbered flow diagrams (UML communication diagrams): blocks, color-coded arrows with numbered step
badges, a legend and a step list, as light and dark SVGs for READMEs. Use for protocol flows, driver stacks, setup
sequences, verification pipelines.
---

# Numbered flow diagram

Formal name: UML communication diagram (formerly collaboration diagram): participants as blocks, links as arrows,
numbered messages giving the order.

## Tooling
Use docs/diagrams/gen (dg.py primitives, frame.py chip frame, protocols.py, concepts.py, verif.py). Never hand-edit
SVG. Run `python3 docs/diagrams/gen/run.py docs/diagrams` and require 0 warnings (text overflow and legend width are
measured with Inter metrics). Render with `rsvg-convert -z 2` and look at every PNG, light and dark, before
committing.

## Anatomy (all five, every time)
1. Blocks: rounded rects, title 14 px medium + up to 3 subtitle lines 12 px. Real names: module, file, pin, tool.
2. Containers: dashed rounded rects for boundaries (chip, board, host, "simulation on your PC", CI run). Label where
   no arrow passes.
3. Arrows: orthogonal paths, never through a block or a label; both heads for a bidirectional wire.
4. Step badges: orange circle r=10, white number, above horizontal segments, left of vertical ones, `on` the line when
   tight; steps inside a block in its top-left corner. Numbered in time order: setup, then operation.
5. Legend row, then the step list: badge | From → To | what happens, grouped by phase; a Note group for limits and
   simulation-only status.

## Colors by meaning
Paths: control/clock/config = amber dashed; outgoing data/request = purple; returning data/reply = green;
memory/DMA/files = pink; line signals = gray dashed.
Blocks: Cleo or the device under test = blue; under test (driver, SoC) = purple; host, PC, tools = gray; external
parts you add = coral dashed; memory and artefacts = amber; independent reference or third-party software = teal;
absent part = no fill, dashed gray.
Unused paths stay drawn at opacity 0.2 so a family shares one skeleton.

## Layout
Same family = same coordinates. Host/PC top-left, external device top-right, chip below; verification pipelines left
to right with the verdict at the right. 760-960 px wide. Two font weights, sentence case, nothing under 11 px. No
overlaps between badges, labels and boxes.

## Accuracy
Every name and number from the repo (PINS.md, PROGRAMS.md, program headers, ARCHITECTURE.md, HOST_INTERFACE.md,
VERIFICATION.md and its linked reports). Missing value = leave it out. Simulation-only = say so.

## Checklist
Both themes rendered and viewed; every badge in the step list and on the drawing; legend matches the kinds used; no
arrow crosses a block; sources listed in DIAGRAMS.md.
```
````

**286.** 11:19

```text
New scope; replace the protocol part of PLAN.md:
1. Audit batch first: fix the 26 zip diagrams' numbers/texts against the repo without restyling. Known errors: WS2812
   (ws2812.s: 1.26 us bit, high 0.42/0.84 us, 9 words; SK6812 needs QUAD=1: 10 words, 1.2 us, 0.30/0.60 us);
   cleo_case_b (eth_tx.s Manchester-codes frames from memory; the jspe_eth_rx hardware block decodes and checks
   CRC-32); spi_ctrl word count; USB "about 3 bit times (USB allows 6.5)"; Manchester RX "locks on the mid-bit edge,
   samples 3/4 bit later"; "controller/target", never "master/slave".
2. Protocols: ONE general diagram "How a protocol runs on Cleo" (host + RP2350 -> host link -> RX/TX FIFO -> engine
   running any program -> pads -> device; setup steps then run steps; note what changes per protocol: program, pads,
   external parts). Then dedicated diagrams ONLY where the chip is used differently: 10BASE-T TX+RX (hardware
   receiver, Pmod), USB LS (multi-engine + memory), CAN (transceiver), bridges (two engines, no host in the data
   path), monitors (no pad driven), fault injection (fault word in memory), memory feeder/tables. Every other program:
   one row in an index table (program | role | pads | external parts | which diagram), in PLAN.md and DIAGRAMS.md.
3. Applications: remove the 4 small use-case stacks (incl. the Linux I2C sensor-driver ones). Replace them with ~5
   generalized application diagrams, each with 4–6 bullet points underneath on how to use it:
   a) Testing a peripheral driver or firmware against Cleo as the device (bullets: I2C sensor, SPI flash, UART
   modem/GPS, CAN node, USB HID; what you program Cleo to do, what you check),
   b) Bus monitor / sniffer, c) Protocol bridge, d) Fault and robustness testing (corrupted bits, NACKs, timing errors
   via -D FAULTS=1), e) Hardware-in-the-loop CI (scenario YAML -> ISS/RTL/board).
   General wording, nothing presented as tested that isn't; mark "example setup" where JS-PE doesn't run it.
4. Verification: the 23 methods + 1 overview as planned, but quality first: at most 3 per batch, and after each batch
   look at every PNG twice (light and dark) for overlaps, crossing arrows, unreadable text and step/badge mismatches
   before committing.
Order: audit -> general protocol + applications -> verification -> dedicated protocols. Show me the updated PLAN.md
list (≤1 line each) before drawing. Push the branch after each batch, no PR. Report ≤3 lines per batch.
```

**287.** 11:19

```text
Fix the gallery from [...]'s review (cleo-gallery repo only, no commits to JS-PE):
1. Index highlight bug: toggle("on", !!first && id === first.id).
2. Wrap each <picture> in a link to its full-size PNG.
3. Under 860 px: header first, index in a collapsed <details>, "Back to index" in each caption.
4. Title and description ABOVE each image.
5. Sections become: Concepts, How a protocol runs, Protocols (dedicated), Applications, Verification. Hide empty
   sections. Remove the 4 old use-case entries ([...] is replacing them with generalized application diagrams). Fix
   the Case 4 and WS2812 descriptions as in [...]'s review, "controller/target" wording, and add a uart_rx.s source
   link.
6. Video: highlights only (~15 key diagrams × 10 s), embedded with <video controls>, plus a download link.
7. Favicon; README note that diagrams/ lives on JS-PE's "diagrams" branch until merged.
Push, check the live page at 500 px and on desktop, reply in ≤5 lines. Later, when [...] pushes batches, rerun
build.sh from the diagrams branch.
```

**288.** 11:40

```text
Approved, with these conditions:
1. The audit batch also fixes the texts inside the zip diagrams' SVGs (the gallery text is already fixed): Case 4 box
   ("eth_tx.s sends frames from memory; the jspe_eth_rx hardware block decodes and checks CRC-32"), WS2812 timing box
   (ws2812.s: 1.26 us bit, 0.42/0.84 us; SK6812 needs QUAD=1), "controller or target" in Hard IP step 2.
2. The index table lists all 131 PROGRAMS_BY_PROTOCOL rows, each pointing at its diagram (general or dedicated).
3. Each application diagram has 4–6 bullets under it, general wording, "example setup" where JS-PE doesn't run it.
4. Verification: at most 3 per batch, every PNG checked in light and dark before committing.
Push the diagrams branch after each batch and tell me the batch number, so [...] can refresh the gallery.
```

**289.** 12:37

```text
Small docs-only task on a branch from main, one PR:
Remove the artwork preview from the repo: delete docs/images/art_preview.jpeg, remove its embed and caption line from
README.md, and remove or update every other mention of it (image credit lines in README and docs/AI_USAGE.md, the
DECISIONS.md entries D479/D545: add one line "art preview removed from README, 21 Dec" instead of deleting history,
doc_lint image list if any). Keep the layout picture (floorplan.jpeg) and the GDS viewer link untouched. Don't touch
src/, info.yaml or the counts line.
Check: doc_lint green, no broken image links (grep for art_preview), docs/ images total now ~888 kB. Merge when every
check is green. Reply in 2 lines.
```

**290.** 12:42

```text
Context: gallery repo <workdir>/cleo-gallery (live at https://notcleo.github.io/cleo-gallery/), built by build.sh from
JS-PE's "diagrams" branch ([...] pushes batches there; it is NOT merged to main).
Task: refresh the gallery from the diagrams branch: git -C <workdir>/JS-PE fetch origin diagrams, then run build.sh
against a checkout of origin/diagrams (use a temporary worktree, don't touch [...]'s <workdir>/<worktree>). Show the
new Applications (protocol_bridge, fault_testing, hil_ci + any others) and Verification (v01–v03) sections; use each
diagram's bullets/notes as its description. Check that the zip-diagram fixes from [...]'s audit batch (Case 4, WS2812,
controller/target) now appear in the PNGs. Push, check the live page, remove the temporary worktree. No commits to
JS-PE.
From now on refresh only when I ask (about every 3 batches), not after every push. Reply in 3 lines.
```

**291.** 13:01

```text
[...] reviewed B2 + C1 (9553a37). Fix these 8 in your next batch (C2), before drawing v04–v06, without restyling:
1. v03_iss_tests step 2: "Words, pad and register records in the .bin; every .deadline bound checked at assembly and
   listed in the .lst."
2. v01_lint: add a yosys `check -assert` box (it backs "no latches, no combinational loops"), or drop that claim.
3. v01_lint: step 2 "-Wall, every warning except DECLFILENAME"; step 3 "Verilator's non-zero exit fails the target;
   the first 20 messages are printed."
4. hil_ci step 4: "BACKEND=rtl for scenarios that list it (uart_echo, can_uart); CI runs all 7 on the ISS and
   uart_echo on the RTL."
5. hil_ci title: "Scenario files: one YAML, run on ISS and RTL in CI, board plan ready" (no hardware has run in a
   loop).
6. fault_testing: label the box "Receiver (in the shipped campaign: uart_rx on E1 via a jumper)"; route step 6 as
   receiver events -> RP2350, not back into the faulting engine.
7. fault_testing cost note: "Larger; UART ≤ 1.08 Mbaud and SPI ≤ 1 MHz; I2C ACKs stretched ≈ 40 clk; CAN rates
   unchanged" (from fault_design.md).
8. DIAGRAMS.md protocol_bridge: "host/examples/bridge.py shows both; scenarios/bridge_uart_spi.yaml runs the UART ->
   SPI bridge."
Also: protocol_bridge step 1 arrow ends on the chip outline; hil_ci badge 4 off the arrowhead; v03 "8 locally" outside
the GitHub Actions frame.
Same rule for all later batches: every claim must match the file it cites, and say "example setup" / "simulation only"
where true.
Push with C2, report ≤3 lines.
```

**292.** 13:21

```text
Small task on a branch from main, one PR:
VERIFICATION.md §2 and VERIF_PLAN claim "no latches, no combinational loops" via yosys `check -assert`, but nothing in
the repo runs it.
1. Try it (read-only on src/): yosys -p "read_verilog -Isrc -DMEM_FLOP src/*.v; hierarchy -check -top
   tt_um_notcleo_jspe; proc; flatten; check -assert" (use whatever define selects the flop memory, or read the SRAM
   macro as a blackbox). Also try the SRAM build with the macro blackboxed.
2. If both pass: add `make struct` (that command), call it from `make check` and from the verify (or docs) workflow as
   a quick step, and make VERIFICATION.md / VERIF_PLAN cite the target and its CI step.
3. If it fails: don't change src/; remove the claim from VERIFICATION.md and VERIF_PLAN (keep what Verilator -Wall
   really proves) and tell me what failed.
src/ and info.yaml untouched. Merge when every check is green. Reply in 3 lines: pass/fail, what changed, PR number.
```

**293.** 13:21

```text
Noted on yosys: [...] is checking it now. If [...] adds `make struct` (yosys check -assert), I'll tell you and you add
that box back to v01 in a later batch; if not, keep v01 as is. Continue with C3.
```

**294.** 14:05

```text
[...] added it: `make struct` (yosys check -assert + no-latch check, SRAM build with macro black-boxed and flop build;
0 problems, 0 latches), run by `make check` and in CI's verify workflow (PR #93, main 4a082d1, decision D547). In
batch C4, add the yosys box back to v01 citing make struct / D547 and restore "no latches, no combinational loops".
Merge main into the diagrams branch first so the citations exist. Then continue with v10–v12.
```

**295.** 14:05

```text
Refresh the gallery from origin/diagrams (latest 47e21e3, v01–v09 + applications) the same way as last time (temporary
worktree, remove it after). Push, check the live page, reply in 2 lines.
```

**296.** 14:20

```text
Run ids: put every CI run id the diagrams cite into one constants file (e.g. diagrams/gen/runs.py: GDS, SDF, NETEQ,
POWER, VERIFY, TEST, FULL...) and use it everywhere, in SVG text and DIAGRAMS.md, so a final stamp changes them in one
edit. For now use the same ids the docs on main cite (e.g. gds 50574104214 as in VERIFICATION.md §8), so docs and
diagrams agree; the final README/stamp pass will move both to the final-set runs together. Note this in PLAN.md.
After C5 (v13–v15): write a short handoff in PROGRESS.md / your scratch (done, next batches, rules, run-id file), then
tell me. You're at 55 % context, so I'll have you /clear and continue fresh.
```

**297.** 14:31

```text
Continue the diagrams task from your handoff in [private file] (branch "diagrams" in this worktree, latest c713d35).
Read it, PLAN.md, diagrams/gen/runs.py and the skill file .claude/skills/numbered-flow-diagram/SKILL.md first.
Next: C6 (v16–v18), then C7–C9 (v19a/b/c interop, v20–v24), then D1/D2 (dedicated protocol diagrams), then the finish
(run.py + package.py + check.py, 0 warnings, DIAGRAMS.md complete).
Rules unchanged: ≤3 diagrams per batch; every number from the cited file; "simulation only"/"example setup" where
true; check every PNG light and dark; run ids only via runs.py; push after each batch, no PR; one PROGRESS.md line
updated in place.
Report ≤3 lines per batch. When you reach ~60 % context, update the handoff and tell me.
```

**298.** 14:53

```text
Continue the diagrams task from your handoff in [private file]: D1, D2, then the finish (run.py + package.py +
check.py, 0 warnings, DIAGRAMS.md complete with the index table of all 131 programs). Same rules. When done, open ONE
PR "diagrams: numbered flow diagrams" from the diagrams branch but don't merge; tell me the PR number.
```

**299.** 14:54

```text
[...]'s review of v04–v15 (c713d35): 10 problems, plus one still open from round 2. Fix them in a dedicated batch
before the finish, without restyling:
1. v08_random: "87 generators, 84 of the 112 programs" (not "every program").
2. v04_bounds: "every step of the 99 programs in test_sweep.py"; drop "paper".
3. v09_coverage: frame label "make cov on a PC at b3cea74; formal covers in verify.yaml" (code coverage is a local
   run, not CI).
4. v09_coverage: "167 system tests, measured at b3cea74; the 191 in diagrams 7 and 12 includes later tests".
5. v06_engine_lockstep: "the spec's UART, SPI and I2C programs, plus WS2812 and Manchester".
6. v05_block_tests: add "the three Ethernet helpers are proven only inside the eth_rx proof".
7. v12_gate_level: X power-up note becomes "On the Gate 2 netlist, 164 of 167 pass with GL_RAND=0 (3 X-pessimism
   fails); not rerun on 7d1918a".
8. v12 step 1: add "src/ = rtl-freeze, the same RTL as the Gate 2 netlist in diagrams 13–15".
9. v10_formal step 4: add "plus bounded checks: link receiver-cut bmc 16, top whole-chip idle bmc 40".
10. v15_signoff: src/ in the Inputs colour, GDS as the result box, arrows into the checks as Files/Result, not
    Stimulus; legend must match.
11. fault_testing (open since round 2): receiver box labelled "Receiver (in the shipped campaign: uart_rx on E1 via a
    jumper)", drawn inside the chip outline; step 6 = receiver events -> RP2350.
Check each against its cited file, light and dark, 0 warnings. Push, report ≤3 lines. [...] is now reviewing v16–v24
too; I'll send those findings next.
```

**300.** 15:13

```text
[...]'s round 4 read 1370802, before your C10 fixes. New items to fix now:
10. v21_scenario step 3: "BACKEND=rtl for scenarios that list it (uart_echo, can_uart)"; and since v21 and hil_ci are
    near copies, keep v21 as the verification view and make hil_ci's text link to it (or merge them; your choice, say
    which).
11. v24_overview: "Mutation: broken RTL must fail a formal proof" (not "a test").
12. v24_overview: replace "every program" with the real counts (e.g. "112 programs; 84 with random generators; 99 in
    the arming sweep"), and check v03 for the same overclaim.
Also confirm in one line each that items 1–9 and the v15 colours from rounds 2–4 are fixed in 81cfcde (fault_testing
receiver inside the chip, v04 99 programs, v05 Ethernet helpers, v06 wording, v08 84/112, v09 PC run at b3cea74, v10
bounded checks, v12 X note, v12 same-RTL link).
Push to the diagrams branch (PR #94 picks it up), check PR #94's CI is green, don't merge. Then write the handoff and
stop. Report ≤5 lines.
```

**301.** 15:13

```text
The diagrams are in PR #94 (branch "diagrams", 60 diagrams, DIAGRAMS.md with the 131-program index); link them by
relative path.

Task: rewrite README.md of NotCleo/JS-PE (Cleo) for the Jane Street judges, on a new branch readme-v2 from main. Don't
merge: it lands after PR #94.
Inputs: [private file] (Jane Street criteria: flexibility first, readability weighed heavily; TT docs rules; hand-off
checklist; reading order), and the existing README, WRITEUP, VERIFICATION, ARCHITECTURE, ISA_REFERENCE,
PROTOCOL_MATRIX, PROGRAMS_BY_PROTOCOL, CAPABILITY, LIMITS, AI_USAGE, LLM_FAILURES, POWER, DECISIONS docs.

Hard rules
- Every number, name, link and run id comes from the repo or a link already in it. No invented numbers, prices or shop
  links (for parts with no link in the repo, write "generic part, any distributor").
- Tables: max 4 columns; if more are needed, split into several tables one below another. No horizontal scrolling.
- No new images in docs/ (image budget D535: docs/ is at ~888 kB of 1 MB). Use the existing floorplan.jpeg and
  architecture.svg, and diagrams/ SVGs (outside docs/).
- README stays a guide: put long detail in docs/ and link it. Target ≤ ~700 lines.
- docs/info.md must stay Tiny Tapeout-compliant (How it works / How to test / External hardware); update it only to
  match facts.
- Don't touch src/, info.yaml, the 4 Criterion 6 files, diagrams/. Keep the counts line and doc_lint green (update
  doc_lint's section anchors if headings move; fresh_clone_check.sh finds "Reproduce" by title, so keep a "Reproduce"
  section).

Structure, in this order
0. Title "Cleo: a programmable protocol emulator ASIC". Only these badges: gds, docs, test, verify, fpga (CI workflow
   badges); remove the others.
1. Summary: 3 strong lines + the layout picture (floorplan.jpeg, TT viewer colours) + the 3D GDS viewer link. Near the
   top: "Diagram gallery: https://notcleo.github.io/cleo-gallery/" and its highlights video.
2. The challenge: 3 lines from readme_research.md §1, with the Jane Street link.
3. README map: table section → what it covers.
4. Deliverables
   4.1 Sign-off results, as an ASIC hand-off would list them, in small tables: timing (corners, setup/hold slack,
   clock), area (tiles, utilisation, cells, SRAM macro), power (workloads, corners), physical checks (DRC, LVS,
   antenna, TT precheck, IR drop), extra sign-off TT's flow doesn't give (netlist equivalence, SDF timing sim,
   gate-level sim, formal). Each with its run link.
   4.2 What we hand over: deliverable → where in the repo (RTL, SDC, netlist, GDS/LEF via CI artifacts, reports,
   tests, toolchain, programs, FPGA bitstreams, docs).
   4.3 Try it: demo board and FPGA (Arty S7-25) quick steps, linking the matching numbered diagrams; hardware required
   table.
   4.4 Extra hardware per protocol: item | needed for | link (from repo docs only).
   4.5 Hardcaml translation: src_hardcaml/, what it is and its stated status (builds; not simulated or
   equivalence-checked).
   4.6 Repository map: tree, depth 1, one comment per folder.
5. Architecture and ISA: architecture diagram; block -> RTL file table; ISA summary sheet in the style of a RISC-V
   reference card (instruction classes, guard/condition forms, registers and control registers, modes; split tables);
   design choices with justification (choice | why | alternative rejected); strengths and limitations (ISA,
   firmware/toolchain, verification, architecture, ASIC implementation; separate small tables); flexibility proven
   after RTL freeze (trial result table + the 4-step "add a protocol" walkthrough); cycle counts (per instruction
   class, per protocol max rate where the repo states it).
6. Verification and sign-off: method -> tool -> what it proves -> result/run (split if needed), linking diagrams
   v01–v24 (overview v24 first); a short table "what each method catches that the others don't" (functional sim vs
   formal vs gate level vs equivalence vs SDF vs interop).
7. Protocols: per-family tables (protocol, roles, modes/options, program link); the general "how a protocol runs"
   diagram and the dedicated ones; the 5 application diagrams with one line each; IO usage per protocol (link
   PROGRAMS_BY_PROTOCOL); writing your own protocol (template sw/trial/new_protocol.py + walkthrough). Per-protocol
   power and waveforms only where they exist in the repo.
8. AI usage: stage timeline (stage, dates, model, outcome), where the AI went wrong (link LLM_FAILURES, top 5 inline),
   languages/tools/libraries/hardware used, and changes we made beyond what the AI first wrote (only what
   DECISIONS/LOG show).
9. Reproduce (keep the existing commands), licence, credits.
Commit by section; push the branch. Report after the outline (headings only) before writing the body, then when done,
in ≤5 lines.
```

**302.** 15:17

```text
Outline approved, with these notes:
- Go ahead and write the body. Keep a short glossary (5–10 terms: engine, guard, slot map, arming bound, host link,
  ISS, lockstep, GL) as the last subsection of section 9 or linked from the README map; readability counts heavily.
- 7.6 Power and waveforms per protocol: include only what the repo has (POWER.md workloads, SIGROK/waveform files); if
  it's thin, fold it into 7.2 and drop the heading.
- docs/info.md: yes, update it to the 50c9b86 final runs (191/191 GL, gds 50610213595, sdf 50610217136, neteq
  50610219945, power 50610223642) after checking each number in its run/doc; keep the TT three-section format.
- Diagram links: check doc_lint against a temporary merge with origin/diagrams as you said. PR #94 will merge soon;
  then rebase readme-v2 on main.
Report when the body is done, ≤5 lines.
```

**303.** 15:22

```text
[...]'s final check: all 14 fixed. Last two items:
1. DIAGRAMS.md bridge_uart_spi and bridge_i2c_uart Status notes: cite "sw/tests/test_bridge.py (ISS),
   test/test_bridge.py (RTL)"; scenarios/bridge_uart_spi.yaml has no rtl backend, so don't cite it for RTL.
2. gen/check.py can't run from a fresh clone (it needs _registry.json, which isn't committed): make check.py build the
   registry itself (call run.py into a temp dir) or add a one-line "python3 diagrams/gen/run.py /tmp/dg && python3
   diagrams/gen/check.py /tmp/dg" to DIAGRAMS.md; prove it prints 0 mismatches from a fresh clone.
Push, wait for PR #94's checks to be green, then merge PR #94. Reply in 2 lines with the merge commit. Then you're
done for today: /exit.
```

**304.** 22:58

```text
PR #94 is merged into main (a2a0d2b). Finish the 50 MHz-only change, then rebase readme-v2 on main, run doc_lint (must
be 0 findings now with diagrams/ present), push, and open a PR "README rewrite for judges" (don't merge). Check its CI
is green.
Then write a handoff in [private file] (README PR number, open notes, gallery refresh still to do, then the stamp +
final set steps) and tell me. You're at 81 %; I'll /clear you after.
```

## 2026-12-22 (13 prompts)

**305.** 01:07

```text
Read your handoff at the top of [private file] first.
1. Fix the judge review of PR #95 (branch readme-v2) in that PR, checking each against its source:
   a) One baseline everywhere: "as of 50c9b86" with its final runs: gds 50610213595 (GL 191/191), sdf 50610217136,
   neteq 50610219945, power 50610223642, verify 50610209062, test 50610226424. Add these runs with their numbers to
   LOG_INDEX, VERIFICATION §4 (plus a one-row "final run = Gate 2 sign-off" comparison: setup/hold slack, area, GL
   count), SDF_SIM, POWER, NETLIST_EQUIV and info.md; README's first screen gets one "as of" line only. Keep older
   runs as history.
   b) Coverage (5.4, 6.1): add "local make cov, b3cea74, 167 system + 65 block tests".
   c) FPGA (1, 4.3, 6.2): "one Arty S7-25 board, team member's report of 18 Dec (FPGA_MANUAL_ARTY_S7.md); no captures
   in the repo". Don't commit any captures.
   d) IR drop (4.1): lead with the hand estimate (4.2 % VDD + VSS worst); PSM 0.38 mV labelled "rails and vias only,
   optimistic".
   e) 4.3: one line: the echo script runs at 50 MHz, host/examples/ at 48 MHz; build the image at the demo's clock.
   f) 5.5 heading: "Adding or changing a protocol after tape-out (shown on the FPGA)"; keep the old heading text as an
   anchor if WRITEUP links it.
   g) Section 1 flexibility bullet: link the trial and the 4-step guide; "4 of 5 passed; LPC failed only the sigrok
   decoder check"; don't list UART/SPI/I2C as "not designed in". Add "flexibility trial" to the README map row for
   section 5.
   h) 5.3: shorten "Alternative rejected" to a few words; 7.2: one link per family into PROGRAMS_BY_PROTOCOL instead
   of file lists. Aim for ~700 lines by moving detail to docs/, not deleting facts.
   doc_lint 0 findings; push; wait for green; merge PR #95.
2. Gallery refresh from a worktree of origin/main; remove the worktree.
3. No stamp commit unless a count changed since 50c9b86 (say if one did).
4. Final set on the PR #95 merge commit (= FINAL): dispatch gds, sdf, neteq and power (not full.yaml); wait until
   every workflow is green on that exact commit, GL 191/191; report each run id. These newer runs are confirmations;
   the docs keep citing the 50c9b86 set.
5. scripts/fresh_clone_check.sh --remote must pass. After that, no commits from anyone.
Reply ≤3 lines per step; update your handoff if context passes 70 %.
```

**306.** 10:39

```text
Task: redo README section 5.2 (ISA reference card) in the style of the RISC-V RV32I summary card (one page: a
bit-field figure of the instruction formats, one table of every instruction sorted by opcode with columns op |
function bits | format | assembly | description | operation, then short notation bullets). Branch isa-card from main
(5f3adad), one PR.

Source of truth: docs/spec/isa.yaml only (cross-check with docs/ISA_REFERENCE.md and docs/spec/ISA.md; report any
disagreement instead of guessing). Do NOT edit sw/gen_isa.py, sw/jspe_asm.py, sw/jspe_iss.py, docs/spec/isa.yaml
(Criterion 6 test), src/ or info.yaml.

Build
1. scripts/isa_card.py reads isa.yaml and writes:
   a) diagrams/isa/formats.light.svg + .dark.svg: bit-field figure of every instruction format (bit positions on top,
   field names in boxes, field widths underneath, format name on the right), same look as the diagrams/ style (Inter,
   colours by meaning, 760–960 px wide).
   b) docs/ISA_CARD.md: Table 1, all instructions sorted by opcode (op | function bits | format | assembly |
   description | operation in RTL-like notation, flags affected); Table 2, guards/conditions (encoding | syntax |
   meaning); Table 3, registers and control registers (index | name | bits | meaning); Table 4, modes/options; then
   notation bullets (imm, rs, rd, T, CY, guard, slot, arming bound ...) and aliases (addi/cmpi/jmpa).
   c) docs/ISA_CARD.pdf: one landscape page with the figure + Table 1 + notation (reportlab or similar; install with
   pip if missing).
   d) --check mode: exits non-zero if the committed outputs differ from what isa.yaml gives. Add it to the docs
   workflow and to make check.
2. README 5.2: the formats figure (light/dark <picture>), then per-class tables with at most 4 columns (instruction |
   encoding | operation | description), one table per class (ALU, shift, memory, control flow, pin/shift-unit, timer,
   system...), the notation bullets, and links to docs/ISA_CARD.md and the PDF. Keep the existing 5.2 anchor so links
   still work. No new images in docs/ (budget D535); the SVGs live in diagrams/isa/.
3. doc_lint 0 findings; every opcode, bit range and mnemonic must match isa.yaml (the --check proves it).
Look at the rendered SVGs (light and dark) and the PDF before committing. Push, open the PR, wait for green, merge.
Then the final set on the merge commit: dispatch gds, sdf, neteq, power (not full.yaml), wait until all green (GL
191/191), run scripts/fresh_clone_check.sh --remote. No commits after that.
Report: PR number, instruction count in the card, any isa.yaml vs doc disagreement, final run ids. ≤8 lines.
```

**307.** 12:24

```text
Branch cleanup, no commits:
1. List every remote branch except main. For each, confirm it is fully merged into main (git branch -r --merged
   origin/main); delete the merged ones from GitHub. Stop and show me any branch that is NOT merged.
2. Remove the worktree <workdir>/<worktree> (check it's clean first) and every local branch except main, in
   <workdir>/JS-PE.
3. Keep all tags (rtl-freeze, rtl-freeze-g1, signoff-v1, archive/*).
4. Don't touch the running final set on ea90da6.
Report the final remote branch list and tag list in 3 lines.
```

**308.** 12:35

```text
For the 8 local branches:
1. Make a local backup of all 8 first: git bundle create ~/cleo-branch-backup-2026-12-22.bundle flow-a flow-b flow-c
   flow-d flow-e flow-f info-ethernet pre-final-push-backup, and verify it (git bundle verify).
2. flow-a..flow-f and info-ethernet: scan their commits for secrets, [private file], [private file], personal names or
   outside-project references; if clean, push them as archive/<name> tags; if not, leave them only in the bundle and
   tell me why.
3. pre-final-push-backup: don't push it anywhere; it stays only in the bundle.
4. Then delete all 8 local branches. No commits to main; don't touch the running final set.
Reply in 3 lines.
```

**309.** 13:47

```text
Context: an external tool (Gemini) edited 52 README.md files in <workdir>/JS-PE (uncommitted: 1878+/1448−, no
untracked files). Its audit is at ~/review-external.md. origin/main is ea90da6.

Step 0 – move Gemini's edits out of the main folder:
a) In <workdir>/JS-PE: confirm git status shows only modified *README.md files (stop and tell me if anything else is
modified or untracked). Save them: git diff > ~/gemini-readmes-2026-12-22.patch (and check the patch is non-empty).
b) Restore <workdir>/JS-PE to a clean main: git restore '*README.md'; git status must be clean; git pull --ff-only.
c) Create the review copy: git worktree add <workdir>/<worktree> -b readme-review origin/main; cd
<workdir>/<worktree>; git apply ~/gemini-readmes-2026-12-22.patch; git status shows the 52 READMEs modified. Don't
commit them as they are. Work only in <workdir>/<worktree> from now on.

Step 1 – review in <worktree> and keep only what passes ALL of these rules (edit or revert each file; git diff
origin/main shows what Gemini changed):
- Every number, run id, path, make target and command must exist/match the repo. Run every fast command (<15 s); check
  every `make <target>` exists in the Makefile; drop what doesn't exist. Slow commands may stay if marked "(slow: ~N
  min)" with N from the docs.
- Known Gemini errors: no prefetcher exists (removed, D438): delete every "prefetch"/"jmp folding" claim. "65 human
  decisions", "8 architectural overrides", "21 protocol pins": keep only if you can count them in the repo.
- Keep every PR #95 judge fix: heading "Adding or changing a protocol after tape-out (shown on the FPGA)" (never
  "post-silicon"); FPGA "one Arty S7-25 board, team member's report of 18 Dec, no captures in the repo"; coverage
  "local make cov, b3cea74, 167 system + 65 block tests"; IR drop leads with the 4.2 % hand estimate, PSM "rails and
  vias only, optimistic"; echo script 50 MHz vs host/examples 48 MHz; one "as of 50c9b86" line.
- Style: plain, factual wording. No "tapeout-grade", "competition-winning", "exemplary", "extraordinary",
  "world-class", no self-scores, [publishing rules]. Tables max 4 columns (split otherwise). No new images in docs/.
- Root README: the origin/main version is the base. Accept only: (a) a short snapshot table near the top (≤4 columns,
  ≤10 rows, each row linked to its run/doc), (b) the real 8-word uart_tx.s program inline in the walkthrough, copied
  from docs/spec/programs/uart_tx.s with its .deadline, (c) demo build outputs into build/ (AUD-13), (d) run id fixes
  AUD-02/AUD-03. Keep the isa_card block, doc_lint count lines, the anchors (#6-verification-and-sign-off,
  adding-or-modifying-a-protocol-post-silicon-4-steps) and the Reproduce section intact.
- Subfolder READMEs: keep useful additions (breadcrumbs, file tables, real commands, AUD-01 fpga/handover board
  status, AUD-11 Gate 2 vs 50c9b86 run relationship, AUD-12 missing test files) after checking each row; cut padding.
- doc_lint 0 findings; isa_card.py --check clean; scripts/fresh_clone_check.sh passes.
Commit in groups (root README, test/fpga/host/src_hardcaml/docs READMEs, files/ READMEs), push readme-review, open PR
A, wait for green, merge.

Step 2 – PR B (non-README fixes) on a new branch from main, in <worktree>: AUD-03 in docs/WRITEUP.md (ARP run
49995903953), AUD-04 (escape the pipe in diagrams/DIAGRAMS.md AND its generator string), AUD-05 (font fallback in
diagrams/gen/dg.py: INTER_DIR, ~/.local/share/fonts, then DejaVu with a warning; output byte-identical when Inter is
present), AUD-06 (diagrams/gen/runs.py -> 50c9b86 final ids; regenerate; check.py 0 mismatches), AUD-07, AUD-08 (add
the missing .md files to doc_lint DOCS; fix the new findings that reveals), AUD-09 (PROGRESS.md), AUD-10
(NETLIST_EQUIV "191/191 on 50c9b86, 167/167 at Gate 2"). Skip AUD-14 and AUD-15. Open PR B, wait for green, merge.
Then refresh the gallery from origin/main.

Rules: don't touch src/, info.yaml, the 4 Criterion 6 files, test/, formal/, host/ code or fpga/ code. No final set
(revision mode). When both PRs are merged: git -C <workdir>/JS-PE pull --ff-only, remove the <worktree> worktree and
its local branches, keep ~/gemini-readmes-2026-12-22.patch.
Report: for PR A, which Gemini changes you kept, changed or dropped (one line per group, plus every factual error
found); for PR B, one line per AUD item. ≤15 lines.
```

**310.** 14:44

```text
Revision mode: docs PRs may merge to main freely from now on; the final set runs once, just before submission. So
after merging, fresh_clone_check --remote will report gds/sdf as "older than HEAD": that's expected now; don't
dispatch gds or the final set, just report the rest of its result.
After the cleanup, give me the report I asked for: PR A (#97) which Gemini changes you kept, changed or dropped (one
line per group, plus every factual error you found, e.g. prefetch), PR B (#98) one line per AUD item. Then update your
handoff in [private file] (you're at 66 %).
```

**311.** 15:24

```text
Read your handoff in [private file] first. One docs-only PR from main c92ac3c:
1. README quick start: `make formal B=arb` rewrites formal/RESULTS.md. Replace it with a quick-start command that
   leaves the tree clean (run that proof into build/ without updating RESULTS.md, if the Makefile allows it without
   code changes), or move it to the longer runs labelled "updates formal/RESULTS.md". After the quick start, git
   status must be clean.
2. [...]'s review of c92ac3c (check each against its source):
   a) test/README.md:31: count test*.py files in test/ and fix "191 in N files" ([...] counts 32).
   b) README.md:17 and :21: add "(Gate 2 netlist, same src/)" to the power and netlist-equivalence snapshot rows.
   c) README.md:11–22 and :32: caption the snapshot table "As of 50c9b86, src/ = tag rtl-freeze" and cut line 32 to
   what the table doesn't already say (keep the counts line doc_lint needs).
   d) README.md:13: cite .github/workflows/gds.yaml (ihp-sg13cmos5l) as the source for the process name.
   e) test/README.md:1: add test-par to the commands that need .venv active.
   f) test/README.md:65: "System-test logs in test/last*.log, block-test logs in test/unit/last_*.log, make cov logs
   in build/cov/log/."
   g) src_hardcaml/README.md:10: add hardcaml run 50610249968 with its head commit and trigger (manual dispatch) to
   LOG_INDEX, or drop "on 50c9b86" if you can't confirm it.
doc_lint 0 findings; fresh_clone_check local checks pass (gds/sdf "older than HEAD" is expected in revision mode).
Merge when green. No final set. Reply ≤5 lines.
```

**312.** 15:37

```text
Make a Gource video of the whole JS-PE history (no commits to JS-PE until the last step).
1. Check: gource --version; ffmpeg (use the imageio-ffmpeg one from the gallery work via FFMPEG=<path> if there's no
   system ffmpeg). Run everything under nice -n 10.
2. Render from <workdir>/JS-PE (main, full history), 1920x1080 at 60 fps, piped straight to ffmpeg (no huge .ppm on
   disk):
   gource -1920x1080 --seconds-per-day 1 --auto-skip-seconds 0.3 --max-file-lag 0.2 --title "Cleo (JS-PE): commit
   history" --hide mouse,progress,usernames --key --date-format "%d %b %Y" --background-colour 0d1117 --font-size 18
   -o - | $FFMPEG -y -r 60 -f image2pipe -vcodec ppm -i - -c:v libx264 -preset veryfast -crf 26 -pix_fmt yuv420p
   /tmp/gource_full.mp4
   (if no display is available, use xvfb-run -s "-screen 0 1920x1080x24"; tell me which you used)
3. Speed it up 2x: -vf "setpts=0.5*PTS" -r 60, H.264 CRF 26 -preset veryfast -> cleo-gallery/video/cleo_history.mp4.
   Target ≤ 60 s and < 10 MB; if longer, raise the speed until it fits and tell me the factor.
4. Preview GIF: 480 px wide, 12 fps, the most active ~15 s (or the whole video sped up to ~15 s),
   palettegen/paletteuse -> cleo-gallery/video/cleo_history.gif, < 8 MB.
5. Look at 3 stills from the MP4 (start, middle, end, with -ss before -i) to check that it shows the project's files
   and no personal names; show me the sizes and lengths.
6. Gallery: add a "Project history" section at the top with the MP4 embedded (<video controls muted loop playsinline
   poster=...>) + download link; push cleo-gallery and check the live page.
7. JS-PE, docs-only PR from main: in README section 1 (summary), one line under the gallery link: "Project history
   (Gource, 2x speed): <link to the gallery section>", with the GIF shown inline from the gallery URL
   (https://notcleo.github.io/cleo-gallery/video/cleo_history.gif), not committed to JS-PE. doc_lint 0 findings, merge
   when green. No final set.
Reply ≤6 lines: video length, speed factor, MP4 and GIF sizes, gallery commit, PR number.
```

**313.** 15:51

```text
TASK
Create a simple Beamer presentation that walks through the Cleo project from start to end.
Source: docs/slides/cleo.tex. Diagrams: docs/slides/fig/*.tex (TikZ, one file per diagram). Output:
docs/slides/cleo.pdf.
Work on branch slides from main. Do not commit to main and do not merge until I approve.

STEP 0 (before any slide)
a) Check tools: latexmk (or pdflatex), beamer, tikz, booktabs, tikz-timing, pdftoppm. If any is missing, stop and tell
me what to install (you have no sudo).
b) Write docs/slides/fig/style.tex once: colours (dark blue accent; blue = data, orange = control, grey =
pins/external lines), block, arrow and numbered-circle styles, legend macro. Every diagram uses it.
c) Write docs/slides/facts.md: every number the slides will use, one line each, with its source file and line.
Baseline: "as of 50c9b86" final runs (gds 50610213595 GL 191/191, sdf 50610217136, neteq 50610219945, power
50610223642, verify 50610209062, test 50610226424). Slides take numbers only from this file. If two files disagree,
list both in a "Conflicts" section of facts.md.
d) Add \src{repo/path} so each slide's footer shows its source path.

RULES
- Documentation only: do not touch src/, test/, formal/, sw/, host/, fpga/ code, info.yaml or workflows.
- README: add one line near the top, under the gallery link: "Prefer slides? [Project walkthrough
  (PDF)](docs/slides/cleo.pdf)". No other README change.
- Every fact and number comes from the repo (via facts.md). Never guess. No source: write TODO on the slide and list
  it at the end.
- Number conflicts: collect them in facts.md and stop at the end of the current section to show me both values.
- Call the chip Cleo. [publishing rules], no repo names. No personal story.
- Known facts: the 1-word prefetch and jump folding exist (D018/D025; D438 removed only pfm). The FPGA run is "one
  Arty S7-25 board, team member's report of 18 Dec, no captures in the repo". Coverage is "local make cov, b3cea74,
  167 system + 65 block tests". IR drop: hand estimate 4.2 % first; PSM "rails and vias only, optimistic". sdf, neteq
  and power check the Gate 2 netlist (gds 49389605957, same src/).
- Images: reuse docs/images/floorplan.jpeg by path; don't copy images into docs/. PNG checks go to build/slides/.

LOOK
- Beamer, 16:9, default theme, white background, black text, one dark blue accent.
- No gradients, shadows, icons, boxes around text, animations or \pause.
- Title top left. Footer: section name, source path (\src), slide number.
- Same font and margins on every slide. Tables: booktabs, no vertical lines.
- Body text 10 pt or larger. If it doesn't fit, cut words or split the slide.

TEXT
- One main item per slide: a diagram, a table or a bullet list.
- At most 4 bullets, at most 10 words each. No paragraphs.
- Tables: at most 7 rows and 4 columns (appendix tables may be longer).
- Short, plain titles (e.g. "Inside one engine"). Engineer's notes, short common words.
- No em or en dashes anywhere, and no "--" in text; write ranges as "3 to 4".
- No slogans, rhetorical questions or "not just X but Y".
- Banned words: seamless, robust, powerful, leverage, comprehensive, cutting-edge, innovative, delve, showcase,
  unlock, journey.

DIAGRAMS
- TikZ only, using style.tex. Blocks on a grid, straight or right-angle arrows, no crossings.
- Every arrow shows its direction and has a numbered circle (1, 2, 3 ...). Small legend in a corner.
- Under the diagram, a step list: one line per number, at most 8 words. At most 7 steps; split into two slides if
  more.
- UML sequence diagrams for exchanges over time (host load, I2C, USB, Ethernet); UML state diagrams for state
  machines; block diagrams for structure; tikz-timing waveforms for timing.

SLIDES  [D] diagram, [T] table, [B] bullets
Overview
 1 Title: name, one line, layout render, repo link, commit hash
 2 At a glance [T]
 3 Requirements and where to find them [T]
 4 Why this chip: vs FPGA, PIO, dedicated IP [T]
Architecture
 5 System view: host, 3-pin link, Cleo, device [D]
 6 Chip block diagram [D]
 7 Inside one engine [D]
 8 Fetch slots, prefetch and latched events [D waveform]
 9 Design decisions: choice, other options, reason [T]
ISA and tools
10 guard : operation, and the 6 formats [T]
11 Example: UART TX, code next to its waveform [D]
12 Toolchain, from one ISA file [D]
Protocols
13 Protocol list: role, speed, evidence [T]
14 UART, SPI, I2C [D sequence; one slide each if needed]
15 Protocols added by program only [T]
16 10BASE-T path [D]
17 USB low speed path [D sequence]
18 Other uses: bridges, monitors, fault injection [T]
Verification
19 Verification layers and what each one catches [D]
20 RTL and simulator lockstep [D]
21 Formal proofs and mutation tests [T]
22 Coverage and gate-level results, including failures [T]
23 Bugs found: bug, caught by, fix [T]
Physical design
24 RTL to GDS flow [D]
25 Floorplan: layout render with labels [D]
26 PPA [T]
27 Sign-off: slack per corner, DRC, LVS, antenna, IR drop [T]
How it was built
28 Repo map [T]
29 CI jobs: trigger, what it checks [T]
30 LLM usage: phase, model, human role [T]
31 LLM failure points: failure, caught by, fix [T]
32 FPGA status: tested, not tested [T]
33 Limits and next steps [B]
Appendix
A1 All instructions [T]
A2 All protocols and modes [T]
A3 Pinout and external parts [T]
A4 Host link and program loading [D sequence]
A5 Timing constraints and flow settings [T]
[...] Glossary [T]

HONESTY
- Mark every speed as simulation, FPGA or silicon.
- State that Cleo has not been tested in silicon.
- Show failed runs and known limits as they are (e.g. the trial's LPC FAIL, sigrok's 12 failures).

STEPS
1. Step 0 (tools, style.tex, facts.md, \src).
2. Build slides 2, 6 and 10 only. Compile, convert to PNG (pdftoppm -r 110 into build/slides/), look at them. Stop and
   wait for my approval of the style.
3. Build the rest one section at a time; compile after each; stop at a section end only if there are number conflicts.
4. Convert every page to PNG and check for overflow, overlaps, crossed arrows, small text and missing step numbers;
   fix them.
5. Search all slide sources, including fig/*.tex, for em/en dashes, "--" in text and the banned words; remove them.
6. Report in under 15 lines: slide count, TODO list, number conflicts, file paths, PDF size. Then stop; on my
   approval, commit to branch slides, open a docs-only PR, merge when green (no final set).
Update your handoff in [private file] if context passes 70 %.
```

**314.** 15:59

```text
Style approved, with these fixes applied to these slides and to all later ones:
1. Slide 2: basis for the process row is .github/workflows/gds.yaml (ihp-sg13cmos5l), not info.yaml.
2. Every diagram: legend in the same corner (top right), never in the middle of the drawing.
3. Slides 6a/6b: shared blocks (Engines E0 to E3, Arbiter/memory) at the same grid positions on both slides, so they
   read as one chip seen twice.
4. Numbered circles sit at the middle of a straight segment, never on an arrowhead.
5. Slide 4 (formats): check "64 words each way", the Clocks column and "ld 2 to 5, st 1 to 4" against ISA_REFERENCE.md
   and facts.md; if issue rate depends on the slot map, add one line: "Clocks: engine clocks per instruction; issue
   rate set by the slot map".
6. Use the space: scale each diagram or table to fill about 80 % of the body height (body text stays ≥10 pt; nothing
   overflows).
Then build the rest section by section as planned, and stop at a section end only for number conflicts. When all is
done, report as in step 6 and wait for my approval before committing.
```

**315.** 16:30

```text
Slides PR merged. One small follow-up docs PR from main:
1. p12: badges 1 and 2 touch; spread them along the time axis.
2. p8: arrows 2 and 6 crowd the top of the Sequencer box; move ALU so they don't share an edge.
3. p30: move "DRC, LVS, antenna" and "TT precheck" out of the Slow/Typical/Fast table into a separate 2-column table.
4. p33: check the three "14 to 20 Nov" phase dates and "65 logged judgement calls" against AI_USAGE.md and
   DECISIONS.md; fix or drop.
5. README line 739: "prefetcher (later removed)" -> "prefetch mode pfm (later removed); the 1-word prefetch stays
   (D018/D025)".
Rebuild the PDF, look at the changed pages, doc_lint 0, merge when green. Then update your handoff in [private file]
and stop.
```

**316.** 16:40

```text
Read your handoff in [private file] first (main 9f3e237, next decision D555). Two tasks, in order.

TASK 1 – one docs-only PR from main:
a) "65 logged judgement calls" (README.md:728, docs/AI_USAGE.md:111, and anywhere else; grep): replace with the count
you can reproduce from DECISIONS.md (you found 55 lines marked as user decisions or approvals). State how it's
counted, e.g. "55 decisions in DECISIONS.md marked as the user's (grep for <marker>)". Same number everywhere, slides
included (rebuild the PDF if p33 or any slide shows it).
b) README quick start: `make formal B=arb` rewrites formal/RESULTS.md. Replace it with a command that leaves the tree
clean (if the Makefile allows it without code changes), or move it to the longer runs labelled "updates
formal/RESULTS.md". After the quick start, git status must be clean.
c) [...]'s review of c92ac3c (check each against its source):
   1. test/README.md:31: count test*.py in test/ and fix "191 in N files" ([...] counts 32).
   2. README snapshot rows for power and netlist equivalence: add "(Gate 2 netlist, same src/)".
   3. Caption the snapshot table "As of 50c9b86, src/ = tag rtl-freeze"; cut the counts line below it to what the
      table doesn't say (keep what doc_lint needs).
   4. Cite .github/workflows/gds.yaml as the source of the process name.
   5. test/README.md:1: add test-par to the commands that need .venv.
   6. test/README.md:65: "System-test logs in test/last*.log, block-test logs in test/unit/last_*.log, make cov logs
      in build/cov/log/."
   7. src_hardcaml/README.md:10: add hardcaml run 50610249968 (head commit, manual dispatch) to LOG_INDEX, or drop "on
      50c9b86".
doc_lint 0, merge when green. No final set.

TASK 2 – Gource video (gallery repo; JS-PE gets one README line), exactly as in this spec:
1. Check gource and ffmpeg (use the imageio-ffmpeg one via FFMPEG=<path> if needed). Everything under nice -n 10.
2. From <workdir>/JS-PE (full history), 1920x1080, 60 fps, piped to ffmpeg:
   gource -1920x1080 --seconds-per-day 1 --auto-skip-seconds 0.3 --max-file-lag 0.2 --title "Cleo (JS-PE): commit
   history" --hide mouse,progress,usernames --key --date-format "%d %b %Y" --background-colour 0d1117 --font-size 18
   -o - | $FFMPEG -y -r 60 -f image2pipe -vcodec ppm -i - -c:v libx264 -preset veryfast -crf 26 -pix_fmt yuv420p
   /tmp/gource_full.mp4
   (no display: xvfb-run -s "-screen 0 1920x1080x24"; say which you used)
3. Speed up 2x (setpts=0.5*PTS, -r 60, CRF 26, veryfast) -> cleo-gallery/video/cleo_history.mp4; ≤60 s and <10 MB,
   else raise the speed and tell me the factor.
4. Preview GIF: 480 px wide, 12 fps, ~15 s, palettegen/paletteuse -> cleo-gallery/video/cleo_history.gif, <8 MB.
5. Check 3 stills (start, middle, end; -ss before -i): project files visible, no personal names.
6. Gallery: "Project history" section at the top, <video controls muted loop playsinline poster=...> + download link;
   push and check live.
7. JS-PE docs-only PR: one line in README section 1 under the gallery link: "Project history (Gource, 2x speed)",
   showing the GIF from https://notcleo.github.io/cleo-gallery/video/cleo_history.gif and linking to the gallery
   section; nothing committed to JS-PE but the line. Merge when green.
Report ≤10 lines for both tasks. Update the handoff at 70 % context.
```

**317.** 19:51

```text
Make the "66 decisions" count safe: add a doc_lint check that recounts it with the AI_USAGE §2 rule and fails if
README, AI_USAGE, WRITEUP, facts.md or the slides disagree. Docs-only PR, merge when green.
```

## 2026-12-23 (7 prompts)

**318.** 11:52

```text
remove all branches and keep main intact
```

**319.** 11:54

```text
remove all commit ids from all README, it sounds very robotic, and like past commit references and PR numbers and all
that
```

**320.** 12:06

```text
TASK: three pictures at the top of README, in this order: (1) the existing layout picture docs/images/floorplan.jpeg
(unchanged), (2) directly below it a LABELLED LAYOUT, (3) directly below that a new ARCHITECTURE DIAGRAM. Docs/scripts
only; branch chip-pictures from main; one PR. Do not touch src/, info.yaml, src_hardcaml/, the 4 Criterion 6 files.
Chip name is Cleo everywhere (never REFLEX or JS-PE as the chip name).

PART A – data (laptop rules: no full GDS download, no local LibreLane)
1. From the final gds run on main (50610213595, or the latest green gds on main), fetch only the placed DEF (and the
   final netlist if needed) with scripts/gds_file.py range reads. Report sizes. If not reachable that way, stop and
   tell me.
2. Parse die and core area, every placed component (name, master, x, y, size), the SRAM macro, IO pins (name, edge,
   position), PDN stripes.
3. Assign cells to blocks: show me 10 real instance names first. Use hierarchy prefixes where present (engines E0..E3
   and, if the names allow, their seq/timer/shift/alu/epins parts; link; arb; mem/SRAM; feed; fifos; eth_rx and
   helpers; pins; sig; lfsr; top). Anonymous cells (_12345_): assign by connectivity to named flip-flops (majority
   vote over shared nets). Fill/tap/decap/antenna stay unassigned. Report the assigned share per block.

PART B – labelled layout (style of a labelled die shot)
- scripts/layout_map.py, deterministic: render the placement in die coordinates (cells as fine dots on a dark
  background, close to the Tiny Tapeout viewer look; SRAM macro as a block; power stripes as thin lines).
- Each block = a semi-transparent tinted REGION that follows its cells (density mask or concave hull of the 2nd–98th
  percentile, smoothed), outlined in the same colour, never one huge rectangle. Inside the region: block name (e.g.
  "Engine E2", "Host link", "SRAM 512 x 16", "Ethernet RX") and a small "cells / FFs" line. Engines E0..E3 in one hue
  family. Where blocks interleave, show the overlap honestly and keep labels readable (leader lines if a region is too
  small).
- IO: coloured bands along the die edges where the real pins sit, labelled ui_in[7:0], uo_out[7:0], uio[7:0], clk,
  rst_n, ena.
- Title "Cleo: where each block sits", subtitle "placement of gds run <id>, src/ = tag rtl-freeze"; scale bar in µm;
  legend.
- Output diagrams/layout/layout_map.png (~1800 px wide, < 600 kB) + dark version if cheap. Nothing new under docs/
  (image budget D535).

PART C – architecture diagram (hierarchical, numbered-arrow style)
- Build it from the RTL, not from any earlier picture: read the module instances in src/ (tt_um_notcleo_jspe and
  children) and list the real hierarchy and connections first.
- Use the diagrams/ generator and its skill (.claude/skills/numbered-flow-diagram): light + dark SVG in
  diagrams/01_concepts/ (or a new diagrams/architecture/), 0 warnings, check.py 0 mismatches.
- Layout: chip outline; pin plane across the top (input sync 2-FF, optional filter, logical pin distribution, pad
  control and output routing); left column host link, FIFOs, arbiter + slot map, SRAM 512 x 16 (flop build noted),
  memory feeder; centre four engine boxes E0..E3, each with sequencer, timer, shifter, ALU, logical pins; right column
  shared flags G0..G7 and shared 32-bit LFSR; Ethernet RX block with its RXD pad and memory ring path; external pins
  on the edges (ui_in, uo_out, uio, clk, rst_n, ena unused; host link ui_in[3], uo_out[4], uo_out[5]).
- Only real connections, and every arrow numbered with its direction, colour by kind (data, control, memory, pins),
  legend, and a step list below grouped as: program load, run, pin I/O, Ethernet RX. No engine-to-engine arrows unless
  the RTL has them (shared flags and memory are the real links). No block that doesn't exist in the RTL.
- Report every difference between this RTL-based diagram and docs/images/architecture.svg.

PART D – README and docs
- README section 1: floorplan.jpeg, then layout_map.png with a legend table (≤4 columns: # | block | what it does
  (ARCHITECTURE.md) | cells / FFs) and one line "Regions: cells of each block in the placed design (gds run <id>),
  drawn by scripts/layout_map.py", then the architecture diagram (light/dark <picture>) with its step list.
- Section 5.1: use the new architecture diagram; if docs/images/architecture.svg is no longer used anywhere, delete it
  (frees image budget) and update credits/DECISIONS (next free D number).
- Add both pictures to the gallery (Physical design and Concepts sections), rebuild, push.

CHECKS
- Look at both PNGs/SVGs (light and dark): no overlapping labels, no badge on an arrowhead, no arrow through a block,
  numbers match the step list and the legend table; per-block cell counts sum to the assigned total; totals match the
  DEF (33 473 standard cells + 1 macro, or explain the difference).
- doc_lint 0 findings; git status clean apart from the new and changed files.
- STOP before merging: show me both pictures (paths) and the hierarchy list. Merge only after I approve. No final set.
Report ≤10 lines.
```

**321.** 12:49

```text
Revise the labelled layout (scripts/layout_map.py). First open both reference images and study them:
~/gds-label-ref.png (the die-shot style I want) and the current diagrams/layout/layout_map.png.

1. Background = the real GDS render: use docs/images/floorplan.jpeg (Tiny Tapeout viewer capture of the same GDS).
   Register it to die coordinates (1724 x 711 µm): fit scale and offset using the SRAM macro corners (from the DEF)
   and the Metal4 power stripe x-positions; report the fit error in µm (must be < 5 µm; if not, render the GDS with
   KLayout in a CI job instead and tell me). Keep it fully visible: no dark overlay.
2. Regions in die-shot style: split the core into ~20 µm tiles; assign each tile to the block with the most cells in
   it (ignore fill/decap/tap). Merge each block's tiles into Manhattan (straight-edged) polygons; drop islands smaller
   than ~4 tiles (no label, no outline); fill tiny holes. No overlaps between regions.
3. Grouping: label on their own: Engine E0, E1, E2, E3, SRAM 512 x 16, Ethernet RX, Pins, Host link + FIFOs (if they
   share an area; otherwise separately). Merge the small interleaved blocks (arbiter, feeder, flags, LFSR, and any
   other block under ~1 000 cells) into one region "Shared logic" with a small sub-line listing them.
4. Style: tint 15–20 % opacity in the block's colour, 1.5 px solid outline in the same colour, engines in one hue
   family. One label per region, placed inside its largest open rectangle: bold name + one small line (e.g. "5 671
   cells"). White text with a thin dark halo, no boxes behind labels, no numbered badges on the image.
5. IO: a thin band along the top die edge itself at the real pin positions, split into labelled segments: uio[7:0],
   uo_out[7:0], ui_in[7:0], clk / rst_n / ena. No separate magnified strip.
6. Title "Cleo: where each block sits" + subtitle "GDS of run <id>, src/ = tag rtl-freeze"; scale bar; die size;
   nothing else in the margins.
7. Output diagrams/layout/layout_map.png (~1800 px wide, < 700 kB) + dark version only if it adds value.
8. Table for README (replace the current one), two tables, max 4 columns:
   Engines: | Engine | Cells | FFs | Share of logic cells |  (E0..E3 rows; one line under it: "each: sequencer, timer,
   shifter, ALU, four logical pins")
   Shared blocks: | Block | What it does | Cells (FFs) | Share |  (host link, FIFOs x8, pins, Ethernet RX, LFSR,
   feeder, arbiter, flags, SRAM macro + pin cells, clock tree and reset)
   Numbers as "5 671", shares to 0.1 %, the shares summing to 100 % of assigned logic cells (state the total).
Look at the result yourself next to ~/gds-label-ref.png: clean straight edges, readable labels, chip visible
underneath. STOP and show me the PNG path before merging.
```

**322.** 13:16

```text
All of this goes into PR #107. Do NOT merge until I approve the pictures.

1. LAYOUT MAP (approved, small changes):
   a) The empty right-hand area: give it its own region with a light grey tint and outline, labelled "Filler and decap
   cells" (one small line: "no logic"), same style as the other regions.
   b) Subtitle: "GDS of the final sign-off run; RTL frozen at tag rtl-freeze" (no numbers).

2. NO COMMIT IDS OR RUN NUMBERS IN READMEs:
   - Remove every visible commit hash (50c9b86, ea90da6, b3cea74, 7d1918a ...) and visible CI run number (e.g.
     50610213595) from README.md and every subfolder README.md (git ls-files '*README.md').
   - Replace with a short plain description that is itself the link: e.g. "[final sign-off
     run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595)", "[gate-level run](...)", "the frozen RTL (tag
     rtl-freeze)", "local coverage run, 16 Dec". Numbers may stay only inside URLs. No new claims.
   - Evidence docs keep their hashes and run numbers (LOG_INDEX, VERIFICATION, DECISIONS, LIMITS, WRITEUP,
     FLEXIBILITY_TRIAL, non-README files). If doc_lint requires the identical "Counts as of <hash>" line in README,
     change doc_lint so README uses the descriptive form (numbers still checked) and log it (next free D number).
   - Afterwards grep: no [0-9a-f]{7,40} hash and no \b[45][0-9]{10}\b run number visible in README text outside URLs.

3. README TOP SECTION:
   - Rename section 1 "Summary" to "Cleo: a programmable protocol emulator ASIC" (keep an anchor for old links; update
     doc_lint/anchors and any doc that links #1-summary).
   - Under the intro text, this table (and remove the same links from other spots, e.g. between the images, so nothing
     is duplicated):
     | Resource | What's in it | Link |
     | :--- | :--- | :--- |
     | Diagram gallery | <list what is really there: architecture, chip layout, protocol, application and verification
     diagrams, highlights video, project-history animation> | https://notcleo.github.io/cleo-gallery/ |
     | GDS viewer | Cleo's layout in 3D in the browser, all layers | <the existing viewer link> |
     | Challenge | the Jane Street protocol emulator ASIC competition: rules and judging |
     https://blog.janestreet.com/protocol-emulator-asic-competition/ |
     | Slides | walkthrough of the whole project (PDF) | docs/slides/cleo.pdf |
   - Then the three pictures: layout picture, labelled layout map + its two tables, architecture diagram + its step
     list.

4. ETHERNET DIAGRAM (redraw in the numbered-arrow style, diagrams/ generator and skill):
   - First check in src/ and docs which RTL modules exist only for 10BASE-T and which step each does (expected:
     jspe_eth_smp falling-edge sampling; jspe_eth_rx clock recovery DPLL, squelch, SFD detection, byte packing,
     writing the frame and status into the memory ring; jspe_eth_crc CRC-32 check; confirm whether jspe_feed is
     Ethernet-only or a generic feeder). TX: confirm it is only a program (eth_tx.s with crc32.s, lp_tx.s) on a normal
     engine.
   - Draw one 10BASE-T diagram (light + dark SVG): host (RP2350), host link + registers, program memory (frame buffer,
     RX slot ring), engine running eth_tx.s + feeder, the dedicated RX blocks, the pads (TXP uio[0], TXN uio[1], RXD
     uio[2]), and the Pmod (analog only: TX network, RX line receiver, RJ45 with magnetics, cable) marked "not built".
     Every arrow numbered with direction, colours by kind, legend, step list grouped TX and RX. Clock note: 40 MHz for
     10BASE-T. Simulation only.
   - Note under it (one or two lines): "Only 10BASE-T needed dedicated RTL: <the RX steps confirmed above>. TX is an
     ordinary program on one engine; every other protocol uses no protocol-specific hardware."
   - Use it in README (Ethernet part of the protocols section) instead of docs/images/ethernet.jpeg; if that image is
     no longer used anywhere, delete it and update credits/DECISIONS. Add it to the gallery.

5. Checks: look at every changed picture (light and dark): no overlaps, badges off arrowheads, numbers match the step
   lists; doc_lint 0 findings; git status clean apart from intended files.
STOP and show me: the layout map PNG path, the architecture diagram path, the Ethernet diagram path, and the grep
result. Merge PR #107 and push the gallery only after I approve.
```

**323.** 13:28

```text
One more change in PR #107 (still don't merge before my approval):
Replace the README pin table ("Pins | Use | Pins | Use", default pins per protocol) with:
1. A small drawing (diagrams/ generator, light + dark SVG, our own, not a vendor image) of the three Tiny Tapeout
   demo-board Pmod headers: INPUT = ui_in[7:0], BIDIR = uio[7:0], OUTPUT = uo_out[7:0]. Each a 12-pin header (pins 1–6
   top row, 7–12 bottom row, VCC and GND marked), with the bit carried by each signal pin. Take the Pmod pin to bit
   mapping from the repo (DEMO_BOARD.md, PINS.md) or Tiny Tapeout's published demo-board docs (cite the link); if
   neither confirms it, draw bit names only and say so. No FPGA pins anywhere (FPGA material is removed).
2. Under it, this table (max 4 columns): | Protocol | INPUT ui_in | BIDIR uio | OUTPUT uo_out |. One row per protocol
   family with default pins from docs/spec/PINS.md and the program headers: host link (fixed), UART (+RTS/CTS), SPI,
   I2C (open drain), CAN (open drain, transceiver), WS2812, Manchester, 10BASE-T (Pmod, not built), USB low speed,
   JTAG, SWD, plus any other family PINS.md lists. Cell format: "✓ (7: RX, 2: CTS)" with the bit numbers and signal
   names; "—" when unused.
3. One line under the table: "Default pins; a program can bind its logical pins to other pads. Only uio pads can be
   open drain. All I/O 3.3 V, no on-chip pull-ups." (check each statement against PINS.md before writing it).
4. Use the same table in docs/info.md's external-hardware part only if it fits the TT three-section format; otherwise
   link to the README table.
Check the drawing light and dark; doc_lint 0 findings. Include it in what you show me before merging.
```

**324.** 13:36

```text
yes apporved
```

## 2026-12-24 (16 prompts)

**325.** 01:13

```text
Five tasks, in phases, with stops. Docs, scripts and CI only: do NOT touch src/, info.yaml, src_hardcaml/, the 4
Criterion 6 files. Every number is measured or taken from the repo, never estimated. Laptop: heavy runs under [private
note removed], or in CI.

PHASE A – links table (small docs PR)
Add a row to the README links table: | GDS Explorer | Cleo's layout extracted and simulated in the browser: highlight
nets (clk, power), drive clk/rst_n/ena and the inputs, watch the outputs | <link> |. Find the working URL (try
https://gds-explorer.tinytapeout.com/?file=https://notcleo.github.io/JS-PE/tinytapeout.oas&pdk=ihp-sg13cmos5l and
variants; confirm it loads Cleo). Add 4 short "how to use on Cleo" lines below the table or in docs/DEMO_BOARD.md (ena
= 1, pulse rst_n, Auto clock, uo_out[4] idles high after reset; simulation is slow at 33k cells).

PHASE B – repository map as a tree (same PR)
Replace README 4.6 with a `tree`-style block (text, like Ubuntu's tree: ├──, └──), depth 2 for the main folders, one
short comment per entry, generated from git ls-files so it matches the repo. Merge PR A+B when green.

PHASE C – scenario list (STOP for my approval)
Write docs/scenarios/SCENARIOS.csv: one row per scenario with id, family, program, options (-D values), clock,
partner/bus model, what is measured. Cover: (1) chip start-up and load stages, (2) every program and every
preset/option row in docs/PROGRAMS_BY_PROTOCOL.md (131 rows) plus each documented mode axis at its listed values (e.g.
SPI modes 0–3, UART parity/stop/data bits, I2C 100/400 kHz, CAN 2.0A/2.0B/FD-listen, USB IN/OUT/SETUP), (3) idle, (4)
multi-engine combinations the repo tests (bridges, monitors, UART+SPI). Skip only what the repo marks unsupported, and
say why. Show me the row count per family and STOP.

PHASE D – cycle counts (after approval)
- scripts/cycles.py: for every scenario, run the cycle-accurate ISS (and the host-link model for loading) and record
  exact cycle counts per stage:
  start-up: rst_n release -> link idle; SYNC + ID reply; link speed change (16/8/4 clk per bit); STOP/RST; config
  writes (slot map, filters, pads); WRMEM of that program's real image (exact bytes on the wire, escapes included);
  RDMEM readback; init injection; RUN -> first pad edge.
  operation: per bit, per byte/word, per frame/transaction, turnaround/response latency, inter-frame gap: whatever
  applies to that protocol and mode.
- Spot-check 5 scenarios against RTL (cocotb, under flock) and report any difference (expect none: lockstep).
- Mark stages outside the chip (RP2350 boot, MicroPython, Tiny Tapeout design select, clk/rst set-up by the demo
  board) as "outside the chip, not counted".
- Output docs/CYCLES.md: tables of at most 4 columns (split per family), cycles + time at that scenario's clock (time
  = cycles / f), plus the measuring commit and command. README gets a short summary table (start-up + load for a
  typical program, and one line per core protocol) linking to CYCLES.md.

PHASE E – power per scenario (CI)
- Extend the power flow (power.yaml + test/power_gl.py) to run a matrix of workloads on the signed-off gate-level
  netlist: idle; program load; and one workload per scenario row that has distinct pad/engine activity (presets that
  differ only in constants may share a workload: list which share). 3 corners (slow, typical, fast) from the same VCD.
  Shard so the run stays under ~2 h. Keep the 4 existing workloads and confirm their numbers reproduce (10.78 / 11.32
  / 8.76 mW typical, etc.).
- Output docs/POWER.md tables (≤4 columns, split per family): Workload | Slow | Typical | Fast, clock noted per table;
  README gets the existing 4-row table extended with program load and one row per core protocol, linking to POWER.md.
  Each number cites its run.

PHASE F – waveforms (gallery only)
- For each scenario, write a windowed VCD from the ISS (pad-identical to RTL) with readable signal names: clk, rst_n,
  ena, host link (H_RX, H_TX, H_RDY), and the protocol's pads named by role (e.g. SCK, MOSI, MISO, CS). Use
  scripts/vcd_window.py if it fits.
- Per protocol, panels: (1) start-up and load (rst_n release, SYNC, load bytes, RUN; long stretches compressed with a
  marked gap), then (2..n) one panel per mode with a few transactions.
- Render each panel in Surfer: find a scriptable way (surfer --help: command files, state files) to load the VCD, add
  signals in order, set the time window and zoom, then capture the window (live display; no xvfb here). Same window
  size and theme for every panel.
- Stack each protocol's panels vertically into one PNG with a title bar per panel ("SPI mode 2, 4 MHz, 50 MHz clock,
  ISS"), ≤ ~2 MB per protocol image.
- Gallery: new "Waveforms" section, one entry per protocol (image + mode list + link to its program); push. README:
  nothing yet (I'll choose later).
- Check: open 5 stacked images and compare a few edges with CYCLES.md (bit periods, latencies).

Rules for all phases: tables ≤4 columns, plain wording, label every result "ISS", "RTL", "gate level" or "simulation"
as it is; no FPGA anything (removed). PR per phase (A+B, D, E, plus the gallery commit for F); merge each when green;
no final set. Report per phase in ≤8 lines; update your handoff at 70 % context.
```

**326.** 01:22

```text
TASK: show what Cleo is for, the way the competition organisers described it, and document the external parts and
wiring. Branch "applications" in this worktree (<workdir>/<worktree>). Another session ([...]) is working on main in
<workdir>/JS-PE on cycle counts, power and waveforms: don't touch docs/CYCLES.md, docs/POWER.md, docs/scenarios/, the
power workflow or the gallery's Waveforms section; rebase on origin/main before each push.
Do NOT touch src/, info.yaml, src_hardcaml/, the 4 Criterion 6 files. Chip name Cleo. No FPGA anything (removed,
D556). Every claim must be backed by a test, program or doc in the repo; label results "ISS", "RTL", "gate level" or
"simulation"; nothing is built in hardware.

The organisers' use cases (quote them in WRITEUP and README in your own short words):
 1) Sensor emulation: Cleo stands in for an I2C sensor and stretches the clock on one particular read, to see how the
    driver copes.
 2) Talking to real devices: Cleo acts as the UART, SPI or I2C controller in a system, and a new program is loaded
    when a different protocol is needed.
 They may also try a protocol of their own in simulation, so the setup must work on a clean machine.

PART 0 – check, then fill gaps (STOP after this part and report)
a) Use case 1: find whether i2c_tgt.s (options, FAULTS, register model) can stretch SCL on one chosen read only (e.g.
the 3rd read of register X), and which test shows it. If nothing shows exactly that, add: a scenario YAML + an ISS
test (sw/tests) + an RTL test (test/) where a controller reads the emulated sensor N times and only read k is
stretched by a set time; assert the stretch length and that the other reads are not stretched.
b) Use case 2: find a test that loads program A, talks, then loads program B on the same chip without a power cycle,
and talks again. If missing, add one (ISS + RTL): UART controller -> load SPI controller -> load I2C controller, each
talking to its bus model.
c) Own protocol on a clean machine: fresh clone into /tmp, new venv, follow only README's quick start + "add a
protocol" steps with sw/trial/new_protocol.py; build and simulate a new small protocol to a passing ISS test. Record
the exact commands and the time taken; fix the docs (not the tools) if a step is missing.
Report: what existed, what you added (with test names and counts), and the counts line changes. STOP for my OK.

PART 1 – applications, everywhere
Rewrite the applications material around the two organiser use cases first, then the existing ones (driver/firmware
testing for other peripherals, bus monitor, protocol bridge, fault and robustness testing, scenario files on ISS/RTL
in CI): README (short), WRITEUP, docs/CAPABILITY.md, diagrams/02_applications (redraw sensor_emulation and
controller_reload in the numbered-arrow style; update the others' text), slides (applications slide), gallery. Each
application: 4–6 bullets on how to do it, the program(s), the test that shows it, and "example setup" where JS-PE
doesn't run it end to end.

PART 2 – external parts table (README + docs, no links)
Replace the README "extra hardware per protocol" table (and any similar table in docs/) with: | Protocol | External
parts needed |. One row per protocol that needs parts, from docs/spec/PINS.md and the program headers (e.g. I2C: 2
pull-up resistors, value; CAN: transceiver + 120 Ω termination; RS-485/DMX/Modbus: transceiver; LIN: transceiver; USB
low speed: series and pull-up resistors, connector; 10BASE-T: Pmod (line driver, receiver, magnetics, RJ45), not
built; WS2812: 5 V buffer + series resistor; 1-Wire, DHT: pull-up; IR, DALI, SD card, etc.). Values only when the repo
states them. Remove every purchase/shop link from README and docs. One line under the table: "Schematics and wiring
pictures for each: diagram gallery (link)."

PART 3 – schematics (gallery)
For each table row, a clean schematic with schemdraw (pip install if needed): Cleo's pins by name (e.g. uio[5] SDA),
the parts with values, supply rails (3.3 V, 5 V where needed), the partner device; same style as diagrams/ (light +
dark if cheap). Keep the existing 10BASE-T analog PHY drawing's content but redraw it in the same style. SPICE extras:
only where they answer a real question (I2C pull-up rise time vs 100/400 kHz, Ethernet TX line levels, WS2812 level
shift); write the .cir files under diagrams/schematics/spice/, run them with ngspice if installed (else say so), plot
one result each; label them "extra, not required by the competition".

PART 4 – wiring pictures with the Tiny Tapeout demo board (gallery)
- Confirm from docs/DEMO_BOARD.md and Tiny Tapeout's published demo-board docs (cite links) which board ttihp27a chips
  sit on, its RP2350, and its three Pmod headers (INPUT ui_in, OUTPUT uo_out, BIDIR uio), with the Pmod pin to bit
  mapping.
- Draw our own clean isometric (3D-style) illustration: the demo board, a breadboard with the parts from Part 2, and
  colour-coded wires (red 3.3 V, black GND, others per signal, legend) to the right Pmod pins, for each protocol row,
  plus the two organiser use cases (sensor-driver bench: a controller under test wired to Cleo as the I2C sensor;
  controller in a system: Cleo wired to a UART device, an SPI device, an I2C device). Generated by a script (e.g.
  diagrams/gen/wiring.py with cairo/SVG), consistent style; never trace or copy a vendor photo or a Wokwi image. Label
  each "wiring guide; not built".
- Every pin in a picture must match the table in README (Protocol | INPUT ui_in | BIDIR uio | OUTPUT uo_out) and
  PINS.md.

PART 5 – placement and checks
- README: only the parts table (+ the one gallery line) and short application text; all schematics, SPICE plots and
  wiring pictures go to the gallery (new sections "Applications", "External parts and wiring"). No new images in
  docs/.
- Look at every picture yourself (overlaps, wrong pins, unreadable labels); doc_lint 0 findings; fresh_clone_check
  local checks pass; tests and counts updated if Part 0 added tests.
- One PR for the repo; gallery commits after rebasing on [...]'s. STOP before merging and send me: Part 0 report, the
  parts table, 3 schematics, 3 wiring pictures (one I2C sensor emulation, one controller reload, one with external
  parts like CAN or WS2812) as paths. Merge after my approval. No final set.
Report ≤12 lines per stop. Update your handoff in [private file] at 70 % context.
```

**327.** 01:23

```text
Approved: 303 scenarios, one option varied at a time. Notes:
1. 130 program rows: fix "131" everywhere it appears (README, docs, diagrams/DIAGRAMS.md index, docs/slides/cleo.tex +
   facts.md and the PDF, gallery, WRITEUP, info.md); grep for 131 and check each hit means the program rows.
2. Phase E power: group scenarios with the same pad/engine activity into shared workloads (~40–60), list in POWER.md
   which scenarios each workload stands for; keep the 4 existing workloads and their numbers.
3. Phase F waveforms: split a family's stacked image into 2–3 images by mode group when it has many modes (e.g. UART),
   each < ~2 MB.
4. [...] (another session, branch "applications") may add new tests for I2C sensor emulation (stretch on one chosen
   read) and for loading a new program without a power cycle; when its PR merges, add those as scenarios too. Don't
   edit its files.
Merge PR #108 when green, then start Phase D. Update your handoff now, and /clear-friendly handoffs between phases if
context passes 70 %.
```

**328.** 09:01

```text
Part 0 approved. Before Part 1:
1. Reload pads (D570): make it automatic: host/jspe.py load() (and any demo-board script that loads programs) stops
   the engines and releases or parks the previous program's pads before writing the new image, unless the caller opts
   out. Update the ISS/RTL reload tests to use the plain load() and prove the old pads are off. Host code only; no
   src/ change; FPGA-free.
2. The one break a later UART load sends: find the cause (pad enabled before its idle level is set?). If host-side
   ordering avoids it, fix it and test it; if it needs RTL, don't change src/: list it in LIMITS.md with the
   work-around.
3. Gate level: don't run gl-all locally. Write the counts as "RTL 193/193; gate level 191/191 (the 2 use-case tests
   run at gate level in the final gds run)". Update the counts line from this PR's own green CI runs (4 078 pytest,
   193 RTL) so doc_lint is back to 0.
Then do Parts 1 to 5 as in my task. Push the branch now (rebased on origin/main a5ed3e3) and open the PR as a draft so
CI runs; STOP before merging as planned, with the Part 1–4 samples.
```

**329.** 09:30

```text
Quick gallery fix (cleo-gallery repo only; no JS-PE commits). Rebase on origin before pushing: [...] may push gallery
commits too.

1. Waveforms readable at clock level:
- Render each panel yourself from its VCD as SVG in Surfer's look (dark background, green traces, bus value boxes,
  grey time ruler, same fonts), instead of Surfer screenshots (Surfer can't capture wider than the screen).
- Scale: at least 6 px per clock so every clock edge is visible, and the window = one complete transaction of that
  mode (e.g. one UART frame start..stop, one SPI transfer CS low..high, one I2C START..STOP with ACKs, one CAN frame,
  one USB token+data+handshake, one Ethernet preamble+SFD+first bytes).
- If a transaction would exceed ~12 000 px (slow buses, e.g. I2C 100 kHz), draw it at fewer px per clock and add an
  "edge zoom" inset under it: 2–3 bits at ≥ 8 px per clock, with the clock and the data lines aligned, so a reader can
  check the sampling edges.
- Add a decoded row above the signals (like Surfer's translators): START, address/data bytes in hex, ACK/NACK, parity,
  STOP, PID, CRC, as each protocol has them, aligned to the bits. Values from the scenario's known traffic, not
  guessed.
- Each panel sits in a horizontally scrollable strip (overflow-x: auto) with the signal-name column sticky on the left
  and the title bar above; vertical stacking per protocol as before. Keep the start-up/load panel as is (cut marks),
  but also make it scrollable.
- Check: open 6 protocols (UART, SPI, I2C, CAN, USB, 10BASE-T) and confirm that bit periods and the edge each line
  changes on match docs/CYCLES.md.

2. Page layout:
- Widen the main column for the Waveforms section (e.g. max-width 1600 px or 95 vw), and the rest of the page to ~1300
  px.
- Left index: section headings and items bigger (headings ~16 px bold, items ~15 px, more line spacing); keep the
  sticky behaviour and the mobile <details>.

Push, check the live page at 1440 px and 500 px wide, and reply in 4 lines (number of panels redrawn, widest panel in
px, page size, gallery commit).
```

**330.** 09:35

```text
Small docs-only change on this branch (submitted-note, from origin/main). Touch only README.md.
At the very top of README.md, directly under the title line, add one short note:
> **First submission: 24 Dec 2026**, judged version: tag
[`submission-v1`](https://github.com/NotCleo/JS-PE/tree/submission-v1). Later commits may improve docs; the judged
design is at that tag.
Check the tag exists (git ls-remote --tags origin submission-v1); if it doesn't, stop and tell me.
Run python3 scripts/doc_lint.py (0 findings), push, open a PR "README: first submission note", wait for the checks,
merge when green. Then remove this worktree: git -C <workdir>/JS-PE worktree remove <workdir>/<worktree>.
Reply in 2 lines.
```

**331.** 09:38

```text
Change of plan: don't wait for a tag. Small docs-only change on this branch (submitted-note), README.md only:
At the very top, directly under the title line, add:
> **Cleo is NotCleo's entry to the Jane Street Protocol Emulator ASIC competition.** Developed in this repository
since 20 Nov 2026; full commit and CI history public. Licensed under Apache-2.0: copies must keep this notice and the
[LICENSE](LICENSE) and [NOTICE](NOTICE) files.
Check: the first commit date really is 20 Nov 2026 (git log --reverse --format=%ad | head -1); if NOTICE doesn't exist
yet, link only LICENSE ([...] will add NOTICE later and the link then). doc_lint 0 findings, push, open a PR "README:
authorship notice", merge when green, remove this worktree. Reply in 2 lines.
```

**332.** 09:47

```text
Small docs-only change on this branch (submitted-note), README.md only:
At the very top, directly under the title line, replace or add the notice so it reads:
> **Submitted to the Jane Street Protocol Emulator ASIC competition on 24 Dec 2026.** Cleo is NotCleo's entry,
developed in this repository since 20 Nov 2026; full commit and CI history public. Licensed under Apache-2.0: copies
must keep this notice and the [LICENSE](https://github.com/NotCleo/JS-PE/blob/main/LICENSE) file.
Add an HTML comment right above it: <!-- update the date and add "judged version: tag submission-v1" when the form is
actually submitted -->
doc_lint 0 findings, push, open a PR "README: submission notice", merge when green, then remove this worktree (git -C
<workdir>/JS-PE worktree remove <workdir>/<worktree>). Reply in 2 lines.
```

**333.** 09:58

```text
Before the submission draft:
1. Shared CRC/LFSR clash: scan all 303 scenarios for runs where two programs on the same chip use the shared LFSR/CRC
   unit at once (e.g. modbus sender + receiver, CAN TX + RX, sd_spi, crc32 users). For each, check whether the
   CRC/check value on the wire is correct against an independent reference (Python crcmod/binascii or the protocol's
   spec polynomial).
2. Fix every affected scenario so it shows a correct, realistic setup: one LFSR user per chip (the partner is the bus
   model, as in a real system where Cleo talks to an outside device), or whatever the program docs say is supported.
   Re-run its cycle counts, power workload (if it was its own workload) and waveform panel. No src/ or Criterion-6
   changes.
3. If a combination can't work by design, remove it from the scenarios and list it in LIMITS.md under the shared LFSR
   ("one CRC/LFSR user per chip at a time; the assembler does not check this yet"), plus the same line in the README
   limits.
4. Add a check to the scenario tooling: a scenario with two LFSR users fails to build, with that message.
Report ≤5 lines: scenarios affected, how each was fixed, any removed, gallery commit.
```

**334.** 10:23

```text
Read your handoff in [private file] first.
Step 0: PR #114 (shared-LFSR fixes) may not be merged yet. Check it with gh pr view 114 --json
state,statusCheckRollup. If any check is still running, wait in a light loop (every 3 min) until all are done; merge
it when every check is green; if one fails, stop and tell me. Then continue with the task below on the updated main.

Draft the technical answers for the Jane Street submission form into [private file] (private: confirm [private file]
is gitignored first; never commit this file). Do not write any personal data (names, emails, links to people) in it.

Rules: every claim true at current main (and marked to re-check at the final tag); links as
github.com/NotCleo/JS-PE/blob/main/... for now, each line flagged "repoint to submission-v1 at tagging"; label results
ISS / RTL / gate level / simulation; no hardware runs exist (FPGA work removed, D556); plain wording, no hype; check
word limits with a script and print each count.

Answer these (question text as a heading, then the answer):
1. Commit SHA or release tag to judge: "submission-v1 (to be created after the final set)".
2. What the chip does and what makes it unique (≤100 words).
3. Protocols demonstrated (≤100 words): families and how each is shown (ISS, RTL lockstep, gate level, outside
   software: OpenOCD, Linux USB/IP, Linux ARP; sigrok).
4. Chip vs host, and how to try a new protocol without changing the RTL: what runs where; the exact files to copy/edit
   (sw/trial/new_protocol.py template, a short example .s), and the commands [...] verified on a clean machine (clone,
   venv, make check, new_protocol.py, jspe_asm.py, pytest, make test-par) with their timings; how to load it
   (host/jspe.py load on the demo board; scenario YAML for ISS/RTL).
5. 2–3 capabilities we're proudest of (≤100 words). Choose from: guard:operation engines with the assembler's static
   arming bound; the blind flexibility trial (4 of 5, LPC FAIL cause); the organisers' two use cases (I2C sensor
   stretch on one chosen read; controller reload UART -> SPI -> I2C) if [...]'s PR is merged (otherwise say
   "pending"); sign-off beyond the TT flow (netlist equivalence, SDF, gate level).
6. For each capability: the test/result link, what was tested, under what conditions (clock, engines, simulator), what
   is still untested.
7. How we verified (≤100 words).
8. Unusual techniques + rerun instructions (README Reproduce section, make check, make test-par, make formal B=<block>
   T="prove cover", gate level via CI).
9. AI tools and how correctness was established (≤100 words): spec first, ISS from the spec, RTL in lockstep with the
   ISS, formal + mutation, gate level, human review, logged failures; link AI_USAGE.md and LLM_FAILURES.md.
10. Where to read: README, WRITEUP, ARCHITECTURE, ISA_REFERENCE + ISA card PDF, HOST_INTERFACE, slides PDF, diagram
    gallery.
11. TT flow and hosted precheck on the exact GDS: our CI gds + precheck result (link the latest green gds run on main;
    to be replaced by the tag's run). Add a line for me: "check the hosted ttihp27a precheck in the Tiny Tapeout app
    before answering yes".
12. Passing GitHub Actions run link (placeholder for the tag's gds run).
13. Flow changes: SRAM macro power straps (src/pdn_cfg.tcl, the Metal4 strap fix and its decision numbers), every
    src/config.json setting that differs from the ttihp27a template defaults (diff against the template; list each
    with one reason), pinned LibreLane and PDK versions, extra CI checks outside the TT flow (neteq, sdf, power).
14. Licences for design and docs, with file links; confirm Apache-2.0 compatibility (tinytapeout.com/terms §4.1). If
    the docs have no licence of their own, say what covers them.
15. Timing constraints: 50 MHz rated with slack per corner; 10BASE-T needs 40 MHz at 50 % duty (even divider); host
    link bit timing; anything else in LIMITS.md a judge needs before running it.
16. Anything else: short list of known limits (no silicon or hardware runs; LPC FAIL cause; reload pad behaviour if
    [...] documented it; others from LIMITS.md).
Then print the file and each word count, and list anything you couldn't answer truthfully.
```

**335.** 10:58

```text
PR #114 is merged (main 6fd114d). Rebase PR #111 on it, resolve README/LIMITS conflicts keeping both, refresh the
counts line from this PR's green runs, mark it ready, merge when every check is green. Then rebase and publish the
gallery update, check the README gallery links, update your handoff, report in 3 lines and stop.
```

**336.** 11:00

```text
PR #111 is merged. Then:
1. make check must stay green after `python3 sw/trial/new_protocol.py --dry <name>`: make doc_lint's count checks
   ignore the test_trial_<name> files the template creates (only for names not in the trial pool), with a test.
   Docs/scripts PR, merge when green.
2. Final set on the resulting main commit: gds, sdf, neteq, power; all green; GL must be 193/193; fresh_clone_check.sh
   --remote passes.
3. Tag submission-v1 (annotated), push, create the GitHub release "Cleo submission v1" (5-line summary + links).
4. Update [private file]: every [REPOINT] link to /blob/submission-v1/, every [NEW RUN] to the tag's runs; answers 5
   and 6: replace capability 3 with the organisers' two use cases and their tests (I2C stretch on one chosen read;
   controller reload UART -> SPI -> I2C), keep the evidence format; counts to 193; answer 4: drop the make check
   mismatch sentence; answer 16: replace the reload limit with the merged LIMITS entries; recheck word counts.
5. Update the README notice: "Submitted ... on <today>, judged version: tag submission-v1"; docs-only PR, merge (this
   commit comes after the tag, which is fine).
Report the tag SHA, release URL, run ids, word counts.
```

**337.** 11:27

```text
Before merging #111, three small wiring fixes:
1. CAN transceiver picture + parts table: state it must be a 3.3 V CAN transceiver (not a 5 V-only part); move "CANH
   to CANH, 120 Ω to CANL" out of the TXD row into its own "Bus" row.
2. WS2812 picture: drop the 3.3 V row (unused); add "OE to GND" for the 74AHCT1G125.
Regenerate the SVGs, then continue as before (counts, merge when green, gallery, 3-line report). When merged, say
"MERGED <sha>".
```

**338.** 13:03

```text
Do NOT push or merge anything to main until [...] has pushed the submission-v1 tag. Fix the PROGRESS.md line
afterwards. Stop now.
```

**339.** 19:00

```text
Branch cleanup, only after submission-v1 is pushed and the README notice PR is merged:
1. Back up first: git bundle create <workdir>/js-pe-branches-$(date +%F).bundle --all
2. List remote branches fully merged into origin/main (git branch -r --merged origin/main); also count unmerged ones
   and show them to me, do not delete those.
3. For each merged worktree (<workdir>/<worktree>, <workdir>/<worktree>, any other): check it has no uncommitted
   changes, then git worktree remove it.
4. Delete the merged branches locally and on GitHub, except main. Do not touch any tag.
5. git fetch --prune, then report: branches deleted, branches kept (with reason), worktrees removed, bundle path.
```

**340.** 19:13

```text
Local cleanup of <workdir>/JS-PE so it matches GitHub main exactly. Do not push anything to main. Steps:

1. Safety backup first:
   - git bundle create <workdir>/js-pe-local-$(date +%F).bundle --all
   - tar the private files: [private file], [private file], and any other gitignored file that is not a build output,
     into <workdir>/js-pe-private-$(date +%F).tar.gz
2. Inventory and show me before deleting:
   - uncommitted changes (git status), stashes (git stash list), local branches not on GitHub, commits not on
     origin/main, worktrees (git worktree list)
   - untracked and ignored files grouped as: build outputs (build/, sim_build/, *.vcd, *.fst, results/, __pycache__,
     .pytest_cache, runs/, logs) vs private/keep ([private file], [private file], .venv)
   If anything uncommitted or unpushed looks like real work, STOP and ask me.
3. Sync:
   - git fetch --all --prune --tags
   - git checkout main && git reset --hard origin/main
   - remove merged worktrees that are clean (git worktree remove), then git worktree prune
   - delete local branches already merged into origin/main; keep any unmerged ones and list them
   - delete build outputs only (git clean -fdX limited to the build-output paths above, or rm them explicitly). NEVER
     delete [private file], [private file] or .venv
4. Verify:
   - git status clean, HEAD == origin/main, tag submission-v1 present locally and on GitHub
   - git diff origin/main --stat is empty; private files still present
   - make check passes
5. Report: HEAD SHA, branches/worktrees removed, branches kept and why, disk space freed, backup paths.
```

## 2026-12-25 (14 prompts)

**341.** 00:25

```text
Polish round before a new tag submission-v2. Do not touch src/, info.yaml, sw/jspe_asm.py, sw/jspe_iss.py,
sw/gen_isa.py, docs/spec/isa.yaml. One PR, merge when green, do NOT run the final set yet.
Fix these review items (verify each before editing):
- AUD-03/04/05/06/07/09/16/17/23: info.md counts and I2C pull-up text; slides (facts.md pointers, F272/F273, "61
  diagrams", baseline stamp, rebuild cleo.pdf); workloads = "55 scenario workloads (+1 load workload, 8 check runs)"
  everywhere; README "8 scenarios"; .deadline wording = "44 of 112 programs carry 118 .deadline checks; the rest rely
  on the test_sweep arming sweep and lockstep tests" (count it yourself); T="prove cover" in test/README.md and
  files/04; struct in .PHONY; PLAN.md count; PROGRAMS_BY_PROTOCOL i2c_tgt row.
- AUD-02: lazy-import schemdraw in diagrams/gen/external.py, fix check.py (_parts.json, stale _registry.json), add it
  to make check; delete local diagrams/_registry.json.
- AUD-08: add missing run ids to LOG_INDEX.md + a doc_lint check that every 11-digit run id in docs/ is indexed.
- AUD-13: one-line "historical handoff file, see docs/AI_USAGE.md" banner on CLAUDE.md and PROGRESS.md; fix PROGRESS
  stale lines.
- AUD-14: add [private file] and [private file] to doc_lint's private-name check.
- AUD-18: permissions: contents: read + timeout-minutes on docs/freeze/test/verify workflows.
- AUD-12: do NOT change the assembler; keep the limit text.
Leave every "191/191" and count stamp as is for now: they get restamped in one pass after the final set.
Report: items fixed, items skipped and why, PR number.
```

**342.** 00:25

```text
Hardcaml equivalence (AUD-10). Work only in src_hardcaml/ and .github/workflows/hardcaml.yaml, branch hardcaml-equiv,
worktree <workdir>/<worktree>. Do not touch src/ or README.md.
1. Fix generate.ml so "-o build all" writes one module per file with no duplicate child modules (MODDUP).
2. Add scripts/hardcaml_equiv.sh: for each of the 19 modules, Yosys equivalence of the Hardcaml-generated Verilog
   against src/ (equiv_make/equiv_simple/equiv_induct, then a miter BMC where needed for unreset state); SRAM macro as
   a black box; plus a check that every constant in jspe_isa.ml equals src/jspe_isa.vh. Both memory builds.
3. Add it to hardcaml.yaml; must be green in CI.
4. Bonus if fast: run 3 system tests (uart, spi, i2c) on the Hardcaml-generated top in the existing cocotb bench.
5. Update src_hardcaml/README.md Status to the real result (per-module table). If any module is NOT equivalent, report
   it, do not hide it.
Merge when green, after [...]'s polish PR. Report per-module results.
```

**343.** 08:39

```text
Status update, no action yet:
- hardcaml-equiv merged as PR #118 (main bbc58a8): all 19 Hardcaml modules proven equivalent to src/ in both memory
  builds. [...] is now merging a small docs PR fixing the Hardcaml claims (README, repo_tree.py, LOG_INDEX, slides,
  D-line). [...] will clean up <workdir>/<worktree> and the branch.
- Plan: after [...]'s docs PR merges -> README trim PR (prompt coming, open but don't merge) -> I review -> final set,
  restamp, tag submission-v2, release with sign-off assets.
- Do not start the final set yet. Pull main and wait for my next prompt.
```

**344.** 08:40

```text
Change of plan: [...] will fix the Hardcaml claims (README, repo_tree.py, LOG_INDEX, slides) and add the decision line
in its README PR. Do not open a docs PR.
Only do cleanup: confirm hardcaml-equiv is merged (#118), remove the worktree <workdir>/<worktree>, delete the branch
hardcaml-equiv locally and on GitHub. Report in 2 lines and stop.
```

**345.** 08:41

```text
README trim + Hardcaml claim fix. Docs/scripts only; do not touch src/, info.yaml, sw/jspe_asm.py, sw/jspe_iss.py,
sw/gen_isa.py or docs/spec/isa.yaml. Open ONE PR and do NOT merge it: I will read it first.

Part 1: README trim (review item AUD-22)
Goal: README about 450-550 lines (now 1 060), same facts, judge-first order:
  1. what Cleo is + one scorecard table + links table
  2. architecture (one diagram, the key design choices)
  3. try it / add a protocol (one code example, one command block)
  4. protocols, the two organiser use cases, the flexibility trial
  5. verification and sign-off summary (one table)
  6. AI usage (short, link docs/AI_USAGE.md)
  7. limits (short, link docs/LIMITS.md)
  8. where to look (short table), reproduce, licence and credits
Move, do not delete:
- ISA bit tables -> docs/ISA_CARD.md only; update scripts/isa_card.py so it no longer writes into README. README keeps
  the 6 instruction formats in a few lines + links to ISA_CARD.md/.pdf and ISA_REFERENCE.md.
- 71-line file tree -> new docs/REPO_MAP.md; update scripts/repo_tree.py and doc_lint check_tree to check that file
  instead.
- External parts table (4.4) and IO usage table (7.4) -> docs/INTERFACING.md; update diagrams/gen/external.py (it
  reads the IO table) and the links in docs/info.md.
- Cycle-count tables (5.6) -> docs/CYCLES.md; README keeps the 3-4 clk reaction time and the max rates.
- Per-block cell-count tables -> docs/ARCHITECTURE.md; GDS Explorer click steps -> docs/DEMO_BOARD.md.
Remove duplicates: the second architecture image, the repeated uart_tx commands, the repeated demo-board steps, the
repeated sign-off numbers (keep one scorecard + one verification table).
Keep:
- the submission notice at the top, the links table, the floorplan + labelled layout + architecture pictures, the
  wiring/gallery links
- every HTML anchor that other docs link to (grep the repo for "README.md#" and keep or add those anchors)
- the D558 rule: no raw run ids, commit hashes or PR numbers in visible link text
- the "Counts as of" line (it gets restamped later, leave its numbers as they are now)
Update fresh_clone_check.sh if the quick-start heading changes.

Part 2: Hardcaml claims ([...] will not open a PR for this)
- Fix every place that says the Hardcaml copy is "not simulated" or "not checked for equivalence": root README,
  scripts/repo_tree.py, docs/LOG_INDEX.md, slides (docs/slides/facts.md, cleo.tex, then rebuild cleo.pdf), and
  anywhere else grep finds it.
- New wording: "all 19 modules proven equivalent to src/ in both memory builds by scripts/hardcaml_equiv.sh, run in CI
  (hardcaml workflow); the Hardcaml copy is not simulated on its own; the silicon is built from src/."

Part 3: decisions
- D576: Hardcaml equivalence check (PR #118).
- D577: README trim (this PR), with old/new line count and what moved where.

Checks before reporting: make check passes, doc_lint passes, scripts/fresh_clone_check.sh --remote passes on the PR
branch, all PR checks green.
Report: PR link, README old/new line count, a table of what moved where, and anything you were unsure about. Do NOT
merge, and do NOT start the final set.
```

**346.** 10:26

```text
Context: Cleo, repo NotCleo/JS-PE (<workdir>/JS-PE), Jane Street Protocol Emulator ASIC competition, deadline 18 Jan
2027 AoE. Tag submission-v1 exists; we will tag submission-v2 later. Decisions are logged in docs/DECISIONS.md (next
free number after #119's D576/D577 is D578).

HARD RULES (all PRs):
- Never change src/, info.yaml, sw/jspe_asm.py, sw/jspe_iss.py, sw/gen_isa.py, docs/spec/isa.yaml, LICENSE,
  test/ihp_sram/, src/pdn_cfg.tcl. The freeze workflow must stay green.
- [private file] and [private file] are private: never read them into public files, never link them.
- [publishing rules], no personal data (no emails, no private paths). Team member names are allowed only where this
  prompt says.
- D558 rule: no raw run ids, commit hashes or PR numbers in visible README link text.
- One heavy job at a time: [private note removed], max 12 workers. No local LibreLane. No force-push to main. Never
  download full GDS artifacts.
- Merge only when every check is green. Do NOT start the final set.

STEP 0: PR #119
My answers to your three questions: the Hardcaml wording is fine; keep the new branch option in fresh_clone_check.sh;
do not bring back the strengths tables. Merge #119 when green, then pull main.

STEP 1: PR-1 "punctuation, slides, files index" (merge when green)
a) Em dashes: replace every em dash (U+2014) in all tracked files except the hard-rule files with the punctuation that
fits: a colon, a comma, parentheses or a full stop. Keep en dashes in number ranges (3-4 clk). For generated files,
fix the generator first, then regenerate (diagrams/gen, isa_card.py, repo_tree.py, cyc_doc.py, pwr_doc.py, ai_usage.py
and any others). Add a doc_lint check that fails on U+2014 in tracked files outside the excluded paths, with a test.
b) Slides: delete docs/slides/ entirely (cleo.tex, cleo.pdf, facts.md, fig/), any Makefile/CI/script code that builds
or checks them (including the doc_lint facts.md check), and every link or mention in README, docs/, test/README.md,
files/, scripts, diagrams and the release-notes text of future releases. Exception: keep the historical lines in
docs/DECISIONS.md and docs/ai/LLM_FAILURES.md as they are (they are a log). Add a new D-line: "slides removed; the
README and docs/ are the presentation."
c) files/ index: write scripts/files_index.py that walks files/ (tracked files only) and writes, into files/README.md
between markers, one table per folder (00_PDK .. 29_TT_PRECHECK) with three columns: File | Contents | Size. Size from
the file on disk (B/kB/MB, 1 decimal). Contents: one plain sentence per file, from a hand-written map keyed by file
name pattern (for example "*.commands.txt" = exact tool command of that flow step; "*.ws.max.rpt" = worst setup paths;
"*.lvs.netgen.rpt" = LVS comparison report; README.md = what this folder holds). No file may fall back to an empty
description. Keep the existing folder table (folder | what is in it | tool) at the top. Add "files_index.py --check"
to make check and docs.yaml.
Report PR-1: em dashes replaced (count, files), slide files and references removed, files table row count.

STEP 2: PR-2 "docs consolidation" (merge when green)
Goal: docs/ has a few complete major files instead of many small ones. Merge content, do not lose any fact, table,
figure or link. Each major file starts with a 3-line summary and a table of contents.
Target files and what they absorb:
| New file | Absorbs / covers |
| docs/PROTOCOLS.md | PROTOCOL_MATRIX, PROGRAMS_BY_PROTOCOL, PROGRAMS, CAPABILITY, FLEXIBILITY_TRIAL. Every protocol:
family, modes, configs (.equ/-D options), program file, word count, max rate, tests (ISS/RTL/GL/sigrok), host example,
wiring link, waveform link, trial result. One master table + per-family sections. |
| docs/WAVEFORMS.md | new: how to read our waveforms (Surfer-style panels, clock, pads, which signal is which), how to
verify a protocol from a waveform, then a table: Protocol (mode) | Signals and what each means | Gallery link
(https://notcleo.github.io/cleo-gallery/#wave-<protocol>). Get the per-protocol signal lists from the scenario/program
pin maps. |
| docs/WIRING.md | INTERFACING, ETHERNET_PMOD, the wiring/schematic/SPICE parts of DEMO_BOARD: parts table, IO usage
table, Pmod pinout, every schematic and wiring guide embedded as <picture> light/dark with a one-line caption. |
| docs/ARCHITECTURE.md | ARCHITECTURE, DESIGN_RATIONALE, the chip side of HOST_INTERFACE, Hardcaml port summary (link
src_hardcaml/README.md). All RTL modules: table Module | file | job | cells | tests | formal. Every diagram in
diagrams/01_concepts and the architecture/layout pictures embedded; plus a full table Diagram | description | gallery
link for all diagrams. Why this design and not a CPU, eFPGA, fixed IP or PIO. |
| docs/ISA.md | ISA_REFERENCE and ISA_CARD.md (isa_card.py now writes its tables into ISA.md between markers; keep
docs/ISA_CARD.pdf). Formats diagram, every opcode, guards, registers, directives (.deadline, .assume, .init, .equ),
usage idioms, design reasons, rejected alternatives. |
| docs/SOFTWARE.md | new: assembler, ISS, read-before-write lint, ISA generator, host library host/jspe.py and layer
modules, scenario runner, PIO emulator, trial kit sw/trial, scripts/ (one-line table of every script), Hardcaml
generator. Each with purpose, inputs/outputs, commands. Embed the software diagrams
diagrams/05_software/s01_toolchain, s02_host_stack, s03_new_protocol ([...] is adding them; until they exist, link the
paths). |
| docs/VERIFICATION.md | VERIFICATION, COVERAGE, MUTATION, NETLIST_EQUIV, SDF_SIM, SIGROK, INTEROP, MARGIN, formal
summary, Hardcaml equivalence. Embed the diagrams/04_verification pictures. Rerun instructions per layer. |
| docs/IMPLEMENTATION.md | new: how the chip was implemented: goals for timing/power/area, LibreLane flow step by step
(link files/ folders), config.json changes and why, SRAM power straps, tools and versions, languages, libraries, ASIC
concepts used (CTS, PDN, antenna, fill, LVS, LEC, STA corners), CI: every GitHub workflow in a table (name, trigger,
what it checks, time). |
| docs/POWER.md | POWER + IR_DROP (pwr_doc.py writes its block here). |
| docs/TIMING.md | new: STA per corner, slack, clocks (50/48/40 MHz rules), reaction latencies, and the cycle tables
from CYCLES (cyc_doc.py now writes here). |
| docs/AREA.md | new: utilisation, area per block, cell counts, SRAM macro, filler/decap, from synthesis and metrics
reports in files/. |
| docs/AI_USAGE.md | AI_USAGE + LLM_FAILURES + PROMPTING_GUIDE; keep docs/ai/PROMPT-LIST/prompts.md as a linked
appendix. Revise all tables: [publishing rules]: model name, effort, mode, tokens (input/output/cache) and number of
sessions. Write scripts/ai_tokens.py that reads the local Claude Code session logs (~/.claude/projects [...]) and
commits ONLY aggregated numbers (never log text, prompts, paths or names); mark fields the logs do not record as "not
recorded". Keep the 25 failures and the author-decision count rule. |
| docs/APPLICATIONS.md | new: every application (sensor emulation, controller reload, bus monitor, protocol bridge,
fault injection, driver test, HIL in CI): table Application | what it does | program/scenario | test | wiring |
diagram, with diagrams/02_applications pictures embedded. |
| docs/GETTING_STARTED.md | DEMO_BOARD (rest) + quick start + full sequential template: install, make check, run an
existing program on ISS and RTL, run a scenario, write a new protocol with sw/trial/new_protocol.py, assemble, ISS
test, RTL lockstep test, gate level in CI, load on the demo board. Each step: command, expected output, time, what to
do if it fails. |
Keep as they are: DECISIONS.md, LOG_INDEX.md, LIMITS.md, WRITEUP.md, info.md (TT datasheet), docs/spec/,
docs/history/, docs/trial_logs/, docs/scenarios/, docs/images/.
Delete the absorbed files and docs/REPO_MAP.md (the tree goes back into README in PR-3: point repo_tree.py and
doc_lint check_tree at README again).
Then: update every generator, doc_lint (COUNTS, COUNT_DOCS, check_tree, anchors), diagrams/gen/external.py (reads the
IO table: now in WIRING.md), fresh_clone_check.sh, Makefile, workflows, test/README.md, files/ READMEs,
src_hardcaml/README.md and the TT datasheet docs/info.md so nothing points to a deleted file. Add a doc_lint check:
every relative link in tracked .md files resolves (file and #anchor). D-line for the consolidation with an old -> new
file table.
Report PR-2: old -> new table, file count before/after, any fact you could not place.

STEP 3: PR-3 "README rewrite" (open, do NOT merge: I read it first)
Target: about 350-450 lines, human, compact, strong. Section order and content:
I. "Cleo: a programmable protocol emulator ASIC", five subsections, each 3-5 compact bullets that read like a person
wrote them (no hype words). Align the framing with the Jane Street challenge page (it is linked in the links table;
paraphrase it, do not copy):
  i) What the chip does and what makes it unique: a protocol is a program not a block; 4 guard:operation engines, 3-4
  clk pin-to-pin reaction; IHP SG13 130 nm, 8x4 tiles, 50 MHz; static timing check in the assembler; only 10BASE-T
  receive has dedicated RTL; no silicon yet.
  ii) Strongest 3 capabilities, each bullet = what + test/result link + conditions + still untested: (1) guard engines
  with the static .deadline check (test_bounds, test_sweep), (2) the post-freeze random flexibility trial 4/5 (LPC
  fails only the sigrok criterion), (3) the organisers' two use cases (I2C sensor stretching one chosen read; one chip
  reloaded UART -> SPI -> I2C), tests sw/tests/test_usecases.py and test/test_usecases.py.
  iii) Protocols demonstrated: families in one line, what runs on chip vs host (RP2350) vs PC, how to try a new
  protocol without changing RTL, the example to edit (docs/spec/programs/uart_tx.s, sw/trial/new_protocol.py,
  scenarios/uart_echo.yaml), link PROTOCOLS.md and GETTING_STARTED.md.
  iv) How we verified: ISS before RTL, 24-pad lockstep every clock, formal + mutation, gate level + SDF + netlist
  equivalence, Hardcaml equivalence, outside partners (OpenOCD, Linux USB/IP, Linux ARP, sigrok); the unusual
  techniques; how to rerun (make check, make test-par, make formal ... T="prove cover"); link VERIFICATION.md.
  v) How we used LLMs: who wrote what, how correctness was established without trusting the model (spec first,
  independent models, lockstep, proofs tested by planted errors, CI), 25 logged failures; link AI_USAGE.md.
II. Team: Team name Iris; Submission name Cleo; Team members: [redacted] (names only). Then the table:
  | Date of submission | Commit SHA | Release tag | GitHub Actions run (passed) | Licence | Licence link |
  Row 1: submission-v1, 6fdf0da, tagged 24 Dec 2026, superseded by v2 and not sent; its gds run; Apache-2.0; LICENSE.
  Row 2: submission-v2: SHA "this tag", run "see release", date "<SUBMIT-DATE>" (filled in a commit after the tag).
  Replace the old "Submitted on ..." notice with one line: "Entry to the Jane Street Protocol Emulator ASIC
  competition. Judged version: tag submission-v2." Do not claim a submission date that has not happened.
III. Contents table: | Item | Description | Links | with rows: Links, Repository structure, Power, Timing, Area,
Protocols, Waveforms, Wiring and schematics, Architecture, ISA, Software, Deliverables, Verification and sign-off,
Implementation, AI usage, Applications, Getting started, Limits (docs/LIMITS.md), Decisions (docs/DECISIONS.md). Links
go to the README subsection and/or the docs file, plus the gallery section where one exists. Gallery anchors ([...]
creates exactly these): https://notcleo.github.io/cleo-gallery/#waveforms, #wiring, #architecture, #isa, #software,
#verification, #implementation, #applications, #getting-started.
IV. Links: one table (GDS viewer, GDS Explorer, website/gallery, challenge page, Tiny Tapeout project), then 3 bullets
each on how to use the GDS viewer, the GDS Explorer and the website.
V. Repository structure: the generated tree (repo_tree.py writes it here again; tracked files only, big folders
collapsed with file counts).
VI. Power, Timing, Area: three subsections, each one primary-results table + link to POWER.md / TIMING.md / AREA.md.
VII. Deliverables: one table listing every deliverable (RTL, GDS/OAS, Hardcaml port, ISA spec, assembler, ISS, lint,
host library, programs, scenarios, tests, formal, sign-off dossier files/, docs, gallery, wiring guides) with path and
one line each.
Footer: reproduce (5 commands), Counts-as-of line (leave numbers as now; restamped after the final set), licence and
credits.
Keep: the floorplan, labelled layout and architecture pictures (once each), the CI badges, every HTML anchor other
files link to (doc_lint link check must pass). Update fresh_clone_check.sh to the new quick-start heading. D-line for
the rewrite.
Checks: make check, doc_lint, fresh_clone_check.sh --remote <branch>, all PR checks green.
Report PR-3: link, line count, section list with line counts, anything you were unsure about. Do NOT merge.
```

**347.** 10:26

```text
Context: Cleo, Jane Street competition entry. Main repo NotCleo/JS-PE (<workdir>/JS-PE); website repo cleo-gallery
(published at https://notcleo.github.io/cleo-gallery/). [...] is restructuring README and docs/ in the main repo right
now; do not edit README.md or docs/ in the main repo.
Rules: [publishing rules], no personal data, never copy or trace vendor images, one heavy job at a time under [private
note removed], no force-push to main, merge only when every check is green.

PART A: cleo-gallery (start now)
1. Fixed section anchors, exactly these ids: #waveforms, #wiring, #architecture, #isa, #software, #verification,
   #implementation, #applications, #getting-started. Create any section that is missing (a short intro + links into
   the main repo docs is enough for isa, software, implementation, getting-started).
2. Per-protocol waveform anchors: id="wave-<protocol>" for every protocol/mode panel (for example wave-uart,
   wave-spi-ctrl, wave-i2c-tgt, wave-can). Write the full list of ids into a file anchors.txt in the gallery repo and
   send it to me in your report.
3. In the waveform section, above each protocol's panels, a table: Signal | Pin | Direction | What it means (for
   example "SCL | uio[6] | open drain | I2C clock, held low by the target to stretch"). Cover every protocol and mode
   shown. Take pins from the scenario/program pin maps in the main repo.
4. Replace every em dash (U+2014) on the site with a colon, comma, parentheses or full stop. Keep en dashes in number
   ranges.
5. Remove every link to or mention of the slides (they are being deleted from the main repo).
6. Links into the main repo docs will change: use these new file names now: docs/PROTOCOLS.md, WAVEFORMS.md,
   WIRING.md, ARCHITECTURE.md, ISA.md, SOFTWARE.md, VERIFICATION.md, IMPLEMENTATION.md, POWER.md, TIMING.md, AREA.md,
   AI_USAGE.md, APPLICATIONS.md, GETTING_STARTED.md (they go live when [...]'s PRs merge).
Publish, check every anchor and image loads, report.

PART B: main repo, software diagrams (start only after [...] reports PR-1 "punctuation, slides, files index" merged)
Branch software-diagrams, worktree <workdir>/<worktree>. Add three generated numbered-flow diagrams in
diagrams/05_software/ (light + dark), using the repo's numbered-flow-diagram skill and diagrams/gen/ generators, in
our style: clean aligned blocks, colour-coded paths (control / data / pin lines), arrow directions, numbered step
badges on arrows, a legend, and a step list below:
- s01_toolchain: .s source -> jspe_lint -> jspe_asm (.equ, -D CLK_HZ, .deadline bound check) -> .bin image + listing
  -> ISS / RTL test / loader.
- s02_host_stack: PC (assembler, ISS, tests) -> RP2350 (host/jspe.py: sync, load, send, recv; layer modules;
  scenario_board) -> 3-pin host link -> Cleo engines -> protocol pins -> device.
- s03_new_protocol: new_protocol.py --dry -> edit .s and design note -> assemble -> ISS test -> RTL lockstep test ->
  make check -> gate level in CI -> load on the board.
No em dashes. Register them in DIAGRAMS.md and the gallery (#software). Do not touch README.md or docs/. Merge when
green. Report the file paths.
```

**348.** 12:03

```text
PR-2 (#121) is merged, so #120 should be merged too: check with gh. If #120 is merged, start PART B (software
diagrams) now, exactly as specified before: branch software-diagrams, worktree <workdir>/<worktree>,
diagrams/05_software/s01_toolchain, s02_host_stack, s03_new_protocol (light + dark, numbered-flow style with
colour-coded paths, arrows, numbered step badges, legend, step list below), register them in DIAGRAMS.md and the
gallery #software section, embed them in docs/SOFTWARE.md in place of the named paths (only that file in docs/), no em
dashes, merge when green.
Also: the new docs files now exist on main. Verify every entry of doc_names in gallery.json points to a real file and
the right section; fix any mismatch, republish, re-check anchors and images load.
Report: #120 status, diagram paths, SOFTWARE.md diff, gallery fixes.
```

**349.** 13:31

```text
Context: Cleo, repo NotCleo/JS-PE (<workdir>/JS-PE), Jane Street competition entry.
Rules: never change src/, info.yaml, sw/jspe_asm.py, sw/jspe_iss.py, sw/gen_isa.py, docs/spec/isa.yaml; [private file]
and [private file] private; no personal data; no em dashes; no Mermaid; D558 rule for README link text; one heavy job
at a time under [private note removed]. [...] is editing docs/ai/PROMPT-LIST/ and scripts/prompt_list.py; do not touch
those.

STEP 0: finish PR-3 (#122). Check with gh whether it is merged. If not: the test and verify runs passed on e5224d4 and
only docs/diagrams changed after it, and docs + interop are green on af02210. If GitHub allows the merge (all required
checks satisfied), merge it now. If a required check is still pending only because it was not re-run, re-run it, wait
for green, then merge. Pull main.

STEP 1: PR-5 "AI usage and counts" (merge when green, do NOT start the final set):
1. docs/AI_USAGE.md token table: [publishing rules], README and docs (also in scripts/ai_tokens.py output). Merge rows
   per model (sum sessions and tokens across all logs, de-duplicated by session id). Keep one total row and comma
   thousands separators. [publishing rules].
2. One continuous period: include every day (26 Nov too, with no comment) and one date line: "Covers <first day> to
   <last day>; Claude Code deletes logs older than 30 days, so the first days come from an earlier copy of the logs."
   No gaps, no second interval anywhere.
3. Dates consistent: the README notice says developed in this repository since 20 Nov 2026, while the token data
   starts 14 Nov. Check what the 14-20 Nov sessions were (from their first prompts, without quoting private content).
   If they were planning for this project, write "planned from 14 Nov 2026, developed in this repository since 20 Nov
   2026"; if they were another project, drop those days and start the date line at the first project day. Tell me
   which.
4. Diagram count: 68 numbered diagrams now; update README, scripts/repo_tree.py, docs and doc_lint so every place
   agrees.
5. Check the gallery link to template/README.md resolves on main.
6. D-line.
Report: whether PR-3 is merged (and its merge commit), then for PR-5: PR link, the token table and date line as they
read, the step-3 choice and why, files changed, merged or not.
```

**350.** 14:53

```text
Hold: do not merge anything to main and do not open new PRs until [...] reports PR #124 (prompt list) merged; every
merge to main makes #124 conflict in DECISIONS.md again and costs a 30-min CI rerun. Meanwhile only watch main's runs
on 881ec3c and tell me when verify finishes (green or not).
```

**351.** 15:49

```text
#124 is merged (aa76b60); pull main. PR-6 "README review": open a PR, do NOT merge (I read it first), do NOT start the
final set.
Rules: never change src/, info.yaml, sw/jspe_asm.py, sw/jspe_iss.py, sw/gen_isa.py, docs/spec/isa.yaml; [private file]
and [private file] private; no personal data; [publishing rules]; no em dashes; no Mermaid; D558 rule for README link
text; one heavy job at a time under [private note removed].

WRITING STYLE for every line you touch (README, template/, docs intros): plain, short, specific sentences with real
numbers; how a careful engineer writes a lab report. No bold lead-in words at the start of bullets ("Simulator
first.", "Proofs, and a test of the proofs." etc.: remove all of them everywhere). No slogans, no "our answer", no
"not X but Y" lines, no rhetorical lines, no selling words (powerful, novel, unique, seamless, robust, standout). If a
sentence only sounds good, delete it.

1. Remove the notice line "Entry to the Jane Street ... Judged version: tag submission-v2. Developed in this
   repository since ... squashed into one." The team table in section 2 carries the judged version.
2. Pictures: the two GDS images (floorplan and labelled layout) go between the end of the 1.1 text and the 1.2
   heading, one below the other, full width. The architecture diagram goes at the end of section 1. Each picture once.
3. 1.1 intro: rewrite the challenge sentence plainly and specifically, e.g. what the brief asks (a small open chip
   that stands in for UART, SPI, I2C devices and can be reprogrammed for protocols it was not built for) and what Cleo
   is, in two short sentences. Fix every other over-selling or AI-sounding line in the README the same way.
4. 1.3: replace the run-on link list with bullets by class, each "Class: protocols (links into docs/protocols.md)",
   e.g. UART family and derived; SPI family; I2C and SMBus; Debug; Packet and network (USB low speed, 10BASE-T, MDIO,
   CAN); Line codes; LEDs and motors; Sensors and tags; Audio and time codes; Bridges. Then one line on what runs on
   the chip vs the RP2350 vs the PC. Then "How to run an existing protocol or add your own: template/README.md" as the
   only pointer: remove the code block, the commands and the "good files to edit first" text from the README.
5. template/README.md must cover, in simple numbered steps: run any existing protocol (pick a program, assemble with
   the right CLK_HZ, simulator, RTL, scenario, waveform), write a fresh one from scratch with new_protocol.py, get it
   running, and wire it (which Pmod pins, parts, schematic links, open drain, pull-ups, DIP switches off). Fill any
   gap.
6. 1.4: rewrite plainly with no bold lead-ins (e.g. "We wrote the instruction-set simulator from the spec before the
   RTL. Every program is tested on it against bus models written separately..."). Keep the result table.
7. 1.5: replace the prose with a table: Done by our team | Done by the LLM (Claude), 4-6 short rows each side
   (requirements, architecture choice, decisions, reviews vs RTL, tools, tests, proofs, docs), then 2 lines: how
   correctness was checked without trusting the model, and that 25 failures are logged in docs/ai_usage.md.
8. Section 3 contents table: rename column 2 to "What you will find", and write 1-2 plain sentences per row on what is
   in that file/section (not too specific, no numbers that go stale).
9. Section 4 links: replace the generic usage bullets with 3 tips each that a first-time user would not notice, each
   naming the exact button, key, menu or screen area. Verify every tip against the tool's own source code or docs (GDS
   viewer and GDS Explorer are open source under github.com/TinyTapeout; the website is our cleo-gallery repo). Drop
   any tip you cannot verify. [publishing rules].
10. Section 5: show the repo as a `tree -L 1` code block (tracked top-level only) with a short "# comment" after each
    entry, like:
    docs/        # design, verification and usage documents
   Update scripts/repo_tree.py and doc_lint check_tree for this format.
11. Remove "Reproduce, licence and credits". Replace with three separate sections at the end:
    - Running it: one sentence pointing to template/README.md (all machines, all steps).
    - Licence: Apache-2.0, link LICENSE, what copies must keep.
    - Tiny Tapeout terms: read https://tinytapeout.com/terms/ and state briefly how this repo meets the parts that
      apply to a submitted design (licence compatible with Apache-2.0 for design and docs, open source repository, the
      template structure / info.yaml, third-party files and their licences). [publishing rules].
    - Credits: Jane Street, Tiny Tapeout and IHP, the open-source EDA tools, the IHP SRAM macro walkthrough,
      Anthropic's Claude; and the note that code identifiers use the prefix jspe_ while the chip is Cleo.
    Keep the Counts-as-of line in section 1.4 or under the verification table (restamped later).
12. Font sizes: remove every <sub>, <sup>, <small>, <font>, <h4>-<h6> used for body text and any HTML that changes
    text size; one heading level per section type (## sections, ### subsections), normal text for everything else;
    tables without inline HTML.
13. Lowercase names in docs/: rename every file and folder under docs/ to lowercase (protocols.md, ai_usage.md,
    isa_card.pdf, docs/ai/prompt-list/, etc.). Keep every README.md as README.md, and keep LICENSE and CLAUDE.md at
    the root. Use two-step git mv (Name -> tmp -> name) so it works on case-insensitive file systems. Update every
    link, script, generator, doc_lint rule, workflow, Makefile target, test, files/ README, src_hardcaml/README.md,
    template/, docs/info.md. doc_lint link check must pass. List any external link that will break (the gallery: [...]
    fixes it after merge).
14. Firmware table: new docs/spec/programs/README.md generated by a new script scripts/program_sizes.py (add --check
    to make check): one row per program: Protocol (mode) | File | Size (words of program memory, and bytes of the .bin
    image) | Load time over the host link at 50 MHz with the default 16 clk/bit, and at 4 clk/bit. Compute sizes from
    the assembler output for the default build and load time from the real loader framing in host/jspe.py (headers
    included); state the formula once above the table.
15. D-lines for: README review (style, pictures, sections), lowercase docs names, program size table.
Checks: make check, doc_lint, fresh_clone_check.sh --remote <branch>, all PR checks green.
Report: PR link, README line count, list of renamed files, the section list, the 1.5 table, one example row of the
firmware table, tips dropped as unverifiable, links outside the repo that will break.
```

**352.** 18:49

```text
Context: repo NotCleo/JS-PE (<workdir>/JS-PE). PR #126 "README review" (head 7245d03) has all 35 checks green and I
have read it.
1. Merge PR #126 now (merge commit, not squash). Pull main.
2. Branch cleanup, safely:
   - List all branches on GitHub and locally.
   - Delete only branches whose PR is merged (gh pr list --state merged) or that are fully merged into origin/main
     (git branch -r --merged origin/main). Never delete main, never delete a branch with an open PR, never delete any
     tag.
   - Remove worktrees whose branch was deleted, if they have no uncommitted changes (git worktree remove), then git
     worktree prune and git fetch --prune.
   - Any branch that is NOT merged: list it with its last commit date and do not delete it.
3. Reply in exactly this form:
   "PR-6 merged, merge commit <sha>"
   "Deleted branches: <list>"
   "Kept branches: <list with reason>"
   "Worktrees removed: <list>"
Do not start anything else and do not start the final set.
```

**353.** 18:51

```text
Context: Cleo website repo cleo-gallery (https://notcleo.github.io/cleo-gallery/); main repo NotCleo/JS-PE. PR #126 in
the main repo is merged: every file and folder under docs/ is now lowercase, for example docs/PROTOCOLS.md ->
docs/protocols.md, docs/AI_USAGE.md -> docs/ai_usage.md, docs/ISA_CARD.pdf -> docs/isa_card.pdf, docs/ai/PROMPT-LIST
-> docs/ai/prompt-list, docs/spec/MEMMAP.md -> docs/spec/memmap.md, docs/spec/PINS.md -> docs/spec/pins.md. README.md
files kept their names.
Rules: [publishing rules], no personal data, [publishing rules], no em dashes, no slides.
1. Pull main of JS-PE and list the docs/ names. In cleo-gallery, update doc_names in gallery.json, index.html,
   manifest.json and every other link to the new lowercase paths and anchors. build.sh must keep failing on a missing
   target.
2. Same plain writing style as the README: no bold lead-in words at bullet starts, no selling words, short specific
   sentences.
3. Republish. Check all anchors resolve, all files load, and every link into the main repo returns 200.
Reply in exactly this form:
"gallery republished, commit <sha>"
"links changed: <count>; broken: <list or none>"
```

**354.** 18:51

```text
PR-4 "workspace": one reproducible environment that works on Linux x86-64/ARM64, macOS Apple Silicon/Intel and
Windows, via Docker, a Dev Container and GitHub Codespaces, plus the native Ubuntu 24.04 path we already test. A
tester outside the team will follow the guide exactly, so every step must run as written. Pull main first.
Docs/scripts/CI only; never change src/, info.yaml, sw/jspe_asm.py, sw/jspe_iss.py, sw/gen_isa.py, docs/spec/isa.yaml.
[private file] and [private file] private. Docs file names are lowercase (docs/protocols.md etc.); keep that. No em
dashes, no Mermaid, no bold lead-in words, no selling words, no personal data, [publishing rules]. Heavy local jobs
under [private note removed].

1. Pinned image:
   - Dockerfile at the repo root: FROM ubuntu:24.04 pinned by digest; apt packages pinned to exact versions (iverilog,
     verilator, yosys, make, git, python3.12, python3.12-venv, build-essential; record the exact apt version strings);
     Python deps from a new requirements.lock (exact versions + hashes, made from a clean venv; pip install
     --require-hashes); OSS CAD Suite for formal (sby, solvers): one dated release with linux-x64 and linux-arm64
     builds, checked by SHA-256 (tools/oss-cad-suite.lock), installed under /opt. Before choosing the release, run
     make formal B=arb T="prove cover" and two more blocks with it.
   - Non-root user "cleo" with UID/GID set at run time (files in a bind mount must not end up owned by root on Linux).
   - Build for linux/amd64 and linux/arm64; publish to ghcr.io/notcleo/cleo with tag latest (submission-v2 is added at
     release time); print the digests; make the package public.
   - The image holds the tools only, not the repo: the repo is cloned or mounted.
2. .devcontainer/devcontainer.json using the published image (fallback: build from the Dockerfile), remoteUser cleo,
   postCreate: venv from requirements.lock + make check; 4-core minimum. Add an "Open in GitHub Codespaces" link to
   README section 8 (Running it) and to template/README.md.
3. Windows safety: .gitattributes forcing LF for *.sh, Makefile*, *.py, *.s, *.v, *.vh, *.yaml, *.tcl. In the guide:
   clone inside WSL2 or inside a container volume, not on a Windows drive.
4. scripts/workspace_check.sh: runs inside the container, prints a PASS/FAIL table: tool versions, make check, make
   swtest, make test-par M=test_uart J=2, make scenario S=scenarios/uart_echo.yaml (iss and rtl), make formal B=arb
   T="prove cover", one waveform written to build/ and its path; total time. Exit non-zero on any FAIL.
5. template/README.md section 1 "Install", in this order, short numbered steps, every command exact, each ending with
   the expected last lines of output and a small troubleshooting table:
   1.1 GitHub Codespaces (nothing to install; needs a GitHub account; free monthly hours on personal accounts).
   1.2 Docker on Linux (x86-64, ARM64 incl. Raspberry Pi 4/5 with a 64-bit OS): install Docker Engine, docker run with
   the mount and --user, run scripts/workspace_check.sh.
   1.3 Docker Desktop on macOS (Apple Silicon and Intel): install, give it 4+ CPUs and 6+ GB RAM, clone, run; bind
   mounts are slower on macOS: also show cloning into a container volume.
   1.4 Docker Desktop on Windows 10/11 (x86-64, ARM64) with the WSL2 backend: install WSL Ubuntu, clone inside WSL,
   run.
   1.5 VS Code Dev Container (any of the above): "Reopen in Container".
   1.6 Native Ubuntu 24.04 without Docker (apt list with exact versions, venv, requirements.lock, OSS CAD Suite for
   formal).
   1.7 What stays on your own machine: viewing waveforms (open build/*.vcd with Surfer or GTKWave on the host, or the
   Surfer web app) and the demo board (Python 3 + mpremote on the host; USB is not passed into Docker Desktop on
   macOS/Windows).
   1.8 Gate-level tests need the netlist from a CI run (gh auth); otherwise run them in CI on a fork.
   Start section 1 with a table: Route | Platforms | Status (CI job link / tested by hand / expected). Only "tested"
   with a passing CI job or a recorded hand run.
6. CI .github/workflows/workspace.yaml (push to main, PRs touching Dockerfile .devcontainer requirements.lock tools/
   template/ scripts/ Makefile, manual): build the image for amd64 and arm64 (native ARM runner, not emulation) and
   run scripts/workspace_check.sh inside each; run the 1.6 native steps on ubuntu-24.04. macOS cannot run the image in
   CI: mark macOS "expected" until a hand run is recorded. Job summary prints tool versions and the PASS/FAIL table.
7. template/TESTER.md: one-page checklist for an outside tester: pick your route, copy each command, tick each
   expected output, then reply with the workspace_check.sh table, `docker version` and OS/CPU. No team-internal
   context.
8. D-lines for the image and the routes (next free numbers).
Open the PR. Do NOT merge if any CI job fails: report and wait. If all green, still do NOT merge: I read it first.
Reply in exactly this form:
"PR-4 open: <link>"
"Image: <name> amd64 <digest> arm64 <digest>"
"Tools in image: iverilog <v>, verilator <v>, yosys <v>, sby <OSS CAD Suite date>, python <v>"
"CI: <job: pass/fail> per line"
then the route/status table.
```

## 2026-12-26 (3 prompts)

**355.** 00:15

```text
Context: repo NotCleo/JS-PE (<workdir>/JS-PE) and website repo cleo-gallery (https://notcleo.github.io/cleo-gallery/).
[...] is merging PR #127 and then working on README/docs in PR-7; [...] waits for your PR before editing README.md and
docs/, so merge yours as soon as it is green.
Rules: never change src/, info.yaml, sw/jspe_asm.py, sw/jspe_iss.py, sw/gen_isa.py, docs/spec/isa.yaml; no personal
data, [publishing rules]; no em dashes; no Mermaid; plain writing, one line per bullet, no bold lead-in words. Heavy
local jobs under [private note removed].

Branch diagrams-layout, worktree <workdir>/<worktree>. Pull main first (PR #127 may have merged).
1. Uniform numbered folders in diagrams/: keep 01_concepts, 02_applications, 03_protocols, 04_verification,
   05_software; rename schematics -> 06_schematics (with its spice/ subfolder), wiring -> 07_wiring, isa -> 08_isa,
   layout -> 09_layout. Use git mv. Update every generator in diagrams/gen/, every link and embed in README.md, docs/,
   template/, files/, scripts/, doc_lint and tests.
2. diagrams/README.md: replaces DIAGRAMS.md (move its content in, delete DIAGRAMS.md, fix all references). Top: what
   this folder holds, how the drawings are generated (one command), light/dark. Then one table per numbered folder:
   Diagram | What it shows (one short line) | Files (light, dark) | Gallery (link to its anchor). Keep the step tables
   of the numbered diagrams below, one short section each. No table cell should wrap a number and its unit: use a
   non-breaking space (U+00A0) between them.
3. diagrams/PLAN.md: move its content into a new docs/misc.md under a heading "Diagrams: how the set grew" (as
   one-line bullets), then delete PLAN.md. [...] will add more sections to docs/misc.md after you merge.
4. diagrams/template/: one small working Python script per kind: concept, application, protocol, verification,
   software, schematic, wiring. Each draws a 3 to 5 block example in our numbered-arrow style (aligned blocks,
   colour-coded paths control/data/pin, arrows, numbered step badges, legend, step list), using the existing generator
   library in diagrams/gen/, writing light + dark SVG to build/diagram_template/. Plus diagrams/template/README.md:
   what each script makes, how to copy one, edit the blocks, run it, and add the result to the set. Add a check (in
   make check or the docs workflow) that every template script runs and writes both SVGs.
5. Gallery: update every path to the renamed folders and to diagrams/README.md; add the template drawings only if they
   help, under #software. Keep build.sh failing on a missing target. Republish and check all anchors and files load.
6. D-line. Merge when every check is green.
Reply in exactly this form:
"diagrams PR merged, merge commit <sha>"
"gallery republished, commit <sha>"
"renamed: <list>; links updated: <count>; template scripts: <list>"
```

**356.** 00:16

```text
Context: repo NotCleo/JS-PE (<workdir>/JS-PE). PR #127 (workspace) is green and I accept it.
Rules: never change src/, info.yaml, sw/jspe_asm.py, sw/jspe_iss.py, sw/gen_isa.py, docs/spec/isa.yaml; [private file]
and [private file] private; no personal data; [publishing rules]; no em dashes; no Mermaid; D558 rule for README link
text; heavy jobs under [private note removed].
WRITING STYLE for everything you touch: plain and specific, one line per bullet, no paragraphs longer than 2 short
sentences, no bold lead-in words, no selling words. Details that only matter for provenance or to an LLM (which run a
file came from, "Gate 2", "the count went from X to Y because", artifact expiry dates, copy-size policies, renames) go
into docs/misc.md, not into the page a person reads.

STEP 1: merge PR #127 now (merge commit). Pull main. src_hardcaml/ keeps its name.

STEP 2: PR-7 "readme and folder guides". Work on the files below. [...] is renaming diagrams/ folders in branch
diagrams-layout and will merge it soon: before you edit README.md, docs/ or template/, check gh pr list; if that PR is
still open, do steps 2e-2h first, then wait until it is merged, pull main, and continue. Open PR-7, do NOT merge (I
read it first).
2a. README title: "# Cleo: Semper Mutans, Semper Idem".
2b. Intro (section 1, before 1.1): "Cleo is our submission to the [Jane Street Protocol Emulator ASIC
Competition](https://blog.janestreet.com/protocol-emulator-asic-competition/), which asks for a small open-source chip
that stands in for UART, SPI and I2C devices and can be reprogrammed for protocols it was not built for." Then: "Cleo
is a chip with four programmable engines, 512 words of program memory and a three-pin link over which a host loads the
programs." Then one line: "It is built on the Tiny Tapeout ttihp27a template: 8x4 tiles on IHP SG13 CMOS5L 130 nm,
rated 50 MHz, and passes the template's GDS flow and precheck."
2c. 1.1: after "Each protocol is a program. An instruction has the form guard : operation", add a short code block
that reads like plain logic, taken from real programs and correct per docs/isa.md, e.g.:
    @rise p1 : p0 <- 1     ; wait until pin 1 rises, then drive pin 0 high
    @tick    : p0 <- out   ; at each bit tick, put the next data bit on pin 0
    jrx   tx               ; if the host sent another byte, go to tx; otherwise fall through
    with one line under it on what happens while the guard waits.
2d. Make "How to run an existing protocol or add your own" stand out: its own short section near the top (after
section 1.3) as a GitHub alert box:
    > [!TIP]
    > **Run Cleo or add a protocol:** [template/README.md](template/README.md): install on any machine, run every
    existing protocol, write your own, wire it to the board.
2e. Tiny Tapeout datasheet table in the README (new subsection after the Contents table): | Section | What is in it |
Where to find it | with rows Introduction, How it works, How to test, External hardware, IO, like Tiny Tapeout project
pages. Point each row to the matching heading in docs/info.md (the Tiny Tapeout datasheet), plus template/README.md,
docs/wiring.md (parts and IO tables) and the gallery anchors. Make sure docs/info.md has those headings and that its
IO table matches info.yaml (do not edit info.yaml; if they differ, report it).
2f. New folder guides, each with: what the folder is for and why it exists (3 to 5 one-line bullets), then a table
File | What it is | Why it exists / what it checks (one line each, no wrapping), sections by kind:
    - formal/README.md (sby jobs, fv_*.v property files, .vh helpers, mutants/*.yaml, equiv files, PLAN.md,
      RESULTS.md: what each proof block protects against, in plain words)
    - scenarios/README.md (each YAML: what bench it describes, which programs, how to run on iss and rtl)
    - scripts/README.md (every script: purpose, who calls it: make target / CI workflow / by hand)
    - test/README.md rewrite: one table of every file in test/ and test/unit/; the block-test table as 2 columns
      (Block | Tests), and say plainly what the "Tests" number means (number of test cases in that file); fix the
      font-size jumps (no <sub>/<small>/h4+ for body, normal text).
2g. files/README.md and every step-folder README in files/: keep only what a reader needs as one-line bullets (e.g.
"The folder order follows a standard ASIC flow." / "LibreLane's own step numbers in artifact paths differ from the
folder numbers." / "RTL-vs-synthesis LEC, DFT scan insertion, ATPG, STA after DFT and synthesis-vs-CTS LEC have no
folder: this flow does not run them." / "29_TT_PRECHECK is added for Tiny Tapeout."). Move run provenance, copy
policy, artifact expiry and count history into docs/misc.md.
2h. Tables everywhere (README, docs/, template/, files/, folder READMEs): no cell may wrap between a number and its
unit (use U+00A0, e.g. "12.3 kB" with a non-breaking space), and shorten description cells so tables fit without
wrapping. Update scripts/files_index.py and every generator that writes tables to do the same. Add a doc_lint check
for a normal space between a digit and B/kB/MB/ns/ps/mW/MHz/clk inside table rows.
2i. docs/misc.md: one file for the whole repo with all moved provenance notes, as one-line bullets under headings by
topic ([...] creates it with a "Diagrams" section; extend it). Link it once from README section Contents as "Notes on
runs and history".
2j. Paragraph sweep: in README, template/, docs/*.md and every folder README, rewrite long paragraphs into one-line
bullets; move LLM-only detail to docs/misc.md.
2k. One Python requirements file: find every third-party import in the repo (sw/, test/, host/ (CPython side only),
scripts/, diagrams/gen/, diagrams/template/, sw/trial/). Put them all in a root requirements.txt with exact versions;
regenerate requirements.lock from it (hashes); point the Dockerfile, devcontainer, CI workflows, template/README.md
and fresh_clone_check.sh at it. If a Tiny Tapeout template workflow or action reads test/requirements.txt, keep that
file as the single line "-r ../requirements.txt"; otherwise delete it. Report the full package list.
2l. .pyc: confirm no __pycache__/ or *.pyc is tracked (git ls-files), and that .gitignore covers them. Do not delete
local caches now.
2m. D-lines for: title and intro, TIP box, datasheet table, folder guides, misc.md, table wrapping rule, single
requirements file.
Checks: make check, doc_lint, fresh_clone_check.sh --remote <branch>, all PR checks green (workspace CI included,
since requirements change).
Reply in exactly this form:
"PR-4 merged, merge commit <sha>"
"PR-7 open: <link>"
"README lines: <n>; new READMEs: <list with line counts>; misc.md lines: <n>"
"requirements.txt: <package==version list>"
"info.md vs info.yaml IO: <match / differences>"
Do NOT merge PR-7 and do NOT start the final set.
```

**357.** 08:43

```text
merge PR #129 and pull main
```

## 2026-12-27 (5 prompts)

**358.** 10:26

```text
Context: repo NotCleo/JS-PE (<workdir>/JS-PE), main at afcf835, all CI green. Do NOT start the final release; it comes
after this. [...] is working in parallel on README (story section), docs/story.md, docs/bugs.md, docs/verification.md,
docs/log_index.md, docs/ai_usage.md, docs/ai/, docs/README.md, docs/scenarios/, docs/spec/README.md, scenarios/,
host/, tools/, sw/ READMEs: do not edit those files. template/ is being read by the owner: do not edit it except
adding one link line where step 6 says.
Rules: never change src/, info.yaml, sw/jspe_asm.py, sw/jspe_iss.py, sw/gen_isa.py, docs/spec/isa.yaml; [private file]
and [private file] private; no personal data; [publishing rules]; no FPGA mentions; no em dashes; no Mermaid; no bold
lead-in words; plain one-line bullets; D558 rule. Heavy jobs under [private note removed].
TABLE RULE (all files you touch): no horizontal scrolling and no wrapping of a number from its unit. Keep every
column; shorten cells, use <br> inside a cell for a second line, or split a wide table into two tables that repeat the
first column. Aim for rows that fit the GitHub page width (about 110 characters of rendered text). Numbers and units
joined by a non-breaking space.

Branch isa-timing, PR-8, open it, merge when every check is green.
1. docs/isa.md:
   a) Start with "Background": what we wanted from the ISA and why (event-driven protocols, exact timing, 512 words
   shared by 4 engines), the choices and how they were settled: 16-bit instruction words, 6 formats, guard :
   operation, register set and widths, immediates, the timer, shifter and LFSR, why no general branches beyond the
   ones we have; read docs/decisions.md and docs/spec/ for the real order and reasons, and cite the D-numbers.
   b) "Endianness and bit order": word width, how multi-word values and the .bin image are laid out (byte order), the
   byte order on the host link, and bit order on the wire (shifter LSB-first / MSB-first options, which protocols use
   which). Check the assembler, loader and RTL; write only what the code does.
   c) "Write your own program": a spoon-fed tutorial. Beginner: from an empty file to a working UART-like transmitter,
   every line explained, assemble, read the listing, run the ISS test, then RTL. Intermediate: a receiver with
   sampling at mid-bit, using the timer and shifter. Advanced: a protocol with open-drain, clock stretching or two
   engines cooperating, plus .deadline/.assume use. Each step: what to type, what you should see. Then a table "Common
   mistakes": Mistake | What you see | Fix (at least 15 rows: wrong CLK_HZ, guard never fires, missing tsync, deadline
   fails, two LFSR users, pad not enabled, open-drain on uo_out, MSB/LSB swapped, memory overflow, etc.).
   d) Add one line in template/README.md pointing to this tutorial for writing programs.
2. docs/isa_card.pdf (scripts/isa_card.py): redesign like the RISC-V reference card: one or two landscape pages,
   dense, grouped by instruction format with bit-field diagrams, opcode tables, guards, registers, directives; no
   "Generated from ..." line. Remove every visible "Generated from ..." / "This file is generated ..." sentence in
   rendered pages across the repo (keep invisible HTML comment markers the generators need).
3. docs/architecture.md: a section "Why the engines are not pipelined": what the engine does per instruction, the
   1-word prefetch and jump folding that already overlap fetch and execute, what a deeper pipeline would cost (hazards
   on guards, area in 8x4 tiles, timing analysis of .deadline) and why it was not worth it; what we would do with more
   area.
4. docs/timing.md: explain the host link's 16/8/4 clocks per bit: what oversampling means for a UART receiver, why 16
   at reset (noise margin, clock tolerance), how and when the host switches to 8 or 4, the resulting baud at 50 MHz
   and 48 MHz, the error budget, and why not fewer than 4.
5. docs/implementation.md:
   a) Confirm it answers "Did you change anything in the flow that we or Tiny Tapeout should know about? (SRAM power
   fixes, custom timing constraints, pinned tool versions)". Add a short section with exactly that title answering it.
   b) "Clock and bit-rate calculations": show the arithmetic that sets each protocol's clock and maximum rate: clocks
   per bit = f_clk / bit rate, the integer and error requirements, the 3-4 clock reaction limit, sampling needs. One
   shared subsection for the common UART/SPI/I2C-style case, then only where the maths differs: 10BASE-T (10 Mbit/s
   Manchester, 8 samples per bit on both edges, so exactly 40 MHz; why 50 MHz does not work), USB low speed (1.5
   Mbit/s, 32 clocks per bit at 48 MHz; error at 50 MHz), host link, and any other special case found in the programs.
   Use the real numbers from the programs and CYCLES.
   c) CI section: keep the workflow table; add below it which jobs are sharded or matrixed (gate level in 8 shards,
   swtest in 4, workspace amd64/arm64, etc.), caching, artifacts and retention, manual-dispatch runs, and what
   triggers each.
6. docs/power.md: explain what a "workload" is in plain words (a recorded run of a program and its bus traffic whose
   switching activity feeds the power tool), how the activity is recorded, the steps from simulation to mW (VCD/SAIF,
   OpenSTA read, corners), what the tool computes internally (internal, switching, leakage power), what is left out,
   and a table of every script used (name | what it does).
7. docs/limits.md: add "No compiler or protocol-description language; programs are written in Cleo assembly (8-150
   words each). A frame-description generator for UART/SPI-like protocols is a possible next step." Answer the three
   owner questions inline: why no formal proof of protocol programs; why MBIST is not a proof of the SRAM macro; why
   the flip-flop memory option exists (test-only build option in the frozen RTL, not signed off, not the chip). Then
   add a table: Limit | Can it be fixed before 18 Jan? | Effort | Touches frozen files? Do not fix any of them in this
   PR; report the quick ones.
8. docs/decisions.md: it renders as a wall of text. Make it render cleanly: one short section or one table row per
   decision (id, date, decision, reason, rejected option), keeping every entry and the doc_lint counts working.
9. Create the private checklist [private file] (gitignored, never committed): remove local __pycache__/ and *.pyc
   copies into <workdir>/js-pe-pycache-backup before the final release; confirm none are tracked; fill <SUBMIT-DATE>;
   Software Heritage save; form fields.
10. D-lines for each change.
Reply in exactly this form:
"PR-8 open: <link>" (and later "PR-8 merged, merge commit <sha>")
"endianness: <one-line summary of what the code does>"
"limits quick fixes: <list>"
"isa tutorial: <lines>; mistakes table rows: <n>"
```

**359.** 17:10

```text
PR-10 "spice": PR-8 and PR-9 are merged; pull main. For every external circuit in docs/wiring.md (pull-ups, series
resistors, level shifters, CAN transceiver and termination, RS-485/RS-232/RS-422 interfaces, 10BASE-T Pmod, IR, WS2812
buffer, any other part), provide circuit files a user can open: an LTspice schematic (.asc) and an ngspice netlist
(.cir), in diagrams/06_schematics/spice/. Use generic models (ideal sources, R, C, simple diode/transistor models,
behavioural drivers with the Cleo pad's drive and 3.3 V levels); no vendor model files that cannot be redistributed.
Rules: never change src/, info.yaml, sw/jspe_asm.py, sw/jspe_iss.py, sw/gen_isa.py, docs/spec/isa.yaml; no personal
data; [publishing rules]; no FPGA mentions; no em dashes; no Mermaid; no bold lead-in words; plain one-line bullets;
table rule (no horizontal scroll, keep every column, <br> or split tables, non-breaking space between number and
unit). template/ is being read by the owner: do not edit it. [...] is working in parallel on scripts/, Makefile,
test/interop_usbip.py, docs/timing.md, docs/verification.md, formal/PLAN.md, files/06_FLOW_SCRIPTS/README.md,
src_hardcaml/README.md, docs/ai/ and README.md: do not edit those.
Branch spice, merge when every check is green.
1. For each circuit: why each component value was chosen, with the calculation (e.g. I2C pull-up from the rise-time
   limit t_r = 0.8473 R C with bus capacitance at 100 kHz / 400 kHz / 1 MHz and the 3 mA sink limit; WS2812 series
   resistor; CAN 120 ohm termination; RS-485 bias and termination; Ethernet transformer coupling), the standard or
   datasheet figure it rests on (name the document, no copied text), and the margin.
2. Run every .cir in ngspice in CI (docs workflow or a new spice job), save plots as light/dark SVG next to them (rise
   times, edges, levels), and check numeric results against expected values with tolerances.
3. In docs/wiring.md, near the top: one line pointing to a new section "Circuit files and component choices", with a
   table: Circuit | Protocols | Files (.asc, .cir, plot) | Key values | Why. Embed the plots in their sections.
4. Check every .asc is valid LTspice format (header, wires, standard-library symbols only).
5. D-line (next free number). Merge when every check is green.
Reply in exactly this form:
"PR-10 merged, merge commit <sha>"
"circuits: <n>; files: <n> .asc, <n> .cir, <n> plots; CI spice check: pass/fail"
```

**360.** 17:10

```text
PR-11 "portable": PR-8 and PR-9 are merged; pull main. Fix the machine-specific settings found in a read-only audit of
main afcf835 (check each against current main first; some lines may have moved). Branch portable, merge when every
check is green.
Rules: never change src/, info.yaml, sw/jspe_asm.py, sw/jspe_iss.py, sw/gen_isa.py, docs/spec/isa.yaml; [private file]
and [private file] private; no personal data; [publishing rules]; no em dashes; no Mermaid; plain one-line bullets.
[...] is working in parallel on diagrams/06_schematics/spice/ and docs/wiring.md: do not edit those. template/ is
being read by the owner: do not edit it.
Breaks on another machine (fix):
1. scripts/prompt_list.py (project folder match, log folders): find the project from the repo's own root and `git
   worktree list`, not from <workdir>/JS-PE(-X); log roots from a --logs flag or CLEO_CLAUDE_LOGS env var, default
   ~/.claude; refuse --write when no session matched or when the prompt count would drop.
2. scripts/ai_tokens.py (log folders, folder name): same --logs flag; refuse --write when no log matched.
3. scripts/ai_usage.py (log dir): --logdir flag; same refusal.
4. sw/tests/test_prompt_list.py: build the fixture path in a temp dir, not from a worktree name.
Breaks in some setups (fix):
5. test/interop_usbip.py (port 3240 in attach): port from an env var, or a free port like the fixture already does.
6. scripts/power_sta.sh: use ${PDK_ROOT:-$HOME/.ciel}.
Defaults (fix):
7. Makefile J ?= $(shell nproc 2>/dev/null || sysctl -n hw.ncpu); scripts/cycles.py, scripts/scn_load.py,
   scripts/margin.py default -j to os.cpu_count() (margin: print the cap instead of silently capping at 12);
   scripts/hardcaml_equiv.sh J=$(nproc).
8. scripts/power.tcl: write power.sdc into the report folder or $TMPDIR, not /tmp.
9. scripts/fresh_clone_check.sh and scripts/doc_lint.py: take the repo owner/name from GITHUB_REPOSITORY or the git
   remote, default NotCleo/JS-PE, so a fork works.
Docs only (fix):
10. files/06_FLOW_SCRIPTS/README.md: one line: the paths in these files are the CI runner's; rerun the flow through
    the gds workflow.
11. formal/PLAN.md: add "(or $OSS)" after ~/tools/oss-cad-suite. docs/timing.md, docs/verification.md,
    src_hardcaml/README.md, scripts/cyc_doc.py: write -j $(nproc) instead of -j 8 in commands.
12. docs/ai/prompt-list/: replace <workdir>/ paths and worktree names (<worktree>) with <workdir>/ and <worktree> in
    the public text (add it as a redaction rule in prompt_list.py, with a test).
Also:
13. Remove the remaining visible "generated by ..." / "Generated from ..." sentences in README.md, docs/ai_usage.md,
    docs/verification.md and the prompt list (keep invisible HTML comment markers the generators need).
14. D-line (next free number).
Reply in exactly this form:
"PR-11 merged, merge commit <sha>"
"fixed: <n> of 13 items; left: <list with reason>"
```

**361.** 18:35

```text
PR-12 "review fixes": apply an external pre-submission review of main fc6c394. Pull main. Open the PR and do NOT
merge: the owner may add template/ notes before it merges.
Rules: never change src/, info.yaml, sw/jspe_asm.py, sw/jspe_iss.py, sw/gen_isa.py, docs/spec/isa.yaml; [private file]
and [private file] private; no personal data; [publishing rules]; no FPGA mentions; no em dashes; no Mermaid; no bold
lead-in words; plain one-line bullets; D558 rule; table rule (no horizontal scroll, keep every column, <br> or split
tables, non-breaking space between number and unit). Heavy jobs under [private note removed].
[...] is working in parallel on diagrams/06_schematics/, docs/wiring.md, the gallery, and one caveat line in
docs/protocols.md section 3 (I2C/USB electrical limits): do not edit docs/wiring.md or diagrams/06_schematics/; in
docs/protocols.md only touch what this prompt lists. PR #132 (portable) may merge during your work: rebase on it, keep
every decision row.
Do NOT do these now (they belong to the final release restamp): <SUBMIT-DATE>, the 4 085 / 4 129 test count and
NEW_TESTS in doc_lint, 191/191 -> 193/193, docs/ci/runs.csv refresh, branch pruning.
Do NOT restructure the README: keep its title "Cleo: Semper Mutans, Semper Idem", section order, picture placement,
the Contents, Links and Deliverables tables and the viewer tips. Only the README items listed here.

Fix:
1. F-02 README "54 workloads" -> "55 scenario workloads (+1 load workload) for 286 scenarios"; add a doc_lint COUNTS
   guard computed from docs/scenarios/workloads.yaml.
2. F-03 docs/ai_usage.md: replace the decision-count grep (prints 73) with a command that prints 65 on the current
   section format (match doc_lint's own counting); keep DEC_SAYS aligned.
3. F-07 scripts/workspace_check.sh: add --quick (everything except full make swtest, under about 60 s) and make the
   guide point at --quick first, --full after; accept minimum/major tool versions when not running inside the image
   (Python 3.11+, iverilog 12+, Verilator 5.x, Yosys 0.x). In template/README.md change only the workspace_check
   commands and one line explaining --quick vs --full.
4. F-08 docs/architecture.md stale cocotb counts (test/test.py 9, test_jspe_sig.py 8); add a doc_lint check for "(N)"
   counts next to test file links.
5. F-09 scripts/files_index.py: also update and --check the size column in every files/**/README.md; dedupe the five
   docs/verification.md rows in files/03_FUNCTIONAL_VERIFICATION/README.md; update the old power run cited in
   files/25_POWER_AND_IR_DROP/README.md.
6. F-11 link residue: docs/writeup.md (duplicate architecture link), docs/protocols.md self-links (section 3
   instruction and section 9 link), docs/trial_logs/README.md deleted FLEXIBILITY_TRIAL.md name, diagrams/gen/runs.py
   comment.
7. F-12 replace leftover ALL-CAPS link labels ([ARCHITECTURE], [VERIFICATION], [PROTOCOLS], [WIRING], [LOG_INDEX],
   [LIMITS], [AI_USAGE], [FLEXIBILITY_TRIAL], [SIGROK], ...) with natural labels everywhere except docs/decisions.md,
   docs/history/ and the prompt list; template/README.md section 12 labels included; enforce in doc_lint.
8. F-13 docs/implementation.md: rename the question heading to "Flow changes that Tiny Tapeout should know about",
   fold its duplicate lines into sections 3, 4 and 6, number every H2 in order, and put workspace in the CI table.
9. F-14 docs/protocols.md: put "8.2 lpc: FAIL" between 8.1 and 8.3.
10. F-15 docs/architecture.md: remove the duplicate "Module map" table; keep one module table (keep doc_lint's
    link-text pattern).
11. F-16/F-19 Makefile check: add scripts/scn_load.py check; fresh_clone_check.sh: check all workflows (add hardcaml,
    spice, workspace, neteq, power, sdf) and run make check plus isa_card --check, files_index --check, program_sizes
    --check, ci_stats --check, diagrams/gen/check.py.
12. F-17 src_hardcaml/opam: dune {>= "3.11" & < "4.0"}; hardcaml CI must stay green.
13. F-18 extend scripts/scn_load.py check with the MEM_DATA check (code at or above 422 outside reserved words) across
    all 112 programs and 293 scenario images; then update docs/limits.md: the two-CRC-user and data-limit checks now
    exist (as a script, not in the frozen assembler).
14. F-20 docs/writeup.md model list: add Opus 5.6 and point to ai_usage.md for the full ledger; fix the commit-range
    sentence.
15. F-23 doc_lint: DOCS from git ls-files '*.md' (keep skip rules), add src_hardcaml, host/examples, docs/trial_logs,
    docs/history to check_folder_lists().
16. F-24 CLAUDE.md first line: "Historical standing instructions written at project start (Nov 2026); see
    docs/ai_usage.md."; drop the extra "diagrams" argument in .claude/skills/numbered-flow-diagram/SKILL.md.
17. F-25 README badges: full HTTPS clickable workflow badges (gds, docs, test, verify, hardcaml).
18. F-26 README .deadline sentence: "44 of the 112 programs carry 118 static .deadline checks; 60 of the other 68 are
    checked by the arming sweep (99 programs swept in total); the last 8 (2 bridges, i2c_mon and the 5 trial programs)
    rely on ISS and RTL lockstep tests." (recount before writing).
19. F-27 docs/implementation.md: one line on why CI runners use Ubuntu 24.04/26.04 and Python 3.11/3.12 while the
    image pins Ubuntu 24.04 + Python 3.12.3.
20. F-28 docs/verification.md: move "All methods in one table" to section 2 (merge in the command/diagram links of the
    old section 2 tables), keep "What each method catches" right under it; keep doc_lint regexes matching once.
21. F-29 consistent H2 numbering per page (docs/isa.md: number Background and Endianness; keep old anchors with <a id>
    where linked).
22. F-30 Dockerfile comment: the temporary Verify-Peer file is removed in the same layer; APT still checks the archive
    keyring signatures and package hashes.
23. README TIP box: keep it, and under it add a 3-line quickstart: the docker run one-liner (make check + uart_echo
    scenario on iss and rtl), the Codespaces link, and "full guide: template/README.md".
24. README "How we got here": shorten to 5-8 milestone lines that link docs/story.md and docs/bugs.md (keep it in the
    same place).
25. docs/README.md: add 3 short reading tracks at the top (10-minute overview, 30-minute silicon and verification
    check, process and AI).
26. D-lines.
Checks: make check, doc_lint, fresh_clone_check.sh --remote <branch>, all PR checks green.
Reply in exactly this form:
"PR-12 open: <link>"
"fixed: <list of F-numbers>; skipped: <list with reason>"
"README lines: <n>; workspace_check --quick time: <s>"
Do NOT merge.
```

**362.** 22:06

```text
PR-13 "pad model and circuit fixes": a read-only check found the SPICE pad model too strong and four electrical
problems. Pull main (PR #132 is merged at 541f261). Branch pads, merge when every check is green.
Rules: never change src/, info.yaml, sw/jspe_asm.py, sw/jspe_iss.py, sw/gen_isa.py, docs/spec/isa.yaml; no personal
data; [publishing rules]; no FPGA mentions; no em dashes; no Mermaid; no bold lead-in words; plain one-line bullets;
table rule (no horizontal scroll, keep every column, <br> or split tables, non-breaking space between number and
unit). [...] has PR #134 open touching README, docs/ (not wiring.md), Makefile, scripts/, template/: you own
docs/wiring.md, diagrams/06_schematics/, the gallery, and only one caveat line per affected protocol in
docs/protocols.md section 3. If #134 merges first, merge main into your branch (no force push) and keep every decision
row.
1. Find which IHP pad cells the ttihp27a pad frame uses for ui_in, uo_out and uio (read
   TinyTapeout/tinytapeout-ihp-27a and its pinned tt-multiplexer / tt-support-tools, branch dev-ihp-sg13cmos5l).
   Record the answer and its source in docs/wiring.md. If it cannot be determined, assume the 4 mA pad and say so.
2. Pad model: replace "3.3 V behind 100 ohm" with values from the IHP sg13g2_io Liberty for that pad (4 mA pad about
   400 ohm typical, about 700 ohm slow corner; 16 mA about 100 ohm; 30 mA about 53 ohm). Model typical and slow
   corner. Re-run every .cir and .asc, regenerate plots, update every pass/fail and margin.
3. Fix with values (update parts tables, schematics and wiring guides too):
   - 10BASE-T U1: add one SN74LVC1G17 per leg before U1 (LVC125A input edge limit 8 ns/V). Output level: document both
     options: bench trim of R_g (meets typical only) and the all-corner design (own 3.3 V +-1 % regulator, 6 gates per
     leg, 56 ohm 1 % each: 2.25-2.76 V).
   - USB low speed: discrete edges cannot meet 75-300 ns on a 4 mA pad; recommend a low-speed transceiver (e.g.
     TUSB1106 or USB1T11A, SPEED=0) and state that it needs a program change (VP/VM/OE); show the 47 ohm + 220 pF
     option only for a 16 mA pad.
   - PS/2: BSS138 level shifter per line (gate to 3.3 V, 10 kohm to 3.3 V on the pad side, 10 kohm to 5 V on the
     device side if it has none).
   - I2C: with the real pad, compute the maximum bus speed and pull-up range that still give VOL <= 0.4 V and meet the
     rise time (e.g. 4 mA pad: pull-up of about 3 kohm or more, Fast mode up to about 118 pF; Fm+ 1 MHz not reachable
     electrically). Fix the parts table. Add one caveat line in docs/protocols.md section 3 for I2C (the program
     reaches 0.83 MHz; the pad limits the bus to <speed> with <pull-up>) and one for USB low speed (needs a
     transceiver).
   - LPC: LAD pull-ups 15 kohm (spec range 15-100 kohm).
   - Any other figure the check marked wrong; keep figures marked unclear with their [verify] note and the source
     tried.
4. Refresh the gallery: add the new and updated plots, republish, check all anchors and files load; update
   diagrams/README.md so no plot shows "not yet".
5. D-line (next free number).
Reply in exactly this form:
"PR-13 merged, merge commit <sha>"
"pad cell: <name> (<source>)"
"I2C limit: <speed> with <pull-up>; USB LS: <decision>; circuits re-run: <n>, passing <n>"
"gallery republished, commit <sha>"
```

## 2026-12-28 (6 prompts)

**363.** 09:32

```text
Final release: submission-v2.
STEP 0: merge PR #134 now (merge commit; every check is green and I accept it). Pull main. The demo video is published
at https://notcleo.github.io/cleo-gallery/#video (files video/cleo_demo.mp4, video/cleo_demo_teaser.mp4,
video/cleo_demo_poster.jpg in the cleo-gallery repo).
Rules: never change src/, info.yaml, sw/jspe_asm.py, sw/jspe_iss.py, sw/gen_isa.py, docs/spec/isa.yaml; [private file]
and [private file] private; no personal data; [publishing rules]; no FPGA mentions; no em dashes; no Mermaid; no bold
lead-in words; plain one-line bullets; D558 rule; table rule. Heavy local jobs under [private note removed]. While
these steps run, nothing else merges to main.

STEP 1, prep PR (merge when green; its merge commit is X):
- README: one line in the Links section and one under the TIP box: "Demo video:
  https://notcleo.github.io/cleo-gallery/#video". Add the same link near the top of template/README.md.
- README: a short notice near the end of the Running it section: "Need a ready-made VM image (VirtualBox or UTM) with
  everything installed? Open an issue titled 'VM image request'." Add .github/ISSUE_TEMPLATE/vm_image_request.md
  (fields: host OS and CPU, VM software, what you want to run) and make sure issues are enabled on the repo.
- docs/wiring.md: replace the 7 leftover capital-letter link labels with natural labels.
- D-line.
STEP 2, final set on X (start by hand where a push does not trigger it): gds (precheck + GL must be 193/193), sdf,
neteq, power, test, verify, full (all slow pytest cases in CI), interop, hardcaml, spice, workspace, docs, freeze. All
must be green; if any fails, stop and report.
STEP 3, read the exact numbers from X's runs (GDS_logs metrics, not older docs): utilisation, setup slack
slow/typ/fast, hold slack, LibreLane and PDK versions, GL count, fast and slow pytest counts, sdf, neteq and power
results.
STEP 4, restamp PR (docs only, merge when green; its merge commit is Y):
- Set NEW_TESTS = 0 in scripts/doc_lint.py and write the real fast and slow pytest counts everywhere they appear.
- Replace every citation of older sign-off and branch runs and every count stamp with X's runs and numbers: README
  (scorecard, verification table, Counts-as-of line, team table run link), docs/info.md sign-off line, docs/*.md,
  test/README.md, files/*/README.md, PROGRESS.md, diagrams/gen/runs.py (regenerate affected diagrams),
  docs/log_index.md, docs/misc.md (which run each number came from). Remove every "191/191" and every "use-case tests
  are newer" style placeholder.
- python3 scripts/ci_stats.py --fetch so docs/ci/runs.csv, docs/log_index.md and the charts include every run up to X.
- Team table: submission-v1 row stays (tagged 24 Dec 2026, superseded, not sent); submission-v2 row: commit "this
  tag", run = X's gds run link, date "<SUBMIT-DATE>" (filled on submission day). D-line. doc_lint must pass.
STEP 5: run gds by hand on Y (the commit judges get); it must be green incl. precheck and 193/193 GL. Run
scripts/fresh_clone_check.sh --remote main on Y.
STEP 6: tag Y as submission-v2 (annotated, one-line message). Keep submission-v1. Push the image tag
ghcr.io/notcleo/cleo:submission-v2 at the current image digests.
STEP 7: GitHub release "Cleo submission v2" on the tag: 5-line summary; "changed since v1" list (docs and start-here
guide, workspace image and Codespaces, Hardcaml equivalence, diagrams and SPICE files, review fixes, demo video; src/
and info.yaml unchanged); links to README, template/README.md, the gallery and the demo video. Attach from Y's gds run
(and the sdf run): tinytapeout.gds, tinytapeout.oas, gate-level netlist (.gz), slow-corner SDF (.gz), metrics.json,
the demo video cleo_demo.mp4 (from the cleo-gallery repo), plus SHA256SUMS.txt.
STEP 8: delete merged remote and local branches and their clean worktrees (never main, never a tag, never a branch
with an open PR); list any unmerged branch instead of deleting it.
STEP 9: update the private [private file]: every repo link to /blob/submission-v2/ with current lowercase paths, every
run to Y's or X's runs, counts to the final numbers, Tiny Tapeout question = "Yes, built on GitHub Actions" with Y's
gds run, the Docker/Codespaces route and the demo video in the "try a new protocol" answer; recheck the 100-word
limits.
Do NOT remove local __pycache__/.pyc copies yet (that is a submission-day step in [private file]).
Reply in exactly this form:
"PR-12 merged, merge commit <sha>"
"submission-v2 tagged: <sha of Y>"
"release: <url>"
"final runs: gds <id>, sdf <id>, neteq <id>, power <id>, test <id>, verify <id>, full <id>; gds on tag <id>"
"numbers: util <x>%, setup slow/typ/fast <a>/<b>/<c> ns, hold <d> ns, GL <n>/<n>, pytest fast <n> slow <n>, LibreLane
<v>"
"branches deleted: <list>; kept: <list with reason>"
"answers file updated: yes/no, word counts <list>"
```

**364.** 11:59

```text
Amendment to the final release, for STEP 4 (restamp) onward; do not stop the running final set:
1. README team table: ONE row only (remove the submission-v1 row; submission-v1 stays as a tag and in docs/misc.md).
   Columns unchanged. In the tagged commit the row reads: Date "<SUBMIT-DATE>", Commit SHA "tag submission-v2",
   Release tag [submission-v2](release link), GitHub Actions run = link to the gds run on Y (or X if not yet known),
   Licence Apache-2.0, Licence link = relative [LICENSE](LICENSE). Never link to a branch name (release-prep and other
   branches are deleted in STEP 8); check the whole repo for /blob/<branch>/ or /tree/<branch>/ links other than main
   or a tag and fix them.
2. In the restamp also refresh every number that has moved since the last pass: docs/ai_usage.md token table (python3
   scripts/ai_tokens.py --logs <workdir>/claude-logs-backup/[...] <workdir>/claude-logs-backup/[...] ~/.claude [...]
   --write), the prompt list (python3 scripts/prompt_list.py with the same --logs, --write; redaction rules
   unchanged), docs/ci/ (ci_stats --fetch), diagram and image counts, file sizes (files_index), program sizes, and any
   table or image that cites a count. Anything that cannot be refreshed: list it.
3. Add to [private file] (private): on submission day, one docs-only commit on main after the tag: fill the team table
   date in the form "29 December 2026" and the SHA of the tag submission-v2; refresh the token table and prompt list
   once more; then move local __pycache__/.pyc to <workdir>/js-pe-pycache-backup.
4. An external review of X (68f2f6f) and a template walkthrough are running in parallel; their docs-only findings may
   arrive before STEP 4. If I paste them before you open the restamp PR, include them in it; otherwise ignore.
Reply: "amendment noted" and continue.
```

**365.** 12:00

```text
Template walkthrough test, report only: do NOT push, open PRs or change anything in NotCleo/JS-PE or cleo-gallery.
[...] is running the final release on main; do not touch <workdir>/JS-PE.
Setup: fresh clone of https://github.com/NotCleo/JS-PE at commit 68f2f6f into /tmp/tt-walk/JS-PE. Follow
template/README.md (and the files it points to: template/protocol/, template/verification/, template/TESTER.md,
docs/isa.md tutorial) word for word, as a newcomer who knows nothing else. Do not use your own knowledge of the repo
to fill gaps: if a step needs something the text does not say, that is a finding.
Routes to run, each in a throw-away environment:
- R1 Docker image on Linux amd64 (ghcr.io/notcleo/cleo:latest), workspace_check.sh --quick then --full.
- R2 Docker image as linux/arm64 under emulation (slow is fine; --quick only).
- R3 Native Ubuntu 24.04 in a clean ubuntu:24.04 container following section 1.6 exactly.
- R4 Dev Container definition: build it and run its postCreate.
Scenarios, on R1 (and R3 where cheap): S1 run an existing protocol (uart_tx on ISS, then RTL, then a scenario YAML on
both backends, open the waveform); S2 write a new protocol from scratch with new_protocol.py --dry and the docs/isa.md
tutorial, assemble, ISS test, RTL lockstep; S3 run each verification method the guide lists (make check, formal one
block, a system test, sigrok decode if listed); S4 add your own verification as template/verification/ says (new bus
model, new cocotb test, new sigrok check) in the scratch clone; S5 change the RTL as section 8 says in the scratch
clone and run what it says to rerun (lint, struct, unit and system tests, formal, Hardcaml equivalence); S6 the board
steps (host/jspe.py through the fake board harness, since there is no board); S7 the three end-to-end demos.
Heavy steps under [private note removed], at most 12 workers. Do not run gds/sdf locally.
Reply with a table starting with the line "TEMPLATE TEST:" and columns: Route/Scenario | Step (section and line) |
Result (PASS / FAIL / UNCLEAR / MISSING) | What happened | Exact fix to the text. Then: total steps run, pass count,
and the 10 most important fixes. macOS and Windows routes are out of scope (state "not testable here").
```

**366.** 12:44

```text
Read-only delta check of the public repo NotCleo/JS-PE: tag submission-v2 against commit 68f2f6f, which you audited
earlier. Change nothing.
1. Open https://github.com/NotCleo/JS-[redacted]...submission-v2 and confirm nothing changed in src/, info.yaml,
   sw/jspe_asm.py, sw/jspe_iss.py, sw/gen_isa.py or docs/spec/isa.yaml.
2. For each of the 17 rows in your earlier FINAL AUDIT: applied / not applied.
3. Leak sweep of the whole tree at the tag (not only changed lines): [...], [publishing rules], [...], [publishing
   rules], ~, [publishing rules], personal details. Ignore git history; check only files at the tag.
4. README.md: one-row team table with date "29 December 2026", tag submission-v2, relative LICENSE link, gds run link
   opens a green run; clone step before the Docker line; image tag :submission-v2; writeup link near the top; section
   numbers and anchors consistent.
5. Release page https://github.com/NotCleo/JS-PE/releases/tag/submission-v2: list assets; confirm cleo_demo.mp4 and
   SHA256SUMS are present.
Reply starting with the line "DELTA AUDIT:" then one table: # | Priority (blocker / fix / polish) | file:line | issue
| exact fix. End with one line: "ready to submit: yes" or "ready to submit: no, because …".
```

**367.** 14:22

```text
Yes, with one tightening: do not derive the expected error from a CRC mismatch automatically. Mark the two
deliberately corrupted packets explicitly in their tests (a flag such as bad_crc=True next to the sent CRC value), and
let sigrok_hook expect a crc16-err line with exactly that value only for packets carrying that flag. Any CRC error on
an unflagged packet must fail, and a flagged packet with no error line must fail too. Rerun make sigrok and the
affected tests; docs keep 361 of 373. Then carry on with the restamp PR, tag and release as planned. Do not /restart.
```

**368.** 15:19

```text
Carry on without waiting for me: merge #137 only when all eight PR checks are green (and X's full and sdf have
finished with only the three known X-start gate-level failures), then run gds on the merge commit, push the image tag
ghcr.io/notcleo/cleo:submission-v2, tag submission-v2 and publish the release with all assets incl. cleo_demo.mp4 and
SHA256SUMS, then do the branch and worktree cleanup and update [private file]. Keep: one-row team table with Date "29
December 2026", Commit SHA "tag submission-v2", relative LICENSE link, gds run link. Do not /restart. Final reply
starts with "submission-v2 tagged: <sha>", then the release URL, the gds run URL, and a table: review item 1-22 | done
/ skipped (reason). If anything fails, stop and report.
```

## 2026-12-29 (4 prompts)

**369.** 17:38

```text
This replaces any earlier write-up task. Rewrite Cleo's README.md and docs/writeup.md so a judge finds everything
fast. Work in a fresh clone <workdir>/<worktree> of https://github.com/NotCleo/JS-PE (main), branch readme-v3, one PR,
do NOT merge: report and wait. Never change src/, info.yaml, sw/jspe_asm.py, sw/jspe_iss.py, sw/gen_isa.py,
docs/spec/isa.yaml.

README.md: short, in this order, everything else moves to docs/ and is linked:
1. Title "Cleo", the line "Semper Mutans, Semper Idem", one tagline in our own words (what the chip is, in one
   sentence).
2. One row of status badges (gds, test, verify, formal, hardcaml, interop, docs, workspace) and one link row: Website,
   Write-up, Architecture, Instruction set, Protocols, Verification, Try it, How-to-use deck (if present), Gallery.
3. Two pictures side by side: the GDS view (docs/images/floorplan.jpeg) and the labelled layout
   (diagrams/09_layout/layout_map.png).
4. About: team Iris (names and affiliations as in the current README), and the submission (one-row table: date, tag,
   commit, gds run, licence).
5. Intro, 4 to 6 sentences: what the competition asks, what Cleo delivers, the one-line pre-silicon note linking
   docs/limits.md.
6. The architecture diagram (dark/light picture element as now).
7. The complete documentation table: What | Where | Gallery. One row per topic a judge needs (overview write-up,
   architecture, ISA, ISA card, host interface, protocols, flexibility trial, try it / start here, write your own
   protocol, add verification, verification methods, timing, power, area, implementation and flow changes, sign-off
   reports, limits, decisions, bugs, story, AI usage, prompts, demo of a new protocol, driver bench when it exists);
   "Where" links the markdown section, "Gallery" links the matching section or diagram on
   https://notcleo.github.io/cleo-gallery/.
8. "Run anything": one line pointing to ./cleo.sh (being added in parallel; link it even if not yet merged) and to
   template/README.md.
9. Repository tree: top-level folders with one line each (a short code block).
10. Power, timing and area: three small tables side by side (an HTML table with one cell each, markdown tables inside,
    so GitHub renders them), numbers taken from docs/power.md, docs/timing.md, docs/area.md.
11. Licence (Apache-2.0, link LICENSE) and Tiny Tapeout terms (one sentence, link https://tinytapeout.com/terms/).
Keep it under about 200 lines. Remove repeated pre-silicon disclaimers (keep the one in step 5).

docs/writeup.md: the 15-minute paper, in this order: what Cleo is; why this architecture (our own candidates only:
fixed blocks or bit lanes, a single event CPU, an embedded FPGA, and the guarded engines we chose; never name an
outside product or another design); what only this architecture makes possible (one table: concurrent protocols
without timing coupling, bridges through shared memory with no host in the path, monitors that cannot drive a pad,
fault injection on one chosen transaction, reloading one engine while others stream, the minimal hardware helpers,
each with its test link); adding a new protocol in four commands (link the Joybus demo doc if on main); the
flexibility trial explained (pool and criteria fixed before the draw, the public beacon, the draw script, results, why
LPC is a FAIL under the rule fixed beforehand and what it did pass); novel design and verification flows
(single-source isa.yaml and its formal decoder proof, ISS before RTL with the read-before-write lint, 24-pad
every-clock lockstep, mutation-checked formal, the Hardcaml port and its equivalence, post-route netlist equivalence,
the SDF timing-check generator, the SRAM power-strap script, the pad-calibrated SPICE circuits, self-checking
documentation); verification evidence table; implementation summary; limits summary; AI use. Move the dropped
layout/prefetcher experiment tables to docs/misc.md with a 3-sentence summary and link. Explain .deadline once: what
the bound proves and the headroom at a real bit rate, with one worked example from a real .lst.

Style for both: short paragraphs (2 to 4 sentences) for explanations, tables for comparisons and numbers, bullets only
for parallel items; a bold lead word on a bullet is fine. Link text says what it opens, never a bare 11-digit run ID.
Each table lives in one file only; other files link to it (README, writeup, info.md and story.md must not repeat each
other's tables).
Facts: every number, count, path, test name and claim must come from the repo as it is now (run the scripts, read the
files). An outside review suggested text for these sections; never copy its numbers or claims unchecked; drop anything
you cannot confirm.
Keep the tooling green: update scripts/doc_lint.py where the README's structure changes (keep its checks meaningful),
python3 scripts/mdblock.py --write, python3 scripts/doc_lint.py, make check. Public rules: [publishing rules], no
personal details.
Reply with a table starting with the line "README:" and columns: File | Section | Change | Lines before -> after. Then
the PR link, every claim dropped as unconfirmed, and anything wrong you found in the docs.
```

**370.** 17:39

```text
Turn the Cleo gallery into the project's complete website. Repo: https://github.com/NotCleo/cleo-gallery (published at
https://notcleo.github.io/cleo-gallery/). Work in a fresh clone <workdir>/cleo-site of it, branch site-v3, one PR, do
NOT merge: give me a preview and wait. Read the main project https://github.com/NotCleo/JS-PE from a separate
read-only clone <workdir>/cleo-site/JS-PE; never push to JS-PE and never touch <workdir>/JS-PE or
<workdir>/cleo-gallery (other sessions use them).

What the site must be:
- Every documentation page of the project, rendered from JS-PE's own markdown at build time (README, docs/*.md,
  docs/spec/*.md, template/README.md and its sub-guides, folder READMEs). Never rewrite their content by hand: one
  build script fetches JS-PE at a chosen ref (default main; a release build uses the tag), converts markdown to HTML
  (tables, code highlighting, picture elements with dark/light SVGs, anchors identical to GitHub's so section links
  keep working), rewrites repo-relative links to the matching site page or, for code and non-doc files, to the GitHub
  file at the same ref, and shows on every page the ref it was built from and a link to the source file.
- The existing gallery stays and stays as good: every current URL and #anchor of the gallery must still work (JS-PE
  links to about 540 of them; collect them with grep from the JS-PE clone and test every one after the build).
- Pages grouped as: Overview, Architecture, Instruction set, Protocols, Flexibility trial, Try it (setup, run, write
  your own, verify, board), Verification, Implementation (flow, timing, power, area, sign-off reports), AI usage,
  Decisions and bugs, Story, Limits, Gallery, Downloads (release, ISA card PDF, deck, video).
- Cover page: clean, quiet, modern; dark and light themes with a toggle that follows the system setting by default.
  Centre piece: an interactive graph of the project, one node per page group above, edges showing how they connect
  (for example Instruction set -> Protocols -> Verification); hovering shows a one-line summary, clicking opens the
  page. Draw our own design; do not copy any other site. It must also work without the graph: a plain list of the same
  links below it, keyboard navigation, visible focus, screen-reader labels, reduced-motion respected, and a layout
  that works on a phone.
- Search across all pages (client-side, no server). A left sidebar of sections on doc pages, a table of contents per
  page, previous/next links.
- Static only (GitHub Pages), no tracking, no external fonts or scripts except from cdnjs.cloudflare.com or
  cdn.jsdelivr.net if needed. A GitHub Actions workflow in cleo-gallery builds and deploys the site; a release build
  pinned to a JS-PE tag must be one command.
- Content rules: the site adds no claims of its own beyond short page summaries taken from the docs. Public rules:
  [publishing rules], no personal details.

Check before reporting: build it, run a link checker over the whole site (internal links, anchors, images), test every
old gallery URL and anchor, open the cover and five doc pages in a headless browser in both themes at desktop and
phone width and look at the screenshots yourself (no overlap, readable contrast, code blocks and tables fit), and
measure the cover page weight.
Reply with a table starting with the line "SITE:" and columns: Area | Result. Include: pages built, old gallery links
checked and failing, broken links, page weight, the screenshots' paths, the build command, the preview (a local path
and, if possible, a preview deployment URL), and anything in the docs that rendered badly.
```

**371.** 17:39

```text
After the fixes-v3 PR is merged: add one entry point for everything a user or judge can do. Branch runner-v3, one PR,
merge only when every check is green, no force-push. Never change src/, info.yaml, sw/jspe_asm.py, sw/jspe_iss.py,
sw/gen_isa.py or docs/spec/isa.yaml.

./cleo.sh at the repo root, bash, works in the Docker image, Codespaces and native Ubuntu 24.04:
- At the top, a clearly marked TASKS block: one commented line per task with a one-line explanation; the user
  uncomments the lines to run. Below it, a SETTINGS block with the variables the tasks use (PROTOCOL=uart_tx,
  NEW=myproto, SCENARIO=scenarios/uart_echo.yaml, BACKEND=iss|rtl, BLOCK=arb, CLK_HZ, J=parallel jobs).
- The same tasks also run directly: ./cleo.sh <task> [VAR=value ...], ./cleo.sh list (all tasks with their explanation
  and expected time), ./cleo.sh help <task>.
- Tasks (each one calls the existing make targets and scripts; no logic duplicated): check (setup check); run-protocol
  (assemble with the timing result, ISS test, RTL test for PROTOCOL); new-protocol (new_protocol.py --dry NEW, then
  assemble, ISS and RTL tests of it); verify-existing (lint, ISS, lockstep, formal for its blocks, sigrok, for
  PROTOCOL); verify-new (the same for NEW); custom-verify (runs a user's added test, model or sigrok check as
  template/verification describes, on PROTOCOL or NEW); scenario (SCENARIO on BACKEND); application (one of the
  applications in docs/applications.md by name: sensor, controller-reload, driver-test, monitor, bridge, fault);
  demo-joybus (the end-to-end demo); formal (BLOCK or all); mutation (BLOCK); hardcaml (equivalence, if opam is set
  up; otherwise say how); interop (OpenOCD, USB/IP, ARP where the machine allows; say what it skips and why);
  change-rtl (after editing src/ in a fork: lint, structure, unit, system tests, formal, Hardcaml equivalence, and how
  to run gate level and the gds flow on the fork's CI); board (build an image for the board clock, mpremote copy and
  run, with a clear "never run on a board yet" note); gate-level and layout (explain that they run in CI on a fork,
  with the steps); everything (the full local set, with a time estimate).
- Every task: prints what it is about to do and the command, its expected result, the time it took, and a clear PASS /
  FAIL line at the end; on failure, one line on what to check and a link to template/README.md section 11.
- Heavy tasks respect J and, if the user wants, run under [private note removed] (an option, off by default; do not
  hard-code a lock path in what the user sees otherwise).
- A CI job (in the workspace or docs workflow) runs ./cleo.sh list and a fast subset (check, run-protocol on uart_tx
  at ISS, new-protocol --dry, scenario on iss) on every push.
- Document it: a short "Run anything" section at the top of template/README.md, one line in README.md (another session
  is rewriting README.md on branch readme-v3; if that is not merged yet, add only the one line and rebase later), and
  a row in docs/software.md.
Public rules: [publishing rules], no personal details; doc_lint green.
Reply with a table starting with the line "RUNNER:" and columns: Task | Command it runs | Tested how | Time. Then the
PR link and anything that does not work on one of the three setups.
```

**372.** 20:42

```text
Do not wait for fixes-v3. Open the runner-v3 PR now without the demo-joybus task (add that task later in a small
follow-up once the Joybus demo is on main), and merge it only when every check is green. Then: (a) report the status
of the Joybus demo, with a PR link or what is left; (b) start the fixes-v3 task (the eight-item list I gave you
earlier), and add to it: wrap the bare placeholders such as <name> and <block> in backticks in diagrams/README.md,
docs/applications.md, docs/decisions.md and formal/RESULTS.md, because GitHub drops them. Keep heavy runs under the
lock, one at a time. Reply "RUNNER PR:" with the link, then "DEMO STATUS:".
```

## 2026-12-30 (3 prompts)

**373.** 08:48

```text
Update PR #138 before merging:
1. Rebase on main and fix the conflicts in README.md and scripts/repo_tree.py (main now has cleo.sh from PR #139).
2. Every link in README.md must be relative (docs/writeup.md, template/README.md, ...), never /blob/readme-v3/ or
   /blob/main/; the branch will be deleted. Fix this repo-wide for anything this PR added.
3. Header, centred (a <div align="center"> block): the title "Cleo"; the line "Semper Mutans, Semper Idem"; the
   tagline "One small chip that becomes a UART, an SPI controller, an I2C sensor or a protocol nobody planned for,
   each time by loading a short program."; the badge row; the link row: Website
   (https://notcleo.github.io/cleo-gallery/) · Write-up · Architecture · Instruction set · Protocols · Verification ·
   Try it · Gallery (https://notcleo.github.io/cleo-gallery/#gallery).
4. The two layout pictures: one below the other, centred, each at full width (docs/images/floorplan.jpeg, then
   diagrams/09_layout/layout_map.png), each with its one-line caption.
5. Team section exactly as three bullets: "Team name: Iris", "Submission name: Cleo", "Team members: [redacted]". Keep
   the one-row submission table next to it.
6. Keep in the README: the list "The programs cover 130 combinations of protocol and role. By class:" with all its
   family lines and links (UART family through Bridges and measurement, as in the current main README), and the table
   "Highest rates in simulation, at 50 MHz unless noted" (UART, SPI, I2C, CAN 2.0A/B, USB low speed, 10BASE-T,
   JTAG/SWD probe). Links relative. Check every number against docs/protocols.md and docs/implementation.md section 7.
7. The last two sections, in this order and with this content: "Tiny Tapeout terms" (the sentence, the four-row Term /
   In this repository table: 4.1 licence, 1.2 submission requirements, 1.3 published, 4.1 third-party files; then the
   third-party files list: test/ihp_sram/, files/00_PDK/, src/pdn_cfg.tcl based on LibreLane's), then "Credits" (Jane
   Street; Tiny Tapeout and IHP; the authors of LibreLane, OpenROAD, Yosys, SymbiYosys, Icarus Verilog, Verilator,
   cocotb, sigrok and Hardcaml; Ken Pettit for the walkthrough of the IHP SRAM macro; Anthropic for Claude; and the
   line "Code identifiers use the prefix jspe_; the name of the chip is Cleo."). Links relative.
8. python3 scripts/mdblock.py --write, python3 scripts/doc_lint.py, make check; push; when every check is green, merge
   PR #138 (you have my yes). Reply "MERGED #138" with the merge commit.
```

**374.** 08:48

```text
The eight-item list is below. It overlaps TECH-01, 02, 04, 05, 06, 07, 08 of the judge review but is not the same;
follow this list. TECH-03 (template image tag) is left for the final release. Use your fixes-v3 branch (the
placeholder fix stays in it). One PR, merge only when every check is green, no force-push. Never change src/,
info.yaml, sw/jspe_asm.py, sw/jspe_iss.py, sw/gen_isa.py or docs/spec/isa.yaml. Check each item against the code
before fixing; skip and report any that is wrong. The Joybus demo now goes to another session; do not start it.
1. Open-drain on uo_out: the assembler accepts ".pad uoN, ..., od" but uo_out pads have no output enable, so od is
   silently ignored. Add a check in host/scenario.py (gpio_plan) and in scripts/scn_load.py check that rejects od on
   any uo pad with a clear message, a test for it, and a row in docs/isa.md "common mistakes".
2. Mixed clocks: a multi-engine image that combines a program built for 40 or 48 MHz with a program whose timing
   assumes 50 MHz (no CLK_HZ) is accepted silently and runs the second one slow. Add a check in host/scenario.py and
   scripts/scn_load.py check (an error unless the 50 MHz program's timing constants are passed explicitly), a test,
   and a short "mixing clocks" note in docs/timing.md section 2.
3. Arming sweep for the five trial programs: add them to the sweep in sw/tests (a companion test is fine) WITHOUT
   editing their .s files; report the result per program.
4. Scenarios: add the rtl backend to bridge_uart_spi, fault_campaign_uart, meter and uart_monitor if each runs in
   under 2 minutes on the RTL; update scenarios/README.md and docs/verification.md.
5. Quick limits from docs/limits.md "What can still be fixed": a slow-host case on the RTL for the trial protocols;
   em4100 and qi once each at their real rate on the RTL (long runs allowed, under the lock); case C1, four engines at
   once on the RTL; lp_rx.s together with frame transmit and receive. Update limits.md and verification.md for each
   one done.
6. Prompt list: exclude the prompts about the withdrawn FPGA work using the existing whole-prompt exclusion in
   scripts/prompt_list.py (the count of excluded prompts stays stated); fix "1 pastes" -> "1 paste"; regenerate. Keep
   the tag archive/fpga-v1.
7. PROGRESS.md: replace the stale top status line with the current state (submission-v2 tagged; work towards
   submission-v3).
8. Placed area: make every document agree with metrics.json (one rounding everywhere). In docs/implementation.md
   section 1 add one line explaining the benign metrics.json counts (the one disconnected pin and the unannotated
   nets), after checking what they really are.
Also correct the "everything" time in cleo.sh list (your measured value). README.md is being changed in PR #138;
rebase after it merges if you touch it.
Heavy steps under [private note removed], at most 12 workers. Public rules as before; doc_lint green.
Reply with a table starting with the line "FIXES:" and columns: # | Done / skipped (reason) | Files | Test added |
Result. Then the PR link.
```

**375.** 08:50

```text
Addition to the PR #138 task, do this before merging (from the PR review):
1. cleo.sh is on main now (PR #139): after the rebase, remove the cleo.sh exception from scripts/doc_lint.py and
   confirm the link resolves.
2. docs/writeup.md, the four commands: step 2 fails on a fresh clone (build/ missing). Use "mkdir -p build && python3
   sw/jspe_asm.py docs/spec/programs/<name>.s -o build/<name>" and re-run all four commands on a fresh clone to
   confirm the shown outputs.
3. Run 52278803811 (gds on the submission-v2 commit, green): add it to docs/log_index.md and docs/ci/runs.csv, and
   make scripts/doc_lint.py's run-id check cover README.md too.
4. docs/README.md Deliverables: link 52278803811 as the submission's layout run, or label 52238805297 "sign-off run on
   68f2f6f, same src/".
5. docs/writeup.md: "about 160 logic cells" -> "about 160 LUT sites by estimate" with a link to
   history/arch_candidates.md section 4; "a round we had named nine days earlier" -> "a round we had named on 8
   December (commit 87655f5), nine days earlier"; after "none of the other three candidates offered all of these at
   once" add a link to the stress-case matrix in history/arch_candidates.md section 5, but only if that section
   supports the sentence (otherwise soften the sentence).
6. PROGRESS.md: drop ", open for review".
7. README.md "Run it": one fenced line a judge can copy: git clone https://github.com/NotCleo/JS-PE && cd JS-PE &&
   ./cleo.sh list (no tag pinned yet; the final release will pin it), plus the Codespaces link and one line pointing
   to template/README.md for Docker and native setups.
Then continue as already asked: doc_lint, make check, push, merge when every check is green, reply "MERGED #138".
```
