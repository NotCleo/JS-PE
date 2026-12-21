# Diagram plan

Scope: every row of docs/PROGRAMS_BY_PROTOCOL.md (131 rows, 16 families) and every verification method in docs/VERIFICATION.md. Rules: .claude/skills/numbered-flow-diagram/SKILL.md, D546.

- One protocol diagram per (protocol, role) whose pads, engines or data path differ from a drawn one. Peer TX and RX programs that run together on E0 and E1 share one diagram, as `uart` and `manchester` do. Pairs that cannot share a chip (SENT: one shared LFSR; S/PDIF TX: solo slot map) get one diagram each.
- A preset or option that reuses a base program on the same pads gets no diagram. Its row reads "→ base" in the diagram column, with the option values; DIAGRAMS.md prints these rows as the preset index under Protocols.
- Source columns: P# = row number in docs/PROGRAMS.md section 2; family = section of PROGRAMS_BY_PROTOCOL.md. Pads come from PROGRAMS.md and the program header; external parts from PINS.md 3 and 5. Values marked "header" are read from the program header when the diagram is drawn.
- Status: 14 protocol diagrams drawn (zip), 88 to draw, 13 index rows; 26 verification diagrams to draw. That is 114 new diagrams, 23 batches of up to 5.

## Protocol diagrams

