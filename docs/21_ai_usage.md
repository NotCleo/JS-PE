# AI usage

Claude wrote the RTL, the tools, the tests, the proofs and the documents.

- Our team set the requirements and rules, chose the architecture and made the decisions. This page shows who did what, how the results were checked, the tokens used, and where the models failed.
- The prompts, phase by phase, are in [prompts.md](ai/prompt-list/prompts.md); the rules the models worked under are in [CLAUDE.md](../CLAUDE.md).

- [1. Who did what](#1-who-did-what)
- [2. How the results were checked](#2-how-the-results-were-checked)
- [3. Tokens](#3-tokens)
- [4. Decisions by our team](#4-decisions-by-our-team)
- [5. Where the models failed](#5-where-the-models-failed)

## 1. Who did what

| Who | Did |
|---|---|
| Our team | requirements, architecture choice, rules, [decisions](#4-decisions-by-our-team), merges, reading results and reviews |
| Claude Opus in claude.ai ("planner") | phase plan, first version of the rules, agents and commands, prompts |
| Claude Fable 5.2 | architecture candidates, specification and its review, some RTL blocks |
| Claude Opus 5.5 and 5.6 | assembler, simulator, RTL, proofs, layout flow, Ethernet, sign-off, documents |
| Claude Sonnet 5.5 | protocol families, CI, timing margins, OpenOCD and USB/IP bridges |
| Claude Haiku 5.5 | subagent for test runs and reading web pages |

- Each phase was a slash command with a written procedure in [.claude/commands/](../.claude/commands). Fresh-eyes reviews ran as [subagents](../.claude/agents).
- State lived in files, not in a chat: the [spec](spec), one line per choice in [decisions](18_decisions.md), the hand-off in [PROGRESS.md](../PROGRESS.md), and a commit after every subtask.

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

Methods, results and blind spots: [verification](08_verification.md).

## 3. Tokens

- Self-reported from the local session logs of Claude Code, which are not in the repository. Output includes thinking.
- Cache reads dominate because every turn reads the context again.
- The planner chat has no usage export and is not in the table. A session counts once for each model it used.
- In the first days subagents count for the main model of their stage, and the 32 sessions of those days are only in the last row.

<!-- ai_tokens:begin -->

| Model | Sessions | Input tokens | Output tokens | Cache read | Cache write | Total |
|---|---|---|---|---|---|---|
| claude-opus-5-5 | 46 | 58,186 | 12,389,988 | 1,976,728,104 | 39,188,315 | 2,028,364,593 |
| claude-sonnet-5-5 | 22 | 8,800 | 5,931,032 | 897,481,319 | 20,124,553 | 923,545,704 |
| claude-opus-5-6 | 9 | 3,440 | 2,721,250 | 339,963,260 | 16,353,322 | 359,041,272 |
| claude-opus-5-5 and claude-fable-5-2, RTL blocks (not logged apart) | - | 731 | 537,890 | 48,176,411 | 1,274,485 | 49,989,517 |
| claude-fable-5-2 | - | 314 | 1,471,185 | 33,262,249 | 1,876,999 | 36,610,747 |
| claude-haiku-5-5 | 7 | 270 | 39,470 | 839,905 | 470,766 | 1,350,411 |
| **All** | 108 | 71,741 | 23,090,815 | 3,296,451,248 | 79,288,440 | 3,398,902,244 |

Covers 14 Nov to 28 Dec 2026; Claude Code deletes logs older than 30 days, so the first days come from an earlier copy of the logs.

<!-- ai_tokens:end -->

## 4. Decisions by our team

- 67 rows in 18_decisions.md record a decision of our team: they say "user decision", "user request" or "approved" ("user" is the team, as the model sees it).
- D273, D294 and D438 use these words without being one and do not count.
- Every other row was proposed by Claude and accepted with its step.

```sh
awk '/^### D[0-9]+$/ {id = $2; next} /^## / {id = ""} id && tolower($0) ~ /user decision|user request|approved/ {hit[id]}
     END {delete hit["D273"]; delete hit["D294"]; delete hit["D438"]; print length(hit)}' docs/18_decisions.md
```

The command prints that number. [doc_lint.py](../scripts/doc_lint.py) counts the sections in the same way in CI. The answers that fixed the requirements (D001 to D008) are not among them.

## 5. Where the models failed

- The 25 most significant failures, 14 November to 16 December; a selection. F = Claude Code, P = planner.
- The full list, with the mistakes of our team, the tools and CI: [bugs](19_bugs.md). Each ID links to its row there.
- Six were false claims by the model: F10, F12, P01, P02, P03 and P05.

| ID | What went wrong | How it was found | Fix |
|---|---|---|---|
| [F01](19_bugs.md#b16) | A layout error of the memory macro ([run](https://github.com/NotCleo/JS-PE/actions/runs/43845628155)) was blamed on pin names for nine days | we asked for a second try | supply pins connected, macro back (D128) |
| [F02](19_bugs.md#b46) | A prefetcher grew from a planned 6k to 10.7k µm² and broke 50 MHz | [GDS run](https://github.com/NotCleo/JS-PE/actions/runs/48153335233) | removed, 20 commits reverted (D438) |
| [F03](19_bugs.md#b94) | All gate-level tests in one CI job; cancelled after 7 h | [CI](https://github.com/NotCleo/JS-PE/actions/runs/48616493672) | six shards (D446) |
| [F04](19_bugs.md#b44) | A green sign-off run hid 15 slew and 2 capacitance violations | review of the [run](https://github.com/NotCleo/JS-PE/actions/runs/46595517421) | wire length limits; counts read in every run (D436) |
| [F05](19_bugs.md#b14) | The assembler's timing bound was too short in three cases | own exhaustive tests | bound corrected and swept (D294, D297) |
| [F06](19_bugs.md#b20) | Whole programs designed in one reply hit the output limit | we saw no file written | design note first, then small steps |
| [F07](19_bugs.md#b24) | Wait loops that matched themselves hung for over an hour, twice | we stopped them | a hook blocks the pattern |
| [F08](19_bugs.md#b06) | The docs check was red in 42 runs in a row ([first](https://github.com/NotCleo/JS-PE/actions/runs/43566330232), [last](https://github.com/NotCleo/JS-PE/actions/runs/44528280411)) | the model itself, five days later | [fixed](https://github.com/NotCleo/JS-PE/actions/runs/44563418209) |
| [F09](19_bugs.md#b48) | A workflow lost the exit status of failing tests | the model itself, after 3 h | `pipefail` wherever output is piped |
| [F10](19_bugs.md#b22) | Skipped tests were printed as passed: 45/45 reported, 19 had run | we checked CI | pass, fail and skip counted apart |
| [F11](19_bugs.md#b31) | Docs named features that were not in the programs | review | every claim names its test or run |
| [F12](19_bugs.md#b49) | An equivalence check compared a constant with itself | review | removed; the ties are proven (D447) |
| [F13](19_bugs.md#b47) | A CAN fix made the receiver ignore later edges | we asked for a test | fixed with a test (D521, D524) |
| [F14](19_bugs.md#b32) | The SWD target lacked the overrun mode real debuggers use | OpenOCD | mode added (D527) |
| [F15](19_bugs.md#b19) | A full RTL review missed a reset bug: word 0 ran twice | formal proof | RTL fix (D109) |
| [F16](19_bugs.md#b36) | A public file named private paths | [CI](https://github.com/NotCleo/JS-PE/actions/runs/46502173117) | clean-up; a check on every push |
| [F17](19_bugs.md#b25) | A requested test was left out without a word | we compared the list | test added |
| [F18](19_bugs.md#b39) | Block tests had been failing unnoticed; CI did not run them | coverage run | fixed, and in CI (D285) |
| [P01](19_bugs.md#b66) | An old status line was read as a current usage limit | we checked | no wait needed |
| [P02](19_bugs.md#b67) | Told us to use a command that no longer exists | we tried it | another command |
| [P03](19_bugs.md#b68) | Told us to start a review before its set-up was done | it failed twice | set up first |
| [P04](19_bugs.md#b69) | Approved the prefetcher plan of F02 | GDS run | default path must stay intact first |
| [P05](19_bugs.md#b70) | Gave a merge instruction for pull requests already merged | we saw the state | state read before instructing |
| [P06](19_bugs.md#b71) | Missed that a helper downloaded a whole artifact | we saw it run | helper reads only the netlist (D122) |
| [P07](19_bugs.md#b72) | Two names for one tag went unnoticed | we compared them | one name, fixed in one place (D444) |
