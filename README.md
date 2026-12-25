![](../../workflows/gds/badge.svg) ![](../../workflows/docs/badge.svg) ![](../../workflows/test/badge.svg) ![](../../workflows/verify/badge.svg)

> Entry to the Jane Street Protocol Emulator ASIC competition. Judged version: tag submission-v2. Developed in this repository since 14 Nov 2026; the commits before 20 Nov were squashed into one.

<a id="1-summary"></a>

# Cleo

<p>
  <img alt="Cleo's layout in the Tiny Tapeout GDS viewer" src="docs/images/floorplan.jpeg" width="49%">
  <img alt="Labelled layout of Cleo: the GDS picture with the area of each block outlined and the pins on the top edge" src="diagrams/layout/layout_map.png" width="49%">
</p>

*Left: the layout in the Tiny Tapeout GDS viewer, with the program memory at bottom left, logic in the middle and fill cells on the right. Right: the same picture with each block outlined.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/01_concepts/architecture.dark.svg">
  <img alt="Cleo architecture: pin plane, host link, FIFOs, arbiter, SRAM, feeder, four engines, shared flags and LFSR, Ethernet receiver, with 27 numbered connections" src="diagrams/01_concepts/architecture.light.svg">
</picture>

*Every block and connection is an instance or a port in [src/](src/tt_um_notcleo_jspe.v). Blocks, timing and the reasons behind them: [ARCHITECTURE](docs/architecture.md).*

## 1. Cleo: a programmable protocol emulator ASIC

