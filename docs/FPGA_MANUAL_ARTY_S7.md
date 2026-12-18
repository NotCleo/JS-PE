# FPGA manual: Cleo on the Digilent Arty S7-25

For someone who has never used an FPGA. An FPGA is a chip whose wiring is loaded from a file. Here the file contains the design of the Cleo chip, unchanged, running at 50 MHz. You load one file, press a button and type in a terminal. **You do not need to build anything**: the ready files are in [fpga/handover](../fpga/handover/README.md).

**Linux, Vivado and only the USB cable?** The [one-page quick start](../fpga/handover/arty_s7_25/QUICKSTART_ARTY_S7.md) has just the two tests you can do.

**Status: run on an Arty S7-25 board, see [Tested on a board](#tested-on-a-board-arty-s7-25).** The "expected" values below still come from simulation, and the lines that start with **Check on your board** were not all part of that run: please look, and write what you see in the results table (section 9).

## Tested on a board (Arty S7-25)

Reported by a team member on 2026-12-18; one board, at 50 MHz. Build tested: the hand-over bitstream `cleo_arty_s7_25.bit`, SHA-256 `85855092cbd20c5275e19fde3b7fde064cdba82b6ed286148a99f1777bd6f3f7` ([SHA256SUMS](../fpga/handover/arty_s7_25/SHA256SUMS)), built 2026-12-16 in commit 7dfcfc0 from `src/` = tag rtl-freeze. It is the only Arty S7-25 bitstream in the repository. Later commits changed the PC tool and the quick start in `fpga/`, not the RTL or the ROM images, so the bitstream is older than `main` but holds the same chip.

| Test | Result on the board |
|---|---|
| UART echo 115200 | PC text echoes; logic analyser decodes both lines |
| SPI 1 MHz | MOSI "Cleo"; MISO FF without jumper, "Cleo" with it |
| I2C 100 kHz | address NACK without pull-up jumpers, ACK with them |
| PWM | period exactly 1 ms; duty values match |
| Load from PC | chip ID 0x4A10 read; programs load and read back |
| UART 1 Mbaud | TX to RX loop works |
| SPI 4 MHz | controller reads the chip's own target register table |
| I2C ~300 kHz | write "Hi" ACKed; read returns 0x5A |
| Manchester 1 Mbit/s | TX to RX works, plus end-of-frame event |
| WS2812 | two LED frames decoded from pulse widths |
| CAN 250 kbit/s | ID 0x123 with correct CRC; no ACK (single node, expected) |

This shows the frozen RTL working on real hardware with real pins and a logic analyser. It does not show the chip's own speed, power or pads (section 8), and the Arty A7-100T is still untested.

> ### Board only, no analyzer
>
> With the board, its USB cable and a PC you can do all of these:
>
> | Test | Where |
> |---|---|
> | Load check: the lights after loading | [Load the FPGA file](#load-the-fpga-file) |
> | UART echo: the chip sends a greeting and repeats what you type | [section 1](#1-quick-test-no-wires) |
> | PWM: LD0 glows brighter and dimmer | [section 2](#2-the-four-images) |
> | PC mode: `sync`, load a program from the PC | [section 5](#5-pc-mode-load-any-program) |
> | Echo left running for 1 hour | [section 1](#1-quick-test-no-wires) |
>
> Only sections 3 and 4 need a logic analyzer and jumper wires. You have the other board? Use the [Arty A7-100T](FPGA_MANUAL_ARTY_A7.md) manual.

## What you need

| Item | Needed for |
|---|---|
| Digilent Arty S7-25. In the box: the board only; Digilent sells the cable separately | everything |
| Micro-USB **data** cable. It also powers the board; many phone cables only charge and do not work | everything |
| PC with Linux, Windows or macOS | everything |
| USB logic analyzer, 8 channels, 24 MHz, 3.3 V inputs (the small "FX2" type is enough) | sections 3 and 4 |
| 9 jumper wires male to female, 2 male to male | sections 3 and 4 |
| Multimeter (optional) | to check the GND and 3.3 V pins |

**Is it the right board?** The box or sticker says Arty S7-25 and the large chip says **XC7S25**. The Arty S7-50 looks the same but has a larger chip (XC7S50): these files do not load on it. With openFPGALoader installed, `openFPGALoader -b arty_s7_25 --detect` prints `model  xc7s25`.

**Safety.** All pins are 3.3 V: never connect 5 V to one. Touch a metal object before you touch the board. Connect and remove wires with the USB cable unplugged. Sockets JA and JB have no protection resistors, so a wrong wire there can damage the FPGA; JC and JD have 200 ohm resistors. Do not plug in an Arduino shield: JC and JD share their pins with it.

## Words used here

| Word | Meaning |
|---|---|
| Bitstream (`.bit`, `.bin`) | the file that tells the FPGA what to be |
| Flash | memory on the board that keeps a bitstream after power-off |
| JTAG | the connection, inside the USB cable, that loads the FPGA |
| Pmod | the 12-hole sockets JA, JB, JC and JD |
| Jumper | a small plastic cap that joins two pins; also used for a wire between two holes |
| Image | one of four demo programs stored in the FPGA file |
| Engine | one of the chip's four small processors |
| Host, PC mode | the host loads programs into the chip. Here the FPGA plays the host (demo images) or your PC does (PC mode) |
| H_RX, H_TX, H_RDY | the chip's host link: bytes in, bytes out, ready (low = ready) |
| Serial port, terminal | a slow text connection over USB, and the PC program that shows it and sends what you type |
| Baud, 8N1 | speed in bits per second; 8 data bits, no parity, 1 stop bit |
| Local echo | the terminal shows what you type by itself; must be off here |
| UART: RXD, TXD | serial data into the chip, out of the chip |
| SPI: CS, SCK, MOSI, MISO | select, clock, data from the controller, data to the controller |
| I2C: SCL, SDA, ACK, NACK | clock, data, "received", "nobody answered" |
| PWM, duty cycle | a fast on/off signal; the share of time it is on |
| Pull-up | a weak resistor to 3.3 V: an unconnected line reads 1 |
| `ui_in`, `uo_out`, `uio` | the chip's 8 inputs, its 8 outputs, its 8 pins that can be either |

## Your board

Top view, black Pmod sockets away from you, switches and buttons near you. Positions are approximate; every name is printed on the board.

```
         JA          JB          JC          JD         Pmod sockets, holes face this way (up)
     +--######------######------######------######--+
     | [PROG]                               [RESET] |   two red buttons
     | DONE light                         JP1 QSPI  |   JP1 = small jumper
USB  =                                              |
 J10 =        flash chip                            |
     | LD7 LD8 (serial lights)            JP2 CK_RST|   JP2 = small jumper
     |                                              |
     |                          +------+            |
     |                          | FPGA |            |   large square chip
     | JP13 5V SELECT           +------+            |   JP13: only on some revisions
 pwr =                                              |   pwr = round power jack, not used
     | POWER light LD9                              |
     | LD5 LD4 LD3 LD2                              |   four small green lights
     |         LD1 LD0                              |   two colour lights, only LD0 is used
     |                  SW3 SW2 SW1 SW0             |   slide switches
     |                             BTN3 2  1  BTN0  |   push buttons, BTN0 is the corner one
     +----------------------------------------------+
                        you sit here
```

| Part | What it does here |
|---|---|
| SW1, SW0 | choose the demo image, 0 to 3 |
| SW2 | off = 50 MHz (always, except for Ethernet in PC mode), on = 40 MHz |
| SW3 | off = demo images, on = PC mode |
| BTN0 | resets the chip and starts the chosen image. **SW1 and SW0 are read only when you press BTN0** |
| BTN1, BTN2, BTN3 | not used |
| RESET | resets everything; nothing runs until you press BTN0 |
| PROG | **do not press it after loading over USB: it erases the design** (then load the file again) |
| DONE light | on: the FPGA holds a design |
| LD2 | blinks about once per second: the clock runs |
| LD3 | on: the clock is stable |
| LD4 | on: a program was started |
| LD5 | on: the chip is ready for data |
| LD0 | green, its brightness follows image 3; LD1 not used |
| LD8, LD7 | serial lights: flicker while data goes over the USB serial port |
| JP1 | start from flash, see [below](#optional-keep-it-after-power-off-flash). Loading over USB works with JP1 either way |
| JP2 | must be open (no cap on both pins), see step 1 of section 1 |

**Check on your board: which way is "on"?** This manual assumes that a switch is **on** when its lever points to the middle of the board and **off** when it points to the edge near you. Test, after loading the file: all four levers toward you, press BTN0. If LD4 turns on, the assumption is right. If LD4 stays off, try all four levers the other way and press BTN0; if LD4 turns on now, swap "on" and "off" in this manual.

**Check on your board: what runs before you load anything?** A new board may already blink from a demo in its flash. Whatever you see before you load the file is not Cleo.

## Install the programs

### A loader: openFPGALoader or Vivado Lab

You need one of the two. Linux and macOS: take openFPGALoader. Windows: take Vivado Lab.

| System | openFPGALoader | Vivado Lab Edition |
|---|---|---|
| Ubuntu, Debian | `sudo apt install openfpgaloader` | [AMD download page](https://www.xilinx.com/support/download.html), "Lab Edition"; free, needs an AMD account. Then run `sudo ./install_drivers` in its folder `data/xicom/cable_drivers/lin64/install_script/install_drivers` |
| macOS | `brew install openfpgaloader` ([Homebrew](https://brew.sh)) | does not exist |
| Windows | [MSYS2](https://www.msys2.org), then `pacman -S mingw-w64-ucrt-x86_64-openFPGALoader` in its UCRT64 window. **Check on your board:** it probably also needs the WinUSB driver on the board's interface 0, set with [Zadig](https://zadig.akeo.ie); Vivado then no longer sees the board | same download page; keep "Install cable drivers" ticked |

Any recent Vivado Lab version works; these files were built with Vivado 2023.2.

Linux, once, so that you may use the board without `sudo`:

```
wget https://raw.githubusercontent.com/trabucayre/openFPGALoader/master/99-openfpgaloader.rules
sudo cp 99-openfpgaloader.rules /etc/udev/rules.d/
sudo groupadd --system -f plugdev
sudo usermod -aG plugdev,dialout $USER
sudo udevadm control --reload-rules && sudo udevadm trigger
```

Then unplug the board, log out of the PC and log in again.

### A terminal

| System | Program |
|---|---|
| Ubuntu, Debian | `sudo apt install picocom` |
| macOS | `screen` is already there; or `brew install picocom` |
| Windows | [PuTTY](https://www.putty.org) |

### Python and the project files (only for PC mode, section 5)

Get the project: [Download ZIP](https://github.com/NotCleo/JS-PE/archive/refs/heads/main.zip) and unpack it (folder `JS-PE-main`), or `git clone https://github.com/NotCleo/JS-PE`. Open a terminal **in that folder**, then:

| System | Commands |
|---|---|
| Ubuntu, Debian | `sudo apt install python3-venv`<br>`python3 -m venv .venv`<br>`.venv/bin/python -m pip install pyserial` |
| macOS | [Python 3](https://www.python.org/downloads/), then<br>`python3 -m venv .venv`<br>`.venv/bin/python -m pip install pyserial` |
| Windows | [Python 3](https://www.python.org/downloads/), then<br>`py -m venv .venv`<br>`.venv\Scripts\python -m pip install pyserial` |

## Load the FPGA file

### 1. Download and check it

Open [cleo_arty_s7_25.bit](https://github.com/NotCleo/JS-PE/raw/main/fpga/handover/arty_s7_25/cleo_arty_s7_25.bit): the browser downloads it. (On a GitHub file page use the button **Download raw file**; "Save link as" there saves a web page.) Then, in the download folder (`cd Downloads`):

| System | Command |
|---|---|
| Linux | `sha256sum cleo_arty_s7_25.bit` |
| macOS | `shasum -a 256 cleo_arty_s7_25.bit` |
| Windows | `certutil -hashfile cleo_arty_s7_25.bit SHA256` |

The long number must equal the one in [SHA256SUMS](../fpga/handover/arty_s7_25/SHA256SUMS).

### 2. Connect

All four switches off (levers toward you). USB cable from J10 straight to the PC, without a USB hub. The POWER light (LD9) turns on. Check on your board: if there is a jumper `5V SELECT` (JP13) next to the power jack, it must be on the `USB` side.

### 3. Load

This takes a few seconds and lasts until power-off or PROG.

**openFPGALoader**, in the download folder:

```
openFPGALoader -b arty_s7_25 cleo_arty_s7_25.bit
```

Good: it ends with a progress bar `Load SRAM` at `100.00%` and `Done`, without the word `error` or `fail` (from the program's source; the lines differ a little between versions).

**Vivado Lab:** Open Hardware Manager > Open target > Auto Connect. Right-click `xc7s25_0` > Program Device > choose the `.bit` file, leave "Debug probes file" empty > Program.

### 4. Check the lights

DONE on, LD3 on, LD5 on, LD2 blinking, LD4 off. If not, see section 7. Then do the test "which way is on?" above.

### Optional: keep it after power-off (flash)

Skip this for the first tests. It replaces what is in the board's flash now. Nobody has written this file to a real board yet.

**openFPGALoader** finds the flash type itself: `openFPGALoader -b arty_s7_25 -f cleo_arty_s7_25.bit`

**Vivado Lab:** download [cleo_arty_s7_25.bin](https://github.com/NotCleo/JS-PE/raw/main/fpga/handover/arty_s7_25/cleo_arty_s7_25.bin). Read the marking on the flash chip (see the map). Right-click `xc7s25_0` > Add Configuration Memory Device > the name from this table > OK > choose the `.bin` file > OK.

| Marking contains | Choose |
|---|---|
| `FL128S` | `s25fl128sxxxxxx0-spi-x1_x2_x4` |
| `25Q128` (Micron) | `mt25ql128-spi-x1_x2_x4` |
| `FL127S` | not in the list: use openFPGALoader `-f` (not tested with this chip) |

Then unplug the USB cable, put the cap of JP1 on both pins and plug the cable in again: DONE turns on by itself and the check of step 4 applies. Now PROG is harmless: it loads the design from flash again.

**Check on your board: JP1.** Digilent's manual says that with JP1 set the FPGA loads itself from flash at power-up. We take "set" as cap on both pins. If DONE stays off, try the other position.

## 1. Quick test, no wires

The chip sends a greeting over the USB cable, then repeats everything you type. Serial settings: **115200 baud, 8N1**, no flow control, local echo off.

1. **JP2 open.** If a cap sits on both pins of JP2 (`CK_RST`), pull it off and put it on one pin only, so that you do not lose it. With it fitted, opening the serial port can reset the board.
2. All four switches off: image 0.
3. Find the serial port. The board has two USB channels; the serial port is the **second** one.

| System | How | Port |
|---|---|---|
| Linux | `ls /dev/serial/by-id/` | the name with `Digilent` that ends in `-if01-port0`. Use it with its folder: `/dev/serial/by-id/usb-Digilent_...-if01-port0`. Usually the same as `/dev/ttyUSB1` |
| macOS | `ls /dev/cu.usbserial-*` | **Check on your board:** probably two names, the one ending in `B` |
| Windows | Device Manager > Ports (COM & LPT): unplug and replug the board and see which `COM` number returns | **Check on your board:** one or two `COM` ports; with two, the higher number |

4. Open the terminal:

| System | Steps | Leave with |
|---|---|---|
| Linux | `picocom -b 115200 /dev/serial/by-id/usb-Digilent_...-if01-port0` (Tab completes the name) | Ctrl-A, then Ctrl-X |
| macOS | `screen /dev/cu.usbserial-...B 115200` | Ctrl-A, then K, then Y |
| Windows | PuTTY: Connection type **Serial**, Serial line `COM5` (your number), Speed `115200`. Category Connection > Serial: 8 data bits, 1 stop bit, Parity None, Flow control **None**. Category Terminal: Local echo **Force off**, Local line editing **Force off**. Open | close the window |

5. **Press BTN0 with the terminal open.** The greeting comes once per press. LD4 turns on and the terminal shows:

```
Cleo FPGA echo
```

6. Type `hello`. Each letter appears once: the PC sent it to the chip and the chip sent it back. Enter moves the cursor to the start of the line, so new text covers the old; that is normal.
7. Proof that it is the chip: press RESET and type. Nothing appears. Press BTN0: the greeting and the echo are back.

| You see | Result |
|---|---|
| the greeting and each letter once | **pass**: the design, its program loader and the UART program work on your board |
| no greeting | press BTN0 again with the terminal open; then section 7 |
| each letter twice | the echo works; turn local echo off |
| strange characters | section 7 |

Please fill in rows 1 to 7 of the results table. This alone is a useful result.

## 2. The four images

Set SW1 and SW0, then press BTN0. **The switches are read only when you press BTN0**: moving them alone changes nothing. LD4 turns on after about 50 ms.

| SW1 | SW0 | Image | What you see without wires |
|---|---|---|---|
| off | off | 0: UART echo | section 1 |
| off | on | 1: SPI controller | nothing; needs the analyzer |
| on | off | 2: I2C controller and target | nothing; needs the analyzer |
| on | on | 3: PWM | LD0 glows green, brighter and dimmer, about 2.3 s per cycle |

## 3. Connect the logic analyzer

Once: the analyzer stays on socket **JD** for all images. Unplug the USB cable first.

Each Pmod socket has two rows of six holes. Look straight into the holes from the board's edge, board lying flat, parts on top:

```
 pin      6      5     4    3    2    1
      +------+------+----+----+----+----+
upper | 3.3V | GND  | 4  | 3  | 2  | 1  |
lower | 3.3V | GND  | 10 | 9  | 8  | 7  |
      +------+------+----+----+----+----+
 pin     12     11    10   9    8    7
 ================ board ================
```

Wires for JD, seen the same way (`--` = leave empty):

```
      +------+------+----+----+----+----+
upper |  --  | GND  | D3 | D2 | D1 | D0 |
lower |  --  |  --  | D7 | D6 | D5 | D4 |
      +------+------+----+----+----+----+
```

**Check on your board: which end has GND and 3.3 V?** The drawing follows Digilent's manual. The words `GND` and `VCC` are printed on the board behind each socket: they must be at the left when you look into the holes. With a multimeter, USB plugged in and no wires connected: pin 6 against pin 5 reads 3.3 V. If it is the other end, count from that end.

| Analyzer | JD pin | Image 0 | Image 1 | Image 2 | Image 3 |
|---|---|---|---|---|---|
| GND | 5 | GND | GND | GND | GND |
| D0 | 1 | H_RX, bytes into the chip | same | same | same |
| D1 | 2 | H_TX, bytes from the chip | same | same | same |
| D2 | 3 | H_RDY, low = ready | same | same | same |
| D3 | 4 | a program was started | same | same | same |
| D4 | 7 | RXD | CS | SDA | PWM |
| D5 | 8 | TXD | MOSI | SCL | not used |
| D6 | 9 | not used | MISO | target SDA | not used |
| D7 | 10 | not used | SCK | target SCL | not used |

D0 to D7 are PulseView's names. Some analyzers print CH0 to CH7 or CH1 to CH8 on the leads: the first data lead is always D0.

Install [PulseView](https://sigrok.org/wiki/Downloads) (Ubuntu, Debian: `sudo apt install pulseview`). Driver for FX2 analyzers: Linux, the sigrok packages bring the rules, replug the analyzer once; Windows, **check on your board:** it probably needs the WinUSB driver, set with the Zadig program that comes with PulseView. Change the analyzer's driver only, never the Digilent board's. More: [sigrok's fx2lafw page](https://sigrok.org/wiki/Fx2lafw).

Record:

1. Connect both USB cables. Load the FPGA file again if it is not in the flash.
2. PulseView: choose the analyzer (`fx2lafw`), **100 M samples**, **24 MHz**: one recording lasts about 4 s.
3. Click **Run first, then press BTN0**. For image 0 also type a few letters.
4. Or let it wait: click the label D3, choose the rising-edge trigger, click Run, press BTN0. The recording then starts when the program starts.
5. Zoom in with the mouse wheel. Click "Add protocol decoder", double-click the decoder's name, then click its label in the picture and enter the settings of section 4.

Right after BTN0 there are short bursts on D0 and D1 (the program is loaded and read back), then D3 goes high and stays high:

![](../fpga/handover/expected/load.svg)

## 4. What each image should show

### Image 0: UART echo (SW1 off, SW0 off)

| Decoder | Settings | Expected |
|---|---|---|
| UART | RX = D4, TX = D5, 115200, 8 bits, no parity, format ascii | TXD: `Cleo FPGA echo`, then your letters; RXD: your letters |
| none: measure one bit with the cursors | | 8.68 µs |

![](../fpga/handover/expected/rom0_uart_echo.svg)

### Image 1: SPI controller (SW1 off, SW0 on)

The chip sends the four bytes `Cleo` about every 10 ms. To see it receive too, join **JC pin 2 to JC pin 3** (USB unplugged while you do it):

```
JC    +------+------+----+----+----+----+
upper |  --  |  --  | -- | A  | A  | -- |      A to A: one wire
lower |  --  |  --  | -- | -- | -- | -- |
      +------+------+----+----+----+----+
```

| Decoder | Settings | Expected |
|---|---|---|
| SPI | CLK = D7, MISO = D6, MOSI = D5, CS# = D4, CPOL 0, CPHA 0, MSB first | MOSI `43 6C 65 6F`, which is "Cleo"; MISO the same with the wire, `FF FF FF FF` without |
| none: one SCK period | | 1.00 µs |

![](../fpga/handover/expected/rom1_spi.svg)

### Image 2: I2C controller and target (SW1 on, SW0 off)

Two programs in one chip: a controller, and a target with address 0x42. About every 20 ms the controller writes the two letters `Hi`.

1. Without wires nobody answers: each byte ends with NACK.
2. With two wires, **JC 8 to JC 2** and **JC 9 to JC 3**, the target answers: each byte ends with ACK.

```
JC    +------+------+----+----+----+----+
upper |  --  |  --  | -- | B  | A  | -- |      A to A: SDA
lower |  --  |  --  | -- | B  | A  | -- |      B to B: SCL
      +------+------+----+----+----+----+
```

| Decoder | Settings | Expected |
|---|---|---|
| I2C | SCL = D5, SDA = D4 | Start, Address write 42, data 48, data 69, Stop; NACK three times without wires, ACK three times with wires |
| none: one SCL period | | about 10.2 µs |

You need no resistors: the FPGA's own pull-ups are enough for short wires.

![](../fpga/handover/expected/rom2_i2c.svg)

### Image 3: PWM (SW1 on, SW0 on)

| Decoder | Settings | Expected |
|---|---|---|
| PWM | DATA = D4, active high | period 1.000 ms; duty cycle moves between 0.4 % and 40 % |

![](../fpga/handover/expected/rom3_pwm.svg)

The pictures are drawn from the simulation of this design. sigrok's own decoders, the ones PulseView uses, gave the results in the tables.

## 5. PC mode: load any program

**Close the terminal first**: only one program can use the serial port. JP2 must be open, otherwise every command may reset the chip. Python and the project files: see [Install](#python-and-the-project-files-only-for-pc-mode-section-5).

1. SW3 **on**, SW2, SW1 and SW0 off. The USB serial port is now the chip's own loading link. The script sets the speed itself (3.125 Mbaud).
2. Open a terminal in the project folder. Every command starts with the same words, here called `CLEO`:

| System | `CLEO` stands for |
|---|---|
| Linux | `.venv/bin/python fpga/tools/cleo_pc.py --port /dev/serial/by-id/usb-Digilent_...-if01-port0` |
| macOS | `.venv/bin/python fpga/tools/cleo_pc.py --port /dev/cu.usbserial-...B` |
| Windows | `.venv\Scripts\python fpga\tools\cleo_pc.py --port COM5` (your number) |

3. Run these in order. The output is complete: "nothing" means that the command ends without printing.

| Command | The PC prints | Other result |
|---|---|---|
| `CLEO sync` | `link ok, chip ID 0x4a10` | |
| `CLEO load docs/spec/programs/uart_tx.s -D BAUD=115200 --send 0:48656c6c6f` | `link ok, chip ID 0x4a10`<br>`loaded, read back and started` | LD4 on. Analyzer: `Hello` on D5 at 115200 |
| `CLEO send 0 48656c6c6f` | nothing | analyzer: `Hello` on D5 again |
| `CLEO listen 2` | nothing: this program sends no data to the PC | |
| `CLEO status` | `link ok, chip ID 0x4a10`, then ten lines; one is `engine 0: PC …, running, waiting` | `stopped`: no program is running in that engine |
| `CLEO load docs/spec/programs/pwm.s -D PERIOD=50000 --send 0:204e` | `link ok, chip ID 0x4a10`<br>`loaded, read back and started` | LD0 steady green. Analyzer, with SW1 and SW0 on: 1.000 ms, 40 % on D4 |
| `CLEO stop` | `engines 0-3 stopped and reset` | the PWM output stops; load a program to go on |

In PC mode SW1 and SW0 only choose what JD shows, at once; BTN0 only resets the chip. All programs: [PROGRAMS](PROGRAMS.md). The header of each file names its pins; section 6 shows where they are.

### Ethernet transmitter (needs the analyzer)

Only its link pulses. Never connect these pins to an Ethernet cable: that needs extra parts.

1. SW3 and SW2 on. This resets the chip. LD3 must be on.
2. `CLEO --clk 40 load docs/spec/programs/eth_tx.s -D CLK_HZ=40000000` prints `link ok, chip ID 0x4a10` and `loaded, read back and started`.
3. SW1 off, SW0 on.
4. D5 shows a 100 ns low pulse every 16 ms. At 24 MHz that is only two or three samples wide.
5. Afterwards SW2 off again.

## 6. All pins of this board

`ui_in` are the chip's inputs, `uo_out` its outputs, `uio` the pins that can be either. The name in brackets is the FPGA pin. Everything is 3.3 V; an input with nothing connected reads 1.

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

USB serial port: FPGA receives on V12, sends on R12. Clock R2, RESET C18, SW0 to SW3 H14, H18, G18, M5, BTN0 G15, the four LEDs E18, F13, E13, H15, LD0 green G17. Source: [arty_s7_25.xdc](../fpga/constraints/arty_s7_25.xdc), checked against Digilent's own pin file.

What D4 to D7 show depends on the image (section 3). Optional, image 0 with a 3.3 V USB-UART adapter: its TX to JA 10, its RX to JB 1, its GND to JA 5.

### Open in the Vivado GUI (optional, for FPGA users)

Not needed to run the tests. It needs the full Vivado (the free Standard edition, not Lab), 2023.2 or newer, with Spartan-7 device support.

1. In the project folder: `make -C fpga project BOARD=arty_s7_25 VIVADO=/path/to/vivado`. Without `make`, for example in the Vivado command prompt of Windows: `vivado -mode batch -source fpga/make_project.tcl -tclargs arty_s7_25`.
2. Vivado > Open Project > `fpga/vivado/arty_s7_25/cleo_arty_s7_25.xpr`.
3. Look at the design with "Open Elaborated Design", or build it with "Generate Bitstream". The result is `fpga/vivado/arty_s7_25/cleo_arty_s7_25.runs/impl_1/fpga_top.bit`. Setup slack at 50 MHz: 0.603 ns in the delivered build, 0.085 ns when this project was built with Vivado 2023.2 and its default settings. Another version gives another number; it must not be negative.

The project points to the files of the repository, it does not copy them: an edit in the GUI changes the repository.

## 7. If something is wrong

### Loading

| You see | Try |
|---|---|
| POWER light off | another cable or USB port. Check on your board: if there is a jumper `5V SELECT` (JP13) next to the power jack, it must be on the `USB` side. |
| The PC does not find the board | a **data** cable; plug it straight into the PC, no USB hub |
| `openFPGALoader: command not found` | capital letters F, P, G, A and L: `openFPGALoader` |
| `unable to open ftdi device` | close Vivado. Linux: the five commands in "Install", then replug, log out and in; to get on at once, put `sudo` in front. Windows: use Vivado Lab |
| `JTAG init failed` | straight into the PC, no USB hub; unplug and replug |
| File not found | `cd` into the download folder first |
| Vivado: "no hardware target" | Linux: `sudo ./install_drivers`, see "Install", then replug. Windows: run the installer again with "Install cable drivers"; if you used Zadig on the board, remove that driver in Device Manager and replug |
| DONE stays off | load the `.bit` again; is it the right board? The chip must say XC7S25 |
| The design is gone | normal after power-off or PROG: load it again, or use the flash |
| From flash: DONE stays off | the other position of JP1; write the flash again |

### Lights

| You see | Try |
|---|---|
| LD3 off or LD2 not blinking | JP2 open; press RESET once; load the file again |
| LD4 stays off after BTN0 | SW3 off; hold BTN0 a little longer; the test "which way is on?" |
| LD5 stays off | press BTN0 |

### Terminal

| You see | Try |
|---|---|
| No text | press BTN0 **with the terminal open**; the other serial port; 115200 baud; SW3, SW1 and SW0 off. If LD8 or LD7 flickers when you type, the PC side works |
| The port is missing | unplug and replug the board; Windows: wait for the driver, then look again |
| `Permission denied` | Linux: the five commands in "Install", log out and in |
| Strange characters | 115200, 8N1; SW2 off, then BTN0 |
| The echo stops when you open the terminal again | JP2 is fitted: open it, or press BTN0 |
| Every character twice | local echo off |

### Analyzer

| You see | Try |
|---|---|
| PulseView: no device | replug the analyzer; Windows: the WinUSB driver, see section 3; Linux: start PulseView again after replugging |
| The recording shows nothing | Run came too late: click Run first, then press BTN0, 100 M samples; or use the trigger on D3 |
| Flat lines | GND wire on JD pin 5; count the pins from the other end; is LD4 on? |
| The decoder shows errors | the channels in the settings, 24 MHz, 115200 |
| Still the old image | the switches are read only when you press BTN0 |
| I2C: always NACK | both wires: JC 8 to 2 and JC 9 to 3 (lower row to upper row) |
| I2C: lines stay low | a wire is in a GND hole (5 or 11) |

### PC mode

| You see | Try |
|---|---|
| `python: command not found` | use the command of your system in section 5; Windows: `py` |
| `externally-managed-environment` | you skipped the `venv` step in "Install" |
| `pyserial is missing` | run the `pip install pyserial` line of "Install" again, in the project folder |
| `cannot open ...` | close the terminal; check the port name |
| `no link to the chip (no reply c4) ...` | SW3 on; SW2 off (on only with `--clk 40`); JP2 open; press BTN0; run `sync` again |
| `file not found: ...` | run the command in the project folder |

## 8. What this does and does not show

| Shows | Does not show |
|---|---|
| The chip's design working in real hardware with real cables | The chip's own speed, power or pins: the FPGA is a different technology |
| Programs loading over the real host protocol | The chip's memory block: the FPGA uses its own, with the same timing |
| Signals that standard decoders accept | Ethernet or USB on a cable: they need extra parts |

## 9. Results (please fill in)

Send them with the [FPGA result form on GitHub](https://github.com/NotCleo/JS-PE/issues/new?template=fpga_result.md) (needs a free account): the form holds this table. Add a photo of the board and, if you used the analyzer, the PulseView session (`.sr`, zipped) of each image. The board's serial number is on its sticker.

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
