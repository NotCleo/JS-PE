# Run Cleo on a Nexys Video (Linux, Vivado 2023.2)

[What this is](https://github.com/NotCleo/JS-PE/blob/main/fpga/README.md): two Cleos in one FPGA that talk to each other and to the parts of the board. A working prototype, not the chip.

| You are | Read |
|---|---|
| connected over SSH to the machine that has the board | [part 1](#1-over-ssh): one zip file, one command, one zip file back |
| sitting at the board | [part 2](#2-at-the-board): the same script, in Vivado's window |

## 1. Over SSH

Needed: the board is switched on and its `PROG` socket is connected to a Linux machine with Vivado 2023.2. Nobody has to touch it. Switches, buttons, screen and sound do not matter.

### 1.1 Copy and unzip

Download `cleo-nexys-remote.zip` from the release page. If the machine in the lab has no internet, copy it there:

```sh
scp cleo-nexys-remote.zip <user>@<machine>:
```

Then on that machine, in a path **without spaces**:

```sh
unzip cleo-nexys-remote.zip
cd cleo-nexys-remote
```

| File | What |
|---|---|
| `run.tcl` | the script |
| `cleo.bit` | the design for the FPGA |
| `cleo.ltx` | names and places of the recorded signals; without it Vivado cannot record |
| `SHA256SUMS` | checksums, the script looks at them first |
| `README.txt` | these steps in short |

### 1.2 Run

`/tools/Xilinx` is where Vivado is; it may be `/opt/Xilinx` there.

```sh
source /tools/Xilinx/Vivado/2023.2/settings64.sh
vivado -mode batch -nojournal -source run.tcl
```

- No window, no display, nothing to type. We expect 3 to 5 minutes; this version has not been timed on a board yet.
- If the connection may drop, type `tmux` first. After a drop, `tmux attach` brings the screen back.

### 1.3 What you see

Vivado prints its own lines in between. The script's lines start with `CLEO:`, and what the board says is indented:

```text
CLEO: checksums are right: run.tcl, cleo.bit, cleo.ltx, README.txt
CLEO: JTAG cables on this machine:
    210276XXXXXX  xc7a200t
CLEO: using 210276XXXXXX, xc7a200t_0
CLEO: programming the FPGA, about 10 seconds
CLEO: build 00XXXXXX; first run: the self-test that starts by itself after programming
  [D00] self-test: wires, clocks, parts
  UART A to B   A to B ok  B to A ok
  ...
  [D00] PASS
CLEO: demo 0 of 12
  ...
CLEO: all demos in a row (D15), 1 of 3
  ...
CLEO: soak: D3 for 60 seconds; what it says goes only into console.txt
```

| Run | What | Recorded |
|---|---|---|
| `first` | the self-test that starts by itself after programming | yes |
| `single` | every demo on its own, and the middle of the tone of D8 once more | yes |
| `D15 1` to `D15 3` | all demos in a row, three times | no |
| `soak` | D3, the hot swap, again and again for 60 seconds | the first round that fails |

At the end comes one table with every run. This is what we expect:

```text
  Run     Demo Name            Result   Files  Why
  first   D0   self-test       PASS     4      ten wires both ways, both clocks, both chip IDs; the codec and the Ethernet chip answer
  ...
  single  D4   display, SPI    PASS     4      the chip sent the set-up and four lines of text over SPI to the end; a display cannot answer; not seen: remote run
  ...
  single  D8   audio, I2S      PASS     4      the codec took and gave back all 20 settings and kept sending during 0.4 s of tone; not heard: remote run
  single  D9   PS/2 keyboard   SKIP     4      Cleo B: the converter of the board took the command, no keyboard answers: skipped
  ...
  single  D11  microSD         SKIP     4      Cleo B: no card answers: skipped
  ...
  soak    D3   hot swap        PASS     0      ... rounds in 60 s, 0 failed

CLEO: build ID read from the FPGA: 00XXXXXX
CLEO: SHA-256 of cleo.bit: ...
CLEO: the file to send back: .../cleo-nexys-remote/results.zip (... MB)
```

`FAIL` is a result too. Send the file, do not repeat until it passes. Please also write whether a USB keyboard was plugged into the board.

### 1.4 Send back

Copy `results.zip` to your PC and upload it to the shared folder link that you were given:

```sh
scp <user>@<machine>:cleo-nexys-remote/results.zip .
```

- It is smaller than 100 MB; the script refuses to make a larger one.
- The script has taken the names of user, machine, network and cable out of it.
- It writes only into its own folder. Vivado itself keeps settings in `~/.Xilinx` and short-lived files in `/tmp`.

| In `results/` | What |
|---|---|
| `results.txt` | the table, the build ID and the checksum of `cleo.bit` |
| `console.txt` | all that the demos said |
| `demoNN_a.*`, `demoNN_b.*` | what Cleo A and Cleo B did in demo NN: `.csv` and `.vcd` |
| `first_demo00_*`, `demo08_mid_b.*` | the first self-test; the middle of the tone |
| `vivado.log` | Vivado's messages |

### 1.5 If it stops

The last lines then say `CLEO: STOPPED:` and why. What there is so far is still in `results.zip`; please send that too. Starting again is always safe: the earlier results stay as `results_old_1`.

| It says | Do |
|---|---|
| `no xc7a200t found: there is no JTAG cable at all` | `lsusb \| grep 0403:6010` must print a line. No line: the board is off or not connected, ask the lab. A line: the cable drivers of Vivado are missing, [see 2.2](#22-the-cable-driver-once-per-pc) |
| `... cannot be opened` | another Vivado has the cable, perhaps another user's. Look with `ps aux \| grep -i vivado`, ask them to close their Hardware Manager |
| `2 boards with an xc7a200t found` | add the serial number from the list: `vivado -mode batch -nojournal -source run.tcl -tclargs 210276XXXXXX` |
| `hw_server does not start`, `port 3121 ... is taken` | `ss -ltnp \| grep 3121` shows who has the port |
| `programming failed` | the 12 V supply of the board, ask the lab |
| `no ILA found`, `the connection to the FPGA is gone` | run it once more, send both zip files |
| `demo N did not end` | send `results.zip`, then run it once more |
| `is damaged`, `is missing` | download and unzip again |

Exit code: 0 all demos ran and none failed, 1 a demo failed, 2 it stopped.

## 2. At the board

### 2.1 The board

Take a USB keyboard, headphones and an empty or formatted microSD card if you have them. Without them those demos say `SKIP`, and the sound test says `PASS` although nobody heard it. With the power **off**:

1. **Jumper JP4**, four pins, next to the PROG button: on the **two middle pins**, printed `JTAG`.
2. Keyboard into the large USB socket **J15** (`USB HOST`), headphones into the **black** socket **J3**, microSD card into its slot. Leave the headphones on the table: the tone may be loud.
3. 12 V supply into **J21**.
4. USB cable from the PC into **J12**, printed `PROG`. Not J13.
5. Power switch **SW8** on. The light **LD16** must come on.

### 2.2 The cable driver, once per PC

```sh
lsusb | grep 0403:6010
```

One line must appear. No line: another cable (some only charge), another USB socket of the PC, SW8. Vivado does not install its cable driver on Linux by itself. If no board was ever used with this PC:

```sh
cd /tools/Xilinx/Vivado/2023.2/data/xicom/cable_drivers/lin64/install_script/install_drivers
sudo ./install_drivers
```

Then pull the USB cable out of J12 and plug it in again.

### 2.3 Run the script

1. Unzip `cleo-nexys-remote.zip` into a folder, for example `~/cleo` (no spaces in the path).
2. Start Vivado, then **Tools → Run Tcl Script**, and choose `run.tcl` in that folder.
3. Watch the **Tcl Console** at the bottom. The board's display shows the same demo number.
4. At demo 4 look at the display: it must say `HELLO FROM CLEO`. Take a photo.
5. At the end come the table and the place of `results.zip`. Send it as in [1.4](#14-send-back); [1.5](#15-if-it-stops) helps if it stops. With two boards, type `set cleo_serial 210276XXXXXX` in the Tcl Console before step 2.

If you can, film the board and the screen while it runs, and send the video as a separate link. Photos carry place and time; remove them with `exiftool -all= -overwrite_original *.jpg` (`sudo apt install libimage-exiftool-perl`). Also tell us whether you heard the tone.

### 2.4 What the demos show

| Demo | You see |
|---|---|
| D0 self-test | `ok` for every wire, `ID 4A10` from both Cleos, `audio codec ... answers`, `Ethernet PHY ... answers` |
| D1 UART | `Cleo says hello, both ways` |
| D2 SWD debugger | `DPIDR reads 0C001001` and the word `CLEO` |
| D3 hot swap | programs are replaced while others run, then `PASS` |
| D4 SPI display | on the board's display `HELLO FROM CLEO` and `SPI AT 6.25 MHZ` |
| D5 all engines | `8 rounds`, four protocols at the same time in one Cleo |
| D6 I2C registers | the real audio chip at `3B`, then `25.0 C` and `26.5 C` from Cleo A as a sensor |
| D7 I2C faults | five faults and how the reader gets out of each |
| D8 audio | `took all 20 settings`. In the headphones a short 1 kHz tone (black socket, not the green one) |
| D9 keyboard | `keyboard ID AB 83`; `SKIP` without a keyboard |
| D10 MDIO | `ID 001C C915` from the real Ethernet chip |
| D11 microSD | `CRC-16 good`; `SKIP` without a card |
| D12 long hot swap | as D3, then 1000 words of text while I2C and Joybus go on |

**Lights:** LD7 pass, LD6 fail, both skip, LD5 running, LD4 clocks good, LD3 to LD0 the demo number in binary.

### 2.5 Play with it

- **By hand:** set SW3 to SW0 to the demo number in binary (SW3 is the 8) and press the middle button **BTNC**. 1111 runs all. CPU RESET starts again with the self-test. Without the script the first self-test starts 15 seconds after programming, or at once with BTNC. While the script runs, switches and BTNC are ignored.
- **From the Tcl Console**, after the script has run:

```tcl
cleo_demo 3
cleo_demo 1
cleo_say "hello from the keyboard"
cleo_esc
cleo_watch 60
```

- `cleo_demo` starts a demo and prints its text. Demo 1 waits for typing: `cleo_say` sends a text through both Cleos and back, `cleo_esc` ends it. `cleo_watch 60` prints for 60 seconds what comes from the board. In demo 9 you type on the USB keyboard, and its Esc key ends the demo.
- If you closed Vivado in between: type `set cleo_no_run 1` in the Tcl Console and run `run.tcl` again. Then only the commands are loaded.
- The design is gone when the board is switched off. Run the script again, or program `cleo.bit` with `cleo.ltx` by hand in the Hardware Manager.

### 2.6 See the design

`cleo_nexys.xpr.zip` from the release page is the Vivado project. Unzip it, then **File → Project → Open**, `cleo_nexys.xpr`, and a double click on **Sources → cleo_nexys_wrapper → cleo_nexys**. The blocks `cleo_a` and `cleo_b` are the chips, `host_a` and `host_b` play the microcontrollers beside them.

- Vivado may say that the output products are not generated. That is right: AMD's generated files may not be passed on.
- **Do not press Generate Bitstream.** It takes about 15 minutes, and the results then no longer belong to our files.

### 2.7 Optional: the text in PuTTY

The same text comes out of the socket **J13** (`UART`), and you can type there. With one cable, after the script:

1. In Vivado: right click on `localhost` in the Hardware window → **Close Server**.
2. Move the cable from J12 to J13. The board keeps its design as long as it has its 12 V.
3. `sudo apt install putty`, then:

```sh
sudo putty -serial /dev/ttyUSB0 -sercfg 115200,8,n,1,N
```

Press CPU RESET: the self-test starts again and its text appears. If `/dev/ttyUSB0` does not exist, `ls /dev/serial/by-id/` shows the name; it contains `FT232R`.
