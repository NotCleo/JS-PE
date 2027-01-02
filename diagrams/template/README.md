# Templates for new drawings

Seven small scripts, one for each kind of drawing. Each draws an example with three to five blocks, coloured paths, numbered steps, a legend and the list of steps.

| Script | What it makes | Blocks |
|---|---|---|
| [concept.py](concept.py) | who does what, without pins or programs | host, Cleo, device |
| [application.py](application.py) | Cleo in a set-up with other devices | RP2350, Cleo, pads, controller under test |
| [protocol.py](protocol.py) | one program on one engine, from the host link to the pin | host link, FIFO, engine, pads, device |
| [verification.py](verification.py) | a test: inputs, tools and the verdict | program, RTL, simulator, compare, pass |
| [software.py](software.py) | files and tools, from left to right | program, assembler, image, loader, Cleo |
| [schematic.py](schematic.py) | external parts between a pin and a device | Cleo, buffer, LED strip, supply |
| [wiring.py](wiring.py) | which header pin goes to which terminal | BIDIR header, power rail, sensor |

## 1. Run a script

From the root of the repository:

```sh
python3 diagrams/template/concept.py
```

- The packages are in the [workspace](../../template/README.md#1-install). In a native clone, activate its `.venv` first: `. .venv/bin/activate`. It is installed from [requirements.lock](../../requirements.lock).
- The script writes `concept.light.svg` and `concept.dark.svg` to `build/diagram_template/`. Open both in a browser.
- The drawings of this repository use the [Inter](https://rsms.me/inter/) font. Without it the script takes DejaVu Sans and prints a warning; the drawing is still right.
- `overflow` in the output means that a text is wider than its block. The script then ends with exit code 1.

## 2. Copy one and change it

```sh
cp diagrams/template/concept.py diagrams/template/my_drawing.py
```

- `D(760, "Title")` is the page: its width and its title. The height follows from the content.
- `d.box(x, y, width, height, title, lines, role)` is a block. Give the blocks of one row the same y and height, and the blocks of one column the same x and width.
- `d.container(x, y, width, height, label, role)` is a frame around blocks, for example a board.
- `d.arrow(points, kind, badges=[(step, segment, side)])` is a path.
- Use horizontal and vertical segments, and end two pixels before the block. Segment 0 is the first one.
- `d.legend(y, items)` explains each colour that you use. `d.steps(y, groups)` writes the list of steps.
- Change the last line to `example(d, "my_drawing")`, so that your copy has its own files.

| Kind of path | Colour | Use it for |
|---|---|---|
| `ctl` | amber, dashed | control, clock, settings, supply |
| `out` | purple | data going out |
| `ret` | green | data coming back, results |
| `line` | gray, dashed | pins and wires |
| `mem` | pink | files and memory |

| Role of a block | Colour | Use it for |
|---|---|---|
| `cleo` | blue | Cleo, or the part under test |
| `host` | gray | PC, RP2350, tools |
| `dev` | gray | the device on the other side |
| `ext` | coral | parts you add; pass `dashed=True` |
| `mem` | amber | files, memory, supplies |
| `test` | purple | the device you test, or the verdict |
| `hip` | green | an independent reference |

Number the steps in the order in which they happen. Each number is once on the drawing and once in the list.

## 3. Add it to the set

- Move your script to `diagrams/gen/my_drawing.py` and delete the three lines with `import os`, `import sys` and `sys.path`.
- Replace `from build import example` by `from build import save`.
- Replace the last line by `save(d, "01_concepts", "my_drawing", sources="docs/02_architecture.md")`, with the folder of its kind.
- In `diagrams/gen/run.py`, add `import my_drawing` above `build.finish()`.
- In `diagrams/gen/readme.py`, add a line for it to `SHOWS`: what the drawing shows, in one short line.
- A circuit for a protocol needs no script. Add a row to `ROWS` and to `REF` in `diagrams/gen/parts.py`, and the generator draws the schematic and the wiring guide.

Then draw everything and check it ([every generator and its commands](../gen/README.md)):

```sh
python3 diagrams/gen/run.py
python3 diagrams/gen/check.py
python3 scripts/doc_lint.py
```

- `run.py` writes the drawing in both themes and adds it to [diagrams/README.md](../README.md).
- `check.py` compares the badges with the list of steps.
- `doc_lint.py` names the pages that state the number of diagrams, so that you can correct it. It needs the same packages.
- Drawings made without Inter have other text widths. Install the font before you draw the whole set again.
