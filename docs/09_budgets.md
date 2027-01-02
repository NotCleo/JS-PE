# What each program uses, and what fits together

Before you add a protocol or combine two, look here, then run the fit checker.

- [1. Check a combination](#1-check-a-combination)
- [2. What the programs share](#2-what-the-programs-share)
- [3. Heavy programs and late edges](#3-heavy-programs-and-late-edges)
- [4. Budget of every program](#4-budget-of-every-program)
- [5. FIFOs and parts that exist once](#5-fifos-and-parts-that-exist-once)
- [6. Every pair](#6-every-pair)

Everything here comes from the assembler and [scripts/fit.py](../scripts/fit.py). `./cleo.sh budgets` writes the tables again; CI fails if they are stale.

## 1. Check a combination

```sh
./cleo.sh fit uart_tx uart_rx spi_ctrl
```

- **FITS**: the engines, words, pads and slots of each program, the options to assemble it with, and the pads that are left.
- **DOES NOT FIT**: every reason, and the option that helps if there is one.

Why the slots matter: an engine can fetch its next instruction only in its own clocks.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/01_concepts/memory_slots.dark.svg">
  <img alt="Three slot maps over 8 clocks: four engines read every 4 clocks, two every 2, one every clock" src="../diagrams/01_concepts/memory_slots.light.svg">
</picture>

The checker moves programs to free engines and free addresses by itself. It does not move pads, because your wiring decides those. At the end it assembles the whole image, so each `.deadline` is checked in the slot map of the combination.

| You want | Add |
|---|---|
| another slot map | `SLOTS=0,1,0,1` |
| an option of one program | `-D can2b.s:SLOTS=0` |
| another chip clock | `CLK_HZ=40000000` |
| two programs on one pad on purpose, such as a monitor | `--wired uio5,uio6` |
| no moving of engines and addresses | `--fixed` |
| the image too | `-o build/mine` |

Your own `.s` file works the same way: give its path.

What it cannot tell you:

- **The host link.** All engines share it. A program whose FIFO runs empty or full stops, or loses data, although it fits.
- **Programs without a `.deadline`.** The checker compares the memory wait with the one the program was written for, and says so. Their reaction time is covered by their tests.
- **Behaviour.** A combination that fits still needs a test with real traffic. The tested ones are in [protocols, section 4](07_protocols.md#4-combinations-that-have-been-run-together).

## 2. What the programs share

| Part | How many | What goes wrong |
|---|---|---|
| Engines | 4 | A fifth program has nowhere to run. |
| Memory | 512 words; code goes in words 0 to 421, fixed data regions above ([memory map](spec/memmap.md)) | Two programs at one address: the assembler refuses it. |
| Memory slots | 4, one each clock in turn; by default one per engine | An engine without a slot cannot run. With fewer slots it waits longer for each instruction. |
| Output pads | one owner each | The assembler refuses two owners. It says nothing if one program only listens. |
| Clock | one for the chip | A program with times in clocks runs at another rate. |
| CRC unit (LFSR) | 1 | Two users spoil each other's checksum. The assembler does not see it. |
| Signal flags | 8, G0 to G7 | One program wakes or stops the other. The assembler does not see it. |
| Memory feeder | 1 | One stream at a time (`eth_tx`, `spw_tx`). |
| Host link | 1, on `ui_in[3]`, `uo_out[4]` and `uo_out[5]` | These three pads are never free. |

Each engine has its own two FIFOs, 4 bytes deep. They are never shared.

**The slot map changes only while every engine is stopped.** The chip refuses the write while one runs ([host interface](spec/hostif.md)). So a program that needs another map means: stop all, set the map, start all. Any engine that has fewer slots in the new map waits longer for memory, so check all programs again with `SLOTS=`.

**One program can be loaded, stopped or replaced while the others run**, if the whole set fits. In the [demo with UART, SPI, I2C and Joybus](08_demo_hotswap.md) the pads of each program stayed the same in every clock as when it ran alone. It was simulated, not run on a board. Three things to know:

- Run `./cleo.sh fit` on the whole set first. Neither the chip nor the loader notices a pad or a memory word that is already in use.
- A few programs need an order, given in the last column of the [table](#4-budget-of-every-program).
- A set that needs another slot map (`SLOTS=`, or a program with `.slots`) must get it before the first engine starts.
- A load holds the host link for thousands of clocks. A fast stream can run empty or lose bytes meanwhile.

## 3. Heavy programs and late edges

These take most of the chip:

| Program | Why it is heavy |
|---|---|
| `eth_tx` (10BASE-T) | 20 or 40 MHz only; its frame buffer takes the rest of the memory. A smaller buffer (`-D eth_tx.s:FBUF_N=200`, 400 bytes) leaves room. The feeder reads memory only in slots that nobody uses, so busy neighbours can starve it. |
| `mii_tx` (Ethernet PHY) | two engines with two slots each: nothing else can run |
| `usb_ls`, `usb_hc` (USB) | 48 MHz only, two engines with two slots each: nothing else can run |
| `usb_sniff` | 48 MHz only, two slots: one more engine can run |
| `lpc`, `can2b` | two engines with two slots each. `can2b` has `SLOTS=0`, which gives slots back at a lower bit rate |
| `spdif_tx` | all four slots: runs alone |
| `i2s` with `DUPLEX=1` | at 48 kHz it needs two slots (`.slots 0, 1, 0, 1`) for its margin to the codec |

These have a limit that no `.deadline` shows, because the other side sets the edge:

| Program | Rule |
|---|---|
| `i2s`, `DUPLEX=1` | Slot map 0,1,0,1 at 48 kHz. With the default map the codec's data can arrive too late. |
| `spi_tgt` | The controller waits 8 clocks or more (160 ns at 50 MHz) from CS low to the first SCK edge. |
| `spi_mon` | CS rises 2 clocks or more (40 ns at 50 MHz) after the last SCK edge. |

The two SPI numbers already allow for an input edge that is seen one clock late ([verification, section 22](10_verification.md#22-input-edges-one-clock-late)). For your own program, add that clock yourself. Measured margins on the wire: [verification, section 16](10_verification.md#16-timing-margin).

## 4. Budget of every program

With the default options, at the clock the program is written for.

- **Pads**: `in` = only listens, `od` = open drain, needs a pull-up. Many can be changed: see the options in the program's header.
- **SRAM words**: code, then `+` reserved data words, such as a register file or a frame buffer.
- **Slot share**: memory slots of each engine, with the program's own slot map in brackets. 1/4 is the default map.
- **Clock**: the program was assembled at 20, 40, 48, 50 and 60 MHz, and the range shows what passed. "Any" = it follows the edges of the other side. "Else BIT" = at another clock you must give `BIT`, a time in clocks.
- **Tightest deadline margin**: clocks left of clocks allowed, for the closest `.deadline`. **0 is normal**: most programs state the worst case itself as the limit, so that any longer path fails to assemble. It does not mean that nothing is left on the wire. "None stated" = the program has no `.deadline`.
- **Can share the chip with**: how many of the other programs fit next to it as they are. Then what stops the rest, with the number of programs. "Pads" = both drive a pad. "Listens" = one listens to a pad that the other uses: that is your wiring, not an error.
- **Loading one by one**, in the same column: any order works unless a word in bold follows. **Load last**: every other image switches off the memory feeder that this program needs. **One image**: it needs its own slot map, which can only be set while all engines are stopped, and an input filter, which every other image clears. Stop all engines and load the whole set as one image. Details: [what is safe while other engines run](08_demo_hotswap.md#2-what-is-safe-while-other-engines-run).

<!-- budgets:begin -->

| Program | Engines | Pads | SRAM words | Slot share | Clock<br>(MHz) | Tightest<br>deadline<br>margin<br>(clk) | Can share the chip<br>with |
|---|---|---|---|---|---|---|---|
| `apa102` | 1 | uo6,<br>uo7 | 34 | 1/4 | 50; else<br>HALF | none<br>stated | 75 of 112; pads 29,<br>clock 4, slots 4 |
| `autobaud` | 1 | in ui7 | 75 | 1/4 | any | 0 of 1 | 94 of 112; listens<br>10, slots 6, memory<br>2 |
| `bridge_i2c_uart` | 2 | uo0,<br>uio5<br>od,<br>uio6 od | 31 | 2 x 1/4 | 50; else<br>UBIT | none<br>stated | 82 of 112; pads 15,<br>clock 4, slots 4,<br>engines 3, flags 2,<br>listens 2 |
| `bridge_uart_spi` | 2 | uio0,<br>uio1,<br>uio3;<br>in ui7 | 79 | 2 x 1/4 | 50; else<br>UBIT,<br>BIT | none<br>stated | 71 of 112; listens<br>18, pads 10, clock<br>4, slots 4, engines<br>3, flags 2 |
| `can` | 2 | uio4 od | 128 | 2 x 1/4 | 50; else<br>BIT | none<br>stated | 80 of 112; CRC 9,<br>pads 7, clock 4,<br>flags 4, slots 4,<br>listens 2, engines<br>1, memory 1 |
| `can2b` | 2 | uio4 od | 215 | 2 x 2/4 (0,1,0,1) | 50; else<br>BIT | 0 of 7 | 0 of 112; slots<br>107, clock 4,<br>engines 1 |
| `can2b SLOTS=0` | 2 | uio4 od | 215 | 2 x 1/4 | 50; else<br>BIT | 0 of 13 | 79 of 112; CRC 10,<br>pads 7, clock 4,<br>flags 4, slots 3,<br>listens 2, memory<br>2, engines 1 |
| `cec_fol` | 1 | uio7 od | 50 | 1/4 | 20 to 60 | none<br>stated | 101 of 112; slots<br>6, pads 4, memory 1 |
| `cec_init` | 1 | uio4 od | 73 | 1/4 | 20 to 60 | 0 of 5 | 92 of 112; pads 8,<br>slots 6, listens 4,<br>memory 2 |
| `crc32` | 1 | none | 19 | 1/4 | any | none<br>stated | 95 of 112; CRC 10,<br>slots 6, memory 1 |
| `dali` | 1 | uo6; in<br>ui6 | 54 | 1/4 | 20 to 60 | none<br>stated | 70 of 112; pads 24,<br>listens 11, slots<br>6, memory 1 |
| `dali_gear` | 1 | uo7; in<br>ui5 | 58 | 1/4 | 20 to 60 | none<br>stated | 89 of 112; pads 11,<br>slots 6, listens 5,<br>memory 1 |
| `dht` | 1 | uio4 od | 45 | 1/4 | 20 to 50 | 0 of 5 | 93 of 112; pads 8,<br>slots 6, listens 4,<br>memory 1 |
| `dht_dev` | 1 | uio7 od | 43 | 1/4 | 20 to 60 | 0 of 5 | 101 of 112; slots<br>6, pads 4, memory 1 |
| `dman_rx` | 1 | in ui6 | 28 | 1/4 | 40 to 60 | 0 of 17 | 87 of 112; listens<br>18, slots 6, memory<br>1 |
| `dman_tx` | 1 | uo6 | 15 | 1/4 | 20 to 60 | 1 of 6 | 81 of 112; pads 24,<br>slots 6, memory 1 |
| `dshot` | 1 | uo6 | 22 | 1/4 | 48 to 60 | 0 of 9 | 74 of 112; pads 21,<br>CRC 10, slots 6,<br>clock 1 |
| `em4100` | 2 | uo6; in<br>ui5 | 66 + 4 | 2 x 1/4 | 50; else<br>BIT | none<br>stated | 71 of 112; pads 24,<br>listens 7, clock 4,<br>slots 4, engines 1,<br>memory 1 |
| `eth_tx` | 1 | uio0,<br>uio1 | 18 + 404 | 1/4 | 20 or 40 | 0 of 1 | 0 of 112; memory<br>62, clock 28, pads<br>10, listens 10,<br>feeder 1, slots 1 |
| `eth_tx FBUF_N=200` | 1 | uio0,<br>uio1 | 18 + 200 | 1/4 | 20 or 40 | 0 of 1 | 61 of 112; clock<br>28, pads 10,<br>listens 10, feeder<br>1, slots 1, memory<br>1; **load last** |
| `freq` | 1 | in ui0 | 17 | 1/4 | 50; else<br>GATE | 2 of 7 | 102 of 112; clock<br>4, slots 4, listens<br>2 |
| `hcsr04` | 1 | uo6; in<br>ui6 | 22 | 1/4 | 20 to 60 | none<br>stated | 70 of 112; pads 24,<br>listens 11, slots<br>6, memory 1 |
| `hcsr04_dev` | 1 | uo7; in<br>ui5 | 14 | 1/4 | 20 to 60 | none<br>stated | 89 of 112; pads 11,<br>slots 6, listens 5,<br>memory 1 |
| `hx711` | 1 | uo6; in<br>ui6 | 46 | 1/4 | 20 to 50 | none<br>stated | 70 of 112; pads 24,<br>listens 11, slots<br>6, memory 1 |
| `hx711_dev` | 1 | uo7; in<br>ui5 | 38 | 1/4 | 20 to 60 | none<br>stated | 89 of 112; pads 11,<br>slots 6, listens 5,<br>memory 1 |
| `i2c_busw` | 1 | in<br>uio5,<br>uio6 | 25 | 1/4 | 20 to 60 | none<br>stated | 87 of 112; listens<br>13, slots 6, flags<br>5, memory 1 |
| `i2c_ctrl` | 1 | uio5<br>od,<br>uio6 od | 42 | 1/4 | 50; else<br>TLOW,<br>THIGH | none<br>stated | 90 of 112; pads 11,<br>clock 4, slots 4,<br>listens 3 |
| `i2c_eeprom` | 1 | uio5<br>od,<br>uio6 od | 98 + 264 | 1/4 | 20 to 60 | none<br>stated | 69 of 112; memory<br>22, pads 11, slots<br>6, listens 4 |
| `i2c_mc` | 1 | uio5<br>od,<br>uio6 od | 87 | 1/4 | 50; else<br>TLOW,<br>THIGH | none<br>stated | 87 of 112; pads 11,<br>clock 4, flags 4,<br>slots 4, listens 1,<br>memory 1 |
| `i2c_mon` | 1 | in<br>uio5,<br>uio6 | 39 | 1/4 | 20 to 60 | none<br>stated | 90 of 112; listens<br>15, slots 6, memory<br>1 |
| `i2c_pec` | 1 | uio5<br>od,<br>uio6 od | 76 | 1/4 | 50; else<br>TLOW,<br>THIGH | none<br>stated | 81 of 112; pads 11,<br>CRC 9, clock 4,<br>slots 4, listens 3 |
| `i2c_regs` | 1 | uio5<br>od,<br>uio6 od | 56 + 64 | 1/4 | any | none<br>stated | 89 of 112; pads 11,<br>slots 6, listens 4,<br>memory 2 |
| `i2c_tgt` | 1 | uio5<br>od,<br>uio6 od | 32 | 1/4 | any | none<br>stated | 90 of 112; pads 11,<br>slots 6, listens 4,<br>memory 1 |
| `i2s` | 1 | uo3,<br>uo6,<br>uo7 | 27 | 1/4 | 50; else<br>HALF,<br>FRAC | none<br>stated | 74 of 112; pads 30,<br>clock 4, slots 4 |
| `i2s DUPLEX=1` | 1 | uo3,<br>uo6,<br>uo7; in<br>ui6 | 31 | 1/4 | 50; else<br>HALF,<br>FRAC | none<br>stated | 64 of 112; pads 30,<br>listens 10, clock<br>4, slots 4 |
| `ir_rx` | 1 | in ui6 | 15 | 1/4 | 20 to 60 | none<br>stated | 87 of 112; listens<br>18, slots 6, memory<br>1 |
| `ir_tx` | 1 | uo6 | 15 | 1/4 | 20 to 60 | none<br>stated | 81 of 112; pads 24,<br>slots 6, memory 1 |
| `irda_rx` | 1 | in ui7 | 19 | 1/4 | 20 to 60 | none<br>stated | 91 of 112; listens<br>10, slots 6, flags<br>4, memory 1 |
| `irda_tx` | 1 | uo0 | 10 | 1/4 | 20 to 60 | 0 of 10 | 101 of 112; slots<br>6, pads 4, memory 1 |
| `irig_rx` | 1 | uo7; in<br>ui6 | 74 | 1/4 | 20 to 60 | none<br>stated | 77 of 112; listens<br>16, pads 11, slots<br>6, memory 2 |
| `irig_tx` | 1 | uo6 | 28 | 1/4 | 20 to 60 | none<br>stated | 81 of 112; pads 24,<br>slots 6, memory 1 |
| `iso7816` | 1 | uio4 od | 64 | 1/4 | 20 to 60 | none<br>stated | 92 of 112; pads 8,<br>slots 6, listens 4,<br>memory 2 |
| `j1850_pwm` | 2 | uo6; in<br>ui6 | 150 | 2 x 1/4 | 20 to 60 | none<br>stated | 57 of 112; pads 21,<br>listens 10, CRC 9,<br>slots 7, flags 5,<br>memory 2, engines 1 |
| `j1850_vpw` | 2 | uo6; in<br>ui6 | 171 | 2 x 1/4 | 20 to 60 | none<br>stated | 56 of 112; pads 21,<br>listens 10, CRC 9,<br>slots 7, flags 6,<br>memory 2, engines 1 |
| `joybus_dev` | 1 | uio7 od | 90 | 1/4 | 40 to 60 | 17 of 50 | 99 of 112; slots 6,<br>pads 4, memory 3 |
| `jtag_ctrl` | 1 | uio0,<br>uio1,<br>uio3;<br>in uio2 | 23 | 1/4 | 20 to 60 | 0 of 5 | 84 of 112; pads 12,<br>listens 10, slots 6 |
| `jtag_tap` | 1 | uio2;<br>in<br>uio0,<br>uio1,<br>uio3,<br>uio4 | 94 | 1/4 | any | none<br>stated | 72 of 112; listens<br>27, pads 6, slots<br>6, memory 1 |
| `lin_resp` | 1 | uo0; in<br>ui7 | 78 + 40 | 1/4 | 20 to 60 | none<br>stated | 87 of 112; listens<br>10, slots 6, memory<br>5, pads 4 |
| `lp_rx` | 1 | uio3;<br>in uio2 | 57 | 1/4 | 20 to 60 | none<br>stated | 85 of 112; listens<br>12, pads 8, slots<br>6, memory 1 |
| `lp_tx` | 1 | uio0,<br>uio1 | 28 | 1/4 | 20 to 60 | 3 of 4 | 85 of 112; pads 11,<br>listens 10, slots 6 |
| `lpc` | 2 | uio0,<br>uio1,<br>uio2,<br>uio3,<br>uio4,<br>uio5 | 144 | 2 x 2/4 (0,1,0,1) | 50; else<br>PER | none<br>stated | 0 of 112; slots<br>107, clock 4,<br>engines 1 |
| `ltc_rx` | 1 | in ui6 | 21 | 1/4 | 20 to 60 | none<br>stated | 87 of 112; listens<br>18, slots 6, memory<br>1 |
| `ltc_tx` | 1 | uo6 | 6 | 1/4 | 20 to 60 | none<br>stated | 81 of 112; pads 24,<br>slots 6, memory 1 |
| `manchester` | 2 | uo3; in<br>ui4 | 23 | 2 x 1/4 | 50; else<br>BIT | 0 of 10 | 101 of 112; clock<br>4, slots 4, pads 2,<br>engines 1 |
| `maple` | 1 | uio6,<br>uio7 | 138 | 1/4 | 50; else<br>HALF | none<br>stated | 88 of 112; pads 13,<br>clock 4, slots 4,<br>listens 2, memory 1 |
| `mdio_ctrl` | 1 | uio4,<br>uio5 | 48 | 1/4 | 20 to 60 | 0 of 5 | 82 of 112; pads 18,<br>slots 6, listens 5,<br>memory 1 |
| `mdio_phy` | 1 | uio5;<br>in uio4 | 45 + 33 | 1/4 | any | 0 of 17 | 82 of 112; listens<br>13, pads 10, slots<br>6, memory 1 |
| `meter` | 1 | in ui0 | 7 | 1/4 | any | none<br>stated | 103 of 112; slots<br>6, listens 2,<br>memory 1 |
| `mii_tx` | 2 | uio0,<br>uio1,<br>uio2,<br>uio3,<br>uio6;<br>in uio7 | 80 | 2 x 2/4 (0,1,0,1) | any | 0 of 3 | 0 of 112; slots<br>111, engines 1 |
| `nec` | 1 | in ui0 | 30 | 1/4 | 20 to 60 | none<br>stated | 103 of 112; slots<br>6, listens 2,<br>memory 1 |
| `onewire` | 1 | uio4 od | 56 | 1/4 | 50; else<br>V1, TC,<br>V2,<br>TRSTL | 0 of 5 | 85 of 112; CRC 9,<br>pads 7, clock 4,<br>slots 4, listens 3 |
| `onewire_dev` | 1 | uio7 od | 30 | 1/4 | 20 to 60 | 0 of 5 | 101 of 112; slots<br>6, pads 4, memory 1 |
| `ppm` | 1 | uo6 | 8 | 1/4 | 20 to 60 | none<br>stated | 81 of 112; pads 24,<br>slots 6, memory 1 |
| `ps2_dev` | 1 | uio5<br>od,<br>uio6 od | 70 | 1/4 | 20 to 60 | 0 of 5 | 90 of 112; pads 11,<br>slots 6, listens 4,<br>memory 1 |
| `ps2_host` | 1 | uio5<br>od,<br>uio6 od | 57 | 1/4 | 20 to 60 | 0 of 5 | 90 of 112; pads 11,<br>slots 6, listens 4,<br>memory 1 |
| `psi5_rx` | 1 | in ui6 | 37 | 1/4 | 20 to 60 | none<br>stated | 87 of 112; listens<br>18, slots 6, memory<br>1 |
| `psi5_tx` | 1 | uo6 | 25 | 1/4 | 20 to 60 | none<br>stated | 81 of 112; pads 24,<br>slots 6, memory 1 |
| `pwm` | 1 | uo6 | 19 | 1/4 | 50; else<br>PERIOD | 0 of 5 | 80 of 112; pads 24,<br>clock 4, slots 4 |
| `qi` | 2 | uo6; in<br>ui5 | 85 | 2 x 1/4 | 50; else<br>BIT | none<br>stated | 71 of 112; pads 24,<br>listens 7, clock 4,<br>slots 4, engines 1,<br>memory 1 |
| `qspi_smp` | 3 | in<br>uio0,<br>uio1,<br>uio3,<br>uio4,<br>uio5 | 24 | 3 x 1/4 | any | none<br>stated | 54 of 112; listens<br>33, engines 17,<br>flags 6, slots 2 |
| `quad` | 1 | in ui5,<br>ui6 | 39 | 1/4 | any | none<br>stated | 81 of 112; listens<br>24, slots 6, memory<br>1 |
| `quad_gen` | 1 | uo6,<br>uo7 | 21 | 1/4 | 50; else<br>STEP | none<br>stated | 75 of 112; pads 29,<br>clock 4, slots 4 |
| `sd_spi` | 1 | uio0,<br>uio1,<br>uio3;<br>in uio2 | 143 | 1/4 | 20 to 60 | none<br>stated | 73 of 112; pads 12,<br>CRC 10, listens 10,<br>slots 6, memory 1 |
| `sent_rx` | 1 | in ui6 | 77 | 1/4 | 20 to 60 | none<br>stated | 78 of 112; listens<br>16, CRC 10, slots<br>6, memory 2 |
| `sent_tx` | 1 | uo6 | 58 | 1/4 | 40 to 60 | none<br>stated | 74 of 112; pads 21,<br>CRC 10, slots 6,<br>memory 1 |
| `spdif_rx` | 1 | in ui6 | 38 | 1/4 | 50 or 60 | none<br>stated | 86 of 112; listens<br>18, clock 4, slots<br>4 |
| `spdif_tx` | 1 | uo6 | 34 | 4/4 (0,0,0,0) | 48 to 60 | 0 of 6 | 0 of 112; slots<br>111, clock 1 |
| `spi_3wt` | 1 | uio1;<br>in<br>uio0,<br>uio3 | 44 | 1/4 | any | 0 of 5 | 84 of 112; pads 11,<br>listens 11, slots 6 |
| `spi_chain` | 1 | uio2;<br>in<br>uio0,<br>uio1,<br>uio3 | 22 | 1/4 | any | none<br>stated | 84 of 112; listens<br>16, pads 6, slots 6 |
| `spi_ctrl` | 1 | uio0,<br>uio1,<br>uio3;<br>in uio2 | 18 | 1/4 | 20 to 60 | none<br>stated | 84 of 112; pads 12,<br>listens 10, slots 6 |
| `spi_dsmp` | 1 | in<br>uio0,<br>uio1,<br>uio3 | 5 | 1/4 | any | none<br>stated | 84 of 112; listens<br>19, slots 6, flags<br>3 |
| `spi_flash` | 2 | uio2;<br>in<br>uio0,<br>uio1,<br>uio3 | 192 + 145 | 2 x 1/4 | 20 to 60 | 0 of 5 | 70 of 112; listens<br>13, flags 10, slots<br>7, memory 6, pads<br>5, engines 1 |
| `spi_hd` | 1 | uio0,<br>uio1,<br>uio3 | 30 | 1/4 | 20 to 60 | none<br>stated | 86 of 112; pads 12,<br>listens 8, slots 6 |
| `spi_mon` | 2 | in<br>uio0,<br>uio1,<br>uio2,<br>uio3 | 14 | 2 x 1/4 | any | 0 of 17 | 83 of 112; listens<br>21, slots 7,<br>engines 1 |
| `spi_mw` | 1 | uio0,<br>uio1,<br>uio3;<br>in uio2 | 58 | 1/4 | 20 to 60 | none<br>stated | 84 of 112; pads 12,<br>listens 10, slots 6 |
| `spi_mwt` | 1 | uio2;<br>in<br>uio0,<br>uio1,<br>uio3 | 104 + 64 | 1/4 | 20 to 60 | 2 of 7 | 79 of 112; listens<br>15, slots 6, flags<br>5, pads 5, memory 2 |
| `spi_ssi` | 1 | uio0,<br>uio1,<br>uio3;<br>in uio2 | 34 | 1/4 | 20 to 60 | none<br>stated | 84 of 112; pads 12,<br>listens 10, slots 6 |
| `spi_ssit` | 1 | uio2;<br>in<br>uio0,<br>uio1,<br>uio3 | 18 | 1/4 | any | none<br>stated | 84 of 112; listens<br>16, pads 6, slots 6 |
| `spi_tgt` | 1 | uio2;<br>in<br>uio0,<br>uio1,<br>uio3 | 20 | 1/4 | any | 0 of 5 | 84 of 112; listens<br>16, pads 6, slots 6 |
| `spi_wtgt` | 1 | uio2;<br>in<br>uio0,<br>uio1,<br>uio3 | 29 | 1/4 | any | none<br>stated | 84 of 112; listens<br>16, pads 6, slots 6 |
| `spw_rx` | 1 | in ui5,<br>ui6 | 4 | 1/4 | any | none<br>stated | 81 of 112; listens<br>24, slots 6, memory<br>1 |
| `spw_tx` | 1 | uo6,<br>uo7 | 8 | 1/4 | 20 to 60 | 14 of 19 | 76 of 112; pads 29,<br>slots 6, feeder 1;<br>**load last** |
| `ssi` | 1 | uo6; in<br>ui6 | 69 | 1/4 | 20 to 60 | 7 of 24 | 69 of 112; pads 24,<br>listens 11, slots<br>6, memory 2 |
| `ssi_enc` | 1 | uo7; in<br>ui5 | 18 | 1/4 | 20 to 60 | none<br>stated | 89 of 112; pads 11,<br>slots 6, listens 5,<br>memory 1 |
| `stepdir` | 1 | uo6,<br>uo7; in<br>ui6 | 35 | 1/4 | 20 to 60 | 0 of 9 | 66 of 112; pads 29,<br>listens 10, slots<br>6, memory 1 |
| `swd_dp` | 1 | uio1;<br>in uio3 | 227 | 1/4 | any | none<br>stated | 82 of 112; listens<br>11, pads 10,<br>engines 4, slots 4,<br>memory 1 |
| `swd_host` | 1 | uio1,<br>uio3 | 68 | 1/4 | 20 to 60 | 0 of 5 | 83 of 112; pads 12,<br>listens 10, slots<br>6, memory 1 |
| `swim` | 1 | uio4 od | 151 | 1/4 | 40 to 60 | 2 of 11 | 91 of 112; pads 8,<br>slots 6, listens 4,<br>memory 3 |
| `swo_man` | 1 | in ui7 | 6 | 1/4 | 50; else<br>BIT | 28 of 37 | 94 of 112; listens<br>10, clock 4, slots<br>4 |
| `tdm` | 2 | uo3,<br>uo6,<br>uo7; in<br>ui4,<br>ui5,<br>ui6 | 59 | 2 x 1/4 | 50; else<br>HALF,<br>FRAC | none<br>stated | 63 of 112; pads 30,<br>listens 10, clock<br>4, slots 4, engines<br>1 |
| `tm1637` | 1 | uo6,<br>uio4 od | 62 | 1/4 | 20 to 60 | none<br>stated | 68 of 112; pads 32,<br>slots 6, listens 4,<br>memory 2 |
| `uart_brk` | 1 | in ui7 | 21 | 1/4 | 20 to 60 | 4 of 14 | 95 of 112; listens<br>10, slots 6, memory<br>1 |
| `uart_frm` | 1 | uo0,<br>uo1 | 29 | 1/4 | 20 to 60 | 0 of 17 | 101 of 112; slots<br>6, pads 4, memory 1 |
| `uart_gap` | 1 | in ui7 | 21 | 1/4 | 20 to 60 | none<br>stated | 95 of 112; listens<br>10, slots 6, memory<br>1 |
| `uart_hd` | 1 | uio4 od | 55 | 1/4 | 20 to 60 | none<br>stated | 93 of 112; pads 8,<br>slots 6, listens 4,<br>memory 1 |
| `uart_maj` | 1 | in ui7 | 34 | 1/4 | 20 to 60 | 5 of 6 | 91 of 112; listens<br>10, slots 6, flags<br>4, memory 1 |
| `uart_md` | 1 | in ui7 | 24 | 1/4 | 48 to 60 | 1 of 6 | 95 of 112; listens<br>10, slots 6, clock<br>1 |
| `uart_mon` | 2 | in ui6,<br>ui7 | 12 | 2 x 1/4 | 20 to 60 | 0 of 1 | 75 of 112; listens<br>28, slots 7,<br>engines 1, memory 1 |
| `uart_rx` | 1 | in ui7 | 8 | 1/4 | 20 to 60 | 0 of 1 | 95 of 112; listens<br>10, slots 6, memory<br>1 |
| `uart_tx` | 1 | uo0 | 8 | 1/4 | 20 to 60 | 0 of 10 | 101 of 112; slots<br>6, pads 4, memory 1 |
| `usb_hc` | 2 | uio4,<br>uio5 | 158 + 10 | 2 x 2/4 (0,1,0,1) | 48 only | none<br>stated | 0 of 112; slots 86,<br>clock 23, engines 3 |
| `usb_ls` | 2 | uio4,<br>uio5,<br>uio6 | 147 | 2 x 2/4 (0,1,0,1) | 48 only | none<br>stated | 0 of 112; slots 86,<br>clock 23, engines 3 |
| `usb_sniff` | 1 | in<br>uio4,<br>uio5 | 74 | 2/4 (0,1,0,1) | 48 only | none<br>stated | 58 of 112; clock<br>23, listens 16,<br>slots 10, CRC 5;<br>**one image** |
| `wiegand_rx` | 1 | in ui5,<br>ui6 | 45 | 1/4 | 20 to 60 | none<br>stated | 81 of 112; listens<br>24, slots 6, memory<br>1 |
| `wiegand_tx` | 1 | uo6,<br>uo7 | 19 | 1/4 | 20 to 60 | none<br>stated | 76 of 112; pads 29,<br>slots 6, memory 1 |
| `ws2812` | 1 | uo2 | 9 | 1/4 | 50; else<br>THIRD | 0 of 6 | 104 of 112; clock<br>4, slots 4 |

<!-- budgets:end -->

## 5. FIFOs and parts that exist once

"To the engine" = the host must keep it fed. "From the engine" = the host must read it.

<!-- shared:begin -->

| Program | Host FIFOs | Parts that exist once |
|---|---|---|
| `apa102` | to the engine | none |
| `autobaud` | from the engine | none |
| `bridge_i2c_uart` | none | signal flags G0 |
| `bridge_uart_spi` | from the engine | signal flags G0 |
| `can` | both | CRC unit; signal flags G0, G1, G2 |
| `can2b` | both | CRC unit; signal flags G0, G1, G2 |
| `can2b SLOTS=0` | both | CRC unit; signal flags G0, G1, G2 |
| `cec_fol` | from the engine | none |
| `cec_init` | both | none |
| `crc32` | both | CRC unit |
| `dali` | both | none |
| `dali_gear` | both | none |
| `dht` | both | none |
| `dht_dev` | both | none |
| `dman_rx` | from the engine | none |
| `dman_tx` | both | none |
| `dshot` | both | CRC unit |
| `em4100` | both | none |
| `eth_tx` | to the engine | memory feeder |
| `eth_tx FBUF_N=200` | to the engine | memory feeder |
| `freq` | from the engine | none |
| `hcsr04` | both | none |
| `hcsr04_dev` | to the engine | none |
| `hx711` | both | none |
| `hx711_dev` | both | none |
| `i2c_busw` | from the engine | signal flags G4, G5 |
| `i2c_ctrl` | both | none |
| `i2c_eeprom` | from the engine | none |
| `i2c_mc` | both | signal flags G4, G5 |
| `i2c_mon` | from the engine | none |
| `i2c_pec` | both | CRC unit |
| `i2c_regs` | from the engine | none |
| `i2c_tgt` | both | none |
| `i2s` | to the engine | none |
| `i2s DUPLEX=1` | both | none |
| `ir_rx` | from the engine | none |
| `ir_tx` | to the engine | none |
| `irda_rx` | from the engine | signal flags G7 |
| `irda_tx` | to the engine | none |
| `irig_rx` | from the engine | none |
| `irig_tx` | both | none |
| `iso7816` | both | none |
| `j1850_pwm` | both | CRC unit; signal flags G5, G6, G7 |
| `j1850_vpw` | both | CRC unit; signal flags G4, G5, G6, G7 |
| `joybus_dev` | both | none |
| `jtag_ctrl` | both | none |
| `jtag_tap` | from the engine | none |
| `lin_resp` | from the engine | none |
| `lp_rx` | from the engine | none |
| `lp_tx` | to the engine | none |
| `lpc` | both | signal flags G0, G1, G2 |
| `ltc_rx` | from the engine | none |
| `ltc_tx` | both | none |
| `manchester` | both | none |
| `maple` | both | none |
| `mdio_ctrl` | both | none |
| `mdio_phy` | from the engine | none |
| `meter` | from the engine | none |
| `mii_tx` | both | signal flags G0, G1 |
| `nec` | from the engine | none |
| `onewire` | both | CRC unit |
| `onewire_dev` | both | none |
| `ppm` | to the engine | none |
| `ps2_dev` | both | none |
| `ps2_host` | both | none |
| `psi5_rx` | from the engine | none |
| `psi5_tx` | both | none |
| `pwm` | to the engine | none |
| `qi` | both | none |
| `qspi_smp` | from the engine | signal flags G3, G4, G5 |
| `quad` | both | none |
| `quad_gen` | to the engine | none |
| `sd_spi` | both | CRC unit |
| `sent_rx` | from the engine | CRC unit |
| `sent_tx` | both | CRC unit |
| `spdif_rx` | from the engine | none |
| `spdif_tx` | both | none |
| `spi_3wt` | none | none |
| `spi_chain` | both | none |
| `spi_ctrl` | both | none |
| `spi_dsmp` | from the engine | signal flags G2, G3 |
| `spi_flash` | from the engine | signal flags G0, G1, G2, G3 |
| `spi_hd` | both | none |
| `spi_mon` | from the engine | none |
| `spi_mw` | both | none |
| `spi_mwt` | from the engine | signal flags G4 |
| `spi_ssi` | both | none |
| `spi_ssit` | both | none |
| `spi_tgt` | none | none |
| `spi_wtgt` | both | none |
| `spw_rx` | from the engine | none |
| `spw_tx` | both | memory feeder |
| `ssi` | both | none |
| `ssi_enc` | both | none |
| `stepdir` | both | none |
| `swd_dp` | from the engine | none |
| `swd_host` | both | none |
| `swim` | both | none |
| `swo_man` | from the engine | none |
| `tdm` | both | none |
| `tm1637` | both | none |
| `uart_brk` | from the engine | none |
| `uart_frm` | both | none |
| `uart_gap` | from the engine | none |
| `uart_hd` | both | none |
| `uart_maj` | from the engine | signal flags G6 |
| `uart_md` | from the engine | none |
| `uart_mon` | from the engine | none |
| `uart_rx` | from the engine | none |
| `uart_tx` | to the engine | none |
| `usb_hc` | both | CRC unit; signal flags G0, G1, G2, G3; input filter on uio4, uio5 |
| `usb_ls` | from the engine | CRC unit; signal flags G0, G1, G2, G3; input filter on uio4, uio5 |
| `usb_sniff` | from the engine | CRC unit; input filter on uio4, uio5 |
| `wiegand_rx` | from the engine | none |
| `wiegand_tx` | both | none |
| `ws2812` | to the engine | none |

<!-- shared:end -->

## 6. Every pair

[budget_pairs.csv](budget_pairs.csv) has one row and one column per program, and a letter where they meet. If there are several reasons, it shows the hardest. A pair that fits says nothing about three programs: run the checker.

<!-- pairs:begin -->

| Result for a pair | Letter in the file | Pairs |
|---|---|---|
| fits | `.` | 4439 |
| more than four engines | `e` | 23 |
| an engine gets no memory slot, or too few | `s` | 604 |
| no common clock without a new time constant | `c` | 94 |
| memory: more words than there are, or two at a fixed place | `m` | 90 |
| both use the CRC unit | `l` | 50 |
| both use the memory feeder | `f` | 1 |
| both use the same signal flag | `g` | 30 |
| both drive the same pad | `p` | 552 |
| one listens to a pad that the other uses (`--wired` allows it) | `w` | 445 |

<!-- pairs:end -->
