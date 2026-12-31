# test: simulation of the chip

[Root README](../README.md) · [Verification](../docs/08_verification.md) · [Start-here guide](../template/README.md)

- The tests here run the Verilog in Icarus Verilog and drive it from Python with cocotb.
- A system test drives the whole chip through its pads, as a real partner device would.
- In every clock it compares all 24 output pad bits with the simulator, [jspe_iss.py](../sw/jspe_iss.py).
- A block test drives one module and compares it with the same part of the simulator.
- The models of the partner devices are in [sw/tests/models.py](../sw/tests/models.py). Tests of the simulator itself are in [sw/tests/](../sw/tests).

## Run them

Activate the Python environment first: `. .venv/bin/activate`. All commands start in the root folder.

| Command | What it runs |
|---|---|
| `make test` | all 217 system tests, one after the other |
| `make test-par M=test_uart J=4` | one file, four tests at a time |
| `make unit B=jspe_fifo` | the tests of one block |
| `make unit-all` | the tests of every block |
| `make gl-local T=<test>` | one system test on the netlist of the layout |
| `make sdf-cases` | the self-test of the delay checker, under a second |

- `MEM=flop` on `make test` uses a small memory made of flip-flops instead of the SRAM.
- Logs are in `test/last*.log`, and in `test/unit/last_*.log` for the blocks.
- The netlist comes from a CI run: [guide, section 1.8](../template/README.md#18-gate-level-tests).

## Results

| Tests | Result | Run |
|---|---|---|
| System tests on the RTL | 217/217 | [test runs](https://github.com/NotCleo/JS-PE/actions/workflows/test.yaml?query=branch%3Amain+event%3Apush) |
| Block tests | 65/65 | [test runs](https://github.com/NotCleo/JS-PE/actions/workflows/test.yaml?query=branch%3Amain+event%3Apush) |
| System tests on the netlist | 193/193 | [gds run](https://github.com/NotCleo/JS-PE/actions/runs/52238805297) |
| Netlist with the delays of the layout, slow corner | 10/10 | [sdf run](https://github.com/NotCleo/JS-PE/actions/runs/52238810741) |
| The same, fast corner | 10/10 | [sdf run](https://github.com/NotCleo/JS-PE/actions/runs/52761953508) |

## Every file

"Tests" is the number of test cases in the file. Each one resets the chip, loads a program and passes or fails on its own.

| File | Tests | What it is or checks |
|---|---|---|
| [test.py](test.py) | 9 | reset, link, loading, a random system test, the slot maps |
| [test_uart.py](test_uart.py) | 10 | UART rates and formats, receive errors, reload while streaming |
| [test_uart_family.py](test_uart_family.py) | 11 | DMX512, Modbus, multidrop, IrDA, ISO 7816, LIN, CTS and RTS,<br>SDI-12, MIDI |
| [test_spi.py](test_spi.py) | 9 | SPI controller formats, target modes, a shared bus |
| [test_spi_family.py](test_spi_family.py) | 14 | 3-wire, Microwire, SSI, several targets, daisy chain, dual SPI,<br>flash |
| [test_i2c.py](test_i2c.py) | 11 | I2C controller and target, clock stretching, addresses |
| [test_i2c_family.py](test_i2c_family.py) | 12 | 10-bit addresses, two controllers, stuck bus, error check, EEPROM |
| [test_usb_ls.py](test_usb_ls.py) | 1 | USB low speed: one control read |
| [test_usb_family.py](test_usb_family.py) | 6 | USB low speed: device options, sniffer, host |
| [test_eth.py](test_eth.py) | 6 | Ethernet transmit, MDIO, MII, link pulses, CRC-32 |
| [test_eth_rx.py](test_eth_rx.py) | 6 | 10BASE-T receive, also with transmit and link pulses |
| [test_can.py](test_can.py) | 4 | CAN transmit, receive, arbitration, errors |
| [test_can_family.py](test_can_family.py) | 11 | several CAN nodes, resynchronisation, CAN FD listener, 1 Mbit/s |
| [test_debug.py](test_debug.py) | 2 | JTAG controller, SWD host |
| [test_ps2.py](test_ps2.py) | 1 | PS/2 from host to device |
| [test_manchester.py](test_manchester.py) | 4 | Manchester transmit, receive, errors, loopback |
| [test_ws2812.py](test_ws2812.py) | 2 | WS2812 stream and pauses |
| [test_bridge.py](test_bridge.py) | 2 | bridges from UART to SPI and from I2C to UART |
| [test_monitor.py](test_monitor.py) | 2 | SPI monitor at 12.5 MHz |
| [test_measure.py](test_measure.py) | 1 | frequency meter |
| [test_fault.py](test_fault.py) | 1 | errors put into a UART stream |
| [test_concurrent.py](test_concurrent.py) | 2 | CAN and UART at the same time; four engines with four protocols |
| [test_scenario.py](test_scenario.py) | 1 | one file of [scenarios/](../scenarios/README.md) on the RTL |
| [test_rnd.py](test_rnd.py) | 3 | random UART, SPI and I2C traffic |
| [test_usecases.py](test_usecases.py) | 2 | an I2C sensor that stretches one read; UART, SPI and I2C loaded in<br>turn |
| [test_extras.py](test_extras.py) | 22 | 1-Wire, DShot, LEDs, infrared, meters, DALI, CEC, SENT, Wiegand,<br>I2S, servo |
| [test_f11.py](test_f11.py) | 13 | HX711, MAX7219, TM1637, S/PDIF, SSI, BiSS, Profibus, UPDI, SWIM,<br>SD, J1850 |
| [test_f12.py](test_f12.py) | 12 | IRIG-B, PSI5, S.BUS, SpaceWire, quad flash, Differential<br>Manchester, LTC |
| [test_trial_tdm.py](test_trial_tdm.py) | 3 | TDM audio, drawn for the flexibility trial |
| [test_hotswap.py](test_hotswap.py) | 3 | programs loaded, started, stopped and replaced while others run ([demo](../docs/11_demo_hotswap.md)); not in the counts of the documents |
| [test_trial_joybus.py](test_trial_joybus.py) | 2 | Joybus, the example of a protocol added later ([demo](../docs/10_demo_new_protocol.md)); not in the counts of the documents |
| [test_trial_lpc.py](test_trial_lpc.py) | 3 | LPC, drawn for the flexibility trial |
| [test_trial_em4100.py](test_trial_em4100.py) | 3 | EM4100, drawn for the flexibility trial |
| [test_trial_qi.py](test_trial_qi.py) | 3 | Qi backchannel, drawn for the flexibility trial |
| [test_trial_maple.py](test_trial_maple.py) | 3 | SEGA Maple, drawn for the flexibility trial |
| [test_rows.py](test_rows.py) | 14 | five protocol rows that had run on the simulator only: autobaud, USB edges,<br>JTAG-to-SWD, PS/2 commands and errors; a full stream of a stopped engine;<br>UART and I2C monitors between two models |
| [test_slow_host.py](test_slow_host.py) | 5 | the trial programs behind a host that is slow |
| [jspe_arb/test_jspe_arb.py](unit/jspe_arb/test_jspe_arb.py) | 9 | block test: who may read the program memory |
| [jspe_engine/test_jspe_engine.py](unit/jspe_engine/test_jspe_engine.py) | 12 | block test: an engine against recorded runs of the simulator |
| [jspe_eth_rx/test_jspe_eth_rx.py](unit/jspe_eth_rx/test_jspe_eth_rx.py) | 6 | block test: the Ethernet receiver against known frames |
| [jspe_feed/test_jspe_feed.py](unit/jspe_feed/test_jspe_feed.py) | 2 | block test: the feeder that streams bytes from memory |
| [jspe_fifo/test_jspe_fifo.py](unit/jspe_fifo/test_jspe_fifo.py) | 8 | block test: the byte queues |
| [jspe_lfsr/test_jspe_lfsr.py](unit/jspe_lfsr/test_jspe_lfsr.py) | 8 | block test: the checksum unit |
| [jspe_link/test_jspe_link.py](unit/jspe_link/test_jspe_link.py) | 5 | block test: the host link, with a host that sends UART bytes |
| [jspe_pins/test_jspe_pins.py](unit/jspe_pins/test_jspe_pins.py) | 7 | block test: input filter and output pads |
| [jspe_sig/test_jspe_sig.py](unit/jspe_sig/test_jspe_sig.py) | 8 | block test: the shared flags |
| [cycles_rtl.py](cycles_rtl.py) | 6 | cycle counts of five scenarios, RTL against simulator;<br>`make cycles-rtl` |
| [long_echo_rtl.py](long_echo_rtl.py) | 3 | 100 KB through an echo program at each link rate, in Verilator;<br>`make long-echo` |
| [edge_delay.py](edge_delay.py) |  | delays input edges at random by one clock; `make edge-delay` |
| [real_rate_rtl.py](real_rate_rtl.py) | 2 | EM4100 and Qi at their real bit rate; `make real-rate` |
| [interop_openocd.py](interop_openocd.py) | 3 | OpenOCD debugs through the simulated pads; `make interop` |
| [interop_usbip.py](interop_usbip.py) |  | Linux detects the USB device of the simulator; `make interop-usbip` |
| [interop_usbip_rtl.py](interop_usbip_rtl.py) | 1 | the same with the RTL; `make interop-usbip-rtl` |
| [interop_arp_rtl.py](interop_arp_rtl.py) | 1 | Linux resolves the chip's address over Ethernet and pings it;<br>`make interop-arp-rtl` |
| [power_gl.py](power_gl.py) | 3 | activity of the netlist for the power figures; `make power-vcd` |
| [power_replay.py](power_replay.py) | 1 | replays recorded workloads on the netlist; `make power-replay` |
| [cyclesim_rec.py](cyclesim_rec.py) |  | records inputs and simulator pads of a test for the Hardcaml simulation |
| [sigrok_hook.py](sigrok_hook.py) |  | records the pads for sigrok |
| [jspe_engine/iss_trace.py](unit/jspe_engine/iss_trace.py) |  | records what one engine sees in the simulator |
| [jspe_fifo/tb_jspe_fifo.v](unit/jspe_fifo/tb_jspe_fifo.v) |  | test top with both widths of the byte queue |
| [tb.v](tb.v) |  | test top of the whole chip, RTL or netlist |
| [gl_rand.v](gl_rand.v) |  | flip-flops of the netlist with a random start value |
| [sdf_check.v](sdf_check.v) |  | setup, hold and width checks, which Icarus Verilog leaves out |
| [sdf_cases.v](sdf_cases.v) |  | test cases for sdf_check.v |
| [sdf_cases.sdf](sdf_cases.sdf) |  | the delays for these cases |
| [Makefile](Makefile) |  | build of the system tests |
| [Makefile](unit/Makefile) |  | build of the block tests |
| [requirements.txt](requirements.txt) |  | points to [requirements.txt](../requirements.txt); the Tiny Tapeout actions look here |
| [RM_IHPSG13_1P_512x16_c2_bm_bist.v](ihp_sram/RM_IHPSG13_1P_512x16_c2_bm_bist.v) |  | IHP's simulation model of the SRAM, outer part |
| [RM_IHPSG13_1P_core_behavioral_bm_bist.v](ihp_sram/RM_IHPSG13_1P_core_behavioral_bm_bist.v) |  | the same model, memory core |

## Block tests

"Tests" is again the number of test cases in the file of the block.

| Block | Tests |
|---|---|
| [jspe_arb](unit/jspe_arb) | 9 |
| [jspe_engine](unit/jspe_engine) | 12 |
| [jspe_eth_rx](unit/jspe_eth_rx) | 6 |
| [jspe_feed](unit/jspe_feed) | 2 |
| [jspe_fifo](unit/jspe_fifo) | 8 |
| [jspe_lfsr](unit/jspe_lfsr) | 8 |
| [jspe_link](unit/jspe_link) | 5 |
| [jspe_pins](unit/jspe_pins) | 7 |
| [jspe_sig](unit/jspe_sig) | 8 |
