# docs: every page and the question it answers

[Root README](../README.md) · [Start-here guide](../template/README.md)

- Start with the [write-up](01_writeup.md) for the design in one read, or [info.md](info.md) for the datasheet.
- Every number names its test or CI run. Every result says whether it is from simulation, proofs, the layout or the FPGA prototype.
- Every count and figure comes from [numbers.json](numbers.json), and the parts between `<!-- name:begin -->` and `<!-- name:end -->` are written by a script. Change the source, then run `./cleo.sh refresh-docs`.
- `make check` refuses dead links, old counts and images that are too large.

## Where to start

- 15-minute overview: [write-up](01_writeup.md), then [limits](17_limits.md).
- 30-minute check of the layout and the verification: [all methods in one table](08_verification.md#2-all-methods-in-one-table), [timing](06_timing.md#1-slack-per-corner), [flow and CI](13_implementation.md), [reports of each step](../files/README.md), [run behind each number](23_log_index.md).
- Process and AI: [story](20_story.md), [bugs](19_bugs.md), [AI usage](21_ai_usage.md), [decisions](18_decisions.md).

## Every page, in reading order

The numbers give the order in which a reader is most likely to open the pages: what it is and what it is for (01, 02), how it works (03 to 07), whether it holds (08 to 12), the layout and its figures (13 to 15), the waveforms (16), what we do not claim (17), and the record of the work (18 to 24).

| No. | Page | What is in it |
|---|---|---|
| - | [info](info.md) | Tiny Tapeout datasheet: how it works, how to test it, pins (the name is fixed by the template) |
| 01 | [Write-up](01_writeup.md) | the whole project in 15 minutes: idea, reasons, evidence, limits |
| 02 | [Applications](02_applications.md) | what the chip is for: sensor, controller, monitor, bridge, fault injector |
| 03 | [Architecture](03_architecture.md) | blocks, timing clock by clock, memory, host link, and why it is built this way |
| 04 | [Instruction set](04_isa.md), [card](04_isa_card.pdf) | every opcode, guard, register and directive; the same on two printed pages |
| 05 | [Protocols](05_protocols.md) | 130 rows of program and role: size, rate, options, tests; the flexibility trial |
| 06 | [Timing](06_timing.md) | slack per corner, clock rules, reaction times, clocks per scenario |
| 07 | [Wiring](07_wiring.md) | pins, external parts and a drawing for every case |
| 08 | [Verification](08_verification.md) | [all methods in one table](08_verification.md#2-all-methods-in-one-table), results and gaps |
| 09 | [Driver bench](09_driver_bench.md) | stock Linux drivers and OpenOCD against a device with one fault, row by row |
| 10 | [Demo: a new protocol](10_demo_new_protocol.md) | a game controller bus added after the freeze, every command with output and time |
| 11 | [Demo: hot swap](11_demo_hotswap.md) | programs loaded, stopped and replaced while others run |
| 12 | [Budgets](12_budgets.md) | what each program uses and [which pairs fit together](budget_pairs.csv) |
| 13 | [Implementation](13_implementation.md) | from the RTL to the layout: flow, settings, memory supply, CI |
| 14 | [Area](14_area.md) | area by cell, module and block |
| 15 | [Power](15_power.md) | power per workload and corner, supply drop |
| 16 | [Waveforms](16_waveforms.md) | how to read the panels on the website |
| 17 | [Limits](17_limits.md) | everything we do not claim, with the reason |
| 18 | [Decisions](18_decisions.md) | every choice, its reason and the rejected option, oldest first |
| 19 | [Bugs](19_bugs.md) | every bug and mistake, by cause, with its fix |
| 20 | [Story](20_story.md) | the project in time order, with every step back |
| 21 | [AI usage](21_ai_usage.md) | who did what, tokens, failures of the models |
| 22 | [Software](22_software.md) | assembler, simulator, host library, every script |
| 23 | [Log index](23_log_index.md) | the CI run behind every number, how we used CI |
| 24 | [Miscellaneous](24_misc.md) | the run of each count, layout experiments, origin of copied files |

## Before a release

1. `./cleo.sh refresh-docs` on a clean tree; commit what it changes.
2. New layout: copy its reports into [files/](../files/README.md) first. New result of a CI run or of a board: change it with its run in [results.yaml](ci/results.yaml), then repeat step 1.
3. A full run on main (`full.yaml`, every Sunday or by hand); put its number of slow tests into [results.yaml](ci/results.yaml).
4. `./cleo.sh docs`: 0 findings.
5. Look at the README, the drawings and the layout pictures in light and dark.
6. Every check on main is green; the badges show it.
7. Rebuild the website: `gh workflow run site.yaml -R NotCleo/cleo`. Open every page once.
8. Tag, write the release page, and add the runs to the [log index](23_log_index.md).

## Folders

| Folder | What is in it |
|---|---|
| [spec/](spec/README.md) | the specification the RTL was written from, and design notes |
| [scenarios/](scenarios/README.md) | the 303 scenarios with cycle and power data |
| [ci/](ci) | [runs.csv](ci/runs.csv), one row per CI run; [results.yaml](ci/results.yaml), the results that only a run can give; three charts |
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
| [images/margin_can_rx.svg](images/margin_can_rx.svg) | CAN receiver, clock error against sync jump | verification |

The drawings of the chip and the protocols are in [diagrams/](../diagrams/README.md).

## Deliverables

| Deliverable | Where | What it is |
|---|---|---|
| RTL | [src/](../src), [module guide](03_architecture.md#3-modules) | 19 Verilog-2005 modules, frozen |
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
| Documents | [docs/](../docs), [datasheet](info.md), [write-up](01_writeup.md) | the pages above; the [CI run](23_log_index.md) behind each number |
| Scripts | [scripts/](../scripts/README.md) | checks, reports and flow helpers, who calls each |
| Diagrams and wiring guides | [diagrams/](../diagrams/README.md) | 69 numbered diagrams; also schematics and wiring guides |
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
