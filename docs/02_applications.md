# Applications

How to use Cleo as a sensor, as a bus controller, as a monitor, as a bridge and as a fault injector, and how to run each case in CI.

The two uses the competition describes come first. Every result is a simulation; nothing has been run on hardware.

- [1. Overview](#1-overview)
- [2. Sensor emulation: Cleo as an I2C sensor](#2-sensor-emulation-cleo-as-an-i2c-sensor)
- [3. Controller in a system: UART, SPI or I2C, reloaded as needed](#3-controller-in-a-system-uart-spi-or-i2c-reloaded-as-needed)
- [4. Driver and firmware test for other devices](#4-driver-and-firmware-test-for-other-devices)
- [5. Bus monitor](#5-bus-monitor)
- [6. Protocol bridge](#6-protocol-bridge)
- [7. Fault and robustness testing](#7-fault-and-robustness-testing)
- [8. Scenario files in CI](#8-scenario-files-in-ci)

## 1. Overview

| Application | What it does | Program or scenario | Test | Wiring | Diagram |
|---|---|---|---|---|---|
| [Sensor emulation](#2-sensor-emulation-cleo-as-an-i2c-sensor) | acts as an I2C sensor and stretches the clock on one chosen read | [i2c_tgt.s](spec/programs/i2c_tgt.s) with `FAULTS=1`; [i2c_sensor_stretch.yaml](../scenarios/i2c_sensor_stretch.yaml) | [ISS](../sw/tests/test_usecases.py), [RTL](../test/test_usecases.py) `test_a1_sensor_stretches_one_read` | [use_sensor](07_wiring.md#wire-use_sensor) | [sensor_emulation](../diagrams/02_applications/sensor_emulation.light.svg) |
| [Controller reload](#3-controller-in-a-system-uart-spi-or-i2c-reloaded-as-needed) | controls a UART, an SPI and an I2C device in turn, with a new program each time and no reset | [uart_tx.s](spec/programs/uart_tx.s), [spi_ctrl.s](spec/programs/spi_ctrl.s), [i2c_ctrl.s](spec/programs/i2c_ctrl.s) | [ISS](../sw/tests/test_usecases.py), [RTL](../test/test_usecases.py) `test_a2_controller_reload` | [use_reload](07_wiring.md#wire-use_reload) | [controller_reload](../diagrams/02_applications/controller_reload.light.svg) |
| [Driver test](#4-driver-and-firmware-test-for-other-devices) | plays the device a driver expects: sensor, flash, modem, CAN node, keyboard | [spi_flash.s](spec/programs/spi_flash.s), [can2b.s](spec/programs/can2b.s), [usb_ls.s](spec/programs/usb_ls.s), [usb_enum.yaml](../scenarios/usb_enum.yaml) | [SPI](../test/test_spi_family.py), [I2C](../test/test_i2c_family.py), [CAN](../test/test_can_family.py), [USB](../test/test_usb_ls.py) | as the protocol | [driver_test](../diagrams/02_applications/driver_test.light.svg) |
| [Bus monitor](#5-bus-monitor) | listens on a live bus and never drives a pad | [i2c_mon.s](spec/programs/i2c_mon.s), [spi_mon.s](spec/programs/spi_mon.s), [uart_mon.s](spec/programs/uart_mon.s), [usb_sniff.s](spec/programs/usb_sniff.s); [uart_monitor.yaml](../scenarios/uart_monitor.yaml) | [I2C](../sw/tests/test_i2c_mon.py), [SPI](../sw/tests/test_spi_mon.py), [UART](../sw/tests/test_uart_mon.py), [USB](../sw/tests/test_usb_sniff.py) | bus lines to the input pads | [bus_monitor](../diagrams/02_applications/bus_monitor.light.svg) |
| [Protocol bridge](#6-protocol-bridge) | turns one bus into another inside the chip | [bridge_uart_spi.s](spec/programs/bridge_uart_spi.s), [bridge_i2c_uart.s](spec/programs/bridge_i2c_uart.s); [bridge_uart_spi.yaml](../scenarios/bridge_uart_spi.yaml) | [ISS](../sw/tests/test_bridge.py), [RTL](../test/test_bridge.py) | as the two protocols | [protocol_bridge](../diagrams/02_applications/protocol_bridge.light.svg) |
| [Fault injection](#7-fault-and-robustness-testing) | wrong parity, CRC errors, NACK, a held bus, at a chosen byte | `FAULTS=1` in uart_tx.s, i2c_tgt.s, spi_tgt.s, can.s; [fault_campaign_uart.yaml](../scenarios/fault_campaign_uart.yaml) | [ISS](../sw/tests/test_faults.py), [RTL](../test/test_fault.py) | as the protocol | [fault_testing](../diagrams/02_applications/fault_testing.light.svg) |
| [Hardware in the loop, in CI](#8-scenario-files-in-ci) | one YAML file per test, on the simulator, the RTL and later the board | [scenarios/](../scenarios) with [host/scenario.py](../host/scenario.py) | [RTL](../test/test_scenario.py) | named in the file | [hil_ci](../diagrams/02_applications/hil_ci.light.svg) |

## 2. Sensor emulation: Cleo as an I2C sensor

The first use the competition describes: Cleo stands in for a sensor and stretches the clock on one chosen read, to see how the driver copes.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/02_applications/sensor_emulation.dark.svg">
  <img alt="Sensor emulation: Cleo is the I2C sensor and stretches one chosen read" src="../diagrams/02_applications/sensor_emulation.light.svg">
</picture>

*Sensor emulation: Cleo is the I2C sensor and stretches one chosen read.*

- Program: i2c_tgt.s with -D FAULTS=1 and -D `ADDR=<sensor address>`; for a full register map without the stretch option, i2c_regs.s.
- Queue the values the sensor should report, one byte per read (host/jspe.py send()).
- Choose the read and the time: write one fault word (type 2, position 3k - 1 for read k, length in steps of 16 clk) before the driver starts.
- Run the driver: only read k sees the long SCL low; the other reads keep their normal timing.
- Read back what the driver sent and compare with what it should have done; repeat with other reads, times and faults (NACK, ignored address, SDA held low).
- Shown by: scenarios/i2c_sensor_stretch.yaml, test_sensor_stretches_only_read_k and four more in sw/tests/test_usecases.py (ISS), test_a1_sensor_stretches_one_read in test/test_usecases.py (RTL).
- Example setup: the real driver under test.

## 3. Controller in a system: UART, SPI or I2C, reloaded as needed

The second use the competition describes: Cleo is the controller for real devices, and a new program is loaded when another protocol is needed.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/02_applications/controller_reload.dark.svg">
  <img alt="Controller in a system: a new program for each protocol, no reset" src="../diagrams/02_applications/controller_reload.light.svg">
</picture>

*Controller in a system: a new program for each protocol, no reset.*

- Wire all three devices once: they use different pads (UART uo_out[0] and ui_in[7], SPI uio[0] to uio[3], I2C uio[5] and uio[6]).
- Assemble one image per protocol on the PC and copy them to the RP2350 with host/jspe.py.
- Call load() when another protocol is needed: it stops the old program, takes it off the pins and starts the new one. No reset and no power cycle.
- Put a pull-up on CS and on SCL and SDA: uio pads are released between two programs.
- To keep one protocol running while another engine changes its program, call load(path, keep=True): [hot-swap demo](11_demo_hotswap.md).
- Shown by: test_controller_reload_without_reset (five orders), test_reload_puts_no_break_on_the_uart_line and test_keep_leaves_other_engines_running in sw/tests/test_usecases.py (ISS), test_a2_controller_reload in test/test_usecases.py (RTL).
- Example setup: the real devices.

## 4. Driver and firmware test for other devices

The same idea as in [section 2](#2-sensor-emulation-cleo-as-an-i2c-sensor), for other peripherals.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/02_applications/driver_test.dark.svg">
  <img alt="Testing a driver or firmware with Cleo as the device" src="../diagrams/02_applications/driver_test.light.svg">
</picture>

*Testing a driver or firmware with Cleo as the device.*

- I2C sensor: load i2c_tgt.s, or i2c_regs.s for a register map, at the sensor's address; the script sets the register values; check that the driver reads the right registers and converts the values.
- SPI flash: load spi_flash.s with its array in Cleo's memory; check the driver's command sequence (read, page program, erase, status polling).
- UART modem or GPS: load uart_tx.s and uart_rx.s; the script answers AT commands or streams NMEA sentences; check parsing and timeouts.
- CAN node: load can2b.s; the script sends and answers frames; check the driver's filters, retries and error handling.
- USB HID: load usb_ls.s; the RP2350 builds the descriptors and reports; check enumeration and report handling on the host.
- Shown by, against bus models: test_sf9_flash_with_controller, test_i2c_if8_register_map, test_f1_node and test_u1_control_read (RTL), test_usb_enum_keyboard (ISS). Example setup: a real driver under test.
- Done in simulation with stock Linux drivers and OpenOCD: the [driver bench](09_driver_bench.md) gives each driver one fault at a time and records what it does.

## 5. Bus monitor

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/02_applications/bus_monitor.dark.svg">
  <img alt="Bus monitor: Cleo listens and never drives" src="../diagrams/02_applications/bus_monitor.light.svg">
</picture>

*Bus monitor: Cleo listens and never drives.*

- Pick the program for the bus: i2c_mon.s, spi_mon.s (MOSI and MISO on two engines), uart_mon.s (both directions on two engines), usb_sniff.s, or can2b.s with LISTEN=1 (FD=1 for a CAN FD monitor).
- Wire the bus lines to the input pads named in the program header.
- The image sets no pad enable, so Cleo cannot drive any pad: it is safe on a live bus (docs/spec/pins.md 3.8).
- Read bytes and events from the engine's stream; host/monitor.py splits and decodes them.
- uart_mon.s with TS=1 or TS=2 adds timestamps; i2c_mon.s reports long SCL low phases (clock stretching).
- Shown by: sw/tests/test_i2c_mon.py, test_spi_mon.py, test_uart_mon.py, test_usb_sniff.py (ISS), test_f4_listen_fd (RTL), scenarios/uart_monitor.yaml. Example setup: a real bus.

## 6. Protocol bridge

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/02_applications/protocol_bridge.dark.svg">
  <img alt="Protocol bridge: two engines, the data never passes through the host" src="../diagrams/02_applications/protocol_bridge.light.svg">
</picture>

*Protocol bridge: two engines, the data never passes through the host.*

- Use it when two parts speak different buses and you do not want a CPU in between: the RP2350 only loads the image and reads error events.
- bridge_uart_spi.s: a UART stream (E1) becomes SPI writes (E0), buffered in a 32-slot ring in program memory (words 480–511).
- bridge_i2c_uart.s: an I2C controller writes to Cleo's target address (E0) and every byte goes out on UART TX (E1) through a one-word mailbox; SCL stretching is the back-pressure.
- Pick the rates so the output side keeps up: the program headers give the sustained limits and when the first byte is dropped.
- host/examples/bridge.py shows both; scenarios/bridge_uart_spi.yaml runs the UART → SPI bridge.
- Shown by: test_br1_uart_spi and test_br2_i2c_uart in test/test_bridge.py (RTL), sw/tests/test_bridge.py (ISS). Example setup: real parts on both sides.

## 7. Fault and robustness testing

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/02_applications/fault_testing.dark.svg">
  <img alt="Fault and robustness testing with -D FAULTS=1" src="../diagrams/02_applications/fault_testing.light.svg">
</picture>

*Fault and robustness testing with -D FAULTS=1.*

- Build the device program with -D FAULTS=1: uart_tx.s, i2c_tgt.s, spi_tgt.s or can.s. Each engine gets one fault word at FAULT_W + engine.
- Arm a fault between transactions: TYPE, the byte POS it hits and ARG; the program clears the word once the fault fired.
- Corrupted bits: a wrong parity or stop bit or a break (uart_tx), an XOR mask or a bit slip on a response byte (spi_tgt), a CRC error (can).
- Bus faults: NACK, longer SCL stretch, an ignored address, SDA held low (i2c_tgt); hot-unplug by setting a pad's enable to 0.
- Repeatable campaigns: host/fault.py with a seed; scenarios/fault_campaign_uart.yaml expects every fault to show up exactly once.
- Shown by: test_fi1_uart_faults_lockstep in test/test_fault.py (RTL), sw/tests/test_faults.py (ISS). Example setup: a real receiver.

## 8. Scenario files in CI

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/02_applications/hil_ci.dark.svg">
  <img alt="Scenario files: one YAML, run on ISS and RTL in CI, board plan ready" src="../diagrams/02_applications/hil_ci.light.svg">
</picture>

*Scenario files: one YAML, run on ISS and RTL in CI, board plan ready.*

- Write one YAML per test: programs and -D options, engines, the pins the RP2350 or a Pmod drives, stimulus (host writes, faults, a seeded campaign, partner models) and what to expect.
- The runner rejects a broken setup before loading anything, for example a pad with two owners or a clock mismatch.
- make scenario `S=scenarios/<name>.yaml` runs it on the ISS; BACKEND=rtl runs the RTL in lockstep with the ISS for scenarios that list rtl (all but usb_enum).
- BACKEND=board writes a JSON plan and the .bin for host/scenario_board.py, so the same file can drive a bench with a TT demo board (example setup: not run on hardware).
- Eight scenarios ship in scenarios/: uart_echo, i2c_sensor_stretch, can_uart, bridge_uart_spi, fault_campaign_uart, meter, uart_monitor, usb_enum.
- The verification view of the same runner, with its tests and the board backend's limits: [diagram 21, scenario runner](../diagrams/04_verification/v21_scenario.light.svg).
