<div align="center">

# Cleo

*Semper Mutans, Semper Idem*

[![gds](https://github.com/NotCleo/JS-PE/actions/workflows/gds.yaml/badge.svg?branch=main&event=push)](https://github.com/NotCleo/JS-PE/actions/workflows/gds.yaml?query=branch%3Amain+event%3Apush)
[![test](https://github.com/NotCleo/JS-PE/actions/workflows/test.yaml/badge.svg?branch=main&event=push)](https://github.com/NotCleo/JS-PE/actions/workflows/test.yaml?query=branch%3Amain+event%3Apush)
[![verify: software tests and formal proofs](https://github.com/NotCleo/JS-PE/actions/workflows/verify.yaml/badge.svg?branch=main&event=push)](https://github.com/NotCleo/JS-PE/actions/workflows/verify.yaml?query=branch%3Amain+event%3Apush)
[![hardcaml](https://github.com/NotCleo/JS-PE/actions/workflows/hardcaml.yaml/badge.svg?branch=main&event=push)](https://github.com/NotCleo/JS-PE/actions/workflows/hardcaml.yaml?query=branch%3Amain+event%3Apush)
[![interop](https://github.com/NotCleo/JS-PE/actions/workflows/interop.yaml/badge.svg?branch=main&event=push)](https://github.com/NotCleo/JS-PE/actions/workflows/interop.yaml?query=branch%3Amain+event%3Apush)
[![docs](https://github.com/NotCleo/JS-PE/actions/workflows/docs.yaml/badge.svg?branch=main&event=push)](https://github.com/NotCleo/JS-PE/actions/workflows/docs.yaml?query=branch%3Amain+event%3Apush)
[![workspace](https://github.com/NotCleo/JS-PE/actions/workflows/workspace.yaml/badge.svg?branch=main&event=push)](https://github.com/NotCleo/JS-PE/actions/workflows/workspace.yaml?query=branch%3Amain+event%3Apush)

[Website](https://notcleo.github.io/cleo-gallery/) · [Write-up](docs/01_writeup.md) · [Architecture](docs/03_architecture.md) · [Instruction set](docs/04_isa.md) · [Protocols](docs/05_protocols.md) · [Verification](docs/08_verification.md) · [Try it](template/README.md) · [Gallery](https://notcleo.github.io/cleo-gallery/#gallery)

</div>

<p align="center">
  <img width="100%" alt="Cleo's layout in the Tiny Tapeout GDS viewer" src="docs/images/floorplan.jpeg"><br>
  <em>The finished layout (<a href="docs/13_implementation.md#10-look-at-the-layout">open it in 3D</a>)</em>
</p>

<p align="center">
  <img width="100%" alt="Labelled layout of Cleo: the GDS picture with the area of each block outlined and the pins on the top edge" src="diagrams/09_layout/layout_map.png"><br>
  <em>The same layout with each block outlined</em>
</p>

## Team

- Team name: Iris
- Submission name: Cleo
- Team members: Amruth Ayaan Gulawani, Joel Dan Philip, Arya Thakkar

| Date of submission | Release tag | Commit | Layout run | Licence |
|---|---|---|---|---|
| 29 December 2026 | [submission-v2](https://github.com/NotCleo/JS-PE/releases/tag/submission-v2) | [98e6bea](https://github.com/NotCleo/JS-PE/commit/98e6bea) | [gds run on this commit, passed](https://github.com/NotCleo/JS-PE/actions/runs/52278803811) | [Apache-2.0](LICENSE) |

## What it is

The [Jane Street competition](https://blog.janestreet.com/protocol-emulator-asic-competition/) asks for a small open-source chip that stands in for UART, SPI and I2C devices and can be reprogrammed for protocols it was not built for. Cleo answers with four identical engines that each hold one instruction, `guard : operation`, and carry it out in the clock in which the event arrives.

A protocol is a short program that a host loads over three pins; only 10BASE-T reception has its own hardware. 112 programs cover 130 combinations of protocol and role, and four of five protocols drawn at random after the design was frozen [passed rules fixed before the draw](docs/01_writeup.md#the-flexibility-trial).

The chip equals its simulator on every output pad in every clock in 193/193 system tests at RTL, the same tests pass on the netlist of the finished layout, and there are 232 formal properties proven over 15 blocks. The chip has not been made: every result is simulation, proof or layout analysis ([limits](docs/17_limits.md)).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/01_concepts/architecture.dark.svg">
  <img alt="Cleo architecture: pin plane, host link, FIFOs, arbiter, SRAM, feeder, four engines, shared flags and LFSR, Ethernet receiver, with 27 numbered connections" src="diagrams/01_concepts/architecture.light.svg">
</picture>

A program can be loaded, started, stopped or replaced while the other engines run. In the [hot-swap demo](docs/11_demo_hotswap.md) each program keeps the pads it has alone, in every clock:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/02_applications/hotswap.dark.svg">
  <img alt="Timeline of the hot-swap demo: UART, SPI, I2C and Joybus on three engines, with every load, start and stop" src="diagrams/02_applications/hotswap.light.svg">
</picture>

## Protocols

The programs cover 130 combinations of protocol and role. By class:

- UART family: [UART, RS-485, LIN, DMX512, Modbus RTU, MIDI, IrDA, ISO 7816, SDI-12, UPDI, Profibus-DP, S.BUS](docs/05_protocols.md#fam-uart)
- SPI family: [SPI controller, target and monitor, 3-wire and dual SPI, quad flash read, Microwire, TI SSI, SD card in SPI mode](docs/05_protocols.md#fam-spi)
- I2C and SMBus: [I2C controller, target and monitor, multi-controller I2C, SMBus with error check, EEPROM and sensor targets](docs/05_protocols.md#fam-i2c)
- Debug: [JTAG, SWD, SWO, SWIM](docs/05_protocols.md#fam-debug)
- Packet and network: [USB low speed](docs/05_protocols.md#fam-usb), [10BASE-T, MDIO and MII](docs/05_protocols.md#fam-eth), [CAN 2.0A/B and a CAN FD monitor](docs/05_protocols.md#fam-can)
- Line codes: [Manchester and Differential Manchester](docs/05_protocols.md#fam-manchester)
- PC peripherals: [PS/2 keyboard and mouse, host side](docs/05_protocols.md#fam-ps2)
- LEDs and motors: [WS2812, SK6812, APA102, DShot, servo PWM, step and direction, quadrature, infrared](docs/05_protocols.md#fam-pulse)
- Sensors and tags: [1-Wire, DHT22, HX711, SENT, PSI5, SSI and BiSS-C encoders, Wiegand](docs/05_protocols.md#fam-sensors), [EM4100, Qi](docs/05_protocols.md#fam-trial)
- Audio and time codes: [I2S, S/PDIF, IRIG-B, SMPTE LTC](docs/05_protocols.md#fam-other), [TDM](docs/05_protocols.md#fam-trial)
- Other buses: [DALI, HDMI-CEC, SAE J1850, SpaceWire, TM1637](docs/05_protocols.md#fam-other), [LPC, SEGA Maple](docs/05_protocols.md#fam-trial)
- Bridges and measurement: [UART to SPI, I2C to UART](docs/05_protocols.md#fam-bridges), [pulse and frequency meters](docs/05_protocols.md#fam-measurement)

Highest rates in simulation, at 50 MHz unless noted ([how they follow from the clock](docs/13_implementation.md#7-clock-and-bit-rate-calculations)):

| Protocol | Rate |
|---|---|
| UART | transmit 4.5 Mbaud, receive 3.3 Mbaud |
| SPI | controller 6.25 MHz, target 4 MHz, monitor 12.5 MHz |
| I2C | controller 0.83 MHz, target 400 kHz |
| CAN 2.0A/B | 1 Mbit/s |
| USB low speed | 1.5 Mbit/s at 48 MHz |
| 10BASE-T | 10 Mbit/s at 40 MHz |
| JTAG, SWD probe | 6.25 MHz, 8.3 MHz |

### Several protocols at once

Four engines share 512 words of memory, the pads and one clock, so not every pair fits. [What each program uses](docs/12_budgets.md) lists engines, pads, memory, clock and margins of every program.

- **Run the fit checker before you combine programs**: `./cleo.sh fit uart_tx uart_rx spi_ctrl`. It names every clash.
- **Heavy**: 10BASE-T transmit fills the memory with its frame buffer and needs 20 or 40 MHz; USB needs 48 MHz. USB device and host, MII, LPC and S/PDIF transmit leave no memory slot for another program.
- **The slot map** can change only while all engines are stopped. An engine with fewer slots waits longer for memory, so check every program again.
- **Late edges**: I2S in both directions at 48 kHz needs the slot map 0,1,0,1; an SPI controller waits 8 clocks from CS to the first SCK edge; for the SPI monitor CS rises 2 clocks or more after the last SCK edge.

## Documentation

| What | Where | Gallery |
|---|---|---|
| The project in 15 minutes | [write-up](docs/01_writeup.md) | [concepts](https://notcleo.github.io/cleo-gallery/#concepts) |
| Tiny Tapeout datasheet | [datasheet](docs/info.md) | [demo board](https://notcleo.github.io/cleo-gallery/#demo_board_echo) |
| Architecture, and the reason for each choice | [blocks](docs/03_architecture.md#2-data-paths), [reasons](docs/03_architecture.md#11-why-this-design) | [architecture](https://notcleo.github.io/cleo-gallery/#architecture) |
| Instruction set | [manual](docs/04_isa.md), [specification](docs/spec/isa.md) | [instruction set](https://notcleo.github.io/cleo-gallery/#isa) |
| Instruction set on a card | [two-page PDF](docs/04_isa_card.pdf) | [formats](https://notcleo.github.io/cleo-gallery/#isa_formats) |
| Host interface | [chip side](docs/03_architecture.md#10-host-link-chip-side), [host library](docs/22_software.md#5-host-library-hostjspepy) | [host stack](https://notcleo.github.io/cleo-gallery/#s02_host_stack) |
| Protocols: rates, options, tests | [every protocol](docs/05_protocols.md#2-every-protocol) | [protocols](https://notcleo.github.io/cleo-gallery/#protocols) |
| Combine protocols: what each one uses | [budgets and fit checker](docs/12_budgets.md) | - |
| Uses: sensor, controller, monitor, bridge | [applications](docs/02_applications.md) | [applications](https://notcleo.github.io/cleo-gallery/#applications) |
| Flexibility trial | [rules and results](docs/05_protocols.md#8-flexibility-trial) | [trial](https://notcleo.github.io/cleo-gallery/#v22_trial) |
| Try it, start here | [guide](template/README.md) | [getting started](https://notcleo.github.io/cleo-gallery/#getting-started), [video](https://notcleo.github.io/cleo-gallery/#video) |
| Write your own protocol | [guide, section 6](template/README.md#6-write-your-own-protocol) | [the steps](https://notcleo.github.io/cleo-gallery/#s03_new_protocol) |
| Change a protocol while others run | [demo: hot swap](docs/11_demo_hotswap.md) | - |
| A new protocol, step by step | [demo: a game controller bus](docs/10_demo_new_protocol.md) | - |
| Example of a new protocol | [TDM audio, drawn at random](docs/05_protocols.md#81-tdm-pass) | [waveform](https://notcleo.github.io/cleo-gallery/#wave-tdm) |
| Add verification | [test skeletons](template/verification/README.md) | [scenario runner](https://notcleo.github.io/cleo-gallery/#v21_scenario) |
| Pins, parts and schematics | [wiring](docs/07_wiring.md) | [wiring](https://notcleo.github.io/cleo-gallery/#wiring) |
| Waveforms | [how to read them](docs/16_waveforms.md) | [waveforms](https://notcleo.github.io/cleo-gallery/#waveforms) |
| Verification methods | [all methods in one table](docs/08_verification.md#2-all-methods-in-one-table) | [every method](https://notcleo.github.io/cleo-gallery/#v24_overview) |
| Timing | [slack and reaction times](docs/06_timing.md) | [timing bound](https://notcleo.github.io/cleo-gallery/#v04_bounds) |
| Power | [per workload and corner](docs/15_power.md) | [method](https://notcleo.github.io/cleo-gallery/#v16_power) |
| Area | [by cell, module and block](docs/14_area.md) | [labelled layout](https://notcleo.github.io/cleo-gallery/#layout_map) |
| Implementation | [flow](docs/13_implementation.md#2-the-flow-step-by-step), [what we changed in it](docs/13_implementation.md#5-flow-changes-that-tiny-tapeout-should-know-about) | [implementation](https://notcleo.github.io/cleo-gallery/#implementation) |
| Sign-off reports | [one folder per flow step](files/README.md) | [sign-off](https://notcleo.github.io/cleo-gallery/#v15_signoff) |
| Limits | [what we do not claim](docs/17_limits.md) | - |
| Decisions | [every choice and what it replaced](docs/18_decisions.md) | - |
| Bugs | [every mistake, by cause](docs/19_bugs.md) | - |
| Story | [the project in time order](docs/20_story.md) | [history](https://notcleo.github.io/cleo-gallery/#history) |
| AI usage | [who did what, where models failed](docs/21_ai_usage.md) | - |
| Prompts | [the prompts as typed](docs/ai/prompt-list/prompts.md) | - |
| Run behind each number | [log of CI runs](docs/23_log_index.md) | - |
| Everything else | [index of all pages, deliverables and folders](docs/README.md) | [all drawings](https://notcleo.github.io/cleo-gallery/#index) |

## Run it

One script, [cleo.sh](cleo.sh), installs the tools and runs every task:

```sh
git clone https://github.com/NotCleo/JS-PE && cd JS-PE
./cleo.sh setup        # finds out what is missing, asks before it installs packages
./cleo.sh check        # every tool runs once
./cleo.sh list         # every task, with its time
```

`setup` works on Ubuntu 22.04 and 24.04, Debian 12, Fedora and macOS (macOS has not been tried yet). On another system, or with `./cleo.sh setup --docker`, the tasks run in the project's image.

In a browser: [open in GitHub Codespaces](https://codespaces.new/NotCleo/JS-PE).

The steps by hand, and on to your own protocol and the board: [start-here guide](template/README.md).

## Repository

The doc check fails if a top-level folder is missing here.

```text
.
├── .claude/        # rules, phase commands and subagents for Claude Code
├── .devcontainer/  # the container for VS Code and GitHub Codespaces
├── .github/        # CI workflows, shared install steps, issue form
├── diagrams/       # 69 numbered diagrams, schematics, wiring guides, their generator
├── docs/           # design, verification and usage documents, protocol programs
├── files/          # every file of the ASIC flow, step by step
├── fpga/           # prototype on two FPGA boards, not the chip
├── formal/         # proofs, properties and planted errors
├── host/           # MicroPython library and demos for the RP2350
├── scenarios/      # test benches, one YAML file each
├── scripts/        # checks, reports and flow helpers
├── src/            # the RTL in Verilog, frozen
├── src_hardcaml/   # the same RTL in Hardcaml, proven equivalent
├── sw/             # assembler, simulator, their tests, protocol template
├── template/       # step-by-step guide, from clone to board
├── test/           # simulation of the chip with cocotb
└── tools/          # pinned versions, OSS CAD Suite installer, driver bench
```

## Power, timing and area

<table>
<tr>
<td valign="top">

**[Power](docs/15_power.md)**, typical corner

| Workload | Power |
|---|---|
| Idle, 50 MHz | 10.78 mW |
| UART and SPI, 50 MHz | 11.32 mW |
| 10BASE-T receive, 40 MHz | 8.76 mW |

</td>
<td valign="top">

**[Timing](docs/06_timing.md)** at 50 MHz

| Corner | Setup | Hold |
|---|---|---|
| Slow | 2.061 ns | 0.601 ns |
| Typical | 6.195 ns | 0.283 ns |
| Fast | 6.046 ns | 0.102 ns |

</td>
<td valign="top">

**[Area](docs/14_area.md)**, 8x4 tiles

| Item | Value |
|---|---|
| Core used | 41.1 % |
| Standard cells | 33 473 |
| Flip-flops | 2 573 |
| SRAM macro | 45 309 µm² |

</td>
</tr>
</table>

## Licence

Apache-2.0, see [LICENSE](LICENSE). Copies must include the licence text and keep the copyright notices, and changed files must say that they were changed.

## Tiny Tapeout terms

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

## Credits

- Jane Street, for the competition.
- Tiny Tapeout and IHP, for the template, the layout flow and the process.
- The authors of LibreLane, OpenROAD, Yosys, SymbiYosys, Icarus Verilog, Verilator, cocotb, sigrok and Hardcaml.
- Ken Pettit, for the walkthrough of the IHP SRAM macro.
- Anthropic, for Claude.

Code identifiers use the prefix `jspe_`; the name of the chip is Cleo.
