# AI usage

How Claude was used to build this chip, what it cost in tokens, and what I decided or checked myself. Raw material: the session logs of Claude Code on my machine (summarised by [scripts/ai_usage.py](https://github.com/NotCleo/JS-PE/blob/main/scripts/ai_usage.py)), the prompt list by phase ([docs/ai/PROMPT-LIST/prompts.md](https://github.com/NotCleo/JS-PE/blob/main/docs/ai/PROMPT-LIST/prompts.md)), the phase procedures ([.claude/commands/](https://github.com/NotCleo/JS-PE/tree/main/.claude/commands)), the subagent definitions ([.claude/agents/](https://github.com/NotCleo/JS-PE/tree/main/.claude/agents)), [CLAUDE.md](https://github.com/NotCleo/JS-PE/blob/main/CLAUDE.md) and [docs/DECISIONS.md](https://github.com/NotCleo/JS-PE/blob/main/docs/DECISIONS.md).

Working rules distilled from this (do / don't table and lessons learned): [docs/ai/PROMPTING_GUIDE.md](https://github.com/NotCleo/JS-PE/blob/main/docs/ai/PROMPTING_GUIDE.md).

## 1. Method

| Element | What it is |
|---|---|
| Before the repo | The Claude Code kit (CLAUDE.md, agents, phase commands, scripts) and the overall phase plan were drafted with Claude in a claude.ai chat before the repo existed. No logs of that chat are in the repo; its token use is not recorded (claude.ai chat, no usage export) and not counted below. |
| Phases as commands | Each phase is a slash command whose procedure lives in `.claude/commands/<phase>.md` (`/phase1-distill` … `/phase8-signoff`, `/rtl-block`, `/protocol`, `/writeup`, `/resume`, `/checkpoint`). My prompt for a stage is usually the command plus a few lines of scope or decisions. |
| Files as memory | Sessions were short and restarted often (usage limits, `/clear`). State lived in files, not in the conversation: [PROGRESS.md](https://github.com/NotCleo/JS-PE/blob/main/PROGRESS.md) (handoff + area ledger), DECISIONS.md (one line per choice, 391 on 2026-12-16), the spec in [docs/spec/](https://github.com/NotCleo/JS-PE/tree/main/docs/spec), and a commit after every subtask (751 commits from 20 Nov to 20 Dec, section 2). |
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

Token figures come from the author's local Claude Code session logs, which are not in the repository: they are self-reported and cannot be re-derived from it. They are approximate (section 3). "Out" = output tokens including thinking; "read" = cache-read input tokens. Prompts: the phase section of [docs/ai/PROMPT-LIST/prompts.md](https://github.com/NotCleo/JS-PE/blob/main/docs/ai/PROMPT-LIST/prompts.md), compiled from the planning chat, with model, effort and mode per prompt.

| Stage | Model, effort, mode | Prompt (short form) | Tokens | Outcome | My decisions |
|---|---|---|---|---|---|
| 0 kit + plan | Claude in a claude.ai chat | — | not recorded (claude.ai chat, no usage export) | CLAUDE.md, agents, commands, scripts (commit 2085b89) | phase plan, constraints, rules |
| 1 distill + setup | Opus 5.5, high, acceptEdits | `/phase1-distill`, then my answers to REQUIREMENTS §9 ([prompts](https://github.com/NotCleo/JS-PE/blob/main/docs/ai/PROMPT-LIST/prompts.md#phase-1-requirements), [procedure](https://github.com/NotCleo/JS-PE/blob/main/.claude/commands/phase1-distill.md)) | out 63k, read 2.3M | REQUIREMENTS.md; 5 commits | D001–D008: host pins, bandwidth, memory, UART MUST, pull-ups, not-designed-in demos, 50 MHz, RP2350 as partner |
| 2a architecture | Fable 5.2, max | `/phase2a-arch` ([prompts](https://github.com/NotCleo/JS-PE/blob/main/docs/ai/PROMPT-LIST/prompts.md#phase-2a-architecture), [procedure](https://github.com/NotCleo/JS-PE/blob/main/.claude/commands/phase2a-arch.md)) | out 169k, read 3.8M | 3 candidates scored, Cleo recommended; 3 commits | chose Cleo with changes: TDM fetch, latched events, shift-assist and solo-mode evaluations (D017–D021) |
| 2b spec | Fable 5.2, max, acceptEdits | `/phase2b-isa B`, resume prompts ([prompts](https://github.com/NotCleo/JS-PE/blob/main/docs/ai/PROMPT-LIST/prompts.md#phase-2b-full-spec-and-isa), [procedure](https://github.com/NotCleo/JS-PE/blob/main/.claude/commands/phase2b-isa.md)) | out 833k, read 19.9M | ARCH, ISA + isa.yaml, PINS, HOSTIF, 9 paper programs, VERIF_PLAN; 13 commits | UART timing criteria (D040) |
| 3 spec review | Fable 5.2, max, acceptEdits | phase 3 procedure + 5 specific checks ([prompts](https://github.com/NotCleo/JS-PE/blob/main/docs/ai/PROMPT-LIST/prompts.md#phase-3-adversarial-spec-review), [procedure](https://github.com/NotCleo/JS-PE/blob/main/.claude/commands/phase3-review.md)) | out 470k, read 9.6M | REVIEW.md, hand execution, area recheck; 12 commits | ISA trim (D048), I2C hold (D049, D050), area limit and contingency order (D051) |
| 4 ISS + assembler | Opus 5.5, high, auto | phase 4 + "test first" cases ([prompts](https://github.com/NotCleo/JS-PE/blob/main/docs/ai/PROMPT-LIST/prompts.md#phase-4-assembler-and-golden-iss), [procedure](https://github.com/NotCleo/JS-PE/blob/main/.claude/commands/phase4-iss.md)) | out 529k, read 74.5M | gen_isa, assembler with static bound, cycle-accurate ISS, independent models; 51 commits | bound fix (D054), stale-edge fix not a spacing rule (D055), state measured I2C rate (D056), UART options (D057) |
| 5 skeleton + GDS | Opus 5.5, high, auto | `/phase5-skeleton` + info.yaml notes ([prompts](https://github.com/NotCleo/JS-PE/blob/main/docs/ai/PROMPT-LIST/prompts.md#phase-5-walking-skeleton-through-the-tt-gds-flow), [procedure](https://github.com/NotCleo/JS-PE/blob/main/.claude/commands/phase5-skeleton.md)) | out 167k, read 41.1M | GDS runs 1–4; SRAM failed LVS, flop build green; 11 commits | run 3 is the last macro attempt → flops (D062); area on the core (D063); IR-drop task |
| 6 RTL blocks | Opus 5.5 / Fable 5.2, high, plan → auto | `/rtl-block <module>` per block ([prompts](https://github.com/NotCleo/JS-PE/blob/main/docs/ai/PROMPT-LIST/prompts.md#phase-6-rtl-blocks), [procedure](https://github.com/NotCleo/JS-PE/blob/main/.claude/commands/rtl-block.md)) | out 538k, read 48.2M | engine (lockstep vs ISS), arb, fifo, sig, lfsr, pins, link; 18 commits | spec corrections (D070), FIFO coding kept (D075), link cap by area (D079) |
| 6b integration, timing, review | Opus 5.5, max/high, auto | integrate top; GDS failure triage; RTL review ([prompts](https://github.com/NotCleo/JS-PE/blob/main/docs/ai/PROMPT-LIST/prompts.md#integration-and-timing-closure)) | out 316k, read 57.1M | full top, run 5 green, RTL_REVIEW.md, random full-chip lockstep; 18 commits | H_RDY rule (D080); +1 clk pad fix over a flow-side fix (D081); area freeze (D083); same-clock rules (D084–D086) |
| 7 protocols | Opus 5.5, high, auto | `/protocol uart`, `spi`, `i2c`, not-designed-in bring-up, CAN in steps ([prompts](https://github.com/NotCleo/JS-PE/blob/main/docs/ai/PROMPT-LIST/prompts.md#phase-7-protocol-bring-up), [procedure](https://github.com/NotCleo/JS-PE/blob/main/.claude/commands/protocol.md)) | out 1.71M, read 131.8M | UART, SPI, I2C, WS2812, Manchester, CAN in lockstep; 23 commits | reload rule (D088), timing claims stated as measured (D093–D097, D101), CVCHK (D099), sound bound (D100), 18 Nov RTL freeze, CAN "correctness first, no cuts" |
| 8a formal | Opus 5.5, max, auto | `/phase8-signoff` formal sub-steps ([prompts](https://github.com/NotCleo/JS-PE/blob/main/docs/ai/PROMPT-LIST/prompts.md#phase-8-formal-verification), [procedure](https://github.com/NotCleo/JS-PE/blob/main/.claude/commands/phase8-signoff.md)) | out 674k, read 79.4M | 11 blocks proven, 213 mutants; found the FP reset bug; 30 commits | fix option (b) for D109; formal obligations rule (D113, D115) |
| 8b timing closure | Opus 5.5, high, auto | flow tuning with run rules ([prompts](https://github.com/NotCleo/JS-PE/blob/main/docs/ai/PROMPT-LIST/prompts.md#phase-8-timing-and-area)) | out 62k, read 10.5M | runs 6–8; run 8 is sign-off; 8 commits | try AREA synthesis + fanout with fallback rules (D119–D121) |
| 8c GL + IR | Opus 5.5, high, auto | local GL, all 45 tests, IR estimate ([prompts](https://github.com/NotCleo/JS-PE/blob/main/docs/ai/PROMPT-LIST/prompts.md#phase-8-gate-level-simulation-and-ir-drop)) | out 70k, read 8.7M | GL 45/45, IR_DROP.md; 5 commits | all 45 tests at gate level (D123) |
| 8d cleanup | Opus 5.5, medium | template leftovers ([prompts](https://github.com/NotCleo/JS-PE/blob/main/docs/ai/PROMPT-LIST/prompts.md#cleanup-and-write-up)) | out 9k, read 0.8M | 1 commit | — |
| 9 write-up | Opus 5.5, xhigh, auto | README + docs in steps ([prompts](https://github.com/NotCleo/JS-PE/blob/main/docs/ai/PROMPT-LIST/prompts.md#cleanup-and-write-up), [procedure](https://github.com/NotCleo/JS-PE/blob/main/.claude/commands/writeup.md)) | in progress | this page and the rest of docs/ | answers to the write-up TODO list |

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

65 rows in DECISIONS.md record a decision of mine (D459 and D460, withdrawn by D557, no longer count): they say "user decision", "user request" or "approved". Three more rows use these words without being one (D273, D294, D438). Recount: `grep -iE "user decision|user request|approved" docs/DECISIONS.md | grep -vE "^\|? ?D(273|294|438) " | wc -l`; scripts/doc_lint.py recounts it and fails if README, this file, WRITEUP, docs/slides/facts.md or the slides give another number. The requirement answers D001–D008 are not in the 65. A few rows word it differently ("user rule", "user choice") and are not counted either. Every other row was proposed by Claude and accepted when I approved the step.

## 3. Tokens: method and totals (self-reported, local logs)

`python scripts/ai_usage.py` reads `~/.claude/projects/<this repo>/*.jsonl` (32 main sessions) and `<session>/subagents/agent-*.jsonl`, keeps one record per API message id (a message split over several log lines repeats its usage), and assigns each message to a stage by its timestamp: a stage runs from the last commit of the previous stage to its own last commit (the commit list is at the top of the script). Effort comes from each assistant record, permission mode from each typed prompt ("not recorded" in older log lines). Limits: the claude.ai chat before the repo is not included; output tokens include thinking; cache reads dominate because every turn re-reads the cached context, so they are not comparable to fresh input; the write-up stage was still running when this table was made. Totals are approximate.

Snapshot 2026-11-20: it covers stages 1 to 9 only, not the work after 20 Nov (made with `python scripts/ai_usage.py`; `--sessions` adds one row per session):

<!-- ai_usage:begin -->
| Stage | Main-session models (messages) | Effort (messages) | Permission mode (prompts) | Subagents (runs) | Input | Output | Cache write | Cache read |
|---|---|---|---|---|---|---|---|---|
| 1 distill + setup | claude-opus-5-5 25 | high 21, medium 4 | not recorded 5, acceptEdits 1 | statusline-setup (claude-sonnet-5-5) 1 | 106 | 62 952 | 402 151 | 2 302 350 |
| 2a architecture candidates | claude-fable-5-2 27, claude-opus-5-5 2 | max 27, high 2 | not recorded 4 | — | 60 | 168 922 | 239 739 | 3 811 670 |
| 2b spec (ARCH, ISA, PINS, HOSTIF, VERIF) | claude-fable-5-2 75 | max 75 | acceptEdits 4, not recorded 4, auto 1 | web-fetch (claude-haiku-5-5) 1 | 166 | 832 621 | 1 104 183 | 19 857 177 |
| 3 spec review | claude-fable-5-2 39 | max 39 | acceptEdits 3, not recorded 1 | — | 88 | 469 642 | 533 077 | 9 593 402 |
| 4 ISS, assembler, tests | claude-opus-5-5 377, claude-fable-5-2 2 | high 377, max 2 | auto 6, not recorded 3 | test-runner (claude-haiku-5-5) 2 | 801 | 528 589 | 954 620 | 74 528 562 |
| 5 walking skeleton + GDS | claude-opus-5-5 168 | high 168 | not recorded 8, auto 4 | web-fetch (claude-haiku-5-5) 2 | 367 | 166 830 | 756 826 | 41 118 692 |
| 6 RTL blocks | claude-fable-5-2 123, claude-opus-5-5 121 | high 244 | not recorded 13, auto 5, plan 2 | test-runner (claude-haiku-5-5) 11, reviewer (claude-fable-5-2) 1 | 731 | 537 890 | 1 274 485 | 48 176 411 |
| 6b integration, timing fix, RTL review | claude-opus-5-5 206 | max 125, high 81 | auto 6, not recorded 1 | test-runner (claude-haiku-5-5) 5 | 542 | 316 060 | 841 052 | 57 116 051 |
| 7 protocol bring-up (UART..CAN) | claude-opus-5-5 568 | high 563, medium 3, max 2 | auto 19, not recorded 6 | reviewer (claude-opus-5-5) 5, test-runner (claude-haiku-5-5) 5, web-fetch (claude-haiku-5-5) 2 | 1 636 | 1 711 253 | 3 069 460 | 131 811 729 |
| 8a formal | claude-opus-5-5 277 | max 276, high 1 | auto 12, not recorded 4 | test-runner (claude-haiku-5-5) 2 | 636 | 673 911 | 983 051 | 79 368 224 |
| 8b timing closure | claude-opus-5-5 109 | high 97, medium 10, max 2 | not recorded 4, auto 4 | — | 234 | 62 096 | 502 832 | 10 469 814 |
| 8c gate level + IR drop | claude-opus-5-5 96 | high 96 | auto 3, not recorded 2 | test-runner (claude-haiku-5-5) 2 | 264 | 69 567 | 237 110 | 8 667 267 |
| 8d cleanup | claude-opus-5-5 14 | medium 13, high 1 | not recorded 2, auto 2 | test-runner (claude-haiku-5-5) 1 | 60 | 9 203 | 73 627 | 841 970 |
| 9 write-up | claude-opus-5-5 89 | xhigh 88, medium 1 | auto 2, not recorded 1 | test-runner (claude-haiku-5-5) 1 | 190 | 105 707 | 278 230 | 15 812 237 |
| **total** | | | | | 5 881 | 5 715 243 | 11 250 443 | 503 475 556 |

sessions: 32 main logs, subagent messages included in their session's stage by timestamp
<!-- ai_usage:end -->

## 4. What I did myself

| Area | What | Source |
|---|---|---|
| Requirements | wrote the answers that fixed scope, pins, bandwidth, memory, clocks and demos | D001–D008, prompts stage 1 |
| Architecture | chose Cleo and changed it (time-division fetch, latched events, solo map) | D017–D021 |
| Rules of the process | phase plan, CLAUDE.md rules, area freeze, run rules for the GDS flow, macro last-attempt rule | CLAUDE.md, D062, D083, D119–D121 |
| Judgement calls | every "stop and ask" during the build: 65 DECISIONS rows (section 2) | DECISIONS.md |
| Pushes and CI | pushed every batch and watched the GitHub Actions runs | prompts (`git push`) |
| Images | the pictures: [floorplan](https://github.com/NotCleo/JS-PE/blob/main/docs/images/floorplan.jpeg), [10BASE-T](https://github.com/NotCleo/JS-PE/blob/main/diagrams/03_protocols/ethernet_10baset.light.svg), [labelled layout](https://github.com/NotCleo/JS-PE/blob/main/diagrams/layout/layout_map.png), [architecture](https://github.com/NotCleo/JS-PE/blob/main/diagrams/01_concepts/architecture.light.svg) | The floorplan is my capture of the Tiny Tapeout GDS viewer showing the published layout (the GDS of run 49389605957); Claude trimmed the border and saved it as JPEG with ImageMagick (2026-12-20, D545; it replaces a labelled render made by Claude). The author's first Ethernet concept drawing (an RMII MAC + external PHY, wrong for Cleo) was replaced by a figure Claude drew on 2026-12-15, and that one by the 10BASE-T diagram from diagrams/gen/ethernet.py (D560). The labelled layout is drawn by scripts/layout_map.py from the placed DEF, the architecture diagram by diagrams/gen/arch.py; Claude wrote these scripts (D559). The margin plots are output of `make margin`. |

Split: Claude wrote all RTL, Python, tests, formal properties, programs and documents; I set the requirements and constraints, made the architecture choice and the 65 decisions logged as mine in DECISIONS.md (counting rule in section 2), ran the pushes and CI, and reviewed results through the summaries and the reviewer subagent. I did not hand-review every RTL line.

## 5. What we changed beyond the AI's first version

Taken from [DECISIONS](DECISIONS.md) and [LLM_FAILURES](ai/LLM_FAILURES.md) (moved here from the README):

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
