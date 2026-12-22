# 03 Functional verification / cocotb tests

[Root README](../../../README.md) · [files/](../../README.md) · [03_FUNCTIONAL_VERIFICATION](../README.md)

RTL tests: system tests in lockstep with the instruction set simulator, and block tests.

**Tool:** Icarus Verilog + cocotb

| file | what it is | in repo or link | size |
|---|---|---|---|
| `test.py` | top level: host link load and read-back, host registers | in repo: [test/test.py](../../../test/test.py) | 27.0 kB |
| `test_uart.py` | UART system tests | in repo: [test/test_uart.py](../../../test/test_uart.py) | 31.1 kB |
| `test_uart_family.py` | UART options and layers | in repo: [test/test_uart_family.py](../../../test/test_uart_family.py) | 20.2 kB |
| `test_spi.py` | SPI system tests | in repo: [test/test_spi.py](../../../test/test_spi.py) | 24.3 kB |
| `test_spi_family.py` | SPI options | in repo: [test/test_spi_family.py](../../../test/test_spi_family.py) | 12.5 kB |
| `test_i2c.py` | I2C system tests | in repo: [test/test_i2c.py](../../../test/test_i2c.py) | 35.2 kB |
| `test_i2c_family.py` | I2C options | in repo: [test/test_i2c_family.py](../../../test/test_i2c_family.py) | 17.4 kB |
| `test_bridge.py` | on-chip protocol bridges | in repo: [test/test_bridge.py](../../../test/test_bridge.py) | 4.5 kB |
| `test_can.py` | CAN 2.0A | in repo: [test/test_can.py](../../../test/test_can.py) | 9.3 kB |
| `test_can_family.py` | CAN completion variants | in repo: [test/test_can_family.py](../../../test/test_can_family.py) | 21.3 kB |
| `test_concurrent.py` | CAN and UART at the same time | in repo: [test/test_concurrent.py](../../../test/test_concurrent.py) | 3.5 kB |
| `test_debug.py` | debug-interface family | in repo: [test/test_debug.py](../../../test/test_debug.py) | 6.8 kB |
| `test_eth.py` | Ethernet transmit family | in repo: [test/test_eth.py](../../../test/test_eth.py) | 12.7 kB |
| `test_eth_rx.py` | 10BASE-T receive block at 40 MHz | in repo: [test/test_eth_rx.py](../../../test/test_eth_rx.py) | 10.5 kB |
| `test_extras.py` | extras protocol family | in repo: [test/test_extras.py](../../../test/test_extras.py) | 19.6 kB |
| `test_f11.py` | protocol family 11 | in repo: [test/test_f11.py](../../../test/test_f11.py) | 20.6 kB |
| `test_f12.py` | protocol family 12 | in repo: [test/test_f12.py](../../../test/test_f12.py) | 12.2 kB |
| `test_fault.py` | fault injection | in repo: [test/test_fault.py](../../../test/test_fault.py) | 1.6 kB |
| `test_manchester.py` | Manchester | in repo: [test/test_manchester.py](../../../test/test_manchester.py) | 13.3 kB |
| `test_measure.py` | measurement programs | in repo: [test/test_measure.py](../../../test/test_measure.py) | 2.2 kB |
| `test_monitor.py` | bus monitor | in repo: [test/test_monitor.py](../../../test/test_monitor.py) | 2.3 kB |
| `test_ps2.py` | PS/2 family | in repo: [test/test_ps2.py](../../../test/test_ps2.py) | 5.1 kB |
| `test_rnd.py` | seeded random runs | in repo: [test/test_rnd.py](../../../test/test_rnd.py) | 9.0 kB |
| `test_scenario.py` | scenario runner on the RTL | in repo: [test/test_scenario.py](../../../test/test_scenario.py) | 1.7 kB |
| `test_usb_family.py` | USB low-speed family | in repo: [test/test_usb_family.py](../../../test/test_usb_family.py) | 11.1 kB |
| `test_usb_ls.py` | USB low-speed device | in repo: [test/test_usb_ls.py](../../../test/test_usb_ls.py) | 2.6 kB |
| `test_ws2812.py` | WS2812 | in repo: [test/test_ws2812.py](../../../test/test_ws2812.py) | 6.6 kB |
| `test_trial_tdm.py` | flexibility trial: TDM audio, 3 tests | in repo: [test/test_trial_tdm.py](../../../test/test_trial_tdm.py) | 3.6 kB |
| `test_trial_lpc.py` | flexibility trial: LPC bus, 3 tests | in repo: [test/test_trial_lpc.py](../../../test/test_trial_lpc.py) | 4.6 kB |
| `test_trial_em4100.py` | flexibility trial: EM4100 RFID, 3 tests | in repo: [test/test_trial_em4100.py](../../../test/test_trial_em4100.py) | 4.4 kB |
| `test_trial_qi.py` | flexibility trial: Qi backchannel, 3 tests | in repo: [test/test_trial_qi.py](../../../test/test_trial_qi.py) | 4.7 kB |
| `test_trial_maple.py` | flexibility trial: SEGA Maple bus, 3 tests | in repo: [test/test_trial_maple.py](../../../test/test_trial_maple.py) | 4.6 kB |
| `power_gl.py` | gate-level workloads for the power runs (step [25](../../25_POWER_AND_IR_DROP/README.md)) | in repo: [test/power_gl.py](../../../test/power_gl.py) | 4.5 kB |
| `unit/jspe_arb/test_jspe_arb.py` | arbiter block test against the instruction set simulator | in repo: [test/unit/jspe_arb/test_jspe_arb.py](../../../test/unit/jspe_arb/test_jspe_arb.py) | 10.1 kB |
| `unit/jspe_engine/test_jspe_engine.py` | engine block test in lockstep with the simulator | in repo: [test/unit/jspe_engine/test_jspe_engine.py](../../../test/unit/jspe_engine/test_jspe_engine.py) | 11.6 kB |
| `unit/jspe_engine/iss_trace.py` | simulator trace recorder for the engine lockstep | in repo: [test/unit/jspe_engine/iss_trace.py](../../../test/unit/jspe_engine/iss_trace.py) | 13.7 kB |
| `unit/jspe_eth_rx/test_jspe_eth_rx.py` | Ethernet RX block test | in repo: [test/unit/jspe_eth_rx/test_jspe_eth_rx.py](../../../test/unit/jspe_eth_rx/test_jspe_eth_rx.py) | 9.7 kB |
| `unit/jspe_feed/test_jspe_feed.py` | feeder block test | in repo: [test/unit/jspe_feed/test_jspe_feed.py](../../../test/unit/jspe_feed/test_jspe_feed.py) | 3.8 kB |
| `unit/jspe_fifo/test_jspe_fifo.py` | FIFO block test | in repo: [test/unit/jspe_fifo/test_jspe_fifo.py](../../../test/unit/jspe_fifo/test_jspe_fifo.py) | 8.4 kB |
| `unit/jspe_lfsr/test_jspe_lfsr.py` | LFSR block test | in repo: [test/unit/jspe_lfsr/test_jspe_lfsr.py](../../../test/unit/jspe_lfsr/test_jspe_lfsr.py) | 10.3 kB |
| `unit/jspe_link/test_jspe_link.py` | host link block test | in repo: [test/unit/jspe_link/test_jspe_link.py](../../../test/unit/jspe_link/test_jspe_link.py) | 19.7 kB |
| `unit/jspe_pins/test_jspe_pins.py` | pin plane block test | in repo: [test/unit/jspe_pins/test_jspe_pins.py](../../../test/unit/jspe_pins/test_jspe_pins.py) | 8.5 kB |
| `unit/jspe_sig/test_jspe_sig.py` | signal flag block test | in repo: [test/unit/jspe_sig/test_jspe_sig.py](../../../test/unit/jspe_sig/test_jspe_sig.py) | 7.0 kB |
