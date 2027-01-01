# Bugs, errors and mistakes

The bugs, errors and mistakes in our records, grouped by who or what caused them.

- 109 rows. Sources: the [decision log](18_decisions.md), the review notes, the [CI runs](23_log_index.md) and the failure log in [AI usage 5](21_ai_usage.md#5-where-the-models-failed).
- F and P numbers are the rows of that failure log; all 25 are in here. D numbers are rows of the decision log.
- Not in the list: a typing error found by the next test run, and work that is no longer part of the project. Rows that say "reviewer" may stand for several findings of one review.
- "Reviewer" is a Claude session that had not written the code. "We" is our team.
- Where each one sits in time: [How the project went](20_story.md).

| Cause | Rows |
|---|---:|
| [Our team](#our-team) | 7 |
| [Claude, coding agent](#claude-coding-agent) | 59 |
| [Claude, chat planning](#claude-chat-planning) | 7 |
| [Tools: simulators, layout flow, PDK, board software](#tools) | 18 |
| [CI](#ci) | 10 |
| [Public references we relied on](#public-references) | 8 |
| **All** | **109** |

The most costly ones:

- [B16](#b16): nine days with a quarter of the memory.
- [B46](#b46): 20 commits written and removed.
- [B94](#b94): over 14 hours of CI runs, a day before the planned merge.
- [B14](#b14): the main guarantee of the assembler was wrong three times.
- [B44](#b44): a sign-off that was not one.

How they were found:

| Found by | Rows |
|---|---:|
| a review by a fresh session or an audit | 33 |
| layout and its reports | 15 |
| reading sources, waveforms or logs | 15 |
| our team | 14 |
| simulation, tests and proofs | 12 |
| a CI run | 11 |
| a real partner program or outside decoder | 9 |

<a id="our-team"></a>

## Our team

Choices we made ourselves that cost time or had to be taken back.

| # | When | Who / what | What went wrong | How found | Fix | Reference |
|---|---|---|---|---|---|---|
| <a id="b01"></a>B01 | 16 Nov | our team | We gave the area limit for the die. The tools report the core. | first layout report | limit restated: 60 % of the core | D051, D063 |
| <a id="b02"></a>B02 | 16 Nov | our team | We allowed one last run for the memory macro and stopped before the cause was proven. | we asked again on 24 Nov | second try with a cause first | D062, D128 |
| <a id="b03"></a>B03 | 19 Nov | our team | We accepted two flow settings to save area without a trial of each one alone. | layout: slow corner missed by 4.98 ns, then 0.50 ns | both settings taken back | D119 to D121 |
| <a id="b04"></a>B04 | 20 Nov | our team | We sent a prompt with its choices left blank ("made by me / made with AI help"). | Claude left open marks in the README | cleared up in later prompts | [prompt list](ai/prompt-list/prompts.md) |
| <a id="b05"></a>B05 | 20 Nov | our team | We joined the first week of history into one commit. The early steps can only be read in the logs. | writing the failure log | dates taken from the logs and CI runs | D533 |
| <a id="b06"></a>B06 | 14 to 19 Nov | our team | We kept working while the docs check was red. | see F08 | fixed on 19 Nov | [F08](21_ai_usage.md#5-where-the-models-failed) |
| <a id="b07"></a>B07 | 8 Dec | our team | We accepted 10.7k µm² for the prefetcher and set a date to drop it, but no check of the normal 50 MHz path first. | layout | feature removed four days before the date | D431, D438 |

<a id="claude-coding-agent"></a>

## Claude, coding agent

Errors in RTL, programs, tools, tests, scripts and documents that Claude wrote in Claude Code.

| # | When | Who / what | What went wrong | How found | Fix | Reference |
|---|---|---|---|---|---|---|
| <a id="b08"></a>B08 | 15 Nov | Claude | Spec: after a break on the host link the rest of the break was read as a data byte 0xFF. | spec review | receiver waits for a high line | D044 |
| <a id="b09"></a>B09 | 15 Nov | Claude | Spec: an injected instruction whose guard never fires could only be ended by a full reset. | spec review | STOP cancels it | D045 |
| <a id="b10"></a>B10 | 15 Nov | Claude | Spec: the area budget was about 2 times too low. | spec review, measured with yosys | budget from measured cells | D051 |
| <a id="b11"></a>B11 | 15 Nov | Claude | I2C programs changed SDA too soon after SCL fell, and released SCL too soon. | spec review | hold time as a program constant | D042, D043, D049 |
| <a id="b12"></a>B12 | 16 Nov | Claude | Manchester receiver: bits of the last frame stayed in the shifter, so the next one locked half a bit off. | simulator, first day | one instruction clears it | D053 |
| <a id="b13"></a>B13 | 16 Nov | Claude | SPI target: old clock edges, stored while it was busy, shifted a wrong bit. 26 of 84 cases failed. | simulator, test planned by the review | a waiting clock discards old edges | D055 |
| <a id="b14"></a>B14 | 16 Nov to 4 Dec | Claude | The timing bound of the assembler was too short in three cases. | own exhaustive tests | bound corrected, then swept over all 256 slot maps | [F05](21_ai_usage.md#5-where-the-models-failed), D054, D100, D297 |
| <a id="b15"></a>B15 | 16 to 17 Nov | Claude | Engine: a memory access that waited for its slot survived an injected instruction and swallowed it. The loop pointer was wrong after STOP and RUN. | block test against the simulator, reviewer | simulator and RTL changed | D067, D069 |
| <a id="b16"></a>B16 | 16 to 25 Nov | Claude | A layout error of the memory macro was blamed on pin names. The supply pins had never been connected. | we asked for a second try | own straps to every supply pin, macro back after nine days | [F01](21_ai_usage.md#5-where-the-models-failed), D128 to D131 |
| <a id="b17"></a>B17 | 18 Nov | Claude | RTL: a pin could reach a pad register through a whole engine in one clock. 504 paths too slow. | [layout](https://github.com/NotCleo/JS-PE/actions/runs/44184771880) | pads take the stored pin state, one clock later | D081 |
| <a id="b18"></a>B18 | 18 Nov | Claude | Host link: a byte could be lost while the link waited for the second half of a command. | simulator, while writing the first system test | ready line stays busy in that state | D080 |
| <a id="b19"></a>B19 | 18 Nov | Claude | After reset, RUN executed word 0 twice. A full review of the RTL had missed it. | formal proof | RTL fix, tests at three levels | [F15](21_ai_usage.md#5-where-the-models-failed), D109 |
| <a id="b20"></a>B20 | 19 and 25 Nov | Claude | Whole programs designed in one reply hit the output limit. Nothing was written. | we saw no file | design note first, then small steps | [F06](21_ai_usage.md#5-where-the-models-failed) |
| <a id="b21"></a>B21 | 19 Nov | Claude | CAN: a lost arbitration was reported as a bit error; an error flag of its own was read as a stuffing error. | tests with two nodes, reviewer | program fixed, no RTL change | D104, D105 |
| <a id="b22"></a>B22 | 20 Nov | Claude | Skipped gate-level tests were printed as passed: 45 of 45 reported, 19 had run. | we checked CI | pass, fail and skip counted apart; all 45 ran | [F10](21_ai_usage.md#5-where-the-models-failed), D123 |
| <a id="b23"></a>B23 | 19 Nov | Claude | The log said the flow has no margin for variation on the chip. It has 5 %. | review of the constraints, 5 Dec | corrected in the log; the decision stood | D368 |
| <a id="b24"></a>B24 | until 25 Nov | Claude | Wait loops that matched themselves hung for over an hour, twice. | we stopped them | a hook blocks the pattern | [F07](21_ai_usage.md#5-where-the-models-failed) |
| <a id="b25"></a>B25 | 25 Nov | Claude | A requested test was left out without a word. | we compared the list | test added | [F17](21_ai_usage.md#5-where-the-models-failed) |
| <a id="b26"></a>B26 | 25 Nov | Claude | Fault injection used memory words that the bridge already used. | we asked for one map of the memory | one memory map; the assembler refuses overlaps | D209 |
| <a id="b27"></a>B27 | 25 Nov | Claude | UART to SPI bridge: a sender 2 % fast failed at the top rate. | reviewer | samples three clocks earlier | D206 |
| <a id="b28"></a>B28 | 26 Nov | Claude | Fault injection: a word cut short by chip select shifted all later ones. | reviewer | shifter set up again after each frame | D212 |
| <a id="b29"></a>B29 | 26 Nov | Claude | SPI monitor: an edge stored during a time stamp put a wrong bit in the data, silently. | reviewer | one waiting clock; limits stated | D218 |
| <a id="b30"></a>B30 | 26 Nov | Claude | USB: the "not ready" answer came 3 to 4 clocks late, 14 times per connection. | scenario runner | tests reordered, now never late | D228 |
| <a id="b31"></a>B31 | 27 Nov to 9 Dec | Claude | Documents named features that were not in the programs, and numbers with no source. | two audits | every claim names its test or run | [F11](21_ai_usage.md#5-where-the-models-failed) |
| <a id="b32"></a>B32 | 27 Nov | Claude | SWD target: the overrun mode that real debuggers use was missing. Two targets could answer at once after a parity error. | reviewer; OpenOCD on 10 Dec | both fixed in the program | [F14](21_ai_usage.md#5-where-the-models-failed), D235, D527 |
| <a id="b33"></a>B33 | 27 Nov | Claude | PS/2: bytes were lost when the host held the clock at two exact moments. | reviewer | clock checked at both | D238 |
| <a id="b34"></a>B34 | 30 Nov | Claude | Feeder: a reload could leave it reading memory while new code was written. | reviewer | every image switches it off first | D252 |
| <a id="b35"></a>B35 | 30 Nov | Claude | Host loader: a command sent past a full queue dropped the queued bytes. | test with a model of the RP2350 | queue drains first, or an error is raised | D259, D260 |
| <a id="b36"></a>B36 | 30 Nov | Claude | A public file named private paths. | [CI](https://github.com/NotCleo/JS-PE/actions/runs/46502173117) | clean-up; checked on every push | [F16](21_ai_usage.md#5-where-the-models-failed) |
| <a id="b37"></a>B37 | 30 Nov | Claude | CAN 2.0B: an early acknowledge of a third node moved our own; a late byte broke the stream for good. | reviewer | sync off after the data; frame aborted | D273 |
| <a id="b38"></a>B38 | 30 Nov | Claude | USB: an overlong token or a lost end of packet was answered later. | reviewer | receiver counts on and drops it | D267 |
| <a id="b39"></a>B39 | until 2 Dec | Claude | Two block tests had been broken. CI did not run block tests. | coverage run | fixed, and in CI | [F18](21_ai_usage.md#5-where-the-models-failed), D284, D285 |
| <a id="b40"></a>B40 | 3 Dec | Claude | IrDA, LIN and break receivers: a bounce or a break at the wrong moment was missed. | reviewer | programs fixed | D296 |
| <a id="b41"></a>B41 | 4 Dec | Claude | I2C family: events could be lost while the host was slow; the checksum of a broken-off message was kept. | reviewer | events wait; checksum restarts | D304, D305, D307 |
| <a id="b42"></a>B42 | 4 Dec | Claude | SPI family: devices could join a frame in the middle; the flash repeated a command when selected without clocks. | reviewer, random tests | start of a frame is required | D321, D323 |
| <a id="b43"></a>B43 | 5 Dec | Claude | Sensors, lamps and audio: about a dozen findings, among them left and right swapped after a slow reader, and a sensor that accepted a bad pulse. | reviewer | programs fixed | D355 to D367 |
| <a id="b44"></a>B44 | until 5 Dec | Claude | A green layout run was called signed off with 15 slew and 2 capacitance violations. | review of the [run](https://github.com/NotCleo/JS-PE/actions/runs/46595517421) reports | wire length limits; counts read in every run | [F04](21_ai_usage.md#5-where-the-models-failed), D369, D436 |
| <a id="b45"></a>B45 | 7 Dec | Claude | Pulse and drive family: an emergency stop did not hold; an unread answer blocked the next one. | reviewer | stop latches; rest is dropped | D412 to D417 |
| <a id="b46"></a>B46 | 8 to 9 Dec | Claude | A prefetcher grew from a planned 6k to 10.7k µm² and broke 50 MHz. | [layout](https://github.com/NotCleo/JS-PE/actions/runs/48153335233) | removed, 20 commits taken back | [F02](21_ai_usage.md#5-where-the-models-failed), D438 |
| <a id="b47"></a>B47 | 8 Dec | Claude | A fix in the CAN receiver made it ignore later edges. | we asked for a test | fixed with a test | [F13](21_ai_usage.md#5-where-the-models-failed), D521, D524 |
| <a id="b48"></a>B48 | 9 Dec | Claude | The long regression lost the exit status of failing tests. | the model itself, after 3 h | pipe failures count everywhere | [F09](21_ai_usage.md#5-where-the-models-failed) |
| <a id="b49"></a>B49 | 10 to 15 Dec | Claude | An equivalence check compared a constant with itself and reported 10 of 11 proven. | review by several agents | removed; proven in the block | [F12](21_ai_usage.md#5-where-the-models-failed), D447 |
| <a id="b50"></a>B50 | 10 Dec | Claude | Ethernet reader on the host took a slot in one long read and blocked the link. After an underrun, false data could be kept. | review by several agents | short reads; such frames are dropped | D448, D449 |
| <a id="b51"></a>B51 | 15 Dec | Claude | Test bench with real delays changed reset on the clock edge. The chip ran one clock ahead. | [7 tests failed](https://github.com/NotCleo/JS-PE/actions/runs/49625479973) | inputs change 4 ns after the edge | D454 |
| <a id="b52"></a>B52 | 15 Dec | Claude | The same bench started its clock at time zero, so unknown values were stored. | [1 test failed](https://github.com/NotCleo/JS-PE/actions/runs/49644118544) | clock held for 40 ns | D454 |
| <a id="b53"></a>B53 | 17 Dec | Claude | The trial template said a pin is high before the program drives it. It is low. | review, hours before the draw | template fixed, protocols untouched | D466 |
| <a id="b54"></a>B54 | 17 Dec | Claude | The Ethernet test ran its host link faster than the documents allow. | audit | 4 clocks per bit | commit `8daba8f` |
| <a id="b55"></a>B55 | 17 Dec | Claude | Loader: loading again while an output queue was full never got through. | review | flow control off during a load | D467, D468 |
| <a id="b56"></a>B56 | 17 Dec | Claude | Loader: the endless receive buffer stopped after 3.6 minutes at full rate. The test model had the same mistake. | review | other restart mode; model corrected | D468 |
| <a id="b57"></a>B57 | until 17 Dec | Claude | `make lint` always reported success. The delay checker skipped data that turned unknown. | review | both can fail now, with test cases | D469 |
| <a id="b58"></a>B58 | until 17 Dec | Claude | CI did not run the system tests when a program or the host code changed. | review | paths added | D469 |
| <a id="b59"></a>B59 | 17 Dec | Claude | A script error overwrote one row of the trial pool with another protocol. | the model itself | row restored from the commit of the rules | commit `3f4b0fb` |
| <a id="b60"></a>B60 | until 18 Dec | Claude | A test file put a folder first in the search path. Three random tests never ran in CI. | review by several agents | fixed; CI compares with the list of tests | D542 |
| <a id="b61"></a>B61 | 19 Dec | Claude | Host runner: no verdict when queued data never drained. A second copy of the loader had missed a fix. | review by several agents | verdict FAIL; one loader only | D478 |
| <a id="b62"></a>B62 | until 21 Dec | Claude | The verification page named a structure check that nothing ran. | writing the diagrams | the check was built; it passes | D547 |
| <a id="b63"></a>B63 | until 24 Dec | Claude | Three scenarios used the one CRC unit in two programs, so the Modbus sender sent a wrong checksum. | reading the waveforms | scenarios changed; a check refuses two users | D567 |
| <a id="b64"></a>B64 | 24 Dec | Claude | Loading another program left the pads of the old one driven. | test of the uses in the brief | loader takes the old program off the pins | D570, D571 |
| <a id="b65"></a>B65 | 27 Dec | Claude | The failure log said the docs check was red 41 times in a row. The run list shows 42. | writing this page | number corrected | [AI usage 5](21_ai_usage.md#5-where-the-models-failed) |
| <a id="b109"></a>B109 | until 30 Dec | Claude | The host register PINS shows the input levels before the filter. The architecture document feeds it with the filtered level. | second model from the documents | none: the RTL is frozen; [documented](17_limits.md#hardware) | [verification 20](08_verification.md#20-independent-reference-model) |

<a id="claude-chat-planning"></a>

## Claude, chat planning

The planner was a chat that did not see the repository. It wrote prompts and plans.

| # | When | Who / what | What went wrong | How found | Fix | Reference |
|---|---|---|---|---|---|---|
| <a id="b66"></a>B66 | not dated | Claude, planner | Read an old status line as a current usage limit and told us to wait. | we checked | no wait needed | [P01](21_ai_usage.md#5-where-the-models-failed) |
| <a id="b67"></a>B67 | not dated | Claude, planner | Told us to use a command that no longer exists. | we tried it | another command | [P02](21_ai_usage.md#5-where-the-models-failed) |
| <a id="b68"></a>B68 | not dated | Claude, planner | Told us to start a review before its set-up was done. | it failed twice | set up first | [P03](21_ai_usage.md#5-where-the-models-failed) |
| <a id="b69"></a>B69 | 8 Dec | Claude, planner | Supported the prefetcher plan without a check of the normal path. | layout | normal path first | [P04](21_ai_usage.md#5-where-the-models-failed), D438 |
| <a id="b70"></a>B70 | 16 Dec | Claude, planner | Told us to merge two requests that were merged already. | we saw the state | read the state first | [P05](21_ai_usage.md#5-where-the-models-failed) |
| <a id="b71"></a>B71 | until 9 Dec | Claude, planner | Missed that a helper downloaded a whole layout archive. | we saw it run | helper reads only the netlist | [P06](21_ai_usage.md#5-where-the-models-failed) |
| <a id="b72"></a>B72 | 10 Dec | Claude, planner | Two names for one tag went unnoticed. | we compared them | one name, written in one place | [P07](21_ai_usage.md#5-where-the-models-failed), D444 |

<a id="tools"></a>

## Tools: simulators, layout flow, PDK, board software

Behaviour of tools that surprised us. Some are faults, some are rules we did not know.

| # | When | Who / what | What went wrong | How found | Fix | Reference |
|---|---|---|---|---|---|---|
| <a id="b73"></a>B73 | 16 Nov | pdngen | The power grid generator cuts its straps at a macro and gives no error. | layout run, understood on 25 Nov | own straps | D128, D129 |
| <a id="b74"></a>B74 | 16 Nov | LibreLane | The flow crashed while reading the report of a failed LVS check. | [layout](https://github.com/NotCleo/JS-PE/actions/runs/43845628155) | goes away when LVS passes | D062, D128 |
| <a id="b75"></a>B75 | 24 Nov | pdngen, precheck | Cut straps became power pins in the wrong place. The Tiny Tapeout check rejects them. | [precheck](https://github.com/NotCleo/JS-PE/actions/runs/45493556558) | one full-height pin per strap | D130 |
| <a id="b76"></a>B76 | until 5 Dec | LibreLane | The slew check runs on no corner by default, so 15 violations did not stop the run. | reading the counts | counts read in every run | D369 |
| <a id="b77"></a>B77 | 6 to 8 Dec | OpenROAD | Repair works with estimated wires. Violations came back after the real routing. | layout | limits on wire length, larger margins | D369, D433, D436 |
| <a id="b78"></a>B78 | 3 to 7 Dec | Tiny Tapeout action | The build action moved to newer tools. A stricter short check failed the same design. | [layout](https://github.com/NotCleo/JS-PE/actions/runs/47531657533) | power grid drawn again | D370 |
| <a id="b79"></a>B79 | 8 Dec | Yosys | A newer version used output pad cells as normal buffers. Placement stopped. | [layout](https://github.com/NotCleo/JS-PE/actions/runs/48069663713) | pad cells excluded | D434 |
| <a id="b80"></a>B80 | 7 to 8 Dec | OpenROAD | With the memory in the middle, routing ended with over 800 errors, twice. | [layout](https://github.com/NotCleo/JS-PE/actions/runs/47908081007) | memory stays in the corner | D430 |
| <a id="b81"></a>B81 | 8 Dec | ABC | Merged our select signals into other logic, so the timing of one mode could not be checked alone. | timing report | fixed cells; later removed with the feature | D435, D437 |
| <a id="b82"></a>B82 | until 10 Dec | Icarus, cell models | Cells start as "unknown" and some logic keeps it for ever. Correct tests failed. | trace of one failure | random start values | D439, D441 |
| <a id="b83"></a>B83 | 20 Nov | Icarus 12 | The packaged version cannot run the cell models of the PDK. | local run | fixed newer version everywhere | D122, D456 |
| <a id="b84"></a>B84 | 16 Dec | Icarus | Ignores all setup and hold checks of a delay file. | planning the delay runs | own checker, tested with known cases | D454 |
| <a id="b85"></a>B85 | 16 Dec | OpenSTA | Matched 43 of 102 866 pins from a normal waveform file. | count of matched pins | waveforms taken at cell pins | D453 |
| <a id="b86"></a>B86 | 8 Dec | Yosys | The induction proof against the older version did not finish. | equivalence run | nearer reference, proven in two steps | D429 |
| <a id="b87"></a>B87 | 17 Dec | OSS CAD Suite | Its simulator starter brings its own Python and breaks our tests. | container audit | own small starter | D540 |
| <a id="b88"></a>B88 | 17 Dec | MicroPython | A new system clock leaves the UART clock at 48 MHz: 4 % wrong at 50 MHz. | reading its source | both clocks set | D465 |
| <a id="b89"></a>B89 | 17 Dec | MicroPython | Pins above 31 fail silently in the programmable IO without a base setting. | reading its source | base set in three scripts | D465 |
| <a id="b90"></a>B90 | 17 Dec | RP2350 | A floating input reads high on early chips. | reading the errata | written in the board script | commit `db4408e` |

<a id="ci"></a>

## CI

Faults of the CI set-up and limits of its machines.

| # | When | Who / what | What went wrong | How found | Fix | Reference |
|---|---|---|---|---|---|---|
| <a id="b91"></a>B91 | 14 to 19 Nov | CI | The docs check failed from the first push, 42 times in a row. | the model itself, five days later | [fixed](https://github.com/NotCleo/JS-PE/actions/runs/44563418209) | [F08](21_ai_usage.md#5-where-the-models-failed) |
| <a id="b92"></a>B92 | 25 Nov | CI | The layout viewer job failed on a branch, so a run with every check passed was red. | [run](https://github.com/NotCleo/JS-PE/actions/runs/45553919240) | the same job passes on main | D131 |
| <a id="b93"></a>B93 | 1 Dec | CI | Three proof jobs failed because the download of the tools hit a request limit. | [run](https://github.com/NotCleo/JS-PE/actions/runs/46629079939) | fixed version, checksum, cache | D281 |
| <a id="b94"></a>B94 | 10 to 14 Dec | CI | All gate-level tests in one job reached the limit of 6 hours. | [first attempt](https://github.com/NotCleo/JS-PE/actions/runs/48616493672) cancelled | shards of 21 to 46 min | [F03](21_ai_usage.md#5-where-the-models-failed), D446 |
| <a id="b95"></a>B95 | 10 Dec | CI | A pushed tag started layout and tests, because path filters do not apply to tags. | we saw the runs | branches only | D445 |
| <a id="b96"></a>B96 | 15 Dec | CI | All 3 491 tests passed, then the job was cancelled at its limit of 120 minutes. | [run](https://github.com/NotCleo/JS-PE/actions/runs/49528396266) | limit raised, later shards | D452, D475 |
| <a id="b97"></a>B97 | 16 Dec | CI | The package server refused the simulator. | red run on main | simulator from the fixed suite | D456 |
| <a id="b98"></a>B98 | 16 to 17 Dec | CI | The PDK download timed out in gds, power, sdf and full. | red runs | cache and five tries | commit `b824669` |
| <a id="b99"></a>B99 | 15 Dec | CI | On a slow machine the simulated USB device answered in 6.6 s. Linux waits 5 s. | [run](https://github.com/NotCleo/JS-PE/actions/runs/49590575074) | stated; it passes on normal machines | [log index](23_log_index.md) |
| <a id="b100"></a>B100 | 15 Dec | CI | Linux gave up on the simulated Ethernet after 3 s; one exchange needs 3.6 to 5 s. | [run](https://github.com/NotCleo/JS-PE/actions/runs/49502866094) | Linux timer raised in the test | D451 |

<a id="public-references"></a>

## Public references we relied on

Outside decoders, standards and programs that did not match a correct signal, or that corrected us.

| # | When | Who / what | What went wrong | How found | Fix | Reference |
|---|---|---|---|---|---|---|
| <a id="b101"></a>B101 | 17 Dec | sigrok, LPC | The decoder reads neither writes nor wait states, not even ideal ones. The rule of the trial needed it. | trial | stays a FAIL; our own decoder does not count | D541 |
| <a id="b102"></a>B102 | 7 Dec | sigrok, DMX512 | Loses sync when no pause follows the stop bits, which the standard allows. | cross-check | noted; bytes pass with the UART decoder | [verification 14](08_verification.md#failures-and-their-root-causes) |
| <a id="b103"></a>B103 | 7 Dec | sigrok, Modbus | Splits frames at 28 bits of silence, not at 1.5 characters. | cross-check | noted | [verification 14](08_verification.md#failures-and-their-root-causes) |
| <a id="b104"></a>B104 | 7 Dec | sigrok, UART | Reads the error signal of a smart card as a character, and one noisy sample as the bit. | cross-check | noted | [verification 14](08_verification.md#failures-and-their-root-causes) |
| <a id="b105"></a>B105 | 7 Dec | sigrok, WS2812 | Needs a pulse over 50 % for a one. The SK6812 has exactly 50 %. A pause also changes the bit. | cross-check | noted | [verification 14](08_verification.md#failures-and-their-root-causes) |
| <a id="b106"></a>B106 | 7 Dec | sigrok, CAN | Warns about an acknowledge of two bits, which CAN FD allows. | cross-check | noted; all data equal | [verification 14](08_verification.md#failures-and-their-root-causes) |
| <a id="b107"></a>B107 | 7 Dec | sigrok, JTAG | Counts a bit in a state where the standard shifts none. | cross-check | noted | [verification 14](08_verification.md#failures-and-their-root-causes) |
| <a id="b108"></a>B108 | 7 Dec | sigrok, PS/2 | Prints a word only when a 12th clock edge comes. A frame has 11. | cross-check | noted | [verification 14](08_verification.md#failures-and-their-root-causes) |
