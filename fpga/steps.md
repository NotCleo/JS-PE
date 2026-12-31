# Steps at the boards (Linux)

[What this is](README.md): a functional prototype, not the chip.

## You need

- Board A: Arty A7-100T with its USB cable.
- Board B: Nexys Video with its 12 V supply and two USB cables.
- 14 male-to-male jumper wires, 20 cm or shorter.
- Headphones with a 3.5 mm plug. If you have them: a 3.5 mm cable with a music source, a USB keyboard, a formatted microSD card.
- Vivado or Vivado Lab Edition, **2023.2 or newer**. The files are made with 2023.2. Older versions are not meant to read them, and we did not try any.
- PuTTY and Python 3.

## 1. Cable driver, once

The Vivado installer does not install it on Linux. Replace the folder by yours; Vivado Lab Edition has the same folder under its own.

```sh
cd /tools/Xilinx/Vivado/2023.2/data/xicom/cable_drivers/lin64/install_script/install_drivers
sudo ./install_drivers
sudo usermod -aG dialout $USER
```

Unplug the USB cables, log out and in again.

## 2. Files

```sh
git clone https://github.com/NotCleo/JS-PE
cd JS-PE/fpga
mkdir -p bits
```

Download the four files `arty.bit`, `arty.ltx`, `nexys_video.bit` and `nexys_video.ltx` from the [release](https://github.com/NotCleo/JS-PE/releases/tag/fpga-prototype-v1) into `bits/`.

## 3. Wires

**Both boards off, USB unplugged.** Use only the connectors JA and JB of both boards. Every wire goes to the same pin of the same connector on the other board.

Pins of JA and JB, looking into the connector from the edge of the board:

```text
            left                        right
upper row   6: 3.3 V   5: GND   4   3   2   1
lower row  12: 3.3 V  11: GND  10   9   8   7
```

1. First the two ground wires.
2. Then the other twelve.
3. **Never use pins 6 and 12.** They carry 3.3 V.

| Wire | Board A | Board B | Signal |
|---|---|---|---|
| 1 | JA pin 5 | JA pin 5 | GND |
| 2 | JB pin 5 | JB pin 5 | GND |
| 3 | JA pin 1 | JA pin 1 | UART, A to B |
| 4 | JA pin 2 | JA pin 2 | UART, B to A |
| 5 | JA pin 3 | JA pin 3 | I2C SCL |
| 6 | JA pin 4 | JA pin 4 | I2C SDA |
| 7 | JA pin 7 | JA pin 7 | SPI CS |
| 8 | JA pin 8 | JA pin 8 | SPI MOSI |
| 9 | JA pin 9 | JA pin 9 | SPI MISO |
| 10 | JA pin 10 | JA pin 10 | SPI SCK |
| 11 | JB pin 1 | JB pin 1 | SWCLK, Joybus |
| 12 | JB pin 2 | JB pin 2 | SWDIO |
| 13 | JB pin 3 | JB pin 3 | board link, A to B |
| 14 | JB pin 4 | JB pin 4 | board link, B to A |

Take a photo of the wiring.

## 4. Power and USB

| Board | Connector | For |
|---|---|---|
| A | J10, micro USB | power, programming, console |
| B | J21, 12 V, then the power switch | power |
| B | J12 "PROG", micro USB | programming |
| B | J13 "UART", micro USB | console |

Leave the programming jumpers as they are: programming over USB works in every position.

## 5. Find the boards

```sh
source /tools/Xilinx/Vivado/2023.2/settings64.sh
./run.sh list
```

Two lines must appear, one with `xc7a100t` (board A) and one with `xc7a200t` (board B), each with the serial number of its cable:

```text
CABLE 210xxxxxxxxx  xc7a100t
CABLE 210yyyyyyyyy  xc7a200t
```

| Instead | Do |
|---|---|
| no cable | step 1; power switch of board B; another USB cable, some only charge |
| `busy` | close the Hardware Manager in Vivado and other programs that use the cable |
| more boards of the same kind | give the serial numbers: `./run.sh program SERIAL_A SERIAL_B` |

## 6. Consoles

```sh
ls -l /dev/serial/by-id/
```

- Board A: the name with `Digilent_USB_Device` that ends in `if01-port0`.
- Board B: the name with `FT232R`.

Open one PuTTY for each, before programming, with a log. Put in the names you found:

```sh
mkdir -p captures
putty -serial /dev/serial/by-id/NAME_A -sercfg 115200,8,n,1,N -sessionlog captures/putty_a.log &
putty -serial /dev/serial/by-id/NAME_B -sercfg 115200,8,n,1,N -sessionlog captures/putty_b.log &
```

## 7. Program

Set all four switches of board A to 0 (towards the edge of the board). Then:

```sh
./run.sh program
```

It checks the checksums, finds each board by its FPGA and programs both. Each must end with `PROGRAMMED DONE=1`.

The wiring check D0 starts by itself. PuTTY A lists every wire with `ok`, and ends with `[D00] PASS`. If a wire says FAIL: power off, fix that wire, start again at step 5. The other demos stay locked until D0 passes.

| Light | Meaning |
|---|---|
| Board A, LD4 blinks | the clock runs |
| Board A, LD5 | the other board answers |
| Board A, LD6 | the wiring check has passed |
| Board A, LD7 | a demo runs |
| Board A, LD0 | green PASS, red FAIL, blue SKIP |
| Board B, LD7, LD6, LD5, LD4 | PASS, FAIL, running, the other board answers |
| Board B, LD3 to LD0 | demo number |

The text on board B's display may be upside down, depending on how you look at the board.

## 8. Record

In a second terminal, and leave it running during step 9:

```sh
source /tools/Xilinx/Vivado/2023.2/settings64.sh
cd JS-PE/fpga
./run.sh record
```

Wait for `READY board A` and `READY board B`. Every demo that ends is saved under its number, `captures/d05_a.csv` for example. Wait for both `READY` lines before you start the next one. A demo run twice replaces its files. During 1111 the demos follow each other faster than the captures can be saved, so some are missed; run the single demos for the captures.

## 9. The demos

Set the switches SW3 to SW0, SW3 on the left. The demo starts at once. BTN0 or the key `r` in PuTTY A runs it again. Start a video before the first one if you can.

| SW3-SW0 | Demo | Do | You see |
|---|---|---|---|
| 0001 | UART | after "Now type", type in PuTTY A; Esc ends it | your text comes back through both boards |
| 0010 | SWD | nothing | ID 0C001001 and the word CLEO |
| 0011 | hot swap | nothing | five numbered lines, then PASS |
| 0100 | SPI display | look at board B's display, take a photo | HELLO FROM CLEO and three more lines |
| 0101 | all engines | nothing | 8 rounds, PASS |
| 0110 | I2C, real and emulated | nothing | codec registers, then 25.0 C and 26.5 C |
| 0111 | I2C faults | nothing | five faults, each with what the reader did |
| 1000 | audio | headphones in the **black** jack J3, on the table first and not on your ears; music source, if any, in the **blue** jack J7; Esc ends it | 5 seconds of a 1 kHz tone, then the music |
| 1001 | keyboard | USB keyboard in the USB HOST port J15 of board B; type; Esc on that keyboard ends it | the letters on board B's display. No keyboard: SKIP |
| 1010 | MDIO | nothing | ID registers 001C and C915 |
| 1011 | microSD | card in the slot under board B | last two bytes 55AA. No card: SKIP |
| 1111 | all, with a table | wait; D1, D8 and D9 do only their automatic part | a line for every demo: PASS or SKIP, no FAIL |

If a demo says FAIL, run it once more, note both results and go on with the next one.

## 10. Send back

Stop the recording with Ctrl-C and close both PuTTY windows. Put your photos, the video and a `notes.txt` with your Vivado version into `captures/`. Then:

```sh
./run.sh pack
```

It takes user, machine and folder names and cable numbers out of the logs and makes `cleo_fpga_results.tgz`. Send that file.

If you like, check the captures yourself first. It takes about a minute per file:

```sh
python3 tools/check_ila.py -j 4 captures/*.csv
```
