# Where the models failed

The 25 most significant failures of the LLM sessions that built Cleo, 2026-11-14 to 2026-12-16. It is a selection, not a full list.

**Sources.** Local Claude Code session logs of the two build terminals (A6, A237), [DECISIONS.md](../DECISIONS.md), git history, pull requests and CI run history, plus seven failures of the planning chat (terminal "planner") reported by the author. Candidates came from scripts (user corrections, admissions, reverts, repeated red runs, banned commands, very long turns) and were then checked one by one.

**How to read.** One row has one category, the closest one. "Caught by" is who or what exposed the failure: human, CI, review (a review pass or audit) or self (the model's own later work). "Log" means the evidence is a session log that is not in the repository; the planner rows have no repository evidence unless one is named. Git history before 11-20 was squashed, so commits from those days are not cited. Dates are 2026.

## Failures

| ID | Date | Terminal | Model | Category | What happened | Evidence | Impact | Caught by | Lesson |
|---|---|---|---|---|---|---|---|---|---|
| F01 | 11-16 | A6 | Opus | area/timing | SRAM macro LVS failure blamed on supply pin names; macro dropped for a flop memory. The pins had never been connected | D062, corrected by D128; run [43845628155](https://github.com/NotCleo/JS-PE/actions/runs/43845628155) | 9 days on 128 words at 57.7 % area (D083); CAN filled 126 of 128 words | human (asked for a retry) | Prove a root cause on the database before giving up a macro |
| F02 | 12-07 | A6 | Opus | area/timing | Prefetcher planned at about 6k µm², built at about 10.7k µm², and failed slow setup on the default 50 MHz path (−1.215 ns) | D438; commit ab5abb0; GDS run [48153335233](https://github.com/NotCleo/JS-PE/actions/runs/48153335233) | 20 commits reverted; six GDS runs in a row red on rtl-v2 | CI | Check an optional feature's effect on the default path before building it out |
| F03 | 12-11 | A6 | Opus | late | Gate-level CI kept every test in one job; the run was cancelled after 7 h 19 min and sharding came only after another 7 h rerun | D446; PR #12; run [48616493672](https://github.com/NotCleo/JS-PE/actions/runs/48616493672) | Over 14 h of runner time; Gate 2 merged 15 Dec, after its 13 Dec target | CI | Compare test time with job limits before adding tests |
| F04 | 12-05 | A6 | Opus | area/timing | The green sign-off run had 15 slew and 2 cap violations; the flow's slew checker ran on no corner. Fixes were tried late | D369, D436; [sdc_review.md](../spec/sdc_review.md); run [46595517421](https://github.com/NotCleo/JS-PE/actions/runs/46595517421) | Rated clock cut to 48 MHz for a day; extra flow runs | review | A green flow is not sign-off; read the violation counts |
| F05 | 11-16 | A6 | Opus | repeated | The assembler's static timing bound, the basis of the timing guarantee, was unsound three times. The D294 finding itself listed wrong slot maps | D294 (corrected 12-03), D297; log for the 11-16 and 11-18 cases | Guarantee wrong for some slot maps until 12-04 | self (tests) | Test a worst-case bound against exhaustive measurement from the start |
| F06 | 11-19 | A6 | Opus | slow | Tried to design whole programs in one reply: four CAN replies hit the 128 000-token output limit. It happened again on USB after a rule forbade it | Rule in [CLAUDE.md](../../CLAUDE.md) workflow rules; log | About 1.5 h (CAN) and 24 min (USB) with no file written | human | Write a design note to disk first, then one piece per step |
| F07 | 11-25 | A6 | Opus | rule broken | Self-matching wait loops (one hung 1 h 25 min) continued after the rule banning them; blocked attempts continued after a hook was added | Commits d98c82e (rule), e25a450 (hook); log | Hung waits; a hook had to enforce the rule | human | Enforce a rule by tooling once it is broken twice |
| F08 | 11-14 | A6 | Opus | late | The docs CI workflow was red in 41 runs in a row from the first commit, while work went on | Runs [43566330232](https://github.com/NotCleo/JS-PE/actions/runs/43566330232) to [44528280411](https://github.com/NotCleo/JS-PE/actions/runs/44528280411); first green run [44563418209](https://github.com/NotCleo/JS-PE/actions/runs/44563418209) | 5 days without a docs check | self | Fix or disable a red workflow at once |
| F09 | 12-09 | A237 | Sonnet | repeated | A new full-test workflow piped test output and lost the failing exit status, the same bug fixed in the Makefile four days earlier | Commits 7670d04 (Makefile), edf202f (workflow) | Full run could be green with failing tests for about 3 h | self | Set pipefail wherever test output is piped; plant a failing test |
| F10 | 11-20 | A6 | Opus | false claim | The result summary printed PASS for skip-only runs; a gate-level 45/45 was reported where CI showed 19 pass, 26 skipped | [LOG_INDEX.md](../LOG_INDEX.md), "No source"; log | Gate-level coverage overstated; counts had to be rechecked | human | Report pass, fail and skip separately, from CI only |
| F11 | 11-27 | A6 | Opus | docs | Docs listed UART RTS/CTS and SK6812 as working: RTS/CTS was not in the programs, SK6812 timing was out of window. Later 8 stale and several unsourced verification claims were found | Commits a29facb, 4f6eb1c, 2f159e9 | Public claims wrong for days; two audit passes | review | Every claim names the test or run that proves it |
| F12 | 12-10 | A6 | Opus | false claim | An equivalence "tie check" reported 10 of 11 proven; it compared a constant with itself and proved nothing | D440, D447; PR #15 | False proof claim for 5 days | review | Make a new check fail on purpose before trusting it |
| F13 | 12-08 | A237 | Sonnet | missed bug | A CAN resynchronisation fix made the receiver ignore later edges; the finding was treated as a nit until the author required a test | D521, D524; commit 54f7ddf | Slow arbitration winner lost after a fast loser | human | No finding is a nit until a test says so |
| F14 | 11-27 | A6 | Opus | missed bug | The SWD target was marked done without the debugger's overrun mode; a real debugger lost the session on WAIT | D527; commit 709f8c3; PR #7 | Two weeks as done while unusable after a WAIT | CI (OpenOCD interop) | Test against a real partner tool, not only an own model |
| F15 | 11-18 | A6 | Opus | missed bug | A full RTL review missed that RUN after reset without EXEC ran word 0 twice | D109; [RTL_REVIEW.md](../history/RTL_REVIEW.md) | A day undetected; RTL change after the freeze tag | self (formal) | Prove reset state formally; review alone misses it |
| F16 | 11-30 | A6 | Opus | rule broken | A public spec cited private input paths, against a standing rule | Run [46502173117](https://github.com/NotCleo/JS-PE/actions/runs/46502173117); commit 2c44444 | Red CI; a repo-wide cleanup | CI | Lint for private paths on every push |
| F17 | 11-25 | A6 | Opus | instruction | A requested CAN plus UART concurrency test was left out of the delivered task | Commit e1e4ff5; log | One more round trip | human | Check each requested item before reporting done |
| F18 | 12-02 | A6 | Opus | missed bug | Two block tests had been failing unnoticed because CI did not run block tests | D284, D285; commit ad406e3 | Stale tests for an unknown time | self (coverage run) | If CI does not run a test, treat it as broken |
| P01 | n/r | planner | Opus (claude.ai) | false claim | Read a 29-day-old session row as "A6 rate limited" and told the author to wait until 1:50 AM; there was no limit | author's report | Idle wait | human | Check the date of a status line before acting on it |
| P02 | n/r | planner | Opus (claude.ai) | false claim | Told the author to use `/restart` after the CLI had removed it | author's report | Wasted step | human | Verify a command exists in the current version |
| P03 | n/r | planner | Opus (claude.ai) | false claim | Told the author to run `/ultrareview` on a PR without checking that a GitHub account was connected | author's report | Failed twice | human | Check preconditions before giving a command |
| P04 | 12-08 | planner | Opus (claude.ai) | area/timing | Approved the aggressive prefetcher plan; it broke the default 50 MHz rating and was removed | D438 | About 2 days of work by the git log (see F02) | CI | Require the default path to stay intact as the first gate |
| P05 | 12-16 | planner | Opus (claude.ai) | false claim | Gave a merge prompt that was already stale ("merge #21 once swtest is green") after both PRs were merged | PR #21; author's report | A wasted prompt | human | Read PR state before writing a merge instruction |
| P06 | 12-09 | planner | Opus (claude.ai) | rule broken | Did not catch that `gl-fetch` downloaded a whole artifact until a terminal used it | [gl_netlist.py](../../scripts/gl_netlist.py) replaced it; D122; author's report | No-full-download rule broken; logs show the target run on 4 days from 11-20 | human | Check what a helper downloads when it is written |
| P07 | 12-10 | planner | Opus (claude.ai) | missed bug | Proposed tag name `rtl-freeze-v1` while the terminal created `rtl-freeze-g1`; the mismatch went unnoticed | D444 | Inconsistent tag naming | human | Fix names in one place and quote them from there |

## Summary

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

## Five most costly

Ranked by lost time and risk to the submission; this ranking is a judgement.

1. **F01**, SRAM misdiagnosis: the longest detour, 9 days on a quarter of the memory.
2. **F02 / P04**, prefetcher: days of RTL, formal and GDS work removed, and the 50 MHz rating at risk.
3. **F03**, unsharded gate-level CI: over 14 h of runs in the week of the merge gate.
4. **F05**, unsound timing bound: the chip's main guarantee was wrong three times.
5. **F04**, slew violations in a green run: sign-off quality and the rated clock were at risk.
