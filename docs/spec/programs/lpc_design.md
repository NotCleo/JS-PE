# lpc design note (pool row 13: Low Pin Count bus)

Required (FLEXIBILITY_TRIAL.md, fixed): host: one I/O write and one I/O read with wait states, LCLK ≥ 500 kHz

Checked by: sigrok `lpc`

## Wire format
From the Intel Low Pin Count Interface Specification, revision 1.1 (document 251289-001). Everything is sampled on the rising LCLK edge; LAD[3:0] has pull-ups.
- I/O read: START 0000 with LFRAME# low, cycle type 0000, 4 address nibbles (high first), turn-around (host drives 1111, then releases), SYNC from the peripheral, 2 data nibbles (low first), turn-around by the peripheral.
- I/O write: START, cycle type 0010, address, 2 data nibbles from the host, turn-around, SYNC, turn-around.
- SYNC: 0101 short wait, 0110 long wait, any number of them; then 0000 ready or 1010 ready with error.
- No SYNC within 3 clocks: the host may abort with LFRAME# low for at least 4 clocks and LAD 1111 by the 4th (4.2.1.9, 4.2.1.13).
- After an error SYNC a read still transfers its data (4.2.1.10).

## Pins and engines
| Engine | p0 | p1 | p2 | p3 | Role |
|---|---|---|---|---|---|
| E0 | LAD0 `uio[0]` | LAD1 `uio[1]` | LAD2 `uio[2]` | LAD3 `uio[3]` | address, data, SYNC |
| E1 | LCLK `uio[4]` | LFRAME# `uio[5]` | - | (flag G0) | free-running clock, frame line |

Slot map 0, 1, 0, 1: E2 and E3 must stay stopped. LRESET# is a host GPIO.

## Program
[lpc.s](lpc.s): E0 130 words, E1 8 words; PER = 64 clk per LCLK = 781 kHz at 50 MHz.
- An engine moves one data bit per instruction, so a nibble goes out in 4 instructions, 4 to 9 clk behind the rising edge, and comes in with 4 samples 5 to 17 clk behind it. Both are far from the next edge, where the other side samples.
- E0 sees LCLK once, at start: it then binds all four inputs to LAD and follows the clock with its own timer of the same period.
- The host sends the 8 nibbles of a cycle as 4 bytes (`host/trial_layers.py` `lpc_read`, `lpc_write`); the reply is the read byte and an event: 0 done, 1 SYNC error (before event 0), 2 no SYNC, 3 wait limit (261 clocks); 2 and 3 after an abort.
- Difference from the specification: one wait limit for both kinds of SYNC. The specification lets the host give up after 8 short waits ("may") and names no limit for long ones.

## Tests
- ISS: sw/tests/test_trial_lpc.py, peripheral model sw/tests/trial_lpc_model.py (setup time, turn-around rules, never two drivers on a line): 12 cases. 0 to 8 random wait states, short and long (also mixed in one cycle, which a real peripheral must not do), SYNC error, unmapped address, endless wait.
- RTL: test/test_trial_lpc.py, lockstep with the ISS.
- Second reading of the RTL pads: sw/tests/trial_lpc_ref.py, a decoder written from the specification in its own file.
- Criterion 5: sigrok-cli on the RTL pads: **fails**, see below.

## Criterion 5 fails: `lpc` of libsigrokdecode 0.5.3 cannot decode the required cycles
The decoder's own source says "Only memory read/write is currently supported/tested". Read with the program's pads and with ideal waveforms made by hand (no chip involved):
- It expects the field order of a read for every cycle: the two data nibbles of a write are read as a turn-around ("expected 1111") and the turn-around as SYNC ("reserved value").
- It takes exactly one SYNC clock; with a wait state the next SYNC is read as data.
- It does not store the level of LCLK after a rising edge, so every pin change while LCLK is high counts as one more clock. The specification makes both ends change LAD right behind the rising edge.
- Once it is out of step and takes a nibble for a reserved cycle type, it stops with an exception ("negative shift count": it computes a shift from 0 address nibbles).

An I/O read without wait states decodes if LAD is moved to the falling edge; no placement of the edges decodes a write or a read with wait states. The trial's rule is that a decoder limitation does not turn a FAIL into a PASS.

## Open points and external parts
Pull-ups on LAD[3:0]. No LRESET#, LDRQ#, SERIRQ, memory, firmware or DMA cycles. Not run on hardware.
