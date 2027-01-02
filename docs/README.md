# docs: every page and the question it answers

[Root README](../README.md) · [Start-here guide](../template/README.md)

- Start with the [write-up](01_writeup.md) for the design in one read, or [info.md](info.md) for the datasheet.
- Every number names its test or CI run. Every result says whether it is from simulation, proofs, the layout or the FPGA prototype.
- Every count and figure comes from [numbers.json](numbers.json), and the parts between `<!-- name:begin -->` and `<!-- name:end -->` are written by a script. Change the source, then run `./cleo.sh refresh-docs`.
- `make check` refuses dead links, old counts and images that are too large.

## Where to start

- 15-minute overview: [write-up](01_writeup.md), then [limits](12_limits.md).
- 30-minute check of the layout and the verification: [all methods in one table](10_verification.md#2-all-methods-in-one-table), [timing](15_timing.md#1-slack-per-corner), [flow and CI](14_implementation.md), [reports of each step](../files/README.md), [run behind each number](24_log_index.md).
- Process and AI: [story](21_story.md), [bugs](23_bugs.md), [AI usage](20_ai_usage.md), [decisions](22_decisions.md).

## Every page, in reading order

The numbers are the order in which a judge or a new reader is most likely to open the pages:

- 01 to 03: what it is, how it works, and the instruction set that every program uses.
- 04 to 06: the tools, then the main claim: protocols that the chip was not designed for.
- 07 to 09: the protocols that run, together and replaced while others run.
- 10 to 12: how it was checked, and what is not claimed.
- 13: what it is for. 14 to 17: the layout and its figures.
- 18, 19: for work at the board and with the waveforms.
- 20 to 25: the record of the work.

| No. | Page | What is in it |
|---|---|---|
| - | [info](info.md) | Tiny Tapeout datasheet: how it works, how to test it, pins (the name is fixed by the template) |
| 01 | [Write-up](01_writeup.md) | the whole project in 15 minutes: idea, reasons, evidence, limits |
| 02 | [Architecture](02_architecture.md) | blocks, timing clock by clock, memory, host link, and why it is built this way |
| 03 | [Instruction set](03_isa.md), [card](03_isa_card.pdf) | every opcode, guard, register and directive; the same on two printed pages |
| 04 | [Software](04_software.md) | assembler, simulator, host library, every script |
| 05 | [Demo: a new protocol](05_demo_new_protocol.md) | a game controller bus added after the freeze, every command with output and time |
| 06 | [Flexibility trial](06_flexibility_trial.md) | five protocols drawn at random: rules, draw, results, failures |
| 07 | [Protocols](07_protocols.md) | 130 rows of program and role: size, rate, options, tests |
| 08 | [Demo: hot swap](08_demo_hotswap.md) | programs loaded, stopped and replaced while others run |
| 09 | [Budgets](09_budgets.md) | what each program uses and [which pairs fit together](budget_pairs.csv) |
| 10 | [Verification](10_verification.md) | [all methods in one table](10_verification.md#2-all-methods-in-one-table), results and gaps |
| - | [Every test file](test_index.md) | what each test file checks, why, how to run it, how long it takes; what is not tested, and why |
| 11 | [Driver bench](11_driver_bench.md) | stock Linux drivers and OpenOCD against a device with one fault, row by row |
| 12 | [Limits](12_limits.md) | everything we do not claim, with the reason |
| 13 | [Applications](13_applications.md) | what the chip is for: sensor, controller, monitor, bridge, fault injector |
| 14 | [Implementation](14_implementation.md) | from the RTL to the layout: flow, settings, memory supply, CI |
| 15 | [Timing](15_timing.md) | slack per corner, clock rules, reaction times, clocks per scenario |
| 16 | [Area](16_area.md) | area by cell, module and block |
| 17 | [Power](17_power.md) | power per workload and corner, supply drop |
| 18 | [Wiring](18_wiring.md) | pins, external parts and a drawing for every case |
| 19 | [Waveforms](19_waveforms.md) | how to read the panels on the website |
| 20 | [AI usage](20_ai_usage.md) | who did what, tokens, failures of the models |
| 21 | [Story](21_story.md) | the project in time order, with every step back |
| 22 | [Decisions](22_decisions.md) | every choice, its reason and the rejected option, oldest first |
| 23 | [Bugs](23_bugs.md) | every bug and mistake, by cause, with its fix |
| 24 | [Log index](24_log_index.md) | the CI run behind every number, how we used CI |
| 25 | [Miscellaneous](25_misc.md) | the run of each count, layout experiments, origin of copied files |

## Before a release

1. `./cleo.sh refresh-docs` on a clean tree; commit what it changes.
2. New layout: copy its reports into [files/](../files/README.md) first. New result of a CI run or of a board: change it with its run in [results.yaml](ci/results.yaml), then repeat step 1.
3. A full run on main (`full.yaml`, every Sunday or by hand); put its number of slow tests into [results.yaml](ci/results.yaml).
4. `./cleo.sh docs`: 0 findings.
5. Look at the README, the drawings and the layout pictures in light and dark.
6. Every check on main is green; the badges show it.
7. Rebuild the website: `gh workflow run site.yaml -R NotCleo/cleo`. Open every page once.
8. Tag, write the release page, and add the runs to the [log index](24_log_index.md).

## Folders

| Folder | What is in it |
|---|---|
| [spec/](spec/README.md) | the specification the RTL was written from, and design notes |
| [scenarios/](scenarios/README.md) | the 303 scenarios with cycle and power data |
| [ci/](ci) | [runs.csv](ci/runs.csv), one row per CI run; [results.yaml](ci/results.yaml), the results that only a run can give; [test_files.txt](ci/test_files.txt) and [test_times.csv](ci/test_times.csv), the source of the [test index](test_index.md); three charts |
| [trial_logs/](trial_logs/README.md) | output of the flexibility trial's local runs |
| [ai/prompt-list/](ai/prompt-list/prompts.md) | the prompts and the set-up of Claude Code |
| [history/](history/README.md) | architecture candidates, reviews, the second try of the memory macro |

## Pictures

| File | What it is | Used in |
|---|---|---|
| [images/floorplan.jpeg](images/floorplan.jpeg) | render of the final layout | README, datasheet |
| [images/margin_uart_rx_bit50.svg](images/margin_uart_rx_bit50.svg) | UART receiver, clock error against edge error, 50 clocks per bit | verification |
| [images/margin_uart_rx_bit16.svg](images/margin_uart_rx_bit16.svg) | the same at 16 clocks per bit | verification |
| [images/margin_spi_tgt.svg](images/margin_spi_tgt.svg) | SPI target, clock rate against set-up time | verification |
| [images/joybus_rtl.svg](images/joybus_rtl.svg) | four commands and three replies, recorded from the RTL | demo of a new protocol |
| [images/get_started.svg](images/get_started.svg), [images/get_started.cast](images/get_started.cast) | the terminal recording of [Get Started](../README.md#get-started) and its data | README |
| [images/margin_can_rx.svg](images/margin_can_rx.svg) | CAN receiver, clock error against sync jump | verification |

The drawings of the chip and the protocols are in [diagrams/](../diagrams/README.md).

## Deliverables

| Deliverable | Where | What it is |
|---|---|---|
| RTL | [src/](../src), [module guide](02_architecture.md#3-modules) | 19 Verilog-2005 modules, frozen |
| Layout: GDS, OAS, LEF, netlist | [layout run of the submission](https://github.com/NotCleo/JS-PE/actions/runs/52278803811) | artifacts `tt_submission` and `GDS_logs` |
| Layout settings and constraints | [config.json](../src/config.json), [files/05_CONSTRAINTS](../files/05_CONSTRAINTS/README.md) | clock, die, macro placement, margins, SDC |
| Hardcaml port | [src_hardcaml/](../src_hardcaml/README.md) | the same 19 modules in OCaml, proven equivalent |
| Start-here guide | [template/](../template/README.md) | from clone to your own protocol to the board |
| Spec | [docs/spec/](spec) | requirements, architecture, pins, host interface |
| ISA spec | [spec/isa.md](spec/isa.md), [isa.yaml](spec/isa.yaml) | the normative text, the source of every encoding |
| Assembler | [sw/jspe_asm.py](../sw/jspe_asm.py) | program to load image, with the deadline check |
| Simulator (ISS) | [sw/jspe_iss.py](../sw/jspe_iss.py) | the whole chip in Python, exact to the clock |
| Lint | [sw/jspe_lint.py](../sw/jspe_lint.py) | finds registers a program reads before writing them |
| Host library | [host/jspe.py](../host/jspe.py), [examples](../host/examples/README.md) | MicroPython loader for the RP2350, with demos |
| Programs | [docs/spec/programs/](spec/programs/README.md) | 112 programs with design notes, size and load time |
| Scenarios | [scenarios/](../scenarios/README.md), [list](scenarios/scenarios.csv) | benches in YAML, and 303 measured cases |
| Tests | [test/](../test/README.md), [sw/tests/](../sw/tests) | system and block tests, simulator and assembler tests |
| Formal proofs | [formal/](../formal/README.md), [results](../formal/RESULTS.md) | properties, planted errors and the result of each |
| FPGA prototype | [fpga/](../fpga/README.md), [steps](../fpga/steps.md) | Cleo's RTL twice on one board, a functional prototype, not the chip |
| Sign-off dossier | [files/](../files/README.md) | one folder per flow step, every file described |
| Documents | [docs/](../docs), [datasheet](info.md), [write-up](01_writeup.md) | the pages above; the [CI run](24_log_index.md) behind each number |
| Scripts | [scripts/](../scripts/README.md) | checks, reports and flow helpers, who calls each |
| Diagrams and wiring guides | [diagrams/](../diagrams/README.md) | 74 numbered diagrams; also schematics and wiring guides |
| Website | [notcleo.github.io/cleo](https://notcleo.github.io/cleo/) | these pages with search; [diagrams, waveforms and wiring guides](https://notcleo.github.io/cleo/gallery/) to browse |

## Guides of the folders

Each says what every file in the folder is for.

- [spec](spec/README.md)
- [programs](spec/programs/README.md)
- [scenario data](scenarios/README.md)
- [history](history/README.md)
- [trial logs](trial_logs/README.md)
- [diagrams](../diagrams/README.md)
- [diagram generators](../diagrams/gen/README.md)
- [diagram template](../diagrams/template/README.md)
- [files](../files/README.md)
- [formal](../formal/README.md)
- [fpga](../fpga/README.md)
- [host](../host/README.md)
- [host examples](../host/examples/README.md)
- [scenarios](../scenarios/README.md)
- [scripts](../scripts/README.md)
- [src_hardcaml](../src_hardcaml/README.md)
- [sw](../sw/README.md)
- [template](../template/README.md)
- [protocol template](../template/protocol/README.md)
- [test templates](../template/verification/README.md)
- [test](../test/README.md)
- [tools](../tools/README.md)
