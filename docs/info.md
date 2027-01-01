## Introduction

- Cleo stands in for devices that talk UART, SPI, I2C and many other protocols, and it can be reprogrammed for new ones.
- Each protocol is a program. A host loads it over three pins, and a new one replaces it without a new chip.
- Four engines run at the same time, so one chip can hold two or more protocols, or a bridge between them.
- The chip has 8x4 tiles on IHP SG13 CMOS5L and is rated for a 50 MHz clock.
- Every result on this page comes from simulation, proofs and layout tools.

## How it works

- An instruction has the form `guard : operation`. The guard is an event, such as a pin edge, a timer tick or a byte from the host.
- An engine holds one instruction and executes it in the clock in which the event arrives. An output follows an input edge after 3 to 4 clocks plus the pads.
- Each engine has a timer, a shifter, an arithmetic unit and four logical pins, which can be bound to any input.
- All engines read one program memory of 512 x 16 bits, an IHP SRAM macro.
- They share a checksum unit (CRC and LFSR) and eight signal flags. Each engine has a byte queue in both directions.
- Each output pad belongs to one engine pin, and only the host can enable it.
- 10BASE-T reception has its own hardware block. Every other protocol is a program.
- The host link is a UART: H_RX is `ui[3]`, H_TX is `uo[4]`, and H_RDY is `uo[5]` (0 = ready). It uses 8N1 with 16 clocks per bit after reset, and 8 or 4 on request.
- Programs are written in assembly and assembled on a PC. The assembler also checks the deadlines written in the program.
- The chip loses its program when another project is selected. The host then loads it again.

Results:

| Check | Result |
|---|---|
| Setup slack at 50 MHz | 2.06 ns slow, 6.19 ns typical, 6.05 ns fast corner |
| Hold slack | 0.10 ns at worst, fast corner |
| Area | 41.1 % of the core, with the SRAM |
| DRC, LVS, antenna, precheck | pass |
| Power at 50 MHz, typical corner | 10.78 mW idle, 11.32 mW with UART and SPI |

- The system tests pass on the netlist of the finished layout, 217 of 217 ([full run](https://github.com/NotCleo/JS-PE/actions/runs/53146843151) on the netlist of the [gds run](https://github.com/NotCleo/JS-PE/actions/runs/52278803811)).
- In simulation at RTL, 217 system and 65 block tests pass ([test run](https://github.com/NotCleo/JS-PE/actions/runs/53067000979)).
- The check of the software ends with 4 337 assembler and simulator tests and 232 formal properties ([verify runs](https://github.com/NotCleo/JS-PE/actions/workflows/verify.yaml?query=branch%3Amain+event%3Apush)).
- The netlist is proven equal to the RTL ([neteq run](https://github.com/NotCleo/JS-PE/actions/runs/52238815277)), and 10 of 10 tests pass with slow-corner delays ([sdf run](https://github.com/NotCleo/JS-PE/actions/runs/52238810741)).

Everything else is in the [repository](https://github.com/NotCleo/JS-PE/).

## How to test

1. Clock the design from the RP2350 and pulse `rst_n`. Every step up to a UART echo is in the [start-here guide, section 9](https://github.com/NotCleo/JS-PE/blob/main/template/README.md#9-the-board).
2. With `host/jspe.py`: `sync()` checks the ID (0x4A10). `load("x.bin")` writes and reads back the image, configures the pads with enable = 0, runs the initialisation instructions, enables the pads and starts the engines.
3. Run a demo from `host/examples/`: `uart.py`, `spi.py`, `i2c.py`, `ws2812.py` or `manchester.py`. The RP2350 is the partner on the pins, so you need no other device.

- Most demos use 48 MHz, `tt.clock_project_PWM(48_000_000)`. The host UART then has exactly 16 clocks per bit at 3 Mbaud.
- At another clock, also call `machine.freq(f, f)` with `f = machine.freq()`. The loader refuses a program built for a different clock.
- Ethernet needs 40 MHz: `tt.clock_project_PWM(40_000_000)`, and `eth_tx.s` assembled with `-D CLK_HZ=40000000`.
- `host/examples/eth_arp.py` sends an ARP request and reads a frame back. With `LOOP = 1` it needs no extra hardware.
- The demos were checked in simulation, not on a board.

## External hardware

All pins use 3.3 V. The chip has no pull-ups.

| Protocol | Parts |
|---|---|
| UART, SPI with one chip select, Manchester | none |
| I2C | 2 pull-ups to 3.3 V on `uio[5]` and `uio[6]`: 4.7 kΩ, 2.2 kΩ for long wires, or 1 kΩ for 1 MHz |
| WS2812 strip at 5 V | 74AHCT1G125 buffer, 330 Ω in series, 5 V supply with ≥ 470 µF |
| CAN on the bench, no transceiver | 1 pull-up of 2.2 kΩ to 3.3 V on `uio[4]` |
| USB low speed, device | per line 47 Ω in series and 270 pF to GND, and 1.5 kΩ from `uio[6]` to D− |
| 10BASE-T | [Ethernet Pmod](https://github.com/NotCleo/JS-PE/blob/main/docs/07_wiring.md#8-ethernet-pmod-parts-and-calculations), designed but not built |
| every other protocol | [parts table](https://github.com/NotCleo/JS-PE/blob/main/docs/07_wiring.md#5-external-parts-per-protocol) |

The pull-ups inside the RP2350 are enough only to try I2C at 100 kHz. Their rise time is outside the I2C specification.

## IO

The names are those of `info.yaml`. "GPI", "GPO" and "IO" are pins that any program can use.

| # | Input `ui` | Output `uo` | Bidirectional `uio` |
|---|---|---|---|
| 0 | GPI0 | GPO0 / UART TXD | IO0 / SPI CS / ETH TXP |
| 1 | GPI1 | GPO1 / UART RTS | IO1 / SPI MOSI / ETH TXN |
| 2 | GPI2 / UART CTS | GPO2 / WS2812 | IO2 / SPI MISO / ETH RXD |
| 3 | H_RX (host link) | GPO3 / Manchester TX | IO3 / SPI SCK |
| 4 | GPI4 / Manchester RX | H_TX (host link) | IO4 |
| 5 | GPI5 | H_RDY (host link, active low) | IO5 / I2C SDA |
| 6 | GPI6 | GPO6 | IO6 / I2C SCL |
| 7 | GPI7 / UART RXD | GPO7 | IO7 |

- The three host-link pins are fixed. Every other pin is assigned when a program is loaded, and the names show the default.
- The default pins of every protocol: [IO table](https://github.com/NotCleo/JS-PE/blob/main/docs/07_wiring.md#6-io-usage-per-protocol).
