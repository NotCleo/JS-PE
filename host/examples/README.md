# Host examples

MicroPython for the RP2350 on the Tiny Tapeout demo board. Each file's header gives the assembler command, the wiring
and what it prints. Copy the `.bin`, `host/jspe.py` (and `host/eth.py` for Ethernet) to the board, then
`mpremote run host/examples/<file>`.

| File | Programs | What it does | Outside hardware |
|---|---|---|---|
| `uart.py` | `uart_tx.s`, `uart_rx.s` | bytes both ways with a PIO UART partner | none |
| `spi.py` | `spi_ctrl.s`, `spi_tgt.s` | the chip's controller reads the chip's own target | none |
| `i2c.py` | `i2c_tgt.s` | the RP2350 scans, writes and reads the target | pull-ups (internal ones work at 100 kHz) |
| `ws2812.py` | `ws2812.s` | drives an LED strip | LED strip, level shifter |
| `manchester.py` | `manchester.s` | Manchester TX to RX | one jumper |
| `bridge.py` | `bridge_i2c_uart.s` or `bridge_uart_spi.s` | on-chip bridge, no host in the data path | pull-ups; logic analyzer for SPI |
| `usb_hid.py` | `usb_ls.s` | USB low-speed HID device | see the file header |
| `can.py` | `can.s` (or `can2b.s`) | one frame sent and one received at 250 kbit/s, PIO partner | pull-up (internal one works) |
| `eth_arp.py` | `eth_tx.s`, RX block | ARP request sent and a frame read back | none with `LOOP = 1`; Ethernet Pmod with `LOOP = 0` |

`can.py` and `eth_arp.py` run unchanged against the simulator in `sw/tests/test_host_examples.py`; neither has run on
a board. The same protocols on the RTL: `test/test_can.py`, `test/test_eth_rx.py` (loopback).
