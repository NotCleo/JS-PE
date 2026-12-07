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
