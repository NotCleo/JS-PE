[![gds](https://github.com/NotCleo/JS-PE/actions/workflows/gds.yaml/badge.svg)](https://github.com/NotCleo/JS-PE/actions/workflows/gds.yaml)
[![docs](https://github.com/NotCleo/JS-PE/actions/workflows/docs.yaml/badge.svg)](https://github.com/NotCleo/JS-PE/actions/workflows/docs.yaml)
[![test](https://github.com/NotCleo/JS-PE/actions/workflows/test.yaml/badge.svg)](https://github.com/NotCleo/JS-PE/actions/workflows/test.yaml)
[![verify](https://github.com/NotCleo/JS-PE/actions/workflows/verify.yaml/badge.svg)](https://github.com/NotCleo/JS-PE/actions/workflows/verify.yaml)
[![hardcaml](https://github.com/NotCleo/JS-PE/actions/workflows/hardcaml.yaml/badge.svg)](https://github.com/NotCleo/JS-PE/actions/workflows/hardcaml.yaml)

# Cleo: Semper Mutans, Semper Idem

## 1. Cleo: a programmable protocol emulator ASIC

Cleo is our submission to the [Jane Street Protocol Emulator ASIC Competition](https://blog.janestreet.com/protocol-emulator-asic-competition/), which asks for a small open-source chip that stands in for UART, SPI and I2C devices and can be reprogrammed for protocols it was not built for.

Cleo is a chip with four programmable engines, 512 words of program memory and a three-pin link over which a host loads the programs.

It is built on the Tiny Tapeout ttihp27a template: 8x4 tiles on IHP SG13 CMOS5L 130 nm, rated 50 MHz (one clock; the host sets 48 or 40 MHz for USB and 10BASE-T), and passes the template's GDS flow and precheck.

The whole project on a few pages: [write-up](docs/writeup.md).

### 1.1 What the chip does

Each protocol is a program. An instruction has the form `guard : operation`:

```text
@rise p1 : p0 <- 1     ; wait until pin 1 rises, then drive pin 0 high
@tick    : p0 <- out   ; at each bit tick, put the next data bit on pin 0
jrx   tx               ; if the host sent another byte, go to tx; otherwise fall through
```

While a guard waits, the engine holds its pins and its timer keeps running; the other three engines are not affected.

- An operation runs in the clock in which its event arrives. An output edge follows an input edge after 3 to 4 clocks, 70 to 90 ns at 50 MHz.
- Four engines run at the same time, each with its own timer, shifter and four logical pins.
- One chip can therefore run a UART and an SPI controller together, or a bridge between two buses.
- The engines read the program memory in fixed time slots, so the assembler can compute the longest path between two events.
- The assembler rejects a program that misses a `.deadline` written in its source.
- 10BASE-T receive has its own hardware block, because 10 Mbit/s at 40 MHz leaves 4 clocks per bit. All other protocols are programs.
- The chip has not been made. All results on this page come from simulation, proofs and layout tools.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/01_concepts/architecture.dark.svg">
  <img alt="Cleo architecture: pin plane, host link, FIFOs, arbiter, SRAM, feeder, four engines, shared flags and LFSR, Ethernet receiver, with 27 numbered connections" src="diagrams/01_concepts/architecture.light.svg">
</picture>

*Blocks and connections of the chip, taken from [src/](src/tt_um_notcleo_jspe.v). Each block is described in [architecture](docs/architecture.md).*

![Cleo's layout in the Tiny Tapeout GDS viewer](docs/images/floorplan.jpeg)

*The layout in the Tiny Tapeout GDS viewer. The program memory is at bottom left, the logic in the middle, and fill cells are on the right.*

![Labelled layout of Cleo: the GDS picture with the area of each block outlined and the pins on the top edge](diagrams/09_layout/layout_map.png)

*The same layout with the area of each block outlined.*

### 1.2 Main results

Timing bound of the assembler ([test_bounds.py](sw/tests/test_bounds.py), [test_sweep.py](sw/tests/test_sweep.py)):

- The simulated time never exceeded the computed bound, for 4 slot maps and 4 phases.
- 44 of the 112 programs carry 118 static `.deadline` checks; 60 of the other 68 are checked by the arming sweep (99 programs swept in total); the last 8 (2 bridges, `i2c_mon` and the 5 trial programs) rely on ISS and RTL lockstep tests.
- Pad and board delays have not been measured.

Protocols that nobody chose ([rules and results](docs/protocols.md#8-flexibility-trial), [gate-level run](https://github.com/NotCleo/JS-PE/actions/runs/52238805297)):

- After the RTL was frozen, a public random beacon drew five protocols from a list of 25, with 72 hours for each.
- TDM audio, EM4100, Qi backchannel and SEGA Maple passed. EM4100 and Qi ran on the RTL with scaled bit times.
- LPC runs at RTL and gate level but failed the sigrok criterion.
- The partner devices were models, not real devices.

The two uses that the competition describes ([applications](docs/applications.md), [system-test run](https://github.com/NotCleo/JS-PE/actions/runs/52238829528)):

- Cleo stands in for an I2C sensor and stretches the clock on one chosen read.
- One chip is reloaded from UART to SPI to I2C without a reset or a power cycle.
- The tests are [test/test_usecases.py](test/test_usecases.py) on the RTL and [sw/tests/test_usecases.py](sw/tests/test_usecases.py) on the simulator. The script has not run on a board.

### 1.3 Protocols

The programs cover 130 combinations of protocol and role. By class:

- UART family: [UART, RS-485, LIN, DMX512, Modbus RTU, MIDI, IrDA, ISO 7816, SDI-12, UPDI, Profibus-DP, S.BUS](docs/protocols.md#fam-uart)
- SPI family: [SPI controller, target and monitor, 3-wire and dual SPI, quad flash read, Microwire, TI SSI, SD card in SPI mode](docs/protocols.md#fam-spi)
- I2C and SMBus: [I2C controller, target and monitor, multi-controller I2C, SMBus with error check, EEPROM and sensor targets](docs/protocols.md#fam-i2c)
- Debug: [JTAG, SWD, SWO, SWIM](docs/protocols.md#fam-debug)
- Packet and network: [USB low speed](docs/protocols.md#fam-usb), [10BASE-T, MDIO and MII](docs/protocols.md#fam-eth), [CAN 2.0A/B and a CAN FD monitor](docs/protocols.md#fam-can)
- Line codes: [Manchester and Differential Manchester](docs/protocols.md#fam-manchester)
- PC peripherals: [PS/2 keyboard and mouse, host side](docs/protocols.md#fam-ps2)
- LEDs and motors: [WS2812, SK6812, APA102, DShot, servo PWM, step and direction, quadrature, infrared](docs/protocols.md#fam-pulse)
- Sensors and tags: [1-Wire, DHT22, HX711, SENT, PSI5, SSI and BiSS-C encoders, Wiegand](docs/protocols.md#fam-sensors), [EM4100, Qi](docs/protocols.md#fam-trial)
- Audio and time codes: [I2S, S/PDIF, IRIG-B, SMPTE LTC](docs/protocols.md#fam-other), [TDM](docs/protocols.md#fam-trial)
- Other buses: [DALI, HDMI-CEC, SAE J1850, SpaceWire, TM1637](docs/protocols.md#fam-other), [LPC, SEGA Maple](docs/protocols.md#fam-trial)
- Bridges and measurement: [UART to SPI, I2C to UART](docs/protocols.md#fam-bridges), [pulse and frequency meters](docs/protocols.md#fam-measurement)

Highest rates in simulation, at 50 MHz unless noted:

| Protocol | Rate |
|---|---|
| UART | transmit 4.5 Mbaud, receive 3.3 Mbaud |
| SPI | controller 6.25 MHz, target 4 MHz, monitor 12.5 MHz |
| I2C | controller 0.83 MHz, target 400 kHz |
| CAN 2.0A/B | 1 Mbit/s |
| USB low speed | 1.5 Mbit/s at 48 MHz |
| 10BASE-T | 10 Mbit/s at 40 MHz |
| JTAG, SWD probe | 6.25 MHz, 8.3 MHz |

Who does what:

- The chip handles bits, timing, sampling and acknowledges.
- The RP2350 on the demo board loads the programs and handles bytes and higher layers, such as USB descriptors.
- The PC assembles the programs and runs the tests.

### 1.4 Run it or add your own

> [!TIP]
> **Run Cleo or add a protocol:** [template/README.md](template/README.md): install on any machine, run every existing protocol, write your own, wire it to the board.

- [Demo video (2.5 min)](https://notcleo.github.io/cleo-gallery/#video)
- Every task in one script, from the first check to the layout: [`./cleo.sh list`](cleo.sh)
- With Docker: get the submitted version, then run the quick check, then a UART echo on the simulator and on the RTL.

  ```sh
  git clone https://github.com/NotCleo/JS-PE && cd JS-PE && git checkout submission-v2
  docker run --rm --init --user "$(id -u):$(id -g)" -v "$PWD:/work" ghcr.io/notcleo/cleo:submission-v2 \
    bash -c 'make check && make scenario S=scenarios/uart_echo.yaml && make scenario S=scenarios/uart_echo.yaml BACKEND=rtl'
  ```

- In a browser: [open in GitHub Codespaces](https://codespaces.new/NotCleo/JS-PE).
- Full guide: [template/README.md](template/README.md).

### 1.5 Verification

- We wrote the instruction-set simulator (ISS) from the specification before the RTL.
- Every program is tested on it against bus models that were written separately.
- The RTL is compared with the simulator on all 24 output pad bits in every clock.
- This holds for the 193/193 system tests at RTL and for random programs over 27.9 million clocks.
- There are 232 formal properties proven over 15 blocks.
- We planted errors in the RTL to test the properties: 327 of 332 mutants caught, 5 equivalent to the original.
- The system tests also pass on the netlist of the finished layout, and ten of them with its delays.
- The netlist is proven equal to the RTL, and so is the same design in Hardcaml, 19 modules ([src_hardcaml/](src_hardcaml/README.md)).
- OpenOCD debugs through the JTAG and SWD targets, and Linux detects the simulated chip as a USB keyboard and over Ethernet.
- sigrok decodes 361 of 373 captures. The other 12 are explained in [verification 14](docs/verification.md#14-sigrok-cross-check).

| Check | Result | Run |
|---|---|---|
| Assembler and simulator tests | 4 135 pass | [verification run](https://github.com/NotCleo/JS-PE/actions/runs/52238849266) |
| RTL block tests | 65 pass | [system-test run](https://github.com/NotCleo/JS-PE/actions/runs/52238829528) |
| System tests on the RTL | 193/193 | [system-test run](https://github.com/NotCleo/JS-PE/actions/runs/52238829528) |
| System tests on the post-layout netlist | 193/193 | [gate-level run](https://github.com/NotCleo/JS-PE/actions/runs/52238805297) |
| Formal | 232 properties proven, 329 covers reached | [verification run](https://github.com/NotCleo/JS-PE/actions/runs/52238849266) |
| Netlist against RTL | 2 691 + 18 functions proven equal | [netlist-equivalence run](https://github.com/NotCleo/JS-PE/actions/runs/52238815277) |
| Timing simulation, slow corner | 10 of 10, no violation | [SDF timing run](https://github.com/NotCleo/JS-PE/actions/runs/52238810741) |

Every method, its result and what it cannot show: [verification](docs/verification.md).

### 1.6 Use of LLMs

| Done by our team | Done by the LLM (Claude) |
|---|---|
| Requirements and process rules | Specification text and instruction set, from the requirements |
| Choice of the architecture | Architecture candidates with their costs |
| 65 logged decisions in [decisions.md](docs/decisions.md) | RTL, Hardcaml port and layout settings |
| Reading test results and review reports, not every line of RTL | Assembler, simulator, host library and scripts |
| Approval of merges and releases | Tests, bus models and formal proofs |
| Answers to open questions in the specification | Documents and diagrams |

Correctness was checked without relying on the model:

- The specification came first, and the bus models were written apart from the programs.
- The RTL is compared with the simulator in every clock, and the proofs were tested with planted errors.
- CI repeats tests and proofs when the code changes.
- 25 failures of the models are logged with cause and fix in [docs/ai_usage.md](docs/ai_usage.md#5-where-the-models-failed).

### 1.7 How we got here

- 14 to 16 Nov: requirements, three architectures, and our choice of guarded engines; then the specification, the assembler and the simulator ([story 2](docs/story.md#2-start-and-architecture)).
- 16 to 20 Nov: RTL block by block against the simulator, first full layout, first freeze; a proof found a reset fault ([story 3](docs/story.md#3-first-rtl-first-layouts-first-freeze), [B19](docs/bugs.md#b19)).
- 24 to 25 Nov: the SRAM macro at the second try; its supply pins had never been connected ([B16](docs/bugs.md#b16)).
- 25 Nov to 7 Dec: USB, debug, bridges, monitors and most protocol families as programs, with tests and proofs in CI ([story 4](docs/story.md#4-memory-macro-ethernet-and-many-protocols)).
- 8 to 15 Dec: the Ethernet receiver, a prefetcher that broke 50 MHz and was removed, and the last freeze ([story 5](docs/story.md#5-final-rtl-sign-off-and-the-trial), [B46](docs/bugs.md#b46)).
- 10 to 18 Dec: OpenOCD and Linux as partners, sign-off with real delays, and the trial: four of five drawn protocols pass.
- 20 to 27 Dec: Hardcaml port, use-case tests, 303 measured scenarios, documents and release ([story 6](docs/story.md#6-documents-and-release)).
- The whole way, with dates and reasons: [story](docs/story.md). Every bug and mistake, sorted by cause: [bugs](docs/bugs.md).

## 2. Team

- Team name: Iris
- Submission name: Cleo
- Team members: Amruth Ayaan Gulawani, Joel Dan Philip, Arya Thakkar

| Date of submission | Commit SHA | Release tag | GitHub Actions run (passed) | Licence | Licence link |
|---|---|---|---|---|---|
| 29 December 2026 | tag submission-v2 | [submission-v2](https://github.com/NotCleo/JS-PE/releases/tag/submission-v2) | [gds run](https://github.com/NotCleo/JS-PE/actions/runs/52238805297) | Apache-2.0 | [LICENSE](LICENSE) |

## 3. Contents

| Item | What you will find | Links |
|---|---|---|
| Write-up | the whole project in short: idea, design, proof, limits | [write-up](docs/writeup.md) |
| Getting started | install, run a protocol, write one, wire the board | [template/](template/README.md), [gallery](https://notcleo.github.io/cleo-gallery/#getting-started) |
| Protocols | role, options, highest rate, tests and limits of every program | [1.3](#13-protocols), [protocols](docs/protocols.md) |
| Program sizes | words, file size and load time of every program | [programs/](docs/spec/programs/README.md) |
| Waveforms | how to read them, and the signals of each protocol | [waveforms](docs/waveforms.md), [gallery](https://notcleo.github.io/cleo-gallery/#waveforms) |
| Wiring | pins, external parts, schematics, the demo board | [wiring](docs/wiring.md), [gallery](https://notcleo.github.io/cleo-gallery/#wiring) |
| Applications | sensor, bus controller, monitor, fault injector | [applications](docs/applications.md), [gallery](https://notcleo.github.io/cleo-gallery/#applications) |
| Architecture | blocks, memory map, host link, reasons, glossary | [architecture](docs/architecture.md), [gallery](https://notcleo.github.io/cleo-gallery/#architecture) |
| Instruction set | instructions, guards, registers, a worked example | [isa](docs/isa.md), [card](docs/isa_card.pdf), [gallery](https://notcleo.github.io/cleo-gallery/#isa) |
| Software | assembler, simulator, host library, scripts | [software](docs/software.md), [gallery](https://notcleo.github.io/cleo-gallery/#software) |
| Verification | each method, its result, how to repeat it, its limits | [1.5](#15-verification), [verification](docs/verification.md), [gallery](https://notcleo.github.io/cleo-gallery/#verification) |
| Implementation | layout flow, settings, tools, CI workflows | [implementation](docs/implementation.md), [gallery](https://notcleo.github.io/cleo-gallery/#implementation) |
| Power | power of each workload, supply drop | [6.1](#61-power), [power](docs/power.md) |
| Timing | slack, clock rules, reaction times, cycle counts | [6.2](#62-timing), [timing](docs/timing.md) |
| Area | cell area by kind, module and region | [6.3](#63-area), [area](docs/area.md) |
| Limits | what the chip cannot do, and what is not tested | [limits](docs/limits.md) |
| Decisions | each design choice, its reason, the rejected option | [decisions](docs/decisions.md) |
| Story | what we did, in time order, and where we went back | [1.7](#17-how-we-got-here), [story](docs/story.md) |
| Bugs | every bug and mistake, by cause, with its fix | [bugs](docs/bugs.md) |
| CI runs | how we used CI, a log of every run, charts | [log_index](docs/log_index.md#how-we-used-ci) |
| AI usage | who did what, tokens, failures of the models | [1.6](#16-use-of-llms), [ai_usage](docs/ai_usage.md) |
| Folder guides | what each file is for, and why it exists | [docs](docs/README.md), [spec](docs/spec/README.md), [programs](docs/spec/programs/README.md), [scenario data](docs/scenarios/README.md), [history](docs/history/README.md), [trial logs](docs/trial_logs/README.md), [diagrams](diagrams/README.md), [diagram generators](diagrams/gen/README.md), [diagram template](diagrams/template/README.md), [files](files/README.md), [formal](formal/README.md), [host](host/README.md), [host examples](host/examples/README.md), [scenarios](scenarios/README.md), [scripts](scripts/README.md), [src_hardcaml](src_hardcaml/README.md), [sw](sw/README.md), [template](template/README.md), [protocol template](template/protocol/README.md), [test templates](template/verification/README.md), [test](test/README.md), [tools](tools/README.md) |
| Notes on runs and history | which run a number or file came from, older results | [misc](docs/misc.md) |

### 3.1 Tiny Tapeout datasheet

The sections of a Tiny Tapeout project page, all in [docs/info.md](docs/info.md):

| Section | What is in it | Where to find it |
|---|---|---|
| Introduction | what the chip is and what it stands in for | [datasheet](docs/info.md#introduction), [gallery](https://notcleo.github.io/cleo-gallery/#concepts) |
| How it works | guards, engines, memory, host link, sign-off results | [datasheet](docs/info.md#how-it-works), [gallery](https://notcleo.github.io/cleo-gallery/#architecture) |
| How to test | clock, load a program, run a demo on the board | [datasheet](docs/info.md#how-to-test), [guide](template/README.md#9-the-board) |
| External hardware | pull-ups, buffers and connectors per protocol | [datasheet](docs/info.md#external-hardware), [parts](docs/wiring.md#5-external-parts-per-protocol), [gallery](https://notcleo.github.io/cleo-gallery/#parts) |
| IO | the name of all 24 pins, and the pins of each protocol | [datasheet](docs/info.md#io), [IO table](docs/wiring.md#6-io-usage-per-protocol), [gallery](https://notcleo.github.io/cleo-gallery/#wiring) |

## 4. Links

| Resource | What it shows | Link |
|---|---|---|
| GDS viewer | the layout in 3D, all layers | [Tiny Tapeout GDS viewer](https://gds-viewer.tinytapeout.com/?pdk=ihp-sg13cmos5l&model=https%3A%2F%2Fnotcleo.github.io%2FJS-PE%2Ftinytapeout.oas) |
| GDS Explorer | the layout simulated in the browser, transistor by transistor | [Tiny Tapeout GDS Explorer](https://gds-explorer.tinytapeout.com/viewer?file=https%3A%2F%2Fnotcleo.github.io%2FJS-PE%2Ftinytapeout.oas&pdk=ihp-sg13cmos5l) |
| Website | diagrams, waveforms, wiring guides, project history | [Cleo gallery](https://notcleo.github.io/cleo-gallery/) |
| Demo video | load a program, run it, write your own | [Demo video (2.5 min)](https://notcleo.github.io/cleo-gallery/#video) |
| Challenge page | the rules and the judging | [Jane Street blog](https://blog.janestreet.com/protocol-emulator-asic-competition/) |

Tips for the GDS viewer:

- Click a cell, then press an arrow key: Left and Right go to the previous and next cell, Up selects the parent.
- Open the closed folder "Cells/Instances" in the menu and set "Sort By" to "Count": each cell type is listed with its number and a checkbox that hides it.
- In the folder "Experimental", the slider "Separate layers" moves the metal layers apart, and "Show section" draws a cross-section at the mouse pointer.

Tips for the GDS Explorer:

- In the panel "Controls", type a pin name such as `uo_out` into "Search tree..." and pick an entry below it: the whole net is highlighted.
- In the panel "Circuit Monitor", click a signal such as `rst_n`, or one bit of `ui_in`, to change its level. The slider "Speed" also starts a paused simulation.
- The button "POWER NETS" in "Controls" is on at the start. Switch it off to see the signal wires below the power grid.

Tips for the website:

- "PNG (light)" and "PNG (dark)" above each diagram open the picture in that theme.
- A waveform panel is wider than the page. Scroll it sideways; the signal names stay in place on the left.
- A strip titled "Edge zoom" shows a few clocks of the panel above it at a larger scale.

## 5. Repository structure

The doc check fails if a top-level folder or file is missing here.

```text
.
├── .claude/           # rules, phase commands and subagents for Claude Code
├── .devcontainer/     # the container for VS Code and GitHub Codespaces
├── .github/           # CI workflows, shared install steps, issue form
├── diagrams/          # 69 numbered diagrams, schematics, wiring guides, their generator
├── docs/              # design, verification and usage documents, protocol programs
├── files/             # every file of the ASIC flow, step by step
├── formal/            # proofs, properties and planted errors
├── host/              # MicroPython library and demos for the RP2350
├── scenarios/         # test benches, one YAML file each
├── scripts/           # checks, reports and flow helpers
├── src/               # the RTL in Verilog, frozen
├── src_hardcaml/      # the same RTL in Hardcaml, proven equivalent
├── sw/                # assembler, simulator, their tests, protocol template
├── template/          # step-by-step guide, from clone to board
├── test/              # simulation of the chip with cocotb
├── tools/             # pinned versions, OSS CAD Suite installer, driver bench
├── .dockerignore      # files the image build may read
├── .gitattributes     # line endings, LF on every system
├── .gitignore         # files git leaves out
├── CLAUDE.md          # working rules the models followed
├── Dockerfile         # the image with every tool, pinned
├── LICENSE            # Apache-2.0
├── Makefile           # every command, listed by make help
├── PROGRESS.md        # progress log of the AI-assisted work
├── README.md          # this page
├── cleo.sh            # one script for every task, ./cleo.sh list
├── info.yaml          # Tiny Tapeout project file: pins, sources, tiles
├── requirements.lock  # the same packages with hashes
└── requirements.txt   # every Python package with its version
```

## 6. Power, timing and area

All figures are for the frozen RTL (tag `rtl-freeze`), from the layout tools and simulation.

### 6.1 Power

| Workload | Clock | Typical corner, 1.20 V, 25 °C |
|---|---|---|
| Idle, no program running | 50 MHz | 10.78 mW |
| UART both ways at 1 Mbaud and SPI at 6.25 MHz | 50 MHz | 11.32 mW |
| 10BASE-T reception | 40 MHz | 8.76 mW |

- The clock is never gated, so the idle chip uses 95 % of the power of the UART and SPI workload.
- Source: [power run](https://github.com/NotCleo/JS-PE/actions/runs/52238820059).
- Other corners, 55 scenario workloads (+1 load workload) for 286 scenarios, and IR drop: [power](docs/power.md).

### 6.2 Timing

| Corner | Setup slack at 50 MHz | Hold slack | Violations |
|---|---|---|---|
| Slow, 1.08 V, 125 °C | 2.061 ns | 0.601 ns | 0 |
| Typical, 1.20 V, 25 °C | 6.195 ns | 0.283 ns | 0 |
| Fast, 1.32 V, −40 °C | 6.046 ns | 0.102 ns | 0 |

- USB low speed runs at 48 MHz and 10BASE-T at 40 MHz.
- Source: [final sign-off run](https://github.com/NotCleo/JS-PE/actions/runs/52238805297).
- Reaction times, clock rules and the cycle counts of every scenario: [timing](docs/timing.md).

### 6.3 Area

| Item | Value |
|---|---|
| Core area used, SRAM included | 41.1 % (our own limit: 60 %) |
| Standard cells | 33 473 cells, 451 751 µm² |
| Flip-flops among them | 2 573 |
| Program memory, 512 x 16 SRAM macro | 45 309 µm² |
| DRC, LVS, antenna, Tiny Tapeout precheck | clean |

- Source: [final sign-off run](https://github.com/NotCleo/JS-PE/actions/runs/52238805297).
- By module and by block: [area](docs/area.md).
- The blocks are outlined in the second picture of [section 1.1](#11-what-the-chip-does).

## 7. Deliverables

| Deliverable | Where | What it is |
|---|---|---|
| RTL | [src/](src), [module guide](docs/architecture.md#3-modules) | 19 Verilog-2005 modules, frozen |
| Layout: GDS, OAS, LEF, netlist | [final sign-off run](https://github.com/NotCleo/JS-PE/actions/runs/52238805297) | artifacts `tt_submission` and `GDS_logs` |
| Layout settings and constraints | [config.json](src/config.json), [files/05_CONSTRAINTS](files/05_CONSTRAINTS/README.md) | clock, die, macro placement, margins, SDC |
| Hardcaml port | [src_hardcaml/](src_hardcaml/README.md) | the same 19 modules in OCaml, proven equivalent |
| Start-here guide | [template/](template/README.md) | from clone to your own protocol to the board |
| Spec | [docs/spec/](docs/spec) | requirements, architecture, pins, host interface |
| ISA spec | [spec/isa.md](docs/spec/isa.md), [isa.yaml](docs/spec/isa.yaml) | the normative text, the source of every encoding |
| Assembler | [sw/jspe_asm.py](sw/jspe_asm.py) | program to load image, with the deadline check |
| Simulator (ISS) | [sw/jspe_iss.py](sw/jspe_iss.py) | the whole chip in Python, exact to the clock |
| Lint | [sw/jspe_lint.py](sw/jspe_lint.py) | finds registers a program reads before writing them |
| Host library | [host/jspe.py](host/jspe.py), [examples](host/examples/README.md) | MicroPython loader for the RP2350, with demos |
| Programs | [docs/spec/programs/](docs/spec/programs/README.md) | 112 programs with design notes, size and load time |
| Scenarios | [scenarios/](scenarios/README.md), [list](docs/scenarios/scenarios.csv) | benches in YAML, and 303 measured cases |
| Tests | [test/](test/README.md), [sw/tests/](sw/tests) | system and block tests, simulator and assembler tests |
| Formal proofs | [formal/](formal/README.md), [results](formal/RESULTS.md) | properties, planted errors and the result of each |
| Sign-off dossier | [files/](files/README.md) | one folder per flow step, every file described |
| Documents | [docs/](docs), [datasheet](docs/info.md), [write-up](docs/writeup.md) | the pages of section 3; the [CI run](docs/log_index.md) behind each number |
| Scripts | [scripts/](scripts/README.md) | checks, reports and flow helpers, who calls each |
| Diagrams and wiring guides | [diagrams/](diagrams/README.md) | 69 numbered diagrams, schematics and wiring guides |
| Gallery | [website](https://notcleo.github.io/cleo-gallery/) | the diagrams, waveforms and wiring guides to browse |

## 8. Running it

- In a browser: [open in GitHub Codespaces](https://codespaces.new/NotCleo/JS-PE).
- On Linux, macOS or Windows: follow [template/README.md](template/README.md).
- Need a ready-made VM image (VirtualBox or UTM) with everything installed? Open an issue titled '[VM image request](https://github.com/NotCleo/JS-PE/issues/new?template=vm_image_request.md)'.

## 9. Licence

- The repository is licensed under Apache-2.0; the text is in [LICENSE](LICENSE).
- Copies must include the licence text and keep the copyright notices.
- Changed files must say that they were changed.

## 10. Tiny Tapeout terms

The parts of the [Tiny Tapeout terms](https://tinytapeout.com/terms/) that concern a submitted design, and how this repository meets them:

| Term | In this repository |
|---|---|
| 4.1 Apache-2.0 or a compatible licence | Design and documentation are under Apache-2.0. |
| 1.2 Submission requirements, documentation | The structure is that of the Verilog template, and the precheck passes. |
| 1.3 Design and documentation are published | The repository is public, with its CI runs. |
| 4.1 Third-party files keep their own terms | The files below are under Apache-2.0 and keep their notices. |

Third-party files:

- the IHP SRAM model in [test/ihp_sram/](test/ihp_sram)
- the process files in [files/00_PDK/](files/00_PDK/README.md)
- the power-grid script [src/pdn_cfg.tcl](src/pdn_cfg.tcl), which is based on LibreLane's

## 11. Credits

- Jane Street, for the competition.
- Tiny Tapeout and IHP, for the template, the layout flow and the process.
- The authors of LibreLane, OpenROAD, Yosys, SymbiYosys, Icarus Verilog, Verilator, cocotb, sigrok and Hardcaml.
- Ken Pettit, for the walkthrough of the IHP SRAM macro.
- Anthropic, for Claude.

Code identifiers use the prefix `jspe_`; the name of the chip is Cleo.
