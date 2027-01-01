# Wiring

What can be connected to the chip, on which pins, with which parts, and a drawing for every case.

- All pads are 3.3 V with no pull-ups on the chip, and only the `uio` pads can be open drain.
- No circuit on this page has been built; the programs behind them are verified in simulation.
- LTspice and ngspice files of every circuit, with the reason for each part value: [Circuit files and component choices](#11-circuit-files-and-component-choices).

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
- [11. Circuit files and component choices](#11-circuit-files-and-component-choices)

- What can be wired to the chip and what it needs. Pin maps and parts come from [docs/spec/pins.md](spec/pins.md) (sections 3–5) and the program headers in [docs/spec/programs/](spec/programs).
- No external device has been connected yet: every "supported" row is verified in simulation only (ISS, RTL, gate level; see [08_verification.md](08_verification.md)).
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

### 1.1 The pads of the chip

- `uo_out` and `uio` use the 30 mA pad cell of the IHP library: `sg13cmos5l_IOPadOut30mA` and `sg13cmos5l_IOPadInOut30mA`. `ui_in`, `clk` and `rst_n` use `sg13cmos5l_IOPadIn`.
- Source: `TT_PAD_OUT` and `TT_PAD_INOUT` in [tt_ihp_wrapper.v](https://github.com/TinyTapeout/tt-multiplexer/blob/7c96bba11fcc9f0926e276c397cb2293961ed35d/ol2/tt_top/tt_ihp_wrapper.v#L49), the version that [tinytapeout-ihp-27a](https://github.com/TinyTapeout/tinytapeout-ihp-27a/tree/8c67b9a76b70c51c13aa3ff4a0323bc1e01559a4) uses.
- The netlist of the Tiny Tapeout build of this version ([build list](https://github.com/TinyTapeout/tinytapeout-ihp-27a/actions), 27 December 2026) has 8 output, 8 bidirectional and 16 input cells of these types, and no 4 mA or 16 mA cell. The chip is not made yet, so check again after the final build.
- The resistance of a pad comes from the [Liberty files](https://github.com/TinyTapeout/IHP-Open-PDK/tree/04d45a1494e8f6d3337971e7105ee6b456ad9d38/ihp-sg13cmos5l/libs.ref/sg13cmos5l_io/lib) of the same PDK: the output transition from 10 % to 90 % grows by 2.2 x R per pF of load.

| Pad cell | Typical<br>(3.3 V, 25 °C) | Slow corner<br>(3.0 V, 125 °C) | Fast corner<br>(3.6 V, -40 °C) | Used on the chip |
|---|---|---|---|---|
| 4 mA | 410 Ω | 632 Ω | 287 Ω | no |
| 16 mA | 101 Ω | 156 Ω | 70 Ω | no |
| 30 mA | 53 Ω | 82 Ω | 37 Ω | `uo_out`, `uio` |

- These are the values of the rising edge. The falling edge is up to 10 % faster, so the low levels here are on the safe side.
- With 0.4 V across it the pad gives 7.5 mA, and 4.9 mA at the slow corner. A transistor has less resistance near 0 V than over the whole swing, so the real low level is lower.
- "30 mA" is the current into a short circuit: 30 mA typical, 17 mA at the slow corner ([drive strength simulation](https://github.com/TinyTapeout/IHP-Open-PDK/blob/04d45a1494e8f6d3337971e7105ee6b456ad9d38/ihp-sg13g2/libs.ref/sg13g2_io/doc/DriveStrengthSim.html) of the sister library sg13g2_io). It is not a current at which the pad still has a logic level.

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
| I2C / SMBus target device (EEPROM, sensor) | I2C controller, START / repeated START / STOP, ACK/NACK, clock stretching with timeout; 10-bit, general call, START byte; bus clear (`RECOV=1`); SMBus PEC (i2c_pec.s); several controllers (i2c_mc.s + i2c_busw.s) | SCL `uio[6]`, SDA `uio[5]`, both `od` | 2 x 4.7 kΩ to 3.3 V for 400 kHz (2.2 kΩ for long wires, 1 kΩ for 1 MHz); RP2350 internal pull-ups at 100 kHz, functional only | supported (simulation); i2c_ctrl.s alone assumes a single controller (D041) |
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
| USB 2.0 low-speed host port (PC, hub) | USB LS device, 1.5 Mbit/s: control endpoint + interrupt IN (HID keyboard demo); NRZI, stuffing, CRC5 via token keys, CRC16, ACK/NAK/STALL | D+ `uio[4]`, D− `uio[5]` (pad inv), pull-up switch `uio[6]` | per line 47 Ω in series and 270 pF to GND, 1.5 kΩ D− pull-up from `uio[6]`, micro-USB breakout (section 3, USB LS) | added after 18 Nov; ISS + RTL lockstep; not on hardware |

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
| Two pull-ups | 4.7 kΩ; 2.2 kΩ for long wires; 1 kΩ for 1 MHz | SCL to 3.3 V and SDA to 3.3 V |

| Bus speed | 4.7 kΩ | 2.2 kΩ | 1 kΩ | 680 Ω |
|---|---|---|---|---|
| 100 kHz | up to 251 pF | up to 400 pF | up to 400 pF | up to 400 pF |
| 400 kHz | up to 75 pF | up to 161 pF | up to 354 pF | up to 400 pF |
| 1 MHz | up to 30 pF | up to 64 pF | up to 142 pF | up to 208 pF |

- 1 kΩ is the lowest value for partners that sink 3 mA. 680 Ω needs partners made for Fast-mode Plus; the pad itself allows 595 Ω and more ([calculation](#spice-i2c_rise)).
- The controller program reaches 0.83 MHz.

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
| D+ | `uio[4]` (E0.p0 drive, E1.p0 receive) | 47 Ω in series, then 270 pF to GND | micro-USB breakout D+ |
| D− | `uio[5]` (E0.p1, pad inv; E1.p1) | 47 Ω in series, then 270 pF to GND | micro-USB breakout D− |
| attach | `uio[6]` (E0.p2: 1 = attached, z = detached) | 1.5 kΩ from `uio[6]` to D− (chip side of the 47 Ω) | - |
| GND | GND | - | breakout GND |
| VBUS, ID | - | unconnected (the board is powered by its own USB; never join the two VBUS rails) | - |

- Levels: the pads drive 0 / 3.3 V; LS needs VOH ≥ 2.8 V into the host's 15 kΩ pull-downs and VOL ≤ 0.3 V: met by CMOS pads at LS currents.
- Edges: low speed asks for 75 to 300 ns. The 30 mA pad with 47 Ω and 270 pF gives 103 to 190 ns, and stays inside at the slow and the fast corner ([calculation](#spice-usb_dev)). 27 Ω alone is too fast (35 ns). Untested on hardware.
- The demo board also wires the RP2350 to `uio[4]`, `uio[5]`, `uio[6]` (GPIO29–31): keep them inputs without pulls during USB operation; their pin capacitance adds to D+/D− (fine at LS).
- The RP2350 detects bus reset from GPIO29/30 (SE0 ≥ 2.5 µs), not over the link.
- Builds: 128 words ignores crossover SE0 up to 167 ns and reads D+ back for the J/K state; 512 words covers the 210 ns USB limit, keeps J/K in a register and checks PIDs (usb_ls_design.md 12).
- For a compliant device use a low-speed transceiver such as TUSB1106 or USB1T11A with SPEED = 0. It makes the edges itself and does not depend on the pad.
- That needs a program change: its VP and VM outputs feed `uio[4]` and `uio[5]`, and the engine drives VPO, VMO and /OE on spare pads instead of the two lines.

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
- Evidence: RTL equal to the simulator every clock, and Linux ARP over a TAP device on the RTL simulation ([verification](08_verification.md#arp-over-a-tap-device-10base-t-rx-and-tx)).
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
| I2C, SMBus | 2 pull-ups to 3.3 V: 4.7 kΩ (400 kHz up to 75 pF), 2.2 kΩ<br>(400 kHz up to 161 pF) or 1 kΩ (1 MHz up to 142 pF) |
| SPI with four chip selects (`NCS=4`) | 4.7 kΩ pull-up on each CS line |
| Quad SPI flash | Pull-ups on IO2 and IO3 |
| SD card (SPI mode) | 3.3 V card socket, pull-up on MISO |
| RS-485, Modbus RTU, DMX512, PROFIBUS | 3.3 V RS-485 transceiver, DE and /RE both on `uo_out[1]` |
| RS-232 | RS-232 level transceiver |
| LIN | LIN transceiver with 3.3 V logic, 12 V bus supply |
| MIDI | Current-loop driver (OUT), opto-isolator (IN) |
| IrDA SIR | SIR transceiver (LED driver and receiver) |
| Single-wire UART, UPDI, SDI-12 | Pull-up on the wire; SDI-12: 5 V translator that follows the<br>pad direction |
| ISO 7816 smart card | Card socket, pull-up on I/O, 3 V card supply |
| CAN with a transceiver (`XCVR=1`) | 3.3 V CAN transceiver (not a 5 V-only part), 10 kΩ pull-up<br>on TXD, 120 Ω termination at each end of the bus |
| CAN bench bus, no transceiver | 1 pull-up, 2.2 kΩ to 3.3 V |
| SAE J1850 (VPW, PWM) | J1850 bus transceiver |
| WS2812, SK6812 strip at 5 V | 74AHCT1G125 buffer (OE to GND), 330 Ω series resistor, 5 V<br>supply with ≥ 470 µF |
| APA102, servo, PPM, DShot, SENT output at 5 V | 74AHCT buffer, 5 V supply |
| 1-Wire, DHT22 | 4.7 kΩ pull-up to 3.3 V |
| HDMI-CEC | 27 kΩ pull-up to 3.3 V, series protection, HDMI connector |
| PS/2 | One BSS138 level shifter per line (CLK, DATA): gate to<br>3.3 V, 10 kΩ to 3.3 V on the pad side, 10 kΩ to 5 V on the<br>device side if the device has none |
| TM1637 display, SWIM | Pull-up to 3.3 V on the data wire (DIO, SWIM) |
| SWD | Pull-up on SWDIO |
| MDIO | 1.5 kΩ pull-up on MDIO |
| MII transmit, 10 Mbit/s | MII PHY chip, pull-down on TX_EN |
| LPC bus, SEGA Maple | 15 kΩ pull-ups on LAD[3:0]; Maple: on both lines |
| Infrared remote control | Transmit: IR LED with a transistor driver; receive: 3.3 V<br>demodulating receiver module (36 to 40 kHz) |
| HC-SR04, HX711, SENT, Wiegand input from 5 V parts | Divider or level shifter on every 5 V input |
| Wiegand output to a 5 V panel | Open-collector buffer on D0 and D1 |
| DALI | Opto-isolated DALI interface, bus power supply (16 V: never<br>on a pad) |
| PSI5 | Sensor side: current-loop transmitter and sync-pulse<br>comparator; ECU side: current comparator |
| I2S | 3.3 V I2S DAC or ADC module |
| S/PDIF, SMPTE LTC, Differential Manchester | Line driver and line receiver (coax, optical or transformer;<br>LTC: level shifter and comparator) |
| SSI and BiSS-C encoders, IRIG-B | RS-422 driver and receiver |
| SpaceWire | LVDS drivers and receivers |
| EM4100 RFID, Qi backchannel | Sender: load-modulation switch and coil; receiver: coil,<br>envelope detector and comparator |
| USB low speed, device | Per line 47 Ω in series and 270 pF to GND, 1.5 kΩ from<br>`uio[6]` to D−, micro-USB connector; for a compliant device a<br>low-speed transceiver (TUSB1106, USB1T11A) and a changed<br>program |
| USB low speed, host | 2 pull-downs 15 kΩ, 5 V on VBUS, USB connector |
| 10BASE-T Ethernet | Pmod with 1 kΩ pull-downs, a Schmitt buffer per leg, line<br>driver, comparator with hysteresis, RJ45 with magnetics;<br>designed, not built |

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
- All I/O is 3.3 V, with no on-chip pull-ups. Every program's pads are in [protocols](05_protocols.md) section 3, the [program index](../diagrams/README.md#program-index) and [pin list](spec/pins.md).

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
| DIP switches | All `ui_in` switches **off**: the RP2350 drives `ui_in[1]` and `ui_in[3]` | [ETR guide](https://tinytapeout.com/guides/get-started-demoboard-etr/) (inputs are driven by the RP2350 or by switches and Pmods, not both), [architecture, section 10](03_architecture.md#10-host-link-chip-side) |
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

- The catch is the link UART. Cleo's link bit is exactly 16 `clk` after reset, so the host baud must be exactly `clk / 16` ([architecture, section 10](03_architecture.md#10-host-link-chip-side), [pins.md section 2](spec/pins.md)).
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

- Cleo-specific order ([architecture, section 10](03_architecture.md#10-host-link-chip-side), [host/examples/uart.py](../host/examples/uart.py)): hold reset, open the link UART so H_RX idles high, then release.
- H_RX low after reset reads as a break and gives `ESC 0x8C` ([hostif.md section 9](spec/hostif.md#9-errors)).
- After reset all engines are stopped, `LINK` = 16 clk per bit, no stream is selected, and every pad is off; anything loaded before is gone.

### 7.6 Host link operations and the image

Normative spec: [docs/spec/hostif.md](spec/hostif.md); summary: [architecture, section 10](03_architecture.md#10-host-link-chip-side); reference host code: [host/jspe.py](../host/jspe.py) (`Link.load`, `Link.send`).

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
| Image | Assemble with `-D CLK_HZ=40000000`; Ethernet RX samples on both edges of 40 MHz and only works at 40 MHz | [section 8](#8-ethernet-pmod-parts-and-calculations) |
| Clock source | Crystal-derived (RP2350 PLL is fine) for the ±100 ppm Ethernet bit-rate limit | same |
| Board mode | Pmod drives `ui_in`, so `config.ini` `[DEFAULT] mode = ASIC_MANUAL_INPUTS` plus `[tt_um_notcleo_jspe] start_in_reset = yes`, then the cold start in `host/coldstart.py` (pulls off, only `ui_in[3]` driven) | [host/coldstart.py](../host/coldstart.py), [architecture, section 10](03_architecture.md#10-host-link-chip-side) |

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

- Design note, 2026-12-16. **Not built and not tested**: no board exists, and every Cleo result quoted here is simulation ([limits](17_limits.md)).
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
| U4, U5 Schmitt buffers | SN74LVC1G17, one per leg | TXP and TXN to the inputs of U1 |
| U1 line driver | SN74LVC125A, 2 gates per leg | U4, U5 to R1 to R4 |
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
| 1 | uio[0] | 1 while sending, else 0 | TXP | TX positive, through U4 to U1 gates A1, A2 |
| 2 | uio[1] | 1 while sending, else 0 | TXN | TX negative, through U5 to U1 gates A3, A4 |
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
| U4, U5 | Schmitt buffer | TI **SN74LVC1G17DBVR** | Nexperia **74LVC1G17GW** | Thresholds at 3 V: rising 1.48 to 1.92 V, falling 0.89 to 1.2 V | The pull-down makes a slow edge of 23 ns/V, and the inputs of U1 allow 8 ns/V. One per leg gives U1 a clean edge |
| U2 | RX comparator | TI **TLV3501AIDBVR** | TI **LMV7219M5X/NOPB** | TLV3501: 4.5 ns, 2.7–5.5 V, push-pull, rail-to-rail in, 6 mV internal hysteresis, offset ±6.5 mV max. LMV7219: 7 ns typ, 2.7–5 V, push-pull, 7 mV hysteresis, input common mode only up to VCC − 1 V typ | Fast enough that its delay spread (a few ns) is well under one 12.5 ns sample of Cleo. Push-pull output drives RXD directly. TLV3501 has a shutdown pin (DBV pin 6, active high): tie SHDN to GND to enable. Enabled below (V+) − 1.7 V, shut down above (V+) − 0.9 V |
| U3 | ESD array | TI **TPD4E05U06DQAR** | Littelfuse **SP3012-04UTG** | 4 ch, 0.5 pF, 5.5 V standoff | Low capacitance, so it doesn't load the 10 MHz signal. Place it only on nodes that stay within 0–3.3 V (see 2.3) |

### 8.2.2 Passives (generic 1 % 0603 thick film, X7R ceramics, any major brand)

| Ref | Value | Qty | Where | Why |
|---|---|---|---|---|
| R1–R4 | 15 Ω 1 % | 4 | One per U1 gate output | Sets TX amplitude (section 8.3). Trim 10–22 Ω **[bench]** |
| R10, R11 | 1.0 kΩ 1 % | 2 | TXP to GND, TXN to GND, at the inputs of U4 and U5 | Cleo releases both pins when idle and in reset. Without pull-downs these inputs float (section 8.3.5) **[bench]** |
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
| C10, C11 | 100 nF | 2 | U4 VCC, U5 VCC | Decoupling |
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

Simulated: [level at the RJ45](#spice-eth_tx), [level with six gates per leg](#spice-eth_tx_corners), [pull-downs and Schmitt buffers](#spice-eth_pulldown).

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

- The corners fall outside 2.2–2.8 V because the datasheet R_o limits are wide. There are two ways to deal with that:

| Way | Parts | Level: low corner, typical, high corner | Use |
|---|---|---|---|
| Trim on the bench | R_g 15 Ω, trimmed within 10 to 22 Ω; one SN74LVC125A; the 3.3 V of the board | 1.89 V, 2.45 V, 2.86 V | One board. The level is right for the part that was measured |
| Right at every corner | 6 gates per leg (three SN74LVC125A), 56 Ω 1 % at each gate, own 3.3 V ±1 % regulator | 2.24 V, 2.54 V, 2.77 V | Several boards, no trimming |

- The second way has R_src = (56 + R_o) / 3, so the spread of the driver counts a third. Its margins are 40 mV and 30 mV ([circuit](#spice-eth_tx_corners)).
- Its regulator needs an input above 3.3 V. The Pmod header has only 3.3 V, so feed the regulator from 5 V.
- [bench] Put a 100 Ω resistor across RJ45 pins 1/2 (through a breakout), send all-ones, and measure peak differential with a differential probe.
- Move R_g within 10–22 Ω to land 2.4–2.6 V.

### 8.3.3 Why not drive straight from Cleo's pads

| Option | Problem |
|---|---|
| Cleo pins straight into resistors and transformer | Needs about 25 mA per pin at 3.3 V. The chip uses the 30 mA pad ([section 1.1](#11-the-pads-of-the-chip)), and that is its current into a short circuit: 17 mA at the slow corner. The pad would sag and the amplitude would be unpredictable, so the buffer stays |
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

The pull-down also sets how fast a pulse ends. Estimate for about 30 pF on the net (the input of U4 or U5, the Cleo and RP2350 pads, connector and trace) **[verify]** and the lowest switching point of the Schmitt buffer, 0.89 V:

| R10, R11 | Pulse end delayed by | Current while driven high | Verdict |
|---|---|---|---|
| 10 kΩ | about 390 ns | 0.3 mA | No: a 100 ns link pulse would last about 490 ns |
| **1.0 kΩ** | **about 38 ns** | **3.1 mA** | **Start here.** The slow pad gives 4.9 mA at 0.4 V |
| 470 Ω | about 17 ns | 6.3 mA | Works with the 30 mA pad: the high level stays above 2.8 V, and U4 needs 1.92 V |

- The falling edge is slow: 23 ns/V at 1 kΩ. The inputs of the SN74LVC125A allow 8 ns/V (data sheet, recommended operating conditions), and a slower edge can make extra pulses.
- So each leg has a Schmitt buffer, U4 and U5 (SN74LVC1G17), between the pull-down and U1. It may see any edge, and its own output changes in about 1 ns.
- Look at the end of a link pulse on the first board **[bench]**.

### 8.3.6 Harmonics and return loss (not met, by design)

- A square ±V drive has its 3rd harmonic only about 9.5 dB below the fundamental. The spec wants 27 dB. Real PHYs shape the edge internally.
- C3 (DNP, 220–470 pF) adds a gentle pole near 16 MHz with 470 pF (R_src ∥ 100 Ω ≈ 21 Ω). It trims EMI but won't reach 27 dB.
- Source resistance 27 Ω against 100 Ω gives about 5 dB return loss vs the 15 dB required. In practice this matters little on short cables, because the far-end receiver is matched and there's little energy to re-reflect.

---

### 8.4 RX: line receiver, threshold, squelch, link pulses

Simulated: [comparator window](#spice-eth_rx).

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

- Against Cleo's receiver: it accepts up to 12 ns of peak edge displacement, counted as half the pulse distortion plus the jitter ([log of CI runs](23_log_index.md)).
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
| Detects collisions | No | [limits](17_limits.md) |
| Watches the partner's link pulses while frames run | Not tested together | `lp_rx.s`, section 8.4.7 |

---

### 8.6 Risks and limits

| # | Risk | Effect | Mitigation |
|---|---|---|---|
| 1 | **Compliance not claimed** | Harmonics (≥27 dB), TX return loss (≥15 dB) and the TX template are not met by design. 100 m reach not guaranteed | State "10BASE-T compatible, not compliant" in the docs. Demo on short cables |
| 2 | Cable length | Timing distortion grows as the signal shrinks (4.5) | Target ≤ 30 m Cat5e. Demo with 1–3 m |
| 3 | The inputs of U4 and U5 float when Cleo is idle or in reset | Random line drive, no clean silence | R10 and R11 (3.5). Cleo's link pulses are done in `eth_tx.s` |
| 4 | Clock accuracy | Over ±100 ppm, partner rejects frames; an uneven duty cycle eats the receiver's edge budget | Crystal-derived 40 MHz from an even divider (50 % duty) |
| 5 | Half duplex and collisions | Frames lost on a busy shared segment | Point-to-point to a switch port or PC. Cleo has no collision detection |
| 6 | No auto-MDIX | Link fails with the wrong cable to a non-MDIX peer | Straight cable to a switch. Most PC NICs auto-MDIX |
| 7 | Buffer R_o spread | Amplitude 1.9–2.9 V over datasheet corners | Trim R_g on the bench, or six gates per leg with a 1 % regulator (section 8.3.2) |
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
- TI SN74LVC1G17 datasheet: https://www.ti.com/lit/gpn/SN74LVC1G17
- TI TLV3501 datasheet: https://www.ti.com/lit/gpn/TLV3501 (specs incl. SHDN levels: https://www.ti.com/document-viewer/TLV3501/datasheet/specifications ; pins: https://www.ti.com/document-viewer/TLV3501/datasheet/pin_configuration_and_functions)
- TI LMV7219 datasheet: https://www.ti.com/document-viewer/LMV7219/datasheet/specifications
- TI TPD4E05U06: https://www.ti.com/product/TPD4E05U06

Board
- Tiny Tapeout pinouts (uio rows): https://www.tinytapeout.com/specs/pinouts
- Pad cells of the chip: [section 1.1](#11-the-pads-of-the-chip)
- Tiny Tapeout demo PCB files (layout and RP2350 sheet read at commit bbf3dd1): https://github.com/TinyTapeout/tt-demo-pcb
- IHP SG13G2 IO drive strengths: https://ihp-open-pdk-docs.readthedocs.io/en/latest/contents/io_library/02_drive_strength.html

## 9. Schematics and wiring guides

One schematic and one wiring guide per protocol that needs parts, drawn from [diagrams/gen/parts.py](../diagrams/gen/parts.py). Every program's pads: [protocols](05_protocols.md).

<a id="wire-i2c"></a>

### I2C, SMBus

Parts: 2 pull-ups to 3.3 V: 4.7 kΩ (400 kHz up to 75 pF), 2.2 kΩ (400 kHz up to 161 pF) or 1 kΩ (1 MHz up to 142 pF).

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

<a id="spice-i2c_rise"></a>

<!-- spice-i2c_rise:begin -->
Circuit: I2C pull-ups: rise time against bus capacitance. Which pull-up meets the rise time at 100 kHz, 400 kHz and 1 MHz, and still lets the pad pull the bus low?

- Files: [i2c_rise.asc](../diagrams/06_schematics/spice/i2c_rise.asc) for LTspice, [i2c_rise.cir](../diagrams/06_schematics/spice/i2c_rise.cir) for ngspice.
- The bus is pulled up by a resistor only, so the rise from 30 % to 70 % takes 0.8473 x R x C.
- 400 kHz allows 300 ns: 4.7 kΩ up to 75 pF, 2.2 kΩ up to 161 pF, 1 kΩ up to 354 pF. 100 kHz allows 1000 ns: 4.7 kΩ up to 251 pF.
- 1 MHz allows 120 ns: 1 kΩ up to 142 pF, 680 Ω up to 208 pF. 2.2 kΩ is enough only up to 64 pF.
- Smallest pull-up for the pad: 82 Ω x (3.3 V - 0.4 V) / 0.4 V = 595 Ω with the slow pad. It then sinks 4.9 mA.
- Smallest pull-up for a usual partner that sinks 3 mA: (3.3 V - 0.4 V) / 3 mA = 967 Ω. Take 680 Ω only when every device on the bus is made for Fast-mode Plus.
- Fast-mode Plus asks for 20 mA at 0.4 V, and the pad gives 7.5 mA (slow: 4.9 mA). So 1 MHz works on a short bus, not on the 550 pF of the standard.
- The I2C controller program reaches 0.83 MHz, so the program and not the pad sets the highest speed.
- Basis: NXP UM10204, table of the bus lines: 1000, 300 and 120 ns, 0.4 V at 3 mA (20 mA for Fast-mode Plus) **[verify, the NXP page did not open; the values are from an NXP training deck]**.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/i2c_rise.dark.svg">
  <img alt="I2C pull-ups: rise time against bus capacitance: simulated curves" src="../diagrams/06_schematics/spice/i2c_rise.light.svg">
</picture>

*I2C pull-ups: rise time against bus capacitance, simulated with ngspice.*

| Quantity | Calculated,<br>typical pad | Simulated,<br>typical pad | Simulated,<br>slow pad | Limit | Margin |
|---|---|---|---|---|---|
| 4.7 kΩ, 200 pF | 796 ns | 797 ns | 797 ns | at most 1 µs (100 kHz) | 203 ns |
| 4.7 kΩ, 50 pF | 199 ns | 199 ns | 199 ns | at most 300 ns (400 kHz) | 101 ns |
| 2.2 kΩ, 150 pF | 280 ns | 280 ns | 280 ns | at most 300 ns (400 kHz) | 20 ns |
| 1 kΩ, 300 pF | 254 ns | 254 ns | 254 ns | at most 300 ns (400 kHz) | 46 ns |
| 1 kΩ, 100 pF | 84.7 ns | 84.7 ns | 84.7 ns | at most 120 ns (1 MHz) | 35.3 ns |
| 680 Ω, 200 pF | 115 ns | 115 ns | 115 ns | at most 120 ns (1 MHz) | 5 ns |
| Low level with 1 kΩ | 0.166 V | 0.166 V | 0.25 V | at most 0.4 V (VOL) | 0.15 V |
| Low level with 680 Ω | 0.239 V | 0.239 V | 0.355 V | at most 0.4 V (VOL) | 45 mV |
<!-- spice-i2c_rise:end -->

<a id="wire-spi_cs"></a>

### SPI with four chip selects (NCS=4)

Parts: 4.7 kΩ pull-up on each CS line.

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

<a id="spice-spi_cs"></a>

<!-- spice-spi_cs:begin -->
Circuit: SPI chip select pull-up. Does CS return to high when the pads are released?

- Files: [spi_cs.asc](../diagrams/06_schematics/spice/spi_cs.asc) for LTspice, [spi_cs.cir](../diagrams/06_schematics/spice/spi_cs.cir) for ngspice.
- While a program is loaded the pads are released. The pull-up keeps every device deselected.
- 4.7 kΩ and 50 pF: 1.2 x R x C = 0.28 µs until the line counts as high.
- The pad has to sink 3.3 V / 4.7 kΩ = 0.7 mA. Even the slow pad gives 4.9 mA at 0.4 V. A leakage of 10 µA costs 47 mV.
- Basis: No standard for SPI. Levels: 0.3 and 0.7 x 3.3 V, usual for 3.3 V CMOS parts.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/spi_cs.dark.svg">
  <img alt="SPI chip select pull-up: simulated curves" src="../diagrams/06_schematics/spice/spi_cs.light.svg">
</picture>

*SPI chip select pull-up, simulated with ngspice.*

| Quantity | Calculated,<br>typical pad | Simulated,<br>typical pad | Simulated,<br>slow pad | Limit | Margin |
|---|---|---|---|---|---|
| Low level, pad on | 36.3 mV | 36.3 mV | 55.8 mV | at most 0.4 V (VOL of the line) | 0.344 V |
| Rise to 0.7 x 3.3 V | 288 ns | 288 ns | 287 ns | no time limit | none |
| High level with 10 µA leakage | 3.25 V | 3.25 V | 3.25 V | at least 2.31 V (0.7 x 3.3 V) | 0.94 V |
<!-- spice-spi_cs:end -->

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

<a id="spice-qspi"></a>

<!-- spice-qspi:begin -->
Circuit: Quad SPI flash: pull-ups on IO2 and IO3. Are /WP and /HOLD high while the flash works with one data line?

- Files: [qspi.asc](../diagrams/06_schematics/spice/qspi.asc) for LTspice, [qspi.cir](../diagrams/06_schematics/spice/qspi.cir) for ngspice.
- In one-bit commands IO2 and IO3 are the inputs /WP and /HOLD of many flash parts. They must be high.
- 10 kΩ and 30 pF: high 0.38 µs after the pads let go, long before the first command.
- When the flash drives a 0 it sinks 0.33 mA. A leakage of 10 µA costs 0.1 V.
- Basis: Usual data sheets of quad SPI flash parts **[verify for your part]**.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/qspi.dark.svg">
  <img alt="Quad SPI flash: pull-ups on IO2 and IO3: simulated curves" src="../diagrams/06_schematics/spice/qspi.light.svg">
</picture>

*Quad SPI flash: pull-ups on IO2 and IO3, simulated with ngspice.*

| Quantity | Calculated,<br>typical pad | Simulated,<br>typical pad | Simulated,<br>slow pad | Limit | Margin |
|---|---|---|---|---|---|
| Low level, pad on | 16.9 mV | 16.9 mV | 26 mV | at most 0.4 V (VOL of the line) | 0.374 V |
| Rise to 0.7 x 3.3 V | 382 ns | 382 ns | 382 ns | no time limit | none |
| High level with 10 µA leakage | 3.2 V | 3.2 V | 3.2 V | at least 2.31 V (0.7 x 3.3 V) | 0.89 V |
<!-- spice-qspi:end -->

<a id="wire-sd"></a>

### SD card (SPI mode)

Parts: 3.3 V card socket, pull-up on MISO.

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

<a id="spice-sd"></a>

<!-- spice-sd:begin -->
Circuit: SD card: pull-up on MISO. Does the free data line read as 1?

- Files: [sd.asc](../diagrams/06_schematics/spice/sd.asc) for LTspice, [sd.cir](../diagrams/06_schematics/spice/sd.cir) for ngspice.
- The card leaves MISO open until it is selected, and the driver waits for 0xFF. The pull-up makes the ones.
- 10 kΩ is the strongest value of the allowed range, 10 to 100 kΩ. With 40 pF the line is high after 0.51 µs.
- With 100 kΩ a leakage of 10 µA would cost 1 V: 2.3 V, no margin.
- Basis: SD Physical Layer specification, 10 to 100 kΩ on the data lines **[verify, read in secondary sources]**.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/sd.dark.svg">
  <img alt="SD card: pull-up on MISO: simulated curves" src="../diagrams/06_schematics/spice/sd.light.svg">
</picture>

*SD card: pull-up on MISO, simulated with ngspice.*

| Quantity | Calculated,<br>typical pad | Simulated,<br>typical pad | Simulated,<br>slow pad | Limit | Margin |
|---|---|---|---|---|---|
| Low level, pad on | 16.9 mV | 16.9 mV | 26 mV | at most 0.4 V (VOL of the line) | 0.374 V |
| Rise to 0.7 x 3.3 V | 510 ns | 510 ns | 509 ns | no time limit | none |
| High level with 10 µA leakage | 3.2 V | 3.2 V | 3.2 V | at least 2.31 V (0.7 x 3.3 V) | 0.89 V |
<!-- spice-sd:end -->

<a id="wire-rs485"></a>

### RS-485, Modbus RTU, DMX512, PROFIBUS

Parts: 3.3 V RS-485 transceiver, DE and /RE both on `uo_out[1]`.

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

<a id="spice-rs485"></a>

<!-- spice-rs485:begin -->
Circuit: RS-485: termination and bias, 100 m of cable. Is the bus level safe while driven and while idle?

- Files: [rs485.asc](../diagrams/06_schematics/spice/rs485.asc) for LTspice, [rs485.cir](../diagrams/06_schematics/spice/rs485.cir) for ngspice.
- 120 Ω at each end equals the impedance of the cable, so an edge is not reflected. With an open end the plot shows steps after each edge.
- The two resistors in parallel are 60 Ω. A driver must give 1.5 V into 54 Ω.
- When no driver is on, 60 Ω would leave 0 V, which a receiver may read as anything. Two bias resistors lift it above 0.2 V.
- At 3.3 V: 3.3 V x 60 / (60 + 2 R) must exceed 0.2 V, so R is below 465 Ω. 390 Ω gives 0.236 V, a margin of 36 mV.
- The 450 to 650 Ω of the Modbus guide are meant for 5 V. Fit the bias at one place on the bus only.
- PROFIBUS is different: its cable has 150 Ω, and its plugs contain 220 Ω with 390 Ω to 5 V and to ground **[verify]**.
- Basis: TIA/EIA-485-A: 1.5 V into 54 Ω, ±0.2 V; Modbus over Serial Line guide: bias; ANSI E1.11 (DMX512): 120 Ω.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/rs485.dark.svg">
  <img alt="RS-485: termination and bias, 100 m of cable: simulated curves" src="../diagrams/06_schematics/spice/rs485.light.svg">
</picture>

*RS-485: termination and bias, 100 m of cable, simulated with ngspice.*

| Quantity | Calculated | Simulated | Limit | Margin |
|---|---|---|---|---|
| Far end, driven high | 1.85 V | 1.85 V | at least 1.5 V (driver level) | 0.35 V |
| Far end, driven low | -1.63 V | -1.63 V | at most -1.5 V (driver level) | 0.13 V |
| Idle bus, all drivers off | 0.236 V | 0.236 V | at least 0.2 V (receiver threshold) | 36 mV |
| Highest level, both ends terminated | 1.85 V | 1.85 V | none | none |
<!-- spice-rs485:end -->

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

<a id="spice-rs232"></a>

<!-- spice-rs232:begin -->
Circuit: RS-232: driver level and slope at the worst load. Does the line reach 5 V, and is it slow enough?

- Files: [rs232.asc](../diagrams/06_schematics/spice/rs232.asc) for LTspice, [rs232.cir](../diagrams/06_schematics/spice/rs232.cir) for ngspice.
- A transceiver makes about +6 V and -6 V from 3.3 V with a charge pump. No other part is needed.
- Into the smallest receiver load, 3 kΩ, the model gives 6 V x 3000 / 3300 = 5.45 V. The receiver needs 3 V, so 2.4 V are left for noise.
- Pump capacitors of 100 nF: 1.8 mA for 4 µs changes them by 1.8 mA x 4 µs / 100 nF = 73 mV.
- The line must not change faster than 30 V/µs. The transceiver limits that, not Cleo.
- Basis: TIA/EIA-232-F: 5 V, 3 V, 3 to 7 kΩ, 30 V/µs; usual 3.3 V transceivers for the capacitors.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/rs232.dark.svg">
  <img alt="RS-232: driver level and slope at the worst load: simulated curves" src="../diagrams/06_schematics/spice/rs232.light.svg">
</picture>

*RS-232: driver level and slope at the worst load, simulated with ngspice.*

| Quantity | Calculated | Simulated | Limit | Margin |
|---|---|---|---|---|
| Line high | 5.45 V | 5.45 V | at least 5 V (driver level) | 0.45 V |
| Line low | -5.45 V | -5.45 V | at most -5 V (driver level) | 0.45 V |
| From -3 V to +3 V | limit only | 435 ns | 200 ns to 500 ns (30 V/µs; 6 % of a bit) | 65 ns |
<!-- spice-rs232:end -->

<a id="wire-lin"></a>

### LIN

Parts: LIN transceiver with 3.3 V logic, 12 V bus supply.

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

<a id="spice-lin"></a>

<!-- spice-lin:begin -->
Circuit: LIN: controller pull-up of 1 kΩ. Is the rising edge right for 19.2 kbit/s?

- Files: [lin.asc](../diagrams/06_schematics/spice/lin.asc) for LTspice, [lin.cir](../diagrams/06_schematics/spice/lin.cir) for ngspice.
- The controller of a LIN bus has 1 kΩ to the battery, every other node 30 kΩ. Both have a diode, so a node without supply does not pull the bus down.
- The time constant must stay between 1 and 5 µs: 968 Ω x 5 nF = 4.8 µs. That is a bus of about five nodes and 20 m.
- One bit is 52 µs. The bus is read as recessive after 0.9 time constants, 4.3 µs.
- The 30 kΩ and the diode are inside the transceiver. Fit the 1 kΩ and its diode only when Cleo is the controller.
- Basis: ISO 17987-4: 1 kΩ, 30 kΩ, 40 % and 60 %, time constant 1 to 5 µs **[verify the time constant]**.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/lin.dark.svg">
  <img alt="LIN: controller pull-up of 1 kΩ: simulated curves" src="../diagrams/06_schematics/spice/lin.light.svg">
</picture>

*LIN: controller pull-up of 1 kΩ, simulated with ngspice.*

| Quantity | Calculated | Simulated | Limit | Margin |
|---|---|---|---|---|
| Dominant level | limit only | 0.463 V | at most 2.4 V (20 % of 12 V) | 1.94 V |
| Rise to 60 % of 12 V, 5 nF | 4.34 µs | 4.43 µs | at most 13 µs (a quarter of a bit) | 8.57 µs |
| The same with 10 nF | 8.68 µs | 8.86 µs | at most 13 µs (a quarter of a bit) | 4.14 µs |
<!-- spice-lin:end -->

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

<a id="spice-midi"></a>

<!-- spice-midi:begin -->
Circuit: MIDI: current loop at 3.3 V. Do 5 mA flow, and is the opto-isolator output fast enough?

- Files: [midi.asc](../diagrams/06_schematics/spice/midi.asc) for LTspice, [midi.cir](../diagrams/06_schematics/spice/midi.cir) for ngspice.
- A MIDI input is an LED behind 220 Ω, and 5 mA must light it.
- The two 220 Ω resistors of a 5 V output would leave (3.3 V - 1.2 V) / 660 Ω = 3.2 mA. The update for 3.3 V uses 33 Ω and 10 Ω.
- Loop: (3.3 V - 1.18 V) / (33 + 220 + 10 + 12 + 1) Ω = 7.7 mA, 50 % more than needed.
- The driver is a buffer or a transistor (12 Ω here). A pad alone would give 6.7 mA, and 6.1 mA at the slow corner. The driver keeps the cable off the chip.
- 1 kΩ on the output of the opto-isolator: 50 pF rise in 0.11 µs, a bit lasts 32 µs. The part must pull 3.3 mA low.
- Basis: MIDI 1.0 Electrical Specification Update CA-033: 33 Ω and 10 Ω at 3.3 V, 220 Ω, 5 mA **[verify the 2 µs]**.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/midi.dark.svg">
  <img alt="MIDI: current loop at 3.3 V: simulated curves" src="../diagrams/06_schematics/spice/midi.light.svg">
</picture>

*MIDI: current loop at 3.3 V, simulated with ngspice.*

| Quantity | Calculated | Simulated | Limit | Margin |
|---|---|---|---|---|
| Loop current | 7.69 mA | 7.69 mA | at least 5 mA | 2.69 mA |
| Rise at the pad, 10 % to 90 % | 110 ns | 110 ns | at most 2 µs (edge time) | 1.89 µs |
| Low level at the pad | 0.157 V | 0.157 V | at most 0.99 V (0.3 x 3.3 V) | 0.833 V |
<!-- spice-midi:end -->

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

<a id="spice-irda"></a>

<!-- spice-irda:begin -->
Circuit: IrDA transceiver: supply filter for the LED pulses. Does the supply of the transceiver stay high enough?

- Files: [irda.asc](../diagrams/06_schematics/spice/irda.asc) for LTspice, [irda.cir](../diagrams/06_schematics/spice/irda.cir) for ngspice.
- The LED takes pulses of about 0.3 A. The capacitor gives the pulse, and the resistor keeps it off the 3.3 V of the board.
- One pulse at 115.2 kbaud is 3/16 of a bit, 1.63 µs: 0.3 A x 1.63 µs / 4.7 µF = 0.10 V less.
- On average 56 mA flow: 4.7 Ω x 56 mA = 0.26 V. The lowest supply is 2.99 V, and the part works down to 2.4 V.
- The pad drives the TXD input of the transceiver only.
- Basis: IrDA SIR physical layer: pulse of 3/16 bit; data sheet class of 3.3 V SIR transceivers: 0.3 A, 2.4 V **[verify for your part]**.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/irda.dark.svg">
  <img alt="IrDA transceiver: supply filter for the LED pulses: simulated curves" src="../diagrams/06_schematics/spice/irda.light.svg">
</picture>

*IrDA transceiver: supply filter for the LED pulses, simulated with ngspice.*

| Quantity | Calculated | Simulated | Limit | Margin |
|---|---|---|---|---|
| Lowest supply | 2.99 V | 2.99 V | at least 2.4 V (supply of the part) | 0.59 V |
| Highest supply | 3.08 V | 3.08 V | at most 3.6 V (supply of the part) | 0.52 V |
<!-- spice-irda:end -->

<a id="wire-hd"></a>

### Single-wire UART, UPDI, SDI-12

Parts: Pull-up on the wire; SDI-12: 5 V translator that follows the pad direction.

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

<a id="spice-hd"></a>

<!-- spice-hd:begin -->
Circuit: Single-wire UART and UPDI: pull-up. Does the line rise within half a bit?

- Files: [hd.asc](../diagrams/06_schematics/spice/hd.asc) for LTspice, [hd.cir](../diagrams/06_schematics/spice/hd.cir) for ngspice.
- Both sides only pull low, so the pull-up makes every rising edge.
- 4.7 kΩ and 200 pF (about 2 m of wire): 1.2 x R x C = 1.1 µs to 0.7 x 3.3 V.
- UPDI at 225 kbaud has bits of 4.44 µs. The receiver samples in the middle, 2.22 µs after the edge.
- SDI-12 works at 5 V and needs a translator with a direction input. It is a finished part and is not modelled.
- Basis: Bit time of UPDI at 225 kbaud; no standard for the resistor.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/hd.dark.svg">
  <img alt="Single-wire UART and UPDI: pull-up: simulated curves" src="../diagrams/06_schematics/spice/hd.light.svg">
</picture>

*Single-wire UART and UPDI: pull-up, simulated with ngspice.*

| Quantity | Calculated,<br>typical pad | Simulated,<br>typical pad | Simulated,<br>slow pad | Limit | Margin |
|---|---|---|---|---|---|
| Low level, pad on | 36.3 mV | 36.3 mV | 55.8 mV | at most 0.4 V (VOL of the line) | 0.344 V |
| Rise to 0.7 x 3.3 V | 1.15 µs | 1.15 µs | 1.15 µs | at most 2.22 µs (half a bit at<br>225 kbaud) | 1.07 µs |
| High level with 10 µA leakage | 3.25 V | 3.25 V | 3.25 V | at least 2.31 V (0.7 x 3.3 V) | 0.94 V |
<!-- spice-hd:end -->

<a id="wire-iso7816"></a>

### ISO 7816 smart card

Parts: Card socket, pull-up on I/O, 3 V card supply.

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

<a id="spice-iso7816"></a>

<!-- spice-iso7816:begin -->
Circuit: Smart card I/O: pull-up to 3 V. Is the edge of the I/O contact fast enough?

- Files: [iso7816.asc](../diagrams/06_schematics/spice/iso7816.asc) for LTspice, [iso7816.cir](../diagrams/06_schematics/spice/iso7816.cir) for ngspice.
- The card supply is 3 V, so the pull-up goes to 3 V and not to 3.3 V.
- The standard recommends 20 kΩ and allows 1 µs for an edge at 30 pF. 10 % to 90 % takes 2.2 x R x C: 1.32 µs with 20 kΩ, 0.66 µs with 10 kΩ.
- The card has to sink 0.3 mA.
- Basis: ISO/IEC 7816-3, class B (3 V): 1 µs at 30 pF, 0.7 x VCC, 20 kΩ.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/iso7816.dark.svg">
  <img alt="Smart card I/O: pull-up to 3 V: simulated curves" src="../diagrams/06_schematics/spice/iso7816.light.svg">
</picture>

*Smart card I/O: pull-up to 3 V, simulated with ngspice.*

| Quantity | Calculated,<br>typical pad | Simulated,<br>typical pad | Simulated,<br>slow pad | Limit | Margin |
|---|---|---|---|---|---|
| Low level, pad on | 15.3 mV | 15.3 mV | 23.6 mV | at most 0.4 V (VOL of the line) | 0.376 V |
| Rise to 0.7 x 3 V | 385 ns | 385 ns | 384 ns | at most 1 µs (edge time) | 615 ns |
| High level with 10 µA leakage | 2.9 V | 2.9 V | 2.9 V | at least 2.1 V (0.7 x 3 V) | 0.8 V |
<!-- spice-iso7816:end -->

<a id="wire-can"></a>

### CAN with a transceiver (XCVR=1)

Parts: 3.3 V CAN transceiver (not a 5 V-only part), 10 kΩ pull-up on TXD, 120 Ω termination at each end of the bus.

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

<a id="spice-can"></a>

<!-- spice-can:begin -->
Circuit: CAN with a transceiver: termination and TXD pull-up, 20 m of cable. Are dominant and recessive inside the levels of the bus?

- Files: [can.asc](../diagrams/06_schematics/spice/can.asc) for LTspice, [can.cir](../diagrams/06_schematics/spice/can.cir) for ngspice.
- Nobody drives the recessive level: the two 120 Ω resistors pull CANH and CANL together. They also match the cable.
- With 60 Ω in total a 3.3 V transceiver gives about 2 V. The model has 20 Ω per output: 3.3 V x 60 / 100 = 1.98 V.
- Without the far resistor each dominant edge comes back from the open end, and the level swings between 1.2 and 4.5 V, as the plot shows.
- 10 kΩ on TXD keeps the transceiver recessive while the pads are released, for example during a load. A leakage of 10 µA costs 0.1 V.
- Basis: ISO 11898-2: 120 Ω, 1.5 to 3 V dominant, thresholds 0.5 and 0.9 V.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/can.dark.svg">
  <img alt="CAN with a transceiver: termination and TXD pull-up, 20 m of cable: simulated curves" src="../diagrams/06_schematics/spice/can.light.svg">
</picture>

*CAN with a transceiver: termination and TXD pull-up, 20 m of cable, simulated with ngspice.*

| Quantity | Calculated | Simulated | Limit | Margin |
|---|---|---|---|---|
| Dominant level | 1.98 V | 1.98 V | 1.5 V to 3 V | 0.48 V |
| Recessive level | limit only | 0 V | at most 50 mV | 50 mV |
| Back to 0.5 V, cable included | limit only | 108 ns | at most 200 ns (our limit: 10 % of a bit at<br>500 kbit/s) | 92 ns |
| TXD with the pad released | 3.2 V | 3.2 V | at least 2.31 V (0.7 x 3.3 V) | 0.89 V |
<!-- spice-can:end -->

<a id="wire-can_bench"></a>

### CAN bench bus, no transceiver

Parts: 1 pull-up, 2.2 kΩ to 3.3 V.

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

<a id="spice-can_bench"></a>

<!-- spice-can_bench:begin -->
Circuit: CAN bench bus: one pull-up. Is the recessive edge fast enough at 500 kbit/s?

- Files: [can_bench.asc](../diagrams/06_schematics/spice/can_bench.asc) for LTspice, [can_bench.cir](../diagrams/06_schematics/spice/can_bench.cir) for ngspice.
- The pads replace the transceivers: a pad pulls low for dominant, the resistor makes recessive.
- 2.2 kΩ and 100 pF (two pads, 30 cm of wire): 0.26 µs to 0.7 x 3.3 V, 13 % of a bit of 2 µs.
- At 1 Mbit/s the same edge takes a quarter of the bit. Then use 1 kΩ and short wires.
- The pad sinks 1.5 mA. This is a bench bus, not ISO 11898.
- Basis: Bit time at 500 kbit/s; half a bit as our own limit.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/can_bench.dark.svg">
  <img alt="CAN bench bus: one pull-up: simulated curves" src="../diagrams/06_schematics/spice/can_bench.light.svg">
</picture>

*CAN bench bus: one pull-up, simulated with ngspice.*

| Quantity | Calculated,<br>typical pad | Simulated,<br>typical pad | Simulated,<br>slow pad | Limit | Margin |
|---|---|---|---|---|---|
| Low level, pad on | 77.1 mV | 77.1 mV | 0.118 V | at most 0.4 V (VOL of the line) | 0.282 V |
| Rise to 0.7 x 3.3 V | 263 ns | 263 ns | 260 ns | at most 1 µs (half a bit at<br>500 kbit/s) | 737 ns |
| High level with 10 µA leakage | 3.28 V | 3.28 V | 3.28 V | at least 2.31 V (0.7 x 3.3 V) | 0.97 V |
<!-- spice-can_bench:end -->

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

<a id="spice-j1850"></a>

<!-- spice-j1850:begin -->
Circuit: SAE J1850 VPW: bus driver and receive divider. Are the bus level and the level at the pad right?

- Files: [j1850.asc](../diagrams/06_schematics/spice/j1850.asc) for LTspice, [j1850.cir](../diagrams/06_schematics/spice/j1850.cir) for ngspice.
- The bus idles at 0 V and is driven to about 7 V through a diode. The load resistors of all nodes pull it back.
- 500 Ω and 6 nF stand for a small bus: a time constant of 3 µs, inside 1.7 to 5.2 µs.
- The divider has two jobs. 8 V x 10 / 25 = 3.2 V keeps the pad safe, and the pad's threshold of about 1.65 V becomes 1.65 V x 2.5 = 4.1 V on the bus, inside 3.4 to 4.2 V.
- The slopes of 12 µs keep the bus quiet. The program allows 15 µs of error on a 64 µs pulse.
- PWM mode uses two wires at 5 V and a transceiver of its own.
- Basis: SAE J1850 through the data sheet of the Philips AU5783: levels, load, time constant **[verify the standard]**.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/j1850.dark.svg">
  <img alt="SAE J1850 VPW: bus driver and receive divider: simulated curves" src="../diagrams/06_schematics/spice/j1850.light.svg">
</picture>

*SAE J1850 VPW: bus driver and receive divider, simulated with ngspice.*

| Quantity | Calculated | Simulated | Limit | Margin |
|---|---|---|---|---|
| Bus, active | limit only | 7.31 V | 6.7 V to 8 V | 0.61 V |
| Highest level at the pad | limit only | 2.92 V | 2.31 V to 3.3 V (0.7 x 3.3 V, 3.3 V) | 0.38 V |
| Pulse of 64 µs at the pad | 64 µs | 62.1 µs | 49 µs to 79 µs (±15 µs) | 13.1 µs |
<!-- spice-j1850:end -->

<a id="wire-ws2812"></a>

### WS2812, SK6812 strip at 5 V

Parts: 74AHCT1G125 buffer (OE to GND), 330 Ω series resistor, 5 V supply with ≥ 470 µF.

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

<a id="spice-ws2812_level"></a>

<!-- spice-ws2812_level:begin -->
Circuit: WS2812: data level and supply of a 5 V strip. Does the strip see a 1, and does its supply hold?

- Files: [ws2812_level.asc](../diagrams/06_schematics/spice/ws2812_level.asc) for LTspice, [ws2812_level.cir](../diagrams/06_schematics/spice/ws2812_level.cir) for ngspice.
- The strip needs 0.7 x 5 V = 3.5 V for a 1. A pad gives 3.3 V. The 74AHCT buffer reads 2 V as a 1 and sends 5 V.
- 330 Ω is above the 100 to 150 Ω of a loose wire pair, so the reflected edge dies out. With 65 pF (LED input and 50 cm of wire) the edge takes 25 ns, a small part of the 420 ns of a 1.
- It also limits the current into the first LED when the strip has no supply: 5 V / 330 Ω = 15 mA.
- 470 µF: 30 LEDs switch on 1.8 A at once, and the wires need microseconds to deliver it. The supply drops by 1.8 A x 50 mΩ = 0.09 V, from the capacitor's own resistance.
- Basis: Data sheets of the WS2812B (0.7 x supply, 60 mA per LED) and of the 74AHCT1G125 (2 V).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/ws2812_level.dark.svg">
  <img alt="WS2812: data level and supply of a 5 V strip: simulated curves" src="../diagrams/06_schematics/spice/ws2812_level.light.svg">
</picture>

*WS2812: data level and supply of a 5 V strip, simulated with ngspice.*

| Quantity | Calculated,<br>typical pad | Simulated,<br>typical pad | Simulated,<br>slow pad | Limit | Margin |
|---|---|---|---|---|---|
| Level with the buffer | 5 V | 5 V | 5 V | at least 3.5 V (0.7 x 5 V) | 1.5 V |
| Level straight from the pad | 3.3 V | 3.3 V | 3.3 V | too low: 3.5 V needed | none |
| Rise, 0.5 V to 3.5 V | 25.4 ns | 25.3 ns | 25.3 ns | at most 100 ns (our limit: a<br>quarter of a 1) | 74.7 ns |
| Pulse of 420 ns at the strip | 420 ns | 422 ns | 423 ns | at least 220 ns (0 or 1 told<br>apart) | 202 ns |
| Supply when 30 LEDs switch on | 4.91 V | 4.91 V | 4.91 V | at least 4.5 V (our limit: 5 V -<br>10 %) | 0.41 V |
<!-- spice-ws2812_level:end -->

<a id="wire-buf5"></a>

### APA102, servo, PPM, DShot, SENT output at 5 V

Parts: 74AHCT buffer, 5 V supply.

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

<a id="spice-buf5"></a>

<!-- spice-buf5:begin -->
Circuit: 5 V output with a 74AHCT buffer. Does the buffer give a clean 5 V edge?

- Files: [buf5.asc](../diagrams/06_schematics/spice/buf5.asc) for LTspice, [buf5.cir](../diagrams/06_schematics/spice/buf5.cir) for ngspice.
- APA102 LEDs, servos and motor controllers with 5 V inputs want up to 0.7 x 5 V = 3.5 V. A pad gives 3.3 V.
- The 74AHCT buffer reads 2 V as a 1, which leaves 1.3 V, and sends 5 V.
- 25 Ω and 100 pF (1 m of wire): 5.5 ns, fast enough for a 2 MHz clock of an APA102.
- On wires over 0.5 m add 100 Ω at the output against ringing. The edge then takes 27 ns.
- Basis: Data sheet of the 74AHCT125: 2 V, about 25 Ω **[verify]**.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/buf5.dark.svg">
  <img alt="5 V output with a 74AHCT buffer: simulated curves" src="../diagrams/06_schematics/spice/buf5.light.svg">
</picture>

*5 V output with a 74AHCT buffer, simulated with ngspice.*

| Quantity | Calculated,<br>typical pad | Simulated,<br>typical pad | Simulated,<br>slow pad | Limit | Margin |
|---|---|---|---|---|---|
| Output high | 4.99 V | 4.99 V | 4.99 V | at least 3.5 V (0.7 x 5 V) | 1.49 V |
| Rise, 10 % to 90 % | 5.49 ns | 5.53 ns | 5.53 ns | at most 50 ns (our limit: 20 % of a 2 MHz<br>half clock) | 44.5 ns |
| Input of the buffer | 3.3 V | 3.3 V | 3.3 V | at least 2 V (VIH of the buffer) | 1.3 V |
<!-- spice-buf5:end -->

<a id="wire-onewire"></a>

### 1-Wire, DHT22

Parts: 4.7 kΩ pull-up to 3.3 V.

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

<a id="spice-onewire"></a>

<!-- spice-onewire:begin -->
Circuit: 1-Wire and DHT22: pull-up. Is the line high before the bit is read?

- Files: [onewire.asc](../diagrams/06_schematics/spice/onewire.asc) for LTspice, [onewire.cir](../diagrams/06_schematics/spice/onewire.cir) for ngspice.
- For a 1 the sensor lets go and the resistor lifts the line. The controller reads it within 15 µs of the start of the slot.
- 4.7 kΩ and 500 pF (about 10 m of cable): 1.1 x R x C = 2.6 µs to the 2.2 V of the sensor.
- A sensor without a supply wire draws up to 1.5 mA while it measures. 4.7 kΩ cannot give that, so connect its supply pin.
- Basis: Data sheet of the DS18B20: read slot of 15 µs, 2.2 V, pull-up of about 5 kΩ.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/onewire.dark.svg">
  <img alt="1-Wire and DHT22: pull-up: simulated curves" src="../diagrams/06_schematics/spice/onewire.light.svg">
</picture>

*1-Wire and DHT22: pull-up, simulated with ngspice.*

| Quantity | Calculated,<br>typical pad | Simulated,<br>typical pad | Simulated,<br>slow pad | Limit | Margin |
|---|---|---|---|---|---|
| Low level, pad on | 36.3 mV | 36.3 mV | 55.8 mV | at most 0.4 V (VOL of the line) | 0.344 V |
| Rise to 2.2 V | 2.62 µs | 2.62 µs | 2.61 µs | at most 14 µs (read slot, 1 µs<br>start pulse) | 11.4 µs |
| High level with 10 µA leakage | 3.25 V | 3.25 V | 3.25 V | at least 2.2 V | 1.05 V |
<!-- spice-onewire:end -->

<a id="wire-cec"></a>

### HDMI-CEC

Parts: 27 kΩ pull-up to 3.3 V, series protection, HDMI connector.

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

<a id="spice-cec"></a>

<!-- spice-cec:begin -->
Circuit: HDMI-CEC: pull-up and series resistor. Are the edge and the low level inside the limits of the bus?

- Files: [cec.asc](../diagrams/06_schematics/spice/cec.asc) for LTspice, [cec.cir](../diagrams/06_schematics/spice/cec.cir) for ngspice.
- Every device on the bus has its own 27 kΩ to 3.3 V, so the value is given.
- 1.5 nF (cables and three devices): 2.2 x R x C = 89 µs, with the leakage 94 µs. The limit of 250 µs allows about 4 nF.
- The series resistor protects the pad against a cable that is plugged in live. 100 Ω limits a 5 V fault to about 10 mA.
- It costs little: the low level is 19 mV, and 0.21 V with ten devices on the bus and the slow pad.
- Basis: HDMI specification, CEC supplement: 27 kΩ, 250 µs, 0.6 V **[verify, limits from memory]**.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/cec.dark.svg">
  <img alt="HDMI-CEC: pull-up and series resistor: simulated curves" src="../diagrams/06_schematics/spice/cec.light.svg">
</picture>

*HDMI-CEC: pull-up and series resistor, simulated with ngspice.*

| Quantity | Calculated,<br>typical pad | Simulated,<br>typical pad | Simulated,<br>slow pad | Limit | Margin |
|---|---|---|---|---|---|
| Low level, pad on | 18.6 mV | 18.3 mV | 21.8 mV | at most 0.6 V (VOL) | 0.578 V |
| Rise, 10 % to 90 % | 94.8 µs | 94.9 µs | 94.9 µs | at most 250 µs (rise time) | 155 µs |
| High level | 3.25 V | 3.25 V | 3.25 V | at least 2.5 V (VOH) | 0.75 V |
<!-- spice-cec:end -->

<a id="wire-ps2"></a>

### PS/2

Parts: One BSS138 level shifter per line (CLK, DATA): gate to 3.3 V, 10 kΩ to 3.3 V on the pad side, 10 kΩ to 5 V on the device side if the device has none.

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

<a id="spice-ps2"></a>

<!-- spice-ps2:begin -->
Circuit: PS/2: MOSFET level shifter per line. Does the shifter keep 5 V away from the pad and pass a low in both directions?

- Files: [ps2.asc](../diagrams/06_schematics/spice/ps2.asc) for LTspice, [ps2.cir](../diagrams/06_schematics/spice/ps2.cir) for ngspice.
- A keyboard works at 5 V, and many have their own pull-ups to 5 V. With 10 kΩ inside and 4.7 kΩ to 3.3 V outside, the pad would see (3.3 V / 4.7 kΩ + 5 V / 10 kΩ) x 3.2 kΩ = 3.84 V, too much.
- One BSS138 per line: gate to 3.3 V, source to the pad with 10 kΩ to 3.3 V, drain to the keyboard with 10 kΩ to 5 V. Leave the 5 V resistor out when the keyboard has its own.
- When Cleo pulls the source low the MOSFET opens and the keyboard sees the low. When the keyboard pulls low, the diode in the MOSFET starts and then the channel opens.
- With both sides released the gate and the source are at 3.3 V, so the MOSFET is off and 5 V stays on its side.
- The clock runs at 10 to 16.7 kHz, and the data is stable 5 µs before its edge. The pad reads a 1 again 0.75 µs after a release, with 200 pF of cable.
- Basis: IBM PS/2 interface: 10 to 16.7 kHz, open collector, 5 V **[verify]**; onsemi BSS138 data sheet: threshold 0.8 to 1.5 V, 27 pF.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/ps2.dark.svg">
  <img alt="PS/2: MOSFET level shifter per line: simulated curves" src="../diagrams/06_schematics/spice/ps2.light.svg">
</picture>

*PS/2: MOSFET level shifter per line, simulated with ngspice.*

| Quantity | Calculated,<br>typical pad | Simulated,<br>typical pad | Simulated,<br>slow pad | Limit | Margin |
|---|---|---|---|---|---|
| Highest level at the pad | 3.3 V | 3.3 V | 3.3 V | at most 3.6 V (3.3 V + 0.3 V) | 0.3 V |
| Device side, Cleo pulls low | limit only | 48.6 mV | 72 mV | at most 0.8 V (VIL) | 0.728 V |
| Pad side, device pulls low | limit only | 44.4 mV | 44.4 mV | at most 0.8 V (VIL) | 0.756 V |
| Rise at the pad after a release | limit only | 749 ns | 742 ns | at most 5 µs (data set-up time) | 4.25 µs |
| Device side, released | limit only | 4.97 V | 4.97 V | at least 3.5 V (0.7 x 5 V) | 1.47 V |
| Without the shifter: pad with<br>4.7 kΩ to 3.3 V, device with<br>10 kΩ to 5 V | 3.84 V | 3.84 V | 3.84 V | not allowed: above 3.6 V | none |
<!-- spice-ps2:end -->

<a id="wire-od_one"></a>

### TM1637 display, SWIM

Parts: Pull-up to 3.3 V on the data wire (DIO, SWIM).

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

<a id="spice-od_one"></a>

<!-- spice-od_one:begin -->
Circuit: SWIM and TM1637: pull-up. Does SWIM rise within one sampling period?

- Files: [od_one.asc](../diagrams/06_schematics/spice/od_one.asc) for LTspice, [od_one.cir](../diagrams/06_schematics/spice/od_one.cir) for ngspice.
- SWIM samples every 100 ns, and its manual asks for a rise time below that.
- 1 kΩ and 50 pF: 56 ns to 0.7 x 3.3 V. 4.7 kΩ would take 0.28 µs.
- The pad sinks 3.1 mA. 680 Ω, often used, works too: the low level is 0.36 V with the slow pad.
- The TM1637 display is slow; 1 kΩ works there too, and most modules have their own 10 kΩ.
- Basis: ST UM0470: rise time of SWIM below one sampling period of 100 ns.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/od_one.dark.svg">
  <img alt="SWIM and TM1637: pull-up: simulated curves" src="../diagrams/06_schematics/spice/od_one.light.svg">
</picture>

*SWIM and TM1637: pull-up, simulated with ngspice.*

| Quantity | Calculated,<br>typical pad | Simulated,<br>typical pad | Simulated,<br>slow pad | Limit | Margin |
|---|---|---|---|---|---|
| Low level, pad on | 0.166 V | 0.166 V | 0.249 V | at most 0.4 V (VOL of the line) | 0.151 V |
| Rise to 0.7 x 3.3 V | 58 ns | 58 ns | 56.6 ns | at most 100 ns (sampling period) | 42 ns |
| High level with 10 µA leakage | 3.29 V | 3.29 V | 3.29 V | at least 2.31 V (0.7 x 3.3 V) | 0.98 V |
<!-- spice-od_one:end -->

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

<a id="spice-swd"></a>

<!-- spice-swd:begin -->
Circuit: SWD: pull-up on SWDIO. Does the line stay high while nobody drives it?

- Files: [swd.asc](../diagrams/06_schematics/spice/swd.asc) for LTspice, [swd.cir](../diagrams/06_schematics/spice/swd.cir) for ngspice.
- At each change of direction nobody drives SWDIO for one clock. The pull-up keeps it from floating.
- Many targets have a weak pull-up of 30 to 100 kΩ. 10 kΩ keeps the line at 3.2 V with 10 µA of leakage; 100 kΩ would leave 2.3 V.
- The driver has to sink 0.33 mA.
- Basis: Arm debug interface: a pull-up on SWDIO, 100 kΩ recommended **[verify]**.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/swd.dark.svg">
  <img alt="SWD: pull-up on SWDIO: simulated curves" src="../diagrams/06_schematics/spice/swd.light.svg">
</picture>

*SWD: pull-up on SWDIO, simulated with ngspice.*

| Quantity | Calculated,<br>typical pad | Simulated,<br>typical pad | Simulated,<br>slow pad | Limit | Margin |
|---|---|---|---|---|---|
| Low level, pad on | 16.9 mV | 16.9 mV | 26 mV | at most 0.4 V (VOL of the line) | 0.374 V |
| Rise to 0.7 x 3.3 V | 382 ns | 382 ns | 382 ns | no time limit | none |
| High level with 10 µA leakage | 3.2 V | 3.2 V | 3.2 V | at least 2.31 V (0.7 x 3.3 V) | 0.89 V |
<!-- spice-swd:end -->

<a id="wire-mdio"></a>

### MDIO

Parts: 1.5 kΩ pull-up on MDIO.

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

<a id="spice-mdio"></a>

<!-- spice-mdio:begin -->
Circuit: MDIO: pull-up. Does the line rise within one clock of MDC?

- Files: [mdio.asc](../diagrams/06_schematics/spice/mdio.asc) for LTspice, [mdio.cir](../diagrams/06_schematics/spice/mdio.cir) for ngspice.
- 1.5 kΩ to 3.3 V is the value of the standard.
- With 100 pF the line reaches 2.0 V after 0.9 x R x C = 0.13 µs, inside one MDC period of 400 ns.
- With the 470 pF that the standard allows it takes 0.66 µs. Then use a slower MDC.
- The pad sinks 2.1 mA and holds 0.11 V, the slow pad 0.17 V.
- Basis: IEEE 802.3 clause 22: 1.5 kΩ, 2.5 MHz, 2.0 V, 0.4 V.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/mdio.dark.svg">
  <img alt="MDIO: pull-up: simulated curves" src="../diagrams/06_schematics/spice/mdio.light.svg">
</picture>

*MDIO: pull-up, simulated with ngspice.*

| Quantity | Calculated,<br>typical pad | Simulated,<br>typical pad | Simulated,<br>slow pad | Limit | Margin |
|---|---|---|---|---|---|
| Low level, pad on | 0.112 V | 0.112 V | 0.17 V | at most 0.4 V (VOL of the line) | 0.23 V |
| Rise to 2.0 V | 136 ns | 136 ns | 133 ns | at most 400 ns (one MDC period) | 264 ns |
| High level with 10 µA leakage | 3.28 V | 3.28 V | 3.28 V | at least 2 V | 1.28 V |
<!-- spice-mdio:end -->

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

<a id="spice-mii"></a>

<!-- spice-mii:begin -->
Circuit: MII: pull-down on TX_EN. Does the PHY see no frame while the pads are released?

- Files: [mii.asc](../diagrams/06_schematics/spice/mii.asc) for LTspice, [mii.cir](../diagrams/06_schematics/spice/mii.cir) for ngspice.
- TX_EN = 1 starts a frame. The pull-down keeps it at 0 while the pads are released.
- 10 kΩ and 30 pF: a line that was high reaches 0.8 V 0.45 µs after the release, about one clock of 400 ns. The program ends each frame with TX_EN = 0, so this case does not occur in normal use.
- 10 µA of leakage lift the line to 0.1 V only.
- Basis: IEEE 802.3 clause 22: 0.8 V, 2.5 MHz at 10 Mbit/s.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/mii.dark.svg">
  <img alt="MII: pull-down on TX_EN: simulated curves" src="../diagrams/06_schematics/spice/mii.light.svg">
</picture>

*MII: pull-down on TX_EN, simulated with ngspice.*

| Quantity | Calculated,<br>typical pad | Simulated,<br>typical pad | Simulated,<br>slow pad | Limit | Margin |
|---|---|---|---|---|---|
| Fall to 0.8 V after the release | 454 ns | 454 ns | 454 ns | no time limit | none |
| Level with 10 µA leakage | 0.1 V | 0.101 V | 0.101 V | at most 0.8 V (VIL) | 0.699 V |
<!-- spice-mii:end -->

<a id="wire-lpc"></a>

### LPC bus, SEGA Maple

Parts: 15 kΩ pull-ups on LAD[3:0]; Maple: on both lines.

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

<a id="spice-lpc"></a>

<!-- spice-lpc:begin -->
Circuit: LPC and Maple: pull-ups. What does a released line do?

- Files: [lpc.asc](../diagrams/06_schematics/spice/lpc.asc) for LTspice, [lpc.cir](../diagrams/06_schematics/spice/lpc.cir) for ngspice.
- On LPC the driver sets LAD high for one clock before it lets go. The pull-up only has to hold that level.
- The bus allows 15 to 100 kΩ. 15 kΩ is the strongest value: it holds 3.15 V with 10 µA of leakage, 100 kΩ would leave 2.3 V.
- It costs a driver 0.22 mA.
- A line that was left low would need 1 µs. That is why the bus rule asks for the high clock first.
- On Maple both sides drive the lines during a frame, and the pull-ups hold the idle level.
- Basis: Intel LPC specification 1.1: pull-ups of 15 to 100 kΩ on LAD, turn-around with a high clock **[verify, the Intel page did not open]**.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/lpc.dark.svg">
  <img alt="LPC and Maple: pull-ups: simulated curves" src="../diagrams/06_schematics/spice/lpc.light.svg">
</picture>

*LPC and Maple: pull-ups, simulated with ngspice.*

| Quantity | Calculated,<br>typical pad | Simulated,<br>typical pad | Simulated,<br>slow pad | Limit | Margin |
|---|---|---|---|---|---|
| Low level, pad on | 11.1 mV | 11.1 mV | 17.1 mV | at most 0.4 V (VOL of the line) | 0.383 V |
| Rise to 0.7 x 3.3 V | 989 ns | 989 ns | 987 ns | no time limit | none |
| High level with 10 µA leakage | 3.15 V | 3.15 V | 3.15 V | at least 2.31 V (0.7 x 3.3 V) | 0.84 V |
<!-- spice-lpc:end -->

<a id="wire-ir"></a>

### Infrared remote control

Parts: Transmit: IR LED with a transistor driver; receive: 3.3 V demodulating receiver module (36 to 40 kHz).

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

<a id="spice-ir"></a>

<!-- spice-ir:begin -->
Circuit: Infrared: LED driver and receiver module. Does the LED get its 100 mA, and how much does the pad give?

- Files: [ir.asc](../diagrams/06_schematics/spice/ir.asc) for LTspice, [ir.cir](../diagrams/06_schematics/spice/ir.cir) for ngspice.
- LED: (3.3 V - 1.35 V - 0.1 V) / 100 mA = 18 Ω. The LED is on for a third of the carrier period, so its average is 33 mA during a mark.
- Base: (3.3 V - 0.8 V) / (680 + 53) Ω = 3.4 mA. That is 1/30 of the LED current, enough to switch the transistor fully on, and below the 4.9 mA that the slow pad gives at 0.4 V.
- 10 kΩ from base to ground keep the LED off while the pads are released.
- The receiver module has its own pull-up of about 30 kΩ and connects directly. Filter its supply with 100 Ω and 4.7 µF.
- Basis: Usual 940 nm LEDs (1.35 V at 100 mA) and 38 kHz receiver modules **[verify for your part]**.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/ir.dark.svg">
  <img alt="Infrared: LED driver and receiver module: simulated curves" src="../diagrams/06_schematics/spice/ir.light.svg">
</picture>

*Infrared: LED driver and receiver module, simulated with ngspice.*

| Quantity | Calculated,<br>typical pad | Simulated,<br>typical pad | Simulated,<br>slow pad | Limit | Margin |
|---|---|---|---|---|---|
| Current of the 3.3 V<br>supply, LED on | 98.6 mA | 99.8 mA | 99.8 mA | 80 mA to 120 mA (LED rated 100 mA) | 19.8 mA |
| Current of the pad | 3.41 mA | 3.44 mA | 3.31 mA | at most 4.9 mA (slow pad at 0.4 V) | 1.46 mA |
| Transistor fully on | limit only | 95.3 mV | 96.5 mV | at most 0.3 V (saturation) | 0.203 V |
<!-- spice-ir:end -->

<a id="wire-div5"></a>

### HC-SR04, HX711, SENT, Wiegand input from 5 V parts

Parts: Divider or level shifter on every 5 V input.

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

<a id="spice-div5"></a>

<!-- spice-div5:begin -->
Circuit: Divider from 5 V to a pad. Is the pad safe at 5.5 V and still a 1 at 4.5 V?

- Files: [div5.asc](../diagrams/06_schematics/spice/div5.asc) for LTspice, [div5.cir](../diagrams/06_schematics/spice/div5.cir) for ngspice.
- The pad gets 3.9 / (2.2 + 3.9) = 64 % of the input: 3.20 V at 5 V.
- The margins are shared: 0.08 V to 3.6 V when the device supply is 10 % high, 0.57 V above the threshold when it is 10 % low.
- The divider takes 0.8 mA from the device. Seen from the pad it is 1.4 kΩ, and with 20 pF the delay is 36 ns.
- 1 kΩ and 2 kΩ, often used, give 3.33 V at 5 V and 3.67 V at 5.5 V: too much.
- Basis: Limit of the pad: 3.3 V + 0.3 V as for usual CMOS inputs **[verify for the pads]**.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/div5.dark.svg">
  <img alt="Divider from 5 V to a pad: simulated curves" src="../diagrams/06_schematics/spice/div5.light.svg">
</picture>

*Divider from 5 V to a pad, simulated with ngspice.*

| Quantity | Calculated | Simulated | Limit | Margin |
|---|---|---|---|---|
| Pad, device at 4.5 V | 2.88 V | 2.88 V | at least 2.31 V (0.7 x 3.3 V) | 0.57 V |
| Pad, device at 5 V | 3.2 V | 3.2 V | at most 3.3 V | 0.1 V |
| Pad, device at 5.5 V | 3.52 V | 3.52 V | at most 3.6 V (3.3 V + 0.3 V) | 80 mV |
| Delay at 5 V | 36.1 ns | 39.2 ns | at most 1 µs (our limit) | 961 ns |
<!-- spice-div5:end -->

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

<a id="spice-wiegand"></a>

<!-- spice-wiegand:begin -->
Circuit: Wiegand output: open collector with NPN. Are the pulses at the panel clean after 100 m of cable?

- Files: [wiegand.asc](../diagrams/06_schematics/spice/wiegand.asc) for LTspice, [wiegand.cir](../diagrams/06_schematics/spice/wiegand.cir) for ngspice.
- The panel pulls the lines up to 5 V, here with 1 kΩ. The reader only pulls them low, so an open collector is right and the pad never sees 5 V.
- Base: (3.3 V - 0.7 V) / 4.75 kΩ = 0.55 mA. The panel needs 5 mA: a gain of 9 is enough, and the transistor has over 100.
- 47 kΩ from base to ground keep the lines idle while the pads are released.
- 100 m of cable have about 10 nF. The line is back at 4 V after 16 µs; the gap between pulses is at least 200 µs.
- Basis: SIA AC-01 Wiegand interface: 1.0 V, 4.0 V, pulse of 20 to 100 µs **[verify]**.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/wiegand.dark.svg">
  <img alt="Wiegand output: open collector with NPN: simulated curves" src="../diagrams/06_schematics/spice/wiegand.light.svg">
</picture>

*Wiegand output: open collector with NPN, simulated with ngspice.*

| Quantity | Calculated,<br>typical pad | Simulated,<br>typical pad | Simulated,<br>slow pad | Limit | Margin |
|---|---|---|---|---|---|
| Pulse level | limit only | 64.5 mV | 64.7 mV | at most 1 V | 0.935 V |
| Idle level | 5 V | 5 V | 5 V | at least 4 V | 1 V |
| Back to 4 V | 15.9 µs | 16 µs | 16 µs | at most 200 µs (shortest gap) | 184 µs |
<!-- spice-wiegand:end -->

<a id="wire-dali"></a>

### DALI

Parts: Opto-isolated DALI interface, bus power supply (16 V: never on a pad).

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

<a id="spice-dali"></a>

<!-- spice-dali:begin -->
Circuit: DALI: isolated transmitter and receiver. Are the bus levels right, and is the receiver threshold between 6.5 and 9.5 V?

- Files: [dali.asc](../diagrams/06_schematics/spice/dali.asc) for LTspice, [dali.cir](../diagrams/06_schematics/spice/dali.cir) for ngspice.
- The bus is supplied with 16 V and at most 250 mA. A sender shorts it. The opto-isolators keep it away from the board.
- Receiver: bridge 1.0 V + Zener 5.6 V + LED 0.9 V + 0.3 V at the resistor = 7.9 V. There the pad switches, in the middle of 6.5 to 9.5 V.
- 3.9 kΩ: (15.9 V - 8.1 V) / 3.9 kΩ = 2.0 mA, the most that one device should take from the bus.
- 22 kΩ at the output: the opto-isolator has to pull 0.15 mA only, so a weak one works. One half bit is 417 µs, so the slow edge does not matter.
- The bus has 16 V and never touches a pad. The Zener diode is a 5.6 V source in the model.
- Basis: IEC 62386-101: 9.5 to 22.5 V, 6.5 V, 250 mA; 2 mA per device and 4.5 V from memory **[verify]**.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/dali.dark.svg">
  <img alt="DALI: isolated transmitter and receiver: simulated curves" src="../diagrams/06_schematics/spice/dali.light.svg">
</picture>

*DALI: isolated transmitter and receiver, simulated with ngspice.*

| Quantity | Calculated | Simulated | Limit | Margin |
|---|---|---|---|---|
| Bus, idle | 15.9 V | 15.9 V | 9.5 V to 22.5 V | 6.4 V |
| Bus, pulled low | limit only | 3 V | at most 4.5 V (sender) | 1.5 V |
| Pad, bus idle | limit only | 7.49 mV | at most 0.99 V (0.3 x 3.3 V) | 0.983 V |
| Pad, bus low | 3.3 V | 3.3 V | at least 2.31 V (0.7 x 3.3 V) | 0.99 V |
| Bus level where the pad switches | 7.88 V | 7.85 V | 6.5 V to 9.5 V | 1.35 V |
<!-- spice-dali:end -->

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

<a id="spice-psi5"></a>

<!-- spice-psi5:begin -->
Circuit: PSI5: current sender and comparator. Does the sender add 26 mA, whatever the bus voltage is?

- Files: [psi5.asc](../diagrams/06_schematics/spice/psi5.asc) for LTspice, [psi5.cir](../diagrams/06_schematics/spice/psi5.cir) for ngspice.
- The sender adds 26 mA to its quiescent current. A transistor with a resistor in the emitter is a constant current: (3.3 V - 0.74 V) / 100 Ω = 25.5 mA.
- The current does not depend on the bus voltage, as the two curves show. The pad gives only the base current, 0.2 mA.
- Control unit side: 10 Ω in the supply turn 26 mA into 0.26 V. The comparator threshold is in the middle: 8 mA + 13 mA = 21 mA, 0.21 V.
- The sync pulse lifts the bus by about 3 V. A divider and a comparator detect it; its level depends on the control unit.
- Basis: PSI5 base standard, class of 22 to 30 mA; data sheet of the AS5172 for the sink current **[verify the quiescent range]**.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/psi5.dark.svg">
  <img alt="PSI5: current sender and comparator: simulated curves" src="../diagrams/06_schematics/spice/psi5.light.svg">
</picture>

*PSI5: current sender and comparator, simulated with ngspice.*

| Quantity | Calculated,<br>typical pad | Simulated,<br>typical pad | Simulated,<br>slow pad | Limit | Margin |
|---|---|---|---|---|---|
| Quiescent current | 8 mA | 8 mA | 8 mA | 4 mA to 19 mA | 4 mA |
| Current of a 1, 8 V | 33.6 mA | 33.4 mA | 33.3 mA | 30 mA to 38 mA (22 to 30 mA more) | 3.3 mA |
| Current of a 1, 11 V | 33.6 mA | 33.4 mA | 33.4 mA | 30 mA to 38 mA (22 to 30 mA more) | 3.4 mA |
| Comparator, 1 | 3.3 V | 3.3 V | 3.3 V | at least 2.31 V (0.7 x 3.3 V) | 0.99 V |
| Comparator, 0 | limit only | 0 V | 0 V | at most 0.99 V (0.3 x 3.3 V) | 0.99 V |
<!-- spice-psi5:end -->

<a id="wire-i2s"></a>

### I2S

Parts: 3.3 V I2S DAC or ADC module.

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

<a id="spice-i2s"></a>

<!-- spice-i2s:begin -->
Circuit: I2S: direct connection at 3.3 V. Is the bit clock clean at the module?

- Files: [i2s.asc](../diagrams/06_schematics/spice/i2s.asc) for LTspice, [i2s.cir](../diagrams/06_schematics/spice/i2s.cir) for ngspice.
- A 3.3 V module connects directly. The simulation shows that no resistor or buffer is needed.
- Pad and 50 pF (module and 30 cm of wire): 2.2 x 53 Ω x 50 pF = 5.8 ns, 9 ns with the slow pad. That is 3 % of the 326 ns period of a 3.07 MHz bit clock.
- With wires over 30 cm put 47 Ω at the pad against ringing: 53 + 47 Ω is about the impedance of a loose wire pair.
- Basis: Philips I2S bus specification: rise time up to 15 % of the period **[verify]**.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/i2s.dark.svg">
  <img alt="I2S: direct connection at 3.3 V: simulated curves" src="../diagrams/06_schematics/spice/i2s.light.svg">
</picture>

*I2S: direct connection at 3.3 V, simulated with ngspice.*

| Quantity | Calculated,<br>typical pad | Simulated,<br>typical pad | Simulated,<br>slow pad | Limit | Margin |
|---|---|---|---|---|---|
| Clock high | 3.3 V | 3.3 V | 3.3 V | at least 2.31 V (0.7 x 3.3 V) | 0.99 V |
| Rise, 10 % to 90 % | 5.82 ns | 6.08 ns | 9.14 ns | at most 48 ns (15 % of the period) | 38.9 ns |
<!-- spice-i2s:end -->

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

<a id="spice-spdif"></a>

<!-- spice-spdif:begin -->
Circuit: S/PDIF on coax: level, impedance and receiver. Is the level 0.5 V into 75 Ω, and does the receiver give a clean edge?

- Files: [spdif.asc](../diagrams/06_schematics/spice/spdif.asc) for LTspice, [spdif.cir](../diagrams/06_schematics/spice/spdif.cir) for ngspice.
- The coax wants 0.5 V peak to peak and a source of 75 Ω. A divider does both from 3.3 V.
- With 12 Ω in the buffer: 3.3 V x 110 / 362 = 1.00 V open, and 252 Ω parallel to 110 Ω = 77 Ω. Into 75 Ω this is 0.50 V.
- 100 nF block a DC difference between the two devices. With 150 Ω their corner is 11 kHz, far below the 1 MHz of the slowest pulses.
- Receiver: 75 Ω at the end of the coax, then a comparator. It must react to 0.2 V.
- The same comparator reads SMPTE LTC, a slow signal of 0.5 to 4 V, and Differential Manchester.
- Basis: IEC 60958-3: 0.5 V ±20 %, 75 Ω, 0.2 V **[verify, read in ST AN5073]**.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/spdif.dark.svg">
  <img alt="S/PDIF on coax: level, impedance and receiver: simulated curves" src="../diagrams/06_schematics/spice/spdif.light.svg">
</picture>

*S/PDIF on coax: level, impedance and receiver, simulated with ngspice.*

| Quantity | Calculated | Simulated | Limit | Margin |
|---|---|---|---|---|
| Level on the coax, peak to peak | 0.496 V | 0.499 V | 0.4 V to 0.6 V (0.5 V ±20 %) | 99 mV |
| Receiver output | 3.3 V | 3.3 V | at least 2.31 V (0.7 x 3.3 V) | 0.99 V |
<!-- spice-spdif:end -->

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

<a id="spice-rs422"></a>

<!-- spice-rs422:begin -->
Circuit: RS-422: termination at the receiver, 50 m of cable. Does the encoder pair arrive with enough level?

- Files: [rs422.asc](../diagrams/06_schematics/spice/rs422.asc) for LTspice, [rs422.cir](../diagrams/06_schematics/spice/rs422.cir) for ngspice.
- RS-422 has one driver per pair, so one resistor at the receiver is enough. 100 Ω equals the impedance of the cable.
- A driver must give 2 V into 100 Ω. With 17 Ω per output it is 3.3 V x 100 / 134 = 2.46 V, twelve times the 0.2 V of the receiver.
- Clock and answer both travel through the cable: 50 m cost 0.5 µs. An SSI clock with a half period below that needs a later sample point.
- IRIG-B uses one pair in the same way.
- Basis: TIA/EIA-422-B: 2 V into 100 Ω, ±0.2 V.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/rs422.dark.svg">
  <img alt="RS-422: termination at the receiver, 50 m of cable: simulated curves" src="../diagrams/06_schematics/spice/rs422.light.svg">
</picture>

*RS-422: termination at the receiver, 50 m of cable, simulated with ngspice.*

| Quantity | Calculated | Simulated | Limit | Margin |
|---|---|---|---|---|
| Far end, high | 2.46 V | 2.46 V | at least 2 V (driver level) | 0.46 V |
| Far end, low | -2.46 V | -2.46 V | at most -2 V (driver level) | 0.46 V |
| Highest level, terminated | 2.46 V | 2.46 V | none | none |
| Delay of 50 m, one way | 250 ns | 250 ns | 5 ns per metre | none |
<!-- spice-rs422:end -->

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

<a id="spice-spw"></a>

<!-- spice-spw:begin -->
Circuit: LVDS pair of a SpaceWire link, 10 m of cable. Is the pair inside the LVDS levels at the receiver?

- Files: [spw.asc](../diagrams/06_schematics/spice/spw.asc) for LTspice, [spw.cir](../diagrams/06_schematics/spice/spw.cir) for ngspice.
- An LVDS driver sends 3.5 mA around the loop. The resistor at the receiver turns it into 3.5 mA x 100 Ω = 0.35 V.
- 100 Ω is also the impedance of the cable. With 300 Ω the level is higher, but every edge comes back and disturbs the next bits.
- The receiver needs 0.1 V, so there is a factor of 3.5. Many receivers have the resistor inside; do not fit it twice.
- Cleo's pads cannot make LVDS levels. The drivers and receivers are external parts.
- Basis: TIA/EIA-644-A: 247 to 454 mV into 100 Ω, ±100 mV; ECSS-E-ST-50-12C for the link.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/spw.dark.svg">
  <img alt="LVDS pair of a SpaceWire link, 10 m of cable: simulated curves" src="../diagrams/06_schematics/spice/spw.light.svg">
</picture>

*LVDS pair of a SpaceWire link, 10 m of cable, simulated with ngspice.*

| Quantity | Calculated | Simulated | Limit | Margin |
|---|---|---|---|---|
| Far end, high | 0.35 V | 0.348 V | 0.247 V to 0.454 V | 0.101 V |
| Far end, low | -0.35 V | -0.348 V | -0.454 V to -0.247 V | 0.101 V |
<!-- spice-spw:end -->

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

<a id="spice-rfid"></a>

<!-- spice-rfid:begin -->
Circuit: EM4100: envelope detector and comparator. Does the detector follow the bits and not the carrier?

- Files: [rfid.asc](../diagrams/06_schematics/spice/rfid.asc) for LTspice, [rfid.cir](../diagrams/06_schematics/spice/rfid.cir) for ngspice.
- The tag switches a load at its coil, and the voltage at the reader coil changes by some percent. The model has 6 V with 10 % steps.
- The detector must bridge the carrier period of 8 µs and follow a half bit of 256 µs. 10 kΩ x 4.7 nF = 47 µs lies between them.
- 10 kΩ and 1 nF take away the rest of the carrier. 100 kΩ and 22 nF make the average that the comparator uses as threshold.
- Manchester data has no average of its own, so a slow threshold of 2.2 ms works.
- Coils and the transmit switch depend on your antenna and are not modelled. Qi uses the same detector at 2 kbit/s.
- Basis: Data sheet of the EM4100: 125 kHz, 64 periods per bit.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/rfid.dark.svg">
  <img alt="EM4100: envelope detector and comparator: simulated curves" src="../diagrams/06_schematics/spice/rfid.light.svg">
</picture>

*EM4100: envelope detector and comparator, simulated with ngspice.*

| Quantity | Calculated | Simulated | Limit | Margin |
|---|---|---|---|---|
| Edge at the pad, late by | limit only | 4.64 µs | at most 64 µs (a quarter of a half bit) | 59.4 µs |
| Pad, coil voltage high | 3.3 V | 3.3 V | at least 2.31 V (0.7 x 3.3 V) | 0.99 V |
| Pad, coil voltage low | limit only | 0 V | at most 0.99 V (0.3 x 3.3 V) | 0.99 V |
<!-- spice-rfid:end -->

<a id="wire-usb_dev"></a>

### USB low speed, device

Parts: Per line 47 Ω in series and 270 pF to GND, 1.5 kΩ from `uio[6]` to D−, micro-USB connector; for a compliant device a low-speed transceiver (TUSB1106, USB1T11A) and a changed program.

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

<a id="spice-usb_dev"></a>

<!-- spice-usb_dev:begin -->
Circuit: USB low-speed device: pull-up, series resistors and edge capacitors. Is the device detected, and are the edges inside 75 to 300 ns?

- Files: [usb_dev.asc](../diagrams/06_schematics/spice/usb_dev.asc) for LTspice, [usb_dev.cir](../diagrams/06_schematics/spice/usb_dev.cir) for ngspice.
- 1.5 kΩ on D− says: low-speed device. Against the 15 kΩ of the host it gives 3.3 V x 15 / 16.55 = 2.99 V; the host needs 2.7 V.
- It is fed from a pad, so the program can attach and detach. The pad adds 53 Ω, 3.5 % of the value, inside the 5 % of the standard. The slow pad adds 5.5 %: 1.47 kΩ 1 % stays inside at every corner.
- The standard asks for edges of 75 to 300 ns into 200 to 600 pF. The pad and 47 Ω with 270 pF on the line give 103 ns to 190 ns, and stay inside with the slow and the fast pad. The falling edge is up to 10 % faster than the model: 84 ns at the fast corner.
- 27 Ω without a capacitor is too fast: 35 ns.
- The low level at the slow pad has 1 mV of margin. The model is on the safe side there, because a transistor has less resistance near 0 V than over the whole swing.
- 270 pF count as part of the 450 pF that a device with a fixed cable may have, so use a cable of at most 1.5 m.
- This is a calculation for our pad, not a compliance test. The safe way is a transceiver such as TUSB1106 or USB1T11A with SPEED = 0, which makes the edges itself. It needs a program change: the engine then drives VPO, VMO and /OE and reads VP and VM.
- With a 16 mA pad (156 Ω slow) the same parts miss the low level: 0.45 V instead of 0.3 V. With a 4 mA pad only a transceiver works.
- Basis: USB 2.0 chapter 7: 1.5 kΩ ±5 %, 2.7 V, 2.8 V, 0.3 V, 75 to 300 ns into 200 to 600 pF **[verify the 450 pF]**; TI TUSB1106 data sheet for the transceiver.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/usb_dev.dark.svg">
  <img alt="USB low-speed device: pull-up, series resistors and edge capacitors: simulated curves" src="../diagrams/06_schematics/spice/usb_dev.light.svg">
</picture>

*USB low-speed device: pull-up, series resistors and edge capacitors, simulated with ngspice.*

| Quantity | Calculated,<br>typical pad | Simulated,<br>typical pad | Simulated,<br>slow pad | Simulated,<br>fast pad | Limit | Margin |
|---|---|---|---|---|---|---|
| D−, device attached | 2.99 V | 2.99 V | 2.98 V | 2.99 V | 2.7 V to 3.6 V | 0.28 V |
| Data high into 15 kΩ | 3.28 V | 3.28 V | 3.27 V | 3.28 V | 2.8 V to 3.6 V | 0.32 V |
| Data low, 1.425 kΩ to 3.6 V | 0.236 V | 0.236 V | 0.299 V | 0.2 V | at most 0.3 V (VOL) | 1 mV |
| Edge, 200 pF on the line | 103 ns | 105 ns | 137 ns | 88.3 ns | 75 ns to 300 ns (75<br>to 300 ns) | 13.3 ns |
| Edge, 600 pF on the line | 190 ns | 195 ns | 253 ns | 163 ns | 75 ns to 300 ns (75<br>to 300 ns) | 47 ns |
| Edge with 27 Ω and no<br>capacitor, 200 pF | 35.2 ns | 35.7 ns | 49 ns | 28.5 ns | not met: 75 to<br>300 ns | none |
<!-- spice-usb_dev:end -->

<a id="wire-usb_host"></a>

### USB low speed, host

Parts: 2 pull-downs 15 kΩ, 5 V on VBUS, USB connector.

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

<a id="spice-usb_host"></a>

<!-- spice-usb_host:begin -->
Circuit: USB low-speed host: pull-downs. Can the host tell an empty socket from a low-speed device?

- Files: [usb_host.asc](../diagrams/06_schematics/spice/usb_host.asc) for LTspice, [usb_host.cir](../diagrams/06_schematics/spice/usb_host.cir) for ngspice.
- The host has 15 kΩ to ground on both lines. With an empty socket both read 0, which also means bus reset.
- 10 µA of pad leakage lift a line to 0.15 V, below the 0.8 V of a 0.
- A low-speed device pulls D− up with 1.5 kΩ: 3.3 V x 15 / 16.5 = 3.0 V, plus 14 mV of leakage. D+ stays low, so the host knows the speed.
- The device takes its supply from the 5 V of the socket. No pad touches 5 V.
- The edges need the same 47 Ω and 270 pF per line as the device. That is above the 150 pF that a host port may have **[verify]**, so a compliant host needs a transceiver.
- Basis: USB 2.0 chapter 7: 15 kΩ ±5 %, 0.8 V, 2.0 V, 2.5 µs.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/usb_host.dark.svg">
  <img alt="USB low-speed host: pull-downs: simulated curves" src="../diagrams/06_schematics/spice/usb_host.light.svg">
</picture>

*USB low-speed host: pull-downs, simulated with ngspice.*

| Quantity | Calculated | Simulated | Limit | Margin |
|---|---|---|---|---|
| Empty socket, 10 µA leakage | 0.15 V | 0.15 V | at most 0.8 V (VIL) | 0.65 V |
| D− with a device | 3.01 V | 3.01 V | at least 2 V (VIH) | 1.01 V |
| D+ with a device | 0.15 V | 0.15 V | at most 0.8 V (VIL) | 0.65 V |
| Time to 2 V | 142 ns | 143 ns | at most 2.5 µs (connect detection) | 2.36 µs |
<!-- spice-usb_host:end -->

<a id="wire-eth"></a>

### 10BASE-T Ethernet

Parts: Pmod with 1 kΩ pull-downs, a Schmitt buffer per leg, line driver, comparator with hysteresis, RJ45 with magnetics; designed, not built.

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

<a id="spice-eth_tx"></a>

<!-- spice-eth_tx:begin -->
Circuit: 10BASE-T transmit: level at the RJ45. Does the line driver reach 2.2 to 2.8 V on 100 Ω?

- Files: [eth_tx.asc](../diagrams/06_schematics/spice/eth_tx.asc) for LTspice, [eth_tx.cir](../diagrams/06_schematics/spice/eth_tx.cir) for ngspice.
- The two outputs of the driver and the 100 Ω of the cable form a divider: 3.3 V x 100 / (100 + 27) = 2.60 V, and 2.45 V after the loss of the transformer.
- 15 Ω per gate put the typical level in the middle of 2.2 to 2.8 V. The corners of the driver are wider, so trim the resistors on the bench between 10 and 22 Ω. That holds for the typical part only.
- The next circuit has the values that stay inside at every corner.
- The transformer has 1:1 turns and 350 µH. At 5 MHz that is 11 kΩ, which does not load the 100 Ω.
- 1 µF in each leg keep DC out of the transformer: with a stuck output it would draw 120 mA. The corner is 2.5 kHz.
- Calculation of every part: [section 8.3](#83-tx-driving-10base-t-from-33-v-cmos).
- Basis: IEEE 802.3 clause 14: 2.2 to 2.8 V into 100 Ω.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/eth_tx.dark.svg">
  <img alt="10BASE-T transmit: level at the RJ45: simulated curves" src="../diagrams/06_schematics/spice/eth_tx.light.svg">
</picture>

*10BASE-T transmit: level at the RJ45, simulated with ngspice.*

| Quantity | Calculated | Simulated | Limit | Margin |
|---|---|---|---|---|
| Typical parts | 2.45 V | 2.45 V | 2.2 V to 2.8 V | 0.25 V |
| Low corner | 1.89 V | 1.88 V | not met: 2.2 V | none |
| High corner | 2.86 V | 2.86 V | not met: 2.8 V | none |
<!-- spice-eth_tx:end -->

<a id="spice-eth_tx_corners"></a>

<!-- spice-eth_tx_corners:begin -->
Circuit: 10BASE-T transmit: six gates per leg and a 1 % supply. Does the level stay inside 2.2 to 2.8 V at every corner?

- Files: [eth_tx_corners.asc](../diagrams/06_schematics/spice/eth_tx_corners.asc) for LTspice, [eth_tx_corners.cir](../diagrams/06_schematics/spice/eth_tx_corners.cir) for ngspice.
- The spread comes from the driver (6 to 33 Ω per gate) and from the supply. Six gates per leg divide the driver by six, and a regulator of ±1 % takes the supply out.
- Source: 2 x (12 + 56) Ω / 6 = 23 Ω. The level is 3.3 V x 100 / 123 = 2.69 V, and 2.54 V after the loss of the transformer.
- At the corners it is 2.24 V and 2.77 V. The margins are 40 mV and 30 mV, so use 1 % resistors.
- Twelve gates are three SN74LVC125A. Each gate carries about 4.5 mA.
- The regulator needs more than 3.3 V at its input, and the Pmod header has only 3.3 V. Feed it from 5 V.
- Basis: IEEE 802.3 clause 14: 2.2 to 2.8 V into 100 Ω; TI SN74LVC125A data sheet: at 24 mA and 3.0 V a low of 0.55 V and a high of 2.2 V.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/eth_tx_corners.dark.svg">
  <img alt="10BASE-T transmit: six gates per leg and a 1 % supply: simulated curves" src="../diagrams/06_schematics/spice/eth_tx_corners.light.svg">
</picture>

*10BASE-T transmit: six gates per leg and a 1 % supply, simulated with ngspice.*

| Quantity | Calculated | Simulated | Limit | Margin |
|---|---|---|---|---|
| Typical parts | 2.54 V | 2.53 V | 2.2 V to 2.8 V | 0.27 V |
| Low corner | 2.24 V | 2.24 V | 2.2 V to 2.8 V | 40 mV |
| High corner | 2.77 V | 2.76 V | 2.2 V to 2.8 V | 40 mV |
<!-- spice-eth_tx_corners:end -->

<a id="spice-eth_pulldown"></a>

<!-- spice-eth_pulldown:begin -->
Circuit: 10BASE-T transmit: pull-down and Schmitt buffer at the driver inputs. How fast does a pulse end when Cleo releases the pins, and is the edge at U1 fast enough?

- Files: [eth_pulldown.asc](../diagrams/06_schematics/spice/eth_pulldown.asc) for LTspice, [eth_pulldown.cir](../diagrams/06_schematics/spice/eth_pulldown.cir) for ngspice.
- The program releases both pins at the end of a pulse, and the pull-down has to finish it.
- 1 kΩ and 30 pF fall slowly: 23 ns per volt. The inputs of U1 allow 8 ns per volt, a slower edge can make extra pulses.
- One SN74LVC1G17 per leg (U4, U5) sits between the pull-down and U1. Its input has hysteresis, and its output makes a clean edge.
- A link pulse lasts 100 ns. The buffer switches between 1.2 and 0.89 V, so the pulse ends at most 38 ns late.
- The pad gives 3.1 mA into 1 kΩ, and the level stays above 3.0 V. 470 Ω works too with this pad: 6.3 mA, and the pulse ends 17 ns late.
- More: [section 8.3.5](#835-pull-downs-on-txp-and-txn).
- Basis: IEEE 802.3 clause 14: link pulse of about 100 ns; TI data sheets: SN74LVC125A 8 ns/V, SN74LVC1G17 thresholds 0.89 to 1.92 V at 3 V.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/eth_pulldown.dark.svg">
  <img alt="10BASE-T transmit: pull-down and Schmitt buffer at the driver inputs: simulated curves" src="../diagrams/06_schematics/spice/eth_pulldown.light.svg">
</picture>

*10BASE-T transmit: pull-down and Schmitt buffer at the driver inputs, simulated with ngspice.*

| Quantity | Calculated,<br>typical pad | Simulated,<br>typical pad | Simulated,<br>slow pad | Limit | Margin |
|---|---|---|---|---|---|
| End of the pulse late by | 37.8 ns | 38.1 ns | 37.3 ns | at most 50 ns (our limit:<br>half a link pulse) | 11.9 ns |
| Edge at U1 behind the Schmitt<br>buffer, 2 V to 0.8 V | 0.344 ns | 0.34 ns | 0.34 ns | at most 9.6 ns (8 ns/V) | 9.26 ns |
| The same edge without the buffer | 27.5 ns | 27.5 ns | 27.5 ns | not met: 9.6 ns | none |
| High level at the buffer | 3.13 V | 3.13 V | 3.05 V | at least 1.92 V (highest<br>rising threshold) | 1.13 V |
<!-- spice-eth_pulldown:end -->

<a id="spice-eth_rx"></a>

<!-- spice-eth_rx:begin -->
Circuit: 10BASE-T receive: comparator window. At which levels does the output switch?

- Files: [eth_rx.asc](../diagrams/06_schematics/spice/eth_rx.asc) for LTspice, [eth_rx.cir](../diagrams/06_schematics/spice/eth_rx.cir) for ngspice.
- The receiver must ignore 0.3 V and accept 0.585 V. The threshold for a rising signal lies between them, at 0.40 V.
- 13 kΩ from the output back to the input give a window of 0.27 V, so noise at the threshold makes no extra edges.
- 5.11 kΩ to 3.3 V and 41.2 kΩ to ground shift the window up. Both thresholds are above 0 V, so a quiet cable always reads as 0.
- 2 x 49.9 Ω end the cable with 100 Ω.
- Equations and table: [section 8.4.4](#844-threshold-calculation).
- Basis: IEEE 802.3 clause 14: 585 mV; 300 mV from the Intel 82555 data sheet.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/06_schematics/spice/eth_rx.dark.svg">
  <img alt="10BASE-T receive: comparator window: simulated curves" src="../diagrams/06_schematics/spice/eth_rx.light.svg">
</picture>

*10BASE-T receive: comparator window, simulated with ngspice.*

| Quantity | Calculated | Simulated | Limit | Margin |
|---|---|---|---|---|
| RXD goes high at | 0.4 V | 0.392 V | 0.3 V to 0.585 V (0.3 V is noise, 0.585 V is a signal) | 92 mV |
| RXD goes low at | 0.13 V | 0.138 V | at least 50 mV (our limit: idle is 0 V ± 50 mV) | 88 mV |
<!-- spice-eth_rx:end -->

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

Three plots answer the questions asked most often; every circuit has its own plot in its section.

- [I2C: rise time with three pull-up values](#spice-i2c_rise).
- [WS2812: data level through the 5 V buffer](#spice-ws2812_level).
- [10BASE-T: transmit level at the cable](#spice-eth_tx).

## 11. Circuit files and component choices

Every circuit with external parts has an LTspice schematic (`.asc`) and an ngspice netlist (`.cir`) in [diagrams/06_schematics/spice](../diagrams/06_schematics/spice).

- Open the `.asc` in LTspice and press Run. For the netlist install ngspice (`sudo apt install ngspice`) and type `ngspice i2c_rise.cir`. Both contain the same circuit and the same measurements.
- "Calculated" in the tables of section 9 is the hand formula, "Simulated" is ngspice, and "Margin" is the distance from the simulated value to the nearest limit.
- The parts are generic models: ideal sources, resistors, capacitors, cables without loss, simple diodes and transistors. No model file of a manufacturer is used.
- A Cleo pad is modelled as 3.3 V behind 53 Ω, and 82 Ω at the slow corner: the 30 mA pad cell of the chip ([section 1.1](#11-the-pads-of-the-chip)). Each circuit with a pad runs at both, and the margin is the smaller one. USB low speed also runs with the fast corner, 37 Ω.
- The supply stays at 3.3 V at every corner. The dashed curves in the plots show the slow pad.
- A released pad may leak 10 µA. The Liberty files have no leakage of the pad pin, so this is our assumption **[verify]**.
- A pad reads a 1 from 2.31 V (0.7 x 3.3 V) and a 0 up to 0.99 V (0.3 x 3.3 V), as usual for CMOS inputs **[verify]**. The Liberty files give only 0 V and 3.3 V, and the notes of the library say the thresholds are "in spec" without a number.
- Values marked **[verify]** come from memory or from a secondary source. Check them in the named document before you build.
- Not met, by calculation: the corners of the 10BASE-T level with four gates (met with twelve gates and a 1 % supply).
- Shown only as a comparison, not for building: USB low speed with 27 Ω and no capacitor, a PS/2 line without the MOSFET, a WS2812 strip at the pad, and the driver of the Ethernet Pmod without the Schmitt buffers.
- Nothing here was built or measured.
- [spice_circuits.py](../diagrams/gen/spice_circuits.py) holds all circuits and formulas, and [spice.py](../diagrams/gen/spice.py) writes the files, runs them and compares every value with its tolerance. The [spice workflow](../.github/workflows/spice.yaml) repeats that on every change.

<!-- spice-table:begin -->
| Circuit | Protocols | Files | Key values | Why |
|---|---|---|---|---|
| [I2C pull-ups](#spice-i2c_rise) | I2C, SMBus | [.asc](../diagrams/06_schematics/spice/i2c_rise.asc)<br>[.cir](../diagrams/06_schematics/spice/i2c_rise.cir)<br>[plot](../diagrams/06_schematics/spice/i2c_rise.light.svg) | 4.7 kΩ, 2.2 kΩ, 1 kΩ | Rise time against sink<br>current |
| [SPI chip select pull-up](#spice-spi_cs) | SPI with four chip<br>selects (`NCS=4`) | [.asc](../diagrams/06_schematics/spice/spi_cs.asc)<br>[.cir](../diagrams/06_schematics/spice/spi_cs.cir)<br>[plot](../diagrams/06_schematics/spice/spi_cs.light.svg) | 4.7 kΩ to 3.3 V, 50 pF | Devices stay deselected<br>during a load |
| [Quad SPI flash](#spice-qspi) | Quad SPI flash | [.asc](../diagrams/06_schematics/spice/qspi.asc)<br>[.cir](../diagrams/06_schematics/spice/qspi.cir)<br>[plot](../diagrams/06_schematics/spice/qspi.light.svg) | 10 kΩ to 3.3 V, 30 pF | /WP and /HOLD stay high |
| [SD card](#spice-sd) | SD card (SPI mode) | [.asc](../diagrams/06_schematics/spice/sd.asc)<br>[.cir](../diagrams/06_schematics/spice/sd.cir)<br>[plot](../diagrams/06_schematics/spice/sd.light.svg) | 10 kΩ to 3.3 V, 40 pF | A free line reads as 1 |
| [Single-wire UART and UPDI](#spice-hd) | Single-wire UART, UPDI,<br>SDI-12 | [.asc](../diagrams/06_schematics/spice/hd.asc)<br>[.cir](../diagrams/06_schematics/spice/hd.cir)<br>[plot](../diagrams/06_schematics/spice/hd.light.svg) | 4.7 kΩ to 3.3 V, 200 pF | Rise time against half a<br>bit |
| [Smart card I/O](#spice-iso7816) | ISO 7816 smart card | [.asc](../diagrams/06_schematics/spice/iso7816.asc)<br>[.cir](../diagrams/06_schematics/spice/iso7816.cir)<br>[plot](../diagrams/06_schematics/spice/iso7816.light.svg) | 10 kΩ to 3 V, 30 pF | Edge time of 1 µs |
| [CAN bench bus](#spice-can_bench) | CAN bench bus, no<br>transceiver | [.asc](../diagrams/06_schematics/spice/can_bench.asc)<br>[.cir](../diagrams/06_schematics/spice/can_bench.cir)<br>[plot](../diagrams/06_schematics/spice/can_bench.light.svg) | 2.2 kΩ to 3.3 V, 100 pF | Recessive edge against<br>the bit time |
| [1-Wire and DHT22](#spice-onewire) | 1-Wire, DHT22 | [.asc](../diagrams/06_schematics/spice/onewire.asc)<br>[.cir](../diagrams/06_schematics/spice/onewire.cir)<br>[plot](../diagrams/06_schematics/spice/onewire.light.svg) | 4.7 kΩ to 3.3 V, 500 pF | High before the read<br>point |
| [SWIM and TM1637](#spice-od_one) | TM1637 display, SWIM | [.asc](../diagrams/06_schematics/spice/od_one.asc)<br>[.cir](../diagrams/06_schematics/spice/od_one.cir)<br>[plot](../diagrams/06_schematics/spice/od_one.light.svg) | 1 kΩ to 3.3 V, 50 pF | Rise time below 100 ns |
| [SWD](#spice-swd) | SWD | [.asc](../diagrams/06_schematics/spice/swd.asc)<br>[.cir](../diagrams/06_schematics/spice/swd.cir)<br>[plot](../diagrams/06_schematics/spice/swd.light.svg) | 10 kΩ to 3.3 V, 30 pF | No floating at a change<br>of direction |
| [MDIO](#spice-mdio) | MDIO | [.asc](../diagrams/06_schematics/spice/mdio.asc)<br>[.cir](../diagrams/06_schematics/spice/mdio.cir)<br>[plot](../diagrams/06_schematics/spice/mdio.light.svg) | 1.5 kΩ to 3.3 V, 100 pF | Value of the standard |
| [LPC and Maple](#spice-lpc) | LPC bus, SEGA Maple | [.asc](../diagrams/06_schematics/spice/lpc.asc)<br>[.cir](../diagrams/06_schematics/spice/lpc.cir)<br>[plot](../diagrams/06_schematics/spice/lpc.light.svg) | 15 kΩ to 3.3 V, 50 pF | Holds the level after the<br>driver lets go |
| [HDMI-CEC](#spice-cec) | HDMI-CEC | [.asc](../diagrams/06_schematics/spice/cec.asc)<br>[.cir](../diagrams/06_schematics/spice/cec.cir)<br>[plot](../diagrams/06_schematics/spice/cec.light.svg) | 27 kΩ, 100 Ω, 1.5 nF | Value of the bus |
| [PS/2](#spice-ps2) | PS/2 | [.asc](../diagrams/06_schematics/spice/ps2.asc)<br>[.cir](../diagrams/06_schematics/spice/ps2.cir)<br>[plot](../diagrams/06_schematics/spice/ps2.light.svg) | BSS138, 10 kΩ twice per<br>line | Keeps 5 V away from the<br>pad |
| [MII](#spice-mii) | MII transmit, 10 Mbit/s | [.asc](../diagrams/06_schematics/spice/mii.asc)<br>[.cir](../diagrams/06_schematics/spice/mii.cir)<br>[plot](../diagrams/06_schematics/spice/mii.light.svg) | 10 kΩ to GND | No frame during a load |
| [RS-485](#spice-rs485) | RS-485, Modbus RTU,<br>DMX512, PROFIBUS | [.asc](../diagrams/06_schematics/spice/rs485.asc)<br>[.cir](../diagrams/06_schematics/spice/rs485.cir)<br>[plot](../diagrams/06_schematics/spice/rs485.light.svg) | 120 Ω twice, 390 Ω twice | Reflections and idle<br>level |
| [RS-422](#spice-rs422) | SSI and BiSS-C encoders,<br>IRIG-B | [.asc](../diagrams/06_schematics/spice/rs422.asc)<br>[.cir](../diagrams/06_schematics/spice/rs422.cir)<br>[plot](../diagrams/06_schematics/spice/rs422.light.svg) | 100 Ω at each receiver | Reflections, delay of the<br>cable |
| [CAN with a transceiver](#spice-can) | CAN with a transceiver<br>(`XCVR=1`) | [.asc](../diagrams/06_schematics/spice/can.asc)<br>[.cir](../diagrams/06_schematics/spice/can.cir)<br>[plot](../diagrams/06_schematics/spice/can.light.svg) | 120 Ω twice, 10 kΩ | Matches the cable, makes<br>the recessive level |
| [LVDS pair of a SpaceWire link, 10 m of cable](#spice-spw) | SpaceWire | [.asc](../diagrams/06_schematics/spice/spw.asc)<br>[.cir](../diagrams/06_schematics/spice/spw.cir)<br>[plot](../diagrams/06_schematics/spice/spw.light.svg) | 100 Ω per pair | Level and reflections |
| [RS-232](#spice-rs232) | RS-232 | [.asc](../diagrams/06_schematics/spice/rs232.asc)<br>[.cir](../diagrams/06_schematics/spice/rs232.cir)<br>[plot](../diagrams/06_schematics/spice/rs232.light.svg) | 100 nF pump capacitors | Finished transceiver |
| [LIN](#spice-lin) | LIN | [.asc](../diagrams/06_schematics/spice/lin.asc)<br>[.cir](../diagrams/06_schematics/spice/lin.cir)<br>[plot](../diagrams/06_schematics/spice/lin.light.svg) | 1 kΩ with a diode | Edge of the 12 V bus |
| [SAE J1850 VPW](#spice-j1850) | SAE J1850 (VPW, PWM) | [.asc](../diagrams/06_schematics/spice/j1850.asc)<br>[.cir](../diagrams/06_schematics/spice/j1850.cir)<br>[plot](../diagrams/06_schematics/spice/j1850.light.svg) | 15 kΩ and 10 kΩ, 500 Ω<br>bus load | Divider sets the<br>threshold |
| [MIDI](#spice-midi) | MIDI | [.asc](../diagrams/06_schematics/spice/midi.asc)<br>[.cir](../diagrams/06_schematics/spice/midi.cir)<br>[plot](../diagrams/06_schematics/spice/midi.light.svg) | 33 Ω, 10 Ω, 220 Ω, 1 kΩ | Loop current at 3.3 V |
| [IrDA transceiver](#spice-irda) | IrDA SIR | [.asc](../diagrams/06_schematics/spice/irda.asc)<br>[.cir](../diagrams/06_schematics/spice/irda.cir)<br>[plot](../diagrams/06_schematics/spice/irda.light.svg) | 4.7 Ω, 4.7 µF | Pulses of 300 mA |
| [Infrared](#spice-ir) | Infrared remote control | [.asc](../diagrams/06_schematics/spice/ir.asc)<br>[.cir](../diagrams/06_schematics/spice/ir.cir)<br>[plot](../diagrams/06_schematics/spice/ir.light.svg) | 680 Ω, 18 Ω | LED current and pad<br>current |
| [DALI](#spice-dali) | DALI | [.asc](../diagrams/06_schematics/spice/dali.asc)<br>[.cir](../diagrams/06_schematics/spice/dali.cir)<br>[plot](../diagrams/06_schematics/spice/dali.light.svg) | 3.9 kΩ, 5.6 V, 22 kΩ | Threshold of the receiver |
| [PSI5](#spice-psi5) | PSI5 | [.asc](../diagrams/06_schematics/spice/psi5.asc)<br>[.cir](../diagrams/06_schematics/spice/psi5.cir)<br>[plot](../diagrams/06_schematics/spice/psi5.light.svg) | 100 Ω, 10 Ω | Current step of 26 mA |
| [EM4100](#spice-rfid) | EM4100 RFID, Qi<br>backchannel | [.asc](../diagrams/06_schematics/spice/rfid.asc)<br>[.cir](../diagrams/06_schematics/spice/rfid.cir)<br>[plot](../diagrams/06_schematics/spice/rfid.light.svg) | 10 kΩ and 4.7 nF | Time constant between<br>carrier and bit |
| [WS2812](#spice-ws2812_level) | WS2812, SK6812 strip at<br>5 V | [.asc](../diagrams/06_schematics/spice/ws2812_level.asc)<br>[.cir](../diagrams/06_schematics/spice/ws2812_level.cir)<br>[plot](../diagrams/06_schematics/spice/ws2812_level.light.svg) | 330 Ω, 470 µF | Level at 5 V |
| [5 V output with a 74AHCT buffer](#spice-buf5) | APA102, servo, PPM,<br>DShot, SENT output at<br>5 V | [.asc](../diagrams/06_schematics/spice/buf5.asc)<br>[.cir](../diagrams/06_schematics/spice/buf5.cir)<br>[plot](../diagrams/06_schematics/spice/buf5.light.svg) | 74AHCT, 100 pF load | Level at 5 V |
| [Divider from 5 V to a pad](#spice-div5) | HC-SR04, HX711, SENT,<br>Wiegand input from 5 V<br>parts | [.asc](../diagrams/06_schematics/spice/div5.asc)<br>[.cir](../diagrams/06_schematics/spice/div5.cir)<br>[plot](../diagrams/06_schematics/spice/div5.light.svg) | 2.2 kΩ and 3.9 kΩ | Safe level for a pad |
| [Wiegand output](#spice-wiegand) | Wiegand output to a 5 V<br>panel | [.asc](../diagrams/06_schematics/spice/wiegand.asc)<br>[.cir](../diagrams/06_schematics/spice/wiegand.cir)<br>[plot](../diagrams/06_schematics/spice/wiegand.light.svg) | 4.7 kΩ, 47 kΩ | Pulse on a long cable |
| [I2S](#spice-i2s) | I2S | [.asc](../diagrams/06_schematics/spice/i2s.asc)<br>[.cir](../diagrams/06_schematics/spice/i2s.cir)<br>[plot](../diagrams/06_schematics/spice/i2s.light.svg) | none | No part needed |
| [S/PDIF on coax](#spice-spdif) | S/PDIF, SMPTE LTC,<br>Differential Manchester | [.asc](../diagrams/06_schematics/spice/spdif.asc)<br>[.cir](../diagrams/06_schematics/spice/spdif.cir)<br>[plot](../diagrams/06_schematics/spice/spdif.light.svg) | 240 Ω, 110 Ω, 100 nF,<br>75 Ω | 0.5 V into 75 Ω |
| [USB low-speed device](#spice-usb_dev) | USB low speed, device | [.asc](../diagrams/06_schematics/spice/usb_dev.asc)<br>[.cir](../diagrams/06_schematics/spice/usb_dev.cir)<br>[plot](../diagrams/06_schematics/spice/usb_dev.light.svg) | 47 Ω and 270 pF per<br>line, 1.5 kΩ | Edges and detection |
| [USB low-speed host](#spice-usb_host) | USB low speed, host | [.asc](../diagrams/06_schematics/spice/usb_host.asc)<br>[.cir](../diagrams/06_schematics/spice/usb_host.cir)<br>[plot](../diagrams/06_schematics/spice/usb_host.light.svg) | 15 kΩ twice | Detection of a device |
| [10BASE-T transmit](#spice-eth_tx) | 10BASE-T Ethernet | [.asc](../diagrams/06_schematics/spice/eth_tx.asc)<br>[.cir](../diagrams/06_schematics/spice/eth_tx.cir)<br>[plot](../diagrams/06_schematics/spice/eth_tx.light.svg) | 15 Ω four times, 1 µF<br>twice | 2.5 V into 100 Ω |
| [10BASE-T transmit](#spice-eth_tx_corners) | 10BASE-T Ethernet | [.asc](../diagrams/06_schematics/spice/eth_tx_corners.asc)<br>[.cir](../diagrams/06_schematics/spice/eth_tx_corners.cir)<br>[plot](../diagrams/06_schematics/spice/eth_tx_corners.light.svg) | 56 Ω 1 % twelve times,<br>3.3 V ±1 % | Inside the limits at<br>every corner |
| [10BASE-T transmit](#spice-eth_pulldown) | 10BASE-T Ethernet | [.asc](../diagrams/06_schematics/spice/eth_pulldown.asc)<br>[.cir](../diagrams/06_schematics/spice/eth_pulldown.cir)<br>[plot](../diagrams/06_schematics/spice/eth_pulldown.light.svg) | 1 kΩ twice, SN74LVC1G17<br>twice | End of a link pulse |
| [10BASE-T receive](#spice-eth_rx) | 10BASE-T Ethernet | [.asc](../diagrams/06_schematics/spice/eth_rx.asc)<br>[.cir](../diagrams/06_schematics/spice/eth_rx.cir)<br>[plot](../diagrams/06_schematics/spice/eth_rx.light.svg) | 1 kΩ, 13 kΩ, 5.11 kΩ,<br>41.2 kΩ | Noise out, weak signals<br>in |
<!-- spice-table:end -->
