# Interfacing external devices

What can be wired to the chip and what it needs. Pin maps and parts come from [docs/spec/PINS.md](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/PINS.md) (sections 3–5) and the program headers in [docs/spec/programs/](https://github.com/NotCleo/JS-PE/tree/main/docs/spec/programs). No external device has been connected yet: every "supported" row is verified in simulation only (ISS, RTL, gate level; see [VERIFICATION.md](https://github.com/NotCleo/JS-PE/blob/main/docs/VERIFICATION.md)). "Feasible" rows are my reading of the timing limits, with no program or test behind them.

## 1. Electrical rules

| Rule | Source |
|---|---|
| All I/O is 3.3 V; pads are not assumed 5 V tolerant; no on-chip pull-ups | PINS 1, 5 |
| `uo_out` pads are always driven (push-pull); they cannot be released or open-drain | PINS 1 |
| Open-drain and tri-state signals must be on `uio[7:0]`; an `od` pad drives low or releases, never high | PINS 1, ARCH 2.1 |
| After reset every `uio` is high-Z and every `uo_out` is 0 (H_TX 1). An idle-high output (UART TX, CS) is low until its pad is enabled; the loader sets the level first, then enables the pad | PINS 1, HOSTIF 6 |
| Fixed pads: `ui_in[3]`, `uo_out[4]`, `uo_out[5]` (host link). Every other pad is assigned at load time | PINS 2 |
| Pads free in every default map: `ui_in[0,1,5,6]`, `uo_out[6,7]`, `uio[4,7]` | PINS 4 |

## 2. Device table

| Device class | Protocol / modes | Pins (default map) | Extra parts | Status |
|---|---|---|---|---|
| UART device at 3.3 V (USB-UART bridge, GPS, BLE module) | UART 5–9 data bits, parity, 1/1.5/2 stop, inverted, MSB first (RTS/CTS: uart_tx.s `CTS=1`, uart_rx.s `RTS=1`) | TXD `uo_out[0]`, RXD `ui_in[7]`, RTS `uo_out[1]`, CTS `ui_in[2]` | none | supported (simulation) |
| RS-232 device | UART | as above | RS-232 level transceiver | feasible (untested) |
| RS-485 / DMX512 bus | UART + driver-enable pin | uart_frm.s (TXD, DE `uo_out[1]`), uart_gap.s / uart_brk.s receive; PINS 3.1a | RS-485 transceiver | program verified in simulation; transceiver untested |
| LIN bus | controller or responder | uart_frm.s / lin_resp.s: TXD `uo_out[0]`, RXD `ui_in[7]`; PINS 3.1a | LIN transceiver, 12 V bus supply | program verified in simulation; external part untested |
| MIDI IN / OUT | UART 31 250 baud 8N1 | `uo_out[0]`, `ui_in[7]` | current-loop driver (OUT), opto-isolator (IN) | program verified in simulation; external part untested |
| IrDA SIR | 3/16 pulses | irda_tx.s / irda_rx.s: `uo_out[0]`, `ui_in[7]` | SIR transceiver | program verified in simulation; external part untested |
| SDI-12 sensor, single-wire UART | half duplex | uart_hd.s: `uio[4]` | pull-up (open drain); SDI-12: 5 V translator following the pad direction | program verified in simulation; external part untested |
| ISO 7816 smart card | T=0, either side (card side: ISS only) | iso7816.s: I/O `uio[4]`; CLK, RST on the RP2350 | card socket, pull-up, card supply | program verified in simulation; external part untested |
| SPI peripheral (flash, ADC, display) | SPI controller, modes 0–3, 1–16-bit words, MSB/LSB first | SCK `uio[3]`, CS `uio[0]`, MOSI `uio[1]`, MISO `uio[2]` | none | supported (simulation) |
| SPI controller (an MCU reading the chip) | SPI target, register-table device, modes 0–3 | same pads | none | supported (simulation) |
| I2C / SMBus target device (EEPROM, sensor) | I2C controller, START / repeated START / STOP, ACK/NACK, clock stretching with timeout; 10-bit, general call, START byte; bus clear (`RECOV=1`); SMBus PEC (i2c_pec.s); several controllers (i2c_mc.s + i2c_busw.s) | SCL `uio[6]`, SDA `uio[5]`, both `od` | 2 x 4.7 kΩ to 3.3 V for 400 kHz (2.2 kΩ for long wires or 1 MHz); RP2350 internal pull-ups at 100 kHz, functional only | supported (simulation); i2c_ctrl.s alone assumes a single controller (D041) |
| I2C controller (an MCU addressing the chip) | I2C target, 7- or 10-bit address, general call, SMBus PEC, clock stretching; EEPROM (24C01 / 24C02 class, i2c_eeprom.s) and register-map sensor (i2c_regs.s) personalities | same pads | as above | supported (simulation) |
| WS2812 / SK6812 LED strip | single-wire NRZ, 3 timer ticks per bit | DOUT `uo_out[2]` | 5 V strip: 74AHCT1G125 level shifter, 330 Ω series resistor, 5 V supply with ≥ 470 µF | supported (simulation) |
| Manchester link (IEEE 802.3 convention or inverted) | TX and RX, clock recovery by windowed timer sync | TX `uo_out[3]`, RX `ui_in[4]` | none (jumper for loop-back) | supported (simulation) |
| CAN 2.0A bench bus (open-drain wired-AND, no transceiver) | 11-bit ID, data and remote frames, 125–500 kbit/s | bus `uio[4]` `od` | one pull-up: 1 kΩ in can_design.md, 2.2 kΩ in PINS 5 | supported (simulation); uses all 128 words |
| CAN 2.0A/B bench bus, node or listen-only (can2b.s) | 11 / 29 bit, up to 1 Mbit/s in simulation without a transceiver; loop delay ≤ 3 clk at 1 Mbit/s, 18 at 500 kbit/s; listen-only and FD monitor never drive | bus `uio[4]` `od` (listen-only: input only) | as above | supported (simulation only) |
| CAN bus with a transceiver | CAN 2.0A/B | TXD and RXD on two pads | 3.3 V CAN transceiver; can2b.s `XCVR=1`: TXD `uio[4]` (10 k pull-up to 3.3 V), RXD `ui_in[6]`; an 18-clk (360 ns) loop passes at 500 kbit/s in simulation, can.s only 3 clk | simulated; not on hardware |
| 1-Wire device (DS18B20 class), or a 1-Wire master | master onewire.s (standard / overdrive); scripted device onewire_dev.s | DQ `uio[4]` / `uio[7]` od | 4.7 kΩ pull-up | program verified in simulation; external part untested |
| DHT22 sensor, or a DHT22 host | dht.s / dht_dev.s | `uio[4]` / `uio[7]` od | 4.7 kΩ pull-up | program verified in simulation; external part untested |
| BLDC ESC | DShot150 / 300 / 600 | `uo_out[6]` | ESC signal input at 3.3 V (5 V: 74AHCT buffer), common ground | program verified in simulation; untested |
| SK6812 / APA102 LED strips | ws2812.s `QUAD=1` / apa102.s | `uo_out[2]` / `uo_out[7:6]` | 74AHCT buffer, 5 V supply | program verified in simulation; untested |
| IR LED and IR receiver module (remote controls) | ir_tx.s; ir_rx.s, nec.s | `uo_out[6]`, `ui_in[6]` | Pmod: IR LED + transistor driver + resistor; 3.3 V demodulating receiver | program verified in simulation; external parts untested |
| Servo, RC receiver (PPM), PWM source, tachometer, quadrature encoder | pwm.s, ppm.s, quad.s, quad_gen.s; meter.s, freq.s | PINS 3.9 | servo supply; divider for 5 V signals | program verified in simulation; untested |
| HC-SR04, or the module's host | hcsr04.s / hcsr04_dev.s | PINS 3.9 | divider on a 5 V ECHO | program verified in simulation; untested |
| DALI bus (control gear or controller) | dali.s / dali_gear.s | PINS 3.9 | Pmod: opto-isolated DALI interface and bus supply | program verified in simulation; interface untested |
| HDMI-CEC line | cec_init.s / cec_fol.s | `uio[4]` / `uio[7]` od | 27 kΩ pull-up, connector breakout | program verified in simulation; untested |
| SENT sensor or receiver | sent_rx.s / sent_tx.s | `ui_in[6]` / `uo_out[6]` | 5 V level adaptation | program verified in simulation; untested |
| Wiegand reader or panel | wiegand_rx.s / wiegand_tx.s | `ui_in[6:5]` / `uo_out[7:6]` | divider (inputs), open-collector buffer (outputs) | program verified in simulation; untested |
| I2S DAC / ADC | i2s.s (controller) | `uo_out[6]`, `uo_out[7]`, `uo_out[3]`, `ui_in[6]` | 3.3 V module; a host DMA / PIO feeder for sustained audio | program verified in simulation; untested |
| 5 V logic device | any | any | level shifter | needs external parts |
| Ethernet 10BASE-T Pmod (RJ45 + magnetics, TX resistors, RX comparator) | 10 Mbit/s Manchester, ARP over a TAP device in simulation (section 4) | TXP `uio[0]`, TXN `uio[1]`, RXD `uio[2]` | the Pmod of section 4 | simulation only; the Pmod is not built |
| Ethernet PHY (RMII) | 2 bits every clock at 50 MHz | — | — | not supported: beyond the 3–4 clk reaction floor |
| USB 2.0 low-speed host port (PC, hub) | USB LS device, 1.5 Mbit/s: control endpoint + interrupt IN (HID keyboard demo); NRZI, stuffing, CRC5 via token keys, CRC16, ACK/NAK/STALL | D+ `uio[4]`, D− `uio[5]` (pad inv), pull-up switch `uio[6]` | 2 x 27 Ω series, 1.5 kΩ D− pull-up from `uio[6]`, micro-USB breakout (section 3, USB LS) | added after 18 Nov; ISS + RTL lockstep; not on hardware |

The RP2350 on the demo board can stand in for every supported partner (PIO UART/SPI, `SoftI2C`, GPIO capture), which is how the host examples are written (D008).

## 3. Diagrams per protocol family

### UART

```mermaid
flowchart LR
  subgraph JSPE[Cleo]
    E0[E0 uart_tx.s] --> TXD[uo_out 0]
    RXD[ui_in 7] --> E1[E1 uart_rx.s]
    E1 --> RTS[uo_out 1]
    CTS[ui_in 2] --> E0
  end
  TXD --> DEV[UART device RX]
  DEVTX[UART device TX] --> RXD
  RTS -.optional.-> DEVCTS[device CTS]
  DEVRTS[device RTS] -.optional.-> CTS
```

### SPI

```mermaid
flowchart LR
  subgraph JSPE[Cleo, spi_ctrl.s or spi_tgt.s on E0]
    SCK[uio 3 SCK]
    CS[uio 0 CS]
    MOSI[uio 1 MOSI]
    MISO[uio 2 MISO]
  end
  SCK --- P[SPI partner]
  CS --- P
  MOSI --- P
  MISO --- P
```

As controller the chip drives SCK, CS, MOSI; as target it drives MISO only while CS is low (released otherwise).

SPI options (pins in each program header and in [PINS.md](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/PINS.md) 3.2); SCK stays on `uio[3]`, CS on `uio[0]`:

| Use | Programs | Data wiring | External parts |
|---|---|---|---|
| 3-wire | spi_hd.s, spi_3wt.s | SDIO on `uio[1]` | a series resistor (about 330 Ω) is advisable against a misbehaving partner |
| National Microwire device | spi_3wt.s `NSM=1` | DI `uio[1]`, DO `uio[2]` | pull-up on DO and CS |
| Dual | spi_hd.s `DUAL=1` + spi_dsmp.s; spi_flash.s `DUAL=1`; dual input received by spi_mon.s | IO0 `uio[1]`, IO1 `uio[2]` | — |
| Several chip selects | spi_ctrl.s `NCS=2` | CS0 `uio[0]`, CS1 `uio[4]` | — |
| Four chip selects | spi_ctrl.s `NCS=4` | CS0..CS3 `uio[0]`, `uio[4]`, `uio[5]`, `uio[6]`, open drain | 4.7 kΩ pull-up on each CS |
| Daisy chain | spi_chain.s | DIN `uio[1]`, DOUT `uio[2]`; DOUT to the next device's DIN | — |
| Microwire | spi_mw.s, spi_mwt.s | DI of the device `uio[1]`, DO `uio[2]` | pull-up on DO (ready / released level); a pull-down on an active-high CS |
| TI SSI | spi_ssi.s, spi_ssit.s | FS on `uio[0]`; controller: TXD `uio[1]`, RXD `uio[2]`; slave: RXD `uio[1]`, TXD `uio[2]` | — |
| Serial flash | spi_flash.s | MOSI / IO0 `uio[1]`, MISO / IO1 `uio[2]` | pull-up on CS |

All 3.3 V; parts of 5 V families (older 93C46) need level shifting. None of this is tested on hardware.

### I2C

```mermaid
flowchart LR
  V[3.3 V] --- R1[4.7 kΩ] --- SCL
  V --- R2[4.7 kΩ] --- SDA
  subgraph JSPE[Cleo, one I2C program on E0]
    SCL[uio 6 SCL od]
    SDA[uio 5 SDA od]
  end
  SCL --- D[I2C device]
  SDA --- D
```

### WS2812

```mermaid
flowchart LR
  E0[E0 ws2812.s] --> P[uo_out 2] --> B[74AHCT1G125 3.3 V to 5 V] --> R[330 Ω] --> LED[LED strip DIN]
  PSU[5 V supply + 470 µF] --- LED
```

### Manchester

```mermaid
flowchart LR
  E0[E0 manchester TX] --> TX[uo_out 3] --> LINE((line or jumper)) --> RX[ui_in 4] --> E1[E1 manchester RX]
```

### CAN (bench)

```mermaid
flowchart LR
  V[3.3 V] --- R[pull-up] --- BUS((wired-AND bus))
  subgraph JSPE[Cleo, can.s]
    ETX[E_TX owns pad] --> PAD[uio 4 od]
    PAD --> ERX[E_RX reads pad]
  end
  PAD --- BUS
  BUS --- NODE[RP2350 PIO node, open-drain]
```

### USB LS (Pmod)
Program [usb_ls.s](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/programs/usb_ls.s), design note [usb_ls_design.md](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/programs/usb_ls_design.md), host [usb_hid.py](https://github.com/NotCleo/JS-PE/blob/main/host/examples/usb_hid.py) (not run on hardware).

| Pmod net | Chip pad | Part | To the connector |
|---|---|---|---|
| D+ | `uio[4]` (E0.p0 drive, E1.p0 receive) | 27 Ω series | micro-USB breakout D+ |
| D− | `uio[5]` (E0.p1, pad inv; E1.p1) | 27 Ω series | micro-USB breakout D− |
| attach | `uio[6]` (E0.p2: 1 = attached, z = detached) | 1.5 kΩ from `uio[6]` to D− (device side of the 27 Ω) | — |
| GND | GND | — | breakout GND |
| VBUS, ID | — | unconnected (the board is powered by its own USB; never join the two VBUS rails) | — |

- Levels: the pads drive 0 / 3.3 V; LS needs VOH ≥ 2.8 V into the host's 15 kΩ pull-downs and VOL ≤ 0.3 V: met by CMOS pads at LS currents. Edges: the pads are fast; the 27 Ω resistors and the cable slow them (LS asks 75–300 ns). Untested on hardware.
- The demo board also wires the RP2350 to `uio[4]`, `uio[5]`, `uio[6]` (GPIO29–31): keep them inputs without pulls during USB operation; their pin capacitance adds to D+/D− (fine at LS). The RP2350 detects bus reset from GPIO29/30 (SE0 ≥ 2.5 µs), not over the link.
- Builds: 128 words ignores crossover SE0 up to 167 ns and reads D+ back for the J/K state; 512 words covers the 210 ns USB limit, keeps J/K in a register and checks PIDs (usb_ls_design.md 12).
- Fallback if the raw pads misbehave (edges, crossover, EMI): a USB 1.1 full/low-speed transceiver of the USB1T11A class on the Pmod; its single-ended receive outputs then feed `uio[4]`/`uio[5]` (program pin binds unchanged except the drive path, which needs the transceiver's VP/VM/OE inputs on spare pads: a program change).

## 4. Ethernet 10BASE-T (Pmod, simulation only)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://github.com/NotCleo/JS-PE/blob/main/diagrams/03_protocols/ethernet_10baset.dark.svg?raw=true">
  <img alt="10BASE-T on Cleo: host, memory, feeder and one engine for transmit, dedicated receive blocks, and the analog Pmod, with 26 numbered steps" src="https://github.com/NotCleo/JS-PE/blob/main/diagrams/03_protocols/ethernet_10baset.light.svg?raw=true">
</picture>

*10BASE-T on Cleo: transmit is a program, receive has dedicated RTL, and only analog parts are on the Pmod. Simulation only; the Pmod has not been built.*

The chip does the Manchester coding, framing (preamble, SFD) and CRC-32; the Pmod carries only the analog part: an RJ45 with integrated magnetics, a buffer and resistor network that drives the pair from TXP `uio[0]` and TXN `uio[1]` (with pull-downs: the program releases both pins when idle), and a line receiver (comparator with hysteresis, 3.3 V output idling low) into RXD `uio[2]`. Transmit is `eth_tx.s` on one engine (frames from program memory by the feeder, link pulses between them); receive is the hardware block `jspe_eth_smp`, `jspe_eth_rx`, `jspe_eth_crc` (a slot ring in program memory, host registers 0x20–0x24); both need clk = 40 MHz. Parts, circuit and calculations: [ETHERNET_PMOD](https://github.com/NotCleo/JS-PE/blob/main/docs/ETHERNET_PMOD.md). Design: [eth_rx.md](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/eth_rx.md) (receive, section 1 for the parts), [eth_rtl_design.md](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/eth_rtl_design.md). Evidence: RTL equal to the simulator every clock, and Linux ARP over a TAP device on the RTL simulation ([INTEROP](https://github.com/NotCleo/JS-PE/blob/main/docs/INTEROP.md#arp-over-a-tap-device-10base-t-rx-and-tx)). No collision handling, no autonegotiation arbitration, no run on a real cable.

Not supported: RMII (a PHY chip with a MAC on the chip side). It needs a new 2-bit value every clock at 50 MHz, beyond the reaction floor of pad edge → pad change in 3–4 clk + pad (ARCH 4.1); 10BASE-T works because the receive decoder is hardware and the transmitter is a tight loop of 2 clk per half-bit at 40 MHz (a program on its own, not the general Manchester program, whose limits are BIT ≥ 22 for TX and BIT ≥ 18 for RX, [manchester.s](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/programs/manchester.s) header).

## 5. External parts per protocol

A protocol that is not in the table needs no part: UART, SPI with one chip select, Manchester, JTAG and quadrature connect directly at 3.3 V. All I/O is 3.3 V, with no on-chip pull-ups, and only `uio` pads can be open drain. None of these circuits has been built. The table comes from [diagrams/gen/parts.py](../diagrams/gen/parts.py), which also draws the schematics and the wiring guides. The programs are verified in simulation; none of these circuits has been built.

| Protocol | External parts needed |
|---|---|
| I2C, SMBus | 2 pull-ups to 3.3 V: 4.7 kΩ (400 kHz), 2.2 kΩ for long wires or 1 MHz |
| SPI with four chip selects (`NCS=4`) | 4.7 kΩ pull-up on each CS line |
| Quad SPI flash | Pull-ups on IO2 and IO3 |
| SD card (SPI mode) | 3.3 V card socket, pull-up on MISO |
| RS-485, Modbus RTU, DMX512, PROFIBUS | 3.3 V RS-485 transceiver, DE and /RE both on `uo_out[1]` |
| RS-232 | RS-232 level transceiver |
| LIN | LIN transceiver with 3.3 V logic, 12 V bus supply |
| MIDI | Current-loop driver (OUT), opto-isolator (IN) |
| IrDA SIR | SIR transceiver (LED driver and receiver) |
| Single-wire UART, UPDI, SDI-12 | Pull-up on the wire; SDI-12: 5 V translator that follows the pad direction |
| ISO 7816 smart card | Card socket, pull-up on I/O, 3 V card supply |
| CAN with a transceiver (`XCVR=1`) | 3.3 V CAN transceiver (not a 5 V-only part), 10 kΩ pull-up on TXD, 120 Ω termination at each end of the bus |
| CAN bench bus, no transceiver | 1 pull-up, 2.2 kΩ to 3.3 V |
| SAE J1850 (VPW, PWM) | J1850 bus transceiver |
| WS2812, SK6812 strip at 5 V | 74AHCT1G125 buffer (OE to GND), 330 Ω series resistor, 5 V supply with ≥ 470 µF |
| APA102, servo, PPM, DShot, SENT output at 5 V | 74AHCT buffer, 5 V supply |
| 1-Wire, DHT22 | 4.7 kΩ pull-up to 3.3 V |
| HDMI-CEC | 27 kΩ pull-up to 3.3 V, series protection, HDMI connector |
| PS/2 | A pull-up on CLK and on DATA |
| TM1637 display, SWIM | Pull-up to 3.3 V on the data wire (DIO, SWIM) |
| SWD | Pull-up on SWDIO |
| MDIO | 1.5 kΩ pull-up on MDIO |
| MII transmit, 10 Mbit/s | MII PHY chip, pull-down on TX_EN |
| LPC bus, SEGA Maple | Pull-ups on LAD[3:0]; Maple: on both lines |
| Infrared remote control | Transmit: IR LED with a transistor driver; receive: 3.3 V demodulating receiver module (36 to 40 kHz) |
| HC-SR04, HX711, SENT, Wiegand input from 5 V parts | Divider or level shifter on every 5 V input |
| Wiegand output to a 5 V panel | Open-collector buffer on D0 and D1 |
| DALI | Opto-isolated DALI interface, bus power supply (16 V: never on a pad) |
| PSI5 | Sensor side: current-loop transmitter and sync-pulse comparator; ECU side: current comparator |
| I2S | 3.3 V I2S DAC or ADC module |
| S/PDIF, SMPTE LTC, Differential Manchester | Line driver and line receiver (coax, optical or transformer; LTC: level shifter and comparator) |
| SSI and BiSS-C encoders, IRIG-B | RS-422 driver and receiver |
| SpaceWire | LVDS drivers and receivers |
| EM4100 RFID, Qi backchannel | Sender: load-modulation switch and coil; receiver: coil, envelope detector and comparator |
| USB low speed, device | 2 series resistors 27 Ω, 1.5 kΩ from `uio[6]` to D−, micro-USB connector |
| USB low speed, host | 2 pull-downs 15 kΩ, 5 V on VBUS, USB connector |
| 10BASE-T Ethernet | Pmod with line driver, 1 kΩ pull-downs, comparator with hysteresis, RJ45 with magnetics; designed, not built |

Schematics and wiring pictures for each: [diagram gallery](https://notcleo.github.io/cleo-gallery/#parts).

The wiring guides show the Tiny Tapeout demo board with an RP2350 ([PCB page](https://tinytapeout.com/specs/pcb-etr/), [quick start](https://tinytapeout.com/guides/get-started-demoboard-etr/)). That the `ttihp27a` chips ship on this board is an assumption: Tiny Tapeout has not published a board for this shuttle yet. Its three Pmod headers are INPUT (`ui_in`), BIDIR (`uio`) and OUTPUT (`uo_out`): pins 1 to 4 are bits 0 to 3, pins 7 to 10 bits 4 to 7, pins 5 and 11 GND, pins 6 and 12 3.3 V ([board layout](https://github.com/TinyTapeout/tt-demo-pcb/blob/babd08059a396bb3377964a8e3c0ede340119516/tinytapeout-demo.kicad_pcb)). Keep all DIP switches off: a switch and a wire must not drive the same `ui_in` pin.

## 6. IO usage per protocol

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/layout/pmod_pins.dark.svg">
  <img alt="The INPUT, BIDIR and OUTPUT Pmod headers of the Tiny Tapeout demo board: pins 1 to 4 carry bits 0 to 3, pins 7 to 10 bits 4 to 7, pins 5 and 11 GND, pins 6 and 12 VCC" src="../diagrams/layout/pmod_pins.light.svg">
</picture>

*Pin numbers from Tiny Tapeout's [demo-board layout](https://github.com/TinyTapeout/tt-demo-pcb/blob/babd08059a396bb3377964a8e3c0ede340119516/tinytapeout-demo.kicad_pcb), headers J14, J15 and J16.*

A cell lists bit numbers and signals: ✓ (7: RXD) in the first column is `ui_in[7]`.

| Protocol | INPUT `ui_in` | BIDIR `uio` | OUTPUT `uo_out` |
|---|---|---|---|
| Host link (fixed) | ✓ (3: H_RX) | — | ✓ (4: H_TX, 5: H_RDY) |
| UART (+ RTS/CTS) | ✓ (7: RXD, 2: CTS) | — | ✓ (0: TXD, 1: RTS) |
| RS-485, Modbus RTU, DMX512 | ✓ (7: RXD) | — | ✓ (0: TXD, 1: DE) |
| LIN, MIDI, IrDA SIR | ✓ (7: RXD) | — | ✓ (0: TXD) |
| Single-wire UART, ISO 7816 | — | ✓ (4: line, open drain) | — |
| SPI | — | ✓ (0: CS, 1: MOSI, 2: MISO, 3: SCK; with four CS also 4: CS1, 5: CS2, 6: CS3) | — |
| Quad SPI flash | — | ✓ (0: CS, 1: IO0, 2: IO1, 3: SCK, 4: IO2, 5: IO3) | — |
| I2C, SMBus | — | ✓ (5: SDA, 6: SCL, open drain) | — |
| PS/2 | — | ✓ (5: DATA, 6: CLK, open drain) | — |
| CAN, no transceiver | — | ✓ (4: bus, open drain) | — |
| CAN with a transceiver (`XCVR=1`) | ✓ (6: RXD) | ✓ (4: TXD) | — |
| SAE J1850 | ✓ (6: RXD) | — | ✓ (6: TXD) |
| WS2812 | — | — | ✓ (2: DOUT) |
| Manchester | ✓ (4: RX) | — | ✓ (3: TX) |
| 10BASE-T (Pmod, not built) | — | ✓ (0: TXP, 1: TXN, 2: RXD) | — |
| MII transmit | — | ✓ (0: TXD0, 1: TXD1, 2: TXD2, 3: TXD3, 6: TX_EN, 7: TX_CLK) | — |
| MDIO | — | ✓ (4: MDC, 5: MDIO) | — |
| USB low speed | — | ✓ (4: D+, 5: D−, 6: pull-up on D−, device only) | — |
| JTAG | — | ✓ (0: TMS, 1: TDI, 2: TDO, 3: TCK; TAP emulator also 4: TRST) | — |
| SWD | — | ✓ (1: SWDIO, 3: SWCLK) | — |
| LPC | — | ✓ (0: LAD0, 1: LAD1, 2: LAD2, 3: LAD3, 4: LCLK, 5: LFRAME#) | — |
| 1-Wire, DHT22, HDMI-CEC | — | ✓ (4: controller side, 7: device side, open drain) | — |
| TM1637, SWIM | — | ✓ (4: DIO or SWIM, open drain) | ✓ (6: CLK, TM1637 only) |
| Infrared, SENT | ✓ (6: RX) | — | ✓ (6: TX) |
| PWM, PPM, DShot | — | — | ✓ (6: output) |
| APA102 | — | — | ✓ (6: CKI, 7: DI) |
| Quadrature | ✓ (5: A, 6: B) | — | ✓ (6: A, 7: B) |
| Wiegand | ✓ (5: D0, 6: D1) | — | ✓ (6: D0, 7: D1) |
| HC-SR04 | ✓ (6: ECHO; emulator 5: TRIG) | — | ✓ (6: TRIG; emulator 7: ECHO) |
| DALI | ✓ (6: RX; gear 5: RX) | — | ✓ (6: TX; gear 7: TX) |
| PSI5 | ✓ (6: sync or data) | — | ✓ (6: data) |
| S/PDIF, SMPTE LTC, Differential Manchester | ✓ (6: RX) | — | ✓ (6: TX) |
| SSI, BiSS-C | ✓ (6: SLO; encoder 5: MA) | — | ✓ (6: MA; encoder 7: SLO) |
| SpaceWire | ✓ (6: D, 5: S) | — | ✓ (6: D, 7: S) |
| EM4100, Qi | ✓ (5: RX) | — | ✓ (6: TX) |
| I2S | ✓ (6: SDIN) | — | ✓ (6: BCLK, 7: WS, 3: SD) |

Default pins; a program can bind its logical pins to other pads (only the host link is fixed). Only `uio` pads can be open drain. All I/O is 3.3 V, with no on-chip pull-ups. Every program's pads are in [PROGRAMS](PROGRAMS.md) section 2, the [program index](../diagrams/DIAGRAMS.md#program-index) and [PINS](spec/PINS.md).
