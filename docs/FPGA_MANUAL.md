# FPGA manual: run Cleo on an Arty A7-100T

For someone who has never used an FPGA. You load one file into the board, press a button and watch the pins with a cheap logic analyzer. No Vivado project, no programming.

**Status: built and simulated, not yet run on a board.** Every "expected" value below comes from simulation. Please fill in the results table (section 9) with what you really see.

The FPGA runs the same Verilog as the chip (`src/`, unchanged) at 50 MHz. A small wrapper adds the clock, the program loader and the probe pins ([design](../fpga/README.md)).

## 1. What you need

| Item | Note |
|---|---|
| Digilent Arty A7-100T | the **100T**; the file does not load on the 35T |
| Micro-USB cable | a data cable, not a charge-only one; it powers the board too |
| USB logic analyzer, 8 channels, 24 MHz, 3.3 V inputs | the small "Saleae-like" FX2 type is enough |
| 10 jumper wires, male to female | male end into the board's Pmod sockets |
| 2 jumper wires, male to male | for the SPI and I2C loop-backs |
| 2 resistors, 4.7 kΩ | optional, I2C pull-ups |
| A PC with [PulseView](https://sigrok.org/wiki/PulseView) and a serial terminal | Linux, Windows or macOS |

Files: [fpga/handover](../fpga/handover/README.md) holds the two FPGA files and the full pin map.

**Safety:** all pins are 3.3 V. Never connect 5 V to a Pmod pin. Never join two `VCC` pins of different boards.

## 2. Get to know the board

| Name on the board | What it does here |
|---|---|
| SW0, SW1 | choose the demo image (table in section 4) |
| SW2 | clock: down = 50 MHz, up = 40 MHz (only for Ethernet in PC mode) |
| SW3 | down = demo images, up = PC mode |
| BTN0 | reset the chip and start the chosen image |
| RESET (red) | reset everything |
| PROG | the FPGA forgets the design and reads it again from flash |
| LD4 | blinks about once per second: the clock runs |
| LD5 | on: the clock is stable |
| LD6 | on: at least one engine of the chip was started |
| LD7 | on: the chip is ready for data (H_RDY) |
| LD0 (RGB, green) | follows the PWM output in image 3 |
| DONE | on: the FPGA is loaded |

"Up" means toward the LEDs. LD4 to LD7 are the four plain green LEDs.

## 3. Load the FPGA file

Connect the micro-USB cable. Set all four switches down.

| Way | Steps |
|---|---|
| openFPGALoader (Linux, macOS, Windows) | `openFPGALoader -b arty_a7_100t cleo_arty_a7_100.bit` loads it until power-off. Add `-f` to write it to flash, so it is there after every power-up |
| Vivado Lab Edition (free download) | Open Hardware Manager, "Open target", "Auto Connect", right-click `xc7a100t_0`, "Program Device", choose the `.bit` file, "Program" |
| Vivado Lab, into flash | Right-click `xc7a100t_0`, "Add Configuration Memory Device", pick the flash chip named in your board's reference manual, then choose the `.bin` file |

To start from flash the JP1 (MODE) jumper must be fitted.

**Check:** DONE on, LD5 on, LD7 on, LD4 blinking, LD6 off. If so, go on.

## 4. Connect the logic analyzer (once)

Use Pmod **JD** for all four images.

| Analyzer | JD pin | Image 0 | Image 1 | Image 2 | Image 3 |
|---|---|---|---|---|---|
| GND | 5 | GND | GND | GND | GND |
| CH1 / D0 | 1 | H_RX, bytes into the chip | same | same | same |
| CH2 / D1 | 2 | H_TX, bytes from the chip | same | same | same |
| CH3 / D2 | 3 | H_RDY, low = ready | same | same | same |
| CH4 / D3 | 4 | engines started | same | same | same |
| CH5 / D4 | 7 | RXD | CS | SDA | PWM |
| CH6 / D5 | 8 | TXD | MOSI | SCL | |
| CH7 / D6 | 9 | | MISO | target SDA | |
| CH8 / D7 | 10 | | SCK | target SCL | |

Pin 1 of a Pmod socket has a square pad under the board. Pins 1 to 6 are the upper row, 7 to 12 the lower row; 5 and 11 are GND, 6 and 12 are 3.3 V. Check with a multimeter before you connect: pin 6 to pin 5 reads 3.3 V.

D0 to D3 show the loading of the program after BTN0. D2 goes high for a moment whenever the chip still works on earlier data; that is normal.

In PulseView: choose the device (`fx2lafw` for FX2 analyzers), **24 MHz**, 5 M samples, then "Run". Add a decoder with the yellow-green button "Add protocol decoder".

## 5. The four images

Set SW1 and SW0, then press BTN0. LD6 turns on after about 50 ms.

### Image 0: UART echo (SW1 down, SW0 down)

The chip sends a greeting, then repeats everything you type. In this mode the board's USB port is a serial port wired to the chip's UART pins, so no adapter is needed.

1. Open a serial terminal on the board's **second** port (Linux `/dev/ttyUSB1`, Windows the higher COM number): 115200 baud, 8 data bits, no parity, 1 stop bit, no flow control, local echo **off**.
2. Press BTN0: the terminal shows `Cleo FPGA echo`.
3. Type: each character comes back.

| PulseView decoder | Settings | Expected |
|---|---|---|
| UART | RX = D4, TX = D5, 115200, 8N1, format ascii | TXD: `Cleo FPGA echo`, then your characters on both lines |
| Bit time (cursors) | | 8.68 µs |

![](../fpga/handover/expected/rom0_uart_echo.svg)

### Image 1: SPI controller (SW1 down, SW0 up)

The chip sends the four bytes `Cleo` about every 10 ms. To see it read data too, join **JC pin 2 to JC pin 3** (MOSI to MISO).

| PulseView decoder | Settings | Expected |
|---|---|---|
| SPI | CLK = D7, MOSI = D5, MISO = D6, CS# = D4, mode 0, MSB first | MOSI `43 6C 65 6F` ("Cleo"); MISO the same with the jumper, `FF` without |
| SCK period (cursors) | | 1.00 µs |

![](../fpga/handover/expected/rom1_spi.svg)

### Image 2: I2C controller and target (SW1 up, SW0 down)

Engine 0 is the controller on JC pins 8 (SDA) and 9 (SCL). Engine 1 is a target with address 0x42 on JC pins 2 (SDA) and 3 (SCL). About every 20 ms the controller writes `Hi`.

1. Without wires: nobody answers, so every byte ends with NACK.
2. Join **JC 8 to JC 2** and **JC 9 to JC 3**: the target answers, every byte ends with ACK.
3. The FPGA's own weak pull-ups are enough for these short wires. If edges look slow, add 4.7 kΩ from each line to JC pin 6 (3.3 V).

| PulseView decoder | Settings | Expected |
|---|---|---|
| I2C | SCL = D5, SDA = D4 | Start, Address write 42, data 48, data 69, Stop; NACK without wires, ACK with wires |
| SCL period (cursors) | | about 10.2 µs |

![](../fpga/handover/expected/rom2_i2c.svg)

### Image 3: PWM (SW1 up, SW0 up)

The green light of LD0 grows brighter and dimmer in a cycle of about 2.3 s.

| PulseView decoder | Settings | Expected |
|---|---|---|
| PWM | DATA = D4, active high | period 1.000 ms; duty cycle moves between 0.4 % and 40 % |

![](../fpga/handover/expected/rom3_pwm.svg)

The pictures are drawn from the simulation of this FPGA design, and the decoder results were checked with sigrok's own decoders (the ones PulseView uses).

## 6. PC mode: load any program

SW3 up. The USB serial port now is the chip's host link at 3.125 Mbaud (2.5 Mbaud with SW2 up). The tool uses the same loader code as the RP2350 host.

```
git clone https://github.com/NotCleo/JS-PE && cd JS-PE
pip install pyserial
python fpga/tools/cleo_pc.py --port /dev/ttyUSB1 sync
```

| Command (after `python fpga/tools/cleo_pc.py --port <port>`) | Does | Expected |
|---|---|---|
| `sync` | checks the link | `link ok, chip ID 0x4a10` |
| `load docs/spec/programs/uart_tx.s -D BAUD=115200 --send 0:48656c6c6f` | assembles, loads, reads back, starts, sends "Hello" | `loaded, read back and started`; with SW1, SW0 down D5 shows `Hello` at 115200 |
| `send 0 48656c6c6f` | sends more bytes to engine 0 | `Hello` again |
| `listen 2` | prints what the chip sends for 2 s | |
| `load docs/spec/programs/pwm.s -D PERIOD=50000 --send 0:204e` | PWM at 40 % | LD0 green; D4 shows the PWM with SW1, SW0 up |
| `--clk 40 load docs/spec/programs/eth_tx.s -D CLK_HZ=40000000` (SW2 up) | Ethernet transmitter, link pulses only | a 100 ns low pulse on JC pin 2 every 16 ms; with SW1 down and SW0 up it is on D5 (the lines idle high here because of the FPGA's pull-ups) |

In PC mode SW1 and SW0 only choose what JD shows. BTN0 resets the chip. Close the serial terminal first: only one program can use the port. All programs are listed in [PROGRAMS.md](PROGRAMS.md); their pins are in each file's header, and `uio[k]`, `uo_out[k]`, `ui_in[k]` are on JC, JB and JA ([pin map](../fpga/handover/README.md)).

## 7. What this does and does not show

| Shows | Does not show |
|---|---|
| The chip's RTL working in real hardware with real cables | The chip's own speed, power or pads: the FPGA is a different technology |
| Programs loading over the real host protocol | The SRAM macro: the FPGA uses its own memory with the same timing |
| Signals that standard decoders accept | Ethernet or USB on a cable: they need the analog parts |

## 8. If something is wrong

| You see | Try |
|---|---|
| The PC does not find the board | another USB cable (data, not charge-only); Linux: install the udev rules of openFPGALoader; Windows: install the Digilent or Vivado Lab cable drivers |
| DONE stays off | load the `.bit` again; check that the board is the 100T |
| LD5 off | press RESET once; if it stays off, load the file again |
| LD4 does not blink | as LD5; the red RESET button must not be stuck |
| LD6 stays off after BTN0 | SW3 must be down; hold BTN0 a little longer (at least 50 ms) |
| LD7 stays off | a program has more data than it can take: press BTN0 |
| No text in the terminal | the other serial port; 115200 baud; SW3, SW1, SW0 down; then BTN0 |
| Every character twice | turn local echo off in the terminal |
| PulseView shows flat lines | GND wire on JD pin 5; the channels start at JD pin 1; sample rate 24 MHz |
| The UART decoder shows errors | right channel, 115200, not inverted |
| I2C: always NACK | both wires: JC 8 to 2 and JC 9 to 3 (bottom row to top row) |
| I2C: lines stay low | a wire is in a GND pin (5 or 11) |
| PC mode: `no reply` | SW3 up, SW2 matches `--clk`, terminal closed, BTN0, then `sync` again |
| PC mode: `cannot open` | the port name; Linux: add yourself to the group `dialout` and log in again |

## 9. Results (please fill in)

Board serial number: ________  Date: ________  Analyzer: ________  File used (.bit / flash): ________

| # | Test | Expected | Seen | OK? |
|---|---|---|---|---|
| 1 | After loading | DONE, LD5, LD7 on; LD4 blinks; LD6 off | | |
| 2 | Image 0, terminal | `Cleo FPGA echo` | | |
| 3 | Image 0, type 20 characters | all come back | | |
| 4 | Image 0, bit time | 8.68 µs | | |
| 5 | Image 1, MOSI | `43 6C 65 6F` | | |
| 6 | Image 1, MISO with jumper | `43 6C 65 6F` | | |
| 7 | Image 1, SCK period | 1.00 µs | | |
| 8 | Image 2 without wires | 42 NACK, 48 NACK, 69 NACK | | |
| 9 | Image 2 with wires | 42 ACK, 48 ACK, 69 ACK | | |
| 10 | Image 2, SCL period | about 10.2 µs | | |
| 11 | Image 3, LD0 | brightness moves, about 2.3 s per cycle | | |
| 12 | Image 3, period / duty | 1.000 ms, 0.4 % to 40 % | | |
| 13 | PC mode `sync` | `link ok, chip ID 0x4a10` | | |
| 14 | PC mode, `uart_tx.s` | `Hello` on D5 | | |
| 15 | Image 0 left running for 1 hour | still echoes | | |

Please save the PulseView session (`.sr`) of each image and a photo of the setup.
