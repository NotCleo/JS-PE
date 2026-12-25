# Diagram plan

Rules: .claude/skills/numbered-flow-diagram/SKILL.md, D548. Wording: controller / target, never master / slave. Order: A audit, B general protocol + applications, C verification, D dedicated protocols. The branch is pushed after each batch.

Run ids: every CI run id a diagram cites comes from diagrams/gen/runs.py (SVG text, steps and DIAGRAMS.md sources), never typed into a diagram. They are the ids the docs on main cite (gds 50574104214 as in VERIFICATION.md 8; Gate 2 sign-off 49389605957; sdf 49666909540; neteq 49625708540); the final README / stamp pass moves the docs and runs.py to the final-set runs together.

## A. Audit of the 26 zip diagrams (texts and numbers only, no restyling)
- A1 03_protocols (14): ws2812 (1.26 µs bit, high 0.42 / 0.84 µs, 9 words; SK6812 needs QUAD=1: 10 words, 1.2 µs, 0.30 / 0.60 µs), spi_ctrl word count, usb_ls reply "about 3 bit times (USB allows 6.5)", manchester RX "locks on the mid-bit edge, samples 3/4 bit later"; every other number against its program header, PINS.md, PROTOCOLS.md.
- A2 01_concepts (9): cleo_case_b box "eth_tx.s sends frames from memory; the jspe_eth_rx hardware block decodes and checks CRC-32", hard_ip_setup step 2 "controller or target", all other texts.
- 02_use_cases (3) is removed in batch B, not audited.

## B. General protocol diagram and applications (at most 3 per batch)
- B0 02_applications/sensor_emulation and controller_reload: the two uses the competition describes (I2C sensor that stretches one chosen read; UART / SPI / I2C controller, a new program without reset). First in the folder.
- B1 03_protocols/how_a_protocol_runs: host + RP2350 → host link → RX / TX FIFO → engine running any program → pads → device; setup steps, then run steps; Note: what changes per protocol (program, pads, external parts).
- B1 02_applications/driver_test: Cleo as the device under a driver or firmware (I2C sensor, SPI flash, UART modem / GPS, CAN node, USB HID).
- B1 02_applications/bus_monitor: monitor or sniffer, every pad enable = 0.
- B2 02_applications/protocol_bridge: two engines, the data does not pass through the host.
- B2 02_applications/fault_testing: -D FAULTS=1, corrupted bits, NACKs, timing errors.
- B2 02_applications/hil_ci: scenario YAML → ISS / RTL / board plan.
- Each application: 4–6 bullets under it in DIAGRAMS.md, general wording, "example setup" where JS-PE does not run it. Removed: 02_use_cases/four_uses, linux_driver, test_methods.

## C. Verification (04_verification/, at most 3 per batch, table below)
- C1 v01–v03, C2 v04–v06, C3 v07–v09, C4 v10–v12, C5 v13–v15, C6 v16–v18, C7 v19a–v19c, C8 v20–v22, C9 v24.

## D. Dedicated protocol diagrams (only where the chip is used differently)
- Kept from the zip after the audit: eth_tx, eth_rx (10BASE-T with the hardware receiver and the Pmod), usb_ls (two engines + memory), can (transceiver), uart, spi_ctrl, spi_tgt, i2c_ctrl, i2c_tgt, jtag_ctrl, swd_host, mdio_ctrl, ws2812, manchester.
- D1 bridge_uart_spi (ring in memory), bridge_i2c_uart (mailbox in memory), monitor (no pad driven).
- D2 fault_injection (fault word per engine, written by the host, read by the engine), memory_data (tables, buffers, rings, feeder).

## E. Software (05_software/, gen/software.py)
- E1 s01_toolchain: .s and -D → assembler (constants, encode, bound check) → image → simulator with the lint, RTL test, loader. The lint runs inside the simulator, so it is drawn there.
- E2 s02_host_stack: PC → RP2350 (script, layer module, jspe.py) → host link → engines → pins → device.
- E3 s03_new_protocol: template → edit → assemble → simulator → RTL → make check → gate level → board.

