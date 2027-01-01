# Cleo: Semper Mutans, Semper Idem

Submission to Jane Street's [Protocol Emulator ASIC Challenge](https://blog.janestreet.com/protocol-emulator-asic-competition/)

[![gds: layout of submission-v2, passed](https://img.shields.io/badge/gds-submission--v2_passed-2ea44f)](https://github.com/NotCleo/JS-PE/actions/runs/52278803811)
[![test](https://github.com/NotCleo/JS-PE/actions/workflows/test.yaml/badge.svg?branch=main&event=push)](https://github.com/NotCleo/JS-PE/actions/workflows/test.yaml?query=branch%3Amain+event%3Apush)
[![verify: software tests and formal proofs](https://github.com/NotCleo/JS-PE/actions/workflows/verify.yaml/badge.svg?branch=main&event=push)](https://github.com/NotCleo/JS-PE/actions/workflows/verify.yaml?query=branch%3Amain+event%3Apush)
[![hardcaml](https://github.com/NotCleo/JS-PE/actions/workflows/hardcaml.yaml/badge.svg?branch=main&event=push)](https://github.com/NotCleo/JS-PE/actions/workflows/hardcaml.yaml?query=branch%3Amain+event%3Apush)
[![interop](https://github.com/NotCleo/JS-PE/actions/workflows/interop.yaml/badge.svg?branch=main&event=push)](https://github.com/NotCleo/JS-PE/actions/workflows/interop.yaml?query=branch%3Amain+event%3Apush)
[![docs](https://github.com/NotCleo/JS-PE/actions/workflows/docs.yaml/badge.svg?branch=main&event=push)](https://github.com/NotCleo/JS-PE/actions/workflows/docs.yaml?query=branch%3Amain+event%3Apush)
[![workspace](https://github.com/NotCleo/JS-PE/actions/workflows/workspace.yaml/badge.svg?branch=main&event=push)](https://github.com/NotCleo/JS-PE/actions/workflows/workspace.yaml?query=branch%3Amain+event%3Apush)

<img width="100%" alt="Cleo's layout in the Tiny Tapeout GDS viewer" src="docs/images/floorplan.jpeg">

*The finished layout: [open it in 3D](https://gds-viewer.tinytapeout.com/?pdk=ihp-sg13cmos5l&model=https%3A%2F%2Fnotcleo.github.io%2FJS-PE%2Ftinytapeout.oas)*

<img width="100%" alt="Labelled layout of Cleo: the GDS picture with the area of each block outlined and the pins on the top edge" src="diagrams/09_layout/layout_map.png">

*The same layout with each block outlined: [cells per block](docs/14_area.md#4-cells-per-block-after-layout)*

| Page | What's in it | Link |
|---|---|---|
| Website | every page below with search, a map of the project, all drawings and<br>waveforms | [notcleo.github.io/cleo](https://notcleo.github.io/cleo/) |
| Simulator | the chip's own Verilog in your browser, every pad checked against<br>Icarus | [notcleo.github.io/cleo/sim](https://notcleo.github.io/cleo/sim/),<br>[web/sim/](web/sim/README.md) |
| Write-up | the whole project in 15 minutes: idea, reasons, evidence, limits | [01_writeup](docs/01_writeup.md) |
| Applications | sensor, controller, monitor, bridge, fault injector | [02_applications](docs/02_applications.md) |
| Architecture | blocks, timing clock by clock, and the reason for each choice | [03_architecture](docs/03_architecture.md) |
| Instruction set | manual, and the same on a card of two pages | [04_isa](docs/04_isa.md), [card](docs/04_isa_card.pdf) |
| Protocols | every program: size, rate, options, tests; the flexibility trial | [05_protocols](docs/05_protocols.md) |
| Verification | every method, its result and what it does not show | [08_verification](docs/08_verification.md) |
| Driver bench | stock Linux drivers against a device with one fault | [09_driver_bench](docs/09_driver_bench.md) |
| Demos | a protocol added after the freeze; programs swapped while others run | [10_demo_new_protocol](docs/10_demo_new_protocol.md),<br>[11_demo_hotswap](docs/11_demo_hotswap.md) |
| Implementation | flow, settings, memory supply, sign-off reports | [13_implementation](docs/13_implementation.md), [files/](files/README.md) |
| Limits | what we do not claim, and why | [17_limits](docs/17_limits.md) |
| AI usage | who did what, tokens, where the models failed | [21_ai_usage](docs/21_ai_usage.md) |
| Datasheet | the Tiny Tapeout page: pins, how to test it | [info](docs/info.md) |
| Try it | from clone to your own protocol to the board | [template/](template/README.md) |
| All pages | the numbered list, folders and deliverables | [docs/](docs/README.md) |

## What it is

Cleo is a chip design that stands in for UART, SPI and I2C devices and is reprogrammed for protocols it was not built for.

- **Four identical engines.** Each holds one instruction, `guard : operation`, and carries it out in the clock in which the event arrives.
- **A protocol is a program.** A host loads it over three pins. Only 10BASE-T reception has its own hardware.
- **112 programs cover 130 combinations** of protocol and role ([list](docs/05_protocols.md#2-every-protocol)).
- **Programs change while others run.** Each engine can be loaded, started and stopped alone ([demo](docs/11_demo_hotswap.md)).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/01_concepts/architecture.dark.svg">
  <img alt="Cleo architecture: pin plane, host link, FIFOs, arbiter, SRAM, feeder, four engines, shared flags and LFSR, Ethernet receiver, with 27 numbered connections" src="diagrams/01_concepts/architecture.light.svg">
</picture>

## One use: a driver meets a faulty sensor

Stock Linux reads a temperature sensor over I2C. Cleo plays the sensor and holds the data line low from the address on:

| Step | What happens |
|---|---|
| Healthy read | `cat temp1_input` gives 25500, which is 25.5 °C |
| Cleo holds SDA low for 4 080 clocks | the driver reports **0 °C and no error**, because every acknowledge looks right |
| Next read | correct again |

- The kernel and its `lm75` driver are unmodified and run in a virtual machine; Cleo is simulated ([every row and its log](docs/09_driver_bench.md)).
- The same bench covers an EEPROM, a clock chip, a GPIO expander, SPI memories, an ADC, USB devices, and OpenOCD over JTAG and SWD.
- More uses: [applications](docs/02_applications.md).

## How a program works

The complete default UART transmitter, 8 words ([uart_tx.s](docs/spec/programs/uart_tx.s)):

```text
idle:   @hrx  : nop                 ; wait for a byte from the host
        tsync                       ; start the bit timer
tx:     pull  S                     ; byte into the shifter
        @tick : p0 <- 0             ; start bit
        loop { @tick : p0 <- out }  ; 8 data bits, one per tick
stop:   @tick : p0 <- 1             ; stop bit
        jrx   tx                    ; next byte is waiting: back to back
        jmp   idle
```

- `@tick : p0 <- 0` waits for the bit timer and drives the pin in that clock. No polling loop, so no jitter from one.
- A pad follows an input edge after 3 to 4 clocks plus the pads: 70 to 90 ns at 50 MHz ([reaction times](docs/06_timing.md#3-reaction-times)).
- The assembler proves each `.deadline` line: the next instruction is ready in time, whatever the other engines do ([what that covers](docs/01_writeup.md#what-a-deadline-proves)).

## Protocols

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

Several at once share four engines, 512 words of memory, the pads and one clock. `./cleo.sh fit uart_tx uart_rx spi_ctrl` says whether programs fit together and names every clash ([what each program uses](docs/12_budgets.md)).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/02_applications/hotswap.dark.svg">
  <img alt="Timeline of the hot-swap demo: UART, SPI, I2C and Joybus on three engines, with every load, start and stop" src="diagrams/02_applications/hotswap.light.svg">
</picture>

*The hot-swap demo: each program keeps the pads it has alone, in every clock ([steps and test](docs/11_demo_hotswap.md)).*

## Flexibility trial

A public random draw picked five protocols from a pool of 25, after the design was frozen and with the pass rules fixed before ([rules, pool, results](docs/05_protocols.md#8-flexibility-trial)).

| Protocol | Result | Program | Tests |
|---|---|---|---|
| TDM audio | [pass](docs/05_protocols.md#81-tdm-pass) | [tdm.s](docs/spec/programs/tdm.s), 59 words | [simulator](sw/tests/test_trial_tdm.py), [RTL](test/test_trial_tdm.py) |
| LPC | [**fail**](docs/05_protocols.md#82-lpc-fail): sigrok's decoder reads neither of the two required<br>cycles | [lpc.s](docs/spec/programs/lpc.s), 144 words | [simulator](sw/tests/test_trial_lpc.py), [RTL](test/test_trial_lpc.py) |
| EM4100 | [pass](docs/05_protocols.md#83-em4100-pass), bit time scaled at RTL | [em4100.s](docs/spec/programs/em4100.s), 66 words | [simulator](sw/tests/test_trial_em4100.py), [RTL](test/test_trial_em4100.py) |
| Qi backchannel | [pass](docs/05_protocols.md#84-qi-pass), bit time scaled at RTL | [qi.s](docs/spec/programs/qi.s), 85 words | [simulator](sw/tests/test_trial_qi.py), [RTL](test/test_trial_qi.py) |
| SEGA Maple | [pass](docs/05_protocols.md#85-maple-pass) | [maple.s](docs/spec/programs/maple.s), 138 words | [simulator](sw/tests/test_trial_maple.py), [RTL](test/test_trial_maple.py) |

## Evidence

| Question | Answer | Where it comes from | What it leaves open |
|---|---|---|---|
| Does the RTL do what<br>the simulator does? | 217/217 system tests at RTL, all 24<br>output pad bits compared in every<br>clock | simulation, [test run](https://github.com/NotCleo/JS-PE/actions/runs/53067000979) | both follow one<br>reading of the spec |
| Do the programs meet<br>their protocols? | 4 335 assembler and simulator tests<br>pass | simulation, [verify runs](https://github.com/NotCleo/JS-PE/actions/workflows/verify.yaml?query=branch%3Amain+event%3Apush) | the bus models are<br>ours |
| Do the blocks hold for<br>all inputs? | 232 formal properties proven over 15<br>blocks; [planted errors](docs/08_verification.md#11-mutation) show that the<br>proofs can fail | proof, [results](formal/RESULTS.md) | programs, except one |
| Is the layout the RTL? | every output and register proven<br>equal; all 217 system tests pass on<br>the final netlist | proof, [neteq run](https://github.com/NotCleo/JS-PE/actions/runs/52238815277);<br>simulation, [full run](https://github.com/NotCleo/JS-PE/actions/runs/53146843151)<br>on the netlist of the [gds run](https://github.com/NotCleo/JS-PE/actions/runs/52278803811) | the inside of the<br>SRAM macro |
| Is the layout clean? | DRC, LVS, antenna and the Tiny Tapeout<br>precheck pass | layout, [reports](files/README.md) | - |
<<<<<<< HEAD
| Does software we did<br>not write agree? | OpenOCD, Linux USB and Linux ARP work;<br>sigrok decodes 361 of 373 captures,<br>[the others are explained](docs/08_verification.md#failures-and-their-root-causes) | simulation, [interop run](https://github.com/NotCleo/JS-PE/actions/runs/52238834492) | only what that<br>software uses |
| Does it run on an<br>FPGA board? | built with timing met, and every demo<br>passes in a simulation of the board | [FPGA prototype](fpga/README.md): a<br>functional prototype, not<br>the chip | no result from the<br>board yet |
=======
| Does software we did<br>not write agree? | OpenOCD, Linux USB, Linux ARP and<br>`ping` work;<br>sigrok decodes 361 of 373 captures,<br>[the others are explained](docs/08_verification.md#failures-and-their-root-causes) | simulation, [interop run](https://github.com/NotCleo/JS-PE/actions/runs/53067001058) | only what that<br>software uses |
| Does it run on two<br>FPGA boards? | built, and every demo passes in a<br>simulation of both boards | [FPGA prototype](fpga/README.md): a<br>functional prototype, not<br>the chip | no result from the<br>boards yet |
>>>>>>> origin/main

All methods, with commands: [verification](docs/08_verification.md#2-all-methods-in-one-table). The run behind each number: [log index](docs/23_log_index.md).

## Area, timing and power

IHP SG13 CMOS5L, 130 nm, 8x4 tiles. All three tables come from the reports of the [final layout run](https://github.com/NotCleo/JS-PE/actions/runs/52278803811).

### Area

<!-- area:begin -->

| Area | Cells | Area | Share of the core |
|---|---|---|---|
| Die, 8x4 tiles | - | 1 225 260 µm² | - |
| Core | - | 1 208 170 µm² | 100 % |
| Logic | 21 456 | 216 494 µm² | 17.9 % |
| Flip-flops | 2 573 | 126 048 µm² | 10.4 % |
| Timing repair buffers | 8 096 | 92 308 µm² | 7.6 % |
| Clock tree | 446 | 11 919 µm² | 1.0 % |
| Inverters, antenna cells | 902 | 4 982 µm² | 0.4 % |
| SRAM macro, 512 x 16 | 1 macro | 45 309 µm² | 3.8 % |
| **Used** | **33 473 + 1 macro** | **497 060 µm²** | **41.1 %** |

<!-- area:end -->

- **There is room.** The design uses 41.1 % of the core, and our own limit was 60 %.
- **Waiting costs flip-flops.** Each engine keeps its armed instruction, timer and shifter in its own registers, so four engines never disturb each other.
- **One macro holds all programs.** The SRAM takes 9 % of the used area for 512 words; in flip-flops a quarter of the words took 3.6 times that area ([by module and block](docs/14_area.md)).

### Timing

<!-- timing:begin -->

| Timing at 50 MHz (20 ns) | Slow, 1.08 V, 125 °C | Typical, 1.20 V, 25 °C | Fast, 1.32 V, −40 °C |
|---|---|---|---|
| Setup, worst slack | **2.061 ns** | 6.195 ns | 6.046 ns |
| Setup, register to register | 2.061 ns | 8.615 ns | 9.573 ns |
| Hold, worst slack | 0.601 ns | 0.283 ns | **0.102 ns** |
| Clock skew, setup / hold | 0.504 / −0.605 ns | 0.456 / −0.494 ns | 0.425 / −0.430 ns |
| Violations | 0 | 0 | 0 |
| Worst path | flip-flop to the SRAM's inputs | from or to a pin | from or to a pin |

<!-- timing:end -->

- **50 MHz is the rated clock.** The slow corner, hot and at low voltage, is the limit for setup.
- **Hold is met everywhere.** The fast corner is the limit there, and no clock setting could repair a hold violation.
- **The memory sets the speed.** The longest path ends at the SRAM's inputs; every try at a faster clock failed ([runs](docs/24_misc.md#layout-and-prefetcher-experiments), [reaction times](docs/06_timing.md)).

### Power

<!-- power:begin -->

| Power, simulated activity | Slow, 1.08 V | Typical, 1.20 V | Fast, 1.32 V |
|---|---|---|---|
| Idle, 50 MHz | 8.72 mW, 8.07 mA | 10.78 mW, 8.98 mA | 13.39 mW, 10.14 mA |
| UART and SPI on three engines, 50 MHz | 9.11 mW, 8.44 mA | 11.32 mW, 9.43 mA | 14.07 mW, 10.66 mA |
| 10BASE-T receive, 40 MHz | 7.08 mW, 6.56 mA | 8.76 mW, 7.30 mA | 10.90 mW, 8.26 mA |

| Drop on the supply wires, at 9.05 mA | VPWR | VGND | Both at one cell | Of 1.2 V |
|---|---|---|---|---|
| Fed as on the chip, by Tiny Tapeout's straps | 0.805 mV | 0.595 mV | 1.371 mV | 0.11 % |
| Worst case, fed at one die edge only | 5.909 mV | 4.983 mV | 10.831 mV | 0.90 % |

<!-- power:end -->

- **Power hardly depends on the program.** The clock runs through every flip-flop all the time; there is no clock gating.
- **The peak over all recorded workloads is 10.66 mA**, in the busy case at the fast corner. These are averages over 10 000 clocks; peaks inside a clock were not analysed.
- **The supply wires are not a limit.** Even fed at one edge the drop is under 1 %; the power switch and the chip's own grid are not included ([method](docs/15_power.md)).

## Limits

- **All results are simulation, proof or layout analysis.** The RP2350 host code has run only against simulations.
- **Shared resources.** 512 words of memory and one CRC unit for all engines, so not every mix of programs fits.
- **Speed.** USB full speed and RMII are out of reach; 10BASE-T reception needs a 40 MHz clock.
- **Programs are tested, not proven,** with one exception. The proofs cover the hardware blocks.

Every limit with its reason: [limits](docs/17_limits.md).

## Try it

One script, [cleo.sh](cleo.sh), installs the tools and runs every task:

```sh
git clone https://github.com/NotCleo/JS-PE && cd JS-PE
./cleo.sh setup        # finds out what is missing, asks before it installs packages
./cleo.sh check        # every tool runs once
./cleo.sh list         # every task, with its time
```

- Tried on Ubuntu 22.04 and 24.04, Debian 12 and Fedora, each on x86-64 in a clean container ([setup run](https://github.com/NotCleo/JS-PE/actions/runs/53051630777)). Not tried: macOS and ARM64.
- On any other system `./cleo.sh setup --docker` uses the project's image.
- In a browser: [open in GitHub Codespaces](https://codespaces.new/NotCleo/JS-PE).
- Your own protocol, step by step: [start-here guide](template/README.md#6-write-your-own-protocol).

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
├── fpga/           # prototype on an FPGA board, not the chip
├── formal/         # proofs, properties and planted errors
├── host/           # MicroPython library and demos for the RP2350
├── scenarios/      # test benches, one YAML file each
├── scripts/        # checks, reports and flow helpers
├── src/            # the RTL in Verilog, frozen
├── src_hardcaml/   # the same RTL in Hardcaml, proven equivalent
├── sw/             # assembler, simulator, their tests, protocol template
├── template/       # step-by-step guide, from clone to board
├── test/           # simulation of the chip with cocotb
├── tools/          # pinned versions, OSS CAD Suite installer, driver bench
└── web/            # the chip in the browser, as WebAssembly
```

Code identifiers use the prefix `jspe_`; the name of the chip is Cleo.

## AI use

Claude wrote the RTL, the tools, the tests, the proofs and the documents. Our team set the requirements and rules, chose the architecture and approved every merge. Who did what, tokens, and where the models failed: [AI usage](docs/21_ai_usage.md); the prompts as typed: [prompt list](docs/ai/prompt-list/prompts.md).

## License

Cleo is under the [Apache License 2.0](LICENSE): design, tools, tests and documents. You may use, change and sell it. Copies must include the licence and keep the copyright notices, and changed files must say that they were changed.

Parts with their own licence or author:

| Part | Where | Author | Licence |
|---|---|---|---|
| Process design kit (PDK): technology files,<br>cell netlists, check rules | [files/00_PDK/](files/00_PDK/README.md) | IHP PDK Authors | Apache-2.0 |
| SRAM macro `RM_IHPSG13_1P_512x16_c2_bm_bist`:<br>abstract, netlist, simulation model | [files/00_PDK/](files/00_PDK/README.md),<br>[test/ihp_sram/](test/ihp_sram) | IHP PDK Authors | Apache-2.0 |
| Verilog template: repository structure,<br>testbench frame, workflows | [test/tb.v](test/tb.v),<br>[.github/workflows/](.github/workflows) | Tiny Tapeout | Apache-2.0 |
| Power-grid script, changed for the SRAM | [src/pdn_cfg.tcl](src/pdn_cfg.tcl) | LibreLane<br>Contributors,<br>Efabless | Apache-2.0 |
| Board constraint file, unchanged | [fpga/constr/digilent/](fpga/constr/digilent/README.md) | Digilent | [MIT](fpga/constr/digilent/LICENSE.txt) |
| Three Linux kernel modules of the driver<br>bench | [cleo_glue.c](tools/driver_bench/guest/cleo_glue.c),<br>[cleo_spi.c](tools/driver_bench/guest/cleo_spi.c),<br>[hold_part.c](tools/driver_bench/repro/hold_part.c) | this project | GPL-2.0, as<br>kernel modules |

Tools and Python packages are downloaded at setup and are not part of the repository; each keeps its own licence ([versions](tools/README.md)).

## Tiny Tapeout terms

The parts of the [Tiny Tapeout terms](https://tinytapeout.com/terms/) that concern a submitted design:

| Term | What it asks | In this repository |
|---|---|---|
| 1.2 | the documentation and form that the production run<br>requires | the structure of the Verilog template, a [datasheet](docs/info.md),<br>and a [passing precheck](files/29_TT_PRECHECK/README.md) |
| 1.3 | design and documentation are published, inside the<br>combined design | the repository is public, with its CI runs |
| 4.1 | Apache-2.0 or compatible; third-party terms are<br>respected | the design is Apache-2.0; the table above lists<br>every other part |
| 4.4 | Tiny Tapeout may use, change for integration,<br>manufacture and publish the design | nothing here limits that |

The kernel modules and the FPGA files are tools beside the design and are not in the chip.

## Acknowledgements

- **Jane Street**, for the competition.
- **Tiny Tapeout**, for the template, the layout action, the viewer and the demo board.
- **IHP**, for the open 130 nm process and its SRAM macro.
- **Ken Pettit**, for the walkthrough of the IHP SRAM macro.
- **Layout:** LibreLane, OpenROAD, OpenSTA, Magic, KLayout, Netgen.
- **Verification:** Yosys, SymbiYosys, Icarus Verilog, Verilator, cocotb, pytest, sigrok, ngspice, Hardcaml.
- **Partners in the interoperability tests:** OpenOCD, the Linux kernel, QEMU.
- **Anthropic**, for Claude.

## Team

Team Iris: Amruth Ayaan Gulawani, Joel Dan Philip, Arya Thakkar.

| Submission | Date | Release | Commit | Layout run |
|---|---|---|---|---|
| Cleo | 28 December 2026 | [submission-v2](https://github.com/NotCleo/JS-PE/releases/tag/submission-v2) | [98e6bea](https://github.com/NotCleo/JS-PE/commit/98e6bea) | [passed on this commit](https://github.com/NotCleo/JS-PE/actions/runs/52278803811) |
