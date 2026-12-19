# em4100 design note (pool row 5: EM4100 RFID)

Required (FLEXIBILITY_TRIAL.md, fixed): tag and reader (digital data line): 64-bit ID frame, Manchester, RF/64 at 125 kHz

Checked by: sigrok `em4100`

## Wire format
The EM4100 format (EM Microelectronic), written down from memory; the maker's data sheet could not be fetched. Frame map and polarity were checked afterwards against priority1design.com.au/em4100_protocol.html, which names 64, 32 and 16 carrier periods per bit. The 64-bit memory is sent again and again without a gap.
- 9 header bits 1; 10 rows of 4 data bits (version / customer first, high nibble first) each followed by its even parity bit; 4 even column parity bits; stop bit 0. The parities make nine 1s in a row impossible outside the header.
- One data bit lasts 64 carrier periods: 512 µs at 125 kHz (1.95 kbit/s). Manchester: an edge in the middle of every bit.
- Polarity: here 1 = low then high. A demodulator may deliver the opposite; `INV=1` inverts both ends.

## Pins and engines
| Engine | p0 | Role |
|---|---|---|
| E0 | `uo_out[6]`, push-pull | tag: data for the load modulator |
| E1 | `ui_in[5]` | reader: data from the demodulator |

## Program
[em4100.s](em4100.s): tag 19 words and a 4-word buffer, reader 47 words, 25600 clk per bit at 50 MHz, default slot map.
- Tag: the host sends the 64-bit frame as 8 bytes (`host/trial_layers.py` `em_frame`: header and parities are made by the host); the engine repeats it from memory with no seam until a new ID comes.
- Reader: clock recovery by the windowed timer sync of manchester.s (edges before 3/4 bit ignored, a missing edge is seen at 5/4 bit). It looks for a 0 and nine 1s, checks every row parity, the column parities and the stop bit on the chip, and sends the 5 ID bytes and a verdict: event 0 right, 1 parity or stop bit wrong, 2 code violation or signal lost.

## Tests
- ISS: sw/tests/test_trial_em4100.py, partner models sw/tests/trial_em4100_model.py (frame map and tag signal from the format above, pulse-width decoder): 53 cases at BIT = 400 and one at the real rate (marked slow). Reader input with ±2 % rate, ±5 % jitter, ±10 % duty-cycle error, start anywhere in a frame; wrong data, parity, column and stop bits; tag removed inside a frame.
- RTL: test/test_trial_em4100.py, lockstep with the ISS, BIT = 400: tag to reader, reader with parity errors, inverted line with a new ID and the tag removed.
- Criterion 5: sigrok-cli on the RTL pads (`sigrok_case` in the RTL test), `make sigrok M=test_trial_em4100`, with every parity annotation, OK and ERROR.

## Open points and external parts
- Scaled clock constant: the RTL, gate-level and sigrok runs use 400 clk per bit instead of 25600 (factor 64, all ratios unchanged; allowed below 10 kbit/s). sigrok is told the matching sample rate.
- The reader misses a frame that starts right after silence (no 0 before its header); the tag repeats, so the next one is read.
- External: load modulator and coil for the tag; 125 kHz carrier, envelope detector and comparator for the reader. Not run on hardware.
