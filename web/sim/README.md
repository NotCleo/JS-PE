# Cleo in the browser

The chip's own Verilog as WebAssembly, on one static page: [notcleo.github.io/cleo/sim](https://notcleo.github.io/cleo/sim/). Design: [websim_design.md](../../docs/spec/websim_design.md).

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
| The page, with the keyboard, and its message for an old browser | Chrome and Firefox | [pages.py](test/pages.py) |

- CI runs all of it ([sim.yaml](../../.github/workflows/sim.yaml)); a single different pad fails the run.
- Not compared: the first 20 clocks, in which the chip is in reset, and bits that Icarus shows as unknown. WebAssembly has no unknown value.
- This is a simulation of the RTL. It has no gate delays and no analogue levels.

## Files

| Folder | Content |
|---|---|
| [model/](model/) | [chip.cc](model/chip.cc), the C interface around the chip; [ram.v](model/ram.v); [visible.vlt](model/visible.vlt), the registers that the page may read |
| [app/](app/) | the page: [index.html](app/index.html), [chip.js](app/chip.js), [view.js](app/view.js), [check.js](app/check.js) and its worker [check-worker.js](app/check-worker.js) |
| [test/](test/) | [record.sh](test/record.sh), [record.v](test/record.v) and [pack.py](test/pack.py) record; [replay.sh](test/replay.sh) compares |
| [build.sh](build.sh), [serve.py](serve.py) | the build, and a server for this computer |

## Licences of what the page contains

- The runtime of Verilator: LGPL-3.0-only or Artistic-2.0, [github.com/verilator/verilator](https://github.com/verilator/verilator).
- The runtime of Emscripten with musl and libc++: MIT, and Apache-2.0 with LLVM exceptions.
