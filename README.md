![](../../workflows/gds/badge.svg) ![](../../workflows/docs/badge.svg) ![](../../workflows/test/badge.svg) ![](../../workflows/verify/badge.svg)

> Entry to the Jane Street Protocol Emulator ASIC competition. Judged version: tag submission-v2.

<a id="1-summary"></a>

# Cleo

## 1. Cleo: a programmable protocol emulator ASIC

The [challenge](https://blog.janestreet.com/protocol-emulator-asic-competition/) asks for a small open-source chip that can take the place of UART, SPI, I2C and other devices, and it asks first whether the chip can be reprogrammed for protocols it was not designed for. Cleo is our answer.

### 1.1 What the chip does

- **A protocol is a program, not a block.** Every instruction is written `guard : operation`. The guard is an event: a pin edge, a timer tick, a byte from the host. An engine holds one instruction and carries it out in the clock its event arrives.
- **Four engines run side by side.** Each has its own timer, shifter and four logical pins, so one chip can be a UART and an SPI controller at once, or a bridge between two buses. An input edge becomes an output edge 3–4 clocks later (70–90 ns at 50 MHz), whatever the program.
- **Deadlines are checked before anything runs.** Each engine's memory slots are fixed, so the assembler can work out the longest path between two events and refuses a program that misses a `.deadline` it states.
- **Only 10BASE-T receive has hardware of its own.** Ten million bits per second at a 40 MHz clock leave a program too little time. Everything else, Ethernet transmit included, is a program.
- **Size and state.** IHP SG13 130 nm, 8x4 Tiny Tapeout tiles, rated at 50 MHz, 512 words of program memory. The layout passes every sign-off check; the chip has not been made, and we claim no hardware result.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/01_concepts/architecture.dark.svg">
  <img alt="Cleo architecture: pin plane, host link, FIFOs, arbiter, SRAM, feeder, four engines, shared flags and LFSR, Ethernet receiver, with 27 numbered connections" src="diagrams/01_concepts/architecture.light.svg">
</picture>

*Every block and connection is an instance or a port in [src/](src/tt_um_notcleo_jspe.v). Blocks, timing and the reasons behind them: [ARCHITECTURE](docs/ARCHITECTURE.md).*

<a id="flexibility-after-the-rtl-freeze"></a>

### 1.2 The three things it does best

- **Reacting on time, with a check to show it.** The assembler's bound was compared with the simulator over 4 slot maps and 4 phases and was never too short ([test_bounds.py](sw/tests/test_bounds.py), [test_sweep.py](sw/tests/test_sweep.py), [diagram](diagrams/04_verification/v04_bounds.light.svg)). *Conditions:* it covers the paths a program marks; 44 of 112 programs carry 118 `.deadline` checks. *Untested:* the other 68 rely on the sweep and their own tests, and pad and board delays are not measured.
- **Running protocols nobody picked.** After the freeze, a public random beacon drew five protocols from a list of 25, with 72 hours each and the pass rules published first. Four passed: TDM audio, EM4100, Qi backchannel and SEGA Maple. LPC works at RTL and gate level but failed the sigrok decoder criterion ([rules and results](docs/PROTOCOLS.md#8-flexibility-trial), [gate-level run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595)). *Conditions:* unchanged RTL; EM4100 and Qi ran on the RTL with scaled bit times. *Untested:* real devices.
- **The two uses the organisers describe.** Cleo stands in for an I2C sensor and stretches the clock on one chosen read, and no other; and one chip is reloaded from UART to SPI to I2C without a reset or a power cycle. Tests: [ISS](sw/tests/test_usecases.py) (five reads, five orders) and [RTL](test/test_usecases.py) ([system-test run](https://github.com/NotCleo/JS-PE/actions/runs/51518109739), [how to set it up](docs/APPLICATIONS.md)). *Conditions:* the partner devices are models. *Untested:* a real driver, and the RP2350 script on a board.

<a id="3-try-it-add-a-protocol"></a><a id="writing-your-own-protocol"></a><a id="75-writing-your-own-protocol"></a><a id="adding-or-modifying-a-protocol-post-silicon-4-steps"></a><a id="adding-or-changing-a-protocol-after-tape-out"></a>

### 1.3 Protocols, and how to add one

- **What runs:** [UART](docs/PROTOCOLS.md#fam-uart) and its buses, [SPI](docs/PROTOCOLS.md#fam-spi), [I2C](docs/PROTOCOLS.md#fam-i2c) and SMBus, [bridges](docs/PROTOCOLS.md#fam-bridges), [USB low speed](docs/PROTOCOLS.md#fam-usb), [10BASE-T and MDIO](docs/PROTOCOLS.md#fam-eth), [CAN](docs/PROTOCOLS.md#fam-can), [JTAG, SWD and SWO](docs/PROTOCOLS.md#fam-debug), [PS/2](docs/PROTOCOLS.md#fam-ps2), [Manchester](docs/PROTOCOLS.md#fam-manchester), [LEDs and motors](docs/PROTOCOLS.md#fam-pulse), [sensors](docs/PROTOCOLS.md#fam-sensors), [audio, time codes and more](docs/PROTOCOLS.md#fam-other). That is 130 rows of program and role in 16 families, all in [PROTOCOLS](docs/PROTOCOLS.md).
- **Who does what:** bits, timing, sampling and acknowledges run on the chip. The RP2350 on the demo board loads programs and handles bytes and higher layers, such as USB descriptors. The PC only assembles programs and runs the tests.
- **A new protocol needs no RTL.** `python3 sw/trial/new_protocol.py --dry <name>` sets up a program, a design note and two tests around a working transmitter. Write the program, assemble it, test it on the simulator, then on the RTL. All steps, with expected output and times: [GETTING_STARTED](docs/GETTING_STARTED.md).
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

**Run it again:** `make check` (seconds), `make test-par J=8` (all system tests), `make formal B=arb T="prove cover"` (one block's proofs). Every method, its result and its blind spot: [VERIFICATION](docs/VERIFICATION.md).

### 1.5 How we used LLMs

- **Who wrote what.** Claude wrote the RTL, the tools, the tests, the proofs and the documents. Amruth Ayaan Gulawani (team lead) set the requirements and rules, chose the architecture and made the 65 decisions logged as the team lead's in [DECISIONS](docs/DECISIONS.md).
- **We did not trust the model's word.** The spec came first, the bus models were written apart from the programs, the RTL is compared with the simulator in every clock, the proofs are tested with planted errors, and CI repeats tests and proofs on every change to the code. The team lead checked results and review reports, not every line of RTL.
- **It went wrong 25 times, and we wrote each one down.** The worst: a layout error blamed on the wrong cause cost nine days on a quarter of the memory. Six of the 25 were false claims by the model.
- Method, tokens per model and terminal, failures and prompting rules: [AI_USAGE](docs/AI_USAGE.md).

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
| Repository structure | the file tree | [section 5](#5-repository-structure) |
| Power | power from simulated activity, per scenario; IR drop | [6.1](#61-power), [POWER](docs/POWER.md) |
| Timing | slack, clocks, reaction times, cycle counts | [6.2](#62-timing), [TIMING](docs/TIMING.md) |
| Area | cells by kind, by module and by block | [6.3](#63-area), [AREA](docs/AREA.md) |
| Protocols | every program: modes, options, rates, tests | [1.3](#13-protocols-and-how-to-add-one), [PROTOCOLS](docs/PROTOCOLS.md) |
| Waveforms | how to read them, and the signals of each protocol | [WAVEFORMS](docs/WAVEFORMS.md), [gallery](https://notcleo.github.io/cleo-gallery/#waveforms) |
| Wiring and schematics | <a id="44-external-parts-per-protocol"></a><a id="74-io-usage-per-protocol"></a>external parts, pins, a drawing per protocol | [WIRING](docs/WIRING.md), [parts](docs/WIRING.md#5-external-parts-per-protocol), [pins](docs/WIRING.md#6-io-usage-per-protocol), [gallery](https://notcleo.github.io/cleo-gallery/#wiring) |
| Architecture | blocks, memory, host link, design reasons, glossary | [1.1](#11-what-the-chip-does), [ARCHITECTURE](docs/ARCHITECTURE.md), [gallery](https://notcleo.github.io/cleo-gallery/#architecture) |
| ISA | 67 instructions, guards, registers, directives | [ISA](docs/ISA.md), [card (PDF)](docs/ISA_CARD.pdf), [gallery](https://notcleo.github.io/cleo-gallery/#isa) |
| Software | assembler, simulator, host library, scripts | [SOFTWARE](docs/SOFTWARE.md), [gallery](https://notcleo.github.io/cleo-gallery/#software) |
| Deliverables | everything we hand over, with its path | [section 7](#7-deliverables) |
| Verification and sign-off | methods, results, how to rerun, blind spots | [1.4](#14-how-we-verified-it), [VERIFICATION](docs/VERIFICATION.md), [gallery](https://notcleo.github.io/cleo-gallery/#verification) |
| Implementation | layout flow, settings, tools, CI workflows | [IMPLEMENTATION](docs/IMPLEMENTATION.md), [gallery](https://notcleo.github.io/cleo-gallery/#implementation) |
| AI usage | method, tokens, failures, prompting rules | [1.5](#15-how-we-used-llms), [AI_USAGE](docs/AI_USAGE.md) |
| Applications | sensor emulation, driver tests, monitors, fault injection | [APPLICATIONS](docs/APPLICATIONS.md), [gallery](https://notcleo.github.io/cleo-gallery/#applications) |
| Getting started | from clone to your own protocol to the demo board | [section 8](#8-reproduce-licence-and-credits), [GETTING_STARTED](docs/GETTING_STARTED.md), [gallery](https://notcleo.github.io/cleo-gallery/#getting-started) |
| Limits | what Cleo cannot do and what is not shown | [LIMITS](docs/LIMITS.md) |
| Decisions | every choice with its reason and the rejected option | [DECISIONS](docs/DECISIONS.md) |

## 4. Links

| Resource | What it shows | Link |
|---|---|---|
| GDS viewer | the layout in 3D, all layers | [Tiny Tapeout GDS viewer](https://gds-viewer.tinytapeout.com/?pdk=ihp-sg13cmos5l&model=https%3A%2F%2Fnotcleo.github.io%2FJS-PE%2Ftinytapeout.oas) |
| GDS Explorer | the layout simulated in the browser, transistor by transistor | [Tiny Tapeout GDS Explorer](https://gds-explorer.tinytapeout.com/viewer?file=https%3A%2F%2Fnotcleo.github.io%2FJS-PE%2Ftinytapeout.oas&pdk=ihp-sg13cmos5l) |
| Website | diagrams, waveforms, wiring guides, project history | [Cleo gallery](https://notcleo.github.io/cleo-gallery/) |
| Challenge page | rules and judging | [Jane Street blog](https://blog.janestreet.com/protocol-emulator-asic-competition/) |
| Tiny Tapeout IHP 27a shuttle | the repository of the shuttle | [tinytapeout-ihp-27a](https://github.com/TinyTapeout/tinytapeout-ihp-27a) |

**GDS viewer**
- Drag to turn the chip, scroll to zoom. The pins are on the top edge.
- Key 1 hides the fill cells, key 2 the wiring of the top level. The large block at bottom left is the program memory.
- Click a cell, then key 4 zooms to it and key 3 shows it alone. The [labelled layout](#63-area) tells you which block it belongs to.

**GDS Explorer**
- It simulates the drawn transistors: set the inputs, run the clock and watch the outputs.
- Start with the clock and a reset; [the guide](docs/GETTING_STARTED.md#712-without-a-board-cleo-in-the-gds-explorer) lists what to click and what to expect.
- It is far slower than a chip: good for a reset or a few clocks, not for a whole protocol.

**Website**
- Each protocol has a waveform drawn from a recording of the real program; [WAVEFORMS](docs/WAVEFORMS.md) says how to read one.
- The numbered diagrams go from the chip down to one protocol; the steps of each are also [tables](diagrams/DIAGRAMS.md).
- The wiring part shows the schematic and the demo board connection of every protocol that needs parts.

## 5. Repository structure

Written by [scripts/repo_tree.py](scripts/repo_tree.py); the doc check fails if a tracked file has no line here.

```
.
├── src/                          RTL (Verilog-2005), flat as Tiny Tapeout requires
│   ├── tt_um_notcleo_jspe.v      top module
│   ├── jspe_*.v                  the 18 blocks: engine, sequencer, shifter, timer, pins, link, memory, Ethernet RX, ...
│   ├── jspe_isa.vh               instruction encodings, generated from docs/spec/isa.yaml
│   ├── RM_IHPSG13_*.v            empty shell of the IHP SRAM macro, for synthesis
│   └── config.json, pdn_cfg.tcl  flow settings and power grid
├── sw/                           PC tools in Python
│   ├── jspe_asm.py               assembler
│   ├── jspe_iss.py               cycle-accurate simulator (ISS)
│   ├── jspe_lint.py              read-before-write check for programs
│   ├── gen_isa.py, isa_def.py    encodings from isa.yaml
│   ├── pio_emu.py                RP2350 PIO model for the host link
│   ├── tests/                    ISS and assembler tests, independent bus models
│   └── trial/                    flexibility-trial draw and the new-protocol template
├── test/                         simulation of the chip (cocotb)
│   ├── test*.py                  system tests, RTL in lockstep with the ISS
│   ├── unit/                     block tests, one folder per block
│   ├── interop_*.py              Linux and OpenOCD talk to the simulated chip
│   ├── power_gl.py               workloads for the power runs
│   ├── cycles_rtl.py             cycle counts on the RTL against the ISS
│   ├── power_replay.py           recorded host and pad inputs replayed on the netlist, for the power figures
│   ├── sdf_*, gl_rand.v          helpers for the timing and gate-level simulation
│   ├── ihp_sram/                 IHP's simulation model of the SRAM
│   ├── tb.v, Makefile            testbench and make targets
│   ├── sigrok_hook.py            records pads for the sigrok check
│   └── requirements.txt, README.md Python packages; how to run
├── formal/                       SymbiYosys proofs
│   ├── *.sby                     one proof job per block
│   ├── fv_*                      the properties and their environments
│   ├── jspe_fv_isa.vh, equiv_ties.txt encodings and nets the proofs use
│   ├── mutants/                  errors planted to test the proofs
│   └── RESULTS.md, PLAN.md       result per property; plan
├── host/                         code for the RP2350 on the demo board (MicroPython)
│   ├── jspe.py                   loader and streams over the host link
│   ├── scenario*.py              runs the benches in scenarios/, on the PC or the board
│   ├── *.py                      protocol layers on top of the programs
│   └── examples/                 demos, with the demo-board echo script
├── scenarios/                    one YAML per bench: programs, pins, stimulus, expected traffic
├── docs/                         reader documents: a few complete pages
│   ├── spec/                     the spec; programs/ = every protocol program and its design note
│   ├── *.md, *.pdf               protocols, wiring, architecture, ISA, software, verification, timing, area, power, decisions, limits
│   ├── images/                   pictures for the README and the datasheet
│   ├── ai/, history/             prompt list; process records
│   ├── scenarios/                every program and mode as a list, with the measured cycle counts
│   └── trial_logs/               logs of the flexibility trial
├── diagrams/                     63 numbered flow diagrams, schematics and wiring guides (SVG), indexed in DIAGRAMS.md
│   ├── 0*/, isa/                 the diagrams, by topic
│   ├── layout/                   labelled chip layout and pin headers
│   ├── schematics/, schematics/spice/ external circuit per protocol; three extra SPICE plots with netlists
│   ├── wiring/                   wiring guides with the demo board, not built
│   ├── gen/                      the scripts that draw them
│   └── *.md                      index and plan
├── files/                        one folder per ASIC flow step, from PDK to precheck, naming its files
├── src_hardcaml/                 the same RTL in Hardcaml, every module proven equivalent to src/; the chip is built from src/
├── scripts/                      doc lint, cycle counts, sigrok check, gate-level, power, layout and flow helpers
├── .github/                      CI
│   ├── workflows/                test, verify, gds, sdf, neteq, power, docs, interop, hardcaml, freeze, full
│   └── actions/                  shared install steps
├── .claude/                      Claude Code rules, phase commands and subagents
├── .devcontainer/                the toolchain as a container
├── Makefile                      every command; make help lists them
├── info.yaml                     Tiny Tapeout project file: pins, sources, tiles
├── CLAUDE.md, PROGRESS.md        rules and progress log of the AI-assisted work
└── README.md, LICENSE, .gitignore
```

## 6. Power, timing and area

All figures are for the frozen RTL (tag `rtl-freeze`), from the layout tools and simulation.

### 6.1 Power

| Workload | Clock | Typical corner, 1.20 V, 25 °C |
|---|---|---|
| Idle, no program running | 50 MHz | 10.78 mW |
| UART both ways at 1 Mbaud and SPI at 6.25 MHz | 50 MHz | 11.32 mW |
| 10BASE-T reception | 40 MHz | 8.76 mW |

Power hardly depends on the program, because the clock is never gated: idle costs 95 % of busy. Source: [power run](https://github.com/NotCleo/JS-PE/actions/runs/50610223642). Other corners, 54 workloads for 286 scenarios, and IR drop: [POWER](docs/POWER.md).

### 6.2 Timing

| Corner | Setup slack at 50 MHz | Hold slack | Violations |
|---|---|---|---|
| Slow, 1.08 V, 125 °C | 2.059 ns | 0.601 ns | 0 |
| Typical, 1.20 V, 25 °C | 6.194 ns | 0.283 ns | 0 |
| Fast, 1.32 V, −40 °C | 6.045 ns | 0.104 ns | 0 |

USB low speed runs at 48 MHz and 10BASE-T at 40 MHz. Source: [final sign-off run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595). Reaction times, clock rules and the cycle counts of every scenario: [TIMING](docs/TIMING.md).

### 6.3 Area

| Item | Value |
|---|---|
| Core area used, SRAM included | 41.1 % (our own limit: 60 %) |
| Standard cells | 33 473 cells, 451 751 µm² |
| Flip-flops among them | 2 573 |
| Program memory, 512 x 16 SRAM macro | 45 309 µm² |
| DRC, LVS, antenna, Tiny Tapeout precheck | clean |

Source: [final sign-off run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595). By module and by block: [AREA](docs/AREA.md).

![Cleo's layout in the Tiny Tapeout GDS viewer](docs/images/floorplan.jpeg)

*The layout in the Tiny Tapeout GDS viewer: program memory at bottom left, logic in the middle, fill cells on the right.*

![Labelled layout of Cleo: the GDS picture with the area of each block outlined and the pins on the top edge](diagrams/layout/layout_map.png)

*The same picture with each block outlined.*

<a id="8-where-to-look-reproduce-licence-and-credits"></a>

## 7. Deliverables

| Deliverable | Where | What it is |
|---|---|---|
| RTL | [src/](src) | 19 Verilog-2005 modules, frozen; CI fails if they change |
| Layout: GDS, OAS, LEF, netlist | [final sign-off run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595) | artifacts `tt_submission` and `GDS_logs` |
| Layout settings and constraints | [config.json](src/config.json), [files/05_CONSTRAINTS](files/05_CONSTRAINTS/README.md) | clock, die, macro placement, repair margins, the resolved SDC |
| Hardcaml port | [src_hardcaml/](src_hardcaml/README.md) | the same 19 modules in OCaml, proven equivalent |
| Spec | [docs/spec/](docs/spec) | requirements, architecture, pins, host interface, verification plan |
| ISA spec | [spec/ISA.md](docs/spec/ISA.md), [isa.yaml](docs/spec/isa.yaml) | the normative text, and the one source of every encoding |
| Assembler | [sw/jspe_asm.py](sw/jspe_asm.py) | program to load image, with the deadline check |
| Simulator (ISS) | [sw/jspe_iss.py](sw/jspe_iss.py) | the whole chip in Python, exact to the clock |
| Lint | [sw/jspe_lint.py](sw/jspe_lint.py) | finds registers a program reads before writing them |
| Host library | [host/jspe.py](host/jspe.py), [examples](host/examples/README.md) | MicroPython loader and streams for the RP2350, with demos |
| Programs | [docs/spec/programs/](docs/spec/programs) | 112 protocol programs and their design notes |
| Scenarios | [scenarios/](scenarios), [list](docs/scenarios/SCENARIOS.csv) | benches in YAML, and 303 measured program and option cases |
| Tests | [test/](test/README.md), [sw/tests/](sw/tests) | system and block tests on the RTL; simulator and assembler tests |
| Formal proofs | [formal/](formal/RESULTS.md) | properties, planted errors and the result of each |
| Sign-off dossier | [files/](files/README.md) | one folder per flow step, from PDK to precheck, every file described |
| Documents | [docs/](docs), [datasheet](docs/info.md), [write-up](docs/WRITEUP.md) | the pages of section 3; [LOG_INDEX](docs/LOG_INDEX.md) names the CI run behind each number |
| Diagrams and wiring guides | [diagrams/](diagrams/DIAGRAMS.md) | 63 numbered diagrams, schematics and wiring guides, light and dark |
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
- Thanks to Jane Street for the competition and the shuttle, and to Tiny Tapeout and IHP for the template, the flow and the process. Thanks also to the open-source EDA tools (LibreLane/OpenROAD, Yosys, SymbiYosys, Icarus Verilog, Verilator, cocotb), to Ken Pettit's IHP SRAM macro walkthrough, and to Anthropic's Claude.
- Code identifiers use the prefix `jspe_`, the project's working name; the chip is Cleo.
