# scenarios: test benches in YAML

[Root README](../README.md) · [Start-here guide](../template/README.md) · [Format](../docs/spec/scenario_design.md)

- A scenario describes a whole bench in one file: the programs, the pins, the partner device and the expected result.
- The same file runs on the simulator and, where listed, on the RTL. You write no test code.
- The runner rejects a scenario in which two programs want the same engine, pin or memory word.
- Copy the file closest to your case and change it.

## Files

| File | Bench it describes | Programs | RTL |
|---|---|---|---|
| [uart_echo.yaml](uart_echo.yaml) | a UART that sends and receives at 1 Mbaud | `uart_tx.s`, `uart_rx.s` | yes |
| [can_uart.yaml](can_uart.yaml) | CAN at 500 kbit/s and a UART at the same time | `can.s`, `uart_tx.s`, `uart_rx.s` | yes |
| [i2c_sensor_stretch.yaml](i2c_sensor_stretch.yaml) | an I2C sensor that holds the clock low on the third read | `i2c_tgt.s` | yes |
| [bridge_uart_spi.yaml](bridge_uart_spi.yaml) | a bridge from UART to SPI, without the host | `bridge_uart_spi.s` | no |
| [fault_campaign_uart.yaml](fault_campaign_uart.yaml) | a UART sender that puts errors in 6 of 24 characters | `uart_tx.s`, `uart_rx.s` | no |
| [meter.yaml](meter.yaml) | a meter for the low and high times of a square wave | `meter.s` | no |
| [uart_monitor.yaml](uart_monitor.yaml) | a listener on both lines of a UART link | `uart_mon.s` | no |
| [usb_enum.yaml](usb_enum.yaml) | a USB low-speed device that a host detects | `usb_ls.s` | no |

## Run one

```sh
make scenario S=scenarios/uart_echo.yaml
make scenario S=scenarios/uart_echo.yaml BACKEND=rtl
```

- The first line uses the simulator and takes about a second. The second uses the RTL and takes about 6 seconds.
- Both end with `PASS`. The RTL run compares all output pads with the simulator in every clock.
- `BACKEND=rtl` works for the files with "yes" in the last column.
- The files also list `board` as a place to run. Nothing has run on a board, because the chip has not been made.
