# Steps at the boards (Linux)

[What this is](README.md): a functional prototype, not the chip.

## You need

- Board A: Arty A7-100T with its USB cable.
- Board B: Nexys Video with its 12 V supply and two USB cables.
- 12 signal wires and 2 ground wires: jumper wires, male to male, 20 cm or shorter.
- A multimeter that beeps on contact.
- Headphones with a 3.5 mm plug. If you have them: a 3.5 mm cable with a music source, a USB keyboard, a formatted microSD card.
- Vivado or Vivado Lab Edition, **2023.2 or newer**. The files are made with 2023.2. Older versions are not meant to read them, and we did not try any.
- PuTTY, Python 3, git, curl and ExifTool:

```sh
sudo apt install putty python3 git curl libimage-exiftool-perl    # Debian, Ubuntu
sudo dnf install putty python3 git curl perl-Image-ExifTool       # Fedora
sudo pacman -S putty python git curl perl-image-exiftool          # Arch
```

**In every terminal you open, first tell it where Vivado is.** It is the folder that holds `settings64.sh`:

```sh
export VIVADO=/tools/Xilinx/Vivado/2023.2
```

Yours may have another name: the Lab Edition is in `Vivado_Lab/2023.2`, and from 2025.1 on the version comes first, as in `2025.1/Vivado`. This finds it:

```sh
find /tools /opt ~ -maxdepth 6 -name settings64.sh 2>/dev/null
```

## 1. Cable driver, once

The Vivado installer does not install it on Linux.

```sh
cd "$VIVADO/data/xicom/cable_drivers/lin64/install_script/install_drivers"
sudo ./install_drivers
sudo usermod -aG dialout $USER
```

On Arch the group is `uucp` instead of `dialout`.

Unplug the USB cables, log out and in again.

## 2. Files

```sh
cd ~
git clone https://github.com/NotCleo/JS-PE
cd ~/JS-PE/fpga
mkdir -p bits captures/photos
curl -fL --retry 5 --speed-limit 1000 --speed-time 20 -o bits/arty.bit https://github.com/NotCleo/JS-PE/releases/download/fpga-prototype-v1/arty.bit
curl -fL --retry 5 --speed-limit 1000 --speed-time 20 -o bits/arty.ltx https://github.com/NotCleo/JS-PE/releases/download/fpga-prototype-v1/arty.ltx
curl -fL --retry 5 --speed-limit 1000 --speed-time 20 -o bits/nexys_video.bit https://github.com/NotCleo/JS-PE/releases/download/fpga-prototype-v1/nexys_video.bit
curl -fL --retry 5 --speed-limit 1000 --speed-time 20 -o bits/nexys_video.ltx https://github.com/NotCleo/JS-PE/releases/download/fpga-prototype-v1/nexys_video.ltx
(cd bits && sha256sum -c ../SHA256SUMS)
```

