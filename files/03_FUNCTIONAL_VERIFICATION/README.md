# 03 Functional verification (RTL)

[Root README](../../README.md) · [files/](../README.md) · previous: [02_RTL_LINT](../02_RTL_LINT/README.md) · next: [04_FORMAL_VERIFICATION](../04_FORMAL_VERIFICATION/README.md)

Shows that the RTL does what the specifications and the simulator say; these come from the test, verify, full and interop workflows, not the GDS run.

**Tool:** Icarus Verilog + cocotb; pytest; sigrok; OpenOCD, USB/IP and Linux ARP interop

| file | what it is | in repo or link | size |
|---|---|---|---|
| `COCOTB/` | RTL system and block tests | in repo: [COCOTB/README.md](COCOTB/README.md) | – |
| `COVERAGE/` | coverage results | in repo: [COVERAGE/README.md](COVERAGE/README.md) | – |
| `SV_TB/` | testbench top | in repo: [SV_TB/README.md](SV_TB/README.md) | – |
| `WAVEFORMS/` | waveform policy | in repo: [WAVEFORMS/README.md](WAVEFORMS/README.md) | – |
| `sw/jspe_iss.py` | cycle-accurate instruction set simulator (golden model) | in repo: [sw/jspe_iss.py](../../sw/jspe_iss.py) | 62.1 kB |
| `sw/jspe_asm.py` | assembler | in repo: [sw/jspe_asm.py](../../sw/jspe_asm.py) | 44.0 kB |
| `test/Makefile` | simulation build, run by `make test` | in repo: [test/Makefile](../../test/Makefile) | 4.7 kB |
| `test/interop_arp_rtl.py` | Linux ARP against the RTL over a TAP device | in repo: [test/interop_arp_rtl.py](../../test/interop_arp_rtl.py) | 8.5 kB |
| `test/interop_openocd.py` | OpenOCD as the JTAG / SWD host | in repo: [test/interop_openocd.py](../../test/interop_openocd.py) | 10.5 kB |
| `test/interop_usbip.py` | USB/IP export of the USB device on the simulator | in repo: [test/interop_usbip.py](../../test/interop_usbip.py) | 6.2 kB |
| `test/interop_usbip_rtl.py` | the same export with the RTL simulation | in repo: [test/interop_usbip_rtl.py](../../test/interop_usbip_rtl.py) | 3.0 kB |
| `test/sigrok_hook.py` | records pad traces for sigrok decoding | in repo: [test/sigrok_hook.py](../../test/sigrok_hook.py) | 5.1 kB |
| `test/requirements.txt` | Python packages of the tests | in repo: [test/requirements.txt](../../test/requirements.txt) | 99 B |
| `scripts/test_summary.py` | terse summary of a cocotb run | in repo: [scripts/test_summary.py](../../scripts/test_summary.py) | 1.9 kB |
| `scripts/full_summary.py` | test counts of the full workflow | in repo: [scripts/full_summary.py](../../scripts/full_summary.py) | 1.7 kB |
| `scripts/sigrok_run.py` | decodes recorded pads with sigrok, writes `docs/VERIFICATION.md` | in repo: [scripts/sigrok_run.py](../../scripts/sigrok_run.py) | 21.1 kB |
| `scripts/margin.py` | timing margin sweeps, writes `docs/VERIFICATION.md` | in repo: [scripts/margin.py](../../scripts/margin.py) | 23.6 kB |
| `scripts/mutate.py` | plants RTL mutants and checks that formal catches them | in repo: [scripts/mutate.py](../../scripts/mutate.py) | 4.9 kB |
| `.github/workflows/test.yaml` | CI workflow of the RTL tests | in repo: [.github/workflows/test.yaml](../../.github/workflows/test.yaml) | 3.6 kB |
| `.github/workflows/full.yaml` | CI workflow of the full regression | in repo: [.github/workflows/full.yaml](../../.github/workflows/full.yaml) | 9.7 kB |
| `.github/workflows/interop.yaml` | CI workflow of the interop tests | in repo: [.github/workflows/interop.yaml](../../.github/workflows/interop.yaml) | 5.1 kB |
| `docs/VERIFICATION.md` | verification method and results | in repo: [docs/VERIFICATION.md](../../docs/VERIFICATION.md) | 34.4 kB |
| `docs/LOG_INDEX.md` | CI run ids and counts | in repo: [docs/LOG_INDEX.md](../../docs/LOG_INDEX.md) | 21.6 kB |
| `docs/VERIFICATION.md` | sigrok decode results | in repo: [VERIFICATION 14](../../docs/VERIFICATION.md#14-sigrok-cross-check) | 9.0 kB |
| `docs/VERIFICATION.md` | interop results with third-party software | in repo: [VERIFICATION 15](../../docs/VERIFICATION.md#15-interoperability-with-outside-software) | 9.1 kB |
| `docs/VERIFICATION.md` | margin results | in repo: [VERIFICATION 16](../../docs/VERIFICATION.md#16-timing-margin) | 5.6 kB |
| `docs/VERIFICATION.md` | mutation results | in repo: [VERIFICATION 11](../../docs/VERIFICATION.md#11-mutation) | 2.2 kB |
| `sw/tests/conftest.py` | pytest configuration | in repo: [sw/tests/conftest.py](../../sw/tests/conftest.py) | 519 B |
| `sw/tests/eth_line.py` | 10BASE-T line decoder | in repo: [sw/tests/eth_line.py](../../sw/tests/eth_line.py) | 2.8 kB |
| `sw/tests/eth_probe_src.py` | Ethernet probe programs and line analysis | in repo: [sw/tests/eth_probe_src.py](../../sw/tests/eth_probe_src.py) | 3.0 kB |
| `sw/tests/eth_rx_model.py` | sample-level Ethernet RX decoder model | in repo: [sw/tests/eth_rx_model.py](../../sw/tests/eth_rx_model.py) | 3.3 kB |
| `sw/tests/eth_rx_stim.py` | 10BASE-T RX line stimulus and golden frames | in repo: [sw/tests/eth_rx_stim.py](../../sw/tests/eth_rx_stim.py) | 12.5 kB |
| `sw/tests/extras_models.py` | reference models of the extras family | in repo: [sw/tests/extras_models.py](../../sw/tests/extras_models.py) | 28.3 kB |
| `sw/tests/extras_sweep.py` | traffic for the extras programs in the sweeps | in repo: [sw/tests/extras_sweep.py](../../sw/tests/extras_sweep.py) | 14.9 kB |
| `sw/tests/f11_models.py` | reference models of family 11 | in repo: [sw/tests/f11_models.py](../../sw/tests/f11_models.py) | 46.2 kB |
| `sw/tests/f11_sweep.py` | traffic for the family 11 programs in the sweeps | in repo: [sw/tests/f11_sweep.py](../../sw/tests/f11_sweep.py) | 11.7 kB |
| `sw/tests/f12_models.py` | reference models of family 12 | in repo: [sw/tests/f12_models.py](../../sw/tests/f12_models.py) | 20.6 kB |
| `sw/tests/f12_sweep.py` | traffic for the family 12 programs in the sweeps | in repo: [sw/tests/f12_sweep.py](../../sw/tests/f12_sweep.py) | 7.7 kB |
| `sw/tests/fake_rp2.py` | fake MicroPython `rp2` / `machine` modules for host code | in repo: [sw/tests/fake_rp2.py](../../sw/tests/fake_rp2.py) | 21.6 kB |
| `sw/tests/harness.py` | shared test helpers: assemble, boot, drive pads | in repo: [sw/tests/harness.py](../../sw/tests/harness.py) | 7.1 kB |
| `sw/tests/models.py` | independent protocol models | in repo: [sw/tests/models.py](../../sw/tests/models.py) | 100.1 kB |
| `sw/tests/spi_models.py` | reference models of the SPI options | in repo: [sw/tests/spi_models.py](../../sw/tests/spi_models.py) | 29.1 kB |
| `sw/tests/test_backlog.py` | simulator test: software DMA, timer capture, bridges measured on the simulator | in repo: [sw/tests/test_backlog.py](../../sw/tests/test_backlog.py) | 14.2 kB |
| `sw/tests/test_blocks.py` | simulator test: shifter, timer, events, watchers, streams, pins | in repo: [sw/tests/test_blocks.py](../../sw/tests/test_blocks.py) | 20.8 kB |
| `sw/tests/test_bounds.py` | simulator test: assembler arming-time bound against the simulator | in repo: [sw/tests/test_bounds.py](../../sw/tests/test_bounds.py) | 12.9 kB |
| `sw/tests/test_bridge.py` | simulator test: on-chip bridges | in repo: [sw/tests/test_bridge.py](../../sw/tests/test_bridge.py) | 10.1 kB |
| `sw/tests/test_can.py` | simulator test: CAN against an independent node model | in repo: [sw/tests/test_can.py](../../sw/tests/test_can.py) | 16.6 kB |
| `sw/tests/test_can2b.py` | simulator test: CAN 2.0B program | in repo: [sw/tests/test_can2b.py](../../sw/tests/test_can2b.py) | 69.9 kB |
| `sw/tests/test_concurrent.py` | simulator test: CAN and UART on four engines at once | in repo: [sw/tests/test_concurrent.py](../../sw/tests/test_concurrent.py) | 4.7 kB |
| `sw/tests/test_crc32.py` | simulator test: CRC-32 program against zlib | in repo: [sw/tests/test_crc32.py](../../sw/tests/test_crc32.py) | 4.9 kB |
| `sw/tests/test_demo_board.py` | the demo-board UART echo script on a fake RP2350 | in repo: [sw/tests/test_demo_board.py](../../sw/tests/test_demo_board.py) | 3.0 kB |
| `sw/tests/test_doc_lint.py` | doc_lint stays green as trial tests are added | in repo: [sw/tests/test_doc_lint.py](../../sw/tests/test_doc_lint.py) | 2.3 kB |
| `sw/tests/test_ei1.py` | simulator test: seeded random fault campaigns | in repo: [sw/tests/test_ei1.py](../../sw/tests/test_ei1.py) | 5.4 kB |
| `sw/tests/test_eth.py` | simulator test: RMII / MII transmit probe | in repo: [sw/tests/test_eth.py](../../sw/tests/test_eth.py) | 13.0 kB |
| `sw/tests/test_eth_arp.py` | simulator test: ARP responder | in repo: [sw/tests/test_eth_arp.py](../../sw/tests/test_eth_arp.py) | 3.2 kB |
| `sw/tests/test_eth_probe.py` | simulator test: 10BASE-T probe without RTL changes | in repo: [sw/tests/test_eth_probe.py](../../sw/tests/test_eth_probe.py) | 7.1 kB |
| `sw/tests/test_eth_rx_host.py` | simulator test: host receive code `host/eth.py` | in repo: [sw/tests/test_eth_rx_host.py](../../sw/tests/test_eth_rx_host.py) | 5.4 kB |
| `sw/tests/test_eth_rx_iss.py` | simulator test: Ethernet RX block in the simulator | in repo: [sw/tests/test_eth_rx_iss.py](../../sw/tests/test_eth_rx_iss.py) | 5.0 kB |
| `sw/tests/test_eth_rx_model.py` | simulator test: Ethernet RX decoder choices on the sample model | in repo: [sw/tests/test_eth_rx_model.py](../../sw/tests/test_eth_rx_model.py) | 3.1 kB |
| `sw/tests/test_eth_rx_stim.py` | simulator test: self-check of the RX stimulus | in repo: [sw/tests/test_eth_rx_stim.py](../../sw/tests/test_eth_rx_stim.py) | 5.9 kB |
| `sw/tests/test_eth_tx.py` | simulator test: 10BASE-T transmit program | in repo: [sw/tests/test_eth_tx.py](../../sw/tests/test_eth_tx.py) | 5.8 kB |
| `sw/tests/test_extras_bus.py` | simulator test: DALI, CEC, SENT, Wiegand, I2S | in repo: [sw/tests/test_extras_bus.py](../../sw/tests/test_extras_bus.py) | 36.6 kB |
| `sw/tests/test_extras_meas.py` | simulator test: PWM, servo, PPM, quadrature, tachometer, HC-SR04 | in repo: [sw/tests/test_extras_meas.py](../../sw/tests/test_extras_meas.py) | 17.2 kB |
| `sw/tests/test_extras_pulse.py` | simulator test: DShot, SK6812, APA102, infrared | in repo: [sw/tests/test_extras_pulse.py](../../sw/tests/test_extras_pulse.py) | 13.9 kB |
| `sw/tests/test_extras_wire.py` | simulator test: 1-Wire and DHT22 | in repo: [sw/tests/test_extras_wire.py](../../sw/tests/test_extras_wire.py) | 15.7 kB |
| `sw/tests/test_f11_audio.py` | simulator test: S/PDIF transmitter | in repo: [sw/tests/test_f11_audio.py](../../sw/tests/test_f11_audio.py) | 7.8 kB |
| `sw/tests/test_f11_can.py` | simulator test: CAN with a transceiver model | in repo: [sw/tests/test_f11_can.py](../../sw/tests/test_f11_can.py) | 9.5 kB |
| `sw/tests/test_f11_display.py` | simulator test: TM1637 and MAX7219 | in repo: [sw/tests/test_f11_display.py](../../sw/tests/test_f11_display.py) | 4.5 kB |
| `sw/tests/test_f11_encoder.py` | simulator test: SSI and BiSS-C | in repo: [sw/tests/test_f11_encoder.py](../../sw/tests/test_f11_encoder.py) | 8.0 kB |
| `sw/tests/test_f11_j1850.py` | simulator test: J1850 VPW and PWM | in repo: [sw/tests/test_f11_j1850.py](../../sw/tests/test_f11_j1850.py) | 21.0 kB |
| `sw/tests/test_f11_motion.py` | simulator test: step / direction generator | in repo: [sw/tests/test_f11_motion.py](../../sw/tests/test_f11_motion.py) | 7.2 kB |
| `sw/tests/test_f11_profibus.py` | simulator test: Profibus-DP UART layer | in repo: [sw/tests/test_f11_profibus.py](../../sw/tests/test_f11_profibus.py) | 7.3 kB |
| `sw/tests/test_f11_sd.py` | simulator test: SD card in SPI mode | in repo: [sw/tests/test_f11_sd.py](../../sw/tests/test_f11_sd.py) | 6.9 kB |
| `sw/tests/test_f11_sensor.py` | simulator test: HX711 | in repo: [sw/tests/test_f11_sensor.py](../../sw/tests/test_f11_sensor.py) | 5.4 kB |
| `sw/tests/test_f11_swim.py` | simulator test: SWIM host | in repo: [sw/tests/test_f11_swim.py](../../sw/tests/test_f11_swim.py) | 6.3 kB |
| `sw/tests/test_f11_updi.py` | simulator test: UPDI | in repo: [sw/tests/test_f11_updi.py](../../sw/tests/test_f11_updi.py) | 6.1 kB |
| `sw/tests/test_f12_dman.py` | differential Manchester TX and RX (family 12) | in repo: [sw/tests/test_f12_dman.py](../../sw/tests/test_f12_dman.py) | 5.0 kB |
| `sw/tests/test_f12_eth.py` | simulator test: ARP and UDP frames | in repo: [sw/tests/test_f12_eth.py](../../sw/tests/test_f12_eth.py) | 3.6 kB |
| `sw/tests/test_f12_irig.py` | simulator test: IRIG-B | in repo: [sw/tests/test_f12_irig.py](../../sw/tests/test_f12_irig.py) | 7.8 kB |
| `sw/tests/test_f12_ltc.py` | SMPTE LTC TX and RX (family 12) | in repo: [sw/tests/test_f12_ltc.py](../../sw/tests/test_f12_ltc.py) | 7.0 kB |
| `sw/tests/test_f12_psi5.py` | simulator test: PSI5 | in repo: [sw/tests/test_f12_psi5.py](../../sw/tests/test_f12_psi5.py) | 7.3 kB |
| `sw/tests/test_f12_qspi.py` | simulator test: quad SPI flash read | in repo: [sw/tests/test_f12_qspi.py](../../sw/tests/test_f12_qspi.py) | 2.8 kB |
| `sw/tests/test_f12_sbus.py` | simulator test: S.BUS | in repo: [sw/tests/test_f12_sbus.py](../../sw/tests/test_f12_sbus.py) | 3.6 kB |
| `sw/tests/test_f12_spdif.py` | S/PDIF receiver (family 12) | in repo: [sw/tests/test_f12_spdif.py](../../sw/tests/test_f12_spdif.py) | 5.8 kB |
| `sw/tests/test_f12_spw.py` | simulator test: SpaceWire | in repo: [sw/tests/test_f12_spw.py](../../sw/tests/test_f12_spw.py) | 6.0 kB |
| `sw/tests/test_f12_usbfs.py` | simulator test: USB full speed feasibility probe | in repo: [sw/tests/test_f12_usbfs.py](../../sw/tests/test_f12_usbfs.py) | 5.9 kB |
| `sw/tests/test_faults.py` | simulator test: fault-injection variants | in repo: [sw/tests/test_faults.py](../../sw/tests/test_faults.py) | 14.8 kB |
| `sw/tests/test_feed.py` | simulator test: memory feeder | in repo: [sw/tests/test_feed.py](../../sw/tests/test_feed.py) | 5.8 kB |
| `sw/tests/test_first.py` | simulator test: deadline paths in all slot phases | in repo: [sw/tests/test_first.py](../../sw/tests/test_first.py) | 28.2 kB |
| `sw/tests/test_header_words.py` | program header word counts equal the assembler's | in repo: [sw/tests/test_header_words.py](../../sw/tests/test_header_words.py) | 3.8 kB |
| `sw/tests/test_host_examples.py` | host/examples scripts on a fake RP2350 | in repo: [sw/tests/test_host_examples.py](../../sw/tests/test_host_examples.py) | 9.8 kB |
| `sw/tests/test_host_link.py` | host/jspe.py on a fake RP2350: reload, ring wrap, bad images | in repo: [sw/tests/test_host_link.py](../../sw/tests/test_host_link.py) | 8.2 kB |
| `sw/tests/test_hostlink.py` | simulator test: program load over the host link | in repo: [sw/tests/test_hostlink.py](../../sw/tests/test_hostlink.py) | 12.8 kB |
| `sw/tests/test_i2c.py` | simulator test: I2C controller and target | in repo: [sw/tests/test_i2c.py](../../sw/tests/test_i2c.py) | 10.8 kB |
| `sw/tests/test_i2c_family.py` | simulator test: I2C options | in repo: [sw/tests/test_i2c_family.py](../../sw/tests/test_i2c_family.py) | 86.4 kB |
| `sw/tests/test_i2c_mon.py` | simulator test: I2C monitor | in repo: [sw/tests/test_i2c_mon.py](../../sw/tests/test_i2c_mon.py) | 8.2 kB |
| `sw/tests/test_iss.py` | simulator test: instruction semantics of the simulator | in repo: [sw/tests/test_iss.py](../../sw/tests/test_iss.py) | 13.7 kB |
| `sw/tests/test_jtag.py` | simulator test: JTAG controller | in repo: [sw/tests/test_jtag.py](../../sw/tests/test_jtag.py) | 13.0 kB |
| `sw/tests/test_lint.py` | simulator test: assembler read-before-write lint | in repo: [sw/tests/test_lint.py](../../sw/tests/test_lint.py) | 2.1 kB |
| `sw/tests/test_lint_gaps.py` | read-before-write lint cases | in repo: [sw/tests/test_lint_gaps.py](../../sw/tests/test_lint_gaps.py) | 1.5 kB |
| `sw/tests/test_lp.py` | simulator test: Ethernet link pulses and autonegotiation | in repo: [sw/tests/test_lp.py](../../sw/tests/test_lp.py) | 10.7 kB |
| `sw/tests/test_margin.py` | timing margin sweep tests | in repo: [sw/tests/test_margin.py](../../sw/tests/test_margin.py) | 2.2 kB |
| `sw/tests/test_mdio.py` | simulator test: MDIO controller | in repo: [sw/tests/test_mdio.py](../../sw/tests/test_mdio.py) | 19.7 kB |
| `sw/tests/test_measure.py` | simulator test: meter and frequency programs | in repo: [sw/tests/test_measure.py](../../sw/tests/test_measure.py) | 15.1 kB |
| `sw/tests/test_measure_host.py` | simulator test: `host/measure.py` | in repo: [sw/tests/test_measure_host.py](../../sw/tests/test_measure_host.py) | 4.3 kB |
| `sw/tests/test_modes_cover.py` | simulator test: protocol modes without another test | in repo: [sw/tests/test_modes_cover.py](../../sw/tests/test_modes_cover.py) | 1.8 kB |
| `sw/tests/test_mon1.py` | simulator test: live bus monitoring | in repo: [sw/tests/test_mon1.py](../../sw/tests/test_mon1.py) | 5.3 kB |
| `sw/tests/test_monitor_host.py` | simulator test: `host/monitor.py` timestamps | in repo: [sw/tests/test_monitor_host.py](../../sw/tests/test_monitor_host.py) | 6.0 kB |
| `sw/tests/test_notdesigned.py` | simulator test: WS2812 and Manchester, programs not designed in | in repo: [sw/tests/test_notdesigned.py](../../sw/tests/test_notdesigned.py) | 6.2 kB |
| `sw/tests/test_pio_link.py` | simulator test: PIO host link on a PIO model | in repo: [sw/tests/test_pio_link.py](../../sw/tests/test_pio_link.py) | 8.8 kB |
| `sw/tests/test_ps2.py` | simulator test: PS/2 device and host | in repo: [sw/tests/test_ps2.py](../../sw/tests/test_ps2.py) | 22.8 kB |
| `sw/tests/test_rnd.py` | simulator test: seeded random regression of every program | in repo: [sw/tests/test_rnd.py](../../sw/tests/test_rnd.py) | 86.3 kB |
| `sw/tests/test_scenario.py` | simulator test: scenario conflict checker | in repo: [sw/tests/test_scenario.py](../../sw/tests/test_scenario.py) | 13.2 kB |
| `sw/tests/test_spi.py` | simulator test: SPI controller and target | in repo: [sw/tests/test_spi.py](../../sw/tests/test_spi.py) | 13.9 kB |
| `sw/tests/test_spi_family.py` | simulator test: SPI options | in repo: [sw/tests/test_spi_family.py](../../sw/tests/test_spi_family.py) | 91.3 kB |
| `sw/tests/test_spi_mon.py` | simulator test: SPI monitor | in repo: [sw/tests/test_spi_mon.py](../../sw/tests/test_spi_mon.py) | 13.9 kB |
| `sw/tests/test_swd.py` | simulator test: SWD host | in repo: [sw/tests/test_swd.py](../../sw/tests/test_swd.py) | 20.5 kB |
| `sw/tests/test_sweep.py` | simulator test: arming delay of every guarded instruction | in repo: [sw/tests/test_sweep.py](../../sw/tests/test_sweep.py) | 26.6 kB |
| `sw/tests/test_swo.py` | simulator test: SWO trace receive | in repo: [sw/tests/test_swo.py](../../sw/tests/test_swo.py) | 9.4 kB |
| `sw/tests/test_timing.py` | simulator test: fetch timing in every slot phase | in repo: [sw/tests/test_timing.py](../../sw/tests/test_timing.py) | 8.6 kB |
| `sw/tests/test_toolchain.py` | simulator test: ISA generator and assembler | in repo: [sw/tests/test_toolchain.py](../../sw/tests/test_toolchain.py) | 8.9 kB |
| `sw/tests/test_trial_draw.py` | simulator test: flexibility-trial draw script | in repo: [sw/tests/test_trial_draw.py](../../sw/tests/test_trial_draw.py) | 2.3 kB |
| `sw/tests/test_trial_em4100.py` | flexibility trial: EM4100 RFID | in repo: [sw/tests/test_trial_em4100.py](../../sw/tests/test_trial_em4100.py) | 5.3 kB |
| `sw/tests/test_trial_lpc.py` | flexibility trial: LPC bus | in repo: [sw/tests/test_trial_lpc.py](../../sw/tests/test_trial_lpc.py) | 6.3 kB |
| `sw/tests/test_trial_maple.py` | flexibility trial: SEGA Maple bus | in repo: [sw/tests/test_trial_maple.py](../../sw/tests/test_trial_maple.py) | 5.7 kB |
| `sw/tests/test_trial_qi.py` | flexibility trial: Qi backchannel | in repo: [sw/tests/test_trial_qi.py](../../sw/tests/test_trial_qi.py) | 6.0 kB |
| `sw/tests/test_trial_tdm.py` | flexibility trial: TDM audio | in repo: [sw/tests/test_trial_tdm.py](../../sw/tests/test_trial_tdm.py) | 4.5 kB |
| `sw/tests/test_trial_template.py` | simulator test: flexibility-trial protocol template | in repo: [sw/tests/test_trial_template.py](../../sw/tests/test_trial_template.py) | 3.8 kB |
| `sw/tests/test_uart.py` | simulator test: UART transmit and receive | in repo: [sw/tests/test_uart.py](../../sw/tests/test_uart.py) | 6.5 kB |
| `sw/tests/test_uart_family.py` | simulator test: UART options | in repo: [sw/tests/test_uart_family.py](../../sw/tests/test_uart_family.py) | 82.7 kB |
| `sw/tests/test_uart_link.py` | simulator test: host hardware-UART path | in repo: [sw/tests/test_uart_link.py](../../sw/tests/test_uart_link.py) | 9.4 kB |
| `sw/tests/test_uart_mon.py` | simulator test: UART monitor | in repo: [sw/tests/test_uart_mon.py](../../sw/tests/test_uart_mon.py) | 11.5 kB |
| `sw/tests/test_usb.py` | simulator test: USB low-speed device | in repo: [sw/tests/test_usb.py](../../sw/tests/test_usb.py) | 8.8 kB |
| `sw/tests/test_usb_dev.py` | simulator test: USB device options | in repo: [sw/tests/test_usb_dev.py](../../sw/tests/test_usb_dev.py) | 36.1 kB |
| `sw/tests/test_usb_edges.py` | simulator test: USB with slow edges | in repo: [sw/tests/test_usb_edges.py](../../sw/tests/test_usb_edges.py) | 4.5 kB |
| `sw/tests/test_usb_enum.py` | simulator test: USB enumeration | in repo: [sw/tests/test_usb_enum.py](../../sw/tests/test_usb_enum.py) | 2.9 kB |
| `sw/tests/test_usb_hc.py` | simulator test: USB low-speed host | in repo: [sw/tests/test_usb_hc.py](../../sw/tests/test_usb_hc.py) | 19.1 kB |
| `sw/tests/test_usb_sniff.py` | simulator test: USB sniffer | in repo: [sw/tests/test_usb_sniff.py](../../sw/tests/test_usb_sniff.py) | 10.4 kB |
| `sw/tests/test_usb_tx.py` | simulator test: USB transmitter | in repo: [sw/tests/test_usb_tx.py](../../sw/tests/test_usb_tx.py) | 8.2 kB |
| `sw/tests/test_variants.py` | simulator test: optional protocol variants | in repo: [sw/tests/test_variants.py](../../sw/tests/test_variants.py) | 5.4 kB |
| `sw/tests/trial_em4100_model.py` | EM4100 partner models for the trial tests | in repo: [sw/tests/trial_em4100_model.py](../../sw/tests/trial_em4100_model.py) | 2.6 kB |
| `sw/tests/trial_lpc_model.py` | LPC peripheral model for the trial tests | in repo: [sw/tests/trial_lpc_model.py](../../sw/tests/trial_lpc_model.py) | 4.6 kB |
| `sw/tests/trial_lpc_ref.py` | LPC reference decoder of the bus lines | in repo: [sw/tests/trial_lpc_ref.py](../../sw/tests/trial_lpc_ref.py) | 2.5 kB |
| `sw/tests/trial_maple_model.py` | Maple bus device model for the trial tests | in repo: [sw/tests/trial_maple_model.py](../../sw/tests/trial_maple_model.py) | 6.0 kB |
| `sw/tests/trial_qi_model.py` | Qi partner models for the trial tests | in repo: [sw/tests/trial_qi_model.py](../../sw/tests/trial_qi_model.py) | 2.9 kB |
| `sw/tests/trial_tdm_model.py` | TDM bus partner for the trial tests | in repo: [sw/tests/trial_tdm_model.py](../../sw/tests/trial_tdm_model.py) | 3.2 kB |
| `sw/tests/usb_host.py` | USB low-speed host model | in repo: [sw/tests/usb_host.py](../../sw/tests/usb_host.py) | 17.8 kB |
