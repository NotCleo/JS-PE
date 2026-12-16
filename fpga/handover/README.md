# Hand-over: Cleo on the Arty A7-100T

Start with the [manual](../../docs/FPGA_MANUAL.md): equipment list, loading, tests, troubleshooting and the results table. Not yet run on a board.

| File | Use |
|---|---|
| `cleo_arty_a7_100.bit` | load over USB, gone at power-off |
| `cleo_arty_a7_100.bin` | write to the board's flash, loaded at every power-up |
| `expected/` | what the logic analyzer should show, drawn from simulation |

## Build

| Item | Value |
|---|---|
| Chip RTL | `src/` as at tag rtl-freeze (2387fee), unchanged |
| Tool, part | Vivado 2023.2, xc7a100tcsg324-1, `make -C fpga bit` |
| Setup slack | 0.878 ns at 50 MHz, 5.875 ns at 40 MHz (worst hold 0.067 ns) |
| Size | 5 390 LUTs (8.5 %), 2 820 flip-flops, 2 block RAMs |
| Checks | wrapper simulation, 6 tests; the synthesized netlist runs image 0 in Vivado's simulator |
| SHA-256 `.bit` | `980071de3f7dffeec1b0a1daba821ff0200394902e4e23cb21fa5eca1c7b1334` |
| SHA-256 `.bin` | `8d3045e04107d89a33596f8cc9fbc1933a781d1a00c9f67d910584008e29f3ae` |

## Pin map

Pmod pins 1 to 4 are the upper row, 7 to 10 the lower row, 5 and 11 GND, 6 and 12 3.3 V. Everything is 3.3 V; unconnected inputs read 1 (weak pull-ups).

| Pmod pin | JA: chip inputs | JB: chip outputs | JC: two-way pins | JD: analyzer |
|---|---|---|---|---|
| 1 | ui_in[0] | uo_out[0], UART TXD | uio[0], SPI CS | D0: H_RX |
| 2 | ui_in[1] | uo_out[1] | uio[1], SPI MOSI, I2C target SDA | D1: H_TX |
| 3 | ui_in[2] | uo_out[2] | uio[2], SPI MISO, I2C target SCL | D2: H_RDY |
| 4 | not used (ui_in[3] is the host link) | uo_out[3] | uio[3], SPI SCK | D3: engines started |
| 7 | ui_in[4] | uo_out[4], H_TX | uio[4] | D4: by image |
| 8 | ui_in[5] | uo_out[5], H_RDY | uio[5], I2C SDA | D5: by image |
| 9 | ui_in[6] | uo_out[6], PWM | uio[6], I2C SCL | D6: by image |
| 10 | ui_in[7], UART RXD | uo_out[7] | uio[7] | D7: by image |

| Image (SW1, SW0) | JD D4 to D7 | Connect |
|---|---|---|
| 0 UART echo (down, down) | RXD, TXD, 0, 0 | nothing: the USB serial port is wired in. A 3.3 V UART adapter works too: its TX to JA 10, its RX to JB 1, GND to JA 5 |
| 1 SPI (down, up) | CS, MOSI, MISO, SCK | JC 2 to JC 3 for the loop-back, or a 3.3 V SPI device |
| 2 I2C (up, down) | SDA, SCL, target SDA, target SCL | JC 8 to JC 2 and JC 9 to JC 3, or a 3.3 V I2C device on JC 8 and 9 |
| 3 PWM (up, up) | PWM, uo_out[1], [2], [7] | nothing: LD0 shows it |

FPGA package pins: [arty_a7_100.xdc](../constraints/arty_a7_100.xdc).
