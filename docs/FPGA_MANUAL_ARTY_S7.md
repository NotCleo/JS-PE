# FPGA manual: Cleo on the Digilent Arty S7-25

For someone who has never used an FPGA. The first test needs only the board, its USB cable and a PC: load one file, press a button, type in a terminal and see your text come back. The later tests add a cheap logic analyzer.

**Status: the board files are ready, but the FPGA file is not built yet and nothing has run on a board.** Every "expected" value below comes from simulation. Please fill in the results table (section 9) with what you really see.

An FPGA is a chip whose wiring is loaded from a file. Here the file contains the same design as the Cleo chip, running at 50 MHz, plus a small wrapper for the clock, the buttons and the test pins ([design](../fpga/README.md)). You have the other board? Use the [Arty A7-100T](FPGA_MANUAL_ARTY_A7.md) manual.

## What you need

| Item | Needed for | Note |
|---|---|---|
| Digilent Arty S7-25 | everything | not the Arty S7-50 (larger chip, same board): the file does not load on it |
| Micro-USB **data** cable | everything | also powers the board; many phone cables only charge and do not work |
| PC with Linux, Windows or macOS | everything | |
| USB logic analyzer, 8 channels, 24 MHz, 3.3 V inputs | sections 3 and 4 | records pins as pictures; the small "FX2" type is enough |
| 9 jumper wires, male to female | sections 3 and 4 | male end into the board |
| 2 jumper wires, male to male | section 4, images 1 and 2 | |

In the box: the board only, usually in an antistatic bag. Digilent sells the USB cable separately. No power supply is needed.

**Safety.** All pins are 3.3 V: never connect 5 V to one. Touch a metal object before you touch the board. Connect and remove wires with the USB cable unplugged. Sockets JA and JB have no protection resistors, so a wrong wire there can damage the FPGA; JC and JD have 200 ohm resistors. Do not plug an Arduino shield in: JC and JD share their pins with it.

## Your board

Put it in front of you with the black Pmod sockets at the top edge and the switches at the bottom:

```
        JA         JB         JC         JD          (Pmod sockets, open to the top edge)
 +----######-----######-----######-----######----------+
 | PROG                                          RESET |   PROG, RESET: red buttons
 | DONE                                       JP1 QSPI |   JP1, JP2: jumper positions
USB                                                    |
 | J10                                      JP2 CK_RST |
 |                               FPGA                  |
 | 5V SELECT (some revisions)                          |
power jack (not used)                                  |
 | POWER (LD9)                                         |
 |  LD5 LD4 LD3 LD2                                    |
 |      LD1 LD0       SW3 SW2 SW1 SW0   BTN3 2  1 BTN0 |
 +-----------------------------------------------------+
```

| Part | What it does here |
|---|---|
| SW1, SW0 | choose the demo image (0 to 3) |
| SW2 | clock: down = 50 MHz (always, except for Ethernet in PC mode), up = 40 MHz |
| SW3 | down = demo images, up = PC mode |
| BTN0 | resets the chip and starts the chosen image |
| BTN1 to BTN3 | not used |
| RESET | resets everything; nothing runs until you press BTN0 again |
| PROG | the FPGA forgets the design; it reads it again if it is in the flash |
| DONE light | on: the FPGA holds a design |
| LD2 | blinks about once per second: the clock runs |
| LD3 | on: the clock is stable |
| LD4 | on: a program was started |
| LD5 | on: the chip is ready for data |
| LD0, green | brightness follows image 3 (PWM) |
| JP1 | fitted: at power-up the FPGA loads itself from the flash |
| JP2 (CK_RST) | must be **open**, see step 1 of the quick test |

A switch is **up** when its lever points to the middle of the board, **down** when it points to the edge next to you.

## Install one loader program

You need only one of the two. Windows: take Vivado Lab. Linux and macOS: openFPGALoader is smaller and quicker.