Totals: 23 audited, 3 removed, 6 + 26 + 5 + 3 = 40 new diagrams, 16 batches.

## E. External parts and wiring
- gen/parts.py: one row per protocol that needs parts; source of the WIRING 5 table, the schematics (schematics/, schemdraw) and the wiring guides (wiring/, isometric, our own drawing). gen/external.py writes them and checks every pin against WIRING 6.
- schematics/spice/: three extra ngspice questions (I2C rise time, 10BASE-T level, WS2812 level); gen/spice.py runs and plots them.

Status 2026-12-21: A1–A2, B1–B2, C1–C10 (C10 = Duet review of v04–v15 and fault_testing), D1–D2 done; 59 diagrams at that date, 63 on 2026-12-24, 68 since 2026-12-25 (plus 37 schematics, 39 wiring guides and 3 SPICE plots), run.py 0 warnings, check.py 0 mismatches. Left for the README / stamp pass: move the docs and gen/runs.py to the final-set runs together.

## Index: every row of docs/PROTOCOLS.md and its diagram

Pads from docs/PROTOCOLS.md section 3 and the program headers (default build); external parts from docs/spec/PINS.md section 5 and the headers; "od" = open drain. Presets and options point at the diagram of the base program.

| # | Protocol | Program | Role | Pads | External parts | Diagram |
|---|---|---|---|---|---|---|
| 1 | UART (8N1, parity, 9-bit) | uart_tx.s | peer (TX) | TXD uo_out[0] | none | uart |
| 2 | UART (8N1, parity, 9-bit) | uart_rx.s | peer (RX) | RXD ui_in[7] | none | uart |
| 3 | UART with autobaud (0x55 sync) | autobaud.s | peer (RX) | RXD ui_in[7] | none | how_a_protocol_runs |
| 4 | UART, both directions | uart_mon.s | monitor | ui_in[7], ui_in[6] (inputs) | none | monitor |
| 5 | Framed UART TX: RS-485, LIN controller, DMX512, Modbus RTU presets | uart_frm.s | controller (TX) | TXD uo_out[0], DE uo_out[1] | RS-485 transceiver (DE) | how_a_protocol_runs |
| 6 | UART RX with gap timing (idle timeout, Modbus RTU framing) | uart_gap.s | peer (RX) | RXD ui_in[7] | none | how_a_protocol_runs |
| 7 | UART RX with break by length (DMX512 RX, LIN) | uart_brk.s | peer (RX) | RXD ui_in[7] | none | how_a_protocol_runs |
| 8 | 9-bit multidrop RX, own-address match | uart_md.s | target | RXD ui_in[7] | none | how_a_protocol_runs |
| 9 | UART RX, 3-sample majority + noise flag | uart_maj.s | peer (RX) | RXD ui_in[7] | none | how_a_protocol_runs |
| 10 | Half-duplex single-wire UART, collision detect (SDI-12, UPDI presets) | uart_hd.s | peer (TX + RX) | uio[4] (PIN2: uio[7]) | pull-up with OD=1 | how_a_protocol_runs |
| 11 | IrDA SIR | irda_tx.s | peer (TX) | uo_out[0] | SIR transceiver | how_a_protocol_runs |
| 12 | IrDA SIR | irda_rx.s | peer (RX) | ui_in[7] | SIR transceiver | how_a_protocol_runs |
| 13 | LIN responder (controller: uart_frm preset + host) | lin_resp.s | target | TXD uo_out[0], RXD ui_in[7] | LIN transceiver | memory_data |
| 14 | ISO 7816-3 T=0 character layer | iso7816.s | controller (terminal) or target (card) | I/O uio[4] od | pull-up | how_a_protocol_runs |
| 15 | DMX512 (preset: uart_frm DMX + uart_brk) | preset of uart_frm.s + uart_brk.s | controller (TX) and target (RX) | TXD uo_out[0], DE uo_out[1]; RXD ui_in[7] | RS-485 transceiver (DE) | how_a_protocol_runs |
| 16 | Modbus RTU (preset: uart_frm + uart_gap MODBUS=1) | preset of uart_frm.s + uart_gap.s | controller or target | TXD uo_out[0], DE uo_out[1]; RXD ui_in[7] | RS-485 transceiver (DE) | how_a_protocol_runs |
| 17 | LIN controller (preset: uart_frm + host) | preset of uart_frm.s | controller | TXD uo_out[0], DE uo_out[1] | RS-485 transceiver (DE) | how_a_protocol_runs |
| 18 | SDI-12 (preset: uart_hd) | preset of uart_hd.s | controller (data recorder) or target (sensor) | uio[4] (PIN2: uio[7]) | pull-up with OD=1 | how_a_protocol_runs |
| 19 | MIDI (uart_tx / uart_rx at 31250 baud) | uses uart_tx.s + uart_rx.s | peer (TX / RX) | TXD uo_out[0]; RXD ui_in[7] | none | uart |
| 20 | Profibus-DP UART layer (uart_frm + uart_gap) | preset of uart_frm.s + uart_gap.s | controller or target | TXD uo_out[0], DE uo_out[1]; RXD ui_in[7] | RS-485 transceiver (DE) | how_a_protocol_runs |
| 21 | UPDI programmer and target emulator (uart_hd preset) | preset of uart_hd.s | controller (programmer) / target | uio[4] (PIN2: uio[7]) | pull-up with OD=1 | how_a_protocol_runs |
| 22 | Futaba S.BUS (uart_tx + uart_gap) | uses uart_tx.s + uart_gap.s | peer (TX / RX) | TXD uo_out[0]; RXD ui_in[7] | none | how_a_protocol_runs |
| 23 | SPI (modes 0-3, 1-16 bit, n chip selects) | spi_ctrl.s | controller | SCK uio[3], CS uio[0], MOSI uio[1], MISO uio[2] | none | spi_ctrl |
| 24 | SPI register device | spi_tgt.s | target | SCK uio[3], CS uio[0], MOSI uio[1], MISO uio[2] | none | spi_tgt |
| 25 | SPI, both data lines | spi_mon.s | monitor | SCK, CS, MOSI, MISO (inputs) | none | monitor |
| 26 | SPI 3-wire (half duplex); dual read with spi_dsmp | spi_hd.s | controller | SCK uio[3], CS uio[0], IO0 uio[1], IO1 uio[2] | none | how_a_protocol_runs |
| 27 | SPI dual read, second data line (with spi_hd DUAL=1) | spi_dsmp.s | controller (helper engine) | SCK, CS, IO0 (inputs) | none | how_a_protocol_runs |
| 28 | SPI 3-wire target; National Microwire device (NSM=1) | spi_3wt.s | target | SCK uio[3], CS uio[0], SDIO uio[1] | none | memory_data |
| 29 | Microwire: 93C46 EEPROM and National frame | spi_mw.s | controller | SK uio[3], CS uio[0], DI uio[1], DO uio[2] | none | how_a_protocol_runs |
| 30 | Microwire 93C46 EEPROM emulation | spi_mwt.s | target | SK uio[3], CS uio[0], DI uio[1], DO uio[2] | none | memory_data |
| 31 | TI SSI | spi_ssi.s | controller | SCK uio[3], FS uio[0], TXD uio[1], RXD uio[2] | none | how_a_protocol_runs |
| 32 | TI SSI | spi_ssit.s | target (or receive-only) | SCK uio[3], FS uio[0], RXD uio[1], TXD uio[2] | none | how_a_protocol_runs |
| 33 | SPI daisy-chain device | spi_chain.s | target | SCK uio[3], CS uio[0], DIN uio[1], DOUT uio[2] | none | how_a_protocol_runs |
| 34 | SPI 24 / 32-bit word | spi_wtgt.s | target | SCK uio[3], CS uio[0], MOSI uio[1], MISO uio[2] | none | how_a_protocol_runs |
| 35 | SPI serial flash personality | spi_flash.s | target | SCK uio[3], CS uio[0], IO0 uio[1], IO1 uio[2] | none | memory_data |
| 36 | Quad SPI flash read 6Bh (qspi_smp + spi_hd DUAL=1) | qspi_smp.s | controller | SCK uio[3], CS uio[0], IO0..3 uio[1], uio[2], uio[4], uio[5] | none | how_a_protocol_runs |
| 37 | SD card in SPI mode | sd_spi.s | controller | SCK uio[3], CS uio[0], MOSI uio[1], MISO uio[2] | pull-up on MISO | how_a_protocol_runs |
| 38 | MAX7219 LED driver chain (spi_ctrl unchanged) | uses spi_ctrl.s | controller | SCK uio[3], CS uio[0], MOSI uio[1], MISO uio[2] | none | spi_ctrl |
| 39 | I2C (START / Sr / STOP, stretching with timeout) | i2c_ctrl.s | controller | SCL uio[6] od, SDA uio[5] od | 2 × 4.7 kΩ to 3.3 V | i2c_ctrl |
| 40 | I2C (7-bit; GC, 10-bit, PEC options) | i2c_tgt.s | target | SCL uio[6] od, SDA uio[5] od | 2 × 4.7 kΩ to 3.3 V | i2c_tgt |
| 41 | I2C | i2c_mon.s | monitor | SCL uio[6], SDA uio[5] (inputs) | none | monitor |
| 42 | Multi-controller I2C (with bus watcher i2c_busw) | i2c_mc.s | controller | SCL uio[6] od, SDA uio[5] od | 2 × 4.7 kΩ to 3.3 V | how_a_protocol_runs |
| 43 | I2C bus watcher (busy / arbitration flags for i2c_mc) | i2c_busw.s | monitor (helper engine) | SCL, SDA (inputs) | none | monitor |
| 44 | SMBus with Packet Error Checking | i2c_pec.s | controller | SCL uio[6] od, SDA uio[5] od | 2 × 4.7 kΩ to 3.3 V | how_a_protocol_runs |
| 45 | 24C01 / 24C02 EEPROM personality | i2c_eeprom.s | target | SCL uio[6] od, SDA uio[5] od | 2 × 4.7 kΩ to 3.3 V | memory_data |
| 46 | Register-map sensor personality | i2c_regs.s | target | SCL uio[6] od, SDA uio[5] od | 2 × 4.7 kΩ to 3.3 V | memory_data |
| 47 | UART RX to SPI controller TX | bridge_uart_spi.s | bridge | RXD ui_in[7], SCK uio[3], CS uio[0], MOSI uio[1] | none | bridge_uart_spi |
| 48 | I2C target write to UART TX | bridge_i2c_uart.s | bridge | SCL uio[6] od, SDA uio[5] od, TXD uo_out[0] | 2 × 4.7 kΩ to 3.3 V | bridge_i2c_uart |
| 49 | USB 2.0 low speed (HID keyboard demo) | usb_ls.s | target (device) | D+ uio[4], D− uio[5], pull-up uio[6] | connector, 1.5 kΩ on D− | usb_ls |
| 50 | USB low speed, one directly attached device | usb_hc.s | controller (host) | D+ uio[4], D− uio[5] | 15 kΩ pull-downs, 5 V on VBUS | usb_ls |
| 51 | USB low speed sniffer (no pad driven) | usb_sniff.s | monitor | D+, D− (inputs) | none | monitor |
| 52 | 10BASE-T TX (Manchester from the hardware feeder) | eth_tx.s | peer (TX) | TXP uio[0], TXN uio[1] | RJ45 with magnetics, line driver, 1 kΩ pull-downs | eth_tx |
| 53 | 10BASE-T RX (hardware block, not a program) | none: RTL block jspe_eth_rx.v | peer (RX) | RXD uio[2] | RJ45 with magnetics, comparator with hysteresis | eth_rx |
| 54 | 10BASE-T link pulses NLP / FLP | lp_tx.s | peer (TX) | TXP uio[0], TXN uio[1] | as eth_tx | how_a_protocol_runs |
| 55 | 10BASE-T link integrity, FLP decode | lp_rx.s | peer (RX) | RXD uio[2], LED uio[3] | as the RX path of eth_rx | how_a_protocol_runs |
| 56 | MII 10 Mb/s TX to a PHY chip | mii_tx.s | controller (MAC) | TX_CLK uio[7] in, TXD0..3 uio[0..3], TX_EN uio[6] | PHY chip, pull-down on TX_EN | memory_data |
| 57 | CRC-32 (IEEE 802.3 FCS) on the shared LFSR | crc32.s | helper (no wire) | none | none | how_a_protocol_runs |
| 58 | MDIO clause 22 + 45 | mdio_ctrl.s | controller (station) | MDC uio[4], MDIO uio[5] | pull-up on MDIO | mdio_ctrl |
| 59 | MDIO PHY / MMD emulator | mdio_phy.s | target (PHY) | MDC uio[4] in, MDIO uio[5] | pull-up on MDIO | memory_data |
| 60 | Gratuitous ARP and UDP TX (eth_tx or mii_tx + host) | uses eth_tx.s or mii_tx.s | peer (TX) | as the TX program | as the TX program | eth_tx |
| 61 | CAN 2.0A (legacy bench demo, superseded by can2b) | can.s | peer (node) | bus uio[4] od | 2.2 kΩ pull-up | can |
| 62 | CAN 2.0A/B (29-bit, overload frames, SJW / triple sampling) | can2b.s | peer (node) | bus uio[4] od; XCVR=1: TXD uio[4], RXD ui_in[6] | 2.2 kΩ pull-up; XCVR=1: CAN transceiver | can |
| 63 | CAN listen-only and CAN FD monitor (can2b LISTEN=1, FD=1) | option of can2b.s | monitor | bus input only, no pad driven | 2.2 kΩ pull-up; XCVR=1: CAN transceiver | monitor |
| 64 | JTAG | jtag_ctrl.s | controller (probe) | TCK uio[3], TMS uio[0], TDI uio[1], TDO uio[2] | none | jtag_ctrl |
| 65 | JTAG TAP emulator | jtag_tap.s | target | TCK, TMS, TDI, TRST in; TDO uio[2] | none | how_a_protocol_runs |
| 66 | SWD | swd_host.s | controller (probe) | SWCLK uio[3], SWDIO uio[1] | pull-up on SWDIO | swd_host |
| 67 | SWD DP emulator, v1 and v2 multidrop | swd_dp.s | target | SWCLK uio[3] in, SWDIO uio[1] | none | memory_data |
| 68 | SWO trace, Manchester | swo_man.s | peer (RX) | SWO ui_in[7] | none | how_a_protocol_runs |
| 69 | SWO trace, NRZ (uart_rx unchanged) | uses uart_rx.s | peer (RX) | RXD ui_in[7] | none | uart |
| 70 | SWIM (STM8) | swim.s | controller (host) | SWIM uio[4] od | pull-up | how_a_protocol_runs |
| 71 | PS/2 keyboard / mouse side | ps2_dev.s | target (device) | CLK uio[6] od, DATA uio[5] od | pull-ups | how_a_protocol_runs |
| 72 | PS/2 | ps2_host.s | controller (host) | CLK uio[6] od, DATA uio[5] od | pull-ups | how_a_protocol_runs |
| 73 | Manchester (802.3 convention or inverted) | manchester.s | peer (TX + RX) | TX uo_out[3], RX ui_in[4] | none | manchester |
| 74 | Differential Manchester | dman_tx.s | peer (TX) | uo_out[6] | none | how_a_protocol_runs |
| 75 | Differential Manchester | dman_rx.s | peer (RX) | ui_in[6] | none | how_a_protocol_runs |
| 76 | Pulse meter (high and low time per period) | meter.s | monitor | ui_in[0] | none | how_a_protocol_runs |
| 77 | Frequency counter | freq.s | monitor | ui_in[0] | none | how_a_protocol_runs |
| 78 | NEC IR receiver (from an IR receiver module) | nec.s | peer (RX) | ui_in[0] | IR receiver module | how_a_protocol_runs |
| 79 | WS2812 LED stream | ws2812.s | controller (TX) | DOUT uo_out[2] | 74AHCT1G125, 330 Ω, 5 V supply | ws2812 |
| 80 | SK6812 LED stream (ws2812 QUAD=1) | option of ws2812.s | controller (TX) | DOUT uo_out[2] | 74AHCT1G125, 330 Ω, 5 V supply | ws2812 |
| 81 | APA102 / SK9822 LED chain | apa102.s | controller (TX) | CKI uo_out[6], DI uo_out[7] | 74AHCT buffer at 5 V | how_a_protocol_runs |
| 82 | DShot150 / 300 / 600 | dshot.s | controller (TX) | uo_out[6] | 74AHCT buffer at 5 V | how_a_protocol_runs |
| 83 | PWM / servo | pwm.s | controller (TX) | uo_out[6] | 74AHCT buffer at 5 V | how_a_protocol_runs |
| 84 | PPM (RC) generate | ppm.s | controller (TX) | uo_out[6] | 74AHCT buffer at 5 V | how_a_protocol_runs |
| 85 | Quadrature encoder decode | quad.s | peer (RX) | A ui_in[5], B ui_in[6] | none | how_a_protocol_runs |
| 86 | Quadrature encoder generate | quad_gen.s | peer (TX) | A uo_out[6], B uo_out[7] | none | how_a_protocol_runs |
| 87 | Step / direction pulses | stepdir.s | controller (TX) | STEP uo_out[6], DIR uo_out[7], ESTOP ui_in[6] | none | how_a_protocol_runs |
| 88 | Infrared TX with carrier | ir_tx.s | peer (TX) | uo_out[6] | IR LED with a transistor driver | how_a_protocol_runs |
| 89 | Infrared RX (demodulated) | ir_rx.s | peer (RX) | ui_in[6] | demodulating receiver module | how_a_protocol_runs |
| 90 | HC-SR04 ultrasonic | hcsr04.s | controller (measuring side) | TRIG uo_out[6], ECHO ui_in[6] | divider on 5 V ECHO | how_a_protocol_runs |
| 91 | HC-SR04 sensor emulator | hcsr04_dev.s | target | TRIG ui_in[5], ECHO uo_out[7] | none | how_a_protocol_runs |
| 92 | 1-Wire (standard and overdrive) | onewire.s | controller | DQ uio[4] od | 4.7 kΩ pull-up | how_a_protocol_runs |
| 93 | 1-Wire scripted device | onewire_dev.s | target | DQ uio[7] od | 4.7 kΩ pull-up | how_a_protocol_runs |
| 94 | DHT22 reader | dht.s | controller | DATA uio[4] od | 4.7 kΩ pull-up | how_a_protocol_runs |
| 95 | DHT22 sensor emulator | dht_dev.s | target | DATA uio[7] od | 4.7 kΩ pull-up | how_a_protocol_runs |
| 96 | HX711 24-bit ADC reader | hx711.s | controller | SCK uo_out[6], DOUT ui_in[6] | none | how_a_protocol_runs |
| 97 | HX711 emulator | hx711_dev.s | target | SCK ui_in[5], DOUT uo_out[7] | none | how_a_protocol_runs |
| 98 | SSI and BiSS-C encoder | ssi.s | controller (controller) | MA uo_out[6], SLO ui_in[6] | RS-422 receiver | how_a_protocol_runs |
| 99 | SSI / BiSS-C encoder emulator | ssi_enc.s | target | MA ui_in[5], SLO uo_out[7] | none | how_a_protocol_runs |
| 100 | SENT (SAE J2716) | sent_rx.s | peer (RX, ECU side) | ui_in[6] | divider on 5 V input | how_a_protocol_runs |
| 101 | SENT (SAE J2716) | sent_tx.s | peer (TX, sensor side) | uo_out[6] | 74AHCT buffer at 5 V | how_a_protocol_runs |
| 102 | PSI5 | psi5_tx.s | peer (TX, sensor side) | out uo_out[6], sync ui_in[6] | current-loop transmitter, pulse comparator | how_a_protocol_runs |
| 103 | PSI5 | psi5_rx.s | peer (RX, ECU side) | ui_in[6] | current comparator | how_a_protocol_runs |
| 104 | Wiegand | wiegand_tx.s | peer (TX) | D0, D1 uo_out[7:6] | open-collector buffer | how_a_protocol_runs |
| 105 | Wiegand | wiegand_rx.s | peer (RX) | D0, D1 ui_in[6:5] | divider on 5 V inputs | how_a_protocol_runs |
| 106 | DALI | dali.s | controller (controller) | TX uo_out[6], RX ui_in[6] | opto-isolated DALI interface, bus supply | how_a_protocol_runs |
| 107 | DALI control gear | dali_gear.s | target | TX uo_out[7], RX ui_in[5] | opto-isolated DALI interface, bus supply | how_a_protocol_runs |
| 108 | HDMI-CEC | cec_init.s | controller (initiator) | CEC uio[4] od | 27 kΩ pull-up, series protection | how_a_protocol_runs |
| 109 | HDMI-CEC | cec_fol.s | target (follower) | CEC uio[7] od | 27 kΩ pull-up, series protection | how_a_protocol_runs |
| 110 | SAE J1850 VPW | j1850_vpw.s | peer (node) | TXD uo_out[6], RXD ui_in[6] | bus transceiver | how_a_protocol_runs |
| 111 | SAE J1850 PWM | j1850_pwm.s | peer (node) | TXD uo_out[6], RXD ui_in[6] | bus transceiver | how_a_protocol_runs |
| 112 | I2S 16-bit stereo, optional receive | i2s.s | controller | BCLK uo_out[6], WS uo_out[7], SD uo_out[3], SDIN ui_in[6] | 3.3 V I2S DAC / ADC module | how_a_protocol_runs |
| 113 | S/PDIF (IEC 60958) | spdif_tx.s | peer (TX) | uo_out[6] | coax or optical driver | how_a_protocol_runs |
| 114 | S/PDIF (IEC 60958) | spdif_rx.s | peer (RX) | ui_in[6] | coax receiver or optical module | how_a_protocol_runs |
| 115 | TM1637 display driver with keyscan | tm1637.s | controller | CLK uo_out[6], DIO uio[4] od | pull-up on DIO | how_a_protocol_runs |
| 116 | IRIG-B DC level shift | irig_tx.s | peer (TX) | out uo_out[6], PPS ui_in[7] | none | how_a_protocol_runs |
| 117 | IRIG-B DC level shift | irig_rx.s | peer (RX) | in ui_in[6], 1PPS uo_out[7] | none | how_a_protocol_runs |
| 118 | SMPTE LTC | ltc_tx.s | peer (TX) | uo_out[6] | none | how_a_protocol_runs |
| 119 | SMPTE LTC | ltc_rx.s | peer (RX) | ui_in[6] | none | how_a_protocol_runs |
| 120 | SpaceWire burst | spw_tx.s | peer (TX) | D uo_out[6], S uo_out[7] | LVDS drivers | how_a_protocol_runs |
| 121 | SpaceWire bit receiver | spw_rx.s | peer (RX) | D ui_in[6], S ui_in[5] | LVDS receivers | how_a_protocol_runs |
| 122 | Fault injection (FAULTS=1 builds of uart_tx, spi_tgt, i2c_tgt, can) | -D FAULTS=1 of the base programs | as the base program | as the base program | as the base program | fault_injection |
| 123 | TDM audio, 8 slots of 16 bits | tdm.s | controller (TX) | TX: BCLK uo_out[6], FS uo_out[7], SD uo_out[3] | none | how_a_protocol_runs |
| 124 | TDM audio, 8 slots of 16 bits | tdm.s | target (RX) | RX: BCLK ui_in[4], FS ui_in[5], SD ui_in[6] | none | how_a_protocol_runs |
| 125 | Low Pin Count (LPC), I/O cycles | lpc.s | controller (host) | LAD uio[0..3], LCLK uio[4], LFRAME# uio[5] | pull-ups on LAD | how_a_protocol_runs |
| 126 | EM4100 RFID, digital data line | em4100.s | peer (tag, TX) | tag uo_out[6] | none | memory_data |
| 127 | EM4100 RFID, digital data line | em4100.s | peer (reader, RX) | reader ui_in[5] | none | memory_data |
| 128 | Qi power receiver backchannel | qi.s | peer (TX) | TX uo_out[6] | none | how_a_protocol_runs |
| 129 | Qi power receiver backchannel | qi.s | peer (RX) | RX ui_in[5] | none | how_a_protocol_runs |
| 130 | SEGA Maple bus | maple.s | controller (host) | SDCKA uio[6], SDCKB uio[7] | pull-ups | how_a_protocol_runs |

