# Family 12 (PROTOCOL_MATRIX section 10, items 12.1 – 12.10)

Program / host only; 50 MHz unless stated. Host helpers: `host/f12_layers.py`. Reference models: `sw/tests/f12_models.py`. Lockstep: `test/test_f12.py`. Traffic for the T5 / T6 sweeps: `sw/tests/f12_sweep.py`.

| Item | Program(s) | Pins | Split chip / host | Spec source |
|---|---|---|---|---|
| 12.1 IRIG-B (B00x, DC level shift) | irig_tx.s, irig_rx.s | TX `uo_out[6]`; RX `ui_in[6]`, 1PPS out `uo_out[7]` | chip: 10 ms element grid, pulse widths; RX also reference-marker search, 1PPS, bad pulse / lost signal. Host: BCD time, year, control bits, straight binary seconds | RCC IRIG 200-16 (primary) |
| 12.2 PSI5 | psi5_tx.s (sensor), psi5_rx.s (ECU) | sensor out `uo_out[6]`, sync in `ui_in[6]`; ECU in `ui_in[6]` (current-loop transceiver external) | chip: start bits, Manchester, gap, sync slot; RX: bit recovery, frame length, code errors. Host: data field, parity / CRC-3 | secondary: vendor notes and spec excerpts (psi5.org text not read) |
| 12.3 S.BUS | uart_tx.s, uart_gap.s presets | TXD `uo_out[0]`, RXD `ui_in[7]` | chip: 100 kbaud 8E2 inverted, frame end by idle. Host: 25-byte frame, 11-bit channels, flags | no published vendor spec; secondary (open-source library) |
| 12.4 SpaceWire | spw_tx.s, spw_rx.s | TX D `uo_out[6]`, S `uo_out[7]`; RX D `ui_in[6]`, S `ui_in[5]` (LVDS external) | chip: serialiser, data-strobe encoder (from the feeder); RX: bit recovery from D xor S. Host: characters, parity, Nulls, parsing | ECSS-E-ST-50-12C Rev.1 (primary) |
| 12.5 QSPI flash read, 1-1-4 (6Bh) | spi_hd.s `DUAL=1` unchanged + qspi_smp.s | SCK `uio[3]`, CS `uio[0]`, IO0..IO3 `uio[1]`, `uio[2]`, `uio[4]`, `uio[5]` | chip: command / address / dummy on IO0, four lines sampled by four engines, flow control. Host: joins four byte streams | W25Q128JV datasheet (primary) |
| 12.6 ARP, UDP transmit | eth_tx.s, mii_tx.s unchanged | as those | host: Ethernet, ARP, IPv4, UDP, checksums | RFC 826, 5227, 791, 768 |
| 12.7 USB full speed | probe only (sw/tests/test_f12_usbfs.py) | none | measurement, no product program | USB 2.0 chapter 7 values from memory (not re-read) |

## Choices
- irig_tx.s: the host sends one byte per element = pulse width in units of a tenth of the element (2 / 5 / 8), so IRIG-A / G and other pulse-width codes use the same program.
- irig_rx.s: timer restarted at every rise, so the timer's own wrap is the loss-of-signal timeout.
- psi5: Manchester as swo_man.s (1 = high then low); the receiver is a variant with a fixed frame length. Check bits on the host.
- spw_tx.s: data pin in follow mode, so one `shin` instruction per bit drives the strobe and moves the data pin; data changes 1 clk after strobe (only one of the two changes per bit). Burst transmitter: fed from memory by the feeder, stops with a controlled reset.
- qspi: four engines, one data line each (an engine samples one pin per instruction); spi_hd.s is the clock master and helper handshake flags are chained into its one ready flag.
- ARP / UDP: no chip change; one frame builder for both paths.

## Rejected
- SpaceWire strobe from an external XOR gate (the chip would not do the encoding); two engines in lockstep (the second would need the same byte stream).
- Quad I/O address (EBh): the clock engine has two free logical pins, so IO2 / IO3 would need transmit paths in the helpers.
- PSI5 CRC on the receiver (LFSR is shared and the host has a frame time).

## Held until after the trial draw (no code, model or test)
Differential Manchester TX / RX, SMPTE LTC TX / RX, S/PDIF receive: they use biphase mark, the line code of a flexibility-trial pool protocol.

## Not built: in the trial pool (docs/FLEXIBILITY_TRIAL.md)
ARINC 429, MIL-STD-1553B, HDLC, NMRA DCC, I3C, USB Power Delivery, UNI/O, Qi, SD bus mode.

## Plan
Per item: model, program, ISS tests, bounds / sweep registration, commit; then lockstep and docs.
