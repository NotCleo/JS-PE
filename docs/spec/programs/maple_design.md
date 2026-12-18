# maple design note (pool row 14: SEGA Maple bus)

Required (FLEXIBILITY_TRIAL.md, fixed): host: Device Info request and its reply, 1 Mbit/s

Checked by: sigrok `maple_bus`

## Wire format
SEGA published no specification; this follows the public description of the bus by Marcus Comstedt (mc.pp.se/dc/maplewire.html and maplebus.html). The same author wrote the sigrok decoder, so the two are one source, not two.
- Two lines (the description names no pull-ups; here the bus needs them while nobody drives), SDCKA and SDCKB, both high when idle. They take turns as clock and data: a fall of SDCKA samples SDCKB, the next fall of SDCKB samples SDCKA. MSB first, 4 pairs per byte.
- Start pattern: SDCKA low while SDCKB pulses low 4 times. End pattern: SDCKB low while SDCKA pulses low twice.
- Frame: number of 32-bit words after the first, source address, destination address, command, data words, checksum (XOR of all bytes before it).
- That page gives 2 Mbit/s for the real bus; the trial asks for 1 Mbit/s.
- Each 32-bit word goes out most significant byte first (`host/trial_layers.py` `maple_word`): in the header word the count is bits 31..24, then source, destination, and the command in bits 7..0. The host functions work on bytes in wire order and swap nothing.
- Device Info request: command 0x01 from 0x00 to 0x20 (port A). Reply: command 0x05 with 28 words: functions, region, name, licence, current.

## Pins and engines
One engine: p0 = SDCKA `uio[6]`, p1 = SDCKB `uio[7]`, push-pull while the host sends, released otherwise.

## Program
[maple.s](maple.s): 138 words, default slot map, HALF = 25 clk from data to clock edge = 1 Mbit/s at 50 MHz.
- Sending: one tick per change; every second bit swaps the pins of the same two instructions. The chip counts the bytes from the first one and adds start pattern, checksum and end pattern. A late host only holds a clock edge back.
- Receiving: the sampling edge and the sampled pin alternate, so the program rewrites SHCFG after every bit; this clears the bit counter but not the shifter. The first reply byte sets the length.
- Events: 0 reply right, 1 checksum wrong, 2 no reply or cut off (timer restarted by every SDCKA edge, 1 ms), 3 not 4 start pulses, more than 2 end pulses, or data in place of the end. An end pattern cut short is event 2.
- The host sends and receives frames in wire order (`host/trial_layers.py` `maple_request`, `maple_reply`).

## Measured limits (ISS, default slot map, 4 slot phases)
Receiving at 22 clk per bit (2.3 Mbit/s) and sending at HALF = 12 (2.08 Mbit/s, every bit 24 clk) are the fastest tried; both work (`test_rate_limits`). That covers the real 2 Mbit/s, in the ISS only; RTL and gate level ran at 1 Mbit/s.

## Tests
- ISS: sw/tests/test_trial_maple.py, bus and device model sw/tests/trial_maple_model.py (decodes the request, checks stable data before each clock edge and that never both ends drive): 37 cases. Reply rate ±10 %, three hold times, jitter, random short frames, late host, no device, wrong checksum, reply cut off, one byte too many, start patterns with 1, 2, 3, 5, 6 and 8 pulses, end patterns with 1, 3 and 4.
- RTL: test/test_trial_maple.py, lockstep with the ISS: Device Info, wrong checksum, data frame, no device, reply cut off, wrong patterns, late host.
- Criterion 5: sigrok-cli on the RTL pads (`sigrok_case` in the RTL test), `make sigrok M=test_trial_maple`, every field and error class.

## Open points and external parts
- Pull-ups on both lines (the peripheral side is 3.3 V logic on a 5 V supply: a level check is due before any hardware run). Not run on hardware.
- Only the first port address and one unit were modelled; sub-units and the light-gun occupancy pattern are not built.
