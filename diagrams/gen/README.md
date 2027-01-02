# Diagram generators

[Root README](../../README.md) · [diagrams](../README.md) · [templates for new drawings](../template/README.md)

- These scripts draw every picture of [diagrams/](../README.md) and write its page. The SVG files are never edited by hand.
- Text, blocks and steps of a drawing are in the script of its kind. The external parts are in [parts.py](parts.py), once for the schematics, the wiring guides and the parts table of [wiring](../../docs/18_wiring.md#5-external-parts-per-protocol).

## Commands

From the root of the repository, in the [workspace](../../template/README.md#1-install) or with its `.venv` active:

```sh
python3 diagrams/gen/run.py
python3 diagrams/gen/check.py
```

| Command | What it does | Needs |
|---|---|---|
| `python3 diagrams/gen/run.py [folder]` | draws the whole set and writes [diagrams/README.md](../README.md), or the same into another folder | the Python packages, the [Inter](https://rsms.me/inter/) font |
| `python3 diagrams/gen/check.py` | compares badges with steps, the light with the dark version, and pins with [wiring](../../docs/18_wiring.md#6-io-usage-per-protocol); part of `make check` | Python only |
| `python3 diagrams/gen/check.py --regen` | also draws the set into a temporary folder and compares it with the committed files | as `run.py` |
| `python3 diagrams/gen/check.py --templates` | runs every script of [diagrams/template/](../template/README.md) | the Python packages, Inter or DejaVu Sans |
| `python3 diagrams/gen/spice.py` | runs every circuit in ngspice and compares it with the calculation; `--write` writes the files and plots again | ngspice, or its path in `NGSPICE` |
| `python3 diagrams/gen/package.py` | writes PNG copies for the website to `build/png/`, after `run.py` | `rsvg-convert`, or its path in `RSVG` |

## Files

| File | What it draws or holds |
|---|---|
| [run.py](run.py) | calls every other script in order |
| [check.py](check.py) | the checks above |
| [dg.py](dg.py) | the drawing library: page, boxes, arrows, badges, colours, fonts |
| [build.py](build.py) | saves a drawing in both themes and keeps the list for the page |
| [frame.py](frame.py) | the outline of the chip that several protocol drawings share |
| [readme.py](readme.py) | writes [diagrams/README.md](../README.md) |
| [arch.py](arch.py) | the block diagram of the chip |
| [concepts.py](concepts.py) | 01_concepts |
| [apps.py](apps.py) | 02_applications |
| [protocols.py](protocols.py), [ethernet.py](ethernet.py) | 03_protocols |
| [verif.py](verif.py) | 04_verification |
| [overview.py](overview.py) | the six-block overview, one instruction, one reaction and the memory slots in time, the layout flow |
| [software.py](software.py) | 05_software |
| [boards.py](boards.py) | the demo board and the Ethernet Pmod |
| [pinout.py](pinout.py) | the pins of the three Pmod headers |
| [parts.py](parts.py) | the external parts of each protocol, as data |
| [external.py](external.py) | the schematics and wiring guides, from the parts |
| [schematics.py](schematics.py) | the drawing of one schematic |
| [wiring.py](wiring.py) | the drawing of one wiring guide |
| [spice.py](spice.py) | the circuit files and their check |
| [spice_circuits.py](spice_circuits.py) | the circuits as data, with the calculated values |
| [spice_plot.py](spice_plot.py) | the plot of each circuit |
| [spice_text.py](spice_text.py) | the circuit texts and tables in [wiring](../../docs/18_wiring.md) |
| [runs.py](runs.py) | the CI runs that the drawings name |
| [program_index.txt](program_index.txt) | the table "Program index" of the page |
| [package.py](package.py) | the PNG copies |
