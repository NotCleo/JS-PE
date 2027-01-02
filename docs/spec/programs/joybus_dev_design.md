# joybus_dev design note (a protocol added after the RTL freeze)

Required: the controller side of the N64 / GameCube controller bus. Identify (0x00) and state (0x01) commands answered, buttons and stick supplied by the host.

Checked by: own reference decoder. libsigrokdecode 0.5.3 has no decoder for this bus.

How it was made, step by step: [05_demo_new_protocol.md](../../05_demo_new_protocol.md).

## Wire format
Nintendo published no specification. This is our own description, made from four public ones that agree on the bits and the commands:
- N64brew wiki, "Joybus Protocol" (n64brew.dev/wiki/Joybus_Protocol): commands, reply lengths, identify bytes, report layout, length of the stop bits, hardware reset.
- Console Protocols, "Nintendo Joy Bus" (sites.google.com/site/consoleprotocols): electrical side, bits, transactions, no reply to unknown commands.
- Cornell ECE 476 project "Nintendo 64 to PS/2 Mouse Translator", 2002 (people.ece.cornell.edu/land/courses/ece4760/FinalProjects/s2002/jew17): bits, order of the buttons, about 2 µs before a real controller answers.
- OpenGCC firmware wiki, "The Joybus Protocol": low part of the two stop bits, a console whose bits are 5 µs long.

| Item | Value |
|---|---|
| Line | one wire, 3.3 V, idle high through a pull-up; both ends only pull low or let go |
| Bit | 4 µs, starts with a fall. 0: 3 µs low, 1 µs high. 1: 1 µs low, 3 µs high. MSB first |
| Console stop bit | 1 µs low, 2 µs high, after the last command byte |
| Device stop bit | 4 µs, after the last reply byte. Low for 2 µs (N64) or a third of the bit (one source, GameCube); we use 2 µs |
| Command 0x00, identify | reply 05 00 (standard controller) and a status byte: 01 accessory plugged in, 02 none |
| Command 0xFF, reset and identify | the same reply; every device must know it |
| Command 0x01, state | reply of 4 bytes |
| Bytes 1 and 2 of the state | A, B, Z, Start, D-pad up, down, left, right; reset, 0, L, R, C up, down, left, right. 1 = pressed |
| Bytes 3 and 4 of the state | stick X and Y, two's complement |
| Any other command | no reply, not even a stop bit |

What the sources leave open: the shortest and longest reply delay (a real controller takes about 2 µs after the console's stop bit; an accessory read may take 62.5 µs), and the tolerance of a real console.

## Pins and engines
One engine. p0 = DATA on `uio[7]`, open drain. Only `uio` pads can let go of a line. Outside: a pull-up to 3.3 V, 1 kΩ to 3.3 kΩ in the sources.

## Program
[joybus_dev.s](joybus_dev.s): 90 words with its 11 data words, default slot map, 50 clocks per µs.
- Receiving: a fall starts the timer, the level 2 µs later is the bit. The timer ignores falls before that point and is one-shot, so its tick means "no fall for 12 µs": the frame was cut off or the line is held low.
- Idle: the engine waits for a host byte or a low line in one guard. Storing a host byte can take longer than the 1 µs low of a first bit that is 1. The timer runs from the fall on without the engine, and it stands at 0 in idle, so the program looks at the timer instead of the line.
- Replying: the timer is not stopped after the stop bit. Its next event starts a grid of 1 µs ticks, and every edge of the reply is one tick. The first fall comes 5 µs after the fall of the console's stop bit, 4 µs after its rise.
- Reports: the host sends 4 bytes in wire order. They go into the buffer not in use, the fourth byte swaps the two buffers. A reply never mixes two reports, as long as the host sends whole ones: the program counts bytes and cannot see that one is missing. After a part of a report, load the program again.
- Events: 1 state sent, 2 identify sent, 3 unknown command (after its byte), 4 broken frame. They are left out while the host does not read, so a slow host never delays the bus. With one free place in the queue, the byte of an unknown command arrives without its event.
- Listening again: after a reply the program waits until the line is high before it looks for a first bit. A line that somebody else holds low at that moment gives no event.

Timing proven by the assembler at 50 MHz (nine `.deadline` lines, for every slot phase and any load of the other engines):

| From | To | Allowed | Longest path |
|---|---|---|---|
| host byte taken in idle | first sample point | 99 clk | 69 clk |
| stop bit sampled | start of the reply's grid, state / identify / 0xFF | 99 clk | 57 / 53 / 61 clk |
| last edge of a bit | next bit, next byte, stop bit | 50 clk | 9 / 33 / 25 clk |

## Measured limits (ISS)
- Console bit cells from 2.7 to 8.0 µs are read, 2.6 and 8.2 are not (the tests cover 3.2 to 5.0 µs with 0.1 µs of jitter, and 2, 9 and 14 µs as errors).
- The next command may start 1.4 µs after the end of our stop bit. One that starts earlier can be lost; the one after it is answered.
- Clocks of 40, 50 and 85 MHz (`-D CLK_HZ=`): exact cells. The chip itself is signed off at 50 MHz.

## Tests
- ISS: sw/tests/test_trial_joybus.py, 39 cases, against the console model sw/tests/trial_joybus_model.py: both commands, exact cells, tolerance, report bytes at random moments and right at a first fall, a host that does not read. Errors: six unknown commands, wrong bit timing, commands cut off after 1, 4, 7 and 8 bits, line held low for 1 ms, low when the program starts, pulled low at the end of a reply.
- RTL: test/test_trial_joybus.py, lockstep with the ISS: a session of five commands, and one test with bad frames.
- Scenario: scenarios/joybus_pad.yaml, ISS and RTL.
- Reference decoder: sw/tests/trial_joybus_ref.py, imports nothing of the project; it reads the pads recorded from the RTL.
- Gate level: not run yet; the RTL test is in the list of test/Makefile, so the next full gate-level run takes it in.

## Open points and external parts
- Not run on a board or with a console. The sources give no tolerance for the reply delay and the device stop bit; a real console decides.
- Accessory commands (0x02, 0x03: rumble, memory) and the GameCube's own commands are not built.
- Cost: no cells. 90 of 512 words, one engine.