The [challenge](https://blog.janestreet.com/protocol-emulator-asic-competition/) asks for a small open-source chip that can take the place of UART, SPI, I2C and other devices, and it asks first whether the chip can be reprogrammed for protocols it was not designed for. Cleo is our answer.

### 1.1 What the chip does

- **A protocol is a program, not a block.** Every instruction is written `guard : operation`. The guard is an event: a pin edge, a timer tick, a byte from the host. An engine holds one instruction and carries it out in the clock its event arrives.
- **Four engines run side by side.** Each has its own timer, shifter and four logical pins, so one chip can be a UART and an SPI controller at once, or a bridge between two buses. An input edge becomes an output edge 3–4 clocks later (70–90 ns at 50 MHz), whatever the program.
- **Deadlines are checked before anything runs.** Each engine's memory slots are fixed, so the assembler can work out the longest path between two events and refuses a program that misses a `.deadline` it states.
- **Only 10BASE-T receive has hardware of its own.** Ten million bits per second at a 40 MHz clock leave a program too little time. Everything else, Ethernet transmit included, is a program.
- **Size and state.** IHP SG13 130 nm, 8x4 Tiny Tapeout tiles, rated at 50 MHz, 512 words of program memory. The layout passes every sign-off check; the chip has not been made, and we claim no hardware result.

<a id="flexibility-after-the-rtl-freeze"></a>

### 1.2 The three things it does best

- **Reacting on time, with a check to show it.** The assembler's bound was compared with the simulator over 4 slot maps and 4 phases and was never too short ([test_bounds.py](sw/tests/test_bounds.py), [test_sweep.py](sw/tests/test_sweep.py), [diagram](diagrams/04_verification/v04_bounds.light.svg)). *Conditions:* it covers the paths a program marks; 44 of 112 programs carry 118 `.deadline` checks. *Untested:* the other 68 rely on the sweep and their own tests, and pad and board delays are not measured.
- **Running protocols nobody picked.** After the freeze, a public random beacon drew five protocols from a list of 25, with 72 hours each and the pass rules published first. Four passed: TDM audio, EM4100, Qi backchannel and SEGA Maple. LPC works at RTL and gate level but failed the sigrok decoder criterion ([rules and results](docs/protocols.md#8-flexibility-trial), [gate-level run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595)). *Conditions:* unchanged RTL; EM4100 and Qi ran on the RTL with scaled bit times. *Untested:* real devices.
- **The two uses the organisers describe.** Cleo stands in for an I2C sensor and stretches the clock on one chosen read, and no other; and one chip is reloaded from UART to SPI to I2C without a reset or a power cycle. Tests: [ISS](sw/tests/test_usecases.py) (five reads, five orders) and [RTL](test/test_usecases.py) ([system-test run](https://github.com/NotCleo/JS-PE/actions/runs/51518109739), [how to set it up](docs/applications.md)). *Conditions:* the partner devices are models. *Untested:* a real driver, and the RP2350 script on a board.

<a id="3-try-it-add-a-protocol"></a><a id="writing-your-own-protocol"></a><a id="75-writing-your-own-protocol"></a><a id="adding-or-modifying-a-protocol-post-silicon-4-steps"></a><a id="adding-or-changing-a-protocol-after-tape-out"></a>

### 1.3 Protocols, and how to add one

- **What runs:** [UART](docs/protocols.md#fam-uart) and its buses, [SPI](docs/protocols.md#fam-spi), [I2C](docs/protocols.md#fam-i2c) and SMBus, [bridges](docs/protocols.md#fam-bridges), [USB low speed](docs/protocols.md#fam-usb), [10BASE-T and MDIO](docs/protocols.md#fam-eth), [CAN](docs/protocols.md#fam-can), [JTAG, SWD and SWO](docs/protocols.md#fam-debug), [PS/2](docs/protocols.md#fam-ps2), [Manchester](docs/protocols.md#fam-manchester), [LEDs and motors](docs/protocols.md#fam-pulse), [sensors](docs/protocols.md#fam-sensors), [audio, time codes and more](docs/protocols.md#fam-other). That is 130 rows of program and role in 16 families, all in [PROTOCOLS](docs/protocols.md).
- **Who does what:** bits, timing, sampling and acknowledges run on the chip. The RP2350 on the demo board loads programs and handles bytes and higher layers, such as USB descriptors. The PC only assembles programs and runs the tests.
- **A new protocol needs no RTL.** `python3 sw/trial/new_protocol.py --dry <name>` sets up a program, a design note and two tests around a working transmitter. Write the program, assemble it, test it on the simulator, then on the RTL. All steps, with expected output and times: [template/](template/README.md).
- **Good files to edit first:** [uart_tx.s](docs/spec/programs/uart_tx.s) (8 words), [new_protocol.py](sw/trial/new_protocol.py) and [uart_echo.yaml](scenarios/uart_echo.yaml), a test bench of two programs in one file.

The whole UART transmitter, 8N1; the lines before it only set the bit time:

```asm
idle:   @hrx  : nop                     ; line idle: wait for the host
        tsync                           ; fresh bit grid
tx:     pull  S                         ; next character
        @tick : p0 <- 0                 ; start bit
        loop { @tick : p0 <- out }      ; data bits, LSB first
stop:   @tick : p0 <- 1                 ; stop bit
        .deadline 10, tx                ; the next start bit may not be late (its .assume line is left out here)
        jrx   tx                        ; another character is waiting: back to back
        jmp   idle
```

```sh
mkdir -p build && python3 sw/jspe_asm.py -D CLK_HZ=50000000 docs/spec/programs/uart_tx.s -o build/uart_tx
python3 -m pytest -q sw/tests/test_uart.py -k tx_rates    # the simulator checks the bits, 3 s
```

Fastest rates in simulation, at 50 MHz unless noted:

| Protocol | Rate |
|---|---|
| UART | TX 4.5 Mbaud, RX 3.3 Mbaud |
| SPI | controller 6.25 MHz, target 4 MHz, monitor 12.5 MHz |
| I2C | controller 0.83 MHz, target 400 kHz |
| CAN 2.0A/B | 1 Mbit/s |
| USB low speed, 10BASE-T | 1.5 Mbit/s at 48 MHz, 10 Mbit/s at 40 MHz |
| JTAG, SWD probe | 6.25 MHz, 8.3 MHz |

<a id="5-verification-and-sign-off"></a><a id="6-verification-and-sign-off"></a>

### 1.4 How we verified it

- **Simulator first.** The instruction-set simulator (ISS) was written from the spec before the RTL, and every program is tested on it against bus models that share no code with it. The RTL then has to match the simulator on all 24 output pad bits in every clock: 193/193 system tests at RTL, plus random programs for 27.9 million clocks.
- **Proofs, and a test of the proofs.** 232 formal properties proven over 15 blocks. To check that they notice anything, we planted errors in the RTL: 327 of 332 mutants caught, 5 equivalent to the original.
- **The layout is checked as well.** The system tests pass on the post-layout netlist, ten of them again with real delays, and the netlist is proven equal to the RTL. A second copy of the design in Hardcaml, all 19 modules, is proven equivalent too ([src_hardcaml/](src_hardcaml/README.md)).
- **Partners we did not write.** OpenOCD debugs through Cleo's JTAG and SWD targets, Linux lists it as a USB keyboard and resolves its address over Ethernet, and sigrok decodes 361 of 373 captures; the 12 others are explained one by one. All of this is simulation.

| Check | Result | Run |
|---|---|---|
| Assembler and simulator tests | 4 085 pass | [verification run](https://github.com/NotCleo/JS-PE/actions/runs/51518109734) |
| RTL block tests | 65 pass | [system-test run](https://github.com/NotCleo/JS-PE/actions/runs/51518109739) |
| System tests on the RTL | 193/193 | [system-test run](https://github.com/NotCleo/JS-PE/actions/runs/51518109739) |
| System tests on the post-layout netlist | 191/191 (the 2 use-case tests: next gds run) | [gate-level run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595) |
| Formal | 232 properties proven, 329 covers reached | [verification run](https://github.com/NotCleo/JS-PE/actions/runs/50610209062) |
| Netlist against RTL | 2 691 + 18 functions proven equal | [netlist-equivalence run](https://github.com/NotCleo/JS-PE/actions/runs/50610219945) |
| Timing simulation, slow corner | 10 of 10, no violation | [SDF timing run](https://github.com/NotCleo/JS-PE/actions/runs/50610217136) |

**Run it again:** `make check` (seconds), `make test-par J=8` (all system tests), `make formal B=arb T="prove cover"` (one block's proofs). Every method, its result and its blind spot: [VERIFICATION](docs/verification.md).

### 1.5 How we used LLMs

- **Who wrote what.** Claude wrote the RTL, the tools, the tests, the proofs and the documents. Our team set the requirements and rules, chose the architecture and made the 65 decisions logged as our team's in [DECISIONS](docs/decisions.md).
- **We did not trust the model's word.** The spec came first, the bus models were written apart from the programs, the RTL is compared with the simulator in every clock, the proofs are tested with planted errors, and CI repeats tests and proofs on every change to the code. Our team checked results and review reports, not every line of RTL.
- **It went wrong 25 times, and we wrote each one down.** The worst: a layout error blamed on the wrong cause cost nine days on a quarter of the memory. Six of the 25 were false claims by the model.
- Method, tokens per model, and every failure with its fix: [AI_USAGE](docs/ai_usage.md).

## 2. Team

- Team name: Iris
- Submission name: Cleo
- Team members: Amruth Ayaan Gulawani, Joel Dan Philip, Arya Thakkar

| Date of submission | Commit SHA | Release tag | GitHub Actions run (passed) | Licence | Licence link |
|---|---|---|---|---|---|
| Not sent: tagged 24 Dec 2026, superseded by v2 | 6fdf0da | [submission-v1](https://github.com/NotCleo/JS-PE/releases/tag/submission-v1) | [gds run](https://github.com/NotCleo/JS-PE/actions/runs/51531819193) | Apache-2.0 | [LICENSE](LICENSE) |
| `<SUBMIT-DATE>` | this tag | submission-v2 | see release | Apache-2.0 | [LICENSE](LICENSE) |

## 3. Contents

| Item | Description | Links |
|---|---|---|
| Links | layout viewers, website, challenge | [section 4](#4-links) |
| Repository structure | top-level folders and files | [section 5](#5-repository-structure) |
| Power | power from simulated activity, per scenario; IR drop | [6.1](#61-power), [POWER](docs/power.md) |
| Timing | slack, clocks, reaction times, cycle counts | [6.2](#62-timing), [TIMING](docs/timing.md) |
| Area | cells by kind, by module and by block | [6.3](#63-area), [AREA](docs/area.md) |
| Protocols | every program: modes, options, rates, tests | [1.3](#13-protocols-and-how-to-add-one), [PROTOCOLS](docs/protocols.md) |
| Waveforms | how to read them, and the signals of each protocol | [WAVEFORMS](docs/waveforms.md), [gallery](https://notcleo.github.io/cleo-gallery/#waveforms) |
| Wiring and schematics | <a id="44-external-parts-per-protocol"></a><a id="74-io-usage-per-protocol"></a>external parts, pins, a drawing per protocol | [WIRING](docs/wiring.md), [parts](docs/wiring.md#5-external-parts-per-protocol), [pins](docs/wiring.md#6-io-usage-per-protocol), [gallery](https://notcleo.github.io/cleo-gallery/#wiring) |
| Architecture | blocks, memory, host link, design reasons, glossary | [1.1](#11-what-the-chip-does), [ARCHITECTURE](docs/architecture.md), [gallery](https://notcleo.github.io/cleo-gallery/#architecture) |
| ISA | 67 instructions, guards, registers, directives | [ISA](docs/isa.md), [card (PDF)](docs/isa_card.pdf), [gallery](https://notcleo.github.io/cleo-gallery/#isa) |
| Software | assembler, simulator, host library, scripts | [SOFTWARE](docs/software.md), [gallery](https://notcleo.github.io/cleo-gallery/#software) |
| Deliverables | everything we hand over, with its path | [section 7](#7-deliverables) |
| Verification and sign-off | methods, results, how to rerun, blind spots | [1.4](#14-how-we-verified-it), [VERIFICATION](docs/verification.md), [gallery](https://notcleo.github.io/cleo-gallery/#verification) |
| Implementation | layout flow, settings, tools, CI workflows | [IMPLEMENTATION](docs/implementation.md), [gallery](https://notcleo.github.io/cleo-gallery/#implementation) |
| AI usage | who wrote what, checks, tokens, failures | [1.5](#15-how-we-used-llms), [AI_USAGE](docs/ai_usage.md) |
| Applications | sensor emulation, driver tests, monitors, fault injection | [APPLICATIONS](docs/applications.md), [gallery](https://notcleo.github.io/cleo-gallery/#applications) |
| Getting started | from clone to your own protocol to the demo board | [template/](template/README.md), [gallery](https://notcleo.github.io/cleo-gallery/#getting-started) |
| Limits | what Cleo cannot do and what is not shown | [LIMITS](docs/limits.md) |
| Decisions | every choice with its reason and the rejected option | [DECISIONS](docs/decisions.md) |

## 4. Links

| Resource | What it shows | Link |
|---|---|---|
| GDS viewer | the layout in 3D, all layers | [Tiny Tapeout GDS viewer](https://gds-viewer.tinytapeout.com/?pdk=ihp-sg13cmos5l&model=https%3A%2F%2Fnotcleo.github.io%2FJS-PE%2Ftinytapeout.oas) |
| GDS Explorer | the layout simulated in the browser, transistor by transistor | [Tiny Tapeout GDS Explorer](https://gds-explorer.tinytapeout.com/viewer?file=https%3A%2F%2Fnotcleo.github.io%2FJS-PE%2Ftinytapeout.oas&pdk=ihp-sg13cmos5l) |
| Website | diagrams, waveforms, wiring guides, project history | [Cleo gallery](https://notcleo.github.io/cleo-gallery/) |
| Challenge page | rules and judging | [Jane Street blog](https://blog.janestreet.com/protocol-emulator-asic-competition/) |

**GDS viewer**
- Drag to turn the chip, scroll to zoom. The pins are on the top edge.
- Key 1 hides the fill cells, key 2 the wiring of the top level. The large block at bottom left is the program memory.
- Click a cell, then key 4 zooms to it and key 3 shows it alone. The [labelled layout](#cleo) tells you which block it belongs to.

**GDS Explorer**
- It simulates the drawn transistors: set the inputs, run the clock and watch the outputs.
- Start with the clock and a reset; [the guide](template/README.md#9-the-board) lists what to click and what to expect.
- It is far slower than a chip: good for a reset or a few clocks, not for a whole protocol.

**Website**
- Each protocol has a waveform drawn from a recording of the real program; [WAVEFORMS](docs/waveforms.md) says how to read one.
- The numbered diagrams go from the chip down to one protocol; the steps of each are also [tables](diagrams/DIAGRAMS.md).
- The wiring part shows the schematic and the demo board connection of every protocol that needs parts.

## 5. Repository structure

Written by [scripts/repo_tree.py](scripts/repo_tree.py); the doc check fails if a top-level folder or file has no line here.

| Path | What it holds |
|---|---|
| [.claude/](.claude) | rules, phase commands and subagents for Claude Code |
| [.devcontainer/](.devcontainer) | the toolchain as a container |
| [.github/](.github) | CI workflows and shared install steps |
| [diagrams/](diagrams) | 68 numbered diagrams, schematics, wiring guides, their generator |
| [docs/](docs) | all documents, the spec and the protocol programs |
| [files/](files) | every file of the ASIC flow, step by step |
| [formal/](formal) | proofs, properties and planted errors |
| [host/](host) | MicroPython library and demos for the RP2350 |
| [scenarios/](scenarios) | test benches, one YAML file each |
| [scripts/](scripts) | checks, reports and flow helpers |
| [src/](src) | the RTL in Verilog, frozen |
| [src_hardcaml/](src_hardcaml) | the same RTL in Hardcaml, proven equivalent |
| [sw/](sw) | assembler, simulator, their tests, protocol template |
| [template/](template) | start here: guide from clone to board |
| [test/](test) | simulation of the chip with cocotb |
| [.gitignore](.gitignore) | files git leaves out |
| [CLAUDE.md](CLAUDE.md) | working rules the models followed |
| [LICENSE](LICENSE) | Apache-2.0 |
| [Makefile](Makefile) | every command; `make help` lists them |
| [PROGRESS.md](PROGRESS.md) | progress log of the AI-assisted work |
| [README.md](README.md) | this page |
| [info.yaml](info.yaml) | Tiny Tapeout project file: pins, sources, tiles |

## 6. Power, timing and area

All figures are for the frozen RTL (tag `rtl-freeze`), from the layout tools and simulation.

### 6.1 Power

| Workload | Clock | Typical corner, 1.20 V, 25 °C |
|---|---|---|
| Idle, no program running | 50 MHz | 10.78 mW |
| UART both ways at 1 Mbaud and SPI at 6.25 MHz | 50 MHz | 11.32 mW |
| 10BASE-T reception | 40 MHz | 8.76 mW |

Power hardly depends on the program, because the clock is never gated: idle costs 95 % of busy. Source: [power run](https://github.com/NotCleo/JS-PE/actions/runs/50610223642). Other corners, 54 workloads for 286 scenarios, and IR drop: [POWER](docs/power.md).

### 6.2 Timing

| Corner | Setup slack at 50 MHz | Hold slack | Violations |
|---|---|---|---|
| Slow, 1.08 V, 125 °C | 2.059 ns | 0.601 ns | 0 |
| Typical, 1.20 V, 25 °C | 6.194 ns | 0.283 ns | 0 |
| Fast, 1.32 V, −40 °C | 6.045 ns | 0.104 ns | 0 |

USB low speed runs at 48 MHz and 10BASE-T at 40 MHz. Source: [final sign-off run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595). Reaction times, clock rules and the cycle counts of every scenario: [TIMING](docs/timing.md).

### 6.3 Area

| Item | Value |
|---|---|
| Core area used, SRAM included | 41.1 % (our own limit: 60 %) |
| Standard cells | 33 473 cells, 451 751 µm² |
| Flip-flops among them | 2 573 |
| Program memory, 512 x 16 SRAM macro | 45 309 µm² |
| DRC, LVS, antenna, Tiny Tapeout precheck | clean |

Source: [final sign-off run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595). By module and by block: [AREA](docs/area.md).

The [labelled layout](#cleo) at the top of this page shows where each block sits.

<a id="8-where-to-look-reproduce-licence-and-credits"></a>

## 7. Deliverables

| Deliverable | Where | What it is |
|---|---|---|
| RTL | [src/](src) | 19 Verilog-2005 modules, frozen; CI fails if they change |
| Layout: GDS, OAS, LEF, netlist | [final sign-off run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595) | artifacts `tt_submission` and `GDS_logs` |
| Layout settings and constraints | [config.json](src/config.json), [files/05_CONSTRAINTS](files/05_CONSTRAINTS/README.md) | clock, die, macro placement, repair margins, the resolved SDC |
| Hardcaml port | [src_hardcaml/](src_hardcaml/README.md) | the same 19 modules in OCaml, proven equivalent |
| Start-here guide | [template/](template/README.md) | from clone to your own protocol to the board, with test skeletons |
| Spec | [docs/spec/](docs/spec) | requirements, architecture, pins, host interface, verification plan |
| ISA spec | [spec/isa.md](docs/spec/isa.md), [isa.yaml](docs/spec/isa.yaml) | the normative text, and the one source of every encoding |
| Assembler | [sw/jspe_asm.py](sw/jspe_asm.py) | program to load image, with the deadline check |
| Simulator (ISS) | [sw/jspe_iss.py](sw/jspe_iss.py) | the whole chip in Python, exact to the clock |
| Lint | [sw/jspe_lint.py](sw/jspe_lint.py) | finds registers a program reads before writing them |
| Host library | [host/jspe.py](host/jspe.py), [examples](host/examples/README.md) | MicroPython loader and streams for the RP2350, with demos |
| Programs | [docs/spec/programs/](docs/spec/programs) | 112 protocol programs and their design notes |
| Scenarios | [scenarios/](scenarios), [list](docs/scenarios/scenarios.csv) | benches in YAML, and 303 measured program and option cases |
| Tests | [test/](test/README.md), [sw/tests/](sw/tests) | system and block tests on the RTL; simulator and assembler tests |
| Formal proofs | [formal/](formal/RESULTS.md) | properties, planted errors and the result of each |
| Sign-off dossier | [files/](files/README.md) | one folder per flow step, from PDK to precheck, every file described |
| Documents | [docs/](docs), [datasheet](docs/info.md), [write-up](docs/writeup.md) | the pages of section 3; [LOG_INDEX](docs/log_index.md) names the CI run behind each number |
| Diagrams and wiring guides | [diagrams/](diagrams/DIAGRAMS.md) | 68 numbered diagrams, schematics and wiring guides, light and dark |
| Gallery | [website](https://notcleo.github.io/cleo-gallery/) | the diagrams, waveforms and wiring guides to browse |

<a id="9-reproduce-licence-and-credits"></a><a id="reproduce"></a>

## 8. Reproduce, licence and credits

Needs Python 3.11 or newer, Icarus Verilog, Verilator and Yosys.

```sh
git clone https://github.com/NotCleo/JS-PE && cd JS-PE
python3 -m venv .venv && . .venv/bin/activate && pip install -r test/requirements.txt
make check                                   # freeze, lint, structure, generated files, docs
make scenario S=scenarios/uart_echo.yaml     # one bench on the simulator
make test-par M=test_uart J=4                # UART on the RTL, in lockstep with the simulator, 2 min
```

`make help` lists every target; `scripts/fresh_clone_check.sh` runs the quick checks on a clean copy.

Counts as of 2026-12-24 (`src/` = tag `rtl-freeze`), all passing: 4 085 assembler and simulator tests, 232 formal properties and 329 covers in [verification run](https://github.com/NotCleo/JS-PE/actions/runs/51518109734); 193 system tests at RTL (15 of them trial tests) and 65 block tests in [system-test run](https://github.com/NotCleo/JS-PE/actions/runs/51518109739); gate level 191/191 (the 2 use-case tests run at gate level in the final gds run) in [gate-level run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595); SDF, netlist equivalence and power in [SDF timing run](https://github.com/NotCleo/JS-PE/actions/runs/50610217136), [netlist-equivalence run](https://github.com/NotCleo/JS-PE/actions/runs/50610219945) and [power run](https://github.com/NotCleo/JS-PE/actions/runs/50610223642). Any other count below belongs to the older run named with it.

- Licence: [Apache-2.0](LICENSE). Copies must keep the licence and the copyright notice.
- Thanks to Jane Street for the competition, and to Tiny Tapeout and IHP for the template, the flow and the process. Thanks also to the open-source EDA tools (LibreLane/OpenROAD, Yosys, SymbiYosys, Icarus Verilog, Verilator, cocotb), to Ken Pettit's IHP SRAM macro walkthrough, and to Anthropic's Claude.
- Code identifiers use the prefix `jspe_`, the project's working name; the chip is Cleo.
