# Host examples

[Root README](../../README.md) · [Start-here guide](../../template/README.md#9-the-board) · [architecture 10](../../docs/02_architecture.md#10-host-link-chip-side) · [wiring](../../docs/18_wiring.md)

- MicroPython for the RP2350 on the Tiny Tapeout demo board. Each file's header gives the assembler command, the wiring and what it prints.
- Copy the `.bin`, `host/jspe.py` (and `host/eth.py` for Ethernet) to the board, then `mpremote run host/examples/<file>`.

| File | Programs | What it does | Outside hardware |
|---|---|---|---|
| [uart.py](uart.py) | `uart_tx.s`, `uart_rx.s` | bytes both ways with a PIO UART partner | none |
| [spi.py](spi.py) | `spi_ctrl.s`, `spi_tgt.s` | the chip's controller reads the chip's own target | none |
| [i2c.py](i2c.py) | `i2c_tgt.s` | the RP2350 scans, writes and reads the target | pull-ups (internal ones work at 100 kHz) |
| [ws2812.py](ws2812.py) | `ws2812.s` | drives an LED strip | LED strip, level shifter |
| [manchester.py](manchester.py) | `manchester.s` | Manchester TX to RX | one jumper |
| [bridge.py](bridge.py) | `bridge_i2c_uart.s` or `bridge_uart_spi.s` | on-chip bridge, no host in the data path | pull-ups; logic analyzer for SPI |
| [usb_hid.py](usb_hid.py) | `usb_ls.s` | USB low-speed HID device | see the file header |
| [can.py](can.py) | `can.s` (or `can2b.s`) | one frame sent and one received at 250 kbit/s, PIO partner | pull-up (internal one works) |
| [eth_arp.py](eth_arp.py) | `eth_tx.s`, RX block | ARP request sent and a frame read back | none with `LOOP = 1`; Ethernet Pmod with `LOOP = 0` |
| [joybus.py](joybus.py) | `joybus_dev.s` | the chip is a game controller, the host sends the buttons ([how it was made](../../docs/05_demo_new_protocol.md)) | console or a stand-in, pull-up |
| [tt_demoboard/cleo_uart_echo.py](tt_demoboard/cleo_uart_echo.py) | `uart_tx.s`, `uart_rx.s` | UART echo with the RP2350's UART0 ([guide](../../template/README.md#9-the-board)) | none |

## Start-up order

Every script starts the board in the same order, before it opens the link:

1. `tt.mode = RPMode.ASIC_MANUAL_INPUTS`: the firmware's default mode drives all eight `ui_in` pins, which would fight a Pmod or a jumper.
2. `tt.shuttle.tt_um_notcleo_jspe.enable()`, then `tt.reset_project(True)`.
3. `tt.uio_oe_pico.value = 0`: the RP2350 drives no `uio` pin.
4. `tt.clock_project_PWM(CLK)`. The reset is released after the link is open.

## Clock and PIO pins

The RP2350's UART clock stays at 48 MHz unless a script moves it, so every script calls `f = machine.freq()` and
`machine.freq(f, f)` after `clock_project_PWM()`: the link (clk / 16) is then exact at any `CLK`.

| Script | clk | Link UART |
|---|---|---|
| all others in this folder | 48 MHz | exact, also if you change `CLK` and assemble for the same clock |
| [eth_arp.py](eth_arp.py) | 40 MHz | 0.26 % off without the call; stops if `f` is not an even multiple of clk |
| [tt_demoboard/cleo_uart_echo.py](tt_demoboard/cleo_uart_echo.py) | 50 MHz | 4 % off without the call |

The Ethernet receiver samples on both clock edges, so its clock needs a duty cycle of 50 %.

`uart.py`, `bridge.py` and `manchester.py` use a PIO state machine on a `uo_out` pin (GPIO33-40), so they call
`rp2.PIO(0).gpio_base(Pin(16))` first.

## Tests

- `sw/tests/test_host_examples.py` runs `uart.py`, `manchester.py` (two of its three lengths), `bridge.py` (both bridges), `can.py` and `eth_arp.py` against the simulator, and checks the start-up order and the two clock and PIO rules in every script.
- `sw/tests/test_trial_joybus.py` runs `joybus.py` with a console model on the pins.
- `sw/tests/test_demo_board.py` runs `cleo_uart_echo.py` at 50, 48, 40 and 25 MHz. No script has run on a board.
- The same protocols on the RTL: `test/test_can.py`, `test/test_eth_rx.py` (loopback).
