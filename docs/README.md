# docs: every page and the question it answers

[Root README](../README.md) · [Start-here guide](../template/README.md)

- Start with the [write-up](writeup.md) for the design in one read, or [info.md](info.md) for the datasheet.
- Every number names its test or CI run. Every result is from simulation, proofs or the layout; there is no silicon yet.
- Parts between `<!-- name:begin -->` and `<!-- name:end -->` are written by a script. Change the script or its data, not the text.
- `make check` refuses dead links, old counts and images that are too large.

## Where to start

- 15-minute overview: [write-up](writeup.md), then [limits](limits.md).
- 30-minute check of the silicon and the verification: [all methods in one table](verification.md#2-all-methods-in-one-table), [timing](timing.md#1-slack-per-corner), [flow and CI](implementation.md), [reports of each step](../files/README.md), [run behind each number](log_index.md).
- Process and AI: [story](story.md), [bugs](bugs.md), [AI usage](ai_usage.md), [decisions](decisions.md).

## Understand the chip

| File | What a reader finds | Question it answers |
|---|---|---|
| [info.md](info.md) | the Tiny Tapeout datasheet page: how it works, how to test, pins | What is this chip? |
| [writeup.md](writeup.md) | the design, the results and the limits in one text | Why is it built this way, and does it work? |
| [architecture.md](architecture.md) | blocks, clock by clock timing, memory, host link, list of drawings | What is inside? |
| [isa.md](isa.md) | every opcode, guard, register and directive | How do I read or write a program? |
| [isa_card.pdf](isa_card.pdf) | the instruction set on a short card | What was that opcode again? |
| [protocols.md](protocols.md) | 130 rows of program and role: size, rate, options, tests, demo | Can it speak my protocol, how fast, and how was it tested? |
| [budgets.md](budgets.md) | engines, pads, memory, slots, clock and margin of every program; [every pair](budget_pairs.csv) | What fits on the chip together? |
| [demo_new_protocol.md](demo_new_protocol.md) | a game controller bus added after the freeze, every command with output and time | How do I add a protocol, and does that work? |
| [demo_hotswap.md](demo_hotswap.md) | programs loaded, started, stopped and replaced while others run, and the proof that these do not notice | Can I change one protocol without disturbing the rest? |
| [limits.md](limits.md) | everything we do not claim, with the reason | What can it not do? |

## Run it and connect it

| File | What a reader finds | Question it answers |
|---|---|---|
| [applications.md](applications.md) | sensor, controller, monitor, bridge, fault injector | What can I use it for? |
| [driver_bench.md](driver_bench.md) | stock Linux drivers and OpenOCD against a Cleo with one fault, row by row | What does a real driver do when the device misbehaves? |
| [software.md](software.md) | assembler, simulator, host library, every script | Which tool do I call? |
| [wiring.md](wiring.md) | pins, parts and a drawing for every case | How do I connect it? |
| [waveforms.md](waveforms.md) | how to read the panels of the gallery | What should I see on the wire? |

## Check our claims

| File | What a reader finds | Question it answers |
|---|---|---|
| [verification.md](verification.md) | methods, results, gaps, [all methods in one table](verification.md#2-all-methods-in-one-table) | How do you know it works? |
| [timing.md](timing.md) | slack, clock rules, reaction times, cycle counts per scenario | How fast is it? |
| [power.md](power.md) | power per workload and corner, supply drop | How much power does it take? |
| [area.md](area.md) | area by cell, module and block | How full is the die? |
| [implementation.md](implementation.md) | flow, settings, supply of the memory macro, CI | How did the RTL become a layout? |
| [log_index.md](log_index.md) | the run behind every number, how we used CI, statistics | Which run proves this number? |
| [ci/](ci) | [runs.csv](ci/runs.csv), one row per CI run, and three charts | What ran, when, for how long, with which result? |
| [scenarios/](scenarios/README.md) | the 303 scenarios with cycle and power data | Where is the raw data? |
| [trial_logs/](trial_logs/README.md) | output of the flexibility trial's local runs | What did the trial print? |

## See how it was built

| File | What a reader finds | Question it answers |
|---|---|---|
| [story.md](story.md) | the project in time order, with every step back | How did you get here? |
| [bugs.md](bugs.md) | every bug and mistake, by cause, with its fix | What went wrong, and what caused it? |
| [decisions.md](decisions.md) | the log of decisions, oldest first | Why this and not that? |
| [ai_usage.md](ai_usage.md) | who did what, tokens, failures of the models | What did the LLM do? |
| [ai/prompt-list/prompts.md](ai/prompt-list/prompts.md) | the prompts and the set-up of Claude Code | What did you ask it? |
| [spec/](spec/README.md) | the specification the RTL was written from, design notes | What was the plan? |
| [history/](history/README.md) | architecture candidates, reviews, the second try of the memory macro | What did you leave behind? |
| [misc.md](misc.md) | the run of each count, layout experiments, origin of copied files | Where does this file or count come from? |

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
| RTL | [src/](../src), [module guide](architecture.md#3-modules) | 19 Verilog-2005 modules, frozen |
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
| FPGA prototype | [fpga/](../fpga/README.md), [steps](../fpga/steps.md) | Cleo's RTL on two boards, a functional prototype, not the chip |
| Sign-off dossier | [files/](../files/README.md) | one folder per flow step, every file described |
| Documents | [docs/](../docs), [datasheet](info.md), [write-up](writeup.md) | the pages above; the [CI run](log_index.md) behind each number |
| Scripts | [scripts/](../scripts/README.md) | checks, reports and flow helpers, who calls each |
| Diagrams and wiring guides | [diagrams/](../diagrams/README.md) | 69 numbered diagrams, schematics and wiring guides |
| Gallery | [website](https://notcleo.github.io/cleo-gallery/) | the diagrams, waveforms and wiring guides to browse |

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
