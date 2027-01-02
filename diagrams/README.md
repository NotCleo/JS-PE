# Diagrams

This folder holds the drawings of the project. 74 numbered diagrams show how something runs: blocks, arrows, a step number on each arrow and the list of steps. The other folders hold schematics, wiring guides, the instruction formats and the layout.

- Every drawing is an SVG in a light and a dark version. A page of this repository shows the one that fits your GitHub theme.
- The [website](https://notcleo.github.io/cleo/gallery/) shows them at full size.
- The scripts in [gen/](gen/README.md) make the drawings. This command draws them again and writes this page:

```sh
python3 diagrams/gen/run.py
```

- It needs the packages in [requirements.txt](../requirements.txt) and the Inter font. `dg.py` looks for the font in `INTER_DIR`, in the system fonts and in `~/.local/share/fonts`.
- `python3 diagrams/gen/check.py` compares each drawing with its step list and each pin with [18_wiring.md](../docs/18_wiring.md). `make check` runs it. With `--regen` it draws everything again and compares.
- `python3 diagrams/gen/spice.py` runs every circuit of [spice/](06_schematics/spice) in ngspice and compares the results with the calculations. With `--write` it writes the files, the plots and the tables of 18_wiring.md again. The variable `NGSPICE` names the program if it is not in the path.
- [template/](template/README.md) has a small script for each kind of drawing, to start your own.
- [docs/25_misc.md](../docs/25_misc.md#diagrams-how-the-set-grew) lists how the set grew.

## 01_concepts

When the chip helps, what is inside it, and how a program gets in and runs.

| Diagram | What it shows | Files | Website |
|---|---|---|---|
| [overview](#cleo-in-six-blocks) | The chip in six blocks: start here | [light](01_concepts/overview.light.svg), [dark](01_concepts/overview.dark.svg) | [overview](https://notcleo.github.io/cleo/gallery/#overview) |
| [instruction_time](#one-instruction-in-time-the-start-bit-of-a-uart) | An instruction waits, fires and is replaced, clock by clock | [light](01_concepts/instruction_time.light.svg), [dark](01_concepts/instruction_time.dark.svg) | [instruction_time](https://notcleo.github.io/cleo/gallery/#instruction_time) |
| [reaction_time](#from-an-edge-on-one-pin-to-a-change-on-another) | From an input edge through the chip to an output edge | [light](01_concepts/reaction_time.light.svg), [dark](01_concepts/reaction_time.dark.svg) | [reaction_time](https://notcleo.github.io/cleo/gallery/#reaction_time) |
| [memory_slots](#who-reads-the-program-memory-in-which-clock) | Which engine reads the program memory in which clock | [light](01_concepts/memory_slots.light.svg), [dark](01_concepts/memory_slots.dark.svg) | [memory_slots](https://notcleo.github.io/cleo/gallery/#memory_slots) |
| [architecture](#cleo-architecture-blocks-and-connections-of-the-rtl) | Every block of the chip and the connections between them | [light](01_concepts/architecture.light.svg), [dark](01_concepts/architecture.dark.svg) | [architecture_diagram](https://notcleo.github.io/cleo/gallery/#architecture_diagram) |
| [four_cases](#when-cleo-helps-hard-ip-and-physical-interface-present-or-missing) | Four boards, with and without the protocol block and the line parts | [light](01_concepts/four_cases.light.svg), [dark](01_concepts/four_cases.dark.svg) | [four_cases](https://notcleo.github.io/cleo/gallery/#four_cases) |
| [hard_ip_setup](#hard-ip-mode-setup) | How a driver sets up a fixed protocol block | [light](01_concepts/hard_ip_setup.light.svg), [dark](01_concepts/hard_ip_setup.dark.svg) | [hard_ip_setup](https://notcleo.github.io/cleo/gallery/#hard_ip_setup) |
| [hard_ip_tx](#hard-ip-transmit) | How a fixed protocol block sends bytes | [light](01_concepts/hard_ip_tx.light.svg), [dark](01_concepts/hard_ip_tx.dark.svg) | [hard_ip_tx](https://notcleo.github.io/cleo/gallery/#hard_ip_tx) |
| [hard_ip_rx](#hard-ip-receive) | How a fixed protocol block receives bytes | [light](01_concepts/hard_ip_rx.light.svg), [dark](01_concepts/hard_ip_rx.dark.svg) | [hard_ip_rx](https://notcleo.github.io/cleo/gallery/#hard_ip_rx) |
| [cleo_case_a](#case-3-hard-ip-missing-physical-interface-present-cleo-fills-the-ip) | Cleo replaces a missing protocol block; the line parts are on the board | [light](01_concepts/cleo_case_a.light.svg), [dark](01_concepts/cleo_case_a.dark.svg) | [cleo_case_a](https://notcleo.github.io/cleo/gallery/#cleo_case_a) |
| [cleo_case_b](#case-4-hard-ip-and-physical-interface-missing-cleo-plus-a-breakout-pmod) | Cleo and a breakout Pmod replace both the protocol block and the line parts | [light](01_concepts/cleo_case_b.light.svg), [dark](01_concepts/cleo_case_b.dark.svg) | [cleo_case_b](https://notcleo.github.io/cleo/gallery/#cleo_case_b) |
| [cleo_load](#cleo-how-a-protocol-program-is-loaded-and-started) | How a program is assembled, loaded, checked and started | [light](01_concepts/cleo_load.light.svg), [dark](01_concepts/cleo_load.dark.svg) | [cleo_load](https://notcleo.github.io/cleo/gallery/#cleo_load) |
| [cleo_tx](#cleo-transmit-path-inside-the-chip) | The way of a byte from the host to a pin | [light](01_concepts/cleo_tx.light.svg), [dark](01_concepts/cleo_tx.dark.svg) | [cleo_tx](https://notcleo.github.io/cleo/gallery/#cleo_tx) |
| [cleo_rx](#cleo-receive-path-inside-the-chip) | The way of a byte from a pin to the host | [light](01_concepts/cleo_rx.light.svg), [dark](01_concepts/cleo_rx.dark.svg) | [cleo_rx](https://notcleo.github.io/cleo/gallery/#cleo_rx) |
| [demo_board_echo](#uart-echo-on-the-demo-board-which-rp2350-pin-meets-which-cleo-pin) | Which RP2350 pin meets which Cleo pin in the UART echo | [light](01_concepts/demo_board_echo.light.svg), [dark](01_concepts/demo_board_echo.dark.svg) | [demo_board_echo](https://notcleo.github.io/cleo/gallery/#demo_board_echo) |

## 02_applications

What you can do with the chip on a bench or in a system. The two lm75 drawings are made by [scripts/diagrams/](../scripts/diagrams).

| Diagram | What it shows | Files | Website |
|---|---|---|---|
| [sensor_emulation](#sensor-emulation-cleo-is-the-i2c-sensor-and-stretches-one-chosen-read) | Cleo answers as an I2C sensor and stretches one chosen read | [light](02_applications/sensor_emulation.light.svg), [dark](02_applications/sensor_emulation.dark.svg) | [sensor_emulation](https://notcleo.github.io/cleo/gallery/#sensor_emulation) |
| [controller_reload](#controller-in-a-system-a-new-program-for-each-protocol-no-reset) | Cleo controls a UART, an SPI and an I2C device, one program after the other | [light](02_applications/controller_reload.light.svg), [dark](02_applications/controller_reload.dark.svg) | [controller_reload](https://notcleo.github.io/cleo/gallery/#controller_reload) |
| [driver_test](#testing-a-driver-or-firmware-with-cleo-as-the-device) | Cleo plays the device that a driver or firmware expects | [light](02_applications/driver_test.light.svg), [dark](02_applications/driver_test.dark.svg) | [driver_test](https://notcleo.github.io/cleo/gallery/#driver_test) |
| [driver_bench](#driver-bench-stock-linux-drivers-against-a-cleo-that-misbehaves-in-one-chosen-way) | Stock Linux drivers in a virtual machine meet a simulated Cleo with one fault | [light](02_applications/driver_bench.light.svg), [dark](02_applications/driver_bench.dark.svg) | [driver_bench](https://notcleo.github.io/cleo/gallery/#driver_bench) |
| [bus_monitor](#bus-monitor-cleo-listens-and-never-drives) | Cleo listens on a live bus and drives no pin | [light](02_applications/bus_monitor.light.svg), [dark](02_applications/bus_monitor.dark.svg) | [bus_monitor](https://notcleo.github.io/cleo/gallery/#bus_monitor) |
| [protocol_bridge](#protocol-bridge-two-engines-the-data-never-passes-through-the-host) | Two engines turn one bus into another inside the chip | [light](02_applications/protocol_bridge.light.svg), [dark](02_applications/protocol_bridge.dark.svg) | [protocol_bridge](https://notcleo.github.io/cleo/gallery/#protocol_bridge) |
| [fault_testing](#fault-and-robustness-testing-with--d-faults1) | Cleo sends chosen errors to test how the other side reacts | [light](02_applications/fault_testing.light.svg), [dark](02_applications/fault_testing.dark.svg) | [fault_testing](https://notcleo.github.io/cleo/gallery/#fault_testing) |
| [hil_ci](#scenario-files-one-yaml-run-on-iss-and-rtl-in-ci-board-plan-ready) | One YAML file runs on the simulator and the RTL and gives a board plan | [light](02_applications/hil_ci.light.svg), [dark](02_applications/hil_ci.dark.svg) | [hil_ci](https://notcleo.github.io/cleo/gallery/#hil_ci) |
| lm75_read | How a Linux laptop reads a real LM75: program, kernel, drivers, SMBus controller, wires, registers | [light](02_applications/lm75_read.light.svg), [dark](02_applications/lm75_read.dark.svg) | in the [driver bench](../docs/11_driver_bench.md#1-how-it-works) |
| lm75_bench | The same read on the driver bench, with a simulated Cleo in the place of the LM75 | [light](02_applications/lm75_bench.light.svg), [dark](02_applications/lm75_bench.dark.svg) | in the [driver bench](../docs/11_driver_bench.md#1-how-it-works) |
| hotswap | Programs loaded, started and stopped while other engines run, on one time axis | [light](02_applications/hotswap.light.svg), [dark](02_applications/hotswap.dark.svg) | in the [hot-swap demo](../docs/08_demo_hotswap.md) |

## 03_protocols

One protocol or one feature each: the program, the engines, the pads and the parts outside.

| Diagram | What it shows | Files | Website |
|---|---|---|---|
| [jtag_ctrl](#jtag-controller-jtag_ctrls) | JTAG controller on one engine | [light](03_protocols/jtag_ctrl.light.svg), [dark](03_protocols/jtag_ctrl.dark.svg) | [jtag_ctrl](https://notcleo.github.io/cleo/gallery/#jtag_ctrl) |
| [uart](#uart-tx-and-rx-uart_txs-on-e0-uart_rxs-on-e1) | UART transmit and receive on two engines | [light](03_protocols/uart.light.svg), [dark](03_protocols/uart.dark.svg) | [uart](https://notcleo.github.io/cleo/gallery/#uart) |
| [spi_ctrl](#spi-controller-spi_ctrls-on-e0) | SPI controller on one engine | [light](03_protocols/spi_ctrl.light.svg), [dark](03_protocols/spi_ctrl.dark.svg) | [spi_ctrl](https://notcleo.github.io/cleo/gallery/#spi_ctrl) |
| [spi_tgt](#spi-target-with-a-register-table-spi_tgts-on-e0) | SPI target that answers from a register table in memory | [light](03_protocols/spi_tgt.light.svg), [dark](03_protocols/spi_tgt.dark.svg) | [spi_tgt](https://notcleo.github.io/cleo/gallery/#spi_tgt) |
| [i2c_ctrl](#i2c-controller-i2c_ctrls-on-e0) | I2C controller on one engine | [light](03_protocols/i2c_ctrl.light.svg), [dark](03_protocols/i2c_ctrl.dark.svg) | [i2c_ctrl](https://notcleo.github.io/cleo/gallery/#i2c_ctrl) |
| [i2c_tgt](#i2c-target-cleo-plays-the-sensor-i2c_tgts-on-e0) | I2C target on one engine, in the place of a sensor | [light](03_protocols/i2c_tgt.light.svg), [dark](03_protocols/i2c_tgt.dark.svg) | [i2c_tgt](https://notcleo.github.io/cleo/gallery/#i2c_tgt) |
| [swd_host](#swd-host-swd_hosts-on-e0) | SWD host on one engine | [light](03_protocols/swd_host.light.svg), [dark](03_protocols/swd_host.dark.svg) | [swd_host](https://notcleo.github.io/cleo/gallery/#swd_host) |
| [mdio_ctrl](#mdio-station-clause-22-and-45-mdio_ctrls-on-e0) | MDIO station for clauses 22 and 45 | [light](03_protocols/mdio_ctrl.light.svg), [dark](03_protocols/mdio_ctrl.dark.svg) | [mdio_ctrl](https://notcleo.github.io/cleo/gallery/#mdio_ctrl) |
| [can](#can-20ab-node-with-a-transceiver-can2bs-xcvr1) | CAN 2.0A/B node with an external transceiver | [light](03_protocols/can.light.svg), [dark](03_protocols/can.dark.svg) | [can](https://notcleo.github.io/cleo/gallery/#can) |
| [ws2812](#ws2812--sk6812-leds-ws2812s-on-e0) | Data stream for WS2812 and SK6812 LEDs | [light](03_protocols/ws2812.light.svg), [dark](03_protocols/ws2812.dark.svg) | [ws2812](https://notcleo.github.io/cleo/gallery/#ws2812) |
| [manchester](#manchester-tx-and-rx-manchesters-tx-on-e0-rx-on-e1) | Manchester transmit and receive on two engines | [light](03_protocols/manchester.light.svg), [dark](03_protocols/manchester.dark.svg) | [manchester](https://notcleo.github.io/cleo/gallery/#manchester) |
| [usb_ls](#usb-20-low-speed-device-usb_lss-tx-on-e0-rx-on-e1) | USB low-speed device on two engines | [light](03_protocols/usb_ls.light.svg), [dark](03_protocols/usb_ls.dark.svg) | [usb_ls](https://notcleo.github.io/cleo/gallery/#usb_ls) |
| [eth_tx](#10base-t-transmit-eth_txs-on-e0-fed-from-memory-by-jspe_feed) | 10BASE-T transmit: a program sends frames from memory | [light](03_protocols/eth_tx.light.svg), [dark](03_protocols/eth_tx.dark.svg) | [eth_tx](https://notcleo.github.io/cleo/gallery/#eth_tx) |
| [eth_rx](#10base-t-receive-hardware-block-jspe_eth_rx-frames-into-a-memory-ring) | 10BASE-T receive: a hardware block stores frames in a ring | [light](03_protocols/eth_rx.light.svg), [dark](03_protocols/eth_rx.dark.svg) | [eth_rx](https://notcleo.github.io/cleo/gallery/#eth_rx) |
| [ethernet_10baset](#10base-t-on-cleo-transmit-is-a-program-receive-has-dedicated-rtl) | 10BASE-T transmit and receive in one picture | [light](03_protocols/ethernet_10baset.light.svg), [dark](03_protocols/ethernet_10baset.dark.svg) | [ethernet_10baset](https://notcleo.github.io/cleo/gallery/#ethernet_10baset) |
| [eth_pmod](#ethernet-pmod-the-analog-parts-between-cleo-and-the-rj45-jack) | The analog parts between Cleo and the RJ45 jack | [light](03_protocols/eth_pmod.light.svg), [dark](03_protocols/eth_pmod.dark.svg) | [eth_pmod](https://notcleo.github.io/cleo/gallery/#eth_pmod) |
| [how_a_protocol_runs](#how-a-protocol-runs-on-cleo-any-program-any-engine) | What every protocol has in common, and the three things that change | [light](03_protocols/how_a_protocol_runs.light.svg), [dark](03_protocols/how_a_protocol_runs.dark.svg) | [how_a_protocol_runs](https://notcleo.github.io/cleo/gallery/#how_a_protocol_runs) |
| [bridge_uart_spi](#bridge-uart-rx--spi-controller-tx-bridge_uart_spis-on-e1-and-e0) | UART bytes in, SPI bytes out, through a ring in memory | [light](03_protocols/bridge_uart_spi.light.svg), [dark](03_protocols/bridge_uart_spi.dark.svg) | [bridge_uart_spi](https://notcleo.github.io/cleo/gallery/#bridge_uart_spi) |
| [bridge_i2c_uart](#bridge-i2c-target-write--uart-tx-bridge_i2c_uarts-on-e0-and-e1) | I2C writes in, UART bytes out, through a mailbox in memory | [light](03_protocols/bridge_i2c_uart.light.svg), [dark](03_protocols/bridge_i2c_uart.dark.svg) | [bridge_i2c_uart](https://notcleo.github.io/cleo/gallery/#bridge_i2c_uart) |
| [monitor](#spi-monitor-two-engines-listen-no-pad-is-driven-spi_mons-on-e0-and-e1) | Two engines record both SPI data lines and drive no pin | [light](03_protocols/monitor.light.svg), [dark](03_protocols/monitor.dark.svg) | [monitor](https://notcleo.github.io/cleo/gallery/#monitor) |
| [fault_injection](#fault-injection-a-fault-word-per-engine-written-by-the-host-read-by-the-engine-uart_txs-faults1) | A fault word that the host writes and the engine reads | [light](03_protocols/fault_injection.light.svg), [dark](03_protocols/fault_injection.dark.svg) | [fault_injection](https://notcleo.github.io/cleo/gallery/#fault_injection) |
| [memory_data](#data-in-program-memory-tables-buffers-rings-and-the-feeder) | Tables, buffers and rings in program memory, and the feeder | [light](03_protocols/memory_data.light.svg), [dark](03_protocols/memory_data.dark.svg) | [memory_data](https://notcleo.github.io/cleo/gallery/#memory_data) |

## 04_verification

One verification method each: what goes in, which tool runs, and what decides pass or fail.

| Diagram | What it shows | Files | Website |
|---|---|---|---|
| [v01_lint](#1--lint-and-structure-verilator-and-yosys-read-every-rtl-file) | Verilator and yosys read every RTL file | [light](04_verification/v01_lint.light.svg), [dark](04_verification/v01_lint.dark.svg) | [v01_lint](https://notcleo.github.io/cleo/gallery/#v01_lint) |
| [v02_isa_source](#2--one-isa-source-isayaml-generates-every-encoding) | One file generates the encodings of the tools and the RTL | [light](04_verification/v02_isa_source.light.svg), [dark](04_verification/v02_isa_source.dark.svg) | [v02_isa_source](https://notcleo.github.io/cleo/gallery/#v02_isa_source) |
| [v03_iss_tests](#3--iss-and-toolchain-tests-all-112-programs-against-independent-bus-models) | Every program runs in the simulator against a bus model | [light](04_verification/v03_iss_tests.light.svg), [dark](04_verification/v03_iss_tests.dark.svg) | [v03_iss_tests](https://notcleo.github.io/cleo/gallery/#v03_iss_tests) |
| [v04_bounds](#4--static-arming-bound-against-the-iss-sweep) | The deadline check of the assembler against measured times | [light](04_verification/v04_bounds.light.svg), [dark](04_verification/v04_bounds.dark.svg) | [v04_bounds](https://notcleo.github.io/cleo/gallery/#v04_bounds) |
| [v05_block_tests](#5--rtl-block-tests-one-cocotb-test-file-per-block) | One test file per RTL block | [light](04_verification/v05_block_tests.light.svg), [dark](04_verification/v05_block_tests.dark.svg) | [v05_block_tests](https://notcleo.github.io/cleo/gallery/#v05_block_tests) |
| [v06_engine_lockstep](#6--engine-lockstep-one-rtl-engine-against-the-iss-clock-by-clock) | One RTL engine against the simulator, clock by clock | [light](04_verification/v06_engine_lockstep.light.svg), [dark](04_verification/v06_engine_lockstep.dark.svg) | [v06_engine_lockstep](https://notcleo.github.io/cleo/gallery/#v06_engine_lockstep) |
| [v07_system_lockstep](#7--system-lockstep-the-whole-chip-against-the-iss-at-the-pads) | The whole chip against the simulator at the pads | [light](04_verification/v07_system_lockstep.light.svg), [dark](04_verification/v07_system_lockstep.dark.svg) | [v07_system_lockstep](https://notcleo.github.io/cleo/gallery/#v07_system_lockstep) |
| [v08_random](#8--random-regression-random-programs-rnd1-and-random-protocol-traffic-rnd2) | Random programs and random protocol traffic | [light](04_verification/v08_random.light.svg), [dark](04_verification/v08_random.dark.svg) | [v08_random](https://notcleo.github.io/cleo/gallery/#v08_random) |
| [v09_coverage](#9--coverage-what-the-tests-and-proofs-reach) | Which RTL lines, branches and signals the tests reach | [light](04_verification/v09_coverage.light.svg), [dark](04_verification/v09_coverage.dark.svg) | [v09_coverage](https://notcleo.github.io/cleo/gallery/#v09_coverage) |
| [v10_formal](#10--formal-every-block-proven-against-properties-from-the-spec) | Proofs of properties for every block | [light](04_verification/v10_formal.light.svg), [dark](04_verification/v10_formal.dark.svg) | [v10_formal](https://notcleo.github.io/cleo/gallery/#v10_formal) |
| [v11_mutation](#11--mutation-do-the-formal-properties-catch-real-faults) | Planted faults that the proofs must find | [light](04_verification/v11_mutation.light.svg), [dark](04_verification/v11_mutation.dark.svg) | [v11_mutation](https://notcleo.github.io/cleo/gallery/#v11_mutation) |
| [v12_gate_level](#12--gate-level-the-system-tests-on-the-post-layout-netlist) | The system tests on the netlist after layout | [light](04_verification/v12_gate_level.light.svg), [dark](04_verification/v12_gate_level.dark.svg) | [v12_gate_level](https://notcleo.github.io/cleo/gallery/#v12_gate_level) |
| [v13_sdf](#13--sdf-simulation-the-netlist-with-slow-corner-delays) | The netlist with the delays of the slow corner | [light](04_verification/v13_sdf.light.svg), [dark](04_verification/v13_sdf.dark.svg) | [v13_sdf](https://notcleo.github.io/cleo/gallery/#v13_sdf) |
| [v14_neteq](#14--netlist-equivalence-the-post-route-netlist-computes-the-rtl) | Proof that the netlist after layout computes the same as the RTL | [light](04_verification/v14_neteq.light.svg), [dark](04_verification/v14_neteq.dark.svg) | [v14_neteq](https://notcleo.github.io/cleo/gallery/#v14_neteq) |
| [v15_signoff](#15--physical-sign-off-timing-layout-checks-power) | Timing, layout checks and power of the final layout | [light](04_verification/v15_signoff.light.svg), [dark](04_verification/v15_signoff.dark.svg) | [v15_signoff](https://notcleo.github.io/cleo/gallery/#v15_signoff) |
| [v16_power](#16--power-from-real-workloads-and-ir-drop) | Power from simulated workloads, and an estimate of the supply drop | [light](04_verification/v16_power.light.svg), [dark](04_verification/v16_power.dark.svg) | [v16_power](https://notcleo.github.io/cleo/gallery/#v16_power) |
| [v17_margin](#17--timing-margin-sweep-two-parameters-compare-with-the-predicted-boundary) | Where a protocol stops working when one timing value moves | [light](04_verification/v17_margin.light.svg), [dark](04_verification/v17_margin.dark.svg) | [v17_margin](https://notcleo.github.io/cleo/gallery/#v17_margin) |
| [v18_sigrok](#18--sigrok-cross-check-third-party-decoders-read-the-rtl-pads) | The sigrok decoders read the signals of the RTL | [light](04_verification/v18_sigrok.light.svg), [dark](04_verification/v18_sigrok.dark.svg) | [v18_sigrok](https://notcleo.github.io/cleo/gallery/#v18_sigrok) |
| [v19a_openocd](#19a--interop-unmodified-openocd-debugs-cleo-over-jtag-and-swd) | OpenOCD debugs through Cleo over JTAG and SWD | [light](04_verification/v19a_openocd.light.svg), [dark](04_verification/v19a_openocd.dark.svg) | [v19a_openocd](https://notcleo.github.io/cleo/gallery/#v19a_openocd) |
| [v19b_usbip](#19b--interop-the-linux-kernel-enumerates-cleos-usb-device-over-usbip) | Linux finds the simulated USB device over USB/IP | [light](04_verification/v19b_usbip.light.svg), [dark](04_verification/v19b_usbip.dark.svg) | [v19b_usbip](https://notcleo.github.io/cleo/gallery/#v19b_usbip) |
| [v19c_arp_tap](#19c--interop-linux-resolves-cleos-address-with-arp-over-a-tap-device) | Linux resolves the address of the simulated chip with ARP | [light](04_verification/v19c_arp_tap.light.svg), [dark](04_verification/v19c_arp_tap.dark.svg) | [v19c_arp_tap](https://notcleo.github.io/cleo/gallery/#v19c_arp_tap) |
| [v20_pio_model](#20--pio-host-link-checked-on-a-pio-model-that-two-references-agree-with) | The host link of the RP2350 on a model of its PIO block | [light](04_verification/v20_pio_model.light.svg), [dark](04_verification/v20_pio_model.dark.svg) | [v20_pio_model](https://notcleo.github.io/cleo/gallery/#v20_pio_model) |
| [v21_scenario](#21--scenario-runner-one-yaml-file-checked-then-run-on-the-iss-the-rtl-or-a-board) | One YAML file per test, checked and run on the simulator or the RTL | [light](04_verification/v21_scenario.light.svg), [dark](04_verification/v21_scenario.dark.svg) | [v21_scenario](https://notcleo.github.io/cleo/gallery/#v21_scenario) |
| [v22_trial](#22--flexibility-trial-five-protocols-drawn-by-a-public-beacon-on-the-frozen-chip) | Five protocols from a public random draw, on the frozen chip | [light](04_verification/v22_trial.light.svg), [dark](04_verification/v22_trial.dark.svg) | [v22_trial](https://notcleo.github.io/cleo/gallery/#v22_trial) |
| [v24_overview](#24--every-method-by-the-layer-it-checks) | All methods on one page, by the layer they check | [light](04_verification/v24_overview.light.svg), [dark](04_verification/v24_overview.dark.svg) | [v24_overview](https://notcleo.github.io/cleo/gallery/#v24_overview) |

## 05_software

The tools on the PC and the library on the demo board.

| Diagram | What it shows | Files | Website |
|---|---|---|---|
| [s01_toolchain](#toolchain-from-a-s-program-to-a-checked-image-and-its-three-users) | From a program to a checked image, and who uses the image | [light](05_software/s01_toolchain.light.svg), [dark](05_software/s01_toolchain.dark.svg) | [s01_toolchain](https://notcleo.github.io/cleo/gallery/#s01_toolchain) |
| [s02_host_stack](#host-stack-from-the-pc-through-the-rp2350-to-a-device) | From the PC through the RP2350 to a device | [light](05_software/s02_host_stack.light.svg), [dark](05_software/s02_host_stack.dark.svg) | [s02_host_stack](https://notcleo.github.io/cleo/gallery/#s02_host_stack) |
| [s03_new_protocol](#new-protocol-from-the-template-to-the-board-without-a-change-to-the-chip) | The steps of a new protocol, from the template to the board | [light](05_software/s03_new_protocol.light.svg), [dark](05_software/s03_new_protocol.dark.svg) | [s03_new_protocol](https://notcleo.github.io/cleo/gallery/#s03_new_protocol) |

## 06_schematics

The external parts of each protocol that needs some. [spice/](06_schematics/spice) has an LTspice schematic (`.asc`), an ngspice netlist (`.cir`) and a plot of each circuit; [18_wiring.md](../docs/18_wiring.md#11-circuit-files-and-component-choices) explains the values. Nothing here has been built.

| Diagram | What it shows | Files | Website |
|---|---|---|---|
| i2c_schematic | I2C, SMBus: 2 pull-ups to 3.3 V: 4.7 kΩ (400 kHz up to 75 pF), 2.2 kΩ (400 kHz up to 161 pF) or 1 kΩ (1 MHz up to 142 pF) | [light](06_schematics/i2c_schematic.light.svg), [dark](06_schematics/i2c_schematic.dark.svg) | [i2c_schematic](https://notcleo.github.io/cleo/gallery/#i2c_schematic) |
| spi_cs_schematic | SPI with four chip selects (`NCS=4`): 4.7 kΩ pull-up on each CS line | [light](06_schematics/spi_cs_schematic.light.svg), [dark](06_schematics/spi_cs_schematic.dark.svg) | [spi_cs_schematic](https://notcleo.github.io/cleo/gallery/#spi_cs_schematic) |
| qspi_schematic | Quad SPI flash: Pull-ups on IO2 and IO3 | [light](06_schematics/qspi_schematic.light.svg), [dark](06_schematics/qspi_schematic.dark.svg) | [qspi_schematic](https://notcleo.github.io/cleo/gallery/#qspi_schematic) |
| sd_schematic | SD card (SPI mode): 3.3 V card socket, pull-up on MISO | [light](06_schematics/sd_schematic.light.svg), [dark](06_schematics/sd_schematic.dark.svg) | [sd_schematic](https://notcleo.github.io/cleo/gallery/#sd_schematic) |
| rs485_schematic | RS-485, Modbus RTU, DMX512, PROFIBUS: 3.3 V RS-485 transceiver, DE and /RE both on `uo_out[1]` | [light](06_schematics/rs485_schematic.light.svg), [dark](06_schematics/rs485_schematic.dark.svg) | [rs485_schematic](https://notcleo.github.io/cleo/gallery/#rs485_schematic) |
| rs232_schematic | RS-232: RS-232 level transceiver | [light](06_schematics/rs232_schematic.light.svg), [dark](06_schematics/rs232_schematic.dark.svg) | [rs232_schematic](https://notcleo.github.io/cleo/gallery/#rs232_schematic) |
| lin_schematic | LIN: LIN transceiver with 3.3 V logic, 12 V bus supply | [light](06_schematics/lin_schematic.light.svg), [dark](06_schematics/lin_schematic.dark.svg) | [lin_schematic](https://notcleo.github.io/cleo/gallery/#lin_schematic) |
| midi_schematic | MIDI: Current-loop driver (OUT), opto-isolator (IN) | [light](06_schematics/midi_schematic.light.svg), [dark](06_schematics/midi_schematic.dark.svg) | [midi_schematic](https://notcleo.github.io/cleo/gallery/#midi_schematic) |
| irda_schematic | IrDA SIR: SIR transceiver (LED driver and receiver) | [light](06_schematics/irda_schematic.light.svg), [dark](06_schematics/irda_schematic.dark.svg) | [irda_schematic](https://notcleo.github.io/cleo/gallery/#irda_schematic) |
| hd_schematic | Single-wire UART, UPDI, SDI-12: Pull-up on the wire; SDI-12: 5 V translator that follows the pad direction | [light](06_schematics/hd_schematic.light.svg), [dark](06_schematics/hd_schematic.dark.svg) | [hd_schematic](https://notcleo.github.io/cleo/gallery/#hd_schematic) |
| iso7816_schematic | ISO 7816 smart card: Card socket, pull-up on I/O, 3 V card supply | [light](06_schematics/iso7816_schematic.light.svg), [dark](06_schematics/iso7816_schematic.dark.svg) | [iso7816_schematic](https://notcleo.github.io/cleo/gallery/#iso7816_schematic) |
| can_schematic | CAN with a transceiver (`XCVR=1`): 3.3 V CAN transceiver (not a 5 V-only part), 10 kΩ pull-up on TXD, 120 Ω termination at each end of the bus | [light](06_schematics/can_schematic.light.svg), [dark](06_schematics/can_schematic.dark.svg) | [can_schematic](https://notcleo.github.io/cleo/gallery/#can_schematic) |
| can_bench_schematic | CAN bench bus, no transceiver: 1 pull-up, 2.2 kΩ to 3.3 V | [light](06_schematics/can_bench_schematic.light.svg), [dark](06_schematics/can_bench_schematic.dark.svg) | [can_bench_schematic](https://notcleo.github.io/cleo/gallery/#can_bench_schematic) |
| j1850_schematic | SAE J1850 (VPW, PWM): J1850 bus transceiver | [light](06_schematics/j1850_schematic.light.svg), [dark](06_schematics/j1850_schematic.dark.svg) | [j1850_schematic](https://notcleo.github.io/cleo/gallery/#j1850_schematic) |
| ws2812_schematic | WS2812, SK6812 strip at 5 V: 74AHCT1G125 buffer (OE to GND), 330 Ω series resistor, 5 V supply with ≥ 470 µF | [light](06_schematics/ws2812_schematic.light.svg), [dark](06_schematics/ws2812_schematic.dark.svg) | [ws2812_schematic](https://notcleo.github.io/cleo/gallery/#ws2812_schematic) |
| buf5_schematic | APA102, servo, PPM, DShot, SENT output at 5 V: 74AHCT buffer, 5 V supply | [light](06_schematics/buf5_schematic.light.svg), [dark](06_schematics/buf5_schematic.dark.svg) | [buf5_schematic](https://notcleo.github.io/cleo/gallery/#buf5_schematic) |
| onewire_schematic | 1-Wire, DHT22: 4.7 kΩ pull-up to 3.3 V | [light](06_schematics/onewire_schematic.light.svg), [dark](06_schematics/onewire_schematic.dark.svg) | [onewire_schematic](https://notcleo.github.io/cleo/gallery/#onewire_schematic) |
| cec_schematic | HDMI-CEC: 27 kΩ pull-up to 3.3 V, series protection, HDMI connector | [light](06_schematics/cec_schematic.light.svg), [dark](06_schematics/cec_schematic.dark.svg) | [cec_schematic](https://notcleo.github.io/cleo/gallery/#cec_schematic) |
| ps2_schematic | PS/2: One BSS138 level shifter per line (CLK, DATA): gate to 3.3 V, 10 kΩ to 3.3 V on the pad side, 10 kΩ to 5 V on the device side if the device has none | [light](06_schematics/ps2_schematic.light.svg), [dark](06_schematics/ps2_schematic.dark.svg) | [ps2_schematic](https://notcleo.github.io/cleo/gallery/#ps2_schematic) |
| od_one_schematic | TM1637 display, SWIM: Pull-up to 3.3 V on the data wire (DIO, SWIM) | [light](06_schematics/od_one_schematic.light.svg), [dark](06_schematics/od_one_schematic.dark.svg) | [od_one_schematic](https://notcleo.github.io/cleo/gallery/#od_one_schematic) |
| swd_schematic | SWD: Pull-up on SWDIO | [light](06_schematics/swd_schematic.light.svg), [dark](06_schematics/swd_schematic.dark.svg) | [swd_schematic](https://notcleo.github.io/cleo/gallery/#swd_schematic) |
| mdio_schematic | MDIO: 1.5 kΩ pull-up on MDIO | [light](06_schematics/mdio_schematic.light.svg), [dark](06_schematics/mdio_schematic.dark.svg) | [mdio_schematic](https://notcleo.github.io/cleo/gallery/#mdio_schematic) |
| mii_schematic | MII transmit, 10 Mbit/s: MII PHY chip, pull-down on TX_EN | [light](06_schematics/mii_schematic.light.svg), [dark](06_schematics/mii_schematic.dark.svg) | [mii_schematic](https://notcleo.github.io/cleo/gallery/#mii_schematic) |
| lpc_schematic | LPC bus, SEGA Maple: 15 kΩ pull-ups on LAD[3:0]; Maple: on both lines | [light](06_schematics/lpc_schematic.light.svg), [dark](06_schematics/lpc_schematic.dark.svg) | [lpc_schematic](https://notcleo.github.io/cleo/gallery/#lpc_schematic) |
| ir_schematic | Infrared remote control: Transmit: IR LED with a transistor driver; receive: 3.3 V demodulating receiver module (36 to 40 kHz) | [light](06_schematics/ir_schematic.light.svg), [dark](06_schematics/ir_schematic.dark.svg) | [ir_schematic](https://notcleo.github.io/cleo/gallery/#ir_schematic) |
| div5_schematic | HC-SR04, HX711, SENT, Wiegand input from 5 V parts: Divider or level shifter on every 5 V input | [light](06_schematics/div5_schematic.light.svg), [dark](06_schematics/div5_schematic.dark.svg) | [div5_schematic](https://notcleo.github.io/cleo/gallery/#div5_schematic) |
| wiegand_schematic | Wiegand output to a 5 V panel: Open-collector buffer on D0 and D1 | [light](06_schematics/wiegand_schematic.light.svg), [dark](06_schematics/wiegand_schematic.dark.svg) | [wiegand_schematic](https://notcleo.github.io/cleo/gallery/#wiegand_schematic) |
| dali_schematic | DALI: Opto-isolated DALI interface, bus power supply (16 V: never on a pad) | [light](06_schematics/dali_schematic.light.svg), [dark](06_schematics/dali_schematic.dark.svg) | [dali_schematic](https://notcleo.github.io/cleo/gallery/#dali_schematic) |
| psi5_schematic | PSI5: Sensor side: current-loop transmitter and sync-pulse comparator; ECU side: current comparator | [light](06_schematics/psi5_schematic.light.svg), [dark](06_schematics/psi5_schematic.dark.svg) | [psi5_schematic](https://notcleo.github.io/cleo/gallery/#psi5_schematic) |
| i2s_schematic | I2S: 3.3 V I2S DAC or ADC module | [light](06_schematics/i2s_schematic.light.svg), [dark](06_schematics/i2s_schematic.dark.svg) | [i2s_schematic](https://notcleo.github.io/cleo/gallery/#i2s_schematic) |
| spdif_schematic | S/PDIF, SMPTE LTC, Differential Manchester: Line driver and line receiver (coax, optical or transformer; LTC: level shifter and comparator) | [light](06_schematics/spdif_schematic.light.svg), [dark](06_schematics/spdif_schematic.dark.svg) | [spdif_schematic](https://notcleo.github.io/cleo/gallery/#spdif_schematic) |
| rs422_schematic | SSI and BiSS-C encoders, IRIG-B: RS-422 driver and receiver | [light](06_schematics/rs422_schematic.light.svg), [dark](06_schematics/rs422_schematic.dark.svg) | [rs422_schematic](https://notcleo.github.io/cleo/gallery/#rs422_schematic) |
| spw_schematic | SpaceWire: LVDS drivers and receivers | [light](06_schematics/spw_schematic.light.svg), [dark](06_schematics/spw_schematic.dark.svg) | [spw_schematic](https://notcleo.github.io/cleo/gallery/#spw_schematic) |
| rfid_schematic | EM4100 RFID, Qi backchannel: Sender: load-modulation switch and coil; receiver: coil, envelope detector and comparator | [light](06_schematics/rfid_schematic.light.svg), [dark](06_schematics/rfid_schematic.dark.svg) | [rfid_schematic](https://notcleo.github.io/cleo/gallery/#rfid_schematic) |
| usb_dev_schematic | USB low speed, device: Per line 47 Ω in series and 270 pF to GND, 1.5 kΩ from `uio[6]` to D−, micro-USB connector; for a compliant device a low-speed transceiver (TUSB1106, USB1T11A) and a changed program | [light](06_schematics/usb_dev_schematic.light.svg), [dark](06_schematics/usb_dev_schematic.dark.svg) | [usb_dev_schematic](https://notcleo.github.io/cleo/gallery/#usb_dev_schematic) |
| usb_host_schematic | USB low speed, host: 2 pull-downs 15 kΩ, 5 V on VBUS, USB connector | [light](06_schematics/usb_host_schematic.light.svg), [dark](06_schematics/usb_host_schematic.dark.svg) | [usb_host_schematic](https://notcleo.github.io/cleo/gallery/#usb_host_schematic) |
| eth_schematic | 10BASE-T Ethernet: Pmod with 1 kΩ pull-downs, a Schmitt buffer per leg, line driver, comparator with hysteresis, RJ45 with magnetics; designed, not built | [light](06_schematics/eth_schematic.light.svg), [dark](06_schematics/eth_schematic.dark.svg) | [eth_schematic](https://notcleo.github.io/cleo/gallery/#eth_schematic) |
| [spice/i2c_rise](../docs/18_wiring.md#spice-i2c_rise) | I2C pull-ups: rise time against bus capacitance | [light](06_schematics/spice/i2c_rise.light.svg), [dark](06_schematics/spice/i2c_rise.dark.svg) | [i2c_rise](https://notcleo.github.io/cleo/gallery/#i2c_rise) |
| [spice/spi_cs](../docs/18_wiring.md#spice-spi_cs) | SPI chip select pull-up | [light](06_schematics/spice/spi_cs.light.svg), [dark](06_schematics/spice/spi_cs.dark.svg) | [spice_spi_cs](https://notcleo.github.io/cleo/gallery/#spice_spi_cs) |
| [spice/qspi](../docs/18_wiring.md#spice-qspi) | Quad SPI flash: pull-ups on IO2 and IO3 | [light](06_schematics/spice/qspi.light.svg), [dark](06_schematics/spice/qspi.dark.svg) | [spice_qspi](https://notcleo.github.io/cleo/gallery/#spice_qspi) |
| [spice/sd](../docs/18_wiring.md#spice-sd) | SD card: pull-up on MISO | [light](06_schematics/spice/sd.light.svg), [dark](06_schematics/spice/sd.dark.svg) | [spice_sd](https://notcleo.github.io/cleo/gallery/#spice_sd) |
| [spice/hd](../docs/18_wiring.md#spice-hd) | Single-wire UART and UPDI: pull-up | [light](06_schematics/spice/hd.light.svg), [dark](06_schematics/spice/hd.dark.svg) | [spice_hd](https://notcleo.github.io/cleo/gallery/#spice_hd) |
| [spice/iso7816](../docs/18_wiring.md#spice-iso7816) | Smart card I/O: pull-up to 3 V | [light](06_schematics/spice/iso7816.light.svg), [dark](06_schematics/spice/iso7816.dark.svg) | [spice_iso7816](https://notcleo.github.io/cleo/gallery/#spice_iso7816) |
| [spice/can_bench](../docs/18_wiring.md#spice-can_bench) | CAN bench bus: one pull-up | [light](06_schematics/spice/can_bench.light.svg), [dark](06_schematics/spice/can_bench.dark.svg) | [spice_can_bench](https://notcleo.github.io/cleo/gallery/#spice_can_bench) |
| [spice/onewire](../docs/18_wiring.md#spice-onewire) | 1-Wire and DHT22: pull-up | [light](06_schematics/spice/onewire.light.svg), [dark](06_schematics/spice/onewire.dark.svg) | [spice_onewire](https://notcleo.github.io/cleo/gallery/#spice_onewire) |
| [spice/od_one](../docs/18_wiring.md#spice-od_one) | SWIM and TM1637: pull-up | [light](06_schematics/spice/od_one.light.svg), [dark](06_schematics/spice/od_one.dark.svg) | [spice_od_one](https://notcleo.github.io/cleo/gallery/#spice_od_one) |
| [spice/swd](../docs/18_wiring.md#spice-swd) | SWD: pull-up on SWDIO | [light](06_schematics/spice/swd.light.svg), [dark](06_schematics/spice/swd.dark.svg) | [spice_swd](https://notcleo.github.io/cleo/gallery/#spice_swd) |
| [spice/mdio](../docs/18_wiring.md#spice-mdio) | MDIO: pull-up | [light](06_schematics/spice/mdio.light.svg), [dark](06_schematics/spice/mdio.dark.svg) | [spice_mdio](https://notcleo.github.io/cleo/gallery/#spice_mdio) |
| [spice/lpc](../docs/18_wiring.md#spice-lpc) | LPC and Maple: pull-ups | [light](06_schematics/spice/lpc.light.svg), [dark](06_schematics/spice/lpc.dark.svg) | [spice_lpc](https://notcleo.github.io/cleo/gallery/#spice_lpc) |
| [spice/cec](../docs/18_wiring.md#spice-cec) | HDMI-CEC: pull-up and series resistor | [light](06_schematics/spice/cec.light.svg), [dark](06_schematics/spice/cec.dark.svg) | [spice_cec](https://notcleo.github.io/cleo/gallery/#spice_cec) |
| [spice/ps2](../docs/18_wiring.md#spice-ps2) | PS/2: MOSFET level shifter per line | [light](06_schematics/spice/ps2.light.svg), [dark](06_schematics/spice/ps2.dark.svg) | [spice_ps2](https://notcleo.github.io/cleo/gallery/#spice_ps2) |
| [spice/mii](../docs/18_wiring.md#spice-mii) | MII: pull-down on TX_EN | [light](06_schematics/spice/mii.light.svg), [dark](06_schematics/spice/mii.dark.svg) | [spice_mii](https://notcleo.github.io/cleo/gallery/#spice_mii) |
| [spice/rs485](../docs/18_wiring.md#spice-rs485) | RS-485: termination and bias, 100 m of cable | [light](06_schematics/spice/rs485.light.svg), [dark](06_schematics/spice/rs485.dark.svg) | [spice_rs485](https://notcleo.github.io/cleo/gallery/#spice_rs485) |
| [spice/rs422](../docs/18_wiring.md#spice-rs422) | RS-422: termination at the receiver, 50 m of cable | [light](06_schematics/spice/rs422.light.svg), [dark](06_schematics/spice/rs422.dark.svg) | [spice_rs422](https://notcleo.github.io/cleo/gallery/#spice_rs422) |
| [spice/can](../docs/18_wiring.md#spice-can) | CAN with a transceiver: termination and TXD pull-up, 20 m of cable | [light](06_schematics/spice/can.light.svg), [dark](06_schematics/spice/can.dark.svg) | [spice_can](https://notcleo.github.io/cleo/gallery/#spice_can) |
| [spice/spw](../docs/18_wiring.md#spice-spw) | LVDS pair of a SpaceWire link, 10 m of cable | [light](06_schematics/spice/spw.light.svg), [dark](06_schematics/spice/spw.dark.svg) | [spice_spw](https://notcleo.github.io/cleo/gallery/#spice_spw) |
| [spice/rs232](../docs/18_wiring.md#spice-rs232) | RS-232: driver level and slope at the worst load | [light](06_schematics/spice/rs232.light.svg), [dark](06_schematics/spice/rs232.dark.svg) | [spice_rs232](https://notcleo.github.io/cleo/gallery/#spice_rs232) |
| [spice/lin](../docs/18_wiring.md#spice-lin) | LIN: controller pull-up of 1 kΩ | [light](06_schematics/spice/lin.light.svg), [dark](06_schematics/spice/lin.dark.svg) | [spice_lin](https://notcleo.github.io/cleo/gallery/#spice_lin) |
| [spice/j1850](../docs/18_wiring.md#spice-j1850) | SAE J1850 VPW: bus driver and receive divider | [light](06_schematics/spice/j1850.light.svg), [dark](06_schematics/spice/j1850.dark.svg) | [spice_j1850](https://notcleo.github.io/cleo/gallery/#spice_j1850) |
| [spice/midi](../docs/18_wiring.md#spice-midi) | MIDI: current loop at 3.3 V | [light](06_schematics/spice/midi.light.svg), [dark](06_schematics/spice/midi.dark.svg) | [spice_midi](https://notcleo.github.io/cleo/gallery/#spice_midi) |
| [spice/irda](../docs/18_wiring.md#spice-irda) | IrDA transceiver: supply filter for the LED pulses | [light](06_schematics/spice/irda.light.svg), [dark](06_schematics/spice/irda.dark.svg) | [spice_irda](https://notcleo.github.io/cleo/gallery/#spice_irda) |
| [spice/ir](../docs/18_wiring.md#spice-ir) | Infrared: LED driver and receiver module | [light](06_schematics/spice/ir.light.svg), [dark](06_schematics/spice/ir.dark.svg) | [spice_ir](https://notcleo.github.io/cleo/gallery/#spice_ir) |
| [spice/dali](../docs/18_wiring.md#spice-dali) | DALI: isolated transmitter and receiver | [light](06_schematics/spice/dali.light.svg), [dark](06_schematics/spice/dali.dark.svg) | [spice_dali](https://notcleo.github.io/cleo/gallery/#spice_dali) |
| [spice/psi5](../docs/18_wiring.md#spice-psi5) | PSI5: current sender and comparator | [light](06_schematics/spice/psi5.light.svg), [dark](06_schematics/spice/psi5.dark.svg) | [spice_psi5](https://notcleo.github.io/cleo/gallery/#spice_psi5) |
| [spice/rfid](../docs/18_wiring.md#spice-rfid) | EM4100: envelope detector and comparator | [light](06_schematics/spice/rfid.light.svg), [dark](06_schematics/spice/rfid.dark.svg) | [spice_rfid](https://notcleo.github.io/cleo/gallery/#spice_rfid) |
| [spice/ws2812_level](../docs/18_wiring.md#spice-ws2812_level) | WS2812: data level and supply of a 5 V strip | [light](06_schematics/spice/ws2812_level.light.svg), [dark](06_schematics/spice/ws2812_level.dark.svg) | [ws2812_level](https://notcleo.github.io/cleo/gallery/#ws2812_level) |
| [spice/buf5](../docs/18_wiring.md#spice-buf5) | 5 V output with a 74AHCT buffer | [light](06_schematics/spice/buf5.light.svg), [dark](06_schematics/spice/buf5.dark.svg) | [spice_buf5](https://notcleo.github.io/cleo/gallery/#spice_buf5) |
| [spice/div5](../docs/18_wiring.md#spice-div5) | Divider from 5 V to a pad | [light](06_schematics/spice/div5.light.svg), [dark](06_schematics/spice/div5.dark.svg) | [spice_div5](https://notcleo.github.io/cleo/gallery/#spice_div5) |
| [spice/wiegand](../docs/18_wiring.md#spice-wiegand) | Wiegand output: open collector with NPN | [light](06_schematics/spice/wiegand.light.svg), [dark](06_schematics/spice/wiegand.dark.svg) | [spice_wiegand](https://notcleo.github.io/cleo/gallery/#spice_wiegand) |
| [spice/i2s](../docs/18_wiring.md#spice-i2s) | I2S: direct connection at 3.3 V | [light](06_schematics/spice/i2s.light.svg), [dark](06_schematics/spice/i2s.dark.svg) | [spice_i2s](https://notcleo.github.io/cleo/gallery/#spice_i2s) |
| [spice/spdif](../docs/18_wiring.md#spice-spdif) | S/PDIF on coax: level, impedance and receiver | [light](06_schematics/spice/spdif.light.svg), [dark](06_schematics/spice/spdif.dark.svg) | [spice_spdif](https://notcleo.github.io/cleo/gallery/#spice_spdif) |
| [spice/usb_dev](../docs/18_wiring.md#spice-usb_dev) | USB low-speed device: pull-up, series resistors and edge capacitors | [light](06_schematics/spice/usb_dev.light.svg), [dark](06_schematics/spice/usb_dev.dark.svg) | [spice_usb_dev](https://notcleo.github.io/cleo/gallery/#spice_usb_dev) |
| [spice/usb_host](../docs/18_wiring.md#spice-usb_host) | USB low-speed host: pull-downs | [light](06_schematics/spice/usb_host.light.svg), [dark](06_schematics/spice/usb_host.dark.svg) | [spice_usb_host](https://notcleo.github.io/cleo/gallery/#spice_usb_host) |
| [spice/eth_tx](../docs/18_wiring.md#spice-eth_tx) | 10BASE-T transmit: level at the RJ45 | [light](06_schematics/spice/eth_tx.light.svg), [dark](06_schematics/spice/eth_tx.dark.svg) | [eth_tx_level](https://notcleo.github.io/cleo/gallery/#eth_tx_level) |
| [spice/eth_tx_corners](../docs/18_wiring.md#spice-eth_tx_corners) | 10BASE-T transmit: six gates per leg and a 1 % supply | [light](06_schematics/spice/eth_tx_corners.light.svg), [dark](06_schematics/spice/eth_tx_corners.dark.svg) | [spice_eth_tx_corners](https://notcleo.github.io/cleo/gallery/#spice_eth_tx_corners) |
| [spice/eth_pulldown](../docs/18_wiring.md#spice-eth_pulldown) | 10BASE-T transmit: pull-down and Schmitt buffer at the driver inputs | [light](06_schematics/spice/eth_pulldown.light.svg), [dark](06_schematics/spice/eth_pulldown.dark.svg) | [spice_eth_pulldown](https://notcleo.github.io/cleo/gallery/#spice_eth_pulldown) |
| [spice/eth_rx](../docs/18_wiring.md#spice-eth_rx) | 10BASE-T receive: comparator window | [light](06_schematics/spice/eth_rx.light.svg), [dark](06_schematics/spice/eth_rx.dark.svg) | [spice_eth_rx](https://notcleo.github.io/cleo/gallery/#spice_eth_rx) |

## 07_wiring

The same circuits on the demo board and a breadboard. The board follows its [published layout](https://github.com/TinyTapeout/tt-demo-pcb); the drawings are our own. Nothing here has been built.

| Diagram | What it shows | Files | Website |
|---|---|---|---|
| use_sensor_wiring | Sensor-driver bench: Cleo as the I2C sensor on `uio[6]` and `uio[5]` | [light](07_wiring/use_sensor_wiring.light.svg), [dark](07_wiring/use_sensor_wiring.dark.svg) | [use_sensor_wiring](https://notcleo.github.io/cleo/gallery/#use_sensor_wiring) |
| use_reload_wiring | Controller in a system: UART, SPI and I2C devices on `uo_out[0]`, `ui_in[7]`, `uio[3]`, `uio[0]`, `uio[1]`, `uio[2]`, `uio[6]` and `uio[5]` | [light](07_wiring/use_reload_wiring.light.svg), [dark](07_wiring/use_reload_wiring.dark.svg) | [use_reload_wiring](https://notcleo.github.io/cleo/gallery/#use_reload_wiring) |
| i2c_wiring | I2C, SMBus on `uio[6]` and `uio[5]` | [light](07_wiring/i2c_wiring.light.svg), [dark](07_wiring/i2c_wiring.dark.svg) | [i2c_wiring](https://notcleo.github.io/cleo/gallery/#i2c_wiring) |
| spi_cs_wiring | SPI with four chip selects (`NCS=4`) on `uio[3]`, `uio[1]`, `uio[2]`, `uio[0]`, `uio[4]`, `uio[5]` and `uio[6]` | [light](07_wiring/spi_cs_wiring.light.svg), [dark](07_wiring/spi_cs_wiring.dark.svg) | [spi_cs_wiring](https://notcleo.github.io/cleo/gallery/#spi_cs_wiring) |
| qspi_wiring | Quad SPI flash on `uio[3]`, `uio[0]`, `uio[1]`, `uio[2]`, `uio[4]` and `uio[5]` | [light](07_wiring/qspi_wiring.light.svg), [dark](07_wiring/qspi_wiring.dark.svg) | [qspi_wiring](https://notcleo.github.io/cleo/gallery/#qspi_wiring) |
| sd_wiring | SD card (SPI mode) on `uio[3]`, `uio[0]`, `uio[1]` and `uio[2]` | [light](07_wiring/sd_wiring.light.svg), [dark](07_wiring/sd_wiring.dark.svg) | [sd_wiring](https://notcleo.github.io/cleo/gallery/#sd_wiring) |
| rs485_wiring | RS-485, Modbus RTU, DMX512, PROFIBUS on `uo_out[0]`, `uo_out[1]` and `ui_in[7]` | [light](07_wiring/rs485_wiring.light.svg), [dark](07_wiring/rs485_wiring.dark.svg) | [rs485_wiring](https://notcleo.github.io/cleo/gallery/#rs485_wiring) |
| rs232_wiring | RS-232 on `uo_out[0]` and `ui_in[7]` | [light](07_wiring/rs232_wiring.light.svg), [dark](07_wiring/rs232_wiring.dark.svg) | [rs232_wiring](https://notcleo.github.io/cleo/gallery/#rs232_wiring) |
| lin_wiring | LIN on `uo_out[0]` and `ui_in[7]` | [light](07_wiring/lin_wiring.light.svg), [dark](07_wiring/lin_wiring.dark.svg) | [lin_wiring](https://notcleo.github.io/cleo/gallery/#lin_wiring) |
| midi_wiring | MIDI on `uo_out[0]` and `ui_in[7]` | [light](07_wiring/midi_wiring.light.svg), [dark](07_wiring/midi_wiring.dark.svg) | [midi_wiring](https://notcleo.github.io/cleo/gallery/#midi_wiring) |
| irda_wiring | IrDA SIR on `uo_out[0]` and `ui_in[7]` | [light](07_wiring/irda_wiring.light.svg), [dark](07_wiring/irda_wiring.dark.svg) | [irda_wiring](https://notcleo.github.io/cleo/gallery/#irda_wiring) |
| hd_wiring | Single-wire UART, UPDI, SDI-12 on `uio[4]` | [light](07_wiring/hd_wiring.light.svg), [dark](07_wiring/hd_wiring.dark.svg) | [hd_wiring](https://notcleo.github.io/cleo/gallery/#hd_wiring) |
| iso7816_wiring | ISO 7816 smart card on `uio[4]` | [light](07_wiring/iso7816_wiring.light.svg), [dark](07_wiring/iso7816_wiring.dark.svg) | [iso7816_wiring](https://notcleo.github.io/cleo/gallery/#iso7816_wiring) |
| can_wiring | CAN with a transceiver (`XCVR=1`) on `uio[4]` and `ui_in[6]` | [light](07_wiring/can_wiring.light.svg), [dark](07_wiring/can_wiring.dark.svg) | [can_wiring](https://notcleo.github.io/cleo/gallery/#can_wiring) |
| can_bench_wiring | CAN bench bus, no transceiver on `uio[4]` | [light](07_wiring/can_bench_wiring.light.svg), [dark](07_wiring/can_bench_wiring.dark.svg) | [can_bench_wiring](https://notcleo.github.io/cleo/gallery/#can_bench_wiring) |
| j1850_wiring | SAE J1850 (VPW, PWM) on `uo_out[6]` and `ui_in[6]` | [light](07_wiring/j1850_wiring.light.svg), [dark](07_wiring/j1850_wiring.dark.svg) | [j1850_wiring](https://notcleo.github.io/cleo/gallery/#j1850_wiring) |
| ws2812_wiring | WS2812, SK6812 strip at 5 V on `uo_out[2]` | [light](07_wiring/ws2812_wiring.light.svg), [dark](07_wiring/ws2812_wiring.dark.svg) | [ws2812_wiring](https://notcleo.github.io/cleo/gallery/#ws2812_wiring) |
| buf5_wiring | APA102, servo, PPM, DShot, SENT output at 5 V on `uo_out[6]` and `uo_out[7]` | [light](07_wiring/buf5_wiring.light.svg), [dark](07_wiring/buf5_wiring.dark.svg) | [buf5_wiring](https://notcleo.github.io/cleo/gallery/#buf5_wiring) |
| onewire_wiring | 1-Wire, DHT22 on `uio[4]` | [light](07_wiring/onewire_wiring.light.svg), [dark](07_wiring/onewire_wiring.dark.svg) | [onewire_wiring](https://notcleo.github.io/cleo/gallery/#onewire_wiring) |
| cec_wiring | HDMI-CEC on `uio[4]` | [light](07_wiring/cec_wiring.light.svg), [dark](07_wiring/cec_wiring.dark.svg) | [cec_wiring](https://notcleo.github.io/cleo/gallery/#cec_wiring) |
| ps2_wiring | PS/2 on `uio[6]` and `uio[5]` | [light](07_wiring/ps2_wiring.light.svg), [dark](07_wiring/ps2_wiring.dark.svg) | [ps2_wiring](https://notcleo.github.io/cleo/gallery/#ps2_wiring) |
| od_one_wiring | TM1637 display, SWIM on `uo_out[6]` and `uio[4]` | [light](07_wiring/od_one_wiring.light.svg), [dark](07_wiring/od_one_wiring.dark.svg) | [od_one_wiring](https://notcleo.github.io/cleo/gallery/#od_one_wiring) |
| swd_wiring | SWD on `uio[3]` and `uio[1]` | [light](07_wiring/swd_wiring.light.svg), [dark](07_wiring/swd_wiring.dark.svg) | [swd_wiring](https://notcleo.github.io/cleo/gallery/#swd_wiring) |
| mdio_wiring | MDIO on `uio[4]` and `uio[5]` | [light](07_wiring/mdio_wiring.light.svg), [dark](07_wiring/mdio_wiring.dark.svg) | [mdio_wiring](https://notcleo.github.io/cleo/gallery/#mdio_wiring) |
| mii_wiring | MII transmit, 10 Mbit/s on `uio[0]`, `uio[1]`, `uio[2]`, `uio[3]`, `uio[6]` and `uio[7]` | [light](07_wiring/mii_wiring.light.svg), [dark](07_wiring/mii_wiring.dark.svg) | [mii_wiring](https://notcleo.github.io/cleo/gallery/#mii_wiring) |
| lpc_wiring | LPC bus, SEGA Maple on `uio[0]`, `uio[1]`, `uio[2]`, `uio[3]`, `uio[4]` and `uio[5]` | [light](07_wiring/lpc_wiring.light.svg), [dark](07_wiring/lpc_wiring.dark.svg) | [lpc_wiring](https://notcleo.github.io/cleo/gallery/#lpc_wiring) |
| ir_wiring | Infrared remote control on `uo_out[6]` and `ui_in[6]` | [light](07_wiring/ir_wiring.light.svg), [dark](07_wiring/ir_wiring.dark.svg) | [ir_wiring](https://notcleo.github.io/cleo/gallery/#ir_wiring) |
| div5_wiring | HC-SR04, HX711, SENT, Wiegand input from 5 V parts on `uo_out[6]` and `ui_in[6]` | [light](07_wiring/div5_wiring.light.svg), [dark](07_wiring/div5_wiring.dark.svg) | [div5_wiring](https://notcleo.github.io/cleo/gallery/#div5_wiring) |
| wiegand_wiring | Wiegand output to a 5 V panel on `uo_out[6]` and `uo_out[7]` | [light](07_wiring/wiegand_wiring.light.svg), [dark](07_wiring/wiegand_wiring.dark.svg) | [wiegand_wiring](https://notcleo.github.io/cleo/gallery/#wiegand_wiring) |
| dali_wiring | DALI on `uo_out[6]` and `ui_in[6]` | [light](07_wiring/dali_wiring.light.svg), [dark](07_wiring/dali_wiring.dark.svg) | [dali_wiring](https://notcleo.github.io/cleo/gallery/#dali_wiring) |
| psi5_wiring | PSI5 on `uo_out[6]` and `ui_in[6]` | [light](07_wiring/psi5_wiring.light.svg), [dark](07_wiring/psi5_wiring.dark.svg) | [psi5_wiring](https://notcleo.github.io/cleo/gallery/#psi5_wiring) |
| i2s_wiring | I2S on `uo_out[6]`, `uo_out[7]`, `uo_out[3]` and `ui_in[6]` | [light](07_wiring/i2s_wiring.light.svg), [dark](07_wiring/i2s_wiring.dark.svg) | [i2s_wiring](https://notcleo.github.io/cleo/gallery/#i2s_wiring) |
| spdif_wiring | S/PDIF, SMPTE LTC, Differential Manchester on `uo_out[6]` and `ui_in[6]` | [light](07_wiring/spdif_wiring.light.svg), [dark](07_wiring/spdif_wiring.dark.svg) | [spdif_wiring](https://notcleo.github.io/cleo/gallery/#spdif_wiring) |
| rs422_wiring | SSI and BiSS-C encoders, IRIG-B on `uo_out[6]` and `ui_in[6]` | [light](07_wiring/rs422_wiring.light.svg), [dark](07_wiring/rs422_wiring.dark.svg) | [rs422_wiring](https://notcleo.github.io/cleo/gallery/#rs422_wiring) |
| spw_wiring | SpaceWire on `uo_out[6]`, `uo_out[7]`, `ui_in[6]` and `ui_in[5]` | [light](07_wiring/spw_wiring.light.svg), [dark](07_wiring/spw_wiring.dark.svg) | [spw_wiring](https://notcleo.github.io/cleo/gallery/#spw_wiring) |
| rfid_wiring | EM4100 RFID, Qi backchannel on `uo_out[6]` and `ui_in[5]` | [light](07_wiring/rfid_wiring.light.svg), [dark](07_wiring/rfid_wiring.dark.svg) | [rfid_wiring](https://notcleo.github.io/cleo/gallery/#rfid_wiring) |
| usb_dev_wiring | USB low speed, device on `uio[4]`, `uio[5]` and `uio[6]` | [light](07_wiring/usb_dev_wiring.light.svg), [dark](07_wiring/usb_dev_wiring.dark.svg) | [usb_dev_wiring](https://notcleo.github.io/cleo/gallery/#usb_dev_wiring) |
| usb_host_wiring | USB low speed, host on `uio[4]` and `uio[5]` | [light](07_wiring/usb_host_wiring.light.svg), [dark](07_wiring/usb_host_wiring.dark.svg) | [usb_host_wiring](https://notcleo.github.io/cleo/gallery/#usb_host_wiring) |
| eth_wiring | 10BASE-T Ethernet on `uio[0]`, `uio[1]` and `uio[2]` | [light](07_wiring/eth_wiring.light.svg), [dark](07_wiring/eth_wiring.dark.svg) | [eth_wiring](https://notcleo.github.io/cleo/gallery/#eth_wiring) |

## 08_isa

The instruction formats, drawn by [scripts/isa_card.py](../scripts/isa_card.py) from the ISA source.

| Diagram | What it shows | Files | Website |
|---|---|---|---|
| formats | The 6 instruction formats, field by field | [light](08_isa/formats.light.svg), [dark](08_isa/formats.dark.svg) | [isa_formats](https://notcleo.github.io/cleo/gallery/#isa_formats) |

## 09_layout

The placed chip and the pin headers of the demo board. [scripts/layout_map.py](../scripts/layout_map.py) draws the map.

| Diagram | What it shows | Files | Website |
|---|---|---|---|
| [layout_flow](#from-verilog-to-the-layout) | The steps from Verilog to the layout, and the two files that Cleo changed | [light](09_layout/layout_flow.light.svg), [dark](09_layout/layout_flow.dark.svg) | [layout_flow](https://notcleo.github.io/cleo/gallery/#layout_flow) |
| layout_map | The area of each block on the picture of the placed chip | [one picture](09_layout/layout_map.png) | [layout_map](https://notcleo.github.io/cleo/gallery/#layout_map) |
| pmod_pins | Which bit is on which pin of the INPUT, BIDIR and OUTPUT headers | [light](09_layout/pmod_pins.light.svg), [dark](09_layout/pmod_pins.dark.svg) | [pmod_pins](https://notcleo.github.io/cleo/gallery/#pmod_pins) |

## Program index

Which diagram shows which protocol, for every row of [07_protocols.md](../docs/07_protocols.md). "od" means open drain.

| # | Protocol | Program | Role | Pads | External parts | Diagram |
|---|---|---|---|---|---|---|
| 1 | UART (8N1, parity, 9-bit) | uart_tx.s | peer (TX) | TXD uo_out[0] | none | [uart](03_protocols/uart.light.svg) |
| 2 | UART (8N1, parity, 9-bit) | uart_rx.s | peer (RX) | RXD ui_in[7] | none | [uart](03_protocols/uart.light.svg) |
| 3 | UART with autobaud (0x55 sync) | autobaud.s | peer (RX) | RXD ui_in[7] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 4 | UART, both directions | uart_mon.s | monitor | ui_in[7], ui_in[6] (inputs) | none | [monitor](03_protocols/monitor.light.svg) |
| 5 | Framed UART TX: RS-485, LIN controller, DMX512, Modbus RTU presets | uart_frm.s | controller (TX) | TXD uo_out[0], DE uo_out[1] | RS-485 transceiver (DE) | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 6 | UART RX with gap timing (idle timeout, Modbus RTU framing) | uart_gap.s | peer (RX) | RXD ui_in[7] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 7 | UART RX with break by length (DMX512 RX, LIN) | uart_brk.s | peer (RX) | RXD ui_in[7] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 8 | 9-bit multidrop RX, own-address match | uart_md.s | target | RXD ui_in[7] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 9 | UART RX, 3-sample majority + noise flag | uart_maj.s | peer (RX) | RXD ui_in[7] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 10 | Half-duplex single-wire UART, collision detect (SDI-12, UPDI presets) | uart_hd.s | peer (TX + RX) | uio[4] (PIN2: uio[7]) | pull-up with OD=1 | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 11 | IrDA SIR | irda_tx.s | peer (TX) | uo_out[0] | SIR transceiver | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 12 | IrDA SIR | irda_rx.s | peer (RX) | ui_in[7] | SIR transceiver | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 13 | LIN responder (controller: uart_frm preset + host) | lin_resp.s | target | TXD uo_out[0], RXD ui_in[7] | LIN transceiver, 12 V bus supply | [memory_data](03_protocols/memory_data.light.svg) |
| 14 | ISO 7816-3 T=0 character layer | iso7816.s | controller (terminal) or target (card) | I/O uio[4] od | pull-up | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 15 | DMX512 (preset: uart_frm DMX + uart_brk) | preset of uart_frm.s + uart_brk.s | controller (TX) and target (RX) | TXD uo_out[0], DE uo_out[1]; RXD ui_in[7] | RS-485 transceiver (DE) | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 16 | Modbus RTU (preset: uart_frm + uart_gap MODBUS=1) | preset of uart_frm.s + uart_gap.s | controller or target | TXD uo_out[0], DE uo_out[1]; RXD ui_in[7] | RS-485 transceiver (DE) | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 17 | LIN controller (preset: uart_frm + host) | preset of uart_frm.s | controller | TXD uo_out[0], DE uo_out[1] | LIN transceiver, 12 V bus supply | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 18 | SDI-12 (preset: uart_hd) | preset of uart_hd.s | controller (data recorder) or target (sensor) | uio[4] (PIN2: uio[7]) | pull-up with OD=1 | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 19 | MIDI (uart_tx / uart_rx at 31250 baud) | uses uart_tx.s + uart_rx.s | peer (TX / RX) | TXD uo_out[0]; RXD ui_in[7] | current-loop driver (OUT), opto-isolator (IN) | [uart](03_protocols/uart.light.svg) |
| 20 | Profibus-DP UART layer (uart_frm + uart_gap) | preset of uart_frm.s + uart_gap.s | controller or target | TXD uo_out[0], DE uo_out[1]; RXD ui_in[7] | RS-485 transceiver (DE) | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 21 | UPDI programmer and target emulator (uart_hd preset) | preset of uart_hd.s | controller (programmer) / target | uio[4] (PIN2: uio[7]) | pull-up with OD=1 | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 22 | Futaba S.BUS (uart_tx + uart_gap) | uses uart_tx.s + uart_gap.s | peer (TX / RX) | TXD uo_out[0]; RXD ui_in[7] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 23 | SPI (modes 0-3, 1-16 bit, n chip selects) | spi_ctrl.s | controller | SCK uio[3], CS uio[0], MOSI uio[1], MISO uio[2] | none | [spi_ctrl](03_protocols/spi_ctrl.light.svg) |
| 24 | SPI register device | spi_tgt.s | target | SCK uio[3], CS uio[0], MOSI uio[1], MISO uio[2] | none | [spi_tgt](03_protocols/spi_tgt.light.svg) |
| 25 | SPI, both data lines | spi_mon.s | monitor | SCK, CS, MOSI, MISO (inputs) | none | [monitor](03_protocols/monitor.light.svg) |
| 26 | SPI 3-wire (half duplex); dual read with spi_dsmp | spi_hd.s | controller | SCK uio[3], CS uio[0], IO0 uio[1], IO1 uio[2] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 27 | SPI dual read, second data line (with spi_hd DUAL=1) | spi_dsmp.s | controller (helper engine) | SCK, CS, IO0 (inputs) | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 28 | SPI 3-wire target; National Microwire device (NSM=1) | spi_3wt.s | target | SCK uio[3], CS uio[0], SDIO uio[1] | none | [memory_data](03_protocols/memory_data.light.svg) |
| 29 | Microwire: 93C46 EEPROM and National frame | spi_mw.s | controller | SK uio[3], CS uio[0], DI uio[1], DO uio[2] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 30 | Microwire 93C46 EEPROM emulation | spi_mwt.s | target | SK uio[3], CS uio[0], DI uio[1], DO uio[2] | none | [memory_data](03_protocols/memory_data.light.svg) |
| 31 | TI SSI | spi_ssi.s | controller | SCK uio[3], FS uio[0], TXD uio[1], RXD uio[2] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 32 | TI SSI | spi_ssit.s | target (or receive-only) | SCK uio[3], FS uio[0], RXD uio[1], TXD uio[2] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 33 | SPI daisy-chain device | spi_chain.s | target | SCK uio[3], CS uio[0], DIN uio[1], DOUT uio[2] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 34 | SPI 24 / 32-bit word | spi_wtgt.s | target | SCK uio[3], CS uio[0], MOSI uio[1], MISO uio[2] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 35 | SPI serial flash personality | spi_flash.s | target | SCK uio[3], CS uio[0], IO0 uio[1], IO1 uio[2] | none | [memory_data](03_protocols/memory_data.light.svg) |
| 36 | Quad SPI flash read 6Bh (qspi_smp + spi_hd DUAL=1) | qspi_smp.s | controller | SCK uio[3], CS uio[0], IO0..3 uio[1], uio[2], uio[4], uio[5] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 37 | SD card in SPI mode | sd_spi.s | controller | SCK uio[3], CS uio[0], MOSI uio[1], MISO uio[2] | pull-up on MISO | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 38 | MAX7219 LED driver chain (spi_ctrl unchanged) | uses spi_ctrl.s | controller | SCK uio[3], CS uio[0], MOSI uio[1], MISO uio[2] | none | [spi_ctrl](03_protocols/spi_ctrl.light.svg) |
| 39 | I2C (START / Sr / STOP, stretching with timeout) | i2c_ctrl.s | controller | SCL uio[6] od, SDA uio[5] od | 2 pull-ups to 3.3 V: 4.7 kΩ, 1 kΩ at 1 MHz | [i2c_ctrl](03_protocols/i2c_ctrl.light.svg) |
| 40 | I2C (7-bit; GC, 10-bit, PEC options) | i2c_tgt.s | target | SCL uio[6] od, SDA uio[5] od | 2 pull-ups to 3.3 V: 4.7 kΩ, 1 kΩ at 1 MHz | [i2c_tgt](03_protocols/i2c_tgt.light.svg) |
| 41 | I2C | i2c_mon.s | monitor | SCL uio[6], SDA uio[5] (inputs) | none | [monitor](03_protocols/monitor.light.svg) |
| 42 | Multi-controller I2C (with bus watcher i2c_busw) | i2c_mc.s | controller | SCL uio[6] od, SDA uio[5] od | 2 pull-ups to 3.3 V: 4.7 kΩ, 1 kΩ at 1 MHz | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 43 | I2C bus watcher (busy / arbitration flags for i2c_mc) | i2c_busw.s | monitor (helper engine) | SCL, SDA (inputs) | none | [monitor](03_protocols/monitor.light.svg) |
| 44 | SMBus with Packet Error Checking | i2c_pec.s | controller | SCL uio[6] od, SDA uio[5] od | 2 pull-ups to 3.3 V: 4.7 kΩ, 1 kΩ at 1 MHz | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 45 | 24C01 / 24C02 EEPROM personality | i2c_eeprom.s | target | SCL uio[6] od, SDA uio[5] od | 2 pull-ups to 3.3 V: 4.7 kΩ, 1 kΩ at 1 MHz | [memory_data](03_protocols/memory_data.light.svg) |
| 46 | Register-map sensor personality | i2c_regs.s | target | SCL uio[6] od, SDA uio[5] od | 2 pull-ups to 3.3 V: 4.7 kΩ, 1 kΩ at 1 MHz | [memory_data](03_protocols/memory_data.light.svg) |
| 47 | UART RX to SPI controller TX | bridge_uart_spi.s | bridge | RXD ui_in[7], SCK uio[3], CS uio[0], MOSI uio[1] | none | [bridge_uart_spi](03_protocols/bridge_uart_spi.light.svg) |
| 48 | I2C target write to UART TX | bridge_i2c_uart.s | bridge | SCL uio[6] od, SDA uio[5] od, TXD uo_out[0] | 2 pull-ups to 3.3 V: 4.7 kΩ, 1 kΩ at 1 MHz | [bridge_i2c_uart](03_protocols/bridge_i2c_uart.light.svg) |
| 49 | USB 2.0 low speed (HID keyboard demo) | usb_ls.s | target (device) | D+ uio[4], D− uio[5], pull-up uio[6] | per line 47 Ω and 270 pF to GND, 1.5 kΩ from uio[6] to D−, connector | [usb_ls](03_protocols/usb_ls.light.svg) |
| 50 | USB low speed, one directly attached device | usb_hc.s | controller (host) | D+ uio[4], D− uio[5] | 15 kΩ pull-downs, 5 V on VBUS | [usb_ls](03_protocols/usb_ls.light.svg) |
| 51 | USB low speed sniffer (no pad driven) | usb_sniff.s | monitor | D+, D− (inputs) | none | [monitor](03_protocols/monitor.light.svg) |
| 52 | 10BASE-T TX (Manchester from the hardware feeder) | eth_tx.s | peer (TX) | TXP uio[0], TXN uio[1] | Schmitt buffer per leg, line driver, RJ45 with magnetics, 1 kΩ pull-downs | [eth_tx](03_protocols/eth_tx.light.svg) |
| 53 | 10BASE-T RX (hardware block, not a program) | none: RTL block jspe_eth_rx.v | peer (RX) | RXD uio[2] | RJ45 with magnetics, comparator with hysteresis | [eth_rx](03_protocols/eth_rx.light.svg) |
| 54 | 10BASE-T link pulses NLP / FLP | lp_tx.s | peer (TX) | TXP uio[0], TXN uio[1] | as eth_tx | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 55 | 10BASE-T link integrity, FLP decode | lp_rx.s | peer (RX) | RXD uio[2], LED uio[3] | as the RX path of eth_rx | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 56 | MII 10 Mb/s TX to a PHY chip | mii_tx.s | controller (MAC) | TX_CLK uio[7] in, TXD0..3 uio[0..3], TX_EN uio[6] | PHY chip, pull-down on TX_EN | [memory_data](03_protocols/memory_data.light.svg) |
| 57 | CRC-32 (IEEE 802.3 FCS) on the shared LFSR | crc32.s | helper (no wire) | none | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 58 | MDIO clause 22 + 45 | mdio_ctrl.s | controller (station) | MDC uio[4], MDIO uio[5] | pull-up on MDIO | [mdio_ctrl](03_protocols/mdio_ctrl.light.svg) |
| 59 | MDIO PHY / MMD emulator | mdio_phy.s | target (PHY) | MDC uio[4] in, MDIO uio[5] | pull-up on MDIO | [memory_data](03_protocols/memory_data.light.svg) |
| 60 | Gratuitous ARP and UDP TX (eth_tx or mii_tx + host) | uses eth_tx.s or mii_tx.s | peer (TX) | as the TX program | as the TX program | [eth_tx](03_protocols/eth_tx.light.svg) |
| 61 | CAN 2.0A (legacy bench demo, superseded by can2b) | can.s | peer (node) | bus uio[4] od | 2.2 kΩ pull-up | [can](03_protocols/can.light.svg) |
| 62 | CAN 2.0A/B (29-bit, overload frames, SJW / triple sampling) | can2b.s | peer (node) | bus uio[4] od; XCVR=1: TXD uio[4], RXD ui_in[6] | 2.2 kΩ pull-up; XCVR=1: CAN transceiver | [can](03_protocols/can.light.svg) |
| 63 | CAN listen-only and CAN FD monitor (can2b LISTEN=1, FD=1) | option of can2b.s | monitor | bus input only, no pad driven | 2.2 kΩ pull-up; XCVR=1: CAN transceiver | [monitor](03_protocols/monitor.light.svg) |
| 64 | JTAG | jtag_ctrl.s | controller (probe) | TCK uio[3], TMS uio[0], TDI uio[1], TDO uio[2] | none | [jtag_ctrl](03_protocols/jtag_ctrl.light.svg) |
| 65 | JTAG TAP emulator | jtag_tap.s | target | TCK, TMS, TDI, TRST in; TDO uio[2] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 66 | SWD | swd_host.s | controller (probe) | SWCLK uio[3], SWDIO uio[1] | pull-up on SWDIO | [swd_host](03_protocols/swd_host.light.svg) |
| 67 | SWD DP emulator, v1 and v2 multidrop | swd_dp.s | target | SWCLK uio[3] in, SWDIO uio[1] | none | [memory_data](03_protocols/memory_data.light.svg) |
| 68 | SWO trace, Manchester | swo_man.s | peer (RX) | SWO ui_in[7] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 69 | SWO trace, NRZ (uart_rx unchanged) | uses uart_rx.s | peer (RX) | RXD ui_in[7] | none | [uart](03_protocols/uart.light.svg) |
| 70 | SWIM (STM8) | swim.s | controller (host) | SWIM uio[4] od | pull-up | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 71 | PS/2 keyboard / mouse side | ps2_dev.s | target (device) | CLK uio[6] od, DATA uio[5] od | BSS138 level shifter and 10 kΩ pull-ups per line | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 72 | PS/2 | ps2_host.s | controller (host) | CLK uio[6] od, DATA uio[5] od | BSS138 level shifter and 10 kΩ pull-ups per line | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 73 | Manchester (802.3 convention or inverted) | manchester.s | peer (TX + RX) | TX uo_out[3], RX ui_in[4] | none | [manchester](03_protocols/manchester.light.svg) |
| 74 | Differential Manchester | dman_tx.s | peer (TX) | uo_out[6] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 75 | Differential Manchester | dman_rx.s | peer (RX) | ui_in[6] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 76 | Pulse meter (high and low time per period) | meter.s | monitor | ui_in[0] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 77 | Frequency counter | freq.s | monitor | ui_in[0] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 78 | NEC IR receiver (from an IR receiver module) | nec.s | peer (RX) | ui_in[0] | IR receiver module | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 79 | WS2812 LED stream | ws2812.s | controller (TX) | DOUT uo_out[2] | 74AHCT1G125, 330 Ω, 5 V supply | [ws2812](03_protocols/ws2812.light.svg) |
| 80 | SK6812 LED stream (ws2812 QUAD=1) | option of ws2812.s | controller (TX) | DOUT uo_out[2] | 74AHCT1G125, 330 Ω, 5 V supply | [ws2812](03_protocols/ws2812.light.svg) |
| 81 | APA102 / SK9822 LED chain | apa102.s | controller (TX) | CKI uo_out[6], DI uo_out[7] | 74AHCT buffer at 5 V | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 82 | DShot150 / 300 / 600 | dshot.s | controller (TX) | uo_out[6] | 74AHCT buffer at 5 V | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 83 | PWM / servo | pwm.s | controller (TX) | uo_out[6] | 74AHCT buffer at 5 V | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 84 | PPM (RC) generate | ppm.s | controller (TX) | uo_out[6] | 74AHCT buffer at 5 V | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 85 | Quadrature encoder decode | quad.s | peer (RX) | A ui_in[5], B ui_in[6] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 86 | Quadrature encoder generate | quad_gen.s | peer (TX) | A uo_out[6], B uo_out[7] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 87 | Step / direction pulses | stepdir.s | controller (TX) | STEP uo_out[6], DIR uo_out[7], ESTOP ui_in[6] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 88 | Infrared TX with carrier | ir_tx.s | peer (TX) | uo_out[6] | IR LED with a transistor driver | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 89 | Infrared RX (demodulated) | ir_rx.s | peer (RX) | ui_in[6] | demodulating receiver module | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 90 | HC-SR04 ultrasonic | hcsr04.s | controller (measuring side) | TRIG uo_out[6], ECHO ui_in[6] | divider on 5 V ECHO | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 91 | HC-SR04 sensor emulator | hcsr04_dev.s | target | TRIG ui_in[5], ECHO uo_out[7] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 92 | 1-Wire (standard and overdrive) | onewire.s | controller | DQ uio[4] od | 4.7 kΩ pull-up | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 93 | 1-Wire scripted device | onewire_dev.s | target | DQ uio[7] od | 4.7 kΩ pull-up | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 94 | DHT22 reader | dht.s | controller | DATA uio[4] od | 4.7 kΩ pull-up | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 95 | DHT22 sensor emulator | dht_dev.s | target | DATA uio[7] od | 4.7 kΩ pull-up | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 96 | HX711 24-bit ADC reader | hx711.s | controller | SCK uo_out[6], DOUT ui_in[6] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 97 | HX711 emulator | hx711_dev.s | target | SCK ui_in[5], DOUT uo_out[7] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 98 | SSI and BiSS-C encoder | ssi.s | controller (controller) | MA uo_out[6], SLO ui_in[6] | RS-422 receiver | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 99 | SSI / BiSS-C encoder emulator | ssi_enc.s | target | MA ui_in[5], SLO uo_out[7] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 100 | SENT (SAE J2716) | sent_rx.s | peer (RX, ECU side) | ui_in[6] | divider on 5 V input | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 101 | SENT (SAE J2716) | sent_tx.s | peer (TX, sensor side) | uo_out[6] | 74AHCT buffer at 5 V | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 102 | PSI5 | psi5_tx.s | peer (TX, sensor side) | out uo_out[6], sync ui_in[6] | current-loop transmitter, pulse comparator | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 103 | PSI5 | psi5_rx.s | peer (RX, ECU side) | ui_in[6] | current comparator | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 104 | Wiegand | wiegand_tx.s | peer (TX) | D0, D1 uo_out[7:6] | open-collector buffer | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 105 | Wiegand | wiegand_rx.s | peer (RX) | D0, D1 ui_in[6:5] | divider on 5 V inputs | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 106 | DALI | dali.s | controller (controller) | TX uo_out[6], RX ui_in[6] | opto-isolated DALI interface, bus supply | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 107 | DALI control gear | dali_gear.s | target | TX uo_out[7], RX ui_in[5] | opto-isolated DALI interface, bus supply | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 108 | HDMI-CEC | cec_init.s | controller (initiator) | CEC uio[4] od | 27 kΩ pull-up, series protection | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 109 | HDMI-CEC | cec_fol.s | target (follower) | CEC uio[7] od | 27 kΩ pull-up, series protection | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 110 | SAE J1850 VPW | j1850_vpw.s | peer (node) | TXD uo_out[6], RXD ui_in[6] | bus transceiver | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 111 | SAE J1850 PWM | j1850_pwm.s | peer (node) | TXD uo_out[6], RXD ui_in[6] | bus transceiver | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 112 | I2S 16-bit stereo, optional receive | i2s.s | controller | BCLK uo_out[6], WS uo_out[7], SD uo_out[3], SDIN ui_in[6] | 3.3 V I2S DAC / ADC module | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 113 | S/PDIF (IEC 60958) | spdif_tx.s | peer (TX) | uo_out[6] | coax or optical driver | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 114 | S/PDIF (IEC 60958) | spdif_rx.s | peer (RX) | ui_in[6] | coax receiver or optical module | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 115 | TM1637 display driver with keyscan | tm1637.s | controller | CLK uo_out[6], DIO uio[4] od | pull-up on DIO | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 116 | IRIG-B DC level shift | irig_tx.s | peer (TX) | out uo_out[6], PPS ui_in[7] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 117 | IRIG-B DC level shift | irig_rx.s | peer (RX) | in ui_in[6], 1PPS uo_out[7] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 118 | SMPTE LTC | ltc_tx.s | peer (TX) | uo_out[6] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 119 | SMPTE LTC | ltc_rx.s | peer (RX) | ui_in[6] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 120 | SpaceWire burst | spw_tx.s | peer (TX) | D uo_out[6], S uo_out[7] | LVDS drivers | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 121 | SpaceWire bit receiver | spw_rx.s | peer (RX) | D ui_in[6], S ui_in[5] | LVDS receivers | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 122 | Fault injection (FAULTS=1 builds of uart_tx, spi_tgt, i2c_tgt, can) | -D FAULTS=1 of the base programs | as the base program | as the base program | as the base program | [fault_injection](03_protocols/fault_injection.light.svg) |
| 123 | TDM audio, 8 slots of 16 bits | tdm.s | controller (TX) | TX: BCLK uo_out[6], FS uo_out[7], SD uo_out[3] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 124 | TDM audio, 8 slots of 16 bits | tdm.s | target (RX) | RX: BCLK ui_in[4], FS ui_in[5], SD ui_in[6] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 125 | Low Pin Count (LPC), I/O cycles | lpc.s | controller (host) | LAD uio[0..3], LCLK uio[4], LFRAME# uio[5] | pull-ups on LAD | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 126 | EM4100 RFID, digital data line | em4100.s | peer (tag, TX) | tag uo_out[6] | none | [memory_data](03_protocols/memory_data.light.svg) |
| 127 | EM4100 RFID, digital data line | em4100.s | peer (reader, RX) | reader ui_in[5] | none | [memory_data](03_protocols/memory_data.light.svg) |
| 128 | Qi power receiver backchannel | qi.s | peer (TX) | TX uo_out[6] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 129 | Qi power receiver backchannel | qi.s | peer (RX) | RX ui_in[5] | none | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |
| 130 | SEGA Maple bus | maple.s | controller (host) | SDCKA uio[6], SDCKB uio[7] | pull-ups | [how_a_protocol_runs](03_protocols/how_a_protocol_runs.light.svg) |

## Steps of the numbered diagrams

Each part has the drawing and its steps as a table. The table opens with a click.

### Cleo in six blocks

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="01_concepts/overview.dark.svg">
  <img alt="Cleo in six blocks" src="01_concepts/overview.light.svg">
</picture>

<details><summary>Steps as a table</summary>

| Step | Where | What happens |
|---|---|---|
| 1 | Host → Host link | the host sends the program, 3 pins in all, one of them for "ready" |
| 2 | Host link → Memory | the loader writes the words while other engines may run |
| 3 | Host link → Engine | start; the engine now works without the host |
| 4 | Memory → Engine | the engine holds one instruction, guard : operation, and has the next one ready |
| 5 | Pin plane → Engine | the event arrives, for example an edge: the guard is true |
| 6 | Engine → Pin plane | the operation runs in that clock; an input edge moves an output 3 to 4 clocks later |
| 7 | Host ↔ Engine | data bytes, in a queue for each engine and direction |
| 8 | Pin plane → 10BASE-T | only for Ethernet: received frames go straight into the memory |

</details>

Sources: src/tt_um_notcleo_jspe.v; docs/02_architecture.md

### One instruction in time: the start bit of a UART

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="01_concepts/instruction_time.dark.svg">
  <img alt="One instruction in time: the start bit of a UART" src="01_concepts/instruction_time.light.svg">
</picture>

<details><summary>Steps as a table</summary>

| Step | Where | What happens |
|---|---|---|
| 1 | The engine waits | it holds the whole instruction; nothing is fetched, nothing is polled |
| 2 | Clock 0: the tick | the guard is true, and the operation p0 <- 0 runs in this clock |
| 3 | Clock 2: the pin falls | always 2 clocks after the tick, so the bit has no jitter |
| 4 | Clock 1: the next one waits | it was ready, so one clock is enough |
| 5 | The one after it is fetched | a few clocks, when the engine's memory slot comes; a bit lasts 50 |
| 6 | Clock 50, clock 52 | the next tick, and the pin follows after the same 2 clocks; this data bit is a 1 |

</details>

Sources: docs/03_isa.md section 10; template/first/hello.s

### From an edge on one pin to a change on another

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="01_concepts/reaction_time.dark.svg">
  <img alt="From an edge on one pin to a change on another" src="01_concepts/reaction_time.light.svg">
</picture>

<details><summary>Steps as a table</summary>

| Step | Where | What happens |
|---|---|---|
| 1 | The pin rises | somewhere in clock 0: at its start it counts 4 clocks, at its end 3 |
| 2 | First flip-flop | takes the level at the next clock edge |
| 3 | Second flip-flop | the level is now safe to use; the engine sees the edge |
| 4 | The guard fires | the operation runs in the same clock, without a fetch |
| 5 | The output pin rises | one register in the engine, one at the pin. The input filter would add 2 clocks |

</details>

Sources: docs/03_isa.md section 10; docs/15_timing.md section 3

### Who reads the program memory in which clock

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="01_concepts/memory_slots.dark.svg">
  <img alt="Who reads the program memory in which clock" src="01_concepts/memory_slots.light.svg">
</picture>

<details><summary>Steps as a table</summary>

| Step | Where | What happens |
|---|---|---|
| 1 | Four engines | each has one clock in four. The next instruction is ready after 2 to 5 clocks |
| 2 | Two engines | each reads twice as often, so shorter bits are possible |
| 3 | One engine | the next instruction is always ready after 2 clocks |
| 4 | A clock that is not used | goes to the host link, the Ethernet receiver or the memory feeder: programs are loaded while others run |
| i | Fixed | an engine never takes the clock of another one, so its worst case does not depend on what the others do |

</details>

Sources: src/jspe_arb.v; docs/03_isa.md section 8; docs/15_timing.md section 3

### From Verilog to the layout

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="09_layout/layout_flow.dark.svg">
  <img alt="From Verilog to the layout" src="09_layout/layout_flow.light.svg">
</picture>

<details><summary>Steps as a table</summary>

| Step | Where | What happens |
|---|---|---|
| 1 | Verilog → Synthesis | Yosys turns the RTL into standard cells |
| 2 | Synthesis → Floorplan | the area of 8x4 tiles and the pin places come from Tiny Tapeout |
| 3 | Floorplan → SRAM | the one macro has a fixed place at the edge |
| 4 | SRAM → Power grid | our script connects the supply pins of the SRAM |
| 5 | Power grid → Placement | rough places, repair buffers, then exact places |
| 6 | Placement → Clock tree | one clock to every flip-flop |
| 7 | Clock tree → Hold repair | buffers on paths that are too short |
| 8 | Hold repair → Routing | global, then detailed |
| 9 | Routing → Antennas, fill | diodes, then filler cells in the gaps |
| 10 | Fill → Timing | wire resistance and capacitance, then the slow, typical and fast corner |
| 11 | Timing → Netlist tests | every system test on the final netlist |
| 12 | Netlist tests → Design rules | KLayout with the deck of the process |
| 13 | Design rules → Layout = netlist | the drawn wires are the wires of the netlist |
| 14 | Layout = netlist → GDS | the file for the manufacturer, after Tiny Tapeout's own checks |
| a | src/config.json | clock period, density, repair margins, place of the SRAM |
| b | src/pdn_cfg.tcl | the supply straps over the SRAM |
| i | Numbers in the boxes | the folder of that step in files/, with its report |

</details>

Sources: docs/14_implementation.md section 2; src/config.json; src/pdn_cfg.tcl; files/README.md

### Cleo architecture: blocks and connections of the RTL

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="01_concepts/architecture.dark.svg">
  <img alt="Cleo architecture: blocks and connections of the RTL" src="01_concepts/architecture.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Program load**

| Step | Where | What happens |
|---|---|---|
| 1 | Input sync → Host link | H_RX = ui_in[3]: the host's command bytes; not filtered |
| 2 | Host link → Output routing | H_TX = uo_out[4] and H_RDY = uo_out[5]: replies and ready, always driven |
| 3 | Host link → Arbiter | Program words and memory reads on the host leg: only in a clock no engine uses |
| 4 | Arbiter → SRAM | One access per clock: enable, write, address, data |
| 5 | SRAM → readers | The same 16 read wires go to the engines, the host link, the feeder and the Ethernet receiver |
| 6 | Host link → registers | Pad control and filter, slot map, feeder and Ethernet RX registers |

**Run**

| Step | Where | What happens |
|---|---|---|
| 7 | Host link ↔ Engines | Run, stop, step, reset and one injected instruction; state and program counter back |
| 8 | Engines ↔ Arbiter | Request, address and store data; grant back in the engine's own slot |
| 9 | Host link → FIFOs | Bytes for a program, into the RX FIFO of one engine |
| 10 | FIFOs ↔ Engines | Each engine reads its own RX FIFO and writes its own TX FIFO |
| 11 | FIFOs → Host link | Bytes and events from the four TX FIFOs, sent to the host |
| 12 | Feeder → FIFOs | Bytes from memory into one engine's RX FIFO, without the host |
| 13 | Feeder ↔ Arbiter | One read per 16-bit word, last on the host leg: link first, then Ethernet RX, then feeder |
| 14 | Engines ↔ Flags | Any engine sets or clears a flag, all engines see it |
| 15 | Host link ↔ Flags | The host reads and writes the same eight flags |
| 16 | Engines ↔ LFSR | One shared 32-bit LFSR for CRCs: bits in, value out |

**Pin I/O**

| Step | Where | What happens |
|---|---|---|
| 17 | Pads → Input sync | All 16 inputs go through two flip-flops |
| 18 | Input sync → Input filter | A 3-sample filter the host switches on per pin |
| 19 | Input filter → Engines | The 16 levels go to every engine; each one selects its four logical pins |
| 20 | Engines → Output routing | Value and output enable of the 4 x 4 logical pins |
| 21 | Pad control → Output routing | Per pad: owner engine and pin, inverted, open-drain, on |
| 22 | Output routing → Pads | Registered uo_out, uio_out and uio_oe |

**Ethernet RX**

| Step | Where | What happens |
|---|---|---|
| 23 | RXD → Edge sampler | uio_in[2] straight from the pad, sampled at the falling clock edge |
| 24 | Edge sampler → Receiver | First of two samples per clock |
| 25 | Input sync → Receiver | Second sample: the same pin after the synchronizer, rising clock edge |
| 26 | Receiver ↔ Arbiter | Frame words and status into a ring in the SRAM, after the link on the host leg |
| 27 | Receiver → Flags | Sets a flag when a frame is stored |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Not drawn | clk goes to every block, rst_n (synchronized in the top) to the control logic; the host link can also read all 16 pin levels; the feeder sets a flag when it is done; the receiver can take TXP as its input for a loopback test |
| i | Build option | JSPE_MEM_FLOP replaces the SRAM by 128 x 16 flip-flops |

</details>

Sources: src/tt_um_notcleo_jspe.v; src/jspe_engine.v; src/jspe_pins.v; src/jspe_arb.v; src/jspe_link.v; src/jspe_feed.v; src/jspe_eth_rx.v; docs/02_architecture.md

### When Cleo helps: hard IP and physical interface present or missing

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="01_concepts/four_cases.dark.svg">
  <img alt="When Cleo helps: hard IP and physical interface present or missing" src="01_concepts/four_cases.light.svg">
</picture>

<details><summary>Steps as a table</summary>

| Step | Where | What happens |
|---|---|---|
| 1 | Case 1 | Ideal: the board already has the IP and the line parts |
| 2 | Case 2 | A breakout PCB adds the transceiver; GPIOs are routed to the existing IP |
| 3 | Case 3 | Line parts exist (or the protocol is plain 3.3 V logic) but no IP: Cleo loads a program instead of a CPU core bit-banging |
| 4 | Case 4 | Worst case: breakout for the analog part plus Cleo for the digital part, e.g. 10BASE-T: the Pmod carries the MagJack, line driver and comparator |

</details>

Sources: general background (hard IP and line parts on a typical board); case 4 example: docs/18_wiring.md, docs/spec/eth_rx.md

### Hard IP: mode setup

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="01_concepts/hard_ip_setup.dark.svg">
  <img alt="Hard IP: mode setup" src="01_concepts/hard_ip_setup.light.svg">
</picture>

<details><summary>Steps as a table</summary>

| Step | Where | What happens |
|---|---|---|
| 1 | Inside CPU | Boot runs the IP's driver |
| 2 | CPU → Hard IP | Write the mode into config registers: speed, data bits, parity, bit order, controller or target |
| 3 | CPU → Hard IP | Set interrupt enables and FIFO thresholds |
| 4 | CPU → DDR | Big IPs only: build the buffer-descriptor list in DDR, then write its address into the IP |
| 5 | CPU → Hard IP | Set the enable bit; the IP is now live |
| 6 | IP ↔ PHY ↔ Device | Optional: link negotiation (Ethernet auto-negotiation, USB speed detect) |

</details>

Sources: general background on a microcontroller's built-in peripheral; no Cleo numbers

### Hard IP: transmit

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="01_concepts/hard_ip_tx.dark.svg">
  <img alt="Hard IP: transmit" src="01_concepts/hard_ip_tx.light.svg">
</picture>

<details><summary>Steps as a table</summary>

| Step | Where | What happens |
|---|---|---|
| 1 | CPU → DDR | The application builds the data to send |
| 2 | CPU → Hard IP | Small IP: write bytes into the TX FIFO. Big IP: write a descriptor in DDR, then ring the doorbell register |
| 3 | DDR → Hard IP | Big IP only: DMA fetches the bytes into the TX FIFO |
| 4 | Inside Hard IP | The FSM adds framing (start/stop, parity, preamble, CRC), orders the bits, times each one with the clock divider |
| 5 | Hard IP → PHY | Logic-level bits, one per bit period |
| 6 | PHY → Device | Converted to line levels (differential, through magnetics, ...) |
| 7 | Hard IP → CPU / DDR | Interrupt: FIFO low or frame done; a big IP also writes the done status into the descriptor |
| 8 | Inside CPU | Refill the FIFO or free the buffer, then repeat from 1 |

</details>

Sources: general background on a microcontroller's built-in peripheral; no Cleo numbers

### Hard IP: receive

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="01_concepts/hard_ip_rx.dark.svg">
  <img alt="Hard IP: receive" src="01_concepts/hard_ip_rx.light.svg">
</picture>

<details><summary>Steps as a table</summary>

| Step | Where | What happens |
|---|---|---|
| 1 | CPU → DDR | Big IP: place empty buffers and descriptors first (a small IP skips this) |
| 2 | Device → PHY | The device drives the line, whenever it wants |
| 3 | PHY → Hard IP | Line levels become logic 0 and 1 |
| 4 | Inside Hard IP | Detect the frame start, sample each bit mid-period, deserialize in the set bit order, check parity or CRC, strip the framing |
| 5 | Hard IP → DDR | Small IP: the byte lands in the RX FIFO. Big IP: DMA writes data plus length and error status into the buffer |
| 6 | Hard IP → CPU | Interrupt: data ready, frame received or error (or the CPU polls status) |
| 7 | CPU ← IP / DDR | The CPU reads the RX FIFO register (small IP) or the buffer in DDR (big IP) |
| 8 | Inside CPU | Process the data, hand the empty buffer back to the IP |

</details>

Sources: general background on a microcontroller's built-in peripheral; no Cleo numbers

### Case 3 (hard IP missing, physical interface present): Cleo fills the IP

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="01_concepts/cleo_case_a.dark.svg">
  <img alt="Case 3 (hard IP missing, physical interface present): Cleo fills the IP" src="01_concepts/cleo_case_a.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Mode setup (once)**

| Step | Where | What happens |
|---|---|---|
| 1 | Core → Cleo | Load the protocol program and its parameters into Cleo's program memory; the program is the mode |

**Transmit**

| Step | Where | What happens |
|---|---|---|
| 2 | SRAM → core | The core fetches the bytes to send |
| 3 | Core → Cleo | Bytes go over the host link (H_RX), paced by H_RDY |
| 4 | Inside Cleo | An engine frames, orders and times each bit as the program says |
| 5 | Cleo → PHY | Logic-level bits on the protocol pads, through the Pmod header |
| 6 | PHY → Device | The existing interface converts to line levels |

**Receive**

| Step | Where | What happens |
|---|---|---|
| 7 | Device → PHY | The device drives the line |
| 8 | PHY → Cleo | Logic-level bits arrive on the protocol pads |
| 9 | Inside Cleo | An engine detects the start, samples, deserializes, checks parity or CRC |
| 10 | Cleo → core | Clean bytes come back over the host link (H_TX) |
| 11 | Core → SRAM | Stored; the core never handled a single bit |

</details>

Sources: docs/02_architecture.md; docs/spec/pins.md section 5

### Case 4 (hard IP and physical interface missing): Cleo plus a breakout Pmod

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="01_concepts/cleo_case_b.dark.svg">
  <img alt="Case 4 (hard IP and physical interface missing): Cleo plus a breakout Pmod" src="01_concepts/cleo_case_b.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Hardware setup (once)**

| Step | Where | What happens |
|---|---|---|
| 0 | Breakout → Pmod header | Plug in the breakout carrying only line parts, e.g. MagJack, line driver and comparator for 10BASE-T |

**Mode setup (once)**

| Step | Where | What happens |
|---|---|---|
| 1 | Core → Cleo | Load the protocol program and its parameters into Cleo's program memory; e.g. 10BASE-T: eth_tx.s and the jspe_eth_rx registers |

**Transmit**

| Step | Where | What happens |
|---|---|---|
| 2 | SRAM → core | The core fetches the bytes to send |
| 3 | Core → Cleo | The frame goes over the host link (H_RX) into program memory (WRMEM) |
| 4 | Inside Cleo | eth_tx.s sends the frame from memory (feeder): preamble and SFD from the program, then the Manchester-coded bytes; the FCS is in the frame |
| 5 | Cleo → Breakout | Logic-level bits on the protocol pads, through the Pmod header |
| 6 | Breakout → Device | Magnetics couple the signal onto the cable |

**Receive**

| Step | Where | What happens |
|---|---|---|
| 7 | Device → Breakout | The device drives the line |
| 8 | Breakout → Cleo | Logic-level bits arrive on the protocol pads |
| 9 | Inside Cleo | The jspe_eth_rx hardware block decodes Manchester, finds the SFD, checks CRC-32 and writes the frame into a memory ring |
| 10 | Cleo → core | The core reads the frame from the ring (RDMEM) over H_TX |
| 11 | Core → SRAM | Stored; the core never handled a single bit |

</details>

Sources: docs/18_wiring.md; docs/spec/eth_rx.md; docs/spec/programs/eth_tx.s header; docs/02_architecture.md

### Cleo: how a protocol program is loaded and started

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="01_concepts/cleo_load.dark.svg">
  <img alt="Cleo: how a protocol program is loaded and started" src="01_concepts/cleo_load.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Load and start (host/jspe.py load())**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Assemble with sw/jspe_asm.py into a .bin image; copy it and the host script to the RP2350 |
| 2 | RP2350 → Host link | Bring-up: clock from tt.clock_project_PWM, reset released, then SYNC |
| 3 | Host link → RP2350 | Reply ESC 0xC4 + ID 0x4A10: the link works |
| 4 | RP2350 → Host link | Replay the image records: CLK check, then STOP and RST of the image's engines |
| 5 | Host link → Pads | REG records: SLOTMAP, input filters, PAD owner / mode with enable = 0 |
| 6 | Host link → Arbiter → Memory | MEM records: WRMEM in chunks of up to 256 words, written in free slots |
| 7 | Memory → Host link → RP2350 | RDMEM read-back and compare; a mismatch stops the load |
| 8 | Host link → Engine | EXEC injects the init instructions and jmp entry into the stopped engine |
| 9 | Host link → Pads | PAD records again, now with enable = 1: no pad drives a wrong level during setup |
| 10 | Host link → Engine | RUN mask: every engine in the mask starts in the same clock |
| 11 | Engine ↔ Arbiter ↔ Memory | The engine fetches its next instruction in its own slot; one prefetch word, jumps folded |

</details>

Sources: docs/02_architecture.md; docs/spec/hostif.md; host/jspe.py (load)

### Cleo: transmit path inside the chip

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="01_concepts/cleo_tx.dark.svg">
  <img alt="Cleo: transmit path inside the chip" src="01_concepts/cleo_tx.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Transmit**

| Step | Where | What happens |
|---|---|---|
| 1 | RP2350 → Host link | Stream bytes after SEL e; 0x1B is escaped |
| 2 | Host link → RX FIFO E0 | Each byte enters the engine's 4-entry FIFO |
| 3 | RX FIFO → Engine E0 | pull, or auto-pull at the word boundary in the same clock as the last bit |
| 4 | Memory → Engine E0 | The next guarded instruction is already armed (prefetch) |
| 5 | Engine E0 → Pads | When the guard fires (timer tock, edge, FIFO level) the pin changes in that clock; follow mode copies the shifter's out bit every clock |
| 6 | Pads → Device | Registered output flip-flop to the pad; timer events reach the pad cycle-exact |
| 7 | Host link → RP2350 | H_RDY goes high when the FIFO is nearly full; the host UART's CTS stops within one byte |

</details>

Sources: docs/02_architecture.md (host link, FIFOs, engines, pads); docs/spec/arch.md

### Cleo: receive path inside the chip

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="01_concepts/cleo_rx.dark.svg">
  <img alt="Cleo: receive path inside the chip" src="01_concepts/cleo_rx.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Receive**

| Step | Where | What happens |
|---|---|---|
| 1 | Device → Pads | The device drives the line whenever it wants |
| 2 | Pads → Engine E0 | 2-FF synchronizer (+ optional 3-sample filter); an edge is latched even while the engine is busy |
| 3 | Inside Engine E0 | The armed guard fires 3–4 clk after the pad edge: start the bit timer, sample mid-bit, shift into S |
| 4 | Engine E0 → TX FIFO | At the word boundary the byte is pushed; evt #n adds an event code (bit 8 set) |
| 5 | TX FIFO → Host link | Stream change announced (ESC e), then data; a stream is served until empty |
| 6 | Host link → RP2350 | Bytes and events on H_TX; jspe.py poll() splits them per engine |

</details>

Sources: docs/02_architecture.md (pin synchronizer, engines, FIFOs, host link); docs/spec/arch.md

### UART echo on the demo board: which RP2350 pin meets which Cleo pin

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="01_concepts/demo_board_echo.dark.svg">
  <img alt="UART echo on the demo board: which RP2350 pin meets which Cleo pin" src="01_concepts/demo_board_echo.light.svg">
</picture>

- Not run on a board: the script is checked against the simulator.

<details><summary>Steps as a table</summary>

| Step | Where | What happens |
|---|---|---|
| 1 | RP2350 → clk, rst_n | Holds reset while the link UART opens, then releases it; clk is 50 MHz |
| 2 | UART1 → H_RX | SYNC, then the image: registers, program words, start |
| 3 | H_TX → UART1 | The chip's ID, the memory read back, later the bytes of the engines |
| 4 | H_RDY → UART1 | Low = Cleo can take a data byte |
| 5 | Host link → Engine E0 | The host selects engine 0 and sends bytes |
| 6 | TXD → UART0 | uart_tx.s puts each byte on uo_out[0], 8N1 |
| 7 | UART0 → RXD | The partner sends bytes into ui_in[1]; uart_rx.s receives them |
| 8 | Engine E1 → Host link | The bytes go to the host as stream 1. The host sends them again through step 5: that is the echo |

</details>

Sources: docs/spec/pins.md section 2, host/examples/tt_demoboard/cleo_uart_echo.py, docs/18_wiring.md section 7.

### Sensor emulation: Cleo is the I2C sensor and stretches one chosen read

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="02_applications/sensor_emulation.dark.svg">
  <img alt="Sensor emulation: Cleo is the I2C sensor and stretches one chosen read" src="02_applications/sensor_emulation.light.svg">
</picture>

- Program: i2c_tgt.s with -D FAULTS=1 and -D `ADDR=<sensor address>`; for a full register map without the stretch option, i2c_regs.s.
- Queue the values the sensor should report, one byte per read (host/jspe.py send()).
- Choose the read and the time: write one fault word (type 2, position 3k - 1 for read k, length in steps of 16 clk) before the driver starts.
- Run the driver: only read k sees the long SCL low; the other reads keep their normal timing.
- Read back what the driver sent and compare with what it should have done; repeat with other reads, times and faults (NACK, ignored address, SDA held low).
- Shown by: scenarios/i2c_sensor_stretch.yaml, test_sensor_stretches_only_read_k and four more in sw/tests/test_usecases.py (ISS), test_a1_sensor_stretches_one_read in test/test_usecases.py (RTL). Example setup: the real driver under test.

<details><summary>Steps as a table</summary>

**Setup**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image, the register values and the stretch to try |
| 2 | RP2350 → Engine | load(): i2c_tgt.s built with -D FAULTS=1 and the sensor's address; SCL uio[6] and SDA uio[5] are open drain |
| 3 | RP2350 → Fault word | One WRMEM: type 2 (stretch), position 8 (the ACK before the third read's data byte; three ACKs per read), length 250 x 16 clk |

**Run**

| Step | Where | What happens |
|---|---|---|
| 4 | Under test → Engine | The driver reads the register: address, register number, repeated START, address |
| 5 | Engine → Under test | Cleo acknowledges and sends the value the host queued; reads 1, 2 and 4 are not stretched |
| 6 | Fault word → SCL | On read 3 the engine finds the word armed, holds SCL low 3 897 clk longer (78 µs at 50 MHz) and clears the word |
| 7 | Engine → RP2350 | Every byte the driver sent; the script checks how the driver coped: waited, timed out or read a wrong value |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Limits | One fault word stretches by up to 4 080 clk (81.6 µs) in reads 1 to 5; for a later read the host writes the word while the program runs. For a longer stretch the host sends the data byte late: SCL stays low until it comes. |
| i | Example setup | Simulation only (ISS and RTL) with a controller model that waits for SCL. No real driver has been tested against Cleo. |

</details>

Sources: docs/spec/programs/i2c_tgt.s, docs/spec/programs/fault_design.md, scenarios/i2c_sensor_stretch.yaml, sw/tests/test_usecases.py, test/test_usecases.py

### Controller in a system: a new program for each protocol, no reset

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="02_applications/controller_reload.dark.svg">
  <img alt="Controller in a system: a new program for each protocol, no reset" src="02_applications/controller_reload.light.svg">
</picture>

- Wire all three devices once: they use different pads (UART uo_out[0] and ui_in[7], SPI uio[0] to uio[3], I2C uio[5] and uio[6]).
- Assemble one image per protocol on the PC and copy them to the RP2350 with host/jspe.py.
- Call load() when another protocol is needed: it stops the old program, takes it off the pins and starts the new one. No reset and no power cycle.
- Put a pull-up on CS and on SCL and SDA: uio pads are released between two programs.
- To keep one protocol running while another engine changes its program, call load(path, keep=True).
- Shown by: test_controller_reload_without_reset (five orders), test_reload_puts_no_break_on_the_uart_line and test_keep_leaves_other_engines_running in sw/tests/test_usecases.py (ISS), test_a2_controller_reload in test/test_usecases.py (RTL). Example setup: the real devices.

<details><summary>Steps as a table</summary>

**First protocol**

| Step | Where | What happens |
|---|---|---|
| 1 | RP2350 → Cleo | load("uart.bin"): write, read back, start; the UART line then idles high |
| 2 | Cleo ↔ UART device | The host sends a request, uart_rx.s returns the answer |

**Change**

| Step | Where | What happens |
|---|---|---|
| 3 | load(): stop | All engines stop and the old program leaves the pins: uio pads are released, uo_out[0] stays at its idle level so the UART device sees no break |
| 4 | load("spi.bin") | The new image is written and read back; its pads are enabled last |
| 5 | Cleo ↔ SPI device | CS falls, the command and reply bytes are clocked, CS rises |
| 6 | load("i2c.bin") | The same change again, in one call |
| 7 | Cleo ↔ I2C device | START, address, register, repeated START, two bytes read, STOP |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Pull resistors | While a program is off the pins its uio lines are not driven: CS needs a pull-up, as SCL and SDA do. |
| i | Time | A load takes about 3.3 ms per KB plus read-back on the slowest link (16 clk per bit). |
| i | Example setup | Simulation only: device models on all three buses stay wired the whole time (ISS and RTL). Not run on a board. |

</details>

Sources: host/jspe.py, docs/spec/hostif.md section 6, sw/tests/test_usecases.py, test/test_usecases.py

### Testing a driver or firmware with Cleo as the device

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="02_applications/driver_test.dark.svg">
  <img alt="Testing a driver or firmware with Cleo as the device" src="02_applications/driver_test.light.svg">
</picture>

- I2C sensor: load i2c_tgt.s, or i2c_regs.s for a register map, at the sensor's address; the script sets the register values; check that the driver reads the right registers and converts the values.
- SPI flash: load spi_flash.s with its array in Cleo's memory; check the driver's command sequence (read, page program, erase, status polling).
- UART modem or GPS: load uart_tx.s and uart_rx.s; the script answers AT commands or streams NMEA sentences; check parsing and timeouts.
- CAN node: load can2b.s; the script sends and answers frames; check the driver's filters, retries and error handling.
- USB HID: load usb_ls.s; the RP2350 builds the descriptors and reports; check enumeration and report handling on the host.
- Shown by, against bus models: test_sf9_flash_with_controller, test_i2c_if8_register_map, test_f1_node and test_u1_control_read (RTL), test_usb_enum_keyboard (ISS). Example setup: a real driver under test.

<details><summary>Steps as a table</summary>

**Setup**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image and the test script: the device's registers, replies and faults |
| 2 | RP2350 → Cleo | load(): the device program, its pads (open drain where the bus needs it) and any reply table in memory |

**Run**

| Step | Where | What happens |
|---|---|---|
| 3 | Under test → Cleo | The driver starts a transaction: read a register, a flash command, an AT command, a CAN frame, a USB token |
| 4 | Cleo → Under test | Cleo answers in the protocol's timing, from its table in memory or with bytes the script sends |
| 5 | Cleo → RP2350 | What the driver sent: addresses, data bytes, events |
| 6 | RP2350 → PC | The script checks the transaction and what the driver did with the reply |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Example setup | JS-PE runs these target programs against bus models in simulation (ISS, RTL). No customer driver has been tested against Cleo. |

</details>

Sources: docs/07_protocols.md

### Driver bench: stock Linux drivers against a Cleo that misbehaves in one chosen way

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="02_applications/driver_bench.dark.svg">
  <img alt="Driver bench: stock Linux drivers against a Cleo that misbehaves in one chosen way" src="02_applications/driver_bench.light.svg">
</picture>

- The drivers and the kernel are the ones of the stock image; only the modules cleo_glue.ko and cleo_spi.ko, bridge.py and op.py are ours.
- Run it with tools/driver_bench/run.sh; the results are in docs/11_driver_bench.md.

<details><summary>Steps as a table</summary>

**Setup**

| Step | Where | What happens |
|---|---|---|
| 1 | RP2350's part → Cleo | The register map, flash contents, USB descriptors or reports of a healthy part |
| 2 | Fault → Cleo | One fault is armed: in the program's fault build, on the line outside the chip, or in the contents |

**Run**

| Step | Where | What happens |
|---|---|---|
| 3 | User → driver | A program reads or writes one file, as it would on any Linux machine |
| 4 | Driver → bus driver | The stock driver asks for a transfer |
| 5 | Bus driver → harness | The bus driver switches two or four GPIO lines (I2C, SPI) or sends a USB request |
| 6 | Harness → Cleo | Every line change goes to the simulated pads over virtio-serial; USB requests go over TCP and become packets on D+ and D- |
| 7 | Cleo → harness | Cleo's levels come back; the next edge waits for them, so the bus is slow but no edge is lost |
| 8 | Driver → user | A value, an error number and the kernel's log lines: this is what the bench records |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | OpenOCD | The JTAG and SWD rows have no guest: OpenOCD drives the pads of the RTL simulation, as in test/interop_openocd.py. |
| i | Simulation only | No chip and no board took part. The bus runs at a small part of its real speed. |

</details>

Sources: tools/driver_bench; docs/11_driver_bench.md

### Bus monitor: Cleo listens and never drives

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="02_applications/bus_monitor.dark.svg">
  <img alt="Bus monitor: Cleo listens and never drives" src="02_applications/bus_monitor.light.svg">
</picture>

- Pick the program for the bus: i2c_mon.s, spi_mon.s (MOSI and MISO on two engines), uart_mon.s (both directions on two engines), usb_sniff.s, or can2b.s with LISTEN=1 (FD=1 for a CAN FD monitor).
- Wire the bus lines to the input pads named in the program header.
- The image sets no pad enable, so Cleo cannot drive any pad: it is safe on a live bus (docs/spec/pins.md 3.8).
- Read bytes and events from the engine's stream; host/monitor.py splits and decodes them.
- uart_mon.s with TS=1 or TS=2 adds timestamps; i2c_mon.s reports long SCL low phases (clock stretching).
- Shown by: sw/tests/test_i2c_mon.py, test_spi_mon.py, test_uart_mon.py, test_usb_sniff.py (ISS), test_f4_listen_fd (RTL), scenarios/uart_monitor.yaml. Example setup: a real bus.

<details><summary>Steps as a table</summary>

**Setup**

| Step | Where | What happens |
|---|---|---|
| 1 | RP2350 → Cleo | Load a monitor program: it has no pad setting, so every pad stays enable = 0 and Cleo cannot drive the bus |

**Run**

| Step | Where | What happens |
|---|---|---|
| 2 | Controller ↔ Target | They talk as usual |
| 3 | Bus → Cleo | The lines reach input pads; after the 2-FF synchronizer the engine decodes them |
| 4 | Cleo → RP2350 | Bytes plus events: START, STOP, NACK, CRC verdict, LOST when bytes were dropped |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Rates | Simulation figures: i2c_mon 400 kHz and 1 MHz; spi_mon SCK 12.5 MHz (bench figure ≤ 8 MHz until measured); uart_mon 2.63 Mbaud with TS=0; usb_sniff 1.5 Mbit/s; can2b LISTEN=1 at 1 Mbit/s. |
| i | Example setup | Monitors run in simulation only (ISS; spi_mon, usb_sniff and can2b LISTEN=1 also at RTL). None has watched a real bus. |

</details>

Sources: program headers of i2c_mon.s, spi_mon.s, uart_mon.s, usb_sniff.s, can2b.s; docs/07_protocols.md; docs/spec/pins.md 3.8

### Protocol bridge: two engines, the data never passes through the host

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="02_applications/protocol_bridge.dark.svg">
  <img alt="Protocol bridge: two engines, the data never passes through the host" src="02_applications/protocol_bridge.light.svg">
</picture>

- Use it when two parts speak different buses and you do not want a CPU in between: the RP2350 only loads the image and reads error events.
- bridge_uart_spi.s: a UART stream (E1) becomes SPI writes (E0), buffered in a 32-slot ring in program memory (words 480–511).
- bridge_i2c_uart.s: an I2C controller writes to Cleo's target address (E0) and every byte goes out on UART TX (E1) through a one-word mailbox; SCL stretching is the back-pressure.
- Pick the rates so the output side keeps up: the program headers give the sustained limits and when the first byte is dropped.
- host/examples/bridge.py shows both; scenarios/bridge_uart_spi.yaml runs the UART → SPI bridge.
- Shown by: test_br1_uart_spi and test_br2_i2c_uart in test/test_bridge.py (RTL), sw/tests/test_bridge.py (ISS). Example setup: real parts on both sides.

<details><summary>Steps as a table</summary>

**Setup**

| Step | Where | What happens |
|---|---|---|
| 1 | RP2350 → Cleo | load() the image: both engines, the pads and the ring, every slot marked free (bit 15 = 1); then RUN |

**Run**

| Step | Where | What happens |
|---|---|---|
| 2 | UART sender → E1 | Bytes arrive on RXD (ui_in[7]) |
| 3 | E1 → Ring | Each byte is written into the next slot; a byte (bit 15 = 0) marks the slot full |
| 4 | Ring → E0 | E0 reads the slot, marks it free again and starts the transfer |
| 5 | E0 → SPI target | SCK uio[3], CS uio[0], MOSI uio[1]: one byte per CS |
| 6 | E1 → RP2350 | Only events: 1 framing error (byte still forwarded), 2 overrun (byte dropped) |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Rates | UART in up to 3.57 Mbaud (UBIT 14) with no byte lost when the SPI side keeps up (SPI BIT ≤ 6 at CSDLY 16). |
| i | Second bridge | bridge_i2c_uart.s: I2C target writes (E0) → one mailbox word 479 → UART TX (E1); SCL is held low until the mailbox is empty; 38.8 kB/s at I2C 400 kHz; reads are NACKed. |
| i | Example setup | Both bridges are tested in simulation (ISS, RTL in lockstep); not on hardware. |

</details>

Sources: program headers of bridge_uart_spi.s and bridge_i2c_uart.s; docs/spec/memmap.md; docs/07_protocols.md rows 11, 12

### Fault and robustness testing with -D FAULTS=1

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="02_applications/fault_testing.dark.svg">
  <img alt="Fault and robustness testing with -D FAULTS=1" src="02_applications/fault_testing.light.svg">
</picture>

- Build the device program with -D FAULTS=1: uart_tx.s, i2c_tgt.s, spi_tgt.s or can.s. Each engine gets one fault word at FAULT_W + engine.
- Arm a fault between transactions: TYPE, the byte POS it hits and ARG; the program clears the word once the fault fired.
- Corrupted bits: a wrong parity or stop bit or a break (uart_tx), an XOR mask or a bit slip on a response byte (spi_tgt), a CRC error (can).
- Bus faults: NACK, longer SCL stretch, an ignored address, SDA held low (i2c_tgt); hot-unplug by setting a pad's enable to 0.
- Repeatable campaigns: host/fault.py with a seed; scenarios/fault_campaign_uart.yaml expects every fault to show up exactly once.
- Shown by: test_fi1_uart_faults_lockstep in test/test_fault.py (RTL), sw/tests/test_faults.py (ISS). Example setup: a real receiver.

<details><summary>Steps as a table</summary>

**Setup**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the FAULTS=1 image and the campaign: the same seed gives the same campaign |
| 2 | RP2350 → Engine | load() the base program built with -D FAULTS=1 (512-word build), then RUN |

**Run**

| Step | Where | What happens |
|---|---|---|
| 3 | RP2350 → Fault word | Between transactions WRMEM one word: ARMED, TYPE, POS (which byte), ARG (length, mask or count) |
| 4 | Fault word → Engine | Read once per transaction (UART each start bit, I2C each ACK slot, SPI after CS falls, CAN at frame pull); cleared when done |
| 5 | Engine → Receiver | The fault on the wire: parity, stop bit or break (uart_tx); NACK, stretch, no ACK, SDA low (i2c_tgt); flipped or slipped bits (spi_tgt); CRC error (can) |
| 6 | Receiver → RP2350 | The receiver's bytes and events, on its engine's stream; the script checks each fault shows up once, at its byte (shipped campaign: parity → event 2, stop 0 → event 1, break → 0x00 + event 1) |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Cost | Larger; UART ≤ 1.08 Mbaud and SPI ≤ 1 MHz; I2C ACKs stretched ≈ 40 clk; CAN rates unchanged. |
| i | Hot-unplug | No program change: set a pad's enable to 0 (formally proven). |
| i | Example setup | Tested in simulation (ISS; the UART faults also RTL in lockstep); not run against a real device. |

</details>

Sources: docs/spec/programs/fault_design.md; host/fault.py; scenarios/fault_campaign_uart.yaml; docs/07_protocols.md (fault injection row)

### Scenario files: one YAML, run on ISS and RTL in CI, board plan ready

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="02_applications/hil_ci.dark.svg">
  <img alt="Scenario files: one YAML, run on ISS and RTL in CI, board plan ready" src="02_applications/hil_ci.light.svg">
</picture>

- Write one YAML per test: programs and -D options, engines, the pins the RP2350 or a Pmod drives, stimulus (host writes, faults, a seeded campaign, partner models) and what to expect.
- The runner rejects a broken setup before loading anything, for example a pad with two owners or a clock mismatch.
- make scenario `S=scenarios/<name>.yaml` runs it on the ISS; BACKEND=rtl runs the RTL in lockstep with the ISS for scenarios that list rtl (all but usb_enum).
- BACKEND=board writes a JSON plan and the .bin for host/scenario_board.py, so the same file can drive a bench with a TT demo board (example setup: not run on hardware).
- Eight scenarios ship in scenarios/: uart_echo, i2c_sensor_stretch, can_uart, bridge_uart_spi, fault_campaign_uart, meter, uart_monitor, usb_enum.
- The verification view of the same runner, with its tests and the board backend's limits: [diagram 21, scenario runner](04_verification/v21_scenario.light.svg).

<details><summary>Steps as a table</summary>

**Check**

| Step | Where | What happens |
|---|---|---|
| 1 | YAML → scenario.py | One file names the programs and -D options, engines, driven pins, stimulus and the expected results with tolerances |
| 2 | Inside scenario.py | Rejects conflicts first: an engine, pad or memory region claimed twice, a chip-driven pad also driven from outside, link pads, slot maps that disagree, two LFSR users, a CLK_HZ mismatch |

**Run**

| Step | Where | What happens |
|---|---|---|
| 3 | scenario.py → ISS | make scenario `S=scenarios/<name>.yaml` (default backend) |
| 4 | scenario.py → RTL | BACKEND=rtl for scenarios that list it (all but usb_enum); CI runs all 8 on the ISS, uart_echo and i2c_sensor_stretch on the RTL |
| 5 | scenario.py → Board plan | BACKEND=board writes a JSON plan and the .bin for host/scenario_board.py on the RP2350 |
| 6 | Backends → report | Streams, events, pad waveforms and partner verdicts against the expectations: PASS or FAIL |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Example setup | ISS and RTL backends run in this repository; the board plan has not run on hardware. |
| i | See also | Verification diagram 21 (scenario runner) is the verification view of the same runner, with its tests. |

</details>

Sources: docs/04_software.md section 6; docs/spec/scenario_design.md; host/scenario.py; scenarios/

### JTAG controller (jtag_ctrl.s)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/jtag_ctrl.dark.svg">
  <img alt="JTAG controller (jtag_ctrl.s)" src="03_protocols/jtag_ctrl.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from jtag_ctrl.s and start host/debug.py |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Engine | EXEC the init instructions and jmp entry, then RUN starts the engine(s) |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | PC → RP2350 | host/debug.py Jtag builds a scan: TMS path, IR or DR bits |
| 6 | RP2350 → Host link | Per command: header byte (held level, to-TMS bit, bit count − 1) and one data byte |
| 7 | Host link → RX FIFO E0 | Bytes land in engine 0's 4-entry input FIFO |
| 8 | RX FIFO → Engine E0 | The engine pulls the header, then the data byte into its shifter |
| 9 | Engine E0 → Pads | Each TCK period: TMS and TDI set, TCK toggled by the bit timer |
| 10 | Pads → Target | TCK, TMS, TDI reach the target's TAP state machine |
| 11 | Target → Pads | The target shifts TDO out on the falling TCK edge |
| 12 | Pads → Engine E0 | TDO passes the 2-FF synchronizer and is sampled into the shifter |
| 13 | Engine E0 → TX FIFO | One TDO byte per command is pushed |
| 14 | TX FIFO → Host link | The link sends it on engine 0's stream |
| 15 | Host link → RP2350 | H_TX carries the byte; debug.py rebuilds IDCODE or DR contents |

</details>

Sources: docs/spec/programs/jtag_ctrl.s header; docs/spec/programs/debug_design.md; host/debug.py; docs/07_protocols.md; docs/spec/pins.md section 5; setup steps: docs/02_architecture.md

### UART TX and RX (uart_tx.s on E0, uart_rx.s on E1)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/uart.dark.svg">
  <img alt="UART TX and RX (uart_tx.s on E0, uart_rx.s on E1)" src="03_protocols/uart.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from uart_tx.s + uart_rx.s and start host/examples/uart.py |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Engine | EXEC the init instructions and jmp entry, then RUN starts the engine(s) |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | PC → RP2350 | host/examples/uart.py sends text; one stream byte per character (two for 9 bits) |
| 6 | RP2350 → Host link | SEL 0, then the bytes; H_RDY low means the chip can take one more |
| 7 | Host link → RX FIFO E0 | Bytes queue in engine 0's input FIFO |
| 8 | RX FIFO → Engine E0 | Auto-pull at the word boundary: the next byte loads while the stop bit runs |
| 9 | Engine E0 → Pads | TXD follows the shifter's out tap, one bit per BIT clocks; optional CTS holds the next start bit |
| 10 | Pads → UART device | Idle-high 3.3 V line, LSB first (MSB and inverted line are options) |
| 11 | UART device → Pads | The partner's TX arrives on RXD |
| 12 | Pads → Engine E1 | Falling start edge re-times the bit timer; each bit sampled mid-period |
| 13 | Engine E1 → TX FIFO | Received byte pushed; event 1 framing error, event 2 parity error |
| 14 | TX FIFO → Host link | Sent on engine 1's stream |
| 15 | Host link → RP2350 | uart.py prints what came back |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Limits at 50 MHz | TX 4.5 Mbaud, RX 3.3 Mbaud 8N1 (program bounds). RS-485, LIN, DMX512, MIDI, IrDA use the same pads with uart_frm.s, uart_brk.s and related programs. |

</details>

Sources: docs/spec/programs/uart_tx.s and uart_rx.s headers; host/examples/uart.py; docs/07_protocols.md; docs/spec/pins.md section 5; setup steps: docs/02_architecture.md

### SPI controller (spi_ctrl.s on E0)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/spi_ctrl.dark.svg">
  <img alt="SPI controller (spi_ctrl.s on E0)" src="03_protocols/spi_ctrl.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from spi_ctrl.s and start host/examples/spi.py |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Engine | EXEC the init instructions and jmp entry, then RUN starts the engine(s) |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | PC → RP2350 | host/examples/spi.py builds a transfer |
| 6 | RP2350 → Host link | Stream: [n], then n words to send (n = 1–255) |
| 7 | Host link → RX FIFO E0 | Words queue in the 4-entry FIFO |
| 8 | RX FIFO → Engine E0 | Auto-pull loads the next word at each word boundary |
| 9 | Engine E0 → Pads | CS low (CSDLY setup), then SCK toggles while MOSI follows the shifter |
| 10 | Pads → Target | SCK, CS, MOSI reach the target; CPOL by pad invert |
| 11 | Target → Pads | The target drives MISO |
| 12 | Pads → Engine E0 | MISO sampled on the CPHA edge into the same shifter |
| 13 | Engine E0 → TX FIFO | Each word read back is pushed |
| 14 | TX FIFO → Host link | Engine 0's stream |
| 15 | Host link → RP2350 | n words return; CS rises after the last word |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Rates at 50 MHz | 6.25 MHz read/write, 8.3 MHz write-only, 12.5 MHz with the solo slot map. WL > 8 adds 3 words. NCS=4 adds open-drain chip selects on uio[4], uio[5], uio[6]. |

</details>

Sources: docs/spec/programs/spi_ctrl.s header; host/examples/spi.py; docs/07_protocols.md; docs/spec/pins.md section 5; setup steps: docs/02_architecture.md

### SPI target with a register table (spi_tgt.s on E0)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/spi_tgt.dark.svg">
  <img alt="SPI target with a register table (spi_tgt.s on E0)" src="03_protocols/spi_tgt.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from spi_tgt.s and start host/examples/spi.py |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Engine | EXEC the init instructions and jmp entry, then RUN starts the engine(s) |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | Host link → Arbiter | WRMEM writes the register table (the reply bytes) into free memory slots |
| 6 | Arbiter → Memory | Table words stored next to the program |
| 7 | Controller → Pads | The controller under test pulls CS low and starts SCK |
| 8 | Pads → Engine E0 | CS fall and SCK edges are the guards; MOSI shifts in the register address |
| 9 | Engine E0 → Arbiter | ld request: table address = base + register number |
| 10 | Memory → Engine E0 | The reply word comes back one clock after the grant |
| 11 | Engine E0 → Pads | MISO driven within 4 clk + pad of CS falling; released (Z) while CS is high |
| 12 | Pads → Controller | The controller reads the register value |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Timing rule | CS high ≥ 500 ns between transfers, first sampling edge ≥ 140 ns after CS falls, SCK ≤ 4 MHz (2 MHz is the requirement; about 6 MHz in the solo slot map). The host can rewrite the table while the bus is idle. |

</details>

Sources: docs/spec/programs/spi_tgt.s header; host/examples/spi.py; docs/07_protocols.md; docs/spec/pins.md section 5; setup steps: docs/02_architecture.md

### I2C controller (i2c_ctrl.s on E0)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/i2c_ctrl.dark.svg">
  <img alt="I2C controller (i2c_ctrl.s on E0)" src="03_protocols/i2c_ctrl.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from i2c_ctrl.s and start host/examples/i2c.py |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Engine | EXEC the init instructions and jmp entry, then RUN starts the engine(s) |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | PC → RP2350 | host/examples/i2c.py builds a transaction |
| 6 | RP2350 → Host link | Two bytes per step: flags (START, transfer, ninth bit, STOP) and data (0xFF to read) |
| 7 | Host link → RX FIFO E0 | Step pairs queue in the FIFO |
| 8 | RX FIFO → Engine E0 | The engine takes one step at a time |
| 9 | Engine E0 → Pads | Open drain: the pad is driven only to 0; a 1 releases it and the pull-up raises the line |
| 10 | Pads → Pull-ups → Target | SCL timing from TLOW and THIGH; the engine waits while the target holds SCL low |
| 11 | Target → SDA | The target pulls SDA for ACK and read data; the engine samples it at SCL high |
| 12 | Engine E0 → TX FIFO | Per byte: two bytes as sampled on the bus; event 3 if SCL was held past the deadline |
| 13 | TX FIFO → Host link | Engine 0's stream |
| 14 | Host link → RP2350 | i2c.py checks ACKs and read data |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Rates | 100 and 400 kHz; Fast-mode Plus controller 0.83 MHz. RECOV=1 adds bus recovery (up to 9 SCL pulses, then STOP). |

</details>

Sources: docs/spec/programs/i2c_ctrl.s header; host/examples/i2c.py; docs/07_protocols.md; docs/spec/pins.md section 5; setup steps: docs/02_architecture.md

### I2C target: Cleo plays the sensor (i2c_tgt.s on E0)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/i2c_tgt.dark.svg">
  <img alt="I2C target: Cleo plays the sensor (i2c_tgt.s on E0)" src="03_protocols/i2c_tgt.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from i2c_tgt.s and start your test script |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Engine | EXEC the init instructions and jmp entry, then RUN starts the engine(s) |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | PC → RP2350 | Your test script picks the sensor's address and the values or fault to return |
| 6 | Controller → Pull-ups | The SoC's I2C peripheral sends START and the address |
| 7 | Pull-ups → Pads | SCL and SDA arrive at the open-drain pads |
| 8 | Pads → Engine E0 | The engine shifts in the address on SCL rising, ACKs its own address by pulling SDA low |
| 9 | Engine E0 → TX FIFO | Address byte, then any register byte written by the controller |
| 10 | TX FIFO → Host link | Engine 0's stream |
| 11 | Host link → RP2350 | The script sees which register the driver asked for |
| 12 | RP2350 → Host link | The reply bytes for the read |
| 13 | Host link → RX FIFO E0 | Meanwhile SCL is held low (clock stretching) until they arrive |
| 14 | RX FIFO → Engine E0 | The engine releases SCL and shifts the byte out |
| 15 | Engine E0 → Pads | SDA driven low for 0 bits, released for 1 bits |
| 16 | Pads → Controller | The driver receives the value, or the fault you chose |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Fault build | -D FAULTS=1 adds a fault word per engine: NACK chosen ACK slots, stretch SCL, ignore its address, or hold SDA low. Options: TEN (10-bit address), GC (general call), PEC (SMBus CRC). |

</details>

Sources: docs/spec/programs/i2c_tgt.s header; docs/spec/programs/i2c_options_design.md; docs/spec/programs/fault_design.md; docs/07_protocols.md; docs/spec/pins.md section 5; setup steps: docs/02_architecture.md

### SWD host (swd_host.s on E0)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/swd_host.dark.svg">
  <img alt="SWD host (swd_host.s on E0)" src="03_protocols/swd_host.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from swd_host.s and start host/debug.py |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Engine | EXEC the init instructions and jmp entry, then RUN starts the engine(s) |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | PC → RP2350 | host/debug.py swd_xfer, swd_line_reset, swd_jtag_to_swd, swd_targetsel |
| 6 | RP2350 → Host link | Request byte (+ 4 data bytes and parity for writes), or a raw header and data byte |
| 7 | Host link → RX FIFO E0 | Queued for engine 0 |
| 8 | RX FIFO → Engine E0 | The engine builds the 8-bit request |
| 9 | Engine E0 → Pads | SWDIO driven for the request, released for turnaround |
| 10 | Pads → Target | SWCLK clocks the target's debug port |
| 11 | Target → SWDIO | The target drives the 3-bit ACK and, for reads, 32 data bits and parity |
| 12 | Engine E0 → TX FIFO | ACK byte (+ 4 data bytes and parity for OK reads) |
| 13 | TX FIFO → Host link | Engine 0's stream |
| 14 | Host link → RP2350 | debug.py checks the ACK and parity |

</details>

Sources: docs/spec/programs/swd_host.s header; docs/spec/programs/debug_design.md; host/debug.py; docs/07_protocols.md; docs/spec/pins.md section 5; setup steps: docs/02_architecture.md

### MDIO station, clause 22 and 45 (mdio_ctrl.s on E0)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/mdio_ctrl.dark.svg">
  <img alt="MDIO station, clause 22 and 45 (mdio_ctrl.s on E0)" src="03_protocols/mdio_ctrl.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from mdio_ctrl.s and start host/eth.py |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Engine | EXEC the init instructions and jmp entry, then RUN starts the engine(s) |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | PC → RP2350 | host/eth.py c22_read, c22_write, c45_* build the frame |
| 6 | RP2350 → Host link | Header 2 bytes (+ 2 data bytes for writes) |
| 7 | Host link → RX FIFO E0 | Queued for engine 0 |
| 8 | RX FIFO → Engine E0 | The engine loads the header |
| 9 | Engine E0 → Pads | Optional 32-bit preamble, then start, opcode, PHY and register address |
| 10 | Pads → PHY | MDC clocks the PHY (2.5 MHz as written, 8.3 MHz max) |
| 11 | PHY → MDIO | After turnaround the PHY drives 16 data bits |
| 12 | Engine E0 → TX FIFO | Read data, 2 bytes; event 1 NOPHY if no PHY answered |
| 13 | TX FIFO → Host link | Engine 0's stream |
| 14 | Host link → RP2350 | eth.py mdio_parse returns the register value |

</details>

Sources: docs/spec/programs/mdio_ctrl.s header; docs/spec/programs/eth_design.md; host/eth.py; docs/07_protocols.md; docs/spec/pins.md section 5; setup steps: docs/02_architecture.md

### CAN 2.0A/B node with a transceiver (can2b.s, XCVR=1)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/can.dark.svg">
  <img alt="CAN 2.0A/B node with a transceiver (can2b.s, XCVR=1)" src="03_protocols/can.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from can2b.s and start host/examples/can.py |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Engine | EXEC the init instructions and jmp entry, then RUN starts the engine(s) |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | PC → RP2350 | host/examples/can.py queues a frame (29-bit ID: first byte \| 0x80) |
| 6 | RP2350 → Host link | Frame bytes on engine 0's stream |
| 7 | Host link → RX FIFO E0 | Queued for the TX engine |
| 8 | RX FIFO → Engine E0 | Waits for bus idle (11 recessive bits) |
| 9 | Engine E0 → Pads | SOF, ID, control, data, CRC-15 with stuff bits; loses arbitration cleanly |
| 10 | Pads → Transceiver | 3.3 V logic TXD |
| 11 | Transceiver ↔ Bus | CANH and CANL; the bus level comes back on RXD |
| 12 | Transceiver → Pads | Every node, Cleo included, hears the bus |
| 13 | Pads → Engine E1 | Hard sync on SOF, resync with SJW, sample at SPP; destuff and check |
| 14 | Engine E1 → TX FIFO | Header (3 or 6 bytes), data, event: 1 good, 2 CRC, 3 stuff, 4 form |
| 15 | TX FIFO → Host link | Engine 1's stream |
| 16 | Host link → RP2350 | can.py decodes the frame |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Without a transceiver | Bench build: one open-drain wire on uio[4] with a 2.2 kΩ pull-up, the RP2350 as the other node. LISTEN=1 runs E1 alone and drives no pad. The ACK slot is driven by E0 from E1's result. |

</details>

Sources: docs/spec/programs/can2b.s header; docs/spec/programs/can_design.md; host/examples/can.py; docs/07_protocols.md; docs/spec/pins.md section 5; setup steps: docs/02_architecture.md

### WS2812 / SK6812 LEDs (ws2812.s on E0)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/ws2812.dark.svg">
  <img alt="WS2812 / SK6812 LEDs (ws2812.s on E0)" src="03_protocols/ws2812.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from ws2812.s and start host/examples/ws2812.py |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Engine | EXEC the init instructions and jmp entry, then RUN starts the engine(s) |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | PC → RP2350 | host/examples/ws2812.py builds the colours |
| 6 | RP2350 → Host link | 3 bytes per LED (G, R, B) as one burst; 4 with QUAD=1 |
| 7 | Host link → RX FIFO E0 | Bytes stream in faster than the LEDs use them |
| 8 | RX FIFO → Engine E0 | Auto-pull at each byte boundary, no gap between bytes |
| 9 | Engine E0 → Pads | The bit timer shapes every pulse |
| 10 | Pads → Buffer | 3.3 V data, 330 Ω series resistor |
| 11 | Buffer → LED strip | 5 V data; each LED takes 24 bits and passes the rest on; a pause ≥ 280 µs latches |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | SK6812 | QUAD=1: 10 words, bit 1.2 µs, high 0.30 or 0.60 µs, 4 bytes per RGBW LED, a pause ≥ 80 µs latches. |
| i | Short strips | A few LEDs run straight from the 3.3 V pad without the buffer. |

</details>

Sources: docs/spec/programs/ws2812.s header; docs/spec/programs/extras_design.md (SK6812); host/examples/ws2812.py; docs/07_protocols.md; docs/spec/pins.md section 5; setup steps: docs/02_architecture.md

### Manchester TX and RX (manchester.s: TX on E0, RX on E1)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/manchester.dark.svg">
  <img alt="Manchester TX and RX (manchester.s: TX on E0, RX on E1)" src="03_protocols/manchester.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from manchester.s and start host/examples/manchester.py |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Engine | EXEC the init instructions and jmp entry, then RUN starts the engine(s) |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | PC → RP2350 | host/examples/manchester.py |
| 6 | RP2350 → Host link | TX bytes, sent MSB first without gaps |
| 7 | Host link → RX FIFO E0 | Queued for the TX engine |
| 8 | RX FIFO → Engine E0 | Auto-pull per byte |
| 9 | Engine E0 → Pads | Transition in every bit centre; pad invert picks the other convention |
| 10 | Pads → Peer | Self-clocked line, no separate clock |
| 11 | Peer → Pads | The peer's line arrives on RX |
| 12 | Pads → Engine E1 | Locks on each mid-bit edge and samples 3/4 bit later; CVCHK flags code violations |
| 13 | Engine E1 → TX FIFO | Bytes after the SFD; event 4 = end of frame or code violation |
| 14 | TX FIFO → Host link | Engine 1's stream |
| 15 | Host link → RP2350 | manchester.py compares what came back |

</details>

Sources: docs/spec/programs/manchester.s header; host/examples/manchester.py; docs/07_protocols.md; docs/spec/pins.md section 5; setup steps: docs/02_architecture.md

### USB 2.0 low-speed device (usb_ls.s: TX on E0, RX on E1)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/usb_ls.dark.svg">
  <img alt="USB 2.0 low-speed device (usb_ls.s: TX on E0, RX on E1)" src="03_protocols/usb_ls.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from usb_ls.s and start host/examples/usb_hid.py |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Engine | EXEC the init instructions and jmp entry, then RUN starts the engine(s) |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | PC → RP2350 | host/examples/usb_hid.py; clk must be 48 MHz (32 clk per bit) |
| 6 | USB host → Pmod → Pads | The PC sends SETUP or IN tokens and data on D+ / D− |
| 7 | Pads → Engine E1 | E1 resyncs on every NRZI edge, removes stuff bits, checks CRC-16 |
| 8 | Engine E1 → TX FIFO | DATA PID, payload, CRC, token PID + event 1 (OK) or 2 (CRC error) |
| 9 | TX FIFO → Host link | Engine 1's stream |
| 10 | Host link → RP2350 | usb_hid.py decodes the request (GET_DESCRIPTOR, SET_ADDRESS, ...) |
| 11 | RP2350 → Host link | WRMEM the reply into the IN buffer and the token keys |
| 12 | Host link → Arbiter → Memory | Written in free slots, never delaying an engine |
| 13 | Memory → Engine E0 | On the next IN token E0 reads the IN buffer |
| 14 | Engine E0 → Pads | SYNC, PID, data, CRC-16, EOP (2 bits SE0 + J), about 3 bit times after the token (USB allows 6.5) |
| 15 | Pads → USB host | The PC ACKs; E1 sees it and sends event 3 to the RP2350 |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Rule | No host command with a reply while the bus is active: a reply holds the chip → host link and the 4-entry FIFO would overflow. Line levels are read on the RP2350's own GPIOs instead. |

</details>

Sources: docs/spec/programs/usb_ls.s header; docs/spec/programs/usb_ls_design.md; host/examples/usb_hid.py; docs/07_protocols.md; docs/spec/pins.md section 5; setup steps: docs/02_architecture.md

### 10BASE-T transmit (eth_tx.s on E0, fed from memory by jspe_feed)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/eth_tx.dark.svg">
  <img alt="10BASE-T transmit (eth_tx.s on E0, fed from memory by jspe_feed)" src="03_protocols/eth_tx.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from eth_tx.s and start host/eth.py |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Engine | EXEC the init instructions and jmp entry, then RUN starts the engine(s) |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | PC → RP2350 | host/eth.py etx_send builds the frame: MACs, EtherType, payload |
| 6 | RP2350 → Host link | WRMEM the frame to FBUF, then write FADDR, FLEN, FEED |
| 7 | Host link → Arbiter → Memory | Frame words land in free memory slots |
| 8 | Arbiter → Feeder | jspe_feed reads FLEN bytes from FADDR, one free slot at a time |
| 9 | Feeder → RX FIFO E0 | Bytes go straight into engine 0's input FIFO, no host link bandwidth used |
| 10 | RX FIFO → Engine E0 | Auto-pull per byte; preamble and SFD come from the program |
| 11 | Engine E0 → Pads | Manchester half-bits of 50 ns on TXP, the inverse on TXN; both released when idle |
| 12 | Pads → Pmod | Line driver and resistor network make the differential signal |
| 13 | Pmod → Partner | Magnetics couple it onto pins 1, 2 of the RJ45; FEED done flag tells the host |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Clock and status | 10BASE-T runs at clk = 40 MHz. The FCS (CRC-32) is in the frame written by the host. Simulation only; the analog Pmod is unbuilt. |

</details>

Sources: docs/spec/programs/eth_tx.s header; docs/spec/programs/eth_design.md; docs/18_wiring.md; host/eth.py; docs/07_protocols.md; docs/spec/pins.md section 5; setup steps: docs/02_architecture.md

### 10BASE-T receive (hardware block jspe_eth_rx, frames into a memory ring)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/eth_rx.dark.svg">
  <img alt="10BASE-T receive (hardware block jspe_eth_rx, frames into a memory ring)" src="03_protocols/eth_rx.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Start host/eth.py; the image holds pad settings and the receiver registers |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Receiver | ERXB and ERXS set ring base and slot size; ERXCFG en = 1 and the rxg flag index |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | PC → RP2350 | host/eth.py waits for frames (eth_arp.py answers ARP) |
| 6 | Partner → Pmod | Manchester on RJ45 pins 3, 6 through the RX magnetics |
| 7 | Pmod → Pads | Termination, bias, comparator with hysteresis: a 3.3 V CMOS level, idle low |
| 8 | Pads → Receiver | Sampled at both clock edges: 8 samples per bit at clk = 40 MHz; squelch needs 16 good edges, the DPLL locks, SFD found, CRC-32 checked |
| 9 | Receiver → Arbiter | Frame bytes, then a status word, written into the next ring slot in free memory slots |
| 10 | Arbiter → Memory | Ring at words 294–421; the signal flag rxg is set one clock after the status write |
| 11 | RP2350 → Host link | The host sees rxg (RDREG SIG) and ERXST, then sends RDMEM for the slot |
| 12 | Host link → Arbiter | The host leg reads in slots no engine uses |
| 13 | Memory → Arbiter → Link | Status word and frame words |
| 14 | Host link → RP2350 | Reply ESC 0xC1 + data; ERXCMD clears rxg |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Without an engine | Reception is a fixed hardware block: no engine, no FIFO. Engines can still wait on rxg as a pin. Simulation only; the analog Pmod is unbuilt. |

</details>

Sources: docs/spec/eth_rx.md; docs/spec/programs/rx_ring.inc; docs/spec/memmap.md; docs/18_wiring.md; host/eth.py; docs/07_protocols.md; docs/spec/pins.md section 5; setup steps: docs/02_architecture.md

### 10BASE-T on Cleo: transmit is a program, receive has dedicated RTL

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/ethernet_10baset.dark.svg">
  <img alt="10BASE-T on Cleo: transmit is a program, receive has dedicated RTL" src="03_protocols/ethernet_10baset.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**TX: a program**

| Step | Where | What happens |
|---|---|---|
| 1 | RP2350 → Host link | etx_send builds the frame: preamble, SFD, addresses, payload and FCS (the CRC-32; crc32.s can also compute it on an engine) |
| 2 | Host link → SRAM | The frame goes into the TX frame buffer |
| 3 | Host link → Feeder | Start address, length and target engine: registers FADDR, FLEN, FEED |
| 4 | SRAM → Feeder | One read per 16-bit word, in memory slots nobody else uses |
| 5 | Feeder → Engine E0 | Bytes into the engine's input FIFO, two for each word |
| 6 | Engine E0 → TXP, TXN | eth_tx.s sends Manchester, 2 clocks per half-bit; TXN is the same logical pin, inverted by the pad settings. Between frames it sends link pulses and releases both pins |
| 7 | TXP, TXN → TX network | 3.3 V logic levels to the line driver and its resistors |
| 8 | TX network → RJ45 | Through the transformer in the jack |
| 9 | RJ45 → Link partner | Transmit pair of the cable, 10 Mbit/s |
| 10 | Feeder → Flags | Sets a flag when the last byte is in the engine's FIFO |

**RX: dedicated blocks**

| Step | Where | What happens |
|---|---|---|
| 11 | Host link → Frame writer | Once, before the first frame: ring address, slot size, number of slots, flag, enable (ERX registers) |
| 12 | Link partner → RJ45 | Receive pair of the cable |
| 13 | RJ45 → RX line receiver | Transformer, termination and bias, then a comparator with hysteresis |
| 14 | RX line receiver → RXD | 3.3 V logic level, low when the line is idle |
| 15 | RXD → Edge sampler | Samples the pin at the falling clock edge |
| 16 | RXD → Input sync | Samples the same pin at the rising clock edge, in the synchronizer all inputs use |
| 17 | Edge sampler → Clock recovery | First of the two samples per clock |
| 18 | Input sync → Clock recovery | Second sample: together 8 samples per bit |
| 19 | Clock recovery → Frame writer | Squelch waits for a clean preamble, the DPLL follows the bit clock, the SFD starts the frame; then one data bit at a time |
| 20 | Clock recovery → CRC-32 check | The same bits, FCS included |
| 21 | CRC-32 check → Frame writer | A good frame leaves a fixed remainder |
| 22 | Frame writer → SRAM | Bits packed into bytes and 16-bit words, written to the next slot of the ring; last the status word: length, CRC ok, errors. A slot still in use drops the frame |
| 23 | Frame writer → Flags | Sets a flag when a frame is stored |
| 24 | Flags → Host link | The host can poll this flag, or read the status word in memory as erx_recv does |
| 25 | SRAM → Host link | The host reads status and frame, then clears the status word to free the slot |
| 26 | Host link → RP2350 | erx_recv returns the frame; ARP and UDP are host software |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Not drawn | The arbiter between the memory and its users (host link first, then receiver, then feeder), the output flip-flops of the pads, and the loopback from TXP to the receiver for tests |

</details>

Sources: src/jspe_eth_smp.v; src/jspe_eth_rx.v; src/jspe_eth_dpll.v; src/jspe_eth_crc.v; src/jspe_feed.v; src/jspe_link.v; docs/spec/programs/eth_tx.s; host/eth.py; docs/18_wiring.md

### Ethernet Pmod: the analog parts between Cleo and the RJ45 jack

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/eth_pmod.dark.svg">
  <img alt="Ethernet Pmod: the analog parts between Cleo and the RJ45 jack" src="03_protocols/eth_pmod.light.svg">
</picture>

- Nothing here has been built; amplitudes are calculated in docs/18_wiring.md 8.3 and 8.4.

<details><summary>Steps as a table</summary>

**Transmit**

| Step | Where | What happens |
|---|---|---|
| 1 | TXP, TXN → U4, U5 → U1 | Two complementary 3.3 V levels. Between frames and link pulses Cleo releases both pins, and R10 and R11 pull them low. The Schmitt buffers U4 and U5 make that slow edge fast enough for the line driver U1 |
| 2 | U1 → R1 to R4 | Two gates in parallel per leg, so the chip's pads carry no line current |
| 3 | R1 to R4 → C1, C2 | 15 Ω each. The resistors set the source resistance and with it the amplitude on the line |
| 4 | C1, C2 → TX transformer | No DC: a pin that is stuck cannot short the driver through the winding |
| 5 | TX transformer → RJ45 | 2.45 V peak on the pair at pins 1 and 2 with typical parts; the standard asks for 2.2 to 2.8 V |

**Receive**

| Step | Where | What happens |
|---|---|---|
| 6 | RJ45 → RX transformer | The partner's signal at pins 3 and 6: 0.585 V peak at least after 100 m, about 2.5 V on a short cable |
| 7 | RX transformer → R5, R6 | RD+ and RD−, terminated with 100 Ω |
| 8 | Bias → R5, R6, RX transformer | 1.65 V at the midpoint and the centre tap, so the signal sits in the middle of the supply |
| 9 | R5, R6 → resistor network | The network sets the window: high above +400 mV, low below +130 mV |
| 10 | Resistor network → U2 | Difference of the pair to a logic level |
| 11 | U2 → R9 → RXD | 3.3 V logic level; Cleo samples it on both edges of 40 MHz |

</details>

Sources: docs/18_wiring.md section 8.

### How a protocol runs on Cleo (any program, any engine)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/how_a_protocol_runs.dark.svg">
  <img alt="How a protocol runs on Cleo (any program, any engine)" src="03_protocols/how_a_protocol_runs.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from the protocol program (.s) and start its host script |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Engine | EXEC the init instructions and jmp entry, then RUN starts the engine(s) |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | PC → RP2350 | The host script prepares what to send: bytes, words, commands |
| 6 | RP2350 → Host link | SEL e, then the stream bytes; H_RDY high means wait |
| 7 | Host link → RX FIFO | Each engine has its own 4-entry input FIFO |
| 8 | RX FIFO → Engine | pull, or auto-pull at the word boundary |
| 9 | Memory → Engine | The next guarded instruction is fetched in the engine's own memory slot |
| 10 | Engine → Pads | When the guard fires, the pin changes in that clock; pads are registered |
| 11 | Pads → External parts → Device | Plain 3.3 V logic, or through pull-ups, a transceiver or a level shifter |
| 12 | Device → External parts → Pads | The device answers or sends on its own |
| 13 | Pads → Engine | 2-FF synchronizer; the armed guard reacts 3–4 clk after the pad edge |
| 14 | Engine → TX FIFO | Received bytes, and events (bit 8) such as errors or frame ends |
| 15 | TX FIFO → Host link | ESC e announces the engine's stream, then its bytes |
| 16 | Host link → RP2350 | host/jspe.py splits the streams per engine |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Per protocol | Three things change: the program (.s file and -D options), the pads (PAD owner, pin, open drain, invert) and the external parts (docs/spec/pins.md section 5). |
| i | Which program | Every program and its pads: the program index in diagrams/README.md (130 rows of docs/07_protocols.md). |
| i | Status | All programs run in simulation (ISS, RTL); nothing has run on silicon. |

</details>

Sources: docs/02_architecture.md; host/jspe.py; docs/07_protocols.md; docs/07_protocols.md; docs/spec/pins.md section 5; setup steps: docs/02_architecture.md

### Bridge UART RX → SPI controller TX (bridge_uart_spi.s on E1 and E0)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/bridge_uart_spi.dark.svg">
  <img alt="Bridge UART RX → SPI controller TX (bridge_uart_spi.s on E1 and E0)" src="03_protocols/bridge_uart_spi.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from bridge_uart_spi.s and start host/examples/bridge.py |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Engine | EXEC the 31 init instructions and jmp entry, then RUN starts E0 and E1; the image loads every ring slot free (bit 15 = 1) |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | UART sender → Pads | 8N1 at UBIT clk per bit: up to 3.57 Mbaud (UBIT 14) with senders at −2 %, 0, +2 % |
| 6 | Pads → Engine E1 | Start edge, then mid-bit samples; RXD is an input (RXPIN), no pad is driven |
| 7 | Engine E1 → Arbiter | st the byte into ring slot WP; bit 15 = 0 marks the slot full. Slot still full: the byte is dropped (overrun) |
| 8 | Arbiter → Memory | Ring of 32 words at 480–511 (BR_RING, docs/spec/memmap.md) |
| 9 | Engine E1 → Engine E0 | sset #0 sets flag G0; E0 waits on G0 as a pin (BIND source 16, @c0) |
| 10 | Engine E0 → Arbiter | ld slot RP, then st the wrap mask to free it; ring empty: sclr #0 and wait for G0 again |
| 11 | Memory → Engine E0 | The byte comes back one clock after the grant |
| 12 | Engine E0 → Pads | CS low, 8 SCK periods of BIT clk with MOSI, CS high ≥ CSDLY clk between bytes |
| 13 | Pads → SPI target | One byte per CS; MISO is not read |
| 14 | Engine E1 → TX FIFO | Events only: 1 framing error (byte still forwarded), 2 overrun (byte dropped) |
| 15 | TX FIFO → Host link | Engine 1's stream |
| 16 | Host link → RP2350 | host/examples/bridge.py (BRIDGE = "uart_spi") prints the events; the data never reach it |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Rate | SPI byte period P = 9·BIT + 3·CSDLY + 36 clk; no drop while P ≤ 10·UBIT (BIT ≤ 6 at 3.57 Mbaud). A slower SPI side drops bytes once the ring fills: first drop near byte 307, 117, 68 at BIT 8, 12, 20. |
| i | Status | ISS and RTL in lockstep: sw/tests/test_bridge.py (ISS), test/test_bridge.py (RTL); scenarios/bridge_uart_spi.yaml runs on the ISS; not run on hardware. |

</details>

Sources: docs/spec/programs/bridge_uart_spi.s header; docs/spec/programs/bridge_design.md; docs/spec/memmap.md; host/examples/bridge.py; docs/07_protocols.md; docs/spec/pins.md section 5; setup steps: docs/02_architecture.md

### Bridge I2C target write → UART TX (bridge_i2c_uart.s on E0 and E1)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/bridge_i2c_uart.dark.svg">
  <img alt="Bridge I2C target write → UART TX (bridge_i2c_uart.s on E0 and E1)" src="03_protocols/bridge_i2c_uart.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from bridge_i2c_uart.s and start host/examples/bridge.py |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Engine | EXEC the init instructions and jmp entry, then RUN starts E0 and E1; after that the host only watches |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | I2C controller → Pull-ups | START, then the 7-bit address ADDR with R/W = 0 and the data bytes |
| 6 | Pads → Engine E0 | Own address with a write: every byte is ACKed; a read or another address gets no ACK |
| 7 | Engine E0 → Arbiter | st the byte into the mailbox |
| 8 | Arbiter → Memory | One word at 479 (BR_MBOX, docs/spec/memmap.md) |
| 9 | Engine E0 ↔ Engine E1 | sset #0: G0 = mailbox full. E1 waits on it; only E0 sets it, only E1 clears it |
| 10 | Engine E1 → Arbiter | ld the mailbox, then sclr #0 empties it |
| 11 | Memory → Engine E1 | The byte comes back one clock after the grant |
| 12 | Engine E1 → Pads | Start bit as soon as the mailbox fills, 8 data bits, stop bit ≥ UBIT |
| 13 | Pads → UART receiver | Idle-high 3.3 V line |
| 14 | Engine E0 → Pads | Back-pressure: after the ACK, SCL is held low until the mailbox is empty (3 275 clk at UBIT 434) |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Rate | 38.8 kB/s at 400 kHz, 9.96 kB/s at 100 kHz (12-byte writes with START, address, STOP; UBIT 50). SMBus: each stretch < 25 ms needs > 400 baud; 32 bytes in 25 ms need > 13 kbaud. |
| i | Status | ISS and RTL in lockstep: sw/tests/test_bridge.py (ISS), test/test_bridge.py (RTL); host/examples/bridge.py BRIDGE = "i2c_uart" not run on hardware. |

</details>

Sources: docs/spec/programs/bridge_i2c_uart.s header; docs/spec/programs/bridge_design.md; docs/spec/memmap.md; host/examples/bridge.py; docs/07_protocols.md; docs/spec/pins.md section 5; setup steps: docs/02_architecture.md

### SPI monitor: two engines listen, no pad is driven (spi_mon.s on E0 and E1)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/monitor.dark.svg">
  <img alt="SPI monitor: two engines listen, no pad is driven (spi_mon.s on E0 and E1)" src="03_protocols/monitor.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from spi_mon.s and start host/monitor.py |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | Nothing written: the program has no .pad, so every pad keeps enable = 0 (formal: a_mon, the pad drives nothing) |
| 4 | Host link → Engine | EXEC the init (BIND: SCK, CS and the data pin of each engine), then RUN starts both engines |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | SPI bus → Pads | The controller clocks SCK with CS low; MOSI from the controller, MISO from the target |
| 6 | Pads → Engine E0 | 2-FF synchronizer; MOSI sampled when the SCK edge is seen (modes 0, 3; MODE12 = 1 for 1, 2) |
| 7 | Pads → Engine E1 | The same code samples MISO; SCK and CS reach E1 through its own BIND |
| 8 | Engine E0 → TX FIFO E0 | evt 1 CS fall, MOSI bytes MSB first, evt 2 CS rise; evt 3 cut mid-byte, evt 63 LOST |
| 9 | Engine E1 → TX FIFO E1 | MISO bytes: the n-th pairs with the n-th MOSI byte |
| 10 | TX FIFOs → Host link | Both streams, each announced by ESC e |
| 11 | Host link → RP2350 | host/monitor.py spi() rebuilds the frames: start, end, mosi, miso, lost |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Rates | SCK 12.5 MHz in simulation (bench ≤ 8 MHz until measured). The host link sets the sustained rate: SCK ≤ 830 kHz at B = 16, ≤ 3.3 MHz with the PIO link; faster traffic is lossless in bursts, then evt 63 LOST. |
| i | Other monitors | uart_mon.s (two lines on two engines), i2c_mon.s, usb_sniff.s, i2c_busw.s, can2b.s LISTEN=1: the same shape, inputs only. |
| i | Status | ISS and RTL in lockstep (test/test_monitor.py, sw/tests/test_mon1.py); not run on hardware. |

</details>

Sources: docs/spec/programs/spi_mon.s header; docs/spec/programs/monitor_design.md; formal/RESULTS.md (a_mon); host/monitor.py; docs/07_protocols.md; docs/spec/pins.md section 5; setup steps: docs/02_architecture.md

### Fault injection: a fault word per engine, written by the host, read by the engine (uart_tx.s FAULTS=1)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/fault_injection.dark.svg">
  <img alt="Fault injection: a fault word per engine, written by the host, read by the engine (uart_tx.s FAULTS=1)" src="03_protocols/fault_injection.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from uart_tx.s (-D FAULTS=1) and uart_rx.s and start host/fault.py |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Engine | EXEC the init instructions and jmp entry, then RUN starts the engine(s) |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | PC → RP2350 | host/fault.py campaign(seed 2026): 6 of 24 characters get a parity, stop-bit-0 or break fault; the same seed gives the same list |
| 6 | RP2350 → Host link | Between characters: WRMEM one word ARMED[15] TYPE[14:12] POS[11:8] ARG[7:0]; fault.py refuses undefined TYPEs |
| 7 | Host link → Arbiter | The write uses a free memory slot |
| 8 | Arbiter → Memory | FAULT_W + engine: words 475–478, one per engine (docs/spec/memmap.md) |
| 9 | Host link → RX FIFO E0 | The next character on engine 0's stream, 8E1 at 1 Mbaud |
| 10 | Engine E0 → Arbiter | In every start bit: ld the fault word |
| 11 | Memory → Engine E0 | ARMED: TYPE 1 inverts the parity bit, 2 sends stop bit 0, 3 holds the line low ARG bits; then st 0: it fires once |
| 12 | Engine E0 → Pads | The character, with the fault, on TXD |
| 13 | Pads → Jumper → Pads | uo_out[0] back to ui_in[7] |
| 14 | Pads → Engine E1 | uart_rx.s samples start, data, parity and stop |
| 15 | Engine E1 → TX FIFO | Parity fault → event 2, stop 0 → event 1, break → 0x00 + event 1 |
| 16 | TX FIFO → Host link | Engine 1's stream |
| 17 | Host link → RP2350 | Every fault must show up exactly once, at its character (scenarios/fault_campaign_uart.yaml) |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Other programs | Same word, other faults: i2c_tgt.s NACK, longer stretch, not addressed, SDA low; spi_tgt.s XOR mask or bit slip on a response byte; can.s CRC error. Hot-unplug needs no program: PAD enable = 0. |
| i | Cost | uart_tx.s FAULTS=1: 29 words + the fault word, BIT ≥ 46 clk (≤ 1.08 Mbaud); default images are byte-identical. |
| i | Status | Simulation: ISS, and the UART faults also RTL in lockstep; not run against a real device. |

</details>

Sources: docs/spec/programs/fault_design.md; docs/spec/programs/uart_tx.s header; host/fault.py; scenarios/fault_campaign_uart.yaml; docs/07_protocols.md; docs/spec/pins.md section 5; setup steps: docs/02_architecture.md

### Data in program memory: tables, buffers, rings and the feeder

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="03_protocols/memory_data.dark.svg">
  <img alt="Data in program memory: tables, buffers, rings and the feeder" src="03_protocols/memory_data.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Setup (once per load)**

| Step | Where | What happens |
|---|---|---|
| 1 | PC → RP2350 | Copy the image built by jspe_asm.py from the program and start its host script |
| 2 | RP2350 → Host link | SYNC (reply ID 0x4A10), then load(): CLK check, RST, register records, program words with read-back |
| 3 | Host link → Pads | PAD registers: owner engine, logical pin, open-drain, invert; enable is written last |
| 4 | Host link → Engine | EXEC the init instructions and jmp entry, then RUN starts the engine(s) |

**Operation**

| Step | Where | What happens |
|---|---|---|
| 5 | RP2350 → Host link | WRMEM: register maps, reply data, frames, fault words; RDMEM to read back |
| 6 | Host link → Arbiter | Host accesses take free slots only; each engine keeps its own slot |
| 7 | Arbiter → Memory | Into the program's region: a fixed region of the chip-wide map, or a per-image region below MEM_DATA (.reserve) |
| 8 | Engine E0 → Arbiter | ld / st in the engine's slot: look up a register, store a received byte, advance a ring pointer |
| 9 | Memory → Engine E0 | The word one clock after the grant |
| 10 | Engine E0 → Pads | The reply on the wire comes from memory (EEPROM read, register value, PHY register) |
| 11 | Pads → Engine E0 | Written data the engine stores (EEPROM page write, register write) |
| 12 | Arbiter → Feeder | jspe_feed reads FLEN bytes from FADDR after the host writes FEED, in free slots |
| 13 | Feeder → RX FIFO E0 | Bytes straight into the engine's input FIFO, no host link bandwidth (eth_tx.s) |
| 14 | Memory → Arbiter | RDMEM reply: what the engine stored, a ring slot or the 10BASE-T RX ring |
| 15 | Host link → RP2350 | The host sees the data without stopping the engine |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Per-image regions | Below MEM_DATA = 422, sized by -D TOP and the options: i2c_eeprom 158–421, spi_flash 277–421, 10BASE-T RX ring 294–421, spi_mwt 320–383, i2c_regs 358–421, eth_tx.s frame buffer FBUF; the assembler rejects overlaps. |
| i | Programs | Index rows drawn here: lin_resp, spi_3wt, spi_mwt, spi_flash, i2c_eeprom, i2c_regs, mii_tx, mdio_phy, swd_dp, em4100. |
| i | Status | Simulation (ISS, RTL); nothing on silicon. |

</details>

Sources: docs/spec/memmap.md; headers of i2c_eeprom.s, i2c_regs.s, spi_flash.s, lin_resp.s, eth_tx.s; docs/spec/programs/rx_ring.inc; docs/07_protocols.md; docs/spec/pins.md section 5; setup steps: docs/02_architecture.md

### 1 · Lint and structure: Verilator and yosys read every RTL file

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="04_verification/v01_lint.dark.svg">
  <img alt="1 · Lint and structure: Verilator and yosys read every RTL file" src="04_verification/v01_lint.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Lint**

| Step | Where | What happens |
|---|---|---|
| 1 | src/ → Verilator | make lint: every file in src/ with the top module, the SRAM build; make lint MEM=flop for the flop fallback |
| 2 | Verilator → lint.log | -Wall, every warning except DECLFILENAME |
| 3 | lint.log → verdict | Verilator's non-zero exit fails the target; the first 20 messages are printed |

**Structure**

| Step | Where | What happens |
|---|---|---|
| 4 | src/ → yosys | make struct: read src/*.v, hierarchy -check, proc, flatten; SRAM build with the macro black-boxed, and MEM=flop |
| 5 | yosys → struct.log | check -assert (combinational loops, multiple or missing drivers) and select -assert-none on latch cells |
| 6 | struct.log → verdict | Any problem fails the target: 0 problems, 0 latches in both builds (D547) |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Proves | No lint or style warnings; no combinational loops, no multiple or missing drivers, no latches. |
| i | Does not prove | Anything about behaviour: both are static checks of the source text. |
| i | Where | make check runs both on a PC; CI's verify workflow runs make struct in its formal job (D547). |

</details>

Sources: docs/10_verification.md section 2 (lint, structure row); Makefile targets lint, struct and check; .github/workflows/verify.yaml; D547

### 2 · One ISA source: isa.yaml generates every encoding

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="04_verification/v02_isa_source.dark.svg">
  <img alt="2 · One ISA source: isa.yaml generates every encoding" src="04_verification/v02_isa_source.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Generate**

| Step | Where | What happens |
|---|---|---|
| 1 | isa.yaml → gen_isa.py | One machine-readable file holds every instruction field, opcode and encoding |
| 2 | gen_isa.py → generated files | sw/isa_def.py, src/jspe_isa.vh and formal/jspe_fv_isa.vh, each marked: generated, do not edit |

**Check**

| Step | Where | What happens |
|---|---|---|
| 3 | Generated → --check | --check regenerates all three and compares them with the committed files |
| 4 | Inside --check | It also self-checks the encoding; sw/tests/test_toolchain.py asserts "67 instructions, 3416 undefined words, 0 errors" |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Proves | The assembler, the ISS, the RTL and the formal properties use the same encodings. |
| i | Does not prove | That the encodings mean what the spec says: that is the job of the ISS tests, lockstep and formal. |

</details>

Sources: docs/10_verification.md section 2 (ISA consistency); sw/gen_isa.py; sw/tests/test_toolchain.py

### 3 · ISS and toolchain tests: all 112 programs against independent bus models

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="04_verification/v03_iss_tests.dark.svg">
  <img alt="3 · ISS and toolchain tests: all 112 programs against independent bus models" src="04_verification/v03_iss_tests.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Build**

| Step | Where | What happens |
|---|---|---|
| 1 | .s → assembler | Each test assembles its program with the -D options it needs |
| 2 | Assembler → .bin | Words, pad and register records in the .bin; every .deadline bound checked at assembly and listed in the .lst |
| 3 | .bin → ISS | The ISS loads the image as the host link would |

**Run**

| Step | Where | What happens |
|---|---|---|
| 4 | ISS ↔ bus models | Pad levels every clock: the models drive the inputs and check the outputs against the protocol's timing |
| 5 | ISS → pytest | Host streams and events: bytes, error codes, frame ends |
| 6 | Models → pytest | Protocol verdicts: timing violations, wrong bits, missing ACKs |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Proves | Each of the 112 programs meets the protocol timing its tests check in the ISS, against models that share no code with it. |
| i | Slow tests | The other 8 slow tests pass locally, outside CI (10_verification.md 2). |
| i | Does not prove | That the RTL does the same (lockstep checks that); a timing rule that the ISS and a model both misread stays hidden. |

</details>

Sources: docs/10_verification.md section 2 (ISS + toolchain, bus models); sw/tests/; [full run](https://github.com/NotCleo/JS-PE/actions/runs/53146843151)

### 4 · Static arming bound against the ISS sweep

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="04_verification/v04_bounds.dark.svg">
  <img alt="4 · Static arming bound against the ISS sweep" src="04_verification/v04_bounds.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Bound**

| Step | Where | What happens |
|---|---|---|
| 1 | .s → assembler | For every guarded instruction and every path from it (ISA 8: largest slot gap G, chained step K, accesses on the path) |
| 2 | Assembler → bound | Clocks until the next guard is armed; .deadline n makes a path over n an assembly error |

**Measure**

| Step | Where | What happens |
|---|---|---|
| 3 | .s → ISS | The same program in slot maps 0xE4, 0x00, 0x44, 0x24 x 4 slot phases |
| 4 | Stimulus → ISS | UART, Manchester and SPI senders, random pad toggles and host bytes, event spacing down to 0 clk; in-contract worst cases (header rates, ±2 %, jitter) |
| 5 | ISS → measured | T5 measures every .deadline path; T6 every step of the 104 programs in test_sweep.py and test_sweep_trial.py, and checks every .assume armed |

**Verdict**

| Step | Where | What happens |
|---|---|---|
| 6 | Bound vs measured | The bound is never below the measured arming time: 0 violations (D100) |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | First step | Also swept on all 256 slot maps in the ISS, and in RTL lockstep on 0x00, 0x24, 0x90 (D297). |
| i | Proves | An event spaced more than the stated bound after the previous one finds its guard armed, in every swept map and phase. |
| i | Does not prove | Other maps for steps after the first, or traffic outside a program's stated contract (.assume); ISS only, except the first step. |

</details>

Sources: docs/10_verification.md section 2 (static bound row); docs/03_isa.md section 8; D100, D297; sw/tests/test_bounds.py, test_sweep.py

### 5 · RTL block tests: one cocotb test file per block

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="04_verification/v05_block_tests.dark.svg">
  <img alt="5 · RTL block tests: one cocotb test file per block" src="04_verification/v05_block_tests.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Write**

| Step | Where | What happens |
|---|---|---|
| 1 | arch.md → test | Each block's test is written from its arch.md section |
| 2 | ISS → engine test | The engine test replays traces recorded from the ISS (diagram 6) |

**Run**

| Step | Where | What happens |
|---|---|---|
| 3 | Test ↔ block | The test drives the block's ports under Icarus and checks what comes back |
| 4 | Block → verdict | make unit `B=<block>` for one; make unit-all runs every test/unit/jspe_* in the CI test workflow (D285): 65 tests pass |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Proves | Each of the 9 blocks behaves as arch.md says at its ports, in the cases the tests drive. |
| i | Does not prove | Blocks without a block test (jspe_mem, alu, timer, shift, epins, seq; the Ethernet helpers): engine lockstep, the eth_rx tests, system tests and formal cover them (10_verification.md 7); the three Ethernet helpers are proven only inside the eth_rx proof. Nor the glue between blocks. |

</details>

Sources: docs/10_verification.md sections 2 and 7 (RTL block tests); test/unit/; .github/workflows/test.yaml (unit job)

### 6 · Engine lockstep: one RTL engine against the ISS, clock by clock

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="04_verification/v06_engine_lockstep.dark.svg">
  <img alt="6 · Engine lockstep: one RTL engine against the ISS, clock by clock" src="04_verification/v06_engine_lockstep.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Record**

| Step | Where | What happens |
|---|---|---|
| 1 | Scenarios → ISS | Instruction and timing vectors, the spec's UART, SPI and I2C programs, plus WS2812 and Manchester (not designed in), random programs, some with undefined words |
| 2 | ISS → trace | Per clock: the inputs, the expected outputs and the engine state |

**Replay**

| Step | Where | What happens |
|---|---|---|
| 3 | Trace → replay | Engine reset; where a trace starts mid-run, the ISS state is deposited first |
| 4 | Replay → RTL | Each clock drives the inputs and mem_rdata (random bits when no read is valid) |
| 5 | RTL → replay | At the falling edge: every output and every internal state register |
| 6 | Replay → verdict | Any difference fails with the clock and the signal; cold-start traces compare outputs only, and nothing may be X |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Size | Default 16 seeds x 5 000 clk; [full run](https://github.com/NotCleo/JS-PE/actions/runs/53146843151): 250 random seeds + 62 with undefined words x 20 000 clk, 6.24 M clk, 12/12 tests. |
| i | Proves | The RTL engine equals the ISS engine, internal state included, on these traces. |
| i | Does not prove | That the ISS is right (one reading of the spec), or the other blocks and their glue (system lockstep, diagram 7). |

</details>

Sources: docs/10_verification.md section 2 (engine lockstep); test/unit/jspe_engine/test_jspe_engine.py, iss_trace.py; full.yaml lockstep job; [full run](https://github.com/NotCleo/JS-PE/actions/runs/53146843151)

### 7 · System lockstep: the whole chip against the ISS at the pads

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="04_verification/v07_system_lockstep.dark.svg">
  <img alt="7 · System lockstep: the whole chip against the ISS at the pads" src="04_verification/v07_system_lockstep.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Drive**

| Step | Where | What happens |
|---|---|---|
| 1 | Programs → host link model | The test assembles its programs and sends the image as host link commands, as the RP2350 would |
| 2 | Host link model → inputs | Link bits on the host pads |
| 3 | Bus models → inputs | UART, SPI, I2C, CAN and other partners drive the protocol pins and read the chip's outputs |
| 4 | Inputs → RTL and ISS | The same ui_in and uio_in every clock; a uio pad nobody drives reads high |

**Compare**

| Step | Where | What happens |
|---|---|---|
| 5 | RTL, ISS → compare | At every falling edge uo_out, uio_out and uio_oe (24 bits) must equal the ISS |
| 6 | Verdict | Pads equal every clock and the bus models' protocol checks pass: 217/217 in CI (the 15 trial tests included) |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Proves | The whole chip, host link and all four engines, matches the ISS at the pads every clock, and the protocols are right on the pads by models that share no code with the ISS. |
| i | Does not prove | That the spec was read right (one reading), the netlist (gate level, later diagrams), or anything analog at the pads. |

</details>

Sources: docs/10_verification.md section 2 (system lockstep); test/test.py; test/*.py

### 8 · Random regression: random programs (RND1) and random protocol traffic (RND2)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="04_verification/v08_random.dark.svg">
  <img alt="8 · Random regression: random programs (RND1) and random protocol traffic (RND2)" src="04_verification/v08_random.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**RND1**

| Step | Where | What happens |
|---|---|---|
| 1 | Seed → programs | Random full-memory programs (512 words; 128 on the flop fallback) on 4 engines, undefined words on odd seeds |
| 2 | Programs → chip | Random pads, host commands, breaks, mid-run reset and reload, while RTL and ISS run in lockstep |
| 3 | Chip → verdict | 200 seeds, 27.9 M clk without a divergence; 2 seeds on a push |

**RND2**

| Step | Where | What happens |
|---|---|---|
| 4 | Seed → generators | 87 generators for 84 of the 112 programs: payload, rate, slot phase and line errors drawn per seed |
| 5 | Generators → ISS | Checked by the directed tests' models: 17 400 / 17 400 (200 seeds x 87) |
| 6 | Generators → RTL | UART (TX INV/MSB too), SPI and I2C controller and target, in lockstep: 60 / 60 (20 seeds x 3); one seed each on a push |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | History | The first ISS run of RND2 found 32 failures; all were root-caused (D283). |
| i | Proves | RND1: the glue between blocks matches the ISS on random code. RND2: those 84 programs meet their headers under random traffic. |
| i | Does not prove | RND2 at RTL for protocols other than UART, SPI and I2C; random code is not a protocol; the shared reading of the spec. |

</details>

Sources: docs/10_verification.md sections 2, 7 and 10.3; D283; test/test.py, test/test_rnd.py, sw/tests/test_rnd.py

### 9 · Coverage: what the tests and proofs reach

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="04_verification/v09_coverage.dark.svg">
  <img alt="9 · Coverage: what the tests and proofs reach" src="04_verification/v09_coverage.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Code**

| Step | Where | What happens |
|---|---|---|
| 1 | Tests → make cov | 167 system tests, measured at [this commit](https://github.com/NotCleo/JS-PE/commit/b3cea74) (the counts in diagrams 7 and 12 include later tests), and 65 block tests under Verilator with coverage on; the 3 RND2 tests skipped |
| 2 | make cov → counts | Line 186/188, branch 568/570, expression 1 247/1 261, toggle 10 936/11 470 |

**Formal**

| Step | Where | What happens |
|---|---|---|
| 3 | cover statements → SymbiYosys | Every block's covers are run with its proofs |
| 4 | SymbiYosys → reached | 329 covers reached |

**Protocols**

| Step | Where | What happens |
|---|---|---|
| 5 | DONE rows → mapping | Every PROTOCOLS row with a DONE item names its tests in docs/spec/protocol_tests.yaml; doc_lint checks the keys |
| 6 | Mapping → count | 101 DONE rows: all 101 have an ISS test; RTL tests cover every item of 70, some items of 26, none of 5 |

**Report**

| Step | Where | What happens |
|---|---|---|
| 7 | All → 10_verification.md | One table per kind, numbers only, with the commit they were measured on |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Unhit lines | The 2 unhit lines are unreachable defaults of the link state machines (10_verification.md 7). |
| i | Proves | Which lines, branches, covers and protocol rows the tests reach. |
| i | Does not prove | That what is reached is checked correctly; ISS functional coverage bins are planned, not collected. |

</details>

Sources: docs/10_verification.md sections 2, 7, 10.1 and 10.2; docs/spec/protocol_tests.yaml

### 10 · Formal: every block proven against properties from the spec

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="04_verification/v10_formal.dark.svg">
  <img alt="10 · Formal: every block proven against properties from the spec" src="04_verification/v10_formal.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Write**

| Step | Where | What happens |
|---|---|---|
| 1 | Spec → properties | Assertions transcribed from arch.md and isa.md, helper invariants for induction; environment assumptions only where listed (most blocks: every input free) |
| 2 | Properties → SymbiYosys | make formal `B=<block>`; the sequencer's decoder is checked against the encodings generated from isa.yaml |

**Prove**

| Step | Where | What happens |
|---|---|---|
| 3 | RTL → SymbiYosys | The block's own RTL; in the top-level proof the other blocks are cut to free outputs |
| 4 | SymbiYosys → proven | k-induction (k = 1 to 7 by block), PDR (unbounded) for jspe_mem in the flop and SRAM builds: 232 properties PASS; plus bounded checks: link receiver-cut bmc 16, top whole-chip idle bmc 40 |
| 5 | SymbiYosys → covers | Every cover is reached (329), so the assumptions do not rule out the behaviour the covers name |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Top level | From any state, reset reaches the reset values with no X, and no pad drives until the host enables it. |
| i | Proves | The properties hold in every reachable state of each block, not only in the states the tests visit. |
| i | Does not prove | Protocol programs, except uart_tx.s at one setting (docs/10_verification.md section 3); properties nobody wrote (diagram 11 checks the written ones bite); the SRAM beyond the PDK behavioural model. |

</details>

Sources: docs/10_verification.md section 3; formal/RESULTS.md; formal/PLAN.md; formal/*.sby

### 11 · Mutation: do the formal properties catch real faults?

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="04_verification/v11_mutation.dark.svg">
  <img alt="11 · Mutation: do the formal properties catch real faults?" src="04_verification/v11_mutation.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Plant**

| Step | Where | What happens |
|---|---|---|
| 1 | RTL → mutate.py | The block's RTL as frozen |
| 2 | Mutant list → mutate.py | 332 hand-written RTL mutants, listed per block |
| 3 | mutate.py → prove tasks | Each mutant is planted alone and the block's prove tasks run |

**Verdict**

| Step | Where | What happens |
|---|---|---|
| 4 | Caught | 327: a prove task fails with a counterexample; no mutant ended unproven or in a tool error |
| 5 | Survivors | 5, all equivalent: eth_rx, feed, mem and two in seq; each file says why the change cannot be observed |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Proves | The properties detect real faults in the RTL: 327 of 332, and the other 5 change nothing observable. |
| i | Does not prove | That faults nobody thought of would be caught: the mutants are hand-written. |

</details>

Sources: docs/10_verification.md sections 2 and 11; scripts/mutate.py; formal/mutants/

### 12 · Gate level: the system tests on the post-layout netlist

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="04_verification/v12_gate_level.dark.svg">
  <img alt="12 · Gate level: the system tests on the post-layout netlist" src="04_verification/v12_gate_level.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Build**

| Step | Where | What happens |
|---|---|---|
| 1 | gds → netlist | The post-layout netlist of [GDS run](https://github.com/NotCleo/JS-PE/actions/runs/52278803811) (main [this commit](https://github.com/NotCleo/JS-PE/commit/98e6bea)); src/ = rtl-freeze, the same netlist as in diagrams 13, 14 and 16 |
| 2 | Netlist → simulator | With the IHP cell models and the SRAM model, in Icarus (GATES=yes) |
| 3 | gl_rand.v → simulator | Every reset flop starts at a random 0/1, as silicon does, not at the models' X (GL_RAND=1, D441) |

**Run**

| Step | Where | What happens |
|---|---|---|
| 4 | Tests ↔ netlist | The same system tests as diagram 7, in lockstep with the ISS at the pads |
| 5 | Netlist → verdict | 217/217 in CI on each of seeds 1, 2 and 3, 0 skipped |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | X power-up | 214 of 217 pass with GL_RAND=0 (3 X-pessimism fails, [full run](https://github.com/NotCleo/JS-PE/actions/runs/53146843151); D439, D441). |
| i | Proves | Synthesis and layout did not change behaviour in anything the system tests exercise. |
| i | Does not prove | Timing (no delays here: SDF, diagram 13), untested logic (equivalence, diagram 14), or anything analog. |

</details>

Sources: docs/10_verification.md section 8; [full run](https://github.com/NotCleo/JS-PE/actions/runs/53146843151); [gds run](https://github.com/NotCleo/JS-PE/actions/runs/52278803811); test/Makefile; test/gl_rand.v; D439, D441

### 13 · SDF simulation: the netlist with slow-corner delays

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="04_verification/v13_sdf.dark.svg">
  <img alt="13 · SDF simulation: the netlist with slow-corner delays" src="04_verification/v13_sdf.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Annotate**

| Step | Where | What happens |
|---|---|---|
| 1 | gds → netlist + SDF | The Gate 2 netlist and its slow-corner SDF (src/ = tag rtl-freeze), clock 20 ns |
| 2 | SDF → Icarus | Interconnect and max-column cell delays; SDF entries Icarus misreads are rewritten, checked first by test/sdf_cases.v |

**Run**

| Step | Where | What happens |
|---|---|---|
| 3 | Checkers ↔ netlist | Icarus ignores TIMINGCHECK, so separate checkers use the same limits: 2 617 setup / hold pairs, 2 574 pulse widths |
| 4 | Tests ↔ netlist | Outputs vs the ISS at every falling edge in the protocol runs; inputs change 4 ns after the edge; random power-up, fail on any X after 150 ns |
| 5 | Netlist → verdict | All 10 runs pass, 0 violations; outputs settle within 1.52 ns of the clock edge |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Proves | Function, setup, hold and pulse width hold at slow-corner delays on every path these tests toggle. |
| i | Does not prove | Paths the tests do not toggle (STA is the sign-off: +2.061 ns, diagram 15), glitches shorter than a gate delay, pads, board or metastability. The fast corner has a run of its own (10_verification.md section 13), the typical one has none. |

</details>

Sources: docs/10_verification.md section 13; .github/workflows/sdf.yaml; test/sdf_check.v, test/sdf_cases.v; [sdf run](https://github.com/NotCleo/JS-PE/actions/runs/52238810741)

### 14 · Netlist equivalence: the post-route netlist computes the RTL

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="04_verification/v14_neteq.dark.svg">
  <img alt="14 · Netlist equivalence: the post-route netlist computes the RTL" src="04_verification/v14_neteq.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Reduce**

| Step | Where | What happens |
|---|---|---|
| 1 | RTL → yosys | The frozen RTL |
| 2 | Netlist → yosys | The netlist after synthesis, placement, clock tree, hold repair and routing; the SRAM macro stays a black box |

**Prove**

| Step | Where | What happens |
|---|---|---|
| 3 | yosys → pairs | Registers pair one to one: 2 557 by name, 16 that hold the 4 re-encoded state machines through the synthesis code table |
| 4 | Pairs → ABC cec | Inputs = pins, SRAM read data, register state; outputs = pins, SRAM inputs, next state: equal state now gives equal outputs and equal next state |

**Verdict**

| Step | Where | What happens |
|---|---|---|
| 5 | cec → verdict | Proof 1: 2 691 functions equivalent; proof 2: one reset clock brings the re-encoded machines into step (18); 20 random netlist mutants all fail |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Proves | The netlist computes the same function as the RTL in every output and every register, for every input, with no depth limit. |
| i | Does not prove | The SRAM macro (PDK model, gate level only); a misreading that yosys shares in synthesis and here; layout = netlist (that is LVS); timing (STA, SDF). |

</details>

Sources: docs/10_verification.md section 12; scripts/neteq.py; .github/workflows/neteq.yaml; [neteq run](https://github.com/NotCleo/JS-PE/actions/runs/52238815277)

### 15 · Physical sign-off: timing, layout checks, power

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="04_verification/v15_signoff.dark.svg">
  <img alt="15 · Physical sign-off: timing, layout checks, power" src="04_verification/v15_signoff.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Flow**

| Step | Where | What happens |
|---|---|---|
| 1 | RTL → LibreLane | The frozen RTL and config.json at 20 ns (50 MHz), SRAM build, IHP PDK [commit](https://github.com/IHP-GmbH/IHP-Open-PDK/commit/e73adb4) |

**Checks**

| Step | Where | What happens |
|---|---|---|
| 2 | Timing | STA at slow, typ and fast: setup 2.061 / 6.195 / 6.046 ns, hold 0.601 / 0.283 / 0.102 ns, TNS 0; max slew and cap 0 |
| 3 | Layout | DRC (route, KLayout), LVS and antenna: 0, 0, 0 |
| 4 | Tiny Tapeout | The TT precheck passes |
| 5 | Area and power | 497 060 µm² incl. the 45 309 µm² macro = 41.1 % of core (limit 60 %, D051); 10.86 mW typ; IR drop (PSM) 0.38 mV |

**Result**

| Step | Where | What happens |
|---|---|---|
| 6 | Checks → GDS | Every number above comes from the run's metrics file |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Rating | 50 MHz rated; Fmax ≈ 55.7 MHz is an estimate from the slack, not a run (D370). |
| i | Proves | The layout meets timing at three corners, matches its netlist and passes the foundry and Tiny Tapeout checks. |
| i | Does not prove | The behaviour of a manufactured chip. The IR drop is that of the tile; power gate, pads, package and board are not modelled. |

</details>

Sources: docs/10_verification.md sections 2 and 4; [gds run](https://github.com/NotCleo/JS-PE/actions/runs/52278803811) (final/metrics.json); D051, D370

### 16 · Power from real workloads, and IR drop

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="04_verification/v16_power.dark.svg">
  <img alt="16 · Power from real workloads, and IR drop" src="04_verification/v16_power.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Power**

| Step | Where | What happens |
|---|---|---|
| 1 | gds → netlist | The Gate 2 netlist, its nominal SPEF, the flow's SDC and power reports, read by range request |
| 2 | Workloads ↔ netlist | Idle; busy = UART TX + RX at 1 Mbaud and SPI controller at 6.25 MHz on three engines; 10BASE-T RX at 40 MHz; program load outside the window |
| 3 | Netlist → OpenSTA | Windows of 10 000 clocks (idle, busy) and 9 529 (two 126-byte frames); activity on 102 866 of 102 866 pins |
| 4 | SPEF, SDC → OpenSTA | Slow 1.08 V 125 °C and typical 1.20 V 25 °C; without a VCD it gives the flow's 8.627 and 10.861 mW (job fails above 1 %) |
| 5 | OpenSTA → verdict | Busy is 4.2 % above the flow's 10.86 mW, idle 0.7 % below; clock tree and register clock pins are over 95 % (no clock gating) |

**IR drop**

| Step | Where | What happens |
|---|---|---|
| 6 | gds → power grid | The D370 grid of [gds run](https://github.com/NotCleo/JS-PE/actions/runs/52278803811), which has the same netlist: Metal4 stripes 2.1 µm wide at a 67.66 µm pitch, 25 per net, and the straps at the macro, as in the layout |
| 7 | Grid → analysis | OpenROAD PSM, current of each cell; ideal sources at the ends of the 8 VPWR and 9 VGND straps that the TT multiplexer draws over the tile |
| 8 | Analysis → verdict | 0.805 mV VPWR, 0.595 mV VGND (limit 60 mV); fed at one die edge only 5.909 mV; every stripe ideal, as in the flow, 0.383 mV |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Proves | Activity-based power at two corners: the two 50 MHz loads are within 4.2 % of the flow's figure; the drop in the tile's grid is far below the limit. |
| i | Does not prove | Glitch power (zero-delay simulation: logic is a lower bound), the TT power gate and chip grid, pads and board, di/dt or decap. |

</details>

Sources: docs/17_power.md; .github/workflows/power.yaml; test/power_gl.py; scripts/power.tcl; [power run](https://github.com/NotCleo/JS-PE/actions/runs/52238820059); [gds run](https://github.com/NotCleo/JS-PE/actions/runs/49389605957); .github/workflows/irdrop.yaml; D370, D453, D636

### 17 · Timing margin: sweep two parameters, compare with the predicted boundary

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="04_verification/v17_margin.dark.svg">
  <img alt="17 · Timing margin: sweep two parameters, compare with the predicted boundary" src="04_verification/v17_margin.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Sweep**

| Step | Where | What happens |
|---|---|---|
| 1 | .s → margin.py | uart_rx.s 8N1 at BIT 50 and 16, spi_tgt.s mode 0, can2b.s listen-only (BIT 100, SJW 12); the programs are not changed |
| 2 | margin.py → ISS | Axes: sender bit-period error × sample point (UART, CAN); SCK period × CS lead (SPI) |
| 3 | ISS → map | A point passes only if every byte or frame is right for all slot phases and both start-edge extremes |

**Predict**

| Step | Where | What happens |
|---|---|---|
| 4 | .s → boundary | Derived from when each bit is sampled; the assembler's static arming bounds (isa.md 10) narrow it to the predicted region |
| 5 | Boundary → map | make margin fails if a predicted point fails, or if a CAN point passes outside the theoretical boundary |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Proves | The programs sample right across the stated clock error and timing, and the assembler's static bounds are never optimistic. |
| i | UART | 907 (BIT 50) and 214 (BIT 16) predicted points, 0 fail; BIT 50 passes −4.8 .. +5.5 % sender error. |
| i | SPI | The derived boundary (CS lead ≥ 7, SCK period ≥ 10 clk) equals the measurement at 315 of 315 points. |
| i | CAN | No proven pass region: at 70 % −1.80 .. +2.30 % against −2.10 .. +2.60 % in theory; supported sample point 47–77 %. |
| i | Does not prove | Pad, wire or transceiver delay (ISS pad levels), worst-case CAN frames (max stuffing: −1.25 .. +1.5 %), the RTL. Simulation only. |

</details>

Sources: docs/10_verification.md section 16; docs/spec/margin_design.md; scripts/margin.py; sw/tests/models.py; D443, D520, D521, D524

### 18 · sigrok cross-check: third-party decoders read the RTL pads

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="04_verification/v18_sigrok.dark.svg">
  <img alt="18 · sigrok cross-check: third-party decoders read the RTL pads" src="04_verification/v18_sigrok.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Record**

| Step | Where | What happens |
|---|---|---|
| 1 | Tests → RTL | The existing cocotb system tests; one simulation per test module that records cases |
| 2 | RTL → VCD | Only the five pad vectors; uio[n] = uio_oe ? uio_out : uio_in |
| 3 | Tests → cases | After its own assertions a test calls sg.case(...) with the time window, channels, decoder and the payload it asserted |

**Decode**

| Step | Where | What happens |
|---|---|---|
| 4 | VCD → sigrok_run.py | One channel per pad, sampled every 10 ns: chip pads change on rising, bench pads on falling edges of the 20 ns clock |
| 5 | Cases → sigrok_run.py | The expected payload; scaled-clock builds get the matching lower sample rate |
| 6 | sigrok_run.py → sigrok-cli | sigrok-cli -I binary with the case's decoder (i2c, spi, can, usb_packet, ...) |
| 7 | sigrok-cli → sigrok_run.py | Decoded items, compared item by item with the expected payload |
| 8 | Compare → verdict | 373 cases, 361 pass; the 12 fails are decoder limits (F1–F11), e.g. dmx512 needs mark time, ps2 waits for a 12th clock edge |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Proves | An independent decoder reads the data the tests assert at the RTL pads, in every family that has a decoder; the 12 fails are decoder limits. |
| i | Does not prove | Families without a decoder (Manchester, 10BASE-T, SENT, SpaceWire, ...), PS/2 host-to-device frames, the netlist or the silicon. |

</details>

Sources: docs/10_verification.md section 14; docs/spec/sigrok_check.md; scripts/sigrok_run.py; test/sigrok_hook.py; test/tb.v; D420

### 19a · Interop: unmodified OpenOCD debugs Cleo over JTAG and SWD

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="04_verification/v19a_openocd.dark.svg">
  <img alt="19a · Interop: unmodified OpenOCD debugs Cleo over JTAG and SWD" src="04_verification/v19a_openocd.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Session**

| Step | Where | What happens |
|---|---|---|
| 1 | OpenOCD ↔ bridge | remote_bitbang: one character per pin change over TCP; TDO and SWDIO are read back the same way |
| 2 | Bridge ↔ pads | Each TCK / SWCLK level held 40 clk = 625 kHz at 50 MHz (limits: 1.39 MHz jtag_tap.s, 781 kHz swd_dp.s) |
| 3 | Chip ↔ host link | JTAG: MEM=1 adds MADR / MDAT over Cleo's own SRAM, also read over the host link. SWD: AP accesses go to the host model, so the memory is the host's |
| 4 | RTL ↔ ISS | Every output compared every clock |

**Result**

| Step | Where | What happens |
|---|---|---|
| 5 | Chip → verdict | JTAG: chain scan, IDCODE, user register and BYPASS scans, words written and read back both ways. SWD: AP IDR, 4 preset words read, 5 written and read back; SWDIO never driven from both ends |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Slow host | The host answers each AP request 40 000 clk (0.8 ms) late: OpenOCD gets WAIT, clears the overrun flag through ABORT and retries. |
| i | Proves | OpenOCD's own JTAG and ADIv5 state machines accept Cleo's TAP and DP programs, including WAIT and overrun recovery. |
| i | Does not prove | Adapter speeds (OpenOCD's speed setting does nothing here); a chip or an RP2350. Two multidrop DPs need ORUN=0, and then a WAIT breaks a session. |

</details>

Sources: docs/10_verification.md section 15 (OpenOCD); test/interop_openocd.py; .github/workflows/interop.yaml; D527

### 19b · Interop: the Linux kernel enumerates Cleo's USB device over USB/IP

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="04_verification/v19b_usbip.dark.svg">
  <img alt="19b · Interop: the Linux kernel enumerates Cleo's USB device over USB/IP" src="04_verification/v19b_usbip.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Request**

| Step | Where | What happens |
|---|---|---|
| 1 | Linux → server | usbip attach: the kernel's control and interrupt requests over TCP |
| 2 | Server → host model | The server does the bus reset and SET_ADDRESS itself (a USB/IP server never receives the kernel's SET_ADDRESS) |
| 3 | Host model ↔ chip | Packets on D+ / D−: Cleo does SYNC, PID, CRC and handshakes, and NAKs until the IN buffer is armed |
| 4 | Chip ↔ RP2350 model | The descriptors Linux reads are the RP2350 model's; it fills the IN buffer over the host link |

**Reply**

| Step | Where | What happens |
|---|---|---|
| 5 | Host model → server | Data stages and handshakes as USB/IP replies; STALL for the missing string descriptor |
| 6 | Server → Linux | The slowest request, the report descriptor, took 4.9 s of simulation against the kernel's 5 s limit |
| 7 | Linux → verdict | "new low-speed USB device", configured; lsusb lists device, configuration, interface, endpoint and report descriptor; detached cleanly |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Simulators | Kernel attach with the ISS only (the RTL is too slow for 5 s); make interop-usbip-rtl: the same enumeration by a client, RTL = ISS every clock. |
| i | Proves | An unmodified Linux USB stack enumerates the device whose packet layer usb_ls.s implements. |
| i | Does not prove | HID driver binding (not checked), OUT data stages (STALL), keep-alive and suspend, a slower runner (it can miss the 5 s), silicon. |

</details>

Sources: docs/10_verification.md section 15 (USB/IP); scripts/usbip_cleo.py; sw/tests/usb_host.py; [interop run](https://github.com/NotCleo/JS-PE/actions/runs/53067001058)

### 19c · Interop: Linux resolves Cleo's address with ARP over a TAP device

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="04_verification/v19c_arp_tap.dark.svg">
  <img alt="19c · Interop: Linux resolves Cleo's address with ARP over a TAP device" src="04_verification/v19c_arp_tap.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Request**

| Step | Where | What happens |
|---|---|---|
| 1 | Linux → bridge | A UDP datagram to 198.18.7.2 starts neighbour resolution; the kernel's and arping's ARP requests leave on tap0 |
| 2 | Bridge → RXD | Padded to 60 bytes with its FCS, played as Manchester on RXD by the RX kit's line model |

**Answer**

| Step | Where | What happens |
|---|---|---|
| 3 | Chip ↔ host model | The RX block puts the frame in the ring; host/eth.py reads it over the UART host link (4 clk per bit), builds the reply and writes it back |
| 4 | TXP / TXN → bridge | eth_tx.s sends the reply; the bridge decodes the pads and checks the FCS |
| 5 | Bridge → Linux | The reply frame written to tap0 |
| 6 | RTL ↔ ISS | Every output compared every clock |

**Result**

| Step | Where | What happens |
|---|---|---|
| 7 | Linux → verdict | 2 replies, 15 387 and 14 758 clk (385 / 369 µs at 40 MHz), 6.0 and 5.7 s of wall time; the queued UDP datagram received and ignored |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Kernel setting | ARP gives up after 3 probes 1 s apart and the RTL needs 3.6–6.0 s per exchange, so CI sets retrans_time_ms = 120 000 on tap0; kernel code unchanged. |
| i | Proves | An unmodified Linux network stack accepts the reply that the RX block, the host and eth_tx.s produce, byte for byte with a good FCS. |
| i | Does not prove | Link pulses or a PHY's link check (the clock runs only per frame), the host's own reply time, frames over 126 bytes, silicon. |

</details>

Sources: docs/10_verification.md section 15 (ARP over a TAP device); docs/spec/arp_tap_design.md; test/interop_arp_rtl.py; [interop run](https://github.com/NotCleo/JS-PE/actions/runs/53067001058); D451

### 20 · PIO host link: checked on a PIO model that two references agree with

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="04_verification/v20_pio_model.dark.svg">
  <img alt="20 · PIO host link: checked on a PIO model that two references agree with" src="04_verification/v20_pio_model.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Link**

| Step | Where | What happens |
|---|---|---|
| 1 | jspe.py → model | Link(None, clk, 16, pio=...) loads its programs and DMA on the model; system clock 96 MHz = 2 × clk, 2-cycle input sync |
| 2 | Model ↔ chip | 4 clk per bit = 12 Mbaud at clk 48 MHz; per-byte H_RDY: command bytes never wait, data bytes do |
| 3 | Chip → verdict | sw/tests/test_pio_link.py on the ISS; test.py test_pio_link_b4 on the RTL: load + read-back, H_RDY back-pressure on a stopped stream, echo |

**Model**

| Step | Where | What happens |
|---|---|---|
| 4 | pico-examples → model | Raspberry Pi's uart_tx / uart_rx run on the model with the timing their comments document; our TX = the pico TX waveform cycle for cycle |
| 5 | Emulator ↔ model | Our programs on both: the same pin waveform, instruction trace (stalls included) and RX FIFO, cycle for cycle |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Proves | host/jspe.py's PIO link and the chip's link agree at 4 clk per bit, on a PIO model two independent references agree with. |
| i | Does not prove | A real RP2350: link pins above GPIO31, the USB CDC rate and the on-board parse rate are open bench checks. Emulated only. |

</details>

Sources: docs/02_architecture.md sections 10.1 and 8; docs/spec/pio_link_design.md; sw/pio_emu.py; sw/tests/test_pio_link.py; test/test.py; scripts/pio_check_pico.py, pio_check_xemu.py

### 21 · Scenario runner: one YAML file, checked, then run on the ISS, the RTL or a board

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="04_verification/v21_scenario.dark.svg">
  <img alt="21 · Scenario runner: one YAML file, checked, then run on the ISS, the RTL or a board" src="04_verification/v21_scenario.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Check**

| Step | Where | What happens |
|---|---|---|
| 1 | YAML → runner | Programs and -D options, engines, pins the RP2350 or a Pmod drives, stimulus (host writes, faults, seeded campaign, partners), expected streams, events, waveforms |
| 2 | Runner → rejected | An engine, pad or memory region claimed twice, a chip-driven pad driven from outside (:od / :shared excepted), link pads, slot maps, LFSR users, CLK_HZ |

**Run**

| Step | Where | What happens |
|---|---|---|
| 3 | Runner → backend | ISS by default; BACKEND=rtl for scenarios that list it (all but usb_enum): cocotb in lockstep with the ISS over the real host link; BACKEND=board writes a JSON plan and the .bin |
| 4 | ISS / RTL → verdict | One PASS / FAIL line per expectation, then the verdict |
| 5 | Board → verdict | MicroPython: host writes, faults, PWM partners and stream checks; pad and partner-model checks SKIP, so the run ends INCOMPLETE (drawn faint: not run) |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Tests | sw/tests/test_scenario.py: all 8 files pass on the ISS, mutated expects fail, each conflict rule rejects; test/test_scenario.py runs uart_echo.yaml on the RTL, test/test_usecases.py i2c_sensor_stretch.yaml. |
| i | Proves | One file describes a bench, the same expectations run on the ISS and the RTL, and conflicting setups are refused before loading. |
| i | Does not prove | The board backend (not run on hardware), or anything a scenario does not state as an expectation. |

</details>

Sources: docs/04_software.md section 6; docs/spec/scenario_design.md; host/scenario.py, host/scenario_board.py; scenarios/; sw/tests/test_scenario.py; test/test_scenario.py

### 22 · Flexibility trial: five protocols drawn by a public beacon, on the frozen chip

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="04_verification/v22_trial.dark.svg">
  <img alt="22 · Flexibility trial: five protocols drawn by a public beacon, on the frozen chip" src="04_verification/v22_trial.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Draw**

| Step | Where | What happens |
|---|---|---|
| 1 | drand → draw.py | Randomness and signature of round 34901812, published 2026-12-17 12:00:00 UTC; draw.py checks randomness = SHA-256(signature) |
| 2 | draw.py → protocols | 1 tdm, 2 lpc, 3 em4100, 4 qi, 5 maple; nothing for a pool protocol was written before the draw |

**Criteria**

| Step | Where | What happens |
|---|---|---|
| 3 | Program, ISS | Assembled with lint as errors; ISS tests pass: tdm 56, lpc 36, em4100 54, qi 136, maple 37 |
| 4 | RTL, gate level | 3 / 3 cocotb tests each; the same 3 / 3 on the netlist of [gds run](https://github.com/NotCleo/JS-PE/actions/runs/52278803811), random and X power-up |
| 5 | Decode, chip | sigrok 2 / 2 for tdm, em4100, qi, maple, 0 / 2 for lpc; src/, ISA, assembler and ISS unchanged |

**Verdict**

| Step | Where | What happens |
|---|---|---|
| 6 | Criteria → verdict | 4 of 5 PASS; lpc FAILs criterion 5: sigrok's lpc decoder reads no I/O write or read with wait states (own decoder: 3 / 3) |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Time | Started 1 h 30 min into the box; about 3 h 50 min in all, review included; first passing versions after 20–31 min. |
| i | CI | In CI, 15 of the 217 system tests in [test run](https://github.com/NotCleo/JS-PE/actions/runs/53067000979) are trial tests. |
| i | Proves | Protocols nobody chose ran on the frozen chip with only new programs, models and tests, at ISS, RTL and gate level. |
| i | Does not prove | Hardware (nothing ran on a board); static timing (no .deadline in the five programs); em4100 and qi ran time-scaled at RTL and GL. |

</details>

Sources: docs/06_flexibility_trial.md; sw/trial/draw.py, new_protocol.py; [test run](https://github.com/NotCleo/JS-PE/actions/runs/53067000979); [gds run](https://github.com/NotCleo/JS-PE/actions/runs/52278803811); D421, D538

### 24 · Every method, by the layer it checks

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="04_verification/v24_overview.dark.svg">
  <img alt="24 · Every method, by the layer it checks" src="04_verification/v24_overview.light.svg">
</picture>

<details><summary>Steps as a table</summary>

**Spec and ISS**

| Step | Where | What happens |
|---|---|---|
| 2 | ISA source | One isa.yaml generates the assembler's, the ISS's, the RTL's and the formal encodings |
| 3 | ISS tests | 112 programs against bus models written from the standards; 84 with random generators; 99 in the arming sweep |
| 4 | Arming bounds | The assembler's static bound is never below the ISS's measured time |
| 17 | Margin | Clock error and timing sweeps against the predicted boundary |
| 21 | Scenarios | One YAML bench run on the ISS (and the RTL), conflicts refused |
| 22 | Trial | Five drawn protocols, ISS to gate level, on the frozen chip |

**RTL**

| Step | Where | What happens |
|---|---|---|
| 1 | Lint, structure | Verilator and yosys: no warnings, loops or latches |
| 5 | Block tests | Each block against arch.md |
| 6 | Engine lockstep | One engine = ISS, internal state every clock |
| 7 | System lockstep | Whole chip = ISS on all output pads every clock, bus models on the pads |
| 8 | Random | Random programs and protocol traffic, chip vs ISS |
| 9 | Coverage | Line, branch, expression, toggle; formal covers |
| 10 | Formal | Properties from the spec proven per block |
| 11 | Mutation | Broken RTL must fail a formal proof |
| 18 | sigrok | Third-party decoders read the RTL pads |
| 19 | Interop | OpenOCD, the Linux USB stack and Linux ARP talk to the simulation |
| 20 | PIO link | The RP2350 PIO host link on a checked model |

**Netlist and layout**

| Step | Where | What happens |
|---|---|---|
| 12 | Gate level | System tests on the post-layout netlist |
| 13 | SDF timing | The same with slow-corner delays and timing checkers |
| 14 | Equivalence | Netlist = RTL in every output and register |
| 15 | Sign-off | STA at 3 corners, DRC, LVS, antenna, TT precheck |
| 16 | Power, IR drop | Power from workloads; drop in the power grid |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Shared weak point | ISS and RTL come from one reading of the spec; independent bus models, formal properties and reviews are the counterweight. |
| i | Does not prove | Anything analog, Ethernet or USB on a real link, measured timing margins. |

</details>

Sources: docs/10_verification.md sections 1, 2, 7 and 9; diagrams 1–22

### Toolchain: from a .s program to a checked image and its three users

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="05_software/s01_toolchain.dark.svg">
  <img alt="Toolchain: from a .s program to a checked image and its three users" src="05_software/s01_toolchain.light.svg">
</picture>

- Command: python3 sw/jspe_asm.py -D CLK_HZ=50000000 docs/spec/programs/uart_tx.s -o build/uart_tx
- The lint is part of the simulator, not a step before the assembler: it needs a running program.

<details><summary>Steps as a table</summary>

**Assemble**

| Step | Where | What happens |
|---|---|---|
| 1 | .s → assembler | One or several programs become one image; labels are separate per file |
| 2 | -D → constants | NAME=value replaces an .equ in every file, file.s:NAME=value in one file. CLK_HZ is the clock the chip will get |
| 3 | Constants → encode | Labels are placed and each instruction is encoded with the tables generated from isa.yaml |
| 4 | Encode → bound check | For each .deadline, the slowest path from one guard to the next, with the slowest memory timing of the slot map |
| 5 | Check → .bin and .lst | All paths are in time: 8 words, one engine and its deadline for uart_tx.s. The .hex file holds the same words as text |
| 6 | Check → error | One path can be late: the line, the deadline and the bound are printed, and nothing is written |

**Use the image**

| Step | Where | What happens |
|---|---|---|
| 7 | Image → simulator | The tests in sw/tests/ pass the assembled image to the simulator directly and check the pads against a partner model |
| 8 | Inside the simulator | The lint watches the run: a register, shifter or LFSR that is read before anything wrote it is a warning, with JSPE_LINT=error a failure |
| 9 | Image → RTL test | The records of the .bin go over the simulated host link and are read back; every pad is then compared with the simulator in every clock |
| 10 | Image → loader | load() on the RP2350 replays the same records over the real link |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Limits | The bound check covers only paths that have a .deadline. The loader has run against models of the chip, not on hardware. |

</details>

Sources: docs/04_software.md sections 2 and 3; docs/03_isa.md section 7; sw/jspe_asm.py; sw/jspe_iss.py; sw/jspe_lint.py; test/test_uart.py (Bench.load); host/jspe.py

### Host stack: from the PC through the RP2350 to a device

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="05_software/s02_host_stack.dark.svg">
  <img alt="Host stack: from the PC through the RP2350 to a device" src="05_software/s02_host_stack.light.svg">
</picture>

- Host link pins on the board: H_RX = GPIO20, H_TX = GPIO37, H_RDY = GPIO38, UART1 of the RP2350.
- scenario_board.py runs a plan written on the PC by host/scenario.py; it has not run on hardware.

<details><summary>Steps as a table</summary>

**On the PC**

| Step | Where | What happens |
|---|---|---|
| 1 | Assembler → simulator | The image runs in the simulator first |
| 2 | Simulator → tests | Pads, streams and events are checked against models of the device |
| 3 | Assembler → jspe.py | The .bin file is copied to the board, for example with mpremote |

**Start**

| Step | Where | What happens |
|---|---|---|
| 4 | jspe.py → host link | sync() finds the link, load() stops the old program, writes registers, pads and program words, and starts the engines |
| 5 | Host link → jspe.py | The ID 0x4A10 as the answer to sync(), and every program word read back before the start |

**Run**

| Step | Where | What happens |
|---|---|---|
| 6 | Script → layer → jspe.py | The layer module turns a request, for example a Modbus frame, into the bytes its program expects |
| 7 | jspe.py → host link | send(engine, data): the stream is selected, then the bytes follow |
| 8 | Host link → RP2350 | H_RDY high = wait: the RX FIFO of the selected stream is nearly full. The UART stops by itself, on its CTS input |
| 9 | Host link → engine → pins | The program takes a byte from its FIFO and drives the pins at the times of the protocol |
| 10 | Pins → device | The protocol itself, at 3.3 V; some protocols need parts in between (18_wiring.md) |
| 11 | Device → pins → engine | The program reads the answer and puts bytes and events into its TX FIFO |
| 12 | Host link → jspe.py | Bytes and events of all engines share H_TX, marked with the engine number |
| 13 | jspe.py → layer → script | recv(engine) returns the bytes; the layer module turns them into fields or messages |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Status | host/jspe.py runs against the simulator in the tests, not yet on a board. |
| i | Without a layer | UART, for example, needs none: the script sends the text itself. |

</details>

Sources: docs/04_software.md sections 5 and 6; docs/02_architecture.md section 10; host/jspe.py; host/uart_layers.py; host/scenario_board.py

### New protocol: from the template to the board, without a change to the chip

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="05_software/s03_new_protocol.dark.svg">
  <img alt="New protocol: from the template to the board, without a change to the chip" src="05_software/s03_new_protocol.light.svg">
</picture>

- The RTL and the layout stay as they are: a protocol is a program.

<details><summary>Steps as a table</summary>

**Write**

| Step | Where | What happens |
|---|---|---|
| 1 | Template → your files | python3 sw/trial/new_protocol.py --dry `<name>` copies a working 8N1 transmitter, a design note and two tests into place |
| 2 | Edit your files | Note the signals, bit times and frames; change the program; write a model of the partner and the checks into both tests |
| 3 | Files → assembler | python3 sw/jspe_asm.py `docs/spec/programs/<name>.s` -o `build/<name>` stops when a path can miss its .deadline |

**Simulate**

| Step | Where | What happens |
|---|---|---|
| 4 | Image → simulator test | JSPE_LINT=error python3 -m pytest -q `sw/tests/test_trial_<name>.py`, under 1 s for the template |
| 5 | Simulator test → RTL test | make test-par `M=test_trial_<name>` J=1: the RTL and the simulator have equal pads in every clock, 13 s for the template |
| 6 | Failure → your files | A late path, a wrong bit or a difference: edit and run the same command again |

**Before the board**

| Step | Where | What happens |
|---|---|---|
| 7 | RTL test → make check | The quick checks of the whole repository; your protocol is left out of the test counts in the docs |
| 8 | make check → gate level | The gds workflow, started by hand, runs the RTL tests on the netlist of the layout. Locally: make gl-local `T=<test name>`, with the IHP PDK |
| 9 | Gate level → board | Copy the .bin to the RP2350; load() replaces the running program without a reset |

**Note**

| Step | Where | What happens |
|---|---|---|
| i | Status | The flexibility trial used this template and the same simulator, RTL and gate-level tests, with the chip design frozen. Step 9 waits for the chip. |

</details>

Sources: docs/04_software.md section 8; sw/trial/new_protocol.py; sw/trial/template/; Makefile targets test-par, check and gl-local; .github/workflows/gds.yaml
