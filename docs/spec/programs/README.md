# Program sizes and load times

One row for each of the 112 protocol programs in this folder, built with its default options.
Written by [scripts/program_sizes.py](../../../scripts/program_sizes.py); `make check` fails if it is out of date. What each program does: [protocols.md](../../protocols.md).

- Words: 16-bit words of program memory, out of 512. An option (`-D`) can change them.
- `.bin`: the image file in bytes, with its header, the register settings and the start-up instructions.
- Link bytes: all bytes on the host link during `load()` of [host/jspe.py](../../../host/jspe.py) into a chip fresh from reset, in both directions: command headers, program words, the read-back of every word, settings and start.
- Load time = link bytes x 10 bits x clocks per bit / 50 MHz. The link starts at 16 clocks per bit; 4 is its fastest setting and needs the PIO port of the loader.
- The table of measured load times in [timing.md](../../timing.md#load-time-of-every-program) differs by a few bytes: it includes a `SYNC` and the chip's answer times, and leaves out the four state registers that `load()` reads first.
- The time leaves out what the RP2350 spends in Python between commands. Nothing has been measured on a board.

| Protocol (mode) | File | Words | `.bin` bytes | Link bytes | Load, 16 clk/bit (ms) | Load, 4 clk/bit (ms) |
|---|---|---|---|---|---|---|
| APA102 / SK9822 LED chain: controller (TX) | [apa102.s](apa102.s) | 34 | 141 | 245 | 0.78 | 0.20 |
| UART with autobaud (0x55 sync): peer (RX) | [autobaud.s](autobaud.s) | 75 | 219 | 401 | 1.28 | 0.32 |
| I2C target write to UART TX: bridge | [bridge_i2c_uart.s](bridge_i2c_uart.s) | 31 | 300 | 407 | 1.30 | 0.33 |
| UART RX to SPI controller TX: bridge | [bridge_uart_spi.s](bridge_uart_spi.s) | 79 | 348 | 551 | 1.76 | 0.44 |
| CAN 2.0A (legacy bench demo, superseded by can2b): peer (node) | [can.s](can.s) | 128 | 522 | 819 | 2.62 | 0.66 |
| CAN 2.0A/B (29-bit, overload frames, SJW / triple sampling): peer (node); CAN listen-only and CAN FD monitor (can2b LISTEN=1, FD=1): monitor | [can2b.s](can2b.s) | 215 | 712 | 1184 | 3.79 | 0.95 |
| HDMI-CEC: target (follower) | [cec_fol.s](cec_fol.s) | 50 | 218 | 347 | 1.11 | 0.28 |
| HDMI-CEC: controller (initiator) | [cec_init.s](cec_init.s) | 73 | 264 | 439 | 1.40 | 0.35 |
| CRC-32 (IEEE 802.3 FCS) on the shared LFSR: helper (no wire) | [crc32.s](crc32.s) | 19 | 127 | 197 | 0.63 | 0.16 |
| DALI: controller (master) | [dali.s](dali.s) | 54 | 238 | 375 | 1.20 | 0.30 |
| DALI control gear: target | [dali_gear.s](dali_gear.s) | 58 | 246 | 391 | 1.25 | 0.31 |
| DHT22 reader: controller | [dht.s](dht.s) | 45 | 196 | 315 | 1.01 | 0.25 |
| DHT22 sensor emulator: target | [dht_dev.s](dht_dev.s) | 43 | 184 | 299 | 0.96 | 0.24 |
| Differential Manchester: peer (RX) | [dman_rx.s](dman_rx.s) | 28 | 174 | 257 | 0.82 | 0.21 |
| Differential Manchester: peer (TX) | [dman_tx.s](dman_tx.s) | 15 | 108 | 167 | 0.53 | 0.13 |
| DShot150 / 300 / 600: controller (TX) | [dshot.s](dshot.s) | 22 | 162 | 235 | 0.75 | 0.19 |
| EM4100 RFID, digital data line: peer (tag, TX), peer (reader, RX) | [em4100.s](em4100.s) | 66 | 298 | 471 | 1.51 | 0.38 |
| 10BASE-T TX (Manchester from the hardware feeder): peer (TX); Gratuitous ARP and UDP TX (eth_tx or mii_tx + host): peer (TX) | [eth_tx.s](eth_tx.s) | 18 | 138 | 205 | 0.66 | 0.16 |
| Frequency counter: monitor | [freq.s](freq.s) | 17 | 151 | 217 | 0.69 | 0.17 |
| HC-SR04 ultrasonic: controller (measuring side) | [hcsr04.s](hcsr04.s) | 22 | 158 | 231 | 0.74 | 0.18 |
| HC-SR04 sensor emulator: target | [hcsr04_dev.s](hcsr04_dev.s) | 14 | 122 | 179 | 0.57 | 0.14 |
| HX711 24-bit ADC reader: controller | [hx711.s](hx711.s) | 46 | 202 | 323 | 1.03 | 0.26 |
| HX711 emulator: target | [hx711_dev.s](hx711_dev.s) | 38 | 186 | 291 | 0.93 | 0.23 |
| I2C bus watcher (busy / arbitration flags for i2c_mc): monitor (helper engine) | [i2c_busw.s](i2c_busw.s) | 25 | 196 | 273 | 0.87 | 0.22 |
| I2C (START / Sr / STOP, stretching with timeout): controller | [i2c_ctrl.s](i2c_ctrl.s) | 42 | 233 | 353 | 1.13 | 0.28 |
| 24C01 / 24C02 EEPROM personality: target | [i2c_eeprom.s](i2c_eeprom.s) | 98 | 350 | 577 | 1.85 | 0.46 |
| Multi-controller I2C (with bus watcher i2c_busw): controller | [i2c_mc.s](i2c_mc.s) | 87 | 339 | 549 | 1.76 | 0.44 |
| I2C: monitor | [i2c_mon.s](i2c_mon.s) | 39 | 228 | 333 | 1.07 | 0.27 |
| SMBus with Packet Error Checking: controller | [i2c_pec.s](i2c_pec.s) | 76 | 341 | 529 | 1.69 | 0.42 |
| Register-map sensor personality: target | [i2c_regs.s](i2c_regs.s) | 56 | 261 | 409 | 1.31 | 0.33 |
| I2C (7-bit; GC, 10-bit, PEC options): target | [i2c_tgt.s](i2c_tgt.s) | 32 | 213 | 313 | 1.00 | 0.25 |
| I2S 16-bit stereo, optional receive: controller | [i2s.s](i2s.s) | 27 | 163 | 255 | 0.82 | 0.20 |
| Infrared RX (demodulated): peer (RX) | [ir_rx.s](ir_rx.s) | 15 | 120 | 177 | 0.57 | 0.14 |
| Infrared TX with carrier: peer (TX) | [ir_tx.s](ir_tx.s) | 15 | 112 | 171 | 0.55 | 0.14 |
| IrDA SIR: peer (RX) | [irda_rx.s](irda_rx.s) | 19 | 156 | 221 | 0.71 | 0.18 |
| IrDA SIR: peer (TX) | [irda_tx.s](irda_tx.s) | 10 | 110 | 159 | 0.51 | 0.13 |
| IRIG-B DC level shift: peer (RX) | [irig_rx.s](irig_rx.s) | 74 | 250 | 427 | 1.37 | 0.34 |
| IRIG-B DC level shift: peer (TX) | [irig_tx.s](irig_tx.s) | 28 | 154 | 239 | 0.76 | 0.19 |
| ISO 7816-3 T=0 character layer: controller (terminal) or target (card) | [iso7816.s](iso7816.s) | 64 | 262 | 419 | 1.34 | 0.34 |
| SAE J1850 PWM: peer (node) | [j1850_pwm.s](j1850_pwm.s) | 150 | 519 | 855 | 2.74 | 0.68 |
| SAE J1850 VPW: peer (node) | [j1850_vpw.s](j1850_vpw.s) | 171 | 617 | 995 | 3.18 | 0.80 |
| JTAG: controller (probe) | [jtag_ctrl.s](jtag_ctrl.s) | 23 | 148 | 227 | 0.73 | 0.18 |
| JTAG TAP emulator: target | [jtag_tap.s](jtag_tap.s) | 94 | 289 | 511 | 1.64 | 0.41 |
| LIN responder (controller: uart_frm preset + host): target | [lin_resp.s](lin_resp.s) | 78 | 282 | 495 | 1.58 | 0.40 |
| 10BASE-T link integrity, FLP decode: peer (RX) | [lp_rx.s](lp_rx.s) | 57 | 264 | 407 | 1.30 | 0.33 |
| 10BASE-T link pulses NLP / FLP: peer (TX) | [lp_tx.s](lp_tx.s) | 28 | 158 | 245 | 0.78 | 0.20 |
| Low Pin Count (LPC), I/O cycles: controller (host) | [lpc.s](lpc.s) | 144 | 474 | 814 | 2.60 | 0.65 |
| SMPTE LTC: peer (RX) | [ltc_rx.s](ltc_rx.s) | 21 | 164 | 233 | 0.75 | 0.19 |
| SMPTE LTC: peer (TX) | [ltc_tx.s](ltc_tx.s) | 6 | 94 | 135 | 0.43 | 0.11 |
| Manchester (802.3 convention or inverted): peer (TX + RX) | [manchester.s](manchester.s) | 23 | 216 | 303 | 0.97 | 0.24 |
| SEGA Maple bus: controller (host) | [maple.s](maple.s) | 138 | 369 | 681 | 2.18 | 0.54 |
| MDIO clause 22 + 45: controller (station) | [mdio_ctrl.s](mdio_ctrl.s) | 48 | 186 | 313 | 1.00 | 0.25 |
| MDIO PHY / MMD emulator: target (PHY) | [mdio_phy.s](mdio_phy.s) | 45 | 163 | 287 | 0.92 | 0.23 |
| Pulse meter (high and low time per period): monitor | [meter.s](meter.s) | 7 | 91 | 137 | 0.44 | 0.11 |
| MII 10 Mb/s TX to a PHY chip: controller (MAC); Gratuitous ARP and UDP TX (eth_tx or mii_tx + host): peer (TX) | [mii_tx.s](mii_tx.s) | 80 | 317 | 520 | 1.66 | 0.42 |
| NEC IR receiver (from an IR receiver module): peer (RX) | [nec.s](nec.s) | 30 | 186 | 273 | 0.87 | 0.22 |
| 1-Wire (standard and overdrive): controller | [onewire.s](onewire.s) | 56 | 257 | 403 | 1.29 | 0.32 |
| 1-Wire scripted device: target | [onewire_dev.s](onewire_dev.s) | 30 | 202 | 291 | 0.93 | 0.23 |
| PPM (RC) generate: controller (TX) | [ppm.s](ppm.s) | 8 | 86 | 131 | 0.42 | 0.10 |
| PS/2 keyboard / mouse side: target (device) | [ps2_dev.s](ps2_dev.s) | 70 | 298 | 469 | 1.50 | 0.38 |
| PS/2: controller (host) | [ps2_host.s](ps2_host.s) | 57 | 296 | 441 | 1.41 | 0.35 |
| PSI5: peer (RX, ECU side) | [psi5_rx.s](psi5_rx.s) | 37 | 188 | 289 | 0.92 | 0.23 |
| PSI5: peer (TX, sensor side) | [psi5_tx.s](psi5_tx.s) | 25 | 124 | 203 | 0.65 | 0.16 |
| PWM / servo: controller (TX) | [pwm.s](pwm.s) | 19 | 115 | 187 | 0.60 | 0.15 |
| Qi power receiver backchannel: peer (TX), peer (RX) | [qi.s](qi.s) | 85 | 344 | 555 | 1.78 | 0.44 |
| Quad SPI flash read 6Bh (qspi_smp + spi_hd DUAL=1): controller | [qspi_smp.s](qspi_smp.s) | 24 | 261 | 341 | 1.09 | 0.27 |
| Quadrature encoder decode: peer (RX) | [quad.s](quad.s) | 39 | 179 | 289 | 0.92 | 0.23 |
| Quadrature encoder generate: peer (TX) | [quad_gen.s](quad_gen.s) | 21 | 107 | 185 | 0.59 | 0.15 |
| SD card in SPI mode: controller | [sd_spi.s](sd_spi.s) | 143 | 424 | 743 | 2.38 | 0.59 |
| SENT (SAE J2716): peer (RX, ECU side) | [sent_rx.s](sent_rx.s) | 77 | 268 | 449 | 1.44 | 0.36 |
| SENT (SAE J2716): peer (TX, sensor side) | [sent_tx.s](sent_tx.s) | 58 | 218 | 363 | 1.16 | 0.29 |
| S/PDIF (IEC 60958): peer (RX) | [spdif_rx.s](spdif_rx.s) | 38 | 162 | 265 | 0.85 | 0.21 |
| S/PDIF (IEC 60958): peer (TX) | [spdif_tx.s](spdif_tx.s) | 34 | 174 | 272 | 0.87 | 0.22 |
| SPI 3-wire target; National Microwire device (NSM=1): target | [spi_3wt.s](spi_3wt.s) | 44 | 213 | 335 | 1.07 | 0.27 |
| SPI daisy-chain device: target | [spi_chain.s](spi_chain.s) | 22 | 153 | 231 | 0.74 | 0.18 |
| SPI (modes 0-3, 1-16 bit, n chip selects): controller; MAX7219 LED driver chain (spi_ctrl unchanged): controller | [spi_ctrl.s](spi_ctrl.s) | 18 | 146 | 215 | 0.69 | 0.17 |
| SPI dual read, second data line (with spi_hd DUAL=1): controller (helper engine) | [spi_dsmp.s](spi_dsmp.s) | 5 | 99 | 141 | 0.45 | 0.11 |
| SPI serial flash personality: target | [spi_flash.s](spi_flash.s) | 192 | 554 | 967 | 3.09 | 0.77 |
| SPI 3-wire (half duplex); dual read with spi_dsmp: controller | [spi_hd.s](spi_hd.s) | 30 | 170 | 263 | 0.84 | 0.21 |
| SPI, both data lines: monitor | [spi_mon.s](spi_mon.s) | 14 | 185 | 245 | 0.78 | 0.20 |
| Microwire: 93C46 EEPROM and National frame: controller | [spi_mw.s](spi_mw.s) | 58 | 230 | 379 | 1.21 | 0.30 |
| Microwire 93C46 EEPROM emulation: target | [spi_mwt.s](spi_mwt.s) | 104 | 334 | 571 | 1.83 | 0.46 |
| TI SSI: controller | [spi_ssi.s](spi_ssi.s) | 34 | 174 | 275 | 0.88 | 0.22 |
| TI SSI: target (or receive-only) | [spi_ssit.s](spi_ssit.s) | 18 | 109 | 179 | 0.57 | 0.14 |
| SPI register device: target | [spi_tgt.s](spi_tgt.s) | 20 | 145 | 219 | 0.70 | 0.18 |
| SPI 24 / 32-bit word: target | [spi_wtgt.s](spi_wtgt.s) | 29 | 171 | 263 | 0.84 | 0.21 |
| SpaceWire bit receiver: peer (RX) | [spw_rx.s](spw_rx.s) | 4 | 89 | 129 | 0.41 | 0.10 |
| SpaceWire burst: peer (TX) | [spw_tx.s](spw_tx.s) | 8 | 118 | 165 | 0.53 | 0.13 |
| SSI and BiSS-C encoder: controller (master) | [ssi.s](ssi.s) | 69 | 240 | 407 | 1.30 | 0.33 |
| SSI / BiSS-C encoder emulator: target | [ssi_enc.s](ssi_enc.s) | 18 | 170 | 235 | 0.75 | 0.19 |
| Step / direction pulses: controller (TX) | [stepdir.s](stepdir.s) | 35 | 172 | 273 | 0.87 | 0.22 |
| SWD DP emulator, v1 and v2 multidrop: target | [swd_dp.s](swd_dp.s) | 227 | 532 | 1027 | 3.29 | 0.82 |
| SWD: controller (probe) | [swd_host.s](swd_host.s) | 68 | 226 | 393 | 1.26 | 0.31 |
| SWIM (STM8): controller (host) | [swim.s](swim.s) | 151 | 396 | 727 | 2.33 | 0.58 |
| SWO trace, Manchester: peer (RX) | [swo_man.s](swo_man.s) | 6 | 129 | 173 | 0.55 | 0.14 |
| TDM audio, 8 slots of 16 bits: controller (TX, bus master), target (RX, bus slave) | [tdm.s](tdm.s) | 59 | 272 | 435 | 1.39 | 0.35 |
| TM1637 display driver with keyscan: controller | [tm1637.s](tm1637.s) | 62 | 214 | 369 | 1.18 | 0.30 |
| UART RX with break by length (DMX512 RX, LIN): peer (RX) | [uart_brk.s](uart_brk.s) | 21 | 120 | 189 | 0.60 | 0.15 |
| Framed UART TX: RS-485, LIN controller, DMX512, Modbus RTU presets: controller (TX) | [uart_frm.s](uart_frm.s) | 29 | 156 | 245 | 0.78 | 0.20 |
| UART RX with gap timing (idle timeout, Modbus RTU framing): peer (RX); Futaba S.BUS (uart_tx + uart_gap): peer (TX / RX) | [uart_gap.s](uart_gap.s) | 21 | 168 | 237 | 0.76 | 0.19 |
| Half-duplex single-wire UART, collision detect (SDI-12, UPDI presets): peer (TX + RX) | [uart_hd.s](uart_hd.s) | 55 | 232 | 371 | 1.19 | 0.30 |
| UART RX, 3-sample majority + noise flag: peer (RX) | [uart_maj.s](uart_maj.s) | 34 | 178 | 273 | 0.87 | 0.22 |
| 9-bit multidrop RX, own-address match: target | [uart_md.s](uart_md.s) | 24 | 142 | 217 | 0.69 | 0.17 |
| UART, both directions: monitor | [uart_mon.s](uart_mon.s) | 12 | 154 | 205 | 0.66 | 0.16 |
| UART (8N1, parity, 9-bit): peer (RX); MIDI (uart_tx / uart_rx at 31250 baud): peer (TX / RX); SWO trace, NRZ (uart_rx unchanged): peer (RX) | [uart_rx.s](uart_rx.s) | 8 | 94 | 137 | 0.44 | 0.11 |
| UART (8N1, parity, 9-bit): peer (TX); MIDI (uart_tx / uart_rx at 31250 baud): peer (TX / RX); Futaba S.BUS (uart_tx + uart_gap): peer (TX / RX) | [uart_tx.s](uart_tx.s) | 8 | 90 | 135 | 0.43 | 0.11 |
| USB low speed, one directly attached device: controller (host) | [usb_hc.s](usb_hc.s) | 158 | 627 | 982 | 3.14 | 0.79 |
| USB 2.0 low speed (HID keyboard demo): target (device) | [usb_ls.s](usb_ls.s) | 147 | 621 | 956 | 3.06 | 0.76 |
| USB low speed sniffer (no pad driven): monitor | [usb_sniff.s](usb_sniff.s) | 74 | 330 | 506 | 1.62 | 0.40 |
| Wiegand: peer (RX) | [wiegand_rx.s](wiegand_rx.s) | 45 | 200 | 317 | 1.01 | 0.25 |
| Wiegand: peer (TX) | [wiegand_tx.s](wiegand_tx.s) | 19 | 152 | 221 | 0.71 | 0.18 |
| WS2812 LED stream: controller (TX); SK6812 LED stream (ws2812 QUAD=1): controller (TX) | [ws2812.s](ws2812.s) | 9 | 79 | 131 | 0.42 | 0.10 |