## Verification diagrams (04_verification/, left-to-right pipeline, gen/verif.py `pipeline()`)

| Diagram | Method | Tools | Sources |
|---|---|---|---|
| v01_lint | Lint and structure | verilator --lint-only -Wall, yosys check -assert | VERIFICATION.md 2 |
| v02_isa_source | ISA single source | isa.yaml, gen_isa.py, jspe_asm.py, jspe_iss.py, src/jspe_isa.vh, --check | VERIFICATION.md 2, ISA.md |
| v03_iss_tests | ISS and toolchain tests | pytest, jspe_asm.py → .bin → jspe_iss.py → bus models | VERIFICATION.md 2, sw/tests/models.py |
| v04_bounds | Static arming bound vs ISS sweep | test_bounds.py T5, test_sweep.py | VERIFICATION.md 2, ISA.md 8 |
| v05_block_tests | RTL block tests | cocotb, Icarus | test/unit |
| v06_engine_lockstep | One engine RTL vs ISS, clock by clock | cocotb, Icarus, jspe_iss.py | test/unit/jspe_engine/test_jspe_engine.py |
| v07_system_lockstep | Whole chip through the pads | cocotb, host link model, bus models, ISS | test/, VERIFICATION.md 2 |
| v08_random | Random full chip and RND2 traffic | test.py test_random_system_vs_iss, test_rnd.py | VERIFICATION.md 2, full.yaml |
| v09_coverage | Coverage | make cov, Verilator line / branch / expression / toggle, formal covers | VERIFICATION.md |
| v10_formal | Formal per block | SymbiYosys, k-induction, covers | formal/RESULTS.md, VERIFICATION.md 3 |
| v11_mutation | Mutation | make mutate | VERIFICATION.md |
| v12_gate_level | Gate-level simulation | cocotb on the signed-off netlist | VERIFICATION.md 8, gls_func_pass_fail.rpt |
| v13_sdf | SDF timing simulation, slow corner | VERIFICATION.md tools | VERIFICATION.md |
| v14_neteq | Netlist equivalence, macro black-boxed | VERIFICATION.md tools | VERIFICATION.md |
| v15_signoff | STA, DRC, LVS, antenna, TT precheck | LibreLane (version from VERIFICATION.md 4), OpenROAD, KLayout, Magic, Netgen | VERIFICATION.md 4 |
| v16_power | Power from GL workloads, IR drop | POWER.md, POWER.md tools | POWER.md, POWER.md |
| v17_margin | Timing margin sweep | make margin | VERIFICATION.md |
| v18_sigrok | Sigrok cross-check | libsigrokdecode | VERIFICATION.md |
| v19a_openocd | Interop: OpenOCD over JTAG and SWD | OpenOCD, bridge script | VERIFICATION.md |
| v19b_usbip | Interop: USB/IP enumeration | vhci-hcd, usbip, lsusb | VERIFICATION.md |
| v19c_arp_tap | Interop: ARP over a TAP device | TAP, arping | VERIFICATION.md |
| v20_pio_model | PIO host link model | pico-examples, rp2040-pio-emulator, scripts/pio_check_*.py | SOFTWARE.md 5 |
| v21_scenario | Scenario runner | host/scenario.py: YAML → conflict check → ISS / RTL / board plan | SOFTWARE.md 6 |
| v22_trial | Flexibility trial | drand draw, new_protocol.py, ISS, RTL, sigrok, GL | PROTOCOLS.md |
| v24_overview | Methods 1–22 on spec → ISA → ISS → RTL → netlist → layout | all | VERIFICATION.md 1, 7, 9 |
