# Every test file

What each test file checks, why it exists, how to run it and how long it takes.

[Root README](../README.md) · [Verification: methods and results](10_verification.md#2-all-methods-in-one-table) · [Limits](12_limits.md)

- Before the first command: `./cleo.sh setup`, then `. .venv/bin/activate` in each new shell. Everything at once: `./cleo.sh everything`.
- Time is the sum over the tests of a file on GitHub's machines, one after the other ([source](ci/test_times.csv)). On a laptop with several jobs it is shorter. Files with slow tests take longer with them: they run every week, not on each change.
- The page is written from [test_files.txt](ci/test_files.txt) by [test_index.py](../scripts/test_index.py). The docs check in CI fails if a test file has no line.

<!-- test_index:begin -->

| Part | Files |
|---|---|
| [The whole chip, RTL against the simulator](#the-whole-chip-rtl-against-the-simulator) | 37 |
| [One RTL block alone](#one-rtl-block-alone) | 9 |
| [More runs of the RTL and the netlist](#more-runs-of-the-rtl-and-the-netlist) | 12 |
| [Assembler, simulator and programs](#assembler-simulator-and-programs) | 107 |
| [A second model, and the host code in MicroPython](#a-second-model-and-the-host-code-in-micropython) | 6 |
| [Benches in YAML](#benches-in-yaml) | 9 |
| [The chip in the browser](#the-chip-in-the-browser) | 11 |
| [The FPGA prototype](#the-fpga-prototype) | 7 |
| [Proofs](#proofs) | 6 |
| [Comparisons with outside tools, and margins](#comparisons-with-outside-tools-and-margins) | 10 |
| [Documents, drawings and set-up](#documents-drawings-and-set-up) | 10 |
| [Helpers and models](#helpers-and-models) | 61 |
| [Not tested, and why](#not-tested-and-why) | - |

## The whole chip, RTL against the simulator

Each test drives the chip through its pads and compares all 24 output pad bits with the simulator in every clock.

| File | What it checks | Why | How to run | Time |
|---|---|---|---|---|
| [test.py](../test/test.py) | reset, host link, loading, slot maps, a<br>random system | the base that every other<br>test relies on | `make test-par M=test` | 5 min |
| [test_uart.py](../test/test_uart.py) | UART rates, formats, receive errors,<br>duplex, reload while it streams | the first of the three<br>required protocols | `make test-par M=test_uart` | 9 min |
| [test_uart_family.py](../test/test_uart_family.py) | DMX512, Modbus, multidrop, IrDA, ISO<br>7816, LIN, CTS / RTS, SDI-12, MIDI | the UART options and the<br>buses built on a UART | `make test-par`<br>`M=test_uart_family` | 7 min |
| [test_spi.py](../test/test_spi.py) | SPI controller formats, CS timing,<br>target modes, a shared bus | the second required protocol | `make test-par M=test_spi` | 5 min |
| [test_spi_family.py](../test/test_spi_family.py) | 3-wire, Microwire, SSI, several targets,<br>daisy chain, dual SPI, flash | real SPI parts differ from<br>the plain bus | `make test-par`<br>`M=test_spi_family` | 7 min |
| [test_i2c.py](../test/test_i2c.py) | I2C controller and target, clock<br>stretching, addresses | the third required protocol,<br>with open-drain pads | `make test-par M=test_i2c` | 9 min |
| [test_i2c_family.py](../test/test_i2c_family.py) | 10-bit addresses, two controllers, stuck<br>bus, PEC, EEPROM, register map | the I2C cases that go wrong<br>in real systems | `make test-par`<br>`M=test_i2c_family` | 9 min |
| [test_usb_ls.py](../test/test_usb_ls.py) | one USB low-speed control read | bit stuffing, NRZI and CRC<br>in step with a host | `make test-par M=test_usb_ls` | 44 s |
| [test_usb_family.py](../test/test_usb_family.py) | USB device options, sniffer, host | the other USB roles | `make test-par`<br>`M=test_usb_family` | 8 min |
| [test_eth.py](../test/test_eth.py) | Ethernet transmit, MDIO, MII, link<br>pulses, CRC-32 | the fastest line code that a<br>program sends | `make test-par M=test_eth` | 4 min |
| [test_eth_rx.py](../test/test_eth_rx.py) | 10BASE-T receive, also with transmit and<br>link pulses | the only protocol block in<br>hardware | `make test-par M=test_eth_rx` | 5 min |
| [test_can.py](../test/test_can.py) | CAN transmit, receive, arbitration,<br>errors | a bus where the chip must<br>react inside one bit | `make test-par M=test_can` | 3 min |
| [test_can_family.py](../test/test_can_family.py) | several CAN nodes, resynchronisation,<br>CAN FD listener, 1 Mbit/s | CAN with more than one<br>partner | `make test-par`<br>`M=test_can_family` | 11 min |
| [test_debug.py](../test/test_debug.py) | JTAG controller, SWD host | the debug ports | `make test-par M=test_debug` | 85 s |
| [test_ps2.py](../test/test_ps2.py) | PS/2 from host to device | a clock that the other side<br>drives | `make test-par M=test_ps2` | 40 s |
| [test_manchester.py](../test/test_manchester.py) | Manchester transmit, receive, errors,<br>loopback | a line code without a clock<br>line | `make test-par`<br>`M=test_manchester` | 4 min |
| [test_ws2812.py](../test/test_ws2812.py) | WS2812 stream and pauses | pulse widths that carry data | `make test-par M=test_ws2812` | 6 min |
| [test_bridge.py](../test/test_bridge.py) | UART to SPI, I2C to UART | two engines that pass data<br>inside the chip | `make test-par M=test_bridge` | 2 min |
| [test_monitor.py](../test/test_monitor.py) | SPI monitor at 12.5 MHz | a program that only listens,<br>at its fastest rate | `make test-par`<br>`M=test_monitor` | 47 s |
| [test_measure.py](../test/test_measure.py) | frequency meter | the capture timer | `make test-par`<br>`M=test_measure` | 43 s |
| [test_fault.py](../test/test_fault.py) | errors put into a UART stream | an injected fault must be<br>exactly the one asked for | `make test-par M=test_fault` | 34 s |
| [test_concurrent.py](../test/test_concurrent.py) | CAN with UART; four engines with four<br>protocols | a protocol must behave as<br>when it runs alone | `make test-par`<br>`M=test_concurrent` | 4 min |
| [test_scenario.py](../test/test_scenario.py) | one file of scenarios/ | the YAML benches on the RTL | `make test-par`<br>`M=test_scenario` | 5 s |
| [test_rnd.py](../test/test_rnd.py) | random UART, SPI and I2C traffic | data and rates that nobody<br>chose | `make test-par M=test_rnd` | 3 min |
| [test_usecases.py](../test/test_usecases.py) | an I2C sensor that stretches one read;<br>UART, SPI and I2C loaded in turn | the two uses that the<br>competition names | `make test-par`<br>`M=test_usecases` | 49 s |
| [test_extras.py](../test/test_extras.py) | 1-Wire, DShot, LEDs, infrared, meters,<br>DALI, CEC, SENT, Wiegand, I2S, servo | protocols added after the<br>design was fixed | `make test-par M=test_extras` | 13 min |
| [test_f11.py](../test/test_f11.py) | HX711, MAX7219, TM1637, S/PDIF, SSI,<br>BiSS, Profibus, UPDI, SWIM, SD, J1850 | the same, a second group | `make test-par M=test_f11` | 13 min |
| [test_f12.py](../test/test_f12.py) | IRIG-B, PSI5, S.BUS, SpaceWire, quad<br>flash, Differential Manchester, LTC | the same, a third group | `make test-par M=test_f12` | 7 min |
| [test_hotswap.py](../test/test_hotswap.py) | programs loaded, started, stopped and<br>replaced while others run | the pads of the others must<br>not change in any clock | `make test-par`<br>`M=test_hotswap` | 11 min |
| [test_rows.py](../test/test_rows.py) | autobaud, USB edges, JTAG-to-SWD, PS/2<br>commands, monitors between two models | rows that had run on the<br>simulator only | `make test-par M=test_rows` | 10 min |
| [test_slow_host.py](../test/test_slow_host.py) | the trial programs behind a slow host | a late host must not damage<br>a frame | `make test-par`<br>`M=test_slow_host` | 4 min |
| [test_trial_tdm.py](../test/test_trial_tdm.py) | TDM audio | drawn for the flexibility<br>trial | `make test-par`<br>`M=test_trial_tdm` | 88 s |
| [test_trial_lpc.py](../test/test_trial_lpc.py) | LPC | drawn for the flexibility<br>trial | `make test-par`<br>`M=test_trial_lpc` | 2 min |
| [test_trial_em4100.py](../test/test_trial_em4100.py) | EM4100 | drawn for the flexibility<br>trial | `make test-par`<br>`M=test_trial_em4100` | 3 min |
| [test_trial_qi.py](../test/test_trial_qi.py) | Qi backchannel | drawn for the flexibility<br>trial | `make test-par`<br>`M=test_trial_qi` | 4 min |
| [test_trial_maple.py](../test/test_trial_maple.py) | SEGA Maple | drawn for the flexibility<br>trial | `make test-par`<br>`M=test_trial_maple` | 2 min |
| [test_trial_joybus.py](../test/test_trial_joybus.py) | Joybus | the protocol added after the<br>freeze | `make test-par`<br>`M=test_trial_joybus` | 70 s |

## One RTL block alone

A test drives one module and compares it with the same part of the simulator.

| File | What it checks | Why | How to run | Time |
|---|---|---|---|---|
| [jspe_arb/test_jspe_arb.py](../test/unit/jspe_arb/test_jspe_arb.py) | who may read the program memory | a lost grant stops an engine | `make unit B=jspe_arb` | not timed yet |
| [jspe_engine/test_jspe_engine.py](../test/unit/jspe_engine/test_jspe_engine.py) | an engine against recorded runs<br>of the simulator, with random<br>programs | compares registers that no pad<br>shows | `make unit B=jspe_engine` | not timed yet |
| [jspe_eth_rx/test_jspe_eth_rx.py](../test/unit/jspe_eth_rx/test_jspe_eth_rx.py) | the Ethernet receiver against<br>known frames | reaches line errors faster<br>than the whole chip | `make unit B=jspe_eth_rx` | not timed yet |
| [jspe_feed/test_jspe_feed.py](../test/unit/jspe_feed/test_jspe_feed.py) | the feeder that streams bytes<br>from memory | order and length of a stream | `make unit B=jspe_feed` | not timed yet |
| [jspe_fifo/test_jspe_fifo.py](../test/unit/jspe_fifo/test_jspe_fifo.py) | the byte queues | full, empty and both at once | `make unit B=jspe_fifo` | not timed yet |
| [jspe_lfsr/test_jspe_lfsr.py](../test/unit/jspe_lfsr/test_jspe_lfsr.py) | the checksum unit | every CRC of every protocol<br>uses it | `make unit B=jspe_lfsr` | not timed yet |
| [jspe_link/test_jspe_link.py](../test/unit/jspe_link/test_jspe_link.py) | the host link, with a host that<br>sends UART bytes | every load and every byte<br>passes here | `make unit B=jspe_link` | not timed yet |
| [jspe_pins/test_jspe_pins.py](../test/unit/jspe_pins/test_jspe_pins.py) | input filter and output pads | a pad belongs to one owner | `make unit B=jspe_pins` | not timed yet |
| [jspe_sig/test_jspe_sig.py](../test/unit/jspe_sig/test_jspe_sig.py) | the shared flags | engines start each other with<br>them | `make unit B=jspe_sig` | not timed yet |

## More runs of the RTL and the netlist

Not part of `make test`: they need more time, another tool or the netlist of the layout.

| File | What it checks | Why | How to run | Time |
|---|---|---|---|---|
| [cycles_rtl.py](../test/cycles_rtl.py) | cycle counts of five scenarios, RTL against<br>simulator | the timing tables come<br>from the simulator | `make cycles-rtl` | 1 min |
| [long_echo_rtl.py](../test/long_echo_rtl.py) | 100 KB through an echo program at each link<br>rate | an error that needs many<br>bytes to show | `make long-echo` | 16 min |
| [edge_delay.py](../test/edge_delay.py) | the system tests with input edges one clock<br>late at random | a synchronizer may see<br>an edge one clock later | `make edge-delay` | 22 min |
| [real_rate_rtl.py](../test/real_rate_rtl.py) | EM4100 and Qi at their real bit rate | the trial ran them with<br>a shorter bit time | `make real-rate` | 24 min |
| [power_gl.py](../test/power_gl.py) | activity of the netlist in three workloads | the source of the power<br>figures | `make power-vcd` | not timed |
| [power_replay.py](../test/power_replay.py) | recorded workloads on the netlist | power per scenario | `make power-replay` | not timed |
| [interop_openocd.py](../test/interop_openocd.py) | OpenOCD debugs through the simulated pads | a partner that we did<br>not write | `make interop` | 5 min |
| [interop_usbip.py](../test/interop_usbip.py) | Linux detects the USB device of the simulator | the same, for USB | `make interop-usbip` | 1 min |
| [interop_usbip_rtl.py](../test/interop_usbip_rtl.py) | the same with the RTL | shows that the RTL<br>answers as the simulator<br>does | `make interop-usbip-rtl` | 10 min |
| [interop_arp_rtl.py](../test/interop_arp_rtl.py) | Linux resolves the chip's address over<br>Ethernet and pings it | the same, for Ethernet<br>in both directions | `make interop-arp-rtl` | 5 min |
| [sdf_cases.v](../test/sdf_cases.v) | the self-test of our setup and hold checker | the checker must find a<br>planted violation | `make sdf-cases` | 1 s |
| [sdf_cases.sdf](../test/sdf_cases.sdf) | the delays for these cases | part of the self-test | `make sdf-cases` | 1 s |

## Assembler, simulator and programs

The programs run on the simulator against partner models, which were written from the protocol, not from the program. Needs `. .venv/bin/activate`.

| File | What it checks | Why | How to run | Time |
|---|---|---|---|---|
| [test_toolchain.py](../sw/tests/test_toolchain.py) | instruction encodings,<br>directives, assembler errors,<br>images | a wrong word would<br>look like a wrong<br>chip | `pytest -q sw/tests/test_toolchain.py` | not timed yet |
| [test_iss.py](../sw/tests/test_iss.py) | what each instruction does,<br>against plain Python arithmetic | the simulator is the<br>reference of the RTL | `pytest -q sw/tests/test_iss.py` | not timed yet |
| [test_blocks.py](../sw/tests/test_blocks.py) | shifter, timer, events,<br>watchers, streams, pins, shared<br>blocks | the same, per block | `pytest -q sw/tests/test_blocks.py` | not timed yet |
| [test_timing.py](../sw/tests/test_timing.py) | when an instruction is fetched,<br>in every slot phase and slot<br>map | the base of every<br>timing promise | `pytest -q sw/tests/test_timing.py` | not timed yet |
| [test_first.py](../sw/tests/test_first.py) | deadline paths, ready-made<br>transfers, timing at the pads | the risky points of<br>the first spec review | `pytest -q sw/tests/test_first.py` | not timed yet |
| [test_cover.py](../sw/tests/test_cover.py) | every guard, event, pin action,<br>jump and FIFO limit, one by one | no instruction case<br>may stay untested | `pytest -q sw/tests/test_cover.py` | not timed yet |
| [test_bounds.py](../sw/tests/test_bounds.py) | the assembler's bound against<br>the measured time of every<br>`.deadline` path | a bound that is too<br>short would be a<br>false promise | `pytest -q sw/tests/test_bounds.py` | not timed yet |
| [test_sweep.py](../sw/tests/test_sweep.py) | the same for every guarded<br>instruction of every program | covers the programs<br>without a `.deadline` | `pytest -q sw/tests/test_sweep.py` | not timed yet |
| [test_sweep_trial.py](../sw/tests/test_sweep_trial.py) | the same for the five trial<br>programs | they have no<br>`.deadline` | `pytest -q sw/tests/test_sweep_trial.py` | not timed yet |
| [test_lint.py](../sw/tests/test_lint.py) | reading a register before it is<br>written | the RTL does not<br>reset every register | `pytest -q sw/tests/test_lint.py` | not timed yet |
| [test_lint_gaps.py](../sw/tests/test_lint_gaps.py) | two former gaps of that check | keeps them closed | `pytest -q sw/tests/test_lint_gaps.py` | not timed yet |
| [test_feed.py](../sw/tests/test_feed.py) | the feeder: order, length,<br>pause, refusals | long frames come<br>through it | `pytest -q sw/tests/test_feed.py` | not timed yet |
| [test_hostlink.py](../sw/tests/test_hostlink.py) | an image through the host link<br>against a direct load | both ways must give<br>the same chip | `pytest -q sw/tests/test_hostlink.py` | not timed yet |
| [test_host_link.py](../sw/tests/test_host_link.py) | host/jspe.py on a fake RP2350:<br>reload, buffer wrap, bad<br>arguments | host code cannot run<br>on a board yet | `pytest -q sw/tests/test_host_link.py` | not timed yet |
| [test_uart_link.py](../sw/tests/test_uart_link.py) | the host's UART path and the<br>scenario player | the slower of the two<br>host links | `pytest -q sw/tests/test_uart_link.py` | not timed yet |
| [test_pio_link.py](../sw/tests/test_pio_link.py) | the host's PIO link on a PIO<br>model | the faster of the two<br>host links | `pytest -q sw/tests/test_pio_link.py` | not timed yet |
| [test_link_noise.py](../sw/tests/test_link_noise.py) | random and damaged bytes from<br>chip to host | the link has no<br>checksum | `pytest -q sw/tests/test_link_noise.py` | not timed yet |
| [test_demo_board.py](../sw/tests/test_demo_board.py) | the demo board script with a<br>fake RP2350 | found errors before<br>there is a board | `pytest -q sw/tests/test_demo_board.py` | not timed yet |
| [test_host_examples.py](../sw/tests/test_host_examples.py) | the host examples, unchanged,<br>with a fake board | an example that does<br>not run helps nobody | `pytest -q sw/tests/test_host_examples.py` | not timed yet |
| [test_scenario.py](../sw/tests/test_scenario.py) | the scenario checker and its<br>simulator backend | a bench with a<br>conflict must be<br>refused | `pytest -q sw/tests/test_scenario.py` | not timed yet |
| [test_hotswap.py](../sw/tests/test_hotswap.py) | the hot-swap demo on the<br>simulator | the same sequence as<br>on the RTL | `pytest -q sw/tests/test_hotswap.py` | not timed yet |
| [test_fit.py](../sw/tests/test_fit.py) | which programs fit together,<br>and the tables of the budgets<br>page | a wrong "fits" costs<br>the user a debug<br>session | `pytest -q sw/tests/test_fit.py` | not timed yet |
| [test_usecases.py](../sw/tests/test_usecases.py) | the two uses that the<br>competition names | twin of the RTL test | `pytest -q sw/tests/test_usecases.py` | not timed yet |
| [test_variants.py](../sw/tests/test_variants.py) | SPI and I2C variants of the<br>verification plan | planned cases without<br>a file of their own | `pytest -q sw/tests/test_variants.py` | not timed yet |
| [test_modes_cover.py](../sw/tests/test_modes_cover.py) | protocol rows that had no test<br>of their own | closes the gaps of<br>the mode table | `pytest -q sw/tests/test_modes_cover.py` | not timed yet |
| [test_rnd.py](../sw/tests/test_rnd.py) | seeded random traffic for the<br>programs | data, rates and<br>errors that nobody<br>chose | `pytest -q sw/tests/test_rnd.py` | not timed yet |
| [test_backlog.py](../sw/tests/test_backlog.py) | measurements for ideas:<br>software DMA, timer capture,<br>bridges | numbers for<br>decisions, not<br>features | `pytest -q sw/tests/test_backlog.py` | not timed yet |
| [test_uart.py](../sw/tests/test_uart.py) | UART rates, formats, errors,<br>inverted line, 300 baud | the limits of the<br>program, on both<br>sides | `pytest -q sw/tests/test_uart.py` | not timed yet |
| [test_uart_family.py](../sw/tests/test_uart_family.py) | UART options and the layers on<br>a UART | the same for every<br>option | `pytest -q sw/tests/test_uart_family.py` | not timed yet |
| [test_uart_mon.py](../sw/tests/test_uart_mon.py) | UART monitor, both directions,<br>timestamps | a monitor must not<br>disturb the line | `pytest -q sw/tests/test_uart_mon.py` | not timed yet |
| [test_spi.py](../sw/tests/test_spi.py) | SPI controller and target | the limits of the<br>program, on both<br>sides | `pytest -q sw/tests/test_spi.py` | not timed yet |
| [test_spi_family.py](../sw/tests/test_spi_family.py) | SPI options in several<br>configurations and slot phases | error and negative<br>cases too | `pytest -q sw/tests/test_spi_family.py` | not timed yet |
| [test_spi_mon.py](../sw/tests/test_spi_mon.py) | SPI monitor, both data lines | the same as the UART<br>monitor | `pytest -q sw/tests/test_spi_mon.py` | not timed yet |
| [test_i2c.py](../sw/tests/test_i2c.py) | I2C controller and target, with<br>slow edges and stretching | the limits of the<br>program, on both<br>sides | `pytest -q sw/tests/test_i2c.py` | not timed yet |
| [test_i2c_family.py](../sw/tests/test_i2c_family.py) | I2C options | the same for every<br>option | `pytest -q sw/tests/test_i2c_family.py` | not timed yet |
| [test_i2c_mon.py](../sw/tests/test_i2c_mon.py) | I2C monitor | the bus must be<br>identical without it | `pytest -q sw/tests/test_i2c_mon.py` | not timed yet |
| [test_mon1.py](../sw/tests/test_mon1.py) | a monitor between two other<br>engines of the same chip | monitor and bus at<br>the same time | `pytest -q sw/tests/test_mon1.py` | not timed yet |
| [test_monitor_host.py](../sw/tests/test_monitor_host.py) | the host's decoder of monitor<br>data | the second half of a<br>monitor | `pytest -q sw/tests/test_monitor_host.py` | not timed yet |
| [test_bridge.py](../sw/tests/test_bridge.py) | UART to SPI and I2C to UART | the data never passes<br>through the host | `pytest -q sw/tests/test_bridge.py` | not timed yet |
| [test_concurrent.py](../sw/tests/test_concurrent.py) | CAN and UART in one image | each pad must move as<br>in its own image | `pytest -q sw/tests/test_concurrent.py` | not timed yet |
| [test_can.py](../sw/tests/test_can.py) | CAN 2.0A frames both ways, with<br>clock offset | the first protocol<br>that was not planned | `pytest -q sw/tests/test_can.py` | not timed yet |
| [test_can2b.py](../sw/tests/test_can2b.py) | CAN 2.0B, all build options | extended frames and<br>resynchronisation | `pytest -q sw/tests/test_can2b.py` | not timed yet |
| [test_usb.py](../sw/tests/test_usb.py) | USB low-speed device on the<br>line | the base of the USB<br>tests | `pytest -q sw/tests/test_usb.py` | not timed yet |
| [test_usb_dev.py](../sw/tests/test_usb_dev.py) | USB device options | CRC5, reset<br>detection, power | `pytest -q sw/tests/test_usb_dev.py` | not timed yet |
| [test_usb_edges.py](../sw/tests/test_usb_edges.py) | USB with slow edges and<br>crossover | real edges take 75 to<br>300 ns | `pytest -q sw/tests/test_usb_edges.py` | not timed yet |
| [test_usb_enum.py](../sw/tests/test_usb_enum.py) | a whole enumeration over the<br>host link | what a PC does first | `pytest -q sw/tests/test_usb_enum.py` | not timed yet |
| [test_usb_hc.py](../sw/tests/test_usb_hc.py) | USB host, also against our own<br>device | the other side of the<br>bus | `pytest -q sw/tests/test_usb_hc.py` | not timed yet |
| [test_usb_sniff.py](../sw/tests/test_usb_sniff.py) | USB sniffer | a passive role | `pytest -q sw/tests/test_usb_sniff.py` | not timed yet |
| [test_usb_tx.py](../sw/tests/test_usb_tx.py) | USB transmitter: handshakes,<br>data, turnaround | the answer has to<br>come in time | `pytest -q sw/tests/test_usb_tx.py` | not timed yet |
| [test_eth.py](../sw/tests/test_eth.py) | RMII and MII from one engine,<br>measured | shows what is too<br>fast | `pytest -q sw/tests/test_eth.py` | not timed yet |
| [test_eth_tx.py](../sw/tests/test_eth_tx.py) | 10BASE-T frames from memory<br>with their checksum | a frame that Linux<br>accepts | `pytest -q sw/tests/test_eth_tx.py` | not timed yet |
| [test_eth_probe.py](../sw/tests/test_eth_probe.py) | 10BASE-T transmit without extra<br>hardware | the measurement<br>behind the receive<br>block | `pytest -q sw/tests/test_eth_probe.py` | not timed yet |
| [test_eth_rx_model.py](../sw/tests/test_eth_rx_model.py) | the choices of the receive<br>decoder | made before the RTL | `pytest -q sw/tests/test_eth_rx_model.py` | not timed yet |
| [test_eth_rx_stim.py](../sw/tests/test_eth_rx_stim.py) | the Ethernet test kit itself | a wrong kit would<br>accept a wrong<br>receiver | `pytest -q sw/tests/test_eth_rx_stim.py` | not timed yet |
| [test_eth_rx_iss.py](../sw/tests/test_eth_rx_iss.py) | the simulator's Ethernet<br>receiver with line errors | the reference of the<br>RTL block | `pytest -q sw/tests/test_eth_rx_iss.py` | not timed yet |
| [test_eth_rx_host.py](../sw/tests/test_eth_rx_host.py) | the host's ring of received<br>frames | slots are reused<br>under load | `pytest -q sw/tests/test_eth_rx_host.py` | not timed yet |
| [test_eth_arp.py](../sw/tests/test_eth_arp.py) | a reply to ARP | the software of the<br>Linux test | `pytest -q sw/tests/test_eth_arp.py` | not timed yet |
| [test_lp.py](../sw/tests/test_lp.py) | link pulses and autonegotiation<br>words | a link needs them<br>before any frame | `pytest -q sw/tests/test_lp.py` | not timed yet |
| [test_mdio.py](../sw/tests/test_mdio.py) | MDIO controller and PHY<br>emulator | the set-up bus of an<br>Ethernet PHY | `pytest -q sw/tests/test_mdio.py` | not timed yet |
| [test_crc32.py](../sw/tests/test_crc32.py) | CRC-32 against zlib | an outside reference | `pytest -q sw/tests/test_crc32.py` | not timed yet |
| [test_jtag.py](../sw/tests/test_jtag.py) | JTAG controller and target | against a model of<br>the TAP states | `pytest -q sw/tests/test_jtag.py` | not timed yet |
| [test_swd.py](../sw/tests/test_swd.py) | SWD host and target | against a model of<br>the debug port | `pytest -q sw/tests/test_swd.py` | not timed yet |
| [test_swo.py](../sw/tests/test_swo.py) | trace output over UART and<br>Manchester | receive only | `pytest -q sw/tests/test_swo.py` | not timed yet |
| [test_ps2.py](../sw/tests/test_ps2.py) | PS/2 device and host, keyboard<br>and mouse | both roles | `pytest -q sw/tests/test_ps2.py` | not timed yet |
| [test_notdesigned.py](../sw/tests/test_notdesigned.py) | WS2812 and Manchester | the first two<br>programs outside the<br>plan | `pytest -q sw/tests/test_notdesigned.py` | not timed yet |
| [test_measure.py](../sw/tests/test_measure.py) | meter and frequency programs | accuracy, limits,<br>glitches | `pytest -q sw/tests/test_measure.py` | not timed yet |
| [test_measure_host.py](../sw/tests/test_measure_host.py) | the host side of these programs | units and overflow | `pytest -q sw/tests/test_measure_host.py` | not timed yet |
| [test_margin.py](../sw/tests/test_margin.py) | the timing margin script at<br>known points | the script itself<br>must be right | `pytest -q sw/tests/test_margin.py` | not timed yet |
| [test_faults.py](../sw/tests/test_faults.py) | each fault build: one fault, in<br>its place | the default build<br>must stay unchanged | `pytest -q sw/tests/test_faults.py` | not timed yet |
| [test_ei1.py](../sw/tests/test_ei1.py) | random fault campaigns | every injected fault<br>is reported once | `pytest -q sw/tests/test_ei1.py` | not timed yet |
| [test_extras_bus.py](../sw/tests/test_extras_bus.py) | DALI, CEC, SENT, Wiegand, I2S | programs added later,<br>against models | `pytest -q sw/tests/test_extras_bus.py` | not timed yet |
| [test_extras_meas.py](../sw/tests/test_extras_meas.py) | PWM, servo, PPM, quadrature,<br>tachometer, HC-SR04 | the same | `pytest -q sw/tests/test_extras_meas.py` | not timed yet |
| [test_extras_pulse.py](../sw/tests/test_extras_pulse.py) | DShot, SK6812, APA102, infrared | the same | `pytest -q sw/tests/test_extras_pulse.py` | not timed yet |
| [test_extras_wire.py](../sw/tests/test_extras_wire.py) | 1-Wire, DHT22 | the same | `pytest -q sw/tests/test_extras_wire.py` | not timed yet |
| [test_f11_audio.py](../sw/tests/test_f11_audio.py) | S/PDIF transmitter | the same | `pytest -q sw/tests/test_f11_audio.py` | not timed yet |
| [test_f11_can.py](../sw/tests/test_f11_can.py) | CAN behind a transceiver with<br>delay | the same | `pytest -q sw/tests/test_f11_can.py` | not timed yet |
| [test_f11_display.py](../sw/tests/test_f11_display.py) | TM1637, MAX7219 | the same | `pytest -q sw/tests/test_f11_display.py` | not timed yet |
| [test_f11_encoder.py](../sw/tests/test_f11_encoder.py) | SSI and BiSS-C | the same | `pytest -q sw/tests/test_f11_encoder.py` | not timed yet |
| [test_f11_j1850.py](../sw/tests/test_f11_j1850.py) | J1850 VPW and PWM | the same | `pytest -q sw/tests/test_f11_j1850.py` | not timed yet |
| [test_f11_motion.py](../sw/tests/test_f11_motion.py) | step and direction | the same | `pytest -q sw/tests/test_f11_motion.py` | not timed yet |
| [test_f11_profibus.py](../sw/tests/test_f11_profibus.py) | Profibus-DP UART layer | the same | `pytest -q sw/tests/test_f11_profibus.py` | not timed yet |
| [test_f11_sd.py](../sw/tests/test_f11_sd.py) | SD card in SPI mode | the same | `pytest -q sw/tests/test_f11_sd.py` | not timed yet |
| [test_f11_sensor.py](../sw/tests/test_f11_sensor.py) | HX711 | the same | `pytest -q sw/tests/test_f11_sensor.py` | not timed yet |
| [test_f11_swim.py](../sw/tests/test_f11_swim.py) | SWIM | the same | `pytest -q sw/tests/test_f11_swim.py` | not timed yet |
| [test_f11_updi.py](../sw/tests/test_f11_updi.py) | UPDI programmer and target | the same | `pytest -q sw/tests/test_f11_updi.py` | not timed yet |
| [test_f12_dman.py](../sw/tests/test_f12_dman.py) | Differential Manchester | the same | `pytest -q sw/tests/test_f12_dman.py` | not timed yet |
| [test_f12_eth.py](../sw/tests/test_f12_eth.py) | ARP and UDP frames over<br>10BASE-T and MII | the same | `pytest -q sw/tests/test_f12_eth.py` | not timed yet |
| [test_f12_irig.py](../sw/tests/test_f12_irig.py) | IRIG-B | the same | `pytest -q sw/tests/test_f12_irig.py` | not timed yet |
| [test_f12_ltc.py](../sw/tests/test_f12_ltc.py) | SMPTE LTC | the same | `pytest -q sw/tests/test_f12_ltc.py` | not timed yet |
| [test_f12_psi5.py](../sw/tests/test_f12_psi5.py) | PSI5 | the same | `pytest -q sw/tests/test_f12_psi5.py` | not timed yet |
| [test_f12_qspi.py](../sw/tests/test_f12_qspi.py) | quad flash read | the same | `pytest -q sw/tests/test_f12_qspi.py` | not timed yet |
| [test_f12_sbus.py](../sw/tests/test_f12_sbus.py) | S.BUS | the same | `pytest -q sw/tests/test_f12_sbus.py` | not timed yet |
| [test_f12_spdif.py](../sw/tests/test_f12_spdif.py) | S/PDIF receiver | the same | `pytest -q sw/tests/test_f12_spdif.py` | not timed yet |
| [test_f12_spw.py](../sw/tests/test_f12_spw.py) | SpaceWire bits | the same | `pytest -q sw/tests/test_f12_spw.py` | not timed yet |
| [test_f12_usbfs.py](../sw/tests/test_f12_usbfs.py) | USB full speed, measured only | shows why it does not<br>fit | `pytest -q sw/tests/test_f12_usbfs.py` | not timed yet |
| [test_trial_tdm.py](../sw/tests/test_trial_tdm.py) | TDM audio | criteria 1 and 2 of<br>the flexibility trial | `pytest -q sw/tests/test_trial_tdm.py` | not timed yet |
| [test_trial_lpc.py](../sw/tests/test_trial_lpc.py) | LPC | the same | `pytest -q sw/tests/test_trial_lpc.py` | not timed yet |
| [test_trial_em4100.py](../sw/tests/test_trial_em4100.py) | EM4100 | the same | `pytest -q sw/tests/test_trial_em4100.py` | not timed yet |
| [test_trial_qi.py](../sw/tests/test_trial_qi.py) | Qi backchannel | the same | `pytest -q sw/tests/test_trial_qi.py` | not timed yet |
| [test_trial_maple.py](../sw/tests/test_trial_maple.py) | SEGA Maple | the same | `pytest -q sw/tests/test_trial_maple.py` | not timed yet |
| [test_trial_joybus.py](../sw/tests/test_trial_joybus.py) | Joybus | the protocol added<br>after the freeze | `pytest -q sw/tests/test_trial_joybus.py` | not timed yet |
| [test_trial_draw.py](../sw/tests/test_trial_draw.py) | the public draw and its pool | anyone can repeat it | `pytest -q sw/tests/test_trial_draw.py` | not timed yet |
| [test_trial_template.py](../sw/tests/test_trial_template.py) | the template for a new protocol | a newcomer starts<br>with it | `pytest -q`<br>`sw/tests/test_trial_template.py` | not timed yet |
| [test_header_words.py](../sw/tests/test_header_words.py) | the word count in every program<br>header | pages are written<br>from the headers | `pytest -q sw/tests/test_header_words.py` | not timed yet |
| [test_cleo_sh.py](../sw/tests/test_cleo_sh.py) | the command line of cleo.sh and<br>the list of entry points | everything must be<br>reachable from one<br>script | `pytest -q sw/tests/test_cleo_sh.py` | not timed yet |
| [test_doc_lint.py](../sw/tests/test_doc_lint.py) | the document check with a new<br>protocol in the tree | a reader's own<br>protocol must not<br>break it | `pytest -q sw/tests/test_doc_lint.py` | not timed yet |
| [test_prompt_list.py](../sw/tests/test_prompt_list.py) | the public prompt list | it must not show<br>private text | `pytest -q sw/tests/test_prompt_list.py` | not timed yet |

## A second model, and the host code in MicroPython

| File | What it checks | Why | How to run | Time |
|---|---|---|---|---|
| [diff_test.py](../sw/indep/diff_test.py) | random and directed programs on both<br>models, pads only | the second model was written from<br>the documents only | `./cleo.sh indep-model` | 5 min |
| [test_indep.py](../sw/indep/test_indep.py) | fixed seeds of that comparison | the part that CI runs | `pytest -q sw/indep` | 1 min |
| [plant.py](../sw/indep/plant.py) | planted faults in the second model | the comparison must be able to fail | `./cleo.sh indep-faults` | 20 min |
| [faults.txt](../sw/indep/faults.txt) | the list of planted faults | part of plant.py | `./cleo.sh indep-faults` | 20 min |
| [run_micropython.py](../sw/tests/run_micropython.py) | host/ in the real MicroPython<br>interpreter | MicroPython is not CPython | `./cleo.sh micropython` | 2 min |
| [micropython/cases.py](../sw/tests/micropython/cases.py) | the cases that run inside it | part of run_micropython.py | `./cleo.sh micropython` | 2 min |

## Benches in YAML

Each file is a whole test without Python: programs, traffic and expected values.

| File | What it checks | Why | How to run | Time |
|---|---|---|---|---|
| [uart_echo.yaml](../scenarios/uart_echo.yaml) | UART echo | the bench to start from | `make scenario S=scenarios/uart_echo.yaml` | seconds |
| [bridge_uart_spi.yaml](../scenarios/bridge_uart_spi.yaml) | UART to SPI | two engines | `make scenario S=scenarios/bridge_uart_spi.yaml` | seconds |
| [can_uart.yaml](../scenarios/can_uart.yaml) | CAN next to UART | two protocols | `make scenario S=scenarios/can_uart.yaml` | seconds |
| [fault_campaign_uart.yaml](../scenarios/fault_campaign_uart.yaml) | UART with injected<br>errors | faults from a file | `make scenario`<br>`S=scenarios/fault_campaign_uart.yaml` | seconds |
| [i2c_sensor_stretch.yaml](../scenarios/i2c_sensor_stretch.yaml) | an I2C sensor that<br>stretches one read | a use that the<br>competition names | `make scenario`<br>`S=scenarios/i2c_sensor_stretch.yaml` | seconds |
| [joybus_pad.yaml](../scenarios/joybus_pad.yaml) | a game controller | the protocol added after<br>the freeze | `make scenario S=scenarios/joybus_pad.yaml` | seconds |
| [meter.yaml](../scenarios/meter.yaml) | frequency<br>measurement | a program without a bus | `make scenario S=scenarios/meter.yaml` | seconds |
| [uart_monitor.yaml](../scenarios/uart_monitor.yaml) | a UART monitor | a passive role | `make scenario S=scenarios/uart_monitor.yaml` | seconds |
| [usb_enum.yaml](../scenarios/usb_enum.yaml) | USB enumeration | the longest sequence | `make scenario S=scenarios/usb_enum.yaml` | seconds |

## The chip in the browser

Details: [simulator](../simulator/README.md#what-is-compared-with-what). All of it: `./cleo.sh sim-check`, 6 min.

| File | What it checks | Why | How to run | Time |
|---|---|---|---|---|
| [test/recordings.txt](../simulator/test/recordings.txt) | which system tests are recorded and<br>replayed | the same traffic as on the<br>RTL | `./cleo.sh sim-check` | part of 6 min |
| [test/record.sh](../simulator/test/record.sh) | records them on the RTL with Icarus | the reference | `simulator/test/record.sh` | 2 min |
| [test/replay.sh](../simulator/test/replay.sh) | starts replay.mjs | no Node needed on the<br>computer | `simulator/test/replay.sh` | 1 min |
| [test/replay.mjs](../simulator/test/replay.mjs) | WebAssembly against the recordings,<br>every pad before every clock edge | the browser must show the<br>real chip | `simulator/test/replay.sh` | 1 min |
| [test/ram.sh](../simulator/test/ram.sh) | the RAM of the page against IHP's<br>model, and a planted error | the page cannot use the PDK's<br>model | `simulator/test/ram.sh` | 20 s |
| [test/parts.sh](../simulator/test/parts.sh) | starts the three files below | one command | `simulator/test/parts.sh` | 2 min |
| [test/parts.mjs](../simulator/test/parts.mjs) | terminal, sensor, flash, keyboard<br>and decoders against the Python<br>models | a wrong part looks like a<br>wrong chip | `simulator/test/parts.sh` | 2 min |
| [test/bench.mjs](../simulator/test/bench.mjs) | the examples of the page | what a visitor clicks first | `simulator/test/parts.sh` | 2 min |
| [test/editor.mjs](../simulator/test/editor.mjs) | the program editor with every<br>program of the library | your own program goes through<br>it | `simulator/test/parts.sh` | 2 min |
| [test/pages.py](../simulator/test/pages.py) | the page in Chrome and Firefox, with<br>the keyboard | the only test that sees the<br>page | `./cleo.sh sim-check` | 1 min |
| [app/check.html](../simulator/app/check.html) | the comparison in the visitor's own<br>browser | another browser may differ | open it: `./cleo.sh sim` | 1 min |

## The FPGA prototype

What ran on a board: [results](../fpga/README.md#results-on-the-board).

| File | What it checks | Why | How to run | Time |
|---|---|---|---|---|
| [sim/run.py](../fpga/sim/run.py) | the whole board design with models of its<br>parts, every demo | errors show before a build of<br>15 min | `./cleo.sh fpga` | 20 min |
| [sim/test_same.py](../fpga/sim/test_same.py) | the simulation uses the ROMs and texts of the<br>board | the simulation must be of the<br>thing that runs | `./cleo.sh fpga` | 1 min |
| [sim/test_tools.py](../fpga/sim/test_tools.py) | the scripts around the board, without a board | the board was used remotely | `./cleo.sh fpga` | 1 min |
| [formal/run.py](../fpga/formal/run.py) | the block RAM equals IHP's model of the SRAM | the FPGA has no such macro | `./cleo.sh fpga` | 1 min |
| [formal/fv_sram_eq.v](../fpga/formal/fv_sram_eq.v) | the property of that proof | part of run.py | `./cleo.sh fpga` | 1 min |
| [tools/check_pins.py](../fpga/tools/check_pins.py) | every pin against the maker's constraint file | a wrong pin can damage a board | `./cleo.sh fpga` | 1 s |
| [tools/check_ila.py](../fpga/tools/check_ila.py) | recordings from the board, replayed in the<br>simulator | shows that the board did what the<br>simulator says | `./cleo.sh`<br>`fpga-board check <captures>` | 2 min |

## Proofs

One row per block, with its job, properties, planted errors and result: [formal](../formal/README.md#proof-blocks).

| File | What it checks | Why | How to run | Time |
|---|---|---|---|---|
| [formal/RESULTS.md](../formal/RESULTS.md) | every property of every block | all inputs, not only the tested<br>ones | `./cleo.sh formal`<br>`BLOCK=all` | 30 min |
| [mutate.py](../scripts/mutate.py) | planted errors in the RTL: a proof<br>must fail | a proof that cannot fail shows<br>nothing | `make mutate B=<block>` | 10 s and up |
| [equiv.py](../scripts/equiv.py) | src/ against the RTL before its last<br>changes | a late change must not alter old<br>behaviour | `make equiv` | 2 min |
| [neteq.py](../scripts/neteq.py) | the routed netlist against the RTL | the layout tools change the logic | `./cleo.sh netlist-proof` | 1 min |
| [x_sat.sh](../scripts/x_sat.sh) | can an unknown bit after power-up<br>reach a pad | explains three gate-level<br>failures from X | `./cleo.sh x-check` | 3 min |
| [hardcaml_equiv.sh](../scripts/hardcaml_equiv.sh) | the Hardcaml port against the Verilog | two sources of one chip | `./cleo.sh hardcaml` | 5 min |

## Comparisons with outside tools, and margins

| File | What it checks | Why | How to run | Time |
|---|---|---|---|---|
| [hardcaml_sim.sh](../scripts/hardcaml_sim.sh) | the Hardcaml port in its own simulator,<br>against ours | a third simulator | `./cleo.sh hardcaml-sim` | 2 min |
| [src_hardcaml/sim/lockstep.ml](../src_hardcaml/sim/lockstep.ml) | the comparison of that run | part of hardcaml_sim.sh | `./cleo.sh hardcaml-sim` | 2 min |
| [sigrok_run.py](../scripts/sigrok_run.py) | sigrok's decoders on the pads of the chip | decoders that we did not<br>write | `./cleo.sh sigrok` | 12 min |
| [margin.py](../scripts/margin.py) | how far a partner's timing may be off | the limits in the tables | `./cleo.sh margin` | 15 min |
| [pio_check_pico.py](../scripts/pio_check_pico.py) | our PIO model against Raspberry Pi's<br>examples | the host link was tested<br>on that model | `./cleo.sh pio-check` | 3 min |
| [pio_check_xemu.py](../scripts/pio_check_xemu.py) | the same against a second emulator | two references | `./cleo.sh pio-check` | 3 min |
| [diagrams/gen/spice.py](../diagrams/gen/spice.py) | the external circuits in ngspice, each<br>value with its limit | wiring advice must be<br>right | `./cleo.sh spice` | 1 min |
| [tools/driver_bench/run.sh](../tools/driver_bench/run.sh) | stock Linux drivers and OpenOCD against<br>Cleo with faults | the use that the bench<br>is made for | `./cleo.sh driver-bench` | 5 min |
| [tools/driver_bench/matrix.py](../tools/driver_bench/matrix.py) | its rows: driver, fault, expected verdict | part of run.sh | `./cleo.sh driver-bench` | 5 min |
| [tools/driver_bench/openocd_faults.py](../tools/driver_bench/openocd_faults.py) | its OpenOCD rows | part of run.sh | `./cleo.sh driver-bench`<br>`FAULTS=openocd` | 2 min |

## Documents, drawings and set-up

| File | What it checks | Why | How to run | Time |
|---|---|---|---|---|
| [doc_lint.py](../scripts/doc_lint.py) | links, counts, units, style, private<br>names | a page must not contradict the<br>repository | `./cleo.sh docs` | 30 s |
| [page_numbers.py](../scripts/page_numbers.py) | every number on every page against its<br>source | numbers go stale | `./cleo.sh docs` | 30 s |
| [test_index.py](../scripts/test_index.py) | that every test file is in this index | a test that nobody finds is not<br>run | `./cleo.sh docs` | 1 s |
| [tutorial_check.py](../scripts/tutorial_check.py) | the programs and the output of the<br>tutorial | a reader types them | `./cleo.sh docs` | 1 min |
| [scn_load.py](../scripts/scn_load.py) | every program and scenario image loads,<br>one CRC user each | rules that the assembler does not<br>check | `./cleo.sh docs` | 30 s |
| [diagrams/gen/check.py](../diagrams/gen/check.py) | drawings: steps, both themes, pins<br>against the wiring page | a drawing can be wrong as well | `./cleo.sh docs` | 10 s |
| [check_packages.py](../scripts/check_packages.py) | installed versions against the lock<br>files | another version can give another<br>result | `./cleo.sh check` | 1 s |
| [workspace_check.sh](../scripts/workspace_check.sh) | every tool once, then the tests | is the set-up complete | `./cleo.sh check` | 2 min |
| [fresh_clone_check.sh](../scripts/fresh_clone_check.sh) | the commands of the guide in a new clone | the first minutes of a reader | `./cleo.sh fresh-clone` | 1 min |
| [guide_steps.sh](../scripts/guide_steps.sh) | the code blocks of the guide as written | the same, in the project's image | CI only | 10 min |

## Helpers and models

Not run alone.

| File | What it is | Used by |
|---|---|---|
| [tb.v](../test/tb.v) | test top of the whole chip, RTL or netlist | every system test |
| [gl_rand.v](../test/gl_rand.v) | flip-flops of the netlist with a random start<br>value | gate-level tests |
| [sdf_check.v](../test/sdf_check.v) | setup, hold and width checks, which Icarus leaves<br>out | `make sdf` |
| [sigrok_hook.py](../test/sigrok_hook.py) | records the pads for sigrok | sigrok_run.py |
| [cyclesim_rec.py](../test/cyclesim_rec.py) | records inputs and pads for the Hardcaml<br>simulation | hardcaml_sim.sh |
| [Makefile](../test/Makefile) | build of the system tests | `make test` |
| [Makefile](../test/unit/Makefile) | build of the block tests | `make unit` |
| [requirements.txt](../test/requirements.txt) | points to the list at the top | Tiny Tapeout's actions |
| [ihp_sram/RM_IHPSG13_1P_512x16_c2_bm_bist.v](../test/ihp_sram/RM_IHPSG13_1P_512x16_c2_bm_bist.v) | IHP's simulation model of the SRAM, outer part | every RTL test |
| [ihp_sram/RM_IHPSG13_1P_core_behavioral_bm_bist.v](../test/ihp_sram/RM_IHPSG13_1P_core_behavioral_bm_bist.v) | the same model, memory core | every RTL test |
| [jspe_engine/iss_trace.py](../test/unit/jspe_engine/iss_trace.py) | records what one engine sees in the simulator | the engine test |
| [jspe_fifo/tb_jspe_fifo.v](../test/unit/jspe_fifo/tb_jspe_fifo.v) | test top with both widths of the queue | the FIFO test |
| [conftest.py](../sw/tests/conftest.py) | markers and coverage of the test run | every file of sw/tests/ |
| [harness.py](../sw/tests/harness.py) | assemble, start, drive pads, measure delays | most files of sw/tests/ |
| [models.py](../sw/tests/models.py) | partner models of UART, SPI, I2C, CAN, JTAG, SWD,<br>PS/2, USB, MDIO | simulator and RTL tests |
| [spi_models.py](../sw/tests/spi_models.py) | partner models of the SPI options | test_spi_family.py |
| [extras_models.py](../sw/tests/extras_models.py) | partner models of the extras | test_extras_*.py |
| [f11_models.py](../sw/tests/f11_models.py) | partner models of family 11 | test_f11_*.py |
| [f12_models.py](../sw/tests/f12_models.py) | partner models of family 12 | test_f12_*.py |
| [usb_host.py](../sw/tests/usb_host.py) | a USB host and a stand-in for the RP2350 | USB tests |
| [usecase_models.py](../sw/tests/usecase_models.py) | three devices that stay wired while the program<br>changes | test_usecases.py |
| [eth_line.py](../sw/tests/eth_line.py) | decoder of the Ethernet line | Ethernet tests |
| [eth_probe_src.py](../sw/tests/eth_probe_src.py) | probe programs for Ethernet | test_eth_probe.py |
| [eth_rx_model.py](../sw/tests/eth_rx_model.py) | model of the receive decoder | Ethernet receive tests |
| [eth_rx_stim.py](../sw/tests/eth_rx_stim.py) | line signals, known frames, reference decoder | Ethernet receive tests |
| [extras_sweep.py](../sw/tests/extras_sweep.py) | traffic that reaches every guard, extras | test_sweep.py, test_bounds.py |
| [f11_sweep.py](../sw/tests/f11_sweep.py) | the same for family 11 | test_sweep.py, test_bounds.py |
| [f12_sweep.py](../sw/tests/f12_sweep.py) | the same for family 12 | test_sweep.py, test_bounds.py |
| [hotswap.py](../sw/tests/hotswap.py) | sequence and partners of the hot-swap demo | both test_hotswap.py |
| [iss_cover.py](../sw/tests/iss_cover.py) | counts the instruction cases that the tests reach | CI, `make cov` |
| [fake_rp2.py](../sw/tests/fake_rp2.py) | a fake RP2350: PIO, UART, DMA, time | host tests |
| [trial_tdm_model.py](../sw/tests/trial_tdm_model.py) | partner model | TDM tests |
| [trial_lpc_model.py](../sw/tests/trial_lpc_model.py) | partner model | LPC tests |
| [trial_lpc_ref.py](../sw/tests/trial_lpc_ref.py) | reference decoder, in its own file | LPC tests |
| [trial_em4100_model.py](../sw/tests/trial_em4100_model.py) | partner model | EM4100 tests |
| [trial_qi_model.py](../sw/tests/trial_qi_model.py) | partner model | Qi tests |
| [trial_maple_model.py](../sw/tests/trial_maple_model.py) | partner model | SEGA Maple tests |
| [trial_joybus_model.py](../sw/tests/trial_joybus_model.py) | partner model | Joybus tests |
| [trial_joybus_ref.py](../sw/tests/trial_joybus_ref.py) | reference decoder, in its own file | Joybus tests |
| [micropython/machine.py](../sw/tests/micropython/machine.py) | stub of the board's pins and UART | run_micropython.py |
| [micropython/rp2.py](../sw/tests/micropython/rp2.py) | stub of the PIO | run_micropython.py |
| [micropython/time.py](../sw/tests/micropython/time.py) | the simulator's clock | run_micropython.py |
| [micropython/wire.py](../sw/tests/micropython/wire.py) | connects MicroPython to the simulator | run_micropython.py |
| [micropython/ttboard/__init__.py](../sw/tests/micropython/ttboard/__init__.py) | stub of Tiny Tapeout's board package | run_micropython.py |
| [micropython/ttboard/demoboard.py](../sw/tests/micropython/ttboard/demoboard.py) | the same, board object | run_micropython.py |
| [micropython/ttboard/mode.py](../sw/tests/micropython/ttboard/mode.py) | the same, modes | run_micropython.py |
| [cleo_ref.py](../sw/indep/cleo_ref.py) | the second model of the chip | diff_test.py |
| [test/record.v](../simulator/test/record.v) | records inputs and pads at every clock edge | record.sh |
| [test/pack.py](../simulator/test/pack.py) | makes the recordings small | record.sh |
| [test/parts_ref.py](../simulator/test/parts_ref.py) | what the Python models answer to random traffic | parts.mjs |
| [test/ram_tb.v](../simulator/test/ram_tb.v) | random accesses to both RAM models | ram.sh |
| [test/requirements.txt](../simulator/test/requirements.txt) | Python packages of pages.py | pages.py |
| [app/check.js](../simulator/app/check.js) | the page of check.html | check.html |
| [app/check-worker.js](../simulator/app/check-worker.js) | its comparison, in a worker | check.html |
| [sim/tb_board.v](../fpga/sim/tb_board.v) | test top with the board's parts | fpga/sim/run.py |
| [sim/parts_model.v](../fpga/sim/parts_model.v) | models of the board's parts | fpga/sim/run.py |
| [sim/ip_models.v](../fpga/sim/ip_models.v) | models of AMD's blocks | fpga/sim/run.py |
| [sim/xilinx_prims.v](../fpga/sim/xilinx_prims.v) | models of the FPGA's primitives | fpga/sim/run.py |
| [sim/bd_netlist.py](../fpga/sim/bd_netlist.py) | the block design as plain Verilog | fpga/sim/run.py |
| [sim/bd_netlist.v](../fpga/sim/bd_netlist.v) | its output | fpga/sim/run.py |
| [test_summary.py](../scripts/test_summary.py) | one line for a whole test run | `make test` |

<!-- test_index:end -->

## Not tested, and why

| Not tested | Why | What stands in for it |
|---|---|---|
| The manufactured chip | it does not exist yet | the netlist of its layout passes every system test ([gate level](10_verification.md#8-gate-level-run)) |
| The host code on a real RP2350 | no board with the chip | the same code in MicroPython and with a fake RP2350 ([host code](10_verification.md#21-host-code-under-micropython)) |
| A keyboard, a microSD card, the picture and the sound of the FPGA board | both runs were remote, with nothing plugged in and nobody at the board | the signals on the pads, recorded ([results](../fpga/README.md#results-on-the-board)) |
| Ethernet frames at the FPGA board | demo D10 reads only the ID of the board's Ethernet chip | 10BASE-T frames against Linux, on the RTL ([interoperability](10_verification.md#15-interoperability-with-outside-software)) |
| Ethernet on a cable, USB on a real port | the external parts are not built | bus models with line errors; Linux over a simulated link |
| The USB device on the RTL against Linux | the simulation is too slow for the kernel's limit of 5 s | Linux against the simulator, and the RTL in step with the simulator |
| Every protocol option on the RTL | some options ran on the simulator only | the rows that are only part covered are listed ([protocol modes](10_verification.md#102-protocol-modes-done-rows-of-the-protocol-tables)) |
| A proof of each protocol program | a partner's legal behaviour would need a model larger than the program | one program is proven; tests cover the others ([reason](12_limits.md#why-is-only-one-protocol-program-proven)) |
| The inside of the SRAM macro | it comes from the PDK | IHP's simulation model in every RTL test |
| Three Ethernet helper modules alone (CRC, clock recovery, sampler) | they are small and have one user | the proof and the tests of the receiver around them |
| Analog effects: pads, noise, crosstalk, cables | no analog simulation of the chip | external circuits in SPICE; input edges one clock late |
| Two lines of the RTL | no input reaches them | the reason for each ([coverage](10_verification.md#10-coverage)) |
| The set-up on macOS, and without a container on ARM64 | no such computer was available | the project's container image runs on both in Docker; CI tests it on x86-64 and ARM64 |
