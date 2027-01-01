# Steps at the board (Ubuntu, Vivado 2023.2)

[What this is](https://github.com/NotCleo/JS-PE/blob/main/fpga/README.md): two Cleos on one Nexys Video that talk to each other and to the parts of the board. A working prototype, not the chip.

**In short:** jumper, 12 V, one USB cable, open the project, run one script, wait about 10 minutes, send one zip file.

## 1. You need

- The Nexys Video board and its 12 V supply.
- One micro-USB cable that carries data. Some only charge.
- A PC with Ubuntu and Vivado 2023.2.
- Nothing else. **If you have them:** a USB keyboard, headphones with a 3.5 mm plug, an empty or formatted microSD card. Without them those demos say `SKIP`, and the sound test says `PASS` although nobody heard it.

Download these from the release page into one new folder, for example `~/cleo` (a path **without spaces**):

| File | What |
|---|---|
| `cleo_nexys.xpr.zip` | the Vivado project |
| `cleo_nexys.bit`, `cleo_nexys.ltx` | the design for the FPGA and its signal names |
| `capture.tcl` | the script that does everything |
| `SHA256SUMS` | checksums |

Then in a terminal:

```sh
cd ~/cleo
sha256sum -c --ignore-missing SHA256SUMS
unzip cleo_nexys.xpr.zip
```

Every line must say `OK`. If one says `FAILED`, download that file again.

## 2. The board

The names are printed on the board. Do these in this order, with the power **off**:

1. **Jumper JP4**, four pins, next to the PROG button: put it on the **two middle pins**, printed `JTAG`.
2. Keyboard into the large USB socket **J15** (`USB HOST`), headphones into the **black** socket **J3**, microSD card into its slot, if you have them. Leave the headphones on the table: the tone may be loud.
3. 12 V supply into **J21**.
4. USB cable from the PC into **J12**, printed `PROG`. Not J13.
5. Power switch **SW8** on. The light **LD16** must come on.

| If not | Do |
|---|---|
| LD16 stays dark | 12 V supply plugged into the wall and into J21? SW8 on? |
| a demo picture or other lights appear | an old design in the board's memory: JP4 is not on the two middle pins |

## 3. The cable driver, once per PC

Look whether Ubuntu sees the board:

```sh
lsusb | grep 0403:6010
```

One line must appear. No line: another cable, another USB socket of the PC, SW8.

Vivado does not install its cable driver on Linux by itself. If you have never used a board with this PC, do it now. `/tools/Xilinx` is where your Vivado is; yours may be `/opt/Xilinx`:

```sh
cd /tools/Xilinx/Vivado/2023.2/data/xicom/cable_drivers/lin64/install_script/install_drivers
sudo ./install_drivers
```

Then pull the USB cable out of J12 and plug it in again.

## 4. Open the project

1. Start Vivado. **File → Project → Open**, choose `~/cleo/cleo_nexys/cleo_nexys.xpr`.
2. To see the design, open **Sources → cleo_nexys_wrapper → cleo_nexys** with a double click. The two blocks `cleo_a` and `cleo_b` are the chips, `host_a` and `host_b` play the microcontrollers beside them.

- Vivado may say that the output products are not generated. That is right: AMD's generated files may not be passed on. The ready `.bit` is in the folder, so you need not build anything.
- **Do not press Generate Bitstream.** It takes about 15 minutes, and the results then no longer belong to our files.

## 5. Program the board

The script of step 6 does this by itself. By hand, to see that the cable works:

1. **Flow Navigator → Open Hardware Manager**, then **Open target → Auto Connect**. `xc7a200t_0` must appear.
2. **Program device → xc7a200t_0**. Bitstream file: `cleo_nexys.bit`. Debug probes file: `cleo_nexys.ltx`. **Program**.
3. After about 10 seconds the light `DONE` is on, LD4 to LD7 show the state of the demo, and the small display says `SELF-TEST` and then `PASS`.

The design is gone when the board is switched off. Then program it again.

| If not | Do |
|---|---|
| no target | step 3, and close other Vivado windows |
| another part than `xc7a200t` | this is another board, our files do not fit. Stop and tell us |
| `End of startup status: LOW` | board off, 5 seconds, on, again |

## 6. Run the script

1. **Tools → Run Tcl Script**, choose `capture.tcl` in `~/cleo`.
2. Watch the **Tcl Console** at the bottom. It shows what the demos say, one after the other, and the board's display shows the same number.
3. At demo 4 look at the display: it must say `HELLO FROM CLEO`. Take a photo.
4. After about 5 minutes: `CLEO: the files to send back are in ...zip`. **From here on nothing can be lost.**
5. Then the PC compares what the two Cleos did with the reference simulator. This takes 5 to 10 minutes more, and the zip file is written again with the answer. You may press **Cancel**; the first zip file is complete without it.

Messages that start with `CLEO STOPPED` say what is wrong and what to do. Then run the script again; it starts from the beginning and uses a new folder.

If you can, film the board and the screen while it runs.

## 7. What the demos show

| Demo | You see | If not |
|---|---|---|
| D0 self-test | `ok` for every wire, `ID 4A10` from both Cleos, `audio codec ... answers`, `Ethernet PHY ... answers` | run the script again, send both zip files |
| D1 UART | `Cleo says hello, both ways` | |
| D2 SWD debugger | `DPIDR reads 0C001001` and the word `CLEO` | |
| D3 hot swap | programs are replaced while others run, then `PASS` | |
| D4 SPI display | on the board's display `HELLO FROM CLEO` and `SPI AT 6.25 MHZ` | photo of the display |
| D5 all engines | `8 rounds`, four protocols at the same time in one Cleo | |
| D6 I2C registers | the real audio chip at `3B`, then `25.0 C` and `26.5 C` from Cleo A as a sensor | |
| D7 I2C faults | five faults and how the reader gets out of each | |
| D8 audio | `took all 20 settings`. In the headphones 5 seconds of a 1 kHz tone | black socket, not the green one? |
| D9 keyboard | `keyboard ID AB 83`; `SKIP` without a keyboard | keyboard plugged in before power? |
| D10 MDIO | `ID 001C C915` from the real Ethernet chip | |
| D11 microSD | `CRC-16 good`; `SKIP` without a card | send the card's make and size |

`FAIL` is a result too. Do not repeat until it passes: send the zip file.

**Lights:** LD7 pass, LD6 fail, both skip, LD5 running, LD4 clocks good, LD3 to LD0 the demo number in binary.

**By hand, without the script:** set SW3 to SW0 to the demo number in binary (SW3 is the 8) and press the middle button **BTNC**. 1111 runs all. CPU RESET starts again with the self-test.

**From the Tcl Console**, after the script has run:

```tcl
cleo_demo 3
cleo_demo 1
cleo_say "hello from the keyboard"
cleo_esc
cleo_watch 60
```

`cleo_demo` starts a demo and prints its text. Demo 1 waits for typing: `cleo_say` sends a text through both Cleos and back, `cleo_esc` ends it. `cleo_watch 60` prints for 60 seconds what comes from the board, for example when you use the buttons. In demo 9 you type on the USB keyboard, and its Esc key ends the demo.

If you closed Vivado in between: open the Tcl Console, type `set cleo_no_run 1`, run `capture.tcl` again, and only the commands are loaded.

## 8. Optional: the text in PuTTY

The same text comes out of the socket **J13** (`UART`), and you can type there. With one cable, do this after step 6:

1. In Vivado: right click on `localhost` in the Hardware window → **Close Server**.
2. Move the cable from J12 to J13. The board keeps its design as long as it has its 12 V.
3. `sudo apt install putty`, then:

```sh
sudo putty -serial /dev/ttyUSB0 -sercfg 115200,8,n,1,N
```

Press the button CPU RESET: the self-test starts again and its text appears. Keys go to demo 1. If `/dev/ttyUSB0` does not exist, `ls /dev/serial/by-id/` shows the name; it contains `FT232R`.

## 9. Send back

1. **`cleo_captures_<date>.zip`** from `~/cleo`: upload it to the shared folder link that you were given. It is smaller than 100 MB; the script checks that.
2. **The video as a separate link**, not inside the zip file.
3. Photos: a phone writes the place and the time into them. Remove that first:

```sh
sudo apt install libimage-exiftool-perl
exiftool -all= -overwrite_original *.jpg
```

4. Three lines of text: which of keyboard, headphones and card you had, whether you heard the tone, and anything odd.

The script has taken the names of user, computer, folders and cable out of the files.
