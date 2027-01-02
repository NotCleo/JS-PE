# Simulator in the browser: design note

Cleo's RTL as WebAssembly on one page of the website, with a board, parts, an editor and waveforms. Decision [D656](../22_decisions.md#d656); source in [simulator/](../../simulator/README.md).

## Parts of it

| Part | Folder | What it does |
|---|---|---|
| Chip | `simulator/model/` | src/ as it is, translated by Verilator, compiled by Emscripten; a C interface around it |
| Page | `simulator/app/` | HTML, CSS and JavaScript modules without a framework; the chip runs in a worker, the page only draws |
| Tests | `simulator/test/` | recorder for Icarus, replay in Node, page tests in Chrome and Firefox |
| Build | `simulator/build.sh` | writes the static page into `build/sim/www/`; the website's build calls it too |

## Rules

- `src/` is compiled unchanged. Only the SRAM macro is replaced, by `model/ram.v` with the same ports, tested against IHP's simulation model.
- Each clock has two evaluations, because the Ethernet receiver samples on the falling edge.
- Program counter, run state and memory are made readable by a Verilator configuration file, not by a change in the RTL.
- The comparison is with Icarus: cocotb system tests are recorded at both edges of every clock, and the recordings are replayed in the WebAssembly build. All 24 pads must be equal before every edge.
- A check that cannot fail proves nothing: a hidden falling edge, one wrong memory bit and one wrong pad must each be found.
- WebAssembly has no unknown value. The comparison starts after 20 clocks of reset and leaves out bits that Icarus shows as unknown.
- The page shows simulated time and its speed against real time.
- Static files only, and nothing is loaded from another site.

## Chip, wires and parts

| Topic | Choice |
|---|---|
| Loop | the chip runs with constant inputs until a pad changes or a part's timer is due; then the lines are worked out again |
| Line of a `uio` pin | the chip if it drives, else the part, else the pull-up; an open-drain low wins; two drivers against each other are reported |
| Part | states which bits it drives, its open-drain lows and its next timer; hears every change of a line |
| Flash | the command rules of `FlashRef` in sw/tests/spi_models.py with 24-bit addresses; an erase takes 2 ms, shorter than on a real part, so that nobody waits for it |
| Second Cleo | a second copy of the chip with a host of its own; both get the same clock edges, and the `uio` wires are worked out once for both |
| Pins of a part | fixed, the defaults of the library programs |
| Host | its own side of the three-wire link, 16 clocks per bit, with flow control |
| Load | recorded when the page is built: host/jspe.py loads the image into sw/jspe_iss.py; the page sends the same bytes and waits for as many replies |
| Speed | never faster than the real clock; brightness of an LED is the share of time it was high |

## Editor

| Topic | Choice |
|---|---|
| Python | Pyodide, from our own site, loaded at the first use of the editor; in the worker of the chip, so that host/jspe.py can wait for replies while the chip runs on |
| Check | scripts/fit.py with the programs on the chip locked in place; then the assembler takes all of them as one image |
| Load | host/jspe.py `load(keep=True)`, `start`, `stop`, `remove` over the simulated link |
| First load of an example | the recording, because Python is not there yet; the recording also carries what host/jspe.py knows after it |
| Commands and data | commands go before waiting data, never inside an escape pair; data for a program that is replaced is dropped |
| Time limits of host/jspe.py | counted in clocks: one million instead of 200 ms |

## Waveforms

| Topic | Choice |
|---|---|
| Recording | every change of the 24 lines and the 8 output enables, in a ring of fixed size in the worker; it starts again when the clock rate changes, because it counts clocks |
| Picture | the page names lines, range and width; the worker answers with one level or "many changes" per column, so the cost does not grow with the range |
| Decoders | hear the recorded changes in order, like a part on the pins; ported from the Python decoders and compared with them |
| PS/2 | a host that pulls the clock low in place of the last pulse cannot be told from a whole frame on the wire; such a frame is shown |
| Faster mode | nothing is recorded or drawn; most of the time goes into the chip itself, so the gain is small |

## Steps

| Step | Content |
|---|---|
| a | chip, comparison with Icarus, a page that repeats the comparison in the reader's browser |
| b | board with switches, display, LEDs, clock and reset; UART terminal; I2C temperature sensor |
| c | editor: library, template, assembler, deadlines, fit, load, start, stop and remove of engines |
| d | waveforms: zoom, cursors, decoders, VCD |
| e | SPI flash, PS/2 keyboard, a second Cleo |

## Rejected

- The simulator `sw/jspe_iss.py` in the browser: a model of the chip and not the RTL.
- CXXRTL of Yosys: same pads, about a third of the speed.
- A server that simulates: the page would depend on it.
