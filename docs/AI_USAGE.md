# AI usage

Claude wrote the RTL, the tools, the tests, the proofs and the documents. Our team set the requirements and rules, chose the architecture and made the decisions.
This page shows who did what, how the results were checked, the tokens used, and where the models failed.
The prompts, phase by phase, are in [prompts.md](ai/PROMPT-LIST/prompts.md); the rules the models worked under are in [CLAUDE.md](../CLAUDE.md).

- [1. Who did what](#1-who-did-what)
- [2. How the results were checked](#2-how-the-results-were-checked)
- [3. Tokens](#3-tokens)
- [4. Decisions by our team](#4-decisions-by-our-team)
- [5. Where the models failed](#5-where-the-models-failed)

## 1. Who did what

| Who | Did |
|---|---|
| Our team | requirements, architecture choice, process rules, the decisions of [section 4](#4-decisions-by-our-team), pushes and merges, reading results and review reports. We did not read every line of RTL |
| Claude Opus in claude.ai ("planner") | phase plan, first version of the rules, agents and commands, prompts |
| Claude Fable 5.2 | architecture candidates, specification and its review, some RTL blocks |
| Claude Opus 5.5 and 5.6 | assembler, simulator, RTL, proofs, layout flow, Ethernet, sign-off, documents |
| Claude Sonnet 5.5 | protocol families, CI, timing margins, OpenOCD and USB/IP bridges |
| Claude Haiku 5.5 | subagent for test runs and reading web pages |

- Two terminals of Claude Code worked side by side: A6 from the start, A237 from 30 November.
- Each phase was a slash command with a written procedure in [.claude/commands/](../.claude/commands). Fresh-eyes reviews ran as [subagents](../.claude/agents).
- State lived in files, not in a chat: the [spec](spec), one line per choice in [DECISIONS](DECISIONS.md), the hand-off in [PROGRESS.md](../PROGRESS.md), and a commit after every subtask.

## 2. How the results were checked

| Check | What it guards against |
|---|---|
| Specification first, then simulator, then RTL | code that defines its own meaning |
| Simulator and bus models written apart from the programs | a program and its test sharing one mistake |
| RTL in lockstep with the simulator, all 24 output pad bits in every clock | differences a protocol test would miss |
| Formal proofs, tested with errors planted in the RTL | bugs the tests miss, and proofs that prove nothing |
| System tests on the post-layout netlist, some with real delays | faults added by synthesis and layout |
| Outside software: sigrok, OpenOCD, Linux | our reading of a protocol being wrong |
| CI on every change, and a guard on the frozen RTL | results that hold on one machine only |

Methods, results and blind spots: [VERIFICATION](VERIFICATION.md).

## 3. Tokens

Self-reported from the local session logs of Claude Code, which are not in the repository; written by [scripts/ai_tokens.py](../scripts/ai_tokens.py).
Output includes thinking. Cache reads dominate because every turn reads the context again. The planner chat has no usage export and is not in the table.
For 14 to 20 November subagents count for the main model of their stage, and those 32 sessions are only in the last row.

<!-- ai_tokens:begin -->

| Model | Terminal | Sessions | Input tokens | Output tokens | Cache read | Cache write | Total |
|---|---|---|---|---|---|---|---|
| claude-opus-5-5 | A6 | 37 | 54,771 | 10,447,586 | 1,656,577,845 | 30,830,351 | 1,697,910,553 |
| claude-sonnet-5-5 | A6 | 13 | 5,012 | 3,749,056 | 593,489,199 | 11,911,891 | 609,155,158 |
| claude-opus-5-6 | A6 | 5 | 1,414 | 1,216,241 | 146,392,135 | 5,841,749 | 153,451,539 |
| claude-opus-5-5 and claude-fable-5-2, RTL blocks (not logged apart) | A6 | - | 731 | 537,890 | 48,176,411 | 1,274,485 | 49,989,517 |
| claude-fable-5-2 | A6 | - | 314 | 1,471,185 | 33,262,249 | 1,876,999 | 36,610,747 |
| claude-haiku-5-5 | A6 | 6 | 246 | 27,918 | 698,343 | 356,673 | 1,083,180 |
| claude-sonnet-5-5 | A237 | 9 | 3,788 | 2,181,976 | 303,992,120 | 8,212,662 | 314,390,546 |
| claude-opus-5-5 | A237 | 6 | 1,665 | 762,232 | 135,442,655 | 4,373,869 | 140,580,421 |
| claude-opus-5-6 | A237 | 2 | 488 | 358,625 | 47,851,605 | 2,085,460 | 50,296,178 |
| claude-haiku-5-5 | A237 | 1 | 24 | 11,552 | 141,562 | 114,093 | 267,231 |
| **All** | both | 103 | 68,453 | 20,764,261 | 2,966,024,124 | 66,878,232 | 3,053,735,070 |

Covers 14 Nov to 25 Nov and 27 Nov to 25 Dec 2026; logs older than 30 days were partly deleted by Claude Code's retention, so early days are counted from an earlier snapshot.

<!-- ai_tokens:end -->

## 4. Decisions by our team

65 rows in DECISIONS.md record a decision of our team: they say "user decision", "user request" or "approved" ("user" is the team, as the model sees it).
D273, D294 and D438 use these words without being one and do not count. Every other row was proposed by Claude and accepted with its step.

```
grep -iE "user decision|user request|approved" docs/DECISIONS.md | grep -vE "^\|? ?D(273|294|438) " | wc -l
```

[doc_lint.py](../scripts/doc_lint.py) counts them again in CI. The answers that fixed the requirements (D001 to D008) are not among them.

## 5. Where the models failed

The 25 most significant failures, 14 November to 16 December; a selection, not a full list. F = terminals, P = planner.
Six were false claims by the model: F10, F12, P01, P02, P03 and P05.

| ID | What went wrong | How it was found | Fix |
|---|---|---|---|
| F01 | A layout error of the memory macro ([run](https://github.com/NotCleo/JS-PE/actions/runs/43845628155)) was blamed on pin names; nine days on a quarter of the memory | we asked for a second try | supply pins connected, macro back (D128) |
| F02 | A prefetcher grew from a planned 6k to 10.7k µm² and broke 50 MHz | [GDS run](https://github.com/NotCleo/JS-PE/actions/runs/48153335233) | removed, 20 commits reverted (D438) |
| F03 | All gate-level tests in one CI job; cancelled after 7 h | [CI](https://github.com/NotCleo/JS-PE/actions/runs/48616493672) | six shards (D446) |
| F04 | A green sign-off run hid 15 slew and 2 capacitance violations | review of the [run](https://github.com/NotCleo/JS-PE/actions/runs/46595517421) | wire length limits; the counts are read in every run (D436) |
| F05 | The assembler's timing bound was too short in three cases | own exhaustive tests | bound corrected and swept (D294, D297) |
| F06 | Whole programs designed in one reply hit the output limit | we saw no file written | design note first, then small steps |
| F07 | Wait loops that matched themselves hung for over an hour, again after a rule against them | we stopped them | a hook blocks the pattern |
| F08 | The docs check was red in 41 runs in a row ([first](https://github.com/NotCleo/JS-PE/actions/runs/43566330232), [last](https://github.com/NotCleo/JS-PE/actions/runs/44528280411)) | the model itself, five days later | [fixed](https://github.com/NotCleo/JS-PE/actions/runs/44563418209) |
| F09 | A workflow lost the exit status of failing tests | the model itself, after 3 h | `pipefail` wherever output is piped |
| F10 | Skipped tests were printed as passed: 45/45 reported, 19 had run | we checked CI | pass, fail and skip counted apart |
| F11 | Docs named features that were not in the programs | review | every claim names its test or run |
| F12 | An equivalence check compared a constant with itself | review | removed; the ties are proven (D447) |
| F13 | A CAN fix made the receiver ignore later edges; dismissed as minor | we asked for a test | fixed with a test (D521, D524) |
| F14 | The SWD target lacked the overrun mode real debuggers use | OpenOCD | mode added (D527) |
| F15 | A full RTL review missed a reset bug: word 0 ran twice | formal proof | RTL fix (D109) |
| F16 | A public file named private paths | [CI](https://github.com/NotCleo/JS-PE/actions/runs/46502173117) | clean-up; a check on every push |
| F17 | A requested test was left out without a word | we compared the list | test added |
| F18 | Block tests had been failing unnoticed; CI did not run them | coverage run | fixed, and in CI (D285) |
| P01 | An old status line was read as a current usage limit | we checked | no wait needed |
| P02 | Told us to use a command that no longer exists | we tried it | another command |
| P03 | Told us to start a review without its account set up | it failed twice | account connected first |
| P04 | Approved the prefetcher plan of F02 | GDS run | default path must stay intact first |
| P05 | Gave a merge instruction for pull requests already merged | we saw the state | state read before instructing |
| P06 | Missed that a helper downloaded a whole artifact | we saw it run | helper reads only the netlist (D122) |
| P07 | Two names for one tag went unnoticed | we compared them | one name, fixed in one place (D444) |
