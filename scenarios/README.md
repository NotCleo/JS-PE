# scenarios: test benches in YAML

[Root README](../README.md) · [Start-here guide](../template/README.md) · [Format](../docs/spec/scenario_design.md)

- A scenario describes a whole bench in one file: the programs, the pins, the partner device and the expected result.
- The same file runs on the simulator and, where listed, on the RTL. You write no test code.
- The runner rejects a scenario in which two programs want the same engine, pin or memory word.
- Copy the file closest to your case and change it.

## Files

| File | Bench it describes | Programs (engine) | RTL |
|---|---|---|---|
| [uart_echo.yaml](uart_echo.yaml) | a UART that sends and receives at 1 Mbaud | `uart_tx.s` (0), `uart_rx.s` (1) | yes |
| [can_uart.yaml](can_uart.yaml) | CAN at 500 kbit/s and a UART at the same<br>time | `can.s` (0, 1), `uart_tx.s` (2),<br>`uart_rx.s` (3) | yes |
| [i2c_sensor_stretch.yaml](i2c_sensor_stretch.yaml) | an I2C sensor that holds the clock low on<br>the third read | `i2c_tgt.s` (0) | yes |
| [joybus_pad.yaml](joybus_pad.yaml) | a game controller that a console polls ([how it was made](../docs/10_demo_new_protocol.md)) | `joybus_dev.s` (0) | yes |
| [bridge_uart_spi.yaml](bridge_uart_spi.yaml) | a bridge from UART to SPI, without the host | `bridge_uart_spi.s` (0, 1) | yes |
| [fault_campaign_uart.yaml](fault_campaign_uart.yaml) | a UART sender that puts errors in 6 of 24<br>characters | `uart_tx.s` (0), `uart_rx.s` (1) | yes |
| [meter.yaml](meter.yaml) | a meter for the low and high times of a<br>square wave | `meter.s` (0) | yes |
| [uart_monitor.yaml](uart_monitor.yaml) | a listener on both lines of a UART link | `uart_mon.s` (0, 1) | yes |
| [usb_enum.yaml](usb_enum.yaml) | a USB low-speed device that a host detects | `usb_ls.s` (0, 1) | no |

All run at 50 MHz, `usb_enum` at 48 MHz.

## What goes in and what must come out

| File | Pins | Stimulus | Expected traffic |
|---|---|---|---|
| uart_echo | `ui_in[7]` in<br>`uo_out[0]` out | the host sends 6 bytes<br>a partner sends 5 bytes | the 6 bytes on the pad, bit time<br>within 2 %<br>the 5 bytes at the host |
| can_uart | `uio[4]` CAN bus<br>`ui_in[7]`, `uo_out[0]` UART | our frame 0x123 and a node's<br>frame 0x0F8, 8 bytes each<br>16 UART bytes each way,<br>partner 2 % slow | the node gets our frame and<br>acknowledges it<br>we get both frames<br>all UART bytes on both sides |
| i2c_sensor_stretch | `uio[6]` SCL<br>`uio[5]` SDA | a controller reads register 0<br>of address 0x48 four times<br>a fault word asks for a<br>stretch | the four values<br>the third read is held 3 850 to<br>3 950 clocks longer, no other |
| joybus_pad | `uio[7]` data line | the host sends one report of 4 bytes<br>a console sends 0x00, 0x01, 0x02, 0x01 | identify reply 05 00 02<br>the report, twice<br>no answer to 0x02 |
| bridge_uart_spi | `ui_in[7]` UART in<br>`uio[3]` clock, `uio[0]`<br>select, `uio[1]` data | 10 UART bytes, sender 2 % slow | the same 10 bytes as SPI words,<br>mode 0 |
| fault_campaign_uart | jumper<br>`uo_out[0]` to `ui_in[7]` | 24 characters with parity<br>6 faults chosen by seed 2026 | each fault seen once, at its<br>character, as the right error |
| meter | `ui_in[0]` | a square wave, 300 clocks<br>high, 500 low | 300 and 500, each within 1 clock |
| uart_monitor | `ui_in[7]`, `ui_in[6]`,<br>nothing driven | two senders at once, one 2 %<br>fast, one 2 % slow | both conversations, 4 and<br>6 bytes |
| usb_enum | `uio[4]`, `uio[5]` | a host resets and enumerates<br>the device<br>one packet is damaged | the host retries, sets address 7<br>and reads the descriptors |

Every file also demands `clean`: no byte lost in a full queue and no stopped engine. All but one also demand that no instruction was late.

## What each one proves

| File | It shows that |
|---|---|
| uart_echo | the path host, engine, pad works in both directions |
| can_uart | two protocols run side by side in one image without disturbing each other |
| i2c_sensor_stretch | the chip can play a sensor that misbehaves at one chosen moment |
| joybus_pad | a protocol written after the chip was frozen works |
| bridge_uart_spi | two engines pass data on through memory, without the host |
| fault_campaign_uart | a random fault test gives the same result every time |
| meter | pulse times are measured to one clock |
| uart_monitor | the chip can listen without driving a pin |
| usb_enum | a USB device answers in time over the real host link, also after an error |

## Run one

```sh
make scenario S=scenarios/uart_echo.yaml
make scenario S=scenarios/uart_echo.yaml BACKEND=rtl
```

- The first line uses the simulator and takes about a second. The second uses the RTL and takes 5 to 20 seconds, depending on the file.
- Both end with `PASS`. The RTL run compares all output pads with the simulator in every clock.
- `BACKEND=rtl` works for the files with "yes" in the last column of the first table.
- Each `expect` prints one line with what was measured. A wrong value or the time limit gives `FAIL`.
- `BACKEND=board` writes the files for the demo board. Nothing has run on a board, because the chip has not been made.

## Write a new one

1. Copy the closest file and give it a new `name`.
2. List the programs, their engines and their options (`D`).
3. Say who drives each input pin under `gpio`: `rp` for the RP2350, `pmod` for an outside part. Add `:od` for an open-drain line.
4. Add the `stimulus`: `at` is the clock after the start.
5. Add the `expect` list. End it with `clean`.
6. Set `timeout` well above the longest run, and run it on the simulator.
7. Put `rtl` in `backends` and run it there.

| Stimulus | What it does |
|---|---|
| `send` | the host sends bytes (`data`) or a CAN frame (`can`) to an engine |
| `fault` | writes one fault word |
| `campaign` | random faults from a seed |
| `partner` | a device on the pins: `uart`, `can_node`, `i2c_ctrl`, `joybus`, `square`, `wire` (a jumper) or `usb_host` |

| Expect | What it checks |
|---|---|
| `stream`, `events`, `fifo` | what the host receives from an engine: data, event codes, or both in order |
| `pad` with `uart`, `spi` | what is on the wire, read by a separate decoder |
| `decode` | what a decoder in [host/](../host/README.md) makes of the stream |
| `partner` | what the partner device saw |
| `clean` | no `ovr` (lost byte), `late`, `trap` (stopped engine) and others |

- `mask`, `tol`, `within` and `skip` loosen a check. Say why in a comment.
- If the runner says `REJECT`, two programs want the same engine, pin, memory word or CRC unit.
- Tests of the runner: [sw/tests/test_scenario.py](../sw/tests/test_scenario.py). The full format is in the [design note](../docs/spec/scenario_design.md).
- Add the new file to the tables above; `make check` looks for it.
