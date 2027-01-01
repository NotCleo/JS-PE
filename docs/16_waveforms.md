# Waveforms

The [website](https://notcleo.github.io/cleo/gallery/#waveforms) shows a waveform of every protocol, drawn from simulator recordings of the real programs. This page explains how to read the panels, how to check a protocol from one, and what each signal means.

The recordings are simulations; no waveform comes from hardware.

- [1. How to read a panel](#1-how-to-read-a-panel)
- [2. How to check a protocol from a waveform](#2-how-to-check-a-protocol-from-a-waveform)
- [3. Signals per protocol](#3-signals-per-protocol)

## 1. How to read a panel

- Each row is one signal, time runs to the right, and the ruler at the top counts clocks. The look follows the Surfer waveform viewer.
- The row names are the protocol's signals (TXD, SCK, SDA); the tables below give the Cleo pad behind each.
- `clk` is the chip's clock: 20 ns per period at 50 MHz, 25 ns at 40 MHz for Ethernet.
- A decoded row under the signals shows what the bits mean: start, data, parity, address, acknowledge.
- A red cut mark means that a quiet stretch was left out; the number in it says how many clocks.
- An open-drain line is high because of its pull-up. It is low when either side pulls it low, so on I2C, 1-Wire or CEC look at the decoded row to see who does.
- An input is set by the partner, an output by Cleo; the tables say which. Cleo sees an input edge 2 to 3 clocks after it happens, so an answer comes 3 to 4 clocks after the edge that asked for it.

On the website:

- A panel is wider than the page. Scroll it sideways; the signal names stay in place on the left.
- A strip titled "Edge zoom" shows a few clocks of the panel above it at a larger scale.
- "PNG (light)" and "PNG (dark)" above each diagram open the picture in that theme.

## 2. How to check a protocol from a waveform

1. Find the row of the clock or of the data line, and the idle level before the transfer. It must match the meaning in the table.
2. Measure one bit: count the clocks between two edges and divide the clock rate by it. At 50 MHz, 50 clocks per bit are 1 Mbit/s.
3. Read the bits at the sampling point: the middle of the bit for UART and CAN, the sampling edge of SCK for SPI, SCL high for I2C.
4. Compare the bits with the decoded row, then with the bytes in the panel's title.
5. Check the frame around the data: start and stop bits, chip select, START and STOP, the CRC.

To look at your own run, simulate a test and open the file it leaves behind:

```sh
make -C test COCOTB_TEST_MODULES=test_uart    # the RTL tests of one module; writes test/tb.fst
surfer test/tb.fst                            # or: gtkwave test/tb.fst
```

`make sigrok` lets a third-party decoder do the comparison: [verification](08_verification.md#14-sigrok-cross-check).

## 3. Signals per protocol

`only in` names the programs or modes that use a signal. One row per signal; the link in the last column opens the panels.

### Core protocols

| Protocol (mode) | Signal | Pad, direction | Meaning | Website |
|---|---|---|---|---|
| UART transmitter: `uart_tx.s`, `uart_rx.s`, `uart_gap.s` | TXD | `uo_out[0]`, output | Serial data to the partner: idle high, start bit low, data bits, parity if set, stop bit high | [wave-uart-tx](https://notcleo.github.io/cleo/gallery/#wave-uart-tx) |
| | CTS | `ui_in[2]`, input | Clear to send from the partner, low = Cleo may send; only uart-tx-cts looks at it | |
| | RXD | `ui_in[7]`, input | Serial data from the partner; in this mode a receiver runs on a second engine (only in: uart_gap.s, uart_rx.s) | |
| UART receiver: `uart_rx.s`, `autobaud.s`, `uart_mon.s`, `uart_gap.s`, `uart_brk.s`, `uart_md.s`, `uart_maj.s` | RXD | `ui_in[7]`, input | Serial data from the partner; the falling edge of the start bit starts the bit timer (only in: autobaud.s, uart_brk.s, uart_gap.s, uart_maj.s, uart_md.s, uart_rx.s) | [wave-uart-rx](https://notcleo.github.io/cleo/gallery/#wave-uart-rx) |
| | RTS | `uo_out[1]`, output | Request to send, low = the partner may send (only in: uart-rx-rts) | |
| | LINE_A | `ui_in[7]`, input | First line of a UART link between two other devices; Cleo only listens (only in: uart_mon.s) | |
| | LINE_B | `ui_in[6]`, input | Second line of that link, the other direction; Cleo only listens (only in: uart_mon.s) | |
| SPI controller: `spi_ctrl.s` | SCK | `uio[3]`, output | SPI clock made by Cleo; idle level and sampling edge follow the mode (0 to 3) | [wave-spi-ctrl](https://notcleo.github.io/cleo/gallery/#wave-spi-ctrl) |
| | CS | `uio[0]`, output | Chip select, low during a transfer (high in the active-high mode) | |
| | MOSI | `uio[1]`, output | Data from Cleo to the target | |
| | MISO | `uio[2]`, input | Data from the target to Cleo | |
| | CS0 | `uio[0]`, output (spi-ctrl-ncs2), open drain (spi-ctrl-ncs4) | Chip select of target 0, low = selected (only in: spi-ctrl-ncs2, spi-ctrl-ncs4) | |
| | CS1 | `uio[4]`, output (spi-ctrl-ncs2), open drain (spi-ctrl-ncs4) | Chip select of target 1, low = selected (only in: spi-ctrl-ncs2, spi-ctrl-ncs4) | |
| | CS2 | `uio[5]`, open drain | Chip select of target 2, low = selected (only in: spi-ctrl-ncs4) | |
| | CS3 | `uio[6]`, open drain | Chip select of target 3, low = selected (only in: spi-ctrl-ncs4) | |
| SPI target and monitor: `spi_tgt.s`, `spi_mon.s`, `spi_chain.s`, `spi_wtgt.s` | SCK | `uio[3]`, input | SPI clock from the controller | [wave-spi-tgt](https://notcleo.github.io/cleo/gallery/#wave-spi-tgt) |
| | CS | `uio[0]`, input | Chip select from the controller, low while Cleo is addressed (high in the active-high mode) | |
| | MOSI | `uio[1]`, input | Data from the controller; a target or a monitor samples it on the SCK edge of the mode (only in: spi_mon.s, spi_tgt.s, spi_wtgt.s) | |
| | MISO | `uio[2]`, output or high-Z (spi_tgt.s, spi_wtgt.s), input (spi_mon.s) | Answer of the target, high-Z while CS is inactive; the monitor only reads it (only in: spi_mon.s, spi_tgt.s, spi_wtgt.s) | |
| | DIN | `uio[1]`, input | Data from the previous device of the daisy chain (only in: spi_chain.s) | |
| | DOUT | `uio[2]`, output or high-Z | Data to the next device of the chain, high-Z while CS is inactive (only in: spi_chain.s) | |
| I2C controller: `i2c_ctrl.s`, `i2c_mc.s`, `i2c_busw.s`, `i2c_pec.s` | SCL | `uio[6]`, open drain | I2C clock, driven low or released by Cleo; the target can hold it low to stretch | [wave-i2c-ctrl](https://notcleo.github.io/cleo/gallery/#wave-i2c-ctrl) |
| | SDA | `uio[5]`, open drain | I2C data: address, data bytes and ACK; changes only while SCL is low, except for START and STOP | |
| I2C target and monitor: `i2c_tgt.s`, `i2c_mon.s`, `i2c_eeprom.s`, `i2c_regs.s` | SCL | `uio[6]`, open drain (i2c_eeprom.s, i2c_regs.s, i2c_tgt.s), input (i2c_mon.s) | I2C clock of the controller; Cleo as target holds it low to stretch until the host is ready | [wave-i2c-tgt](https://notcleo.github.io/cleo/gallery/#wave-i2c-tgt) |
| | SDA | `uio[5]`, open drain (i2c_eeprom.s, i2c_regs.s, i2c_tgt.s), input (i2c_mon.s) | I2C data: Cleo as target drives the ACK and the bytes that are read; the monitor only listens | |

### UART buses

| Protocol (mode) | Signal | Pad, direction | Meaning | Website |
|---|---|---|---|---|
| RS-485, LIN, DMX512, Modbus, PROFIBUS: `uart_frm.s`, `lin_resp.s`, `uart_brk.s`, `uart_gap.s` | TXD | `uo_out[0]`, output | Serial data to the bus transceiver, idle high; a long low is the break of LIN and DMX512 | [wave-rs485](https://notcleo.github.io/cleo/gallery/#wave-rs485) |
| | DE | `uo_out[1]`, output | Driver enable of the RS-485 transceiver, high while Cleo sends (only in: uart_frm.s) | |
| | RXD | `ui_in[7]`, input | Serial data from the bus transceiver (only in: lin_resp.s, uart_brk.s, uart_gap.s) | |
| Half duplex, SDI-12, UPDI, ISO 7816: `uart_hd.s`, `iso7816.s` | WIRE | `uio[4]`, open drain (uart-hd-1m, updi-225k), input and output (sdi12-1200) | The one wire for both directions; Cleo releases it when it is not sending (only in: uart_hd.s) | [wave-uart-hd](https://notcleo.github.io/cleo/gallery/#wave-uart-hd) |
| | IO | `uio[4]`, open drain | Card I/O line for both directions, with a pull-up; pulled low after a character to report a parity error (only in: iso7816.s) | |
| IrDA: `irda_tx.s`, `irda_rx.s` | IR_TXD | `uo_out[0]`, output | To the LED driver of the transceiver: a short high pulse for each 0 bit, nothing for a 1 (only in: irda_tx.s) | [wave-irda](https://notcleo.github.io/cleo/gallery/#wave-irda) |
| | IR_RXD | `ui_in[7]`, input | From the transceiver: a short low pulse for each 0 bit (only in: irda_rx.s) | |

### SPI variants

| Protocol (mode) | Signal | Pad, direction | Meaning | Website |
|---|---|---|---|---|
| 3-wire and dual SPI: `spi_hd.s`, `spi_dsmp.s`, `spi_3wt.s`, `qspi_smp.s` | SCK | `uio[3]`, output (spi_hd.s), input (spi_3wt.s) | SPI clock: made by Cleo, or by the controller when Cleo is the 3-wire target | [wave-spi-hd](https://notcleo.github.io/cleo/gallery/#wave-spi-hd) |
| | CS | `uio[0]`, output (spi_hd.s), input (spi_3wt.s) | Chip select, low during a transfer | |
| | IO0 | `uio[1]`, input and output | Shared data line: command and address out, then data in; bit 0 of each pair or nibble in dual and quad reads (only in: spi_hd.s) | |
| | IO1 | `uio[2]`, input (spi-hd-mode0, spi-hd-mode1, spi-hd-mode2, spi-hd-mode3, spi-hd-ta2), input and output (qspi_smp.s, spi_dsmp.s) | Second data line of dual and quad transfers; unused in 3-wire modes (only in: spi_hd.s) | |
| | SDIO | `uio[1]`, input and output | One data line for both directions: Cleo reads the command, then drives the answer (only in: spi-3wt) | |
| | SK | `uio[3]`, input | Clock from the controller (only in: spi-3wt-nsm) | |
| | DI | `uio[1]`, input | Data from the controller to Cleo (only in: spi-3wt-nsm) | |
| | DO | `uio[2]`, output or high-Z | Data from Cleo to the controller, high-Z when unused (only in: spi-3wt-nsm) | |
| | IO2 | `uio[4]`, input | Third data line of a quad read, from the flash (only in: qspi_smp.s) | |
| | IO3 | `uio[5]`, input | Fourth data line of a quad read, from the flash (only in: qspi_smp.s) | |
| Microwire: `spi_mw.s`, `spi_mwt.s` | SK | `uio[3]`, output (spi_mw.s), input (spi_mwt.s) | Microwire clock, made by the controller | [wave-microwire](https://notcleo.github.io/cleo/gallery/#wave-microwire) |
| | CS | `uio[0]`, output (spi_mw.s), input (spi_mwt.s) | Chip select, high during a transfer (low in the National frame mode) | |
| | DI | `uio[1]`, output (spi_mw.s), input (spi_mwt.s) | Command, address and data into the memory device | |
| | DO | `uio[2]`, input (spi_mw.s), output or high-Z (spi_mwt.s) | Data out of the memory device, also its ready signal after a write | |
| TI SSI: `spi_ssi.s`, `spi_ssit.s` | SCK | `uio[3]`, output (spi_ssi.s), input (spi_ssit.s) | Serial clock, made by the controller | [wave-ti-ssi](https://notcleo.github.io/cleo/gallery/#wave-ti-ssi) |
| | FS | `uio[0]`, output (spi_ssi.s), input (spi_ssit.s) | Frame sync: one clock high before the first bit of a word | |
| | TXD | `uio[1]`, output | Data sent by Cleo (only in: spi_ssi.s) | |
| | RXD | `uio[2]`, input | Data received by Cleo (only in: spi_ssi.s) | |
| | RXD | `uio[1]`, input | Data received by Cleo (only in: spi_ssit.s) | |
| | TXD | `uio[2]`, output or high-Z (ti-ssi-tgt), input (ti-ssi-tgt-rx) | Data sent by Cleo (only in: spi_ssit.s) | |
| SPI flash and SD card: `spi_flash.s`, `sd_spi.s` | SCK | `uio[3]`, input (spi_flash.s), output (sd_spi.s) | SPI clock: from the controller when Cleo is the flash, made by Cleo for the SD card | [wave-spi-flash](https://notcleo.github.io/cleo/gallery/#wave-spi-flash) |
| | CS | `uio[0]`, input (spi_flash.s), output (sd_spi.s) | Chip select, low during a command | |
| | MOSI | `uio[1]`, input (spi-flash), input and output (spi-flash-dual), output (sd_spi.s) | Data from controller to device: command, address, data; also an output of the flash in a dual read | |
| | MISO | `uio[2]`, output or high-Z (spi_flash.s), input (sd_spi.s) | Data from device to controller | |

### Bridges

| Protocol (mode) | Signal | Pad, direction | Meaning | Website |
|---|---|---|---|---|
| UART, SPI and I2C bridges: `bridge_uart_spi.s`, `bridge_i2c_uart.s` | RXD | `ui_in[7]`, input | UART input: each byte received here goes out on SPI (only in: bridge_uart_spi.s) | [wave-bridge](https://notcleo.github.io/cleo/gallery/#wave-bridge) |
| | SCK | `uio[3]`, output | SPI clock made by Cleo (only in: bridge_uart_spi.s) | |
| | CS | `uio[0]`, output | Chip select, low while a byte is sent (only in: bridge_uart_spi.s) | |
| | MOSI | `uio[1]`, output | The UART byte, now as SPI data (only in: bridge_uart_spi.s) | |
| | SCL | `uio[6]`, open drain | I2C clock of the controller; held low to stretch while the UART side is busy (only in: bridge_i2c_uart.s) | |
| | SDA | `uio[5]`, open drain | I2C data: the bytes written here go out on the UART (only in: bridge_i2c_uart.s) | |
| | TXD | `uo_out[0]`, output | UART output with the bytes written over I2C (only in: bridge_i2c_uart.s) | |

### USB and Ethernet

| Protocol (mode) | Signal | Pad, direction | Meaning | Website |
|---|---|---|---|---|
| USB low speed: `usb_ls.s`, `usb_hc.s`, `usb_sniff.s` | DP | `uio[4]`, input and output (usb_hc.s, usb_ls.s), input (usb_sniff.s) | D+ of the USB pair. J (idle): D+ low, D- high. K: the opposite. Both low: end of packet | [wave-usb-ls](https://notcleo.github.io/cleo/gallery/#wave-usb-ls) |
| | DM | `uio[5]`, input and output (usb_hc.s, usb_ls.s), input (usb_sniff.s) | D- of the USB pair | |
| | PULLUP | `uio[6]`, output | Drives the 1.5 kOhm pull-up on D-; high = the device shows itself to the host (only in: usb_ls.s) | |
| 10BASE-T Ethernet: `eth_tx.s`, `lp_tx.s`, `lp_rx.s`, `mii_tx.s`, `crc32.s` | TXP | `uio[0]`, output or high-Z (eth_tx.s), output (lp_tx.s) | Positive half of the transmit pair, to the line driver: Manchester bits and link pulses, low when idle (only in: eth_tx.s, lp_tx.s) | [wave-ethernet](https://notcleo.github.io/cleo/gallery/#wave-ethernet) |
| | TXN | `uio[1]`, output or high-Z (eth_tx.s), output (lp_tx.s) | Negative half of the transmit pair: the inverse of TXP while a frame is sent, low when idle (only in: eth_tx.s, lp_tx.s) | |
| | RXD | `uio[2]`, input | Received line from the comparator: Manchester bits and link pulses (only in: eth-rx, eth-lp-rx, arp-udp-tx) | |
| | LED | `uio[3]`, output | Link state, high = link up (only in: lp_rx.s) | |
| | TX_CLK | `uio[7]`, input | Transmit clock from the PHY (MII) (only in: mii_tx.s) | |
| | TX_EN | `uio[6]`, output | Transmit enable, high during a frame (MII) (only in: mii_tx.s) | |
| | TXD0 | `uio[0]`, output | Bit 0 of the transmit nibble (MII) (only in: mii_tx.s) | |
| | TXD1 | `uio[1]`, output | Bit 1 of the transmit nibble (MII) (only in: mii_tx.s) | |
| | TXD2 | `uio[2]`, output | Bit 2 of the transmit nibble (MII) (only in: mii_tx.s) | |
| | TXD3 | `uio[3]`, output | Bit 3 of the transmit nibble (MII) (only in: mii_tx.s) | |
| MDIO: `mdio_ctrl.s`, `mdio_phy.s` | MDC | `uio[4]`, output (mdio_ctrl.s), input (mdio_phy.s) | Management clock, made by the station | [wave-mdio](https://notcleo.github.io/cleo/gallery/#wave-mdio) |
| | MDIO | `uio[5]`, input and output | Management data with a pull-up: the station sends the address, the side that owns the data drives the 16 data bits | |

### CAN

| Protocol (mode) | Signal | Pad, direction | Meaning | Website |
|---|---|---|---|---|
| CAN: `can.s`, `can2b.s` | CAN | `uio[4]`, open drain (can-2a-500k, can-legacy, can-2b-500k, can-1m, can-sjw, can-triple), input (can-listen, can-fd-listen) | The bus as one wire with a pull-up: low = dominant (0), high = recessive (1) | [wave-can](https://notcleo.github.io/cleo/gallery/#wave-can) |
| | TXD | `uio[4]`, output | To the CAN transceiver, low = dominant (only in: can-xcvr) | |
| | RXD | `ui_in[6]`, input | From the CAN transceiver: the state of the bus, low = dominant (only in: can-xcvr) | |

### Debug and programming

| Protocol (mode) | Signal | Pad, direction | Meaning | Website |
|---|---|---|---|---|
| JTAG: `jtag_ctrl.s`, `jtag_tap.s` | TCK | `uio[3]`, output (jtag_ctrl.s), input (jtag_tap.s) | Test clock, made by the controller | [wave-jtag](https://notcleo.github.io/cleo/gallery/#wave-jtag) |
| | TMS | `uio[0]`, output (jtag_ctrl.s), input (jtag_tap.s) | Mode select: steps the state machine of the test port on each rising TCK edge | |
| | TDI | `uio[1]`, output (jtag_ctrl.s), input (jtag_tap.s) | Data into the device | |
| | TDO | `uio[2]`, input (jtag_ctrl.s), output or high-Z (jtag_tap.s) | Data out of the device, high-Z when nothing is shifted | |
| | TRST | `uio[4]`, input | Test reset, low = reset (only in: jtag_tap.s) | |
| SWD and SWO: `swd_host.s`, `swd_dp.s`, `swo_man.s` | SWCLK | `uio[3]`, output (swd_host.s), input (swd_dp.s) | Debug clock, made by the debug host (only in: swd_dp.s, swd_host.s) | [wave-swd](https://notcleo.github.io/cleo/gallery/#wave-swd) |
| | SWDIO | `uio[1]`, input and output | Debug data for both directions: request, then ACK and data, with a turnaround clock in between (only in: swd_dp.s, swd_host.s) | |
| | SWO | `ui_in[7]`, input | Trace output of the target, one line (only in: swo_man.s) | |
| SWIM: `swim.s` | SWIM | `uio[4]`, open drain | Single-wire debug line with a pull-up, both directions: a short low is a 1, a long low is a 0 | [wave-swim](https://notcleo.github.io/cleo/gallery/#wave-swim) |

### Other buses

| Protocol (mode) | Signal | Pad, direction | Meaning | Website |
|---|---|---|---|---|
| PS/2: `ps2_dev.s`, `ps2_host.s` | CLK | `uio[6]`, open drain | Clock, made by the device; the host holds it low to stop the device or to ask for a transfer | [wave-ps2](https://notcleo.github.io/cleo/gallery/#wave-ps2) |
| | DATA | `uio[5]`, open drain | Data: start bit, 8 bits LSB first, odd parity, stop bit | |
| Manchester and differential Manchester: `manchester.s`, `dman_tx.s`, `dman_rx.s` | TX | `uo_out[3]`, output | Manchester output: an edge in the middle of every bit, its direction is the value (only in: manchester.s) | [wave-manchester](https://notcleo.github.io/cleo/gallery/#wave-manchester) |
| | RX | `ui_in[4]`, input | Manchester input, timed from the mid-bit edges (only in: manchester.s) | |
| | LINE | `uo_out[6]`, output | Differential Manchester output: an edge in the middle of every bit, a further edge at its start gives the value (only in: dman_tx.s) | |
| | LINE | `ui_in[6]`, input | Differential Manchester input (only in: dman_rx.s) | |
| DALI: `dali.s`, `dali_gear.s` | TX | `uo_out[6]`, output | Cleo as controller, to the bus interface: Manchester bits, high = idle (only in: dali.s) | [wave-dali](https://notcleo.github.io/cleo/gallery/#wave-dali) |
| | RX | `ui_in[6]`, input | Cleo as controller, from the bus interface: the answer of the gear (only in: dali.s) | |
| | TX | `uo_out[7]`, output | Cleo as control gear, to the bus interface: its one-byte answer (only in: dali_gear.s) | |
| | RX | `ui_in[5]`, input | Cleo as control gear, from the bus interface: the command of the controller (only in: dali_gear.s) | |
| HDMI CEC: `cec_init.s`, `cec_fol.s` | CEC | `uio[4]`, open drain | The CEC wire with a pull-up; Cleo as initiator sends, the follower pulls the ACK bit low (only in: cec_init.s) | [wave-hdmi-cec](https://notcleo.github.io/cleo/gallery/#wave-hdmi-cec) |
| | CEC | `uio[7]`, open drain | The CEC wire with a pull-up; Cleo as follower listens and pulls the ACK bit low (only in: cec_fol.s) | |
| J1850: `j1850_vpw.s`, `j1850_pwm.s` | TXD | `uo_out[6]`, output | To the bus transceiver, high = drive the bus active | [wave-j1850](https://notcleo.github.io/cleo/gallery/#wave-j1850) |
| | RXD | `ui_in[6]`, input | From the bus transceiver, high = the bus is active | |
| I2S: `i2s.s` | BCLK | `uo_out[6]`, output | Bit clock, made by Cleo | [wave-i2s](https://notcleo.github.io/cleo/gallery/#wave-i2s) |
| | WS | `uo_out[7]`, output | Word select: low = left channel, high = right, one bit ahead of the data | |
| | SD | `uo_out[3]`, output | Audio data from Cleo, MSB first | |
| | SDIN | `ui_in[6]`, input | Audio data to Cleo; used only in the duplex mode | |
| S/PDIF: `spdif_tx.s`, `spdif_rx.s` | SPDIF | `uo_out[6]`, output | Digital audio output, biphase mark: an edge at every bit start, a further one in the middle for a 1 (only in: spdif_tx.s) | [wave-spdif](https://notcleo.github.io/cleo/gallery/#wave-spdif) |
| | SPDIF | `ui_in[6]`, input | Digital audio input, biphase mark; polarity does not matter (only in: spdif_rx.s) | |
| TM1637: `tm1637.s` | CLK | `uo_out[6]`, output | Clock to the display driver | [wave-tm1637](https://notcleo.github.io/cleo/gallery/#wave-tm1637) |
| | DIO | `uio[4]`, open drain | Data to the display driver with a pull-up; the driver pulls it low for the ACK | |
| IRIG-B: `irig_tx.s`, `irig_rx.s` | IRIG | `uo_out[6]`, output | Time code output: 10 ms elements, the length of the high pulse gives 0, 1 or a marker (only in: irig_tx.s) | [wave-irig-b](https://notcleo.github.io/cleo/gallery/#wave-irig-b) |
| | PPS | `ui_in[7]`, input | One pulse per second from a reference, can start the frame; not used in this mode (only in: irig_tx.s) | |
| | IRIG | `ui_in[6]`, input | Time code input (only in: irig_rx.s) | |
| | PPS | `uo_out[7]`, output | One pulse per second made by Cleo from the received code (only in: irig_rx.s) | |
| SMPTE LTC: `ltc_tx.s`, `ltc_rx.s` | LTC | `uo_out[6]`, output | Time code output, biphase mark, 80 bits per video frame (only in: ltc_tx.s) | [wave-ltc](https://notcleo.github.io/cleo/gallery/#wave-ltc) |
| | LTC | `ui_in[6]`, input | Time code input; polarity does not matter (only in: ltc_rx.s) | |
| SpaceWire: `spw_tx.s`, `spw_rx.s` | D | `uo_out[6]`, output | Data to the line driver (only in: spw_tx.s) | [wave-spacewire](https://notcleo.github.io/cleo/gallery/#wave-spacewire) |
| | S | `uo_out[7]`, output | Strobe to the line driver: changes in every bit where the data does not (only in: spw_tx.s) | |
| | D | `ui_in[6]`, input | Data from the line receiver (only in: spw_rx.s) | |
| | S | `ui_in[5]`, input | Strobe from the line receiver; data and strobe together give the clock (only in: spw_rx.s) | |

### Pulse, LED and motor

| Protocol (mode) | Signal | Pad, direction | Meaning | Website |
|---|---|---|---|---|
| WS2812 and SK6812: `ws2812.s` | DOUT | `uo_out[2]`, output | LED data: every bit starts high, the length of the high part gives 0 or 1; a long low latches the colours | [wave-ws2812](https://notcleo.github.io/cleo/gallery/#wave-ws2812) |
| APA102: `apa102.s` | CKI | `uo_out[6]`, output | Clock to the LED string, idle low | [wave-apa102](https://notcleo.github.io/cleo/gallery/#wave-apa102) |
| | DI | `uo_out[7]`, output | Data to the LED string: changes when the clock falls, read when it rises | |
| DShot: `dshot.s` | ESC | `uo_out[6]`, output | Throttle frame to the motor controller: 16 bits, high for 3/8 of a bit = 0, for 3/4 = 1 | [wave-dshot](https://notcleo.github.io/cleo/gallery/#wave-dshot) |
| PWM, servo and PPM: `pwm.s`, `ppm.s` | PWM | `uo_out[6]`, output | Pulse output: the width of the high part is the value (only in: pwm.s) | [wave-pwm](https://notcleo.github.io/cleo/gallery/#wave-pwm) |
| | PPM | `uo_out[6]`, output | Several servo channels in one line: the distance from pulse to pulse is the value (only in: ppm.s) | |
| Quadrature: `quad.s`, `quad_gen.s` | A | `uo_out[6]`, output | First encoder phase, made by Cleo (only in: quad_gen.s) | [wave-quadrature](https://notcleo.github.io/cleo/gallery/#wave-quadrature) |
| | B | `uo_out[7]`, output | Second encoder phase, a quarter period apart; which one leads gives the direction (only in: quad_gen.s) | |
| | A | `ui_in[5]`, input | First encoder phase, read by Cleo (only in: quad.s) | |
| | B | `ui_in[6]`, input | Second encoder phase, read by Cleo; the count goes up when A leads (only in: quad.s) | |
| Step and direction: `stepdir.s` | STEP | `uo_out[6]`, output | One high pulse per motor step | [wave-stepdir](https://notcleo.github.io/cleo/gallery/#wave-stepdir) |
| | DIR | `uo_out[7]`, output | Direction, set before the first step of a move | |
| | ESTOP | `ui_in[6]`, input | Emergency stop, high = stop at once | |
| Infrared remote control: `nec.s`, `ir_tx.s`, `ir_rx.s` | IR_LED | `uo_out[6]`, output | To the LED driver: bursts of the carrier (36, 38 or 40 kHz), high = LED on (only in: ir_tx.s) | [wave-ir](https://notcleo.github.io/cleo/gallery/#wave-ir) |
| | IR_LOOP | `ui_in[6]`, input | Not used by the program: the LED line looped back by the test bench (only in: ir_tx.s) | |
| | IR_IN | `ui_in[0]`, input | Output of an infrared receiver module, low while it sees the carrier (only in: nec.s) | |
| | IR_IN | `ui_in[6]`, input | Output of an infrared receiver module, low while it sees the carrier (only in: ir_rx.s) | |
| HC-SR04: `hcsr04.s`, `hcsr04_dev.s` | TRIG | `uo_out[6]`, output | Trigger pulse to the sensor (only in: hcsr04.s) | [wave-hcsr04](https://notcleo.github.io/cleo/gallery/#wave-hcsr04) |
| | ECHO | `ui_in[6]`, input | Echo from the sensor: the high time is the distance (only in: hcsr04.s) | |
| | TRIG | `ui_in[5]`, input | Trigger pulse from the controller; Cleo plays the sensor (only in: hcsr04_dev.s) | |
| | ECHO | `uo_out[7]`, output | Echo made by Cleo: the high time is the distance (only in: hcsr04_dev.s) | |

### Sensors and encoders

| Protocol (mode) | Signal | Pad, direction | Meaning | Website |
|---|---|---|---|---|
| 1-Wire: `onewire.s`, `onewire_dev.s` | DQ | `uio[4]`, open drain | The one data wire with a pull-up; Cleo as controller starts every bit with a low pulse (only in: onewire.s) | [wave-1-wire](https://notcleo.github.io/cleo/gallery/#wave-1-wire) |
| | DQ | `uio[7]`, open drain | The one data wire with a pull-up; Cleo as device answers in the slots of the controller (only in: onewire_dev.s) | |
| DHT22: `dht.s`, `dht_dev.s` | DATA | `uio[4]`, open drain | The one data wire with a pull-up: start pulse from Cleo, then 40 bits from the sensor (only in: dht.s) | [wave-dht](https://notcleo.github.io/cleo/gallery/#wave-dht) |
| | DATA | `uio[7]`, open drain | The one data wire with a pull-up; Cleo plays the sensor and sends the 40 bits (only in: dht_dev.s) | |
| HX711: `hx711.s`, `hx711_dev.s` | PD_SCK | `uo_out[6]`, output | Clock to the converter; held high it powers the part down (only in: hx711.s) | [wave-hx711](https://notcleo.github.io/cleo/gallery/#wave-hx711) |
| | DOUT | `ui_in[6]`, input | Data from the converter: low = ready, then 24 bits, MSB first (only in: hx711.s) | |
| | PD_SCK | `ui_in[5]`, input | Clock from the controller; Cleo plays the converter (only in: hx711_dev.s) | |
| | DOUT | `uo_out[7]`, output | Data from Cleo as the converter: high = not ready, then 24 bits (only in: hx711_dev.s) | |
| SSI and BiSS-C: `ssi.s`, `ssi_enc.s` | MA | `uo_out[6]`, output | Clock to the encoder, idle high (only in: ssi.s) | [wave-ssi](https://notcleo.github.io/cleo/gallery/#wave-ssi) |
| | SLO | `ui_in[6]`, input | Position data from the encoder (only in: ssi.s) | |
| | MA | `ui_in[5]`, input | Clock from the controller; Cleo plays the encoder (only in: ssi_enc.s) | |
| | SLO | `uo_out[7]`, output | Position data from Cleo as the encoder, idle high (only in: ssi_enc.s) | |
| SENT: `sent_rx.s`, `sent_tx.s` | SENT | `ui_in[6]`, input | Sensor line: the time from one falling edge to the next is a 4-bit value (only in: sent_rx.s) | [wave-sent](https://notcleo.github.io/cleo/gallery/#wave-sent) |
| | SENT | `uo_out[6]`, output | Sensor line made by Cleo: the time from one falling edge to the next is a 4-bit value (only in: sent_tx.s) | |
| PSI5: `psi5_tx.s`, `psi5_rx.s` | DATA | `uo_out[6]`, output | To the current-loop transmitter: Manchester bits, high = sink current (only in: psi5_tx.s) | [wave-psi5](https://notcleo.github.io/cleo/gallery/#wave-psi5) |
| | SYNC | `ui_in[6]`, input | Sync pulse from the control unit, seen by a comparator; used only in psi5-tx-sync (only in: psi5_tx.s) | |
| | DATA | `ui_in[6]`, input | From the current comparator: Manchester bits, high = the sensor sinks current (only in: psi5_rx.s) | |
| Wiegand: `wiegand_tx.s`, `wiegand_rx.s` | D0 | `uo_out[6]`, output | A low pulse here is a 0; idle high (only in: wiegand_tx.s) | [wave-wiegand](https://notcleo.github.io/cleo/gallery/#wave-wiegand) |
| | D1 | `uo_out[7]`, output | A low pulse here is a 1; idle high (only in: wiegand_tx.s) | |
| | D0 | `ui_in[5]`, input | From the reader: a low pulse is a 0 (only in: wiegand_rx.s) | |
| | D1 | `ui_in[6]`, input | From the reader: a low pulse is a 1 (only in: wiegand_rx.s) | |
| Pulse and frequency meter: `meter.s`, `freq.s` | IN | `ui_in[0]`, input | The signal to measure; Cleo never drives it | [wave-meter](https://notcleo.github.io/cleo/gallery/#wave-meter) |

### Flexibility trial

| Protocol (mode) | Signal | Pad, direction | Meaning | Website |
|---|---|---|---|---|
| TDM: `tdm.s` | TX_BCLK | `uo_out[6]`, output | Bit clock of the transmitter, made by Cleo | [wave-tdm](https://notcleo.github.io/cleo/gallery/#wave-tdm) |
| | TX_FS | `uo_out[7]`, output | Frame sync of the transmitter: high for one bit before slot 1 | |
| | TX_SD | `uo_out[3]`, output | Data of the transmitter: 8 slots of 16 bits, MSB first | |
| | RX_BCLK | `ui_in[4]`, input | Bit clock into the receiver | |
| | RX_FS | `ui_in[5]`, input | Frame sync into the receiver | |
| | RX_SD | `ui_in[6]`, input | Data into the receiver, read when the clock rises | |
| LPC: `lpc.s` | LCLK | `uio[4]`, output | Bus clock, made by Cleo as host | [wave-lpc](https://notcleo.github.io/cleo/gallery/#wave-lpc) |
| | LFRAME | `uio[5]`, output | Start of a cycle, active low | |
| | LAD0 | `uio[0]`, input and output | Bit 0 of the shared command, address and data nibble; released for the answer of the peripheral | |
| | LAD1 | `uio[1]`, input and output | Bit 1 of the shared command, address and data nibble; released for the answer of the peripheral | |
| | LAD2 | `uio[2]`, input and output | Bit 2 of the shared command, address and data nibble; released for the answer of the peripheral | |
| | LAD3 | `uio[3]`, input and output | Bit 3 of the shared command, address and data nibble; released for the answer of the peripheral | |
| EM4100: `em4100.s` | TAG_OUT | `uo_out[6]`, output | Tag side, to the load modulator: Manchester bits, the 64-bit frame repeats | [wave-em4100](https://notcleo.github.io/cleo/gallery/#wave-em4100) |
| | READER_IN | `ui_in[5]`, input | Reader side, from the demodulator: the same code | |
| Qi: `qi.s` | TX_MOD | `uo_out[6]`, output | Power receiver side, to the load switch: biphase bits at 2 kbit/s | [wave-qi](https://notcleo.github.io/cleo/gallery/#wave-qi) |
| | RX | `ui_in[5]`, input | Power transmitter side: the demodulated line, either polarity | |
| Maple: `maple.s` | SDCKA | `uio[6]`, input and output | One of two lines that take turns as clock and data; released while the device answers | [wave-maple](https://notcleo.github.io/cleo/gallery/#wave-maple) |
| | SDCKB | `uio[7]`, input and output | The other line; when it falls, SDCKA holds the data bit | |

### Several engines at once

| Protocol (mode) | Signal | Pad, direction | Meaning | Website |
|---|---|---|---|---|
| Several protocols at once: `uart_tx.s`, `uart_rx.s`, `spi_ctrl.s`, `i2c_tgt.s`, `spi_tgt.s`, `can.s`, `can2b.s`, `spi_mon.s`, `uart_mon.s`, `i2c_ctrl.s`, `i2c_mon.s`, `meter.s`, `freq.s`, `jtag_ctrl.s`, `jtag_tap.s`, `swd_host.s`, `swd_dp.s`, `ps2_host.s`, `ps2_dev.s`, `mdio_ctrl.s`, `mdio_phy.s`, `lp_tx.s`, `lp_rx.s`, `crc32.s` | TXD | `uo_out[0]`, output | UART transmitter | [wave-multi](https://notcleo.github.io/cleo/gallery/#wave-multi) |
| | CTS | `ui_in[2]`, input | Clear to send of the UART transmitter; not used in these runs (only in: multi-uart-echo, multi-can-uart, multi-can2b-uart, multi-listen-uart) | |
| | RXD | `ui_in[1]`, input | UART receiver, on the pin of the echo demo (only in: multi-uart-echo) | |
| | RXD | `ui_in[7]`, input | UART receiver (only in: multi-uart-spi, multi-c2-full, multi-can-uart, multi-can2b-uart, multi-listen-uart) | |
| | SCK | `uio[3]`, output (multi-uart-spi, multi-spi-pair-mon), input (multi-c2-full) | SPI clock (only in: multi-uart-spi, multi-c2-full, multi-spi-pair-mon) | |
| | CS | `uio[0]`, output (multi-uart-spi, multi-spi-pair-mon), input (multi-c2-full) | SPI chip select, low during a transfer (only in: multi-uart-spi, multi-c2-full, multi-spi-pair-mon) | |
| | MOSI | `uio[1]`, output (multi-uart-spi, multi-spi-pair-mon), input (multi-c2-full) | SPI data from controller to target (only in: multi-uart-spi, multi-c2-full, multi-spi-pair-mon) | |
| | MISO | `uio[2]`, output or high-Z (multi-c2-full, multi-spi-pair-mon), input (multi-uart-spi) | SPI data from target to controller (only in: multi-uart-spi, multi-c2-full, multi-spi-pair-mon) | |
| | SCL | `uio[6]`, open drain | I2C clock with a pull-up (only in: multi-c2-full, multi-i2c-mon, multi-i2c-pair) | |
| | SDA | `uio[5]`, open drain | I2C data with a pull-up (only in: multi-c2-full, multi-i2c-mon, multi-i2c-pair) | |
| | CAN | `uio[4]`, open drain (multi-can-uart, multi-can2b-uart), input (multi-listen-uart) | CAN bus as one wire: low = dominant (0), high = recessive (1) (only in: multi-can-uart, multi-can2b-uart, multi-listen-uart) | |
| | RXD | `ui_in[0]`, input | UART receiver, moved here because the monitor uses ui[7] (only in: multi-uart-mon) | |
| | LINE_A | `ui_in[7]`, input | First UART line, listened to by the monitor (only in: multi-uart-mon) | |
| | LINE_B | `ui_in[6]`, input | Second UART line, listened to by the monitor (only in: multi-uart-mon) | |
| | TGT_SCL | `uio[2]`, open drain | I2C clock at the target engine, wired to uio[6] outside the chip (only in: multi-i2c-pair) | |
| | TGT_SDA | `uio[1]`, open drain | I2C data at the target engine, wired to uio[5] outside the chip (only in: multi-i2c-pair) | |
| | IN | `ui_in[0]`, input | The signal measured by the pulse meter and the frequency counter together (only in: multi-meter-freq) | |
| | TCK | `uio[3]`, output | JTAG clock from the controller engine (only in: multi-jtag-pair) | |
| | TMS | `uio[0]`, output | JTAG mode select (only in: multi-jtag-pair) | |
| | TDI | `uio[1]`, output | JTAG data into the device engine (only in: multi-jtag-pair) | |
| | TDO | `uio[2]`, output or high-Z | JTAG data from the device engine back to the controller engine (only in: multi-jtag-pair) | |
| | SWCLK | `uio[3]`, output | SWD clock from the host engine (only in: multi-swd-pair) | |
| | SWDIO | `uio[4]`, input and output | SWD data, shared by the host engine and the device engine (only in: multi-swd-pair) | |
| | HOST_CLK | `uio[6]`, open drain | PS/2 clock at the host engine (only in: multi-ps2-pair) | |
| | HOST_DATA | `uio[5]`, open drain | PS/2 data at the host engine (only in: multi-ps2-pair) | |
| | DEV_CLK | `uio[4]`, open drain | PS/2 clock at the device engine, wired to uio[6] outside the chip (only in: multi-ps2-pair) | |
| | DEV_DATA | `uio[7]`, open drain | PS/2 data at the device engine, wired to uio[5] outside the chip (only in: multi-ps2-pair) | |
| | MDC | `uio[4]`, output | Management clock from the station engine (only in: multi-mdio-pair) | |
| | MDIO | `uio[5]`, input and output | Management data at the station engine (only in: multi-mdio-pair) | |
| | PHY_MDC | `uio[6]`, input | Management clock at the PHY engine, wired to uio[4] outside the chip (only in: multi-mdio-pair) | |
| | PHY_MDIO | `uio[7]`, input and output | Management data at the PHY engine, wired to uio[5] outside the chip (only in: multi-mdio-pair) | |
| | TXP | `uio[0]`, output | Link pulses to the line driver (only in: multi-lp-crc) | |
| | TXN | `uio[1]`, output | Negative half of the transmit pair, held low by the link-pulse program (only in: multi-lp-crc) | |
| | RXD | `uio[2]`, input | Received Ethernet line from the comparator: link pulses (only in: multi-lp-crc) | |
| | LED | `uio[3]`, output | Link state, high = link up (only in: multi-lp-crc) | |
| Fault injection: `uart_tx.s`, `spi_tgt.s`, `i2c_tgt.s`, `can.s` | TXD | `uo_out[0]`, output | UART output with the injected fault (only in: uart_tx.s) | [wave-fault](https://notcleo.github.io/cleo/gallery/#wave-fault) |
| | CTS | `ui_in[2]`, input | Clear to send; not used in this run (only in: uart_tx.s) | |
| | SCK | `uio[3]`, input | SPI clock from the controller (only in: spi_tgt.s) | |
| | CS | `uio[0]`, input | Chip select from the controller, low while Cleo is addressed (only in: spi_tgt.s) | |
| | MOSI | `uio[1]`, input | SPI data from the controller (only in: spi_tgt.s) | |
| | MISO | `uio[2]`, output or high-Z | SPI answer of Cleo with the injected fault (only in: spi_tgt.s) | |
| | SCL | `uio[6]`, open drain | I2C clock of the controller; Cleo can hold it low (only in: i2c_tgt.s) | |
| | SDA | `uio[5]`, open drain | I2C data; Cleo's part carries the injected fault (only in: i2c_tgt.s) | |
| | CAN | `uio[4]`, open drain | CAN bus as one wire: low = dominant; the frame of Cleo carries the injected fault (only in: can.s) | |
