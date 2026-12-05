# Extras family (PROTOCOL_MATRIX 10, items 9.1 – 9.14)

Program / host only. At 50 MHz, default slot map. Every program keeps its state in registers: no data memory, no MEMMAP region. All run alone on one engine; each takes `-D ENG`, `-D ORG` and pad numbers. Host helpers: `host/extras_layers.py` (MicroPython and CPython). Reference models: `sw/tests/extras_models.py`.

| Item | Program(s) | Pins (defaults) | Split chip / host |
|---|---|---|---|
| 9.1 1-Wire | onewire.s (master), onewire_dev.s (slot-level device) | `uio[4]` od | chip: reset / presence / stuck, 1–8 bit slots, CRC-8 on the shared LFSR; host: timing set (standard / overdrive), ROM search |
| 9.2 DHT22 | dht.s (reader), dht_dev.s (sensor) | `uio[4]` od | chip: start pulse, 40 bits, timeouts; host: checksum, scaling |
| 9.3 DShot | dshot.s | `uo_out[6]` | chip: bit timing and CRC-4 (LFSR); host: throttle word |
| 9.4 SK6812 | ws2812.s `QUAD=1` (four 15-clk ticks per bit) | `uo_out[2]` | host: GRBW bytes. Default build unchanged |
| 9.5 APA102 | apa102.s | CKI `uo_out[6]`, DI `uo_out[7]` | chip: start frame, LED words, end clocks for any count; host: LED words |
| 9.6 IR TX | ir_tx.s | `uo_out[6]` (IR LED driver) | chip: carrier and gating; host: NEC / RC5 / RC6 / Sony envelopes in carrier periods |
| 9.7 IR RX | ir_rx.s | `ui_in[6]` (receiver module) | chip: mark / space capture and end of frame; host: RC5 / RC6 / Sony / NEC decode |
| 9.8 PWM, servo, PPM | pwm.s, ppm.s (generate); meter.s / freq.s unchanged (PWM, servo, PPM, tachometer input) | `uo_out[6]`; inputs `ui_in[6]` | host: channel values, scaling |
| 9.8 quadrature | quad.s (decode), quad_gen.s | A `ui_in[5]`, B `ui_in[6]`; out `uo_out[6:7]` | chip: 4x count, read on request |
| 9.9 HC-SR04 | hcsr04_dev.s (sensor), hcsr04.s (measuring side) | TRIG / ECHO `uo_out[6]` / `ui_in[6]`; sensor `ui_in[5]` / `uo_out[7]` | host: distance |
| 9.10 DALI | dali.s (master), dali_gear.s (control gear) | master TX `uo_out[6]`, RX `ui_in[6]`; gear TX `uo_out[7]`, RX `ui_in[5]` | chip: Manchester at TE, stop / code violation, answer window; host: addresses, send-twice, 22 TE spacing |
| 9.11 HDMI-CEC | cec_init.s (initiator), cec_fol.s (follower) | `uio[4]` od, follower `uio[7]` od (one wire) | chip: start bit, blocks, EOM, ACK, arbitration / bit error, free time; host: messages |
| 9.12 SENT | sent_rx.s, sent_tx.s | RX `ui_in[6]`, TX `uo_out[6]` | chip: sync calibration, nibble values, CRC-4 (LFSR) |
| 9.13 Wiegand | wiegand_tx.s, wiegand_rx.s | D0 / D1 out `uo_out[6:7]`, in `ui_in[5:6]` | host: parity, 26 / 34 bit |
| 9.14 I2S | i2s.s | BCLK `uo_out[6]`, WS `uo_out[7]`, SD `uo_out[3]`, SDIN `ui_in[6]` | host: one-bit I2S delay by packing |

## Plan
1. One program at a time: ISS tests (reference model, negatives, two configurations), assembler bound, lint, commit.
2. Registration: T6 (test_sweep.py), T5 (test_bounds.py), word counts, lockstep test/test_extras.py (one case or more per item), docs.

## Shared-resource rules
- onewire.s, dshot.s, sent_rx.s and sent_tx.s own the shared LFSR (one of them at a time, and no CAN / USB / CRC-32 / PEC user).
- Open-drain wires need an external pull-up; DALI and CEC need level interfaces (INTERFACING.md); IR needs an LED driver and a receiver module.

## Timer idiom
A slot with three or four time points uses one-shot starts: `tset V` gives a tock after V − C + 1 steps and a tick after V + 1 steps, with C fixed per program, so one start covers two points.

## Rejected
- A per-bit host round trip for any item (slot deadlines are far below a MicroPython round trip).
- CRC in software where the shared LFSR can step on the shifted bits (1-Wire CRC-8, DShot and SENT CRC-4).
- Three separate chip decoders for RC5 / RC6 / Sony: one capture program covers them and unknown remotes.
