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

## Biphase items, after the trial draw (12.8 - 12.10; none of the three was drawn)
Shared line codes: biphase mark (BMC: an edge at every bit start, a second one in the middle for a 1) and differential Manchester (an edge in every bit middle, a second one at the start for a 0). The shifter's `diff` mode does the work on both sides: `p0 <- out` toggles the pin on a 1 (with `inv`: on a 0); `shin` / `smp` give `level ^ last sampled level ^ inv`. Pins as the other family 12 items: TX `uo_out[6]`, RX `ui_in[6]`.

| Item | Program(s) | Split chip / host | Reference check |
|---|---|---|---|
| 12.8 Differential Manchester | dman_tx.s, dman_rx.s | chip: start bit (a 1: no edge before its middle), bits LSB first, frame end by silence; RX: clock recovery, end at a byte boundary or error. Host: frame bytes (TX: the frame ends when the stream runs dry, `apull`), bytes | Python line model and decoder (no sigrok decoder) |
| 12.9 SMPTE LTC | ltc_tx.s, ltc_rx.s | chip: BMC from host bytes (TX, the stream ends when the host stops); RX: BMC bit recovery, sync word search (0xBFFC in a 16-bit window), 8 bytes + evt per frame, sync checked every frame. Host: time, flags, user bits, the sync word (TX), parity bit | Python frame builder / parser written from SMPTE 12M's layout; no sigrok decoder |
| 12.10 S/PDIF receive | spdif_rx.s | chip: a timer tock in every UI (timer restarted at every edge), preamble found by its 3-UI run, one sample per slot, preamble type and slots 4..31 as 4 bytes per subframe. Host: B / M / W from the type nibble, audio, V U C P, parity, channel status | sigrok `spdif` on the input pad; bench line model from spdif_tx.s's host layer |

Choices:
- dman_rx.s, ltc_rx.s: clock recovery as psi5_rx.s (edge-started one-shot window, tock 3/4 bit after the edge that is always there: the middle edge for differential Manchester, the start edge for BMC; tick 1.25 bit = no edge). After a lost edge the next edge is always a bit-start edge for BMC, so ltc_rx.s needs no separate hunt.
- dman_rx.s samples the first half of the next bit, so after the last bit of a frame one sample of silence enters the shifter: an end with exactly that one sample in a byte is a clean end (evt 1), any other end is an error (evt 2).
- spdif_rx.s: slot alignment from the preamble; one sample per slot, in its second half, against the second half of the slot before (`diff` + `inv`), so the push after a byte has almost 2 UI (the first-half tock it skips is taken latched). A missing boundary edge or a preamble without its 3-UI run ends the lock (evt 2) and starts a new search.

Rejected: one generic BMC receiver for LTC and S/PDIF (S/PDIF needs the 3-UI preamble, LTC +-20 % speed tolerance); sync search for LTC on the host (8-bit alignment would be lost); reverse-play LTC (sync word read backwards) and Token Ring J / K symbols: not built.

## Not built: in the trial pool (docs/FLEXIBILITY_TRIAL.md)
ARINC 429, MIL-STD-1553B, HDLC, NMRA DCC, I3C, USB Power Delivery, UNI/O, Qi, SD bus mode.

## Plan
Per item: model, program, ISS tests, bounds / sweep registration, commit; then lockstep and docs.
