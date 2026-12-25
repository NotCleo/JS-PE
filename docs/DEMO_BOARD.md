# Demo board: Cleo on the Tiny Tapeout RP2350 board

How to select Cleo (`tt_um_notcleo_jspe`) on the Tiny Tapeout RP2350 demo board, clock it, reset it, and drive its 3-pin host link from MicroPython to load `uart_tx.s` + `uart_rx.s` and run a UART echo.

**Nothing here has run on hardware: the chip has not been made yet.** The script runs against the instruction-set simulator in CI ([sw/tests/test_demo_board.py](https://github.com/NotCleo/JS-PE/blob/main/sw/tests/test_demo_board.py)), at 50, 48, 40 and 25 MHz. The board facts come from reading source code on 2026-12-17: tt-micropython-firmware `f2e54eb`, tt-demo-pcb `bbf3dd1`, MicroPython `483a622`, pico-sdk `079c6f3`. Items marked **[unconfirmed]** or **[inferred]** are listed again in section 11.

Other pages: [HOST_INTERFACE.md](https://github.com/NotCleo/JS-PE/blob/main/docs/HOST_INTERFACE.md) (the link protocol), [host/examples/README.md](https://github.com/NotCleo/JS-PE/blob/main/host/examples/README.md) (the other demos).

## 0. At a glance

| Step | What | Call / setting |
|---|---|---|
| 1 | Select the project | `tt.shuttle.tt_um_notcleo_jspe.enable()` |
| 2 | Hold reset | `tt.reset_project(True)` |
| 3 | Clock | `tt.clock_project_PWM(50_000_000)` (40 MHz for Ethernet images) |
| 4 | Make the link UART exact | `f = machine.freq()`, then `machine.freq(f, f)` |
| 5 | Open the link | `UART(1, baudrate=CLK // 16, tx=Pin(20), rx=Pin(37), cts=Pin(38), flow=UART.CTS)` |
| 6 | Release reset | `tt.reset_project(False)` |
| 7 | Talk to Cleo | `ESC 0x74` (SYNC), then replay the assembler's `.bin`: RST, REG, MEM (the word list) + read-back, EXEC, RUN |
| 8 | Echo | `SEL 0` + data out of `uo_out[0]`; bytes on `ui_in[1]` come back as stream 1 |

## 1. Block diagram

```mermaid
flowchart LR
  subgraph RP["RP2350 on the demo board"]
    direction TB
    PWM["PWM on GPIO16<br/>(project clk)"]
    RSTP["GPIO14<br/>(rst_n)"]
    U1["UART1 = host link<br/>TX GPIO20 · RX GPIO37 · CTS GPIO38"]
    U0["UART0 = echo partner<br/>TX GPIO18 · RX GPIO33"]
  end
  subgraph CLEO["Cleo · tt_um_notcleo_jspe"]
    direction TB
    LINK["Host link parser"]
    E0["Engine 0<br/>uart_tx.s"]
    E1["Engine 1<br/>uart_rx.s"]
  end
  PWM -. "① clk 50 MHz" .-> CLEO
  RSTP -. "① rst_n" .-> CLEO
  U1 -- "② H_RX ui_in[3]: SYNC, load" --> LINK
  LINK -- "③ H_TX uo_out[4]: replies, streams" --> U1
  LINK -. "H_RDY uo_out[5], 0 = ready" .-> U1
  LINK -- "④ SEL 0 + data" --> E0
  E0 -- "④ TXD uo_out[0]" --> U0
  U0 -- "⑤ RXD ui_in[1]" --> E1
  E1 -- "⑥ stream 1" --> LINK
  linkStyle 0,1,4 stroke:#E07B00,stroke-width:2px,stroke-dasharray:5 4
  linkStyle 2,3,5,8 stroke:#1F6FEB,stroke-width:2px
  linkStyle 6,7 stroke:#2DA44E,stroke-width:2px
```

| Colour | Path |
|---|---|
| Orange, dashed | Control: clock, reset, H_RDY flow control |
| Blue | Host link data (commands, replies, engine streams) |
| Green | The UART line under test (Cleo pads to the RP2350's UART0) |

1. The RP2350 drives `clk` (PWM) and holds `rst_n` low while the link UART comes up.
2. The host sends `SYNC`, then loads the image over H_RX.
3. Cleo answers on H_TX (ID, memory read-back) and later sends engine streams there. H_RDY low means Cleo can take a data byte.
4. The host selects engine 0 and sends bytes; `uart_tx.s` puts them on `uo_out[0]`, which the RP2350's UART0 receives.
5. UART0 sends bytes into `ui_in[1]`; `uart_rx.s` on engine 1 receives them.
6. Engine 1 streams them to the host, which sends them back through step 4: that is the echo.

## 2. Before you start

| Item | Setting | Source |
|---|---|---|
| Firmware | TT MicroPython SDK UF2 from the releases page (hold BOOT, copy the UF2). Updating erases the board's files, `config.ini` included | [firmware README, Installation](https://github.com/TinyTapeout/tt-micropython-firmware#installation), [ETR demo board guide](https://tinytapeout.com/guides/get-started-demoboard-etr/) |
| Shuttle support | The firmware only knows projects from the shuttle index files it ships. Its release list ends at `ttihp26a ttihp0p4`, with no `ttihp27a` yet **[unconfirmed for Cleo's shuttle]** | [release.yml TT_RUNS_SUPPORTED](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/.github/workflows/release.yml#L11) |
| DIP switches | All `ui_in` switches **off**: the RP2350 drives `ui_in[1]` and `ui_in[3]` | [ETR guide](https://tinytapeout.com/guides/get-started-demoboard-etr/) (inputs are driven by the RP2350 or by switches and Pmods, not both), [HOST_INTERFACE.md section 10](https://github.com/NotCleo/JS-PE/blob/main/docs/HOST_INTERFACE.md) |
| Pmods | None for this demo. With a Pmod that drives `ui_in` (for example the Ethernet Pmod), use `mode = ASIC_MANUAL_INPUTS` (section 9) | [firmware config.md](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/config.md), [host/coldstart.py](https://github.com/NotCleo/JS-PE/blob/main/host/coldstart.py) |
| Files on the board | `uart.bin` (section 7) and `host/jspe.py`: `mpremote cp uart.bin host/jspe.py :`, then `mpremote run host/examples/tt_demoboard/cleo_uart_echo.py` (section 8) | [host/examples/README.md](https://github.com/NotCleo/JS-PE/blob/main/host/examples/README.md) |
| TT Commander | Holds the board's serial port while connected; disconnect it before using `mpremote` **[inferred]** | [ETR guide](https://tinytapeout.com/guides/get-started-demoboard-etr/) (Commander uses Web Serial) |

Hardware required:

| Item | Needed for | Link |
|---|---|---|
| Tiny Tapeout demo board (RP2350) with the Cleo chip | everything on the ASIC | [TT demo board guide](https://tinytapeout.com/guides/get-started-demoboard-etr/) |
| PC with Python 3.11+ | assembler, simulator, tests | — |

## 3. Select the project

| Way | How | Source |
|---|---|---|
| TT Commander | [commander.tinytapeout.com](https://commander.tinytapeout.com/) in Chrome, Edge, Opera or Brave: CONNECT TO BOARD, check the detected shuttle, pick the project in the drop-down, SELECT | [ETR guide](https://tinytapeout.com/guides/get-started-demoboard-etr/) |
| REPL | `tt = DemoBoard.get()` then `tt.shuttle.tt_um_notcleo_jspe.enable()`; search with `tt.shuttle.find('notcleo')` | [demoboard.py `get`](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/src/ttboard/demoboard.py#L59), [project_mux.py `enable`](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/src/ttboard/project_mux.py#L525), [`find`](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/src/ttboard/project_mux.py#L624) |
| By address | `tt.shuttle[N].enable()` (N = project address on the shuttle) **[unconfirmed: N is only known once the shuttle is laid out]** | [firmware README, Selecting and loading projects](https://github.com/TinyTapeout/tt-micropython-firmware#selecting-and-loading-projects) |
| Boot default | `config.ini` `[DEFAULT] project = tt_um_notcleo_jspe` | [firmware config.md](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/config.md) |

What `enable()` does that matters here ([project_mux.py L525](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/src/ttboard/project_mux.py#L525), [demoboard.py `apply_user_config` L507](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/src/ttboard/demoboard.py#L507)):

| Effect | Consequence for Cleo |
|---|---|
| Refuses a design whose `danger_level` is not safe unless `force=True` | If the shuttle index marks Cleo otherwise, call `enable(force=True)` **[unconfirmed]** |
| Pulses the mux, then applies `config.ini`. With no `[tt_um_notcleo_jspe]` section it resets the system clock to `rp_clock_frequency` (125 MHz by default), toggles reset once, and starts the PWM clock at the shuttle index's `clock_hz` | Call `reset_project(True)`, `clock_project_PWM()` and `machine.freq()` **after** `enable()`, never before |

## 4. Clock

`tt.clock_project_PWM(hz)` ([demoboard.py L340](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/src/ttboard/demoboard.py#L340)) turns on RP clock drive, picks a system clock with `_get_best_rp2040_freq` ([L449](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/src/ttboard/demoboard.py#L449)), sets it with `machine.freq(f)` ([platform/rp2.py L80](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/src/ttboard/util/platform/rp2.py#L80)) and runs PWM on GPIO16 ([gpio_map_dbv3.py L90](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/src/ttboard/pins/gpio_map_dbv3.py#L90)).

The catch is the link UART. Cleo's link bit is exactly 16 `clk` after reset, so the host baud must be exactly `clk / 16` ([HOST_INTERFACE.md section 1](https://github.com/NotCleo/JS-PE/blob/main/docs/HOST_INTERFACE.md), [PINS.md section 2](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/PINS.md)). The RP2350 UART runs from `clk_peri`, which `machine.freq(f)` sets to 48 MHz ([pico-sdk clocks.c, `set_sys_clock_pll`](https://github.com/raspberrypi/pico-sdk/blob/079c6f39023649b154152db30f1d781e884879bc/src/rp2_common/hardware_clocks/clocks.c#L391-L426)). `machine.freq(f, f)` then moves `clk_peri` onto the system PLL ([MicroPython modmachine.c, `mp_machine_set_freq`](https://github.com/micropython/micropython/blob/483a622c44df09ef52c32381fddf0a32d605b9fd/ports/rp2/modmachine.c#L105-L149)).

| `clk` | Sys clock the firmware picks (computed by running its function) | Link baud (`clk/16`) | UART baud with `clk_peri` 48 MHz | With `machine.freq(f, f)` | Use for |
|---|---|---|---|---|---|
| **50 MHz** | 100 MHz (PWM ÷2) | 3.125 Mbaud | 3.000 Mbaud, **−4 %: do not use** | 3.125 Mbaud, exact | Default (`info.yaml` `clock_hz: 50000000`) |
| 48 MHz | 96 MHz | 3.000 Mbaud | 3.000 Mbaud, exact | exact | Most scripts in `host/examples` |
| **40 MHz** | 80 MHz | 2.500 Mbaud | 2.494 Mbaud, −0.26 % (works, not exact) | 2.500 Mbaud, exact | Ethernet images (`CLK_HZ=40000000`) |

Baud errors are computed with the pico-sdk divider formula ([uart.c, `uart_set_baudrate`](https://github.com/raspberrypi/pico-sdk/blob/079c6f39023649b154152db30f1d781e884879bc/src/rp2_common/hardware_uart/uart.c#L155-L180)); nothing was measured on a board.

**How bad is −4 %?** Over the 9.5 bits from the start edge to the middle of the stop bit it adds up to 0.4 bit, and 0.5 bit is the limit. With the ideal edges of the simulator the echo script still passes; on a board, pad delays and the UART's 1/16-bit sampling use up part of the last 0.1 bit (32 ns). Treat it as broken, even if it seems to work.

| Rule | Why |
|---|---|
| Assemble with `-D CLK_HZ=` equal to the clock you drive | The `.bin` CLK record is checked by the loader; program bit timings are built from `CLK_HZ` ([HOSTIF.md section 7](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/HOSTIF.md#7-load-image-bin)) |
| Call `machine.freq(f, f)`, with `f = machine.freq()`, **after** every firmware call that may change the system clock (`enable()`, `clock_project_PWM()`, `reset_system_clock()`), and before creating the UARTs | Those calls use `machine.freq(f)`, which puts `clk_peri` back on 48 MHz |
| Read `f` back; do not assume `2 * clk` | The firmware picks `f = k * clk` with an even `k`: 2 at 40, 48 and 50 MHz, but 4 at 25 MHz (100 MHz) and 12 at 10 MHz (120 MHz). Its PWM divider is set for that `f`, so another system clock would give the chip a wrong `clk`. The link is exact for every whole `k` |
| Do it with the project in reset | Re-setting the PLL can glitch the PWM clock for a moment **[inferred]** |
| Optional `config.ini` `[tt_um_notcleo_jspe] clock_frequency = 50e6` | Firmware then starts the clock on `enable()`; you still need `machine.freq(f, f)` ([config.md](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/config.md)) |

`machine.freq(f, f)` is in MicroPython `master`; the firmware's release workflow builds MicroPython from its default branch, so a recent UF2 should have it **[unconfirmed on the UF2 you flash: if it raises `TypeError`, the build is older]** ([release.yml](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/.github/workflows/release.yml)). 100 MHz and 80 MHz as RP2350 system clocks were not tried on hardware.

## 5. Reset

| Call | Effect | Source |
|---|---|---|
| `tt.reset_project(True)` | `rst_n` (GPIO14) becomes an output, driven low | [demoboard.py L267](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/src/ttboard/demoboard.py#L267) |
| `tt.reset_project(False)` | Drives high, then makes the pin an input (board pull-up and button hold it high) | same |
| `config.ini` `start_in_reset = yes` | Project held in reset when enabled | [config.md](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/config.md) |

Cleo-specific order ([HOST_INTERFACE.md section 10](https://github.com/NotCleo/JS-PE/blob/main/docs/HOST_INTERFACE.md), [host/examples/uart.py](https://github.com/NotCleo/JS-PE/blob/main/host/examples/uart.py)): hold reset, open the link UART so H_RX idles high, then release. H_RX low after reset reads as a break and gives `ESC 0x8C` ([HOSTIF.md section 9](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/HOSTIF.md#9-errors)). After reset all engines are stopped, `LINK` = 16 clk per bit, no stream is selected, and every pad is off; anything loaded before is gone.

## 6. Pin map

RP2350 GPIO numbers from the firmware's demo board v3 map ([gpio_map_dbv3.py L90](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/src/ttboard/pins/gpio_map_dbv3.py#L90)); they match the pin numbers in the demo PCB README table ([tt-demo-pcb README, RP2 Pinout](https://github.com/TinyTapeout/tt-demo-pcb/blob/bbf3dd1f771d5aed249b07ddf130b3ddc8261d60/README.md#rp2-pinout)). Peripheral functions from pico-sdk `io_bank0.h` ([RP2350 io_bank0.h](https://github.com/raspberrypi/pico-sdk/blob/079c6f39023649b154152db30f1d781e884879bc/src/rp2350/hardware_regs/include/hardware/regs/io_bank0.h)).

| TT pin | RP2350 | Cleo use (this demo) | RP2350 function used |
|---|---|---|---|
| `clk` | GPIO16 | project clock | PWM |
| `rst_n` | GPIO14 | reset | GPIO |
| `ui_in[0..7]` | GPIO17..24 | `ui_in[3]` = **H_RX**; `ui_in[1]` = UART RXD (`uart_rx.s` `RXPIN=1`) | GPIO20 = UART1 TX; GPIO18 = UART0 TX (aux function) |
| `uo_out[0..7]` | GPIO33..40 | `uo_out[0]` = UART TXD; `uo_out[4]` = **H_TX**; `uo_out[5]` = **H_RDY** (0 = ready) | GPIO33 = UART0 RX; GPIO37 = UART1 RX; GPIO38 = UART1 CTS |
| `uio[0..7]` | GPIO25..32 | unused here (inputs, no RP drive) | none |
| Project mux | GPIO0 (ena), 1 (nrst), 2 (inc) | used by `enable()` | GPIO |

Host link pins are fixed in Cleo ([PINS.md section 2](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/PINS.md#2-fixed-pins-host-link-d031)). MicroPython accepts these UART pins: TX even, RX odd, CTS `pin & 3 == 2`, all in the right UART block ([machine_uart.c L71-L80](https://github.com/micropython/micropython/blob/483a622c44df09ef52c32381fddf0a32d605b9fd/ports/rp2/machine_uart.c#L71-L80)), and selects the aux UART function on GPIO18 ([L417](https://github.com/micropython/micropython/blob/483a622c44df09ef52c32381fddf0a32d605b9fd/ports/rp2/machine_uart.c#L417)).

[host/examples/uart.py](https://github.com/NotCleo/JS-PE/blob/main/host/examples/uart.py) puts the echo partner on `ui_in[7]` (GPIO24) with a PIO UART, because GPIO24 is UART1 TX and UART1 is the link ([PINS.md section 3.1](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/PINS.md#31-uart-uart_txs-on-e0-uart_rxs-on-e1)). This page uses the documented alternative, hardware UART0 TX on GPIO18 = `ui_in[1]` with `-D RXPIN=1`, so it needs no PIO.

**PIO and GPIO32 or higher.** A PIO block reaches GPIO0-31 or GPIO16-47, and starts at 0. All `uo_out` pins are GPIO33-40, so a script that gives them to a state machine must first call `rp2.PIO(0).gpio_base(Pin(16))`, before any program is loaded into that PIO. If it is missing, an `out_base`, `set_base` or `sideset_base` of 32 or more raises `ValueError` ([rp2_pio.c, `asm_pio_get_pins`](https://github.com/micropython/micropython/blob/483a622c44df09ef52c32381fddf0a32d605b9fd/ports/rp2/rp2_pio.c#L261-L271)). An `in_base` or `jmp_pin` raises nothing: the SDK refuses the pin settings ([pio.h, `pio_sm_set_config`](https://github.com/raspberrypi/pico-sdk/blob/079c6f39023649b154152db30f1d781e884879bc/src/rp2_common/hardware_pio/include/hardware/pio.h#L838-L884)), MicroPython ignores the return value, and the state machine runs without its pins.

## 7. Host link protocol used, and the image

Normative spec: [docs/spec/HOSTIF.md](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/HOSTIF.md); summary: [docs/HOST_INTERFACE.md](https://github.com/NotCleo/JS-PE/blob/main/docs/HOST_INTERFACE.md); reference host code: [host/jspe.py](https://github.com/NotCleo/JS-PE/blob/main/host/jspe.py) (`Link.load`, `Link.send`).

| Item | Value |
|---|---|
| Line | 8N1, LSB first, idle high; 16 clk per bit after reset |
| Framing | `ESC` = 0x1B. Any other byte is stream data. `ESC` + op + fixed raw argument bytes. Data 0x1B is sent as `1B 1B` both ways |
| Flow | H_RDY high = the selected stream's RX FIFO is nearly full; hardware CTS stops within one byte. Nothing flows the other way, so the host buffers H_TX (`rxbuf=4096`) |

| Op used | Bytes after ESC | Reply |
|---|---|---|
| `SYNC` | `74` | `1B C4 10 4A` (ID 0x4A10) |
| `STOP m`, `RST m` | `20\|m`, `50\|m` | none |
| `WRREG` | `72 reg lo hi` | none |
| `WRMEM` | `70 addr_lo addr_hi n-1` + n words, little-endian | none |
| `RDMEM` | `71 addr_lo addr_hi n-1` | `1B C1` + 2n bytes |
| `EXEC e` | `60\|e lo hi` | none |
| `RUN m` | `30\|m` | none |
| `SEL e` | `0e` (sent twice before data) | none |
| Chip → host | `1B 0e` = stream switch to engine e; `1B 40\|c` = event; `1B 80\|e` OVR, `84\|e` halted, `88\|e` trapped, `8C` link error | |

**The assembler's output.** `sw/jspe_asm.py` writes three files ([jspe_asm.py](https://github.com/NotCleo/JS-PE/blob/main/sw/jspe_asm.py)):

| File | Contents | Loadable on its own? |
|---|---|---|
| `uart.hex` | The word list: 512 lines, one 16-bit word per memory address | No: it has no pad, engine-init or run information |
| `uart.bin` | Header `JSPE`, version 1, record count, then records: CLK, RST, REG, MEM (the same word list in contiguous runs), EXEC, RUN ([`Image.records`](https://github.com/NotCleo/JS-PE/blob/main/sw/jspe_asm.py)) | Yes. This is what the script replays |
| `uart.lst` | Listing for reading | No |

Build (on the PC, in a checkout of this repository):

```sh
python sw/jspe_asm.py -D CLK_HZ=50000000 -D BAUD=500000 -D uart_rx.s:RXPIN=1 \
    docs/spec/programs/uart_tx.s docs/spec/programs/uart_rx.s -o uart
# prints: 16 words, 2 engines, 2 deadlines ok
```

The `.bin` is 155 bytes with 29 records. At 50 MHz:

| Record | Content |
|---|---|
| CLK | 50 000 000 |
| RST | mask 0x3 (engines 0, 1) |
| REG | FEED (0x0C) = 0, ERXCFG (0x20) = 0 |
| MEM | 8 words at 0x000 (`uart_tx.s`), 8 words at 0x010 (`uart_rx.s`) |
| REG | FILT = 0, PAD `uo_out[0]` (0x10) = 0x00 (off) |
| EXEC | 8 init words to engine 0 (ends `jmp idle`), 11 to engine 1 (ends `jmp rx`) |
| REG | PAD 0x10 = 0x40 (enable) |
| RUN | mask 0x3 |

Why BAUD = 500 000: it divides 40, 48 and 50 MHz to whole `clk` counts (80 / 96 / 100 per bit) and the RP2350's UART0 makes it exactly at each of those system clocks (divider 10, 12 and 12.5). The program default is 1 Mbaud ([uart_tx.s](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/programs/uart_tx.s), [uart_rx.s](https://github.com/NotCleo/JS-PE/blob/main/docs/spec/programs/uart_rx.s)), which also works at 50 MHz.

## 8. MicroPython script

[host/examples/tt_demoboard/cleo_uart_echo.py](https://github.com/NotCleo/JS-PE/blob/main/host/examples/tt_demoboard/cleo_uart_echo.py). It needs the TT firmware, `uart.bin` and [host/jspe.py](https://github.com/NotCleo/JS-PE/blob/main/host/jspe.py), which holds the link protocol and the loader (the load reads every memory word back).

| Part of the script | Does |
|---|---|
| 1 | selects the project, holds reset, sets the clock, then `machine.freq(f, f)` |
| 2 | opens UART1 (link) and UART0 (partner), then releases reset |
| 3 | loads the image, sends one line each way, then echoes |

For another clock, change `CLK` and assemble `uart.bin` again with the same `CLK_HZ`. `BAUD` must divide it to a whole number (500 000 does at 25 MHz).

The same steps with the host library: `sync()` checks the chip ID. `load("x.bin")` checks the image's clock, writes and reads back the program, sets up the pads and starts the engines. `send`, `recv` and `poll` exchange data, events and errors. To switch protocol, load another image: `load` first stops the old program and takes it off the pins (`keep=True` leaves the engines the new image does not use running). Demos for every family are in [host/examples/](../host/examples/README.md), whose table says which ones need outside hardware. The demos there run at 48 MHz (eth_arp.py at 40 MHz), so build each image at its demo's clock.

## 9. Ethernet at 40 MHz

| Change | Value | Source |
|---|---|---|
| Project clock | `CLK = 40_000_000` in the script; `tt.clock_project_PWM(40_000_000)`, firmware picks 80 MHz sys | section 4 |
| Link | 2.5 Mbaud (`CLK // 16`); exact only after `machine.freq(f, f)`, which `eth_arp.py` calls; −0.26 % without it. `eth_arp.py` also checks that `f` is an even multiple of 40 MHz: the receiver samples on both edges, so `clk` needs 50 % duty | [host/examples/eth_arp.py](https://github.com/NotCleo/JS-PE/blob/main/host/examples/eth_arp.py) |
| Image | Assemble with `-D CLK_HZ=40000000`; Ethernet RX samples on both edges of 40 MHz and only works at 40 MHz | [docs/ETHERNET_PMOD.md](https://github.com/NotCleo/JS-PE/blob/main/docs/ETHERNET_PMOD.md) |
| Clock source | Crystal-derived (RP2350 PLL is fine) for the ±100 ppm Ethernet bit-rate limit | same |
| Board mode | Pmod drives `ui_in`, so `config.ini` `[DEFAULT] mode = ASIC_MANUAL_INPUTS` plus `[tt_um_notcleo_jspe] start_in_reset = yes`, then the cold start in `host/coldstart.py` (pulls off, only `ui_in[3]` driven) | [host/coldstart.py](https://github.com/NotCleo/JS-PE/blob/main/host/coldstart.py), [HOST_INTERFACE.md section 10](https://github.com/NotCleo/JS-PE/blob/main/docs/HOST_INTERFACE.md) |

The UART echo script itself runs at 40 MHz unchanged apart from `CLK` (checked in simulation, section 10).

## 10. What you should see

Printed by the script in simulation, identical at 50, 48, 40 and 25 MHz; on a board it should be the same:

```text
SYNC ok, ID 0x4A10
loaded uart.bin - engines 0 and 1 running
partner got: b'hello Cleo\n' ok
host got:    b'echo me \x1b back\n' ok
echo back:   b'echo me \x1b back\n' ok
events [] notices []
```

Before that, firmware log lines along the lines of `Enable design tt_um_notcleo_jspe` and `Setting RP2040 system clock to 100000000Hz` / `Clocking at 50000000Hz` (log text from [demoboard.py L340-L392](https://github.com/TinyTapeout/tt-micropython-firmware/blob/f2e54ebe45083b6f8ddb3192c042a450c2b8809e/src/ttboard/demoboard.py#L340-L392)).

| Symptom | Likely cause |
|---|---|
| `no reply c4` at SYNC | Wrong project selected, clock not running, `clk_peri` still 48 MHz at 50 MHz (section 4), or DIP switch 3 on |
| `image assembled for clk ... Hz` | `CLK_HZ` used for the `.bin` differs from `CLK` |
| `load read-back` | Bytes corrupted on H_RX: baud ratio, or something else driving `ui_in[3]` |
| `notices [140]` (0x8C) | Link error: break or framing on H_RX (for example H_RX low when reset was released) |
| `notices [128]` / `[129]` (0x80/0x81) | Engine 0/1 RX FIFO overrun |
| `partner got: b''` | DIP switch or Pmod on `ui_in[1]`, or `uo_out[0]` pad not enabled (load stopped early) |

**How this was checked.** [sw/tests/test_demo_board.py](https://github.com/NotCleo/JS-PE/blob/main/sw/tests/test_demo_board.py) runs the script in CPython against the instruction-set simulator and compares every printed line. The board is [sw/tests/fake_rp2.py](https://github.com/NotCleo/JS-PE/blob/main/sw/tests/fake_rp2.py): `machine.UART` with the real divider formula and `clk_peri` rule, CTS on H_RDY, UART0 as the partner on `ui_in[1]` / `uo_out[0]`, and `DemoBoard`. This covers the protocol and the programs. It does not cover the real firmware, the RP2350 clock tree, the pads or the chip.

## 11. Not confirmed

| Point | Status |
|---|---|
| Project name and address on the shuttle | `tt_um_notcleo_jspe` is the repo's `top_module` ([info.yaml](https://github.com/NotCleo/JS-PE/blob/main/info.yaml)); the firmware takes names and addresses from the shuttle index. Unknown until the chip's shuttle is published |
| Firmware support for Cleo's shuttle | Current release list has no `ttihp27a`; index.tinytapeout.com does not list it either (2026-12-17). Until a release includes it, `tt.shuttle.tt_um_notcleo_jspe` raises `AttributeError` |
| `danger_level` of the entry | If not safe, `enable(force=True)` is needed |
| 50 MHz from the RP2350 | Firmware math gives sys 100 MHz, PWM ÷2 (computed by running its function). Not run on a board |
| `machine.freq(f, f)` | In MicroPython `master` source; not confirmed in a specific TT UF2 |
| PLL change glitching the PWM clock | Inferred; the script does it in reset, so harmless either way |
| UART0 TX on GPIO18 (aux function) | MicroPython and pico-sdk sources say yes; not run on hardware |
| Cleo's link at 3.125 Mbaud on the chip | Simulation only (ISS here; RTL tests in the repo) |
| `PIO.gpio_base` in `uart.py`, `bridge.py`, `manchester.py` | Added after reading the MicroPython and pico-sdk sources (section 6); passes on the simulator with the same pin rules, not run on a board |
| `mpremote` while TT Commander is connected | Inferred from Commander's use of Web Serial |
| What the 7-segment display shows | Not covered |

## 12. Without a board: Cleo in the GDS Explorer

The [Tiny Tapeout GDS Explorer](https://gds-explorer.tinytapeout.com/viewer?file=https%3A%2F%2Fnotcleo.github.io%2FJS-PE%2Ftinytapeout.oas&pdk=ihp-sg13cmos5l) is a transistor-level simulation of the layout in your browser, not the chip.

- In *Circuit Monitor*, click `ena` to 1, leave *Auto Clock* on and press play.
- Reset: with the clock running, hold `rst_n` at 0 for a few clocks, then click it to 1.
- After reset `uo_out[4]` (H_TX, the host link's output) idles high and `uo_out[5]` (H_RDY) is 0, so `uo_out` shows 0x10. No program is loaded yet, so the protocol pins stay quiet.
- It is slow: Cleo has 33 473 standard cells, and the page simulates every transistor. Lower *Speed* if the page stops responding.
