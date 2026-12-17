# tdm design note (pool row 15: TDM audio)

Required (FLEXIBILITY_TRIAL.md, fixed): transmitter and receiver: 8 slots of 16 bits with frame sync, bit clock ≥ 1 MHz

Checked by: sigrok `tdm_audio`

## Wire format
TDM audio has no single standard; this is the common "DSP mode A" form (data delayed one bit clock after the frame sync), which is also what `tdm_audio` reads.
- Three lines: BCLK, FS, SD. One frame = 8 slots x 16 bits = 128 BCLK, MSB first, slot 1 first, no gap between frames.
- SD and FS change on the falling BCLK edge and are sampled on the rising one.
- FS goes high for the bit before bit 15 of slot 1, so in a running stream it covers bit 0 of slot 8. The receiver accepts any FS length: only the rising edge has a meaning.

## Pins and engines
| Engine | p0 | p1 | p2 | Role |
|---|---|---|---|---|
| E0 | BCLK `uo_out[6]` | FS `uo_out[7]` | SD `uo_out[3]` | transmitter and bus master |
| E1 | BCLK `ui_in[4]` | FS `ui_in[5]` | SD `ui_in[6]` | receiver, bus slave |

All outputs push-pull. The two engines are independent programs.

## Program
[tdm.s](tdm.s): TX 46 words, RX 13 words, default slot map.
- TX: the timer ticks every half BCLK period; HALF 24, FRAC 106 gives 1.024 MHz = 8 kHz frames. A micro-loop sends the bits; slot 1 and slot 8 have their first and last bit outside the loop for the two FS edges (slot 8: a 14-bit word in the middle, its bit 0 waits in the carry flag).
- TX host bytes: 16 per frame, low byte first. No byte at a frame start = one silent frame with the clock running. A byte that is late inside a frame stretches BCLK: the frame stays whole.
- RX: one sampling micro-loop with auto-push; watcher 0 fires on the FS edge, takes the last bit, sends event 0 (frame end) or event 1 (FS inside a byte) and restarts the bit counter, so a damaged frame never shifts the next one.
- RX host bytes: 16 per frame, high byte first; `host/trial_layers.py` `tdm_frames` counts them.

## Measured limits (ISS, default slot map, 4 slot phases)
| | exact half periods | still decoded |
|---|---|---|
| TX | HALF ≥ 15 clk (1.67 MHz) | HALF 11 (2.27 MHz), half periods 4 to 16 clk, average rate kept |
| RX | - | half period 10 clk (2.5 MHz), the fastest tried |

All rows are tests (`test_tx_other_rates`, `test_rx_frames`).

## Tests
- ISS: sw/tests/test_trial_tdm.py, partner model sw/tests/trial_tdm_model.py (sink and bus master with its own clock): 56 cases. Errors covered: underrun, byte late inside a frame, short frames (1, 8, 16, 120 bits missing), receiver started inside a frame.
- RTL: test/test_trial_tdm.py, lockstep with the ISS: transmitter looped to the receiver at 1.024 MHz; receiver against the bus master at 2.048 MHz with one short frame; a host byte late inside a frame.
- Criterion 5: sigrok-cli on the RTL pads (`sigrok_case` in the RTL test), `make sigrok M=test_trial_tdm`. `tdm_audio` has no warning or error annotation.

## Open points and external parts
None for 3.3 V logic. Not run on hardware.
