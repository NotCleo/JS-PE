# Program sizes and load times

One row for each of the 113 protocol programs in this folder, built with its default options: the 112 of the submitted set and `joybus_dev.s`, the [demo of a new protocol](../../10_demo_new_protocol.md).
What each program does: [05_protocols.md](../../05_protocols.md).

- Words: 16-bit words of program memory, out of 512. An option (`-D`) can change them.
- `.bin`: the image file in bytes, with its header, the register settings and the start-up instructions.
- Link bytes: all bytes on the host link during `load()` of [host/jspe.py](../../../host/jspe.py) into a chip fresh from reset, in both directions: command headers, program words, the read-back of every word, settings and start.
- Load time = link bytes x 10 bits x clocks per bit / 50 MHz. The link starts at 16 clocks per bit; 4 is its fastest setting and needs the PIO port of the loader.
- The table of measured load times in [06_timing.md](../../06_timing.md#load-time-of-every-program) differs by a few bytes: it includes a `SYNC` and the chip's answer times, and leaves out the four state registers that `load()` reads first.
- The time leaves out what the RP2350 spends in Python between commands. Nothing has been measured on a board.

| Protocol (mode) | File | Words | `.bin` bytes | Link bytes | Load, 16 clk/bit (ms) | Load, 4 clk/bit (ms) |
|---|---|---|---|---|---|---|
| APA102 / SK9822 LED chain: controller | [apa102.s](apa102.s) | 34 | 141 | 245 | 0.78 | 0.20 |
| UART with autobaud: peer | [autobaud.s](autobaud.s) | 75 | 219 | 401 | 1.28 | 0.32 |
| I2C target write to UART TX: bridge | [bridge_i2c_uart.s](bridge_i2c_uart.s) | 31 | 300 | 407 | 1.30 | 0.33 |
| UART RX to SPI controller TX: bridge | [bridge_uart_spi.s](bridge_uart_spi.s) | 79 | 348 | 551 | 1.76 | 0.44 |
| CAN 2.0A: peer | [can.s](can.s) | 128 | 522 | 819 | 2.62 | 0.66 |
| CAN 2.0A/B: peer and 1 more | [can2b.s](can2b.s) | 215 | 712 | 1184 | 3.79 | 0.95 |
| HDMI-CEC: target | [cec_fol.s](cec_fol.s) | 50 | 218 | 347 | 1.11 | 0.28 |
| HDMI-CEC: controller | [cec_init.s](cec_init.s) | 73 | 264 | 439 | 1.40 | 0.35 |
| CRC-32 on the shared LFSR: helper | [crc32.s](crc32.s) | 19 | 127 | 197 | 0.63 | 0.16 |
| DALI: controller | [dali.s](dali.s) | 54 | 238 | 375 | 1.20 | 0.30 |
| DALI control gear: target | [dali_gear.s](dali_gear.s) | 58 | 246 | 391 | 1.25 | 0.31 |
| DHT22 reader: controller | [dht.s](dht.s) | 45 | 196 | 315 | 1.01 | 0.25 |
| DHT22 sensor emulator: target | [dht_dev.s](dht_dev.s) | 43 | 184 | 299 | 0.96 | 0.24 |
| Differential Manchester: peer | [dman_rx.s](dman_rx.s) | 28 | 174 | 257 | 0.82 | 0.21 |
| Differential Manchester: peer | [dman_tx.s](dman_tx.s) | 15 | 108 | 167 | 0.53 | 0.13 |
| DShot150 / 300 / 600: controller | [dshot.s](dshot.s) | 22 | 162 | 235 | 0.75 | 0.19 |
| EM4100 RFID, digital data line: peer | [em4100.s](em4100.s) | 66 | 298 | 471 | 1.51 | 0.38 |
| 10BASE-T TX: peer and 1 more | [eth_tx.s](eth_tx.s) | 18 | 138 | 205 | 0.66 | 0.16 |
| Frequency counter: monitor | [freq.s](freq.s) | 17 | 151 | 217 | 0.69 | 0.17 |
| HC-SR04 ultrasonic: controller | [hcsr04.s](hcsr04.s) | 22 | 158 | 231 | 0.74 | 0.18 |
| HC-SR04 sensor emulator: target | [hcsr04_dev.s](hcsr04_dev.s) | 14 | 122 | 179 | 0.57 | 0.14 |
| HX711 24-bit ADC reader: controller | [hx711.s](hx711.s) | 46 | 202 | 323 | 1.03 | 0.26 |
| HX711 emulator: target | [hx711_dev.s](hx711_dev.s) | 38 | 186 | 291 | 0.93 | 0.23 |
| I2C bus watcher: monitor | [i2c_busw.s](i2c_busw.s) | 25 | 196 | 273 | 0.87 | 0.22 |
| I2C: controller | [i2c_ctrl.s](i2c_ctrl.s) | 42 | 233 | 353 | 1.13 | 0.28 |
| 24C01 / 24C02 EEPROM personality: target | [i2c_eeprom.s](i2c_eeprom.s) | 98 | 350 | 577 | 1.85 | 0.46 |
| Multi-controller I2C: controller | [i2c_mc.s](i2c_mc.s) | 87 | 339 | 549 | 1.76 | 0.44 |
| I2C: monitor | [i2c_mon.s](i2c_mon.s) | 39 | 228 | 333 | 1.07 | 0.27 |
| SMBus with Packet Error Checking: controller | [i2c_pec.s](i2c_pec.s) | 76 | 341 | 529 | 1.69 | 0.42 |
| Register-map sensor personality: target | [i2c_regs.s](i2c_regs.s) | 56 | 261 | 409 | 1.31 | 0.33 |
| I2C: target | [i2c_tgt.s](i2c_tgt.s) | 32 | 213 | 313 | 1.00 | 0.25 |
| I2S 16-bit stereo, optional receive: controller | [i2s.s](i2s.s) | 27 | 163 | 255 | 0.82 | 0.20 |
| Infrared RX: peer | [ir_rx.s](ir_rx.s) | 15 | 120 | 177 | 0.57 | 0.14 |
| Infrared TX with carrier: peer | [ir_tx.s](ir_tx.s) | 15 | 112 | 171 | 0.55 | 0.14 |
| IrDA SIR: peer | [irda_rx.s](irda_rx.s) | 19 | 156 | 221 | 0.71 | 0.18 |
| IrDA SIR: peer | [irda_tx.s](irda_tx.s) | 10 | 110 | 159 | 0.51 | 0.13 |
| IRIG-B DC level shift: peer | [irig_rx.s](irig_rx.s) | 74 | 250 | 427 | 1.37 | 0.34 |
| IRIG-B DC level shift: peer | [irig_tx.s](irig_tx.s) | 28 | 154 | 239 | 0.76 | 0.19 |
| ISO 7816-3 T=0 character layer: controller or target | [iso7816.s](iso7816.s) | 64 | 262 | 419 | 1.34 | 0.34 |
| SAE J1850 PWM: peer | [j1850_pwm.s](j1850_pwm.s) | 150 | 519 | 855 | 2.74 | 0.68 |
| SAE J1850 VPW: peer | [j1850_vpw.s](j1850_vpw.s) | 171 | 617 | 995 | 3.18 | 0.80 |
| N64 / GameCube controller bus: target | [joybus_dev.s](joybus_dev.s) | 90 | 286 | 495 | 1.58 | 0.40 |
| JTAG: controller | [jtag_ctrl.s](jtag_ctrl.s) | 23 | 148 | 227 | 0.73 | 0.18 |
| JTAG TAP emulator: target | [jtag_tap.s](jtag_tap.s) | 94 | 289 | 511 | 1.64 | 0.41 |
| LIN responder: target | [lin_resp.s](lin_resp.s) | 78 | 282 | 495 | 1.58 | 0.40 |
| 10BASE-T link integrity, FLP decode: peer | [lp_rx.s](lp_rx.s) | 57 | 264 | 407 | 1.30 | 0.33 |
| 10BASE-T link pulses NLP / FLP: peer | [lp_tx.s](lp_tx.s) | 28 | 158 | 245 | 0.78 | 0.20 |
| Low Pin Count, I/O cycles: controller | [lpc.s](lpc.s) | 144 | 474 | 814 | 2.60 | 0.65 |
| SMPTE LTC: peer | [ltc_rx.s](ltc_rx.s) | 21 | 164 | 233 | 0.75 | 0.19 |
| SMPTE LTC: peer | [ltc_tx.s](ltc_tx.s) | 6 | 94 | 135 | 0.43 | 0.11 |
| Manchester: peer | [manchester.s](manchester.s) | 23 | 216 | 303 | 0.97 | 0.24 |
| SEGA Maple bus: controller | [maple.s](maple.s) | 138 | 369 | 681 | 2.18 | 0.54 |
| MDIO clause 22 + 45: controller | [mdio_ctrl.s](mdio_ctrl.s) | 48 | 186 | 313 | 1.00 | 0.25 |
| MDIO PHY / MMD emulator: target | [mdio_phy.s](mdio_phy.s) | 45 | 163 | 287 | 0.92 | 0.23 |
| Pulse meter: monitor | [meter.s](meter.s) | 7 | 91 | 137 | 0.44 | 0.11 |
| MII 10 Mb/s TX to a PHY chip: controller and 1 more | [mii_tx.s](mii_tx.s) | 80 | 317 | 520 | 1.66 | 0.42 |
| NEC IR receiver: peer | [nec.s](nec.s) | 30 | 186 | 273 | 0.87 | 0.22 |
| 1-Wire: controller | [onewire.s](onewire.s) | 56 | 257 | 403 | 1.29 | 0.32 |
| 1-Wire scripted device: target | [onewire_dev.s](onewire_dev.s) | 30 | 202 | 291 | 0.93 | 0.23 |
| PPM generate: controller | [ppm.s](ppm.s) | 8 | 86 | 131 | 0.42 | 0.10 |
| PS/2 keyboard / mouse side: target | [ps2_dev.s](ps2_dev.s) | 70 | 298 | 469 | 1.50 | 0.38 |
| PS/2: controller | [ps2_host.s](ps2_host.s) | 57 | 296 | 441 | 1.41 | 0.35 |
| PSI5: peer | [psi5_rx.s](psi5_rx.s) | 37 | 188 | 289 | 0.92 | 0.23 |
| PSI5: peer | [psi5_tx.s](psi5_tx.s) | 25 | 124 | 203 | 0.65 | 0.16 |
| PWM / servo: controller | [pwm.s](pwm.s) | 19 | 115 | 187 | 0.60 | 0.15 |
| Qi power receiver backchannel: peer | [qi.s](qi.s) | 85 | 344 | 555 | 1.78 | 0.44 |
| Quad SPI flash read 6Bh: controller | [qspi_smp.s](qspi_smp.s) | 24 | 261 | 341 | 1.09 | 0.27 |
| Quadrature encoder decode: peer | [quad.s](quad.s) | 39 | 179 | 289 | 0.92 | 0.23 |
| Quadrature encoder generate: peer | [quad_gen.s](quad_gen.s) | 21 | 107 | 185 | 0.59 | 0.15 |
| SD card in SPI mode: controller | [sd_spi.s](sd_spi.s) | 143 | 424 | 743 | 2.38 | 0.59 |
| SENT: peer | [sent_rx.s](sent_rx.s) | 77 | 268 | 449 | 1.44 | 0.36 |
| SENT: peer | [sent_tx.s](sent_tx.s) | 58 | 218 | 363 | 1.16 | 0.29 |
| S/PDIF: peer | [spdif_rx.s](spdif_rx.s) | 38 | 162 | 265 | 0.85 | 0.21 |
| S/PDIF: peer | [spdif_tx.s](spdif_tx.s) | 34 | 174 | 272 | 0.87 | 0.22 |
| SPI 3-wire target; National Microwire device: target | [spi_3wt.s](spi_3wt.s) | 44 | 213 | 335 | 1.07 | 0.27 |
| SPI daisy-chain device: target | [spi_chain.s](spi_chain.s) | 22 | 153 | 231 | 0.74 | 0.18 |
| SPI: controller and 1 more | [spi_ctrl.s](spi_ctrl.s) | 18 | 146 | 215 | 0.69 | 0.17 |
| SPI dual read, second data line: controller | [spi_dsmp.s](spi_dsmp.s) | 5 | 99 | 141 | 0.45 | 0.11 |
| SPI serial flash personality: target | [spi_flash.s](spi_flash.s) | 192 | 554 | 967 | 3.09 | 0.77 |
| SPI 3-wire; dual read with spi_dsmp: controller | [spi_hd.s](spi_hd.s) | 30 | 170 | 263 | 0.84 | 0.21 |
| SPI, both data lines: monitor | [spi_mon.s](spi_mon.s) | 14 | 185 | 245 | 0.78 | 0.20 |
| Microwire: 93C46 EEPROM and National frame: controller | [spi_mw.s](spi_mw.s) | 58 | 230 | 379 | 1.21 | 0.30 |
| Microwire 93C46 EEPROM emulation: target | [spi_mwt.s](spi_mwt.s) | 104 | 334 | 571 | 1.83 | 0.46 |
| TI SSI: controller | [spi_ssi.s](spi_ssi.s) | 34 | 174 | 275 | 0.88 | 0.22 |
| TI SSI: target | [spi_ssit.s](spi_ssit.s) | 18 | 109 | 179 | 0.57 | 0.14 |
| SPI register device: target | [spi_tgt.s](spi_tgt.s) | 20 | 145 | 219 | 0.70 | 0.18 |
| SPI 24 / 32-bit word: target | [spi_wtgt.s](spi_wtgt.s) | 29 | 171 | 263 | 0.84 | 0.21 |
| SpaceWire bit receiver: peer | [spw_rx.s](spw_rx.s) | 4 | 89 | 129 | 0.41 | 0.10 |
| SpaceWire burst: peer | [spw_tx.s](spw_tx.s) | 8 | 118 | 165 | 0.53 | 0.13 |
| SSI and BiSS-C encoder: controller | [ssi.s](ssi.s) | 69 | 240 | 407 | 1.30 | 0.33 |
| SSI / BiSS-C encoder emulator: target | [ssi_enc.s](ssi_enc.s) | 18 | 170 | 235 | 0.75 | 0.19 |
| Step / direction pulses: controller | [stepdir.s](stepdir.s) | 35 | 172 | 273 | 0.87 | 0.22 |
| SWD DP emulator, v1 and v2 multidrop: target | [swd_dp.s](swd_dp.s) | 227 | 532 | 1027 | 3.29 | 0.82 |
| SWD: controller | [swd_host.s](swd_host.s) | 68 | 226 | 393 | 1.26 | 0.31 |
| SWIM: controller | [swim.s](swim.s) | 151 | 396 | 727 | 2.33 | 0.58 |
| SWO trace, Manchester: peer | [swo_man.s](swo_man.s) | 6 | 129 | 173 | 0.55 | 0.14 |
| TDM audio, 8 slots of 16 bits: controller, target | [tdm.s](tdm.s) | 59 | 272 | 435 | 1.39 | 0.35 |
| TM1637 display driver with keyscan: controller | [tm1637.s](tm1637.s) | 62 | 214 | 369 | 1.18 | 0.30 |
| UART RX with break by length: peer | [uart_brk.s](uart_brk.s) | 21 | 120 | 189 | 0.60 | 0.15 |
| Framed UART TX: RS-485, LIN controller, DMX512, Modbus RTU presets: controller | [uart_frm.s](uart_frm.s) | 29 | 156 | 245 | 0.78 | 0.20 |
| UART RX with gap timing: peer and 1 more | [uart_gap.s](uart_gap.s) | 21 | 168 | 237 | 0.76 | 0.19 |
| Half-duplex single-wire UART, collision detect: peer | [uart_hd.s](uart_hd.s) | 55 | 232 | 371 | 1.19 | 0.30 |
| UART RX, 3-sample majority + noise flag: peer | [uart_maj.s](uart_maj.s) | 34 | 178 | 273 | 0.87 | 0.22 |
| 9-bit multidrop RX, own-address match: target | [uart_md.s](uart_md.s) | 24 | 142 | 217 | 0.69 | 0.17 |
| UART, both directions: monitor | [uart_mon.s](uart_mon.s) | 12 | 154 | 205 | 0.66 | 0.16 |
| UART: peer and 2 more | [uart_rx.s](uart_rx.s) | 8 | 94 | 137 | 0.44 | 0.11 |
| UART: peer and 2 more | [uart_tx.s](uart_tx.s) | 8 | 90 | 135 | 0.43 | 0.11 |
| USB low speed, one directly attached device: controller | [usb_hc.s](usb_hc.s) | 158 | 627 | 982 | 3.14 | 0.79 |
| USB 2.0 low speed: target | [usb_ls.s](usb_ls.s) | 147 | 621 | 956 | 3.06 | 0.76 |
| USB low speed sniffer: monitor | [usb_sniff.s](usb_sniff.s) | 74 | 330 | 506 | 1.62 | 0.40 |
| Wiegand: peer | [wiegand_rx.s](wiegand_rx.s) | 45 | 200 | 317 | 1.01 | 0.25 |
| Wiegand: peer | [wiegand_tx.s](wiegand_tx.s) | 19 | 152 | 221 | 0.71 | 0.18 |
| WS2812 LED stream: controller and 1 more | [ws2812.s](ws2812.s) | 9 | 79 | 131 | 0.42 | 0.10 |
