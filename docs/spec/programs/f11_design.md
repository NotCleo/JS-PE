# Family 11 (PROTOCOL_MATRIX section 10, items 11.1 – 11.12)

Program / host only; 50 MHz, default slot map unless a program says otherwise. Host helpers: `host/f11_layers.py`. Reference models: `sw/tests/f11_models.py`. Lockstep: `test/test_f11.py`. Traffic for the T5 / T6 sweeps: `sw/tests/f11_sweep.py`.

## 11.4 HX711, 11.10 MAX7219 / TM1637, 11.11 step / direction, 11.8 S/PDIF, 11.3 SSI / BiSS-C

| Item | Program(s) | Pins | Split chip / host |
|---|---|---|---|
| 11.4 | hx711.s (reader), hx711_dev.s (ADC emulator) | reader SCK `uo_out[6]`, DOUT `ui_in[6]`; emulator SCK `ui_in[5]`, DOUT `uo_out[7]` | chip: ready wait + timeout, 25 / 26 / 27 pulses, power-down (SCK held high); host: channel / gain, sign |
| 11.10 MAX7219 | spi_ctrl.s unchanged (`WL=16 BIT=8 SMP=4`) | as spi_ctrl (CLK `uio[3]`, LOAD `uio[0]`, DIN `uio[1]`) | host: register words, cascade order |
| 11.10 TM1637 | tm1637.s | CLK `uo_out[6]`, DIO `uio[4]` open drain | chip: start / stop, LSB first, ACK, keyscan read; host: segment codes, commands |
| 11.11 | stepdir.s | STEP `uo_out[6]`, DIR `uo_out[7]`, ESTOP `ui_in[6]` | chip: pulse train, DIR setup / hold, abort between pulses; host: ramps as a list of moves |
| 11.8 | spdif_tx.s (solo slot map) | `uo_out[6]` | chip: biphase mark, preamble timing; host: preamble type, parity, status bits |
| 11.3 | ssi.s (SSI and BiSS-C master), ssi_enc.s (encoder emulator) | master MA `uo_out[6]`, SLO `ui_in[6]`; emulator MA `ui_in[5]`, SLO `uo_out[7]` | chip: clock, ACK / start search, k bits, timeout; host: gray code, fields, CRC-6, emulator bit string |

## Choices
- spdif_tx.s: the pair loop `{ pin toggle ; out }` with SHCFG `diff` is a biphase-mark encoder with no fetch; the preamble is two toggles plus four transition bits from the word. 4 host bytes per subframe (a raw half-cell stream would need 8).
- ssi.s: one core "clock k bits" for both protocols; k per command (1..48), so one image serves any position width.
- ssi_enc.s: the host gives the wire bit string (BiSS ACK, start and CRC included), so one emulator serves both protocols.
- BiSS CRC-6 on the host: the master stores raw bits; the shared LFSR stays free.

## Rejected
- Step ramps computed on the chip (no multiply; the host sends a ramp as short moves).
- Abort by a watcher in stepdir.s (could truncate a STEP pulse and lose the count): ESTOP is tested before each pulse.
- A hardware preamble / biphase block for S/PDIF (RTL is frozen).

## Plan
Per item: model, program, ISS tests, bounds / sweep registration, lockstep, docs rows, commit.

## 11.7 Profibus-DP, 11.1 UPDI, 11.2 SWIM, 11.9 SD card (second batch)

| Item | Program(s) | Pins | Split chip / host |
|---|---|---|---|
| 11.7 | uart_frm.s + uart_gap.s, presets only | TXD `uo_out[0]`, DE `uo_out[1]`, RXD `ui_in[7]` (RS-485 transceiver) | chip: 8E1, DE, SYN time and minimum station delay (LEAD), gap and SYN marks on receive; host: SD1 / SD2 / SD3 / SD4 / SC, FCS, FC, timers |
| 11.1 | uart_hd.s with new options `STOP2`, `BRKU` (default builds unchanged) | one wire `uio[4]` (emulator: `uio[7]`) | chip: 8E2, break, echo / collision check; host: SYNCH, instructions, ACK, keys. Target emulator = the same program + a host layer |
| 11.2 | swim.s | SWIM `uio[4]` open drain | chip: entry sequence, sync pulse, bits, parity, ACK / NACK with retry; host: SRST / ROTF / WOTF byte strings |
| 11.9 | sd_spi.s | SCK `uio[3]`, CS `uio[0]`, MOSI `uio[1]`, MISO `uio[2]` (as spi_ctrl) | chip: dummy clocks, CS held over command, response, token wait, block, busy; CRC-16 both ways; host: CMD numbers, CRC-7, init sequence |

Choices:
- 11.7 receive: uart_gap `MODBUS=1` with `C15=3`, `C35=30` bit times: event 6 = a start after more than about 2 bit of idle (gap inside a telegram, or a fast reply), event 4 / 5 = SYN time passed (its CRC verdict is ignored). 30 and not 33 so that a start at exactly 33 bit is clear of the timeout handler.
- 11.7 transmit: `LEAD=34` (master) makes the SYN time part of the frame; `LEAD=13` (responder) makes minimum T_SDR hold for any host speed.
- 11.2: bit cell by periodic timer with the compare moved between the early and the late release; one build per speed.
- 11.9: spi_ctrl.s cannot hold CS across the token wait and a 512-byte block (n <= 255 per CS frame), so a separate program; CS is a pin state that only the program's ops change.

## 11.12 CAN transceiver pins, 11.5 J1850 VPW, 11.6 J1850 PWM (third batch)

| Item | Program(s) | Pins | Split chip / host |
|---|---|---|---|
| 11.12 | can2b.s `XCVR=1` (`TXPAD`, `RXPIN`); other builds bit-identical | TXD `uio[4]` or `uio[7]` push-pull, RXD `ui_in[6]` (any pad source) | as can2b.s |
| 11.5 | j1850_vpw.s, 2 engines | TXD `uo_out[6]` high = active, RXD `ui_in[6]` high = active (bus transceiver external) | chip: SOF, pulse widths, arbitration, break, EOD / EOF / IFS, CRC check, IFR timing; host: header, CRC byte, whether to answer |
| 11.6 | j1850_pwm.s, 2 engines | as 11.5 (the differential pair is the transceiver's) | as 11.5 |

Choices:
- XCVR TXD only on `uio`: a `uo` pad is low (dominant) from reset until it is enabled; a `uio` pad is high-Z and takes an external pull-up. LISTEN keeps no `.pad`.
- J1850: engine 1 receives everything (own frames too) and owns the LFSR; engine 0 only transmits and arbitrates, so the host appends the transmit CRC.
- IFR is the host's decision: header bytes reach it while the frame is still running, and it queues an IFR command; the chip sends it after EOD only if the CRC was good.
- J1850 flags: end-of-data window, CRC verdict, bus idle (engine 1 to engine 0); VPW also uses one for the decoded bit.

Rejected: on-chip transmit CRC (one shared LFSR, taken by the receiver); on-chip address match for IFR (the host has about a byte time).
