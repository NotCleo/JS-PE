# Tests (run from repo root; `make test`, `test-par`, `swtest`, `swtest-all` and `formal` need `.venv` active: `. .venv/bin/activate`)

[Root README](../README.md) · [VERIFICATION](../docs/verification.md) · [VERIFICATION 10](../docs/verification.md#10-coverage) · [VERIFICATION 15](../docs/verification.md#15-interoperability-with-outside-software) · [VERIFICATION 13](../docs/verification.md#13-gate-level-with-real-delays-sdf) · [POWER](../docs/power.md)

- `make test`: top-level cocotb suite (tb.v + test_*.py); `make unit B=<jspe_block>`: per-block test in test/unit/<block>/
- `make swtest`: pytest for sw/ (assembler, ISS, checkers; skips slow); `make swtest-all` includes slow tests
- `make gl-fetch RUN=<gds run id>`: download the GDS run's netlist to test/gate_level_netlist.v
- `make gl-local` / `make gl-all`: gate-level sim of the top-level test / all tests against that netlist
- `make formal B=<block> T="prove cover"`: SymbiYosys proof of formal/<block>.sby (without `T` it also rewrites formal/RESULTS.md); `make mutate B=<block>`: mutation check of its properties
- `make lint`: verilator -Wall; `make area [B=<module>]`: yosys cell area
- `make test-par M=test_uart J=4`: one module, tests in parallel; `make unit-all`: every block; `make sdf-cases`: self-test of the SDF timing checker (under 1 s)

Every system test drives the chip through its pads and compares all 24 output and output-enable pad bits with the ISS ([sw/jspe_iss.py](../sw/jspe_iss.py)) in every clock; bus models are in [sw/tests/models.py](../sw/tests/models.py). Results: 193/193 system and 65/65 block tests at RTL ([test run](https://github.com/NotCleo/JS-PE/actions/runs/51518109739)), 191/191 at gate level with random power-up (the 2 use-case tests run at gate level in the final gds run; [gds run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595)), 10/10 SDF tests at the slow corner ([sdf run](https://github.com/NotCleo/JS-PE/actions/runs/50610217136)).

## Benches and helpers

| File | Role |
|---|---|
| [tb.v](tb.v) | top testbench: RTL or `gate_level_netlist.v` (`GATES=yes`); FST dump; input delay for SDF; VCD for power |
| [Makefile](Makefile) | cocotb build: `GATES=yes`, `JSPE_MEM=flop`, `GL_RAND`/`JSPE_SEED`, `JSPE_SDF` |
| [gl_rand.v](gl_rand.v) | seeded random 0/1 power-up state for gate level (`GL_RAND=1`, the default) |
| [sdf_check.v](sdf_check.v), [sdf_cases.v](sdf_cases.v), [sdf_cases.sdf](sdf_cases.sdf) | setup, hold and width checks (Icarus ignores SDF timing checks) and their self-test |
| [power_gl.py](power_gl.py) | gate-level workloads for the power run ([POWER](../docs/power.md)) |
| [sigrok_hook.py](sigrok_hook.py) | pad capture for sigrok decoding ([VERIFICATION 14](../docs/verification.md#14-sigrok-cross-check)) |
| [ihp_sram/](ihp_sram) | simulation model of the `RM_IHPSG13_1P_512x16` SRAM |
| [interop_openocd.py](interop_openocd.py) | OpenOCD `remote_bitbang` against the RTL, JTAG and SWD ([VERIFICATION 15](../docs/verification.md#15-interoperability-with-outside-software)) |
| [interop_usbip.py](interop_usbip.py), [interop_usbip_rtl.py](interop_usbip_rtl.py) | USB/IP enumeration of `usb_ls.s` on the ISS and the RTL |
| [interop_arp_rtl.py](interop_arp_rtl.py) | ARP over 10BASE-T on the RTL; `CLEO_TAP=tap0` uses Linux (CI) |
| [requirements.txt](requirements.txt) | pinned Python packages (cocotb, pytest, pytest-xdist, pyyaml, pioasm) |

## System tests (193 in 33 files)

| File | Tests | Covers |
|---|---|---|
| [test.py](test.py) | 9 | reset, sync, load and read back, link rates and errors, UART loopback, random system test, PIO link, slot maps |
| [test_uart.py](test_uart.py) | 10 | rates, formats, duplex, RX errors, overflow, reload while streaming, feeder |
| [test_uart_family.py](test_uart_family.py) | 11 | DMX, Modbus, multidrop, IrDA, ISO 7816 and LIN, CTS/RTS, mark/space, SDI-12, MIDI |
| [test_spi.py](test_spi.py) | 9 | controller formats and CS timing, target modes, shared bus |
| [test_spi_family.py](test_spi_family.py) | 14 | 3-wire, Microwire, National, SSI, multi-CS, daisy chain, wide words, dual, flash |
| [test_i2c.py](test_i2c.py) | 11 | controller 100 kHz, stretch, Fm+; target address, read/write, stretch |
| [test_i2c_family.py](test_i2c_family.py) | 12 | 10-bit, two controllers, stuck bus, recovery, PEC, EEPROM, register map |
| [test_usb_ls.py](test_usb_ls.py), [test_usb_family.py](test_usb_family.py) | 1 + 6 | USB low speed: control read, device options, sniffer, host |
| [test_eth.py](test_eth.py), [test_eth_rx.py](test_eth_rx.py) | 6 + 5 | MDIO, link pulses and CRC-32, MII, Manchester TX, feeder TX; 10BASE-T receive |
| [test_can.py](test_can.py), [test_can_family.py](test_can_family.py) | 4 + 11 | CAN TX, RX, arbitration, errors; nodes, SJW, FD listen, 1 Mbit/s |
| [test_debug.py](test_debug.py), [test_ps2.py](test_ps2.py) | 2 + 1 | JTAG controller to TAP, SWD host to DP; PS/2 host to device |
| [test_manchester.py](test_manchester.py), [test_ws2812.py](test_ws2812.py) | 4 + 2 | Manchester TX, RX, errors, loopback; WS2812 stream and pauses |
| [test_bridge.py](test_bridge.py), [test_monitor.py](test_monitor.py) | 2 + 2 | UART to SPI and I2C to UART bridges; SPI monitor at 12.5 MHz |
| [test_measure.py](test_measure.py), [test_fault.py](test_fault.py) | 1 + 1 | frequency meter; UART fault injection |
| [test_concurrent.py](test_concurrent.py), [test_scenario.py](test_scenario.py), [test_rnd.py](test_rnd.py) | 1 + 1 + 3 | CAN and UART together; a scenario file on the RTL; random UART, SPI, I2C (RND2) |
| [test_usecases.py](test_usecases.py) | 2 | the organisers' use cases: I2C sensor that stretches one chosen read; UART, SPI, I2C controller loaded in turn |
| [test_extras.py](test_extras.py) | 22 | 1-Wire, DShot, LEDs, IR, meters, DALI, CEC, SENT, Wiegand, I2S, servo |
| [test_f11.py](test_f11.py) | 13 | family 11: HX711, MAX7219, TM1637, S/PDIF, SSI/BiSS, PROFIBUS, UPDI, SWIM, SD, J1850 |
| [test_f12.py](test_f12.py) | 12 | family 12: IRIG-B, PSI5, S.BUS, SpaceWire, QSPI flash, ARP/UDP over MII, diff. Manchester, LTC, S/PDIF RX |
| `test_trial_*.py` ([tdm](test_trial_tdm.py), [lpc](test_trial_lpc.py), [em4100](test_trial_em4100.py), [qi](test_trial_qi.py), [maple](test_trial_maple.py)) | 5 x 3 | the five drawn trial protocols ([PROTOCOLS 8](../docs/protocols.md#8-flexibility-trial)) |

## Block tests (65 in test/unit/)

| Block | Tests | Block | Tests |
|---|---|---|---|
| [jspe_arb](unit/jspe_arb) | 9 | [jspe_lfsr](unit/jspe_lfsr) | 8 |
| [jspe_engine](unit/jspe_engine) | 12 | [jspe_link](unit/jspe_link) | 5 |
| [jspe_eth_rx](unit/jspe_eth_rx) | 6 | [jspe_pins](unit/jspe_pins) | 7 |
| [jspe_feed](unit/jspe_feed) | 2 | [jspe_sig](unit/jspe_sig) | 8 |
| [jspe_fifo](unit/jspe_fifo) | 8 | | |

`MEM=flop` on a `make test*` target uses the 128 x 16 flip-flop memory. System-test logs in `test/last*.log`, block-test logs in `test/unit/last_*.log`, `make cov` logs in `build/cov/log/`.
