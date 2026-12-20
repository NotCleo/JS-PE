# Quick start: Cleo on the Arty S7-25

For a Linux PC with Vivado, the board and one micro-USB **data** cable. Two tests, no wires, nothing to build. This bitstream has run on an Arty S7-25: the UART echo and the PWM of the two tests were confirmed ([board results](../../../docs/FPGA_MANUAL_ARTY_S7.md#tested-on-a-board-arty-s7-25)). **[check on your board]** = not recorded in that run. More detail: [full manual](../../../docs/FPGA_MANUAL_ARTY_S7.md).

## 1. Set up the PC (once)

```
sudo apt install picocom
sudo usermod -aG dialout $USER        # then log out of the PC and log in again
cd <Vivado folder>/2023.2/data/xicom/cable_drivers/lin64/install_script/install_drivers
sudo ./install_drivers
```

Download [cleo_arty_s7_25.bit](https://github.com/NotCleo/JS-PE/raw/main/fpga/handover/arty_s7_25/cleo_arty_s7_25.bit). `sha256sum cleo_arty_s7_25.bit` must start with `85855092` and end with `bd6f3f7`.

## 2. Switches, buttons, lights (names printed on the board)

| Name | Meaning |
|---|---|
| SW3 SW2 SW1 SW0 | **ON = lever toward the middle of the board, OFF = toward the edge next to the switches [check on your board: step 3.6]** |
| BTN0 | starts the test chosen by SW1 and SW0. The switches are read **only** at this press |
| RESET | stops everything; press BTN0 to start again |
| **PROG** | **never press it: it erases the design** (if it happens: program again, step 3.4) |
| DONE | on: the FPGA is programmed |
| LD2, LD3 | LD2 blinks about once per second, LD3 is on: the clock runs |
| LD4 | on: a test was started |
| LD5 | on: the chip is ready |
| LD0 | colour LED, green here: test 2. LD1 is not used |

## 3. Connect and program

1. Jumper JP2 (`CK_RST`): no cap across both pins **[check on your board]**. With a cap, opening the terminal can reset the board.
2. SW0 to SW3 all OFF. Plug the USB cable into the board (J10) and straight into the PC, no hub. The POWER light turns on.
3. **Open the terminal first, before programming**, and leave it open:

   ```
   picocom -b 115200 /dev/serial/by-id/usb-Digilent_*if01-port0
   ```

   It prints `Terminal ready`. To quit later: **Ctrl-A, then Ctrl-X**.
4. Vivado: **Open Hardware Manager > Open target > Auto Connect**. Right-click `xc7s25_0` > **Program Device** > choose the `.bit` file, leave "Debug probes file" empty > **Program**. Old lights and text from before this step are not Cleo.
5. Lights: DONE on, LD2 blinks, LD3 on, LD5 on, LD4 off. If picocom has closed, open it again **[check on your board]**.
6. Switch direction: press BTN0. LD4 turns on: the ON / OFF rule above is right. LD4 stays off: move all four levers to the other side, press BTN0 again and, if LD4 is on now, swap ON and OFF on this page.

## 4. Test 1: UART echo (SW3, SW2, SW1, SW0 all OFF)

Click into the picocom window, press **BTN0**. LD4 is on and this line appears, once per press:

```
Cleo FPGA echo
```

Type `hello`: each letter appears once. The chip sent it back; picocom itself does not show what you type.

## 5. Test 2: PWM fade (SW3 OFF, SW2 OFF, SW1 ON, SW0 ON)

Set the switches, press **BTN0**. **LD0** glows green, brighter and dimmer, about 2.3 s per cycle. The terminal stays silent in this test.

## 6. Problems

| You see | Do |
|---|---|
| no `if01-port0` in `/dev/serial/by-id/` | use a data cable, not a charging cable; replug |
| `Permission denied` in picocom | log out and in after the `usermod` line |
| Vivado finds no target | run `install_drivers` again, then replug |
| no greeting | press BTN0 with picocom open; SW0 to SW3 OFF; 115200 |

## 7. Results

Please send them with the [result form](https://github.com/NotCleo/JS-PE/issues/new?template=fpga_result.md), with a photo of the board.

| # | Check | Expected | Seen | OK? |
|---|---|---|---|---|
| 1 | Lights after programming | DONE, LD3, LD5 on; LD2 blinks; LD4 off | | |
| 2 | Switch ON direction (step 3.6) | lever toward the middle of the board | | |
| 3 | picocom stays open while Vivado programs | yes | | |
| 4 | Test 1, BTN0 | `Cleo FPGA echo`, LD4 on | | |
| 5 | Test 1, type 20 characters | each one comes back once | | |
| 6 | Test 2, LD0 | green, fades, about 2.3 s per cycle | | |
