# Wiring

What can be connected to the chip, on which pins, with which parts, and a drawing for every case.

- All pads are 3.3 V with no pull-ups on the chip, and only the `uio` pads can be open drain.
- No circuit on this page has been built; the programs behind them are verified in simulation.

- [1. Electrical rules](#1-electrical-rules)
- [2. Device table](#2-device-table)
- [3. Diagrams per protocol family](#3-diagrams-per-protocol-family)
- [4. Ethernet 10BASE-T (Pmod, simulation only)](#4-ethernet-10base-t-pmod-simulation-only)
- [5. External parts per protocol](#5-external-parts-per-protocol)
- [6. IO usage per protocol](#6-io-usage-per-protocol)
- [7. The demo board](#7-the-demo-board)
- [8. Ethernet Pmod: parts and calculations](#8-ethernet-pmod-parts-and-calculations)
- [9. Schematics and wiring guides](#9-schematics-and-wiring-guides)
- [10. SPICE plots](#10-spice-plots)

- What can be wired to the chip and what it needs. Pin maps and parts come from [docs/spec/pins.md](spec/pins.md) (sections 3–5) and the program headers in [docs/spec/programs/](spec/programs).
- No external device has been connected yet: every "supported" row is verified in simulation only (ISS, RTL, gate level; see [verification.md](verification.md)).
- "Feasible" rows are our reading of the timing limits, with no program or test behind them.

## 1. Electrical rules

| Rule | Source |
|---|---|
| All I/O is 3.3 V; pads are not assumed 5 V tolerant; no on-chip pull-ups | PINS 1, 5 |
| `uo_out` pads are always driven (push-pull); they cannot be released or open-drain | PINS 1 |
| Open-drain and tri-state signals must be on `uio[7:0]`; an `od` pad drives low or releases, never high | PINS 1, ARCH 2.1 |
| After reset every `uio` is high-Z and every `uo_out` is 0 (H_TX 1). An idle-high output (UART TX, CS) is low until its pad is enabled; the loader sets the level first, then enables the pad | PINS 1, HOSTIF 6 |
| Fixed pads: `ui_in[3]`, `uo_out[4]`, `uo_out[5]` (host link). Every other pad is assigned at load time | PINS 2 |
| Pads free in every default map: `ui_in[0,1,5,6]`, `uo_out[6,7]`, `uio[4,7]` | PINS 4 |

## 2. Device table

| Device class | Protocol / modes | Pins (default map) | Extra parts | Status |
|---|---|---|---|---|
| UART device at 3.3 V (USB-UART bridge, GPS, BLE module) | UART 5–9 data bits, parity, 1/1.5/2 stop, inverted, MSB first (RTS/CTS: uart_tx.s `CTS=1`, uart_rx.s `RTS=1`) | TXD `uo_out[0]`, RXD `ui_in[7]`, RTS `uo_out[1]`, CTS `ui_in[2]` | none | supported (simulation) |
| RS-232 device | UART | as above | RS-232 level transceiver | feasible (untested) |
| RS-485 / DMX512 bus | UART + driver-enable pin | uart_frm.s (TXD, DE `uo_out[1]`), uart_gap.s / uart_brk.s receive; PINS 3.1a | RS-485 transceiver | program verified in simulation; transceiver untested |
| LIN bus | controller or responder | uart_frm.s / lin_resp.s: TXD `uo_out[0]`, RXD `ui_in[7]`; PINS 3.1a | LIN transceiver, 12 V bus supply | program verified in simulation; external part untested |
| MIDI IN / OUT | UART 31 250 baud 8N1 | `uo_out[0]`, `ui_in[7]` | current-loop driver (OUT), opto-isolator (IN) | program verified in simulation; external part untested |
| IrDA SIR | 3/16 pulses | irda_tx.s / irda_rx.s: `uo_out[0]`, `ui_in[7]` | SIR transceiver | program verified in simulation; external part untested |
| SDI-12 sensor, single-wire UART | half duplex | uart_hd.s: `uio[4]` | pull-up (open drain); SDI-12: 5 V translator following the pad direction | program verified in simulation; external part untested |
| ISO 7816 smart card | T=0, either side (card side: ISS only) | iso7816.s: I/O `uio[4]`; CLK, RST on the RP2350 | card socket, pull-up, card supply | program verified in simulation; external part untested |
| SPI peripheral (flash, ADC, display) | SPI controller, modes 0–3, 1–16-bit words, MSB/LSB first | SCK `uio[3]`, CS `uio[0]`, MOSI `uio[1]`, MISO `uio[2]` | none | supported (simulation) |
| SPI controller (an MCU reading the chip) | SPI target, register-table device, modes 0–3 | same pads | none | supported (simulation) |
| I2C / SMBus target device (EEPROM, sensor) | I2C controller, START / repeated START / STOP, ACK/NACK, clock stretching with timeout; 10-bit, general call, START byte; bus clear (`RECOV=1`); SMBus PEC (i2c_pec.s); several controllers (i2c_mc.s + i2c_busw.s) | SCL `uio[6]`, SDA `uio[5]`, both `od` | 2 x 4.7 kΩ to 3.3 V for 400 kHz (2.2 kΩ for long wires or 1 MHz); RP2350 internal pull-ups at 100 kHz, functional only | supported (simulation); i2c_ctrl.s alone assumes a single controller (D041) |
| I2C controller (an MCU addressing the chip) | I2C target, 7- or 10-bit address, general call, SMBus PEC, clock stretching; EEPROM (24C01 / 24C02 class, i2c_eeprom.s) and register-map sensor (i2c_regs.s) personalities | same pads | as above | supported (simulation) |
| WS2812 / SK6812 LED strip | single-wire NRZ, 3 timer ticks per bit | DOUT `uo_out[2]` | 5 V strip: 74AHCT1G125 level shifter, 330 Ω series resistor, 5 V supply with ≥ 470 µF | supported (simulation) |
| Manchester link (IEEE 802.3 convention or inverted) | TX and RX, clock recovery by windowed timer sync | TX `uo_out[3]`, RX `ui_in[4]` | none (jumper for loop-back) | supported (simulation) |
| CAN 2.0A bench bus (open-drain wired-AND, no transceiver) | 11-bit ID, data and remote frames, 125–500 kbit/s | bus `uio[4]` `od` | one pull-up: 1 kΩ in can_design.md, 2.2 kΩ in PINS 5 | supported (simulation); uses all 128 words |
| CAN 2.0A/B bench bus, node or listen-only (can2b.s) | 11 / 29 bit, up to 1 Mbit/s in simulation without a transceiver; loop delay ≤ 3 clk at 1 Mbit/s, 18 at 500 kbit/s; listen-only and FD monitor never drive | bus `uio[4]` `od` (listen-only: input only) | as above | supported (simulation only) |
| CAN bus with a transceiver | CAN 2.0A/B | TXD and RXD on two pads | 3.3 V CAN transceiver; can2b.s `XCVR=1`: TXD `uio[4]` (10 k pull-up to 3.3 V), RXD `ui_in[6]`; an 18-clk (360 ns) loop passes at 500 kbit/s in simulation, can.s only 3 clk | simulated; not on hardware |
| 1-Wire device (DS18B20 class), or a 1-Wire master | master onewire.s (standard / overdrive); scripted device onewire_dev.s | DQ `uio[4]` / `uio[7]` od | 4.7 kΩ pull-up | program verified in simulation; external part untested |
| DHT22 sensor, or a DHT22 host | dht.s / dht_dev.s | `uio[4]` / `uio[7]` od | 4.7 kΩ pull-up | program verified in simulation; external part untested |
| BLDC ESC | DShot150 / 300 / 600 | `uo_out[6]` | ESC signal input at 3.3 V (5 V: 74AHCT buffer), common ground | program verified in simulation; untested |
| SK6812 / APA102 LED strips | ws2812.s `QUAD=1` / apa102.s | `uo_out[2]` / `uo_out[7:6]` | 74AHCT buffer, 5 V supply | program verified in simulation; untested |
| IR LED and IR receiver module (remote controls) | ir_tx.s; ir_rx.s, nec.s | `uo_out[6]`, `ui_in[6]` | Pmod: IR LED + transistor driver + resistor; 3.3 V demodulating receiver | program verified in simulation; external parts untested |
| Servo, RC receiver (PPM), PWM source, tachometer, quadrature encoder | pwm.s, ppm.s, quad.s, quad_gen.s; meter.s, freq.s | PINS 3.9 | servo supply; divider for 5 V signals | program verified in simulation; untested |
| HC-SR04, or the module's host | hcsr04.s / hcsr04_dev.s | PINS 3.9 | divider on a 5 V ECHO | program verified in simulation; untested |
| DALI bus (control gear or controller) | dali.s / dali_gear.s | PINS 3.9 | Pmod: opto-isolated DALI interface and bus supply | program verified in simulation; interface untested |
| HDMI-CEC line | cec_init.s / cec_fol.s | `uio[4]` / `uio[7]` od | 27 kΩ pull-up, connector breakout | program verified in simulation; untested |
| SENT sensor or receiver | sent_rx.s / sent_tx.s | `ui_in[6]` / `uo_out[6]` | 5 V level adaptation | program verified in simulation; untested |
| Wiegand reader or panel | wiegand_rx.s / wiegand_tx.s | `ui_in[6:5]` / `uo_out[7:6]` | divider (inputs), open-collector buffer (outputs) | program verified in simulation; untested |
| I2S DAC / ADC | i2s.s (controller) | `uo_out[6]`, `uo_out[7]`, `uo_out[3]`, `ui_in[6]` | 3.3 V module; a host DMA / PIO feeder for sustained audio | program verified in simulation; untested |
| 5 V logic device | any | any | level shifter | needs external parts |
| Ethernet 10BASE-T Pmod (RJ45 + magnetics, TX resistors, RX comparator) | 10 Mbit/s Manchester, ARP over a TAP device in simulation (section 4) | TXP `uio[0]`, TXN `uio[1]`, RXD `uio[2]` | the Pmod of section 4 | simulation only; the Pmod is not built |
| Ethernet PHY (RMII) | 2 bits every clock at 50 MHz | - | - | not supported: beyond the 3–4 clk reaction floor |
| USB 2.0 low-speed host port (PC, hub) | USB LS device, 1.5 Mbit/s: control endpoint + interrupt IN (HID keyboard demo); NRZI, stuffing, CRC5 via token keys, CRC16, ACK/NAK/STALL | D+ `uio[4]`, D− `uio[5]` (pad inv), pull-up switch `uio[6]` | 2 x 27 Ω series, 1.5 kΩ D− pull-up from `uio[6]`, micro-USB breakout (section 3, USB LS) | added after 18 Nov; ISS + RTL lockstep; not on hardware |

The RP2350 on the demo board can stand in for every supported partner (PIO UART/SPI, `SoftI2C`, GPIO capture), which is how the host examples are written (D008).

## 3. Diagrams per protocol family

### UART

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/03_protocols/uart.dark.svg">
  <img alt="UART on Cleo: host, two engines and the pads TXD, RXD, RTS and CTS, with numbered steps" src="../diagrams/03_protocols/uart.light.svg">
</picture>

*uart_tx.s on E0 and uart_rx.s on E1. The numbered steps are also [tables](../diagrams/README.md).*

| Part | Value | Connects to |
|---|---|---|
| UART device | 3.3 V levels, 8N1 by default | its RX to TXD `uo_out[0]`, its TX to RXD `ui_in[7]` |
| Flow control, optional | `CTS=1`, `RTS=1` | its RTS to CTS `ui_in[2]`, its CTS to RTS `uo_out[1]` |
| Ground | - | common to both |

### SPI

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/03_protocols/spi_ctrl.dark.svg">
  <img alt="SPI controller on Cleo: host, one engine and the pads SCK, CS, MOSI and MISO, with numbered steps" src="../diagrams/03_protocols/spi_ctrl.light.svg">
</picture>

*Cleo as the controller; as the target: [spi_tgt](../diagrams/03_protocols/spi_tgt.light.svg).*

| Part | Value | Connects to |
|---|---|---|
| SPI partner | 3.3 V levels, modes 0 to 3 | SCK `uio[3]`, CS `uio[0]`, MOSI `uio[1]`, MISO `uio[2]` |
| Pull-up on CS, optional | 4.7 kΩ | CS to 3.3 V: keeps the partner idle while no program runs |

As controller the chip drives SCK, CS, MOSI; as target it drives MISO only while CS is low (released otherwise).

SPI options (pins in each program header and in [pins.md](spec/pins.md) 3.2); SCK stays on `uio[3]`, CS on `uio[0]`:

| Use | Programs | Data wiring | External parts |
|---|---|---|---|
| 3-wire | spi_hd.s, spi_3wt.s | SDIO on `uio[1]` | a series resistor (about 330 Ω) is advisable against a misbehaving partner |
| National Microwire device | spi_3wt.s `NSM=1` | DI `uio[1]`, DO `uio[2]` | pull-up on DO and CS |
| Dual | spi_hd.s `DUAL=1` + spi_dsmp.s; spi_flash.s `DUAL=1`; dual input received by spi_mon.s | IO0 `uio[1]`, IO1 `uio[2]` | - |
| Several chip selects | spi_ctrl.s `NCS=2` | CS0 `uio[0]`, CS1 `uio[4]` | - |
| Four chip selects | spi_ctrl.s `NCS=4` | CS0..CS3 `uio[0]`, `uio[4]`, `uio[5]`, `uio[6]`, open drain | 4.7 kΩ pull-up on each CS |
| Daisy chain | spi_chain.s | DIN `uio[1]`, DOUT `uio[2]`; DOUT to the next device's DIN | - |
| Microwire | spi_mw.s, spi_mwt.s | DI of the device `uio[1]`, DO `uio[2]` | pull-up on DO (ready / released level); a pull-down on an active-high CS |
| TI SSI | spi_ssi.s, spi_ssit.s | FS on `uio[0]`; controller: TXD `uio[1]`, RXD `uio[2]`; slave: RXD `uio[1]`, TXD `uio[2]` | - |
| Serial flash | spi_flash.s | MOSI / IO0 `uio[1]`, MISO / IO1 `uio[2]` | pull-up on CS |

All 3.3 V; parts of 5 V families (older 93C46) need level shifting. None of this is tested on hardware.

### I2C

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/03_protocols/i2c_ctrl.dark.svg">
  <img alt="I2C controller on Cleo: host, one engine and the open-drain pads SCL and SDA, with numbered steps" src="../diagrams/03_protocols/i2c_ctrl.light.svg">
</picture>

*Cleo as the controller; as the target: [i2c_tgt](../diagrams/03_protocols/i2c_tgt.light.svg). Schematic: [section 9](#i2c-smbus).*

| Part | Value | Connects to |
|---|---|---|
| I2C device | 3.3 V levels | SCL `uio[6]`, SDA `uio[5]`, both open drain |
| Two pull-ups | 4.7 kΩ; 2.2 kΩ for long wires or 1 MHz | SCL to 3.3 V and SDA to 3.3 V |

### WS2812

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/03_protocols/ws2812.dark.svg">
  <img alt="WS2812 on Cleo: host, one engine and the pad DOUT to the LED strip, with numbered steps" src="../diagrams/03_protocols/ws2812.light.svg">
</picture>

*ws2812.s on E0. Schematic: [section 9](#ws2812-sk6812-strip-at-5-v).*

| Part | Value | Connects to |
|---|---|---|
| Level shifter | 74AHCT1G125, supply 5 V, OE to GND | input from DOUT `uo_out[2]` |
| Series resistor | 330 Ω | buffer output to DIN of the strip |
| Supply | 5 V with ≥ 470 µF | strip and buffer; ground common with the board |

### Manchester

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/03_protocols/manchester.dark.svg">
  <img alt="Manchester on Cleo: a transmit engine, a receive engine and the pads TX and RX, with numbered steps" src="../diagrams/03_protocols/manchester.light.svg">
</picture>

*manchester.s, transmit on E0 and receive on E1.*

| Part | Value | Connects to |
|---|---|---|
| Line, or a jumper for the loop-back | - | TX `uo_out[3]` to RX `ui_in[4]` |

### CAN (bench)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/03_protocols/can.dark.svg">
  <img alt="CAN on Cleo: transmit and receive engines on one open-drain pad, with numbered steps" src="../diagrams/03_protocols/can.light.svg">
</picture>

*can.s on one open-drain pad, without a transceiver. Schematic: [section 9](#can-bench-bus-no-transceiver).*

| Part | Value | Connects to |
|---|---|---|
| Pull-up | 2.2 kΩ | bus `uio[4]` to 3.3 V |
| Other nodes | open-drain outputs, for example an RP2350 PIO node | the same wire: any node can pull it low |

### USB LS (Pmod)
Program [usb_ls.s](spec/programs/usb_ls.s), design note [usb_ls_design.md](spec/programs/usb_ls_design.md), host [usb_hid.py](../host/examples/usb_hid.py) (not run on hardware).

| Pmod net | Chip pad | Part | To the connector |
|---|---|---|---|
| D+ | `uio[4]` (E0.p0 drive, E1.p0 receive) | 27 Ω series | micro-USB breakout D+ |
| D− | `uio[5]` (E0.p1, pad inv; E1.p1) | 27 Ω series | micro-USB breakout D− |
| attach | `uio[6]` (E0.p2: 1 = attached, z = detached) | 1.5 kΩ from `uio[6]` to D− (device side of the 27 Ω) | - |
| GND | GND | - | breakout GND |
| VBUS, ID | - | unconnected (the board is powered by its own USB; never join the two VBUS rails) | - |

- Levels: the pads drive 0 / 3.3 V; LS needs VOH ≥ 2.8 V into the host's 15 kΩ pull-downs and VOL ≤ 0.3 V: met by CMOS pads at LS currents.
- Edges: the pads are fast; the 27 Ω resistors and the cable slow them (LS asks 75–300 ns). Untested on hardware.
- The demo board also wires the RP2350 to `uio[4]`, `uio[5]`, `uio[6]` (GPIO29–31): keep them inputs without pulls during USB operation; their pin capacitance adds to D+/D− (fine at LS).
- The RP2350 detects bus reset from GPIO29/30 (SE0 ≥ 2.5 µs), not over the link.
- Builds: 128 words ignores crossover SE0 up to 167 ns and reads D+ back for the J/K state; 512 words covers the 210 ns USB limit, keeps J/K in a register and checks PIDs (usb_ls_design.md 12).
- Fallback if the raw pads misbehave (edges, crossover, EMI): a USB 1.1 full/low-speed transceiver of the USB1T11A class on the Pmod.
- Its single-ended receive outputs then feed `uio[4]`/`uio[5]` (program pin binds unchanged except the drive path, which needs the transceiver's VP/VM/OE inputs on spare pads: a program change).

## 4. Ethernet 10BASE-T (Pmod, simulation only)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/03_protocols/ethernet_10baset.dark.svg">
  <img alt="10BASE-T on Cleo: host, memory, feeder and one engine for transmit, dedicated receive blocks, and the analog Pmod, with 26 numbered steps" src="../diagrams/03_protocols/ethernet_10baset.light.svg">
</picture>

*10BASE-T on Cleo: transmit is a program, receive has dedicated RTL, and only analog parts are on the Pmod. Simulation only; the Pmod has not been built.*

- The chip does the Manchester coding, framing (preamble, SFD) and CRC-32.
- The Pmod carries only the analog part: an RJ45 with integrated magnetics, a line driver and a line receiver.
- The driver is a buffer and resistor network on TXP `uio[0]` and TXN `uio[1]`, with pull-downs, because the program releases both pins when idle.
- The receiver is a comparator with hysteresis into RXD `uio[2]`, with a 3.3 V output that idles low.
- Transmit is `eth_tx.s` on one engine (frames from program memory by the feeder, link pulses between them); receive is the hardware block `jspe_eth_smp`, `jspe_eth_rx`, `jspe_eth_crc` (a slot ring in program memory, host registers 0x20–0x24); both need clk = 40 MHz.
- Parts, circuit and calculations: [section 8](#8-ethernet-pmod-parts-and-calculations). Design: [eth_rx.md](spec/eth_rx.md) (receive, section 1 for the parts), [eth_rtl_design.md](spec/eth_rtl_design.md).
- Evidence: RTL equal to the simulator every clock, and Linux ARP over a TAP device on the RTL simulation ([VERIFICATION](verification.md#arp-over-a-tap-device-10base-t-rx-and-tx)).
- No collision handling, no autonegotiation arbitration, no run on a real cable.

- Not supported: RMII (a PHY chip with a MAC on the chip side).
- It needs a new 2-bit value every clock at 50 MHz, beyond the reaction floor of pad edge → pad change in 3–4 clk + pad (ARCH 4.1).
- 10BASE-T works because the receive decoder is hardware and the transmitter is a tight loop of 2 clk per half-bit at 40 MHz (a program on its own, not the general Manchester program, whose limits are BIT ≥ 22 for TX and BIT ≥ 18 for RX, [manchester.s](spec/programs/manchester.s) header).

## 5. External parts per protocol

- A protocol that is not in the table needs no part: UART, SPI with one chip select, Manchester, JTAG and quadrature connect directly at 3.3 V.
- All I/O is 3.3 V, with no on-chip pull-ups, and only `uio` pads can be open drain.
- The table comes from [diagrams/gen/parts.py](../diagrams/gen/parts.py), which also draws the schematics and the wiring guides.
- The programs are verified in simulation; none of these circuits has been built.

| Protocol | External parts needed |
|---|---|
| I2C, SMBus | 2 pull-ups to 3.3 V: 4.7 kΩ (400 kHz), 2.2 kΩ for long wires or 1 MHz |
| SPI with four chip selects (`NCS=4`) | 4.7 kΩ pull-up on each CS line |
| Quad SPI flash | Pull-ups on IO2 and IO3 |
| SD card (SPI mode) | 3.3 V card socket, pull-up on MISO |
| RS-485, Modbus RTU, DMX512, PROFIBUS | 3.3 V RS-485 transceiver, DE and /RE both on `uo_out[1]` |
| RS-232 | RS-232 level transceiver |
| LIN | LIN transceiver with 3.3 V logic, 12 V bus supply |
| MIDI | Current-loop driver (OUT), opto-isolator (IN) |
| IrDA SIR | SIR transceiver (LED driver and receiver) |
| Single-wire UART, UPDI, SDI-12 | Pull-up on the wire; SDI-12: 5 V translator that follows the pad direction |
| ISO 7816 smart card | Card socket, pull-up on I/O, 3 V card supply |
| CAN with a transceiver (`XCVR=1`) | 3.3 V CAN transceiver (not a 5 V-only part), 10 kΩ pull-up on TXD, 120 Ω termination at each end of the bus |
| CAN bench bus, no transceiver | 1 pull-up, 2.2 kΩ to 3.3 V |
| SAE J1850 (VPW, PWM) | J1850 bus transceiver |
| WS2812, SK6812 strip at 5 V | 74AHCT1G125 buffer (OE to GND), 330 Ω series resistor, 5 V supply with ≥ 470 µF |
| APA102, servo, PPM, DShot, SENT output at 5 V | 74AHCT buffer, 5 V supply |
| 1-Wire, DHT22 | 4.7 kΩ pull-up to 3.3 V |
| HDMI-CEC | 27 kΩ pull-up to 3.3 V, series protection, HDMI connector |
| PS/2 | A pull-up on CLK and on DATA |
| TM1637 display, SWIM | Pull-up to 3.3 V on the data wire (DIO, SWIM) |
| SWD | Pull-up on SWDIO |
| MDIO | 1.5 kΩ pull-up on MDIO |
| MII transmit, 10 Mbit/s | MII PHY chip, pull-down on TX_EN |
| LPC bus, SEGA Maple | Pull-ups on LAD[3:0]; Maple: on both lines |
| Infrared remote control | Transmit: IR LED with a transistor driver; receive: 3.3 V demodulating receiver module (36 to 40 kHz) |
| HC-SR04, HX711, SENT, Wiegand input from 5 V parts | Divider or level shifter on every 5 V input |
| Wiegand output to a 5 V panel | Open-collector buffer on D0 and D1 |
| DALI | Opto-isolated DALI interface, bus power supply (16 V: never on a pad) |
| PSI5 | Sensor side: current-loop transmitter and sync-pulse comparator; ECU side: current comparator |
| I2S | 3.3 V I2S DAC or ADC module |
| S/PDIF, SMPTE LTC, Differential Manchester | Line driver and line receiver (coax, optical or transformer; LTC: level shifter and comparator) |
| SSI and BiSS-C encoders, IRIG-B | RS-422 driver and receiver |
| SpaceWire | LVDS drivers and receivers |
| EM4100 RFID, Qi backchannel | Sender: load-modulation switch and coil; receiver: coil, envelope detector and comparator |
| USB low speed, device | 2 series resistors 27 Ω, 1.5 kΩ from `uio[6]` to D−, micro-USB connector |
| USB low speed, host | 2 pull-downs 15 kΩ, 5 V on VBUS, USB connector |
| 10BASE-T Ethernet | Pmod with line driver, 1 kΩ pull-downs, comparator with hysteresis, RJ45 with magnetics; designed, not built |

Schematics and wiring pictures for each: [diagram gallery](https://notcleo.github.io/cleo-gallery/#parts).

- The wiring guides show the Tiny Tapeout demo board with an RP2350 ([PCB page](https://tinytapeout.com/specs/pcb-etr/), [quick start](https://tinytapeout.com/guides/get-started-demoboard-etr/)).
- Its three Pmod headers are INPUT (`ui_in`), BIDIR (`uio`) and OUTPUT (`uo_out`): pins 1 to 4 are bits 0 to 3, pins 7 to 10 bits 4 to 7, pins 5 and 11 GND, pins 6 and 12 3.3 V ([board layout](https://github.com/TinyTapeout/tt-demo-pcb/blob/babd08059a396bb3377964a8e3c0ede340119516/tinytapeout-demo.kicad_pcb)).
- Keep all DIP switches off: a switch and a wire must not drive the same `ui_in` pin.

## 6. IO usage per protocol

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/09_layout/pmod_pins.dark.svg">
  <img alt="The INPUT, BIDIR and OUTPUT Pmod headers of the Tiny Tapeout demo board: pins 1 to 4 carry bits 0 to 3, pins 7 to 10 bits 4 to 7, pins 5 and 11 GND, pins 6 and 12 VCC" src="../diagrams/09_layout/pmod_pins.light.svg">
</picture>

*Pin numbers from Tiny Tapeout's [demo-board layout](https://github.com/TinyTapeout/tt-demo-pcb/blob/babd08059a396bb3377964a8e3c0ede340119516/tinytapeout-demo.kicad_pcb), headers J14, J15 and J16.*

A cell lists bit numbers and signals: ✓ (7: RXD) in the first column is `ui_in[7]`.

| Protocol | INPUT `ui_in` | BIDIR `uio` | OUTPUT `uo_out` |
|---|---|---|---|
| Host link (fixed) | ✓ (3: H_RX) | - | ✓ (4: H_TX, 5: H_RDY) |
| UART (+ RTS/CTS) | ✓ (7: RXD, 2: CTS) | - | ✓ (0: TXD, 1: RTS) |
| RS-485, Modbus RTU, DMX512 | ✓ (7: RXD) | - | ✓ (0: TXD, 1: DE) |
| LIN, MIDI, IrDA SIR | ✓ (7: RXD) | - | ✓ (0: TXD) |
| Single-wire UART, ISO 7816 | - | ✓ (4: line, open drain) | - |
| SPI | - | ✓ (0: CS, 1: MOSI, 2: MISO, 3: SCK; with four CS also 4: CS1, 5: CS2, 6: CS3) | - |
| Quad SPI flash | - | ✓ (0: CS, 1: IO0, 2: IO1, 3: SCK, 4: IO2, 5: IO3) | - |
| I2C, SMBus | - | ✓ (5: SDA, 6: SCL, open drain) | - |
| PS/2 | - | ✓ (5: DATA, 6: CLK, open drain) | - |
| CAN, no transceiver | - | ✓ (4: bus, open drain) | - |
| CAN with a transceiver (`XCVR=1`) | ✓ (6: RXD) | ✓ (4: TXD) | - |
| SAE J1850 | ✓ (6: RXD) | - | ✓ (6: TXD) |
| WS2812 | - | - | ✓ (2: DOUT) |
| Manchester | ✓ (4: RX) | - | ✓ (3: TX) |
| 10BASE-T (Pmod, not built) | - | ✓ (0: TXP, 1: TXN, 2: RXD) | - |
| MII transmit | - | ✓ (0: TXD0, 1: TXD1, 2: TXD2, 3: TXD3, 6: TX_EN, 7: TX_CLK) | - |
| MDIO | - | ✓ (4: MDC, 5: MDIO) | - |
| USB low speed | - | ✓ (4: D+, 5: D−, 6: pull-up on D−, device only) | - |
| JTAG | - | ✓ (0: TMS, 1: TDI, 2: TDO, 3: TCK; TAP emulator also 4: TRST) | - |
| SWD | - | ✓ (1: SWDIO, 3: SWCLK) | - |
| LPC | - | ✓ (0: LAD0, 1: LAD1, 2: LAD2, 3: LAD3, 4: LCLK, 5: LFRAME#) | - |
| 1-Wire, DHT22, HDMI-CEC | - | ✓ (4: controller side, 7: device side, open drain) | - |
| TM1637, SWIM | - | ✓ (4: DIO or SWIM, open drain) | ✓ (6: CLK, TM1637 only) |
| Infrared, SENT | ✓ (6: RX) | - | ✓ (6: TX) |
| PWM, PPM, DShot | - | - | ✓ (6: output) |
| APA102 | - | - | ✓ (6: CKI, 7: DI) |
| Quadrature | ✓ (5: A, 6: B) | - | ✓ (6: A, 7: B) |
| Wiegand | ✓ (5: D0, 6: D1) | - | ✓ (6: D0, 7: D1) |
| HC-SR04 | ✓ (6: ECHO; emulator 5: TRIG) | - | ✓ (6: TRIG; emulator 7: ECHO) |
| DALI | ✓ (6: RX; gear 5: RX) | - | ✓ (6: TX; gear 7: TX) |
| PSI5 | ✓ (6: sync or data) | - | ✓ (6: data) |
| S/PDIF, SMPTE LTC, Differential Manchester | ✓ (6: RX) | - | ✓ (6: TX) |
| SSI, BiSS-C | ✓ (6: SLO; encoder 5: MA) | - | ✓ (6: MA; encoder 7: SLO) |
| SpaceWire | ✓ (6: D, 5: S) | - | ✓ (6: D, 7: S) |
| EM4100, Qi | ✓ (5: RX) | - | ✓ (6: TX) |
| I2S | ✓ (6: SDIN) | - | ✓ (6: BCLK, 7: WS, 3: SD) |

- Default pins; a program can bind its logical pins to other pads (only the host link is fixed). Only `uio` pads can be open drain.
- All I/O is 3.3 V, with no on-chip pull-ups. Every program's pads are in [PROTOCOLS](protocols.md) section 3, the [program index](../diagrams/README.md#program-index) and [PINS](spec/pins.md).

## 7. The demo board

### 7.1 Block diagram

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/01_concepts/demo_board_echo.dark.svg">
  <img alt="UART echo on the demo board: clock and reset, the host link on UART1 and the echo partner on UART0, with 8 numbered steps" src="../diagrams/01_concepts/demo_board_echo.light.svg">
</picture>

*Which RP2350 pin meets which Cleo pin in the UART echo, the first demo to try. Not run on a board.*

| Part | Value | Connects to |
|---|---|---|
| Clock and reset | 50 MHz; reset is active low | GPIO16 to `clk`, GPIO14 to `rst_n` |
| UART1, the host link | `clk` / 16 = 3.125 Mbaud | GPIO20 to H_RX `ui_in[3]`, H_TX `uo_out[4]` to GPIO37, H_RDY `uo_out[5]` to GPIO38 (0 = ready) |
| UART0, the echo partner | 500 kbaud | GPIO18 to RXD `ui_in[1]`, TXD `uo_out[0]` to GPIO33 |

### 7.2 Pin map

- RP2350 GPIO numbers from the firmware's demo board v3 map ([gpio_map_dbv3.py L90](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/src/ttboard/pins/gpio_map_dbv3.py#L90)); they match the pin numbers in the demo PCB README table ([tt-demo-pcb README, RP2 Pinout](https://github.com/TinyTapeout/tt-demo-pcb/blob/bbf3dd1f771d5aed249b07ddf130b3ddc8261d60/README.md#rp2-pinout)).
- Peripheral functions from pico-sdk `io_bank0.h` ([RP2350 io_bank0.h](https://github.com/raspberrypi/pico-sdk/blob/079c6f39023649b154152db30f1d781e884879bc/src/rp2350/hardware_regs/include/hardware/regs/io_bank0.h)).

| TT pin | RP2350 | Cleo use (this demo) | RP2350 function used |
|---|---|---|---|
| `clk` | GPIO16 | project clock | PWM |
| `rst_n` | GPIO14 | reset | GPIO |
| `ui_in[0..7]` | GPIO17..24 | `ui_in[3]` = **H_RX**; `ui_in[1]` = UART RXD (`uart_rx.s` `RXPIN=1`) | GPIO20 = UART1 TX; GPIO18 = UART0 TX (aux function) |
| `uo_out[0..7]` | GPIO33..40 | `uo_out[0]` = UART TXD; `uo_out[4]` = **H_TX**; `uo_out[5]` = **H_RDY** (0 = ready) | GPIO33 = UART0 RX; GPIO37 = UART1 RX; GPIO38 = UART1 CTS |
| `uio[0..7]` | GPIO25..32 | unused here (inputs, no RP drive) | none |
| Project mux | GPIO0 (ena), 1 (nrst), 2 (inc) | used by `enable()` | GPIO |

- Host link pins are fixed in Cleo ([pins.md section 2](spec/pins.md#2-fixed-pins-host-link-d031)).
- MicroPython accepts these UART pins: TX even, RX odd, CTS `pin & 3 == 2`, all in the right UART block ([machine_uart.c L71-L80](https://github.com/micropython/micropython/blob/483a622c44df09ef52c32381fddf0a32d605b9fd/ports/rp2/machine_uart.c#L71-L80)), and selects the aux UART function on GPIO18 ([L417](https://github.com/micropython/micropython/blob/483a622c44df09ef52c32381fddf0a32d605b9fd/ports/rp2/machine_uart.c#L417)).

- [host/examples/uart.py](../host/examples/uart.py) puts the echo partner on `ui_in[7]` (GPIO24) with a PIO UART, because GPIO24 is UART1 TX and UART1 is the link ([pins.md section 3.1](spec/pins.md#31-uart-uart_txs-on-e0-uart_rxs-on-e1)).
- This page uses the documented alternative, hardware UART0 TX on GPIO18 = `ui_in[1]` with `-D RXPIN=1`, so it needs no PIO.

- PIO and GPIO32 or higher. A PIO block reaches GPIO0-31 or GPIO16-47, and starts at 0.
- All `uo_out` pins are GPIO33-40, so a script that gives them to a state machine must first call `rp2.PIO(0).gpio_base(Pin(16))`, before any program is loaded into that PIO.
- If it is missing, an `out_base`, `set_base` or `sideset_base` of 32 or more raises `ValueError` ([rp2_pio.c, `asm_pio_get_pins`](https://github.com/micropython/micropython/blob/483a622c44df09ef52c32381fddf0a32d605b9fd/ports/rp2/rp2_pio.c#L261-L271)).
- An `in_base` or `jmp_pin` raises nothing: the SDK refuses the pin settings ([pio.h, `pio_sm_set_config`](https://github.com/raspberrypi/pico-sdk/blob/079c6f39023649b154152db30f1d781e884879bc/src/rp2_common/hardware_pio/include/hardware/pio.h#L838-L884)), MicroPython ignores the return value, and the state machine runs without its pins.

- The rest of this section is the reference behind [template/README.md section 9](../template/README.md#9-the-board), which gives the steps in order.
- Nothing here has run on hardware: the chip has not been made.
- The board facts come from reading source code on 2026-12-17: tt-micropython-firmware `f2e54eb`, tt-demo-pcb `bbf3dd1`, MicroPython `483a622`, pico-sdk `079c6f3`.
- Items marked **[unconfirmed]** or **[inferred]** are listed again in section 7.8.

### 7.3 Firmware settings and selecting the project

| Item | Setting | Source |
|---|---|---|
| Firmware | TT MicroPython SDK UF2 from the releases page (hold BOOT, copy the UF2). Updating erases the board's files, `config.ini` included | [firmware README, Installation](https://github.com/TinyTapeout/tt-micropython-firmware#installation), [ETR demo board guide](https://tinytapeout.com/guides/get-started-demoboard-etr/) |
| Project index | The firmware only knows the projects in the index files it ships; Cleo is in none yet, so `tt.shuttle.tt_um_notcleo_jspe` raises `AttributeError` today | [release.yml](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/.github/workflows/release.yml#L11) |
| DIP switches | All `ui_in` switches **off**: the RP2350 drives `ui_in[1]` and `ui_in[3]` | [ETR guide](https://tinytapeout.com/guides/get-started-demoboard-etr/) (inputs are driven by the RP2350 or by switches and Pmods, not both), [ARCHITECTURE 10](architecture.md#10-host-link-chip-side) |
| Pmods | None for this demo. With a Pmod that drives `ui_in` (for example the Ethernet Pmod), use `mode = ASIC_MANUAL_INPUTS` (section 7.7) | [firmware config.md](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/config.md), [host/coldstart.py](../host/coldstart.py) |
| Files on the board | `uart.bin` (section 7.6) and `host/jspe.py`: `mpremote cp uart.bin host/jspe.py :`, then `mpremote run host/examples/tt_demoboard/cleo_uart_echo.py` | [host/examples/README.md](../host/examples/README.md) |
| TT Commander | Holds the board's serial port while connected; disconnect it before using `mpremote` **[inferred]** | [ETR guide](https://tinytapeout.com/guides/get-started-demoboard-etr/) (Commander uses Web Serial) |

| Way | How | Source |
|---|---|---|
| TT Commander | [commander.tinytapeout.com](https://commander.tinytapeout.com/) in Chrome, Edge, Opera or Brave: CONNECT TO BOARD, pick the project in the drop-down, SELECT | [ETR guide](https://tinytapeout.com/guides/get-started-demoboard-etr/) |
| REPL | `tt = DemoBoard.get()` then `tt.shuttle.tt_um_notcleo_jspe.enable()`; search with `tt.shuttle.find('notcleo')` | [demoboard.py `get`](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/src/ttboard/demoboard.py#L59), [project_mux.py `enable`](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/src/ttboard/project_mux.py#L525), [`find`](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/src/ttboard/project_mux.py#L624) |
| By address | `tt.shuttle[N].enable()` (N = project address) **[unconfirmed: Cleo has no address yet]** | [firmware README, Selecting and loading projects](https://github.com/TinyTapeout/tt-micropython-firmware#selecting-and-loading-projects) |
| Boot default | `config.ini` `[DEFAULT] project = tt_um_notcleo_jspe` | [firmware config.md](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/config.md) |

What `enable()` does that matters here ([project_mux.py L525](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/src/ttboard/project_mux.py#L525), [demoboard.py `apply_user_config` L507](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/src/ttboard/demoboard.py#L507)):

| Effect | Consequence for Cleo |
|---|---|
| Refuses a design whose `danger_level` is not safe unless `force=True` | If the project index marks Cleo otherwise, call `enable(force=True)` **[unconfirmed]** |
| Pulses the mux, then applies `config.ini`. With no `[tt_um_notcleo_jspe]` section it resets the system clock to `rp_clock_frequency` (125 MHz by default), toggles reset once, and starts the PWM clock at the project index's `clock_hz` | Call `reset_project(True)`, `clock_project_PWM()` and `machine.freq()` **after** `enable()`, never before |

### 7.4 Clock

`tt.clock_project_PWM(hz)` ([demoboard.py L340](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/src/ttboard/demoboard.py#L340)) turns on RP clock drive, picks a system clock with `_get_best_rp2040_freq` ([L449](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/src/ttboard/demoboard.py#L449)), sets it with `machine.freq(f)` ([platform/rp2.py L80](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/src/ttboard/util/platform/rp2.py#L80)) and runs PWM on GPIO16 ([gpio_map_dbv3.py L90](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/src/ttboard/pins/gpio_map_dbv3.py#L90)).

- The catch is the link UART. Cleo's link bit is exactly 16 `clk` after reset, so the host baud must be exactly `clk / 16` ([ARCHITECTURE 10](architecture.md#10-host-link-chip-side), [pins.md section 2](spec/pins.md)).
- The RP2350 UART runs from `clk_peri`, which `machine.freq(f)` sets to 48 MHz ([pico-sdk clocks.c, `set_sys_clock_pll`](https://github.com/raspberrypi/pico-sdk/blob/079c6f39023649b154152db30f1d781e884879bc/src/rp2_common/hardware_clocks/clocks.c#L391-L426)).
- `machine.freq(f, f)` then moves `clk_peri` onto the system PLL ([MicroPython modmachine.c, `mp_machine_set_freq`](https://github.com/micropython/micropython/blob/483a622c44df09ef52c32381fddf0a32d605b9fd/ports/rp2/modmachine.c#L105-L149)).

| `clk` | Sys clock the firmware picks (computed by running its function) | Link baud (`clk/16`) | UART baud with `clk_peri` 48 MHz | With `machine.freq(f, f)` | Use for |
|---|---|---|---|---|---|
| **50 MHz** | 100 MHz (PWM ÷2) | 3.125 Mbaud | 3.000 Mbaud, **−4 %: do not use** | 3.125 Mbaud, exact | Default (`info.yaml` `clock_hz: 50000000`) |
| 48 MHz | 96 MHz | 3.000 Mbaud | 3.000 Mbaud, exact | exact | Most scripts in `host/examples` |
| **40 MHz** | 80 MHz | 2.500 Mbaud | 2.494 Mbaud, −0.26 % (works, not exact) | 2.500 Mbaud, exact | Ethernet images (`CLK_HZ=40000000`) |

Baud errors are computed with the pico-sdk divider formula ([uart.c, `uart_set_baudrate`](https://github.com/raspberrypi/pico-sdk/blob/079c6f39023649b154152db30f1d781e884879bc/src/rp2_common/hardware_uart/uart.c#L155-L180)); nothing was measured on a board.

- How bad is −4 %? Over the 9.5 bits from the start edge to the middle of the stop bit it adds up to 0.4 bit, and 0.5 bit is the limit.
- With the ideal edges of the simulator the echo script still passes; on a board, pad delays and the UART's 1/16-bit sampling use up part of the last 0.1 bit (32 ns).
- Treat it as broken, even if it seems to work.

| Rule | Why |
|---|---|
| Assemble with `-D CLK_HZ=` equal to the clock you drive | The `.bin` CLK record is checked by the loader; program bit timings are built from `CLK_HZ` ([hostif.md section 7](spec/hostif.md#7-load-image-bin)) |
| Call `machine.freq(f, f)`, with `f = machine.freq()`, **after** every firmware call that may change the system clock (`enable()`, `clock_project_PWM()`, `reset_system_clock()`), and before creating the UARTs | Those calls use `machine.freq(f)`, which puts `clk_peri` back on 48 MHz |
| Read `f` back; do not assume `2 * clk` | The firmware picks `f = k * clk` with an even `k`: 2 at 40, 48 and 50 MHz, but 4 at 25 MHz (100 MHz) and 12 at 10 MHz (120 MHz). Its PWM divider is set for that `f`, so another system clock would give the chip a wrong `clk`. The link is exact for every whole `k` |
| Do it with the project in reset | Re-setting the PLL can glitch the PWM clock for a moment **[inferred]** |
| Optional `config.ini` `[tt_um_notcleo_jspe] clock_frequency = 50e6` | Firmware then starts the clock on `enable()`; you still need `machine.freq(f, f)` ([config.md](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/config.md)) |

- `machine.freq(f, f)` is in MicroPython `master`.
- The firmware's release workflow builds MicroPython from its default branch, so a recent UF2 should have it **[unconfirmed on the UF2 you flash: if it raises `TypeError`, the build is older]** ([release.yml](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/.github/workflows/release.yml)).
- 100 MHz and 80 MHz as RP2350 system clocks were not tried on hardware.

### 7.5 Reset

| Call | Effect | Source |
|---|---|---|
| `tt.reset_project(True)` | `rst_n` (GPIO14) becomes an output, driven low | [demoboard.py L267](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/src/ttboard/demoboard.py#L267) |
| `tt.reset_project(False)` | Drives high, then makes the pin an input (board pull-up and button hold it high) | same |
| `config.ini` `start_in_reset = yes` | Project held in reset when enabled | [config.md](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/config.md) |

- Cleo-specific order ([ARCHITECTURE 10](architecture.md#10-host-link-chip-side), [host/examples/uart.py](../host/examples/uart.py)): hold reset, open the link UART so H_RX idles high, then release.
- H_RX low after reset reads as a break and gives `ESC 0x8C` ([hostif.md section 9](spec/hostif.md#9-errors)).
- After reset all engines are stopped, `LINK` = 16 clk per bit, no stream is selected, and every pad is off; anything loaded before is gone.

### 7.6 Host link operations and the image

Normative spec: [docs/spec/hostif.md](spec/hostif.md); summary: [ARCHITECTURE 10](architecture.md#10-host-link-chip-side); reference host code: [host/jspe.py](../host/jspe.py) (`Link.load`, `Link.send`).

| Item | Value |
|---|---|
| Line | 8N1, LSB first, idle high; 16 clk per bit after reset |
| Framing | `ESC` = 0x1B. Any other byte is stream data. `ESC` + op + fixed raw argument bytes. Data 0x1B is sent as `1B 1B` both ways |
| Flow | H_RDY high = the selected stream's RX FIFO is nearly full; hardware CTS stops within one byte. Nothing flows the other way, so the host buffers H_TX (`rxbuf=4096`) |

| Op used | Bytes after ESC | Reply |
|---|---|---|
| `SYNC` | `74` | `1B C4 10 4A` (ID 0x4A10) |
| `STOP m`, `RST m` | `20\|m`, `50\|m` | none |
| `WRREG` | `72 reg lo hi` | none |
| `WRMEM` | `70 addr_lo addr_hi n-1` + n words, little-endian | none |
| `RDMEM` | `71 addr_lo addr_hi n-1` | `1B C1` + 2n bytes |
| `EXEC e` | `60\|e lo hi` | none |
| `RUN m` | `30\|m` | none |
| `SEL e` | `0e` (sent twice before data) | none |
| Chip → host | `1B 0e` = stream switch to engine e; `1B 40\|c` = event; `1B 80\|e` OVR, `84\|e` halted, `88\|e` trapped, `8C` link error | |

The assembler's output. `sw/jspe_asm.py` writes three files ([jspe_asm.py](../sw/jspe_asm.py)):

| File | Contents | Loadable on its own? |
|---|---|---|
| `uart.hex` | The word list: 512 lines, one 16-bit word per memory address | No: it has no pad, engine-init or run information |
| `uart.bin` | Header `JSPE`, version 1, record count, then records: CLK, RST, REG, MEM (the same word list in contiguous runs), EXEC, RUN ([`Image.records`](../sw/jspe_asm.py)) | Yes. This is what the script replays |
| `uart.lst` | Listing for reading | No |

Build (on the PC, in a checkout of this repository):

```sh
python sw/jspe_asm.py -D CLK_HZ=50000000 -D BAUD=500000 -D uart_rx.s:RXPIN=1 \
    docs/spec/programs/uart_tx.s docs/spec/programs/uart_rx.s -o uart
# prints: 16 words, 2 engines, 2 deadlines ok
```

The `.bin` is 155 bytes with 29 records. At 50 MHz:

| Record | Content |
|---|---|
| CLK | 50 000 000 |
| RST | mask 0x3 (engines 0, 1) |
| REG | FEED (0x0C) = 0, ERXCFG (0x20) = 0 |
| MEM | 8 words at 0x000 (`uart_tx.s`), 8 words at 0x010 (`uart_rx.s`) |
| REG | FILT = 0, PAD `uo_out[0]` (0x10) = 0x00 (off) |
| EXEC | 8 init words to engine 0 (ends `jmp idle`), 11 to engine 1 (ends `jmp rx`) |
| REG | PAD 0x10 = 0x40 (enable) |
| RUN | mask 0x3 |

- Why BAUD = 500 000: it divides 40, 48 and 50 MHz to whole `clk` counts (80 / 96 / 100 per bit) and the RP2350's UART0 makes it exactly at each of those system clocks (divider 10, 12 and 12.5).
- The program default is 1 Mbaud ([uart_tx.s](spec/programs/uart_tx.s), [uart_rx.s](spec/programs/uart_rx.s)), which also works at 50 MHz.

### 7.7 Ethernet at 40 MHz

| Change | Value | Source |
|---|---|---|
| Project clock | `CLK = 40_000_000` in the script; `tt.clock_project_PWM(40_000_000)`, firmware picks 80 MHz sys | section 7.4 |
| Link | 2.5 Mbaud (`CLK // 16`); exact only after `machine.freq(f, f)`, which `eth_arp.py` calls; −0.26 % without it. `eth_arp.py` also checks that `f` is an even multiple of 40 MHz: the receiver samples on both edges, so `clk` needs 50 % duty | [host/examples/eth_arp.py](../host/examples/eth_arp.py) |
| Image | Assemble with `-D CLK_HZ=40000000`; Ethernet RX samples on both edges of 40 MHz and only works at 40 MHz | [WIRING 8](#8-ethernet-pmod-parts-and-calculations) |
| Clock source | Crystal-derived (RP2350 PLL is fine) for the ±100 ppm Ethernet bit-rate limit | same |
| Board mode | Pmod drives `ui_in`, so `config.ini` `[DEFAULT] mode = ASIC_MANUAL_INPUTS` plus `[tt_um_notcleo_jspe] start_in_reset = yes`, then the cold start in `host/coldstart.py` (pulls off, only `ui_in[3]` driven) | [host/coldstart.py](../host/coldstart.py), [ARCHITECTURE 10](architecture.md#10-host-link-chip-side) |

The UART echo script itself runs at 40 MHz unchanged apart from `CLK` (checked in simulation).

### 7.8 Not confirmed

| Point | Status |
|---|---|
| Project name and address | `tt_um_notcleo_jspe` is the repo's `top_module` ([info.yaml](../info.yaml)); the firmware takes names and addresses from its project index, which does not list Cleo |
| `danger_level` of the entry | If not safe, `enable(force=True)` is needed |
| 50 MHz from the RP2350 | Firmware math gives sys 100 MHz, PWM ÷2 (computed by running its function). Not run on a board |
| `machine.freq(f, f)` | In MicroPython `master` source; not confirmed in a specific TT UF2 |
| PLL change glitching the PWM clock | Inferred; the script does it in reset, so harmless either way |
| UART0 TX on GPIO18 (aux function) | MicroPython and pico-sdk sources say yes; not run on hardware |
| Cleo's link at 3.125 Mbaud on the chip | Simulation only (ISS here; RTL tests in the repo) |
| `PIO.gpio_base` in `uart.py`, `bridge.py`, `manchester.py` | Added after reading the MicroPython and pico-sdk sources (section 7.2); passes on the simulator with the same pin rules, not run on a board |
| `mpremote` while TT Commander is connected | Inferred from Commander's use of Web Serial |
| What the 7-segment display shows | Not covered |

## 8. Ethernet Pmod: parts and calculations

- Design note, 2026-12-16. **Not built and not tested**: no board exists, and every Cleo result quoted here is simulation ([LIMITS](limits.md)).
- Chip: Cleo, Tiny Tapeout, IHP 130 nm, 3.3 V digital I/O.

- Scope. Cleo does the MAC and the digital PHY on chip: Manchester encode/decode, framing, CRC, link pulses.
- The Pmod holds only analog line parts: RJ45 + magnetics, TX line driver and resistor network, RX line receiver (comparator with hysteresis), termination, bias and ESD.
- There is no RMII/MII PHY chip and no MAC chip on the Pmod.

Marks used below:
- [verify]: number taken from a secondary source or an estimate. Check it against the primary datasheet or IEEE 802.3 before release.
- [bench]: value to confirm or trim on the first board.

What Cleo itself does, checked against the RTL and the programs, is in section 8.5.

---

### 8.1 Block diagram and pin table

### 8.1.1 Block diagram

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/03_protocols/eth_pmod.dark.svg">
  <img alt="The Ethernet Pmod between Cleo and the RJ45 jack: transmit driver and resistors, receive termination, bias and comparator, with 11 numbered steps" src="../diagrams/03_protocols/eth_pmod.light.svg">
</picture>

*The analog path in 11 steps. Designed, not built. Schematic with every pin: [section 9](#10base-t-ethernet).*

| Part | Value | Connects to |
|---|---|---|
| R10, R11 | 1 kΩ pull-downs | TXP `uio[0]` and TXN `uio[1]` to GND |
| U1 line driver | SN74LVC125A, 2 gates per leg | TXP, TXN to R1 to R4 |
| R1 to R4 | 15 Ω, one per gate | U1 to C1, C2 |
| C1, C2 | 1 µF, DC block | R1 to R4 to TD+ / TD− of the jack |
| J1 MagJack | LPJ0011FBNL, two 1CT:1CT transformers with chokes | RJ45 pins 1, 2 (TX) and 3, 6 (RX) |
| R5, R6 | 2 x 49.9 Ω | RD+ and RD− to the bias point: 100 Ω termination |
| R7, R8 | 1 kΩ each, 1 µF | 3.3 V divider: 1.65 V for the RX centre tap and the midpoint of R5, R6 |
| Rin, Rf, Ra, Rb | values in section 8.4 | hysteresis network between R5, R6 and U2 |
| U2 comparator | TLV3501 | output through R9 (33 Ω) to RXD `uio[2]` |
| U3 ESD array | TPD4E05U06 | line side of both pairs to GND |

### 8.1.2 Pin table

- Checked against the tt-demo-pcb layout (J15, a 2×6 female socket, footprint PinSocket_2x06_P2.54mm_PMODHost1A): pads 1–4 = uio[0..3], 5 = GND, 6 = 3V3, 7–10 = uio[4..7], 11 = GND, 12 = 3V3, which is the standard Pmod numbering.
- The Pmod therefore needs a male 2×6 right-angle header.
- From the placement coordinates, pins 1–6 are the row farther from the board edge, with pin 1 at the right-hand end seen from the top with the edge toward you.
- Confirm against the silkscreen when you first plug in.

| Pmod pin | Cleo pin | uio_oe | Pmod net | Function |
|---|---|---|---|---|
| 1 | uio[0] | 1 while sending, else 0 | TXP | TX positive, to U1 gates A1, A2 |
| 2 | uio[1] | 1 while sending, else 0 | TXN | TX negative, to U1 gates A3, A4 |
| 3 | uio[2] | 0 (in) | RXD | Comparator output via 33 Ω |
| 4 | uio[3] | n/a | NC | Spare. Can carry TX_OE_N to U1 /OE in a later revision (not needed for this design) |
| 5 | n/a | n/a | GND | Ground |
| 6 | n/a | n/a | 3V3 | Pmod supply |
| 7–10 | uio[4..7] | n/a | NC | Left free for other protocols |
| 11 | n/a | n/a | GND | Ground |
| 12 | n/a | n/a | 3V3 | Pmod supply |

Board-level notes:
- On tt-demo-pcb, uio[0..2] also go straight to the RP2350 (pins 26/27/28, GPIO25/26/27) and to the 1×3 header J6. There are **no series resistors** on any uio net.
- Keep RP2350 GPIO25–27 as high-Z inputs while the Pmod is in use, and leave J6 unconnected.
- RJ45 wiring is MDI (a NIC, not a switch): TX on pins 1/2, RX on 3/6. Cleo has no auto-MDIX.
- Use a straight cable to a switch, or to a PC whose NIC does auto-MDIX.

---

### 8.2 Bill of materials

- Two build variants. **A (recommended)**: MagJack with integrated magnetics, which is the choice already made for this Pmod (LPJ0011FBNL).
- B: discrete transformer + plain RJ45, only if the MagJack can't be sourced.

### 8.2.1 Active parts and magnetics

| Ref | Part | Option 1 | Option 2 | Key spec | Why |
|---|---|---|---|---|---|
| J1 (A) | RJ45 + 10/100 magnetics | LINK-PP **LPJ0011FBNL** | HanRun **HR911105A**. Alternate: Pulse **J0011D01BNL** | 1CT:1CT TX and RX, IL ≤ 1 dB, RL ≥ 20 dB 1–10 MHz, 350 µH OCL, 1500 Vrms, Bob Smith network inside (LPJ0011FBNL) | Magnetics, CMC and chassis termination in one footprint. 1:1 is what all common MagJacks offer. Pinouts differ between options: check each footprint. LPJ0011FBNL's datasheet labels the centre taps only as P4 and P5; P4 = TX CT, P5 = RX CT is likely but **[verify]** by continuity on a sample or with LINK-PP |
| T1 (B) | 10/100 transformer | Pulse **H1102NLT** | Pulse **HX1188NLT** | 1CT:1CT, 350 µH, 1.5 kV | Only for variant B |
| J1 (B) | RJ45, no magnetics | Amphenol **RJHSE-5380** | Amphenol **RJHSE-5381** | Shielded, THT | Only for variant B |
| U1 | TX line driver | TI **SN74LVC125APWR** | Nexperia **74LVC125APW,118** | Quad buffer, ±24 mA, tpd 2.5 ns typ at 3.3 V, abs max ±50 mA per output | Keeps line current off Cleo's pads. Two gates per leg halve the driver resistance and the current per gate |
| U2 | RX comparator | TI **TLV3501AIDBVR** | TI **LMV7219M5X/NOPB** | TLV3501: 4.5 ns, 2.7–5.5 V, push-pull, rail-to-rail in, 6 mV internal hysteresis, offset ±6.5 mV max. LMV7219: 7 ns typ, 2.7–5 V, push-pull, 7 mV hysteresis, input common mode only up to VCC − 1 V typ | Fast enough that its delay spread (a few ns) is well under one 12.5 ns sample of Cleo. Push-pull output drives RXD directly. TLV3501 has a shutdown pin (DBV pin 6, active high): tie SHDN to GND to enable. Enabled below (V+) − 1.7 V, shut down above (V+) − 0.9 V |
| U3 | ESD array | TI **TPD4E05U06DQAR** | Littelfuse **SP3012-04UTG** | 4 ch, 0.5 pF, 5.5 V standoff | Low capacitance, so it doesn't load the 10 MHz signal. Place it only on nodes that stay within 0–3.3 V (see 2.3) |

### 8.2.2 Passives (generic 1 % 0603 thick film, X7R ceramics, any major brand)

| Ref | Value | Qty | Where | Why |
|---|---|---|---|---|
| R1–R4 | 15 Ω 1 % | 4 | One per U1 gate output | Sets TX amplitude (section 8.3). Trim 10–22 Ω **[bench]** |
| R10, R11 | 1.0 kΩ 1 % | 2 | TXP to GND, TXN to GND, at the U1 inputs | Cleo releases both pins when idle and in reset. Without pull-downs U1's inputs float (section 8.3.5) **[bench]** |
| C1, C2 | 1 µF X7R 16 V | 2 | In series with TD+ and TD− | DC block (section 8.3.4) |
| C3 | 220–470 pF C0G, **DNP** | 1 | Across TD+/TD− at the transformer | Optional edge softening for EMI. Leave unfitted at first |
| C4 | 100 nF | 1 | TX centre tap to GND | AC reference for the TX winding |
| R5, R6 | 49.9 Ω 1 % | 2 | RD+ to mid, mid to RD− | 100 Ω line termination |
| R7, R8 | 1.00 kΩ 1 % | 2 | 3V3 to VBIAS, VBIAS to GND | 1.65 V bias, 500 Ω Thevenin |
| C5, C6 | 1 µF + 100 nF | 2 | VBIAS to GND | Holds VBIAS steady against feedback current |
| Rin+, Rin− | 1.00 kΩ 1 % | 2 | RD+ to U2 IN+, RD− to U2 IN− | Isolate the line from the feedback network, limit input clamp current |
| Rf | 13.0 kΩ 1 % | 1 | U2 OUT to IN+ | Positive feedback (window width) |
| Ra | 5.11 kΩ 1 % | 1 | 3V3 to IN− | Window offset (upward) |
| Rb | 41.2 kΩ 1 % | 1 | IN− to GND | Trims the offset |
| R9 | 33 Ω | 1 | U2 OUT to Pmod pin 3 | Damps the fast (1.5 ns) comparator edge on the trace |
| C7–C9 | 100 nF, 100 nF, 1 µF | 3 | U1 VCC, U2 VCC, Pmod 3V3 entry | Decoupling. Put U2's 100 nF right at the pin |
| P1 | 2×6 right-angle male header, 2.54 mm | 1 | Pmod plug | Standard Pmod |
| (B only) | 75 Ω × 2 + 1 nF 2 kV | 3 | Line-side centre taps to chassis | Bob Smith termination (inside the MagJack in variant A) |

### 8.2.3 ESD placement rule

U3 diodes clamp to GND, so a node that swings below 0 V would forward-bias them.

| Node | DC level and swing | ESD here? |
|---|---|---|
| U1 side of C1/C2 (after R1–R4) | 0 to 3.3 V | Yes, 2 channels |
| Transformer side of C1/C2 | About 0 V ±1.25 V | **No** (goes negative) |
| RD+, RD− | 1.65 V ±1.4 V max (0.25–3.05 V) | Yes, 2 channels |

Rule of thumb: the magnetics' 1500 Vrms isolation handles cable-side ESD. U3 protects the PHY-side parts against what gets coupled through and against handling.

---

### 8.3 TX: driving 10BASE-T from 3.3 V CMOS

### 8.3.1 Target (IEEE 802.3 clause 14)

| Parameter | Requirement | Source |
|---|---|---|
| Peak differential output into 100 Ω | 2.2 V to 2.8 V | 14.3.1.2.1 (UNH-IOL MAU test suite; TI DP83848: 2.2/2.5/2.8 V) |
| Harmonics, all-ones pattern | Each ≥ 27 dB below the 10 MHz fundamental | 14.3.1.2.1 |
| Transmitter return loss, 5–10 MHz | ≥ 15 dB | 14.3.1.2.2 |
| Idle (silence) level | 0 mV ± 50 mV | 14.2.1.1 |
| Link test pulse (NLP) | About 100 ns wide, every 16 ± 8 ms when idle, must fit Fig. 14-12 template | 14.2.1.1, TI DP83848 / DP83825 |

### 8.3.2 Calculation

- Model: each leg is a Thevenin source swinging 0 or VCC through its resistance.
- With TXP and TXN complementary, the differential source is ±VCC with total resistance R_src = R_leg+ + R_leg−. With two gates in parallel per leg:

R_leg = (R_g + R_o) / 2, so R_src = R_g + R_o

where R_g is the per-gate resistor and R_o is one LVC gate's output resistance. With a 1:1 transformer into a 100 Ω line:

**V_line,pk = VCC × 100 / (100 + R_src) × 10^(−IL/20)**

Step 1, what R_src the spec allows (VCC = 3.3 V, IL = 0):

| Target V_line,pk | R_src = 100 × (3.3 / V − 1) |
|---|---|
| 2.8 V (max) | 17.9 Ω |
| 2.5 V (centre) | 32 Ω |
| 2.2 V (min) | 50 Ω |

Step 2, the driver's own R_o (SN74LVC125A datasheet, −40 to 85 °C):

| Datasheet point | Implied R_o |
|---|---|
| VOH ≥ 2.2 V at −24 mA, VCC = 3.0 V | ≤ 33 Ω (high side) |
| VOL ≤ 0.55 V at 24 mA, VCC = 3.0 V | ≤ 23 Ω (low side) |
| Typical at 25 °C, 3.3 V | about 10–15 Ω **[verify]**: neither TI's nor Nexperia's datasheet gives a typical figure, and the TI IBIS model couldn't be downloaded from here. The bench trim below covers it |

- Step 3, choose R_g. Corners: typ = 3.3 V, R_o 12 Ω, IL 0.5 dB. Low = 3.135 V, R_o 33 Ω, IL 1 dB.
- High = 3.465 V, R_o 6 Ω, IL 0 dB.

| R_g per gate | V_line,pk typ | Low corner | High corner | Peak current per gate (typ) | R_src typ | Return loss typ |
|---|---|---|---|---|---|---|
| 10 Ω | 2.55 V | 1.95 V | 2.99 V | 13.5 mA | 22 Ω | 3.9 dB |
| **15 Ω** | **2.45 V** | **1.89 V** | **2.86 V** | **13.0 mA** | **27 Ω** | **4.8 dB** |
| 22 Ω | 2.32 V | 1.80 V | 2.71 V | 12.3 mA | 34 Ω | 6.2 dB |

Pick: R_g = 15 Ω (4 resistors). Typical 2.45 V sits in the middle of 2.2–2.8 V. Each gate carries about 13 mA peak, about half its 24 mA rating.

- The corners fall outside 2.2–2.8 V because the datasheet R_o limits are wide. Real parts sit near the typical column.
- [bench] Put a 100 Ω resistor across RJ45 pins 1/2 (through a breakout), send all-ones, and measure peak differential with a differential probe.
- Move R_g within 10–22 Ω to land 2.4–2.6 V.

### 8.3.3 Why not drive straight from Cleo's pads

| Option | Problem |
|---|---|
| Cleo pins straight into resistors and transformer | Needs about 25 mA per pin at 3.3 V. TT's GPIO page rates the SKY130 pad at 4 mA. The IHP SG13G2 IO library has 4, 16 and 30 mA pad variants; which one ttihp uses for uio is **[verify]**. Even a 30 mA pad would run at its limit, so the buffer stays. The pad would sag and the amplitude would be unpredictable |
| 1:√2 step-up transformer, matched source | Matched gives 3.3/2 × 1.414 = 2.33 V with a proper 50 Ω reflected match, but no common 10/100 MagJack is 1:√2. A possible later improvement for return loss |
| **Buffer + 1:1 MagJack (chosen)** | Cleo's pads see only CMOS inputs. The amplitude is set by parts on the Pmod |

### 8.3.4 DC block and line states

| Item | Value and reason |
|---|---|
| C1, C2 = 1 µF per leg | Without them, a static TXP ≠ TXN (reset, bug, RP2350 fighting) puts 3.3 V across only R_src ≈ 27 Ω plus the winding's sub-ohm resistance. That's about 120 mA, over the 50 mA abs max per output. With them, DC current is zero. High-pass corner = 1 / (2π × 127 Ω × 0.5 µF) ≈ 2.5 kHz, far below 5–10 MHz. Rule: never DC-couple a CMOS driver into a transformer primary |
| Idle | Cleo releases TXP and TXN, R10 and R11 pull both to 0 → 0 V differential. Matches the 0 ± 50 mV silence requirement |
| NLP | TXP = 1, TXN = 0 for 100 ns (4 clocks at 40 MHz), then both released. Every 16 ms (8–24 ms allowed) while not sending frames |
| End of frame (TP_IDL) | Hold the positive level for at least 250 ns after the last bit (225 ns if measured down to 585 mV), then return to 0 V and stay within ±50 mV. Per 802.3 14.2.1.1 / 14.3.1.2.1, Fig. 14-10, as quoted in TI's DP83924B datasheet. Typical is 300 ns. Cleo holds it longer at 40 MHz (section 8.5) |
| Bit-rate accuracy | 10 Mb/s ± 0.01 % (±100 ppm) **[verify]**: TI's DP83924B specifies its 20 MHz reference at 0.01 %, but the 802.3 text itself wasn't readable from here. The 40 MHz clock must come from a crystal-derived source (RP2350 PLL from its crystal is fine). An RC oscillator won't do |

### 8.3.5 Pull-downs on TXP and TXN

- `eth_tx.s` drives the pair only during a frame or a link pulse.
- One engine pin drives TXP and its inverse drives TXN, so the program cannot drive both low. It releases them instead, and the Pmod has to pull them down.

The pull-down also sets how fast a pulse ends. Estimate for about 30 pF on the net (two U1 inputs, the Cleo and RP2350 pads, connector and trace) **[verify]** and a U1 switching point near 1.4 V:

| R10, R11 | Pulse end delayed by | Current while driven high | Verdict |
|---|---|---|---|
| 10 kΩ | about 260 ns | 0.3 mA | No: a 100 ns link pulse would last about 360 ns |
| **1.0 kΩ** | **about 26 ns** | **3.3 mA** | **Start here.** Below the 4 mA of the weakest pad variant |
| 470 Ω | about 12 ns | 7 mA | Only if the pad strength is confirmed |

- The falling edge is slow for an LVC input (about 20 ns/V at 1 kΩ).
- Check U1's input edge-rate limit **[verify]** and look for double edges at the end of a link pulse **[bench]**.
- A buffer with Schmitt-trigger inputs would remove the question.

### 8.3.6 Harmonics and return loss (not met, by design)

- A square ±V drive has its 3rd harmonic only about 9.5 dB below the fundamental. The spec wants 27 dB. Real PHYs shape the edge internally.
- C3 (DNP, 220–470 pF) adds a gentle pole near 16 MHz with 470 pF (R_src ∥ 100 Ω ≈ 21 Ω). It trims EMI but won't reach 27 dB.
- Source resistance 27 Ω against 100 Ω gives about 5 dB return loss vs the 15 dB required. In practice this matters little on short cables, because the far-end receiver is matched and there's little energy to re-reflect.

---

### 8.4 RX: line receiver, threshold, squelch, link pulses

### 8.4.1 Requirements (IEEE 802.3 clause 14)

| Parameter | Requirement | Source |
|---|---|---|
| Accept | Peak differential 585 mV to 3.1 V | 14.3.1.3.1; Intel 82555 datasheet |
| Reject (squelch) | Peak differential < 300 mV treated as no signal | 14.3.1.3.2; Intel 82555 datasheet |
| Jitter tolerance | Accept 13.5 ns jitter (wide pulses 73–127 ns, narrow 23–77 ns between zero crossings) | 14.3.1.3.1 (UNH-IOL) |
| link_test_min | 2–7 ms | 14.2.1.7 |
| link_test_max | 25–150 ms | 14.2.1.7 |
| link_loss | 50–150 ms | 14.2.1.7 |

### 8.4.2 Comparator choice

| | TLV3501 (Option 1) | LMV7219 (Option 2) |
|---|---|---|
| Propagation delay | 4.5 ns typ (20 mV overdrive), 7.5 ns at 5 mV | 7 ns typ |
| Supply | 2.7–5.5 V | 2.7–5 V |
| Output | Push-pull, 1.5 ns edges | Push-pull, 1.3 ns edges |
| Input range | (V−) − 0.2 V to (V+) − 0.2 V, so up to 3.1 V at 3.3 V. Worst IN+ peak here is about 3.07 V, just inside | Down to 0.2 V below GND, up to VCC − 1 V typ (VCC − 1.2 V min), about 2.1–2.3 V at 3.3 V |
| Internal hysteresis | 6 mV | 7 mV typ (2.7 V), 7.5 mV (5 V) |
| Verdict | **Use this.** Fastest, best-characterised | Fallback only with VBIAS lowered to about 1.1–1.2 V and the window resistors re-solved, because large signals at VBIAS 1.65 V exceed its input range (SOT-23-5, different pinout) |

- Rule of thumb: pick a comparator whose delay spread over overdrive is well under one sample period. Here that's 12.5 ns (40 MHz, both edges). Both parts qualify.
- Slower "fast" comparators (40 ns class) add data-dependent delay and should be avoided.

### 8.4.3 Why an offset window (idle = low)

| Window type | Behaviour | Problem |
|---|---|---|
| Symmetric, ±V_th around 0 | Rises at +V_th, falls at −V_th. Clean timing (both edges delayed equally) | Every frame ends with a positive TP_IDL, so RXD stays **high** in idle. The next NLP is also positive, so it produces **no edge** and Cleo can't see link pulses |
| **Offset, both thresholds positive (chosen)** | Rises above +400 mV, falls below +130 mV. Returning to 0 V always brings RXD low | Some duty-cycle distortion on weak signals (4.5). Fine for short cables |

So in idle RXD = 0, a frame is a burst of edges, and an NLP is a clean, isolated high pulse about 100 ns wide.

### 8.4.4 Threshold calculation

Network:
- IN+ = RD+ through Rin (1.00 kΩ), plus output feedback through Rf (13.0 kΩ).
- IN− = RD− through Rin (1.00 kΩ), plus Ra (5.11 kΩ) to 3.3 V and Rb (41.2 kΩ) to GND.
- RD± = VBIAS ± V_d/2, with VBIAS = 1.65 V.

Node equations (comparator input current about 2 pA, ignored):

- V_IN+ = (V_RD+/Rin + V_out/Rf) / (1/Rin + 1/Rf)
- V_IN− = (V_RD−/Rin + VCC/Ra) / (1/Rin + 1/Ra + 1/Rb)

Solve V_IN+ = V_IN− for V_d with V_out = 0 (rising threshold) and V_out = VCC (falling threshold):

| Case | Rising (RXD 0→1) | Falling (RXD 1→0) | Window |
|---|---|---|---|
| Nominal, VCC 3.3 V | **+400 mV** | **+130 mV** | 270 mV |
| VCC −5 % (3.135 V) | +380 mV | +124 mV | ratiometric |
| VCC +5 % (3.465 V) | +420 mV | +137 mV | ratiometric |
| VBIAS 100 mV high | +388 mV | +118 mV | small CM sensitivity |

For reference, the plain symmetric version (Rf to IN+, IN− fed back to VBIAS through an equal Rf) gives V_th = ±(VCC/2) × Rin/Rf.

Check against the spec:

| Check | Result |
|---|---|
| Squelch: noise < 300 mV peak must not toggle RXD | Rising threshold ≥ 380 mV at worst VCC, so 80 mV margin |
| Accept ≥ 585 mV | Crosses 400 mV, so 165 mV margin |
| Idle returns low | Falling threshold +124 to +137 mV, above 0 V |
| Comparator offset (±6.5 mV max) | Under 2 % of the window, negligible |

Side effects (all small):

| Effect | Size |
|---|---|
| Input RC (Rin∥Rf ≈ 0.93 kΩ with about 7 pF pin + stray) | About 6 ns, corner about 25 MHz. Keep Rin within 1 kΩ |
| Signal attenuation at the pins (Rf/(Rin+Rf)) | 0.93, cancels in the threshold maths |
| DC current from Ra and Rf into the RD nodes | About 0.28 mA steady + 0.13 mA following RXD. Through the 500 Ω VBIAS divider this moves the common mode about 140 mV, which shifts the rising threshold by under 20 mV. That's why the bias divider is 1 kΩ/1 kΩ with 1 µF, not 10 kΩ |
| Input overdrive | RD± stay within 0.25–3.05 V. Rin limits clamp current far below the 10 mA the TLV3501 allows |

### 8.4.5 Timing distortion vs signal size

Rising edges are detected late (at +400 mV) and falling edges early (at +130 mV), so high pulses shrink. Estimate with a 10 MHz sine of peak A: t = asin(V_th/A) / (2π × 10 MHz).

| Received peak A | Rising delay | Falling advance | High pulse shortened by | vs 12.5 ns sample |
|---|---|---|---|---|
| 2.5 V | 2.6 ns | 0.8 ns | 3.4 ns | well inside |
| 1.5 V | 4.3 ns | 1.4 ns | 5.7 ns | inside |
| 1.0 V | 6.5 ns | 2.1 ns | 8.6 ns | inside |
| 0.75 V | 9.0 ns | 2.8 ns | 11.7 ns | about one sample |
| 0.585 V | 12.0 ns | 3.6 ns | 15.5 ns | over one sample |

- Against Cleo's receiver: it accepts up to 12 ns of peak edge displacement, counted as half the pulse distortion plus the jitter ([LOG_INDEX](log_index.md)).
- At 0.585 V the distortion alone takes 7.8 ns and leaves about 4 ns for jitter; at 1.0 V it takes 4.3 ns and leaves about 7 ns.

- Rough cable estimate (Cat5e horizontal cable, 6.5 dB/100 m at 10 MHz per TIA/EIA-568-B.2 Table 5, 20 °C; patch cords and heat add loss; 2.45 V launch): 10 m ≈ 2.3 V, 30 m ≈ 2.0 V, 50 m ≈ 1.7 V, 100 m ≈ 1.2 V before inter-symbol effects.
- Design target: ≤ 30 m. Rule of thumb: keep the edge distortion under one sample of the receiver clock.

The decoder in Cleo follows the mid-bit edges with a slow loop (gain 1/8) and takes the bit from the edge direction, so it does not depend on a fixed sample point ([eth_rx.md](spec/eth_rx.md), section 3).

### 8.4.6 Squelch split: analog vs Cleo

| Layer | What it rejects |
|---|---|
| Analog window (this Pmod) | Anything under about 380 mV peak, so crosstalk and noise never toggle RXD |
| Cleo RTL | A frame starts only after 16 mid-bit edges in a row with alternating bits, then the start-of-frame delimiter. A single pulse never starts a frame |

### 8.4.7 Link pulse handling (needed for a link at all)

| Item | Note |
|---|---|
| Cleo sends NLPs | `eth_tx.s` sends one every 16 ms between frames. Without them the switch or NIC declares link fail and sends nothing |
| Checking the partner's NLPs | The receive block ignores them. `lp_rx.s` on another engine reports link up after 3 pulses spaced 4 to 100 ms and link down after 100 ms of silence. It has not been run together with `eth_tx.s` and the receive block |
| Fast link pulses (FLP) from autoneg partners | Bursts of 17–33 pulses (17 clock + up to 16 data), 62.5 ± 7 µs between pulse positions, every 16 ± 8 ms (clause 28, UNH-IOL). Treat as link activity, not data. The partner sees Cleo's plain NLPs and falls back to 10BASE-T half duplex by parallel detection |
| Duplex | Expect **half duplex** from a partner that autonegotiates. Cleo sends and receives independently and does not detect collisions, so a frame can be lost when both sides send at once |

---

### 8.5 What Cleo does today

Checked on 2026-12-16 against the RTL, the programs and their tests. Nothing here needs a change to the chip.

| Assumption of this design | Cleo | Where |
|---|---|---|
| Sends link pulses of about 100 ns every 16 ± 8 ms | Yes: 100 ns, every 16.06 ms when no frame is sent | `eth_tx.s`, `test_eth_tx.py` |
| Holds TP_IDL for at least 250 ns | Yes. The last high level lasts 400 to 500 ns at 20 MHz and **800 to 900 ns at 40 MHz** (up to one half-bit of the last data bit included). That is longer than the typical 300 ns, and an upper limit in 802.3 was not checked | simulator, `eth_tx.s` at both clocks |
| TXP and TXN both low when idle | **Only with R10 and R11**: the program releases both pins | `eth_tx.s`, section 8.3.5 |
| Receives with a comparator output that idles low | Yes | [eth_rx.md](spec/eth_rx.md), section 1 |
| Ignores isolated link pulses | Yes: no frame and no drop count | `test_eth_rx_iss.py` (RX4) |
| Samples RXD on both edges of 40 MHz | Yes. Receive works only at 40 MHz, so transmit must use its 40 MHz build (`CLK_HZ=40000000`). Both edges need a 50 % duty cycle: the RP2350's system clock must be an even multiple of 40 MHz (for example 80 MHz ÷ 2), which `host/examples/eth_arp.py` asserts. An odd divider such as 120 MHz ÷ 3 moves the falling edge by 4.17 ns and shortens the half-cycle path from 12.5 to 8.33 ns, a third of the receiver's 12 ns edge budget (not simulated: the models use a 50 % clock) | `jspe_eth_smp.v` |
| Corrects a swapped receive pair | No: there is no polarity correction. RD+ and RD− must be wired as in section 8.1 | `jspe_eth_dpll.v` |
| Detects collisions | No | [LIMITS](limits.md) |
| Watches the partner's link pulses while frames run | Not tested together | `lp_rx.s`, section 8.4.7 |

---

### 8.6 Risks and limits

| # | Risk | Effect | Mitigation |
|---|---|---|---|
| 1 | **Compliance not claimed** | Harmonics (≥27 dB), TX return loss (≥15 dB) and the TX template are not met by design. 100 m reach not guaranteed | State "10BASE-T compatible, not compliant" in the docs. Demo on short cables |
| 2 | Cable length | Timing distortion grows as the signal shrinks (4.5) | Target ≤ 30 m Cat5e. Demo with 1–3 m |
| 3 | U1 inputs float when Cleo is idle or in reset | Random line drive, no clean silence | R10 and R11 (3.5). Cleo's link pulses are done in `eth_tx.s` |
| 4 | Clock accuracy | Over ±100 ppm, partner rejects frames; an uneven duty cycle eats the receiver's edge budget | Crystal-derived 40 MHz from an even divider (50 % duty) |
| 5 | Half duplex and collisions | Frames lost on a busy shared segment | Point-to-point to a switch port or PC. Cleo has no collision detection |
| 6 | No auto-MDIX | Link fails with the wrong cable to a non-MDIX peer | Straight cable to a switch. Most PC NICs auto-MDIX |
| 7 | Buffer R_o spread | Amplitude 1.9–2.9 V over datasheet corners | Trim R_g on the bench (3.2) |
| 8 | Demo-board sharing of uio pins | RP2350 fighting TXP/TXN, or series resistors slowing RXD | No series resistors on uio (checked). Keep RP2350 GPIO25–27 high-Z and J6 unconnected |
| 9 | Part supply | The MagJack may not be available when the board is made | Footprint-check HR911105A / J0011D01BNL as drop-in fallbacks |
| 10 | MagJack pin details | TX/RX centre-tap pins (P4/P5) not named TX/RX in the datasheet | Continuity-check a sample or ask LINK-PP before layout |

---

### 8.7 Sources

Standard and test references
- IEEE 802.3 clause 14 (10BASE-T), via UNH-IOL MAU Test Suite v5.2: https://www.iol.unh.edu/sites/default/files/testsuites/ethernet/CL14_MAU/MAU_Test_Suite_v5.2.pdf
- UNH-IOL 10BASE-Te MAU Test Suite v1.1: https://www.iol.unh.edu/sites/default/files/testsuites/ethernet/CL14_MAU/10BASE-Te_MAU_Test_Suite_v1.1.pdf
- Intel 82555 datasheet (585 mV–3.1 V accept, <300 mV reject): https://www.manualslib.com/manual/77778/Intel-82555.html?page=26
- TI DP83848C electrical specs (10M TX 2.2/2.5/2.8 V, NLP 100 ns / 16 ms): https://www.ti.com/document-viewer/DP83848C/datasheet/specifications
- TI DP83924B datasheet (TP_IDL hold 250 ns, 225 ns to 585 mV; 0.01 % reference)
- UNH-IOL Clause 28 auto-negotiation knowledgebase (FLP timing): https://www.iol.unh.edu/services/testing/ethernet/knowledgebase/Clause_28_Auto-Negotiation.pdf
- TIA/EIA-568-B.2, Table 5 (Cat5e cable insertion loss)
- TI DP83825I datasheet (squelch timing qualification, NLP): https://www.ti.com/document-viewer/lit/html/SNLS638B/GUID-02EC4A6A-B7D7-45B8-AEAE-909D4E617FB9

Parts
- LINK-PP LPJ0011FBNL datasheet: https://m.rj45-modularjack.com/photo/rj45-modularjack/document/71925/LPJ0011FBNL.pdf
- TI SN74LVC125A datasheet: https://www.ti.com/lit/gpn/SN74LVC125A
- TI TLV3501 datasheet: https://www.ti.com/lit/gpn/TLV3501 (specs incl. SHDN levels: https://www.ti.com/document-viewer/TLV3501/datasheet/specifications ; pins: https://www.ti.com/document-viewer/TLV3501/datasheet/pin_configuration_and_functions)
- TI LMV7219 datasheet: https://www.ti.com/document-viewer/LMV7219/datasheet/specifications
- TI TPD4E05U06: https://www.ti.com/product/TPD4E05U06

Board
- Tiny Tapeout pinouts (uio rows): https://www.tinytapeout.com/specs/pinouts
- Tiny Tapeout GPIO (SKY130 pad 4 mA; no IHP figure): https://tinytapeout.com/specs/gpio
- Tiny Tapeout demo PCB files (layout and RP2350 sheet read at commit bbf3dd1): https://github.com/TinyTapeout/tt-demo-pcb
- IHP SG13G2 IO drive strengths: https://ihp-open-pdk-docs.readthedocs.io/en/latest/contents/io_library/02_drive_strength.html

## 9. Schematics and wiring guides

One schematic and one wiring guide per protocol that needs parts, drawn from [diagrams/gen/parts.py](../diagrams/gen/parts.py). Every program's pads: [PROTOCOLS](protocols.md).

<a id="wire-i2c"></a>

### I2C, SMBus

Parts: 2 pull-ups to 3.3 V: 4.7 kΩ (400 kHz), 2.2 kΩ for long wires or 1 MHz.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/i2c_schematic.dark.svg">
  <img alt="I2C, SMBus: schematic" src="../diagrams/06_schematics/i2c_schematic.light.svg">
</picture>

*I2C, SMBus: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/i2c_wiring.dark.svg">
  <img alt="I2C, SMBus: wiring" src="../diagrams/07_wiring/i2c_wiring.light.svg">
</picture>

*I2C, SMBus: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-spi_cs"></a>

### SPI with four chip selects (NCS=4)

Parts: 4.7 kΩ pull-up on each CS line.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spi_cs_schematic.dark.svg">
  <img alt="SPI with four chip selects (NCS=4): schematic" src="../diagrams/06_schematics/spi_cs_schematic.light.svg">
</picture>

*SPI with four chip selects (`NCS=4`): schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/spi_cs_wiring.dark.svg">
  <img alt="SPI with four chip selects (NCS=4): wiring" src="../diagrams/07_wiring/spi_cs_wiring.light.svg">
</picture>

*SPI with four chip selects (`NCS=4`): wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-qspi"></a>

### Quad SPI flash

Parts: Pull-ups on IO2 and IO3.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/qspi_schematic.dark.svg">
  <img alt="Quad SPI flash: schematic" src="../diagrams/06_schematics/qspi_schematic.light.svg">
</picture>

*Quad SPI flash: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/qspi_wiring.dark.svg">
  <img alt="Quad SPI flash: wiring" src="../diagrams/07_wiring/qspi_wiring.light.svg">
</picture>

*Quad SPI flash: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-sd"></a>

### SD card (SPI mode)

Parts: 3.3 V card socket, pull-up on MISO.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/sd_schematic.dark.svg">
  <img alt="SD card (SPI mode): schematic" src="../diagrams/06_schematics/sd_schematic.light.svg">
</picture>

*SD card (SPI mode): schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/sd_wiring.dark.svg">
  <img alt="SD card (SPI mode): wiring" src="../diagrams/07_wiring/sd_wiring.light.svg">
</picture>

*SD card (SPI mode): wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-rs485"></a>

### RS-485, Modbus RTU, DMX512, PROFIBUS

Parts: 3.3 V RS-485 transceiver, DE and /RE both on `uo_out[1]`.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/rs485_schematic.dark.svg">
  <img alt="RS-485, Modbus RTU, DMX512, PROFIBUS: schematic" src="../diagrams/06_schematics/rs485_schematic.light.svg">
</picture>

*RS-485, Modbus RTU, DMX512, PROFIBUS: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/rs485_wiring.dark.svg">
  <img alt="RS-485, Modbus RTU, DMX512, PROFIBUS: wiring" src="../diagrams/07_wiring/rs485_wiring.light.svg">
</picture>

*RS-485, Modbus RTU, DMX512, PROFIBUS: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-rs232"></a>

### RS-232

Parts: RS-232 level transceiver.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/rs232_schematic.dark.svg">
  <img alt="RS-232: schematic" src="../diagrams/06_schematics/rs232_schematic.light.svg">
</picture>

*RS-232: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/rs232_wiring.dark.svg">
  <img alt="RS-232: wiring" src="../diagrams/07_wiring/rs232_wiring.light.svg">
</picture>

*RS-232: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-lin"></a>

### LIN

Parts: LIN transceiver with 3.3 V logic, 12 V bus supply.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/lin_schematic.dark.svg">
  <img alt="LIN: schematic" src="../diagrams/06_schematics/lin_schematic.light.svg">
</picture>

*LIN: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/lin_wiring.dark.svg">
  <img alt="LIN: wiring" src="../diagrams/07_wiring/lin_wiring.light.svg">
</picture>

*LIN: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-midi"></a>

### MIDI

Parts: Current-loop driver (OUT), opto-isolator (IN).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/midi_schematic.dark.svg">
  <img alt="MIDI: schematic" src="../diagrams/06_schematics/midi_schematic.light.svg">
</picture>

*MIDI: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/midi_wiring.dark.svg">
  <img alt="MIDI: wiring" src="../diagrams/07_wiring/midi_wiring.light.svg">
</picture>

*MIDI: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-irda"></a>

### IrDA SIR

Parts: SIR transceiver (LED driver and receiver).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/irda_schematic.dark.svg">
  <img alt="IrDA SIR: schematic" src="../diagrams/06_schematics/irda_schematic.light.svg">
</picture>

*IrDA SIR: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/irda_wiring.dark.svg">
  <img alt="IrDA SIR: wiring" src="../diagrams/07_wiring/irda_wiring.light.svg">
</picture>

*IrDA SIR: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-hd"></a>

### Single-wire UART, UPDI, SDI-12

Parts: Pull-up on the wire; SDI-12: 5 V translator that follows the pad direction.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/hd_schematic.dark.svg">
  <img alt="Single-wire UART, UPDI, SDI-12: schematic" src="../diagrams/06_schematics/hd_schematic.light.svg">
</picture>

*Single-wire UART, UPDI, SDI-12: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/hd_wiring.dark.svg">
  <img alt="Single-wire UART, UPDI, SDI-12: wiring" src="../diagrams/07_wiring/hd_wiring.light.svg">
</picture>

*Single-wire UART, UPDI, SDI-12: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-iso7816"></a>

### ISO 7816 smart card

Parts: Card socket, pull-up on I/O, 3 V card supply.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/iso7816_schematic.dark.svg">
  <img alt="ISO 7816 smart card: schematic" src="../diagrams/06_schematics/iso7816_schematic.light.svg">
</picture>

*ISO 7816 smart card: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/iso7816_wiring.dark.svg">
  <img alt="ISO 7816 smart card: wiring" src="../diagrams/07_wiring/iso7816_wiring.light.svg">
</picture>

*ISO 7816 smart card: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-can"></a>

### CAN with a transceiver (XCVR=1)

Parts: 3.3 V CAN transceiver (not a 5 V-only part), 10 kΩ pull-up on TXD, 120 Ω termination at each end of the bus.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/can_schematic.dark.svg">
  <img alt="CAN with a transceiver (XCVR=1): schematic" src="../diagrams/06_schematics/can_schematic.light.svg">
</picture>

*CAN with a transceiver (`XCVR=1`): schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/can_wiring.dark.svg">
  <img alt="CAN with a transceiver (XCVR=1): wiring" src="../diagrams/07_wiring/can_wiring.light.svg">
</picture>

*CAN with a transceiver (`XCVR=1`): wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-can_bench"></a>

### CAN bench bus, no transceiver

Parts: 1 pull-up, 2.2 kΩ to 3.3 V.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/can_bench_schematic.dark.svg">
  <img alt="CAN bench bus, no transceiver: schematic" src="../diagrams/06_schematics/can_bench_schematic.light.svg">
</picture>

*CAN bench bus, no transceiver: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/can_bench_wiring.dark.svg">
  <img alt="CAN bench bus, no transceiver: wiring" src="../diagrams/07_wiring/can_bench_wiring.light.svg">
</picture>

*CAN bench bus, no transceiver: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-j1850"></a>

### SAE J1850 (VPW, PWM)

Parts: J1850 bus transceiver.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/j1850_schematic.dark.svg">
  <img alt="SAE J1850 (VPW, PWM): schematic" src="../diagrams/06_schematics/j1850_schematic.light.svg">
</picture>

*SAE J1850 (VPW, PWM): schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/j1850_wiring.dark.svg">
  <img alt="SAE J1850 (VPW, PWM): wiring" src="../diagrams/07_wiring/j1850_wiring.light.svg">
</picture>

*SAE J1850 (VPW, PWM): wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-ws2812"></a>

### WS2812, SK6812 strip at 5 V

Parts: 74AHCT1G125 buffer (OE to GND), 330 Ω series resistor, 5 V supply with ≥ 470 µF.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/ws2812_schematic.dark.svg">
  <img alt="WS2812, SK6812 strip at 5 V: schematic" src="../diagrams/06_schematics/ws2812_schematic.light.svg">
</picture>

*WS2812, SK6812 strip at 5 V: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/ws2812_wiring.dark.svg">
  <img alt="WS2812, SK6812 strip at 5 V: wiring" src="../diagrams/07_wiring/ws2812_wiring.light.svg">
</picture>

*WS2812, SK6812 strip at 5 V: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-buf5"></a>

### APA102, servo, PPM, DShot, SENT output at 5 V

Parts: 74AHCT buffer, 5 V supply.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/buf5_schematic.dark.svg">
  <img alt="APA102, servo, PPM, DShot, SENT output at 5 V: schematic" src="../diagrams/06_schematics/buf5_schematic.light.svg">
</picture>

*APA102, servo, PPM, DShot, SENT output at 5 V: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/buf5_wiring.dark.svg">
  <img alt="APA102, servo, PPM, DShot, SENT output at 5 V: wiring" src="../diagrams/07_wiring/buf5_wiring.light.svg">
</picture>

*APA102, servo, PPM, DShot, SENT output at 5 V: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-onewire"></a>

### 1-Wire, DHT22

Parts: 4.7 kΩ pull-up to 3.3 V.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/onewire_schematic.dark.svg">
  <img alt="1-Wire, DHT22: schematic" src="../diagrams/06_schematics/onewire_schematic.light.svg">
</picture>

*1-Wire, DHT22: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/onewire_wiring.dark.svg">
  <img alt="1-Wire, DHT22: wiring" src="../diagrams/07_wiring/onewire_wiring.light.svg">
</picture>

*1-Wire, DHT22: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-cec"></a>

### HDMI-CEC

Parts: 27 kΩ pull-up to 3.3 V, series protection, HDMI connector.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/cec_schematic.dark.svg">
  <img alt="HDMI-CEC: schematic" src="../diagrams/06_schematics/cec_schematic.light.svg">
</picture>

*HDMI-CEC: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/cec_wiring.dark.svg">
  <img alt="HDMI-CEC: wiring" src="../diagrams/07_wiring/cec_wiring.light.svg">
</picture>

*HDMI-CEC: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-ps2"></a>

### PS/2

Parts: A pull-up on CLK and on DATA.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/ps2_schematic.dark.svg">
  <img alt="PS/2: schematic" src="../diagrams/06_schematics/ps2_schematic.light.svg">
</picture>

*PS/2: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/ps2_wiring.dark.svg">
  <img alt="PS/2: wiring" src="../diagrams/07_wiring/ps2_wiring.light.svg">
</picture>

*PS/2: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-od_one"></a>

### TM1637 display, SWIM

Parts: Pull-up to 3.3 V on the data wire (DIO, SWIM).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/od_one_schematic.dark.svg">
  <img alt="TM1637 display, SWIM: schematic" src="../diagrams/06_schematics/od_one_schematic.light.svg">
</picture>

*TM1637 display, SWIM: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/od_one_wiring.dark.svg">
  <img alt="TM1637 display, SWIM: wiring" src="../diagrams/07_wiring/od_one_wiring.light.svg">
</picture>

*TM1637 display, SWIM: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-swd"></a>

### SWD

Parts: Pull-up on SWDIO.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/swd_schematic.dark.svg">
  <img alt="SWD: schematic" src="../diagrams/06_schematics/swd_schematic.light.svg">
</picture>

*SWD: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/swd_wiring.dark.svg">
  <img alt="SWD: wiring" src="../diagrams/07_wiring/swd_wiring.light.svg">
</picture>

*SWD: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-mdio"></a>

### MDIO

Parts: 1.5 kΩ pull-up on MDIO.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/mdio_schematic.dark.svg">
  <img alt="MDIO: schematic" src="../diagrams/06_schematics/mdio_schematic.light.svg">
</picture>

*MDIO: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/mdio_wiring.dark.svg">
  <img alt="MDIO: wiring" src="../diagrams/07_wiring/mdio_wiring.light.svg">
</picture>

*MDIO: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-mii"></a>

### MII transmit, 10 Mbit/s

Parts: MII PHY chip, pull-down on TX_EN.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/mii_schematic.dark.svg">
  <img alt="MII transmit, 10 Mbit/s: schematic" src="../diagrams/06_schematics/mii_schematic.light.svg">
</picture>

*MII transmit, 10 Mbit/s: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/mii_wiring.dark.svg">
  <img alt="MII transmit, 10 Mbit/s: wiring" src="../diagrams/07_wiring/mii_wiring.light.svg">
</picture>

*MII transmit, 10 Mbit/s: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-lpc"></a>

### LPC bus, SEGA Maple

Parts: Pull-ups on LAD[3:0]; Maple: on both lines.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/lpc_schematic.dark.svg">
  <img alt="LPC bus, SEGA Maple: schematic" src="../diagrams/06_schematics/lpc_schematic.light.svg">
</picture>

*LPC bus, SEGA Maple: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/lpc_wiring.dark.svg">
  <img alt="LPC bus, SEGA Maple: wiring" src="../diagrams/07_wiring/lpc_wiring.light.svg">
</picture>

*LPC bus, SEGA Maple: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-ir"></a>

### Infrared remote control

Parts: Transmit: IR LED with a transistor driver; receive: 3.3 V demodulating receiver module (36 to 40 kHz).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/ir_schematic.dark.svg">
  <img alt="Infrared remote control: schematic" src="../diagrams/06_schematics/ir_schematic.light.svg">
</picture>

*Infrared remote control: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/ir_wiring.dark.svg">
  <img alt="Infrared remote control: wiring" src="../diagrams/07_wiring/ir_wiring.light.svg">
</picture>

*Infrared remote control: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-div5"></a>

### HC-SR04, HX711, SENT, Wiegand input from 5 V parts

Parts: Divider or level shifter on every 5 V input.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/div5_schematic.dark.svg">
  <img alt="HC-SR04, HX711, SENT, Wiegand input from 5 V parts: schematic" src="../diagrams/06_schematics/div5_schematic.light.svg">
</picture>

*HC-SR04, HX711, SENT, Wiegand input from 5 V parts: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/div5_wiring.dark.svg">
  <img alt="HC-SR04, HX711, SENT, Wiegand input from 5 V parts: wiring" src="../diagrams/07_wiring/div5_wiring.light.svg">
</picture>

*HC-SR04, HX711, SENT, Wiegand input from 5 V parts: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-wiegand"></a>

### Wiegand output to a 5 V panel

Parts: Open-collector buffer on D0 and D1.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/wiegand_schematic.dark.svg">
  <img alt="Wiegand output to a 5 V panel: schematic" src="../diagrams/06_schematics/wiegand_schematic.light.svg">
</picture>

*Wiegand output to a 5 V panel: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/wiegand_wiring.dark.svg">
  <img alt="Wiegand output to a 5 V panel: wiring" src="../diagrams/07_wiring/wiegand_wiring.light.svg">
</picture>

*Wiegand output to a 5 V panel: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-dali"></a>

### DALI

Parts: Opto-isolated DALI interface, bus power supply (16 V: never on a pad).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/dali_schematic.dark.svg">
  <img alt="DALI: schematic" src="../diagrams/06_schematics/dali_schematic.light.svg">
</picture>

*DALI: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/dali_wiring.dark.svg">
  <img alt="DALI: wiring" src="../diagrams/07_wiring/dali_wiring.light.svg">
</picture>

*DALI: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-psi5"></a>

### PSI5

Parts: Sensor side: current-loop transmitter and sync-pulse comparator; ECU side: current comparator.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/psi5_schematic.dark.svg">
  <img alt="PSI5: schematic" src="../diagrams/06_schematics/psi5_schematic.light.svg">
</picture>

*PSI5: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/psi5_wiring.dark.svg">
  <img alt="PSI5: wiring" src="../diagrams/07_wiring/psi5_wiring.light.svg">
</picture>

*PSI5: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-i2s"></a>

### I2S

Parts: 3.3 V I2S DAC or ADC module.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/i2s_schematic.dark.svg">
  <img alt="I2S: schematic" src="../diagrams/06_schematics/i2s_schematic.light.svg">
</picture>

*I2S: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/i2s_wiring.dark.svg">
  <img alt="I2S: wiring" src="../diagrams/07_wiring/i2s_wiring.light.svg">
</picture>

*I2S: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-spdif"></a>

### S/PDIF, SMPTE LTC, Differential Manchester

Parts: Line driver and line receiver (coax, optical or transformer; LTC: level shifter and comparator).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spdif_schematic.dark.svg">
  <img alt="S/PDIF, SMPTE LTC, Differential Manchester: schematic" src="../diagrams/06_schematics/spdif_schematic.light.svg">
</picture>

*S/PDIF, SMPTE LTC, Differential Manchester: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/spdif_wiring.dark.svg">
  <img alt="S/PDIF, SMPTE LTC, Differential Manchester: wiring" src="../diagrams/07_wiring/spdif_wiring.light.svg">
</picture>

*S/PDIF, SMPTE LTC, Differential Manchester: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-rs422"></a>

### SSI and BiSS-C encoders, IRIG-B

Parts: RS-422 driver and receiver.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/rs422_schematic.dark.svg">
  <img alt="SSI and BiSS-C encoders, IRIG-B: schematic" src="../diagrams/06_schematics/rs422_schematic.light.svg">
</picture>

*SSI and BiSS-C encoders, IRIG-B: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/rs422_wiring.dark.svg">
  <img alt="SSI and BiSS-C encoders, IRIG-B: wiring" src="../diagrams/07_wiring/rs422_wiring.light.svg">
</picture>

*SSI and BiSS-C encoders, IRIG-B: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-spw"></a>

### SpaceWire

Parts: LVDS drivers and receivers.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spw_schematic.dark.svg">
  <img alt="SpaceWire: schematic" src="../diagrams/06_schematics/spw_schematic.light.svg">
</picture>

*SpaceWire: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/spw_wiring.dark.svg">
  <img alt="SpaceWire: wiring" src="../diagrams/07_wiring/spw_wiring.light.svg">
</picture>

*SpaceWire: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-rfid"></a>

### EM4100 RFID, Qi backchannel

Parts: Sender: load-modulation switch and coil; receiver: coil, envelope detector and comparator.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/rfid_schematic.dark.svg">
  <img alt="EM4100 RFID, Qi backchannel: schematic" src="../diagrams/06_schematics/rfid_schematic.light.svg">
</picture>

*EM4100 RFID, Qi backchannel: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/rfid_wiring.dark.svg">
  <img alt="EM4100 RFID, Qi backchannel: wiring" src="../diagrams/07_wiring/rfid_wiring.light.svg">
</picture>

*EM4100 RFID, Qi backchannel: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-usb_dev"></a>

### USB low speed, device

Parts: 2 series resistors 27 Ω, 1.5 kΩ from `uio[6]` to D−, micro-USB connector.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/usb_dev_schematic.dark.svg">
  <img alt="USB low speed, device: schematic" src="../diagrams/06_schematics/usb_dev_schematic.light.svg">
</picture>

*USB low speed, device: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/usb_dev_wiring.dark.svg">
  <img alt="USB low speed, device: wiring" src="../diagrams/07_wiring/usb_dev_wiring.light.svg">
</picture>

*USB low speed, device: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-usb_host"></a>

### USB low speed, host

Parts: 2 pull-downs 15 kΩ, 5 V on VBUS, USB connector.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/usb_host_schematic.dark.svg">
  <img alt="USB low speed, host: schematic" src="../diagrams/06_schematics/usb_host_schematic.light.svg">
</picture>

*USB low speed, host: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/usb_host_wiring.dark.svg">
  <img alt="USB low speed, host: wiring" src="../diagrams/07_wiring/usb_host_wiring.light.svg">
</picture>

*USB low speed, host: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-eth"></a>

### 10BASE-T Ethernet

Parts: Pmod with line driver, 1 kΩ pull-downs, comparator with hysteresis, RJ45 with magnetics; designed, not built.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/eth_schematic.dark.svg">
  <img alt="10BASE-T Ethernet: schematic" src="../diagrams/06_schematics/eth_schematic.light.svg">
</picture>

*10BASE-T Ethernet: schematic, not built.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/eth_wiring.dark.svg">
  <img alt="10BASE-T Ethernet: wiring" src="../diagrams/07_wiring/eth_wiring.light.svg">
</picture>

*10BASE-T Ethernet: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-use_sensor"></a>

### Sensor-driver bench: Cleo as the I2C sensor

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/use_sensor_wiring.dark.svg">
  <img alt="Sensor-driver bench: Cleo as the I2C sensor: wiring" src="../diagrams/07_wiring/use_sensor_wiring.light.svg">
</picture>

*Sensor-driver bench: Cleo as the I2C sensor: wiring on the Tiny Tapeout demo board, not built.*

<a id="wire-use_reload"></a>

### Controller in a system: UART, SPI and I2C devices

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/07_wiring/use_reload_wiring.dark.svg">
  <img alt="Controller in a system: UART, SPI and I2C devices: wiring" src="../diagrams/07_wiring/use_reload_wiring.light.svg">
</picture>

*Controller in a system: UART, SPI and I2C devices: wiring on the Tiny Tapeout demo board, not built.*

## 10. SPICE plots

Three questions checked with ngspice, as an extra; decks and results are in [diagrams/06_schematics/spice](../diagrams/06_schematics/spice).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/i2c_rise.dark.svg">
  <img alt="I2C: rise time of SCL and SDA with the pull-up values" src="../diagrams/06_schematics/spice/i2c_rise.light.svg">
</picture>

*I2C: rise time of SCL and SDA with the pull-up values*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/ws2812_level.dark.svg">
  <img alt="WS2812: data level through the 5 V buffer" src="../diagrams/06_schematics/spice/ws2812_level.light.svg">
</picture>

*WS2812: data level through the 5 V buffer*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/eth_tx.dark.svg">
  <img alt="10BASE-T: transmit level at the cable" src="../diagrams/06_schematics/spice/eth_tx.light.svg">
</picture>

*10BASE-T: transmit level at the cable*