| Diagram | Programs | Engines | Pads | External parts | Host script | Source rows |
|---|---|---|---|---|---|---|
| uart (drawn) | uart_tx.s, uart_rx.s | E0 TX, E1 RX | TXD uo_out[0], RXD ui_in[7]; CTS ui_in[2], RTS uo_out[1] | none | uart.py | UART; P#1, 2 |
| → uart: MIDI | uart_tx.s + uart_rx.s, BAUD=31250 | E0, E1 | as uart | none in the repo | lib uart_layers.py | UART |
| → uart: SWO NRZ | uart_rx.s unchanged | E1 | SWO on RXD ui_in[7] | none | lib debug.py | Debug |
| → uart: Futaba S.BUS | uart_tx.s `SBUS_TX` + uart_gap.s `SBUS_RX` | E0, E1 | TXD uo_out[0], RXD ui_in[7] | inverter: header | lib f12_layers.py | UART; P#94 |
| uart_echo | fpga/programs/uart_echo.s | E1 RX → ring → E0 TX | RXD ui_in[7], TXD uo_out[0] | none (FPGA ROM demo) | FPGA ROM image 0 | UART |
| autobaud | autobaud.s | E1 | RXD ui_in[7] | none | lib measure.py | UART; P#20 |
| uart_mon | uart_mon.s | E0 line A, E1 line B | ui_in[7], ui_in[6], inputs only | none | uart_monitor.yaml | UART; P#16 |
| uart_frm | uart_frm.s | E0 | TXD uo_out[0], DE uo_out[1] | RS-485 transceiver: header | lib uart_layers.py | UART; P#40 |
| → uart_frm: LIN controller | uart_frm.s BAUD=19200 (BRK 13, MAB 1) | E0 | as uart_frm | LIN transceiver: header | lib uart_layers.py | UART |
| → uart_frm + uart_brk: DMX512 | uart_frm.s BAUD=250000 STOP2=1 MAB=3; uart_brk.s BAUD=250000 | E0, E1 | TXD uo_out[0], DE uo_out[1], RXD ui_in[7] | RS-485 transceiver | lib uart_layers.py | UART |
| → uart_frm + uart_gap: Modbus RTU | uart_frm.s CRC=1 PARITY=1 GAP=39; uart_gap.s MODBUS=1 | E0, E1 | as DMX512 | RS-485 transceiver | lib uart_layers.py | UART |
| → uart_frm + uart_gap: Profibus-DP | uart_frm.s `pb_tx_defs` (PARITY=1, LEAD); uart_gap.s `pb_rx_defs` (MODBUS=1) | E0, E1 | as DMX512 | RS-485 transceiver | lib f11_layers.py | UART; P#84 |
| uart_gap | uart_gap.s | E1 | RXD ui_in[7] | none | lib uart_layers.py | UART; P#41 |
| uart_brk | uart_brk.s | E1 | RXD ui_in[7] | none | lib uart_layers.py | UART; P#42 |
| uart_md | uart_md.s | E1 | RXD ui_in[7] | none | none | UART; P#43 |
| uart_maj | uart_maj.s | E1 + flag G6 | RXD ui_in[7] | none | none | UART; P#44 |
| uart_hd | uart_hd.s | E0 | one wire uio[4] (PIN2: uio[7]) | pull-up if OD=1: header | lib uart_layers.py | UART; P#45 |
| → uart_hd: SDI-12 | uart_hd.s BAUD=1200 DBITS=7 PARITY=1 INV=1 OD=0 MARKB=10 | E0 | as uart_hd | header | lib uart_layers.py | UART |
| → uart_hd: UPDI | uart_hd.s `updi_defs` (PARITY=1 STOP2=1 BRKU) | E0 | uio[4] od (second instance uio[7]) | header | lib f11_layers.py | UART; P#85 |
| irda | irda_tx.s, irda_rx.s | E0 TX, E1 RX + G7 | uo_out[0], ui_in[7] | IrDA transceiver: header | none | UART; P#46 |
| lin_resp | lin_resp.s | E1 | TXD uo_out[0], RXD ui_in[7] | LIN transceiver: header | lib uart_layers.py | UART; P#47 |
| iso7816 | iso7816.s | E0 | I/O uio[4] od | pull-up: header | lib uart_layers.py | UART; P#48 |
| spi_ctrl (drawn) | spi_ctrl.s | E0 | SCK uio[3], CS uio[0], MOSI uio[1], MISO uio[2] | none | spi.py | SPI; P#3 |
| → spi_ctrl: MAX7219 | spi_ctrl.s WL=16 SMP=4 | E0 | as spi_ctrl | 5 V level: header | lib f11_layers.py | SPI; P#80 |
| spi_tgt (drawn) | spi_tgt.s | E0 + table | as spi_ctrl, MISO released while CS high | none | spi.py | SPI; P#4 |
| spi_mon | spi_mon.s | E0 MOSI, E1 MISO | SCK, CS, MOSI, MISO inputs only | none | lib monitor.py | SPI; P#14 |
| spi_hd | spi_hd.s (+ spi_dsmp.s for DUAL=1) | E0, E1 + G2, G3 | SCK uio[3], CS uio[0], IO0 uio[1], IO1 uio[2] | none | lib spi_layers.py | SPI; P#53, 62 |
| spi_3wt | spi_3wt.s | E0 + NREG data | SCK uio[3], CS uio[0], SDIO uio[1] (NSM=1: DO uio[2]) | none | none | SPI; P#54 |
| spi_mw | spi_mw.s | E0 | SK uio[3], CS uio[0], DI uio[1], DO uio[2] | none | lib spi_layers.py | SPI; P#55 |
| spi_mwt | spi_mwt.s | E0 + G4 + NW data | SK, CS, DO uio[2], DI uio[1] | none | lib spi_layers.py | SPI; P#56 |
| spi_ssi | spi_ssi.s | E0 | SCK uio[3], FS uio[0], TXD uio[1], RXD uio[2] | none | lib spi_layers.py | SPI; P#57 |
| spi_ssit | spi_ssit.s | E0 | SCK, FS, RXD uio[1], TXD uio[2] | none | lib spi_layers.py | SPI; P#58 |
| spi_chain | spi_chain.s | E0 | SCK, CS, DIN uio[1], DOUT uio[2] | none | none | SPI; P#60 |
| spi_wtgt | spi_wtgt.s | E0 | SCK, CS, MISO uio[2], MOSI uio[1] | none | lib spi_layers.py | SPI; P#61 |
| spi_flash | spi_flash.s | E0 bus, E1 writer + G0–G3, memory | SCK, CS, MOSI/IO0, MISO/IO1 | none | lib spi_layers.py | SPI; P#63 |
| qspi | qspi_smp.s + spi_hd.s DUAL=1 | E0 spi_hd, E1–E3 | SCK, CS, IO0..3 uio[1], uio[2], uio[4], uio[5] | none | lib f12_layers.py | SPI; P#97 |
| sd_spi | sd_spi.s | E0 | SCK, CS, MOSI, MISO | SD socket: header | lib f11_layers.py | SPI; P#87 |
| i2c_ctrl (drawn) | i2c_ctrl.s | E0 | SCL uio[6] od, SDA uio[5] od | 2 × 4.7 kΩ | i2c.py | I2C; P#5 |
| i2c_tgt (drawn) | i2c_tgt.s | E0 | as i2c_ctrl | 2 × 4.7 kΩ | i2c.py | I2C; P#6 |
| i2c_mon | i2c_mon.s | E0 | SCL, SDA inputs only | none | lib monitor.py | I2C; P#15 |
| i2c_mc | i2c_mc.s + i2c_busw.s | E0 + E3 watcher, G4, G5 | SCL, SDA od (E3 reads) | 2 × 4.7 kΩ | lib i2c_layers.py | I2C; P#49 |
| i2c_pec | i2c_pec.s | E0, shared LFSR | SCL, SDA od | 2 × 4.7 kΩ | lib i2c_layers.py | I2C; P#50 |
| i2c_eeprom | i2c_eeprom.s | E0 + SIZE + PAGE data | SCL, SDA od | 2 × 4.7 kΩ | lib i2c_layers.py | I2C; P#51 |
| i2c_regs | i2c_regs.s | E0 + NREG data | SCL, SDA od | 2 × 4.7 kΩ | lib i2c_layers.py | I2C; P#52 |
| bridge_uart_spi | bridge_uart_spi.s | E1 UART RX → ring 480–511 → E0 SPI | RXD ui_in[7], SCK, CS, MOSI | none | bridge.py | Bridges; P#11 |
| bridge_i2c_uart | bridge_i2c_uart.s | E0 I2C → mailbox 479 → E1 UART TX | SCL, SDA od, TXD uo_out[0] | 2 × 4.7 kΩ | bridge.py | Bridges; P#12 |
| usb_ls (drawn) | usb_ls.s | E0 TX, E1 RX, memory | D+ uio[4], D− uio[5], pull-up uio[6] | connector, resistors | usb_hid.py | USB; P#10 |
| usb_hc | usb_hc.s | E0 TX, E1 RX, 10-word buffer | D+ uio[4], D− uio[5] | header | none | USB; P#36 |
| usb_sniff | usb_sniff.s | E0 | D+, D− inputs only | none | none | USB; P#35 |
| eth_tx (drawn) | eth_tx.s | E0 + feeder | TXP uio[0], TXN uio[1] | RJ45, magnetics, line driver | eth_arp.py (ISS only) | Ethernet; P#99 |
| → eth_tx: gratuitous ARP, UDP | eth_tx.s or mii_tx.s + host layer | as the TX program | as the TX program | as the TX program | eth_arp.py | Ethernet; P#98 |
| eth_rx (drawn) | jspe_eth_rx (RTL block) | none | RXD uio[2] | line receiver | eth_arp.py (ISS only) | Ethernet |
| link_pulses | lp_tx.s, lp_rx.s | E0 TX, E1 RX | TXP uio[0], TXN uio[1]; RXD uio[2], LED uio[3] | as eth_tx / eth_rx | lib eth.py | Ethernet; P#29, 30 |
| mii_tx | mii_tx.s | E0, E1, memory (2 × NW) | TX_CLK uio[7] in, TXD0..3 uio[0..3], TX_EN uio[6] | PHY chip | lib eth.py | Ethernet; P#34 |
| crc32 | crc32.s | E0, shared LFSR, no pad | none | none | lib eth.py | Ethernet; P#31 |
| mdio_ctrl (drawn) | mdio_ctrl.s | E0 | MDC uio[4], MDIO uio[5] | MDIO pull-up | lib eth.py | Ethernet; P#32 |
| mdio_phy | mdio_phy.s | E0 + 33-word box | MDC uio[4] in, MDIO uio[5] | MDIO pull-up | lib eth.py | Ethernet; P#33 |
| can (drawn) | can2b.s XCVR=1 | E0 TX, E1 RX | TXD uio[4], RXD ui_in[6] | transceiver, 120 Ω | can.py | CAN; P#37 |
| → can: legacy can.s | can.s (superseded by can2b.s) | E_RX, E_TX | bus uio[4] od (bench build in the can Note) | 2.2 kΩ pull-up | can.py (ISS only) | CAN; P#9 |
| can_listen | can2b.s LISTEN=1 (FD=1: FD monitor) | E1 only, no pad | bus input only | transceiver | lib canfd.py | CAN; P#37 |
| jtag_ctrl (drawn) | jtag_ctrl.s | E0 | TCK, TMS, TDI, TDO uio[3,0,1,2] | none | lib debug.py | Debug; P#21 |
| jtag_tap | jtag_tap.s | E0 per TAP | TCK, TMS, TDI, TRST in; TDO uio[2] | none | none | Debug; P#22 |
| swd_host (drawn) | swd_host.s | E0 | SWCLK uio[3], SWDIO uio[1] | SWDIO pull-up | lib debug.py | Debug; P#23 |
| swd_dp | swd_dp.s | E0 per DP + 5-word box | SWCLK uio[3] in, SWDIO uio[1] | header | lib debug.py | Debug; P#24 |
| swo_man | swo_man.s | E1 | SWO ui_in[7] | none | none | Debug; P#28 |
| swim | swim.s | E0 | SWIM uio[4] od | pull-up: header | lib f11_layers.py | Debug; P#86 |
| ps2_dev | ps2_dev.s | E0 | CLK uio[6], DATA uio[5] od | pull-ups: header | lib ps2.py | PS/2; P#26 |
| ps2_host | ps2_host.s | E0 | CLK uio[6], DATA uio[5] od | pull-ups: header | lib ps2.py | PS/2; P#27 |
| manchester (drawn) | manchester.s | E0 TX, E1 RX | TX uo_out[3], RX ui_in[4] | jumper | manchester.py | Manchester; P#8 |
| dman | dman_tx.s, dman_rx.s | E0 TX, E1 RX | out uo_out[6], in ui_in[6] | none | lib f12_layers.py | Manchester; P#100, 101 |
| meter | meter.s | E0 | ui_in[0] in | none | meter.yaml | Measurement; P#17 |
| freq | freq.s | E0 | ui_in[0] in | none | lib measure.py | Measurement; P#18 |
| nec | nec.s | E0 | ui_in[0] in | IR receiver module (Pmod) | lib measure.py | Measurement; P#19 |
| ws2812 (drawn) | ws2812.s | E0 | DOUT uo_out[2] | 74AHCT1G125, 330 Ω, 5 V | ws2812.py | LED; P#7 |
| → ws2812: SK6812 | ws2812.s QUAD=1 | E0 | as ws2812 | as ws2812 | none | LED; P#67 |
| apa102 | apa102.s | E0 | CKI uo_out[6], DI uo_out[7] | 74AHCT buffer at 5 V | lib extras_layers.py | LED; P#68 |
| dshot | dshot.s | E0 | uo_out[6] | 74AHCT buffer | lib extras_layers.py | Motor; P#66 |
| pwm | pwm.s | E0 | uo_out[6] | 74AHCT buffer for 5 V servos | FPGA ROM demo PWM | Motor; P#71 |
| ppm | ppm.s | E0 | uo_out[6] | 74AHCT buffer | lib extras_layers.py | Motor; P#71 |
| quad | quad.s, quad_gen.s | decode E0, generate E0 (separate builds: header) | in ui_in[5], ui_in[6]; out uo_out[7:6] | divider on 5 V inputs | lib extras_layers.py | Motor; P#71 |
| stepdir | stepdir.s | E0 | STEP uo_out[6], DIR uo_out[7], ESTOP ui_in[6] | header | lib f11_layers.py | Motor; P#81 |
| ir | ir_tx.s, ir_rx.s | E0 TX, E0 RX (separate builds: header) | uo_out[6]; ui_in[6] | IR LED + transistor; receiver module | lib extras_layers.py | Pulse; P#69, 70 |
| hcsr04 | hcsr04.s | E0 | TRIG uo_out[6], ECHO ui_in[6] | divider on 5 V ECHO | lib extras_layers.py | Pulse; P#72 |
| hcsr04_dev | hcsr04_dev.s | E1 | TRIG ui_in[5], ECHO uo_out[7] | none | lib extras_layers.py | Pulse; P#72 |
| onewire | onewire.s | E0 | DQ uio[4] od | 4.7 kΩ | lib extras_layers.py | Sensors; P#64 |
| onewire_dev | onewire_dev.s | E1 | DQ uio[7] od | 4.7 kΩ | none | Sensors; P#64 |
| dht | dht.s | E0 | DATA uio[4] od | 4.7 kΩ | lib extras_layers.py | Sensors; P#65 |
| dht_dev | dht_dev.s | E1 | DATA uio[7] od | 4.7 kΩ | lib extras_layers.py | Sensors; P#65 |
| hx711 | hx711.s | E0 | SCK uo_out[6], DOUT ui_in[6] | none | lib f11_layers.py | Sensors; P#78 |
| hx711_dev | hx711_dev.s | E0 or E1: header | SCK ui_in[5], DOUT uo_out[7] | none | lib f11_layers.py | Sensors; P#78 |
| ssi | ssi.s | E0 | MA uo_out[6], SLO ui_in[6] | RS-422 driver: header | lib f11_layers.py | Sensors; P#83 |
| ssi_enc | ssi_enc.s | header | MA ui_in[5], SLO uo_out[7] | header | lib f11_layers.py | Sensors; P#83 |
| sent_rx | sent_rx.s | E0 or E1: header, shared LFSR | RX ui_in[6] | divider on 5 V | lib extras_layers.py | Sensors; P#75 |
| sent_tx | sent_tx.s | header, shared LFSR | TX uo_out[6] | 74AHCT buffer | lib extras_layers.py | Sensors; P#75 |
| psi5 | psi5_tx.s, psi5_rx.s | E0 TX, E1 RX | out uo_out[6], sync ui_in[6]; in ui_in[6] (pad clash: header) | current interface: header | lib f12_layers.py | Sensors; P#92, 93 |
| wiegand | wiegand_tx.s, wiegand_rx.s | E0 TX, E1 RX | D0/D1 out uo_out[7:6], in ui_in[6:5] | open-collector buffer, divider | lib extras_layers.py | Sensors; P#76 |
| dali | dali.s | E0 | TX uo_out[6], RX ui_in[6] | opto DALI interface, bus supply | lib extras_layers.py | Buses; P#73 |
| dali_gear | dali_gear.s | E1 | TX uo_out[7], RX ui_in[5] | as dali | lib extras_layers.py | Buses; P#73 |
| cec_init | cec_init.s | E0 | CEC uio[4] od | 27 kΩ, series protection | lib extras_layers.py | Buses; P#74 |
| cec_fol | cec_fol.s | E1 | CEC uio[7] od | as cec_init | lib extras_layers.py | Buses; P#74 |
| j1850_vpw | j1850_vpw.s | E0 TX, E1 RX | TXD uo_out[6], RXD ui_in[6] | transceiver (external) | lib f11_layers.py | Buses; P#88 |
| j1850_pwm | j1850_pwm.s | E0 TX, E1 RX | TXD uo_out[6], RXD ui_in[6] | transceiver (external) | lib f11_layers.py | Buses; P#89 |
| i2s | i2s.s | E0 | BCLK uo_out[6], WS uo_out[7], SD uo_out[3], SDIN ui_in[6] | I2S DAC / ADC module | lib extras_layers.py | Buses; P#77 |
| spdif_tx | spdif_tx.s | E0, solo slot map | uo_out[6] | header | lib f11_layers.py | Buses; P#82 |
| spdif_rx | spdif_rx.s | E1 | ui_in[6] | header | lib f12_layers.py | Buses; P#104 |
| tm1637 | tm1637.s | E0 | CLK uo_out[6], DIO uio[4] od | header | lib f11_layers.py | Buses; P#80 |
| irig | irig_tx.s, irig_rx.s | E0 TX, E1 RX | out uo_out[6], PPS ui_in[7]; in ui_in[6], 1PPS uo_out[7] | none | lib f12_layers.py | Buses; P#90, 91 |
| ltc | ltc_tx.s, ltc_rx.s | E0 TX, E1 RX | out uo_out[6]; in ui_in[6] | none | lib f12_layers.py | Buses; P#102, 103 |
| spacewire | spw_tx.s, spw_rx.s | E0 TX, E1 RX | D uo_out[6], S uo_out[7]; D ui_in[6], S ui_in[5] | LVDS: header | lib f12_layers.py | Buses; P#95, 96 |
| fault_injection | -D FAULTS=1 of uart_tx, i2c_tgt, spi_tgt, can | as base + fault word at FAULT_W + engine | as the base programs | as the base programs | fault_campaign_uart.yaml | Fault; P#13 |
| tdm | tdm.s | E0 TX (master), E1 RX (slave) | TX BCLK uo_out[6], FS uo_out[7], SD uo_out[3]; RX ui_in[4..6] | none | lib trial_layers.py | Trial; P#105 |
| lpc | lpc.s | E0 LAD, E1 LCLK + LFRAME#; E2, E3 stopped | LAD uio[0..3], LCLK uio[4], LFRAME# uio[5] | pull-ups on LAD | lib trial_layers.py | Trial; P#106 |
| em4100 | em4100.s | E0 tag, E1 reader, buffer | tag uo_out[6], reader ui_in[5] | none (digital data line) | lib trial_layers.py | Trial; P#107 |
| qi | qi.s | E0 TX, E1 RX | TX uo_out[6], RX ui_in[5] | none (backchannel logic only) | lib trial_layers.py | Trial; P#108 |
| maple | maple.s | E0 | SDCKA uio[6], SDCKB uio[7] | pull-ups | lib trial_layers.py | Trial; P#109 |

