# 03 Functional verification (RTL)

[Root README](../../README.md) · [files/](../README.md) · previous: [02_RTL_LINT](../02_RTL_LINT/README.md) · next: [04_FORMAL_VERIFICATION](../04_FORMAL_VERIFICATION/README.md)

- Tests that show that the RTL does what the specification and the simulator say.
- Results and methods: [verification](../../docs/verification.md).
- Tool: Icarus Verilog with cocotb, pytest, sigrok, OpenOCD, USB/IP and Linux.

| File | What it is | Where | Size |
|---|---|---|---|
| [COCOTB/](COCOTB/README.md) | RTL system and block tests | here |  |
| [COVERAGE/](COVERAGE/README.md) | coverage results | here |  |
| [SV_TB/](SV_TB/README.md) | testbench top | here |  |
| [WAVEFORMS/](WAVEFORMS/README.md) | waveform policy | here |  |
| [sw/jspe_iss.py](../../sw/jspe_iss.py) | cycle-accurate instruction set simulator (golden model) | repository | 62.1 kB |
| [sw/jspe_asm.py](../../sw/jspe_asm.py) | assembler | repository | 44.0 kB |
| [test/Makefile](../../test/Makefile) | simulation build, run by `make test` | repository | 4.7 kB |
| [test/interop_arp_rtl.py](../../test/interop_arp_rtl.py) | Linux ARP against the RTL over a TAP device | repository | 8.5 kB |
| [test/interop_openocd.py](../../test/interop_openocd.py) | OpenOCD as the JTAG / SWD host | repository | 10.5 kB |
| [test/interop_usbip.py](../../test/interop_usbip.py) | USB/IP export of the USB device on the simulator | repository | 6.2 kB |
| [test/interop_usbip_rtl.py](../../test/interop_usbip_rtl.py) | the same export with the RTL simulation | repository | 3.0 kB |
| [test/sigrok_hook.py](../../test/sigrok_hook.py) | records pad traces for sigrok decoding | repository | 5.1 kB |
| [test/requirements.txt](../../test/requirements.txt) | Python packages of the tests | repository | 99 B |
| [scripts/test_summary.py](../../scripts/test_summary.py) | terse summary of a cocotb run | repository | 1.9 kB |
| [scripts/full_summary.py](../../scripts/full_summary.py) | test counts of the full workflow | repository | 1.7 kB |
| [scripts/sigrok_run.py](../../scripts/sigrok_run.py) | decodes recorded pads with sigrok, writes `docs/verification.md` | repository | 21.1 kB |
| [scripts/margin.py](../../scripts/margin.py) | timing margin sweeps, writes `docs/verification.md` | repository | 23.6 kB |
| [scripts/mutate.py](../../scripts/mutate.py) | plants RTL mutants and checks that formal catches them | repository | 4.9 kB |
| [.github/workflows/test.yaml](../../.github/workflows/test.yaml) | CI workflow of the RTL tests | repository | 3.6 kB |
| [.github/workflows/full.yaml](../../.github/workflows/full.yaml) | CI workflow of the full regression | repository | 9.7 kB |
| [.github/workflows/interop.yaml](../../.github/workflows/interop.yaml) | CI workflow of the interop tests | repository | 5.1 kB |
| [docs/verification.md](../../docs/verification.md) | verification method and results | repository | 34.4 kB |
| [docs/log_index.md](../../docs/log_index.md) | CI run ids and counts | repository | 21.6 kB |
| [docs/verification.md](../../docs/verification.md#14-sigrok-cross-check) | sigrok decode results | repository | 9.0 kB |
| [docs/verification.md](../../docs/verification.md#15-interoperability-with-outside-software) | interop results with third-party software | repository | 9.1 kB |
| [docs/verification.md](../../docs/verification.md#16-timing-margin) | margin results | repository | 5.6 kB |
| [docs/verification.md](../../docs/verification.md#11-mutation) | mutation results | repository | 2.2 kB |
| [sw/tests/conftest.py](../../sw/tests/conftest.py) | pytest configuration | repository | 519 B |
| [sw/tests/eth_line.py](../../sw/tests/eth_line.py) | 10BASE-T line decoder | repository | 2.8 kB |
| [sw/tests/eth_probe_src.py](../../sw/tests/eth_probe_src.py) | Ethernet probe programs and line analysis | repository | 3.0 kB |
| [sw/tests/eth_rx_model.py](../../sw/tests/eth_rx_model.py) | sample-level Ethernet RX decoder model | repository | 3.3 kB |
| [sw/tests/eth_rx_stim.py](../../sw/tests/eth_rx_stim.py) | 10BASE-T RX line stimulus and golden frames | repository | 12.5 kB |
| [sw/tests/extras_models.py](../../sw/tests/extras_models.py) | reference models of the extras family | repository | 28.3 kB |
| [sw/tests/extras_sweep.py](../../sw/tests/extras_sweep.py) | traffic for the extras programs in the sweeps | repository | 14.9 kB |
| [sw/tests/f11_models.py](../../sw/tests/f11_models.py) | reference models of family 11 | repository | 46.2 kB |
| [sw/tests/f11_sweep.py](../../sw/tests/f11_sweep.py) | traffic for the family 11 programs in the sweeps | repository | 11.7 kB |
| [sw/tests/f12_models.py](../../sw/tests/f12_models.py) | reference models of family 12 | repository | 20.6 kB |
| [sw/tests/f12_sweep.py](../../sw/tests/f12_sweep.py) | traffic for the family 12 programs in the sweeps | repository | 7.7 kB |
| [sw/tests/fake_rp2.py](../../sw/tests/fake_rp2.py) | fake MicroPython `rp2` / `machine` modules for host code | repository | 21.6 kB |
| [sw/tests/harness.py](../../sw/tests/harness.py) | shared test helpers: assemble, boot, drive pads | repository | 7.1 kB |
| [sw/tests/models.py](../../sw/tests/models.py) | independent protocol models | repository | 100.1 kB |
| [sw/tests/spi_models.py](../../sw/tests/spi_models.py) | reference models of the SPI options | repository | 29.1 kB |
| [sw/tests/test_backlog.py](../../sw/tests/test_backlog.py) | simulator test: memory streams, timer capture, bridges | repository | 14.2 kB |
| [sw/tests/test_blocks.py](../../sw/tests/test_blocks.py) | simulator test: shifter, timer, events, watchers, streams, pins | repository | 20.8 kB |
| [sw/tests/test_bounds.py](../../sw/tests/test_bounds.py) | simulator test: assembler arming-time bound against the simulator | repository | 12.9 kB |
| [sw/tests/test_bridge.py](../../sw/tests/test_bridge.py) | simulator test: on-chip bridges | repository | 10.1 kB |
| [sw/tests/test_can.py](../../sw/tests/test_can.py) | simulator test: CAN against an independent node model | repository | 16.6 kB |
| [sw/tests/test_can2b.py](../../sw/tests/test_can2b.py) | simulator test: CAN 2.0B program | repository | 69.9 kB |
| [sw/tests/test_concurrent.py](../../sw/tests/test_concurrent.py) | simulator test: CAN and UART on four engines at once | repository | 4.7 kB |
| [sw/tests/test_crc32.py](../../sw/tests/test_crc32.py) | simulator test: CRC-32 program against zlib | repository | 4.9 kB |
| [sw/tests/test_demo_board.py](../../sw/tests/test_demo_board.py) | the demo-board UART echo script on a fake RP2350 | repository | 3.0 kB |
| [sw/tests/test_doc_lint.py](../../sw/tests/test_doc_lint.py) | doc_lint stays green as trial tests are added | repository | 2.3 kB |
| [sw/tests/test_ei1.py](../../sw/tests/test_ei1.py) | simulator test: seeded random fault campaigns | repository | 5.4 kB |
| [sw/tests/test_eth.py](../../sw/tests/test_eth.py) | simulator test: RMII / MII transmit probe | repository | 13.0 kB |
| [sw/tests/test_eth_arp.py](../../sw/tests/test_eth_arp.py) | simulator test: ARP responder | repository | 3.2 kB |
| [sw/tests/test_eth_probe.py](../../sw/tests/test_eth_probe.py) | simulator test: 10BASE-T probe without RTL changes | repository | 7.1 kB |
| [sw/tests/test_eth_rx_host.py](../../sw/tests/test_eth_rx_host.py) | simulator test: host receive code `host/eth.py` | repository | 5.4 kB |
| [sw/tests/test_eth_rx_iss.py](../../sw/tests/test_eth_rx_iss.py) | simulator test: Ethernet RX block in the simulator | repository | 5.0 kB |
| [sw/tests/test_eth_rx_model.py](../../sw/tests/test_eth_rx_model.py) | simulator test: Ethernet RX decoder choices on the sample model | repository | 3.1 kB |
| [sw/tests/test_eth_rx_stim.py](../../sw/tests/test_eth_rx_stim.py) | simulator test: self-check of the RX stimulus | repository | 5.9 kB |
| [sw/tests/test_eth_tx.py](../../sw/tests/test_eth_tx.py) | simulator test: 10BASE-T transmit program | repository | 5.8 kB |
| [sw/tests/test_extras_bus.py](../../sw/tests/test_extras_bus.py) | simulator test: DALI, CEC, SENT, Wiegand, I2S | repository | 36.6 kB |
| [sw/tests/test_extras_meas.py](../../sw/tests/test_extras_meas.py) | simulator test: PWM, servo, PPM, quadrature, tachometer, HC-SR04 | repository | 17.2 kB |
| [sw/tests/test_extras_pulse.py](../../sw/tests/test_extras_pulse.py) | simulator test: DShot, SK6812, APA102, infrared | repository | 13.9 kB |
| [sw/tests/test_extras_wire.py](../../sw/tests/test_extras_wire.py) | simulator test: 1-Wire and DHT22 | repository | 15.7 kB |
| [sw/tests/test_f11_audio.py](../../sw/tests/test_f11_audio.py) | simulator test: S/PDIF transmitter | repository | 7.8 kB |
| [sw/tests/test_f11_can.py](../../sw/tests/test_f11_can.py) | simulator test: CAN with a transceiver model | repository | 9.5 kB |
| [sw/tests/test_f11_display.py](../../sw/tests/test_f11_display.py) | simulator test: TM1637 and MAX7219 | repository | 4.5 kB |
| [sw/tests/test_f11_encoder.py](../../sw/tests/test_f11_encoder.py) | simulator test: SSI and BiSS-C | repository | 8.0 kB |
| [sw/tests/test_f11_j1850.py](../../sw/tests/test_f11_j1850.py) | simulator test: J1850 VPW and PWM | repository | 21.0 kB |
| [sw/tests/test_f11_motion.py](../../sw/tests/test_f11_motion.py) | simulator test: step / direction generator | repository | 7.2 kB |
| [sw/tests/test_f11_profibus.py](../../sw/tests/test_f11_profibus.py) | simulator test: Profibus-DP UART layer | repository | 7.3 kB |
| [sw/tests/test_f11_sd.py](../../sw/tests/test_f11_sd.py) | simulator test: SD card in SPI mode | repository | 6.9 kB |
| [sw/tests/test_f11_sensor.py](../../sw/tests/test_f11_sensor.py) | simulator test: HX711 | repository | 5.4 kB |
| [sw/tests/test_f11_swim.py](../../sw/tests/test_f11_swim.py) | simulator test: SWIM host | repository | 6.3 kB |
| [sw/tests/test_f11_updi.py](../../sw/tests/test_f11_updi.py) | simulator test: UPDI | repository | 6.1 kB |
| [sw/tests/test_f12_dman.py](../../sw/tests/test_f12_dman.py) | differential Manchester TX and RX (family 12) | repository | 5.0 kB |
| [sw/tests/test_f12_eth.py](../../sw/tests/test_f12_eth.py) | simulator test: ARP and UDP frames | repository | 3.6 kB |
| [sw/tests/test_f12_irig.py](../../sw/tests/test_f12_irig.py) | simulator test: IRIG-B | repository | 7.8 kB |
| [sw/tests/test_f12_ltc.py](../../sw/tests/test_f12_ltc.py) | SMPTE LTC TX and RX (family 12) | repository | 7.0 kB |
| [sw/tests/test_f12_psi5.py](../../sw/tests/test_f12_psi5.py) | simulator test: PSI5 | repository | 7.3 kB |
| [sw/tests/test_f12_qspi.py](../../sw/tests/test_f12_qspi.py) | simulator test: quad SPI flash read | repository | 2.8 kB |
| [sw/tests/test_f12_sbus.py](../../sw/tests/test_f12_sbus.py) | simulator test: S.BUS | repository | 3.6 kB |
| [sw/tests/test_f12_spdif.py](../../sw/tests/test_f12_spdif.py) | S/PDIF receiver (family 12) | repository | 5.8 kB |
| [sw/tests/test_f12_spw.py](../../sw/tests/test_f12_spw.py) | simulator test: SpaceWire | repository | 6.0 kB |
| [sw/tests/test_f12_usbfs.py](../../sw/tests/test_f12_usbfs.py) | simulator test: USB full speed feasibility probe | repository | 5.9 kB |
| [sw/tests/test_faults.py](../../sw/tests/test_faults.py) | simulator test: fault-injection variants | repository | 14.8 kB |
| [sw/tests/test_feed.py](../../sw/tests/test_feed.py) | simulator test: memory feeder | repository | 5.8 kB |
| [sw/tests/test_first.py](../../sw/tests/test_first.py) | simulator test: deadline paths in all slot phases | repository | 28.2 kB |
| [sw/tests/test_header_words.py](../../sw/tests/test_header_words.py) | program header word counts equal the assembler's | repository | 3.8 kB |
| [sw/tests/test_host_examples.py](../../sw/tests/test_host_examples.py) | host/examples scripts on a fake RP2350 | repository | 9.8 kB |
| [sw/tests/test_host_link.py](../../sw/tests/test_host_link.py) | host/jspe.py on a fake RP2350: reload, ring wrap, bad images | repository | 8.2 kB |
| [sw/tests/test_hostlink.py](../../sw/tests/test_hostlink.py) | simulator test: program load over the host link | repository | 12.8 kB |
| [sw/tests/test_i2c.py](../../sw/tests/test_i2c.py) | simulator test: I2C controller and target | repository | 10.8 kB |
| [sw/tests/test_i2c_family.py](../../sw/tests/test_i2c_family.py) | simulator test: I2C options | repository | 86.4 kB |
| [sw/tests/test_i2c_mon.py](../../sw/tests/test_i2c_mon.py) | simulator test: I2C monitor | repository | 8.2 kB |
| [sw/tests/test_iss.py](../../sw/tests/test_iss.py) | simulator test: instruction semantics of the simulator | repository | 13.7 kB |
| [sw/tests/test_jtag.py](../../sw/tests/test_jtag.py) | simulator test: JTAG controller | repository | 13.0 kB |
| [sw/tests/test_lint.py](../../sw/tests/test_lint.py) | simulator test: assembler read-before-write lint | repository | 2.1 kB |
| [sw/tests/test_lint_gaps.py](../../sw/tests/test_lint_gaps.py) | read-before-write lint cases | repository | 1.5 kB |
| [sw/tests/test_lp.py](../../sw/tests/test_lp.py) | simulator test: Ethernet link pulses and autonegotiation | repository | 10.7 kB |
| [sw/tests/test_margin.py](../../sw/tests/test_margin.py) | timing margin sweep tests | repository | 2.2 kB |
| [sw/tests/test_mdio.py](../../sw/tests/test_mdio.py) | simulator test: MDIO controller | repository | 19.7 kB |
| [sw/tests/test_measure.py](../../sw/tests/test_measure.py) | simulator test: meter and frequency programs | repository | 15.1 kB |
| [sw/tests/test_measure_host.py](../../sw/tests/test_measure_host.py) | simulator test: `host/measure.py` | repository | 4.3 kB |
| [sw/tests/test_modes_cover.py](../../sw/tests/test_modes_cover.py) | simulator test: protocol modes without another test | repository | 1.8 kB |
| [sw/tests/test_mon1.py](../../sw/tests/test_mon1.py) | simulator test: live bus monitoring | repository | 5.3 kB |
| [sw/tests/test_monitor_host.py](../../sw/tests/test_monitor_host.py) | simulator test: `host/monitor.py` timestamps | repository | 6.0 kB |
| [sw/tests/test_notdesigned.py](../../sw/tests/test_notdesigned.py) | simulator test: WS2812 and Manchester, programs not designed in | repository | 6.2 kB |
| [sw/tests/test_pio_link.py](../../sw/tests/test_pio_link.py) | simulator test: PIO host link on a PIO model | repository | 8.8 kB |
| [sw/tests/test_ps2.py](../../sw/tests/test_ps2.py) | simulator test: PS/2 device and host | repository | 22.8 kB |
| [sw/tests/test_rnd.py](../../sw/tests/test_rnd.py) | simulator test: seeded random regression of every program | repository | 86.3 kB |
| [sw/tests/test_scenario.py](../../sw/tests/test_scenario.py) | simulator test: scenario conflict checker | repository | 13.2 kB |
| [sw/tests/test_spi.py](../../sw/tests/test_spi.py) | simulator test: SPI controller and target | repository | 13.9 kB |
| [sw/tests/test_spi_family.py](../../sw/tests/test_spi_family.py) | simulator test: SPI options | repository | 91.3 kB |
| [sw/tests/test_spi_mon.py](../../sw/tests/test_spi_mon.py) | simulator test: SPI monitor | repository | 13.9 kB |
| [sw/tests/test_swd.py](../../sw/tests/test_swd.py) | simulator test: SWD host | repository | 20.5 kB |
| [sw/tests/test_sweep.py](../../sw/tests/test_sweep.py) | simulator test: arming delay of every guarded instruction | repository | 26.6 kB |
| [sw/tests/test_swo.py](../../sw/tests/test_swo.py) | simulator test: SWO trace receive | repository | 9.4 kB |
| [sw/tests/test_timing.py](../../sw/tests/test_timing.py) | simulator test: fetch timing in every slot phase | repository | 8.6 kB |
| [sw/tests/test_toolchain.py](../../sw/tests/test_toolchain.py) | simulator test: ISA generator and assembler | repository | 8.9 kB |
| [sw/tests/test_trial_draw.py](../../sw/tests/test_trial_draw.py) | simulator test: flexibility-trial draw script | repository | 2.3 kB |
| [sw/tests/test_trial_em4100.py](../../sw/tests/test_trial_em4100.py) | flexibility trial: EM4100 RFID | repository | 5.3 kB |
| [sw/tests/test_trial_lpc.py](../../sw/tests/test_trial_lpc.py) | flexibility trial: LPC bus | repository | 6.3 kB |
| [sw/tests/test_trial_maple.py](../../sw/tests/test_trial_maple.py) | flexibility trial: SEGA Maple bus | repository | 5.7 kB |
| [sw/tests/test_trial_qi.py](../../sw/tests/test_trial_qi.py) | flexibility trial: Qi backchannel | repository | 6.0 kB |
| [sw/tests/test_trial_tdm.py](../../sw/tests/test_trial_tdm.py) | flexibility trial: TDM audio | repository | 4.5 kB |
| [sw/tests/test_trial_template.py](../../sw/tests/test_trial_template.py) | simulator test: flexibility-trial protocol template | repository | 3.8 kB |
| [sw/tests/test_uart.py](../../sw/tests/test_uart.py) | simulator test: UART transmit and receive | repository | 6.5 kB |
| [sw/tests/test_uart_family.py](../../sw/tests/test_uart_family.py) | simulator test: UART options | repository | 82.7 kB |
| [sw/tests/test_uart_link.py](../../sw/tests/test_uart_link.py) | simulator test: host hardware-UART path | repository | 9.4 kB |
| [sw/tests/test_uart_mon.py](../../sw/tests/test_uart_mon.py) | simulator test: UART monitor | repository | 11.5 kB |
| [sw/tests/test_usb.py](../../sw/tests/test_usb.py) | simulator test: USB low-speed device | repository | 8.8 kB |
| [sw/tests/test_usb_dev.py](../../sw/tests/test_usb_dev.py) | simulator test: USB device options | repository | 36.1 kB |
| [sw/tests/test_usb_edges.py](../../sw/tests/test_usb_edges.py) | simulator test: USB with slow edges | repository | 4.5 kB |
| [sw/tests/test_usb_enum.py](../../sw/tests/test_usb_enum.py) | simulator test: USB enumeration | repository | 2.9 kB |
| [sw/tests/test_usb_hc.py](../../sw/tests/test_usb_hc.py) | simulator test: USB low-speed host | repository | 19.1 kB |
| [sw/tests/test_usb_sniff.py](../../sw/tests/test_usb_sniff.py) | simulator test: USB sniffer | repository | 10.4 kB |
| [sw/tests/test_usb_tx.py](../../sw/tests/test_usb_tx.py) | simulator test: USB transmitter | repository | 8.2 kB |
| [sw/tests/test_variants.py](../../sw/tests/test_variants.py) | simulator test: optional protocol variants | repository | 5.4 kB |
| [sw/tests/trial_em4100_model.py](../../sw/tests/trial_em4100_model.py) | EM4100 partner models for the trial tests | repository | 2.6 kB |
| [sw/tests/trial_lpc_model.py](../../sw/tests/trial_lpc_model.py) | LPC peripheral model for the trial tests | repository | 4.6 kB |
| [sw/tests/trial_lpc_ref.py](../../sw/tests/trial_lpc_ref.py) | LPC reference decoder of the bus lines | repository | 2.5 kB |
| [sw/tests/trial_maple_model.py](../../sw/tests/trial_maple_model.py) | Maple bus device model for the trial tests | repository | 6.0 kB |
| [sw/tests/trial_qi_model.py](../../sw/tests/trial_qi_model.py) | Qi partner models for the trial tests | repository | 2.9 kB |
| [sw/tests/trial_tdm_model.py](../../sw/tests/trial_tdm_model.py) | TDM bus partner for the trial tests | repository | 3.2 kB |
| [sw/tests/usb_host.py](../../sw/tests/usb_host.py) | USB low-speed host model | repository | 17.8 kB |
