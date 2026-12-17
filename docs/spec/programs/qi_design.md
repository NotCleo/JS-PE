# qi design note (pool row 4: Qi receiver backchannel)

Required (FLEXIBILITY_TRIAL.md, fixed): send and receive Signal Strength, Identification and Configuration packets, 2 kbit/s

Checked by: sigrok `qi`

## Wire format
The WPC Qi low-power format 1.x (power receiver to power transmitter), written down from memory; the specification itself could not be fetched. Checked afterwards against the TI BQ51013B data sheet: biphase coding, 2 kHz, LSB first, start 0, odd parity, stop 1, packet order. Not checked against a document: ± 4 %, the preamble length, the headers and message sizes; sigrok `qi` agrees on the three packets used.
- Bit: differential biphase, 2 kHz ± 4 %. Every bit starts with an edge; a 1 has a second edge at mid-bit. The polarity of the line has no meaning.
- Byte: 11 bits: start 0, b0 to b7, odd parity, stop 1.
- Packet: preamble of 11 to 25 ones, header byte, message, checksum (XOR of header and message). The header gives the message length.
- Signal Strength 0x01 (1 byte), Configuration 0x51 (5 bytes), Identification 0x71 (7 bytes).

## Pins and engines
| Engine | p0 | Role |
|---|---|---|
| E0 | `uo_out[6]`, push-pull, low = off | sender: gate of the load modulation switch |
| E1 | `ui_in[5]` | receiver: demodulated line, either polarity |

## Program
[qi.s](qi.s): sender 26 words, receiver 59 words, 25000 clk per bit at 50 MHz, default slot map.
- Sender: the shifter's differential output mode makes a 1 toggle the pin at mid-bit, so one micro-loop sends a byte. The chip adds preamble, start, parity and stop bits and keeps ≥ 14 bits between packets; the host sends a byte count and the packet with its checksum (`host/trial_layers.py` `qi_packet`). Timing between packets beyond that is the host's.
- Receiver: windowed timer sync as in manchester.s; a sample at 3/4 bit compared with the one before gives the bit. Locked half a bit off, the preamble still reads as ones; the start bit then shows as a missing edge, which is taken as the start bit if an edge follows within half a bit (else the signal has stopped). Parity, stop bit, checksum and truncation are checked on the chip: event 0 right, 1 parity, 2 framing, 3 checksum.
- End of a packet: the sender adds one closing edge, so that the last half bit has an end; the receiver accepts packets with and without it.

## Tests
- ISS: sw/tests/test_trial_qi.py, partner models sw/tests/trial_qi_model.py (packet signal, pulse-width decoder): 135 cases at BIT = 400 and one at the real rate (marked slow). ±4 % rate, ±4 % jitter, glitch edge before the preamble, both idle levels, preambles 11 to 25; wrong data, parity, stop, start bits and checksum; signal lost at every place of a preamble and of a packet, with and without a last edge.
- RTL: test/test_trial_qi.py, lockstep with the ISS, BIT = 400: sender to receiver, receiver with a parity error, damaged signals.
- Known limit: a signal that stops without a last edge in a parity or stop bit is reported as ended before that byte (event 3, in the first byte no event). The packet is never taken as good.
- Criterion 5: sigrok-cli on the RTL pads (`sigrok_case` in the RTL test), `make sigrok M=test_trial_qi`, every byte field, packet line and error class.

## Open points and external parts
- Scaled clock constant: the RTL, gate-level and sigrok runs use 400 clk per bit instead of 25000 (factor 62.5, all ratios unchanged; allowed below 10 kbit/s).
- External: load modulation switch and coil for the sender; envelope detector and comparator for the receiver. Not run on hardware.
