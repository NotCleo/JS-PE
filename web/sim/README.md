# The simulator page: how it is built and checked

The chip's own Verilog as WebAssembly, on a board with parts, on static pages: [notcleo.github.io/cleo/sim](https://notcleo.github.io/cleo/sim/). Design: [websim_design.md](../../docs/spec/websim_design.md).

## Start it here

```sh
./cleo.sh sim          # builds the page and serves it on http://localhost:8000/
./cleo.sh sim-check    # compares it with the RTL in Icarus, then tests the page in Chrome and Firefox
```

- Needs Docker. Emscripten comes from its image (about 2 GB, once); Verilator from this computer if it is version 5.020, else from the project's image, which also makes the recordings for the page.
- The finished page is the folder `build/sim/www`: static files, which any web server can show.

## What is compared with what

| Check | Against | File |
|---|---|---|
| All 24 output pads before both edges of every clock | recordings of cocotb system tests on the RTL, made with Icarus in the same run | [replay.mjs](test/replay.mjs), [recordings.txt](test/recordings.txt) |
| The RAM that stands for the SRAM macro | IHP's simulation model, one million random clocks | [ram_tb.v](test/ram_tb.v) |
| Planted errors: no inputs at the falling edge, one memory bit, one pad, a RAM that ignores its bit mask | each must be found | [replay.mjs](test/replay.mjs), [ram.sh](test/ram.sh) |
| UART terminal, I2C sensor, SPI flash, PS/2 keyboard and host framing of the page | the Python models of [sw/tests](../../sw/tests/models.py), [spi_models.py](../../sw/tests/spi_models.py), [cleo_i2c.py](../../tools/driver_bench/cleo_i2c.py) and [host/jspe.py](../../host/jspe.py), random traffic, clock for clock | [parts_ref.py](test/parts_ref.py), [parts.mjs](test/parts.mjs) |
| Decoders: UART, I2C, SPI (four modes), PS/2 (both directions), WS2812 | the Python decoders of [sw/tests](../../sw/tests/models.py), random traffic | [parts_ref.py](test/parts_ref.py), [parts.mjs](test/parts.mjs) |
| The recording: pictures at any zoom, and the VCD read back | a list of all changes | [parts.mjs](test/parts.mjs) |
| The editor: every library program checked, written, read back and started; programs added, stopped, swapped and removed while a UART writes; wrong programs refused | what host/jspe.py and fit.py must answer | [editor.mjs](test/editor.mjs) |
| The examples: load, echo, temperatures, flash, keyboard, two chips, lights, reset, a change from one to the next | what the example must do; after a change the terminal is empty | [bench.mjs](test/bench.mjs) |
| The pages, with the keyboard, and its message for an old browser | Chrome and Firefox | [pages.py](test/pages.py) |

- CI runs all of it ([sim.yaml](../../.github/workflows/sim.yaml)); a single different pad fails the run.
- Not compared: the first 20 clocks, in which the chip is in reset, and bits that Icarus shows as unknown. WebAssembly has no unknown value.
- A part sees a pad change in the clock in which it happens, and the chip sees the part's answer in the next clock. Real parts add delays.
- This is a simulation of the RTL. It has no gate delays and no analogue levels.

## Files

| Folder | Content |
|---|---|
| [model/](model/) | [chip.cc](model/chip.cc), the C interface around the chip; [ram.v](model/ram.v); [visible.vlt](model/visible.vlt), the registers that the page may read |
| [app/](app/) | the board: [index.html](app/index.html), [main.js](app/main.js), its drawing [board.js](app/board.js) and the cards [panels.js](app/panels.js) |
| | the comparison: [check.html](app/check.html), [check.js](app/check.js), [check-worker.js](app/check-worker.js) |
| | the simulation: [worker.js](app/worker.js), [bench.js](app/bench.js), [world.js](app/world.js) (chip and wires), [chip.js](app/chip.js) |
| | the host: [host.js](app/host.js) (the link), [apps.js](app/apps.js) (what it does after the load) |
| | the waveforms: [waves.js](app/waves.js) (drawing, cursors), [recorder.js](app/recorder.js) (the last 524 288 changes, VCD), [decode.js](app/decode.js) |
| | the editor: [editor.js](app/editor.js), [wire.js](app/wire.js) (bytes to and from a program), [py.js](app/py.js) (loads Python) |
| [py/editor.py](py/editor.py) | joins the assembler, [fit.py](../../scripts/fit.py) and [host/jspe.py](../../host/jspe.py) to the page |
| [library.py](library.py) | packs these sources and the list of programs |
| [app/parts/](app/parts/) | [uart.js](app/parts/uart.js), [i2c.js](app/parts/i2c.js), [flash.js](app/parts/flash.js), [keyboard.js](app/parts/keyboard.js); the second Cleo is in [world.js](app/world.js) |
| [examples.py](examples.py) | assembles the examples and records how [host/jspe.py](../../host/jspe.py) loads them; the page plays the same bytes on its host link |
| [examples/](examples/) | programs made for the page only: [blink.s](examples/blink.s) |
| [test/](test/) | [record.sh](test/record.sh), [record.v](test/record.v) and [pack.py](test/pack.py) record; [replay.sh](test/replay.sh) and [parts.sh](test/parts.sh) compare |
| [build.sh](build.sh), [serve.py](serve.py) | the build, and a server for this computer |

## Licences of what the page contains

- Pyodide: MPL-2.0, [github.com/pyodide/pyodide](https://github.com/pyodide/pyodide), unchanged from its npm package. It contains CPython: PSF License 2.0.
- The runtime of Verilator: LGPL-3.0-only or Artistic-2.0, [github.com/verilator/verilator](https://github.com/verilator/verilator).
- The runtime of Emscripten with musl and libc++: MIT, and Apache-2.0 with LLVM exceptions.