## Verification diagrams (04_verification/, left-to-right pipeline, gen/verif.py `pipeline()`)

| Diagram | Method | Tools | Sources |
|---|---|---|---|
| v01_lint | Lint and structure | verilator --lint-only -Wall, yosys check -assert | VERIFICATION.md 2 |
| v02_isa_source | ISA single source | isa.yaml, gen_isa.py, jspe_asm.py, jspe_iss.py, src/jspe_isa.vh, --check | VERIFICATION.md 2, ISA_REFERENCE.md |
| v03_iss_tests | ISS and toolchain tests | pytest, jspe_asm.py → .bin → jspe_iss.py → bus models | VERIFICATION.md 2, sw/tests/models.py |
| v04_bounds | Static arming bound vs ISS sweep | test_bounds.py T5, test_sweep.py | VERIFICATION.md 2, ISA_REFERENCE.md 8 |
| v05_block_tests | RTL block tests | cocotb, Icarus | test/unit |
| v06_engine_lockstep | One engine RTL vs ISS, clock by clock | cocotb, Icarus, jspe_iss.py | test/unit/jspe_engine/test_jspe_engine.py |
| v07_system_lockstep | Whole chip through the pads | cocotb, host link model, bus models, ISS | test/, VERIFICATION.md 2 |
| v08_random | Random full chip and RND2 traffic | test.py test_random_system_vs_iss, test_rnd.py | VERIFICATION.md 2, full.yaml |
| v09_coverage | Coverage | make cov, Verilator line / branch / expression / toggle, formal covers | COVERAGE.md |
| v10_formal | Formal per block | SymbiYosys, k-induction, covers | formal/RESULTS.md, VERIFICATION.md 3 |
| v11_mutation | Mutation | make mutate | MUTATION.md |
| v12_gate_level | Gate-level simulation | cocotb on the signed-off netlist | VERIFICATION.md 8, gls_func_pass_fail.rpt |
| v13_sdf | SDF timing simulation, slow corner | SDF_SIM.md tools | SDF_SIM.md |
| v14_neteq | Netlist equivalence, macro black-boxed | NETLIST_EQUIV.md tools | NETLIST_EQUIV.md |
| v15_signoff | STA, DRC, LVS, antenna, TT precheck | LibreLane (version from VERIFICATION.md 4), OpenROAD, KLayout, Magic, Netgen | VERIFICATION.md 4 |
| v16_power | Power from GL workloads, IR drop | POWER.md, IR_DROP.md tools | POWER.md, IR_DROP.md |
| v17_margin | Timing margin sweep | make margin | MARGIN.md |
| v18_sigrok | Sigrok cross-check | libsigrokdecode | SIGROK.md |
| v19a_openocd | Interop: OpenOCD over JTAG and SWD | OpenOCD, bridge script | INTEROP.md |
| v19b_usbip | Interop: USB/IP enumeration | vhci-hcd, usbip, lsusb | INTEROP.md |
| v19c_arp_tap | Interop: ARP over a TAP device | TAP, arping | INTEROP.md |
| v20_pio_model | PIO host link model | pico-examples, rp2040-pio-emulator, scripts/pio_check_*.py | HOST_INTERFACE.md 8 |
| v21_scenario | Scenario runner | host/scenario.py: YAML → conflict check → ISS / RTL / board plan | HOST_INTERFACE.md 10 |
| v22_trial | Flexibility trial | drand draw, new_protocol.py, ISS, RTL, sigrok, GL | FLEXIBILITY_TRIAL.md |
| v23_fpga | FPGA board run, Arty S7-25 | ROM images, PC mode, logic analyzer | FPGA_MANUAL_ARTY_S7.md |
| v24_overview | Methods 1–23 on spec → ISA → ISS → RTL → netlist → layout → FPGA | all | VERIFICATION.md 1, 7, 9 |
