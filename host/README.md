# host: the Python side of the host link

[Root README](../README.md) · [Start-here guide](../template/README.md) · [Host link](../docs/spec/hostif.md) · [Examples](examples/README.md)

- The chip forgets its program without power, so a host loads one over three pins each time.
- The host is the RP2350 of the demo board with MicroPython. The same files run on a PC against the simulator.
- `jspe.py` moves bytes. The layer files know the protocols. The chip does the timing.
- Nothing here has run on a board: the chip has not been made. The tests use a fake RP2350.

## Files

| File | What it is | Why it exists / what it does | Runs on |
|---|---|---|---|
| [jspe.py](jspe.py) | loader and link | reads a `.bin`, loads it and reads it back; sends and receives streams, sets the link rate; UART or programmable IO | both |
| [coldstart.py](coldstart.py) | start of the board | selects the project, sets the clock, checks that no switch drives an input, releases reset | board |
| [scenario.py](scenario.py) | scenario runner | reads a [YAML bench](../scenarios/README.md), refuses conflicts, runs it, prints PASS or FAIL | PC |
| [image_rules.py](image_rules.py) | rules of a whole image | finds open drain on a `uo_out` pin and programs for different clocks; used by the scenario runner and `scn_load.py` | PC |
| [scenario_board.py](scenario_board.py) | the runner's half on the board | plays a bench exported by `scenario.py --backend board` | board |
| [fault.py](fault.py) | fault injection | builds fault words and random campaigns from a seed | both |
| [measure.py](measure.py) | decoder for the meters | turns records of `meter.s`, `freq.s`, `nec.s` and `autobaud.s` into clocks and rates | both |
| [monitor.py](monitor.py) | decoder for the monitors | turns the streams of the UART, SPI and I2C monitors into a readable log | both |
| [uart_layers.py](uart_layers.py) | UART layers | frames for LIN, smart cards, half duplex and Modbus, and their replies | both |
| [spi_layers.py](spi_layers.py) | SPI layers | transfers with options, dual SPI, flash image | both |
| [i2c_layers.py](i2c_layers.py) | I2C layers | steps for the controllers, SMBus checksum, EEPROM and register images | both |
| [canfd.py](canfd.py) | CAN FD | checks a received FD frame, with the checksums the chip does not make | both |
| [ps2.py](ps2.py) | PS/2 | behaves as a keyboard or mouse, and drives one | both |
| [debug.py](debug.py) | JTAG and SWD | walks a JTAG chain, makes SWD transfers, answers as an SWD target | both |
| [eth.py](eth.py) | Ethernet | frames, checksum, link pulses, PHY registers, frames from the receiver's ring | both |
| [extras_layers.py](extras_layers.py) | sensors, lamps, audio | commands and replies of 1-Wire, DHT22, DALI, CEC, LED strips, I2S and more | both |
| [f11_layers.py](f11_layers.py) | industry and cars | HX711, encoders, SD card, UPDI, SWIM, Profibus, J1850 | both |
| [f12_layers.py](f12_layers.py) | time codes and links | IRIG-B, S.BUS, PSI5, SpaceWire, S/PDIF, ARP and UDP frames | both |
| [trial_layers.py](trial_layers.py) | trial protocols | host part of the [five drawn protocols](../docs/05_protocols.md#8-flexibility-trial) | both |
| [examples/](examples/README.md) | ten scripts for the board | one per protocol, with wiring in the header | board |

## CPython and MicroPython

| | PC (CPython) | Board (MicroPython) |
|---|---|---|
| Loader | tests run it on a fake RP2350 | uses the real UART or programmable IO |
| Layers | called by the tests, with the simulator as the chip | called by your script |
| Extra packages | `scenario.py` needs PyYAML | none |
| Files to copy | none | `jspe.py`, `coldstart.py`, the layers you use, the `.bin` |

- A file marked "both" uses only what the two Pythons share.
- [sw/tests/fake_rp2.py](../sw/tests/fake_rp2.py) plays the RP2350: UART, programmable IO, DMA and pins.

## Use it on the board

1. Pick an example. Its header gives the assembler command, the wiring and what it prints.
2. Build the `.bin` on the PC with that command.
3. Copy the `.bin` and `host/jspe.py` to the board with `mpremote cp`.
4. Set all input switches of the board to off, then `mpremote run host/examples/uart.py`.
5. In your own script: `connect()`, then `load()`, `send()` and `recv()`.

The steps with wiring are in the [guide](../template/README.md#9-the-board). The byte format is in [hostif.md](../docs/spec/hostif.md).