Four lines must end with `OK`. If one says `FAILED`, or `curl` ends with an error, run that `curl` line again. The same files are on the [release page](https://github.com/NotCleo/JS-PE/releases/tag/fpga-prototype-v1).

## 3. Jumpers, and a blank start

**No wires between the boards yet.** A board may still hold an old design in its flash memory and start it at power-on. With the wires in place, two outputs could then drive against each other, and connector JB has no resistors that protect them. So both boards must first start empty.

| Board | Jumper | Setting |
|---|---|---|
| A | JP1, printed `MODE`, next to the RESET button | **take it off**, both pins bare. Keep it, or hang it on one pin |
| B | JP4, next to the PROG button, four pins | on the **two middle pins**, printed `JTAG` |

The sockets:

| Board | Connector | For |
|---|---|---|
| A | J10, micro USB | power, programming, console |
| B | J21, 12 V, then the power switch SW8 | power |
| B | J12 `PROG`, micro USB | programming |
| B | J13 `UART`, micro USB | console |

1. Give both boards power.
2. On each board the light printed `DONE` must stay **dark**. If it lights up, the board has loaded an old design: check the jumper.
3. Switch board B off with SW8 and unplug **all** USB cables.

## 4. Wires

**Both boards without power, all USB cables unplugged.** Only JA and JB of both boards are used. Hold each board as in its drawing.

![Board A, the Arty A7, from above: JA and JB are at the top edge, pin 1 left, GND and 3.3 V right. J10 is at the left edge, JP1 near RESET has no jumper](images/board_a.svg)

![Board B, the Nexys Video, from above: JB is at the left edge with pin 1 at the bottom, JA at the right edge with pin 1 at the top. J12 and J13 are at the lower left, JP4 has its jumper on the two middle pins](images/board_b.svg)

- **Board A:** `GND` and `VCC` are printed behind pins 5 and 6. There is no printed 1; pin 1 has a square solder pad.
- **Board B:** `1`, `GND` and `VCC` are printed at both connectors. **JA is at the right edge, JB at the left edge, and they run in opposite directions.** JC, above JB, looks the same and is not used.
- **Never put a wire into pin 6 or 12.** They carry 3.3 V. From outside the board, looking into the holes, they are on the **left**.
- Put board A below board B, so that its connectors face board B. Then short wires reach.

**Find GND with the multimeter before you connect the boards.** Set it to the beep. Put a jumper wire into the hole called pin 5 and hold one tip to its free end:

| Board | Other tip on | Pin 5 of JA and of JB | Pin 6 |
|---|---|---|---|
| A | the hole printed `G` in the long black connector, between `A` and `IO13` | must beep | must not beep |
| B | the hole printed `GND` of J17, the row `TMS TDI TDO TCK GND 3V3` | must beep | must not beep |

A beep that stops at once is only a capacitor that charges. If pin 5 stays silent or pin 6 beeps, you are at the wrong end of the connector: look at the drawing again.

Do not use the metal of a USB socket for this: on board B it is not connected to GND directly, and nothing would beep.

Then connect the boards, **the two ground wires first**. Every wire goes to the same pin of the same connector on the other board:

| Wire | Board A | Board B | Signal |
|---|---|---|---|
| 1 | JA pin 5 | JA pin 5 | **GND** |
| 2 | JB pin 5 | JB pin 5 | **GND** |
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

Check once more that pins 6 and 12 are empty on all four connectors. Take a photo of each board with its wires: `captures/photos/wiring_A.jpg` and `wiring_B.jpg`.

## 5. Power on, and find the boards

1. Plug the USB keyboard into J15 `USB HOST` of board B and the microSD card into the slot under board B, if you have them. Do this before power.
2. Plug in J12 and J13 of board B.
3. Plug in J10 of board A and switch on SW8 of board B, within a few seconds of each other.

```sh
cd ~/JS-PE/fpga
./run.sh list
```

It must show one `CABLE` with `xc7a100t` (board A) and one with `xc7a200t` (board B), each with its serial number, and the two consoles:

```text
CABLE 210xxxxxxxxx  xc7a100t
CABLE 210yyyyyyyyy  xc7a200t
CONSOLE A  /dev/serial/by-id/usb-Digilent_Digilent_USB_Device_210xxxxxxxxx-if01-port0
CONSOLE B  /dev/serial/by-id/usb-FTDI_FT232R_USB_UART_zzzzzzzz-if00-port0
```

| Instead | Do |
|---|---|
| no cable | step 1; another USB cable, some only charge |
| only board A | board B: cable in J12 `PROG`, not only in J13; 12 V supply; SW8 on |
| only board B | board A: cable in J10; another USB cable or port |
| `no FPGA answers` | that board has no power: SW8 on board B |
| another part, such as `xc7a35t` or `xc7a50t` | this is another model, and our files do not fit it. Stop and tell us what is printed on the board |
| `busy` | close the Hardware Manager in Vivado, a running `./run.sh record` and other programs that use the cable |
| more boards of the same kind | give both serial numbers every time: `./run.sh program SERIAL_A SERIAL_B` and `./run.sh record SERIAL_A SERIAL_B` |
| `vivado or vivado_lab not found` | the `export VIVADO=` line at the top, in this terminal |

## 6. Consoles

`./run.sh list` has already picked the two names. If it did not find one, look yourself with `ls -l /dev/serial/by-id/`:

- **Board A** uses one cable for programming and console. Its name has `Digilent_USB_Device`, **the serial number of board A from step 5** (Vivado may show one more letter at its end), and ends in `if01-port0`.
- **Board B** has two sockets. J13 is the console: `FT232R`. J12 may add `Digilent_USB_Device` entries too, with the serial number of board B. They are not a console.

Open one PuTTY for each, before programming. Put in your two names:

```sh
putty -serial /dev/serial/by-id/NAME_A -sercfg 115200,8,n,1,N -sessionlog captures/putty_a.log &
putty -serial /dev/serial/by-id/NAME_B -sercfg 115200,8,n,1,N -sessionlog captures/putty_b.log &
```

- Both windows stay **blank until step 7**.
- If PuTTY says that the log file exists, choose **Append**. Then nothing from before is lost.
- `Permission denied`: you are not in the group of step 1 yet. Log out and in again.

## 7. Program

Set all four switches of board A to 0, towards the edge of the board. Then:

```sh
./run.sh program
```

It checks the files, finds each board by its FPGA, and programs first A, then B. It must show `PROGRAMMED DONE=1` **twice** and end with `Both boards are programmed`.

PuTTY A then shows this. The waiting line stays until board B is programmed, a few seconds later:

```text
Cleo on an FPGA, functional prototype, not the chip. Board A, build .......

Waiting for board B: is it on, programmed and wired (JB3, JB4, GND)?
Board B answers.

[D00] wiring check, clock switch
  JA1  UART A to B   A to B ok  B to A ok
  ...
[D00] PASS
```

PuTTY B shows its own first line with `Board B`, then `[D00] wiring check, clock switch` and `[D00] PASS`.

| Instead | Do |
|---|---|
| `FAILED` or `No such file` in the list of files | download that file again (step 2). Nothing was programmed |
| `STOPPED: board A was not programmed` | read the `ERROR` line above it. Board B was left alone. Check the cable in J10 and run it again |
| `PROGRAMMED DONE=1` only once | board B failed: read the `ERROR` line, check SW8 and J12, run it again |
| `DONE=0` or `End of startup status: LOW` | power both boards off and on, run it again; then try another USB cable |
| `0 cables fit` | the table of step 5. The line says what was found instead |
| PuTTY A stays on `Waiting for board B` | **power off both boards.** Check wires 1, 2, 13 and 14 at both ends, and the power of board B. Start again at step 5 |
| a wire says `FAIL` | **power off both boards**, fix that wire, start again at step 5 |
| PuTTY A stays blank | click into it and press `v`. Still blank: wrong name, step 6 |

After a power-off the boards are empty again, so step 5 to step 7 are needed each time. Close both PuTTY windows and open them again, with **Append**. The other demos stay locked until D0 passes.

| Light | Meaning | If not |
|---|---|---|
| Board A, LD4 blinks | the clock runs | dark: press RESET, or program again |
| Board A, LD5 on | the other board answers | dark: as for `Waiting for board B` above |
| Board A, LD6 on | the wiring check has passed | dark: read the `FAIL` lines in PuTTY A |
| Board A, LD7 on | a demo runs | |
| Board A, LD0 | green PASS, blue SKIP | red: read the `FAIL` lines in PuTTY A |
| Board B, LD7, LD6, LD5, LD4 | PASS, FAIL, running, the other board answers | LD4 dark: as for LD5 of board A |
| Board B, LD3 to LD0 | demo number | |

The text on board B's display may be upside down, depending on how you look at the board.

## 8. Record

In a second terminal, and leave it running during step 9:

```sh
export VIVADO=/tools/Xilinx/Vivado/2023.2    # your folder
cd ~/JS-PE/fpga
./run.sh record
```

1. Wait for `READY board A` and `READY board B`.
2. The switches still show 0000. Click into PuTTY A and press `r` **once**. This records the wiring check.
3. Wait for two lines `SAVED`, with `d00_a.csv` and `d00_b.csv`, and for both `READY` lines again.

A capture is never replaced: a second run is saved as `d05_a_2.csv`, a third as `d05_a_3.csv`.

| Instead | Do |
|---|---|
| no `READY` after a minute | Ctrl-C, read the last lines of `captures/record_a.log` and `captures/record_b.log`, run it again |
| `board A does not record` | read the `ERROR` line. `no ILA found`: the board is not programmed, step 7 |
| `a cable is busy, looking again` | wait, it tries for 20 seconds; then `busy` in step 5 |

## 9. The demos

Start a video now, if you can. For every demo:

1. Set the switches SW3 to SW0, SW3 on the left. **A demo starts at once, and also at every switch position on the way.** Let the last one end.
2. Wait until **both** boards show `READY` as their last line.
3. Press `r` in PuTTY A once, or BTN0. This is the run that counts, in the files with the highest number.
4. Wait for both `SAVED` lines and both `READY` lines before you touch the switches again.

**Note it** in the table means: press `r` once more, write both results into `captures/notes.txt` with the demo number and the time, and go on with the next demo.

| SW3-SW0 | Demo | Do | You see | If not |
|---|---|---|---|---|
| 0001 | UART | after "Now type", type in PuTTY A; Esc in PuTTY A ends it | your text comes back through both boards | click into PuTTY A first. Then note it |
| 0010 | SWD | nothing | ID 0C001001 and the word CLEO | note it |
| 0011 | hot swap | nothing | five numbered lines, then PASS | note it, with the last numbered line |
| 0100 | SPI display | look at board B's display, photo `captures/photos/d04_oled.jpg` | HELLO FROM CLEO and three more lines | note it, with a photo |
| 0101 | all engines | nothing | 8 rounds, PASS | note it |
| 0110 | I2C, real and emulated | nothing | codec registers, then 25.0 C and 26.5 C | note it, with the last line |
| 0111 | I2C faults | nothing | five faults, each with what the reader did | note it, with the last fault |
| 1000 | audio | headphones in the **black** jack J3, on the table first and not on your ears; music source, if any, in the **blue** jack J7; Esc in PuTTY A ends it | 5 seconds of a 1 kHz tone, then the music | black jack, not green? Then note it: PASS or FAIL, and what you heard |
| 1001 | keyboard | type on the USB keyboard of step 5; Esc on **that** keyboard ends it | the letters on board B's display. No keyboard: SKIP | SKIP with a keyboard: was it plugged in before power? Then note it |
| 1010 | MDIO | nothing | ID registers 001C and C915 | note it |
| 1011 | microSD | nothing | last two bytes 55AA. No card: SKIP | SKIP with a card: note it, with its size and maker |
| 1111 | all, with a table | wait; D1, D8 and D9 do only their automatic part | a line for every demo: PASS or SKIP, no FAIL | note it, with the demos that say FAIL |

1111 needs no captures: its demos follow each other faster than they can be saved, so most are missed.

## 10. Send back

1. Wait for the last `SAVED` line and both `READY` lines. Then stop the recording with Ctrl-C and close both PuTTY windows.
2. Write `captures/notes.txt`:
   - Vivado version and Linux version
   - what you had: headphones, music source, keyboard, microSD card
   - every FAIL with both results, the demo number and the time
   - anything odd
   - no names, addresses or phone numbers
3. Check the captures. It takes about a minute per file:

```sh
cd ~/JS-PE/fpga
python3 tools/check_ila.py -j 4 captures/*.csv | tee captures/check_ila.log
```

Every line should say `PASS`. In 0100 and in 1000 to 1011 only board B's Cleo works, so the files of board A hold almost nothing and the line says `0 clocks` or a few: that is right. If a line says `FAIL`, send it all the same.

4. Pack:

```sh
./run.sh pack
```

This removes user, machine and folder names and cable numbers from the logs, and everything but the picture from the photos. **A phone stores in every photo where and when it was taken and with which phone**, and the results may become public. By hand the same is:

```sh
exiftool -all= -overwrite_original captures/photos/*.jpg
```

5. **Upload `cleo_fpga_results.tgz` to the shared folder link you were given. Keep it under 100 MB. Send the video separately as a link.** Videos hold the place too: run `exiftool -all=` on yours first. `./run.sh pack` leaves videos out and stops if the archive is too large.

`./run.sh pack` prints a `NOTE` for every capture that is missing. Complete, `captures/` holds:

| File | From |
|---|---|
| `d00_a.csv` to `d11_a.csv`, `d00_b.csv` to `d11_b.csv`, and the same as `.vcd` | the recording, 48 files; more with `_2`, `_3` |
| `putty_a.log`, `putty_b.log` | both consoles |
| `list.log`, `program_a.log`, `program_b.log`, `record_a.log`, `record_b.log` | Vivado; earlier runs have their time in the name |
| `check_ila.log` | the check of the captures |
| `notes.txt` | you |
| `photos/wiring_A.jpg`, `photos/wiring_B.jpg`, `photos/d04_oled.jpg` | you |