| Program | Install |
|---|---|
| openFPGALoader, Ubuntu / Debian | `sudo apt install openfpgaloader` |
| openFPGALoader, macOS | `brew install openfpgaloader` (needs [Homebrew](https://brew.sh)) |
| Vivado Lab Edition, Windows / Linux | [AMD download page](https://www.xilinx.com/support/download.html), "Lab Edition"; free, needs an AMD account. Keep "Install cable drivers" ticked. Linux: afterwards run `sudo ./install_drivers` in the folder `data/xicom/cable_drivers/lin64/install_script/install_drivers` of the installation |

Linux, once: `sudo usermod -aG dialout,plugdev $USER`, then log out and in again. If openFPGALoader still cannot open the board, put `sudo` in front of it.

## Load the FPGA file

1. Download the file: [cleo_arty_s7_25.bit](https://github.com/NotCleo/JS-PE/raw/main/fpga/handover/arty_s7_25/cleo_arty_s7_25.bit).
2. Set all four switches **down**. Connect the USB cable to J10 and to the PC. The POWER light (LD9) turns on. Some board revisions have a jumper `5V SELECT` (JP13) next to the power jack: it must be on the `USB` side.
3. Load it. This takes a few seconds and lasts until the power goes off:

| Program | Steps |
|---|---|
| openFPGALoader | in a terminal, in the folder with the file: `openFPGALoader -b arty_s7_25 cleo_arty_s7_25.bit` |
| Vivado Lab | Open Hardware Manager > Open target > Auto Connect. Right-click `xc7s25_0` > Program Device > choose the `.bit` file (leave "Debug probes file" empty) > Program |

**Check:** DONE on, LD3 on, LD5 on, LD2 blinking, LD4 off. If not, see section 7.

### Optional: keep it after power-off (flash)

Skip this for the first test. It replaces the demo that Digilent stored in the flash.

| Program | Steps |
|---|---|
| openFPGALoader | `openFPGALoader -b arty_s7_25 -f cleo_arty_s7_25.bit` |
| Vivado Lab | Download [cleo_arty_s7_25.bin](https://github.com/NotCleo/JS-PE/raw/main/fpga/handover/arty_s7_25/cleo_arty_s7_25.bin). Right-click `xc7s25_0` > Add Configuration Memory Device > `s25fl128sxxxxxx0-spi-x1_x2_x4` (read the name printed on the flash chip if this one fails) > OK > choose the `.bin` file > OK |

Then fit jumper JP1 and unplug and replug the USB cable: DONE turns on by itself within a few seconds.

## 1. Quick test, no wires

The chip sends a greeting over the USB cable, then repeats everything you type. Serial settings: **115200 baud, 8N1** (8 data bits, no parity, 1 stop bit), no flow control, local echo off.

1. If a jumper sits on both pins of **JP2** (`CK_RST`), pull it off and keep it, for example on one pin only. With it fitted, a program that opens the serial port can reset the board.
2. All four switches down: SW1 and SW0 down choose image 0, SW3 down chooses the demo images.
3. Find the board's serial port. The board may show two; the **second** one is right.

| System | Port | Terminal program |
|---|---|---|
| Windows | Device Manager > Ports (COM & LPT): the higher `COM` number | [PuTTY](https://www.putty.org): Connection type Serial, the COM number, speed 115200. Connection > Serial: flow control None. Terminal: "Local echo" Force off, "Local line editing" Force off. Open |
| Linux | `ls /dev/ttyUSB*`: usually `/dev/ttyUSB1` | `sudo apt install picocom`, then `picocom -b 115200 /dev/ttyUSB1` (leave: Ctrl-A, then Ctrl-X) |
| macOS | `ls /dev/cu.usbserial*`: the last one | `screen <port> 115200` (leave: Ctrl-A, then K, then Y) |

4. The terminal is open and empty. Press **BTN0**. LD4 turns on and the terminal shows:

```
Cleo FPGA echo
```

5. Type `hello`. Each letter appears once: the PC sent it to the chip and the chip sent it back. Enter moves the cursor to the start of the line, so new text covers the old; that is normal.
6. Proof that it is the chip: press RESET and type. Nothing appears. Press BTN0: the greeting and the echo are back.

| You see | Result |
|---|---|
| the greeting and each letter once | **pass**: the design, its program loader and the UART program work on your board |
| each letter twice | the echo works; turn local echo off in the terminal |
| nothing, or strange characters | section 7 |

Please fill in rows 1 to 4 of the results table. You can stop here: this alone is a useful result.

## 2. The four images

Set SW1 and SW0, then press BTN0. Changing the switches alone does nothing. LD4 turns on after about 50 ms.

| SW1 | SW0 | Image | What you see without wires |
|---|---|---|---|
| down | down | 0: UART echo | section 1 |
| down | up | 1: SPI controller | nothing; needs the logic analyzer |
| up | down | 2: I2C controller and target | nothing; needs the logic analyzer |
| up | up | 3: PWM | LD0 glows green, brighter and dimmer, about 2.3 s per cycle |

Image 3 is the second test that needs no equipment.

## 3. Connect the logic analyzer (once)

Unplug the USB cable. The analyzer stays on socket **JD** for all images. Each Pmod socket has two rows of six holes. Look straight into the holes from the top edge of the board, with the board lying flat:

```
 pin      6      5     4    3    2    1
      +------+------+----+----+----+----+
upper | 3.3V | GND  | 4  | 3  | 2  | 1  |
lower | 3.3V | GND  | 10 | 9  | 8  | 7  |
      +------+------+----+----+----+----+
 pin     12     11    10   9    8    7
 ================ board ================
```

Wires for socket JD, seen the same way (`--` = leave empty):

```
      +------+------+----+----+----+----+
upper |  --  | GND  | D3 | D2 | D1 | D0 |
lower |  --  |  --  | D7 | D6 | D5 | D4 |
      +------+------+----+----+----+----+
```

From above, the words `GND` and `VCC` are printed on the board behind pins 5 and 6 of each socket. Use them to check that you count from the right side.

| Analyzer | JD pin | Image 0 | Image 1 | Image 2 | Image 3 |
|---|---|---|---|---|---|
| GND | 5 | GND | GND | GND | GND |
| D0 (often CH1) | 1 | H_RX, bytes into the chip | same | same | same |
| D1 (CH2) | 2 | H_TX, bytes from the chip | same | same | same |
| D2 (CH3) | 3 | H_RDY, low = ready | same | same | same |
| D3 (CH4) | 4 | a program was started | same | same | same |
| D4 (CH5) | 7 | RXD | CS | SDA | PWM |
| D5 (CH6) | 8 | TXD | MOSI | SCL | not used |
| D6 (CH7) | 9 | not used | MISO | target SDA | not used |
| D7 (CH8) | 10 | not used | SCK | target SCL | not used |

Install [PulseView](https://sigrok.org/wiki/PulseView), connect both USB cables, load the FPGA file again if it is not in the flash, then:

1. Choose the analyzer in the device list (`fx2lafw` for the FX2 type). Windows: it first needs the WinUSB driver, set with the Zadig tool that comes with PulseView; change only the analyzer's driver, not the board's.
2. Set 50 M samples and 24 MHz: one recording lasts about 2 s. Press BTN0, then click Run.
3. Click "Add protocol decoder", double-click the decoder's name, click its label in the picture and enter the settings given below.

To see the program being loaded (D0 to D3), click Run first and press BTN0 right after. D2 goes high for a moment when the chip is still busy; that is normal.

## 4. What each image should show

### Image 0: UART echo (SW1 down, SW0 down)

Type in the terminal while PulseView records.

| Decoder | Settings | Expected |
|---|---|---|
| UART | RX = D4, TX = D5, 115200, 8 bits, no parity, format ascii | your characters on RXD, and the same ones on TXD |
| none, measure one bit with the cursors | | 8.68 µs |

![](../fpga/handover/expected/rom0_uart_echo.svg)

### Image 1: SPI controller (SW1 down, SW0 up)

The chip sends the four bytes `Cleo` about every 10 ms. To see it receive too, join **JC pin 2 to JC pin 3** (USB cable unplugged while you do it):

```
JC    +------+------+----+----+----+----+
upper |  --  |  --  | -- | A  | A  | -- |      A to A: one wire
lower |  --  |  --  | -- | -- | -- | -- |
      +------+------+----+----+----+----+
```

| Decoder | Settings | Expected |
|---|---|---|
| SPI | CLK = D7, MISO = D6, MOSI = D5, CS# = D4, mode 0 (CPOL 0, CPHA 0), MSB first | MOSI `43 6C 65 6F`, which is "Cleo"; MISO the same with the wire, `FF` without |
| none, one SCK period | | 1.00 µs |

![](../fpga/handover/expected/rom1_spi.svg)

### Image 2: I2C controller and target (SW1 up, SW0 down)

Two programs in one chip: a controller and a target with address 0x42. About every 20 ms the controller writes the two letters `Hi` to the target.

1. Without wires nobody answers: each byte ends with NACK (no answer).
2. With two wires, **JC 8 to JC 2** and **JC 9 to JC 3**, the target answers: each byte ends with ACK.

```
JC    +------+------+----+----+----+----+
upper |  --  |  --  | -- | B  | A  | -- |      A to A: SDA
lower |  --  |  --  | -- | B  | A  | -- |      B to B: SCL
      +------+------+----+----+----+----+
```

| Decoder | Settings | Expected |
|---|---|---|
| I2C | SCL = D5, SDA = D4 | Start, Address write 42, data 48, data 69, Stop; NACK without wires, ACK with wires |
| none, one SCL period | | about 10.2 µs |

No resistors are needed: the FPGA's own pull-ups are enough for these short wires. If the edges look slow, add 4.7 kohm from each line to JC pin 6 (3.3 V).

![](../fpga/handover/expected/rom2_i2c.svg)

### Image 3: PWM (SW1 up, SW0 up)

| Decoder | Settings | Expected |
|---|---|---|
| PWM | DATA = D4, active high | period 1.000 ms; duty cycle moves between 0.4 % and 40 % |

![](../fpga/handover/expected/rom3_pwm.svg)

The pictures are drawn from the simulation of this design. sigrok's own decoders, the ones PulseView uses, gave the results in the tables.

## 5. PC mode: load any program (optional)

SW3 up. The USB serial port is now the chip's own loading link, at 3.125 Mbaud (2.5 Mbaud with SW2 up). Close the terminal program first: only one program can use the port. JP2 must be open, otherwise each command may reset the chip. You need [Python 3](https://www.python.org/downloads/).

1. Download the [project as a zip file](https://github.com/NotCleo/JS-PE/archive/refs/heads/main.zip), unpack it and open a terminal in that folder.
2. `python3 -m pip install pyserial` (Windows: `py -m pip install pyserial`, and `py` instead of `python3` below). If Linux answers "externally managed environment": `sudo apt install python3-serial`.
3. `python3 fpga/tools/cleo_pc.py --port /dev/ttyUSB1 sync` (Windows: `--port COM5` with your number)

| Command, after `python3 fpga/tools/cleo_pc.py --port <port>` | Does | Expected |
|---|---|---|
| `sync` | checks the link | `link ok, chip ID 0x4a10` |
| `load docs/spec/programs/uart_tx.s -D BAUD=115200 --send 0:48656c6c6f` | assembles, loads, reads back, starts, sends "Hello" | `loaded, read back and started`; with SW1, SW0 down, D5 shows `Hello` at 115200 |
| `send 0 48656c6c6f` | sends more bytes to engine 0 | `Hello` again |
| `listen 2` | prints what the chip sends for 2 s | |
| `load docs/spec/programs/pwm.s -D PERIOD=50000 --send 0:204e` | PWM at 40 % | LD0 steady green; with SW1, SW0 up, D4 shows it |
| `--clk 40 load docs/spec/programs/eth_tx.s -D CLK_HZ=40000000` (SW2 up) | Ethernet transmitter, link pulses only | with SW1 down, SW0 up, D5 shows a 100 ns low pulse every 16 ms |

In PC mode SW1 and SW0 only choose what JD shows, and BTN0 only resets the chip. All programs: [PROGRAMS](PROGRAMS.md). The header of each file names its pins; find them in the table below. Never connect these pins to an Ethernet or USB cable: that needs extra parts.

## 6. All pins of this board

The name in brackets is the FPGA pin. Everything is 3.3 V; an input with nothing connected reads 1.

| Pmod pin | JA: chip inputs | JB: chip outputs | JC: two-way pins | JD: logic analyzer |
|---|---|---|---|---|
| 1 | ui_in[0] (L17) | uo_out[0], UART TXD (P17) | uio[0], SPI CS (U15) | D0: H_RX (V15) |
| 2 | ui_in[1] (L18) | uo_out[1] (P18) | uio[1], SPI MOSI, I2C target SDA (V16) | D1: H_TX (U12) |
| 3 | ui_in[2] (M14) | uo_out[2] (R18) | uio[2], SPI MISO, I2C target SCL (U17) | D2: H_RDY (V13) |
| 4 | not used (N14) | uo_out[3] (T18) | uio[3], SPI SCK (U18) | D3: engines started (T12) |
| 7 | ui_in[4] (M16) | uo_out[4], H_TX (P14) | uio[4] (U16) | D4 (T13) |
| 8 | ui_in[5] (M17) | uo_out[5], H_RDY (P15) | uio[5], I2C SDA (P13) | D5 (R11) |
| 9 | ui_in[6] (M18) | uo_out[6], PWM (N15) | uio[6], I2C SCL (R13) | D6 (T11) |
| 10 | ui_in[7], UART RXD (N18) | uo_out[7] (P16) | uio[7] (V14) | D7 (U11) |
| 5, 11 | GND | GND | GND | GND |
| 6, 12 | 3.3 V | 3.3 V | 3.3 V | 3.3 V |

USB serial port: FPGA receives on V12, sends on R12. Clock R2, RESET C18, SW0 to SW3 H14, H18, G18, M5, BTN0 G15, the four LEDs E18, F13, E13, H15, LD0 green G17. Source: [arty_s7_25.xdc](../fpga/constraints/arty_s7_25.xdc), taken from Digilent's own pin file.

What D4 to D7 show depends on the image (section 3). Optional, image 0 with a 3.3 V USB-UART adapter: its TX to JA 10, its RX to JB 1, GND to JA 5.

## 7. If something is wrong

| You see | Try |
|---|---|
| POWER light off | another cable or USB port. Some board revisions have a jumper `5V SELECT` (JP13) next to the power jack: it must be on the `USB` side. |
| The PC does not find the board | a **data** cable, not a charge-only one; Windows: run the Vivado Lab installer again with "Install cable drivers"; Linux: the `usermod` line above, or `sudo` |
| `unable to open ftdi device` (openFPGALoader) | close Vivado Lab; Linux: `sudo`; Windows: use Vivado Lab instead |
| DONE stays off | load the `.bit` again; check that the board is the Arty S7-25 |
| Loaded, but after power-off it is gone | normal for the `.bit` file; see "keep it after power-off" |
| From flash: DONE stays off | jumper JP1 must be fitted; press PROG once |
| LD3 off or LD2 not blinking | remove jumper JP2; press RESET once; load the file again |
| LD4 stays off after BTN0 | SW3 must be down; hold BTN0 a little longer; if you are not sure which way is "down", try SW3 the other way and press BTN0 |
| LD5 stays off | press BTN0 |
| No text in the terminal | press BTN0 **after** you opened the terminal; the other serial port; 115200 baud; SW3, SW1, SW0 down |
| The board's serial port is missing | Linux: unplug and replug the USB cable; Windows: wait for the driver installation, then look in Device Manager again |
| Strange characters | 115200, 8N1; SW2 down, then BTN0 |
| The echo stops when you open the terminal again | jumper JP2 is fitted: remove it, or press BTN0 |
| Every character twice | turn local echo off in the terminal |
| PulseView shows flat lines | the GND wire on JD pin 5; count the pins from the other side; is LD4 on? |
| The decoder shows errors | the channels in the settings, 24 MHz, 115200 |
| I2C: always NACK | both wires: JC 8 to 2 and JC 9 to 3 (lower row to upper row) |
| I2C: lines stay low | a wire is in a GND hole (5 or 11) |
| PC mode: `no reply` | SW3 up; SW2 matches `--clk`; terminal closed; JP2 open; press BTN0, then `sync` again |
| PC mode: `cannot open` | the port name; Linux: the `usermod` line above, log out and in |

The lights next to the USB socket (LD8 and LD7) flicker when serial data flows. If one flickers when you type but no letter comes back, the PC side works: press BTN0.

## 8. What this does and does not show

| Shows | Does not show |
|---|---|
| The chip's design working in real hardware with real cables | The chip's own speed, power or pins: the FPGA is a different technology |
| Programs loading over the real host protocol | The chip's memory block: the FPGA uses its own, with the same timing |
| Signals that standard decoders accept | Ethernet or USB on a cable: they need extra parts |

## 9. Results (please fill in)

Board: Digilent Arty S7-25  Serial number: ________  Date: ________  PC system: ________  Loader: ________  Analyzer: ________

| # | Test | Expected | Seen | OK? |
|---|---|---|---|---|
| 1 | After loading the `.bit` | DONE, LD3, LD5 on; LD2 blinks; LD4 off | | |
| 2 | Quick test, BTN0 | `Cleo FPGA echo`; LD4 on | | |
| 3 | Quick test, type 20 characters | each comes back once | | |
| 4 | RESET, type; then BTN0 | nothing; then the greeting again | | |
| 5 | Image 3, LD0 | green, brightness moves, about 2.3 s per cycle | | |
| 6 | Image 0, one bit | 8.68 µs | | |
| 7 | Image 1, MOSI | `43 6C 65 6F` | | |
| 8 | Image 1, MISO with the wire | `43 6C 65 6F` | | |
| 9 | Image 1, SCK period | 1.00 µs | | |
| 10 | Image 2 without wires | 42 NACK, 48 NACK, 69 NACK | | |
| 11 | Image 2 with wires | 42 ACK, 48 ACK, 69 ACK | | |
| 12 | Image 2, SCL period | about 10.2 µs | | |
| 13 | Image 3, period and duty cycle | 1.000 ms, 0.4 % to 40 % | | |
| 14 | From flash, after power-off and on | as row 1 | | |
| 15 | PC mode, `sync` | `link ok, chip ID 0x4a10` | | |
| 16 | PC mode, `uart_tx.s` | `Hello` on D5 | | |
| 17 | Image 0 left running for 1 hour | still echoes | | |

Please send the table, a photo of the setup and, if you used the analyzer, the PulseView session (`.sr`) of each image, as an [issue on GitHub](https://github.com/NotCleo/JS-PE/issues).
