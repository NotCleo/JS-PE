---
name: FPGA board result
about: What you saw when you ran Cleo on an Arty A7-100T or Arty S7-25
title: "FPGA result: <board>"
---

Manual: [Arty A7-100T](https://github.com/NotCleo/JS-PE/blob/main/docs/FPGA_MANUAL_ARTY_A7.md) / [Arty S7-25](https://github.com/NotCleo/JS-PE/blob/main/docs/FPGA_MANUAL_ARTY_S7.md). A few rows are enough; leave the others empty. Failures are as useful as passes.

- Board (Arty A7-100T or Arty S7-25), revision and serial number on the sticker:
- Date:
- PC system (Linux, Windows, macOS; version):
- Loader (openFPGALoader or Vivado Lab; version), loaded over USB or from flash:
- SHA-256 of the file you loaded (first 8 characters):
- Logic analyzer, if used:

| # | Test | Expected | Needs analyzer | Seen | OK? |
|---|---|---|---|---|---|
| 1 | After loading the `.bit` | DONE, clock-stable and ready lights on, heartbeat blinks, run light off | no | | |
| 2 | Check: which way is a switch "on" | lever toward the middle of the board | no | | |
| 3 | Check: name of the serial port; how many ports appear | second channel (`-if01-port0`, `...B`, higher COM number) | no | | |
| 4 | Image 0, BTN0 with the terminal open | `Cleo FPGA echo` | no | | |
| 5 | Image 0, type 20 characters | each comes back once | no | | |
| 6 | RESET and type; then BTN0 | nothing; then the greeting again | no | | |
| 7 | Image 3, LD0 | green, brightness moves, about 2.3 s per cycle | no | | |
| 8 | PC mode, `sync` | `link ok, chip ID 0x4a10` | no | | |
| 9 | PC mode, load `uart_tx.s` | `loaded, read back and started` | no | | |
| 10 | PC mode, load `pwm.s` | LD0 steady green | no | | |
| 11 | Image 0 left running for 1 hour | still echoes | no | | |
| 12 | Flash: marking on the chip; position of JP1 that starts from flash | cap on both pins; as row 1 after power-up | no | | |
| 13 | Check: which end of a Pmod socket has GND and 3.3 V | left, looking into the holes | no | | |
| 14 | Image 0, one bit | 8.68 µs | yes | | |
| 15 | Image 1, MOSI | `43 6C 65 6F` | yes | | |
| 16 | Image 1, MISO with the wire | `43 6C 65 6F` | yes | | |
| 17 | Image 1, SCK period | 1.00 µs | yes | | |
| 18 | Image 2 without wires | 42 NACK, 48 NACK, 69 NACK | yes | | |
| 19 | Image 2 with wires | 42 ACK, 48 ACK, 69 ACK | yes | | |
| 20 | Image 2, SCL period | about 10.2 µs | yes | | |
| 21 | Image 3, period and duty cycle | 1.000 ms, 0.4 % to 40 % | yes | | |
| 22 | PC mode, `uart_tx.s` | `Hello` on D5 | yes | | |

Please attach: a photo of the board, the PulseView sessions (`.sr`, zipped) and the text of any error message.
