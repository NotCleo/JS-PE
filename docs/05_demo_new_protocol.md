# Demo: a protocol the chip was not made for

[Start-here guide](../template/README.md#6-write-your-own-protocol) · [Protocols](07_protocols.md) · [Design note](spec/programs/joybus_dev_design.md) · [Program](spec/programs/joybus_dev.s)

Joybus is the one-wire bus between an N64 or GameCube and its controllers. It was in none of our protocol lists, neither in the plan for the chip nor in the pool of the flexibility trial. This page adds it, with Cleo as the controller that answers the console, and shows every command, its output and its time.

- Nothing changed in the chip, the assembler or the simulator. The protocol is one program of 90 words.
- Everything here is simulation: the instruction-level simulator and the frozen RTL. No board and no console were used.
- Replay it: `./cleo.sh demo-joybus`. The job `demo-joybus` of the [docs workflow](../.github/workflows/docs.yaml) does the same from a fresh checkout on every push.

The steps, for any protocol:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/05_software/s03_new_protocol.dark.svg">
  <img alt="New protocol: template, your files, assembler, simulator test, RTL test, make check, gate level, demo board, with the way back after a failure" src="../diagrams/05_software/s03_new_protocol.light.svg">
</picture>

- [1. The protocol](#1-the-protocol)
- [2. Make the files](#2-make-the-files)
- [3. Write the program](#3-write-the-program)
- [4. Assemble it: the timing proof](#4-assemble-it-the-timing-proof)
- [5. Test it in the simulator](#5-test-it-in-the-simulator)
- [6. Test it on the RTL](#6-test-it-on-the-rtl)
- [7. Look at the waveform](#7-look-at-the-waveform)
- [8. Use it from the host](#8-use-it-from-the-host)
- [9. Time spent](#9-time-spent)
- [10. What went wrong on the way](#10-what-went-wrong-on-the-way)
- [11. What is not tested](#11-what-is-not-tested)

## 1. The protocol

One wire, 3.3 V, held high by a pull-up. Both ends only pull it low or let go.

| Item | On the wire |
|---|---|
| Bit | 4 µs, starts with a fall. A 0 is low for 3 µs, a 1 for 1 µs. Highest bit first |
| Console asks | one command byte, then a stop bit: 1 µs low, 2 µs high |
| Controller answers | its bytes, then a stop bit: 2 µs low, then released |
| `0x00`, identify | 3 bytes: `05 00` for a standard controller, `02` for "no accessory" |
| `0x01`, state | 4 bytes: two of buttons, stick X, stick Y |
| any other command | the controller stays silent |

There is no official specification. The [design note](spec/programs/joybus_dev_design.md#wire-format) names the four public descriptions behind this table and what they leave open.

## 2. Make the files

```sh
python3 sw/trial/new_protocol.py --dry joybus --ref
```

```text
wrote docs/spec/programs/joybus.s
wrote docs/spec/programs/joybus_design.md
wrote sw/tests/test_trial_joybus.py
wrote test/test_trial_joybus.py
wrote sw/tests/trial_joybus_ref.py
added test_trial_joybus to COCOTB_TEST_MODULES
```

- Time: under 1 s. The command refuses names that exist, so on this repository try it with another name.
- `--ref`, because sigrok has no decoder for this bus: the last file becomes our own reference decoder.
- We renamed the program to `joybus_dev.s`, since it is the device side only.
- The design note came first: wire format, pins, how it will be checked.

## 3. Write the program

[joybus_dev.s](spec/programs/joybus_dev.s) uses one of the four engines and one open-drain pin, `uio[7]`.

| Part of the job | How the chip does it |
|---|---|
| receive a bit | a fall restarts the timer in hardware; the level 2 µs later is the bit: `loop { @tock : shin }` |
| notice a broken frame | no fall for 12 µs: the timer runs out and a watcher aborts the engine to the error path |
| answer at a fixed time | the same timer starts a grid of 1 µs ticks 4 µs after the fall of the stop bit |
| send a bit | four ticks: pull low, put the bit, wait, let go |
| buttons and stick | the host sends 4 bytes whenever something changes; two buffers, so a reply never mixes two whole reports |

The hard part was a host byte that arrives just as the console starts. Storing it can take longer than the 1 µs low of a first bit that is 1. The timer starts by itself at the fall, so the program looks at the timer and not at the wire.

## 4. Assemble it: the timing proof

```sh
python3 sw/jspe_asm.py docs/spec/programs/joybus_dev.s -o build/joybus_dev
grep -E '^(deadline|assume)' build/joybus_dev.lst
```

The program has 90 words and uses one engine. All 9 deadlines are met:

```text
deadline joybus_dev.s:54  n=99 bound=69 path=straight
deadline joybus_dev.s:69  n=99 bound=9 path=straight
deadline joybus_dev.s:73  n=99 bound=61 path=straight
deadline joybus_dev.s:74  n=99 bound=53 path=reply
deadline joybus_dev.s:75  n=99 bound=57 path=state
deadline joybus_dev.s:90  n=50 bound=13 path=straight
deadline joybus_dev.s:96  n=50 bound=9 path=bit
deadline joybus_dev.s:97  n=50 bound=33 path=byte
deadline joybus_dev.s:98  n=50 bound=25 path=straight
```

Time: under 1 s. `n` is what the program allows, `bound` the longest path, both in clocks of 20 ns. If a bound were larger, there would be no image.

What this proves, whatever the other three engines do:

- If a frame began while a host byte was being stored, the engine is back before the first bit must be sampled (69 of 99 clocks).
- After the stop bit the reply is chosen and ready before its first edge is due, for all three commands (53 to 61 of 99 clocks).
- The work between two bits, between two bytes and before the stop bit is done before the next tick (at most 33 of 50 clocks). Every other edge is one instruction that only waits for its tick.

It does not prove that the table in section 1 is right: that is the job of the models. A fall in the few clocks after the program has looked at the timer takes another path, without a `.deadline`; the tests move a host byte across that moment.

## 5. Test it in the simulator

```sh
JSPE_LINT=error PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q -p xdist.plugin -n 4 sw/tests/test_trial_joybus.py
```

```text
39 passed in 39.59s
```

Time: 40 s with 4 jobs.

- The partner is a [console model](../sw/tests/trial_joybus_model.py) written from the description. It pulls the same wire and reads the replies as a console would.
- Good cases: both commands and `0xFF`, exact bit times at 40, 50 and 85 MHz, consoles with bits of 3.2 to 5.0 µs and jitter, host bytes at random moments, a host that does not read.
- Error cases: six unknown commands, bits half and twice too long, commands cut off after 1, 4, 7 and 8 bits, the line held low for 1 ms, low when the program starts, and pulled low at the end of a reply. In each one the chip stays silent and answers the next command. It also tells the host, except when the line was low before it began to listen.

## 6. Test it on the RTL

```sh
make test-par M=test_trial_joybus J=4
```

```text
PASS: PASS 2, FAIL 0, SKIP 0 of 2  (log: test/sim_build/rtl_par/log)
```

Time: 24 s, with the compilation. The program is loaded over the real host link. In every clock all output pads must equal the simulator's.

The traffic is a session of five commands and one with bad frames, at 50 MHz. The other cases of section 5 (other clocks, jitter, a full host queue) ran in the simulator only.

The same bench as one YAML file, [joybus_pad.yaml](../scenarios/joybus_pad.yaml). It needed a partner of about 30 lines in [scenario.py](../host/scenario.py), which puts the console model on the pin:

```sh
make scenario S=scenarios/joybus_pad.yaml
make scenario S=scenarios/joybus_pad.yaml BACKEND=rtl VCD=build/joybus.vcd
```

```text
PASS joybus console: replies 05 00 02 / a0 01 50 b0 / none / a0 01 50 b0
PASS events E0: 4 entries, want 4, last at 35127 clk
PASS stream E0: 1 entries, want 1, last at 23843 clk
PASS clean ovr/trap/notes: none (notes not observable: direct ISS has no link)
PASS joybus_pad
PASS: PASS 1, FAIL 0, SKIP 0 of 1  (log: test/last.log)
```

Time: 3 s in the simulator, 14 s on the RTL.

## 7. Look at the waveform

`VCD=` recorded the pads of the RTL. A [reference decoder](../sw/tests/trial_joybus_ref.py) that imports nothing of this project reads the recording, checks every pulse width and draws it:

```sh
python3 sw/tests/trial_joybus_ref.py build/joybus.vcd --svg build/joybus.svg \
  --expect 00:050002,01:A00150B0,02:,01:A00150B0
```

```text
   497.31 us  command 00  reply 05 00 02 after 4.07 us
   672.39 us  command 01  reply A0 01 50 B0 after 4.07 us
   879.47 us  command 02  no reply
   972.49 us  command 01  reply A0 01 50 B0 after 4.07 us
PASS
```

Time: under 1 s.

![Joybus on the pads of the RTL: identify, state, an unknown command without an answer, state](images/joybus_rtl.svg)

`A0 01 50 B0` is the report the host had sent: A and Z pressed, C-right pressed, stick at +80 and -80.

## 8. Use it from the host

[host/examples/joybus.py](../host/examples/joybus.py) is the script for the RP2350 on the demo board. It loads the image, sends three reports and prints what the console asked for:

```python
link.load("joybus.bin")
link.send(0, report(["A", "Z"], 80, -80))
unknown = link.recv(0)
```

**It has never run on a board.** One of the cases of section 5 runs it on a simulated board, with the console model on the pin.

## 9. Time spent

| Step | Time |
|---|---|
| from an empty branch to the pass on the RTL and in the reference decoder | 21 min |
| the replay of sections 4 to 7, `./cleo.sh demo-joybus J=4` on a laptop | 1 min 21 s |

- The 21 minutes include reading the guide, the instruction set and the public descriptions, the tests, and about 6 minutes in which the first RTL run waited for another job. An LLM did the work; [AI usage](20_ai_usage.md) says how we work with it. A person new to the chip will need longer.
- This page, the links and the checks of the documents came after that. So did the review that found the last row of the first table below; its fix is in the program above.

## 10. What went wrong on the way

| What happened | What it showed |
|---|---|
| `jump target out of range (-66)` | conditional jumps reach 64 words; one block had to move |
| `deadline 50 exceeded: bound 57 clk` | the first idea, looking at the wire again after a host byte, could miss a first bit that is 1. The assembler found it before any test ran; the timer replaced it |
| `a guard on jmp is not allowed` | a guard needs an instruction with a guard field: `@tick : nop`, then the jump |
| the model called slow consoles unreadable | a mistake in the model: it began to listen after the reply had begun |
| all tests passed, then a review found that a line already low when the program begins to listen made it wait without a time limit, and the next answer was an old report | no test had begun with the line low. One jump changed, three cases added |

The guide misled us in five places. They are corrected:

- The table of directives described `.deadline n, label` wrongly: the label names the jump that is taken, not the place to reach. That a guarded jump's own taken path is not covered was missing too.
- Section 6 did not say what `--ref` does, nor that a program may have another name than its tests.
- Section 7.3 did not say what to do if the scenario runner has no partner for the protocol.
- `new_protocol.py` put the new RTL test at the end of the list in `test/Makefile`, where a full run would have picked up the wrong file of the same name.
- It also printed the sigrok step with `--ref`, where there is no sigrok case.

## 11. What is not tested

- **Hardware**: no chip, no board, no console.
- **Gate level**: not run for this program. Its RTL test is in the list, so the next gate-level run of the layout workflow includes it.
- **What the descriptions leave open**: how late a console accepts a reply, and how long the controller's stop bit must be. A real console decides.
- **A part of a report**: the program counts the bytes of the host. If one is lost, all later reports are shifted until the program is loaded again.
- **The rest of the bus**: accessories (`0x02`, `0x03`: rumble, memory) and the GameCube's own commands are not built.
