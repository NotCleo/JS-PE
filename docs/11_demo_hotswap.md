# Demo: change one protocol while the others run

[Host library](22_software.md#5-host-library-hostjspepy) · [Applications](02_applications.md) · [Verification](08_verification.md) · [Design note](spec/hotswap_design.md)

Four engines share one chip. This page shows how the host loads, starts, stops, replaces and removes a program on one engine while the others work, and checks that the others do not notice.

- Nothing changed in the chip, the assembler or the simulator, and all four programs are used as they are.
- The check: every program has the same pads in every clock as when it runs alone on the chip.
- Everything here is simulation, on the simulator and on the RTL. No board was used.
- Replay it: `./cleo.sh demo-hotswap`, about 5 minutes on a laptop with 4 jobs. The job `demo-hotswap` of the [docs workflow](../.github/workflows/docs.yaml) does the same on every push.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/02_applications/hotswap.dark.svg">
  <img alt="Timeline of the demo: UART on engine 0 is loaded, started, stopped and started again; engine 1 changes from SPI to Joybus; I2C starts on engine 2" src="../diagrams/02_applications/hotswap.light.svg">
</picture>

- [1. Life of a program](#1-life-of-a-program)
- [2. What is safe while other engines run](#2-what-is-safe-while-other-engines-run)
- [3. The demo](#3-the-demo)
- [4. What is not tested](#4-what-is-not-tested)

## 1. Life of a program

First choose an engine, pads and memory words for every program. Assemble the programs that will run at the same time as one image: the assembler refuses an engine, a pad or a word that two of them want.

```sh
P=docs/spec/programs
python3 sw/jspe_asm.py $P/uart_tx.s $P/spi_tgt.s -D spi_tgt.s:ENG=1 -D spi_tgt.s:ORG=8 -o build/both
```

Then make one image per program with the same options, and copy the `.bin` files to the board:

```sh
python3 sw/jspe_asm.py docs/spec/programs/uart_tx.s -o build/uart
python3 sw/jspe_asm.py docs/spec/programs/spi_tgt.s -D spi_tgt.s:ENG=1 -D spi_tgt.s:ORG=8 -o build/spi
```

On the host, `k` is an open [`Link`](22_software.md#5-host-library-hostjspepy):

| Phase | Host command | What happens on the chip |
|---|---|---|
| load | `k.load("spi.bin", keep=True, run=False)` | engine 1 is stopped and reset, its words are written and read back, its registers and pads are set up. The pads show their idle level, the program does not run yet |
| start | `k.start(1)` | the engine runs from the next clock. `k.start(1, 2)` starts two in the same clock |
| talk | `k.send(1, data)`, `k.recv(1)` | bytes to and from the FIFOs of this engine |
| stop | `k.stop(1)` | the engine stands still between two instructions. Pads, registers and FIFOs stay as they are |
| go on | `k.start(1)` | the program continues where it was |
| replace | `k.load("joybus.bin", keep=True)` | as load, after the pads of the old program are released (`uio`) or held at their idle level (`uo_out`); then it starts |
| remove | `k.remove(1)` | the pads are released or held in the same way, and the engine is reset |
| reload | `k.load("spi.bin", keep=True)` | starts from the beginning, with the first values of all its data |

`keep=True` is what leaves the other engines alone. Without it, `load()` stops all four first. The bytes behind each command are in the [host link specification](spec/hostif.md#6-procedures).

Stop a sender between two frames. A stop in the middle of a character leaves the line at the level of that moment, and the other side sees a broken character. In the demo the host waits until the UART's FIFO is empty (`EST0`, bit 14) and two more character times.

## 2. What is safe while other engines run

Safe:

| Action | Why the others do not notice | Shown by |
|---|---|---|
| Write program memory | memory has one access per clock, and each clock belongs to one engine. The host takes only accesses that the owner does not use | [jspe_arb.v](../src/jspe_arb.v), proofs `a_egnt` and `a_hgnt` in [RESULTS.md](../formal/RESULTS.md), section 3 |
| Start, stop or reset one engine | these commands carry one bit per engine | [jspe_link.v](../src/jspe_link.v), `test_stop_start_remove_reload` in [test_hotswap.py](../sw/tests/test_hotswap.py) |
| Set up the pads of the new program | one register per pad | [jspe_pins.v](../src/jspe_pins.v), section 3 |
| Read back what was written | read in short pieces, so that no other stream waits longer than 2 000 clocks | [host link specification, section 8](spec/hostif.md#8-stream-fifos-and-bandwidth), `test_c2_reload_while_streaming` in [test_uart.py](../test/test_uart.py) |

Not safe, or not possible:

| Action | What happens | What to do | Shown by |
|---|---|---|---|
| Change the slot map | the chip refuses it while any engine runs and sends an error notice. The new program then runs with the old map, for which its timing was not checked | programs with `.slots` (USB, LPC, S/PDIF and MII transmit, `can2b.s`): load them first, or stop all engines | `test_slot_map_is_refused_while_an_engine_runs` in [test_hotswap.py](../sw/tests/test_hotswap.py), proof `a_reg` of the link |
| Use a pad of a running program | the pad follows the program loaded last. Neither the chip nor `load()` checks this | assemble both together first | planted fault "pad" in [test_hotswap.py](../sw/tests/test_hotswap.py) |
| Write words of a running program | it executes them. The chip has no memory protection | assemble both together first; fixed data words: [memory map](spec/memmap.md) | planted fault "memory", on the simulator and the [RTL](../test/test_hotswap.py) |
| Load next to a program with input filters | every image sets the one filter register for all 16 inputs | the USB programs use it: load them last | `records()` in [jspe_asm.py](../sw/jspe_asm.py) |
| Load next to 10BASE-T | every image switches the feeder and the Ethernet receiver off before it writes memory | load the others first | the same function, decisions D252 and D422 |
| Two programs with a CRC or a scrambler | the chip has one shift register for it | one such program at a time | [jspe_lfsr.v](../src/jspe_lfsr.v), `scn_load.py check` in [scripts/](../scripts/README.md) |
| Two programs with the same signal flag | the eight flags are common to all engines | choose other flags | [jspe_sig.v](../src/jspe_sig.v) |
| Load next to a fast stream | a load holds the link for 6 000 to 21 000 clocks here. Meanwhile a sender lives on the 4 bytes in its FIFO, and a receiver that sends the host more than one byte per 500 clocks can lose some | lower the rate, or stop that engine for the load | [host link specification, section 8](spec/hostif.md#8-stream-fifos-and-bandwidth) |

Two engines can also work together: they read and write the same memory words and use the signal flags. There is no FIFO from engine to engine; the FIFOs lead to the host only. The [bridge programs](spec/programs/bridge_design.md) do it with a mailbox word or a ring buffer, tested on the RTL in [test_bridge.py](../test/test_bridge.py). This demo does not use it.

## 3. The demo

| Program | Engine | Words | Pads | Partner model |
|---|---|---|---|---|
| [uart_tx.s](spec/programs/uart_tx.s) at 115 200 baud | 0 | 0 to 7 | `uo_out[0]` | a receiver that compares each character |
| [spi_tgt.s](spec/programs/spi_tgt.s) | 1 | 8 to 27 | `uio[3:0]` | a controller at 1 MHz that reads 1 to 8 registers at a time |
| [i2c_regs.s](spec/programs/i2c_regs.s) with 16 registers | 2 | 104 to 159, 406 to 421 | `uio[6:5]` | a controller at 400 kHz that writes and reads registers and checks the bus timing |
| [joybus_dev.s](spec/programs/joybus_dev.s) | 1 | 9 to 98 | `uio[7]` | a console that asks for the identity and the state of the pad |

Nothing had to be swapped for lack of room. We chose the device side of SPI and I2C, because it needs no bytes from the host and so stays busy during a load. The UART is the sender only: a receiver would take a second engine. Joybus replaces SPI in its engine and over its words, and brings its own pad.

The slot map keeps its reset value, one memory access in four for each engine, from the first step to the last.

| Step | Action | Engines running | Exchanges checked so far, all good | Pads as when alone |
|---|---|---|---|---|
| 1 | load UART on engine 0, start it | 0 | UART 1 | yes |
| 2 | load SPI on engine 1, start it | 0, 1 | UART 9, SPI 15 | yes |
| 3 | load I2C on engine 2, stop UART, start I2C | 1, 2 | UART 14, SPI 38, I2C 2 | yes |
| 4 | start UART again | 0, 1, 2 | UART 15, SPI 44, I2C 4 | yes |
| 5 | stop SPI, load Joybus in its place, start it | 0, 1, 2 | UART 37, SPI 45, I2C 21, Joybus 8 | yes |

How "as when alone" is checked:

1. The chip is reset and gets only that one program, with the same loader and a live partner of its own.
2. The host sends it the same bytes, starts and stops at the same distance from its first start.
3. Value and direction of its pads are compared in every clock, from its start to its stop or to the end of the run. So are its bytes to the host.
4. Both sides are RTL runs in which all 24 output pad bits also equal the simulator in every clock.

| Program | Clocks compared | Clocks with other pads |
|---|---|---|
| UART, with its stop and second start | 199 386 | 0 |
| SPI | 76 078 | 0 |
| I2C | 128 162 | 0 |
| Joybus | 84 482 | 0 |

One condition: the start must fall on the same clock modulo 4, because an engine has its memory access in one clock of four. A start at another position can move an edge by a few clocks. The `.deadline` checks of the assembler hold for all four.

The check can fail. In the same run the host makes one mistake while UART, I2C and Joybus work:

| Mistake | I2C pads differ from | UART and Joybus |
|---|---|---|
| one word of the I2C program overwritten | 2 024 clocks after the write | not affected |
| the I2C data pad switched off | 732 clocks after the write | not affected |

The first is planted on the RTL too, and is found there as well. The comparison names the program and the clock, and the I2C controller reports wrong data.

The check also found something about our own bench. After the last register, `spi_tgt.s` has already fetched the word behind its table, and the first bit of it reaches the pad while the controller raises chip select. That word belongs to no program. The controller ignores the bit, but the pads are the same only if that word is the same, so both runs now start with the same memory.

## 4. What is not tested

- A board. The timing of the host here is that of the simulated link at 12.5 Mbaud, with no delay between two commands.
- Other sets of programs. The rules in section 2 say what to look at; the assembler checks engines, pads and words of any set.
- All four engines loaded one after another. Four programs at once from one image, each as when alone, are `test_c1_four_engines` in [test_concurrent.py](../test/test_concurrent.py).
