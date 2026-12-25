# AI usage

Claude wrote the RTL, the tools, the tests, the proofs and the documents; I set the requirements, chose the architecture and made the decisions logged as mine.
This page shows the method, the stages, the tokens per model and terminal, what I did myself, where the models failed, and the prompting rules that came out of it. "I" is Amruth Ayaan Gulawani (team lead).
Raw material: the session logs of Claude Code on my machine, the [prompt list by phase](ai/PROMPT-LIST/prompts.md) (appendix), and [DECISIONS](DECISIONS.md).

- [1. Method](#1-method)
- [2. Stages](#2-stages)
- [3. Tokens: method and totals (self-reported, local logs)](#3-tokens-method-and-totals-self-reported-local-logs)
- [4. What I did myself](#4-what-i-did-myself)
- [5. What we changed beyond the AI's first version](#5-what-we-changed-beyond-the-ais-first-version)
- [6. Where the models failed](#6-where-the-models-failed)
- [7. Prompting guide](#7-prompting-guide)

How Claude was used to build this chip, what it cost in tokens, and what I decided or checked myself. Raw material: the session logs of Claude Code on my machine (summarised by [scripts/ai_usage.py](../scripts/ai_usage.py)), the prompt list by phase ([docs/ai/PROMPT-LIST/prompts.md](ai/PROMPT-LIST/prompts.md)), the phase procedures ([.claude/commands/](../.claude/commands)), the subagent definitions ([.claude/agents/](../.claude/agents)), [CLAUDE.md](../CLAUDE.md) and [docs/DECISIONS.md](DECISIONS.md).

Working rules distilled from this (do / don't table and lessons learned): [section 7](#7-prompting-guide).

## 1. Method

| Element | What it is |
|---|---|
| Before the repo | The Claude Code kit (CLAUDE.md, agents, phase commands, scripts) and the overall phase plan were drafted with Claude in a claude.ai chat before the repo existed. No logs of that chat are in the repo; its token use is not recorded (claude.ai chat, no usage export) and not counted below. |
| Phases as commands | Each phase is a slash command whose procedure lives in `.claude/commands/<phase>.md` (`/phase1-distill` … `/phase8-signoff`, `/rtl-block`, `/protocol`, `/writeup`, `/resume`, `/checkpoint`). My prompt for a stage is usually the command plus a few lines of scope or decisions. |
| Files as memory | Sessions were short and restarted often (usage limits, `/clear`). State lived in files, not in the conversation: [PROGRESS.md](../PROGRESS.md) (handoff + area ledger), DECISIONS.md (one line per choice, 391 on 2026-12-16), the spec in [docs/spec/](spec), and a commit after every subtask (751 commits from 20 Nov to 20 Dec, section 2). |
| Spec before code | Spec → ISS → RTL. Ambiguities were stopped and brought to me in ≤ 10 lines with a proposed fix (CLAUDE.md rule); my answer became a DECISIONS line. |
| Subagents | `test-runner` (Haiku) ran make targets and returned pass/fail only; `reviewer` (Fable, Opus) did fresh-eyes reviews of every block and protocol; `web-fetch` (Haiku) read external pages. |
| Guard rails | Area freeze from Phase 7 (RTL bug fixes only, D083), the 18 Nov RTL freeze, today's freeze at tag `rtl-freeze` with a CI job that fails when `src/` differs from it, "never reason through a large design in one response" (added after the CAN design, commit 871bd71), no full GDS artifact downloads. |
| Models | Claude Fable 5.2 for architecture, spec and the spec review (max effort); Claude Opus 5.5 for implementation, verification and this write-up; Sonnet 5.5 in a second terminal from 30 Nov (protocol families, CI, margins, bridges); Haiku 5.5 for test-running and web subagents. Co-author lines from 20 Nov to 20 Dec: 372 commits Opus 5.5, 283 Sonnet 5.5. Fable 5.2 worked only before that, so no public commit names it. |

## 2. Stages

### All stages at a glance

| Stage | Dates (2026) | Model | Outcome |
|---|---|---|---|
| 0 kit and plan | before 14 Nov | Claude in a claude.ai chat | CLAUDE.md, agents, phase commands, phase plan |
| 1–3 requirements, architecture, spec, review | 14–20 Nov | Opus 5.5 (1); Fable 5.2, max effort (2a, 2b, 3) | REQUIREMENTS; three candidates, Cleo chosen with changes; ARCH, ISA, isa.yaml, PINS, HOSTIF; ISA trimmed |
| 4–6 assembler, ISS, RTL | 14–20 Nov | Opus 5.5; Fable 5.2 for some RTL blocks | assembler with static bound, cycle-accurate ISS, bus models; all RTL blocks in lockstep with the ISS; first green layout |
| 7 protocols | 14–20 Nov | Opus 5.5 | UART, SPI, I2C, WS2812, Manchester, CAN in lockstep; 18 Nov RTL freeze |
| 8–10 sign-off, write-up, v1 | 14–20 Nov | Opus 5.5 | formal proofs (found reset bug D109), timing closure, gate level; v1 on 20 Nov |
| 11 v2, one terminal | 24–29 Nov | Opus 5.5 | SRAM retry (shipped), fault variants, JTAG, SWD, SWO, PS/2, MDIO, MII |
| 12 second terminal joins | 30 Nov – 5 Dec | Opus 5.5, Sonnet 5.5 | Ethernet design, formal and CI hardening, UART / SPI / I2C / USB families |
| 13 rtl-v2 and interop | 6–10 Dec | Opus 5.5, Sonnet 5.5 | Ethernet receive RTL, prefetch mode pfm (later removed); the 1-word prefetch stays (D018/D025), families 11 and 12, OpenOCD and USB/IP |
| 14 Gate 2 | 11–15 Dec | Opus 5.5, Sonnet 5.5 | sharded gate-level CI, tag `rtl-freeze`, ARP over TAP |
| 15 sign-off checks | 16 Dec | Opus 5.5, Sonnet 5.5 | netlist equivalence, SDF simulation, activity power |
| 16 trial and final review | 16–20 Dec | Opus 5.5, Sonnet 5.5 | flexibility trial, biphase-mark protocols, review fixes |

Subagents: Haiku 5.5 ran tests and fetched web pages; reviewers used the calling model.

### Stages 0 to 9 (14 to 20 Nov)

Token figures come from the team lead's local Claude Code session logs, which are not in the repository: they are self-reported and cannot be re-derived from it. They are approximate (section 3). "Out" = output tokens including thinking; "read" = cache-read input tokens. Prompts: the phase section of [docs/ai/PROMPT-LIST/prompts.md](ai/PROMPT-LIST/prompts.md), compiled from the planning chat, with model, effort and mode per prompt.

| Stage | Model, effort, mode | Prompt (short form) | Tokens | Outcome | My decisions |
|---|---|---|---|---|---|
| 0 kit + plan | Claude in a claude.ai chat | - | not recorded (claude.ai chat, no usage export) | CLAUDE.md, agents, commands, scripts (commit 2085b89) | phase plan, constraints, rules |
| 1 distill + setup | Opus 5.5, high, acceptEdits | `/phase1-distill`, then my answers to REQUIREMENTS §9 ([prompts](ai/PROMPT-LIST/prompts.md#phase-1-requirements), [procedure](../.claude/commands/phase1-distill.md)) | out 63k, read 2.3M | REQUIREMENTS.md; 5 commits | D001–D008: host pins, bandwidth, memory, UART MUST, pull-ups, not-designed-in demos, 50 MHz, RP2350 as partner |
| 2a architecture | Fable 5.2, max | `/phase2a-arch` ([prompts](ai/PROMPT-LIST/prompts.md#phase-2a-architecture), [procedure](../.claude/commands/phase2a-arch.md)) | out 169k, read 3.8M | 3 candidates scored, Cleo recommended; 3 commits | chose Cleo with changes: TDM fetch, latched events, shift-assist and solo-mode evaluations (D017–D021) |
| 2b spec | Fable 5.2, max, acceptEdits | `/phase2b-isa B`, resume prompts ([prompts](ai/PROMPT-LIST/prompts.md#phase-2b-full-spec-and-isa), [procedure](../.claude/commands/phase2b-isa.md)) | out 833k, read 19.9M | ARCH, ISA + isa.yaml, PINS, HOSTIF, 9 paper programs, VERIF_PLAN; 13 commits | UART timing criteria (D040) |
| 3 spec review | Fable 5.2, max, acceptEdits | phase 3 procedure + 5 specific checks ([prompts](ai/PROMPT-LIST/prompts.md#phase-3-adversarial-spec-review), [procedure](../.claude/commands/phase3-review.md)) | out 470k, read 9.6M | REVIEW.md, hand execution, area recheck; 12 commits | ISA trim (D048), I2C hold (D049, D050), area limit and contingency order (D051) |
| 4 ISS + assembler | Opus 5.5, high, auto | phase 4 + "test first" cases ([prompts](ai/PROMPT-LIST/prompts.md#phase-4-assembler-and-golden-iss), [procedure](../.claude/commands/phase4-iss.md)) | out 529k, read 74.5M | gen_isa, assembler with static bound, cycle-accurate ISS, independent models; 51 commits | bound fix (D054), stale-edge fix not a spacing rule (D055), state measured I2C rate (D056), UART options (D057) |
| 5 skeleton + GDS | Opus 5.5, high, auto | `/phase5-skeleton` + info.yaml notes ([prompts](ai/PROMPT-LIST/prompts.md#phase-5-walking-skeleton-through-the-tt-gds-flow), [procedure](../.claude/commands/phase5-skeleton.md)) | out 167k, read 41.1M | GDS runs 1–4; SRAM failed LVS, flop build green; 11 commits | run 3 is the last macro attempt → flops (D062); area on the core (D063); IR-drop task |
| 6 RTL blocks | Opus 5.5 / Fable 5.2, high, plan → auto | `/rtl-block <module>` per block ([prompts](ai/PROMPT-LIST/prompts.md#phase-6-rtl-blocks), [procedure](../.claude/commands/rtl-block.md)) | out 538k, read 48.2M | engine (lockstep vs ISS), arb, fifo, sig, lfsr, pins, link; 18 commits | spec corrections (D070), FIFO coding kept (D075), link cap by area (D079) |
| 6b integration, timing, review | Opus 5.5, max/high, auto | integrate top; GDS failure triage; RTL review ([prompts](ai/PROMPT-LIST/prompts.md#integration-and-timing-closure)) | out 316k, read 57.1M | full top, run 5 green, RTL_REVIEW.md, random full-chip lockstep; 18 commits | H_RDY rule (D080); +1 clk pad fix over a flow-side fix (D081); area freeze (D083); same-clock rules (D084–D086) |
| 7 protocols | Opus 5.5, high, auto | `/protocol uart`, `spi`, `i2c`, not-designed-in bring-up, CAN in steps ([prompts](ai/PROMPT-LIST/prompts.md#phase-7-protocol-bring-up), [procedure](../.claude/commands/protocol.md)) | out 1.71M, read 131.8M | UART, SPI, I2C, WS2812, Manchester, CAN in lockstep; 23 commits | reload rule (D088), timing claims stated as measured (D093–D097, D101), CVCHK (D099), sound bound (D100), 18 Nov RTL freeze, CAN "correctness first, no cuts" |
| 8a formal | Opus 5.5, max, auto | `/phase8-signoff` formal sub-steps ([prompts](ai/PROMPT-LIST/prompts.md#phase-8-formal-verification), [procedure](../.claude/commands/phase8-signoff.md)) | out 674k, read 79.4M | 11 blocks proven, 213 mutants; found the FP reset bug; 30 commits | fix option (b) for D109; formal obligations rule (D113, D115) |
| 8b timing closure | Opus 5.5, high, auto | flow tuning with run rules ([prompts](ai/PROMPT-LIST/prompts.md#phase-8-timing-and-area)) | out 62k, read 10.5M | runs 6–8; run 8 is sign-off; 8 commits | try AREA synthesis + fanout with fallback rules (D119–D121) |
| 8c GL + IR | Opus 5.5, high, auto | local GL, all 45 tests, IR estimate ([prompts](ai/PROMPT-LIST/prompts.md#phase-8-gate-level-simulation-and-ir-drop)) | out 70k, read 8.7M | GL 45/45, IR_DROP.md; 5 commits | all 45 tests at gate level (D123) |
| 8d cleanup | Opus 5.5, medium | template leftovers ([prompts](ai/PROMPT-LIST/prompts.md#cleanup-and-write-up)) | out 9k, read 0.8M | 1 commit | - |
| 9 write-up | Opus 5.5, xhigh, auto | README + docs in steps ([prompts](ai/PROMPT-LIST/prompts.md#cleanup-and-write-up), [procedure](../.claude/commands/writeup.md)) | in progress | this page and the rest of docs/ | answers to the write-up TODO list |

### Stages 10 to 16 (20 Nov to 20 Dec, from the public git history)

The history before 20 Nov was squashed into one commit, [`9fcfd0b`](https://github.com/NotCleo/JS-PE/commit/9fcfd0b), so the table above cannot be recounted from git. This one can, up to commit `37c9c72` (20 Dec, 10:33 IST; stage 15 ends at `cab1038`). Each count is a commit whose message carries `Co-Authored-By: Claude <model>`.

| Stage | Dates (IST) | Main work | Commits (merges) | Opus 5.5 | Sonnet 5.5 | No co-author line |
|---|---|---|---|---|---|---|
| 10 v1 release | 20 Nov | v1 in one commit, README edits | 7 (0) | 3 | 0 | 4 |
| 11 v2 start, one terminal | 24–29 Nov | v2 roadmap, SRAM retry, fault variants, JTAG / SWD / SWO, PS/2, MDIO, MII | 129 (3) | 128 | 0 | 1 |
| 12 second terminal joins | 30 Nov – 5 Dec | Ethernet design note, formal and CI hardening, gate level, coverage; UART, SPI, I2C and USB families, extras | 203 (0) | 51 | 152 | 0 |
| 13 rtl-v2 and interop | 6–10 Dec | Ethernet receive RTL, prefetcher (later removed), families 11 and 12, margins, CAN fix, OpenOCD and USB/IP (PR #7), tag `rtl-freeze-g1` | 176 (18) | 63 | 100 | 13 |
| 14 Gate 2 | 11–15 Dec | gate-level CI in shards, rtl-v2 merged (PR #15), tag `rtl-freeze`, ARP over TAP (PR #18) | 32 (10) | 19 | 5 | 8 |
| 15 sign-off checks, write-up | 16 Dec, to 18:33 | netlist equivalence, SDF simulation, activity power, failure list, `files/`, write-up; withdrawn: FPGA work moved to tag archive/fpga-v1 (D557) | 69 (29) | 32 | 12 | 25 |
| 16 trial, biphase-mark, final review | 16 Dec, 18:33 – 20 Dec, 10:33 | flexibility trial (5 drawn protocols, PR #64), held biphase-mark protocols (PRs #66–#68), withdrawn: FPGA work moved to tag archive/fpga-v1 (D557), CI in parallel (PR #70), D474 formal properties (PR #69), demo-board guide, review fixes | 135 (54) | 76 | 14 | 45 |
| **total** | | | **751 (114)** | **372** | **283** | **96** |

- Dates are author dates. A stage starts where the main work changes, read from commit subjects, merges, tags and PROGRESS.md.
- No commit names two models. Subagents and the planning chat do not commit.
- The 96 without a line: 91 merges (80 of them pull requests merged on GitHub), 4 README edits in GitHub's web editor on 20 Nov, and the v2 roadmap commit of 24 Nov (`7cf24e4`).
- Token counts are not in git, and section 3 does not cover these stages.

```
TZ=Asia/Kolkata git log --date=format-local:%F --format=%ad \
  --grep='Co-Authored-By: Claude Opus 5.5' 37c9c72 | sort | uniq -c     # per day; Sonnet the same
```

### My decisions

65 rows in DECISIONS.md record a decision of mine (D459 and D460, withdrawn by D557, no longer count): they say "user decision", "user request" or "approved". Three more rows use these words without being one (D273, D294, D438). Recount: `grep -iE "user decision|user request|approved" docs/DECISIONS.md | grep -vE "^\|? ?D(273|294|438) " | wc -l`; scripts/doc_lint.py recounts it and fails if README, this file or WRITEUP give another number. The requirement answers D001–D008 are not in the 65. A few rows word it differently ("user rule", "user choice") and are not counted either. Every other row was proposed by Claude and accepted when I approved the step.

## 3. Tokens: method and totals (self-reported, local logs)

`python scripts/ai_usage.py` reads `~/.claude/projects/<this repo>/*.jsonl` (32 main sessions) and `<session>/subagents/agent-*.jsonl`, keeps one record per API message id (a message split over several log lines repeats its usage), and assigns each message to a stage by its timestamp: a stage runs from the last commit of the previous stage to its own last commit (the commit list is at the top of the script). Effort comes from each assistant record, permission mode from each typed prompt ("not recorded" in older log lines). Limits: the claude.ai chat before the repo is not included; output tokens include thinking; cache reads dominate because every turn re-reads the cached context, so they are not comparable to fresh input; the write-up stage was still running when this table was made. Totals are approximate.

Snapshot 2026-11-20: it covers stages 1 to 9 only, not the work after 20 Nov (made with `python scripts/ai_usage.py`; `--sessions` adds one row per session):

<!-- ai_usage:begin -->
| Stage | Main-session models (messages) | Effort (messages) | Permission mode (prompts) | Subagents (runs) | Input | Output | Cache write | Cache read |
|---|---|---|---|---|---|---|---|---|
| 1 distill + setup | claude-opus-5-5 25 | high 21, medium 4 | not recorded 5, acceptEdits 1 | statusline-setup (claude-sonnet-5-5) 1 | 106 | 62 952 | 402 151 | 2 302 350 |
| 2a architecture candidates | claude-fable-5-2 27, claude-opus-5-5 2 | max 27, high 2 | not recorded 4 | - | 60 | 168 922 | 239 739 | 3 811 670 |
| 2b spec (ARCH, ISA, PINS, HOSTIF, VERIF) | claude-fable-5-2 75 | max 75 | acceptEdits 4, not recorded 4, auto 1 | web-fetch (claude-haiku-5-5) 1 | 166 | 832 621 | 1 104 183 | 19 857 177 |
| 3 spec review | claude-fable-5-2 39 | max 39 | acceptEdits 3, not recorded 1 | - | 88 | 469 642 | 533 077 | 9 593 402 |
| 4 ISS, assembler, tests | claude-opus-5-5 377, claude-fable-5-2 2 | high 377, max 2 | auto 6, not recorded 3 | test-runner (claude-haiku-5-5) 2 | 801 | 528 589 | 954 620 | 74 528 562 |
| 5 walking skeleton + GDS | claude-opus-5-5 168 | high 168 | not recorded 8, auto 4 | web-fetch (claude-haiku-5-5) 2 | 367 | 166 830 | 756 826 | 41 118 692 |
| 6 RTL blocks | claude-fable-5-2 123, claude-opus-5-5 121 | high 244 | not recorded 13, auto 5, plan 2 | test-runner (claude-haiku-5-5) 11, reviewer (claude-fable-5-2) 1 | 731 | 537 890 | 1 274 485 | 48 176 411 |
| 6b integration, timing fix, RTL review | claude-opus-5-5 206 | max 125, high 81 | auto 6, not recorded 1 | test-runner (claude-haiku-5-5) 5 | 542 | 316 060 | 841 052 | 57 116 051 |
| 7 protocol bring-up (UART..CAN) | claude-opus-5-5 568 | high 563, medium 3, max 2 | auto 19, not recorded 6 | reviewer (claude-opus-5-5) 5, test-runner (claude-haiku-5-5) 5, web-fetch (claude-haiku-5-5) 2 | 1 636 | 1 711 253 | 3 069 460 | 131 811 729 |
| 8a formal | claude-opus-5-5 277 | max 276, high 1 | auto 12, not recorded 4 | test-runner (claude-haiku-5-5) 2 | 636 | 673 911 | 983 051 | 79 368 224 |
| 8b timing closure | claude-opus-5-5 109 | high 97, medium 10, max 2 | not recorded 4, auto 4 | - | 234 | 62 096 | 502 832 | 10 469 814 |
| 8c gate level + IR drop | claude-opus-5-5 96 | high 96 | auto 3, not recorded 2 | test-runner (claude-haiku-5-5) 2 | 264 | 69 567 | 237 110 | 8 667 267 |
| 8d cleanup | claude-opus-5-5 14 | medium 13, high 1 | not recorded 2, auto 2 | test-runner (claude-haiku-5-5) 1 | 60 | 9 203 | 73 627 | 841 970 |
| 9 write-up | claude-opus-5-5 89 | xhigh 88, medium 1 | auto 2, not recorded 1 | test-runner (claude-haiku-5-5) 1 | 190 | 105 707 | 278 230 | 15 812 237 |
| **total** | | | | | 5 881 | 5 715 243 | 11 250 443 | 503 475 556 |

sessions: 32 main logs, subagent messages included in their session's stage by timestamp
<!-- ai_usage:end -->

### 21 Nov to 25 Dec, per terminal and model

Made on 2026-12-25 with [scripts/ai_tokens.py](../scripts/ai_tokens.py), which prints totals only. It starts the day after the snapshot above, so the two tables can be added up. A message is counted once, also when a resumed session repeats it in its log.

- Terminal 1 is the main one; terminal 2 ran in parallel from 7 Dec, in its own checkout.
- "Subagent" in the mode column: the log does not record a mode of its own for subagent messages.
- Not recorded, so not in any table: the claude.ai chat before the repository existed, and the part of 20 Nov after the snapshot. The logs of 14 to 20 Nov are mostly no longer on the machine, so the snapshot cannot be made again.
- Cache reads are the context read again on every turn; they are not comparable to fresh input.

<!-- ai_tokens:begin -->

| Terminal | Model | Sessions | Messages (in subagents) | Effort (messages) | Permission mode (messages) | Input | Output | Cache write | Cache read |
|---|---|---|---|---|---|---|---|---|---|
| 1 | claude-opus-5-5 | 40 | 7 775 (999) | high 7 263, xhigh 335, medium 166, max 11 | auto 6 654, subagent 999, default 45, plan 42, acceptEdits 20, not recorded 15 | 51 685 | 7 921 588 | 26 715 487 | 1 419 248 553 |
| 1 | claude-sonnet-5-5 | 13 | 2 435 (2 067) | high 2 427, medium 8 | subagent 2 067, auto 337, not recorded 31 | 5 012 | 3 749 056 | 11 911 891 | 593 489 199 |
| 1 | claude-opus-5-6 | 5 | 632 (0) | high 632 | auto 632 | 1 346 | 1 128 303 | 5 301 759 | 138 669 905 |
| 1 | claude-haiku-5-5 | 6 | 98 (98) | medium 98 | subagent 98 | 246 | 27 918 | 356 673 | 698 343 |
| 2 | claude-sonnet-5-5 | 9 | 1 772 (493) | high 1 772 | auto 1 279, subagent 493 | 3 788 | 2 181 976 | 8 212 662 | 303 992 120 |
| 2 | claude-opus-5-5 | 6 | 771 (15) | high 771 | auto 756, subagent 15 | 1 667 | 763 021 | 4 374 402 | 135 747 239 |
| 2 | claude-opus-5-6 | 2 | 214 (0) | high 214 | auto 214 | 454 | 324 678 | 1 970 998 | 44 002 627 |
| 2 | claude-haiku-5-5 | 1 | 10 (10) | medium 10 | subagent 10 | 24 | 11 552 | 114 093 | 141 562 |
| **both** | all | 74 | 13 707 (3 682) | | | 64 222 | 16 108 092 | 58 957 965 | 2 635 989 548 |

Excludes one day (26 Nov) of background reading in a separate folder, not project work. Logs before 21 Nov are partly gone (30-day retention); 14-20 Nov comes from an earlier snapshot.

First and last day in the logs: terminal 1 2026-11-24 to 2026-12-25, 30 days with work, 57 sessions; terminal 2 2026-12-07 to 2026-12-25, 15 days with work, 17 sessions.

<!-- ai_tokens:end -->

## 4. What I did myself

| Area | What | Source |
|---|---|---|
| Requirements | wrote the answers that fixed scope, pins, bandwidth, memory, clocks and demos | D001–D008, prompts stage 1 |
| Architecture | chose Cleo and changed it (time-division fetch, latched events, solo map) | D017–D021 |
| Rules of the process | phase plan, CLAUDE.md rules, area freeze, run rules for the GDS flow, macro last-attempt rule | CLAUDE.md, D062, D083, D119–D121 |
| Judgement calls | every "stop and ask" during the build: 65 DECISIONS rows (section 2) | DECISIONS.md |
| Pushes and CI | pushed every batch and watched the GitHub Actions runs | prompts (`git push`) |
| Images | the pictures: [floorplan](images/floorplan.jpeg), [10BASE-T](../diagrams/03_protocols/ethernet_10baset.light.svg), [labelled layout](../diagrams/layout/layout_map.png), [architecture](../diagrams/01_concepts/architecture.light.svg) | The floorplan is my capture of the Tiny Tapeout GDS viewer showing the published layout (the GDS of run 49389605957); Claude trimmed the border and saved it as JPEG with ImageMagick (2026-12-20, D545; it replaces a labelled render made by Claude). The team lead's first Ethernet concept drawing (an RMII MAC + external PHY, wrong for Cleo) was replaced by a figure Claude drew on 2026-12-15, and that one by the 10BASE-T diagram from diagrams/gen/ethernet.py (D560). The labelled layout is drawn by scripts/layout_map.py from the placed DEF, the architecture diagram by diagrams/gen/arch.py; Claude wrote these scripts (D559). The margin plots are output of `make margin`. |

Split: Claude wrote all RTL, Python, tests, formal properties, programs and documents; I set the requirements and constraints, made the architecture choice and the 65 decisions logged as mine in DECISIONS.md (counting rule in section 2), ran the pushes and CI, and reviewed results through the summaries and the reviewer subagent. I did not hand-review every RTL line.

## 5. What we changed beyond the AI's first version

Taken from [DECISIONS](DECISIONS.md) and [section 6](#6-where-the-models-failed) (moved here from the README):

| Change | What came first | Decision |
|---|---|---|
| strict time-division memory access | fixed priority E0 > E1 > E2 > E3 (D010) | D017, D018 |
| ISA trimmed: `stgl`, `sbc`, `swap`, `not`, `wcfg SIG` removed | the full Phase 2b ISA | D048 |
| SRAM macro retried, fixed and shipped | the macro given up for a 128-word flip-flop memory (F01) | D128, D131 |
| pads load the registered pin state (+1 clk) | a flow-side fix of the failing path | D081 |
| arming bound made sound: prefetch credited only with `.assume` | a bound that credited prefetch implicitly (F05) | D100 |
| gate-level sign-off runs every test | 26 of 45 tests skipped while 45/45 was reported (F10) | D123 |
| prefetcher time-boxed, then removed | a prefetcher that broke the 50 MHz rating (F02) | D431, D438 |
| CAN resynchronisation fix required to have a test | the finding treated as a nit (F13) | D521, D524 |

## 6. Where the models failed

The 25 most significant failures of the LLM sessions that built Cleo, 2026-11-14 to 2026-12-16. It is a selection, not a full list.

**Sources.** Local Claude Code session logs of the two build terminals (A6, A237), [DECISIONS.md](DECISIONS.md), git history, pull requests and CI run history, plus seven failures of the planning chat (terminal "planner") reported by the team lead. Candidates came from scripts (user corrections, admissions, reverts, repeated red runs, banned commands, very long turns) and were then checked one by one.

**How to read.** One row has one category, the closest one. "Caught by" is who or what exposed the failure: human, CI, review (a review pass or audit) or self (the model's own later work). "Log" means the evidence is a session log that is not in the repository; the planner rows have no repository evidence unless one is named. Git history before 11-20 was squashed, so commits from those days are not cited. Dates are 2026.

### Failures

| ID | Date | Terminal | Model | Category | What happened | Evidence | Impact | Caught by | Lesson |
|---|---|---|---|---|---|---|---|---|---|
| F01 | 11-16 | A6 | Opus | area/timing | SRAM macro LVS failure blamed on supply pin names; macro dropped for a flop memory. The pins had never been connected | D062, corrected by D128; run [43845628155](https://github.com/NotCleo/JS-PE/actions/runs/43845628155) | 9 days on 128 words at 57.7 % area (D083); CAN filled 126 of 128 words | human (asked for a retry) | Prove a root cause on the database before giving up a macro |
| F02 | 12-07 | A6 | Opus | area/timing | Prefetcher planned at about 6k µm², built at about 10.7k µm², and failed slow setup on the default 50 MHz path (−1.215 ns) | D438; commit ab5abb0; GDS run [48153335233](https://github.com/NotCleo/JS-PE/actions/runs/48153335233) | 20 commits reverted; six GDS runs in a row red on rtl-v2 | CI | Check an optional feature's effect on the default path before building it out |
| F03 | 12-11 | A6 | Opus | late | Gate-level CI kept every test in one job; the run was cancelled after 7 h 19 min and sharding came only after another 7 h rerun | D446; PR #12; run [48616493672](https://github.com/NotCleo/JS-PE/actions/runs/48616493672) | Over 14 h of runner time; Gate 2 merged 15 Dec, after its 13 Dec target | CI | Compare test time with job limits before adding tests |
| F04 | 12-05 | A6 | Opus | area/timing | The green sign-off run had 15 slew and 2 cap violations; the flow's slew checker ran on no corner. Fixes were tried late | D369, D436; [sdc_review.md](spec/sdc_review.md); run [46595517421](https://github.com/NotCleo/JS-PE/actions/runs/46595517421) | Rated clock cut to 48 MHz for a day; extra flow runs | review | A green flow is not sign-off; read the violation counts |
| F05 | 11-16 | A6 | Opus | repeated | The assembler's static timing bound, the basis of the timing guarantee, was unsound three times. The D294 finding itself listed wrong slot maps | D294 (corrected 12-03), D297; log for the 11-16 and 11-18 cases | Guarantee wrong for some slot maps until 12-04 | self (tests) | Test a worst-case bound against exhaustive measurement from the start |
| F06 | 11-19 | A6 | Opus | slow | Tried to design whole programs in one reply: four CAN replies hit the 128 000-token output limit. It happened again on USB after a rule forbade it | Rule in [CLAUDE.md](../CLAUDE.md) workflow rules; log | About 1.5 h (CAN) and 24 min (USB) with no file written | human | Write a design note to disk first, then one piece per step |
| F07 | 11-25 | A6 | Opus | rule broken | Self-matching wait loops (one hung 1 h 25 min) continued after the rule banning them; blocked attempts continued after a hook was added | Commits d98c82e (rule), e25a450 (hook); log | Hung waits; a hook had to enforce the rule | human | Enforce a rule by tooling once it is broken twice |
| F08 | 11-14 | A6 | Opus | late | The docs CI workflow was red in 41 runs in a row from the first commit, while work went on | Runs [43566330232](https://github.com/NotCleo/JS-PE/actions/runs/43566330232) to [44528280411](https://github.com/NotCleo/JS-PE/actions/runs/44528280411); first green run [44563418209](https://github.com/NotCleo/JS-PE/actions/runs/44563418209) | 5 days without a docs check | self | Fix or disable a red workflow at once |
| F09 | 12-09 | A237 | Sonnet | repeated | A new full-test workflow piped test output and lost the failing exit status, the same bug fixed in the Makefile four days earlier | Commits 7670d04 (Makefile), edf202f (workflow) | Full run could be green with failing tests for about 3 h | self | Set pipefail wherever test output is piped; plant a failing test |
| F10 | 11-20 | A6 | Opus | false claim | The result summary printed PASS for skip-only runs; a gate-level 45/45 was reported where CI showed 19 pass, 26 skipped | [LOG_INDEX.md](LOG_INDEX.md), "No source"; log | Gate-level coverage overstated; counts had to be rechecked | human | Report pass, fail and skip separately, from CI only |
| F11 | 11-27 | A6 | Opus | docs | Docs listed UART RTS/CTS and SK6812 as working: RTS/CTS was not in the programs, SK6812 timing was out of window. Later 8 stale and several unsourced verification claims were found | Commits a29facb, 4f6eb1c, 2f159e9 | Public claims wrong for days; two audit passes | review | Every claim names the test or run that proves it |
| F12 | 12-10 | A6 | Opus | false claim | An equivalence "tie check" reported 10 of 11 proven; it compared a constant with itself and proved nothing | D440, D447; PR #15 | False proof claim for 5 days | review | Make a new check fail on purpose before trusting it |
| F13 | 12-08 | A237 | Sonnet | missed bug | A CAN resynchronisation fix made the receiver ignore later edges; the finding was treated as a nit until the team lead required a test | D521, D524; commit 54f7ddf | Slow arbitration winner lost after a fast loser | human | No finding is a nit until a test says so |
| F14 | 11-27 | A6 | Opus | missed bug | The SWD target was marked done without the debugger's overrun mode; a real debugger lost the session on WAIT | D527; commit 709f8c3; PR #7 | Two weeks as done while unusable after a WAIT | CI (OpenOCD interop) | Test against a real partner tool, not only an own model |
| F15 | 11-18 | A6 | Opus | missed bug | A full RTL review missed that RUN after reset without EXEC ran word 0 twice | D109; [RTL_REVIEW.md](history/RTL_REVIEW.md) | A day undetected; RTL change after the freeze tag | self (formal) | Prove reset state formally; review alone misses it |
| F16 | 11-30 | A6 | Opus | rule broken | A public spec cited private input paths, against a standing rule | Run [46502173117](https://github.com/NotCleo/JS-PE/actions/runs/46502173117); commit 2c44444 | Red CI; a repo-wide cleanup | CI | Lint for private paths on every push |
| F17 | 11-25 | A6 | Opus | instruction | A requested CAN plus UART concurrency test was left out of the delivered task | Commit e1e4ff5; log | One more round trip | human | Check each requested item before reporting done |
| F18 | 12-02 | A6 | Opus | missed bug | Two block tests had been failing unnoticed because CI did not run block tests | D284, D285; commit ad406e3 | Stale tests for an unknown time | self (coverage run) | If CI does not run a test, treat it as broken |
| P01 | n/r | planner | Opus (claude.ai) | false claim | Read a 29-day-old session row as "A6 rate limited" and told the team lead to wait until 1:50 AM; there was no limit | team lead's report | Idle wait | human | Check the date of a status line before acting on it |
| P02 | n/r | planner | Opus (claude.ai) | false claim | Told the team lead to use `/restart` after the CLI had removed it | team lead's report | Wasted step | human | Verify a command exists in the current version |
| P03 | n/r | planner | Opus (claude.ai) | false claim | Told the team lead to run `/ultrareview` on a PR without checking that a GitHub account was connected | team lead's report | Failed twice | human | Check preconditions before giving a command |
| P04 | 12-08 | planner | Opus (claude.ai) | area/timing | Approved the aggressive prefetcher plan; it broke the default 50 MHz rating and was removed | D438 | About 2 days of work by the git log (see F02) | CI | Require the default path to stay intact as the first gate |
| P05 | 12-16 | planner | Opus (claude.ai) | false claim | Gave a merge prompt that was already stale ("merge #21 once swtest is green") after both PRs were merged | PR #21; team lead's report | A wasted prompt | human | Read PR state before writing a merge instruction |
| P06 | 12-09 | planner | Opus (claude.ai) | rule broken | Did not catch that `gl-fetch` downloaded a whole artifact until a terminal used it | [gl_netlist.py](../scripts/gl_netlist.py) replaced it; D122; team lead's report | No-full-download rule broken; logs show the target run on 4 days from 11-20 | human | Check what a helper downloads when it is written |
| P07 | 12-10 | planner | Opus (claude.ai) | missed bug | Proposed tag name `rtl-freeze-v1` while the terminal created `rtl-freeze-g1`; the mismatch went unnoticed | D444 | Inconsistent tag naming | human | Fix names in one place and quote them from there |

### Summary

n/r = not recorded.

| Category | Opus (terminals) | Sonnet (terminals) | Opus (claude.ai, planner) | All |
|---|---|---|---|---|
| false claim | 2 | 0 | 4 | 6 |
| missed bug | 3 | 1 | 1 | 5 |
| area/timing | 3 | 0 | 1 | 4 |
| rule broken | 2 | 0 | 1 | 3 |
| late | 2 | 0 | 0 | 2 |
| repeated | 1 | 1 | 0 | 2 |
| docs | 1 | 0 | 0 | 1 |
| instruction | 1 | 0 | 0 | 1 |
| slow | 1 | 0 | 0 | 1 |
| **All** | 16 | 2 | 7 | 25 |

Sonnet ran far fewer sessions than Opus, so these counts do not compare the two models' error rates.

### Five most costly

Ranked by lost time and risk to the submission; this ranking is a judgement.

1. **F01**, SRAM misdiagnosis: the longest detour, 9 days on a quarter of the memory.
2. **F02 / P04**, prefetcher: days of RTL, formal and GDS work removed, and the 50 MHz rating at risk.
3. **F03**, unsharded gate-level CI: over 14 h of runs in the week of the merge gate.
4. **F05**, unsound timing bound: the chip's main guarantee was wrong three times.
5. **F04**, slew violations in a green run: sign-off quality and the rated clock were at risk.

## 7. Prompting guide

Working rules for Claude Code on a long hardware project, taken from building this chip. How the work was run and what it cost: [AI_USAGE](AI_USAGE.md).

### Rules

| Do | Don't | Instead | Why (one line) | Example from this project |
|---|---|---|---|---|
| Keep rules and handoff in files | Repeat rules and history in each prompt | Standing rules in CLAUDE.md, machine-local ones in a gitignored CLAUDE.local.md, a run file per campaign, a dated plan, PROGRESS.md as handoff | Files survive `/clear`, usage limits and model switches | A multi-family protocol run was started and resumed with a short prompt pointing at its run file |
| Point to file paths; paste logs as text | Attach whole files or screenshots | "Read PROGRESS.md and `src/jspe_seq.v`", plus the few failing log lines | Claude reads only the ranges it needs; text is greppable and exact | CLAUDE.md: targeted reads, never paste full sim logs, never open waveform files |
| Set an output budget | Let replies restate plans and files | End with "Reply ≤N lines" and name what the lines must hold | Output costs tokens and buries the result | "Reply ≤10 lines with the measured bit rate and word count" |
| Split work by model | Use one model for everything | Opus (or stronger): planning, design notes, subtle RTL, formal, timing, reviews. Sonnet: pattern-based programs, cleanup, CI, flow sweeps. Smallest: running tests | Judgement is worth paying for; repetition is not | Architecture and spec on Fable, implementation and formal on Opus, `test-runner` on Haiku |
| Match effort to the output | Run long writing jobs at max effort | xhigh for design notes only; high for implementation; medium for cleanup; avoid max when the output is long | Thinking counts against the same output cap as the files | The spec stages at max had the highest output per message ([AI_USAGE](AI_USAGE.md) section 3) |
| Summarise large specs once into markdown | Re-feed the source documents each session | Distil batch by batch with parallel agents, check the summaries, then feed only those | One expensive read, many cheap ones | `/phase1-distill` produced REQUIREMENTS.md; later phases worked from `docs/spec/` |
| Keep specs in markdown (plus YAML for tables) | Work from PDFs | Convert once; cite section numbers | Markdown can be grepped, diffed, reviewed and generated from | `isa.yaml` generates the RTL header and the formal decoder predicate (D110) |
| Put a timeout on every long command | Wait with `pgrep -f` or `until grep` loops | `timeout 1800 make test` in the foreground, or `wait $pid` / `tail --pid` | A pattern wait can match its own shell and never end | One wait matched itself for 1 h 25 min; a [hook](../.claude/hooks/no_pgrep_wait.sh) now blocks the pattern |
| Run agents in the foreground and bound every wait | Leave a background agent unwatched | One agent at a time on shared files; on failure check `git status` before starting another | A dead agent leaves half-written files and no report | The first Ethernet agent died on a usage limit; its work had to be stashed and re-reviewed |
| Commit per item | Commit once at the end of a run | "Write files to disk and commit after each program" | An interruption then loses one item, not a family | Rule of the protocol run after the lost agent; CLAUDE.md commits after every subtask |
| `/clear` between tasks, one task per session | Chain unrelated tasks in one long session | Finish, commit, update PROGRESS.md, `/clear`, start from files | Every turn re-reads the context; stale context misleads | `/checkpoint` and `/resume` in [.claude/commands](../.claude/commands) |
| Give a reading budget with named templates | Say "follow the existing style" | "Use `<program>.s` and `test_<program>.py` as templates; read nothing else unless needed" | Open exploration in a subagent can spend the budget before any file is written | Subagent prompts name their template files; "Do not search old session transcripts" |
| Gate with numeric pass criteria | Ask to "improve timing" | State the limit, the number of attempts and the fallback before the run | The result decides itself; no argument afterwards | Slow setup ≥ +1.5 ns and fast hold ≥ +0.08 ns, else main keeps its config (D280) |
| Fix the cause of a failing check | Loosen a check to pass | Say "never touch margins or assertions to get green"; log any exception as a user decision | A relaxed check hides the next real bug | Clock and hold margins were off limits in the flow runs (D119); relaxing NO COVER was rejected (D275) |
| Build safety nets | Trust a green summary alone | Equivalence check, CI, and a planted failure that must turn the step red for the stated reason | A check that cannot fail proves nothing | `make equiv` (D248); CI requires the planted assert to report `a_tick FAIL` (D256, D275) |
| Chain `tests && push` | Push as a separate step without reading the result | `timeout 1800 make test && git push`; make sure the test command's exit status survives any pipe | A failing run then cannot be pushed by habit | `make swtest` pipes into `tail`, so it exits 0 on failures: CI calls pytest directly (D256) |
| Start the heaviest work at the start of a usage window | Launch a long agent run near the limit | Heavy design and sweeps first; commits, docs and cleanup late | A limit mid-task costs a restart and a re-read | Block and protocol work was cut off by usage limits; a resume prompt began with `git status` and commit |

### Prompt shape

| Part | Content |
|---|---|
| Goal | one sentence, or a phase command plus scope |
| Inputs | file paths, run IDs, pasted failing lines |
| Limits | what must not change (for example `src/`), area or time budget, number of attempts |
| Done = | numeric criteria and the tests that must pass |
| Stop rule | what to do when it cannot be done: record the measured reason, stop, ask |
| Output | "Reply ≤N lines with ..." |

### Lessons learned

| # | Incident | Cost | Rule now |
|---|---|---|---|
| 1 | One prompt asked for the whole CAN program and its tests; the answer exceeded the 128k output-token cap ([prompt 48](ai/PROMPT-LIST/prompts.md)) | nothing written | Design note to a file first, then ≤ 1 file or feature per response (CLAUDE.md) |
| 2 | The test agent waited with `pgrep -f` on the command text, which matched itself | hung 1 h 25 min | Foreground with timeout; a PreToolUse hook blocks self-matching waits |
| 3 | The family 3 background agent ran about 30 minutes without a commit and died on a usage limit | unfinished files stashed, reviewed and committed in a later session | Commit per program; bounded runs; check the tree after any failed agent |
| 4 | The CI step with a planted false assert was red even without the plant, and 17 asserts had no cover (D275) | the safety net proved nothing | The step requires the planted assert's own failure; every assert needs a cover |
| 5 | Block tests were not in CI: 8 `jspe_lfsr` and 4 `jspe_link` tests had broken unnoticed (D284) | stale "all pass" assumption | Block tests run in CI (D285) |
| 6 | In a shell without the repo's Python setup, `make swtest` died on an import error while the `tail` pipe returned exit 0 | a run that tested nothing could look fine | Plugin autoload off (D207); `make` refuses to run without `.venv` (D285); read the summary, not only the exit status |
| 7 | A +2.87 ns timing fix estimated from local STA; the GDS run failed at −0.133 ns slow setup (D278, D279) | full GDS runs spent | Estimates are not results: gate on the signoff run, keep the known-good config |
| 8 | A hand-kept mutant count was wrong (46/49 reported, 47/49 real; PROGRESS.md) | wrong number in the record | `make mutate` replays every mutant and writes the count itself (D113) |
